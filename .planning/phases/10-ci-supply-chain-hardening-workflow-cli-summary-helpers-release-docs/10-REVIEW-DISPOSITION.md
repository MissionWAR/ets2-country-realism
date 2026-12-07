---
phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
updated: "2026-12-07T10:32:00Z"
review_file: 10-REVIEW.md
counts:
  total: 7
  open: 0
  fixed: 6
  skipped: 0
  deferred: 1
findings:
  - id: CR-01
    severity: critical
    disposition: fixed
    title: "Offline wheel smoke test in `ci.yml` fails dependency resolution after `uv sync --locked`"
    source: "Fixed in 35a6ca2: added UV_PROJECT_ENVIRONMENT=\"$TMP_SMOKE_DIR/venv\" uv sync --locked --offline --no-dev --no-install-project + uv pip install --offline --no-deps \"$WHEEL_PATH\" and contract checks in tests/test_cli_scaffold.py"
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "`render_osm_audit_issue_body()` can exceed `max_chars` by 1 character at exact-length and small-cap boundaries"
    source: "Fixed in 35a6ca2: normalized trailing LF before truncation and clamped non-LF fallback slice to max_chars - 1 + '\\n' with 58000/50/1 boundary tests"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "Markdown inline sanitizer backslash-escape bypass allows link injection and GFM table breakage"
    source: "Fixed in 35a6ca2: escaped '\\\\' first in both publish/changelog.py and audit/osm_speeds.py _sanitize_markdown_inline() with regression tests"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "Impossible-state guard — `isinstance(..., bool)` checks in `_handle_audit_format_summary()`"
    source: "Fixed in 35a6ca2: removed redundant bool checks in private argparse handler while preserving bool checks in public audit/workflow_summary.py"
  - id: IN-01
    severity: info
    disposition: fixed
    title: "`load_fetch_summary_json` omitted from `publish/workflow_summary.py:__all__` and `publish/__init__.py`"
    source: "Fixed in 35a6ca2: exported load_fetch_summary_json in publish/workflow_summary.py:__all__ and publish/__init__.py:__all__"
  - id: IN-02
    severity: info
    disposition: fixed
    title: "`_extract_embedded_python_snippets()` regex in `tests/test_publish_workflow.py` misses minor Python invocation variants"
    source: "Fixed in 35a6ca2: broadened regexes to match python3.12, short flags (-u, etc.), and bare python <<'EOF' heredocs with unit tests"
  - id: IN-03
    severity: info
    disposition: deferred
    title: "`uv run --offline` consistency and single-wheel glob check in `.github/workflows/ci.yml`"
    source: "Single-wheel bash array check fixed in 35a6ca2; keeping uv run ruff/basedpyright/pytest spelling verbatim to match test_cli_scaffold.py & D-05 spec"
---

# Phase 10: Code Review Disposition Ledger

**Review:** [10-REVIEW.md](./10-REVIEW.md)
**Status:** `0` open (`6` fixed in `35a6ca2`, `1` partially fixed / remaining cosmetic flag spelling deferred)

| ID | Severity | Disposition | Source / Resolution |
| --- | --- | --- | --- |
| CR-01 | critical | fixed | Fixed in `35a6ca2`: `UV_PROJECT_ENVIRONMENT="$TMP_SMOKE_DIR/venv" uv sync --locked --offline --no-dev --no-install-project` + `uv pip install --offline --no-deps "$WHEEL_PATH"` + `tests/test_cli_scaffold.py` assertions |
| WR-01 | warning | fixed | Fixed in `35a6ca2`: normalize trailing LF before truncation + clamp fallback slice to `max_chars - 1` + `\n` + boundary tests (`58000`, `50`, `1`) |
| WR-02 | warning | fixed | Fixed in `35a6ca2`: escape `\\` first in both `publish/changelog.py` and `audit/osm_speeds.py` `_sanitize_markdown_inline()` + regression tests |
| WR-03 | warning | fixed | Fixed in `35a6ca2`: removed redundant `isinstance(..., bool)` in private `cli/audit_cmd.py::_handle_audit_format_summary()` |
| IN-01 | info | fixed | Fixed in `35a6ca2`: added `load_fetch_summary_json` to `publish/workflow_summary.py:__all__` and `publish/__init__.py:__all__` |
| IN-02 | info | fixed | Fixed in `35a6ca2`: broadened `_extract_embedded_python_snippets()` regexes for `python3.12`, short flags, and bare heredocs + unit tests |
| IN-03 | info | deferred | Single-wheel bash array check fixed in `35a6ca2`; `uv run ruff/basedpyright/pytest` kept verbatim to match `D-05` / `test_cli_scaffold.py` |
