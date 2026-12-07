---
phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
reviewed: 2026-12-07T10:26:38Z
depth: deep
files_reviewed: 18
files_reviewed_list:
  - src/ets2_realism/cli/_common.py
  - src/ets2_realism/publish/workflow_summary.py
  - src/ets2_realism/publish/__init__.py
  - src/ets2_realism/cli/publish_cmd.py
  - src/ets2_realism/audit/workflow_summary.py
  - src/ets2_realism/audit/__init__.py
  - src/ets2_realism/cli/audit_cmd.py
  - tests/test_workflow_summary.py
  - tests/test_cli_scaffold.py
  - tests/test_publish_workflow.py
  - .github/workflows/ci.yml
  - .github/workflows/phase-a-release.yml
  - .github/workflows/osm-speed-audit.yml
  - README.md
  - CONTRIBUTING.md
  - docs/USER_GUIDE.md
  - docs/CLI_REFERENCE.md
  - docs/ARCHITECTURE.md
findings:
  critical: 1
  warning: 3
  info: 3
  total: 7
  necessity: 1
status: issues_found
---

# Phase 10: Code Review Report

**Reviewed:** 2026-12-07T10:26:38Z
**Depth:** deep
**Files Reviewed:** 18
**Status:** issues_found

## Summary

Deep adversarial review of Phase 10 (`f7d6e8a..HEAD`) across the quarantined workflow summary helpers (`publish/workflow_summary.py`, `audit/workflow_summary.py`, `cli/_common.py`, `cli/publish_cmd.py`, `cli/audit_cmd.py`), GitHub Actions workflows (`.github/workflows/ci.yml`, `phase-a-release.yml`, `osm-speed-audit.yml`), contract/unit test suites, and v1.1 release documentation (`README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`). Cross-file dependencies (`publish/changelog.py`, `publish/release.py`, `audit/osm_speeds.py`, `audit/models.py`, `audit/taint.py`, `fetch/models.py`, `paths.py`, `cli/{registry,package,compose,fetch}_cmd.py`, `pyproject.toml`, and `tests/test_wheel_packaging.py`) were traced at `depth: deep`. Planning artifacts (including `.planning/config.json`, verified aligned to `"project_code": "ETS2R"`) were excluded from `files_reviewed_list` per `.planning/` scope filtering.

**What passed cleanly:**
- **AST Quarantine Walls:** Zero cross-imports between `publish/` and `audit/`; `cli/audit_cmd.py` remains the sole repository importer of `ets2_realism.audit`; `paths.py` remains a stdlib-only leaf; `ruff check`, `ruff format --check`, `basedpyright` (strict), `ets2-realism audit taint`, and all 60 targeted Phase 10 tests pass.
- **Supply-Chain Action Pins & Workflow Hygiene:** All three pinned 40-char commit SHAs (`actions/checkout@11d5960a326750d5838078e36cf38b85af677262` v4.4.0, `astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86` v5.4.2, `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02` v4.6.2) were verified as genuine upstream commits; read-only workflows set `persist-credentials: false`; all workflows contain zero `${{` interpolation inside `run:` blocks and zero inline Python.
- **Documentation Accuracy:** All five v1.1 docs match live `build_parser()` flags/defaults, verified repo counts (`90` src modules, `12` CLI modules, `52` test modules, `225` laws, `151` currencies, `119` aliases, `187` Tier 3 baselines, `460` boards, `43` locales), and taint scanner rules.

**Key concerns requiring attention:**
1. **BLOCKER (`CR-01`):** `.github/workflows/ci.yml:60` runs `uv pip install --offline "$WHEEL_PATH"`, which fails unconditionally (reproduced locally, exit `1`) because `uv sync --locked` does not populate PyPI Simple API / `.whl.metadata` cache entries required by `uv pip install --offline`. This will break every PR and push CI run.
2. **Warnings (`WR-01`–`WR-03`):** `render_osm_audit_issue_body()` can exceed `max_chars` by 1 character on exact-length no-trailing-LF or small-cap inputs; `_sanitize_markdown_inline()` has a backslash-escape bypass allowing Markdown link injection (`\[click\](url)` -> `\\[click\\](url)`) and GFM table breakage (`a\|b` -> `a\\|b`); and `cli/audit_cmd.py:163-168` contains redundant `isinstance(..., bool)` guards on `argparse(type=int)` values already guarded in the public renderers.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Offline wheel smoke test in `ci.yml` fails dependency resolution after `uv sync --locked`

