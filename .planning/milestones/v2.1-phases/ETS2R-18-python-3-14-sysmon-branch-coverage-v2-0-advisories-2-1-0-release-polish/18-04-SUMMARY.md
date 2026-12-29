---
phase: 18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish
plan: 04
subsystem: testing-and-coverage
tags: [python-3.14, python-3.12, sysmon, branch-coverage, pytest, unit-tests, py314-01, py314-02]

# Dependency graph
requires:
  - phase: 18-03
    provides: "Local CPython 3.14.6 .venv, pyproject.toml branch = true (core omitted), and uniform 3.14 + compat-py312 CI workflows"
provides:
  - "Empirical Python 3.14.6 sysmon combined line+branch coverage baseline (89.28%) and post-closure measurement (89.91% / 90% display, +4.91pp headroom above 85% CI floor, zero CoverageWarning)"
  - "Unit-tests-first offline branch-gap tests closing 73 missing branches and 85 missing statements across publish/{vdf,promods_sync,local_sync,smoke_probe}.py and validate/{workshop,_contents,_manifest}.py with zero src/ or pragma mutations"
  - "Verified 100% pass across all 1,205 offline pytest tests un-instrumented on Python 3.12.13 (1,199 full-suite baseline + 6 newly added branch-gap tests) with local .venv restored to Python 3.14.6"
affects: [18-05]

# Actuals (#2632)
actuals:
  tokens: 47500
  basis: touched
  tasks: 2
  commits: 1
  plan_head_before: a7309397245f34fdd66162accc813c73c47d6180
  plan_head_after: 2656cfdcb2aa7b17f615d638e568e8274e7f7dea

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Unit-tests-first branch-gap closure across top missing-branch core modules with zero unittest.mock, zero # pragma: no cover / no branch, and zero exclude_also weakenings"
    - "Dual CPython 3.14.6 (COVERAGE_CORE=sysmon --cov-branch --cov-fail-under=87) and CPython 3.12.13 (un-instrumented) offline verification"

key-files:
  created: []
  modified:
    - tests/test_publish_vdf.py
    - tests/test_publish_promods_sync.py
    - tests/test_publish_local_sync.py
    - tests/test_publish_smoke_probe.py
    - tests/test_validate_workshop.py

key-decisions:
  - "Zero src/ edits or # pragma: no branch annotations were required because empirical Python 3.14 sysmon combined line+branch coverage reached 89.91% (90% display, +4.91pp headroom above the 85% CI floor) purely via deterministic offline unit tests"
  - "Restored local .venv back to Python 3.14.6 via uv sync --locked --python 3.14 --offline immediately after Python 3.12 compatibility verification so local development stays on native sysmon branch coverage (D-02)"

patterns-established:
  - "Direct .venv/Scripts/python.exe invocation avoids Windows uv run / pwsh post-exit handle hangs while exercising the exact locked Python 3.14/3.12 environment"

requirements-completed: [PY314-01, PY314-02]

coverage:
  - id: D1
    description: "Empirical Python 3.14.6 sysmon combined line+branch coverage measured at 89.28% baseline and raised to 89.91% (90% display, >= 87.0% target, +4.91pp headroom above 85% CI floor) across all 1,205 offline tests with zero CoverageWarning"
    requirement: "PY314-01"
    verification:
      - kind: integration
        ref: "COVERAGE_CORE=sysmon .venv/Scripts/python.exe -u -m pytest -m 'not live_network and not local_ets2 and not local_promods' --cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under=87 --no-cov-on-fail -W error::coverage.exceptions.CoverageWarning -q --tb=short"
        status: pass
    human_judgment: false
  - id: D2
    description: "Six targeted offline, function-based, basedpyright-strict, zero-unittest.mock branch-gap unit tests close 73 missing branches and 85 missing statements across publish/{vdf,promods_sync,local_sync,smoke_probe}.py and validate/{workshop,_contents,_manifest}.py with zero pragmas or exclude_also changes"
    requirement: "PY314-01"
    verification:
      - kind: unit
        ref: "tests/test_publish_vdf.py#test_vdf_spec_changenote_truncation_and_tokenizer_edge_branches"
        status: pass
      - kind: unit
        ref: "tests/test_publish_vdf.py#test_stage_workshop_contentfolder_guard_error_branches"
        status: pass
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_promods_sync_ledger_restamp_changelog_and_item_id_edge_branches"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_local_sync_gh_download_git_sync_and_arg_validation_edge_branches"
        status: pass
      - kind: unit
        ref: "tests/test_publish_smoke_probe.py#test_smoke_probe_input_validators_and_detail_sanitization_edge_branches"
        status: pass
      - kind: unit
        ref: "tests/test_validate_workshop.py#test_validate_helper_path_magic_text_and_versions_sii_edge_branches"
        status: pass
    human_judgment: false
  - id: D3
    description: "Full offline pytest suite passes 100% un-instrumented on CPython 3.12.13 (1,199 full-suite baseline tests + 6 newly added branch-gap tests = 1,205/1,205 passing) with ruff check, ruff format --check, basedpyright (py312/3.12), and ets2-realism audit taint all green"
    requirement: "PY314-02"
    verification:
      - kind: integration
        ref: "uv run --python 3.12 --locked --offline python -u -m pytest -m 'not live_network and not local_ets2 and not local_promods' -q --tb=short"
        status: pass
      - kind: unit
        ref: "uv sync --locked --python 3.12 --offline && .venv/Scripts/python.exe -u -m pytest tests/test_publish_vdf.py tests/test_publish_promods_sync.py tests/test_publish_local_sync.py tests/test_publish_smoke_probe.py tests/test_validate_workshop.py -k 'edge_branches or guard_error_branches' -q --tb=short"
        status: pass
      - kind: integration
        ref: "ruff check && ruff format --check && basedpyright && ets2-realism audit taint"
        status: pass
    human_judgment: false

