"""Rule-based admissibility engine — hard constraints for safety/compliance/feasibility."""

import logging
import operator
from typing import Any, Dict, List

from ..models import AdmissibilityResult, AdmissibilityState, ConditionalRule, EvidenceRecord, MandatoryRule, ProhibitedCondition, RuleTrace, ScenarioConfig

logger = logging.getLogger(__name__)
_OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt,
        "==": operator.eq, "!=": operator.ne}
_ORDINAL = {"none": 0, "not_detected": 0, "minor": 1, "fair": 1, "moderate": 2,
            "poor": 2, "severe": 3, "detected": 3, "good": 4, "complete": 4,
            "partial": 3, "minimal": 2, "unknown": -1}


class AdmissibilityEngine:
    def evaluate(self, evidence_records: List[EvidenceRecord], scenario: ScenarioConfig) -> AdmissibilityResult:
        result = AdmissibilityResult(state=AdmissibilityState.ADMISSIBLE)
        evidence_by_feature = {}
        for ev in evidence_records:
            if not ev.is_missing and ev.value is not None:
                evidence_by_feature[ev.feature_id] = self._resolve(ev.value)

        # 1. Prohibited conditions
        for cond in scenario.prohibited_conditions:
            if self._check_prohibited(cond, evidence_by_feature):
                result.state = AdmissibilityState.INADMISSIBLE
                result.prohibited_conditions_found.append(cond.condition_id)
                result.conditions.append(f"Prohibited condition: {cond.description}")
        if result.prohibited_conditions_found:
            return result

        # 2. Mandatory rules
        for rule in scenario.mandatory_rules:
            trace = self._eval_mandatory(rule, evidence_by_feature)
            result.rule_traces.append(trace)
            if trace.result == "passed": result.passed_rules.append(rule.rule_id)
            elif trace.result == "insufficient_evidence": result.missing_evidence.append(rule.feature_id)
            elif trace.result == "failed":
                if rule.failure_action == "inadmissible":
                    result.failed_rules.append(rule.rule_id)
                elif rule.failure_action == "conditional":
                    result.conditional_rules.append(rule.rule_id)
                    result.conditions.append(trace.message or f"{rule.feature_id}: condition requires resolution")
                else:
                    result.conditions.append(trace.message or f"{rule.feature_id}: warning")

        if result.failed_rules:
            result.state = AdmissibilityState.INADMISSIBLE
            return result

        # 3. Conditional rules
        has_conditional = bool(result.conditional_rules)
        for rule in scenario.conditional_rules:
            trace = self._eval_conditional(rule, evidence_by_feature)
            result.rule_traces.append(trace)
            if trace.result == "conditional":
                has_conditional = True
                result.conditional_rules.append(rule.rule_id)
                if rule.intervention_trigger:
                    result.conditions.append(f"{rule.feature_id}: intervention required ({rule.intervention_trigger.value})")

        if result.missing_evidence:
            result.state = AdmissibilityState.INSUFFICIENT_EVIDENCE
        elif has_conditional:
            result.state = AdmissibilityState.CONDITIONAL
        elif result.passed_rules:
            result.state = AdmissibilityState.ADMISSIBLE
        else:
            result.state = AdmissibilityState.INSUFFICIENT_EVIDENCE
        return result

    def _resolve(self, value: Any) -> Any:
        if isinstance(value, (int, float)): return float(value)
        if isinstance(value, str):
            try: return float(value)
            except (ValueError, TypeError): return value.lower().strip()
        return value

    def _compare(self, op: str, observed: Any, threshold: Any) -> bool:
        if observed is None: return False
        op_func = _OPS.get(op)
        if not op_func: return False
        if isinstance(observed, str) and isinstance(threshold, str):
            oo, ot = _ORDINAL.get(observed), _ORDINAL.get(threshold)
            if oo is not None and ot is not None: return op_func(oo, ot)
        try: return op_func(float(observed), float(threshold))
        except (ValueError, TypeError): return op_func(observed, threshold)

    def _eval_mandatory(self, rule: MandatoryRule, evidence: Dict) -> RuleTrace:
        observed = evidence.get(rule.feature_id)
        if observed is None:
            return RuleTrace(rule_id=rule.rule_id, feature_id=rule.feature_id, operator=rule.operator,
                           threshold=rule.threshold, observed_value=None, result="insufficient_evidence",
                           message=f"No evidence for {rule.feature_id}")
        passed = self._compare(rule.operator, observed, rule.threshold)
        if passed:
            return RuleTrace(rule_id=rule.rule_id, feature_id=rule.feature_id, operator=rule.operator,
                           threshold=rule.threshold, observed_value=observed, result="passed")
        return RuleTrace(rule_id=rule.rule_id, feature_id=rule.feature_id, operator=rule.operator,
                       threshold=rule.threshold, observed_value=observed, result="failed",
                       message=rule.message_template or f"{rule.feature_id} failed {rule.operator} {rule.threshold}")

    def _eval_conditional(self, rule: ConditionalRule, evidence: Dict) -> RuleTrace:
        observed = evidence.get(rule.feature_id)
        if observed is None:
            return RuleTrace(rule_id=rule.rule_id, feature_id=rule.feature_id, operator=rule.operator or "<=",
                           threshold=rule.threshold, observed_value=None, result="insufficient_evidence")
        if rule.operator and rule.threshold is not None:
            passed = self._compare(rule.operator, observed, rule.threshold)
        else:
            passed = True
        if passed:
            return RuleTrace(rule_id=rule.rule_id, feature_id=rule.feature_id, operator=rule.operator or "<=",
                           threshold=rule.threshold, observed_value=observed, result="passed")
        if rule.repairable_limit is not None:
            try:
                if float(observed) <= rule.repairable_limit:
                    return RuleTrace(rule_id=rule.rule_id, feature_id=rule.feature_id, operator=rule.operator or "<=",
                                   threshold=rule.threshold, observed_value=observed, result="conditional",
                                   message=f"{rule.feature_id} exceeds ideal but within repairable limit ({rule.repairable_limit})")
            except (ValueError, TypeError): pass
        return RuleTrace(rule_id=rule.rule_id, feature_id=rule.feature_id, operator=rule.operator or "<=",
                       threshold=rule.threshold, observed_value=observed, result="failed")

    def _check_prohibited(self, cond: ProhibitedCondition, evidence: Dict) -> bool:
        observed = evidence.get(cond.feature_id)
        if observed is None: return False
        if cond.trigger_values:
            try:
                obs_val = float(observed)
                for trigger in cond.trigger_values:
                    try:
                        if obs_val >= float(trigger): return True
                    except (ValueError, TypeError): pass
                return False
            except:
                return str(observed).lower() in [str(v).lower() for v in cond.trigger_values]
        return True
