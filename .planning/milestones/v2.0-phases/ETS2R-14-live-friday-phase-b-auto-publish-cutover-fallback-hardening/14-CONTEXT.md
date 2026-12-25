# Phase 14: Live Friday Phase B Auto-Publish Cutover & Fallback Hardening - Context

**Gathered:** 2026-12-21
**Status:** Ready for planning
**Scope:** Requirements `PUB-06`, `PUB-07` + folded 1-command local SteamCMD updater todo

<domain>
## Phase Boundary

Phase 14 upgrades `.github/workflows/phase-a-release.yml` into a hardened, secret-isolated 4-job Phase A→B Friday `06:00 UTC` release pipeline (`build-and-validate` → `publish-workshop-summer` → `publish-workshop-winter` → `finalize-release`) with automatic fallback Release PR + deduplicated `workshop-publish-alert` issue, safe `workflow_dispatch` controls, and job-scoped workflow security contract tests — **defaulting to opt-in** so the maintainer's primary Steam account (`76561198446171414`) remains completely untouched in the cloud — **and** delivers a zero-cloud-secret 1-command local SteamCMD updater (`ets2-realism publish local-sync`), Windows double-click wrapper (`scripts/local_workshop_sync.{ps1,cmd}`), and optional Windows Task Scheduler automation guide.

Out of scope for Phase 14:
- Populating live Steam credentials, `STEAM_SHARED_SECRET`, or `config.vdf` tokens for the maintainer's main Steam account (`76561198446171414`) in GitHub Actions secrets.
- Third-party SteamCMD GitHub Actions (`buildalon/setup-steamcmd`, `m00nl1ght-dev/steam-workshop-deploy`, etc.), Dockerized SteamCMD images, or third-party PR/issue actions (`peter-evans/create-pull-request`, `actions/github-script`).
- Elevated user PATs or custom GitHub Apps to bypass `master` branch protection rules.
- Adding any new PyPI runtime or dev dependencies (`uv.lock` stays untouched), relaxing AST DAG isolation walls (`publish/` cannot import `fetch/`, `merge/`, `audit/`, `httpx`, or `openpyxl`), or bumping `RealismSnapshot` past `schema_version: 1`.
- Auto-running slow live `fetch` on the maintainer's PC inside `local-sync` when a verified `phase-a-release-bundle` artifact is available.

</domain>

<decisions>
## Implementation Decisions

### 1. Cloud Cutover Mode & Job Topology (`PUB-06`)
- **D-01 — Opt-In Cloud Phase B Gate (`vars.ENABLE_CLOUD_PHASE_B`):** On scheduled Friday `06:00 UTC` runs, `publish-workshop-summer` and `publish-workshop-winter` execute only when repository variable `vars.ENABLE_CLOUD_PHASE_B == 'true'` (and `dry_run != 'true'` for live uploads). When unset or not `'true'`, Phase A continues running weekly builds, validation, `snapshots-latest`, and the persistent `release/phase-a-weekly` PR cleanly with zero Steam secrets required and zero failed cloud-auth runs. — **Reversibility:** reversible — flip the repository variable to enable or disable live cloud publishing without editing YAML.
- **D-02 — Per-Environment Item IDs & Repo-Level Auth/Layout Vars:** Store target live Workshop `PublishedFileID`s as per-environment secrets `STEAM_ITEM_ID` inside GitHub Environments `workshop-summer` and `workshop-winter` respectively, with non-sensitive defaults controlled by repository variables `vars.STEAM_AUTH_MODE` (`totp` default | `config_vdf`) and `vars.WORKSHOP_LAYOUT` (`dir` default | `zip`). Map every secret strictly at the step level that consumes it.
- **D-03 — Sequential Chaining with Independent Edition Continuation:** Chain `publish-workshop-summer` (`needs: [build-and-validate]`) → `publish-workshop-winter` (`needs: [build-and-validate, publish-workshop-summer]`, `if: !cancelled()` plus target/gate/opt-in guards) so the two editions never run concurrent Steam sessions while a Summer upload or auth failure does **not** skip Winter. `finalize-release` reconciles partial success cleanly.
- **D-04 — Default `dir` Layout with Optional `vars.WORKSHOP_LAYOUT` Override:** Keep `dir` (`versions.sii` + `universal/`, matching `SCS Workshop Uploader` `421800`) as the default Workshop payload layout for cloud Phase B and local uploads, allowing `vars.WORKSHOP_LAYOUT` (`'dir'` | `'zip'`) to opt into `versions.sii` + `universal.zip` without modifying workflow YAML.

