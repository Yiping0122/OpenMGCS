"""Confidence calculator — composite evidence/model/decision confidence."""

from typing import Dict, List, Optional

from ..models import AdmissibilityResult, AdmissibilityState, ConfidenceLevel, ConfidenceResult, EvidenceRecord, GradeDistribution, ReliabilityClass, ScenarioConfig

_RELIABILITY_SCORE = {ReliabilityClass.HIGH: 1.0, ReliabilityClass.MEDIUM: 0.6, ReliabilityClass.LOW: 0.3, ReliabilityClass.UNKNOWN: 0.0}
DEFAULT_WEIGHTS = {"evidence": 0.4, "model": 0.3, "decision": 0.3}


class ConfidenceCalculator:
    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights = weights or DEFAULT_WEIGHTS.copy()

    def calculate(self, evidence_records: List[EvidenceRecord], scenario: ScenarioConfig,
                  admissibility: AdmissibilityResult, grade_distribution: Optional[GradeDistribution]) -> ConfidenceResult:
        ev_conf, ev_score = self._evidence_confidence(evidence_records, scenario, admissibility)
        mod_conf, mod_score = self._model_confidence(grade_distribution)
        dec_conf, dec_score = self._decision_confidence(admissibility, grade_distribution)

        composite = (self.weights["evidence"] * ev_score + self.weights["model"] * mod_score + self.weights["decision"] * dec_score)

        return ConfidenceResult(evidence=ev_conf, model=mod_conf, decision=dec_conf,
                               composite_index=round(composite, 3), weights_used=self.weights.copy())

    def _evidence_confidence(self, evidence_records, scenario, admissibility):
        if not scenario.required_evidence: return ConfidenceLevel.HIGH, 1.0
        provided = sum(1 for req in scenario.required_evidence
                      if any(ev.feature_id == req.feature_id and not ev.is_missing and ev.value is not None for ev in evidence_records))
        completeness = provided / len(scenario.required_evidence)
        rel_scores = []
        for req in scenario.required_evidence:
            for ev in evidence_records:
                if ev.feature_id == req.feature_id and not ev.is_missing:
                    rel_scores.append(_RELIABILITY_SCORE.get(ev.reliability_class, 0))
                    break
        avg_rel = sum(rel_scores) / len(rel_scores) if rel_scores else 0
        missing_penalty = len(admissibility.missing_evidence) * 0.15
        score = max(0, completeness * 0.5 + avg_rel * 0.5 - missing_penalty)
        label = ConfidenceLevel.HIGH if score >= 0.7 else ConfidenceLevel.MEDIUM if score >= 0.4 else ConfidenceLevel.LOW
        return label, score

    def _model_confidence(self, grade_distribution):
        if not grade_distribution: return ConfidenceLevel.UNKNOWN, 0.0
        margin = grade_distribution.probability_margin
        probs = [grade_distribution.A, grade_distribution.B, grade_distribution.C, grade_distribution.D, grade_distribution.E]
        total = sum(probs)
        if total > 0: probs = [p / total for p in probs]
        score = min(1.0, margin * 2 + max(probs) * 0.5)
        label = ConfidenceLevel.HIGH if score >= 0.7 else ConfidenceLevel.MEDIUM if score >= 0.4 else ConfidenceLevel.LOW
        return label, score

    def _decision_confidence(self, admissibility, grade_distribution):
        if admissibility.state == AdmissibilityState.INADMISSIBLE: return ConfidenceLevel.LOW, 0.2
        if admissibility.state == AdmissibilityState.INSUFFICIENT_EVIDENCE: return ConfidenceLevel.LOW, 0.1
        score = 0.6
        if grade_distribution and grade_distribution.most_probable_grade:
            g = grade_distribution.most_probable_grade.value
            score += 0.2 if g in ("A", "B") else 0.1 if g == "C" else -0.2
        if admissibility.state == AdmissibilityState.CONDITIONAL:
            score -= len(admissibility.conditions) * 0.1
        score -= len(admissibility.missing_evidence) * 0.1
        score = max(0, min(1, score))
        label = ConfidenceLevel.HIGH if score >= 0.7 else ConfidenceLevel.MEDIUM if score >= 0.4 else ConfidenceLevel.LOW
        return label, score
