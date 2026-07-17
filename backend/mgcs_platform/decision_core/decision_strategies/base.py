"""
Decision Strategy — Abstract base class for all decision strategies.

Every strategy (Bayesian, MCDM, Knowledge Graph, etc.) implements this interface.
The Assessment Pipeline calls strategies through this interface, not directly.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from ..models import (
    AdmissibilityResult,
    ComponentProfile,
    DecisionOutput,
    EvidenceRecord,
    GradeDistribution,
    ScenarioConfig,
)


class StrategyInput(BaseModel):
    """Standardized input to any decision strategy."""
    component: ComponentProfile
    evidence_records: List[EvidenceRecord]
    scenario: ScenarioConfig
    admissibility: AdmissibilityResult
    parameters: Dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(arbitrary_types_allowed=True)


class StrategyOutput(BaseModel):
    """Standardized output from any decision strategy."""
    grade_distribution: Optional[GradeDistribution] = None
    score: Optional[float] = None
    rank: Optional[int] = None
    uncertainty: Optional[Dict[str, Any]] = None
    diagnostics: Optional[Dict[str, Any]] = None
    assumptions: List[Dict[str, str]] = Field(default_factory=list)
    execution_time_ms: Optional[int] = None

    model_config = ConfigDict(arbitrary_types_allowed=True)


class DecisionStrategy(ABC):
    """
    Abstract base class for all decision strategies.

    Implementations:
        - BayesianStrategy (V1 default)
        - AdaptiveMCDMStrategy (future)
        - KnowledgeGraphStrategy (future)
        - RandomForestStrategy (future)
    """

    @property
    @abstractmethod
    def strategy_id(self) -> str:
        """Unique strategy identifier."""
        pass

    @property
    @abstractmethod
    def strategy_version(self) -> str:
        """Semantic version string."""
        pass

    @property
    @abstractmethod
    def strategy_family(self) -> str:
        """Strategy family: probabilistic, scoring_mcdm, knowledge_based, etc."""
        pass

    @abstractmethod
    def evaluate(
        self,
        component: ComponentProfile,
        evidence_records: List[EvidenceRecord],
        scenario: ScenarioConfig,
        admissibility: AdmissibilityResult,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> DecisionOutput:
        """
        Execute the decision strategy.

        Args:
            component: The building component being assessed
            evidence_records: Collected evidence
            scenario: Target-use scenario configuration
            admissibility: Result of admissibility screening
            parameters: Strategy-specific parameters

        Returns:
            DecisionOutput with strategy-agnostic canonical output
        """
        pass

    @abstractmethod
    def validate_parameters(self, parameters: Dict[str, Any]) -> bool:
        """Validate strategy-specific parameters."""
        pass

    def get_metadata(self) -> Dict[str, Any]:
        """Return strategy metadata for API/documentation."""
        return {
            "strategy_id": self.strategy_id,
            "strategy_version": self.strategy_version,
            "strategy_family": self.strategy_family,
        }
