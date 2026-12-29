"""Regression tests keeping user and contributor documentation synced with v2.1 code."""

from __future__ import annotations

import argparse
import pathlib
import re
import tomllib
from typing import cast

import pytest

import ets2_realism
from ets2_realism.cli import build_parser
from ets2_realism.validate.invariants import check_license_taint_bytes
from ets2_realism.validate.models import ValidationCollector

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent

USER_DOCS: tuple[pathlib.Path, ...] = (
    REPO_ROOT / "README.md",
    REPO_ROOT / "CONTRIBUTING.md",
    REPO_ROOT / "docs" / "USER_GUIDE.md",
    REPO_ROOT / "docs" / "CLI_REFERENCE.md",
    REPO_ROOT / "docs" / "ARCHITECTURE.md",
    REPO_ROOT / "docs" / "WORKSHOP_PUBLISHING.md",
)

_STALE_TOKEN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("legacy version 0.1.0", re.compile(r"\b0\.1\.0\b")),
    ("legacy version 1.1.0", re.compile(r"\b1\.1\.0\b")),
    ("monolithic cli.py reference", re.compile(r"(?<![A-Za-z0-9_])cli\.py\b")),
    ("Windows D:\\ workstation path", re.compile(r"(?<![A-Za-z0-9])D:\\", re.IGNORECASE)),
    ("ETS2Data workstation folder", re.compile(r"\bETS2Data\b", re.IGNORECASE)),
    ("retired Tier 2 portal ru_rosstat", re.compile(r"\bru_rosstat\b|Russia\s+Rosstat")),
    ("retired Tier 2 portal il_moe", re.compile(r"\bil_moe\b|Israel\s+Ministry\s+of\s+Energy")),
    ("retired Tier 2 portal ae_moei", re.compile(r"\bae_moei\b|UAE\s+MOEI")),
    ("retired Tier 2 portal za_dmre_cef", re.compile(r"\bza_dmre_cef\b|South\s+Africa\s+DMRE")),
    ("retired Tier 2 portal ng_nbs", re.compile(r"\bng_nbs\b|Nigeria\s+NBS")),
)

_ACTIVE_TIER2_PORTALS: tuple[str, ...] = (
    "is_gasvaktin",
    "ch_bfs_lik",
    "md_anre",
    "mk_erc",
    "sa_aramco",
)

_FENCED_CODE_RE = re.compile(r"(?m)^([`~]{3,})[^\n]*\n.*?^\1[ \t]*$", re.DOTALL)
_INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
_MARKDOWN_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\n]+)\)")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)
_GFM_STRIP_PUNCT_RE = re.compile(r"[^\w\s-]", re.UNICODE)


def _strip_fenced_code(markdown: str) -> str:
    """Remove fenced code blocks from Markdown while preserving line boundaries."""
    return _FENCED_CODE_RE.sub("", markdown)


def _gfm_heading_anchors(markdown: str) -> set[str]:
    """Compute GitHub-Flavored Markdown anchor slugs for all headings outside code fences."""
    cleaned = _strip_fenced_code(markdown)
    counts: dict[str, int] = {}
    anchors: set[str] = set()
    for match in _HEADING_RE.finditer(cleaned):
        raw_title = match.group(2).strip().rstrip("#").strip()
        # Unwrap inline code spans and markdown emphasis without altering literal punctuation.
        title = raw_title.replace("`", "")
        title = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", title)
        slug = _GFM_STRIP_PUNCT_RE.sub("", title.lower()).replace(" ", "-")
        seen = counts.get(slug, 0)
        counts[slug] = seen + 1
        anchors.add(slug if seen == 0 else f"{slug}-{seen}")
    return anchors


def _extract_markdown_link_targets(markdown: str) -> list[str]:
    """Extract raw link destinations from Markdown outside fenced and inline code."""
    without_fences = _strip_fenced_code(markdown)
    without_code = _INLINE_CODE_RE.sub("", without_fences)
    targets: list[str] = []
    for match in _MARKDOWN_LINK_RE.finditer(without_code):
        raw_dest = match.group(1).strip()
        if not raw_dest:
            continue
        if raw_dest.startswith("<"):
            end_angle = raw_dest.find(">")
            dest = raw_dest[1:end_angle] if end_angle != -1 else raw_dest[1:]
        else:
            dest = raw_dest.split(None, 1)[0]
        if dest:
            targets.append(dest)
    return targets


