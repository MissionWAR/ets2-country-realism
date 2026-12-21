---
phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
plan: 03
subsystem: publish
tags: [publish, local-sync, cli, windows, powershell, cached_login, tdd, security]

# Dependency graph
requires:
  - phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
    provides: "allow_core_anomalies gate partitioning and cached_login SteamCMD auth mode (14-01)"
  - phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
    provides: "Phase A handoff ledger promotion and cycle-free alert-issue/Phase B PR summary renderers (14-02)"
provides:
  - "AST-DAG-clean zero-cloud-secret local SteamCMD Workshop sync orchestrator in src/ets2_realism/publish/local_sync.py (D-06, D-07)"
  - "RUF022 3-group barrel exports in src/ets2_realism/publish/__init__.py and full Phase 14 CLI wiring in src/ets2_realism/cli/publish_cmd.py (D-05..D-07, D-10, D-12, D-13)"
  - "Clean-room UTF-8 no-BOM LF Windows launchers scripts/local_workshop_sync.{ps1,cmd} and gitignored scripts/local_workshop_sync.local.json rule (D-08)"
affects: [14-04, 14-05]

# Actuals (#2632, #3968)
actuals:
  tokens: 31725
  tasks: 3
  commits: 6
  plan_head_before: 4f292bf05a78821e5e8bd6bb5c4d53fc6ed855c8
  plan_head_after: e5a9915a0acca403afe4c0782847e54cf1846076

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Dual-layout Phase A bundle resolver supporting both Phase 14 dist/ and legacy root artifact layouts with injectable SubprocessRunner for gh, steamcmd, and opt-in git"
    - "Idempotent local state/published.json SHA-256 comparison skipping already-synced editions during repeated Task Scheduler runs unless --force is supplied"
    - "JSON-only ConvertFrom-Json local Windows launcher config with explicit forbidden secret-key rejection and CLI > env > JSON precedence"

key-files:
  created:
    - src/ets2_realism/publish/local_sync.py
    - scripts/local_workshop_sync.ps1
    - scripts/local_workshop_sync.cmd
    - tests/test_publish_local_sync.py
  modified:
    - src/ets2_realism/publish/__init__.py
    - src/ets2_realism/cli/publish_cmd.py
    - .gitignore

key-decisions:
  - "Resolved both nested dist/ and legacy root bundle layouts inside publish/local_sync.py while running fresh in-process validate_workshop_package() + evaluate_publish_anomaly_gate() before any upload"
  - "Kept --git-commit and --git-push strictly opt-in (default False), staging only LOCAL_SYNC_ALLOWLISTED_GIT_FILES and running plain git push (never --force)"
  - "Parsed scripts/local_workshop_sync.local.json strictly via ConvertFrom-Json with explicit rejection of password/TOTP/config_vdf keys and zero dot-sourcing or Invoke-Expression"

patterns-established:
  - "Zero-Cloud-Secret Local Sync: publish/local_sync.py orchestrates gh run download or --bundle-dir, fresh SCS validation, anomaly gate exit 2, idempotent SHA-256 skip, sequential Summer->Winter cached_login uploads with working_dir=steamcmd.parent, selective local ledger promotion, and opt-in allowlisted git commit/push"
  - "Backward-Compatible Phase 14 CLI Wiring: cli/publish_cmd.py exposes local-sync plus --allow-core-anomalies, cached_login + --release-summary, --phase-a-handoff, and --mode alert-issue / Phase B pr-body while keeping Phase 13 single-receipt and 6-key github-output contracts intact"

requirements-completed: [PUB-06, PUB-07]

