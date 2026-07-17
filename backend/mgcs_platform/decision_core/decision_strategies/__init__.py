"""
Decision Strategies — Plugin-based decision intelligence.

Each strategy implements the same interface:
    - evaluate(component, evidence, scenario, admissibility) -> DecisionOutput

V1 ships with Bayesian. Future strategies:
    - adaptive_mcdm
    - knowledge_graph
    - random_forest
    - llm_reasoner
"""

from .base import DecisionStrategy, StrategyInput, StrategyOutput
from .bayesian import BayesianStrategy
from .registry import StrategyRegistry

__all__ = [
    "DecisionStrategy",
    "StrategyInput",
    "StrategyOutput",
    "BayesianStrategy",
    "StrategyRegistry",
]
