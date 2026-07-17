"""
Bayesian Decision Strategy (V1 default)

Scenario-aware probabilistic grading based on the MGCS case structure.
Uses a naive Bayes classifier with grade-conditional feature likelihoods.

This is a DecisionStrategy plugin — the Pipeline calls it through the
abstract interface, not directly.
"""

from __future__ import annotations

import logging
import math
import time
from typing import Any, Dict, List, Optional

from ..models import (
    AdmissibilityResult,
    AdmissibilityState,
    ComponentProfile,
    DecisionOutput,
    EvidenceRecord,
    FeatureContribution,
    Grade,
    GradeDistribution,
    ScenarioConfig,
)
from .base import DecisionStrategy

logger = logging.getLogger(__name__)


# ── Default likelihood parameters (MGCS manuscript / research demo) ──

DEFAULT_PRIORS = {
    "same_use_external_wall": {"A": 0.05, "B": 0.15, "C": 0.35, "D": 0.30, "E": 0.15},
    "internal_loadbearing_wall": {"A": 0.08, "B": 0.25, "C": 0.35, "D": 0.22, "E": 0.10},
    "internal_non_loadbearing_wall": {"A": 0.15, "B": 0.35, "C": 0.30, "D": 0.15, "E": 0.05},
    "cladding_reuse": {"A": 0.20, "B": 0.35, "C": 0.25, "D": 0.15, "E": 0.05},
}

FEATURE_LIKELIHOODS = {
    "residual_capacity": {
        "A": {"mean": 95, "std": 5}, "B": {"mean": 80, "std": 8},
        "C": {"mean": 65, "std": 10}, "D": {"mean": 50, "std": 12},
        "E": {"mean": 35, "std": 15},
    },
    "carbonation_depth": {
        "A": {"mean": 3, "std": 2}, "B": {"mean": 8, "std": 4},
        "C": {"mean": 15, "std": 6}, "D": {"mean": 25, "std": 8},
        "E": {"mean": 40, "std": 12},
    },
    "fire_resistance": {
        "A": {"mean": 180, "std": 30}, "B": {"mean": 120, "std": 25},
        "C": {"mean": 90, "std": 20}, "D": {"mean": 60, "std": 20},
        "E": {"mean": 30, "std": 15},
    },
    "surface_damage": {
        "A": {"mean": 2, "std": 2}, "B": {"mean": 8, "std": 4},
        "C": {"mean": 18, "std": 6}, "D": {"mean": 35, "std": 10},
        "E": {"mean": 60, "std": 15},
    },
    "thermal_performance": {
        "A": {"mean": 0.20, "std": 0.05}, "B": {"mean": 0.28, "std": 0.06},
        "C": {"mean": 0.38, "std": 0.08}, "D": {"mean": 0.52, "std": 0.10},
        "E": {"mean": 0.70, "std": 0.15},
    },
}

ORDINAL_LIKELIHOODS = {
    "connection_damage": {
        "none": {"A": 0.40, "B": 0.30, "C": 0.15, "D": 0.10, "E": 0.05},
        "minor": {"A": 0.10, "B": 0.35, "C": 0.30, "D": 0.15, "E": 0.10},
        "moderate": {"A": 0.02, "B": 0.10, "C": 0.30, "D": 0.35, "E": 0.23},
        "severe": {"A": 0.00, "B": 0.02, "C": 0.08, "D": 0.30, "E": 0.60},
    },
    "disassembly_condition": {
        "good": {"A": 0.45, "B": 0.30, "C": 0.15, "D": 0.07, "E": 0.03},
        "fair": {"A": 0.08, "B": 0.30, "C": 0.35, "D": 0.18, "E": 0.09},
        "poor": {"A": 0.01, "B": 0.05, "C": 0.20, "D": 0.40, "E": 0.34},
        "unknown": {"A": 0.05, "B": 0.15, "C": 0.25, "D": 0.30, "E": 0.25},
    },
}

FEATURE_WEIGHTS = {
    "residual_capacity": 1.0, "fire_resistance": 1.0,
    "hazardous_material_status": 1.0, "surface_damage": 0.8,
    "carbonation_depth": 0.6, "connection_damage": 0.7,
    "thermal_performance": 0.5, "disassembly_condition": 0.5,
}


def _gaussian_pdf(x: float, mean: float, std: float) -> float:
    if std <= 0:
        std = 0.01
    exponent = -0.5 * ((x - mean) / std) ** 2
    return math.exp(exponent)


