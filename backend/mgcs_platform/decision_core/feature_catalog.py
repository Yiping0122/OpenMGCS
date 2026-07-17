"""Canonical MGCS indicator metadata shared by validation and the public API."""

from typing import Any, Dict


FEATURE_CATALOG: Dict[str, Dict[str, Any]] = {
    "residual_capacity": {"name": "Residual load-bearing capacity", "unit": "%", "value_type": "numeric", "minimum": 0, "maximum": 150},
    "fire_resistance": {"name": "Fire resistance", "unit": "min", "value_type": "numeric", "minimum": 0, "maximum": 600},
    "surface_damage": {"name": "Surface damage", "unit": "%", "value_type": "numeric", "minimum": 0, "maximum": 100},
    "carbonation_depth": {"name": "Carbonation depth", "unit": "mm", "value_type": "numeric", "minimum": 0, "maximum": 200},
    "crack_width": {"name": "Maximum crack width", "unit": "mm", "value_type": "numeric", "minimum": 0, "maximum": 20},
    "thermal_performance": {"name": "Thermal transmittance (U-value)", "unit": "W/m²K", "value_type": "numeric", "minimum": 0, "maximum": 10},
    "dimensional_tolerance": {"name": "Dimensional deviation", "unit": "mm", "value_type": "numeric", "minimum": 0, "maximum": 500},
    "connection_damage": {"name": "Connection damage", "unit": None, "value_type": "ordinal", "options": ["none", "minor", "moderate", "severe"]},
    "hazardous_material_status": {"name": "Hazardous material status", "unit": None, "value_type": "categorical", "options": ["not_detected", "detected", "unknown"]},
    "disassembly_condition": {"name": "Disassembly condition", "unit": None, "value_type": "ordinal", "options": ["good", "fair", "poor", "unknown"]},
    "documentation_completeness": {"name": "Documentation completeness", "unit": None, "value_type": "ordinal", "options": ["complete", "partial", "minimal", "none"]},
}


UNIT_ALIASES = {
    "W/m2K": "W/m²K",
    "W/m^2K": "W/m²K",
}

