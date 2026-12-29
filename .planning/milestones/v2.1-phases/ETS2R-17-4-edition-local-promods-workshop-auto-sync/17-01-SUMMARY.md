---
phase: 17-4-edition-local-promods-workshop-auto-sync
plan: 01
status: complete
subsystem: publish
tags: [promods, steamcmd, vdf, ledger, gitignore, pydantic, ast-dag, tdd]

# Dependency graph
requires:
  - phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
    provides: SteamCMD cached_login receipt runner with post-upload smoke probe forwarding and publish/_io.py atomic I/O helpers
provides:
  - Profile-aware prepare_steamcmd_upload(..., profile: PackageProfile = 'core') and PreparedSteamCmdUpload.profile in publish/vdf.py
  - Private _VersionedEditionState(Protocol) in publish/ledger.py widening resolve_next_package_version() without altering __all__
  - AST-pure local ProMods ledger, DI ProModsBuildCallback protocol, path isolation guard, and vertical happy-path run_local_promods_sync() in src/ets2_realism/publish/promods_sync.py
  - Gitignore rule protecting state/promods_published.local.json in .gitignore
  - Offline TDD suites in tests/test_publish_promods_sync.py and tests/test_publish_steamcmd.py
affects: [17-02, 17-03, 17-04, 17-05]

# Actuals (#2632, #3968)
actuals:
  tokens: 103523
  basis: touched
  tasks: 2
  commits: 4
  plan_head_before: efe1ec663ecea27481a0e2779275efba4079d80a
  plan_head_after: 15f11853d8500d186814ccefa86c01dbbf6cec69

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Profile-forwarded Offline SCS Validation inside prepare_steamcmd_upload(..., profile='promods') enforcing 0 errors and 0 warnings before strict 4-key update VDF emission"
    - "Private structural _VersionedEditionState(Protocol) in publish/ledger.py enabling LocalProModsEditionState ISO-week version bumps with zero ProMods coupling"
    - "Typed ProModsBuildCallback DI protocol in publish/promods_sync.py preserving wall_specs['publish'] (publish/ -/-> merge/) AST DAG isolation"
    - "Defense-in-depth assert_promods_state_isolated() refusing symlinks/junctions, published.json filenames (case-insensitive), resolved Core path collisions, and directory write targets"

key-files:
  created:
    - src/ets2_realism/publish/promods_sync.py
    - tests/test_publish_promods_sync.py
  modified:
    - .gitignore
    - src/ets2_realism/publish/vdf.py
    - src/ets2_realism/publish/ledger.py
    - tests/test_publish_steamcmd.py

key-decisions:
  - "Defined ProModsEditionStatus in publish/promods_sync.py mirroring LocalSyncEditionStatus so local_sync.py imports promods_sync.py unidirectionally with zero circular imports"
  - "Kept _VersionedEditionState private in publish/ledger.py so ledger.__all__ stays strictly unchanged and lexicographically sorted"
  - "Refused directory targets explicitly with ValueError in write_local_promods_ledger() so Windows and POSIX fail uniformly before os.replace()"

patterns-established:
  - "AST-pure publish/promods_sync.py module: zero merge/fetch/audit/cli/logging/httpx/openpyxl imports, zero print() calls, and strict RUF022 3-group __all__ ordering"
  - "Gitignored schema_version=1 LocalProModsLedger isolated from tracked state/published.json with atomic UTF-8 no-BOM LF writes"

requirements-completed: [PMSYNC-01, PMSYNC-02]

