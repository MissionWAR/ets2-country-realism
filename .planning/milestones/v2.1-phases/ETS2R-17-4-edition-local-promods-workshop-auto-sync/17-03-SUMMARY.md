---
phase: 17-4-edition-local-promods-workshop-auto-sync
plan: 03
status: complete
subsystem: publish
tags: [promods, local-sync, steamcmd, orchestration, failure-isolation, git-allowlist, ruf022, ast-dag, tdd]

# Dependency graph
requires:
  - phase: 17-4-edition-local-promods-workshop-auto-sync
    plan: 02
    provides: Production run_local_promods_sync(), 3-tier fail-closed snapshot resolver, leak-free ProMods changenote synthesizer, and surgical manifest.sii restamper in publish/promods_sync.py
provides:
  - 4-edition sequential local Workshop orchestrator in src/ets2_realism/publish/local_sync.py with LocalSyncScope ('core' | 'promods' | 'all'), optional bundle_dir/gate_report, promods_editions/promods_finalization on LocalSyncSummary, optional symlink-guarded _ResolvedBundlePaths.snapshots_dir, pairwise-distinct 4-ID validation, Core gate exit-2 blocking, bidirectional Core-vs-ProMods failure isolation, standalone --promods-only Core/Git no-op safety, and ProMods Editions/Ledger text rendering
  - RUF022 3-group sorted barrel exports for LocalSyncScope and all 19 public promods_sync symbols in src/ets2_realism/publish/__init__.py
  - Offline 4-edition orchestration, pairwise 4-ID, bidirectional failure isolation, standalone --promods-only, Git allowlist exclusion, text rendering, and strict basedpyright narrowing tests in tests/test_publish_local_sync.py and tests/test_publish_promods_sync.py
affects: [17-04, 17-05]

# Actuals (#2632, #3968)
actuals:
  tokens: 108948
  basis: touched
  tasks: 2
  commits: 3
  plan_head_before: ec8460dc860e13343d825a6d4db606575219d911
  plan_head_after: c2b996e1b709877ed6f94c556150bcc0520f0fb7

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "LocalSyncScope ('core' | 'promods' | 'all') branching in run_local_workshop_sync() with strict upfront pairwise-distinct 4-ID check, assert_promods_state_isolated(), and injected ProModsBuildCallback preserving wall_specs['publish'] (publish/ -/-> merge/)"
    - "Bidirectional Core-vs-ProMods failure isolation after Core anomaly gate allow: Core finalizes state/published.json, state/prices.lock.json, CHANGELOG_{SUMMER,WINTER}.md, and allowlisted Git commit/push strictly on core_ok before ProMods runs, while Core SteamCMD failures after gate-allow never abort ProMods"
    - "Standalone sync_scope='promods' cleanly skips Core editions (skipped_not_targeted), leaves bundle_dir/gate_report None when no bundle is provided, uses Tier 3 gh release download snapshots-latest only when neither --bundle-dir nor --snapshots-dir is supplied, and treats git_commit/git_push as a clean no-op"
    - "Frozen 4-file LOCAL_SYNC_ALLOWLISTED_GIT_FILES preventing state/promods_published.local.json from ever entering public Git commits"

key-files:
  created: []
  modified:
    - src/ets2_realism/publish/local_sync.py
    - src/ets2_realism/publish/__init__.py
    - tests/test_publish_local_sync.py
    - tests/test_publish_promods_sync.py

key-decisions:
  - "Preserved byte-identical render_local_sync_summary_text() output on sync_scope='core' (omitting Scope prefix, ProMods Editions:, and ProMods Ledger:) while rendering Scope, Gate verdict SKIPPED (promods-only), ProMods Editions:, and ProMods Ledger: whenever sync_scope != 'core' or promods_editions is non-empty"
  - "Evaluated Core finalization and opt-in Git push strictly against core_ok prior to ProMods execution on sync_scope='all', then combined ok = core_ok and promods_ok for final summary status and exit_code"
  - "Deferred fail-closed SHA256SUMS.txt verification exclusively to resolve_promods_snapshots() while guarding optional _ResolvedBundlePaths.snapshots_dir against symlinks/junctions in _resolve_bundle_paths(), keeping all existing Core-only stub-snapshot fixtures 100% green"

patterns-established:
  - "Canonical 4-edition deterministic execution and text rendering order: Core summer -> Core winter -> ProMods summer -> ProMods winter"
  - "Strict RUF022 3-group __all__ barrel ordering (UPPER_CASE, PascalCase, snake_case) verified across both Phase 14 and Phase 17 public publish exports"

requirements-completed: [PMSYNC-02, PMSYNC-03]

