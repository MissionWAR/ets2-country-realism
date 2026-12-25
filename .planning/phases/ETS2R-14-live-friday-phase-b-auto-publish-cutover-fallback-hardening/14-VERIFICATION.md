---
phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
verified: 2026-12-25T01:31:00Z
status: passed
score: 7/7 must-haves verified
covered_files:
  - .github/workflows/phase-a-release.yml
  - .gitignore
  - .planning/phases/ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening/14-01-PLAN.md
  - .planning/phases/ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening/14-01-SUMMARY.md
  - .planning/phases/ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening/14-02-PLAN.md
  - .planning/phases/ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening/14-02-SUMMARY.md
  - .planning/phases/ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening/14-03-PLAN.md
  - .planning/phases/ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening/14-03-SUMMARY.md
  - .planning/phases/ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening/14-04-PLAN.md
  - .planning/phases/ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening/14-04-SUMMARY.md
  - .planning/phases/ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening/14-05-PLAN.md
  - .planning/phases/ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening/14-05-SUMMARY.md
  - docs/ARCHITECTURE.md
  - docs/CLI_REFERENCE.md
  - docs/WORKSHOP_PUBLISHING.md
  - scripts/local_workshop_sync.cmd
  - scripts/local_workshop_sync.ps1
  - src/ets2_realism/cli/publish_cmd.py
  - src/ets2_realism/publish/__init__.py
  - src/ets2_realism/publish/gate.py
  - src/ets2_realism/publish/ledger.py
  - src/ets2_realism/publish/local_sync.py
  - src/ets2_realism/publish/steamcmd.py
  - src/ets2_realism/publish/workflow_summary.py
  - tests/test_publish_gate.py
  - tests/test_publish_ledger.py
  - tests/test_publish_local_sync.py
  - tests/test_publish_steamcmd.py
  - tests/test_publish_workflow.py
  - tests/test_workflow_summary.py
covered_digest: "v4:sha256:25212910e9a102352f80a0ab490fb46ec8b622b5a87fa5658a817a394676bc10"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 14: Live Friday Phase B Auto-Publish Cutover & Fallback Hardening — Verification Report

**Phase Goal:** Live Summer and Winter Steam Workshop editions publish hands-off every Friday `06:00 UTC` via an isolated 4-job Phase A→B workflow with per-edition validation, selective ledger commits, automatic fallback Release PR + alert issue on failure, safe `workflow_dispatch` controls, and job-scoped workflow security contract tests (plus opt-in `vars.ENABLE_CLOUD_PHASE_B` guard and zero-cloud-secret 1-command local SteamCMD updater + Windows Task Scheduler flow per `14-CONTEXT.md` decisions `D-01`–`D-16`).
**Verified:** 2026-12-25T01:31:00Z
**Status:** `passed`
**Re-verification:** Fingerprint refreshed after resolving all 11/11 Critical + Warning code review findings (`14-REVIEW-FIX.md`: `CR-01`..`CR-04`, `WR-01`..`WR-07`; `218 passed`, `ruff`/`basedpyright`/`audit taint`/`PS1_AST_OK` clean)

---

## Goal Achievement

### Observable Truths