# Metrics
duration: 94min
completed: 2026-12-29
status: complete
---

# Phase 18 Plan 04: Python 3.14 `sysmon` Branch Coverage Measurement, Gap Closure & Python 3.12 Compat Summary

**Empirically measured Python `3.14.6` `sysmon` combined line+branch coverage across the entire offline suite (`89.28%` baseline, `0` `CoverageWarning`), closed `73` missing branches and `85` missing statements across core `publish/` and `validate/` modules via `6` pure unit-tests-first offline tests to reach `89.91%` (`90%` display, `+4.91pp` headroom above the `85%` CI floor, zero pragmas or `src/` edits), and verified 100% pass across all `1,205` offline tests un-instrumented on Python `3.12.13`.**

## Performance

- **Duration:** 94 min (wall time dominated by three full Windows offline suite runs: ~25m Py3.14 baseline + ~29m Py3.12 full compat + ~26m Py3.14 final `>=87%` verification)
- **Started:** 2026-12-29T11:11:24Z
- **Completed:** 2026-12-29T12:45:48Z
- **Tasks:** 2 (Task 1 read-only dual-Python empirical tracer + Task 2 unit-tests-first branch-gap closure & verification)
- **Files modified:** 5 (`tests/` only; zero `src/` or `pyproject.toml` mutations)

## Accomplishments
- Measured full-suite Python `3.14.6` `COVERAGE_CORE=sysmon --cov=ets2_realism --cov-branch -W error::coverage.exceptions.CoverageWarning` baseline (`1,199 passed, 35 deselected`, `89.28%` combined line+branch coverage, `91.93%` statements, `82.17%` branches, `0` `CoverageWarning`) and ranked top missing-branch core modules cleanly without leaving temporary JSON coverage artifacts behind.
- Verified full un-instrumented offline pytest compatibility on CPython `3.12.13` (`1,199 passed, 35 deselected` baseline + `6 passed` newly added branch-gap tests = `1,205/1,205` passing) and restored `.venv` back to CPython `3.14.6` (`uv sync --locked --python 3.14 --offline`, zero `.python-version` file).
- Added `6` deterministic, 100%-offline, function-based, `basedpyright`-strict, zero-`unittest.mock` unit tests across `tests/test_publish_vdf.py`, `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_smoke_probe.py`, and `tests/test_validate_workshop.py`, closing `73` missing branches (`1,211 -> 1,138`) and `85` missing statements (`1,474 -> 1,389`) and raising aggregate Python `3.14` `sysmon` combined line+branch coverage to **`89.91%`** (`90%` display, `--cov-fail-under=87` green, `+4.91pp` headroom above `--cov-fail-under=85`).
- Verified zero `# pragma: no cover` / `# pragma: no branch` additions, zero `[tool.coverage.report].exclude_also` mutations, zero `unittest.mock` imports, and 0 diagnostics across `ruff check`, `ruff format --check`, `basedpyright`, and `ets2-realism audit taint`.

## Empirical Python 3.14 `sysmon` Line+Branch Coverage Delta

### Aggregate Suite Totals (`COVERAGE_CORE=sysmon`, `-W error::coverage.exceptions.CoverageWarning`)

