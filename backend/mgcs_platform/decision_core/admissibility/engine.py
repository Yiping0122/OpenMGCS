"""Rule-based admissibility engine — hard constraints for safety/compliance/feasibility."""

import logging
import operator
import os
from typing import Any, Dict, List, Optional

from ..models import AdmissibilityResult, AdmissibilityState, ConditionalRule, EvidenceRecord, MandatoryRule, ProhibitedCondition, RuleTrace, ScenarioConfig
from ..feature_catalog import FEATURE_CATALOG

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
            trace = self._eval_prohibited(cond, evidence_by_feature)
            if trace is not None:
                result.rule_traces.append(trace)
            if trace and trace.result == "failed":
                result.state = AdmissibilityState.INADMISSIBLE
                result.prohibited_conditions_found.append(cond.condition_id)
                result.failed_rules.append(cond.condition_id)
                result.conditions.append(f"Prohibited condition: {cond.description}")
            self._debug_rule(scenario.scenario_id, trace)
        if result.prohibited_conditions_found:
            return result

        # 2. Mandatory rules
        for rule in scenario.mandatory_rules:
            trace = self._eval_mandatory(rule, evidence_by_feature)
            result.rule_traces.append(trace)
            self._debug_rule(scenario.scenario_id, trace)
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
            self._debug_rule(scenario.scenario_id, trace)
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
            return RuleTrace(rule_id=rule.rule_id, rule_name=self._rule_name(rule.feature_id), feature_id=rule.feature_id, unit=rule.unit, operator=rule.operator,
                           threshold=rule.threshold, observed_value=None, result="insufficient_evidence",
                           criticality=rule.criticality,
                           message=f"No evidence for {rule.feature_id}")
        passed = self._compare(rule.operator, observed, rule.threshold)
        if passed:
            return RuleTrace(rule_id=rule.rule_id, rule_name=self._rule_name(rule.feature_id), feature_id=rule.feature_id, unit=rule.unit, operator=rule.operator,
                           threshold=rule.threshold, observed_value=observed, result="passed", criticality=rule.criticality,
                           message=f"{self._rule_name(rule.feature_id)} satisfies {rule.operator} {rule.threshold}{rule.unit or ''}.")
        return RuleTrace(rule_id=rule.rule_id, rule_name=self._rule_name(rule.feature_id), feature_id=rule.feature_id, unit=rule.unit, operator=rule.operator,
                       threshold=rule.threshold, observed_value=observed, result="failed",
                       criticality=rule.criticality,
                       message=self._format_message(rule.message_template, observed, rule.threshold, rule.unit) or f"{self._rule_name(rule.feature_id)} failed {rule.operator} {rule.threshold}")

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

    def _eval_prohibited(self, cond: ProhibitedCondition, evidence: Dict) -> Optional[RuleTrace]:
        observed = evidence.get(cond.feature_id)
        if observed is None:
            return None
        if not cond.trigger_values:
            logger.warning("Ignoring prohibited condition %s without explicit trigger values", cond.condition_id)
            return None
        op = cond.trigger_operator or ">="
        triggered = any(self._compare(op, observed, trigger) for trigger in cond.trigger_values)
        threshold = cond.trigger_values[0] if len(cond.trigger_values) == 1 else cond.trigger_values
        return RuleTrace(
            rule_id=cond.condition_id,
            rule_name=cond.description,
            feature_id=cond.feature_id,
            unit=FEATURE_CATALOG.get(cond.feature_id, {}).get("unit"),
            operator=op,
            threshold=threshold,
            observed_value=observed,
            result="failed" if triggered else "passed",
            criticality="prohibited_condition",
            message=f"{cond.description}: observed {observed}; prohibited when {op} {threshold}." if triggered else f"{cond.description} not triggered.",
        )

    @staticmethod
    def _rule_name(feature_id: str) -> str:
        return FEATURE_CATALOG.get(feature_id, {}).get("name", feature_id.replace("_", " ").title())

    @staticmethod
    def _format_message(template: Optional[str], value: Any, threshold: Any, unit: Optional[str]) -> Optional[str]:
        if not template:
            return None
        return " ".join(template.format(value=value, threshold=threshold, unit=unit or "").split())

    @staticmethod
    def _debug_rule(scenario_id: str, trace: Optional[RuleTrace]) -> None:
        if trace and os.environ.get("OPENMGCS_DEBUG_RULES", "").lower() in {"1", "true", "yes"}:
            logger.info("rule_outcome scenario_id=%s rule_id=%s passed=%s reason=%s", scenario_id, trace.rule_id, trace.result == "passed", trace.result)
