---
phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
plan: "05"
subsystem: testing
tags: [pytest, fixtures, validation, invariants, taint, packaging, performance]

# Dependency graph
requires:
  - phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
    provides: "Single-pass validator split & 577/576 scan-count spy tests (09-01); guarded session fixtures in tests/conftest.py & shared helpers in tests/_fixtures.py (09-03)"
provides:
  - "Migrated tests/test_validate_workshop.py consuming session_core_editions (positive/baseline/CLI/ZIP/totem/promods/taint/577-576 scan-count tests), 76-file session_minimal_workshop_summer (strictly baseline_dir=None negative SCS tests), and tests._fixtures helpers"
  - "Migrated tests/test_validate_invariants.py consuming session_core_editions, session_baselines (all 4 baseline models), and clone_workshop without duplicate builds or JSON parses"
  - "Migrated tests/test_license_taint_gate.py consuming session_core_editions with full 4-package scan_repo_and_artifacts_for_taint() plus Workshop dir and local ZIP scan_package_for_taint() checks"
  - "Migrated tests/test_package_builder.py reusing session_core_editions for contract assertions and leg 1 of byte-determinism (matching package_version on independent leg 2 rebuild)"
affects:
  - "09-06-PLAN (heavy test module migration batch 2)"
  - "09-08-PLAN (measured Python 3.12 sysmon coverage baseline across full test suite)"

# Actuals (#2632) & measured commit ledger (#3968)
actuals:
  tokens: 18278
  tasks: 3
  commits: 3
plan_head_before: a1e5ffc0bbd6c470deab9087f568ecca04d93262
plan_head_after: e06aef453b3b9d764c831fa680e7d77ef1b2549d

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Restrict 76-file session_minimal_workshop_summer strictly to baseline_dir=None negative SCS mutation tests (cloned into tmp_path via clone_workshop)"
    - "Share session_core_editions across validator, invariant, taint, and package-determinism modules while passing matching package_version on independent determinism rebuilds"

key-files:
  created: []
  modified:
    - tests/test_validate_workshop.py
    - tests/test_validate_invariants.py
    - tests/test_license_taint_gate.py
    - tests/test_package_builder.py

key-decisions:
  - "Removed unused built_editions fixture parameter from test_profile_combo_accepts_sii_fragments_partial_blocks_and_rejects_faults since it synthesizes standalone combo ZIPs in tmp_path"
  - "Migrated test_single_pass_short_circuits_domain_parsers_on_invalid_utf8_and_3nk (baseline_dir=None) onto 76-file session_minimal_workshop_summer while keeping test_single_pass_sii_scan_count_core_workshop_and_local_zip (577/576 scans) on full session_core_editions"

patterns-established:
  - "Heavy test modules consume session_core_editions / session_minimal_workshop_summer / session_baselines via pytest injection and import path constants + clone_workshop/rebuild_zip_with_mutations from tests._fixtures (never from conftest)"

requirements-completed:
  - ARCH-04

coverage:
  - id: D1
    description: "Migrate tests/test_validate_workshop.py to session_core_editions (positive/baseline/CLI/ZIP/totem/promods/taint/scan-count tests), 76-file session_minimal_workshop_summer (baseline_dir=None negative SCS tests), and tests._fixtures helpers"
    requirement: "ARCH-04"
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest tests/test_validate_workshop.py -x (48 passed, 0 teardown SHA-256 errors)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Migrate tests/test_validate_invariants.py to session_core_editions, session_baselines, and clone_workshop with zero duplicate builds or baseline JSON parses"
    requirement: "ARCH-04"
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest tests/test_validate_invariants.py tests/test_license_taint_gate.py -x (34 passed, 0 teardown SHA-256 errors)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Migrate tests/test_license_taint_gate.py to session_core_editions preserving full 4-package scan_repo_and_artifacts_for_taint() plus 1 Workshop dir and 1 local ZIP scan_package_for_taint() call"
    requirement: "ARCH-04"
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest tests/test_validate_invariants.py tests/test_license_taint_gate.py -x (34 passed, full_report.packages_scanned == 4)"
        status: pass
    human_judgment: false
  - id: D4
    description: "Migrate tests/test_package_builder.py to reuse session_core_editions for contract assertions and leg 1 of byte-determinism (matching package_version on independent leg 2 rebuild)"
    requirement: "ARCH-04"
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest tests/test_validate_workshop.py tests/test_validate_invariants.py tests/test_license_taint_gate.py tests/test_package_builder.py -q --tb=short (88 passed in 129.09s vs 240.19s baseline; -46.3% / 1.86x speedup; 0 teardown errors) & tests/test_session_fixtures.py (7 passed)"
        status: pass
    human_judgment: false

# Metrics
duration: 19min
completed: 2026-12-06
status: complete
---

# Phase 09 Plan 05: Heavy Test Module Migration Batch 1 (Validator, Invariants, Taint, Builder) Summary

**Migrated the first 4 heavy test modules (`test_validate_workshop.py`, `test_validate_invariants.py`, `test_license_taint_gate.py`, `test_package_builder.py`) to anti-mutation-guarded session fixtures, cutting combined 88-test runtime by 46.3% (`240.19s` → `129.09s`, `1.86×` faster) with zero assertion loss and zero teardown SHA-256 errors.**

## Performance

- **Duration:** 19 min
- **Started:** 2026-12-06T12:10:31Z
- **Completed:** 2026-12-06T12:29:22Z
- **Tasks:** 3
- **Files modified:** 4
- **Measured Runtime Speedup (4 migrated modules, 88 tests):** `240.19s` pre-migration → `129.09s` post-migration (`-111.10s`, `-46.3%`, `1.86×` faster)

