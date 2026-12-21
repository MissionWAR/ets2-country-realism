# Phase 14: Live Friday Phase B Auto-Publish Cutover & Fallback Hardening - Research

**Researched:** 2026-12-21
**Domain:** GitHub Actions 4-job secret-isolated release pipeline, SteamCMD `cached_login` local automation, Core-vs-Validator anomaly gate override separation, fallback Release PR + deduplicated alert issue, and job-scoped workflow security contract testing
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01 — Opt-In Cloud Phase B Gate (`vars.ENABLE_CLOUD_PHASE_B`):** On scheduled Friday `06:00 UTC` runs, `publish-workshop-summer` and `publish-workshop-winter` execute only when repository variable `vars.ENABLE_CLOUD_PHASE_B == 'true'` (and `dry_run != 'true'` for live uploads). When unset or not `'true'`, Phase A continues running weekly builds, validation, `snapshots-latest`, and the persistent `release/phase-a-weekly` PR cleanly with zero Steam secrets required and zero failed cloud-auth runs. — **Reversibility:** reversible — flip the repository variable to enable or disable live cloud publishing without editing YAML.
- **D-02 — Per-Environment Item IDs & Repo-Level Auth/Layout Vars:** Store target live Workshop `PublishedFileID`s as per-environment secrets `STEAM_ITEM_ID` inside GitHub Environments `workshop-summer` and `workshop-winter` respectively, with non-sensitive defaults controlled by repository variables `vars.STEAM_AUTH_MODE` (`totp` default | `config_vdf`) and `vars.WORKSHOP_LAYOUT` (`dir` default | `zip`). Map every secret strictly at the step level that consumes it.
- **D-03 — Sequential Chaining with Independent Edition Continuation:** Chain `publish-workshop-summer` (`needs: [build-and-validate]`) → `publish-workshop-winter` (`needs: [build-and-validate, publish-workshop-summer]`, `if: !cancelled()` plus target/gate/opt-in guards) so the two editions never run concurrent Steam sessions while a Summer upload or auth failure does **not** skip Winter. `finalize-release` reconciles partial success cleanly.
- **D-04 — Default `dir` Layout with Optional `vars.WORKSHOP_LAYOUT` Override:** Keep `dir` (`versions.sii` + `universal/`, matching `SCS Workshop Uploader` `421800`) as the default Workshop payload layout for cloud Phase B and local uploads, allowing `vars.WORKSHOP_LAYOUT` (`'dir'` | `'zip'`) to opt into `versions.sii` + `universal.zip` without modifying workflow YAML.
- **D-05 — New `cached_login` Auth Mode in `publish/steamcmd.py`:** Add `cached_login` to `SteamAuthMode` (`Literal["totp", "config_vdf", "cached_login"]`) for password-free local automation against the PC's native `steamcmd.exe` cached session (`@ShutdownOnFailedCommand 1`, `@NoPromptForPassword 1`, `login "<username>"`, zero passwords, zero TOTP secrets, and zero `STEAM_CONFIG_VDF` blobs on disk or in env). Keep SteamCMD's native `config/` cache untouched (do **not** isolate into an empty temp `HOME` in `cached_login` mode) and fail fast with a clear diagnostic instructing one interactive `steamcmd.exe +login <user>` refresh if cached credentials expire.
- **D-06 — `ets2-realism publish local-sync` Bundle Source:** Add a `local-sync` subcommand under `src/ets2_realism/cli/publish_cmd.py` that defaults to downloading the latest green `phase-a-release-bundle` artifact via `gh` CLI (with an explicit `--bundle-dir` flag for already-downloaded directories), runs `publish gate`, stages and validates via `steamcmd-prep`, uploads via `steamcmd-run --auth-mode cached_login`, and runs selective `finalize-ledger`. Never invoke slow live `fetch` locally during `local-sync`.
- **D-07 — Local Ledger Update Default with Opt-In Git Commit/Push:** `local-sync` updates `state/published.json` and promoted `CHANGELOG_{EDITION}.md` locally by default for succeeded (`ok == True`) editions only, keeping `--git-commit` and `--git-push` strictly opt-in (never force-pushing or mutating git history unexpectedly during unattended Windows Task Scheduler runs).
- **D-08 — Checked-In Windows Launchers & Task Scheduler Snippet:** Add `scripts/local_workshop_sync.ps1` (reading local-only config file / env / CLI flags; keeping any maintainer-specific local config gitignored) plus thin double-click wrapper `scripts/local_workshop_sync.cmd`, both UTF-8 no-BOM clean-room checked-in scripts, and document a copy-paste **Windows Task Scheduler** registration snippet (same user profile, `Start in` set to SteamCMD directory, never `SYSTEM`) in `docs/WORKSHOP_PUBLISHING.md`.
- **D-09 — Persistent `release/phase-a-weekly` Bot PR Only (No Direct `master` Push):** `finalize-release` always records `state/published.json`, `state/prices.lock.json`, and promoted `CHANGELOG_{EDITION}.md` through the existing persistent `release/phase-a-weekly` branch and PR using native `gh pr list`/`edit`/`create` and default `GITHUB_TOKEN`. Works identically whether `master` branch protection is enabled or not, with zero user PATs, zero GitHub Apps, and zero third-party PR actions.
- **D-10 — Read-Only `build-and-validate` + Centralized `finalize-release`:** Switch `build-and-validate` to read-only compilation by dropping `--write-state` from `publish release` (emitting candidate `release_summary.json`, `fetch_summary.json`, validation JSON reports, and candidate changelogs as artifact), evaluate `publish gate`, and keep `build-and-validate` completely free of Steam secrets, SteamCMD, and Git writes (`contents: read` at job level). Move `snapshots-latest` rolling GitHub Release publishing and `finalize-ledger` ledger/changelog updates into `finalize-release` (also strictly zero Steam secrets).
- **D-11 — Partial-Failure Fallback PR Contents:** When the anomaly gate blocks or only one edition succeeds in cloud Phase B, `finalize-release` commits updated `state/prices.lock.json` plus **only** finalized `state/published.json` entries and `CHANGELOG_{EDITION}.md` for editions whose `SteamCmdPublishReceipt` has `ok == True`, leaving failed or blocked editions at their prior ledger state for idempotent retry on the next run.
- **D-12 — Deduplicated `workshop-publish-alert` Issue with Auto-Close:** Mirror `.github/workflows/osm-speed-audit.yml`: add `issues: write` permission strictly to `finalize-release` (or workflow top-level scoped per job), create or edit a single open issue labeled `workshop-publish-alert` whenever a gate block, auth failure, or upload error occurs (containing only sanitized summary bullets, receipt statuses, and the workflow run URL — zero raw logs or secrets), and auto-close it on the next fully clean run.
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

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within Phase 14 scope plus the matched local SteamCMD updater todo.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| PUB-06 | Production Friday `06:00 UTC` workflow (`.github/workflows/phase-a-release.yml`) runs a 4-job Phase A→B pipeline (`build-and-validate` [zero Steam secrets] → sequentially chained isolated `publish-workshop-summer` [`environment: workshop-summer`] → `publish-workshop-winter` [`environment: workshop-winter`] → `finalize-release` [zero Steam secrets]) with per-edition Offline SCS Validator re-verification, selective ledger commits, and automatic fallback to persistent Release PR + deduplicated `workshop-publish-alert` issue on any gate, auth, or upload failure | 4-job topology with `vars.ENABLE_CLOUD_PHASE_B` opt-in gate (`D-01`), `!cancelled()` sequential Winter chaining (`D-03`), `actions/download-artifact@v4` `pattern: workshop-receipt-*` + `merge-multiple: true`, `--phase-a-handoff` on `publish finalize-ledger`, `--mode alert-issue` + enhanced `--mode pr-body` in `publish/workflow_summary.py`, and `--release-summary` SHA/version receipt binding on `publish steamcmd-run`. Plus folded local-sync (`D-05`–`D-08`) via `cached_login` + `publish/local_sync.py` + `scripts/local_workshop_sync.{ps1,cmd}`. |
| PUB-07 | Production workflow supports safe `workflow_dispatch` controls (`dry_run`, `target_edition`, `force_publish_override`) and passes job-scoped contract tests in `tests/test_publish_workflow.py` enforcing 40-char SHA Action pins, zero inline YAML Python heredocs, zero `${{ }}` shell interpolation, strict `schedule`/`workflow_dispatch` triggers, and zero Steam secrets in build/finalize jobs | `publish/gate.py` `allow_core_anomalies` override separation (`D-13`), normalized `schedule`-vs-`workflow_dispatch` outputs (`D-14`/`D-15`), dormant `workshop-spike.yml` retention (`D-16`), and job-scoped security contract tests using `_extract_job_block()` across all 4 jobs in `tests/test_publish_workflow.py`. |
</phase_requirements>

## Summary

