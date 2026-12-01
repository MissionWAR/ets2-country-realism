"""Unit tests for consolidated SII/SUI scalar literal formatters (PERF-03, D-08)."""

from __future__ import annotations

import ast
import math
from pathlib import Path

import pytest

import ets2_realism.package as package_pkg
import ets2_realism.package.synthesize as synthesize_mod
import ets2_realism.sii as sii_pkg
import ets2_realism.sii.country as country_mod
from ets2_realism.sii.format import (
    format_fuel_price,
    format_sii_bool,
    format_sii_string,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("", '""'),
        ("Germany", '"Germany"'),
        ("@@tz_cest@@", '"@@tz_cest@@"'),
        ('Quote "here"', r'"Quote \"here\""'),
        ("Line1\nLine2", r'"Line1\nLine2"'),
        ("CR\rLF\r\nTab\tEnd", r'"CR\rLF\r\nTab\tEnd"'),
        ("Tankerkönig €1.85", '"Tankerkönig €1.85"'),
    ],
)
def test_format_sii_string_escapes_valid_literals(raw: str, expected: str) -> None:
    assert format_sii_string(raw) == expected


@pytest.mark.parametrize("bad", ["a\\b", "\\", "abc\x00def", "\x00"])
def test_format_sii_string_rejects_backslash_and_nul(bad: str) -> None:
    with pytest.raises(ValueError, match="Disallowed backslash or NUL"):
        format_sii_string(bad)


@pytest.mark.parametrize(
    ("price", "expected"),
    [
        (0.0, "0.0"),
        (1.0, "1.0"),
        (2.0, "2.0"),
        (1.5, "1.5"),
        (1.500000, "1.5"),
        (1.85, "1.85"),
        (1.654321, "1.654321"),
        (1.6543214, "1.654321"),
        (1.6543216, "1.654322"),
        (0.000001, "0.000001"),
        (0.0000001, "0.0"),
    ],
)
def test_format_fuel_price_valid_values(price: float, expected: str) -> None:
    assert format_fuel_price(price) == expected


@pytest.mark.parametrize("bad", [-0.000001, -1.0, math.nan, math.inf, -math.inf])
def test_format_fuel_price_rejects_invalid_values(bad: float) -> None:
    with pytest.raises(ValueError, match="Invalid fuel_price"):
        format_fuel_price(bad)


def test_format_sii_bool() -> None:
    assert format_sii_bool(True) == "true"
    assert format_sii_bool(False) == "false"


def test_format_fuel_price_normalizes_negative_zero() -> None:
    assert format_fuel_price(-0.0) == "0.0"


def test_format_reexports_and_aliases_preserve_identity() -> None:
    assert sii_pkg.format_sii_string is format_sii_string
    assert sii_pkg.format_fuel_price is format_fuel_price
    assert sii_pkg.format_sii_bool is format_sii_bool
    assert synthesize_mod.format_sii_string is format_sii_string
    assert package_pkg.format_sii_string is format_sii_string
    assert country_mod._format_sii_string is format_sii_string  # pyright: ignore[reportPrivateUsage]
    assert country_mod._format_fuel_price is format_fuel_price  # pyright: ignore[reportPrivateUsage]


def test_sii_format_module_imports_stdlib_math_only() -> None:
    format_path = Path(sii_pkg.__file__).with_name("format.py")
    tree = ast.parse(format_path.read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported.add(node.module)
    assert imported <= {"__future__", "math"}
    assert "math" in imported


def test_synthesis_only_helpers_remain_local_in_synthesize() -> None:
    assert callable(synthesize_mod._format_float)  # pyright: ignore[reportPrivateUsage]
    assert callable(synthesize_mod._format_tuple3)  # pyright: ignore[reportPrivateUsage]
    assert callable(synthesize_mod._format_tuple4)  # pyright: ignore[reportPrivateUsage]
    assert not hasattr(sii_pkg, "_format_float")
    assert not hasattr(sii_pkg, "_format_tuple3")
    assert not hasattr(sii_pkg, "_format_tuple4")
