"""
Explanation Engine — Generates human-readable explanations from DecisionOutput.
Operates on strategy-agnostic DecisionOutput, not directly on Bayesian internals.
"""

from typing import Any, Dict, List

from ..models import AdmissibilityResult, ComponentProfile, DecisionOutput, EvidenceRecord, Explanation, ScenarioConfig


class ExplanationEngine:
    def explain(self, component: ComponentProfile, admissibility: AdmissibilityResult,
                decision_output: DecisionOutput, scenario: ScenarioConfig,
                evidence_records: List[EvidenceRecord]) -> Explanation:
        explanation = Explanation()
        evidence_by_feature = {ev.feature_id: ev for ev in evidence_records if not ev.is_missing and ev.value is not None}

        # Supporting factors
        supporting = []
        for rule in scenario.mandatory_rules:
            ev = evidence_by_feature.get(rule.feature_id)
            if ev is None: continue
            try:
                val = float(ev.value)
                thresh = float(rule.threshold)
                if rule.operator in (">=", ">") and val >= thresh:
                    supporting.append(f"{rule.feature_id} ({val} {rule.unit or ''}) exceeds threshold ({thresh})")
                elif rule.operator in ("<=", "<") and val <= thresh:
                    supporting.append(f"{rule.feature_id} ({val} {rule.unit or ''}) meets requirement (≤{thresh})")
            except:
                if str(ev.value).lower() == str(rule.threshold).lower():
                    supporting.append(f"{rule.feature_id} satisfies required value: {rule.threshold}")

        diagnostics = decision_output.diagnostics or {}
        for fc in diagnostics.get("feature_contributions", []):
            if fc.get("type") == "supporting":
                supporting.append(f"{fc['feature_id']}: favorable evidence")

        explanation.supporting_factors = supporting[:5]

        # Limiting factors
        limiting = []
        for trace in admissibility.rule_traces:
            if trace.result == "conditional":
                limiting.append(f"{trace.feature_id}: intervention required")
            elif trace.result == "failed" and trace.message:
                limiting.append(trace.message)

        for fc in diagnostics.get("feature_contributions", []):
            if fc.get("type") == "limiting":
                limiting.append(f"{fc['feature_id']}: unfavorable evidence")

        gd = decision_output.grade_distribution
        if gd and gd.most_probable_grade and gd.most_probable_grade.value > "B":
            limiting.append(f"Most probable grade ({gd.most_probable_grade.value}) indicates intervention needed")

        explanation.limiting_factors = limiting[:5]

        # Missing evidence
        missing = []
        for me in admissibility.missing_evidence:
            missing.append(f"{me}: not provided, reducing confidence")
        for req in scenario.required_evidence:
            if req.feature_id not in evidence_by_feature:
                missing.append(f"{req.feature_id}: required evidence missing")
        explanation.missing_evidence_impact = missing[:5]

        # Counterfactuals
        counterfactuals = []
        for feature_id, ev in evidence_by_feature.items():
            try:
                val = float(ev.value)
                for rule in scenario.mandatory_rules:
                    if rule.feature_id == feature_id and rule.operator in (">=", ">"):
                        improvement = float(rule.threshold) * 1.1
                        if val < improvement:
                            counterfactuals.append({"description": f"{feature_id} ≥ {improvement} would strengthen case", "is_model_based_scenario": True})
                            break
            except: pass

        for req in scenario.required_evidence:
            if req.feature_id not in evidence_by_feature:
                counterfactuals.append({"description": f"Providing {req.feature_id} would increase confidence", "is_model_based_scenario": True})

        if gd and gd.most_probable_grade and gd.most_probable_grade.value > "A":
            next_grade = chr(ord(gd.most_probable_grade.value) - 1)
            counterfactuals.append({"description": f"Improving surface condition could shift grade to {next_grade}", "is_model_based_scenario": True})

        explanation.counterfactuals = counterfactuals[:5]
        return explanation