All 4 ROADMAP Success Criteria (`PUB-06`, `PUB-07`) and all plan-level must-haves across `14-01-PLAN.md` through `14-05-PLAN.md` (`D-01`–`D-16`) were verified directly against actual source code, workflow YAML, PowerShell/CMD launchers, documentation, `gsd-tools` artifact/key-link/commit checks, and live offline test execution (never relying on `SUMMARY.md` claims):

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | **ROADMAP SC-1 (`PUB-06`, `D-01`–`D-04`, `D-09`, `D-10` — 4-Job Isolated Friday `06:00 UTC` Pipeline & Opt-In Guard):** `.github/workflows/phase-a-release.yml` runs a secret-isolated 4-job Phase A→B Friday `06:00 UTC` pipeline: `build-and-validate` (`contents: read`, `persist-credentials: false`, zero Steam secrets/environments/steamcmd, drops `--write-state`, runs `publish gate`) → `publish-workshop-summer` (`environment: workshop-summer`, opt-in `vars.ENABLE_CLOUD_PHASE_B == 'true'`, `persist-credentials: false`, step-scoped `STEAM_*`, per-edition `validate workshop` + `audit taint`, `vars.WORKSHOP_LAYOUT \|\| 'dir'`) → sequentially chained `publish-workshop-winter` (`needs: [build-and-validate, publish-workshop-summer]`, `!cancelled()`, `environment: workshop-winter`, independent continuation on Summer failure) → `finalize-release` (`contents: write`, `pull-requests: write`, `issues: write`, zero Steam secrets/environments/steamcmd, selective per-edition `state/published.json` commits via persistent `release/phase-a-weekly` PR). | ✓ VERIFIED | Directly inspected `.github/workflows/phase-a-release.yml` (804 lines): verified `cron: "0 6 * * 5"`, top-level `permissions: { contents: read }`, `concurrency: { group: phase-a-release, cancel-in-progress: false }`, exact 4-job ordering, `vars.ENABLE_CLOUD_PHASE_B == 'true'` on both publish jobs, `!cancelled()` chaining on Winter and Finalize, per-edition `validate workshop` + `audit taint`, and `publish finalize-ledger --write-state` (Cloud Phase B `--receipt` vs opt-in-off `--phase-a-handoff`). All job-scoped contract tests in `tests/test_publish_workflow.py` PASSED. |
| 2 | **ROADMAP SC-2 (`PUB-06`, `D-09`–`D-12` — Gate/Auth/Upload Failure Ledger Retention, Fallback PR & Deduplicated Alert Issue):** Any anomaly gate trip, SteamCMD authentication failure, or single-edition upload error leaves failed/blocked edition `state/published.json` and `CHANGELOG_{EDITION}.md` untouched while updating `state/prices.lock.json`, upserting the persistent `release/phase-a-weekly` fallback PR via `gh pr --body-file`, and upserting/auto-closing a single deduplicated `workshop-publish-alert` GitHub issue via native `gh issue` and cycle-free sanitized `publish/workflow_summary.py` (`<= 58,000` chars, zero raw SteamCMD logs or secrets). | ✓ VERIFIED | Directly inspected `src/ets2_realism/publish/ledger.py` (394 lines), `src/ets2_realism/publish/workflow_summary.py` (620 lines), and `.github/workflows/phase-a-release.yml` lines 673–804. Verified `GATE_ALLOWED != 'true'` guard precedes `publish finalize-ledger --write-state`, `finalize_published_ledger()` rejects `promote_candidates_without_receipts=True` with non-empty receipts and selectively advances only `receipt.ok == True` editions, `publish/workflow_summary.py` guards `AnomalyGateReport`/`LedgerFinalizationResult` strictly under `if TYPE_CHECKING:` (`IMPORT_CYCLE_OK_1/2/3`), excludes `receipt.diagnostics`, and neutralizes Markdown/HTML injections. Verified by `tests/test_publish_ledger.py`, `tests/test_workflow_summary.py`, and `tests/test_publish_workflow.py` (all PASSED). |
| 3 | **ROADMAP SC-3 (`PUB-07`, `D-13`–`D-16` — Safe `workflow_dispatch` Controls, Non-Bypassable Validator Gate & Dormant Spike):** `.github/workflows/phase-a-release.yml` exposes `dry_run` (default `true`; normalized to `false` on `schedule`), `target_edition` (`all`\|`summer`\|`winter`, default `all`), and `force_publish_override` (default `false`); `dry_run: true` skips SteamCMD upload and `finalize-release`; `publish/gate.py` (`allow_core_anomalies=True`) overrides Core fetch/price anomalies into `overridden_anomaly_reasons` ONLY while NEVER bypassing Offline SCS Workshop Validator errors/warnings (`00001`–`00010`, `WARN 00001`/`00002`), `ETS2R-INV-LICENSE-TAINT`, missing validation reports, or `validation_ok=False`; and `.github/workflows/workshop-spike.yml` remains intact and dormant (zero active cron). | ✓ VERIFIED | Directly inspected `src/ets2_realism/publish/gate.py` (571 lines) confirming `anomaly_findings` vs unconditionally blocking `validator_findings` partition, `.github/workflows/phase-a-release.yml` lines 10–29, 68–106, 206–224, 304–323, 560–566, and `git diff --exit-code .github/workflows/workshop-spike.yml` (exit `0`). Verified by parametrized tests in `tests/test_publish_gate.py`, `tests/test_publish_local_sync.py`, and `tests/test_publish_workflow.py` (all PASSED). |
| 4 | **ROADMAP SC-4 (`PUB-07` — Job-Scoped Workflow Security Contract Tests):** `tests/test_publish_workflow.py` enforces 40-char immutable SHA Action pins, UTF-8 no-BOM LF with trailing LF, zero inline YAML Python heredocs/`-c`/`-`, zero `${{ }}` shell interpolation in `run:` steps, strict `schedule`/`workflow_dispatch` triggers (zero `pull_request`/`pull_request_target`), `persist-credentials: false` on all 3 read-only jobs (`build-and-validate`, `publish-workshop-summer`, `publish-workshop-winter`) and absent only on `finalize-release`, zero Steam secrets/environments/steamcmd in `build-and-validate` and `finalize-release`, zero third-party SteamCMD/PR/issue Actions or Docker, and clean-room zero taint. | ✓ VERIFIED | Directly inspected `tests/test_publish_workflow.py` (947 lines), verifying `_extract_job_block()` coverage across all 4 jobs plus universal 4-workflow checks and `check_license_taint_bytes()` on `phase-a-release.yml`, `workshop-spike.yml`, and `docs/WORKSHOP_PUBLISHING.md`. All tests in `tests/test_publish_workflow.py` PASSED. |
| 5 | **Plan 14-01 (`D-05` — Passwordless Local `cached_login` Auth Mode):** `publish/steamcmd.py` extends `SteamAuthMode` to `Literal["totp", "config_vdf", "cached_login"]`, renders `login "<username>"` with `@ShutdownOnFailedCommand 1` / `@NoPromptForPassword 1`, strictly rejects `password`/`shared_secret_b64`/`config_vdf_b64` without echoing secrets, preserves native SteamCMD `HOME`/`XDG_DATA_HOME` cache, propagates `cwd=str(working_dir)` strictly when `working_dir is not None` (preserving legacy `SubprocessRunner` fakes), shreds ephemeral `0600` `upload.runscript` in `finally:`, and appends sanitized `steamcmd.exe +login <user>` refresh guidance on expired cache without leaking literal usernames. | ✓ VERIFIED | Directly inspected `src/ets2_realism/publish/steamcmd.py` (914 lines), including `_CACHED_LOGIN_REFRESH_HINT`, `_LOGIN_LINE_RE` `(?!\s+failure\b)` lookahead, `_invoke_runner()` conditional `cwd`, and `finally:` zero-shredding. All unit and CLI tests in `tests/test_publish_steamcmd.py` and `tests/test_publish_local_sync.py` PASSED. |
| 6 | **Plan 14-03 (`D-06`, `D-07`, `D-08` — Local-Sync Orchestrator, RUF022 Barrel, CLI Wiring & Windows Launchers):** AST-DAG-clean `src/ets2_realism/publish/local_sync.py` (zero `print()`/`logging`, zero `fetch`/`merge`/`audit`/`cli`/`httpx`/`openpyxl` imports) orchestrates `gh` bundle download or dual-layout `--bundle-dir`, fresh local Offline SCS validation + anomaly gate (exit `2`), idempotent local `state/published.json` SHA-256 skip vs `--force`, sequential Summer→Winter `cached_login` uploads (`working_dir=steamcmd.parent`) with independent continuation, selective local ledger/changelog promotion, and strictly opt-in allowlisted `--git-commit`/`--git-push` (never `--force`); `publish/__init__.py` exports all Phase 14 symbols in strict RUF022 3-group order; `cli/publish_cmd.py` wires `local-sync` and all Phase 14 flags with zero secret CLI argv flags on `steamcmd-run`; and checked-in UTF-8 no-BOM LF `scripts/local_workshop_sync.{ps1,cmd}` + `.gitignore` (`scripts/local_workshop_sync.local.json`) parse cleanly (`PS1_AST_OK`) with `ConvertFrom-Json` secret-key rejection and zero dot-sourcing/workstation paths. | ✓ VERIFIED | Directly inspected `src/ets2_realism/publish/local_sync.py` (794 lines), `src/ets2_realism/publish/__init__.py` (213 lines), `src/ets2_realism/cli/publish_cmd.py` (1,179 lines), `scripts/local_workshop_sync.ps1` (172 lines), `scripts/local_workshop_sync.cmd` (10 lines), and `.gitignore` (27 lines). Verified live `ets2-realism publish --help` (all 7 subcommands), `PS1_AST_OK`, `tests/test_publish_local_sync.py`, `tests/test_cli_scaffold.py` (AST DAG walls), and `tests/test_publish_gate.py` (all PASSED). |
| 7 | **Plan 14-05 (`D-01`–`D-16` — Docs Parity, Clean-Room Zero Taint & Full Offline Quality Gates):** `docs/CLI_REFERENCE.md` matches live `build_parser()` 100% across all 7 `publish` subcommands and all 19 `publish local-sync` flags; `docs/WORKSHOP_PUBLISHING.md` preserves local-first ordering, primary account `76561198446171414` cloud isolation, and mandatory `mod_items_data.sii` backup warning while documenting 1-command `local-sync`, `scripts/local_workshop_sync.{ps1,cmd}`, same-user Windows Task Scheduler (`Start in`, never `SYSTEM`, `-NoPause`), and opt-in Cloud Phase B (`vars.ENABLE_CLOUD_PHASE_B`); `docs/ARCHITECTURE.md` reflects the 4-job pipeline and `publish/local_sync.py`; and `pyproject.toml`, `uv.lock`, and `.github/workflows/workshop-spike.yml` remain completely untouched. | ✓ VERIFIED | Directly inspected `docs/CLI_REFERENCE.md` (1,159 lines), `docs/WORKSHOP_PUBLISHING.md` (338 lines), and `docs/ARCHITECTURE.md` (249 lines). Verified in this session: `ruff check` (`All checks passed!`), `ruff format --check` (`167 files already formatted`), `basedpyright` (`0 errors, 0 warnings, 0 notes`), `ets2-realism audit taint --json` (`233` files, `0` violations), `PS1_AST_OK`, `209 passed` across all 8 Phase 14 & cross-cutting test suites (including `tests/test_docs_sync.py` and `tests/test_cli_scaffold.py`), and `git diff --exit-code pyproject.toml uv.lock .github/workflows/workshop-spike.yml` (exit `0`). |