Phase 14 builds directly on the Phase 13 publishing primitives already shipped and passing (`136` publish tests green offline). Every core building block — `publish/vdf.py`, `publish/totp.py`, `publish/steamcmd.py`, `publish/gate.py`, `publish/ledger.py`, `publish/workflow_summary.py`, and the 40-char SHA-pinned `.github/workflows/workshop-spike.yml` reference template — already exists in-repo and requires targeted, backward-compatible extensions rather than greenfield rewrites. Zero new PyPI packages (`uv.lock` stays byte-identical) and zero new GitHub Actions are needed.

Four design invariants drive clean Phase 14 execution:
1. **Strict job-level isolation in `.github/workflows/phase-a-release.yml`:** Set top-level `permissions: { contents: read }` and `persist-credentials: false` on `build-and-validate`, `publish-workshop-summer`, and `publish-workshop-winter`, granting `contents: write`, `pull-requests: write`, and `issues: write` strictly at the job level on `finalize-release` (which has zero Steam secrets and zero `environment:`). Keep `publish-workshop-summer` (`environment: workshop-summer`) and `publish-workshop-winter` (`environment: workshop-winter`) gated behind `vars.ENABLE_CLOUD_PHASE_B == 'true'` (`D-01`) and chained sequentially with `!cancelled() && needs.build-and-validate.result == 'success'` (`D-03`).
2. **Clean artifact & ledger handoff across separate runner VMs:** Because `build-and-validate` drops `--write-state` (`D-10`), it MUST emit updated `dist/prices.lock.json` (by copying `state/prices.lock.json` → `dist/prices.lock.json` before `fetch`), `dist/changelogs/CHANGELOG_{SUMMER,WINTER}.md`, `dist/validation-{summer,winter}.json`, `dist/gate_report.json`, and `dist/release_summary.json` into `phase-a-release-bundle`. In `finalize-release`, `actions/download-artifact@v4` with `pattern: workshop-receipt-*` and `merge-multiple: true` gathers `0`, `1`, or `2` per-edition receipts without error. Adding `--phase-a-handoff` to `publish finalize-ledger` lets opt-in-off Phase A mode (`ENABLE_CLOUD_PHASE_B != 'true'`) advance the candidate PR ledger cleanly without rebuilding the mod in `finalize-release`, while Cloud Phase B strictly advances only `receipt.ok == True` editions.
3. **Code-enforced `force_publish_override` boundary (`D-13`):** Adding `allow_core_anomalies: bool = False` to `publish/gate.py` (`--allow-core-anomalies` CLI flag) moves overridable Core fetch/price anomalies into `overridden_anomaly_reasons` while keeping every Offline SCS Workshop Validator error/warning (`00001`–`00010`, `WARN 00001`/`00002`, `ETS2R-INV-LICENSE-TAINT`), missing validation report, and `validation_ok == False` unconditionally blocking (`exit_code = 2`).
4. **Zero-cloud-secret local Windows workflow (`D-05`–`D-08`):** Adding `cached_login` to `SteamAuthMode` (with optional `working_dir` so `steamcmd.exe` finds its native `config/` cache cleanly, rejecting passwords/TOTP/`config.vdf`, and emitting an explicit refresh diagnostic on expired cache), orchestrating `publish/local_sync.py` (`ets2-realism publish local-sync`) with idempotent local-ledger comparison and strictly opt-in `--git-commit`/`--git-push`, and shipping UTF-8 no-BOM `scripts/local_workshop_sync.{ps1,cmd}` backed by gitignored `scripts/local_workshop_sync.local.json`.

**Primary recommendation:** Split Phase 14 into four focused implementation slices: (1) Python domain extensions (`publish/gate.py`, `publish/steamcmd.py`, `publish/ledger.py`, `publish/workflow_summary.py`, new `publish/local_sync.py`) + unit tests, (2) CLI wiring in `cli/publish_cmd.py` + `scripts/local_workshop_sync.{ps1,cmd}` + `.gitignore`, (3) 4-job `.github/workflows/phase-a-release.yml` refactor + job-scoped `tests/test_publish_workflow.py` security contracts, and (4) `docs/WORKSHOP_PUBLISHING.md`, `docs/CLI_REFERENCE.md`, and `docs/ARCHITECTURE.md` synchronization passing `tests/test_docs_sync.py`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Core-vs-Validator anomaly gate & override separation (`D-13`) | Offline Domain (`src/ets2_realism/publish/gate.py`) | CLI (`cli/publish_cmd.py`) | Enforcing validator/taint non-bypassability in typed Pydantic domain code prevents YAML shell drift and allows exhaustive offline unit tests |
| Sanitized SteamCMD `cached_login` execution & secret scrubbing (`D-05`) | Offline Domain (`src/ets2_realism/publish/steamcmd.py`) | CLI (`cli/publish_cmd.py`) | Reuses existing `0600` shredded `+runscript`, allowlisted diagnostics, and 5-part `SteamCmdPublishReceipt` proof while preserving native local SteamCMD cache |
| Selective ledger finalization & Phase A handoff (`D-10`, `D-11`) | Offline Domain (`src/ets2_realism/publish/ledger.py`) | CI Finalize Job (`phase-a-release.yml`) | Keeps `state/published.json` schema v1 atomic mutations and changelog promotion inside tested Python domain code (zero inline YAML Python) |
| Sanitized PR body & `workshop-publish-alert` issue rendering (`D-09`, `D-12`) | Offline Domain (`src/ets2_realism/publish/workflow_summary.py`) | CLI (`publish format-summary`) | Enforces `_sanitize_markdown_inline()` and length caps consistently across Step Summaries, Release PR bodies, and deduplicated alert issues |
| Local 1-command Workshop bundle sync (`D-06`, `D-07`) | Offline Domain (`src/ets2_realism/publish/local_sync.py`) | CLI (`publish local-sync`) + Windows Launchers (`scripts/local_workshop_sync.{ps1,cmd}`) | Keeps `gh` download, local validation, gate, `steamcmd-prep`/`run`, selective ledger, and opt-in git commit/push testable with injectable `SubprocessRunner` |
| Isolated 4-job Friday CI/CD orchestration (`PUB-06`, `PUB-07`) | GitHub Actions (`.github/workflows/phase-a-release.yml`) | Contract Tests (`tests/test_publish_workflow.py`) | Enforces GitHub Environment secret boundaries (`workshop-summer`, `workshop-winter`), least-privilege token scopes, and sequential non-concurrent Steam sessions |

## Standard Stack

### Core (Existing In-Repo — Zero New Dependencies)
| Library / Tool | Version | Purpose | Why Standard |
|----------------|---------|---------|--------------|
| Python | `>=3.12` (CI: `3.12`) `[VERIFIED: pyproject.toml:10]` | Runtime & stdlib (`subprocess`, `json`, `tempfile`, `pathlib`, `re`, `hmac`) | Locked project baseline; zero extra deps required |
| Pydantic | `>=2.14,<3` `[VERIFIED: pyproject.toml:16]` | Strict frozen v2 models (`ConfigDict(strict=True, frozen=True, extra="forbid")`) | Project-wide schema contract across all `publish/` models |
| GitHub CLI (`gh`) | Runner preinstalled / local Windows CLI `[VERIFIED: .github/workflows/phase-a-release.yml:72]` | Native `gh run list`/`download`, `gh release`, `gh pr`, `gh issue`, `gh label` | Explicitly required by `D-06`, `D-09`, `D-12` (zero third-party PR/issue actions) |
| Valve native `steamcmd` | Linux `steamcmd_linux.tar.gz` + `lib32gcc-s1`; Windows `steamcmd.exe` `[VERIFIED: .github/workflows/workshop-spike.yml:125-133]` | Native Workshop uploads (`+quit`, `+runscript`) | Eliminates third-party Action CVEs (`GHSA-c5qx-p38x-qf5w`, `GHSA-x6gv-2rvh-qmp6`) and Docker 32-bit seccomp issues |
| PowerShell (`pwsh` / `powershell.exe`) | `7.6.9` locally (`5.1+` Windows fallback) `[VERIFIED: pwsh --version]` | `scripts/local_workshop_sync.ps1` + thin `scripts/local_workshop_sync.cmd` wrapper | Native Windows automation + Task Scheduler compatibility (`D-08`) |