def _iter_parser_actions(parser: argparse.ArgumentParser) -> list[argparse.Action]:
    """Return registered ``argparse.Action`` objects from a parser instance."""
    raw_actions: object = getattr(parser, "_actions", ())
    assert isinstance(raw_actions, list)
    actions: list[argparse.Action] = []
    for item in cast(list[object], raw_actions):
        assert isinstance(item, argparse.Action)
        actions.append(item)
    return actions


def _extract_subparser_map(
    action: argparse.Action,
) -> dict[str, argparse.ArgumentParser] | None:
    """Return ``{name: ArgumentParser}`` when ``action`` is a subparsers action."""
    choices: object = getattr(action, "choices", None)
    if not isinstance(choices, dict):
        return None
    mapping: dict[str, argparse.ArgumentParser] = {}
    for key, value in cast(dict[object, object], choices).items():
        if not isinstance(key, str) or not isinstance(value, argparse.ArgumentParser):
            return None
        mapping[key] = value
    return mapping or None


def _collect_long_flags(parser: argparse.ArgumentParser) -> list[str]:
    """Collect sorted long ``--...`` option flags registered directly on ``parser``."""
    flags: set[str] = set()
    for action in _iter_parser_actions(parser):
        for opt in action.option_strings:
            if opt.startswith("--") and opt != "--help":
                flags.add(opt)
    return sorted(flags)


def _walk_cli_parser(
    parser: argparse.ArgumentParser,
    prefix: tuple[str, ...] = (),
) -> tuple[set[str], dict[str, list[str]]]:
    """Walk ``build_parser()`` into ``(group_commands, {leaf_command: [long_flags]})``."""
    groups: set[str] = set()
    leaves: dict[str, list[str]] = {}
    subparser_maps: list[dict[str, argparse.ArgumentParser]] = []
    for action in _iter_parser_actions(parser):
        sub_map = _extract_subparser_map(action)
        if sub_map is not None:
            subparser_maps.append(sub_map)

    if not subparser_maps:
        if prefix:
            leaves[" ".join(prefix)] = _collect_long_flags(parser)
        return groups, leaves

    if prefix:
        groups.add(" ".join(prefix))

    for sub_map in subparser_maps:
        for name, sub_parser in sub_map.items():
            child_groups, child_leaves = _walk_cli_parser(sub_parser, (*prefix, name))
            groups.update(child_groups)
            leaves.update(child_leaves)
    return groups, leaves


def _extract_cli_reference_sections(
    markdown: str,
    group_commands: set[str],
) -> tuple[dict[str, str], dict[str, str]]:
    """Slice ``docs/CLI_REFERENCE.md`` into named top-level sections and leaf command sections."""
    lines = markdown.splitlines()
    in_fence = False
    headings: list[tuple[int, int, str]] = []

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        heading_match = re.match(r"^(#{2,3})\s+(.+?)\s*$", line)
        if heading_match:
            level = len(heading_match.group(1))
            title = heading_match.group(2).strip()
            headings.append((idx, level, title))

    top_sections: dict[str, str] = {}
    leaf_sections: dict[str, str] = {}
    code_title_re = re.compile(r"^`([^`]+)`$")

    for pos, (start_idx, level, title) in enumerate(headings):
        end_idx = len(lines)
        for next_idx, next_level, _ in headings[pos + 1 :]:
            if next_level <= level:
                end_idx = next_idx
                break
        body = "\n".join(lines[start_idx:end_idx])

        if level == 2:
            top_sections[title] = body
            code_match = code_title_re.match(title)
            if code_match:
                cmd_name = code_match.group(1)
                if cmd_name not in group_commands:
                    leaf_sections[cmd_name] = body
        elif level == 3:
            code_match = code_title_re.match(title)
            if code_match:
                leaf_sections[code_match.group(1)] = body

    return top_sections, leaf_sections


