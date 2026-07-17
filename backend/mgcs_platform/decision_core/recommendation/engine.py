"""
Recommendation Engine — Strategy-agnostic reuse route mapping.

Operates on DecisionOutput (not directly on Bayesian internals).
Future strategies (MCDM, KG, RF) produce DecisionOutput → same Recommendation Engine.
"""

from typing import Any, Dict, List, Optional

from ..models import (
    AdmissibilityResult, AdmissibilityState, ComponentProfile, DecisionOutput,
    EvidenceRecord, GradeDistribution, InterventionLevel, Recommendation,
    ReuseRoute, ScenarioConfig,
)

DEFAULT_GRADE_ROUTE = {
    "A": (ReuseRoute.DIRECT_REUSE, InterventionLevel.NONE),
    "B": (ReuseRoute.REUSE_AFTER_MINOR, InterventionLevel.MINOR),
    "C": (ReuseRoute.REUSE_AFTER_GENERAL, InterventionLevel.GENERAL),
    "D": (ReuseRoute.REUSE_AFTER_MAJOR, InterventionLevel.MAJOR),
    "E": (ReuseRoute.RECYCLING_FALLBACK, InterventionLevel.EXCLUDED),
}

DEFAULT_ACTIONS = {
    "A": ["Visual inspection", "Cleaning", "Documentation review"],
    "B": ["Local surface repair", "Surface treatment", "Connector inspection"],
    "C": ["General surface repair", "Protective coating", "Structural verification"],
    "D": ["Major remediation", "Detailed structural assessment", "Consider alternative use"],
    "E": ["Not recommended for reuse", "Consider recycling or disposal"],
}

FEATURE_INTERVENTIONS = {
    "residual_capacity": {"low": ["Structural assessment", "Load path verification"]},
    "surface_damage": {"high": ["Concrete patching", "Surface levelling", "Protective coating"]},
    "connection_damage": {"minor": ["Connector inspection", "Local repair"],
                          "moderate": ["Connector replacement", "Structural verification"],
                          "severe": ["New fixing points", "Edge repair"]},
    "carbonation_depth": {"high": ["Further testing", "Protective coating"]},
    "fire_resistance": {"low": ["Fire certificate review", "Fire testing"]},
}


class RecommendationEngine:
    """Generates recommendations from strategy-agnostic DecisionOutput."""

    def recommend(
        self, component: ComponentProfile, admissibility: AdmissibilityResult,
        decision_output: DecisionOutput, scenario: ScenarioConfig,
        evidence_records: List[EvidenceRecord], all_results: Optional[Dict] = None,
    ) -> Recommendation:
        rec = Recommendation()

        if admissibility.state == AdmissibilityState.INADMISSIBLE:
            rec.route = ReuseRoute.RECYCLING_FALLBACK.value
            rec.route_display_name = "Recycling / Disposal"
            rec.intervention_level = InterventionLevel.EXCLUDED
            rec.actions = ["Scenario inadmissible", "Review failed rules", "Consider alternative scenarios"]
            if all_results:
                rec.alternative_routes = self._find_alternatives(scenario.scenario_id, all_results)
            return rec

        if admissibility.state == AdmissibilityState.INSUFFICIENT_EVIDENCE:
            rec.route = ReuseRoute.ALTERNATIVE_USE.value
            rec.route_display_name = "Additional Evidence Required"
            rec.actions = ["Collect missing evidence"] + admissibility.missing_evidence
            rec.conditions = ["Assessment provisional — insufficient evidence"]
            return rec

        gd = decision_output.grade_distribution
        if not gd or not gd.most_probable_grade:
            rec.route = ReuseRoute.ALTERNATIVE_USE.value
            rec.actions = ["Unable to determine grade"]
            return rec

        grade = gd.most_probable_grade.value

        # Use scenario output_mappings if available
        if scenario.output_mappings:
            mappings = {m["grade"]: m for m in scenario.output_mappings.get("grade_to_intervention_suggestion", [])}
            mapping = mappings.get(grade)
            if mapping:
                rec.intervention_level = InterventionLevel(mapping.get("suggested_intervention_level", "none"))
                rec.route = self._level_to_route(rec.intervention_level).value

        if not rec.intervention_level:
            route, level = DEFAULT_GRADE_ROUTE.get(grade, (ReuseRoute.ALTERNATIVE_USE, InterventionLevel.MINOR))
            rec.route = route.value
            rec.intervention_level = level

        rec.route_display_name = self._route_display(rec.route, scenario)
        actions = DEFAULT_ACTIONS.get(grade, ["Review assessment"]).copy()

        # Feature-specific interventions
        for ev in evidence_records:
            if ev.is_missing or ev.value is None: continue
            for trigger, acts in FEATURE_INTERVENTIONS.get(ev.feature_id, {}).items():
                if self._check_trigger(ev, trigger):
                    for a in acts:
                        if a not in actions: actions.append(a)

        rec.actions = actions
        rec.conditions = admissibility.conditions.copy()
        if all_results:
            rec.alternative_routes = self._find_alternatives(scenario.scenario_id, all_results)
        return rec

    def _level_to_route(self, level: InterventionLevel) -> ReuseRoute:
        return {InterventionLevel.NONE: ReuseRoute.DIRECT_REUSE,
                InterventionLevel.MINOR: ReuseRoute.REUSE_AFTER_MINOR,
                InterventionLevel.GENERAL: ReuseRoute.REUSE_AFTER_GENERAL,
                InterventionLevel.MAJOR: ReuseRoute.REUSE_AFTER_MAJOR,
                InterventionLevel.EXCLUDED: ReuseRoute.RECYCLING_FALLBACK}.get(level, ReuseRoute.ALTERNATIVE_USE)

    def _route_display(self, route: str, scenario: ScenarioConfig) -> str:
        names = {ReuseRoute.DIRECT_REUSE.value: f"Direct reuse as {scenario.scenario_display_name}",
                 ReuseRoute.REUSE_AFTER_MINOR.value: f"Reuse after minor intervention as {scenario.scenario_display_name}",
                 ReuseRoute.REUSE_AFTER_GENERAL.value: f"Reuse after general intervention as {scenario.scenario_display_name}",
                 ReuseRoute.REUSE_AFTER_MAJOR.value: f"Reuse after major intervention as {scenario.scenario_display_name}",
                 ReuseRoute.ALTERNATIVE_USE.value: "Alternative lower-demand use",
                 ReuseRoute.RECYCLING_FALLBACK.value: "Recycling / disposal"}
        return names.get(route, route)

    def _check_trigger(self, ev: EvidenceRecord, trigger: str) -> bool:
        val = str(ev.value).lower()
        if trigger == "low":
            try: return float(ev.value) < 50
            except: return False
        if trigger == "high":
            try: return float(ev.value) > 20
            except: return False
        return val == trigger.lower()

    def _find_alternatives(self, current_sid: str, all_results: Dict) -> List[Dict]:
        alts = []
        for sid, res in all_results.items():
            if sid == current_sid: continue
            adm = res.get("admissibility")
            if not adm: continue
            if adm.state in (AdmissibilityState.ADMISSIBLE, AdmissibilityState.CONDITIONAL):
                gd = res.get("decision_output", {}).grade_distribution
                grade = gd.most_probable_grade.value if gd and gd.most_probable_grade else None
                alts.append({"scenario_id": sid, "scenario_name": res.get("scenario_display_name", sid),
                            "admissibility": adm.state.value, "grade": grade,
                            "rationale": f"Admissible with {adm.state.value} status"})
        alts.sort(key=lambda x: x.get("grade") or "Z")
        return alts[:3]