### Pinned GitHub Actions (Reused From Existing Workflows — All 40-Char SHAs Verified In-Repo)
| Action | Verified Pin | Purpose |
|--------|--------------|---------|
| `actions/checkout` | `11d5960a326750d5838078e36cf38b85af677262 # v4` `[VERIFIED: .github/workflows/workshop-spike.yml:51]` | Repo checkout (`persist-credentials: false` on read-only jobs) |
| `astral-sh/setup-uv` | `d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5` `[VERIFIED: .github/workflows/workshop-spike.yml:56]` | Python 3.12 + locked `uv sync --locked` environment |
| `actions/upload-artifact` | `ea165f8d65b6e75b540449e92b4886f43607fa02 # v4` `[VERIFIED: .github/workflows/workshop-spike.yml:76]` | Upload `phase-a-release-bundle` and per-edition `workshop-receipt-{summer,winter}` |
| `actions/download-artifact` | `d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4` `[VERIFIED: .github/workflows/workshop-spike.yml:108]` | Download `phase-a-release-bundle` and pattern-matched `workshop-receipt-*` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| JSON local config (`scripts/local_workshop_sync.local.json`) | Dot-sourced `.ps1` config | `ConvertFrom-Json` executes zero arbitrary code, is easily schema-checked in PowerShell, and never embeds passwords |
| `actions/download-artifact` `pattern: workshop-receipt-*` + `merge-multiple: true` | Conditional per-edition `download-artifact` steps with `continue-on-error: true` | `pattern:` + `merge-multiple: true` natively exits `0` when 0, 1, or 2 receipts exist without masking real errors via `continue-on-error` `[CITED: github.com/actions/download-artifact]` |
| `--phase-a-handoff` flag on `publish finalize-ledger` | Re-running `publish release --write-state` inside `finalize-release` | Re-running `publish release` in Job 4 wastes build time and risks drift; `--phase-a-handoff` reuses Job 1's validated `candidate_state` and `dist/changelogs/` directly while refusing if any Phase B receipts are present |

**Installation:**
None — zero new PyPI, npm, or GitHub Actions packages are installed in Phase 14 (`uv.lock` stays untouched).

## Package Legitimacy Audit

No external packages are added or upgraded in Phase 14 (`pyproject.toml` and `uv.lock` remain untouched; all 4 GitHub Actions reuse already-pinned 40-char commit SHAs in `.github/workflows/`).

## Architecture Patterns

### System Architecture Diagram

#### 1. Cloud 4-Job Phase A→B Pipeline (`.github/workflows/phase-a-release.yml`)

```
[Trigger: schedule "0 6 * * 5" OR workflow_dispatch(dry_run, target_edition, force_publish_override)]
                                         │
                                         ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ Job 1: build-and-validate                                                   │
│ permissions: contents: read | persist-credentials: false | ZERO Steam creds │
│ 1. Normalize inputs (schedule -> dry_run=false, target=all, override=false) │
│ 2. Offline quality gates (ruff, ruff format, basedpyright, pytest)          │
│ 3. cp state/prices.lock.json dist/prices.lock.json                          │
│    ets2-realism fetch --lock-path dist/prices.lock.json > dist/fetch_summary│
│ 4. ets2-realism publish release (NO --write-state, --changelogs-dir         │
│    dist/changelogs, --prices-lock dist/prices.lock.json)                    │
│ 5. validate workshop --json > dist/validation-{summer,winter}.json          │
│    + validate local + registry snapshot-verify                              │
│ 6. publish gate (--allow-core-anomalies if override) -> dist/gate_report    │
│    exit 0 -> gate_allowed=true | exit 2 -> gate_allowed=false | exit 1 fail │
│ 7. upload-artifact: phase-a-release-bundle (dist/*)                         │
└───────────────────┬─────────────────────────────────────────┬───────────────┘
                    │                                         │
    (opt-in: vars.ENABLE_CLOUD_PHASE_B=='true'                │ (if dry_run=='true',
     && gate_allowed=='true' && edition selected              │  finalize-release
     && (edition_changed || force_publish_override))          │  is SKIPPED)
                    ▼                                         │
┌─────────────────────────────────────────────────────────┐   │
│ Job 2: publish-workshop-summer                          │   │
│ needs: [build-and-validate]                             │   │
│ environment: workshop-summer | contents: read           │   │
│ persist-credentials: false | step-scoped STEAM_*        │   │
│ - download phase-a-release-bundle -> dist/              │   │
│ - validate workshop + audit taint                       │   │
│ - if dry_run=='true': steamcmd-prep preview only        │   │
│   (skip cleanly if STEAM_ITEM_ID empty); NO steamcmd    │   │
│ - if dry_run=='false': install steamcmd_linux.tar.gz -> │   │
│   steamcmd-prep -> steamcmd-run --release-summary ->    │   │
│   format-summary receipt-summary -> upload              │   │
│   workshop-receipt-summer (if: always())                │   │
└───────────────────────────┬─────────────────────────────┘   │
                            │ (sequential; !cancelled() &&    │
                            │  build-and-validate=='success'  │
                            │  -> runs even if Summer failed) │
                            ▼                                 │
┌─────────────────────────────────────────────────────────┐   │
│ Job 3: publish-workshop-winter                          │   │
│ needs: [build-and-validate, publish-workshop-summer]    │   │
│ environment: workshop-winter | contents: read           │   │
│ persist-credentials: false | step-scoped STEAM_*        │   │
│ - Identical isolated flow for winter -> uploads         │   │
│   workshop-receipt-winter (if: always())                │   │
└───────────────────────────┬─────────────────────────────┘   │
                            │                                 │
                            ▼                                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ Job 4: finalize-release                                                     │
│ needs: [build-and-validate, publish-workshop-summer,                        │
│         publish-workshop-winter]                                            │
│ if: !cancelled() && needs.build-and-validate.result == 'success'            │
│     && needs.build-and-validate.outputs.effective_dry_run != 'true'         │
│ permissions: contents: write, pull-requests: write, issues: write           │
│ checkout WITH push creds | ZERO Steam secrets | ZERO environment:           │
│ 1. download phase-a-release-bundle -> dist/                                 │
│ 2. download pattern: workshop-receipt-* (merge-multiple: true) -> receipts/ │
│ 3. If gate_allowed=='true' && (changed || force) && schedule/master:        │
│    publish rolling snapshots-latest GitHub Release                          │
│ 4. Copy dist/prices.lock.json -> state/prices.lock.json (if present)        │
│ 5. Ledger finalization:                                                     │
│    - If ENABLE_CLOUD_PHASE_B=='true': publish finalize-ledger --write-state │
│      --receipt dist/receipts/*.json (advances ONLY ok==True editions)       │
│    - Else if gate_allowed=='true': publish finalize-ledger --write-state    │
│      --phase-a-handoff (advances candidate PR for manual 421800/local-sync) │
│    - Else (gate blocked): leave state/published.json & changelogs untouched │
│ 6. Commit staged changes -> force-push release/phase-a-weekly ->            │
│    upsert PR via gh pr list/edit/create + publish format-summary --mode     │
│    pr-body (--gate-report, --finalization-report, --receipt ...)            │
│ 7. Alert issue lifecycle (label: workshop-publish-alert):                   │
│    - Failure (gate blocked OR any publish job failed/receipt ok==false):    │
│      format-summary --mode alert-issue -> gh issue list/edit/create         │
│    - Clean unfiltered run (target_edition=='all' && gate_allowed=='true'    │
│      && zero publish failures): gh issue close any open alert issue         │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### 2. Local Zero-Cloud-Secret Pipeline (`ets2-realism publish local-sync`)

```
[Double-click scripts/local_workshop_sync.cmd OR Windows Task Scheduler -> local_workshop_sync.ps1]
  -> reads CLI flags > env vars > gitignored scripts/local_workshop_sync.local.json
  -> invokes `ets2-realism publish local-sync`
       │
       ├─ 1. Acquire bundle: explicit `--bundle-dir` OR `gh run list --workflow phase-a-release.yml
       │     --status success --limit 1` + `gh run download <id> -n phase-a-release-bundle`
       │     (NEVER invokes live `fetch`)
       ├─ 2. Fresh in-process `validate_workshop_package()` + `evaluate_publish_anomaly_gate()`
       │     -> exit 2 on gate block (zero uploads, zero ledger edits)
       ├─ 3. Compare bundle `payload_sha256` vs local `state/published.json` (idempotent skip
       │     unless `--force`; safe for repeated Task Scheduler triggers)
       ├─ 4. Sequential per-edition (`summer`, then `winter`, independent continuation):
       │     `prepare_steamcmd_upload()` -> (if not `--dry-run`)
       │     `run_steamcmd_publish(auth_mode="cached_login", working_dir=steamcmd.parent)`
       ├─ 5. Selective `finalize_published_ledger(write_state=True)` for `ok == True` editions only
       └─ 6. Opt-in `--git-commit` (stages only allowlisted release files) + opt-in `--git-push`
             (plain `git push`, never `--force`)
```

### Recommended Project Structure
```
.github/workflows/
├── phase-a-release.yml        # Refactored 4-job opt-in Phase A->B pipeline (PUB-06, PUB-07)
└── workshop-spike.yml         # Retained intact & dormant (D-16)
scripts/
├── generate_icons.py          # Existing
├── local_workshop_sync.ps1    # NEW: UTF-8 no-BOM PowerShell launcher reading CLI/env/local JSON (D-08)
└── local_workshop_sync.cmd    # NEW: Thin double-click Windows wrapper (D-08)
src/ets2_realism/
├── publish/
│   ├── __init__.py            # Re-export new symbols in strict RUF022 __all__ order
│   ├── gate.py                # Add allow_core_anomalies & overridden_anomaly_reasons (D-13)
│   ├── ledger.py              # Add promote_candidates_without_receipts for Phase A handoff (D-10)
│   ├── local_sync.py          # NEW: AST-DAG-clean local-sync orchestrator (D-06, D-07)
│   ├── steamcmd.py            # Add cached_login auth mode, working_dir, expired-cache hint (D-05)
│   └── workflow_summary.py    # Add alert-issue renderer & optional Phase B context on pr-body (D-12)
└── cli/
    └── publish_cmd.py         # Add local-sync subcommand + new flags on gate/steamcmd-run/finalize-ledger/format-summary
