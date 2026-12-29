---
phase: 18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish
plan: 02
subsystem: testing
tags: [promods-sync, local-sync, powershell, regression-tests, branch-coverage, offline, py314-01]

# Dependency graph
requires:
  - phase: 17-4-edition-local-promods-workshop-auto-sync
    provides: "17-REVIEW-FIX.md hardened fixes CR-01 and WR-01..WR-05 in publish/promods_sync.py, cli/publish_cmd.py, and scripts/local_workshop_sync.ps1"
provides:
  - "Dedicated 100%-offline regression tests in tests/test_publish_promods_sync.py locking CR-01, WR-01, WR-02, and WR-03"
  - "Dedicated 100%-offline CLI and PowerShell regression tests in tests/test_publish_local_sync.py locking CR-01 (CLI catch), WR-04, and WR-05"
affects: [18-03, 18-04]

# Actuals (#2632)
actuals:
  tokens: 45500
  basis: touched
  tasks: 2
  commits: 2
  plan_head_before: 68d11affffff35af6bb7fa38d77540e05c621539
  plan_head_after: 845e9381a249b572525dc7c700f04071410e3845

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Batched in-process PowerShell scriptblock harness via _run_pwsh_redirected() + stub uv.cmd testing explicit -Switch:$false overrides and upfront JSON contradictions without pipe-EOF hangs"
    - "Zero-unittest.mock, basedpyright-strict function-based regression tests exercising VFS error isolation, byte-exact manifest.sii rollback, receipt preservation, and spaced-path scrubbing"

key-files:
  created: []
  modified:
    - tests/test_publish_promods_sync.py
    - tests/test_publish_local_sync.py

key-decisions:
  - "Used a single batched PowerShell scriptblock harness via _run_pwsh_redirected() to test WR-04 uppercase/mixed-case enums and WR-05 explicit -Switch:$false overrides accurately (since pwsh -File does not evaluate $false switch literals) while keeping Windows execution fast and deterministic"

patterns-established:
  - "All 6 Phase 17 17-REVIEW-FIX.md fixes (CR-01, WR-01..WR-05) are regression-locked offline ahead of Wave 2/3 Python 3.14 sysmon --cov-branch measurement"

requirements-completed: [PY314-01]

coverage:
  - id: D1
    description: "Offline regression tests in tests/test_publish_promods_sync.py lock Phase 17 CR-01 (ProtectedPayloadError, UnsupportedCompressionError, zlib.error, zipfile.BadZipFile isolation preserving Core ledger advancement in sync_scope='all')"
    requirement: "PY314-01"
    verification:
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_promods_sync_cr01_vfs_errors_preserve_core_isolation"
        status: pass
    human_judgment: false
  - id: D2
    description: "Offline regression tests in tests/test_publish_promods_sync.py lock Phase 17 WR-01 (backslash/quote/control-char rejection and byte-exact universal/manifest.sii rollback on SHA-256 or profile='promods' validation failure), WR-02 (countries_patched>=1, post-upload SteamCmdPublishReceipt preservation on write OSError, guarded write_local_promods_ledger recovery), and WR-03 (spaced Windows/POSIX/UNC paths, exact local_paths literals, and promods-*.zip scrubbing)"
    requirement: "PY314-01"
    verification:
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_restamp_promods_manifest_wr01_backslash_rejection_and_atomic_rollback"
        status: pass
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_promods_sync_wr02_countries_patched_receipt_preservation_and_ledger_guard"
        status: pass
      - kind: unit
        ref: "tests/test_publish_promods_sync.py#test_scrub_sensitive_text_wr03_spaced_paths_literals_and_promods_zip"
        status: pass
    human_judgment: false
  - id: D3
    description: "Offline CLI and Windows PowerShell regression tests in tests/test_publish_local_sync.py lock Phase 17 CR-01 CLI VFS/zlib exit-1 catch, WR-04 lowercase enum normalization for CLI and JSON SyncScope/TargetEdition/Layout, and WR-05 upfront JSON contradiction rejection with zero uv invocation plus explicit -Switch:$false overrides"
    requirement: "PY314-01"
    verification:
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_cli_publish_local_sync_cr01_catches_vfs_and_zlib_errors_cleanly"
        status: pass
      - kind: integration
        ref: "tests/test_publish_local_sync.py#test_windows_local_sync_ps1_wr04_wr05_case_normalization_contradictions_and_false_overrides"
        status: pass
    human_judgment: false

# Metrics
duration: 24min
completed: 2026-12-29
status: complete
---

# Phase 18 Plan 02: Phase 17 Review-Fix Regression Tests Summary

**Locked all 6 Phase 17 `17-REVIEW-FIX.md` hardened edge cases (`CR-01` & `WR-01`–`WR-05`) with 100%-offline, strict-typed, zero-`unittest.mock` regression tests in `tests/test_publish_promods_sync.py` and `tests/test_publish_local_sync.py` (`D-05`).**

## Performance

