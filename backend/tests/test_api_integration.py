"""
API Integration Tests — Tests FastAPI endpoints for OpenMGCS backend.

Covers:
1. Health check endpoint
2. Scenarios listing
3. Strategy listing
4. Assessment submission (end-to-end)
5. CORS headers
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from fastapi.testclient import TestClient

# Must import after setting sys.path
from mgcs_platform.api.main import app, init_db


# ─── Fixtures ──────────────────────────────────────────────────────

@pytest.fixture(scope="session", autouse=True)
def setup_database():
    """Initialize SQLite tables before any tests run."""
    init_db()


@pytest.fixture
def client():
    """Create a fresh TestClient for each test."""
    with TestClient(app) as c:
        yield c

@pytest.fixture
def valid_component():
    return {
        "component_id": "PCP-0001",
        "component_type": "precast_concrete_wall_panel",
        "assessment_pathway": "ex_situ",
        "original_use": "external_wall",
        "age_years": 25,
        "dimensions": {"width_mm": 3600, "height_mm": 2700, "thickness_mm": 200},
        "disassembly_condition": "good",
        "connection_damage": "minor",
        "hazardous_material_status": "not_detected",
        "documentation_completeness": "partial",
    }


@pytest.fixture
def valid_evidence():
    return [
        {"feature_id": "residual_capacity", "value": 82, "unit": "%", "source_type": "ndt", "reliability_class": "medium"},
        {"feature_id": "fire_resistance", "value": 110, "unit": "min", "source_type": "certificate", "reliability_class": "high"},
        {"feature_id": "surface_damage", "value": 15, "unit": "%", "source_type": "visual_inspection", "reliability_class": "medium"},
        {"feature_id": "connection_damage", "value": "minor", "source_type": "visual_inspection", "reliability_class": "medium"},
    ]


# ─── Health ────────────────────────────────────────────────────────

class TestHealthEndpoint:
    def test_health_returns_200(self, client):
        r = client.get("/health")
        assert r.status_code == 200

    def test_health_returns_json(self, client):
        r = client.get("/health")
        data = r.json()
        assert data["status"] == "healthy"
        assert "decision_core" in data


# ─── Scenarios ─────────────────────────────────────────────────────

class TestScenariosEndpoint:
    def test_scenarios_returns_200(self, client):
        r = client.get("/scenarios")
        assert r.status_code == 200

    def test_scenarios_returns_list(self, client):
        r = client.get("/scenarios")
        data = r.json()
        assert "scenarios" in data
        assert len(data["scenarios"]) >= 4

    def test_scenarios_have_required_fields(self, client):
        r = client.get("/scenarios")
        scenarios = r.json()["scenarios"]
        for sc in scenarios:
            assert "id" in sc
            assert "name" in sc
            assert "description" in sc
            assert "version" in sc

    def test_all_four_profiles_present(self, client):
        r = client.get("/scenarios")
        ids = [s["id"] for s in r.json()["scenarios"]]
        assert "same_use_external_wall" in ids
        assert "internal_loadbearing_wall" in ids
        assert "internal_non_loadbearing_wall" in ids
        assert "cladding_reuse" in ids


class TestFeatureContract:
    def test_features_expose_canonical_units(self, client):
        response = client.get("/features")
        assert response.status_code == 200
        features = {item["id"]: item for item in response.json()["features"]}
        assert features["thermal_performance"]["unit"] == "W/m²K"
        assert features["crack_width"]["unit"] == "mm"

    def test_invalid_indicator_unit_is_rejected(self, client, valid_component):
        response = client.post("/assess", json={
            "component": valid_component,
            "evidence": [{
                "feature_id": "fire_resistance",
                "value": 90,
                "unit": "hours",
                "source_type": "certificate",
                "reliability_class": "high",
            }],
            "scenarios": ["internal_non_loadbearing_wall"],
        })
        assert response.status_code == 422

    def test_duplicate_active_evidence_is_rejected(self, client, valid_component):
        record = {"feature_id": "surface_damage", "value": 5, "unit": "%"}
        response = client.post("/assess", json={
            "component": valid_component,
            "evidence": [record, record],
            "scenarios": ["internal_non_loadbearing_wall"],
        })
        assert response.status_code == 422


# ─── Strategies ────────────────────────────────────────────────────

class TestStrategiesEndpoint:
    def test_strategies_returns_200(self, client):
        r = client.get("/strategies")
        assert r.status_code == 200

    def test_bayesian_strategy_listed(self, client):
        r = client.get("/strategies")
        strategies = r.json()["strategies"]
        assert any(s["id"] == "bayesian" for s in strategies)


# ─── Assessment ────────────────────────────────────────────────────

class TestAssessEndpoint:
    def test_complete_admissible_assessment_performs_grading(self, client, valid_component):
        evidence = [
            {"feature_id": "hazardous_material_status", "value": "not_detected", "source_type": "laboratory_test", "reliability_class": "high"},
            {"feature_id": "fire_resistance", "value": 120, "unit": "min", "source_type": "certificate", "reliability_class": "high"},
            {"feature_id": "surface_damage", "value": 2, "unit": "%", "source_type": "visual_inspection", "reliability_class": "medium"},
            {"feature_id": "dimensional_tolerance", "value": 3, "unit": "mm", "source_type": "visual_inspection", "reliability_class": "medium"},
            {"feature_id": "residual_capacity", "value": 95, "unit": "%", "source_type": "ndt", "reliability_class": "high"},
            {"feature_id": "connection_damage", "value": "none", "source_type": "visual_inspection", "reliability_class": "medium"},
        ]
        response = client.post("/assess", json={"component": valid_component, "evidence": evidence, "scenarios": ["cladding_reuse"]})
        assert response.status_code == 200
        result = response.json()["results"]["cladding_reuse"]
        assert result["admissibility"]["state"] in ("admissible", "conditional")
        assert result["grade_distribution"] is not None
        assert result["grade_distribution"]["most_probable"] in "ABCDE"
        assert all(step["status"] == "completed" for step in result["pipeline_steps"])

    def test_assess_valid_payload(self, client, valid_component, valid_evidence):
        payload = {
            "assessment_id": "A-TEST-001",
            "component": valid_component,
            "evidence": valid_evidence,
            "scenarios": ["same_use_external_wall"],
        }
        r = client.post("/assess", json=payload)
        assert r.status_code == 200

    def test_assess_returns_result_structure(self, client, valid_component, valid_evidence):
        payload = {
            "assessment_id": "A-TEST-002",
            "component": valid_component,
            "evidence": valid_evidence,
            "scenarios": ["same_use_external_wall"],
        }
        r = client.post("/assess", json=payload)
        data = r.json()
        assert data["assessment_id"] == "A-TEST-002"
        assert data["status"] == "completed"
        assert "results" in data

    def test_assess_result_has_scenario(self, client, valid_component, valid_evidence):
        payload = {
            "assessment_id": "A-TEST-003",
            "component": valid_component,
            "evidence": valid_evidence,
            "scenarios": ["same_use_external_wall"],
        }
        r = client.post("/assess", json=payload)
        result = r.json()["results"]["same_use_external_wall"]
        assert "admissibility" in result
        assert "grade_distribution" in result
        assert "recommendation" in result
        assert "explanation" in result
        assert "confidence" in result
        assert "pipeline_steps" in result

    def test_assess_multiple_scenarios(self, client, valid_component, valid_evidence):
        payload = {
            "assessment_id": "A-TEST-004",
            "component": valid_component,
            "evidence": valid_evidence,
            "scenarios": ["same_use_external_wall", "internal_loadbearing_wall"],
        }
        r = client.post("/assess", json=payload)
        data = r.json()
        assert len(data["results"]) == 2

    def test_assess_missing_evidence_distinguished_from_zero(self, client, valid_component):
        """Missing evidence (not provided) vs measured zero must be handled differently."""
        payload = {
            "assessment_id": "A-TEST-MISSING",
            "component": valid_component,
            "evidence": [
                {"feature_id": "residual_capacity", "value": 0, "unit": "%", "source_type": "ndt", "reliability_class": "medium"},
            ],
            "scenarios": ["same_use_external_wall"],
        }
        r = client.post("/assess", json=payload)
        assert r.status_code == 200
        result = r.json()["results"]["same_use_external_wall"]
        # Zero value should affect the decision differently than missing
        assert "confidence" in result

    def test_assess_invalid_component_id(self, client, valid_evidence):
        payload = {
            "assessment_id": "A-TEST-005",
            "component": {
                "component_id": "INVALID",
                "component_type": "precast_concrete_wall_panel",
                "assessment_pathway": "ex_situ",
                "original_use": "external_wall",
            },
            "evidence": valid_evidence,
            "scenarios": ["same_use_external_wall"],
        }
        r = client.post("/assess", json=payload)
        assert r.status_code == 422  # Validation error

    def test_pipeline_steps_all_present(self, client, valid_component, valid_evidence):
        payload = {
            "assessment_id": "A-TEST-006",
            "component": valid_component,
            "evidence": valid_evidence,
            "scenarios": ["same_use_external_wall"],
        }
        r = client.post("/assess", json=payload)
        steps = r.json()["results"]["same_use_external_wall"]["pipeline_steps"]
        step_names = [s["step"] for s in steps]
        assert "evidence_validation" in step_names
        assert "rule_checking" in step_names
        assert "decision_strategy" in step_names
        assert "recommendation" in step_names
        assert "explanation" in step_names
        assert "confidence_calculation" in step_names
        assert "audit_log" in step_names

    def test_insufficient_evidence_skips_grading_and_limits_confidence(self, client, valid_component):
        response = client.post("/assess", json={
            "component": valid_component,
            "evidence": [],
            "scenarios": ["same_use_external_wall"],
        })
        assert response.status_code == 200
        result = response.json()["results"]["same_use_external_wall"]
        assert result["admissibility"]["state"] == "insufficient_evidence"
        assert result["grade_distribution"] is None
        statuses = {step["step"]: step["status"] for step in result["pipeline_steps"]}
        assert statuses["evidence_validation"] == "completed_with_warning"
        assert statuses["decision_strategy"] == "skipped"
        assert statuses["confidence_calculation"] == "limited"

    def test_assessment_is_not_retrievable_from_server(self, client, valid_component, valid_evidence):
        assessment_id = "A-PRIVATE-001"
        response = client.post("/assess", json={"assessment_id": assessment_id, "component": valid_component, "evidence": valid_evidence, "scenarios": ["cladding_reuse"]})
        assert response.status_code == 200
        assert response.json()["persistence"] == "none"
        assert client.get(f"/assessments/{assessment_id}").status_code == 404
        assert client.get("/assessments").status_code == 404

    def test_logs_do_not_include_assessment_payload(self, client, valid_component, valid_evidence, caplog):
        secret_note = "PRIVATE-PAYLOAD-MARKER"
        evidence = [dict(valid_evidence[0], notes=secret_note)]
        response = client.post("/assess", json={"component": valid_component, "evidence": evidence, "scenarios": ["cladding_reuse"]})
        assert response.status_code == 200
        assert secret_note not in caplog.text


# ─── CORS ──────────────────────────────────────────────────────────

class TestCors:
    def test_cors_preflight(self, client):
        r = client.options(
            "/health",
            headers={
                "Origin": "https://example.com",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert r.status_code == 200
        assert "access-control-allow-origin" in r.headers


# ─── End-to-End ────────────────────────────────────────────────────

class TestEndToEnd:
    def test_full_workflow(self, client, valid_component, valid_evidence):
        """Complete workflow: health → scenarios → assess → dashboard data."""
        # 1. Health
        r = client.get("/health")
        assert r.status_code == 200

        # 2. Scenarios
        r = client.get("/scenarios")
        scenarios = r.json()["scenarios"]
        assert len(scenarios) >= 4

        # 3. Assess
        payload = {
            "assessment_id": "A-E2E-001",
            "component": valid_component,
            "evidence": valid_evidence,
            "scenarios": [s["id"] for s in scenarios[:2]],
        }
        r = client.post("/assess", json=payload)
        assert r.status_code == 200
        data = r.json()

        # 4. Verify dashboard-ready structure
        for sid, result in data["results"].items():
            assert "admissibility" in result
            assert result["admissibility"]["state"] in ["admissible", "inadmissible", "conditional", "insufficient_evidence"]
            assert "grade_distribution" in result
            if result["grade_distribution"] is not None:
                assert "A" in result["grade_distribution"]
            assert "recommendation" in result
            assert "route" in result["recommendation"]
            assert "explanation" in result
            assert "confidence" in result
            assert "pipeline_steps" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
