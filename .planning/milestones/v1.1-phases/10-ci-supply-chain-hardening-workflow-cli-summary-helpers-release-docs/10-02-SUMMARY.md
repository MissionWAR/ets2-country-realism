---
phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
plan: "02"
subsystem: audit-cli
tags: [workflow-summary, audit-cli, osm-speed-audit, markdown-sanitization, github-output, ast-quarantine, tdd]

requires:
  - phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
    provides: Shared _emit_text_output() in cli/_common.py and tests/test_workflow_summary.py foundation (Plan 10-01)
provides:
  - Quarantined src/ets2_realism/audit/workflow_summary.py (render_osm_audit_github_outputs, render_osm_audit_step_summary_markdown, render_osm_audit_issue_body)
  - audit/__init__.py re-exports in sorted __all__
  - ets2-realism audit format-summary CLI subcommand in src/ets2_realism/cli/audit_cmd.py (sole repo importer of ets2_realism.audit)
  - 11 new audit unit/boundary/CLI tests in tests/test_workflow_summary.py (33 total workflow summary tests)
affects: [10-03, 10-04, 10-06]

actuals:
  tokens: 8500
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - Quarantined audit workflow summary renderers importing only stdlib + audit.models + audit.osm_speeds (zero publish/ or fetch/ imports)
    - Local _format_github_output_line() guard preserving strict publish/ <-> audit/ AST quarantine wall

key-files:
  created:
    - src/ets2_realism/audit/workflow_summary.py
  modified:
    - src/ets2_realism/audit/__init__.py
    - src/ets2_realism/cli/audit_cmd.py
    - tests/test_workflow_summary.py

key-decisions:
  - "Kept _format_github_output_line() local to audit/workflow_summary.py instead of importing from publish/workflow_summary.py so publish/ <-> audit/ AST isolation remains completely watertight (D-01)"
  - "Kept src/ets2_realism/cli/audit_cmd.py as the sole repository importer of ets2_realism.audit while reusing _emit_text_output() from cli/_common.py"
  - "Validated --top-n >= 0 and --max-chars > 0 (rejecting bool) before I/O and delegated 58,000-char line-boundary truncation to truncate_markdown_for_github_issue()"

patterns-established:
  - "Quarantined audit CLI format-summary contract: --mode {github-output,step-summary,issue-body}, --report-json, --report-md, --max-chars, --artifact-name, --top-n, --out, --append"

requirements-completed: [CI-01]

coverage:
  - id: D1
    description: "Quarantined src/ets2_realism/audit/workflow_summary.py implementing github-output, step-summary (top_n bounds + sanitization), and 58,000-char line-boundary issue-body renderers with zero publish/fetch imports"
    requirement: "CI-01"
    verification:
      - kind: unit
        ref: "tests/test_workflow_summary.py + tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false
  - id: D2
    description: "ets2-realism audit format-summary CLI subcommand registered in cli/audit_cmd.py (sole audit importer) reusing cli/_common._emit_text_output"
    requirement: "CI-01"
    verification:
      - kind: integration
        ref: "tests/test_workflow_summary.py (33 passed) + tests/test_audit_osm_speeds.py + tests/test_cli_scaffold.py (58 passed)"
        status: pass
    human_judgment: false

duration: 14 min
completed: 2026-12-07
status: complete
---

# Phase 10 Plan 02: Quarantined OSM Audit Workflow Summary Renderers & `audit format-summary` CLI Summary

**Quarantined OSM speed-audit workflow summary module (`audit/workflow_summary.py`), `ets2-realism audit format-summary` CLI subcommand in `cli/audit_cmd.py`, and 11 new audit tests (33 total in `tests/test_workflow_summary.py`)**

## Performance

- **Duration:** 14 min
- **Started:** 2026-12-07T01:12:40Z
- **Completed:** 2026-12-07T01:26:50Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments

- Implemented quarantined `src/ets2_realism/audit/workflow_summary.py` with `render_osm_audit_github_outputs()`, `render_osm_audit_step_summary_markdown()`, `render_osm_audit_issue_body()`, and local `_format_github_output_line()`, importing strictly stdlib + `ets2_realism.audit.models` + `ets2_realism.audit.osm_speeds`.
- Re-exported all 3 renderers alphabetically in `src/ets2_realism/audit/__init__.py`.
- Registered `ets2-realism audit format-summary` in `src/ets2_realism/cli/audit_cmd.py` reusing `_emit_text_output()` from `cli/_common.py` and keeping `cli/audit_cmd.py` as the sole repo importer of `ets2_realism.audit`.
- Expanded `tests/test_workflow_summary.py` from 22 to 33 tests covering all 3 audit modes, AST quarantine, `top_n` boundaries (`0`, `2`, `30`, `35`, negative/bool), sanitization, `58,000`-char line-boundary truncation, CRLF/CR-to-LF normalization, missing/corrupt input fail-fast behavior, atomic overwrite, and inode-preserving append.

## TDD Evidence & Task Commits

1. **Task 1 (RED):** `d04f9fc` (`test(10-02): add failing happy-path tests for audit format-summary`)
   - Verified via `check tdd-red-evidence` on `.gsd/tdd-evidence/10-02/task1-red.json` → `RED_EVIDENCE_OK` (`3 failed, 22 passed`, exit 1: `assert 2 == 0` because `audit format-summary` was not yet registered).
2. **Task 1 (GREEN):** `17817fb` (`feat(10-02): implement audit format-summary CLI and quarantined OSM workflow summary renderers`)
3. **Task 2 (Tests):** `48f297b` (`test(10-02): add comprehensive unit, boundary, and CLI tests for audit format-summary`)

## Verification Results

- `uv run --offline ruff check` → `All checks passed!`
- `uv run --offline ruff format --check` → `151 files already formatted`
- `uv run --offline basedpyright` → `0 errors, 0 warnings, 0 notes`
- `uv run --offline python -u -m pytest tests/test_workflow_summary.py tests/test_audit_osm_speeds.py tests/test_cli_scaffold.py -x -v` → `58 passed in 2.23s` (including `test_phase5_ast_dag_isolation_walls` and all 33 `test_workflow_summary.py` tests)

## Files Created/Modified

- `src/ets2_realism/audit/workflow_summary.py` — New quarantined OSM speed-audit workflow summary renderers.
- `src/ets2_realism/audit/__init__.py` — Re-exported the 3 audit workflow summary renderers in sorted `__all__`.
- `src/ets2_realism/cli/audit_cmd.py` — Added `_handle_audit_format_summary()` and registered `audit format-summary`.
- `tests/test_workflow_summary.py` — Expanded with 11 comprehensive audit unit, boundary, sanitization, AST quarantine, and CLI tests (33 total).

## Decisions Made

- Duplicated the small `_format_github_output_line()` guard inside `audit/workflow_summary.py` rather than importing from `publish/workflow_summary.py` to keep the `publish/` <-> `audit/` AST quarantine boundary strictly enforced.

## Deviations from Plan

None - plan executed as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Ready for Wave 3 (`10-03`: harden `.github/workflows/ci.yml` and `tests/test_cli_scaffold.py`).

## Self-Check: PASSED

- Created file exists: `src/ets2_realism/audit/workflow_summary.py`
- Plan commits present on branch: `d04f9fc` (RED), `17817fb` (GREEN), `48f297b` (Task 2)
- All linters, strict typechecks, and 58 targeted tests passed (`0` failures).

---
*Phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs*
*Completed: 2026-12-07*
