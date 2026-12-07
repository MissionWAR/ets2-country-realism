---
phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
plan: "03"
subsystem: ci-supply-chain
tags: [github-actions, sha-pinning, coverage-sysmon, wheel-smoke, audit-taint, contract-tests]

requires:
  - phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
    provides: Modular CLI and quarantined workflow summary modules (Plans 10-01, 10-02)
  - phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
    provides: Python 3.12 sysmon [tool.coverage.*] config (90.31% baseline) and dynamic AST DAG walls
provides:
  - SHA-pinned, persist-credentials: false .github/workflows/ci.yml with COVERAGE_CORE=sysmon >=85% gate, explicit audit taint step, and isolated external-CWD 5-command offline wheel smoke test
  - Lockstep contract assertions in tests/test_cli_scaffold.py::test_ci_workflow_configuration()
affects: [10-04, 10-05, 10-06]

actuals:
  tokens: 2400
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - Immutable 40-char lowercase hex commit SHA pinning on all GitHub Actions uses: steps with # vX readability comments
    - Isolated /tmp external-CWD standalone wheel smoke test via uv build --offline + uv venv + uv pip install --offline + trap cleanup

key-files:
  created: []
  modified:
    - .github/workflows/ci.yml
    - tests/test_cli_scaffold.py

key-decisions:
  - "Pinned actions/checkout@11d5960a326750d5838078e36cf38b85af677262 (# v4) with persist-credentials: false and astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 (# v5) in ci.yml (D-07, D-08)"
  - "Preserved not live_network in -m marker expression alongside COVERAGE_CORE: sysmon and --cov-fail-under=85 --no-cov-on-fail so PR CI never hits live external APIs (D-05)"
  - "Executed standalone wheel build and isolated /tmp 5-command pure-CLI smoke test inside the existing quality job with zero inline Python and trap cleanup (D-06)"

patterns-established:
  - "CI workflow contract test enforces strict 40-char SHA regex on every uses: line, bare CR/BOM hygiene, read-only permissions, coverage flags, taint check, and external-CWD wheel smoke commands"

requirements-completed: [CI-02, CI-03]

coverage:
  - id: D1
    description: "Hardened .github/workflows/ci.yml with 40-char SHA pins, persist-credentials: false, sysmon >=85% coverage gate, audit taint step, and isolated /tmp external-CWD 5-command offline wheel smoke test"
    requirement: "CI-03"
    verification:
      - kind: integration
        ref: "tests/test_cli_scaffold.py#test_ci_workflow_configuration + tests/test_wheel_packaging.py + uv build --wheel --no-build-isolation --offline + ets2-realism audit taint"
        status: pass
    human_judgment: false
  - id: D2
    description: "Updated tests/test_cli_scaffold.py::test_ci_workflow_configuration() enforcing universal 40-char SHA pinning and all ci.yml security, coverage, taint, and wheel smoke invariants"
    requirement: "CI-02"
    verification:
      - kind: unit
        ref: "tests/test_cli_scaffold.py (15 passed) + tests/test_publish_workflow.py (12 passed) + tests/test_wheel_packaging.py (3 passed)"
        status: pass
    human_judgment: false

duration: 5 min
completed: 2026-12-07
status: complete
---

# Phase 10 Plan 03: Hardened `.github/workflows/ci.yml` & Lockstep Contract Tests Summary

**SHA-pinned read-only `.github/workflows/ci.yml` with `COVERAGE_CORE=sysmon` `--cov-fail-under=85`, explicit `ets2-realism audit taint`, isolated external-CWD 5-command offline wheel smoke test, and lockstep `test_ci_workflow_configuration()` assertions**

## Performance

- **Duration:** 5 min
- **Started:** 2026-12-07T01:44:00Z
- **Completed:** 2026-12-07T01:49:00Z
- **Tasks:** 2
- **Files modified:** 2 (`+82 / -8`)

## Accomplishments

- Hardened `.github/workflows/ci.yml` with immutable 40-char commit SHAs for `actions/checkout` (`# v4`, `persist-credentials: false`) and `astral-sh/setup-uv` (`# v5`), keeping UTF-8 no-BOM LF hygiene, `contents: read`, zero `${{` in `run:` blocks, and zero inline Python.
- Configured Python 3.12 `COVERAGE_CORE: sysmon` with `uv run pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail`.
- Added explicit `uv run --offline ets2-realism audit taint` check and offline standalone wheel build (`uv build --wheel --no-build-isolation --offline --out-dir dist-wheel`) + isolated `/tmp` virtualenv external-CWD 5-command pure-CLI smoke test with `trap` cleanup.
- Updated `tests/test_cli_scaffold.py::test_ci_workflow_configuration()` in lockstep to enforce strict 40-char SHA regex on every `uses:` line, bare CR/BOM hygiene, read-only permissions, coverage flags, `audit taint`, and all 5 wheel smoke commands.

## Task Commits

1. **Task 1 (Tracer):** `e5a1272` (`ci(10-03): harden ci.yml with SHA pins, sysmon coverage, audit taint, and wheel smoke`)
2. **Task 2 (Contract Tests):** `7ce63be` (`test(10-03): enforce ci.yml SHA pins, coverage gate, audit taint, and wheel smoke`)

## Verification Results

- `uv run --offline ruff check` → `All checks passed!`
- `uv run --offline ruff format --check` → `151 files already formatted`
- `uv run --offline basedpyright` → `0 errors, 0 warnings, 0 notes`
- `uv build --wheel --no-build-isolation --offline` → `ets2_country_realism-1.1.0-py3-none-any.whl` (`613,951 bytes`, temp dir cleaned up)
- `uv run --offline ets2-realism audit taint` → `PASSED: files_scanned=231, snapshots=0, packages=0, violations=0`
- `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_publish_workflow.py tests/test_wheel_packaging.py -x -v` → `30 passed in 13.16s`

## Files Created/Modified

- `.github/workflows/ci.yml` — Hardened with 40-char SHA pins, `persist-credentials: false`, `sysmon` coverage gate, `audit taint`, and isolated external-CWD wheel smoke test.
- `tests/test_cli_scaffold.py` — Updated `test_ci_workflow_configuration()` in lockstep (`+41 / -4`).

## Decisions Made

- Used verified 40-char commit SHAs from `v1.1-REFACTOR-CI.md` / `10-03-PLAN.md` in offline sandbox execution (`11d5960a326750d5838078e36cf38b85af677262`, `d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86`).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Ready for Wave 4 (`10-04`, `10-05`, `10-06`): hardening `phase-a-release.yml` & `osm-speed-audit.yml` (removing all 6 inline Python heredocs) and refreshing root + `docs/` v1.1 documentation.

## Self-Check: PASSED

- Modified files verified on disk: `.github/workflows/ci.yml`, `tests/test_cli_scaffold.py`
- Plan commits present on branch: `e5a1272`, `7ce63be`
- All linters, strict typechecks, local wheel build, taint audit, and 30 targeted tests passed (`0` failures).

---
*Phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs*
*Completed: 2026-12-07*
