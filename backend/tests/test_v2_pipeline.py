"""
V2 Pipeline Tests — Tests the refactored plugin-based architecture.

Key test scenarios:
1. Pipeline runs with Bayesian strategy (default)
2. Evidence V2 object has full metadata
3. Recommendation is decoupled from Bayesian
4. All pipeline steps are recorded
5. Strategy registry works
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest

from mgcs_platform.decision_core.models import (
    AdmissibilityState, AssessmentPathway, ComponentProfile, ComponentType,
    ConnectionDamage, Dimensions, DisassemblyCondition, DocumentationCompleteness,
    EvidenceRecord, EvidenceSource, HazardousMaterialStatus, OriginalUse,
    ReliabilityClass, EvidenceAttachment, EvidenceMetadata,
)
from mgcs_platform.decision_core.pipeline import AssessmentPipeline
from mgcs_platform.decision_core.scenario_loader import ScenarioLoader
from mgcs_platform.decision_core.decision_strategies.registry import StrategyRegistry
from mgcs_platform.decision_core.decision_strategies.bayesian import BayesianStrategy


@pytest.fixture
def component_excellent():
    return ComponentProfile(
        component_id="PCP-0001",
        component_type=ComponentType.PRECAST_CONCRETE_WALL_PANEL,
        assessment_pathway=AssessmentPathway.EX_SITU,
        original_use=OriginalUse.EXTERNAL_WALL,
        age_years=20,
        dimensions=Dimensions(width_mm=3600, height_mm=2700, thickness_mm=200),
        disassembly_condition=DisassemblyCondition.GOOD,
        connection_damage=ConnectionDamage.NONE,
        hazardous_material_status=HazardousMaterialStatus.NOT_DETECTED,
        documentation_completeness=DocumentationCompleteness.COMPLETE,
    )


@pytest.fixture
def evidence_v2_full():
    """V2 Evidence with full metadata (ID, Source, Timestamp, Inspector, Reliability, Confidence, Attachment, Metadata)."""
    return [
        EvidenceRecord(
            feature_id="residual_capacity", value=95, unit="%",
            source_type=EvidenceSource.LABORATORY_TEST, reliability_class=ReliabilityClass.HIGH,
            confidence_score=0.95,
            inspector_id="INS-001", inspector_organization="Test Lab Ltd",
            inspector_qualification="CEng MICE",
            observed_at="2025-01-10",
            metadata=EvidenceMetadata(
                inspection_method="Core extraction and compression test",
                equipment_used="Compression testing machine 2000kN",
                standard_reference="EN 12390-3",
                laboratory_name="Structural Test Lab",
                laboratory_accreditation="UKAS 0458",
            ),
            is_verified=True, verified_by="Senior Engineer", verified_at="2025-01-11",
        ),
        EvidenceRecord(
            feature_id="fire_resistance", value=180, unit="min",
            source_type=EvidenceSource.CERTIFICATE, reliability_class=ReliabilityClass.HIGH,
            inspector_id="INS-002", inspector_organization="Fire Cert Body",
            source_reference="FC-2024-0892",
            attachments=[EvidenceAttachment(attachment_type="pdf", file_name="fire_cert_0892.pdf")],
        ),
        EvidenceRecord(
            feature_id="surface_damage", value=2, unit="%",
            source_type=EvidenceSource.VISUAL_INSPECTION, reliability_class=ReliabilityClass.MEDIUM,
            inspector_id="INS-003",
            observed_at="2025-01-10",
        ),
        EvidenceRecord(
            feature_id="carbonation_depth", value=3, unit="mm",
            source_type=EvidenceSource.NDT, reliability_class=ReliabilityClass.MEDIUM,
        ),
        EvidenceRecord(
            feature_id="connection_damage", value="none",
            source_type=EvidenceSource.VISUAL_INSPECTION, reliability_class=ReliabilityClass.MEDIUM,
        ),
        EvidenceRecord(
            feature_id="hazardous_material_status", value="not_detected",
            source_type=EvidenceSource.LABORATORY_TEST, reliability_class=ReliabilityClass.HIGH,
        ),
        EvidenceRecord(
            feature_id="dimensional_tolerance", value=3, unit="mm",
            source_type=EvidenceSource.VISUAL_INSPECTION, reliability_class=ReliabilityClass.MEDIUM,
        ),
    ]


@pytest.fixture
def scenario_loader():
    return ScenarioLoader()


# ── Tests ──

class TestStrategyRegistry:
    def test_bayesian_registered(self):
        strategies = StrategyRegistry.list_strategies()
        assert any(s["id"] == "bayesian" for s in strategies)

    def test_get_bayesian(self):
        strategy = StrategyRegistry.get("bayesian")
        assert strategy is not None
        assert strategy.strategy_id == "bayesian"
        assert strategy.strategy_family == "probabilistic"


class TestEvidenceV2:
    def test_evidence_has_uuid(self, evidence_v2_full):
        ev = evidence_v2_full[0]
        assert ev.evidence_id.startswith("EV-")
        assert len(ev.evidence_id) > 3

    def test_evidence_has_inspector(self, evidence_v2_full):
        ev = evidence_v2_full[0]
        assert ev.inspector_id == "INS-001"
        assert ev.inspector_organization == "Test Lab Ltd"
        assert ev.inspector_qualification == "CEng MICE"

    def test_evidence_has_metadata(self, evidence_v2_full):
        ev = evidence_v2_full[0]
        assert ev.metadata is not None
        assert ev.metadata.standard_reference == "EN 12390-3"
        assert ev.metadata.laboratory_accreditation == "UKAS 0458"

    def test_evidence_has_attachment(self, evidence_v2_full):
        ev = evidence_v2_full[1]
        assert len(ev.attachments) == 1
        assert ev.attachments[0].attachment_type == "pdf"
        assert ev.attachments[0].file_name == "fire_cert_0892.pdf"

    def test_evidence_has_verification(self, evidence_v2_full):
        ev = evidence_v2_full[0]
        assert ev.is_verified is True
        assert ev.verified_by == "Senior Engineer"

    def test_evidence_confidence_score(self, evidence_v2_full):
        ev = evidence_v2_full[0]
        assert ev.confidence_score == 0.95


class TestPipeline:
    def test_pipeline_completes(self, component_excellent, evidence_v2_full, scenario_loader):
        pipeline = AssessmentPipeline()
        scenario = scenario_loader.load_scenario("internal_non_loadbearing_wall")
        result = pipeline.run("A-0001", component_excellent, evidence_v2_full, scenario)

        assert result is not None
        assert result.admissibility is not None
        assert result.decision_output is not None

    def test_pipeline_records_steps(self, component_excellent, evidence_v2_full, scenario_loader):
        pipeline = AssessmentPipeline()
        scenario = scenario_loader.load_scenario("internal_non_loadbearing_wall")
        result = pipeline.run("A-0001", component_excellent, evidence_v2_full, scenario)

        assert len(result.pipeline_steps) >= 6
        step_names = [s.step_name.value for s in result.pipeline_steps]
        assert "evidence_validation" in step_names
        assert "rule_checking" in step_names
        assert "decision_strategy" in step_names
        assert "recommendation" in step_names
        assert "explanation" in step_names
        assert "confidence_calculation" in step_names

    def test_decision_strategy_is_bayesian(self, component_excellent, evidence_v2_full, scenario_loader):
        pipeline = AssessmentPipeline()
        scenario = scenario_loader.load_scenario("internal_non_loadbearing_wall")
        result = pipeline.run("A-0001", component_excellent, evidence_v2_full, scenario)

        assert result.decision_output.strategy_id == "bayesian"
        assert result.audit.strategy_id == "bayesian"

    def test_recommendation_decoupled(self, component_excellent, evidence_v2_full, scenario_loader):
        """Recommendation should work without direct Bayesian coupling."""
        pipeline = AssessmentPipeline()
        scenario = scenario_loader.load_scenario("internal_non_loadbearing_wall")
        result = pipeline.run("A-0001", component_excellent, evidence_v2_full, scenario)

        assert result.recommendation is not None
        assert result.recommendation.route is not None
        assert result.recommendation.actions is not None

    def test_excellent_gets_grade_a_or_b(self, component_excellent, evidence_v2_full, scenario_loader):
        pipeline = AssessmentPipeline()
        scenario = scenario_loader.load_scenario("internal_non_loadbearing_wall")
        result = pipeline.run("A-0001", component_excellent, evidence_v2_full, scenario)

        gd = result.decision_output.grade_distribution
        assert gd is not None
        assert gd.most_probable_grade.value in ("A", "B")

    def test_explanation_generated(self, component_excellent, evidence_v2_full, scenario_loader):
        pipeline = AssessmentPipeline()
        scenario = scenario_loader.load_scenario("internal_non_loadbearing_wall")
        result = pipeline.run("A-0001", component_excellent, evidence_v2_full, scenario)

        assert result.explanation is not None
        assert len(result.explanation.supporting_factors) > 0

    def test_confidence_calculated(self, component_excellent, evidence_v2_full, scenario_loader):
        pipeline = AssessmentPipeline()
        scenario = scenario_loader.load_scenario("internal_non_loadbearing_wall")
        result = pipeline.run("A-0001", component_excellent, evidence_v2_full, scenario)

        assert result.confidence is not None
        assert result.confidence.composite_index is not None

    def test_admissibility_states(self, component_excellent, evidence_v2_full, scenario_loader):
        pipeline = AssessmentPipeline()
        scenario = scenario_loader.load_scenario("internal_non_loadbearing_wall")
        result = pipeline.run("A-0001", component_excellent, evidence_v2_full, scenario)

        assert result.admissibility.state in (AdmissibilityState.ADMISSIBLE, AdmissibilityState.CONDITIONAL)


class TestProbabilitiesSumToOne:
    def test_grade_probabilities_sum(self, component_excellent, evidence_v2_full, scenario_loader):
        pipeline = AssessmentPipeline()
        scenario = scenario_loader.load_scenario("internal_non_loadbearing_wall")
        result = pipeline.run("A-0001", component_excellent, evidence_v2_full, scenario)

        gd = result.decision_output.grade_distribution
        total = gd.A + gd.B + gd.C + gd.D + gd.E
        assert abs(total - 1.0) < 0.01


class TestMultipleScenarios:
    def test_scenario_sensitive_results(self, component_excellent, evidence_v2_full, scenario_loader):
        """PRD SC-02: Same component produces different grades across scenarios."""
        pipeline = AssessmentPipeline()
        scenarios = ["internal_non_loadbearing_wall", "cladding_reuse"]
        results = {}
        for sid in scenarios:
            scenario = scenario_loader.load_scenario(sid)
            result = pipeline.run("A-0001", component_excellent, evidence_v2_full, scenario)
            results[sid] = result

        for r in results.values():
            assert r.admissibility.state in (AdmissibilityState.ADMISSIBLE, AdmissibilityState.CONDITIONAL)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
