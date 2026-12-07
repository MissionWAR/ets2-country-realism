---
phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
plan: "05"
subsystem: release-docs
tags: [documentation, readme, contributing, config, v1.1-standalone, ci-gates]

requires:
  - phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
    provides: Hardened CI/release/audit workflows and format-summary CLI subcommands (Plans 10-01 to 10-04)
provides:
  - .planning/config.json aligned to project_code "ETS2R" (strictly 1-line change)
  - v1.1 standalone-first README.md synchronized with bundled _ets2_realism_data, cross-platform discovery, 5 active Tier 2 portals, sysmon >=85% coverage, and offline wheel build/smoke workflows
  - v1.1 CONTRIBUTING.md synchronized with COVERAGE_CORE=sysmon, live_network canaries, 3-header uv.lock GPL-free gate, modular cli/ + workflow_summary.py AST quarantine, and SHA-pinned workflows
affects: [10-06]

actuals:
  tokens: 3400
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - Standalone-first user documentation separating end-user uv tool/pip/wheel install from contributor source checkout

key-files:
  created: []
  modified:
    - .planning/config.json
    - README.md
    - CONTRIBUTING.md

key-decisions:
  - "Changed strictly project_code ETS2V2 -> ETS2R in .planning/config.json leaving every other workflow/model/skill key untouched (D-11)"
  - "Led README.md with standalone wheel/uv tool/pip installation and separated git clone + uv sync --locked into From Source / Contributors (D-10)"

patterns-established:
  - "Root documentation links and commands verified programmatically against live CLI, clean-room audit taint, and UTF-8 no-BOM LF hygiene"

requirements-completed: [CI-04]

coverage:
  - id: D1
    description: ".planning/config.json updated strictly to project_code ETS2R and README.md refreshed for v1.1 standalone UX, 5 active Tier 2 portals, and hardened CI"
    requirement: "CI-04"
    verification:
      - kind: integration
        ref: "Task 1 & Task 2 doc/link/UTF-8/LF/stale-token assertion scripts + ets2-realism --version / registry validate / audit taint + tests/test_cli_scaffold.py + tests/test_publish_workflow.py (27 passed)"
        status: pass
    human_judgment: false
  - id: D2
    description: "CONTRIBUTING.md refreshed for v1.1 sysmon >=85% coverage, live_network canaries, 3-header uv.lock GPL-free gate, modular cli/ AST quarantine, and offline wheel smoke checks"
    requirement: "CI-04"
    verification:
      - kind: integration
        ref: "Task 2 doc/link/UTF-8/LF check (ALL_DOC_AND_LINK_CHECKS_PASSED) + audit taint (0 violations)"
        status: pass
    human_judgment: false

duration: 7 min
completed: 2026-12-07
status: complete
---

# Phase 10 Plan 05: `project_code` Alignment & Root Docs (`README.md`, `CONTRIBUTING.md`) v1.1 Refresh Summary

**Aligned `.planning/config.json` `project_code` to `ETS2R` and refreshed `README.md` and `CONTRIBUTING.md` for v1.1 standalone installation, 5 active Tier 2 portals, `sysmon` `>=85%` coverage, `live_network` canaries, GPL-free lockfile gate, and modular `cli/` + `workflow_summary.py` architecture**

## Performance

- **Duration:** 7 min
- **Started:** 2026-12-07T09:48:30Z
- **Completed:** 2026-12-07T09:55:00Z
- **Tasks:** 2
- **Files modified:** 3 (`+125 / -64`)

## Accomplishments

- Updated `.planning/config.json` with a strict 1-line edit (`"project_code": "ETS2V2"` → `"ETS2R"`).
- Refreshed `README.md` with standalone-first installation (`uv tool install`, `pip install`, local `.whl`), separated `From Source / Contributors`, updated CLI examples (`--anchor-year`, `--max-workers`, `publish/audit format-summary`), `sysmon` coverage + offline wheel build commands, and accurate v1.1 open-data attributions (open `CC BY 4.0` D2 `fuel-prices.eu`, BFS DAM `OPEN-BY`, 5 active Tier 2 portals, zero retired portals).
- Refreshed `CONTRIBUTING.md` with `COVERAGE_CORE=sysmon` `--cov-fail-under=85 --no-cov-on-fail`, `-m` `not live_network` marker guidance, opt-in `live_network` canaries, offline wheel build & `tests/test_wheel_packaging.py`, 3-header `uv.lock` GPL-free gate, dynamic AST DAG walls (`cli/audit_cmd.py` sole `audit/` importer, `paths.py` stdlib-only leaf, quarantined `workflow_summary.py`), and SHA-pinned zero-inline-Python workflow contracts.

## Task Commits

1. **Task 1 (Tracer):** `878ca03` (`docs(10-05): align project_code to ETS2R and refresh README for v1.1 standalone UX`)
2. **Task 2:** `ced929b` (`docs(10-05): refresh CONTRIBUTING.md for v1.1 CI coverage, canaries, GPL-free lockfile gate, and modular architecture`)

## Verification Results

- UTF-8 no-BOM LF, content, stale-token (`0.1.0`, `cli.py`, `D:\` workstation paths, retired Tier 2 portals), and relative Markdown link check across `.planning/config.json`, `README.md`, and `CONTRIBUTING.md` → `ALL_DOC_AND_LINK_CHECKS_PASSED`
- `uv run --offline python -u -m ets2_realism.cli --version` → `ets2-realism 1.1.0`
- `uv run --offline python -u -m ets2_realism.cli registry validate --json` → `ok: true, country_count: 225, issue_count: 0`
- `uv run --offline python -u -m ets2_realism.cli audit taint --json` → `ok: true, files_scanned: 231, violation_count: 0`
- `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_publish_workflow.py -x -v` → `27 passed in 0.92s`

## Files Created/Modified

- `.planning/config.json` — Aligned `project_code` to `"ETS2R"`.
- `README.md` — Refreshed for v1.1 standalone-first UX, CLI examples, live-feed attributions, and CI gates.
- `CONTRIBUTING.md` — Refreshed for v1.1 quality gates, canaries, GPL-free lockfile auditing, AST quarantine walls, and maintainer workflows.

## Decisions Made

- Kept `.planning/config.json` diff strictly to `"project_code": "ETS2R"` (`+1 / -1`) with zero incidental key changes.

## Deviations from Plan

None - plan executed as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Ready for final Plan `10-06` (`docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`) to complete `CI-04` and Phase 10 Wave 4.

## Self-Check: PASSED

- Modified files verified on disk: `.planning/config.json`, `README.md`, `CONTRIBUTING.md`
- Plan commits present on branch: `878ca03`, `ced929b`
- All doc/link/encoding/stale-token checks, live CLI checks, taint audit, and 27 contract tests passed (`0` failures).

---
*Phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs*
*Completed: 2026-12-07*
