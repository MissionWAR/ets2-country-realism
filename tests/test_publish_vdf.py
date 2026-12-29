"""Unit tests for Steamworks VDF changenote Markdown conversion and NTFS junction helpers."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from ets2_realism.publish._io import is_dir_junction
from ets2_realism.publish.vdf import MAX_CHANGENOTE_UTF8_BYTES, format_plain_text_changenote
from ets2_realism.validate.workshop import (
    _is_dir_junction as validate_is_dir_junction,  # pyright: ignore[reportPrivateUsage]
)
from ets2_realism.vfs.dir_archive import (
    _is_dir_junction as vfs_is_dir_junction,  # pyright: ignore[reportPrivateUsage]
)

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize(
    ("markdown", "expected"),
    [
        # Wildcard extension and filename globs must stay intact
        ("(*.sii) and (*.sui)", "(*.sii) and (*.sui)"),
        ("Updated (*.sii) and (*.sui) files.", "Updated (*.sii) and (*.sui) files."),
        ("*.scs and *.zip", "*.scs and *.zip"),
        ("def/country/*.sui", "def/country/*.sui"),
        ("def/country/*.sii and def/country/*.sui", "def/country/*.sii and def/country/*.sui"),
        ("*.json", "*.json"),
        ("*.json and *.toml", "*.json and *.toml"),
        ("promods-*.zip and promods-*.scs", "promods-*.zip and promods-*.scs"),
        (
            "Updated *.sui and def/country/*.sii files.",
            "Updated *.sui and def/country/*.sii files.",
        ),
        (r"path\*.sui and path\*.sii", r"path\*.sui and path\*.sii"),
        ("2 * 3 * 4", "2 * 3 * 4"),
        ("2*3*4", "2*3*4"),
        (
            "Files: def/sign/board/*.sii and locale/*.sii",
            "Files: def/sign/board/*.sii and locale/*.sii",
        ),
        # Standard Markdown italics must still be stripped cleanly
        ("*italic text*", "italic text"),
        ("Updated *Summer*.", "Updated Summer."),
        ("Keep *Summer*...", "Keep Summer..."),
        ("(*note*)", "(note)"),
        ("*Summer* and *Winter*", "Summer and Winter"),
        ("*a*", "a"),
        ("***bold italic***", "bold italic"),
        ("Multiple *a* and *b* and *c* spans", "Multiple a and b and c spans"),
        (
            "Leading *italic*, middle (*tag*), trailing *end*!",
            "Leading italic, middle (tag), trailing end!",
        ),
        ("*Leading* bullet with *italic*.", "Leading bullet with italic."),
        # Mixed glob + Markdown italic lines
        (
            "Updated *Summer* (*.sii) and (*.sui) files.",
            "Updated Summer (*.sii) and (*.sui) files.",
        ),
        (
            "*Winter* updates for promods-*.scs and *.sii.",
            "Winter updates for promods-*.scs and *.sii.",
        ),
        (
            "* Bullet with (*.sii) and *italic* text",
            "- Bullet with (*.sii) and italic text",
        ),
        (
            "Check *.sii, *.sui, and *Summer* notes.",
            "Check *.sii, *.sui, and Summer notes.",
        ),
        ("Keep *two words*; keep (*.sui).", "Keep two words; keep (*.sui)."),
    ],
)
def test_changenote_preserves_globs_and_strips_markdown_italics(
    markdown: str,
    expected: str,
) -> None:
    """Preserve wildcard globs while stripping standard Markdown italics in changenotes."""
    plain, truncated = format_plain_text_changenote(markdown)
    assert truncated is False
    assert plain == expected


def test_changenote_empty_whitespace_ordering_and_idempotency() -> None:
    """Reject empty/whitespace notes, preserve line order, respect byte cap, and stay idempotent."""
    for empty_input in ("", "   \n\t\n"):
        with pytest.raises(ValueError, match="empty"):
            format_plain_text_changenote(empty_input)

    multiline_md = (
        "# Weekly *Summer* Update\n"
        "* Patched (*.sii) and (*.sui) country files\n"
        "* Kept promods-*.zip and promods-*.scs globs intact\n"
        "Verified *Summer* and *Winter* outputs.\n"
    )
    plain_once, truncated_once = format_plain_text_changenote(multiline_md)
    assert truncated_once is False
    assert len(plain_once.encode("utf-8")) <= MAX_CHANGENOTE_UTF8_BYTES
    assert plain_once.splitlines() == [
        "Weekly Summer Update",
        "- Patched (*.sii) and (*.sui) country files",
        "- Kept promods-*.zip and promods-*.scs globs intact",
        "Verified Summer and Winter outputs.",
    ]

    plain_twice, truncated_twice = format_plain_text_changenote(plain_once)
    assert truncated_twice is False
    assert plain_twice == plain_once


def test_all_three_junction_helpers_delegate_directly_to_path_is_junction(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify all 3 subpackage junction helpers return False/True directly via Path.is_junction."""
    regular_dir = tmp_path / "regular"
    regular_dir.mkdir()
    junction_dir = tmp_path / "junction"
    junction_dir.mkdir()
    missing_path = tmp_path / "does_not_exist"

    helpers = (is_dir_junction, validate_is_dir_junction, vfs_is_dir_junction)
    for helper in helpers:
        # Native False for regular directories and non-existent paths (idempotent)
        assert helper(regular_dir) is False
        assert helper(regular_dir) is False
        assert helper(missing_path) is False
        assert helper(missing_path) is False

    junction_resolved = junction_dir.resolve()

    def _fake_is_junction(self: Path) -> bool:
        return self.resolve() == junction_resolved

    monkeypatch.setattr(Path, "is_junction", _fake_is_junction)

    for helper in helpers:
        assert helper(junction_dir) is True
        assert helper(junction_dir) is True
        assert helper(regular_dir) is False
        assert helper(regular_dir) is False


def test_zero_legacy_getattr_is_junction_fallbacks_in_src() -> None:
    """Forbid Python < 3.12 getattr(..., 'is_junction', ...) fallbacks under src/ets2_realism/."""
    src_root = REPO_ROOT / "src" / "ets2_realism"
    py_files = sorted(src_root.rglob("*.py"))
    assert py_files, f"Expected Python modules under {src_root}"

    offenders: list[str] = []
    for py_path in py_files:
        tree = ast.parse(py_path.read_text("utf-8"), filename=str(py_path))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "getattr"
                and len(node.args) >= 2
                and isinstance(node.args[1], ast.Constant)
                and node.args[1].value == "is_junction"
            ):
                rel = py_path.relative_to(REPO_ROOT).as_posix()
                offenders.append(f"{rel}:{node.lineno}")

    assert offenders == [], (
        "Legacy getattr(..., 'is_junction', ...) fallbacks must be replaced with "
        f"direct path.is_junction() calls; found: {offenders}"
    )
