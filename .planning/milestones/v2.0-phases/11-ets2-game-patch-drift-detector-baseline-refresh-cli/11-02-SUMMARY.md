---
phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli
plan: 02
subsystem: validate
tags: [validate, invariants, baseline-driven, tdd, ireland-dlc, iceland-axle-floor, patch-future-proofing]

# Dependency graph
requires:
  - phase: 05-offline-scs-workshop-validator
    provides: Offline SCS Workshop Validator, Core/ProMods/Combo realism invariants, and validate/ AST DAG isolation wall
provides:
  - Baseline-driven imperial_units (ETS2R-INV-IDENTITY) and leftside_traffic (ETS2R-INV-LEFTSIDE) parity across True/False/None with zero hardcoded slug == 'uk' logic
  - Shared _violates_iceland_axle_floor() enforcing a non-downgrade 5-axle 60t floor ([18000, 29000, 38000, 46000, 60000]) in both Core and ProMods validators
  - Version-neutral diagnostic copy in src/ets2_realism/validate/invariants.py with zero hardcoded '1.62' strings
  - Public RUF022-sorted re-export of EXPECTED_CORE_COUNTRY_SLUGS from ets2_realism.validate for Plan 11-05's --check-registry checklist
affects:
  - 11-05 (cli/baseline_cmd.py --check-registry consuming ets2_realism.validate.EXPECTED_CORE_COUNTRY_SLUGS)
  - 11-03 / 11-04 / 11-05 (1.63+ and Ireland DLC end-to-end validator compatibility)

# Measured execution actuals (#2632, #3968)
actuals:
  tokens: 5623
  tasks: 2
  commits: 4
plan_head_before: 60bfc76348fc878109062f4424d07fefc95a2755
plan_head_after: 1d33ae6f0b0a959e04e86db8a86e9f06396e88b4

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Baseline-driven optional-bool parity (candidate.field != baseline.field across True/False/None) without country-slug hardcoding"
    - "Shared non-downgrade floor helper (_violates_iceland_axle_floor) reused across Core and ProMods validators"
    - "Fast in-memory BaselineCountry/BaselineSpeedLimit -> CountryDataModel/SpeedLimitsFile test helpers using session_baselines"

key-files:
  created: []
  modified:
    - src/ets2_realism/validate/invariants.py
    - src/ets2_realism/validate/__init__.py
    - tests/test_validate_invariants.py

key-decisions:
  - "Enforce strict optional-bool parity (True/False/None) directly against BaselineCountry for imperial_units and leftside_traffic, dropping hardcoded slug == 'uk' logic so Ireland (leftside_traffic=True, imperial_units=False) and future map DLCs pass natively"
  - "Share _violates_iceland_axle_floor() between Core and ProMods validators so exact 60t, 5-axle 62t, and 6-axle 68t upgrades pass while 4-axle 40t and any single-axle downgrade below floor fail ETS2R-INV-ICELAND"
  - "Re-export EXPECTED_CORE_COUNTRY_SLUGS in RUF022-sorted ets2_realism.validate.__all__ directly from ets2_realism.validate.workshop while keeping zero upward imports across the validate/ AST DAG wall"

patterns-established:
  - "Version-neutral validator diagnostics ('from baseline', 'baseline locales.json whitelist') free of ETS2 minor-version literals"

requirements-completed:
  - PATCH-02
  - PATCH-04

coverage:
  - id: D1
    description: "Publicly re-export EXPECTED_CORE_COUNTRY_SLUGS from ets2_realism.validate in RUF022-sorted __all__ matching ets2_realism.validate.workshop.EXPECTED_CORE_COUNTRY_SLUGS"
    requirement: PATCH-02
    verification:
      - kind: unit
        ref: "tests/test_validate_invariants.py#test_expected_core_country_slugs_public_reexport_and_parity"
        status: pass
      - kind: unit
        ref: "tests/test_validate_workshop.py#test_validate_internal_dag_and_public_constants"
        status: pass
    human_judgment: false
  - id: D2
    description: "Replace hardcoded slug == 'uk' leftside_traffic and imperial_units checks with strict BaselineCountry optional-bool parity supporting synthetic Ireland and rejecting True/False/None mismatches"
    requirement: PATCH-04
    verification:
      - kind: unit
        ref: "tests/test_validate_invariants.py#test_baseline_driven_leftside_and_imperial_parity_supports_ireland_and_rejects_mismatches"
        status: pass
    human_judgment: false
  - id: D3
    description: "Make ETS2R-INV-REGIONS, ETS2R-INV-SECONDARY-TZ, and Core/ProMods ETS2R-INV-TZ-TOKEN diagnostic messages version-neutral with zero hardcoded '1.62' strings"
    requirement: PATCH-04
    verification:
      - kind: unit
        ref: "tests/test_validate_invariants.py#test_version_neutral_invariant_diagnostics_core_and_promods"
        status: pass
    human_judgment: false
  - id: D4
    description: "Relax ETS2R-INV-ICELAND to a shared non-downgrade 5-axle 60t floor (_violates_iceland_axle_floor) in both Core and ProMods validators while preserving monotonic ETS2R-INV-AXLE enforcement"
    requirement: PATCH-04
    verification:
      - kind: unit
        ref: "tests/test_validate_invariants.py#test_iceland_axle_non_downgrade_floor_core_and_promods"
        status: pass
      - kind: integration
        ref: "tests/test_validate_invariants.py#test_invariant_rejects_iceland_40t_axles_and_90kmh_truck"
        status: pass
    human_judgment: false