**Score:** 7/7 must-haves verified *(0 present, behavior-unverified; 0 overrides; 0 coincidental-reliance items)*

---

### Prohibitions Audit (ADR-550)

All 13 prohibitions declared across `14-01-PLAN.md` through `14-05-PLAN.md` have wired implementation/workflow/doc enforcement AND passing automated verification run in this session (`0` unverified or flagged prohibitions):

| Plan | Prohibition Statement | Wired Enforcement & Verification Evidence | Status |
| --- | --- | --- | --- |
| `14-01` | `force_publish_override` / `allow_core_anomalies` must NOT bypass Offline SCS Workshop Validator errors/warnings (`00001`–`00010`, `WARN 00001`/`00002`) or `ETS2R-INV-LICENSE-TAINT` | `src/ets2_realism/publish/gate.py` (`validator_findings` unconditionally blocking); `tests/test_publish_gate.py::test_gate_allow_core_anomalies_never_bypasses_validator_or_taint_blockers` & `tests/test_publish_local_sync.py::test_cli_publish_gate_allow_core_anomalies_vs_validator_blocker` (PASSED) | ✓ VERIFIED |
| `14-01` | `cached_login` must NOT accept passwords, `STEAM_SHARED_SECRET`, or `STEAM_CONFIG_VDF` blobs, nor echo raw Steam usernames or tokens in error messages | `src/ets2_realism/publish/steamcmd.py` lines 242–245, 650–655, 868–872; `tests/test_publish_steamcmd.py` (`test_steamcmd_cached_login_rejects_secret_fields_without_echoing_secrets`, `test_steamcmd_cached_login_expired_cache_emits_refresh_hint_without_leaking_username`) (PASSED) | ✓ VERIFIED |
| `14-01` / `14-05` | Phase 14 must NOT add new PyPI dependencies or modify `pyproject.toml`, `uv.lock`, or `.github/workflows/workshop-spike.yml` | `git diff --exit-code pyproject.toml uv.lock .github/workflows/workshop-spike.yml` exited `0` (empty diff) | ✓ VERIFIED |
| `14-02` | `publish/workflow_summary.py` must NOT top-level import `publish/gate.py` or embed raw SteamCMD stdout/stderr or secrets in alert issue or PR bodies | `if TYPE_CHECKING:` in `src/ets2_realism/publish/workflow_summary.py` lines 18–20; `_format_receipt_summary_bullet()` excludes `receipt.diagnostics`; `tests/test_workflow_summary.py` + 3-order live import check (`IMPORT_CYCLE_OK_1/2/3`) (PASSED) | ✓ VERIFIED |
| `14-02` | `promote_candidates_without_receipts=True` must NOT silently advance failed editions when Phase B receipts are present | `src/ets2_realism/publish/ledger.py` lines 250–253 raises `ValueError`; `tests/test_publish_ledger.py::test_finalize_ledger_phase_a_handoff_rejects_non_empty_receipts_without_mutating_files` & `tests/test_publish_local_sync.py::test_cli_publish_finalize_ledger_phase_a_handoff_and_conflict` (PASSED) | ✓ VERIFIED |
| `14-03` | Unattended `local-sync` must NOT force-push, mutate arbitrary git files, auto-commit/push without explicit opt-in flags, or invoke slow live `fetch` | `src/ets2_realism/publish/local_sync.py` (`LOCAL_SYNC_ALLOWLISTED_GIT_FILES`, plain `git push`, `git_commit`/`git_push` default `False`, zero `fetch` import); `tests/test_publish_local_sync.py::test_local_workshop_sync_opt_in_git_commit_push_allowlist_and_never_force` & `tests/test_cli_scaffold.py` (PASSED) | ✓ VERIFIED |
| `14-03` | `scripts/local_workshop_sync.ps1` must NOT dot-source user config files, store Steam passwords or TOTP secrets, or contain hardcoded workstation paths | `scripts/local_workshop_sync.ps1` (`ConvertFrom-Json`, `$forbiddenKeys` rejection, zero `Invoke-Expression`/dot-sourcing); `tests/test_publish_local_sync.py::test_windows_local_sync_launchers_hygiene_zero_taint_security_and_gitignore` & `PS1_AST_OK` (PASSED) | ✓ VERIFIED |
| `14-03` | `src/ets2_realism/publish/local_sync.py` must NOT import `fetch`, `merge`, `audit`, `cli`, `httpx`, `openpyxl`, or `logging`, and must NOT call `print()` | Verified via AST scan in `tests/test_publish_local_sync.py::test_local_sync_domain_ast_purity_and_serialization`, `tests/test_publish_gate.py`, and `tests/test_cli_scaffold.py::test_phase5_ast_dag_isolation_walls` (PASSED) | ✓ VERIFIED |
| `14-04` | Phase 14 must NOT populate or require primary Steam account `76561198446171414` cloud credentials or activate cloud publishing without explicit `vars.ENABLE_CLOUD_PHASE_B == 'true'` | `.github/workflows/phase-a-release.yml` lines 253, 412; `tests/test_publish_workflow.py::test_phase_a_workflow_jobs2_and_3_workshop_publish_isolation_and_chaining` (PASSED) | ✓ VERIFIED |
| `14-04` | Phase 14 must NOT add third-party SteamCMD/PR/issue Actions (`peter-evans/create-pull-request`, `actions/github-script`, `buildalon/setup-steamcmd`, `m00nl1ght-dev/steam-workshop-deploy`), Dockerized SteamCMD, or inline YAML Python heredocs | `tests/test_publish_workflow.py` (`test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene`, `test_phase_a_workflow_jobs2_and_3_workshop_publish_isolation_and_chaining`) (PASSED) | ✓ VERIFIED |
| `14-04` | `build-and-validate` and `finalize-release` must NOT reference any `STEAM_*` secrets, `workshop-summer`/`workshop-winter` environments, or `steamcmd` binaries | `tests/test_publish_workflow.py` (`test_phase_a_workflow_job1_build_and_validate_isolation_inputs_and_gate`, `test_phase_a_workflow_job4_finalize_release_reconciliation_pr_and_alert_issue`) (PASSED) | ✓ VERIFIED |
| `14-05` | `docs/WORKSHOP_PUBLISHING.md` must NOT recommend storing primary account `76561198446171414` credentials in GitHub secrets, running Windows Task Scheduler as `NT AUTHORITY\SYSTEM`, or clearing `mod_items_data.sii` without backing it up first | Directly inspected `docs/WORKSHOP_PUBLISHING.md` lines 13, 102–104, 118–122, 314–322 (explicit prohibitions and backup warning); `tests/test_publish_workflow.py::test_workshop_publishing_runbook_exists_hygiene_sections_and_zero_taint` (PASSED) | ✓ VERIFIED |
| `14-05` | Phase 14 must NOT introduce `CC BY-SA` license taint or workstation-specific paths into docs or scripts | `ets2-realism audit taint --json` (`233` files, `0` violations); `tests/test_docs_sync.py`, `tests/test_publish_workflow.py`, `tests/test_publish_local_sync.py` (PASSED) | ✓ VERIFIED |

