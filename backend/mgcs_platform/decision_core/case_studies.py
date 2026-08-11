"""Reproducible scenario-conditioned Bayesian calculations for frozen benchmarks."""

import json
from pathlib import Path
from typing import Any, Dict


CASE_STUDIES_DIR = Path(__file__).parents[2] / "decision_profiles" / "case_studies"


def calculate_scenario_benchmark(case: Dict[str, Any], scenario_id: str) -> Dict[str, Any]:
    """Calculate joint likelihoods, evidence, and posterior from a frozen matrix."""
    scenario = case["scenarios"][scenario_id]
    grades = case["grades"]
    matrix = scenario["likelihood_matrix"]
    joint_likelihoods = {
        grade: _product(matrix[feature_id][grade] for feature_id in case["evidence"])
        for grade in grades
    }
    weighted = {grade: scenario["priors"][grade] * joint_likelihoods[grade] for grade in grades}
    evidence = sum(weighted.values())
    if evidence <= 0:
        raise ValueError(f"Benchmark {case['case_id']} scenario {scenario_id} has zero evidence")
    posterior = {grade: weighted[grade] / evidence for grade in grades}
    dominant_grade = max(posterior, key=posterior.get)
    return {
        "scenario_id": scenario_id,
        "name": scenario["name"],
        "interpretation": scenario["interpretation"],
        "priors": scenario["priors"],
        "likelihood_matrix": matrix,
        "joint_likelihoods": joint_likelihoods,
        "evidence": evidence,
        "posterior": posterior,
        "dominant_grade": dominant_grade,
        "dominant_probability": posterior[dominant_grade],
    }


def load_case_study(case_id: str = "CASE-01") -> Dict[str, Any]:
    """Load a frozen benchmark and attach results calculated from its matrices."""
    files = {"CASE-01": "case_01_precast_panel.json"}
    try:
        path = CASE_STUDIES_DIR / files[case_id]
    except KeyError as exc:
        raise FileNotFoundError(f"Unknown case study: {case_id}") from exc
    with path.open(encoding="utf-8") as handle:
        case = json.load(handle)
    case["calculated_results"] = {
        scenario_id: calculate_scenario_benchmark(case, scenario_id)
        for scenario_id in case["scenarios"]
    }
    return case


def _product(values) -> float:
    result = 1.0
    for value in values:
        result *= value
    return result