@pytest.mark.parametrize("doc_path", USER_DOCS, ids=lambda p: p.relative_to(REPO_ROOT).as_posix())
def test_user_docs_enforce_utf8_no_bom_and_lf_hygiene(doc_path: pathlib.Path) -> None:
    """Verify every user/contributor Markdown doc is valid UTF-8 without BOM and LF-only."""
    assert doc_path.is_file(), f"Missing documentation file: {doc_path}"
    raw = doc_path.read_bytes()
    rel = doc_path.relative_to(REPO_ROOT).as_posix()

    assert not raw.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM detected in {rel}"
    assert b"\r" not in raw, f"CR / CRLF line ending detected in {rel}"

    decoded = raw.decode("utf-8")
    assert decoded.strip() != "", f"Documentation file is empty: {rel}"


@pytest.mark.parametrize("doc_path", USER_DOCS, ids=lambda p: p.relative_to(REPO_ROOT).as_posix())
def test_user_docs_contain_zero_stale_tokens_and_workstation_paths(
    doc_path: pathlib.Path,
) -> None:
    """Ensure no stale v0.1.0, cli.py, D:\\ workstation paths, or retired Tier 2 portals remain."""
    text = doc_path.read_text("utf-8")
    rel = doc_path.relative_to(REPO_ROOT).as_posix()

    hits: list[str] = []
    for label, pattern in _STALE_TOKEN_PATTERNS:
        match = pattern.search(text)
        if match is not None:
            hits.append(f"{label} ({match.group(0)!r})")

    assert hits == [], f"Stale tokens found in {rel}: {', '.join(hits)}"


def test_user_docs_relative_markdown_links_and_anchors_resolve_on_disk() -> None:
    """Verify every relative file link and intra-document #anchor across all 6 docs resolves."""
    checked_file_links = 0
    checked_anchor_links = 0
    broken: list[str] = []
    anchor_cache: dict[pathlib.Path, set[str]] = {}

    def _anchors_for(path: pathlib.Path) -> set[str]:
        resolved = path.resolve()
        if resolved not in anchor_cache:
            anchor_cache[resolved] = _gfm_heading_anchors(resolved.read_text("utf-8"))
        return anchor_cache[resolved]

    for doc_path in USER_DOCS:
        rel_doc = doc_path.relative_to(REPO_ROOT).as_posix()
        text = doc_path.read_text("utf-8")
        doc_anchors = _anchors_for(doc_path)

        for target in _extract_markdown_link_targets(text):
            if target.startswith(("http://", "https://", "mailto:")):
                continue

            if target.startswith("#"):
                checked_anchor_links += 1
                slug = target[1:]
                if slug not in doc_anchors:
                    broken.append(f"{rel_doc}: broken intra-doc anchor {target!r}")
                continue

            checked_file_links += 1
            path_part, _, fragment = target.partition("#")
            resolved = (doc_path.parent / path_part).resolve()
            if not resolved.is_relative_to(REPO_ROOT):
                broken.append(f"{rel_doc}: relative link escapes repository root: {target!r}")
                continue
            if not resolved.exists():
                broken.append(f"{rel_doc}: missing relative link target {target!r}")
                continue
            if fragment and resolved.is_file() and resolved.suffix.lower() == ".md":
                checked_anchor_links += 1
                if fragment not in _anchors_for(resolved):
                    broken.append(f"{rel_doc}: missing cross-doc anchor {target!r}")

    assert broken == [], "Broken Markdown links/anchors:\n" + "\n".join(broken)
    assert checked_file_links >= 10, (
        f"Expected >= 10 relative file links, found {checked_file_links}"
    )
    assert checked_anchor_links >= 20, (
        f"Expected >= 20 intra-doc anchors, found {checked_anchor_links}"
    )


