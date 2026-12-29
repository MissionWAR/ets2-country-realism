---
phase: 17-4-edition-local-promods-workshop-auto-sync
plan: 05
status: complete
subsystem: scripts-docs
tags: [powershell, windows-launcher, task-scheduler, promods, smoke-probe, docs-sync, cli-reference, tdd]

# Dependency graph
requires:
  - phase: 17-4-edition-local-promods-workshop-auto-sync
    plan: 04
    provides: --profile on publish steamcmd-prep, 9 ProMods flags and opt-in env fallbacks on publish local-sync, and top-of-DAG merge DI adapter
provides:
  - PowerShell 5.1-compatible scripts/local_workshop_sync.ps1 with $PSBoundParameters precedence (CLI > env > local JSON > default), Resolve-JsonBoolSetting strict boolean parser, 8-key $forbiddenKeys secret guard (adding steam_web_api_key and web_api_key), pre-flight conflict guards, pairwise-distinct positive-integer 4-ID validation, and Core-only ProMods non-leakage
  - Non-interactive _run_pwsh_redirected PowerShell test battery in tests/test_publish_local_sync.py covering all 4-edition ProMods/smoke-probe precedence paths, all 8 forbidden keys, bad JSON booleans, duplicate/invalid 4-IDs, and PS 5.1 AST/syntax hygiene
  - Updated docs/WORKSHOP_PUBLISHING.md documenting 4-edition local sync JSON template (3846827813 / 3846828948), all 8 rejected secret keys, Friday 4-edition Windows Task Scheduler runbook, mid-week --promods-only runbook, and gitignored state/promods_published.local.json isolation and recovery
  - Live-parser-synchronized docs/CLI_REFERENCE.md documenting --profile on publish steamcmd-prep, all 9 new ProMods flags on publish local-sync, and STEAM_PROMODS_SUMMER_ITEM_ID / STEAM_PROMODS_WINTER_ITEM_ID + ETS2_MOD_DIR env vars
affects: []

# Actuals (#2632, #3968)
actuals:
  tokens: 59149
  basis: touched
  tasks: 2
  commits: 3
  plan_head_before: e68cc6081e08d9ddb7a6c2b8d0ae343ec9d52ff5
  plan_head_after: 47b9ee231f016a0d875d75448cc6cb49f5f0e84b

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Strict PowerShell 5.1 JSON boolean validation via Resolve-JsonBoolSetting rejecting string 'false' or numeric 0/1 values before invoking uv"
    - "Pre-flight defense-in-depth 8-key $forbiddenKeys check and pairwise-distinct positive-integer 4-ID validation in scripts/local_workshop_sync.ps1 while ignoring ambient ProMods env/JSON IDs on Core-only runs"
    - "Batched non-interactive _run_pwsh_redirected test harness paired with direct -File invocations and stub uv.cmd for fast, hang-free Windows PowerShell verification"

key-files:
  created: []
  modified:
    - scripts/local_workshop_sync.ps1
    - tests/test_publish_local_sync.py
    - docs/WORKSHOP_PUBLISHING.md
    - docs/CLI_REFERENCE.md

key-decisions:
  - "Validated all four JSON boolean settings (include_promods, allow_partial_packs, smoke_probe, strict_smoke_probe) upfront via Resolve-JsonBoolSetting whenever local_workshop_sync.local.json is loaded so type mistakes never hide behind CLI overrides"
  - "Scoped pre-flight ProMods item ID uniqueness checks on Core-only runs to explicit CLI -ProMods{Summer,Winter}ItemId parameters only, preserving D-02 ambient env/JSON non-interference while still rejecting explicit CLI collisions"
  - "Extended _run_pwsh_redirected with optional env override and registered both new PowerShell test functions in test_windows_local_sync_ps1_tests_use_redirected_noninteractive_helper so all 4 launcher tests enforce non-interactive temp-file stdio"

patterns-established:
  - "PowerShell 5.1 strict-mode parameter precedence pattern ($PSBoundParameters.ContainsKey + Resolve-Setting + Resolve-JsonBoolSetting) with pre-flight conflict/ID validation before uv dispatch"

requirements-completed: [PMSYNC-05]

