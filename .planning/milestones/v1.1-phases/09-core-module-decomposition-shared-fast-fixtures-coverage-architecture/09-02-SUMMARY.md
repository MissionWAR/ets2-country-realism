---
phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
plan: "02"
subsystem: merge
tags: [merge, compose, decomposition, dataclasses, architecture, atomic-staging]

requires:
  - phase: 08-live-feed-fx-reliability-bounded-concurrency-live-canaries
    provides: "Single-file typed stage pipeline pattern with frozen internal stage dataclasses (fetch/pipeline.py)"
  - phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
    provides: "Plan 09-01 refactored validate/workshop.py single-pass validate_local_zip(..., profile='combo') gate"
provides:
  - "Single-file 5-stage typed internal decomposition of compose_local() in src/ets2_realism/merge/compose.py with zero new files in src/ets2_realism/merge/"
  - "3 frozen internal stage dataclasses: _ComposeContext, _CountryPatchResult, _TotemStageResult"
  - "5 typed private stage functions: _prepare_compose_context, _build_protected_abort_report, _patch_scanned_countries, _compile_combo_totems, _stage_validate_and_emit_combo_scs"
  - "Preserved public exports (COMBO_SCS_FILENAMES, ComposeCountryAudit, ComposeReport, LoadOrderSourceKind, compose_local), merge/__init__.py, merge/ AST isolation wall, and containment/atomic-staging guards"
affects:
  - 09-03
  - 09-04
  - 09-07

actuals:
  tokens: 7569
  tasks: 2
  commits: 2
  plan_head_before: c1ad98b2a2f9128a870fd98764e31607c9ad03af
  plan_head_after: 29d38a0bf9ecd61484d4f28a89aa29c4746d3e94

tech-stack:
  added: []
  patterns:
    - "Single-file multi-stage pipeline decomposition using @dataclass(frozen=True) internal stage DTOs modeled on fetch/pipeline.py (D-03)"
    - "Pre-VFS Stage 1 input/containment gate + Stage 5 same-directory NamedTemporaryFile + validate_local_zip(profile='combo') + atomic os.replace() with exception unlink cleanup"

key-files:
  created: []
  modified:
    - src/ets2_realism/merge/compose.py

key-decisions:
  - "Compute effective modlist_order (modlist_order if source_kind == 'modlist' else None) once inside _prepare_compose_context() so both Stage 2 early-abort reports and final ComposeReport consume ctx.modlist_order consistently"
  - "Keep all 3 frozen stage dataclasses and 5 private stage functions strictly inside src/ets2_realism/merge/compose.py with zero new files in merge/ and zero changes to merge/__init__.py (D-03)"

patterns-established:
  - "5-stage typed combo-composer pipeline: _prepare_compose_context -> _build_protected_abort_report -> _patch_scanned_countries -> _compile_combo_totems -> _stage_validate_and_emit_combo_scs"

requirements-completed:
  - ARCH-01

coverage:
  - id: D1
    description: "Decompose compose_local() into 5 private typed stages (_prepare_compose_context, _build_protected_abort_report, _patch_scanned_countries, _compile_combo_totems, _stage_validate_and_emit_combo_scs) backed by 3 frozen dataclasses (_ComposeContext, _CountryPatchResult, _TotemStageResult) inside merge/compose.py with zero new files in src/ets2_realism/merge/"
    requirement: ARCH-01
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest tests/test_compose_local.py tests/test_cli_scaffold.py -q --tb=short"
        status: pass
      - kind: unit
        ref: "uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright"
        status: pass
    human_judgment: false
  - id: D2
    description: "Preserve public exports (COMBO_SCS_FILENAMES, ComposeCountryAudit, ComposeReport, LoadOrderSourceKind, compose_local), merge/__init__.py, merge/ AST isolation wall, Stage 1 input/tracked-out-dir guards (T-09-04), and Stage 5 atomic combo validation/replacement (T-09-05)"
    requirement: ARCH-01
    verification:
      - kind: unit
        ref: "tests/test_compose_local.py#test_compose_local_dry_run_report_json_and_tracked_out_dir_guard"
        status: pass
      - kind: unit
        ref: "tests/test_compose_local.py#test_compose_local_anchor_year_mutual_exclusion_and_missing_mod_dir_hint"
        status: pass
      - kind: unit
        ref: "tests/test_compose_local.py#test_compose_local_strict_protected_and_unpacked_defs"
        status: pass
      - kind: unit
        ref: "tests/test_cli_scaffold.py#test_offline_layers_respect_dependency_dag_isolation_walls"
        status: pass
    human_judgment: false
  - id: D3
    description: "Preserve deterministic combo ZIP emission, sorted active locale iteration, sorted ProMods fuel module reporting, and sort_keys=True atomic ComposeReport JSON output across all totem and fault-isolation paths"
    requirement: ARCH-01
    verification:
      - kind: unit
        ref: "tests/test_compose_local.py#test_compose_local_default_cli_standalone_snapshot"
        status: pass
      - kind: unit
        ref: "tests/test_compose_local.py#test_compose_local_patch_hardcoded_totems"
        status: pass
      - kind: unit
        ref: "tests/test_compose_local.py#test_compose_local_no_totems_and_baseline_only_snapshot"
        status: pass
      - kind: unit
        ref: "tests/test_compose_local.py#test_md02_md07_in03_compose_fault_isolation_malformed_fragments_and_atomic_report"
        status: pass
    human_judgment: false

