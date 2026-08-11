"""
OpenMGCS Canonical Data Models (V2.0.0)

Defines the contract between frontend, stateless API, and decision strategies.
All models use Pydantic v2 for validation and serialization.

Key changes from V1:
- EvidenceRecord: Now a first-class object with full metadata
- PipelineStepRecord: Every pipeline step is independently auditable
- DecisionStrategyConfig: Strategy selection is configuration-driven
- DecisionOutput: Decoupled from any specific strategy implementation
"""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field, model_validator

from .feature_catalog import FEATURE_CATALOG, UNIT_ALIASES


# ─────────────────────────── Enums ───────────────────────────

class AssessmentPathway(str, Enum):
    IN_SITU = "in_situ"
    EX_SITU = "ex_situ"


class OriginalUse(str, Enum):
    EXTERNAL_WALL = "external_wall"
    INTERNAL_LOADBEARING_WALL = "internal_loadbearing_wall"
    INTERNAL_NON_LOADBEARING_WALL = "internal_non_loadbearing_wall"
    CLADDING = "cladding"


class ComponentType(str, Enum):
    PRECAST_CONCRETE_WALL_PANEL = "precast_concrete_wall_panel"


class DisassemblyCondition(str, Enum):
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    UNKNOWN = "unknown"


class ConnectionDamage(str, Enum):
    NONE = "none"
    MINOR = "minor"
    MODERATE = "moderate"
    SEVERE = "severe"


class HazardousMaterialStatus(str, Enum):
    NOT_DETECTED = "not_detected"
    DETECTED = "detected"
    UNKNOWN = "unknown"