## Accomplishments
- **Task 1 (Tracer — `tests/test_validate_workshop.py`):** Removed local module-scoped `built_editions`, `_clone_workshop`, and `_rebuild_zip_with_mutations`; imported `BASELINE_DIR`, `ICONS_DIR`, `REPO_ROOT`, `clone_workshop`, and `rebuild_zip_with_mutations` from `tests._fixtures`. Routed all positive/full-baseline, CLI, local ZIP, totem, ProMods, taint, and `577`/`576` single-pass scan-count tests to `session_core_editions`, and routed `baseline_dir=None` negative SCS tests (including `test_single_pass_short_circuits_domain_parsers_on_invalid_utf8_and_3nk`) to 76-file `session_minimal_workshop_summer` cloned into `tmp_path` before mutation (`48 passed`).
- **Task 2 (`tests/test_validate_invariants.py` & `tests/test_license_taint_gate.py`):** Removed duplicate module-scoped `built_editions`, `baselines`, `_clone_workshop`, and per-test `FuelBoardsBaseline`/`LocalesBaseline` JSON parses in `test_validate_invariants.py`, wiring `session_core_editions` and `session_baselines` directly. Migrated `test_license_taint_gate.py` to `session_core_editions` while preserving the full 4-package `scan_repo_and_artifacts_for_taint()` scan (`packages_scanned == 4`, `files_scanned >= 230 + 2 + 570 * 4`) and standalone `scan_package_for_taint()` checks on both `summer.workshop_dir` and `winter.local_zip_path` (`34 passed`).
- **Task 3 (`tests/test_package_builder.py`):** Migrated `test_build_core_editions_workshop_tree_and_local_zip_contracts` to inspect `session_core_editions` against `SESSION_PACKAGE_VERSION` and `parts[-2:]` contracts, and reused `session_core_editions` as leg 1 of `test_build_core_editions_is_byte_deterministic_across_independent_runs` while building a fresh independent leg 2 with `package_version=session_core_editions["summer"].package_version`. Left specialized builder tests (stale-file cleanup, missing icon, CLI build, `LO-03` anchor-year pinning) building into isolated `tmp_path` directories.
- **Full Combined Verification:** `ruff check`, `ruff format --check`, `basedpyright` (`0 errors, 0 warnings, 0 notes`), combined 4-module pytest (`88 passed in 129.09s`, 0 teardown SHA-256 anti-mutation failures), and `tests/test_session_fixtures.py` (`7 passed in 10.65s`).

## Task Commits

Each task was committed atomically:

1. **Task 1: Migrate `tests/test_validate_workshop.py` to guarded session fixtures** - `83167ce` (`test`)
2. **Task 2: Migrate `tests/test_validate_invariants.py` and `tests/test_license_taint_gate.py` to session fixtures** - `dfde6c0` (`test`)
3. **Task 3: Migrate `tests/test_package_builder.py` to reuse `session_core_editions`** - `e06aef4` (`test`)

## Files Created/Modified
- `tests/test_validate_workshop.py` - Replaced local fixture/helpers with `session_core_editions`, 76-file `session_minimal_workshop_summer`, and `tests._fixtures` helpers (`-34` net lines, 48/48 tests passing).
- `tests/test_validate_invariants.py` - Replaced local `built_editions`, `baselines`, `_clone_workshop`, and repeated JSON parses with `session_core_editions`, `session_baselines`, and `clone_workshop` (`-44` net lines, 15/15 tests passing).
- `tests/test_license_taint_gate.py` - Consumed `session_core_editions` and `tests._fixtures` path constants while preserving 4-package combined taint scan + Workshop dir & local ZIP standalone taint scans (`-4` net lines, 19/19 tests passing).
- `tests/test_package_builder.py` - Reused `session_core_editions` and `SESSION_PACKAGE_VERSION` for Core build contracts and leg 1 of independent byte-determinism verification (`-14` net lines, 6/6 tests passing).

## Decisions Made
- Dropped the unused `built_editions` fixture parameter from `test_profile_combo_accepts_sii_fragments_partial_blocks_and_rejects_faults` in `tests/test_validate_workshop.py` because the test constructs synthetic combo `.scs` archives directly inside `tmp_path`.
- Routed `test_single_pass_short_circuits_domain_parsers_on_invalid_utf8_and_3nk` (`baseline_dir=None`) to 76-file `session_minimal_workshop_summer` (retaining all 36 `def/country/*.sui` files and verifying `len(parsed_country_units) == 35` with `germany.sui` short-circuited), while keeping `test_single_pass_sii_scan_count_core_workshop_and_local_zip` on full `session_core_editions` (`577` Workshop / `576` local ZIP scans).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Batch 1 of 2 heavy test migrations (`4/8` modules) is complete and verified with zero teardown SHA-256 anti-mutation failures.
- Ready for Plan `09-06` (Batch 2: migrating `test_publish_ledger.py`, `test_publish_release.py`, `test_promods_builder.py`, and `test_compose_local.py`) and subsequent `09-07`/`09-08` plans.

## Self-Check: PASSED

- Verified modified files exist: `tests/test_validate_workshop.py`, `tests/test_validate_invariants.py`, `tests/test_license_taint_gate.py`, `tests/test_package_builder.py`.
- Verified task commits are ancestors of HEAD: `83167ce`, `dfde6c0`, `e06aef4`.

---
*Phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture*
*Completed: 2026-12-06*
