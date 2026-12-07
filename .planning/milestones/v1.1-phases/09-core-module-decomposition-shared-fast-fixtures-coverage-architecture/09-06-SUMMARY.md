---
phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
plan: "06"
subsystem: testing
tags: [pytest, fixtures, ledger, release, promods, compose-local, performance]

# Dependency graph
requires:
  - phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
    provides: "5-stage merge/compose.py decomposition (09-02); guarded session fixtures in tests/conftest.py & shared helpers in tests/_fixtures.py (09-03)"
provides:
  - "Migrated tests/test_publish_ledger.py consuming session_core_editions and clone_workshop() (cutting 7 fresh Core builds down to 1) with zero teardown SHA-256 errors"
  - "Migrated tests/test_publish_release.py consuming session_law_registry (LawRegistryBundle) and session_baselines across all 7 pure changelog/diff tests"
  - "Migrated tests/test_promods_builder.py with module-scoped SHA-256-guarded synthetic_promods_mod_dir fixture shared across all 7 synthetic ProMods tests plus session_law_registry/session_baselines"
  - "Optimized tests/test_compose_local.py preserving full totems (no_totems=False) on primary E2E combo, --patch-hardcoded-totems, baseline-only error, and local_promods tests while passing no_totems=True/--no-totems on focused non-totem tests and sharing a module-scoped SHA-256-guarded synthetic_combo_fixture"
affects:
  - "09-08-PLAN (measured Python 3.12 sysmon coverage baseline across full test suite)"

# Actuals (#2632) & measured commit ledger (#3968)
actuals:
  tokens: 8804
  tasks: 3
  commits: 3
plan_head_before: 20a31e509b4912aa07eea06186109782c7bc0873
plan_head_after: 1f4f63885252ce4a2fc31746d1b81341fd2019ed

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Clone session_core_editions['winter'].workshop_dir via clone_workshop() into tmp_path before single-byte mutation checks in ledger tests"
    - "Guard module-scoped synthetic archive fixtures (synthetic_promods_mod_dir, synthetic_combo_fixture) with sorted relative-path SHA-256 teardown checks"
    - "Apply targeted no_totems=True/--no-totems strictly to focused non-totem combo tests while keeping full 460-board + 43-locale + ProMods fuel totems on primary E2E and hardcoded-totem tests"

key-files:
  created: []
  modified:
    - tests/test_publish_ledger.py
    - tests/test_publish_release.py
    - tests/test_promods_builder.py
    - tests/test_compose_local.py

key-decisions:
  - "Typed session_law_registry as LawRegistryBundle (matching tests/conftest.py) rather than the non-existent LawRegistry name mentioned in plan prose"
  - "Added a module-scoped SHA-256-guarded synthetic_combo_fixture in tests/test_compose_local.py alongside targeted no_totems=True/--no-totems so the 5 synthetic multi-map combo tests share read-only ZIPs and snapshot inputs safely"

patterns-established:
  - "All 8 heavy test modules across Plans 09-05 and 09-06 share guarded session/module fixtures and import path constants + clone helpers from tests._fixtures"

requirements-completed:
  - ARCH-04

coverage:
  - id: D1
    description: "Migrate tests/test_publish_ledger.py to session_core_editions and clone_workshop() (7 Core builds -> 1) and tests/test_publish_release.py to session_law_registry + session_baselines across all 7 pure changelog/diff tests"
    requirement: "ARCH-04"
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest tests/test_publish_ledger.py tests/test_publish_release.py -x (24 passed in 107.30s, 0 teardown SHA-256 errors)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Add module-scoped SHA-256-guarded synthetic_promods_mod_dir fixture in tests/test_promods_builder.py and share across all 7 synthetic ProMods tests plus session_law_registry/session_baselines"
    requirement: "ARCH-04"
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest tests/test_promods_builder.py -m 'not live_network and not local_ets2 and not local_promods' -x (13 passed, 1 local_promods deselected in 46.03s, 0 teardown SHA-256 errors)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Optimize tests/test_compose_local.py with targeted no_totems=True/--no-totems on focused non-totem tests, module-scoped guarded synthetic_combo_fixture, and full totems preserved on primary E2E and hardcoded-totem tests"
    requirement: "ARCH-04"
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest tests/test_compose_local.py -m 'not live_network and not local_ets2 and not local_promods' -x (9 passed, 1 local_promods deselected in 5.88s) & combined 4-module run (46 passed, 2 local_promods deselected in 171.69s, 0 ruff/basedpyright/teardown errors)"
        status: pass
    human_judgment: false

