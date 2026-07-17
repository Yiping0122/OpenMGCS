"""Evidence sufficiency checker — validates required evidence presence and reliability."""

from typing import Dict, List, Tuple

from ..models import EvidenceRecord, ReliabilityClass, RequiredEvidence, ScenarioConfig

_RELIABILITY_RANK = {ReliabilityClass.HIGH: 3, ReliabilityClass.MEDIUM: 2, ReliabilityClass.LOW: 1, ReliabilityClass.UNKNOWN: 0}


class EvidenceSufficiencyChecker:
    def check_sufficiency(
        self, evidence_records: List[EvidenceRecord], scenario: ScenarioConfig
    ) -> Tuple[bool, List[str], Dict]:
        missing_items = []
        detail = {"total_required": len(scenario.required_evidence), "provided": 0, "missing": 0, "by_feature": {}}
        evidence_by_feature = {ev.feature_id: ev for ev in evidence_records if not ev.is_missing and ev.value is not None}

        for req in scenario.required_evidence:
            fid = req.feature_id
            detail["by_feature"][fid] = {"status": "missing"}
            if fid not in evidence_by_feature:
                missing_items.append(f"{fid}: no evidence provided")
                detail["missing"] += 1
                continue
            ev = evidence_by_feature[fid]
            if req.minimum_reliability and _RELIABILITY_RANK.get(ev.reliability_class, 0) < _RELIABILITY_RANK.get(req.minimum_reliability, 0):
                missing_items.append(f"{fid}: reliability {ev.reliability_class.value} < required {req.minimum_reliability.value}")
                detail["missing"] += 1
                detail["by_feature"][fid] = {"status": "insufficient_reliability"}
                continue
            if ev.source_type.value == "inferred" and not req.allow_inference:
                missing_items.append(f"{fid}: inferred values not accepted")
                detail["missing"] += 1
                detail["by_feature"][fid] = {"status": "source_not_accepted"}
                continue
            if ev.source_type.value == "user_estimate" and not req.allow_estimate:
                missing_items.append(f"{fid}: user estimates not accepted")
                detail["missing"] += 1
                detail["by_feature"][fid] = {"status": "source_not_accepted"}
                continue
            detail["provided"] += 1
            detail["by_feature"][fid] = {"status": "ok"}

        return len(missing_items) == 0, missing_items, detail

    def get_completeness_score(self, evidence_records: List[EvidenceRecord], scenario: ScenarioConfig) -> float:
        if not scenario.required_evidence:
            return 1.0
        provided = sum(1 for req in scenario.required_evidence if req.feature_id in {ev.feature_id for ev in evidence_records if not ev.is_missing and ev.value is not None})
        return provided / len(scenario.required_evidence)
