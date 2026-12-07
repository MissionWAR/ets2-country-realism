---
phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
plan: "01"
subsystem: publish-cli
tags: [workflow-summary, publish-cli, markdown-sanitization, github-output, ast-quarantine, tdd]

requires:
  - phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
    provides: Modular cli/ package (cli/_common.py, cli/publish_cmd.py), publish/changelog.py sanitization & rollup constants, dynamic AST DAG isolation walls
provides:
  - Quarantined src/ets2_realism/publish/workflow_summary.py (render_fetch_step_summary_markdown, render_release_pr_body_markdown, render_release_github_outputs, load_fetch_summary_json)
  - Shared _emit_text_output() helper in src/ets2_realism/cli/_common.py with atomic overwrite and inode-preserving UTF-8 LF append
  - ets2-realism publish format-summary CLI subcommand (--mode step-summary|pr-body|github-output, --fetch-summary, --release-summary, --out, --append)
  - Dedicated 22-test unit + CLI suite in tests/test_workflow_summary.py
affects: [10-02, 10-04, 10-06]

actuals:
  tokens: 9200
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - Quarantined workflow summary renderers importing only stdlib + normalize.currencies + publish.{changelog,release}
    - Shared _emit_text_output() with CRLF/CR-to-LF normalization, atomic overwrite via _write_bytes_atomic, and inode-preserving append for $GITHUB_STEP_SUMMARY / $GITHUB_OUTPUT

key-files:
  created:
    - src/ets2_realism/publish/workflow_summary.py
    - tests/test_workflow_summary.py
  modified:
    - src/ets2_realism/cli/_common.py
    - src/ets2_realism/publish/__init__.py
    - src/ets2_realism/cli/publish_cmd.py

key-decisions:
  - "Reused _sanitize_markdown_inline and _EXTENDED_FX_ALERT_ROLLUP_THRESHOLD from publish/changelog.py and EXTENDED_GLOBAL_CURRENCIES from normalize/currencies.py with zero fetch/ or audit/ imports (D-01)"
  - "Centralized stdout/atomic-overwrite/inode-preserving-append UTF-8 LF emission in cli/_common.py::_emit_text_output so both publish format-summary and Wave 2 audit format-summary share one hardened emitter"
  - "Enforced fail-fast validation on step-summary and github-output inputs while preserving graceful pr-body fallback when --fetch-summary is absent on disk (D-02)"

patterns-established:
  - "Workflow summary CLI contract: --mode {step-summary,pr-body,github-output}, optional --out/--append (rejecting --append without --out), strict JSON object and Pydantic validation"

requirements-completed: [CI-01]

coverage:
  - id: D1
    description: "Quarantined src/ets2_realism/publish/workflow_summary.py implementing step-summary, pr-body, and github-output renderers with sanitization, rollup threshold 5 vs 6, and zero fetch/audit imports"
    requirement: "CI-01"
    verification:
      - kind: unit
        ref: "tests/test_workflow_summary.py + tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false
  - id: D2
    description: "Shared _emit_text_output() helper in cli/_common.py and ets2-realism publish format-summary CLI subcommand with graceful pr-body fallback and fail-fast error handling"
    requirement: "CI-01"
    verification:
      - kind: integration
        ref: "tests/test_workflow_summary.py (22 passed) + tests/test_publish_release.py + tests/test_cli_scaffold.py (52 passed)"
        status: pass
    human_judgment: false

duration: 20 min
completed: 2026-12-07
status: complete
---

# Phase 10 Plan 01: Phase A Workflow Summary Renderers & `publish format-summary` CLI Summary

**Quarantined Phase A workflow summary module (`publish/workflow_summary.py`), shared `_emit_text_output()` CLI emitter, `ets2-realism publish format-summary` subcommand, and 22-test unit/CLI suite**

## Performance

- **Duration:** ~20 min active execution (subagent hit Windows missed-wakeup after Task 2 verification completed in 153.57s)
- **Started:** 2026-12-06T23:49:53Z
- **Completed:** 2026-12-07T00:57:00Z
- **Tasks:** 2
- **Files modified:** 5 (`+1018 / -1`)

## Accomplishments

