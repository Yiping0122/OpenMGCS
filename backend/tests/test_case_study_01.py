"""Frozen benchmark tests for Case 01 scenario-sensitive grading."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent))

from mgcs_platform.api.main import app
from mgcs_platform.decision_core.case_studies import load_case_study


@pytest.fixture(scope="module")
def case():
    return load_case_study("CASE-01")


def test_u1_frozen_calculation(case):
    result = case["calculated_results"]["U1"]
    assert result["joint_likelihoods"] == pytest.approx({"A": 0.0012096, "B": 0.038016, "C": 0.00588, "D": 0.00009, "E": 0.0})
    assert result["evidence"] == pytest.approx(0.01146744)
    assert result["dominant_grade"] == "B"
    assert result["posterior"]["B"] == pytest.approx(0.82878, abs=1e-5)
    assert result["posterior"] == pytest.approx(case["scenarios"]["U1"]["expected_posterior"])
    assert sum(result["posterior"].values()) == pytest.approx(1.0)


def test_u2_frozen_calculation(case):
    result = case["calculated_results"]["U2"]
    assert result["joint_likelihoods"] == pytest.approx({"A": 0.063, "B": 0.1323, "C": 0.14112, "D": 0.0144, "E": 0.00008})
    assert result["evidence"] == pytest.approx(0.103054)
    assert result["dominant_grade"] == "C"
    assert result["posterior"]["C"] == pytest.approx(0.6847, abs=2e-4)
    assert result["posterior"] == pytest.approx(case["scenarios"]["U2"]["expected_posterior"])
    assert sum(result["posterior"].values()) == pytest.approx(1.0)


def test_case_api_returns_calculated_benchmark():
    with TestClient(app) as client:
        response = client.get("/case-studies/CASE-01")
    assert response.status_code == 200
    payload = response.json()
    assert payload["evidence"]["F1"]["value"] == 82
    assert payload["calculated_results"]["U1"]["dominant_grade"] == "B"
    assert payload["calculated_results"]["U2"]["dominant_grade"] == "C"


def test_unknown_case_returns_404():
    with TestClient(app) as client:
        response = client.get("/case-studies/CASE-99")
    assert response.status_code == 404