---

### Required Artifacts

All 5 plans (`14-01-PLAN.md`..`14-05-PLAN.md`) passed `gsd-tools query verify.artifacts` (`all_passed: true`, exit `0`, 23/23 artifact entries verified) and direct code inspection:

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `src/ets2_realism/publish/gate.py` | `allow_core_anomalies` override separation & `overridden_anomaly_reasons` on `AnomalyGateReport` | ✓ VERIFIED | 571 lines; strict bool check, `anomaly_findings` vs `validator_findings` partition, `[OVERRIDDEN]` text rendering; wired into `publish/local_sync.py` & `cli/publish_cmd.py`. |
| `src/ets2_realism/publish/steamcmd.py` | `cached_login` `SteamAuthMode`, `SubprocessRunnerWithCwd`, conditional `working_dir` `cwd`, expired-cache refresh hints | ✓ VERIFIED | 914 lines; native `HOME`/`XDG_DATA_HOME` preserved in `cached_login`, `0600` shredded runscripts, `_LOGIN_LINE_RE` lookahead fix, generic refresh hint; wired into `publish/local_sync.py` & `cli/publish_cmd.py`. |
| `src/ets2_realism/publish/ledger.py` | `promote_candidates_without_receipts` Phase A handoff mode alongside selective Phase B receipt finalization | ✓ VERIFIED | 394 lines; raises `ValueError` if combined with receipts, reuses symlink/junction/escape-checked atomic changelog promotion, keeps `schema_version: 1`; wired into `publish/local_sync.py` & `cli/publish_cmd.py`. |
| `src/ets2_realism/publish/workflow_summary.py` | `DEFAULT_ALERT_ISSUE_MAX_CHARS`, cycle-free `render_publish_alert_issue_markdown()`, optional Phase B kwargs on `render_release_pr_body_markdown()` | ✓ VERIFIED | 620 lines; `TYPE_CHECKING`-only imports of `publish/gate.py` & `publish/ledger.py`, allowlisted receipt bullets excluding `diagnostics`, `<= 58,000` char line-boundary truncation, backward-compatible 1-arg PR body & 6-key `GITHUB_OUTPUT`; wired into `publish/__init__.py` & `cli/publish_cmd.py`. |
| `src/ets2_realism/publish/local_sync.py` | AST-DAG-clean zero-cloud-secret local Workshop sync orchestrator with injectable `SubprocessRunner` | ✓ VERIFIED | 794 lines; dual-layout (`dist/` & root) bundle resolver, `gh` run list/download, fresh `validate_workshop_package()` + `evaluate_publish_anomaly_gate()`, idempotent SHA-256 skip, sequential Summer→Winter `cached_login` with `working_dir=steamcmd.parent`, selective local ledger/changelog promotion, opt-in allowlisted git commit/push; wired into `publish/__init__.py` & `cli/publish_cmd.py`. |
| `src/ets2_realism/publish/__init__.py` | RUF022 3-group sorted barrel re-exporting all Phase 14 symbols | ✓ VERIFIED | 213 lines; exact RUF022 sort verified by `ruff check`, `tests/test_publish_local_sync.py`, and `tests/test_workflow_summary.py`. |
| `src/ets2_realism/cli/publish_cmd.py` | `publish local-sync` subcommand + Phase 14 flags on `gate`, `steamcmd-run`, `finalize-ledger`, `format-summary` | ✓ VERIFIED | 1,179 lines; all 7 subcommands registered in `build_parser()`; zero secret CLI argv flags on `steamcmd-run`; env fallbacks (`STEAM_USERNAME`, `STEAM_SUMMER_ITEM_ID`, `STEAM_WINTER_ITEM_ID`). |
| `scripts/local_workshop_sync.ps1` | Clean-room UTF-8 no-BOM LF Windows PowerShell launcher (`ConvertFrom-Json`, `-NoPause`, zero secrets) | ✓ VERIFIED | 172 lines; CLI > env > JSON precedence, explicit forbidden secret-key rejection, zero `Invoke-Expression`/dot-sourcing, `PS1_AST_OK`. |
| `scripts/local_workshop_sync.cmd` | Thin double-click Windows wrapper delegating to `local_workshop_sync.ps1` | ✓ VERIFIED | 10 lines; UTF-8 no-BOM LF, prefers `pwsh.exe` with `powershell.exe` 5.1 fallback, propagates `%ERRORLEVEL%`. |
| `.gitignore` | Ignore rule for local maintainer Workshop sync JSON config | ✓ VERIFIED | 27 lines; includes `scripts/local_workshop_sync.local.json`. |
| `.github/workflows/phase-a-release.yml` | Hardened 4-job opt-in Friday `06:00 UTC` Phase A→B workflow with fallback PR & deduplicated alert issue | ✓ VERIFIED | 804 lines; UTF-8 no-BOM LF, 40-char SHA Action pins, zero `${{ }}` in `run:`, zero inline Python, zero taint. |
| `docs/CLI_REFERENCE.md` | 100% live-parser-synchronized CLI reference covering all 7 `publish` subcommands & Phase 14 flags/env vars | ✓ VERIFIED | 1,159 lines; verified by `tests/test_docs_sync.py`. |
| `docs/WORKSHOP_PUBLISHING.md` | Local-first + Windows Task Scheduler + opt-in Cloud Phase B operator runbook | ✓ VERIFIED | 338 lines; preserves local-first ordering, `76561198446171414` isolation, and `mod_items_data.sii` backup warning; verified by `tests/test_publish_workflow.py`. |
| `docs/ARCHITECTURE.md` | Synchronized architecture guide documenting 4-job opt-in Phase A→B, `publish/local_sync.py`, & `workshop-publish-alert` | ✓ VERIFIED | 249 lines; zero stale tokens or license taint; verified by `tests/test_docs_sync.py`. |
| `tests/test_publish_{gate,steamcmd,ledger,local_sync,workflow}.py` & `tests/test_workflow_summary.py` | Comprehensive TDD unit, CLI, AST purity, PowerShell AST, & job-scoped workflow contract suites | ✓ VERIFIED | All 209 tests across the 8 targeted Phase 14 & cross-cutting suites PASSED in this session (`0` failures). |