- Implemented `src/ets2_realism/publish/workflow_summary.py` with `render_fetch_step_summary_markdown()`, `render_release_pr_body_markdown()`, `render_release_github_outputs()`, and `load_fetch_summary_json()`, reusing `_sanitize_markdown_inline`, `_EXTENDED_FX_ALERT_ROLLUP_THRESHOLD`, `EXTENDED_GLOBAL_CURRENCIES`, and `PhaseAReleaseSummary` with zero `fetch/` or `audit/` imports.
- Added `_emit_text_output()` to `src/ets2_realism/cli/_common.py` supporting stdout emission, atomic overwrite via `_write_bytes_atomic()`, and inode-preserving UTF-8 LF append (`--out --append`) suitable for `$GITHUB_STEP_SUMMARY` and `$GITHUB_OUTPUT`.
- Re-exported the three renderers alphabetically in `src/ets2_realism/publish/__init__.py` and registered `ets2-realism publish format-summary` in `src/ets2_realism/cli/publish_cmd.py`.
- Created a comprehensive 22-test suite in `tests/test_workflow_summary.py` verifying all 3 modes, legacy counter fallback keys, extended-FX rollup boundary (5 vs 6), stale Tier 3 handling, Markdown/GitHub-output injection guards, CRLF/CR-to-LF normalization, missing/corrupt input fail-fast behavior, and graceful `pr-body` fallback.

## TDD Evidence & Task Commits

1. **Task 1 (RED):** `c407bdb` (`test(10-01): add failing happy-path tests for publish format-summary`)
   - Verified via `check tdd-red-evidence` on `.gsd/tdd-evidence/10-01/task1-red.json` → `RED_EVIDENCE_OK` (`3 failed`, exit 1: `assert 2 == 0` because `publish format-summary` was not yet registered).
2. **Task 1 (GREEN):** `6b3ddd9` (`feat(10-01): implement publish format-summary CLI and quarantined workflow summary renderers`)
3. **Task 2 (Tests):** `98e652d` (`test(10-01): add comprehensive unit, boundary, and CLI tests for publish format-summary`)

## Verification Results

- `uv run --offline ruff check` → `All checks passed!`
- `uv run --offline ruff format --check` → `150 files already formatted`
- `uv run --offline basedpyright` → `0 errors, 0 warnings, 0 notes`
- `uv run --offline python -u -m pytest tests/test_workflow_summary.py tests/test_publish_release.py tests/test_cli_scaffold.py -x -v` → `52 passed in 153.57s` (including `test_phase5_ast_dag_isolation_walls` and all 22 `test_workflow_summary.py` tests)

## Files Created/Modified

- `src/ets2_realism/cli/_common.py` — Added `_emit_text_output()` and exported in `__all__`.
- `src/ets2_realism/publish/workflow_summary.py` — New quarantined Phase A workflow summary renderers and strict JSON loader.
- `src/ets2_realism/publish/__init__.py` — Re-exported `render_fetch_step_summary_markdown`, `render_release_github_outputs`, and `render_release_pr_body_markdown`.
- `src/ets2_realism/cli/publish_cmd.py` — Added `_handle_publish_format_summary()` and registered `publish format-summary`.
- `tests/test_workflow_summary.py` — Added 22 unit and CLI tests covering all modes, boundaries, sanitization, and error paths.

## Decisions Made

- Reused `_sanitize_markdown_inline` and `_EXTENDED_FX_ALERT_ROLLUP_THRESHOLD` from `publish/changelog.py` to keep changelog and workflow summary behavior 100% consistent without crossing AST quarantine walls.
- Placed `_emit_text_output()` in `cli/_common.py` so Wave 2 (`audit format-summary`) reuses the exact same atomic/inode-preserving UTF-8 LF writer.

## Deviations from Plan

None - plan executed as written. (Parent orchestrator executed git commits and GSD state/roadmap updates because subagents lack interactive MCP/BypassSandbox permissions on Windows.)

## Issues Encountered

- Subagent hit Windows missed-wakeup notification after Task 2 `pytest` (`52 passed`) exited; parent verified full task log (`task-80.log`), committed Task 2 (`98e652d`), and finalized `10-01-SUMMARY.md`.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Ready for Wave 2 (`10-02`: `audit/workflow_summary.py` and `ets2-realism audit format-summary`), reusing `_emit_text_output()` from `cli/_common.py`.

## Self-Check: PASSED

- Created files exist: `src/ets2_realism/publish/workflow_summary.py`, `tests/test_workflow_summary.py`
- Plan commits present on branch: `c407bdb` (RED), `6b3ddd9` (GREEN), `98e652d` (Task 2)
- All linters, strict typechecks, and 52 targeted tests passed (`0` failures).

---
*Phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs*
*Completed: 2026-12-07*