coverage:
  - id: D1
    description: "src/ets2_realism/publish/local_sync.py orchestrates dual-layout --bundle-dir and gh run list/download acquisition, fresh local Offline SCS Workshop validation + anomaly gate (exit 2), idempotent local SHA-256 skip vs --force, sequential Summer->Winter cached_login uploads with working_dir=steamcmd.parent and independent continuation, selective local ledger/changelog promotion, dry_run safety, and opt-in allowlisted git commit/push (never --force) with zero print()/logging or forbidden DAG imports"
    requirement: PUB-06
    verification:
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_tracer_local_workshop_sync_bundle_dir_partial_failure_and_idempotent_skip"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_local_workshop_sync_gh_download_and_root_layout_and_gh_failures"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_local_workshop_sync_gate_block_and_non_bypassable_validator_and_dry_run"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_local_workshop_sync_opt_in_git_commit_push_allowlist_and_never_force"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_local_sync_domain_ast_purity_and_serialization"
        status: pass
      - kind: integration
        ref: "tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false
  - id: D2
    description: "src/ets2_realism/publish/__init__.py exports all new Phase 14 symbols in strict RUF022 3-group isort order (ALL_CAPS -> CamelCase -> lowercase)"
    requirement: PUB-06
    verification:
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_publish_barrel_exports_phase14_symbols_in_ruf022_order"
        status: pass
      - kind: unit
        ref: "tests/test_workflow_summary.py#test_publish_barrel_exports_workflow_summary_renderers"
        status: pass
    human_judgment: false
  - id: D3
    description: "src/ets2_realism/cli/publish_cmd.py wires publish local-sync, gate --allow-core-anomalies, steamcmd-run --auth-mode cached_login + --release-summary (zero secret CLI flags), finalize-ledger --phase-a-handoff, and format-summary --mode alert-issue / Phase B pr-body while keeping Phase 13 CLI contracts green"
    requirement: PUB-07
    verification:
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_cli_publish_gate_allow_core_anomalies_vs_validator_blocker"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_cli_publish_steamcmd_run_cached_login_and_release_summary_binding"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_cli_publish_finalize_ledger_phase_a_handoff_and_conflict"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_cli_publish_format_summary_alert_issue_pr_body_and_receipt_compat"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_cli_publish_local_sync_wiring_env_fallbacks_and_exit_codes"
        status: pass
      - kind: integration
        ref: "uv run --offline python -u -m pytest -q tests/test_workflow_summary.py tests/test_publish_ledger.py tests/test_publish_gate.py tests/test_publish_steamcmd.py (150 passed)"
        status: pass
    human_judgment: false
  - id: D4
    description: "scripts/local_workshop_sync.ps1 (CLI > env > ConvertFrom-Json on gitignored scripts/local_workshop_sync.local.json, forbidden secret-key rejection, -NoPause, zero dot-sourcing/Invoke-Expression), thin scripts/local_workshop_sync.cmd wrapper, and .gitignore entry pass UTF-8 no-BOM LF, zero-taint, zero-workstation-path, and PowerShell AST syntax checks"
    requirement: PUB-07
    verification:
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_windows_local_sync_launchers_hygiene_zero_taint_security_and_gitignore"
        status: pass
      - kind: integration
        ref: "tests/test_publish_local_sync.py#test_windows_local_sync_ps1_ast_parses_cleanly (PS1_AST_OK)"
        status: pass
    human_judgment: false

# Metrics
duration: 47min
completed: 2026-12-21
status: complete
---

# Phase 14 Plan 03: Local-Sync Orchestrator, CLI Wiring & Windows Launchers Summary

**Built the AST-DAG-clean zero-cloud-secret local SteamCMD Workshop updater (`publish/local_sync.py`), wired RUF022 barrel exports and all Phase 14 CLI subcommands/flags (`publish local-sync`, `gate --allow-core-anomalies`, `steamcmd-run cached_login` + `--release-summary`, `finalize-ledger --phase-a-handoff`, `format-summary --mode alert-issue` / Phase B `pr-body`), and checked in clean-room Windows launchers (`scripts/local_workshop_sync.{ps1,cmd}` + `.gitignore`) under strict RED→GREEN TDD.**

## Performance

- **Duration:** 47 min (includes 25 min Windows `pwsh` background-command exit-wakeup stall cleanly resolved)
- **Started:** 2026-12-21T17:41:28Z
- **Completed:** 2026-12-21T18:28:30Z
- **Tasks:** 3 (1 tracer + 2 auto, all strict TDD)
- **Files modified:** 7 (4 created, 3 modified)

## Accomplishments

- Implemented `src/ets2_realism/publish/local_sync.py` with frozen Pydantic v2 models (`LocalSyncEditionOutcome`, `LocalSyncSummary`), dual-layout `phase-a-release-bundle` resolution (`dist/` and root layouts), injectable `gh run list`/`download` acquisition, fresh local `validate_workshop_package()` + `evaluate_publish_anomaly_gate()` (exit `2` on block), idempotent local `state/published.json` SHA-256 skip (overridden by `force=True`), sequential Summer→Winter `cached_login` uploads with `working_dir=steamcmd.parent` and independent continuation, selective local ledger/changelog promotion, `prices.lock.json` atomic updates, `dry_run` preview, and strictly opt-in allowlisted `git_commit`/`git_push` (never `--force`).
- Exported all new Phase 14 symbols from `src/ets2_realism/publish/__init__.py` in strict RUF022 3-group order (`ALL_CAPS` → `CamelCase` → `lowercase`) and wired every Phase 14 CLI flag and subcommand in `src/ets2_realism/cli/publish_cmd.py` while keeping all 150 existing Phase 13/14 publish tests green.
- Authored clean-room UTF-8 no-BOM LF Windows launchers (`scripts/local_workshop_sync.ps1` using `ConvertFrom-Json` on gitignored `scripts/local_workshop_sync.local.json` with explicit forbidden secret-key rejection and `-NoPause`, plus thin `scripts/local_workshop_sync.cmd` delegating to `pwsh.exe` / `powershell.exe`) and protected the local config in `.gitignore`.
- Verified `15 passed` (`tests/test_publish_local_sync.py` + barrel RUF022 + AST DAG isolation walls), `150 passed` across `test_workflow_summary.py`, `test_publish_ledger.py`, `test_publish_gate.py`, and `test_publish_steamcmd.py`, `PS1_AST_OK` (0 PowerShell parse errors), `ruff check`, `ruff format --check`, `basedpyright` (`0 errors, 0 warnings, 0 notes`), and byte-identical `pyproject.toml` / `uv.lock`.