def test_cli_reference_matches_live_build_parser_version_commands_and_options() -> None:
    """Verify docs/CLI_REFERENCE.md stays 100% synced with live build_parser() and __version__."""
    cli_ref_text = (REPO_ROOT / "docs" / "CLI_REFERENCE.md").read_text("utf-8")
    parser = build_parser()
    current_version = ets2_realism.__version__

    assert f"`{current_version}`" in cli_ref_text, (
        f"Current version {current_version!r} missing from docs/CLI_REFERENCE.md"
    )
    assert f"ets2-realism {current_version}" in cli_ref_text, (
        f"Expected --version output 'ets2-realism {current_version}' in docs/CLI_REFERENCE.md"
    )

    root_flags = _collect_long_flags(parser)
    group_commands, live_leaves = _walk_cli_parser(parser)
    assert len(live_leaves) >= 18, f"Expected >= 18 CLI leaf commands, found {len(live_leaves)}"

    top_sections, doc_leaves = _extract_cli_reference_sections(cli_ref_text, group_commands)
    assert "Table of Contents" in top_sections
    assert "Global Invocation & Exit Codes" in top_sections

    for root_flag in root_flags:
        assert f"`{root_flag}`" in top_sections["Global Invocation & Exit Codes"], (
            f"Root CLI flag {root_flag!r} missing from Global Invocation & Exit Codes"
        )

    assert set(doc_leaves) == set(live_leaves), (
        f"Leaf command mismatch between docs/CLI_REFERENCE.md and build_parser(): "
        f"missing_in_docs={sorted(set(live_leaves) - set(doc_leaves))}, "
        f"extra_in_docs={sorted(set(doc_leaves) - set(live_leaves))}"
    )

    toc_section = top_sections["Table of Contents"]
    missing_items: list[str] = []
    for cmd_name, flags in sorted(live_leaves.items()):
        if f"`{cmd_name}`" not in toc_section:
            missing_items.append(f"TOC missing leaf command {cmd_name!r}")
        section_body = doc_leaves[cmd_name]
        for flag in flags:
            if f"`{flag}`" not in section_body:
                missing_items.append(f"{cmd_name}: missing option flag {flag!r}")

    assert missing_items == [], "docs/CLI_REFERENCE.md parser drift:\n" + "\n".join(missing_items)


def test_docs_lead_with_standalone_distribution_and_bundled_data_contracts() -> None:
    """Verify standalone install precedes source setup and _ets2_realism_data is documented."""
    readme = (REPO_ROOT / "README.md").read_text("utf-8")
    user_guide = (REPO_ROOT / "docs" / "USER_GUIDE.md").read_text("utf-8")
    cli_ref = (REPO_ROOT / "docs" / "CLI_REFERENCE.md").read_text("utf-8")
    arch = (REPO_ROOT / "docs" / "ARCHITECTURE.md").read_text("utf-8")

    for name, text in (("README.md", readme), ("docs/USER_GUIDE.md", user_guide)):
        for required in (
            "uv tool install",
            "pip install",
            ".whl",
            "From Source / Contributors",
            "_ets2_realism_data",
        ):
            assert required in text, f"{name} missing standalone distribution token {required!r}"
        assert text.index("uv tool install") < text.index("From Source / Contributors"), (
            f"{name} must present standalone uv tool install before From Source / Contributors"
        )
        assert text.index("pip install") < text.index("From Source / Contributors"), (
            f"{name} must present standalone pip install before From Source / Contributors"
        )

    for required in ("paths.py", "libraryfolders.vdf", "--anchor-year", "--snapshot"):
        assert required in user_guide, f"docs/USER_GUIDE.md missing {required!r}"

    for name, text in (("docs/CLI_REFERENCE.md", cli_ref), ("docs/ARCHITECTURE.md", arch)):
        for required in ("_ets2_realism_data", "paths.py", "libraryfolders.vdf"):
            assert required in text, f"{name} missing {required!r}"