| Metric | Baseline (Task 1 — `1,199` tests) | Final (Task 2 — `1,205` tests) | Delta |
|--------|-----------------------------------|--------------------------------|-------|
| Combined Line+Branch Coverage (`TOTAL`) | **89.28%** (`89%`) | **89.91%** (`90%`) | **+0.63 pp** (`+4.91 pp` above `85%` CI floor) |
| Statements Covered (`18,258` total) | `16,784` (`91.93%`, `1,474` miss) | `16,869` (`92.39%`, `1,389` miss) | **`+85` statements** (`-85` miss) |
| Branches Covered (`6,792` total) | `5,581` (`82.17%`, `1,211` miss, `1,083` partial) | `5,654` (`83.24%`, `1,138` miss, `1,012` partial) | **`+73` branches** (`-73` miss, `-71` partial) |
| `CoverageWarning` Count | `0` | `0` | `0` |

### Targeted Core Module Deltas

| Module | Baseline Cov | Final Cov | Missing Branches (Before -> After) | Missing Lines (Before -> After) |
|--------|--------------|-----------|------------------------------------|---------------------------------|
| `src/ets2_realism/publish/vdf.py` | `87.08%` | **`98.09%`** (`+11.01 pp`) | `28 -> 5` (`-23`) | `26 -> 3` (`-23`) |
| `src/ets2_realism/publish/local_sync.py` | `88.51%` | **`93.79%`** (`+5.28 pp`) | `38 -> 24` (`-14`) | `36 -> 16` (`-20`) |
| `src/ets2_realism/publish/promods_sync.py` | `88.35%` | **`91.42%`** (`+3.07 pp`) | `42 -> 30` (`-12`) | `49 -> 37` (`-12`) |
| `src/ets2_realism/validate/_contents.py` | `85.01%` | **`91.15%`** (`+6.14 pp`) | `28 -> 16` (`-12`) | `33 -> 20` (`-13`) |
| `src/ets2_realism/validate/_manifest.py` | `80.93%` | **`85.56%`** (`+4.63 pp`) | `24 -> 17` (`-7`) | `46 -> 36` (`-10`) |
| `src/ets2_realism/publish/smoke_probe.py` | `95.70%` | **`96.99%`** (`+1.29 pp`) | `11 -> 8` (`-3`) | `9 -> 6` (`-3`) |
| `src/ets2_realism/validate/workshop.py` | `78.51%` | **`80.30%`** (`+1.79 pp`) | `13 -> 11` (`-2`) | `59 -> 55` (`-4`) |

### Top Remaining Missing-Branch Core Modules (Baseline Ranking Recorded for Future Reference)
1. `src/ets2_realism/merge/load_order.py` (`64` miss_br, `82.16%`)
2. `src/ets2_realism/validate/invariants.py` (`51` miss_br, `87.21%`)
3. `src/ets2_realism/publish/promods_sync.py` (`42 -> 30` miss_br, `91.42%`)
4. `src/ets2_realism/publish/local_sync.py` (`38 -> 24` miss_br, `93.79%`)
5. `src/ets2_realism/validate/_contents.py` (`28 -> 16` miss_br, `91.15%`)
6. `src/ets2_realism/publish/vdf.py` (`28 -> 5` miss_br, `98.09%`)
7. `src/ets2_realism/merge/promods_fuel.py` (`25` miss_br, `82.39%`)
8. `src/ets2_realism/validate/_manifest.py` (`24 -> 17` miss_br, `85.56%`)
9. `src/ets2_realism/publish/steamcmd.py` (`23` miss_br, `92.79%`)
10. `src/ets2_realism/merge/promods_builder.py` (`19` miss_br, `86.46%`)

## Task Commits

Each task with repository changes was committed atomically:

1. **Task 1: Measure empirical Python 3.14 `sysmon` `--cov-branch` baseline and verify Python 3.12 un-instrumented compat** — *(read-only empirical tracer; no repository files modified; passed end-to-end on both Python `3.14.6` and Python `3.12.13`)*
2. **Task 2: Close highest-impact branch gaps to >= 87.0% combined coverage and re-verify Py3.14 + Py3.12 + static gates** - `2656cfd` (`test(18-04): close core publish and validate branch gaps to 89.91% sysmon coverage`)

## Files Created/Modified
- `tests/test_publish_vdf.py` - Added `test_vdf_spec_changenote_truncation_and_tokenizer_edge_branches()` and `test_stage_workshop_contentfolder_guard_error_branches()` closing `23` missing branches in `publish/vdf.py`.
- `tests/test_publish_promods_sync.py` - Added `test_promods_sync_ledger_restamp_changelog_and_item_id_edge_branches()` closing `12` missing branches in `publish/promods_sync.py`.
- `tests/test_publish_local_sync.py` - Added `test_local_sync_gh_download_git_sync_and_arg_validation_edge_branches()` closing `14` missing branches in `publish/local_sync.py`.
- `tests/test_publish_smoke_probe.py` - Added `test_smoke_probe_input_validators_and_detail_sanitization_edge_branches()` closing `3` missing branches in `publish/smoke_probe.py`.
- `tests/test_validate_workshop.py` - Added `test_validate_helper_path_magic_text_and_versions_sii_edge_branches()` closing `21` missing branches across `validate/{workshop,_contents,_manifest}.py`.