**File:** `.github/workflows/ci.yml:57-60`
**Classification:** BLOCKER
**Issue:** Line 60 runs `uv pip install --python "$TMP_SMOKE_DIR/venv/bin/python" --offline "$WHEEL_PATH"` against an empty virtualenv, assuming the prior `uv sync --locked` step warmed all cache entries required by `uv pip install --offline`. Reproducing this exact sequence locally against the workspace's warmed `uv` cache fails immediately with exit code `1`:
```text
No solution found when resolving dependencies:
Because ... pillow==13.0.0 needs to be downloaded from a registry, we can
conclude that pillow>=12.0.0 cannot be used.
hint: Packages were unavailable because the network was disabled.
```
Root cause: `uv sync --locked` downloads pinned wheel artifacts directly from `uv.lock` URLs without populating PyPI Simple API index or `.whl.metadata` cache files. `uv pip install --offline` ignores `uv.lock` and tries to resolve the wheel's unconstrained version ranges (`pillow>=12,<14`, `httpx>=0.28,<0.29`, etc.) from cached registry metadata, which is absent on a fresh `ubuntu-latest` runner. Every PR and push to `master`/`main` will fail CI at this step.
**Fix:** Pre-populate the isolated smoke virtualenv's locked runtime dependencies directly from `uv.lock` offline (`--no-dev --no-install-project`), then install only the built standalone wheel with `--no-deps` (verified locally to exit `0` 100% offline while preserving `tests/test_cli_scaffold.py` contract checks):
```yaml
          uv venv "$TMP_SMOKE_DIR/venv" --python 3.12
          UV_PROJECT_ENVIRONMENT="$TMP_SMOKE_DIR/venv" uv sync --locked --offline --no-dev --no-install-project
          WHEEL_PATH=$(ls -1 "$GITHUB_WORKSPACE"/dist-wheel/ets2_country_realism-*.whl | head -n 1)
          test -f "$WHEEL_PATH"
          uv pip install --python "$TMP_SMOKE_DIR/venv/bin/python" --offline --no-deps "$WHEEL_PATH"
```

## Warnings

### WR-01: `render_osm_audit_issue_body()` can exceed `max_chars` by 1 character at exact-length and small-cap boundaries

**File:** `src/ets2_realism/audit/workflow_summary.py:88-100`
**Classification:** WARNING
**Issue:** `render_osm_audit_issue_body()` calls `truncate_markdown_for_github_issue(normalized, max_chars=max_chars, ...)` and then appends `"\n"` if `not truncated.endswith("\n")` (lines 98-99). When either (a) `len(normalized) == max_chars` without a trailing newline (reproduced: `render_osm_audit_issue_body("x" * 58000, max_chars=58000)` returns `58001` chars), or (b) `max_chars` is smaller than the truncation footer so `truncate_markdown_for_github_issue()` slices before the footer's trailing newline (reproduced: `render_osm_audit_issue_body("A" * 200 + "\n", max_chars=50)` returns `51` chars), the returned string violates `len(result) <= max_chars`. Because `cli/_common.py:70-71` (`_emit_text_output()`) also appends `"\n"` if absent, the output must both end with `"\n"` and stay within `max_chars`.
**Fix:** Ensure `normalized` ends with `"\n"` before truncation and clamp any non-newline fallback slice to `max_chars - 1` plus `"\n"`, then add boundary tests in `tests/test_workflow_summary.py`:
```python
    normalized = markdown_text.replace("\r\n", "\n").replace("\r", "\n")
    if not normalized.endswith("\n"):
        normalized = f"{normalized}\n"
    safe_artifact_name = (
        _sanitize_markdown_inline(artifact_name, max_len=_MAX_ARTIFACT_NAME_LEN)
        or "osm-speed-drift-report"
    )
    truncated = truncate_markdown_for_github_issue(
        normalized,
        max_chars=max_chars,
        artifact_name=safe_artifact_name,
    )
    if not truncated.endswith("\n"):
        return f"{truncated[: max_chars - 1]}\n"
    return truncated
```

### WR-02: Markdown inline sanitizer backslash-escape bypass allows link injection and GFM table breakage