def test_docs_document_v1_1_ci_coverage_summary_helpers_and_ast_quarantine() -> None:
    """Verify v1.1 CI coverage, workflow summaries, active Tier 2 portals, and AST quarantine."""
    readme = (REPO_ROOT / "README.md").read_text("utf-8")
    contributing = (REPO_ROOT / "CONTRIBUTING.md").read_text("utf-8")
    cli_ref = (REPO_ROOT / "docs" / "CLI_REFERENCE.md").read_text("utf-8")
    arch = (REPO_ROOT / "docs" / "ARCHITECTURE.md").read_text("utf-8")

    for name, text in (
        ("README.md", readme),
        ("CONTRIBUTING.md", contributing),
        ("docs/ARCHITECTURE.md", arch),
    ):
        for required in (
            "COVERAGE_CORE=sysmon",
            "--cov-fail-under=85",
            "not live_network",
            "uv build --wheel --no-build-isolation --offline",
            "publish format-summary",
            "audit format-summary",
        ):
            assert required in text, f"{name} missing v1.1 CI/summary contract {required!r}"

    for required in ("publish format-summary", "audit format-summary", "--max-chars", "--top-n"):
        assert required in cli_ref, f"docs/CLI_REFERENCE.md missing {required!r}"

    for name, text in (("CONTRIBUTING.md", contributing), ("docs/ARCHITECTURE.md", arch)):
        for required in (
            "branch = true",
            "test_live_canaries.py",
            "test_zero_gpl_dependencies_in_lockfile_and_metadata",
            "cli/audit_cmd.py",
            "publish/workflow_summary.py",
            "audit/workflow_summary.py",
        ):
            assert required in text, (
                f"{name} missing v1.1 contributor/architecture token {required!r}"
            )

    for required in (
        "sii/format.py",
        "read_stream_bounded",
        "_manifest.py",
        "_contents.py",
        "_HostLimitedTransport",
        "persist-credentials: false",
        "ROUND_HALF_UP",
        "58,000",
    ):
        assert required in arch, (
            f"docs/ARCHITECTURE.md missing v1.1 architecture token {required!r}"
        )

    for name, text in (("README.md", readme), ("docs/ARCHITECTURE.md", arch)):
        for portal in _ACTIVE_TIER2_PORTALS:
            assert portal in text, f"{name} missing active Tier 2 portal {portal!r}"
        assert "fp-d2-national-daily.csv.gz" in text, (
            f"{name} missing open CC BY 4.0 D2 fuel-prices.eu dataset reference"
        )


def test_docs_preserve_clean_room_read_only_osm_audit_boundary() -> None:
    """Verify docs state quarantined OSM audit outputs are read-only and never build inputs."""
    boundary_re = re.compile(
        r"(?i)never(?:\s+\*\*|\*\*\s+|\s+used\s+as)?\s+(?:an?\s+)?inputs?\s+to\s+mod\s+builds"
        r"|never\s+an\s+input\s+to\s+mod\s+builds"
        r"|\*\*never\*\*\s+inputs?\s+to\s+mod\s+builds"
    )
    read_only_re = re.compile(r"(?i)read-only")

    for rel_path in (
        "README.md",
        "CONTRIBUTING.md",
        "docs/CLI_REFERENCE.md",
        "docs/ARCHITECTURE.md",
    ):
        text = (REPO_ROOT / rel_path).read_text("utf-8")
        assert read_only_re.search(text) is not None, (
            f"{rel_path} must state that OSM speed auditing is read-only"
        )
        assert boundary_re.search(text) is not None, (
            f"{rel_path} must state that quarantined OSM audit data is never an input to mod builds"
        )


