"""
Strategy Registry — Discovery and management of decision strategies.

New strategies register themselves here. The Pipeline looks up strategies by ID.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional, Type

from .base import DecisionStrategy
from .bayesian import BayesianStrategy

logger = logging.getLogger(__name__)


class StrategyRegistry:
    """Registry for decision strategy plugins."""

    _strategies: Dict[str, Type[DecisionStrategy]] = {}

    @classmethod
    def register(cls, strategy_class: Type[DecisionStrategy]) -> None:
        """Register a decision strategy."""
        instance = strategy_class()
        key = f"{instance.strategy_id}@{instance.strategy_version}"
        cls._strategies[key] = strategy_class
        logger.info(f"Registered strategy: {key} ({instance.strategy_family})")

    @classmethod
    def get(cls, strategy_id: str, version: Optional[str] = None) -> Optional[DecisionStrategy]:
        """Get a strategy instance by ID."""
        if version:
            key = f"{strategy_id}@{version}"
            strategy_class = cls._strategies.get(key)
            if strategy_class:
                return strategy_class()

        # Find latest version
        matching = [k for k in cls._strategies if k.startswith(f"{strategy_id}@")]
        if matching:
            latest = sorted(matching)[-1]
            return cls._strategies[latest]()

        logger.warning(f"Strategy not found: {strategy_id}@{version}")
        return None

    @classmethod
    def list_strategies(cls) -> List[Dict[str, str]]:
        """List all registered strategies."""
        results = []
        for key, strategy_class in cls._strategies.items():
            instance = strategy_class()
            results.append({
                "id": instance.strategy_id,
                "version": instance.strategy_version,
                "family": instance.strategy_family,
            })
        return results

    @classmethod
    def auto_register_defaults(cls) -> None:
        """Auto-register default V1 strategies."""
        cls.register(BayesianStrategy)
        logger.info("Auto-registered default strategies")


# Auto-register on import
StrategyRegistry.auto_register_defaults()