coverage:
  - id: D1
    description: "Profile-aware prepare_steamcmd_upload(..., profile='promods'|'core') and PreparedSteamCmdUpload.profile enforcing Offline SCS Validation (0 errors, 0 warnings), strict 4-key VDF outside contentfolder, idempotency, and concurrent directory isolation"
    requirement: PMSYNC-01
    verification:
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_prepare_steamcmd_upload_promods_profile_dir_and_zip_idempotent"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_prepare_steamcmd_upload_core_profile_rejects_promods_tree_and_invalid_profile"
        status: pass
    human_judgment: false
  - id: D2
    description: "Gitignored state/promods_published.local.json rule in .gitignore and LocalProModsLedger v1 atomic UTF-8 no-BOM LF persistence with BOM/CRLF/extra-key/directory/symlink/published.json isolation guards"
    requirement: PMSYNC-02
    verification:
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_gitignore_ignores_local_promods_ledger"
        status: pass
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_local_promods_ledger_round_trip_and_strict_hygiene"
        status: pass
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_assert_promods_state_isolated_and_symlink_guards"
        status: pass
    human_judgment: false
  - id: D3
    description: "Structural _VersionedEditionState(Protocol) in publish/ledger.py widening resolve_next_package_version() for LocalProModsEditionState without altering publish/ledger.py:__all__"
    requirement: PMSYNC-02
    verification:
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_resolve_next_package_version_structural_compatibility_with_local_promods_state"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_publish_ledger_ast_purity_and_sorted_all"
        status: pass
    human_judgment: false
  - id: D4
    description: "AST-pure src/ets2_realism/publish/promods_sync.py with ProModsBuildOutput/ProModsBuildCallback DI and end-to-end vertical tracer run_local_promods_sync() preserving wall_specs['publish']"
    requirement: PMSYNC-02
    verification:
      - kind: integration
        ref: "tests/test_publish_promods_sync.py#test_tracer_local_promods_sync_end_to_end_and_idempotent"
        status: pass
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_publish_promods_sync_ast_purity_and_ruf022_all"
        status: pass
      - kind: integration
        ref: "tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false

# Metrics
duration: 18min
completed: 2026-12-27
---

# Phase 17 Plan 01: Vertical Tracer, Profile-Aware VDF Staging & Local ProMods Ledger Summary

**Profile-aware `prepare_steamcmd_upload(..., profile="promods")` staging, gitignored `state/promods_published.local.json` isolation, structural `ledger.py` ISO-week versioning, and an AST-pure vertical `run_local_promods_sync()` tracer proven end-to-end.**

## Performance

- **Duration:** ~18 min active execution (excluding a Windows background-task exit wakeup pause)
- **Started:** 2026-12-27T22:27:16Z
- **Completed:** 2026-12-27T23:26:19Z
- **Tasks:** 2 (1 vertical tracer + 1 TDD expansion)
- **Files modified:** 6 (2 created, 4 modified)

## Accomplishments

- Extended `src/ets2_realism/publish/vdf.py::prepare_steamcmd_upload()` and `PreparedSteamCmdUpload` with `profile: PackageProfile = "core"` (`D-03`, `PMSYNC-01`), validating profile values fail-closed, forwarding `profile` to `validate_workshop_package()` (`0` errors, `0` warnings), and verifying idempotency and concurrent staging isolation in both `dir` and `zip` layouts.
- Added `state/promods_published.local.json` to `.gitignore` (verified via `git check-ignore -v` exiting `0`) and widened `src/ets2_realism/publish/ledger.py::resolve_next_package_version()` via private `_VersionedEditionState(Protocol)` while leaving `publish/ledger.py:__all__` strictly sorted and unchanged.
- Created AST-pure `src/ets2_realism/publish/promods_sync.py` (`D-05`, `D-06`, `PMSYNC-02`) with frozen strict Pydantic v2 models (`LocalProModsEditionState`, `LocalProModsLedger`, `LocalProModsFinalizationResult`, `LocalSyncProModsEditionOutcome`, `ProModsBuildOutput`, `ProModsSyncConfig`), `ProModsBuildCallback` DI protocol, `assert_promods_state_isolated()`, atomic ledger I/O, and working vertical-tracer `run_local_promods_sync()` with zero `merge/fetch/audit/cli/logging/httpx/openpyxl` imports and zero `print()` calls.
- Added offline TDD suites in `tests/test_publish_promods_sync.py` and `tests/test_publish_steamcmd.py` covering end-to-end ProMods sync, idempotency, concurrency, BOM/CRLF/extra-key/directory/symlink/Core-collision rejection, `.2 -> .3 -> .10` ISO-week bumps, `.gitignore` enforcement, RUF022 `__all__`, and AST DAG walls (`29 passed`, `0` ruff/format/basedpyright diagnostics).

## Task Commits

Each task followed strict TDD RED -> GREEN atomic commits:

1. **Task 1 RED (`test`):** `9497e14` — `test(17-01): add failing vertical tracer test for local ProMods sync`
2. **Task 1 GREEN (`feat`):** `9cd4da7` — `feat(17-01): implement profile-aware VDF staging and local ProMods sync tracer`
3. **Task 2 RED (`test`):** `0eb9dfe` — `test(17-01): add PMSYNC-01 profile VDF and PMSYNC-02 ledger/isolation tests`
4. **Task 2 GREEN (`fix`):** `15f1185` — `fix(17-01): refuse directory targets in write_local_promods_ledger and tighten test types`

## Files Created/Modified

- `.gitignore` — Added `state/promods_published.local.json` ignore rule.
- `src/ets2_realism/publish/vdf.py` — Added `profile: PackageProfile = "core"` to `PreparedSteamCmdUpload` and `prepare_steamcmd_upload()`, forwarding `profile` to `validate_workshop_package()`.
- `src/ets2_realism/publish/ledger.py` — Added private `_VersionedEditionState(Protocol)` widening `resolve_next_package_version()` without changing `__all__`.
- `src/ets2_realism/publish/promods_sync.py` — Created AST-pure local ProMods ledger, DI builder DTO/protocol, path isolation guard, and vertical-tracer `run_local_promods_sync()`.
- `tests/test_publish_promods_sync.py` — Created vertical tracer and `PMSYNC-02` unit/AST/gitignore/ledger test suite.
- `tests/test_publish_steamcmd.py` — Added `PMSYNC-01` `profile="promods"` vs `"core"`, invalid profile, `dir`/`zip` idempotency, and concurrent staging tests.

## Decisions Made

- Defined `ProModsEditionStatus` inside `publish/promods_sync.py` mirroring `LocalSyncEditionStatus` so `publish/local_sync.py` can import from `publish/promods_sync.py` in Wave 2 with zero circular dependencies.
- Kept `_VersionedEditionState` underscore-prefixed (private) in `publish/ledger.py` so `tests/test_publish_gate.py`'s strict sorted `__all__` contract remains untouched while `LocalProModsEditionState` satisfies `resolve_next_package_version()` structurally under `basedpyright`.
- Added an explicit `path.exists() and path.is_dir()` check in `write_local_promods_ledger()` raising `ValueError` uniformly across Windows and POSIX instead of surfacing OS-specific `PermissionError` / `IsADirectoryError` from `os.replace()`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Refused directory targets uniformly in `write_local_promods_ledger()`**
- **Found during:** Task 2 (RED expansion test `test_local_promods_ledger_round_trip_and_strict_hygiene`)
- **Issue:** On Windows, calling `write_local_promods_ledger()` with an existing directory target fell through to `os.replace()` and raised `PermissionError: [WinError 5] Access is denied` instead of `ValueError`.
- **Fix:** Added an explicit `if path.exists() and path.is_dir(): raise ValueError(...)` check in `write_local_promods_ledger()`.
- **Files modified:** `src/ets2_realism/publish/promods_sync.py`
- **Verification:** `tests/test_publish_promods_sync.py::test_local_promods_ledger_round_trip_and_strict_hygiene` passes cleanly.
- **Committed in:** `15f1185`

---

**Total deviations:** 1 auto-fixed (1 Rule 1 bug).
**Impact on plan:** Hardened cross-platform error consistency with zero scope creep.

## Issues Encountered

- Initial Task 1 synthetic ProMods Workshop tree omitted ProMods UK `regions[]` (`scotland`, `wales`), causing real `validate_workshop_package(..., profile="promods")` to catch `ETS2R-INV-REGIONS` as intended; updated the test fixture helper to include ProMods UK `regions[]` alongside synthetic `georgia.sui` + `georgia/speed_limits.sii`.
- A long Windows background `pytest` task (`29 passed`) missed its exit wakeup notification; verified completion via `manage_task(Action="status")` and terminated the lingering shell wrapper.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `publish/vdf.py`, `publish/ledger.py`, `.gitignore`, and `publish/promods_sync.py` foundations are complete and verified (`29 passed`, `ruff`/`format`/`basedpyright` 0 errors, AST walls green).
- Ready for Plan `17-02` to expand `publish/promods_sync.py` with 3-tier fail-closed `resolve_promods_snapshots()`, surgical `restamp_promods_manifest_version()`, and leak-free `synthesize_promods_changenote()`.

## Self-Check: PASSED