def test_docs_document_coach_bus_speed_limit_policy_and_stay_taint_free() -> None:
    """Verify Coach (bus) policy docs in USER_GUIDE.md and README.md stay concise and taint-free."""
    user_guide_path = REPO_ROOT / "docs" / "USER_GUIDE.md"
    readme_path = REPO_ROOT / "README.md"
    user_guide = user_guide_path.read_text("utf-8")
    readme = readme_path.read_text("utf-8")

    heading = "## 7. Coach (`bus`) Speed-Limit Policy"
    assert heading in user_guide, (
        f"Missing Coach policy section heading {heading!r} in USER_GUIDE.md"
    )
    section_tail = user_guide.split(heading, 1)[1]
    section_body = heading + section_tail.split("\n## ", 1)[0]

    for token in (
        "M3 Class III",
        "2002/85/EC",
        "Tempo-100",
        "60 mph",
        "Finland",
        "Estonia",
        "Lithuania",
        "Latvia",
        "motorway.urban_limit",
        "data/laws/countries/",
        "225",
        "170",
        "ADR 65/00",
        "ProMods",
        "non-EU",
        "zero invented",
        "winter",
        "GL",
        "PS",
        "no-motorway",
    ):
        assert token in section_body, f"Missing Coach policy token {token!r} in USER_GUIDE.md §7"

    table_rows = [line for line in section_body.splitlines() if line.startswith("| ")]
    assert len(table_rows) <= 20, (
        f"USER_GUIDE.md §7 must not duplicate a 225-row lookup table ({len(table_rows)} rows)"
    )

    cap_heading = "### Key Technical Capabilities"
    assert cap_heading in readme
    cap_block = readme.split(cap_heading, 1)[1].split("\n---", 1)[0]
    coach_bullets = [
        line for line in cap_block.splitlines() if line.startswith("- ") and "Coach (`bus`)" in line
    ]
    assert len(coach_bullets) == 1, "README.md must include exactly one Coach (`bus`) bullet"
    coach_bullet = coach_bullets[0]
    for token in (
        "M3 Class III",
        "Tempo-100",
        "2002/85/EC",
        "60 mph",
        "Finland",
        "Estonia",
        "225/225",
        "non-EU",
        "docs/USER_GUIDE.md#7-coach-bus-speed-limit-policy",
    ):
        assert token in coach_bullet, f"Missing Coach policy token {token!r} in README.md bullet"

    for label, payload in (
        ("docs/USER_GUIDE.md", user_guide_path.read_bytes()),
        ("README.md#coach-bullet", coach_bullet.encode("utf-8")),
    ):
        collector = ValidationCollector()
        check_license_taint_bytes(payload, label, collector)
        report = collector.build_report(label, "workshop")
        assert report.ok is True, f"License taint detected in {label}: {report.issues}"
        assert report.issues == []


def test_docs_document_v2_0_publishing_baseline_and_structural_architecture() -> None:
    """Verify v2.0 README/ARCHITECTURE/CONTRIBUTING sync and clean-room WORKSHOP_PUBLISHING.md."""
    readme = (REPO_ROOT / "README.md").read_text("utf-8")
    arch = (REPO_ROOT / "docs" / "ARCHITECTURE.md").read_text("utf-8")
    contributing = (REPO_ROOT / "CONTRIBUTING.md").read_text("utf-8")
    workshop_pub_path = REPO_ROOT / "docs" / "WORKSHOP_PUBLISHING.md"

    for token in (
        "docs/WORKSHOP_PUBLISHING.md",
        "ci.yml",
        "phase-a-release.yml",
        "workshop-spike.yml",
        "osm-speed-audit.yml",
        "baseline diff",
        "baseline refresh",
        "publish local-sync",
        "scripts/local_workshop_sync.",
        "vars.ENABLE_CLOUD_PHASE_B",
    ):
        assert token in readme, f"README.md missing v2.0 documentation token {token!r}"
    assert "All three workflows" not in readme, "README.md still mentions 'All three workflows'"
    assert "v1.1 check suite" not in readme, "README.md still mentions stale 'v1.1 check suite'"

    assert re.search(r"\*\*90\*\*|90 modules", arch) is None, (
        "docs/ARCHITECTURE.md must not hardcode the stale 90 Python module count"
    )
    for token in ("12 subpackages", "paths.py", "baseline/diff.py", "baseline/refresh.py"):
        assert token in arch, (
            f"docs/ARCHITECTURE.md missing v2.0 structural/baseline token {token!r}"
        )

    baseline_rows = [line for line in arch.splitlines() if line.startswith("| `baseline/` |")]
    assert len(baseline_rows) == 1, "Expected exactly one `baseline/` row in AST DAG wall table"
    baseline_row = baseline_rows[0]
    assert "none AST-enforced" not in baseline_row
    for forbidden_imp in (
        "httpx",
        "openpyxl",
        "normalize",
        "registry",
        "fetch",
        "package",
        "validate",
        "merge",
        "publish",
        "audit",
        "cli",
    ):
        assert f"`{forbidden_imp}`" in baseline_row, (
            f"docs/ARCHITECTURE.md baseline/ AST wall row missing `{forbidden_imp}`"
        )

    for token in (
        "dry_run",
        "target_edition",
        "force_publish_override",
        "vars.ENABLE_CLOUD_PHASE_B",
        "publish local-sync",
        "docs/WORKSHOP_PUBLISHING.md",
    ):
        assert token in contributing, (
            f"CONTRIBUTING.md missing v2.0 maintainer workflow token {token!r}"
        )
    assert re.search(r"\bforce_run\b", contributing) is None, (
        "CONTRIBUTING.md still mentions retired force_run workflow_dispatch input"
    )

    collector = ValidationCollector()
    check_license_taint_bytes(
        workshop_pub_path.read_bytes(), "docs/WORKSHOP_PUBLISHING.md", collector
    )
    report = collector.build_report("docs/WORKSHOP_PUBLISHING.md", "workshop")
    assert report.ok is True, (
        f"License taint detected in docs/WORKSHOP_PUBLISHING.md: {report.issues}"
    )
    assert report.issues == []