coverage:
  - id: D1
    description: "Extended LocalSyncSummary (sync_scope, optional bundle_dir/gate_report, promods_editions, promods_finalization), _ResolvedBundlePaths.snapshots_dir symlink/junction guard, and canonical 4-edition sequential orchestration in run_local_workshop_sync()"
    requirement: PMSYNC-03
    verification:
      - kind: integration
        ref: "tests/test_publish_local_sync.py#test_local_workshop_sync_all_scope_four_editions_order_and_snapshots_guard"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_local_workshop_sync_pairwise_distinct_four_item_ids_and_preconditions"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_local_workshop_sync_core_text_omits_promods_section"
        status: pass
    human_judgment: false
  - id: D2
    description: "Core anomaly gate exit-2 blocking across all 4 editions, bidirectional Core-vs-ProMods failure isolation, and standalone sync_scope='promods' Core/Git no-op safety"
    requirement: PMSYNC-03
    verification:
      - kind: integration
        ref: "tests/test_publish_local_sync.py#test_local_workshop_sync_four_edition_all_scope_and_bidirectional_isolation"
        status: pass
      - kind: integration
        ref: "tests/test_publish_local_sync.py#test_local_workshop_sync_promods_only_standalone_and_with_bundle_dir"
        status: pass
      - kind: integration
        ref: "tests/test_publish_local_sync.py#test_local_workshop_sync_promods_only_leaves_core_and_git_untouched"
        status: pass
    human_judgment: false
  - id: D3
    description: "Frozen 4-file LOCAL_SYNC_ALLOWLISTED_GIT_FILES excluding state/promods_published.local.json from --git-commit, RUF022 3-group publish/__init__.py barrel exports, and preserved publish/ -/-> merge/ AST DAG isolation"
    requirement: PMSYNC-02
    verification:
      - kind: integration
        ref: "tests/test_publish_promods_sync.py#test_local_workshop_sync_git_commit_never_stages_promods_ledger"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_publish_barrel_exports_phase17_symbols_in_ruf022_order"
        status: pass
      - kind: integration
        ref: "tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false

# Metrics
duration: 28min
completed: 2026-12-28
---

# Phase 17 Plan 03: 4-Edition `local_sync.py` Orchestration & RUF022 Barrel Exports Summary

**Sequential 4-edition `run_local_workshop_sync()` orchestration with pairwise-distinct 4-ID validation, Core gate exit-2 protection, bidirectional Core-vs-ProMods failure isolation, standalone `--promods-only` Core/Git no-op safety, frozen 4-file Git allowlist, and RUF022 `publish/__init__.py` barrel exports.**

## Performance

- **Duration:** 28 min (including full 65-test offline verification suite under Windows sandbox)
- **Started:** 2026-12-28T00:08:51Z
- **Completed:** 2026-12-28T00:36:45Z
- **Tasks:** 2 (strict TDD RED -> GREEN)
- **Files modified:** 4

## Accomplishments

- Extended `src/ets2_realism/publish/local_sync.py` with `LocalSyncScope = Literal["core", "promods", "all"]`, updated `LocalSyncSummary` (`bundle_dir: Path | None = None`, `gate_report: AnomalyGateReport | None = None`, `sync_scope: LocalSyncScope = "core"`, `promods_editions`, `promods_finalization`), and added symlink/junction-guarded optional `_ResolvedBundlePaths.snapshots_dir` (`T-17-10`) without altering `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` or importing `merge/`.
- Implemented upfront validation in `run_local_workshop_sync()` enforcing pairwise-distinct positive non-bool integer Workshop item IDs across all 4 configured editions (`T-17-08`), `assert_promods_state_isolated()` against `state/published.json`, and required `promods_builder` callback when `sync_scope in {"promods", "all"}`.
- Wired 4-edition orchestration in canonical deterministic order (`Core summer -> Core winter -> ProMods summer -> ProMods winter`): blocked Core anomaly gate returns `exit_code=2` before any of the 4 editions builds/uploads; after gate-allow, Core finalizes `state/published.json`, `state/prices.lock.json`, `CHANGELOG_{SUMMER,WINTER}.md`, and opt-in allowlisted Git commit/push strictly on `core_ok` before delegating ProMods editions to `run_local_promods_sync()` (`allow_gh_snapshot_fallback=False` on `all`), preserving bidirectional failure isolation.
- Implemented standalone `sync_scope="promods"` mode marking Core editions `skipped_not_targeted`, keeping `gate_report=None` (and `bundle_dir=None` when no bundle is passed), enabling Tier 3 `gh release download snapshots-latest` strictly when neither `--bundle-dir` nor `--snapshots-dir` is supplied, and treating `git_commit`/`git_push` as a clean no-op leaving Core files and Git untouched.
- Updated `render_local_sync_summary_text()` to keep `sync_scope="core"` output unchanged while rendering `Scope`, `Gate verdict: SKIPPED (promods-only)`, `ProMods Editions:`, and `ProMods Ledger:` whenever ProMods runs, and exported `LocalSyncScope` plus all 19 public `promods_sync` symbols in strict RUF022 3-group order in `src/ets2_realism/publish/__init__.py`.
- Added full offline TDD coverage across `tests/test_publish_local_sync.py` and `tests/test_publish_promods_sync.py` and narrowed existing `gate_report` assertions under strict `basedpyright` (`65 passed` across `test_publish_local_sync.py` + `test_publish_promods_sync.py` + `test_cli_scaffold.py`; `0` ruff, ruff format, and full-repo basedpyright diagnostics).