coverage:
  - id: D1
    description: "Upgraded scripts/local_workshop_sync.ps1 (strictly PS 5.1 compatible, UTF-8 no-BOM LF-only) with 11 ProMods & smoke-probe parameters, Resolve-JsonBoolSetting, 8-key $forbiddenKeys guard, CLI > env > JSON > default precedence, pre-flight conflict/4-ID validation, and Core-only ProMods non-leakage"
    requirement: PMSYNC-05
    verification:
      - kind: integration
        ref: "tests/test_publish_local_sync.py#test_windows_local_sync_ps1_ast_parses_cleanly"
        status: pass
      - kind: integration
        ref: "tests/test_publish_local_sync.py#test_windows_local_sync_ps1_promods_and_smoke_probe_precedence_and_guards"
        status: pass
      - kind: integration
        ref: "tests/test_publish_local_sync.py#test_windows_local_sync_ps1_rejects_new_forbidden_keys_bad_bools_and_duplicate_4_ids"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_windows_local_sync_ps1_tests_use_redirected_noninteractive_helper"
        status: pass
    human_judgment: false
  - id: D2
    description: "Updated docs/WORKSHOP_PUBLISHING.md with 4-edition scripts/local_workshop_sync.local.json template (3846827813 / 3846828948), 8-key secret rejection, Friday 4-edition Windows Task Scheduler runbook, mid-week --promods-only runbook, and gitignored state/promods_published.local.json recovery instructions"
    requirement: PMSYNC-05
    verification:
      - kind: integration
        ref: "tests/test_docs_sync.py"
        status: pass
      - kind: integration
        ref: "tests/test_license_taint_gate.py"
        status: pass
    human_judgment: false
  - id: D3
    description: "Synchronized docs/CLI_REFERENCE.md 100% with live build_parser() documenting --profile on publish steamcmd-prep, all 9 new ProMods flags on publish local-sync, and STEAM_PROMODS_SUMMER_ITEM_ID / STEAM_PROMODS_WINTER_ITEM_ID + ETS2_MOD_DIR environment variables"
    requirement: PMSYNC-05
    verification:
      - kind: integration
        ref: "tests/test_docs_sync.py#test_cli_reference_matches_live_build_parser_version_commands_and_options"
        status: pass
      - kind: integration
        ref: "tests/test_license_taint_gate.py"
        status: pass
    human_judgment: false

# Metrics
duration: 26min
completed: 2026-12-28
---

# Phase 17 Plan 05: PowerShell 5.1 Launcher & Documentation Sync Summary

**Upgraded `scripts/local_workshop_sync.ps1` (PS 5.1 compatible) with 4-edition ProMods & Phase 16 smoke-probe flags, `Resolve-JsonBoolSetting`, 8-key `$forbiddenKeys` rejection, and pre-flight conflict/4-ID validation, then synchronized `docs/WORKSHOP_PUBLISHING.md` and `docs/CLI_REFERENCE.md` to live `build_parser()` with 295/295 Phase 17 tests and static quality gates passing.**

## Performance

- **Duration:** 26 min (including the 16-minute 295-test 8-file Phase 17 verification suite under Windows sandbox)
- **Started:** 2026-12-28T01:09:43Z
- **Completed:** 2026-12-28T01:36:10Z
- **Tasks:** 2 (Task 1 strict TDD RED -> GREEN; Task 2 docs sync & full Phase 17 verification)
- **Files modified:** 4

## Accomplishments

- Upgraded `scripts/local_workshop_sync.ps1` (strictly PowerShell 5.1 compatible, UTF-8 no-BOM LF-only, zero `?:`/`??`/`-AsHashtable`, `0` AST parse errors) with 11 new parameters (`-SyncScope`, `-IncludeProMods`, `-ProModsOnly`, `-ProModsSummerItemId`, `-ProModsWinterItemId`, `-ModDir`, `-SnapshotsDir`, `-ProModsState`, `-AllowPartialPacks`, `-StrictSmokeProbe`, `-NoSmokeProbe`), canonical env vars (`STEAM_PROMODS_SUMMER_ITEM_ID`, `STEAM_PROMODS_WINTER_ITEM_ID`, `ETS2_MOD_DIR`), strict `CLI > env > JSON > default` precedence, upfront `Resolve-JsonBoolSetting` validation, expanded 8-key `$forbiddenKeys` (adding `steam_web_api_key` and `web_api_key`), pre-flight scope/smoke-probe conflict rejection, pairwise-distinct positive-integer 4-ID checking, and Core-only ProMods non-leakage (`D-14`, `D-15`, `T-17-13`, `T-17-14`).
- Added comprehensive non-interactive `_run_pwsh_redirected` launcher tests in `tests/test_publish_local_sync.py` (`test_windows_local_sync_ps1_promods_and_smoke_probe_precedence_and_guards` and `test_windows_local_sync_ps1_rejects_new_forbidden_keys_bad_bools_and_duplicate_4_ids`), extended `_run_pwsh_redirected` with optional `env` override, and registered both new tests in `test_windows_local_sync_ps1_tests_use_redirected_noninteractive_helper` (`6 passed` in `6.36s`).
- Updated `docs/WORKSHOP_PUBLISHING.md` with the 4-edition local sync overview, complete 4-edition `scripts/local_workshop_sync.local.json` template (public ProMods IDs `3846827813` / `3846828948`, placeholder Core IDs, all 8 rejected secret keys), Friday 4-edition Windows Task Scheduler runbook (interactive user account only, never `NT AUTHORITY\SYSTEM`), mid-week `--promods-only` ProMods-update runbook (Tier 3 `snapshots-latest` `SHA256SUMS.txt` download, `require_all_packs=True` vs `-AllowPartialPacks`, Core/Git no-op), and gitignored `state/promods_published.local.json` isolation & `-ProModsOnly -Force` recovery guide (`D-16`, `T-17-15`).
- Synchronized `docs/CLI_REFERENCE.md` 100% with live `build_parser()`: added `--profile` (`core` | `promods`) on `publish steamcmd-prep`, documented all 9 new ProMods flags on `publish local-sync` with 4-edition and `--promods-only` examples, and updated the Environment Variables tables with `STEAM_PROMODS_SUMMER_ITEM_ID`, `STEAM_PROMODS_WINTER_ITEM_ID`, and `ETS2_MOD_DIR` (`D-16`).
- Verified the full Phase 17 verification matrix: `tests/test_docs_sync.py`, `tests/test_license_taint_gate.py`, `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_steamcmd.py`, `tests/test_publish_smoke_probe.py`, `tests/test_publish_gate.py`, and `tests/test_cli_scaffold.py` (`295 passed`) plus repo-wide `ruff check`, `ruff format --check` (`172 files already formatted`), and strict `basedpyright` (`0 errors, 0 warnings, 0 notes`).