---

### Key Link Verification

All 12 declared key links across `14-01-PLAN.md`..`14-05-PLAN.md` passed `gsd-tools query verify.key-links` (`all_verified: true`, exit `0`):

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `src/ets2_realism/publish/gate.py` | `src/ets2_realism/validate/models.py` | `ValidationReport` issue inspection routed strictly to non-overridable `validator_findings` | ✓ WIRED | Verified lines 22, 209, 391–442, 463–469. |
| `src/ets2_realism/publish/steamcmd.py` | `src/ets2_realism/publish/vdf.py` | `parse_vdf_publishedfileid` parity check before and after `cached_login` execution | ✓ WIRED | Verified lines 27, 667, 859. |
| `src/ets2_realism/publish/ledger.py` | `src/ets2_realism/publish/steamcmd.py` | `SteamCmdPublishReceipt` `ok`/`payload_sha256`/`package_version` verification | ✓ WIRED | Verified lines 17, 251–328. |
| `src/ets2_realism/publish/workflow_summary.py` | `src/ets2_realism/publish/changelog.py` | `_sanitize_markdown_inline` neutralization across all dynamic PR and alert-issue fields | ✓ WIRED | Verified lines 12–14, 117–238, 355–484. |
| `src/ets2_realism/publish/local_sync.py` | `src/ets2_realism/publish/steamcmd.py` | `run_steamcmd_publish(..., auth_mode="cached_login", working_dir=steamcmd_executable.parent)` | ✓ WIRED | Verified lines 31–38, 636–649. |
| `src/ets2_realism/publish/local_sync.py` | `src/ets2_realism/publish/gate.py` | `evaluate_publish_anomaly_gate()` after fresh `validate_workshop_package()` | ✓ WIRED | Verified lines 19–24, 513–536. |
| `src/ets2_realism/cli/publish_cmd.py` | `src/ets2_realism/publish/__init__.py` | Barrel imports for `run_local_workshop_sync` and `render_publish_alert_issue_markdown` | ✓ WIRED | Verified lines 29–64, 240–248, 495–514. |
| `scripts/local_workshop_sync.cmd` | `scripts/local_workshop_sync.ps1` | `pwsh.exe` / `powershell.exe -NoProfile -ExecutionPolicy Bypass -File` invocation | ✓ WIRED | Verified lines 3–8 of `scripts/local_workshop_sync.cmd`. |
| `.github/workflows/phase-a-release.yml` | `src/ets2_realism/cli/publish_cmd.py` | CLI invocations for `publish release`, `gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`, and `format-summary` | ✓ WIRED | Verified across all 4 job blocks; zero inline Python. |
| `tests/test_publish_workflow.py` | `.github/workflows/phase-a-release.yml` | `_extract_job_block()` job-scoped security and secret-isolation assertions | ✓ WIRED | Verified lines 198–579; all tests PASSED. |
| `tests/test_docs_sync.py` | `docs/CLI_REFERENCE.md` | Live `build_parser()` subcommand, option flag, TOC, and relative link parity verification | ✓ WIRED | Verified via `pytest tests/test_docs_sync.py` (PASSED). |
| `tests/test_publish_workflow.py` | `docs/WORKSHOP_PUBLISHING.md` | Runbook hygiene, local-first ordering, backup warning, Task Scheduler, and zero-taint contract | ✓ WIRED | Verified lines 861–947; PASSED. |