class DocumentationCompleteness(str, Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    MINIMAL = "minimal"
    NONE = "none"


class EvidenceSource(str, Enum):
    VISUAL_INSPECTION = "visual_inspection"
    NDT = "ndt"
    LABORATORY_TEST = "laboratory_test"
    CERTIFICATE = "certificate"
    MAINTENANCE_RECORD = "maintenance_record"
    INFERRED = "inferred"
    USER_ESTIMATE = "user_estimate"
    MANUFACTURER_INFO = "manufacturer_info"
    DIGITAL_PASSPORT = "digital_passport"
    IMAGE_ANALYSIS = "image_analysis"
    UNKNOWN = "unknown"


class ReliabilityClass(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


class AdmissibilityState(str, Enum):
    ADMISSIBLE = "admissible"
    CONDITIONAL = "conditional"
    INADMISSIBLE = "inadmissible"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class Grade(str, Enum):
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    E = "E"


class InterventionLevel(str, Enum):
    NONE = "none"
    MINOR = "minor"
    GENERAL = "general"
    MAJOR = "major"
    EXCLUDED = "excluded"


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


class ReuseRoute(str, Enum):
    DIRECT_REUSE = "direct_reuse"
    REUSE_AFTER_MINOR = "reuse_after_minor_intervention"
    REUSE_AFTER_GENERAL = "reuse_after_general_intervention"
    REUSE_AFTER_MAJOR = "reuse_after_major_intervention"
    ALTERNATIVE_USE = "alternative_lower_demand_use"
    RECYCLING_FALLBACK = "recycling_fallback"


class PipelineStepName(str, Enum):
    EVIDENCE_VALIDATION = "evidence_validation"
    RULE_CHECKING = "rule_checking"
    DECISION_STRATEGY = "decision_strategy"
    RECOMMENDATION = "recommendation"
    EXPLANATION = "explanation"
    CONFIDENCE_CALCULATION = "confidence_calculation"
    AUDIT_LOG = "audit_log"


# ─────────────────────────── Component ───────────────────────────

class Dimensions(BaseModel):
    width_mm: Optional[float] = None
    height_mm: Optional[float] = None
    thickness_mm: Optional[float] = None
    area_m2: Optional[float] = None
    volume_m3: Optional[float] = None


class Provenance(BaseModel):
    building_id: Optional[str] = None
    source_project: Optional[str] = None
    demolition_contractor: Optional[str] = None
    storage_location: Optional[str] = None
    date_of_removal: Optional[str] = None


class ComponentProfile(BaseModel):
    """Identity, type, geometry, condition and provenance of a building component."""
    component_id: str = Field(..., pattern=r"^[A-Z]{2,4}-[0-9]{4,}$")
    component_type: ComponentType = ComponentType.PRECAST_CONCRETE_WALL_PANEL
    assessment_pathway: AssessmentPathway
    original_use: OriginalUse
    age_years: Optional[float] = Field(None, ge=0, le=200)
    dimensions: Dimensions = Field(default_factory=Dimensions)
    material_specification: Optional[str] = None
    service_context: Optional[str] = None
    exposure_class: Optional[str] = None
    disassembly_condition: Optional[DisassemblyCondition] = None
    connection_damage: Optional[ConnectionDamage] = None
    hazardous_material_status: Optional[HazardousMaterialStatus] = None
    documentation_completeness: Optional[DocumentationCompleteness] = None
    component_image_references: List[str] = Field(default_factory=list)
    provenance: Provenance = Field(default_factory=Provenance)
    current_location: Optional[str] = None
    service_history_available: Optional[bool] = None

    schema_version: str = "2.0.0"
    created_at: Optional[datetime] = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: Optional[datetime] = None


# ─────────────────────────── Evidence (V2 Upgrade) ───────────────────────────

class Uncertainty(BaseModel):
    uncertainty_type: Optional[Literal["absolute_range", "relative_range", "standard_deviation", "confidence_interval", "qualitative"]] = None
    lower_bound: Optional[float] = None
    upper_bound: Optional[float] = None
    confidence_level: Optional[float] = Field(None, ge=0, le=1)
    qualitative_descriptor: Optional[str] = None


class EvidenceAttachment(BaseModel):
    """Attachment metadata for evidence (image, PDF, IFC, etc.)."""
    attachment_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    attachment_type: Literal["image", "pdf", "ifc", "document", "spreadsheet", "digital_passport", "other"] = "other"
    file_name: Optional[str] = None
    file_url: Optional[str] = None
    file_size_bytes: Optional[int] = None
    mime_type: Optional[str] = None
    description: Optional[str] = None


class EvidenceMetadata(BaseModel):
    """Extended metadata for evidence traceability."""
    inspection_method: Optional[str] = None
    equipment_used: Optional[str] = None
    environmental_conditions: Optional[str] = None
    calibration_date: Optional[str] = None
    standard_reference: Optional[str] = None
    laboratory_name: Optional[str] = None
    laboratory_accreditation: Optional[str] = None
    chain_of_custody: Optional[str] = None
    additional_notes: Optional[str] = None


class EvidenceRecord(BaseModel):
    """
    V2: First-class evidence object with full metadata.

    Capable of accommodating:
    - Visual inspection records
    - Laboratory test reports
    - NDT results
    - Digital product passports
    - Image analysis outputs
    - IFC-derived properties
    """
    # Core identification
    evidence_id: str = Field(default_factory=lambda: f"EV-{str(uuid.uuid4())[:8].upper()}")
    assessment_id: Optional[str] = None
    component_id: Optional[str] = None
    project_id: Optional[str] = None

    # Feature observation
    feature_id: str
    feature_display_name: Optional[str] = None
    value: Union[float, str, bool, None] = None
    unit: Optional[str] = None
    value_type: Optional[Literal["numeric", "ordinal", "categorical", "boolean", "datetime"]] = None

    # Source and provenance (V2 upgrade)
    source_type: EvidenceSource = EvidenceSource.UNKNOWN
    source_reference: Optional[str] = None
    provided_by: Optional[str] = None
    inspector_id: Optional[str] = None
    inspector_organization: Optional[str] = None
    inspector_qualification: Optional[str] = None

    # Reliability and confidence
    reliability_class: ReliabilityClass = ReliabilityClass.UNKNOWN
    confidence_score: Optional[float] = Field(None, ge=0, le=1)
    uncertainty: Optional[Uncertainty] = None

    # Temporal tracking
    observed_at: Optional[str] = None
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    valid_until: Optional[str] = None

    # Attachments (V2 upgrade — supports images, PDFs, IFC, digital passports)
    attachments: List[EvidenceAttachment] = Field(default_factory=list)

    # Extended metadata (V2 upgrade)
    metadata: Optional[EvidenceMetadata] = None

    # State flags
    is_estimated: bool = False
    is_missing: bool = False
    is_verified: bool = False
    verified_by: Optional[str] = None
    verified_at: Optional[str] = None

    # Notes
    notes: Optional[str] = None

    schema_version: str = "2.0.0"

    @model_validator(mode="after")
    def validate_indicator_contract(self):
        definition = FEATURE_CATALOG.get(self.feature_id)
        if definition is None or self.is_missing or self.value is None:
            return self
        expected_unit = definition.get("unit")
        supplied_unit = UNIT_ALIASES.get(self.unit, self.unit)
        if supplied_unit != expected_unit:
            raise ValueError(
                f"{self.feature_id} must use unit {expected_unit!r}; received {self.unit!r}"
            )
        if definition["value_type"] == "numeric":
            if isinstance(self.value, bool):
                raise ValueError(f"{self.feature_id} must be numeric")
            try:
                numeric_value = float(self.value)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{self.feature_id} must be numeric") from exc
            minimum = definition.get("minimum")
            maximum = definition.get("maximum")
            if minimum is not None and numeric_value < minimum:
                raise ValueError(f"{self.feature_id} must be at least {minimum} {expected_unit}")
            if maximum is not None and numeric_value > maximum:
                raise ValueError(f"{self.feature_id} must be at most {maximum} {expected_unit}")
            self.value = numeric_value
            self.value_type = "numeric"
        else:
            options = definition.get("options", [])
            if self.value not in options:
                raise ValueError(f"{self.feature_id} must be one of: {', '.join(options)}")
            self.value_type = "ordinal" if definition["value_type"] == "ordinal" else "categorical"
        self.unit = expected_unit
        self.feature_display_name = self.feature_display_name or definition["name"]
        return self


class AssessmentRequest(BaseModel):
    assessment_id: Optional[str] = Field(None, min_length=3, max_length=100)
    component: ComponentProfile
    evidence: List[EvidenceRecord] = Field(default_factory=list, max_length=100)
    scenarios: List[str] = Field(..., min_length=1, max_length=20)

    @model_validator(mode="after")
    def reject_duplicate_features_and_scenarios(self):
        feature_ids = [item.feature_id for item in self.evidence if not item.is_missing]
        if len(feature_ids) != len(set(feature_ids)):
            raise ValueError("Evidence may contain only one active record per feature")
        if len(self.scenarios) != len(set(self.scenarios)):
            raise ValueError("Scenario identifiers must be unique")
        return self


# ─────────────────────────── Scenario ───────────────────────────

class ScenarioMetadata(BaseModel):
    version: str = Field(..., pattern=r"^[0-9]+\.[0-9]+\.[0-9]+$")
    effective_date: Optional[str] = None
    supersedes: Optional[str] = None
    status: Literal["draft", "active", "deprecated", "archived"] = "active"
    jurisdiction: Optional[str] = None
    source: Optional[str] = None
    source_url: Optional[str] = None
    author: Optional[str] = None
    review_date: Optional[str] = None
    evidence_level: Optional[Literal["expert_elicitation", "literature_review", "experimental", "regulatory", "research_demo"]] = None
    authority_status: Optional[Literal["authoritative", "configurable_default", "research_demo"]] = "research_demo"
    notes: Optional[str] = None


class MandatoryRule(BaseModel):
    rule_id: str
    feature_id: str
    operator: str
    threshold: Union[float, str, bool, List[Any]]
    threshold_configurable: bool = True
    unit: Optional[str] = None
    criticality: Literal["safety_critical", "performance_critical", "informational"]
    failure_action: Literal["inadmissible", "conditional", "flag_warning"] = "inadmissible"
    message_template: Optional[str] = None
    rationale: Optional[str] = None


class ConditionalRule(BaseModel):
    rule_id: str
    feature_id: str
    operator: Optional[str] = None
    threshold: Optional[Union[float, str, bool]] = None
    threshold_configurable: bool = True
    unit: Optional[str] = None
    repairable_limit: Optional[float] = None
    intervention_trigger: Optional[InterventionLevel] = None
    message_template: Optional[str] = None
    rationale: Optional[str] = None


class ProhibitedCondition(BaseModel):
    condition_id: str
    description: str
    feature_id: str
    trigger_values: Optional[List[Any]] = None
    trigger_operator: Optional[str] = ">="
    rationale: Optional[str] = None


class RequiredEvidence(BaseModel):
    feature_id: str
    minimum_reliability: Optional[ReliabilityClass] = None
    allow_inference: bool = True
    allow_estimate: bool = False


class PreferredEvidence(BaseModel):
    feature_id: str
    impact_on_confidence: Optional[Literal["high", "medium", "low"]] = None


class ScenarioConfig(BaseModel):
    scenario_id: str
    scenario_display_name: str
    component_type: ComponentType = ComponentType.PRECAST_CONCRETE_WALL_PANEL
    scenario_description: Optional[str] = None
    metadata: ScenarioMetadata
    functional_requirements: List[Dict[str, Any]] = Field(default_factory=list)
    mandatory_rules: List[MandatoryRule] = Field(default_factory=list)
    conditional_rules: List[ConditionalRule] = Field(default_factory=list)
    prohibited_conditions: List[ProhibitedCondition] = Field(default_factory=list)
    required_evidence: List[RequiredEvidence] = Field(default_factory=list)
    preferred_evidence: List[PreferredEvidence] = Field(default_factory=list)
    allowed_intervention_levels: List[InterventionLevel] = Field(default_factory=list)
    output_mappings: Optional[Dict[str, Any]] = None
    schema_version: str = "2.0.0"


# ─────────────────────────── Decision Strategy Config ───────────────────────────

class DecisionStrategyConfig(BaseModel):
    """Configuration for selecting and parameterizing a decision strategy."""
    strategy_id: str = "bayesian"
    strategy_version: str = "1.0.0"
    parameters: Dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


# ─────────────────────────── Pipeline Step Record ───────────────────────────

class PipelineStepRecord(BaseModel):
    """Immutable record of a single pipeline step execution."""
    step_name: PipelineStepName
    step_order: int
    status: Literal["pending", "running", "completed", "completed_with_warning", "limited", "failed", "skipped"] = "pending"
    input_summary: Optional[Dict[str, Any]] = None
    output_summary: Optional[Dict[str, Any]] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    execution_time_ms: Optional[int] = None
    error_message: Optional[str] = None
    notes: Optional[str] = None


# ─────────────────────────── Decision Output ───────────────────────────

class RuleTrace(BaseModel):
    rule_id: str
    rule_name: Optional[str] = None
    feature_id: str
    unit: Optional[str] = None
    operator: str
    threshold: Any
    observed_value: Any
    result: Literal["passed", "failed", "conditional", "insufficient_evidence"]
    criticality: Optional[str] = None
    message: Optional[str] = None


class AdmissibilityResult(BaseModel):
    state: AdmissibilityState
    passed_rules: List[str] = Field(default_factory=list)
    failed_rules: List[str] = Field(default_factory=list)
    conditional_rules: List[str] = Field(default_factory=list)
    conditions: List[str] = Field(default_factory=list)
    missing_evidence: List[str] = Field(default_factory=list)
    prohibited_conditions_found: List[str] = Field(default_factory=list)
    rule_traces: List[RuleTrace] = Field(default_factory=list)


class GradeDistribution(BaseModel):
    A: float = Field(0.0, ge=0, le=1)
    B: float = Field(0.0, ge=0, le=1)
    C: float = Field(0.0, ge=0, le=1)
    D: float = Field(0.0, ge=0, le=1)
    E: float = Field(0.0, ge=0, le=1)

    @property
    def most_probable_grade(self) -> Optional[Grade]:
        probs = {"A": self.A, "B": self.B, "C": self.C, "D": self.D, "E": self.E}
        if sum(probs.values()) == 0:
            return None
        return Grade(max(probs, key=probs.get))

    @property
    def most_probable_probability(self) -> float:
        probs = {"A": self.A, "B": self.B, "C": self.C, "D": self.D, "E": self.E}
        return max(probs.values()) if probs else 0.0

    @property
    def probability_margin(self) -> float:
        probs = sorted([self.A, self.B, self.C, self.D, self.E], reverse=True)
        return (probs[0] - probs[1]) if len(probs) > 1 else probs[0]


class FeatureContribution(BaseModel):
    feature_id: str
    contribution_type: Literal["supporting", "limiting", "neutral"]
    magnitude: Optional[float] = None
    description: Optional[str] = None


class DecisionOutput(BaseModel):
    """Strategy-agnostic canonical output."""
    assessment_id: str
    component_id: str
    scenario_id: str
    strategy_id: str = "bayesian"
    strategy_version: str = "1.0.0"
    admissibility: AdmissibilityResult
    grade_distribution: Optional[GradeDistribution] = None
    score: Optional[float] = None
    rank: Optional[int] = None
    uncertainty: Optional[Dict[str, Any]] = None
    diagnostics: Optional[Dict[str, Any]] = None
    assumptions: List[Dict[str, str]] = Field(default_factory=list)
    execution_time_ms: Optional[int] = None
    schema_version: str = "2.0.0"


class Recommendation(BaseModel):
    route: Optional[str] = None
    route_display_name: Optional[str] = None
    intervention_level: Optional[InterventionLevel] = None
    actions: List[str] = Field(default_factory=list)
    alternative_routes: List[Dict[str, Any]] = Field(default_factory=list)
    conditions: List[str] = Field(default_factory=list)


class ConfidenceResult(BaseModel):
    evidence: ConfidenceLevel = ConfidenceLevel.UNKNOWN
    model: ConfidenceLevel = ConfidenceLevel.UNKNOWN
    decision: ConfidenceLevel = ConfidenceLevel.UNKNOWN
    composite_index: Optional[float] = None
    weights_used: Optional[Dict[str, float]] = None


class Explanation(BaseModel):
    supporting_factors: List[str] = Field(default_factory=list)
    limiting_factors: List[str] = Field(default_factory=list)
    missing_evidence_impact: List[str] = Field(default_factory=list)
    counterfactuals: List[Dict[str, Any]] = Field(default_factory=list)


class AuditRecord(BaseModel):
    ruleset_version: str
    scenario_version: str
    strategy_id: str = "bayesian"
    strategy_version: str = "1.0.0"
    pipeline_steps: List[PipelineStepRecord] = Field(default_factory=list)
    configuration_hash: Optional[str] = None
    input_snapshot_hash: Optional[str] = None
    executed_at: Optional[str] = None
    user_reference: Optional[str] = None


# ─────────────────────────── Final Assessment Result ───────────────────────────

class AssessmentResult(BaseModel):
    """Complete assessment result combining all pipeline outputs."""
    assessment_id: str
    component_id: str
    scenario_id: str
    scenario_display_name: Optional[str] = None

    # Pipeline outputs
    admissibility: AdmissibilityResult
    decision_output: DecisionOutput
    recommendation: Optional[Recommendation] = None
    explanation: Optional[Explanation] = None
    confidence: ConfidenceResult = Field(default_factory=ConfidenceResult)

    # Audit
    audit: AuditRecord
    pipeline_steps: List[PipelineStepRecord] = Field(default_factory=list)

    # Metadata
    generated_at: Optional[str] = None
    schema_version: str = "2.0.0"


# ─────────────────────────── Assessment ───────────────────────────

class EvidenceItemRef(BaseModel):
    evidence_id: Optional[str] = None
    feature_id: str
    status: Literal["provided", "missing", "pending"] = "provided"


class MethodRunRef(BaseModel):
    run_id: str
    strategy_id: str
    strategy_version: str
    scenario_id: str
    executed_at: Optional[str] = None
    result_summary: Optional[Dict[str, Any]] = None


class Assessment(BaseModel):
    assessment_id: str = Field(..., pattern=r"^A-[0-9]{4,}$")
    project_id: Optional[str] = None
    component_id: str
    assessment_title: Optional[str] = None
    status: Literal["draft", "evidence_pending", "ready_for_run", "running", "completed", "failed", "archived"] = "draft"
    selected_scenarios: List[str] = Field(default_factory=list)
    evidence_records: List[EvidenceItemRef] = Field(default_factory=list)
    method_runs: List[MethodRunRef] = Field(default_factory=list)
    is_sample_data: bool = False
    schema_version: str = "2.0.0"
    created_at: Optional[datetime] = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


# ─────────────────────────── Utility ───────────────────────────

def compute_configuration_hash(config: Dict[str, Any]) -> str:
    canonical = json.dumps(config, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]
