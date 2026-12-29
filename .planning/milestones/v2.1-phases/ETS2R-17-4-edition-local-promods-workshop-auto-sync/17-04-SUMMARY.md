---
phase: 17-4-edition-local-promods-workshop-auto-sync
plan: 04
status: complete
subsystem: cli
tags: [cli, publish, promods, steamcmd, dependency-injection, ast-dag, env-fallbacks, tdd]

# Dependency graph
requires:
  - phase: 17-4-edition-local-promods-workshop-auto-sync
    plan: 03
    provides: 4-edition run_local_workshop_sync() orchestrator, LocalSyncScope, ProModsBuildCallback/ProModsBuildOutput, and RUF022 publish barrel exports
provides:
  - --profile {core,promods} CLI flag on ets2-realism publish steamcmd-prep forwarding profile to prepare_steamcmd_upload() and emitting profile in JSON and text output
  - _resolve_sync_scope() conflict validator and 9 zero-credential ProMods CLI flags (--sync-scope, --include-promods, --promods-only, --promods-summer-item-id, --promods-winter-item-id, --mod-dir, --snapshots-dir, --promods-state, --allow-partial-packs) on ets2-realism publish local-sync
  - Strictly opt-in environment variable fallbacks (STEAM_PROMODS_SUMMER_ITEM_ID, STEAM_PROMODS_WINTER_ITEM_ID, ETS2_MOD_DIR read only when sync_scope in {"promods", "all"})
  - Top-of-DAG _build_promods_for_local_sync() CLI DI adapter wrapping merge.build_promods_edition() into ProModsBuildOutput while preserving wall_specs["publish"] (publish/ -/-> merge/)
  - Offline CLI TDD test suites covering --profile pass/fail/zip/invalid-choice, full scope conflict & matching-combo matrix, opt-in ambient env var guard, ETS2_MOD_DIR vs --mod-dir precedence, option forwarding, and direct DI adapter DTO/validation_ok=False unit tests
affects: [17-05]

# Actuals (#2632, #3968)
actuals:
  tokens: 48112
  basis: touched
  tasks: 2
  commits: 3
  plan_head_before: 19b2cdbd034061762890efdb8d30262671d73f23
  plan_head_after: fa40ea5e77060810c7a0b27ae834100344108172

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Top-of-DAG CLI composition root in cli/publish_cmd.py::_build_promods_for_local_sync() bridging publish/ and merge.build_promods_edition() via ProModsBuildCallback without relaxing wall_specs['publish']"
    - "Pre-env fail-fast flag conflict resolution via _resolve_sync_scope() and _resolve_smoke_probe_flags() returning exit 1 before touching host environment variables"
    - "Strictly opt-in ProMods environment variable resolution (STEAM_PROMODS_SUMMER_ITEM_ID, STEAM_PROMODS_WINTER_ITEM_ID, ETS2_MOD_DIR ignored on Core-only runs)"

key-files:
  created: []
  modified:
    - src/ets2_realism/cli/publish_cmd.py
    - tests/test_publish_steamcmd.py
    - tests/test_publish_local_sync.py

key-decisions:
  - "Resolved _resolve_sync_scope() and _resolve_smoke_probe_flags() before reading any environment variables so contradictory flag combinations always fail fast with exit code 1"
  - "Gated STEAM_PROMODS_SUMMER_ITEM_ID, STEAM_PROMODS_WINTER_ITEM_ID, and ETS2_MOD_DIR reads strictly on sync_scope in {'promods', 'all'} so malformed or colliding ambient ProMods env vars never affect Core-only runs (D-02)"
  - "Asserted report.validation_ok inside _build_promods_for_local_sync() before constructing frozen ProModsBuildOutput(validation_ok=True), failing closed with ValueError if build_promods_edition() ever returns validation_ok=False"

patterns-established:
  - "CLI alias-plus-enum conflict helper pattern (_resolve_sync_scope) mirroring _resolve_smoke_probe_flags for strict exit-1 rejection of contradictory flags while permitting matching redundant flags"
  - "Zero-credential-flag CLI enforcement verified end-to-end across publish steamcmd-prep, steamcmd-run, local-sync, and smoke-probe via tests/test_publish_smoke_probe.py"

requirements-completed: [PMSYNC-01, PMSYNC-03]