# Metrics
duration: 12min
completed: 2026-12-06
status: complete
---

# Phase 09 Plan 06: Heavy Test Module Migration Batch 2 (Ledger, Release, ProMods, Compose) Summary

**Migrated the remaining 4 heavy test modules (`test_publish_ledger.py`, `test_publish_release.py`, `test_promods_builder.py`, `test_compose_local.py`) to guarded session/module fixtures and targeted `no_totems=True` optimization, completing all 8/8 heavy test migrations with 46/46 offline tests passing (2 `local_promods` deselected), 0 lint/type diagnostics, and 0 teardown SHA-256 anti-mutation errors.**

## Performance

- **Duration:** 12 min
- **Started:** 2026-12-06T12:32:41Z
- **Completed:** 2026-12-06T12:44:46Z
- **Tasks:** 3
- **Files modified:** 4
- **Verified Test Results:** `46 passed, 2 deselected` (`local_promods`) in `171.69s` combined (`test_compose_local.py` standalone: `9 passed, 1 deselected` in `5.88s`; `test_promods_builder.py` standalone: `13 passed, 1 deselected` in `46.03s`; `test_publish_ledger.py` + `test_publish_release.py`: `24 passed` in `107.30s`), `48` total tests collected (zero reduction).

## Accomplishments

- **Task 1 (Tracer — `tests/test_publish_ledger.py` & `tests/test_publish_release.py`):**
  - Migrated `tests/test_publish_ledger.py` to reuse `session_core_editions["summer"]` as `built_a` in `test_canonical_sha256_ignores_manifest_package_version_only` (building only `built_b` for week 48), clone `session_core_editions["winter"].workshop_dir` into `tmp_path / "winter_mut"` via `clone_workshop()` across all 5 parametrized single-byte mutation cases, and consume read-only `session_core_editions["summer"].workshop_dir` in `test_canonical_sha256_rejects_directory_junction` — cutting 7 Core builds down to 1 (`9/9` passed).
  - Migrated all 7 pure changelog/diff/snapshot tests in `tests/test_publish_release.py` to inject `session_law_registry: LawRegistryBundle` and `session_baselines: SessionBaselines` instead of repeatedly parsing 225 law JSONs and baseline JSONs, while keeping full E2E `run_phase_a_release` and mutated-laws tests isolated in `tmp_path` (`15/15` passed).
- **Task 2 (`tests/test_promods_builder.py`):**
  - Added a module-scoped `synthetic_promods_mod_dir` fixture guarded by a sorted relative-path SHA-256 teardown anti-mutation check (`_snapshot_dir_digests`).
  - Shared `synthetic_promods_mod_dir` across all 7 synthetic ProMods test functions (consuming it directly in read-only builds and copying only `promods-eu-def-v285.scs` into function-scoped `tmp_path / "eu_only_mod"` for EU-only subset tests) and wired `session_law_registry` + `session_baselines` into `test_snapshot_to_totem_lockfile_converts_priced_and_rejects_baseline_only` (`13/13` offline tests passed, `1` `local_promods` deselected).
- **Task 3 (`tests/test_compose_local.py`):**
  - Preserved full totems (`no_totems=False`) on `test_compose_local_default_cli_standalone_snapshot`, `test_compose_local_patch_hardcoded_totems`, the baseline-only failure check in `test_compose_local_no_totems_and_baseline_only_snapshot`, and `test_local_combo_dry_run_audit`.
  - Applied targeted `no_totems=True` / `--no-totems` on focused non-totem tests (`test_compose_local_strict_protected_and_unpacked_defs`, `test_compose_local_dry_run_report_json_and_tracked_out_dir_guard`, `test_compose_local_anchor_year_mutual_exclusion_and_missing_mod_dir_hint`, `test_cli_compose_local_anchor_year_snapshot_exclusion_and_parser_defaults`).
  - Added a module-scoped SHA-256-guarded `synthetic_combo_fixture` shared read-only across the 5 synthetic multi-map combo tests and reused `session_law_registry` + `session_baselines` for the baseline-only snapshot test (`9/9` offline tests passed in `5.88s`, `1` `local_promods` deselected).