### 2. Local 1-Command SteamCMD Updater & Windows Wrapper (Folded Todo)
- **D-05 — New `cached_login` Auth Mode in `publish/steamcmd.py`:** Add `cached_login` to `SteamAuthMode` (`Literal["totp", "config_vdf", "cached_login"]`) for password-free local automation against the PC's native `steamcmd.exe` cached session (`@ShutdownOnFailedCommand 1`, `@NoPromptForPassword 1`, `login "<username>"`, zero passwords, zero TOTP secrets, and zero `STEAM_CONFIG_VDF` blobs on disk or in env). Keep SteamCMD's native `config/` cache untouched (do **not** isolate into an empty temp `HOME` in `cached_login` mode) and fail fast with a clear diagnostic instructing one interactive `steamcmd.exe +login <user>` refresh if cached credentials expire.
- **D-06 — `ets2-realism publish local-sync` Bundle Source:** Add a `local-sync` subcommand under `src/ets2_realism/cli/publish_cmd.py` that defaults to downloading the latest green `phase-a-release-bundle` artifact via `gh` CLI (with an explicit `--bundle-dir` flag for already-downloaded directories), runs `publish gate`, stages and validates via `steamcmd-prep`, uploads via `steamcmd-run --auth-mode cached_login`, and runs selective `finalize-ledger`. Never invoke slow live `fetch` locally during `local-sync`.
- **D-07 — Local Ledger Update Default with Opt-In Git Commit/Push:** `local-sync` updates `state/published.json` and promoted `CHANGELOG_{EDITION}.md` locally by default for succeeded (`ok == True`) editions only, keeping `--git-commit` and `--git-push` strictly opt-in (never force-pushing or mutating git history unexpectedly during unattended Windows Task Scheduler runs).
- **D-08 — Checked-In Windows Launchers & Task Scheduler Snippet:** Add `scripts/local_workshop_sync.ps1` (reading local-only config file / env / CLI flags; keeping any maintainer-specific local config gitignored) plus thin double-click wrapper `scripts/local_workshop_sync.cmd`, both UTF-8 no-BOM clean-room checked-in scripts, and document a copy-paste **Windows Task Scheduler** registration snippet (same user profile, `Start in` set to SteamCMD directory, never `SYSTEM`) in `docs/WORKSHOP_PUBLISHING.md`.

### 3. Ledger Finalization, Fallback PR & Alert Issue (`PUB-06`)
- **D-09 — Persistent `release/phase-a-weekly` Bot PR Only (No Direct `master` Push):** `finalize-release` always records `state/published.json`, `state/prices.lock.json`, and promoted `CHANGELOG_{EDITION}.md` through the existing persistent `release/phase-a-weekly` branch and PR using native `gh pr list`/`edit`/`create` and default `GITHUB_TOKEN`. Works identically whether `master` branch protection is enabled or not, with zero user PATs, zero GitHub Apps, and zero third-party PR actions.
- **D-10 — Read-Only `build-and-validate` + Centralized `finalize-release`:** Switch `build-and-validate` to read-only compilation by dropping `--write-state` from `publish release` (emitting candidate `release_summary.json`, `fetch_summary.json`, validation JSON reports, and candidate changelogs as artifact), evaluate `publish gate`, and keep `build-and-validate` completely free of Steam secrets, SteamCMD, and Git writes (`contents: read` at job level). Move `snapshots-latest` rolling GitHub Release publishing and `finalize-ledger` ledger/changelog updates into `finalize-release` (also strictly zero Steam secrets).
- **D-11 — Partial-Failure Fallback PR Contents:** When the anomaly gate blocks or only one edition succeeds in cloud Phase B, `finalize-release` commits updated `state/prices.lock.json` plus **only** finalized `state/published.json` entries and `CHANGELOG_{EDITION}.md` for editions whose `SteamCmdPublishReceipt` has `ok == True`, leaving failed or blocked editions at their prior ledger state for idempotent retry on the next run.
- **D-12 — Deduplicated `workshop-publish-alert` Issue with Auto-Close:** Mirror `.github/workflows/osm-speed-audit.yml`: add `issues: write` permission strictly to `finalize-release` (or workflow top-level scoped per job), create or edit a single open issue labeled `workshop-publish-alert` whenever a gate block, auth failure, or upload error occurs (containing only sanitized summary bullets, receipt statuses, and the workflow run URL — zero raw logs or secrets), and auto-close it on the next fully clean run.