tests/
├── test_publish_workflow.py   # Job-scoped 4-job security & trigger contract tests (PUB-07)
├── test_publish_gate.py       # Unit + CLI tests for allow_core_anomalies vs hard validator blocks (D-13)
├── test_publish_steamcmd.py   # Unit + CLI tests for cached_login mode & expired-cache diagnostics (D-05)
├── test_publish_local_sync.py # NEW: Offline unit + CLI tests for local-sync & scripts hygiene (D-06..D-08)
├── test_workflow_summary.py   # Unit + CLI tests for alert-issue & enhanced pr-body modes (D-12)
└── test_docs_sync.py          # Automatically verifies CLI_REFERENCE.md sync with all new commands/flags
```

### Verified In-Repo Contracts & Discrete Values (Read Verbatim This Session)

- **`SteamAuthMode`** `[VERIFIED: src/ets2_realism/publish/steamcmd.py:30]`:
  Currently verbatim:
  `SteamAuthMode = Literal["totp", "config_vdf"]`
  Extend in Phase 14 (`D-05`) to:
  `SteamAuthMode = Literal["totp", "config_vdf", "cached_login"]`

- **Auth failure patterns** `[VERIFIED: src/ets2_realism/publish/steamcmd.py:48-53]`:
  ```python
  _AUTH_FAILURE_PATTERNS: Final[tuple[tuple[re.Pattern[str], str], ...]] = (
      (re.compile(r"Invalid Login Auth Code", re.IGNORECASE), "invalid_auth_code"),
      (re.compile(r"Access Denied", re.IGNORECASE), "access_denied"),
      (re.compile(r"Rate Limit Exceeded", re.IGNORECASE), "rate_limit_exceeded"),
      (re.compile(r"Cached credentials not found", re.IGNORECASE), "cached_credentials_missing"),
  )
  ```

- **Gate exit codes & Core price breaker codes** `[VERIFIED: src/ets2_realism/publish/gate.py:30-45]`:
  ```python
  GATE_EXIT_ALLOW: Final[Literal[0]] = 0
  GATE_EXIT_BLOCKED: Final[Literal[2]] = 2
  GATE_EXIT_ERROR: Final[Literal[1]] = 1
  RUNTIME_FALLBACK_ALERT_CODES: Final[frozenset[str]] = frozenset(
      {
          "price_lockfile_retained",
          "price_feed_missing",
          "price_anchor_missing",
          "price_jump_rejected",
          "price_bounds_rejected",
      }
  )
  _CORE_PRICE_BREAKER_CODES: Final[frozenset[str]] = frozenset(
      {"price_jump_rejected", "price_bounds_rejected"}
  )
  ```

- **Existing `publish format-summary` modes** `[VERIFIED: src/ets2_realism/cli/publish_cmd.py:553-558]`:
  `choices=("step-summary", "pr-body", "github-output", "receipt-summary")`
  Extend with `"alert-issue"` (and optional `--gate-report`, `--finalization-report`, repeatable `--receipt`, `--run-url`).

- **Existing `render_release_github_outputs` exact 6-key contract** `[VERIFIED: src/ets2_realism/publish/workflow_summary.py:194-204]`:
  ```python
  pairs: tuple[tuple[str, str], ...] = (
      ("any_changed", str(summary.any_changed).lower()),
      ("snapshots_changed", str(summary.snapshots_changed).lower()),
      ("summer_changed", str(summary.summer_changed).lower()),
      ("winter_changed", str(summary.winter_changed).lower()),
      ("changed_editions", ",".join(summary.changed_editions)),
      ("force_run", str(summary.force_run).lower()),
  )
  ```
  **Keep these 6 lines unchanged** so `tests/test_workflow_summary.py:302-332` remains 100% intact.

- **AST DAG isolation wall for `publish/`** `[VERIFIED: tests/test_cli_scaffold.py:727-741]`:
  `"publish": frozenset({"fetch", "merge", "audit"})` plus `online_third_party = frozenset({"httpx", "openpyxl"})` and universal `cli` prohibition.
  `src/ets2_realism/publish/local_sync.py` MUST NOT import `fetch`, `merge`, `audit`, `cli`, `httpx`, or `openpyxl`, and MUST NOT call `print()` or import `logging` `[VERIFIED: tests/test_publish_gate.py:2634-2651]`.

- **Barrel `__all__` RUF022 sort invariant** `[VERIFIED: tests/test_workflow_summary.py:169-174]`:
  ```python
  assert publish_pkg.__all__ == sorted(
      publish_pkg.__all__,
      key=lambda name: (0 if name.isupper() else (1 if name[:1].isupper() else 2), name),
  )
  ```

- **`docs/CLI_REFERENCE.md` parser sync invariant** `[VERIFIED: tests/test_docs_sync.py:310-356]`:
  Every leaf CLI command registered in `build_parser()` MUST appear in `docs/CLI_REFERENCE.md` TOC and as a `` ### `publish <cmd>` `` section documenting every `--long-flag` backticked.

- **Existing `persist-credentials: false` test caveat** `[VERIFIED: tests/test_publish_workflow.py:146-148]`:
  Currently asserts `"persist-credentials: false" not in release_text` globally on `phase-a-release.yml`. In Phase 14, this MUST be updated to assert `persist-credentials: false` **is present** in `build-and-validate`, `publish-workshop-summer`, and `publish-workshop-winter` job blocks and **is absent** only in `finalize-release`.

### Pattern 1: Separating Overridable Core Anomalies vs Hard Validator Blockers (`publish/gate.py`)
**What:** Collect Core fetch/price anomaly findings into `anomaly_findings: list[GateFinding]` and Offline SCS Validator / license-taint / missing-report / `release_validation_failed` findings into `validator_findings: list[GateFinding]`.
**When to use:** Always inside `evaluate_publish_anomaly_gate(..., allow_core_anomalies: bool = False)`.
**Example:**
```python
# Pattern grounded in src/ets2_realism/publish/gate.py:194-441
if allow_core_anomalies:
    overridden_anomaly_reasons = list(anomaly_findings)
    blocking_reasons = list(validator_findings)
else:
    overridden_anomaly_reasons = []
    blocking_reasons = [*anomaly_findings, *validator_findings]

allow = len(blocking_reasons) == 0
exit_code: Literal[0, 2] = GATE_EXIT_ALLOW if allow else GATE_EXIT_BLOCKED
```
- When `allow_core_anomalies=False` (default): `blocking_reasons` ordering and contents are **100% identical** to Phase 13, and `overridden_anomaly_reasons == []`.
- When `allow_core_anomalies=True` (`--allow-core-anomalies`): Core `±25%` price jumps, Core `>6` fallbacks, and Core Tier 1 outages are moved to `overridden_anomaly_reasons`, whereas **any** Offline SCS Validator error (`00001`–`00010`), warning (`WARN 00001`/`00002`), `ETS2R-INV-LICENSE-TAINT`, missing validation report, or `release_summary` `validation_ok=False` STILL blocks with `allow=False, exit_code=2`.

### Pattern 2: `cached_login` Auth Mode Preserving Native SteamCMD Cache (`publish/steamcmd.py`)
**What:** Extend `SteamAuthMode` with `"cached_login"`, reject password/TOTP/`config_vdf` inputs in `cached_login` mode, skip temp `HOME`/`XDG_DATA_HOME` overrides, support optional `working_dir: Path | None = None` passed as `cwd=` only when provided (keeping existing `SubprocessRunner` fakes backward-compatible), and produce an actionable refresh diagnostic on cached auth failure.
**When to use:** Local PC uploads via `ets2-realism publish steamcmd-run --auth-mode cached_login` and `ets2-realism publish local-sync`.
**Example:**
```python
# Pattern grounded in src/ets2_realism/publish/steamcmd.py:217-247, 502-565
if auth_mode == "cached_login":
    if credentials.password is not None:
        raise ValueError("password must not be provided for auth_mode='cached_login'")
    if credentials.shared_secret_b64 is not None:
        raise ValueError("shared_secret_b64 must not be provided for auth_mode='cached_login'")
    if credentials.config_vdf_b64 is not None:
        raise ValueError("config_vdf_b64 must not be provided for auth_mode='cached_login'")
    # Do NOT set child_env["HOME"] or child_env["XDG_DATA_HOME"]; preserve native cache.
