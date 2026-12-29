"""Unit tests for Steamworks VDF changenote Markdown conversion and NTFS junction helpers."""

from __future__ import annotations

import pytest

from ets2_realism.publish.vdf import MAX_CHANGENOTE_UTF8_BYTES, format_plain_text_changenote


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