---

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| `src/ets2_realism/publish/gate.py` | `blocking_reasons` / `overridden_anomaly_reasons` | Real `fetch_summary.json`, `ValidationReport` issues, `PricesLockfile`, and `PhaseAReleaseSummary` partitioned into `anomaly_findings` vs `validator_findings` | Yes — real gate verdict driving exit `0`/`2` | ✓ FLOWING |
| `src/ets2_realism/publish/steamcmd.py` | `SteamCmdPublishReceipt` (`auth_mode="cached_login"`) | Real `upload.runscript` executed via `_invoke_runner(..., working_dir=...)`, scrubbed stdout/stderr, and pre/post-run VDF `publishedfileid` parity | Yes — real sanitized receipt & expired-cache hint | ✓ FLOWING |
| `src/ets2_realism/publish/ledger.py` | `PublishedLedger` & `promoted_changelogs` | Real `candidate_states`, `SteamCmdPublishReceipt`s or `promote_candidates_without_receipts=True`, and symlink-verified `CHANGELOG_{EDITION}.md` bytes written atomically via `os.replace()` | Yes — real selective `state/published.json` advancement | ✓ FLOWING |
| `src/ets2_realism/publish/workflow_summary.py` | Alert issue & Phase B PR Markdown | Real `AnomalyGateReport`, `LedgerFinalizationResult`, `SteamCmdPublishReceipt` allowlisted fields, and `fetch_summary.json` alerts sanitized via `_sanitize_markdown_inline()` | Yes — real bounded (`<= 58,000` chars) Markdown written via `--body-file` | ✓ FLOWING |
| `src/ets2_realism/publish/local_sync.py` | `LocalSyncSummary` & local ledger/git mutations | Real `phase-a-release-bundle` (`dist/` or root layout via `--bundle-dir` or `gh run download`), fresh `validate_workshop_package()`, `evaluate_publish_anomaly_gate()`, `prepare_steamcmd_upload()`, `run_steamcmd_publish(auth_mode="cached_login")`, and `finalize_published_ledger()` | Yes — real validated staging, upload receipts, and selective local state promotion | ✓ FLOWING |