```
- On Windows, SteamCMD resolves its local `config/` directory from the working directory (`cwd`) `[CITED: developer.valvesoftware.com]`. Passing `working_dir=steamcmd_executable.parent` from CLI `steamcmd-run` (in `cached_login` mode) and `local_sync.py` ensures `steamcmd.exe` finds `<steamcmd_dir>\config\` even when invoked from the repository root.
- Keep `cwd` strictly conditional (`if working_dir is not None: runner_kwargs["cwd"] = str(working_dir)`) or use a helper so existing Phase 13 test fakes that do not declare `cwd` in their signature continue passing unchanged.

### Pattern 3: `schedule` vs `workflow_dispatch` Input Normalization in `build-and-validate`
**What:** Normalize `inputs.dry_run`, `inputs.target_edition`, and `inputs.force_publish_override` inside a bash step in `build-and-validate` via `env:` (zero `${{ }}` inside `run:`), validate allowlists, and export canonical strings via `$GITHUB_OUTPUT`.
**When to use:** Any workflow combining `schedule:` and `workflow_dispatch:` with boolean defaults (`dry_run` defaults to `true` on manual dispatch, `false` on `schedule`) `[CITED: docs.github.com]`.
**Example:**
```yaml
- name: Normalize trigger inputs and opt-in cloud mode
  id: inputs
  env:
    EVENT_NAME: ${{ github.event_name }}
    INPUT_DRY_RUN: ${{ inputs.dry_run }}
    INPUT_TARGET_EDITION: ${{ inputs.target_edition }}
    INPUT_FORCE_PUBLISH_OVERRIDE: ${{ inputs.force_publish_override }}
    VAR_ENABLE_CLOUD_PHASE_B: ${{ vars.ENABLE_CLOUD_PHASE_B }}
  run: |
    set -euo pipefail
    if [ "$EVENT_NAME" = "schedule" ]; then
      EFFECTIVE_DRY_RUN="false"
      TARGET_EDITION="all"
      FORCE_OVERRIDE="false"
    else
      if [ "${INPUT_DRY_RUN:-true}" = "false" ]; then
        EFFECTIVE_DRY_RUN="false"
      else
        EFFECTIVE_DRY_RUN="true"
      fi
      TARGET_EDITION="${INPUT_TARGET_EDITION:-all}"
      if [ "${INPUT_FORCE_PUBLISH_OVERRIDE:-false}" = "true" ]; then
        FORCE_OVERRIDE="true"
      else
        FORCE_OVERRIDE="false"
      fi
    fi
    case "$TARGET_EDITION" in
      all|summer|winter) ;;
      *)
        echo "error: unsupported target_edition: $TARGET_EDITION" >&2
        exit 1
        ;;
    esac
    CLOUD_ENABLED="false"
    if [ "${VAR_ENABLE_CLOUD_PHASE_B:-false}" = "true" ]; then
      CLOUD_ENABLED="true"
    fi
    {
      echo "effective_dry_run=${EFFECTIVE_DRY_RUN}"
      echo "target_edition=${TARGET_EDITION}"
      echo "force_publish_override=${FORCE_OVERRIDE}"
      echo "cloud_phase_b_enabled=${CLOUD_ENABLED}"
    } >> "$GITHUB_OUTPUT"