coverage:
  - id: D1
    description: "Exposed --profile {core,promods} (default core) on ets2-realism publish steamcmd-prep forwarding to prepare_steamcmd_upload() and emitting profile in JSON and text output"
    requirement: PMSYNC-01
    verification:
      - kind: integration
        ref: "tests/test_publish_steamcmd.py#test_cli_publish_steamcmd_prep_profile_flag"
        status: pass
      - kind: integration
        ref: "tests/test_publish_steamcmd.py#test_cli_publish_steamcmd_prep_profile_core_zip_out_and_invalid_choice"
        status: pass
    human_judgment: false
  - id: D2
    description: "Added _resolve_sync_scope() and all 9 zero-credential ProMods CLI flags with strictly opt-in STEAM_PROMODS_*_ITEM_ID and ETS2_MOD_DIR env fallbacks on ets2-realism publish local-sync"
    requirement: PMSYNC-03
    verification:
      - kind: integration
        ref: "tests/test_publish_local_sync.py#test_cli_publish_local_sync_promods_scope_matrix_env_and_di_wiring"
        status: pass
      - kind: integration
        ref: "tests/test_publish_local_sync.py#test_cli_publish_local_sync_matching_combos_env_precedence_and_option_forwarding"
        status: pass
      - kind: unit
        ref: "tests/test_publish_smoke_probe.py#test_cli_publish_smoke_probe_steamcmd_summary_github_guard_and_zero_secret_flags"
        status: pass
    human_judgment: false
  - id: D3
    description: "Wired _build_promods_for_local_sync() top-of-DAG CLI DI adapter wrapping merge.build_promods_edition() into ProModsBuildOutput while preserving wall_specs['publish'] AST DAG isolation"
    requirement: PMSYNC-03
    verification:
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_cli_build_promods_for_local_sync_di_adapter_mapping_and_validation_guard"
        status: pass
      - kind: integration
        ref: "tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false

# Metrics
duration: 21min
completed: 2026-12-28
---

# Phase 17 Plan 04: CLI Flags, Env Fallbacks, `--profile` & Merge DI Composition Root Summary

**Wired `--profile {core,promods}` on `publish steamcmd-prep`, 9 zero-credential ProMods flags + `_resolve_sync_scope()` conflict validation + opt-in `STEAM_PROMODS_*`/`ETS2_MOD_DIR` env fallbacks on `publish local-sync`, and the top-of-DAG `_build_promods_for_local_sync()` DI adapter bridging `merge.build_promods_edition()` while keeping `publish/ -/-> merge/` intact.**

## Performance

- **Duration:** 21 min (including full 202-test offline verification suite under Windows sandbox)
- **Started:** 2026-12-28T00:43:08Z
- **Completed:** 2026-12-28T01:04:21Z
- **Tasks:** 2 (strict TDD RED -> GREEN)
- **Files modified:** 3

## Accomplishments

- Extended `ets2-realism publish steamcmd-prep` in `src/ets2_realism/cli/publish_cmd.py` with `--profile {core,promods}` (default `core`), forwarding `profile=profile` to `prepare_steamcmd_upload()` and surfacing `profile={prepared.profile}` in both JSON and non-JSON text output (`PMSYNC-01`, `D-03`).
- Implemented `_resolve_sync_scope()` in `src/ets2_realism/cli/publish_cmd.py` resolving `--sync-scope {core,promods,all}` plus convenience aliases `--include-promods` (`all`) and `--promods-only` (`promods`), rejecting all 5 contradictory combinations (`--include-promods` + `--promods-only`, `--sync-scope core` + `--include-promods`/`--promods-only`, `--sync-scope all` + `--promods-only`, `--sync-scope promods` + `--include-promods`) with exit code `1` while allowing matching redundant combinations cleanly (`D-01`, `T-17-12`).
- Registered all 9 new ProMods flags on `ets2-realism publish local-sync` (`--sync-scope`, `--include-promods`, `--promods-only`, `--promods-summer-item-id`, `--promods-winter-item-id`, `--mod-dir`, `--snapshots-dir`, `--promods-state`, `--allow-partial-packs`) with zero credential/API-key CLI flags (`T-17-11`), reading `STEAM_PROMODS_SUMMER_ITEM_ID`, `STEAM_PROMODS_WINTER_ITEM_ID`, and `ETS2_MOD_DIR` strictly when `sync_scope in {"promods", "all"}` so ambient ProMods env vars never trigger ProMods builds, fail Core runs on malformed values, or collide with Core item IDs (`D-02`, `D-15`).
- Added `_build_promods_for_local_sync()` in `src/ets2_realism/cli/publish_cmd.py` wrapping `ets2_realism.merge.build_promods_edition()` into a strict frozen `ProModsBuildOutput` DTO (asserting `report.validation_ok`) and passing `promods_builder=_build_promods_for_local_sync` only when ProMods sync is enabled, keeping `wall_specs["publish"]` (`publish/ -/-> merge/`) untouched (`D-06`).
- Added full offline TDD CLI coverage in `tests/test_publish_steamcmd.py` and `tests/test_publish_local_sync.py` verified alongside `tests/test_publish_smoke_probe.py` and `tests/test_cli_scaffold.py` (`202 passed`; `0` ruff, `ruff format --check`, and strict `basedpyright` diagnostics).