---

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Lint, format, strict type-check & license taint | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism audit taint --json` | `All checks passed!`, `167 files already formatted`, `0 errors, 0 warnings, 0 notes`, `files_scanned: 233, ok: true, violation_count: 0` | ✓ PASS |
| Protected files immutability (`pyproject.toml`, `uv.lock`, `workshop-spike.yml`) | `git diff --exit-code pyproject.toml uv.lock .github/workflows/workshop-spike.yml` | Exit `0` (zero diff across all 3 protected files) | ✓ PASS |
| Commit ancestry verification across all 18 Phase 14 task commits | `gsd-tools query verify.commits 79152c9 ... a3588b0` | `all_valid: true` (`18/18` valid, `0` invalid; `HEAD` is `343157d`) | ✓ PASS |
| PowerShell AST syntax parse of `scripts/local_workshop_sync.ps1` | `[System.Management.Automation.Language.Parser]::ParseFile(...)` | `PS1_AST_OK` (`0` syntax errors) | ✓ PASS |
| Zero circular imports across all 3 import orderings | `uv run --offline python -u -c 'import ets2_realism.publish.workflow_summary, ...'` (3 orders) | `IMPORT_CYCLE_OK_1`, `IMPORT_CYCLE_OK_2`, `IMPORT_CYCLE_OK_3` | ✓ PASS |
| Live CLI `publish --help` inventory | `uv run --offline ets2-realism publish --help` | Exit `0`; lists all 7 subcommands (`release`, `format-summary`, `gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`, `local-sync`) | ✓ PASS |
| All 8 Phase 14 & cross-cutting offline pytest suites | `uv run --offline python -u -m pytest -q tests/test_publish_gate.py tests/test_publish_steamcmd.py tests/test_publish_ledger.py tests/test_workflow_summary.py tests/test_publish_local_sync.py tests/test_publish_workflow.py tests/test_docs_sync.py tests/test_cli_scaffold.py -m "not live_network and not local_ets2 and not local_promods"` | **209 passed in 261.42s (0:04:21)** (`0` failures) | ✓ PASS |

---

### Probe Execution

No `scripts/*/tests/probe-*.sh` probes exist or are declared for Phase 14 (`N/A`).

---

### Requirements Coverage

Every Phase 14 requirement ID in `.planning/REQUIREMENTS.md` (`PUB-06`, `PUB-07`) is declared across PLAN frontmatter and satisfied by verified codebase evidence (`0` orphaned requirements):

| Requirement | Source Plan(s) | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `PUB-06` | `14-01-PLAN.md`, `14-02-PLAN.md`, `14-03-PLAN.md`, `14-04-PLAN.md`, `14-05-PLAN.md` | Production Friday `06:00 UTC` workflow (`.github/workflows/phase-a-release.yml`) runs a 4-job Phase A→B pipeline (`build-and-validate` [zero Steam secrets] → sequentially chained isolated `publish-workshop-summer` [`environment: workshop-summer`] → `publish-workshop-winter` [`environment: workshop-winter`] → `finalize-release` [zero Steam secrets]) with per-edition Offline SCS Validator re-verification, selective ledger commits, and automatic fallback to persistent Release PR + deduplicated `workshop-publish-alert` issue on any gate, auth, or upload failure (plus opt-in `vars.ENABLE_CLOUD_PHASE_B` guard and zero-cloud-secret local SteamCMD sync + Windows Task Scheduler workflow per `D-01`–`D-12`) | ✓ SATISFIED | `.github/workflows/phase-a-release.yml`, `src/ets2_realism/publish/{steamcmd,ledger,workflow_summary,local_sync,__init__}.py`, `src/ets2_realism/cli/publish_cmd.py`, `scripts/local_workshop_sync.{ps1,cmd}`, `.gitignore`, `docs/WORKSHOP_PUBLISHING.md`; verified by `tests/test_publish_workflow.py`, `tests/test_publish_ledger.py`, `tests/test_workflow_summary.py`, `tests/test_publish_steamcmd.py`, and `tests/test_publish_local_sync.py` (all PASSED). |
| `PUB-07` | `14-01-PLAN.md`, `14-02-PLAN.md`, `14-03-PLAN.md`, `14-04-PLAN.md`, `14-05-PLAN.md` | Production workflow supports safe `workflow_dispatch` controls (`dry_run`, `target_edition`, `force_publish_override`) and passes job-scoped contract tests in `tests/test_publish_workflow.py` enforcing 40-char SHA Action pins, zero inline YAML Python heredocs, zero `${{ }}` shell interpolation, strict `schedule`/`workflow_dispatch` triggers, and zero Steam secrets in build/finalize jobs (plus non-bypassable Validator/taint gate per `D-13`, dormant `workshop-spike.yml` per `D-16`, and synced docs) | ✓ SATISFIED | `src/ets2_realism/publish/gate.py`, `.github/workflows/phase-a-release.yml`, `tests/test_publish_workflow.py`, `tests/test_publish_gate.py`, `docs/{CLI_REFERENCE,WORKSHOP_PUBLISHING,ARCHITECTURE}.md`, `tests/test_docs_sync.py`, and `git diff --exit-code .github/workflows/workshop-spike.yml` (all PASSED). |

---

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| *(None found)* | — | Scanned all 13 modified/created Phase 14 source, script, workflow, and doc files for debt markers (`TBD`, `FIXME`, `XXX`), cleanup markers (`TODO`, `HACK`, `PLACEHOLDER`), stub phrases, `print()`/`logging` in `publish/`, and license taint | — | Zero blockers, warnings, or debt markers found. |

---

### Human Verification Required

None required — all 7 Phase 14 must-haves, both requirements (`PUB-06`, `PUB-07`), and all 13 prohibitions are verified by automated offline tests, static AST/security contracts, PowerShell AST parsing, and documentation parity gates. Per `14-CONTEXT.md` `D-01`, Cloud Phase B remains strictly opt-in behind repository variable `vars.ENABLE_CLOUD_PHASE_B == 'true'` so primary Steam account `76561198446171414` stays untouched in the cloud.

---

### Gaps Summary

**Zero gaps found.** All 4 ROADMAP Success Criteria, all `14-CONTEXT.md` decisions (`D-01`–`D-16`, including the folded zero-cloud-secret local SteamCMD updater and Windows Task Scheduler documentation), all 23 declared plan artifacts, all 12 declared key links, all 13 prohibitions, and both Phase 14 requirements (`PUB-06`, `PUB-07`) are verified in the actual codebase with zero regressions (`209 passed`, `ruff check`, `ruff format --check`, `basedpyright`, `0` taint violations across `233` files, `PS1_AST_OK`, and untouched `pyproject.toml`/`uv.lock`/`.github/workflows/workshop-spike.yml`).

---

_Verified: 2026-12-22T12:51:00Z_
_Verifier: the agent (gsd-verifier)_