def test_docs_document_v2_1_sysmon_branch_coverage_promods_sync_and_version_parity() -> None:
    """Verify v2.1 live version parity, Python 3.14 sysmon branch coverage, ProMods sync & taint."""
    raw_pyproject = cast(
        dict[str, object],
        tomllib.loads((REPO_ROOT / "pyproject.toml").read_text("utf-8")),
    )
    project_obj = raw_pyproject.get("project")
    assert isinstance(project_obj, dict)
    project = cast(dict[str, object], project_obj)
    live_version = project.get("version")
    assert isinstance(live_version, str)
    assert bool(live_version.strip()), "[project].version must be non-empty"
    assert live_version == ets2_realism.__version__

    # Verify adjacency boundary of the legacy 1.1.0 stale-token regex.
    legacy_110_pattern = dict(_STALE_TOKEN_PATTERNS)["legacy version 1.1.0"]
    assert legacy_110_pattern.search("version 1.1.0") is not None
    assert legacy_110_pattern.search("ets2_country_realism-1.1.0-py3-none-any.whl") is not None
    assert legacy_110_pattern.search(f"version {live_version}") is None
    assert legacy_110_pattern.search("version 11.1.0") is None

    readme = (REPO_ROOT / "README.md").read_text("utf-8")
    contributing = (REPO_ROOT / "CONTRIBUTING.md").read_text("utf-8")
    user_guide = (REPO_ROOT / "docs" / "USER_GUIDE.md").read_text("utf-8")
    cli_ref = (REPO_ROOT / "docs" / "CLI_REFERENCE.md").read_text("utf-8")
    arch = (REPO_ROOT / "docs" / "ARCHITECTURE.md").read_text("utf-8")

    expected_wheel = f"ets2_country_realism-{live_version}-py3-none-any.whl"
    for name, text in (
        ("README.md", readme),
        ("docs/USER_GUIDE.md", user_guide),
        ("docs/CLI_REFERENCE.md", cli_ref),
    ):
        assert expected_wheel in text, f"{name} missing live wheel filename {expected_wheel!r}"
    assert live_version in arch, f"docs/ARCHITECTURE.md missing live version {live_version!r}"

    for name, text in (
        ("README.md", readme),
        ("CONTRIBUTING.md", contributing),
        ("docs/ARCHITECTURE.md", arch),
    ):
        for token in ("Python 3.14", "--cov-branch", "compat-py312"):
            assert token in text, f"{name} missing v2.1 coverage/compat token {token!r}"

    for name, text in (("README.md", readme), ("docs/ARCHITECTURE.md", arch)):
        for token in ("publish/smoke_probe.py", "publish/promods_sync.py", "publish local-sync"):
            assert token in text, f"{name} missing v2.1 publishing module/CLI token {token!r}"

    for rel_path in ("docs/USER_GUIDE.md", "docs/WORKSHOP_PUBLISHING.md"):
        doc_path = REPO_ROOT / rel_path
        collector = ValidationCollector()
        check_license_taint_bytes(doc_path.read_bytes(), rel_path, collector)
        report = collector.build_report(rel_path, "workshop")
        assert report.ok is True, f"License taint detected in {rel_path}: {report.issues}"
        assert report.issues == []
