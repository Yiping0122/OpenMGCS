"""
Assessment Pipeline — Step-based, auditable decision workflow.

Pipeline steps:
    1. Evidence Validation
    2. Rule Checking (Admissibility)
    3. Decision Strategy (plugin-based)
    4. Recommendation
    5. Explanation
    6. Confidence Calculation
    7. Audit Log

Each step is independently recordable for Explainable AI.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from .models import (
    AdmissibilityResult,
    AdmissibilityState,
    AssessmentResult,
    AuditRecord,
    ComponentProfile,
    ConfidenceResult,
    DecisionOutput,
    DecisionStrategyConfig,
    EvidenceRecord,
    Explanation,
    PipelineStepName,
    PipelineStepRecord,
    Recommendation,
    ScenarioConfig,
)
from .admissibility.engine import AdmissibilityEngine
from .confidence.calculator import ConfidenceCalculator
from .decision_strategies.base import DecisionStrategy
from .decision_strategies.registry import StrategyRegistry
from .evidence.checker import EvidenceSufficiencyChecker
from .explanation.engine import ExplanationEngine
from .recommendation.engine import RecommendationEngine

logger = logging.getLogger(__name__)


class AssessmentPipeline:
    """
    Orchestrates the complete assessment workflow as a series of
    independently recordable pipeline steps.
    """

    def __init__(self, strategy_config: Optional[DecisionStrategyConfig] = None):
        self.strategy_config = strategy_config or DecisionStrategyConfig()
        self.evidence_checker = EvidenceSufficiencyChecker()
        self.admissibility_engine = AdmissibilityEngine()
        self.recommendation_engine = RecommendationEngine()
        self.explanation_engine = ExplanationEngine()
        self.confidence_calculator = ConfidenceCalculator()
        self.step_records: List[PipelineStepRecord] = []

    def run(
        self,
        assessment_id: str,
        component: ComponentProfile,
        evidence_records: List[EvidenceRecord],
        scenario: ScenarioConfig,
    ) -> AssessmentResult:
        """
        Execute the full pipeline for one component-scenario pair.
        Every step is recorded for audit and explainability.
        """
        self.step_records = []

        # ── Step 1: Evidence Validation ──
        step1 = self._create_step(PipelineStepName.EVIDENCE_VALIDATION, 1)
        is_sufficient, missing_items, evidence_detail = self.evidence_checker.check_sufficiency(
            evidence_records, scenario
        )
        step1.status = "completed"
        step1.output_summary = {"sufficient": is_sufficient, "missing_count": len(missing_items), "detail": evidence_detail}
        self.step_records.append(step1)

        # ── Step 2: Rule Checking ──
        step2 = self._create_step(PipelineStepName.RULE_CHECKING, 2)
        admissibility = self.admissibility_engine.evaluate(evidence_records, scenario)

        # Override if evidence insufficient
        if not is_sufficient:
            admissibility.state = AdmissibilityState.INSUFFICIENT_EVIDENCE
            for item in missing_items:
                if item not in admissibility.missing_evidence:
                    admissibility.missing_evidence.append(item)

        if admissibility.state == AdmissibilityState.INADMISSIBLE and not admissibility.failed_rules:
            raise ValueError("Invariant violation: inadmissible assessment has no failed mandatory or prohibited rule")
        if admissibility.state in (AdmissibilityState.INADMISSIBLE, AdmissibilityState.INSUFFICIENT_EVIDENCE):
            if not admissibility.failed_rules and not admissibility.missing_evidence:
                raise ValueError(f"Invariant violation: {admissibility.state.value} assessment has neither failed rules nor missing evidence")

        step2.status = "completed"
        step2.output_summary = {"state": admissibility.state.value, "passed": len(admissibility.passed_rules), "failed": len(admissibility.failed_rules)}
        self.step_records.append(step2)

        # ── Step 3: Decision Strategy (plugin-based) ──
        step3 = self._create_step(PipelineStepName.DECISION_STRATEGY, 3)
        strategy = self._load_strategy()
        decision_output = strategy.evaluate(component, evidence_records, scenario, admissibility)
        decision_output.assessment_id = assessment_id

        step3.status = "completed"
        step3.output_summary = {
            "strategy": strategy.strategy_id,
            "grade": decision_output.grade_distribution.most_probable_grade.value if decision_output.grade_distribution and decision_output.grade_distribution.most_probable_grade else None,
        }
        self.step_records.append(step3)

        # ── Step 4: Recommendation ──
        step4 = self._create_step(PipelineStepName.RECOMMENDATION, 4)
        recommendation = self.recommendation_engine.recommend(
            component, admissibility, decision_output, scenario, evidence_records
        )
        step4.status = "completed"
        step4.output_summary = {"route": recommendation.route, "intervention": recommendation.intervention_level.value if recommendation.intervention_level else None}
        self.step_records.append(step4)

        # ── Step 5: Explanation ──
        step5 = self._create_step(PipelineStepName.EXPLANATION, 5)
        explanation = self.explanation_engine.explain(
            component, admissibility, decision_output, scenario, evidence_records
        )
        step5.status = "completed"
        step5.output_summary = {"supporting": len(explanation.supporting_factors), "limiting": len(explanation.limiting_factors)}
        self.step_records.append(step5)

        # ── Step 6: Confidence ──
        step6 = self._create_step(PipelineStepName.CONFIDENCE_CALCULATION, 6)
        confidence = self.confidence_calculator.calculate(
            evidence_records, scenario, admissibility, decision_output.grade_distribution
        )
        step6.status = "completed"
        step6.output_summary = {"composite": confidence.composite_index, "decision": confidence.decision.value}
        self.step_records.append(step6)

        # Statuses describe the outcome of each stage, not merely invocation.
        if not is_sufficient:
            step1.status = "completed_with_warning"
        if decision_output.grade_distribution is None:
            step3.status = "skipped"
            step6.status = "limited"

        # ── Step 7: Audit Log ──
        step7 = self._create_step(PipelineStepName.AUDIT_LOG, 7)
        audit = AuditRecord(
            ruleset_version=f"concrete_panel_rules_1.0",
            scenario_version=scenario.metadata.version,
            strategy_id=strategy.strategy_id,
            strategy_version=strategy.strategy_version,
            pipeline_steps=self.step_records,
            executed_at=datetime.now(timezone.utc).isoformat(),
        )
        step7.status = "completed"
        self.step_records.append(step7)

        # Build final result
        return AssessmentResult(
            assessment_id=assessment_id,
            component_id=component.component_id,
            scenario_id=scenario.scenario_id,
            scenario_display_name=scenario.scenario_display_name,
            admissibility=admissibility,
            decision_output=decision_output,
            recommendation=recommendation,
            explanation=explanation,
            confidence=confidence,
            audit=audit,
            pipeline_steps=self.step_records,
            generated_at=datetime.now(timezone.utc).isoformat(),
        )

    def _load_strategy(self) -> DecisionStrategy:
        """Load the configured decision strategy."""
        strategy = StrategyRegistry.get(
            self.strategy_config.strategy_id,
            self.strategy_config.strategy_version,
        )
        if strategy is None:
            logger.warning(f"Strategy {self.strategy_config.strategy_id} not found, falling back to bayesian")
            strategy = StrategyRegistry.get("bayesian")
        return strategy

    def _create_step(self, name: PipelineStepName, order: int) -> PipelineStepRecord:
        return PipelineStepRecord(
            step_name=name,
            step_order=order,
            started_at=datetime.now(timezone.utc),
        )