```

### Pattern 4: Job-Level Permissions Split & Step-Level Secret Scoping
**What:** Declare `permissions: { contents: read }` at workflow top level; override `permissions:` strictly on `finalize-release` with `{ contents: write, pull-requests: write, issues: write }` `[CITED: docs.github.com]`. Map `STEAM_ITEM_ID` only on the `steamcmd-prep` and `steamcmd-run` steps, and map `STEAM_USERNAME`/`STEAM_PASSWORD`/`STEAM_SHARED_SECRET`/`STEAM_CONFIG_VDF` strictly on the `steamcmd-run` step (never at job-level `env:`).
**When to use:** `.github/workflows/phase-a-release.yml` across all 4 jobs.

### Pattern 5: Deduplicated `workshop-publish-alert` Issue + Auto-Close
**What:** Mirror `.github/workflows/osm-speed-audit.yml:92-132` verbatim inside `finalize-release` using native `gh label create --force`, `gh issue list --label workshop-publish-alert --state open --json number --jq '.[0].number // empty'`, `gh issue edit`/`create --body-file`, and `gh issue close --comment`.
**When to use:**
- **Upsert alert issue** when `gate_allowed != 'true'` OR `needs.publish-workshop-summer.result == 'failure'` OR `needs.publish-workshop-winter.result == 'failure'` (and `effective_dry_run != 'true'`).
- **Auto-close alert issue** when `effective_dry_run != 'true'` AND `target_edition == 'all'` AND `gate_allowed == 'true'` AND `needs.publish-workshop-summer.result != 'failure'` AND `needs.publish-workshop-winter.result != 'failure'`.

### Anti-Patterns to Avoid
- **Never use `if: always()` on `publish-workshop-winter` or `finalize-release`:** `always()` executes even when a user explicitly cancels the workflow. Use `if: !cancelled() && needs.build-and-validate.result == 'success' && ...` `[CITED: docs.github.com]`.
- **Never use `actions/download-artifact` with single exact `name: workshop-receipt-summer` without a guard:** Single-name downloads fail with exit 1 when an artifact was not uploaded (e.g., skipped edition or opt-in-off mode). Use `pattern: workshop-receipt-*` with `merge-multiple: true` and unique per-edition filenames (`summer-receipt.json`, `winter-receipt.json`) `[CITED: github.com/actions/download-artifact]`.
- **Never write `state/prices.lock.json` in `build-and-validate` without passing it as an artifact:** `finalize-release` runs on a fresh VM; without bundling `dist/prices.lock.json` in `phase-a-release-bundle`, weekly fuel/FX price updates would be lost on `release/phase-a-weekly`.
- **Never call `publish format-summary` with `gh pr create --body "$(...)"` when body can be large or contain tricky characters:** Write `--out dist/pr_body.md` and pass `--body-file dist/pr_body.md` to `gh pr create`/`gh pr edit` (matching `osm-speed-audit.yml:108-115`).
- **Never dot-source a local `.ps1` config file in `scripts/local_workshop_sync.ps1`:** Parse a gitignored JSON file (`scripts/local_workshop_sync.local.json`) via `ConvertFrom-Json`.
- **Never run Windows Task Scheduler under `NT AUTHORITY\SYSTEM`:** SteamCMD's cached login tokens and `gh` CLI auth belong to the interactive user profile; always run under the maintainer's user account with `Start in` set to the SteamCMD directory.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Steam Workshop VDF escaping, staging & SCS validation | Custom VDF writer or bash `cat <<EOF` | `ets2_realism.publish.vdf.prepare_steamcmd_upload()` | Enforces 4-key allowlist, outside-`contentfolder` guard, `<=8,000`-byte UTF-8 truncation, and Offline SCS Validator |
| SteamCMD invocation, `+runscript` shredding & output scrubbing | Direct `subprocess.run(["steamcmd", "+login", ...])` | `ets2_realism.publish.steamcmd.run_steamcmd_publish()` | Guarantees `0600` shredded runscripts, zero-password `cached_login`, secret scrubbing, and 5-part `SteamCmdPublishReceipt` proof |
| Selective `state/published.json` advancement | Inline JSON edits in bash/YAML | `ets2_realism.publish.ledger.finalize_published_ledger()` | Atomic temp+`os.replace()`, SHA-256/version receipt parity checks, symlink-safe changelog promotion |
| GitHub Actions Markdown sanitization | Raw shell `echo` / inline Python heredocs | `ets2_realism.publish.workflow_summary` via `publish format-summary` | Neutralizes HTML/Markdown/backtick injection via `_sanitize_markdown_inline()` and satisfies zero-inline-Python CI contract |
| GitHub PR / Issue / Artifact management | Third-party actions (`peter-evans/create-pull-request`, `actions/github-script`) | Native `gh` CLI (`gh run`, `gh pr`, `gh issue`, `gh release`) | Zero supply-chain bloat; matches `osm-speed-audit.yml` and Phase 14 out-of-scope rules |

**Key insight:** Every complex security and correctness invariant in Phase 14 (secret scrubbing, VDF safety, validator parity, selective ledger recovery, Markdown sanitization) is already solved inside `src/ets2_realism/publish/`. Phase 14's job is to compose and extend those tested Python primitives cleanly rather than reimplementing logic in bash or PowerShell.

## Common Pitfalls

### Pitfall 1: `inputs.dry_run` Evaluates to `null`/Empty on `schedule` Triggers
**What goes wrong:** Writing `if: inputs.dry_run != 'true'` or `DRY_RUN: ${{ inputs.dry_run || 'true' }}` breaks scheduled Friday runs because `inputs.dry_run` is `null` on `schedule`, and `'true'` fallback turns every Friday scheduled run into a dry run!
**Why it happens:** GitHub Actions only populates `inputs.*` on `workflow_dispatch` (and `workflow_call`); on `schedule`, all `inputs.*` are `null` `[CITED: docs.github.com]`.
**How to avoid:** Branch explicitly on `github.event_name == 'schedule'` inside `build-and-validate`'s input-normalization step so `schedule` always resolves to `effective_dry_run=false`, `target_edition=all`, `force_publish_override=false`, while `workflow_dispatch` honors `inputs.dry_run` (default `true`).
**Warning signs:** Scheduled Friday run skips `finalize-release` or logs dry-run mode.

### Pitfall 2: `actions/upload-artifact@v4` Strips Common Path Prefix
**What goes wrong:** Uploading `dist/workshop` alongside root `CHANGELOG_SUMMER.md` changes the common ancestor from `dist/` to `.`, shifting extracted paths inside `phase-a-release-bundle` between `dist/workshop/...` and `workshop/...`.
**Why it happens:** `actions/upload-artifact@v4` computes the longest common ancestor of all `path:` entries.
**How to avoid:** Emit candidate changelogs to `dist/changelogs/` and updated lockfile to `dist/prices.lock.json` so **every** artifact entry lives under `dist/` (`actions/download-artifact` with `path: dist` lands identically at `dist/workshop/`, `dist/changelogs/`, `dist/prices.lock.json`, `dist/fetch_summary.json`, `dist/release_summary.json`, `dist/gate_report.json`). In `publish/local_sync.py`, support **both** `bundle_dir/dist/...` and `bundle_dir/...` (and `changelogs/CHANGELOG_*.md` vs root `CHANGELOG_*.md`) so `local-sync` works on both old Phase A artifacts and new Phase 14 artifacts.
**Warning signs:** `FileNotFoundError` for `dist/release_summary.json` or `CHANGELOG_SUMMER.md` in `finalize-release` or `local-sync`.

### Pitfall 3: `publish gate` Exit Code `2` Aborting `build-and-validate` Under `set -euo pipefail`
**What goes wrong:** Running `uv run --offline ets2-realism publish gate ...` bare inside `set -euo pipefail` causes `build-and-validate` to fail immediately on exit code `2` (anomaly block), which prevents `finalize-release` from opening the fallback PR and `workshop-publish-alert` issue!
**Why it happens:** Bash `set -e` treats any non-zero exit code identically unless captured explicitly.
**How to avoid:** Capture exit code with `gate_rc=0; uv run --offline ets2-realism publish gate ... || gate_rc=$?`, map `0 -> gate_allowed=true`, `2 -> gate_allowed=false` (emit `::warning::` annotation, continue job so artifact uploads and `finalize-release` creates fallback PR + alert issue), and re-exit `1` on parse/I/O error (`gate_rc == 1` or other).
**Warning signs:** Gate block produces a failed `build-and-validate` job with skipped `finalize-release` and zero `workshop-publish-alert` issue.

### Pitfall 4: Breaking Existing `test_publish_workflow.py` and `test_docs_sync.py` Contracts
**What goes wrong:** Updating `phase-a-release.yml` or adding CLI flags breaks existing assertions in `tests/test_publish_workflow.py` (`"persist-credentials: false" not in release_text`, `FORCE_RUN: ${{ inputs.force_run }}`, `release-phase-a:`, `assert text.count("ets2-realism publish format-summary") == 3`) or `tests/test_docs_sync.py` (which enforces 100% flag/subcommand parity in `docs/CLI_REFERENCE.md`).
**Why it happens:** Repo has strict meta-tests checking workflow structure, `__all__` RUF022 ordering (`test_workflow_summary.py`), AST DAG walls (`test_cli_scaffold.py`), domain no-`print`/`logging` (`test_publish_gate.py`), and CLI docs sync (`test_docs_sync.py`).
**How to avoid:** Update `tests/test_publish_workflow.py`, `src/ets2_realism/publish/__init__.py` (RUF022 order), and `docs/CLI_REFERENCE.md` in lockstep with code/workflow changes, and run all 6 contract test files after every task.
**Warning signs:** `test_cli_reference_matches_live_build_parser_version_commands_and_options` fails with `missing_in_docs` or `missing option flag`.

### Pitfall 5: SteamCMD Windows `cached_login` Failing Because CWD ≠ SteamCMD Directory
**What goes wrong:** Running `C:\steamcmd\steamcmd.exe +runscript ...` when CWD is `D:\CODE\Ets2 Mod V2` (or `C:\Windows\System32` under Task Scheduler) fails with `Cached credentials not found` or creates a fresh empty `config\` folder in the wrong directory.
**Why it happens:** Windows `steamcmd.exe` resolves its relative `config\` and `appcache\` folders from its current working directory / install directory `[CITED: developer.valvesoftware.com]`.
**How to avoid:** Pass `working_dir=steamcmd_executable.parent` in `local_sync.py` and `cli/publish_cmd.py` (`--auth-mode cached_login`), AND explicitly instruct setting **Start in** to the SteamCMD directory in the Windows Task Scheduler snippet in `docs/WORKSHOP_PUBLISHING.md`.
**Warning signs:** `steamcmd.exe` works interactively from `C:\steamcmd` but reports `cached_credentials_missing` under `local-sync` or Task Scheduler.

### Pitfall 6: Task Scheduler Re-Uploading the Same Friday Artifact Repeatedly
**What goes wrong:** If a Windows Task Scheduler job runs daily or on-logon and downloads the latest green `phase-a-release-bundle`, it could re-upload the exact same Friday payload every day until next Friday.
**Why it happens:** `release_summary.json` records `changed: true` relative to `master`'s `state/published.json` at CI build time, not relative to the maintainer's already-updated local `state/published.json`.
**How to avoid:** In `publish/local_sync.py`, compare `release_summary.editions[edition].payload_sha256` against the local `state/published.json` edition's `payload_sha256` (skipping as clean no-op when equal unless `--force` is passed).
**Warning signs:** Repeated `local-sync` invocations upload identical SHA-256 packages to Steam Workshop.

## Code Examples

### 1. Receipt-to-Release-Summary Binding in `publish steamcmd-run`
```python
# In src/ets2_realism/cli/publish_cmd.py (_handle_publish_steamcmd_run)
# Optional --release-summary resolves payload_sha256 & package_version without YAML JSON parsing
if release_summary_path is not None:
    summary = load_release_summary_json(release_summary_path)
    edition_res = summary.editions[edition]
    if payload_sha256 is None:
        payload_sha256 = edition_res.payload_sha256
    if package_version is None:
        package_version = edition_res.package_version
```

### 2. Selective Ledger Finalization With Opt-In Phase A Handoff (`publish/ledger.py`)
```python
# In finalize_published_ledger(..., promote_candidates_without_receipts: bool = False)
if promote_candidates_without_receipts and receipts:
    raise ValueError(
        "promote_candidates_without_receipts=True cannot be combined with SteamCMD receipts"
    )
# Inside per-edition loop:
# - Normal Phase B / local-sync (promote_candidates_without_receipts=False):
#   advances ONLY when receipt is not None and receipt.ok is True.
# - Opt-in-off Phase A semi-auto handoff (promote_candidates_without_receipts=True, receipts=()):
#   advances changed editions in candidate_states and promotes their CHANGELOG_{EDITION}.md
#   so release/phase-a-weekly PR continues working identically when ENABLE_CLOUD_PHASE_B != 'true'.
```

### 3. Dry-Run `steamcmd-prep` Preview Inside Isolated Publish Job (`D-15`)
```yaml
- name: Stage Workshop payload and generate strict 4-key update VDF
  env:
    STEAM_ITEM_ID: ${{ secrets.STEAM_ITEM_ID }}
    EFFECTIVE_DRY_RUN: ${{ needs.build-and-validate.outputs.effective_dry_run }}
    WORKSHOP_LAYOUT: ${{ vars.WORKSHOP_LAYOUT || 'dir' }}
  run: |
    set -euo pipefail
    case "$WORKSHOP_LAYOUT" in
      dir|zip) ;;
      *)
        echo "error: unsupported WORKSHOP_LAYOUT: $WORKSHOP_LAYOUT" >&2
        exit 1
        ;;
    esac
    if [ -z "${STEAM_ITEM_ID:-}" ]; then
      if [ "$EFFECTIVE_DRY_RUN" = "true" ]; then
        echo "Dry-run: STEAM_ITEM_ID not configured in workshop-summer; skipping steamcmd-prep preview cleanly."
        exit 0
      fi
      echo "error: STEAM_ITEM_ID secret is empty or unconfigured in environment workshop-summer." >&2
      exit 1
    fi
    CHANGELOG_PATH="dist/changelogs/CHANGELOG_SUMMER.md"
    if [ ! -f "$CHANGELOG_PATH" ]; then
      CHANGELOG_PATH="CHANGELOG_SUMMER.md"
    fi
    mkdir -p "$RUNNER_TEMP/workshop-vdf"
    uv run --offline ets2-realism publish steamcmd-prep \
      --edition summer \
      --publishedfileid "$STEAM_ITEM_ID" \
      --source-dir dist/workshop/summer \
      --staging-dir "$RUNNER_TEMP/workshop-stage/summer" \
      --vdf-out "$RUNNER_TEMP/workshop-vdf/workshop-summer.vdf" \
      --changelog "$CHANGELOG_PATH" \
      --layout "$WORKSHOP_LAYOUT" \
      --json \
      --out "$RUNNER_TEMP/workshop-vdf/prep-summer.json"