## Task Commits

Each task followed atomic commit discipline (strict TDD RED -> GREEN for Task 1):

1. **Task 1 RED (`test`):** `edc0eea` — `test(17-05): add failing PowerShell 5.1 launcher tests for ProMods, smoke probe, and 8-key guards`
2. **Task 1 GREEN (`feat`):** `4ea2ed6` — `feat(17-05): upgrade PowerShell 5.1 local sync launcher for 4-edition ProMods and smoke probe`
3. **Task 2 (`docs`):** `47b9ee2` — `docs(17-05): document 4-edition local ProMods sync runbooks and sync CLI_REFERENCE.md`

## Files Created/Modified

- `scripts/local_workshop_sync.ps1` — PowerShell 5.1-compatible 4-edition local sync launcher with `Resolve-JsonBoolSetting`, 11 new ProMods/smoke-probe parameters, 8-key `$forbiddenKeys`, pre-flight conflict/4-ID validation, and Core-only ProMods non-leakage.
- `tests/test_publish_local_sync.py` — Extended `_run_pwsh_redirected` with optional `env`, added `test_windows_local_sync_ps1_promods_and_smoke_probe_precedence_and_guards` and `test_windows_local_sync_ps1_rejects_new_forbidden_keys_bad_bools_and_duplicate_4_ids`, and updated the non-interactive AST helper guard to cover all 4 launcher tests.
- `docs/WORKSHOP_PUBLISHING.md` — Added 4-edition local sync template (`3846827813` / `3846828948`), 8-key secret guard documentation, Friday 4-edition Task Scheduler runbook, mid-week `--promods-only` runbook, and `state/promods_published.local.json` isolation/recovery instructions.
- `docs/CLI_REFERENCE.md` — Synced `--profile` on `publish steamcmd-prep`, all 9 ProMods flags and examples on `publish local-sync`, and `STEAM_PROMODS_SUMMER_ITEM_ID` / `STEAM_PROMODS_WINTER_ITEM_ID` + `ETS2_MOD_DIR` in the Environment Variables tables.

## Decisions Made

- Validated all 4 JSON boolean keys (`include_promods`, `allow_partial_packs`, `smoke_probe`, `strict_smoke_probe`) upfront via `Resolve-JsonBoolSetting` whenever `local_workshop_sync.local.json` is loaded so string/integer boolean mistakes fail fast even when CLI switches override scope or smoke-probe mode.
- Scoped Core-only pre-flight ProMods ID collision checks to explicit CLI `-ProMods{Summer,Winter}ItemId` arguments so ambient env or JSON ProMods IDs never interfere with Core-only runs (`D-02`) while explicit CLI collisions still fail pre-flight (`D-15`).
- Extended `_run_pwsh_redirected` with optional `env` override and enforced AST helper coverage on all 4 PowerShell launcher tests to guarantee zero Windows pipe-EOF hangs.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- During Task 2's 8-file Phase 17 pytest run (`295 passed in 974.57s`), the Windows `pwsh` wrapper missed its final exit notification after printing `295 passed`; inspected `manage_task(Action="status")`, confirmed the complete `295 passed` output, and terminated the lingering wrapper cleanly.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- All 5 plans of Phase 17 (`17-01` through `17-05`, covering `PMSYNC-01` through `PMSYNC-05`) are complete, verified offline (`295 passed`, `ruff`/`format`/`basedpyright` all `0`, AST DAG isolation wall and zero-taint gates green).
- Ready for Phase 17 verification and Phase 18 (Python 3.14 `sysmon` branch coverage, `compat-py312` CI job, v2.0 advisory closure, and `2.1.0` polish).

## Self-Check: PASSED