### 4. `workflow_dispatch` Controls, Dry-Run & Spike Lifecycle (`PUB-07`)
- **D-13 — `force_publish_override` Scope:** Allow `force_publish_override` to bypass hash no-op skipping and Core fetch/price anomaly gate blocks **only** — it MUST **never** bypass Offline SCS Workshop Validator errors or warnings (`00001`–`00010`, `WARN 00001`/`00002`) or `ETS2R-INV-LICENSE-TAINT`. Ensure `publish gate` (or CLI flag) cleanly separates Core fetch/price anomalies from hard validator/taint blockers.
- **D-14 — `workflow_dispatch` Inputs & Safe Defaults:** Expose `dry_run` (boolean, default `true` on manual dispatch; scheduled Friday runs treat `dry_run` as `false`), `target_edition` (choice: `all` | `summer` | `winter`, default `all`), and `force_publish_override` (boolean, default `false`, replacing/mapping legacy `force_run`). Pass all inputs strictly via `env:` and validate choice values in `bash` with zero `${{ }}` inside `run:` blocks.
- **D-15 — `dry_run: true` Execution Semantics:** When `dry_run` is `true` on a manual dispatch, run `build-and-validate`, `publish gate`, and `steamcmd-prep` preview (VDF + changenote generation only when `STEAM_ITEM_ID` is available, skipping cleanly otherwise), **never** invoke SteamCMD login/upload, and **never** mutate live Workshop items, `snapshots-latest`, the persistent Release PR, or the `workshop-publish-alert` issue.
- **D-16 — Retain Dormant `workshop-spike.yml`:** Keep `.github/workflows/workshop-spike.yml` intact and dormant (daily cron remains commented out, `workflow_dispatch` only, read-only permissions) as a safe opt-in sandbox for contributors or future dedicated bot-account verification.

### the agent's Discretion
- Exact CLI flags and helper module layout for `ets2-realism publish local-sync` (e.g., whether orchestration helpers live in `src/ets2_realism/publish/local_sync.py` or inside `cli/publish_cmd.py`), preserving AST DAG isolation walls (`publish/` must not import `fetch/`, `merge/`, `audit/`, `httpx`, or `openpyxl`) and zero `print()`/`logging` in domain modules.
- Exact `publish/gate.py` override flag/model field (e.g., `--allow-core-anomalies` or separating `validator_blocking_reasons` vs `anomaly_blocking_reasons`) so `D-13` is enforced in code and covered by unit tests rather than YAML shell heuristics.
- Exact `publish format-summary` mode extension(s) for rendering sanitized `workshop-publish-alert` issue bodies and fallback Release PR bodies (zero inline Python heredocs in YAML).
- Exact local config file format/location for `scripts/local_workshop_sync.ps1` (e.g., `.env` or JSON/PSD1 gitignored local config alongside CLI/env precedence) and exact Windows Task Scheduler snippet wording in `docs/WORKSHOP_PUBLISHING.md`.
- Exact job-level `permissions:` split in `.github/workflows/phase-a-release.yml` so `build-and-validate`, `publish-workshop-summer`, and `publish-workshop-winter` stay strictly least-privilege (`contents: read`) while `finalize-release` holds `contents: write`, `pull-requests: write`, and `issues: write`.