## TDD RED / GREEN / REFACTOR Evidence

- **Task 1 (Tracer — `publish/local_sync.py`):**
  - **RED (`dd76ec2`):** Added 5 failing tests in `tests/test_publish_local_sync.py` covering the partial-failure/idempotent-skip tracer, `gh` run download + root layout + `gh auth login` errors, gate exit `2` + non-bypassable validator + `dry_run`, opt-in allowlisted `git_commit`/`git_push`, and AST purity/renderers. Executed with `--junitxml=.gsd/tdd-evidence/14-03/task1-red.xml` (`5 failed`, `exitCode=1`). Validated via `gsd-tools.cjs check tdd-red-evidence` -> `RED_EVIDENCE_OK`.
  - **GREEN (`fdf8a69`):** Implemented `src/ets2_realism/publish/local_sync.py`. Verified `23 passed` (`tests/test_publish_local_sync.py` + full `tests/test_cli_scaffold.py`), `ruff check`, `ruff format --check`, and `basedpyright` (`0 errors, 0 warnings, 0 notes`). Tracer gate passed end-to-end (`⚡ Tracer verified end-to-end — expanding`).
  - **REFACTOR:** None required.
- **Task 2 (`publish/__init__.py` & `cli/publish_cmd.py`):**
  - **RED (`024f980`):** Added 6 failing tests in `tests/test_publish_local_sync.py` covering RUF022 barrel exports, `publish gate --allow-core-anomalies`, `publish steamcmd-run --auth-mode cached_login --release-summary`, `publish finalize-ledger --phase-a-handoff`, `publish format-summary --mode alert-issue` / Phase B `pr-body` / `receipt-summary`, and `publish local-sync` CLI wiring. Executed with `--junitxml=.gsd/tdd-evidence/14-03/task2-red.xml` (`6 failed`, `exitCode=1`). Validated via `gsd-tools.cjs check tdd-red-evidence` -> `RED_EVIDENCE_OK`.
  - **GREEN (`cb8aee6`):** Updated `src/ets2_realism/publish/__init__.py` and `src/ets2_realism/cli/publish_cmd.py`. Verified `6 passed` (Task 2 tests) + `150 passed` across `test_workflow_summary.py`, `test_publish_ledger.py`, `test_publish_gate.py`, and `test_publish_steamcmd.py`, plus `ruff` and `basedpyright` (`0 errors`).
  - **REFACTOR:** None required.
- **Task 3 (`scripts/local_workshop_sync.{ps1,cmd}` & `.gitignore`):**
  - **RED (`a052b5c`):** Added 2 failing tests in `tests/test_publish_local_sync.py` covering UTF-8 no-BOM LF hygiene, `check_license_taint_bytes()`, zero workstation paths, `ConvertFrom-Json` secret-key rejection, `.gitignore` entry, and PowerShell AST syntax parsing. Executed with `--junitxml=.gsd/tdd-evidence/14-03/task3-red.xml` (`2 failed`, `exitCode=1`). Validated via `gsd-tools.cjs check tdd-red-evidence` -> `RED_EVIDENCE_OK`.
  - **GREEN (`e5a9915`):** Created `scripts/local_workshop_sync.ps1` and `scripts/local_workshop_sync.cmd` and added `scripts/local_workshop_sync.local.json` to `.gitignore`. Verified `2 passed` + `PS1_AST_OK` + full 15-test local-sync/barrel/AST DAG run.
  - **REFACTOR:** None required.

## Task Commits

Each task was committed atomically in strict TDD order (`test` preceding `feat`):