## Task Commits

Each task followed strict TDD atomic commit discipline:

1. **Task 1 RED (`test`):** `f1d346d` — `test(17-03): add failing tests for 4-edition local_sync orchestration and barrel exports`
2. **Task 1 GREEN (`feat`):** `6578fe1` — `feat(17-03): integrate 4-edition ProMods orchestration into local_sync and publish barrel`
3. **Task 2 (`test`):** `c2b996e` — `test(17-03): add failure isolation, Git boundary, and strict narrowing tests`

## Files Created/Modified

- `src/ets2_realism/publish/local_sync.py` — Added `LocalSyncScope`, optional `bundle_dir`/`gate_report`, `promods_editions`/`promods_finalization`, `_ResolvedBundlePaths.snapshots_dir` symlink/junction containment guard, pairwise-distinct 4-ID validation, 4-edition bidirectional failure-isolated orchestration, standalone `--promods-only` branch, and `ProMods Editions:` / `ProMods Ledger:` text rendering.
- `src/ets2_realism/publish/__init__.py` — Exported `LocalSyncScope` and all 19 public `publish/promods_sync.py` symbols in strict RUF022 3-group `__all__` order.
- `tests/test_publish_local_sync.py` — Added 4-edition order & snapshots symlink guard, standalone/bundle `--promods-only`, pairwise-distinct 4-ID & preconditions, Phase 17 RUF022 barrel export, gate exit-2 blocking & bidirectional Core-vs-ProMods isolation, standalone Core/Git no-op, and Core text omission tests, plus strict `basedpyright` `gate_report is not None` narrowing.
- `tests/test_publish_promods_sync.py` — Added `test_local_workshop_sync_git_commit_never_stages_promods_ledger` proving `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` remains frozen to the 4 public Core files and `--git-commit` never stages `state/promods_published.local.json`.

## Decisions Made

- Kept `render_local_sync_summary_text()` byte-identical on `sync_scope="core"` (omitting `Scope:`, `ProMods Editions:`, and `ProMods Ledger:`) while rendering `Gate verdict: SKIPPED (promods-only)`, `ProMods Editions:`, and `ProMods Ledger:` on `promods`/`all` runs.
- Finalized Core (`state/published.json`, `state/prices.lock.json`, `CHANGELOG_{SUMMER,WINTER}.md`, and opt-in Git commit/push) strictly on `core_ok` before running ProMods on `sync_scope="all"`, then computed final `ok = core_ok and promods_ok` so Core and ProMods remain bidirectionally isolated after gate-allow.
- Kept `_resolve_bundle_paths()` validating only symlink/junction containment on optional `snapshots_dir`, deferring fail-closed `SHA256SUMS.txt` verification to `resolve_promods_snapshots()` so all existing Core-only `_stage_fake_bundle()` fixtures stay 100% green.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- Windows sandbox background `pwsh` wrappers lingered after `pytest` completed cleanly (`18 passed`, `4 passed`, and `65 passed`); verified final `passed` summary lines via `manage_task(Action="status")` and terminated lingering wrappers cleanly.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Complete library orchestration layer (`publish/local_sync.py`, `publish/promods_sync.py`, `publish/__init__.py`) is verified offline (`65 passed`, `ruff check`/`ruff format --check`/`basedpyright` all `0`, `test_phase5_ast_dag_isolation_walls` green).
- Ready for Plan `17-04` to wire CLI flags (`--profile`, `--sync-scope`, `--include-promods`, `--promods-only`, `--promods-summer-item-id`, `--promods-winter-item-id`, `--mod-dir`, `--snapshots-dir`, `--promods-state`, `--allow-partial-packs`) and inject `merge.build_promods_edition` via `ProModsBuildCallback` in `src/ets2_realism/cli/publish_cmd.py`.

## Self-Check: PASSED