### Folded Todos
- **[folded] `Add 1-command local SteamCMD updater and optional Windows Task Scheduler automation in Phase 14`** (`.planning/todos/pending/2026-12-20-phase-14-one-click-local-steamcmd-updater-and-task-scheduler.md`): Folded into Phase 14 via **D-05**–**D-08** so the maintainer has an effortless, zero-cloud-secret Friday publishing path on Windows alongside the opt-in cloud Phase B workflow.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing Phase 14:**

### Project & Milestone Specs
- `.planning/PROJECT.md` — Core value, v2.0 goals (`PUB-V2-01`, `PUB-V2-02`), zero-GPL and clean-room boundaries, out-of-scope rules.
- `.planning/REQUIREMENTS.md` — Requirements `PUB-06` and `PUB-07` and Out-of-Scope security rules.
- `.planning/ROADMAP.md` — Phase 14 goal, 4 success criteria, and Phase 13 dependency notes.
- `.planning/STATE.md` — Phase 13 completion state, `D-12` local-only maintainer preference, and accumulated decisions.
- `.planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-CONTEXT.md` — Locked Phase 13 publishing contracts (`D-01`–`D-12`).
- `.planning/todos/pending/2026-12-20-phase-14-one-click-local-steamcmd-updater-and-task-scheduler.md` — Folded Phase 14 local updater + Task Scheduler todo.