# Metrics
duration: 33min
completed: 2026-12-13
status: complete
---

# Phase 11 Plan 02: Baseline-Driven Invariants, Iceland Non-Downgrade Floor & `EXPECTED_CORE_COUNTRY_SLUGS` Re-Export Summary

**Replaced hardcoded `slug == "uk"` traffic/unit checks with strict `BaselineCountry` optional-bool parity (supporting Ireland DLC), relaxed `ETS2R-INV-ICELAND` to a shared non-downgrade 5-axle 60t floor across Core and ProMods, removed hardcoded `"1.62"` diagnostic literals, and publicly re-exported `EXPECTED_CORE_COUNTRY_SLUGS` from `ets2_realism.validate`.**

## Performance

- **Duration:** 33 min (including ~24 min idle waiting on a missed Windows background-task exit notification after the 210s full pytest run finished)
- **Started:** 2026-12-13T14:45:27Z
- **Completed:** 2026-12-13T15:18:49Z
- **Tasks:** 2 (strict TDD RED -> GREEN per task)
- **Files modified:** 3 (`src/ets2_realism/validate/invariants.py`, `src/ets2_realism/validate/__init__.py`, `tests/test_validate_invariants.py`)

## Accomplishments

- Replaced hardcoded `expected_imperial = slug == "uk"` and `expected_leftside = slug == "uk"` in `src/ets2_realism/validate/invariants.py` with direct `BaselineCountry` parity (`candidate.imperial_units != baseline.imperial_units` -> `ETS2R-INV-IDENTITY`, `candidate.leftside_traffic != baseline.leftside_traffic` -> `ETS2R-INV-LEFTSIDE`) across all three `True`/`False`/`None` states (mitigating threat `T-11-04`).
- Added shared `_violates_iceland_axle_floor()` helper enforcing `len(axles) < 5` or any `axles[idx] < _ICELAND_AXLES[idx]` across both `_check_country_identity_and_laws()` (Core) and `validate_promods_realism_invariants()` (ProMods), allowing `1.63+` 5-axle 62t and 6-axle 68t upgrades while still blocking 4-axle 40t and single-index downgrades (mitigating threat `T-11-05`).
- Updated `ETS2R-INV-REGIONS`, `ETS2R-INV-SECONDARY-TZ`, and both Core and ProMods/Combo `ETS2R-INV-TZ-TOKEN` diagnostics (plus module/function docstrings) to version-neutral `"from baseline"` / `"baseline locales.json whitelist"` text with zero remaining `"1.62"` literals.
- Publicly re-exported `EXPECTED_CORE_COUNTRY_SLUGS` in `RUF022`-sorted `ets2_realism.validate.__all__` from `ets2_realism.validate.workshop` with zero upward imports across the `validate/` AST DAG wall (`test_phase5_ast_dag_isolation_walls` and `test_validate_internal_dag_and_public_constants` pass).
- Added 4 fast offline TDD regression tests (total `tests/test_validate_invariants.py` = 949 lines, 19 tests); verified `ruff check`, `ruff format --check`, strict `basedpyright` (`0 errors, 0 warnings, 0 notes`), and `87 passed` across `tests/test_validate_invariants.py`, `tests/test_validate_workshop.py`, and `tests/test_cli_scaffold.py`.

## TDD Gate Compliance

