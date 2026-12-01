"""Shared clean-room SII/SUI scalar literal formatters."""

from __future__ import annotations

import math

__all__ = [
    "format_fuel_price",
    "format_sii_bool",
    "format_sii_string",
]


def format_sii_string(value: str) -> str:
    """Format a safe SII string literal, rejecting backslashes and NUL bytes."""
    if "\\" in value or "\x00" in value:
        raise ValueError(f"Disallowed backslash or NUL in SII string literal: {value!r}")
    escaped = (
        value.replace('"', '\\"').replace("\r", "\\r").replace("\n", "\\n").replace("\t", "\\t")
    )
    return f'"{escaped}"'


def format_fuel_price(value: float) -> str:
    """Format a non-negative finite EUR/L fuel price with up to 6 decimals and ``.0`` floor."""
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"Invalid fuel_price: {value!r}")
    if value == 0.0:
        return "0.0"
    formatted = f"{value:.6f}".rstrip("0")
    if formatted.endswith("."):
        formatted += "0"
    return formatted


def format_sii_bool(value: bool) -> str:
    """Format a Python boolean as an SII lowercase ``true``/``false`` literal."""
    return "true" if value else "false"