### Workflows, Publishing Primitives, Tests & Docs
- `.github/workflows/phase-a-release.yml` — Current single-job Friday Phase A workflow to evolve into the 4-job opt-in Phase A→B pipeline.
- `.github/workflows/workshop-spike.yml` — Dormant 2-job reference template for pinned `download-artifact`, `steamcmd_linux.tar.gz` install, `steamcmd-prep`/`steamcmd-run`, and receipt step summaries.
- `.github/workflows/osm-speed-audit.yml` — Reference pattern for deduplicated rolling GitHub issue create/edit/auto-close with native `gh issue` CLI and `format-summary`.
- `src/ets2_realism/cli/publish_cmd.py` — Existing `publish` subcommands (`release`, `format-summary`, `gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`).
- `src/ets2_realism/publish/steamcmd.py` — `SteamAuthMode`, `render_steamcmd_runscript()`, `run_steamcmd_publish()`, `SteamCmdPublishReceipt`, and secret scrubbing.
- `src/ets2_realism/publish/gate.py` — Core-vs-Extended anomaly gate model & exit-code logic (`0`/`2`/`1`).
- `src/ets2_realism/publish/ledger.py` — `finalize_published_ledger()`, `PublishedLedger` (`schema_version: 1`).
- `src/ets2_realism/publish/workflow_summary.py` — Sanitized Markdown renderers (`step-summary`, `pr-body`, `github-output`, `receipt-summary`).
- `tests/test_publish_workflow.py` — Universal workflow security contract tests and `_extract_job_block()` helper to extend for Phase 14 job-scoped assertions.
- `docs/WORKSHOP_PUBLISHING.md` — Publishing runbook to update with `local-sync`, `scripts/local_workshop_sync.{ps1,cmd}`, Task Scheduler setup, and opt-in `ENABLE_CLOUD_PHASE_B` cloud setup.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/ets2_realism/publish/steamcmd.py` — Already implements `render_steamcmd_runscript()` with `else:` branch supporting `login "<user>"` without password (ready to extend cleanly for `cached_login` while bypassing isolated temp `HOME` override so SteamCMD uses its local `config/` cache).
- `src/ets2_realism/publish/ledger.py` — `finalize_published_ledger()` already handles selective per-edition `state/published.json` advancement and atomic changelog promotion using `SteamCmdPublishReceipt` lists.
- `src/ets2_realism/publish/workflow_summary.py` — `render_fetch_step_summary_markdown()`, `render_release_pr_body_markdown()`, `render_release_github_outputs()`, and `render_publish_receipt_step_summary_markdown()` provide the clean pattern for adding alert-issue / fallback-PR formatters without inline YAML Python.
- `tests/test_publish_workflow.py` — Already provides `_extract_job_block()`, `_extract_run_blocks()`, `_extract_embedded_python_snippets()`, and `test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene` (auto-scans all `.github/workflows/*.y*ml`).
- `.github/workflows/workshop-spike.yml` — Already pins `actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093` (v4), `actions/checkout@11d5960a326750d5838078e36cf38b85af677262` (v4), `astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86` (v5), and `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02` (v4).

### Established Patterns & Constraints
- **AST DAG Isolation Walls (`tests/test_cli_scaffold.py`):** `publish/` must never import `fetch/`, `merge/`, `audit/`, `httpx`, or `openpyxl`.
- **Universal Workflow Contract Gate (`tests/test_publish_workflow.py`):** Every workflow file must use UTF-8 no-BOM LF with trailing LF, 40-char SHA Action pins, zero inline Python heredocs / `-c`, and zero `${{ }}` inside `run:` blocks.
- **Note on `persist-credentials: false`:** Currently `test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene` asserts `"persist-credentials: false" not in release_text` for `phase-a-release.yml`; update that assertion carefully when scoping `persist-credentials: false` onto read-only jobs (`build-and-validate`, `publish-workshop-summer`, `publish-workshop-winter`) while leaving `finalize-release` able to push `release/phase-a-weekly`.
- **No `print()` / `logging` in Domain Modules:** Domain code returns strict frozen Pydantic v2 models (`ConfigDict(strict=True, frozen=True, extra="forbid")`).
- **Existing `state/published.json` Schema v1:** Must stay `schema_version: 1` with zero breaking schema changes.

### Integration Points
- `.github/workflows/phase-a-release.yml` — Refactor into 4-job opt-in pipeline (`build-and-validate`, `publish-workshop-summer`, `publish-workshop-winter`, `finalize-release`).
- `src/ets2_realism/publish/steamcmd.py` — Add `cached_login` auth mode (native cache preservation, clear expired-cache error).
- `src/ets2_realism/publish/gate.py` — Support distinguishing Core fetch/price anomaly blocks vs hard Offline SCS Validator / license-taint blocks (`D-13`).
- `src/ets2_realism/publish/workflow_summary.py` — Extend `format-summary` mode(s) for deduplicated `workshop-publish-alert` issue body & Phase A→B PR body.
- `src/ets2_realism/cli/publish_cmd.py` — Add `local-sync` subcommand (plus `--allow-core-anomalies` or equivalent on `gate`, and any new `format-summary` mode).
- `scripts/local_workshop_sync.ps1` & `scripts/local_workshop_sync.cmd` (NEW) — Checked-in Windows 1-click launchers.
- `tests/test_publish_workflow.py`, `tests/test_publish_steamcmd.py`, `tests/test_publish_gate.py` — Job-scoped security tests and unit tests for `cached_login`, `local-sync`, and `force_publish_override` gate separation.
- `docs/WORKSHOP_PUBLISHING.md`, `docs/CLI_REFERENCE.md`, `.gitignore` (if local config filename added).

</code_context>

<specifics>
## Specific Ideas

- Keep the maintainer's primary 10-year-old Steam account (`76561198446171414`) 100% free of cloud secrets; `vars.ENABLE_CLOUD_PHASE_B == 'true'` ensures zero accidental cloud attempts while giving contributors with a dedicated bot account a complete, hardened Phase B pipeline.
- Mirror `osm-speed-audit.yml`'s clean `gh issue` deduplication + auto-close loop for `workshop-publish-alert`.
- In `docs/WORKSHOP_PUBLISHING.md`, make the Windows Task Scheduler snippet explicitly warn to run under the user's own account (never `SYSTEM`) and set **Start in** to the SteamCMD directory so SteamCMD finds its relative `config/` cache.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within Phase 14 scope plus the matched local SteamCMD updater todo.

</deferred>

---

*Phase: 14-Live Friday Phase B Auto-Publish Cutover & Fallback Hardening*
*Context gathered: 2026-12-21*