duration: 7min
completed: 2026-12-06
status: complete
---

# Phase 09 Plan 02: `merge/compose.py` 5-Stage Typed Internal Decomposition Summary

**Decomposed the 428-line `compose_local()` orchestrator in `src/ets2_realism/merge/compose.py` into 5 private typed internal stages backed by 3 frozen stage dataclasses with zero new files in `src/ets2_realism/merge/` and a compact 110-line linear orchestrator**

## Performance

- **Duration:** 7 min
- **Started:** 2026-12-06T11:35:39Z
- **Completed:** 2026-12-06T11:42:22Z
- **Tasks:** 2
- **Files modified:** 1

## Accomplishments
- Added 3 frozen internal stage dataclasses (`_ComposeContext`, `_CountryPatchResult`, `_TotemStageResult`) inside `src/ets2_realism/merge/compose.py`, following Phase 8's `src/ets2_realism/fetch/pipeline.py` single-file decomposition precedent (`D-03`) with zero new files created in `src/ets2_realism/merge/`.
- Extracted Stages 1–2 (`_prepare_compose_context`, `_build_protected_abort_report`), preserving exact pre-VFS validation order (`--snapshot` + `--anchor-year` mutual exclusion, load-order arity check, `assert_out_dir_not_tracked()` whenever `not dry_run`), missing-mod-dir warning capture, unsubstituted protected archive warnings, and `--strict-protected` early-abort `ComposeReport` + optional `_write_report_json()`.
- Extracted Stages 3–5 (`_patch_scanned_countries`, `_compile_combo_totems`, `_stage_validate_and_emit_combo_scs`) and linearized `compose_local()` to a 110-line orchestrator delegating Stages 1 -> 2 -> `scan_active_countries()` -> Stage 3 -> Stage 4 -> Stage 5 while preserving `validate_rel_path()` on every archive entry, `ensure_contained()`, deterministic same-directory `.scs` staging, `validate_local_zip(..., profile="combo")` hard gate, `os.replace()`, exception cleanup, and all 5 public `__all__` exports.

## Task Commits

Each task was committed atomically:

1. **Task 1 (tracer): Introduce frozen stage dataclasses and extract Stages 1-2** - `175ee83` (`refactor(09-02): add frozen stage DTOs and extract compose_local stages 1-2`)
2. **Task 2: Extract Stages 3-5 and linearize `compose_local()`** - `29d38a0` (`refactor(09-02): extract compose_local stages 3-5 and linearize orchestrator`)

## Files Created/Modified
- `src/ets2_realism/merge/compose.py` — Added frozen `_ComposeContext`, `_CountryPatchResult`, `_TotemStageResult` dataclasses; extracted `_prepare_compose_context`, `_build_protected_abort_report`, `_patch_scanned_countries`, `_compile_combo_totems`, and `_stage_validate_and_emit_combo_scs`; linearized `compose_local()` (110-line body) with `__all__` unchanged.

## Decisions Made
- Stored resolved `modlist_order: ModlistOrder | None` (`modlist_order if source_kind == "modlist" else None`) directly on `_ComposeContext` during Stage 1 so Stage 2 early-abort reports and the final `ComposeReport` share a single source of truth.
- Kept all stage dataclasses and functions private inside `src/ets2_realism/merge/compose.py` so `src/ets2_realism/merge/__init__.py` remains untouched and zero new modules are added to `src/ets2_realism/merge/` (`D-03`).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- On Windows (`pwsh`), backgrounded `pytest` tasks occasionally missed their exit wakeup notification after printing their summary; handled via the `NotificationTimeoutSeconds` + `manage_task(Action="status")` guardrail with zero wasted wait time.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Both halves of `ARCH-01` (`validate/workshop.py` in Plan `09-01` and `merge/compose.py` in Plan `09-02`) are complete and verified with `ruff check` (0 errors), `ruff format --check` (133 files formatted), `basedpyright` (0 errors, 0 warnings, 0 notes), and `pytest tests/test_compose_local.py tests/test_cli_scaffold.py` (`22 passed, 1 skipped`).
- Ready for Plan `09-03` (`src/ets2_realism/cli/` modular package split) and Plan `09-07` (`test_compose_local.py` speed-up).

## Self-Check: PASSED

- Verified modified file exists on disk: `src/ets2_realism/merge/compose.py`.
- Verified both task commits are ancestors of `HEAD`: `175ee83`, `29d38a0` (`git rev-list --count c1ad98b2a2f9128a870fd98764e31607c9ad03af..HEAD == 2`).
- Verified zero new files added to `src/ets2_realism/merge/` and `src/ets2_realism/merge/__init__.py` is unmodified.
- Verified zero stub markers (`TODO`, `FIXME`, `placeholder`, `coming soon`, `not available`) in `src/ets2_realism/merge/compose.py`.
- Verified all quality gates: `ruff check` (0 errors), `ruff format --check` (133 files formatted), `basedpyright` (0 errors, 0 warnings, 0 notes), and `pytest tests/test_compose_local.py tests/test_cli_scaffold.py -q --tb=short` (`22 passed, 1 skipped in 41.35s`).

---
*Phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture*
*Completed: 2026-12-06*