- **Full Combined Quality Gate:** `ruff check` (`All checks passed!`), `ruff format --check` (`143 files already formatted`), `basedpyright` (`0 errors, 0 warnings, 0 notes`), and combined 4-module pytest (`46 passed, 2 deselected`, 0 teardown SHA-256 errors).

## Task Commits

Each task was committed atomically:

1. **Task 1: Migrate `tests/test_publish_ledger.py` and `tests/test_publish_release.py` to session fixtures** - `f5268de` (`test`)
2. **Task 2: Add module-scoped guarded `synthetic_promods_mod_dir` fixture in `tests/test_promods_builder.py`** - `6992944` (`test`)
3. **Task 3: Optimize `tests/test_compose_local.py` with targeted `no_totems=True` and shared fixtures** - `1f4f638` (`test`)

## Files Created/Modified

- `tests/test_publish_ledger.py` - Reused `session_core_editions`, `clone_workshop()`, and `tests._fixtures` constants (`7` Core builds → `1`; `9/9` passed).
- `tests/test_publish_release.py` - Reused `session_law_registry` (`LawRegistryBundle`), `session_baselines`, and `tests._fixtures` constants across all 7 pure changelog/diff tests (`15/15` passed).
- `tests/test_promods_builder.py` - Added module-scoped SHA-256-guarded `synthetic_promods_mod_dir` fixture, shared it across all 7 synthetic ProMods tests, and reused `session_law_registry` + `session_baselines` (`13/13` offline tests passed, `1` `local_promods` deselected).
- `tests/test_compose_local.py` - Applied targeted `no_totems=True`/`--no-totems` on focused non-totem tests, preserved full totems on primary E2E and hardcoded-totem tests, added module-scoped SHA-256-guarded `synthetic_combo_fixture`, and reused `session_law_registry` + `session_baselines` (`9/9` offline tests passed in `5.88s`, `1` `local_promods` deselected).

## Decisions Made

- Used `LawRegistryBundle` from `ets2_realism.registry` (matching `tests/conftest.py`'s `session_law_registry` return type) instead of `LawRegistry` referenced in Task 1 prose.
- Added a module-scoped SHA-256-guarded `synthetic_combo_fixture` in `tests/test_compose_local.py` so the 5 synthetic multi-map combo tests share their read-only archive/snapshot inputs without redundant rebuilds while guaranteeing immutability on module teardown.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Corrected `session_law_registry` type annotation from `LawRegistry` to `LawRegistryBundle`**
- **Found during:** Task 1 (`tests/test_publish_release.py`)
- **Issue:** Plan prose suggested importing `LawRegistry` from `ets2_realism.registry`, whereas `tests/conftest.py` types `session_law_registry() -> LawRegistryBundle` (the canonical class exported by `ets2_realism.registry`).
- **Fix:** Imported `LawRegistryBundle` from `ets2_realism.registry` for strict `basedpyright` alignment across `test_publish_release.py`, `test_promods_builder.py`, and `test_compose_local.py`.
- **Files modified:** `tests/test_publish_release.py`, `tests/test_promods_builder.py`, `tests/test_compose_local.py`
- **Verification:** `uv run --offline basedpyright` reported `0 errors, 0 warnings, 0 notes`.
- **Committed in:** `f5268de`, `6992944`, `1f4f638`

---

**Total deviations:** 1 auto-fixed (1 blocking type-name alignment)
**Impact on plan:** Necessary for strict `basedpyright` compatibility; zero scope creep.

## Issues Encountered

- In the sandbox, `local_promods` tests access host ETS2/ProMods directories outside the workspace; verified with `-m "not live_network and not local_ets2 and not local_promods"` (`46 passed, 2 deselected`, `48` total collected).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- All `8/8` heavy test modules across Plans `09-05` and `09-06` are migrated and verified with zero assertion weakening and zero teardown SHA-256 anti-mutation errors.
- Ready for Plan `09-07` (remaining `cli/` domain modules + `test_cli_scaffold.py` modernization) and Plan `09-08` (measured Python 3.12 `sysmon` coverage baseline across the full offline suite).

## Self-Check: PASSED

- Verified modified files exist: `tests/test_publish_ledger.py`, `tests/test_publish_release.py`, `tests/test_promods_builder.py`, `tests/test_compose_local.py`.
- Verified task commits are ancestors of HEAD: `f5268de`, `6992944`, `1f4f638`.
- Verified zero stub/placeholder additions (`STUB_HITS=0`).

---
*Phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture*
*Completed: 2026-12-06*