| Task | RED Commit | RED Evidence (JUnit XML) | RED Failure Verified | GREEN Commit | GREEN Verification |
|------|------------|--------------------------|----------------------|--------------|--------------------|
| Task 1 (tracer) | `6e60d36` | `.gsd/tdd-evidence/11-02/task1-red.xml` (gitignored) | 3/3 failed: missing `EXPECTED_CORE_COUNTRY_SLUGS` in `validate.__all__`, false `ETS2R-INV-LEFTSIDE` on Ireland (`got True, expected True`), literal `"1.62"` in `ETS2R-INV-REGIONS` detail | `a6df2a1` | `ruff check`, `ruff format --check`, `basedpyright`, and `3 passed in 0.03s` |
| Task 2 | `4fd4b1a` | `.gsd/tdd-evidence/11-02/task2-red.xml` (gitignored) | 1/1 failed: `ETS2R-INV-ICELAND` rejected 5-axle 62t upgrade `[18000, 29000, 38000, 46000, 62000]` | `1d33ae6` | `ruff check`, `ruff format --check`, `basedpyright` (`0 errors`), and `87 passed` across invariants, workshop, and CLI scaffold suites |

No separate REFACTOR commit was needed — both GREEN implementations were minimal, typed cleanly under strict `basedpyright`, and formatted cleanly under `ruff`.

## Task Commits

Each task was committed atomically following strict TDD (`test(11-02):` -> `feat(11-02):`):

1. **Task 1 (RED):** `6e60d36` — `test(11-02): add failing tests for baseline-driven parity, version-neutral diagnostics, and EXPECTED_CORE_COUNTRY_SLUGS export`
2. **Task 1 (GREEN):** `a6df2a1` — `feat(11-02): make country parity and diagnostics baseline-driven and export EXPECTED_CORE_COUNTRY_SLUGS`
3. **Task 2 (RED):** `4fd4b1a` — `test(11-02): add failing tests for non-downgrade Iceland 5-axle 60t floor`
4. **Task 2 (GREEN):** `1d33ae6` — `feat(11-02): relax ETS2R-INV-ICELAND to non-downgrade 5-axle 60t floor in core and promods`

## Files Created/Modified

- `src/ets2_realism/validate/invariants.py` — Pure `BaselineCountry` parity for `imperial_units`/`leftside_traffic`, shared `_violates_iceland_axle_floor()` used in Core and ProMods validators, and version-neutral diagnostic strings/docstrings.
- `src/ets2_realism/validate/__init__.py` — Re-exports `EXPECTED_CORE_COUNTRY_SLUGS` from `ets2_realism.validate.workshop` in `RUF022`-sorted `__all__` and updates module docstring to version-neutral copy.
- `tests/test_validate_invariants.py` — Adds `_country_model_from_baseline`, `_speed_file_from_baseline`, `test_expected_core_country_slugs_public_reexport_and_parity`, `test_baseline_driven_leftside_and_imperial_parity_supports_ireland_and_rejects_mismatches`, `test_version_neutral_invariant_diagnostics_core_and_promods`, and `test_iceland_axle_non_downgrade_floor_core_and_promods`.

## Decisions Made

None - followed plan as specified (`D-06`, `D-11`, `PATCH-02`, `PATCH-04`).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- **Windows background task exit wakeup miss:** The full Task 2 verification command (`ruff` + `basedpyright` + 87-test `pytest` run) completed in 210.55s (`87 passed, 1 warning`) but its Windows `pwsh` background wrapper missed the exit notification; status inspection via `manage_task(Action="status")` confirmed all checks passed cleanly before cancelling the stale shell wrapper.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `ets2_realism.validate.EXPECTED_CORE_COUNTRY_SLUGS` is publicly exported and ready for Plan `11-05`'s 5-point `--check-registry` readiness checklist.
- `validate_core_realism_invariants()` and `validate_promods_realism_invariants()` are ready for synthetic ETS2 `1.63+` + Ireland DLC validation in Plans `11-03`–`11-05`.
- Zero new PyPI dependencies (`pyproject.toml` and `uv.lock` untouched).

## Self-Check: PASSED

- Verified modified files exist on disk:
  - `FOUND: src/ets2_realism/validate/invariants.py`
  - `FOUND: src/ets2_realism/validate/__init__.py`
  - `FOUND: tests/test_validate_invariants.py` (949 lines >= 760)
- Verified all 4 TDD commits are ancestors of `HEAD` (`1d33ae6f0b0a959e04e86db8a86e9f06396e88b4`):
  - `FOUND: 6e60d36`
  - `FOUND: a6df2a1`
  - `FOUND: 4fd4b1a`
  - `FOUND: 1d33ae6`
- Verified RED JUnit XML evidence exists under gitignored `.gsd/tdd-evidence/11-02/` (`task1-red.xml`, `task2-red.xml`) and zero untracked `.gsd/` files appear in `git status --short`.
- Verified `git diff pyproject.toml uv.lock` is empty.

---
*Phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli*
*Completed: 2026-12-13*