```
And gate both `Install Valve native SteamCMD` and `Run sanitized SteamCMD Workshop upload` with:
`if: needs.build-and-validate.outputs.effective_dry_run != 'true'`

### 4. Windows `scripts/local_workshop_sync.cmd` Thin Wrapper (`D-08`)
```bat
@echo off
setlocal
where pwsh.exe >nul 2>&1
if %ERRORLEVEL%==0 (
  pwsh.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0local_workshop_sync.ps1" %*
) else (
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0local_workshop_sync.ps1" %*
)
set "EXIT_CODE=%ERRORLEVEL%"
exit /b %EXIT_CODE%
```
*(Written UTF-8 no-BOM; `local_workshop_sync.ps1` handles interactive pause cleanly unless `-NoPause` is passed, so double-clicking `.cmd` keeps the window readable while Task Scheduler passes `-NoPause`.)*

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Single-job `release-phase-a` with top-level `contents: write` and `--write-state` inside build job | 4-job least-privilege pipeline (`build-and-validate` read-only → sequential `publish-workshop-summer` → `publish-workshop-winter` → `finalize-release` write-scoped, zero Steam secrets) | Phase 14 (`PUB-06`) | Isolates Steam secrets from build/finalize jobs and isolates write tokens from SteamCMD jobs |
| `if: always()` for downstream cleanup/reconciliation jobs | `if: !cancelled() && needs.build-and-validate.result == 'success'` | GitHub Actions best practice | Runs even if Summer fails or is skipped, while honoring user cancellation |
| Separate conditional `download-artifact` per edition | `actions/download-artifact@v4` with `pattern: workshop-receipt-*` and `merge-multiple: true` | `actions/download-artifact` v4 | Cleanly handles 0, 1, or 2 receipts without `continue-on-error` |
| Cloud secrets for personal Steam account | Opt-in `vars.ENABLE_CLOUD_PHASE_B` + local `cached_login` `ets2-realism publish local-sync` + Windows Task Scheduler | Phase 14 (`D-01`, `D-05`–`D-08`) | Protects primary 10-year-old Steam account `76561198446171414` while delivering hands-free Friday sync |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `gh` CLI on the maintainer's Windows PC is authenticated (`gh auth status`) when running `local-sync` without `--bundle-dir` | Architecture Patterns / Environment Availability | Low — `local-sync` fails fast with a clear `gh auth login` error message and supports `--bundle-dir` offline fallback |
| A2 | Windows `cmd.exe` executes the short 9-line UTF-8 no-BOM LF `scripts/local_workshop_sync.cmd` cleanly on Windows 10/11 | Code Examples (`D-08`) | Low — `cmd.exe` handles simple LF `.cmd` scripts without `goto :label` jumps reliably; verify once during Plan execution with `cmd /c` |
| A3 | GitHub repository Settings → Actions → General allows workflows to create and approve pull requests (already true since `phase-a-release.yml` currently opens `release/phase-a-weekly` PRs) | Architecture Patterns (`D-09`) | Low — unchanged from shipped v1.0/v1.1 `phase-a-release.yml` |

## Open Questions

1. **Behavior of `dry_run: true` when `vars.ENABLE_CLOUD_PHASE_B` is unset (`!= 'true'`)**
   - What we know: `D-01` states cloud publish jobs execute only when `vars.ENABLE_CLOUD_PHASE_B == 'true'`, and `D-15` states `dry_run: true` runs `build-and-validate`, `publish gate`, and `steamcmd-prep` preview (only when `STEAM_ITEM_ID` is available, skipping cleanly otherwise) while never mutating Workshop, `snapshots-latest`, Release PR, or alert issue.
   - What's unclear: On a manual `workflow_dispatch` with `dry_run: true` when `vars.ENABLE_CLOUD_PHASE_B` is unset (the maintainer's local-only default), should `publish-workshop-{summer,winter}` be skipped (zero environment activation) or entered?
   - Recommendation: Gate `publish-workshop-summer` and `publish-workshop-winter` on `vars.ENABLE_CLOUD_PHASE_B == 'true'` consistently on **both** `schedule` and `workflow_dispatch` (including `dry_run: true`). Reason: if `workshop-summer`/`workshop-winter` environments are unconfigured or have required reviewers, entering them when `ENABLE_CLOUD_PHASE_B` is disabled would either create empty environment deployments or hang on approval; when a contributor enables `ENABLE_CLOUD_PHASE_B='true'`, `dry_run: true` enters both jobs and exercises `steamcmd-prep` preview safely without invoking SteamCMD.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| `uv` | Offline test, lint, typecheck (`uv run --offline`) | ✓ | `0.11.31` `[VERIFIED: uv --version]` | — |
| `pytest` | Unit & workflow contract tests | ✓ | `9.2.0` `[VERIFIED: pytest --version]` | — |
| `ruff` | Lint & format gate | ✓ | `0.17.5` `[VERIFIED: ruff --version]` | — |
| `basedpyright` | Strict static type checking | ✓ | `1.40.2` `[VERIFIED: basedpyright --version]` | — |
| `git` | Branching & commit verification | ✓ | `2.50.0.windows.1` `[VERIFIED: git --version]` | — |
| `pwsh` | PowerShell syntax check for `scripts/local_workshop_sync.ps1` | ✓ | `7.6.9` `[VERIFIED: pwsh --version]` | Windows PowerShell 5.1 |
| `gh` CLI | Runtime artifact download in `local-sync` (not needed for offline unit tests) | ⚠ Sandbox config ACL (`AppData\Roaming\GitHub CLI\config.yml: Access is denied`) | Installed on host | All `local-sync` tests inject mock `SubprocessRunner`; runtime uses maintainer's interactive session |

**Missing dependencies with no fallback:**
- None for offline implementation, testing, linting, and strict type checking.

**Missing dependencies with fallback:**
- Live `gh` CLI config access inside agent sandbox — fully mitigated by injectable `SubprocessRunner` offline tests and `--bundle-dir` local mode.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | `pytest 9.2.0` + `pytest-cov` (`COVERAGE_CORE=sysmon`, `branch = false`, `--cov-fail-under=85`) `[VERIFIED: pyproject.toml:79-103]` |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `uv run --offline python -u -m pytest tests/test_publish_workflow.py tests/test_publish_gate.py tests/test_publish_steamcmd.py tests/test_publish_ledger.py tests/test_publish_local_sync.py tests/test_workflow_summary.py tests/test_docs_sync.py -q --tb=short` |
| Full suite command | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| PUB-06 | 4-job `phase-a-release.yml` topology (`build-and-validate` → `publish-workshop-summer` → `publish-workshop-winter` → `finalize-release`), opt-in `vars.ENABLE_CLOUD_PHASE_B`, `!cancelled()` sequential Winter chaining, per-edition validation, `workshop-receipt-*` download, persistent PR, deduplicated `workshop-publish-alert` issue + auto-close | contract | `uv run --offline python -u -m pytest tests/test_publish_workflow.py -q --tb=short` | ✅ (extend) |
| PUB-06 | Selective ledger finalization (`--phase-a-handoff` vs receipt-gated Phase B partial failure) and sanitized `alert-issue` / fallback `pr-body` summary rendering | unit + CLI | `uv run --offline python -u -m pytest tests/test_publish_ledger.py tests/test_workflow_summary.py -q --tb=short` | ✅ (extend) |
| PUB-07 | `workflow_dispatch` inputs (`dry_run` default `true`, `target_edition`, `force_publish_override`), job-scoped secret isolation (`build-and-validate` & `finalize-release` zero Steam secrets; read-only jobs `persist-credentials: false`), 40-char SHA pins, zero inline Python, zero `${{ }}` in `run:`, dormant `workshop-spike.yml` | contract | `uv run --offline python -u -m pytest tests/test_publish_workflow.py -q --tb=short` | ✅ (extend) |
| PUB-07 (`D-13`) | `publish gate --allow-core-anomalies` bypasses Core fetch/price anomalies ONLY and NEVER bypasses SCS Validator `00001`–`00010`, `WARN 00001`/`00002`, `ETS2R-INV-LICENSE-TAINT`, missing reports, or `validation_ok=False` | unit + CLI | `uv run --offline python -u -m pytest tests/test_publish_gate.py -q --tb=short` | ✅ (extend) |
| Folded (`D-05`) | `cached_login` auth mode in `publish/steamcmd.py` (no passwords/TOTP/`config_vdf`, native cache preserved, optional `working_dir`, clear expired-cache refresh diagnostic) | unit + CLI | `uv run --offline python -u -m pytest tests/test_publish_steamcmd.py -q --tb=short` | ✅ (extend) |
| Folded (`D-06`–`D-08`) | `ets2-realism publish local-sync` (`gh` download + `--bundle-dir`, idempotent SHA skip, gate block exit 2, partial success selective ledger, opt-in `--git-commit`/`--git-push`, AST DAG & no-`print`/`logging`) + `scripts/local_workshop_sync.{ps1,cmd}` UTF-8/no-BOM/no-taint/no-workstation-path checks | unit + CLI + contract | `uv run --offline python -u -m pytest tests/test_publish_local_sync.py tests/test_cli_scaffold.py tests/test_docs_sync.py -q --tb=short` | ❌ Wave 0 (`tests/test_publish_local_sync.py`) |

### Sampling Rate
- **Per task commit:** Targeted test module(s) for touched area + `uv run --offline ruff check && uv run --offline basedpyright`
- **Per wave merge:** Full quick publish + docs + scaffold test suite (`test_publish_*`, `test_workflow_summary.py`, `test_cli_scaffold.py`, `test_docs_sync.py`)
- **Phase gate:** Full offline suite + coverage floor (`COVERAGE_CORE=sysmon pytest --cov=ets2_realism --cov-fail-under=85`) + `ets2-realism audit taint` + PowerShell parser syntax check on `scripts/local_workshop_sync.ps1` before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_publish_local_sync.py` — covers `publish/local_sync.py`, `ets2-realism publish local-sync` CLI, and hygiene/clean-room contract checks for `scripts/local_workshop_sync.{ps1,cmd}` + `.gitignore` entry
- [ ] New test cases in existing files: `tests/test_publish_gate.py` (`allow_core_anomalies`), `tests/test_publish_steamcmd.py` (`cached_login` + `--release-summary`), `tests/test_publish_ledger.py` (`promote_candidates_without_receipts`), `tests/test_workflow_summary.py` (`alert-issue` & fallback `pr-body`), and `tests/test_publish_workflow.py` (job-scoped 4-job security & trigger contracts)

