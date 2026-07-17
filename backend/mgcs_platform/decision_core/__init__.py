"""
OpenMGCS Decision Core — Plugin-based Decision Intelligence Layer

Architecture:
    Pipeline (pipeline.py)
    ├── Step 1: Evidence Validation (evidence/)
    ├── Step 2: Rule Checking (admissibility/)
    ├── Step 3: Decision Strategy (decision_strategies/)
    │   ├── bayesian.py (V1 default)
    │   ├── adaptive_mcdm.py (future)
    │   ├── knowledge_graph.py (future)
    │   └── random_forest.py (future)
    ├── Step 4: Recommendation (recommendation/)
    ├── Step 5: Explanation (explanation/)
    ├── Step 6: Confidence (confidence/)
    └── Step 7: Audit Log (audit/)

All decision strategies implement the same interface.
All pipeline steps are independently recordable.
"""

from .models import (
    ComponentProfile,
    EvidenceRecord,
    EvidenceSource,
    ReliabilityClass,
    ScenarioConfig,
    DecisionOutput,
    Assessment,
    AdmissibilityResult,
    GradeDistribution,
    Recommendation,
    ConfidenceResult,
    Explanation,
    PipelineStepRecord,
    AuditRecord,
    DecisionStrategyConfig,
)

__all__ = [
    "ComponentProfile",
    "EvidenceRecord",
    "EvidenceSource",
    "ReliabilityClass",
    "ScenarioConfig",
    "DecisionOutput",
    "Assessment",
    "AdmissibilityResult",
    "GradeDistribution",
    "Recommendation",
    "ConfidenceResult",
    "Explanation",
    "PipelineStepRecord",
    "AuditRecord",
    "DecisionStrategyConfig",
]
