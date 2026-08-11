"""Regression coverage for Internal Load-Bearing Wall admissibility state semantics."""

from copy import deepcopy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from fastapi.testclient import TestClient

from mgcs_platform.api.main import app
from mgcs_platform.decision_core.models import AdmissibilityResult, AdmissibilityState


COMPONENT = {
    "component_id": "PCP-0082",
    "component_type": "precast_concrete_wall_panel",
    "assessment_pathway": "ex_situ",
    "original_use": "external_wall",
}

EXACT_EVIDENCE = [
    {"feature_id": "residual_capacity", "value": 82, "unit": "%", "source_type": "ndt", "reliability_class": "medium"},
    {"feature_id": "fire_resistance", "value": 110, "unit": "min", "source_type": "certificate", "reliability_class": "high"},
    {"feature_id": "surface_damage", "value": 15, "unit": "%", "source_type": "visual_inspection", "reliability_class": "medium"},
    {"feature_id": "carbonation_depth", "value": 7, "unit": "mm", "source_type": "ndt", "reliability_class": "medium"},
    {"feature_id": "crack_width", "value": 0.2, "unit": "mm", "source_type": "visual_inspection", "reliability_class": "medium"},
    {"feature_id": "connection_damage", "value": "minor", "source_type": "visual_inspection", "reliability_class": "medium"},
    {"feature_id": "hazardous_material_status", "value": "not_detected", "source_type": "laboratory_test", "reliability_class": "high"},
    {"feature_id": "thermal_performance", "value": 0.35, "unit": "W/m²K", "source_type": "certificate", "reliability_class": "high"},
    {"feature_id": "dimensional_tolerance", "value": 5, "unit": "mm", "source_type": "visual_inspection", "reliability_class": "medium"},
]


def assess(evidence):
    with TestClient(app) as client:
        response = client.post("/assess", json={"component": COMPONENT, "evidence": evidence, "scenarios": ["internal_loadbearing_wall"]})
    assert response.status_code == 200, response.text
    return response.json()["results"]["internal_loadbearing_wall"]


def test_exact_reproduced_assessment_is_admissible_and_graded():
    """82% does not trigger PC-0022 because the explicit prohibition is residual capacity <50%."""
    result = assess(EXACT_EVIDENCE)
    assert result["admissibility"]["state"] == "admissible"
    assert result["admissibility"]["failed_mandatory_rules"] == []
    assert result["admissibility"]["missing_evidence"] == []
    assert result["grading_status"] == "completed"
    assert result["grading_skip_reason"] is None
    assert result["grade_distribution"]["most_probable"] == "B"
    statuses = {step["step"]: step["status"] for step in result["pipeline_steps"]}
    assert statuses["decision_strategy"] == "completed"
    pc0022 = next(rule for rule in result["admissibility"]["mandatory_rule_results"] if rule["rule_id"] == "PC-0022")
    assert pc0022["operator"] == "<"
    assert pc0022["threshold_or_required_value"] == 50
    assert pc0022["passed"] is True


def test_complete_hard_rule_failure_is_inadmissible_and_traceable():
    evidence = deepcopy(EXACT_EVIDENCE)
    # 60% stays above the absolute PC-0022 floor but fails mandatory rule R-0020 (>=70%).
    next(item for item in evidence if item["feature_id"] == "residual_capacity")["value"] = 60
    result = assess(evidence)
    assert result["admissibility"]["state"] == "inadmissible"
    assert result["admissibility"]["missing_evidence"] == []
    assert len(result["admissibility"]["failed_mandatory_rules"]) >= 1
    assert result["grade_distribution"] is None
    assert result["grading_status"] == "skipped"
    assert result["grading_skip_reason"] == "mandatory_rule_failure"
    assert next(step for step in result["pipeline_steps"] if step["step"] == "decision_strategy")["status"] == "skipped"
    failed = result["admissibility"]["failed_mandatory_rules"]
    assert any(rule["rule_id"] == "R-0020" and rule["feature"] == "residual_capacity" for rule in failed)


def test_missing_mandatory_evidence_defers_decision():
    evidence = [item for item in EXACT_EVIDENCE if item["feature_id"] != "fire_resistance"]
    result = assess(evidence)
    assert result["admissibility"]["state"] == "insufficient_evidence"
    assert result["admissibility"]["missing_evidence"]
    assert result["grade_distribution"] is None
    assert result["grading_status"] == "skipped"
    assert result["grading_skip_reason"] == "missing_mandatory_evidence"
    assert next(step for step in result["pipeline_steps"] if step["step"] == "decision_strategy")["status"] == "skipped"


def test_inadmissible_without_failed_rule_violates_pipeline_invariant(monkeypatch):
    from mgcs_platform.decision_core.admissibility.engine import AdmissibilityEngine

    monkeypatch.setattr(AdmissibilityEngine, "evaluate", lambda *_: AdmissibilityResult(state=AdmissibilityState.INADMISSIBLE))
    with pytest.raises(ValueError, match="inadmissible assessment has no failed"):
        assess(EXACT_EVIDENCE)


def test_development_rule_logging_is_structured_and_payload_safe(monkeypatch, caplog):
    monkeypatch.setenv("OPENMGCS_DEBUG_RULES", "true")
    caplog.set_level("INFO", logger="mgcs_platform.decision_core.admissibility.engine")
    evidence = deepcopy(EXACT_EVIDENCE)
    evidence[0]["notes"] = "PRIVATE-NOTE-MUST-NOT-BE-LOGGED"
    assess(evidence)
    assert "scenario_id=internal_loadbearing_wall" in caplog.text
    assert "rule_id=R-0020" in caplog.text
    assert "PRIVATE-NOTE-MUST-NOT-BE-LOGGED" not in caplog.text
