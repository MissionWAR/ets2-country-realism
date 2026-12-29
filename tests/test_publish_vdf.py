"""Unit tests for Steamworks VDF changenote Markdown conversion and NTFS junction helpers."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from pydantic import ValidationError

from ets2_realism.publish._io import is_dir_junction
from ets2_realism.publish.vdf import (
    MAX_CHANGENOTE_UTF8_BYTES,
    WorkshopUpdateVdfSpec,
    _tokenize_vdf,  # pyright: ignore[reportPrivateUsage]
    _truncate_utf8_prefix,  # pyright: ignore[reportPrivateUsage]
    format_plain_text_changenote,
    parse_vdf_publishedfileid,
    stage_workshop_contentfolder,
)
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
            "Updated promods-*-v285.scs and promods-*-v286.scs",
            "Updated promods-*-v285.scs and promods-*-v286.scs",
        ),
        (
            "Updated (*-summer) and (*-winter)",
            "Updated (*-summer) and (*-winter)",
        ),
        (
            "Updated *.sui and def/country/*.sii files.",
            "Updated *.sui and def/country/*.sii files.",
        ),
        (r"path\*.sui and path\*.sii", r"path\*.sui and path\*.sii"),
        ("def/country/**/*.sui", "def/country/**/*.sui"),
        ("**/*.sii", "**/*.sii"),
        ("**/*.sii and **/*.sui", "**/*.sii and **/*.sui"),
        ("**/*.sii and def/country/**", "**/*.sii and def/country/**"),
        (r"path\**\*.sii and path\**\*.sui", r"path\**\*.sii and path\**\*.sui"),
        ("2 ** 3 ** 4", "2 ** 3 ** 4"),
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
        ("*Summer* - *Winter*", "Summer - Winter"),
        ("*--dry-run* and *-5%*", "--dry-run and -5%"),
        ("*foo-bar*", "foo-bar"),
        ("*a*", "a"),
        ("***bold italic***", "bold italic"),
        ("**bold text** and **a**", "bold text and a"),
        ("**bold with *italic* inside**", "bold with italic inside"),
        (
            "Updated **Summer** files in def/country/**/*.sui and **/*.sii.",
            "Updated Summer files in def/country/**/*.sui and **/*.sii.",
        ),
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


def test_vdf_spec_changenote_truncation_and_tokenizer_edge_branches(tmp_path: Path) -> None:
    """Cover VDF spec validators, UTF-8 truncation edge cases, and VDF parser error paths."""
    with pytest.raises(ValidationError, match="contentfolder must not be empty"):
        WorkshopUpdateVdfSpec(
            publishedfileid=123456,
            contentfolder=Path("   "),
            changenote="Release",
        )
    with pytest.raises(ValidationError, match="empty or whitespace-only"):
        WorkshopUpdateVdfSpec(
            publishedfileid=123456,
            contentfolder=tmp_path,
            changenote="   \n  ",
        )
    with pytest.raises(ValidationError, match="exceeds limit"):
        WorkshopUpdateVdfSpec(
            publishedfileid=123456,
            contentfolder=tmp_path,
            changenote="A" * (MAX_CHANGENOTE_UTF8_BYTES + 1),
        )

    assert _truncate_utf8_prefix("hello", 0) == ""
    assert _truncate_utf8_prefix("hello", 10) == "hello"

    with pytest.raises(ValueError, match="max_bytes must be positive"):
        format_plain_text_changenote("hello", max_bytes=0)

    # Tiny max_bytes triggers suffix_bytes >= max_bytes fallback
    tiny_out, tiny_trunc = format_plain_text_changenote("hello world", max_bytes=2)
    assert tiny_trunc is True
    assert tiny_out == ".."

    # Multi-line truncation strips trailing blank lines before appending suffix
    blank_trail_md = "Line 1\n\n" + ("B" * 80)
    blank_out, blank_trunc = format_plain_text_changenote(blank_trail_md, max_bytes=60)
    assert blank_trunc is True
    assert blank_out.startswith("Line 1\n...")

    # Single overly long line trims prefix and appends suffix
    single_out, single_trunc = format_plain_text_changenote("X" * 80, max_bytes=20)
    assert single_trunc is True
    assert single_out.endswith("...")
    assert len(single_out.encode("utf-8")) <= 20

    # Tokenizer escape & syntax error branches
    tokens = _tokenize_vdf(r'"k" "a\"b\\c\nd"')
    assert tokens == [("str", "k"), ("str", 'a"b\\c\\nd')]
    with pytest.raises(ValueError, match="Unterminated escape sequence"):
        _tokenize_vdf('"abc\\')
    with pytest.raises(ValueError, match="Unterminated quoted string"):
        _tokenize_vdf('"abc')
    with pytest.raises(ValueError, match="Unexpected character"):
        _tokenize_vdf("bareword")

    # parse_vdf_publishedfileid error branches
    for bad_vdf, expected_msg in (
        ('"other" { "publishedfileid" "1" }', "must begin with a 'workshopitem'"),
        ('"workshopitem" { { "publishedfileid" "1" } }', "Expected quoted key"),
        ('"workshopitem" { "publishedfileid" { } }', "Expected quoted string value"),
        ('"workshopitem" { "publishedfileid" "1" } "extra"', "Malformed or trailing tokens"),
        ('"workshopitem" { "appid" "227300" }', "strictly 1 'publishedfileid'"),
        (
            '"workshopitem" { "publishedfileid" "1" "publishedfileid" "2" }',
            "strictly 1 'publishedfileid'",
        ),
        ('"workshopitem" { "publishedfileid" "abc" }', "non-numeric 'publishedfileid'"),
        ('"workshopitem" { "publishedfileid" "0" }', "must be > 0"),
    ):
        with pytest.raises(ValueError, match=expected_msg):
            parse_vdf_publishedfileid(bad_vdf)


def test_stage_workshop_contentfolder_guard_error_branches(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cover symlink/junction, missing/empty file, and overlap guards in VDF staging."""
    missing_src = tmp_path / "does_not_exist"
    staging = tmp_path / "staging"
    with pytest.raises(FileNotFoundError, match="does not exist"):
        stage_workshop_contentfolder(missing_src, staging)

    src = tmp_path / "src_ws"
    src.mkdir()
    with pytest.raises(ValueError, match="must not overlap"):
        stage_workshop_contentfolder(src, src)
    with pytest.raises(ValueError, match="must not overlap"):
        stage_workshop_contentfolder(src, src / "nested")
    with pytest.raises(ValueError, match="must not overlap"):
        stage_workshop_contentfolder(src, tmp_path)

    with pytest.raises(FileNotFoundError, match=r"Missing versions\.sii"):
        stage_workshop_contentfolder(src, staging)

    versions = src / "versions.sii"
    versions.write_bytes(b"   \n")
    with pytest.raises(ValueError, match=r"versions\.sii is empty"):
        stage_workshop_contentfolder(src, staging)

    versions.write_bytes(
        b'SiiNunit\n{\npackage_version_info : .u { package_name: "universal" }\n}\n'
    )
    with pytest.raises(FileNotFoundError, match="Missing universal/"):
        stage_workshop_contentfolder(src, staging)

    uni = src / "universal"
    uni.mkdir()
    with pytest.raises(ValueError, match="universal/ directory is empty"):
        stage_workshop_contentfolder(src, staging)

    (uni / "manifest.sii").write_bytes(b"SiiNunit\n{\n}\n")
    # Existing staging_dir is cleaned before restaging
    staging.mkdir()
    (staging / "stale.txt").write_bytes(b"stale")
    staged_root, count, zip_sha = stage_workshop_contentfolder(src, staging, layout="dir")
    assert staged_root == staging.resolve()
    assert count == 2
    assert zip_sha is None
    assert not (staging / "stale.txt").exists()

    # Junction guards on source_workshop_dir and staging_dir
    src_resolved = src.resolve()
    staging_resolved = staging.resolve()

    def _is_src_junction(self: Path) -> bool:
        return self.resolve() == src_resolved

    def _is_staging_junction(self: Path) -> bool:
        return self.resolve() == staging_resolved

    monkeypatch.setattr(Path, "is_junction", _is_src_junction)
    with pytest.raises(ValueError, match="Symlinks or junctions are not allowed as source"):
        stage_workshop_contentfolder(src, staging)

    monkeypatch.setattr(Path, "is_junction", _is_staging_junction)
    with pytest.raises(ValueError, match="staging_dir must not be a symlink or junction"):
        stage_workshop_contentfolder(src, staging)