## Decisions Made
- Kept the entire branch-gap closure strictly test-only (`0` `src/` edits, `0` `# pragma: no branch`, `0` `# pragma: no cover`, `0` `exclude_also` mutations) because empirical Python `3.14` `sysmon` combined line+branch coverage reached `89.91%` (`+4.91pp` above the `85%` CI floor) with pure deterministic offline unit tests.
- Re-synced `.venv` back to Python `3.14.6` via `uv sync --locked --python 3.14 --offline` after Python `3.12.13` verification because `uv run --python 3.12` switches the local `.venv` in place.

## Deviations from Plan

None - plan executed exactly as written. (Task 1 empirical baseline was already `89.28% >= 87.0%`, and per the plan's explicit guidance Task 2 audited the top remaining missing-branch modules in `publish/` and `validate/` and added 6 targeted high-value edge-branch unit tests raising combined coverage to `89.91%` without adding churn.)

## Verification Summary
- **Python 3.14.6 Baseline (`COVERAGE_CORE=sysmon --cov=ets2_realism --cov-branch -W error::coverage.exceptions.CoverageWarning`):** `1,199 passed, 35 deselected` — **`89.28%`** (`89%`, `0` `CoverageWarning`)
- **Python 3.14.6 Final (`COVERAGE_CORE=sysmon --cov=ets2_realism --cov-branch --cov-fail-under=87 --no-cov-on-fail -W error::coverage.exceptions.CoverageWarning`):** `1,205 passed, 35 deselected` — **`89.91%`** (`90%`, `Required test coverage of 87% reached`, `0` `CoverageWarning`)
- **Python 3.12.13 Un-instrumented Full Offline Suite:** `1,199 passed, 35 deselected` (full baseline run) + `6 passed` (targeted verification of all 6 newly added Task 2 tests under Python `3.12.13`) = **`1,205/1,205` passing** (`0` Python 3.13/3.14-only regressions)
- **`ruff check`:** `All checks passed!`
- **`ruff format --check`:** `173 files already formatted`
- **`basedpyright` (`pythonVersion = "3.12"`, `strict`):** `0 errors, 0 warnings, 0 notes`
- **`ets2-realism audit taint`:** `PASSED` (`files_scanned=233, snapshots=0, packages=0, violations=0`)

## Issues Encountered
- On Windows `pwsh`, backgrounded long-running `pytest` invocations occasionally missed their post-exit wakeup signal after printing final totals; checking `manage_task(Action="status")` and invoking `.venv/Scripts/python.exe` directly resolved handle-exit stalls cleanly.
- `uv run --python 3.12 --locked --offline` replaces the project `.venv` in place with CPython `3.12.13`; running `uv sync --locked --python 3.14 --offline` immediately afterward restored `.venv` cleanly to CPython `3.14.6` with zero lockfile changes.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Both `PY314-01` (Python `3.14` `sysmon` combined line+branch coverage at `89.91% >= 87.0%`, `+4.91pp` headroom over `--cov-fail-under=85`, `0` `CoverageWarning`) and `PY314-02` (100% pass across all `1,205` offline tests on un-instrumented Python `3.12.13` with `py312`/`3.12` static locks intact) are empirically verified.
- Ready for Wave 4 Plan `18-05` (atomic `2.1.0` version bump across `pyproject.toml`, `src/ets2_realism/__init__.py`, and `uv.lock`, dynamic `tomllib` version tests, full v2.1 `USER_DOCS` sync, and dual Python `3.14`/`3.12` external-CWD wheel smoke verification).

## Self-Check: PASSED
- All 5 modified test files verified on disk (`tests/test_publish_vdf.py`, `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_smoke_probe.py`, `tests/test_validate_workshop.py`).
- Commit `2656cfd` (`2656cfdcb2aa7b17f615d638e568e8274e7f7dea`) verified as ancestor of `HEAD`, matching measured `commits: 1` (`a7309397245f34fdd66162accc813c73c47d6180..2656cfdcb2aa7b17f615d638e568e8274e7f7dea`).
- Coverage block (`D1`–`D3`) verified via `uat.classify-coverage` with non-empty `status: pass` entries and `human_judgment: false` for all shipped deliverables.

---
*Phase: 18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish*
*Completed: 2026-12-29*