## Security Domain

### Applicable ASVS Categories (ASVS Level 2 — `security_enforcement: true`)

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes | Cloud: dual-mode post-bootstrap 5-char TOTP (`publish/totp.py`) or isolated `0700` temp `HOME` `config_vdf` strictly inside `workshop-summer`/`workshop-winter` GitHub Environments; Local: password-free `cached_login` against native PC `steamcmd.exe` cache with zero secrets in scripts/cloud; zero blind auth retries |
| V3 Session Management | yes | Sequential Summer → Winter chaining (`needs: [build-and-validate, publish-workshop-summer]`) prevents concurrent Steam sessions; ephemeral `0600` `+runscript` and `config.vdf` overwritten with zero bytes and unlinked in `finally:` |
| V4 Access Control | yes | Top-level `permissions: { contents: read }`; `persist-credentials: false` on all 3 read-only jobs; job-level write permissions (`contents: write`, `pull-requests: write`, `issues: write`) strictly on secret-free `finalize-release`; zero `pull_request`/`pull_request_target` triggers; `vars.ENABLE_CLOUD_PHASE_B` opt-in guard; zero PATs/GitHub Apps |
| V5 Input Validation | yes | Zero `${{ }}` inside any `run:` block; `bash` allowlist validation for `target_edition` (`all|summer|winter`), `WORKSHOP_LAYOUT` (`dir|zip`), `STEAM_AUTH_MODE` (`totp|config_vdf`); strict positive-int `publishedfileid`; `validate_runscript_token()`; `_sanitize_markdown_inline()` for alert issues & PR bodies; JSON-only config parsing (`ConvertFrom-Json`) in `local_workshop_sync.ps1`; strict Pydantic v2 (`strict=True, frozen=True, extra="forbid"`) |
| V6 Cryptography | yes | Stdlib `hmac` + `hashlib` (`SHA-1` RFC 6238 Steam TOTP, `SHA-256` canonical payload & snapshot checksums) — zero custom crypto |

### Known Threat Patterns for GitHub Actions + SteamCMD + Windows Local Sync

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Script injection via `${{ inputs.* }}` or untrusted text in `run:` | Tampering / Elevation of Privilege | Pass all inputs/vars/secrets strictly through `env:` and validate choices with bash `case`; enforced by `tests/test_publish_workflow.py` |
| Steam secret exfiltration from build, test, or PR/issue jobs | Information Disclosure | Job-scoped isolation: zero `STEAM_*` secrets or `environment:` in `build-and-validate` and `finalize-release`; step-level secret mapping only in `publish-workshop-{summer,winter}`; enforced by `_extract_job_block()` tests |
| Credential leak in SteamCMD logs, artifacts, or `workshop-publish-alert` issue | Information Disclosure | `scrub_steamcmd_output()` + `extract_allowlisted_diagnostics()` + `::add-mask::` for TOTP; upload ONLY `dist/receipts/{summer,winter}-receipt.json` (never `$RUNNER_TEMP`, VDF, or `~/Steam/logs`); alert issue rendered strictly via sanitized `publish format-summary --mode alert-issue` |
| Third-party Action supply-chain compromise (`GHSA-c5qx-p38x-qf5w`, `GHSA-x6gv-2rvh-qmp6`) | Tampering / Information Disclosure | 40-char immutable SHA pins on all 4 official/vetted Actions; native Valve `steamcmd_linux.tar.gz` and native `gh` CLI; forbid third-party SteamCMD/PR/issue Actions in `tests/test_publish_workflow.py` |
| Bypassing SCS Workshop Validator or license-taint gate via `force_publish_override` | Tampering | Enforce separation in `publish/gate.py` (`allow_core_anomalies=True` never clears validator errors/warnings or `ETS2R-INV-LICENSE-TAINT`) |
| Stale/partial ledger corruption after single-edition upload failure | Integrity / Repudiation | Bind `payload_sha256` + `package_version` onto each `SteamCmdPublishReceipt` via `--release-summary`; `finalize_published_ledger()` advances ONLY confirmed `ok == True` editions atomically |
| Accidental force-push or unexpected git history mutation during unattended Windows Task Scheduler run | Tampering | `local-sync` keeps `--git-commit` and `--git-push` strictly opt-in, stages only allowlisted release files, and runs plain `git push` (never `--force`) |
| Arbitrary code execution via local config file in PowerShell launcher | Elevation of Privilege | Store local user settings in gitignored JSON (`scripts/local_workshop_sync.local.json`) parsed via `ConvertFrom-Json`, never dot-sourced `.ps1` |

## Sources

### Primary (HIGH confidence)
- In-repo files read verbatim this session:
  - `.planning/phases/ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening/14-CONTEXT.md`
  - `.github/workflows/phase-a-release.yml`, `.github/workflows/workshop-spike.yml`, `.github/workflows/osm-speed-audit.yml`, `.github/workflows/ci.yml`
  - `src/ets2_realism/publish/{steamcmd,gate,ledger,workflow_summary,release,vdf,__init__}.py`
  - `src/ets2_realism/cli/{publish_cmd,validate_cmd,_common}.py`
  - `src/ets2_realism/validate/{models,invariants,workshop}.py`
  - `tests/{test_publish_workflow,test_publish_gate,test_publish_steamcmd,test_publish_ledger,test_publish_release,test_workflow_summary,test_cli_scaffold,test_docs_sync}.py`
  - `docs/{WORKSHOP_PUBLISHING,CLI_REFERENCE,ARCHITECTURE}.md`, `pyproject.toml`, `state/published.json`, `.gitignore`
  - `.agents/skills/scs-modding-wiki/docs/tools/scs_workshop_uploader/validation_errors_and_solutions_for_them.md`
- Official documentation verified via web search:
  - GitHub Docs — Workflow syntax job-level `permissions` overriding top-level `permissions`, `workflow_dispatch` boolean inputs vs `schedule` `null` behavior, and `!cancelled()` status checks `[CITED: docs.github.com]`
  - GitHub CLI Manual — `gh run list --workflow --status success --limit 1 --json databaseId` and `gh run download <run-id> -n <name> --dir <dir>` `[CITED: cli.github.com]`
  - `actions/download-artifact` v4 — `pattern:` + `merge-multiple: true` returning exit `0` cleanly when 0 artifacts match `[CITED: github.com/actions/download-artifact]`
  - Valve Developer Community — SteamCMD `@NoPromptForPassword 1`, `@ShutdownOnFailedCommand 1`, and Windows relative `config/` cached credentials directory `[CITED: developer.valvesoftware.com]`

### Secondary (MEDIUM confidence)
- None required; all technical details verified against codebase and primary vendor docs.

### Tertiary (LOW confidence)
- None.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — zero new dependencies; every tool and 40-char Action pin verified in-repo
- Architecture: HIGH — directly extends verified Phase 13 primitives and mirrors shipped `workshop-spike.yml` and `osm-speed-audit.yml` patterns
- Pitfalls: HIGH — all 6 pitfalls grounded in verified GitHub Actions semantics, Windows SteamCMD behavior, and existing repo contract tests

**Research date:** 2026-12-21
**Valid until:** 2027-01-20 (30 days; stable GitHub Actions v4 / Python 3.12 / SteamCMD domain)