class BayesianStrategy(DecisionStrategy):
    """
    Bayesian A–E grading strategy.
    V1 default. Implements DecisionStrategy interface.
    """

    strategy_id = "bayesian"
    strategy_version = "1.0.0"
    strategy_family = "probabilistic"

    def __init__(
        self,
        priors: Optional[Dict[str, Dict[str, float]]] = None,
        feature_likelihoods: Optional[Dict] = None,
        ordinal_likelihoods: Optional[Dict] = None,
    ):
        self.priors = priors or DEFAULT_PRIORS
        self.feature_likelihoods = feature_likelihoods or FEATURE_LIKELIHOODS
        self.ordinal_likelihoods = ordinal_likelihoods or ORDINAL_LIKELIHOODS

    def validate_parameters(self, parameters: Dict[str, Any]) -> bool:
        return True  # Bayesian accepts all parameters (uses defaults if missing)

    def evaluate(
        self,
        component: ComponentProfile,
        evidence_records: List[EvidenceRecord],
        scenario: ScenarioConfig,
        admissibility: AdmissibilityResult,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> DecisionOutput:
        """Execute Bayesian grading through the standard interface."""
        start_time = time.time()

        # Only grade admissible or conditional scenarios
        if admissibility.state not in (
            AdmissibilityState.ADMISSIBLE,
            AdmissibilityState.CONDITIONAL,
        ):
            return DecisionOutput(
                assessment_id="",
                component_id=component.component_id,
                scenario_id=scenario.scenario_id,
                strategy_id=self.strategy_id,
                strategy_version=self.strategy_version,
                admissibility=admissibility,
                execution_time_ms=0,
            )

        # Get priors
        priors = self.priors.get(scenario.scenario_id, self.priors["internal_non_loadbearing_wall"])

        # Build evidence lookup
        evidence_by_feature: Dict[str, Any] = {}
        for ev in evidence_records:
            if not ev.is_missing and ev.value is not None:
                evidence_by_feature[ev.feature_id] = self._resolve_value(ev.value)

        # Compute posterior
        grades = ["A", "B", "C", "D", "E"]
        log_posteriors = {g: math.log(priors.get(g, 0.2)) for g in grades}
        feature_contributions: List[Dict] = []

        # Numeric features
        for feature_id, likelihood_params in self.feature_likelihoods.items():
            if feature_id not in evidence_by_feature:
                continue
            try:
                value = float(evidence_by_feature[feature_id])
            except (ValueError, TypeError):
                continue
            for grade in grades:
                params = likelihood_params.get(grade, {"mean": 0, "std": 10})
                likelihood = _gaussian_pdf(value, params["mean"], params["std"])
                log_posteriors[grade] += math.log(max(likelihood, 1e-300))

            weight = FEATURE_WEIGHTS.get(feature_id, 0.5)
            grade_probs = {g: _gaussian_pdf(value, likelihood_params[g]["mean"], likelihood_params[g]["std"]) for g in grades}
            best = max(grade_probs, key=grade_probs.get)
            contrib_type = "supporting" if best <= "B" else "limiting" if min(grade_probs, key=grade_probs.get) >= "D" else "neutral"
            feature_contributions.append({"feature_id": feature_id, "type": contrib_type, "magnitude": weight})

        # Ordinal features
        for feature_id, likelihood_table in self.ordinal_likelihoods.items():
            value = evidence_by_feature.get(feature_id)
            if value is None:
                continue
            value_str = str(value).lower().strip()
            grade_probs = likelihood_table.get(value_str)
            if grade_probs is None:
                continue
            for grade in grades:
                p = grade_probs.get(grade, 0.2)
                log_posteriors[grade] += math.log(max(p, 1e-300))
            weight = FEATURE_WEIGHTS.get(feature_id, 0.5)
            best = max(grade_probs, key=grade_probs.get)
            contrib_type = "supporting" if best <= "B" else "limiting"
            feature_contributions.append({"feature_id": feature_id, "type": contrib_type, "magnitude": weight})

        # Normalize
        max_log = max(log_posteriors.values())
        exp_shifted = {g: math.exp(lp - max_log) for g, lp in log_posteriors.items()}
        total = sum(exp_shifted.values())
        probabilities = {g: exp_shifted[g] / total for g in grades} if total > 0 else {g: 0.2 for g in grades}

        gd = GradeDistribution(
            A=round(probabilities["A"], 4), B=round(probabilities["B"], 4),
            C=round(probabilities["C"], 4), D=round(probabilities["D"], 4),
            E=round(probabilities["E"], 4),
        )

        # Credible interval
        sorted_grades = sorted(probabilities.items(), key=lambda x: -x[1])
        cumulative = 0
        credible_interval = []
        for g, p in sorted_grades:
            credible_interval.append(g)
            cumulative += p
            if cumulative >= 0.95:
                break

        execution_time = int((time.time() - start_time) * 1000)

        return DecisionOutput(
            assessment_id="",
            component_id=component.component_id,
            scenario_id=scenario.scenario_id,
            strategy_id=self.strategy_id,
            strategy_version=self.strategy_version,
            admissibility=admissibility,
            grade_distribution=gd,
            uncertainty={
                "uncertainty_type": "posterior_distribution",
                "grade_interval_95": credible_interval,
                "qualitative_descriptor": "well_concentrated" if gd.probability_margin > 0.3 else "moderate" if gd.probability_margin > 0.15 else "diffuse",
            },
            diagnostics={"feature_contributions": feature_contributions, "priors_used": priors, "features_evaluated": list(evidence_by_feature.keys())},
            assumptions=[
                {"assumption": "Feature independence (naive Bayes)", "impact": "May overstate confidence with correlated features"},
                {"assumption": "Gaussian likelihoods for numeric features", "impact": "Approximates continuous measurements"},
            ],
            execution_time_ms=execution_time,
        )

    def _resolve_value(self, value: Any) -> Any:
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value)
            except (ValueError, TypeError):
                return value.lower().strip()
        return value