## Task Commits

Each task followed strict TDD atomic commit discipline:

1. **Task 1 RED (`test`):** `c7778ff` — `test(17-04): add failing CLI tests for steamcmd-prep --profile and local-sync ProMods flags`
2. **Task 1 GREEN (`feat`):** `db955c5` — `feat(17-04): wire Phase 17 CLI flags, env fallbacks, --profile, and merge DI adapter`
3. **Task 2 (`test`):** `fa40ea5` — `test(17-04): expand CLI DI adapter, scope matrix, and profile error-path tests`

## Files Created/Modified

- `src/ets2_realism/cli/publish_cmd.py` — Added `--profile` to `publish steamcmd-prep`, `_resolve_sync_scope()`, `_build_promods_for_local_sync()` top-of-DAG DI adapter, 9 ProMods flags on `publish local-sync`, and opt-in `STEAM_PROMODS_*_ITEM_ID` / `ETS2_MOD_DIR` env fallbacks.
- `tests/test_publish_steamcmd.py` — Added `test_cli_publish_steamcmd_prep_profile_flag` and `test_cli_publish_steamcmd_prep_profile_core_zip_out_and_invalid_choice` covering `--profile promods`/`core` JSON/text/`--out`/`--layout zip`, rejection on ProMods tree under default & explicit `core`, and invalid choice exit `2`.
- `tests/test_publish_local_sync.py` — Added `test_cli_publish_local_sync_promods_scope_matrix_env_and_di_wiring`, `test_cli_build_promods_for_local_sync_di_adapter_mapping_and_validation_guard`, and `test_cli_publish_local_sync_matching_combos_env_precedence_and_option_forwarding` covering scope conflicts, matching combos, ambient/invalid env handling, `ETS2_MOD_DIR` vs `--mod-dir`, option forwarding, and direct DI DTO/validation guard tests.

## Decisions Made

- Resolved `_resolve_sync_scope()` and `_resolve_smoke_probe_flags()` before reading environment variables so contradictory CLI flag combinations always fail fast with exit code `1`.
- Gated `STEAM_PROMODS_SUMMER_ITEM_ID`, `STEAM_PROMODS_WINTER_ITEM_ID`, and `ETS2_MOD_DIR` reads strictly to `sync_scope in {"promods", "all"}` so ambient or malformed ProMods env vars never affect Core-only runs (`D-02`).
- Checked `if not report.validation_ok: raise ValueError(...)` inside `_build_promods_for_local_sync()` before constructing `ProModsBuildOutput(validation_ok=True)` so unvalidated ProMods builds fail closed at the CLI DI boundary.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- Windows sandbox background `pwsh` wrappers lingered after `pytest` printed its final summary line (`2 failed` in RED, `7 passed` in Task 1 GREEN, and `202 passed` in Task 2); inspected `manage_task(Action="status")` and terminated lingering wrappers cleanly without losing output.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Complete CLI layer (`publish steamcmd-prep --profile` and `publish local-sync` 4-edition ProMods flags, opt-in env fallbacks, and top-of-DAG `merge.build_promods_edition` DI adapter) is verified offline (`202 passed`, `ruff check`/`ruff format --check`/`basedpyright` all `0`, AST DAG isolation wall and zero-credential-flag gates green).
- Ready for Plan `17-05` to update `scripts/local_workshop_sync.ps1` (PS 5.1 ProMods & smoke-probe flags/JSON/env + expanded `$forbiddenKeys`), add PowerShell launcher tests, and synchronize `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md`.

## Self-Check: PASSED