**File:** `src/ets2_realism/publish/workflow_summary.py:109-135` (via `src/ets2_realism/publish/changelog.py:62-75`) and `src/ets2_realism/audit/workflow_summary.py:66-71` (via `src/ets2_realism/audit/osm_speeds.py:112-125`)
**Classification:** WARNING
**Issue:** Both `_sanitize_markdown_inline()` helpers escape `|`, `[`, and `]` by prepending `\` without first escaping literal backslashes (`\` -> `\\`). Reproduced against both functions:
- `r"\[click\](https://evil.example)"` becomes `\\[click\\](https://evil.example)`. In CommonMark / GitHub Flavored Markdown, `\\` parses as an escaped literal backslash, leaving `[` and `]` **unescaped** and rendering an active clickable hyperlink `\<a href="https://evil.example">click\</a>` in GitHub Actions step summaries, Release PR bodies, and rolling `osm-audit` Issues.
- `r"col1\|col2"` becomes `col1\\|col2`, breaking out of a GFM table cell in `render_osm_speed_drift_markdown()`.
**Fix:** Escape `\` to `\\` first in both `src/ets2_realism/publish/changelog.py:65` and `src/ets2_realism/audit/osm_speeds.py:115`, and add regression tests in `tests/test_workflow_summary.py`:
```python
    escaped = (
        collapsed.replace("\\", "\\\\")
        .replace("`", "'")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("|", "\\|")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )
```

### WR-03: Impossible-state guard — `isinstance(..., bool)` checks in `_handle_audit_format_summary()`

**File:** `src/ets2_realism/cli/audit_cmd.py:163-168`
**Category:** necessity
**Classification:** WARNING
**Issue:** `_handle_audit_format_summary()` is a private CLI handler dispatched solely by `argparse`, where `--max-chars` and `--top-n` are registered with `type=int` (`src/ets2_realism/cli/audit_cmd.py:341, 356`). `int(...)` cannot return a `bool` (`int("True")` raises `ValueError` and exits `2` inside `argparse`), and the underlying public library functions (`render_osm_audit_step_summary_markdown()` at `src/ets2_realism/audit/workflow_summary.py:47` and `render_osm_audit_issue_body()` at `src/ets2_realism/audit/workflow_summary.py:85`) already enforce `isinstance(..., bool)` for direct Python callers.
**Fix:** Simplify lines 163 and 166 to `if max_chars <= 0:` and `if top_n < 0:` while retaining the `bool` checks in `src/ets2_realism/audit/workflow_summary.py`.

## Info

### IN-01: `load_fetch_summary_json` omitted from `publish/workflow_summary.py:__all__` and `publish/__init__.py`

**File:** `src/ets2_realism/publish/workflow_summary.py:38, 210-214`
**Issue:** `load_fetch_summary_json()` is declared as a public function and imported directly by `src/ets2_realism/cli/publish_cmd.py:30` and `tests/test_workflow_summary.py:36`, yet it is missing from `workflow_summary.__all__` and `src/ets2_realism/publish/__init__.py:__all__`.
**Fix:** Add `"load_fetch_summary_json"` to `publish/workflow_summary.py:__all__` (and re-export it in `publish/__init__.py` in sorted order) so the public export surface is consistent.

### IN-02: `_extract_embedded_python_snippets()` regex in `tests/test_publish_workflow.py` misses minor Python invocation variants

**File:** `tests/test_publish_workflow.py:55-75`
**Issue:** `heredoc_re`, `inline_c_re`, and `stdin_dash_re` match `python`/`python3` immediately followed by `-` or `-c`, so variants such as `python3.12 -c '...'`, `python -u -c '...'`, or `python <<'PY'` (heredoc without `-`) would not be caught by the zero-inline-Python contract test. All three current workflows contain zero inline Python of any form.
**Fix:** Broaden the interpreter prefix to `\bpython(?:3(?:\.\d+)?)?\b` with optional short flags (`(?:\s+-[BuESsI]+)*`) and allow optional `-` before `<<`.

### IN-03: `uv run --offline` consistency and single-wheel glob check in `.github/workflows/ci.yml`

**File:** `.github/workflows/ci.yml:33-44, 58`
**Issue:** Lines 33, 36, 39, and 44 invoke `uv run ...` without `--offline` (unlike line 47 and `.github/workflows/phase-a-release.yml:45-48`), and line 58 uses `ls -1 ... | head -n 1` instead of asserting a single built wheel via a bash glob array.
**Fix:** Add `--offline` to `uv run` quality-gate invocations (updating `tests/test_cli_scaffold.py` / `tests/test_publish_workflow.py` assertions if `uv run pytest` changes) and validate `wheels=("$GITHUB_WORKSPACE"/dist-wheel/ets2_country_realism-*.whl); [ "${#wheels[@]}" -eq 1 ]; WHEEL_PATH="${wheels[0]}"`.

---

_Reviewed: 2026-12-07T10:26:38Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_