- **Duration:** 24 min
- **Started:** 2026-12-29T10:14:44Z
- **Completed:** 2026-12-29T10:38:30Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments
- Added 4 regression test functions (`10` parametrized/unit cases) to `tests/test_publish_promods_sync.py` covering `CR-01` (`ProtectedPayloadError`, `UnsupportedCompressionError`, `zlib.error`, `zipfile.BadZipFile` builder isolation + Core-vs-ProMods isolation in `run_local_workshop_sync(sync_scope="all")`), `WR-01` (backslash/quote/control-char rejection + byte-exact `universal/manifest.sii` rollback on both canonical SHA-256 mismatch and `profile="promods"` validation failure), `WR-02` (`ProModsBuildOutput(countries_patched=0)` `ValidationError`, live `SteamCmdPublishReceipt` preservation & confirmed ledger advancement on `write_publish_receipt` `OSError`, and structured failure retaining `existing_ledger` on `write_local_promods_ledger` `OSError`), and `WR-03` (spaced Windows/POSIX/UNC paths, exact `local_paths` literals, and `promods-*.zip` archive filename scrubbing).
- Added 2 regression test functions (`4` parametrized/integration cases) to `tests/test_publish_local_sync.py` covering `CR-01` CLI catch (`main(["publish", "local-sync", ...])` catching `ProtectedPayloadError`, `UnsupportedCompressionError`, and `zlib.error` cleanly with exit code `1` and stderr message), `WR-04` (CLI uppercase `-SyncScope ALL -TargetEdition SUMMER -Layout ZIP` and JSON mixed-case `ProMods`/`Winter`/`Zip` `.ToLowerInvariant()` forwarding), and `WR-05` (upfront JSON contradictions exiting `1` with zero `uv` invocation even when CLI flags are passed, plus explicit `-IncludeProMods:$false -AllowPartialPacks:$false -StrictSmokeProbe:$false` and `-NoSmokeProbe:$false` beating JSON booleans).
- Verified both full test files (`23/23` in `tests/test_publish_promods_sync.py` and `43/43` in `tests/test_publish_local_sync.py`) pass cleanly offline with zero `ruff`, `ruff format`, or `basedpyright` diagnostics and zero `unittest.mock` imports.

## Task Commits

Each task was committed atomically:

1. **Task 1: Add CR-01 and WR-01..WR-03 offline regression tests to `tests/test_publish_promods_sync.py`** - `37448ab` (`test(18-02): add CR-01 and WR-01..WR-03 ProMods sync regression tests`)
2. **Task 2: Add CR-01 CLI catch and WR-04/WR-05 PowerShell regression tests to `tests/test_publish_local_sync.py`** - `845e938` (`test(18-02): add CR-01 CLI catch and WR-04/WR-05 PowerShell regression tests`)

## Files Created/Modified
- `tests/test_publish_promods_sync.py` - Added `test_promods_sync_cr01_vfs_errors_preserve_core_isolation`, `test_restamp_promods_manifest_wr01_backslash_rejection_and_atomic_rollback`, `test_promods_sync_wr02_countries_patched_receipt_preservation_and_ledger_guard`, and `test_scrub_sensitive_text_wr03_spaced_paths_literals_and_promods_zip`.
- `tests/test_publish_local_sync.py` - Added `test_cli_publish_local_sync_cr01_catches_vfs_and_zlib_errors_cleanly` and `test_windows_local_sync_ps1_wr04_wr05_case_normalization_contradictions_and_false_overrides`.

## Decisions Made
- Executed the WR-04/WR-05 PowerShell cases inside a single batched scriptblock harness via `_run_pwsh_redirected()` so PowerShell evaluates explicit `-Switch:$false` boolean parameters accurately (matching interactive operator invocations) while running all 6 subcases inside one PowerShell process.

## Deviations from Plan

None - plan executed exactly as written. (Note: `LocalSyncSummary` exposes Core success via `editions["summer"/"winter"].status == "uploaded"`, `finalization.wrote_ledger is True`, and `prices_lock_updated is True` rather than a `core_ok` attribute; assertions check those exact live fields.)

## Verification Summary
- `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py -q --tb=short`: **23 passed** (158.44s)
- `uv run --offline python -u -m pytest tests/test_publish_local_sync.py -k "cr01 or wr04 or wr05 or windows_local_sync_ps1" -q --tb=short`: **9 passed, 34 deselected** (9.52s)
- `uv run --offline python -u -m pytest tests/test_publish_local_sync.py -q --tb=short`: **43 passed** (653.59s)
- `uv run --offline ruff check tests/test_publish_promods_sync.py tests/test_publish_local_sync.py`: **All checks passed!**
- `uv run --offline ruff format --check tests/test_publish_promods_sync.py tests/test_publish_local_sync.py`: **2 files already formatted**
- `uv run --offline basedpyright tests/test_publish_promods_sync.py tests/test_publish_local_sync.py`: **0 errors, 0 warnings, 0 notes**
- `unittest.mock` scan across both modified test files: **0 hits**

## Issues Encountered
- On Windows `pwsh`, backgrounded `uv run ... pytest` commands occasionally lingered after printing their exit summary without firing a completion wakeup; resolved cleanly via `NotificationTimeoutSeconds` + `manage_task(Action="status")` checks and an explicit `DONE_EXIT=$LASTEXITCODE` sentinel.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Wave 1 (Plans `18-01` and `18-02`) is 100% complete with strictly disjoint file sets and all Phase 17 `17-REVIEW-FIX.md` edge cases regression-locked.
- Ready for Wave 2 Plan `18-03` (local Python `3.14` provisioning, `pyproject.toml` `branch = true`, uniform `3.14` workflow rollout, and parallel lightweight `compat-py312` job).

## Self-Check: PASSED
- Modified files verified on disk (`tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`).
- Both task commits verified as ancestors of `HEAD` (`37448ab`, `845e938`), matching measured `commits: 2` (`68d11affffff35af6bb7fa38d77540e05c621539..845e9381a249b572525dc7c700f04071410e3845`).
- Coverage block (`D1`–`D3`) contains non-empty `status: pass` verification entries with `human_judgment: false` for all shipped deliverables.

---
*Phase: 18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish*
*Completed: 2026-12-29*