1. **Task 1 (RED): Wave 0 local_sync orchestrator & AST purity tests** - `dd76ec2` (`test(14-03)`)
2. **Task 1 (GREEN): AST-DAG-clean `publish/local_sync.py` orchestrator** - `fdf8a69` (`feat(14-03)`)
3. **Task 2 (RED): Publish barrel RUF022 & Phase 14 CLI wiring tests** - `024f980` (`test(14-03)`)
4. **Task 2 (GREEN): Wire `publish/__init__.py` barrel & `cli/publish_cmd.py`** - `cb8aee6` (`feat(14-03)`)
5. **Task 3 (RED): Windows launchers hygiene, security & AST syntax tests** - `a052b5c` (`test(14-03)`)
6. **Task 3 (GREEN): Windows launchers `local_workshop_sync.{ps1,cmd}` & `.gitignore`** - `e5a9915` (`feat(14-03)`)

**Plan metadata:** recorded in final `docs(14-03)` commit.

## Files Created/Modified

- `src/ets2_realism/publish/local_sync.py` - AST-DAG-clean local Workshop sync orchestrator, models, dual-layout bundle resolver, `gh` download helper, and text/JSON renderers.
- `src/ets2_realism/publish/__init__.py` - RUF022 3-group barrel exports adding all Phase 14 `local_sync`, `steamcmd`, and `workflow_summary` symbols.
- `src/ets2_realism/cli/publish_cmd.py` - Registered `publish local-sync` and wired Phase 14 flags on `gate`, `steamcmd-run`, `finalize-ledger`, and `format-summary`.
- `scripts/local_workshop_sync.ps1` - Clean-room PowerShell launcher with CLI > env > `ConvertFrom-Json` precedence, forbidden secret-key rejection, `-NoPause`, and exit-code propagation.
- `scripts/local_workshop_sync.cmd` - Thin double-click Windows wrapper preferring `pwsh.exe` with `powershell.exe` 5.1 fallback.
- `.gitignore` - Added `scripts/local_workshop_sync.local.json` ignore entry.
- `tests/test_publish_local_sync.py` - 13 offline unit, CLI, AST purity, hygiene, and PowerShell AST syntax tests.

## Decisions Made

- Kept `publish/local_sync.py` strictly free of `print()`, `logging`, and forbidden DAG imports (`fetch`, `merge`, `audit`, `cli`, `httpx`, `openpyxl`), passing `working_dir=steamcmd_executable.parent` to `run_steamcmd_publish()` so Windows `steamcmd.exe` locates its relative `config/` cache cleanly.
- Made `scripts/local_workshop_sync.ps1` explicitly reject password/TOTP/`config_vdf` JSON keys so maintainers can never accidentally store Steam secrets on disk.
- Added `--baseline-dir` (`add_baseline_dir_arg`) to `publish local-sync` for consistency with other `publish` subcommands and offline testability.

## Deviations from Plan

None - plan executed as written (one test fixture field typo `profile` -> `mode` inside `tests/test_publish_local_sync.py` fixed inline during Task 2 GREEN verification).

## Issues Encountered

- Windows `pwsh` background-command exit-wakeup hang occurred once during Task 1 verification after tests had already passed; resolved by wrapping subsequent test/lint commands with `cmd /c ...` and verifying task logs via `manage_task`.

## User Setup Required

None - no external service configuration required (`scripts/local_workshop_sync.local.json` is optional and gitignored for local maintainer use).

## Next Phase Readiness

- All Phase 14 CLI flags (`publish gate --allow-core-anomalies`, `publish steamcmd-run --auth-mode cached_login --release-summary`, `publish finalize-ledger --phase-a-handoff`, `publish format-summary --mode alert-issue` / Phase B `pr-body`, and `publish local-sync`) are wired, typed, and verified offline — ready for Plan `14-04` (`.github/workflows/phase-a-release.yml` 4-job refactor) and Plan `14-05` (`docs/CLI_REFERENCE.md`, `docs/WORKSHOP_PUBLISHING.md`, `docs/ARCHITECTURE.md` synchronization).

## Self-Check: PASSED

- All 7 created/modified files verified present on disk (`src/ets2_realism/publish/local_sync.py`, `src/ets2_realism/publish/__init__.py`, `src/ets2_realism/cli/publish_cmd.py`, `scripts/local_workshop_sync.ps1`, `scripts/local_workshop_sync.cmd`, `.gitignore`, `tests/test_publish_local_sync.py`).
- All 6 TDD commits verified as ancestors of `HEAD` (`dd76ec2`, `fdf8a69`, `024f980`, `cb8aee6`, `a052b5c`, `e5a9915`) with `test(14-03)` preceding `feat(14-03)` for every task.
- Offline verification passed (`15 passed` in `test_publish_local_sync.py` + barrel + AST DAG walls, `150 passed` across existing publish test suites, `PS1_AST_OK`, `ruff check`, `ruff format --check`, `basedpyright`, and `git diff --exit-code pyproject.toml uv.lock`).

---
*Phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening*
*Completed: 2026-12-21*
