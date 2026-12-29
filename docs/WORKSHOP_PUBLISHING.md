<!-- generated-by: gsd-doc-writer -->
# ETS2 Country Realism — Steam Workshop Publishing Runbook

This runbook documents how to publish **ETS2 Country Realism** Core editions (**Summer** and **Winter**) — plus optional local **4-Edition** automation including **ProMods Summer (`3846827813`)** and **ProMods Winter (`3846828948`)** — to Steam Workshop (`AppID 227300`), starting with the recommended zero-cloud-secret local Friday workflows (1-command `ets2-realism publish local-sync`, Windows double-click / Task Scheduler launchers, or `SCS Workshop Uploader` `421800` GUI), followed by the opt-in Cloud Phase B production cutover (`vars.ENABLE_CLOUD_PHASE_B`) and the retained dormant `workshop-sandbox` hidden-item spike.

| Publishing Mode | Cloud Secrets Required? | Tooling | Best For |
| --- | --- | --- | --- |
| **A. 1-Command 4-Edition Local SteamCMD Sync (`publish local-sync` + `cached_login`)** *(Recommended Automated Local Default)* | **None** | `ets2-realism publish local-sync` + `scripts/local_workshop_sync.{ps1,cmd}` + optional Windows Task Scheduler | Effortless, passwordless Friday 2-edition (Core) or 4-edition (Core + ProMods Summer/Winter) uploads and mid-week `--promods-only` syncs on your own PC using native SteamCMD cached login — zero cloud secrets, zero ProMods IP in Git, zero second `$5+` Steam account |
| **B. Local `SCS Workshop Uploader` (`421800`) GUI or Manual SteamCMD Primitives** | **None** | Steam `SCS Workshop Uploader` (`421800`) or `publish` (`gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`) | Interactive GUI uploads or step-by-step scripted local uploads |
| **C. Opt-In Cloud Phase B Production Cutover (`phase-a-release.yml`)** | Opt-in (`workshop-summer` & `workshop-winter` environments) | `.github/workflows/phase-a-release.yml` (`vars.ENABLE_CLOUD_PHASE_B = 'true'`) | Dedicated publisher-account automated Friday `06:00 UTC` publishing with isolated per-edition jobs, persistent `release/phase-a-weekly` PR, and deduplicated `workshop-publish-alert` issue |
| **D. Dormant Cloud `workshop-sandbox` Hidden-Item Spike** | Optional (`workshop-sandbox` environment only) | `.github/workflows/workshop-spike.yml` + Valve native `steamcmd_linux.tar.gz` | Maintainer-gated sandbox testing against a separate `visibility: 2` hidden test item before enabling live Cloud Phase B |

> **Important:** **NEVER** store credentials, passwords, `STEAM_SHARED_SECRET`, or `STEAM_CONFIG_VDF` tokens for the maintainer's primary Steam account (`76561198446171414`) in GitHub Actions secrets, and **NEVER** test against, overwrite, or delete live Steam Workshop items during sandbox verification. Cloud Phase B in `.github/workflows/phase-a-release.yml` stays **opt-in / dormant by default** (`vars.ENABLE_CLOUD_PHASE_B` unset) so primary account `76561198446171414` stays 100% untouched in the cloud.

*(The CLI examples below invoke standalone `ets2-realism`; from a source checkout, prefix commands with `uv run --offline ets2-realism ...`.)*

---

## 1. Easy Local Friday Upload (Zero Cloud Secrets)

Phase A runs automatically every Friday at `06:00 UTC` via `.github/workflows/phase-a-release.yml`, compiling, offline-validating, anomaly-gating, and bundling both Core editions into the **`phase-a-release-bundle`** artifact with zero Steam credentials in GitHub Actions.

### Option 1A: 1-Command 4-Edition Local SteamCMD Sync (`publish local-sync` + `cached_login`)

`ets2-realism publish local-sync` defaults to Core-only (`--sync-scope core`), downloading the latest green `phase-a-release-bundle` via authenticated `gh` CLI (or reading an already-downloaded `--bundle-dir`), re-running fresh local Offline SCS Workshop validation and `publish gate`, skipping already-synced editions idempotently against local `state/published.json` (unless `--force` is passed), uploading changed editions sequentially (`summer` then `winter`) using passwordless native `cached_login`, and selectively promoting `state/published.json`, `state/prices.lock.json`, and `CHANGELOG_{EDITION}.md` for confirmed `ok == true` editions only.

To enable **4-Edition Local Sync** (Core Summer/Winter + **ProMods Summer `3846827813`** & **ProMods Winter `3846828948`**) or a standalone mid-week **ProMods-only** sync, opt in explicitly via `-IncludeProMods` / `-SyncScope all` (or `"sync_scope": "all"` in your gitignored JSON config) or `-ProModsOnly` / `-SyncScope promods`. ProMods sync is strictly opt-in: ambient `STEAM_PROMODS_SUMMER_ITEM_ID` / `STEAM_PROMODS_WINTER_ITEM_ID` environment variables alone never trigger ProMods builds on Core-only runs. When enabled, each ProMods edition compiles locally from your installed ProMods `.scs` archives (`require_all_packs=True` by default across EU, TGS, ME, and MA), validates under Offline SCS Workshop `profile="promods"` (`0` errors, `0` warnings), diff-gates and advances strictly inside gitignored `state/promods_published.local.json`, and inherits the read-only post-upload Steam Web API smoke probe (warn-only by default, or hard-fail with `-StrictSmokeProbe`).

#### 1. One-Time Native SteamCMD Login Setup (Zero Stored Passwords)

Run SteamCMD interactively **once** on your Windows PC under your normal desktop user account so SteamCMD writes its native cached login token into its own `config/` folder:

```powershell
# Authenticate gh CLI once (needed when omitting --bundle-dir or running standalone -ProModsOnly)
gh auth login

# Authenticate SteamCMD interactively once (enter password + Steam Guard prompt interactively)
Set-Location "C:\steamcmd"
.\steamcmd.exe +login <your_steam_username> +quit
```

If SteamCMD's cached session expires later on an unattended PC, `publish local-sync` fails fast with a clear diagnostic instructing you to repeat that single interactive `steamcmd.exe +login <user>` refresh — no passwords, TOTP shared secrets, `config.vdf` blobs, or Steam Web API keys are ever stored in scripts, JSON configs, or GitHub secrets.

#### 2. Optional Gitignored Local Config (`scripts/local_workshop_sync.local.json`)

Create **`scripts/local_workshop_sync.local.json`** (protected by `.gitignore`; parsed strictly via `ConvertFrom-Json` with strict boolean validation and pre-flight pairwise-distinct positive-integer 4-ID checking). The launcher explicitly rejects all 8 forbidden secret keys case-insensitively before spawning `uv`: `steam_password`, `password`, `shared_secret`, `steam_shared_secret`, `config_vdf`, `steam_config_vdf`, `steam_web_api_key`, and `web_api_key`.

Complete 4-edition template (using placeholder Core IDs and the public ProMods Companion Workshop IDs `3846827813` / `3846828948`):

```json
{
  "steamcmd": "C:\\steamcmd\\steamcmd.exe",
  "steam_username": "<your_steam_username>",
  "summer_item_id": "3123456789",
  "winter_item_id": "3123456790",
  "sync_scope": "all",
  "promods_summer_item_id": "3846827813",
  "promods_winter_item_id": "3846828948",
  "mod_dir": "C:\\Users\\<your_windows_user>\\Documents\\Euro Truck Simulator 2\\mod",
  "target_edition": "all",
  "layout": "dir",
  "smoke_probe": true,
  "strict_smoke_probe": false
}
```

*(For Core-only runs, omit `sync_scope` or set `"sync_scope": "core"`. You may also set `"include_promods": true` instead of `"sync_scope": "all"`, and optionally add `"snapshots_dir"`, `"promods_state"`, or `"allow_partial_packs": false`.)*

Precedence inside `scripts/local_workshop_sync.ps1` is strictly **CLI parameters > environment variables (`ETS2R_STEAMCMD`, `STEAM_USERNAME`, `STEAM_SUMMER_ITEM_ID`, `STEAM_WINTER_ITEM_ID`, `STEAM_PROMODS_SUMMER_ITEM_ID`, `STEAM_PROMODS_WINTER_ITEM_ID`, `ETS2_MOD_DIR`) > `scripts/local_workshop_sync.local.json` > defaults**. All non-empty configured Workshop item IDs are validated pre-flight as pairwise-distinct positive integers so editions can never cross-overwrite each other.

#### 3. Run Locally via Double-Click Launcher, PowerShell, or CLI

- **Double-click:** Run **`scripts/local_workshop_sync.cmd`** (thin wrapper that forwards `%*` to `scripts/local_workshop_sync.ps1` via `pwsh.exe` or Windows PowerShell `5.1` and pauses at the end when interactive).
- **Dry-run 4-edition preview first (zero uploads, zero ledger writes, zero smoke-probe HTTP):**

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts\local_workshop_sync.ps1 -IncludeProMods -DryRun
```

- **Live 4-edition Friday sync (updates local Core `state/published.json`, `state/prices.lock.json`, `CHANGELOG_{EDITION}.md`, and gitignored `state/promods_published.local.json` without mutating Git history):**

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts\local_workshop_sync.ps1 -IncludeProMods
```

- **Opt-in local Git commit & plain push** (stages strictly Core allowlisted files `state/published.json`, `state/prices.lock.json`, `CHANGELOG_SUMMER.md`, `CHANGELOG_WINTER.md`; **never** stages `state/promods_published.local.json`, never force-pushes, and Core finalizes independently even if a ProMods upload fails after the Core gate passes):

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File scripts\local_workshop_sync.ps1 -IncludeProMods -GitCommit -GitPush
```

- **Mid-week ProMods-only update runbook** (use after installing a new ProMods Europe / TGS / ME / MA release between Friday CI runs):

```powershell
# 1. Dry-run preview first (downloads rolling snapshots-latest verified via SHA256SUMS.txt)
scripts\local_workshop_sync.cmd -ProModsOnly -DryRun

# 2. Live ProMods-only upload (Core state/published.json, CHANGELOG_*.md, and Git stay untouched)
scripts\local_workshop_sync.cmd -ProModsOnly
```

  - When neither `-SnapshotsDir` nor `-BundleDir` is supplied in `-ProModsOnly` mode, `publish local-sync` automatically runs Tier 3 snapshot resolution (`gh release download snapshots-latest` with fail-closed `SHA256SUMS.txt` + `verify_snapshot_file()` verification).
  - By default, ProMods Workshop sync enforces `require_all_packs=True` (all 4 packs: EU, TGS, ME, MA) so a temporarily removed pack cannot accidentally publish a degraded ProMods edition; pass `-AllowPartialPacks` (`--allow-partial-packs`) only if you intentionally want to build with a subset of packs.
  - Even if your shared launcher invocation includes `-GitCommit` / `-GitPush`, `-ProModsOnly` treats Git operations as a clean no-op and never modifies Core `state/published.json`, `state/prices.lock.json`, or `CHANGELOG_{SUMMER,WINTER}.md`.

- **Direct CLI invocation against an already-downloaded bundle directory (4-edition sync):**

```bash
ets2-realism publish local-sync \
  --bundle-dir release-bundle \
  --steamcmd "C:\steamcmd\steamcmd.exe" \
  --steam-username "<your_steam_username>" \
  --summer-item-id 3123456789 \
  --winter-item-id 3123456790 \
  --include-promods \
  --promods-summer-item-id 3846827813 \
  --promods-winter-item-id 3846828948 \
  --layout dir \
  --json
```

#### 4. Optional Windows Task Scheduler Automation (Unattended Friday 4-Edition Sync)

Because `publish local-sync` compares canonical SHA-256 hashes against local `state/published.json` (Core) and gitignored `state/promods_published.local.json` (ProMods), scheduled re-runs are **idempotent** and skip already-uploaded editions automatically. On `-IncludeProMods` / `sync_scope: "all"`, if the Core anomaly gate pauses (`exit 2`), **none** of the 4 editions uploads.

> **Security & Reliability Rules for Windows Task Scheduler:**
> 1. **Run strictly under your own interactive Windows user account — NEVER `NT AUTHORITY\SYSTEM`.** SteamCMD's cached session, `gh` CLI credentials, and your `<Documents>\Euro Truck Simulator 2\mod` ProMods folder live under your personal user profile; running as `SYSTEM` fails cached login and violates least privilege.
> 2. **Set "Start in" (`-WorkingDirectory`) to your SteamCMD directory** (for example `C:\steamcmd`) so SteamCMD resolves its relative `config\` cache cleanly. (`scripts/local_workshop_sync.ps1` automatically `Push-Location`s into the repository root when invoking `uv`, while `publish local-sync` passes `cwd=<steamcmd-dir>` to `steamcmd.exe`.)
> 3. **Always pass `-NoPause`** so the scheduled task exits cleanly without waiting on `Read-Host`. (Check Task Scheduler's Last Run Result: `0` = clean sync/skip, `2` = paused by Core anomaly gate, `1` = runtime/auth error — if SteamCMD's cached token expired, re-run `.\steamcmd.exe +login <user> +quit` interactively once.)

Copy-paste PowerShell registration snippet for Friday 4-edition automation (pass `-IncludeProMods -NoPause`, or set `"sync_scope": "all"` in `scripts/local_workshop_sync.local.json`; adjust the repository path, SteamCMD directory, and local Friday trigger time corresponding to ~`07:00 UTC`, 1 hour after the `06:00 UTC` CI build):

```powershell
$repoRoot    = "C:\path\to\ets2-country-realism"
$steamCmdDir = "C:\steamcmd"
$pwshCmd     = Get-Command pwsh.exe -ErrorAction SilentlyContinue
$pwshExe     = if ($pwshCmd) { $pwshCmd.Source } else { "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" }

$action = New-ScheduledTaskAction `
  -Execute $pwshExe `
  -Argument "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$repoRoot\scripts\local_workshop_sync.ps1`" -IncludeProMods -NoPause" `
  -WorkingDirectory $steamCmdDir

# Weekly Friday schedule (adjust 07:00 to your local equivalent of 07:00 UTC)
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Friday -At 7:00am

# Run explicitly under your own user account (NEVER NT AUTHORITY\SYSTEM)
$principal = New-ScheduledTaskPrincipal `
  -UserId "$env:USERDOMAIN\$env:USERNAME" `
  -LogonType Interactive `
  -RunLevel Limited

$settings = New-ScheduledTaskSettingsSet `
  -StartWhenAvailable `
  -AllowStartIfOnBatteries `
  -DontStopIfGoingOnBatteries

Register-ScheduledTask `
  -TaskName "ETS2CountryRealism-LocalWorkshopSync" `
  -Action $action `
  -Trigger $trigger `
  -Principal $principal `
  -Settings $settings `
  -Description "Zero-cloud-secret weekly 4-edition ETS2 Country Realism Steam Workshop sync via cached_login"
```

#### 5. Gitignored Local ProMods Ledger (`state/promods_published.local.json`) Isolation & Recovery

To uphold the Option C ProMods IP boundary, ProMods sync state is stored exclusively in **`state/promods_published.local.json`** (listed in `.gitignore` and strictly excluded from `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`). Public **`state/published.json`** (`schema_version: 1`) and public **`CHANGELOG_{SUMMER,WINTER}.md`** remain 100% Vanilla+DLC Core-only, and `publish local-sync` refuses `--promods-state` pointing at `state/published.json` or any filename named `published.json`.

- **Selective advancement:** Each ProMods edition (`summer` `3846827813`, `winter` `3846828948`) advances its entry in `state/promods_published.local.json` independently on confirmed `ok == true` upload (so if Summer succeeds and Winter fails, Summer is recorded and the next run uploads only Winter).
- **Inspection:** Read `state/promods_published.local.json` directly as UTF-8 JSON to verify recorded `package_version`, `payload_sha256`, `snapshot_sha256`, and canonical `packs_discovered` (never contains local filesystem paths or `.scs` filenames).
- **Recovery (corrupt file, manual upload outside CLI, or migrating to a new PC):**
  1. Delete or move the broken `state/promods_published.local.json` file (it is purely local and never tracked in Git).
  2. Run a preview first: `scripts\local_workshop_sync.cmd -ProModsOnly -DryRun`.
  3. Re-seed both ProMods editions cleanly and synchronize live Workshop state: `scripts\local_workshop_sync.cmd -ProModsOnly -Force`.
  4. Subsequent Friday and mid-week runs resume normal SHA-256 diff-gating automatically.

---

### Option 1B: Manual Bundle Download, Anomaly Gate, `SCS Workshop Uploader` (`421800`) GUI, or Step-by-Step SteamCMD CLI

#### Step 1: Download the Weekly `phase-a-release-bundle` Artifact

Open the completed Friday **Phase A Weekly Release** run in GitHub Actions (or use `gh run download`) and download the **`phase-a-release-bundle`** artifact into a local working directory (for example `release-bundle/`). It contains:

- `dist/workshop/summer/` (`versions.sii` + `universal/`)
- `dist/workshop/winter/` (`versions.sii` + `universal/`)
- `dist/fetch_summary.json`, `dist/release_summary.json`, `dist/gate_report.json`, and `dist/prices.lock.json`
- `dist/validation-summer.json` and `dist/validation-winter.json`
- `dist/changelogs/CHANGELOG_SUMMER.md` and `dist/changelogs/CHANGELOG_WINTER.md`

#### Step 2: Optionally Run the Core-vs-Extended Anomaly Gate (`publish gate`)

Before uploading, you can run the offline Core-vs-Extended anomaly gate against `dist/fetch_summary.json`, Offline SCS Validator JSON reports, and `dist/prices.lock.json`:

```bash
ets2-realism validate workshop dist/workshop/summer --json > dist/validation-summer.json
ets2-realism validate workshop dist/workshop/winter --json > dist/validation-winter.json

ets2-realism publish gate \
  --fetch-summary dist/fetch_summary.json \
  --validation-report dist/validation-summer.json \
  --validation-report dist/validation-winter.json \
  --prices-lock dist/prices.lock.json \
  --json
```

`ets2-realism publish gate` uses deterministic POSIX exit codes:

- **`0` (Allow):** Core 36 feeds, FX, circuit breakers, and Offline SCS Validator reports are all clean (benign non-Core Tier 3 staleness and extended-FX warnings are logged without blocking).
- **`2` (Blocked / Paused):** A Core 36 feed outage, Core `±25%` fuel-price jump trip, Core FX error alert, `> 6` of `36` live Core fallbacks, or any Offline SCS Validator error/warning (`00001`–`00010`, `WARN 00001`/`00002`, `ETS2R-INV-LICENSE-TAINT`) triggered — pause and inspect before uploading. Passing `--allow-core-anomalies` overrides Core fetch/price anomaly blocks **only** and never bypasses Offline SCS Validator or taint blockers.
- **`1` (Runtime / Parse / I/O Error):** Missing, BOM-prefixed, unreadable, or schema-invalid input JSON.

#### Step 3A: Upload via `SCS Workshop Uploader` (`421800`) GUI (Zero Secrets)

1. Launch **SCS Workshop Uploader** (Steam Tool AppID `421800`) logged into your Steam client.
2. Select your existing **Summer** (or **Winter**) Steam Workshop item.
3. Point **Mod Data** at the unpacked `dist/workshop/summer/` (or `dist/workshop/winter/`) folder containing `versions.sii` and `universal/`.
4. Paste the latest release summary from `dist/changelogs/CHANGELOG_SUMMER.md` (or `dist/changelogs/CHANGELOG_WINTER.md`) into the Change Note box.
5. Click **Upload** and confirm the uploader finishes cleanly with zero warnings or errors.

#### Step 3B: Upload via Step-by-Step Local SteamCMD Primitives (`steamcmd-prep` + `steamcmd-run` + `finalize-ledger`)

1. **Stage payload & generate a strict 4-key update VDF (`publish steamcmd-prep`):**
   - Defaults to `--layout dir` (`versions.sii` + `universal/`); pass `--layout zip` to pack `versions.sii` + deterministic `universal.zip`.
   - Always place `--vdf-out` strictly **outside** `--staging-dir` (so `workshop.vdf` is never uploaded inside `contentfolder` or flagged as SCS `00003`).
   - Re-runs the Offline SCS Workshop Validator against `--staging-dir`, converts `CHANGELOG_{EDITION}.md` to `<= 8,000` UTF-8 bytes of plain text, and omits `title`/`description`/`previewfile`/`visibility` so live Workshop artwork and visibility stay preserved.

```bash
ets2-realism publish steamcmd-prep \
  --edition summer \
  --publishedfileid "<YOUR_ITEM_ID>" \
  --source-dir dist/workshop/summer \
  --staging-dir /tmp/workshop-stage/summer \
  --vdf-out /tmp/workshop-vdf/summer.vdf \
  --changelog dist/changelogs/CHANGELOG_SUMMER.md \
  --layout dir \
  --json
```

2. **Execute sanitized upload (`publish steamcmd-run`):**
   - Credentials are read **strictly from environment variables** (`STEAM_USERNAME` alone for `--auth-mode cached_login`; `STEAM_USERNAME` + `STEAM_PASSWORD` + `STEAM_SHARED_SECRET` for `--auth-mode totp`; or `STEAM_USERNAME` + `STEAM_CONFIG_VDF` for `--auth-mode config_vdf`) — never passed on CLI argv.
   - Runs `steamcmd +quit` self-update internally before minting any 30-second TOTP code, executes via a `0600` shredded `+runscript`, scrubs credentials/tokens from output, and writes a sanitized `SteamCmdPublishReceipt` JSON on both pass and fail.

```powershell
# PowerShell example (local workstation, passwordless cached_login)
$env:STEAM_USERNAME = "<steam_account>"

ets2-realism publish steamcmd-run `
  --steamcmd "<PATH_TO_STEAMCMD>\steamcmd.exe" `
  --vdf "$env:TEMP\workshop-vdf\summer.vdf" `
  --edition summer `
  --publishedfileid "<YOUR_ITEM_ID>" `
  --auth-mode cached_login `
  --layout dir `
  --release-summary dist\release_summary.json `
  --receipt-out dist\receipts\summer-receipt.json
```

3. **Selectively finalize `state/published.json` (`publish finalize-ledger`):**
   - Advances `state/published.json` and promotes candidate `CHANGELOG_{EDITION}.md` **strictly for editions whose receipt has `ok == true`**, leaving any failed or skipped edition at its prior ledger state for safe idempotent partial-publish recovery:

```bash
ets2-realism publish finalize-ledger \
  --state state/published.json \
  --release-summary dist/release_summary.json \
  --receipt dist/receipts/summer-receipt.json \
  --receipt dist/receipts/winter-receipt.json \
  --changelogs-in-dir dist/changelogs \
  --changelogs-out-dir . \
  --write-state \
  --json
```

---

## 2. Opt-In Cloud Phase B Production Cutover (`phase-a-release.yml`)

Phase 14 upgrades `.github/workflows/phase-a-release.yml` into a secret-isolated 4-job Friday `06:00 UTC` release pipeline (`build-and-validate` -> `publish-workshop-summer` -> `publish-workshop-winter` -> `finalize-release`) that remains **strictly opt-in by default**:

- **Default (Opt-In Off — `vars.ENABLE_CLOUD_PHASE_B` unset or `!= 'true'`):** `publish-workshop-summer` and `publish-workshop-winter` never activate, zero Steam environments or secrets are touched, primary account `76561198446171414` remains completely isolated from the cloud, and `finalize-release` publishes rolling `snapshots-latest`, promotes Phase A candidate state (`--phase-a-handoff`) when `publish gate` passes, and upserts the persistent **`release/phase-a-weekly`** PR (plus a deduplicated **`workshop-publish-alert`** issue if the gate blocked).
- **Opt-In Enabled (`vars.ENABLE_CLOUD_PHASE_B == 'true'`):** Intended strictly for maintainers/contributors operating a **dedicated** unrestricted `$5+` Steam publisher account (never primary account `76561198446171414`):
  1. **Job 1 (`build-and-validate`):** Read-only (`contents: read`, `persist-credentials: false`, zero Steam secrets), runs offline quality gates, `fetch`, read-only `publish release` (no `--write-state`), `validate workshop`, `validate local`, `audit taint`, `registry snapshot-verify`, and `publish gate`, uploading `phase-a-release-bundle` strictly under `dist/`.
  2. **Jobs 2 & 3 (`publish-workshop-summer` -> `publish-workshop-winter`):** Sequentially chained via `!cancelled()` so concurrent Steam sessions never overlap while a Summer failure never skips Winter; isolated inside GitHub Environments **`workshop-summer`** and **`workshop-winter`** with `persist-credentials: false` and step-scoped secrets (`STEAM_ITEM_ID`, `STEAM_USERNAME`, `STEAM_PASSWORD`, `STEAM_SHARED_SECRET`, `STEAM_CONFIG_VDF`), uploading only sanitized `workshop-receipt-{summer,winter}` artifacts.
  3. **Job 4 (`finalize-release`):** Secret-free (`contents: write`, `pull-requests: write`, `issues: write`), gathers `0`, `1`, or `2` receipts (`pattern: workshop-receipt-*`, `merge-multiple: true`), updates `snapshots-latest` when the gate passes, runs `publish finalize-ledger --write-state` strictly when `GATE_ALLOWED == 'true'` (advancing **only** confirmed `ok == true` editions in Cloud Phase B so failed editions stay at their prior ledger state for idempotent retry), upserts the persistent `release/phase-a-weekly` PR via native `gh pr --body-file`, and upserts/auto-closes a single deduplicated **`workshop-publish-alert`** issue via native `gh issue`.

### Repository Variables & GitHub Environments (Only If Enabling Cloud Phase B)

| Scope | Name | Values / Notes |
| --- | --- | --- |
| Repository Variable | `vars.ENABLE_CLOUD_PHASE_B` | Set to `'true'` to enable Cloud Phase B publishing jobs; leave unset (default) to stay local-only. |
| Repository Variable | `vars.STEAM_AUTH_MODE` | `'totp'` *(default)* or `'config_vdf'`. |
| Repository Variable | `vars.WORKSHOP_LAYOUT` | `'dir'` *(default, matches `421800`)* or `'zip'`. |
| Environment `workshop-summer` | `STEAM_ITEM_ID` + publisher credentials | Positive numeric Summer `PublishedFileID` + dedicated publisher account `STEAM_USERNAME` and (`STEAM_PASSWORD` + `STEAM_SHARED_SECRET`) or `STEAM_CONFIG_VDF`. **Configure deployment branch policy to `master` only** (defense in depth alongside the workflow's `schedule \|\| refs/heads/master` guard). |
| Environment `workshop-winter` | `STEAM_ITEM_ID` + publisher credentials | Positive numeric Winter `PublishedFileID` + dedicated publisher account credentials. **Configure deployment branch policy to `master` only.** |

### Safe Manual `workflow_dispatch` Controls (`phase-a-release.yml`)

| Input | Type / Choices | Default | Behavior |
| --- | --- | --- | --- |
| `dry_run` | boolean | `true` | Scheduled Friday runs normalize `dry_run` to `false`. When `true` on manual dispatch, runs `build-and-validate`, `publish gate`, and `steamcmd-prep` preview (when `ENABLE_CLOUD_PHASE_B == 'true'` and `STEAM_ITEM_ID` is set) without invoking SteamCMD upload, mutating live Workshop items, updating `snapshots-latest`, editing `release/phase-a-weekly`, or touching `workshop-publish-alert`. |
| `target_edition` | `all` \| `summer` \| `winter` | `all` | Selects which edition(s) execute in Cloud Phase B (`all` runs `summer` then `winter`). |
| `force_publish_override` | boolean | `false` | Bypasses hash no-op skipping and Core fetch/price anomaly gate blocks (`publish gate --allow-core-anomalies`) **ONLY**. **Never** bypasses Offline SCS Workshop Validator errors/warnings (`00001`–`00010`, `WARN 00001`/`00002`) or `ETS2R-INV-LICENSE-TAINT`. |

---

## 3. Optional Cloud Hidden-Item Spike Setup (`workshop-sandbox`)

`.github/workflows/workshop-spike.yml` is retained **intact and dormant** (daily cron stays commented out, `workflow_dispatch` only, read-only permissions, zero Git writes) as a safe pre-cutover sandbox for contributors or future dedicated publisher-account verification.

It enforces a strict 2-job secret boundary:
- **Job 1 (`build-and-validate`):** Zero Steam secrets, zero `environment:`, read-only `persist-credentials: false`, compiles and validates the selected Core edition (`validate workshop` + `audit taint`), and uploads `workshop-spike-payload`.
- **Job 2 (`publish-sandbox`):** Runs strictly inside `environment: workshop-sandbox`, downloads the artifact, re-runs `validate workshop` + `audit taint`, installs Valve native `steamcmd_linux.tar.gz` (`lib32gcc-s1`), runs `publish steamcmd-prep` and `publish steamcmd-run`, renders a sanitized step summary (`publish format-summary --mode receipt-summary`), and uploads **only** `dist/receipts/workshop-spike-receipt.json`.

### Step 1: Create a Separate Hidden (`visibility: 2`) Test Workshop Item

Create a brand-new, separate **Hidden** (`visibility: 2`) Steam Workshop test item for ETS2 (`AppID 227300`) — strictly separate from all live Workshop items on account `76561198446171414`. Record its positive numeric `PublishedFileID`.

### Step 2: Create GitHub Environment `workshop-sandbox` and Add Secrets

In repository **Settings -> Environments**, create **`workshop-sandbox`** and configure:

| Secret | Required For | Notes |
| --- | --- | --- |
| `STEAM_SANDBOX_ITEM_ID` | All runs | Positive numeric `PublishedFileID` of the separate hidden (`visibility: 2`) test item. Workflow fails fast if empty. |
| `STEAM_USERNAME` | All runs | Steam account name for the hidden test item publisher (never primary account `76561198446171414`). |
| `STEAM_PASSWORD` | `totp` *(primary)* | Password for a dedicated unrestricted `$5+` Steam publisher account. |
| `STEAM_SHARED_SECRET` | `totp` *(primary)* | Base64 Steam Guard TOTP shared secret; 5-char code is minted post-bootstrap inside `steamcmd-run` and masked via `::add-mask::`. |
| `STEAM_CONFIG_VDF` | `config_vdf` *(fallback)* | Base64-encoded cached `config.vdf` (`ConnectCache`), decoded into an isolated `0700` temp `HOME` (`0600` file permissions) and zero-overwritten/deleted in `finally:`. |

### Step 3: Trigger Manual Dispatch & Optional Multi-Day Cron

1. Open **Actions -> Workshop Hidden-Item Verification Spike -> Run workflow** and select:
   - `edition`: `summer` or `winter` (default: `summer`)
   - `layout`: `dir` or `zip` (default: `dir`)
   - `auth_mode`: `totp` or `config_vdf` (default: `totp`)
2. **Day-1 Empirical Linux SteamCMD Stdout Confirmation:** On the first green run, inspect the **GitHub Step Summary** and download the sanitized **`workshop-spike-receipt`** artifact (`dist/receipts/workshop-spike-receipt.json`). Confirm `ok: true`, `bootstrap_exit_code: 0`, `exit_code: 0`, `success_confirmed: true` (Valve Linux `steamcmd_linux.tar.gz` emitted `Committing update...Success.`), and `publishedfileid_confirmed: true` (exact target ID echoed in non-command stdout and preserved in post-run VDF), with zero secrets or raw tokens in `diagnostics`.
3. **Optional 2-3 Day Scheduled Run:** To prove zero headless auth token rot across consecutive days on rotating `ubuntu-latest` runners, temporarily uncomment `# schedule:` and `#   - cron: "0 9 * * *"` in `.github/workflows/workshop-spike.yml` for `>= 2-3` consecutive days, verify consecutive green `workshop-spike-receipt` artifacts, and **re-comment** the `schedule:` block once the spike concludes.

---

## 4. ETS2 `1.62+` Runtime & `SCS Workshop Uploader` (`421800`) Re-Adoption Checklist

After at least one successful hidden-item upload (`ok: true`), perform these workstation verification checks before flipping `vars.ENABLE_CLOUD_PHASE_B = 'true'`:

1. **Confirm Workshop Metadata Preservation:**
   - Open the hidden (`visibility: 2`) test item page on Steam Community.
   - Verify the item's **title**, **description**, **preview artwork**, and **visibility (`Hidden` / `visibility: 2`)** were preserved untouched by the strict 4-key update VDF, while the **Change Notes** updated cleanly to plain text (`<= 8,000` bytes).
2. **Verify Clean ETS2 `1.62+` Loading (`game.log.txt`):**
   - Subscribe to the hidden (`visibility: 2`) test item in Steam and let Steam download it.
   - Launch **Euro Truck Simulator 2 (`1.62+`)**, enable ONLY the hidden test item in Mod Manager, and load into the truck cabin.
   - Open your ETS2 `game.log.txt`:
     - **Windows:** `<Documents>\Euro Truck Simulator 2\game.log.txt`
     - **Linux:** `~/.local/share/Euro Truck Simulator 2/game.log.txt` (or `$XDG_DATA_HOME/Euro Truck Simulator 2/game.log.txt`, or Proton `compatdata/227300` Documents)
     - **macOS:** `~/Library/Application Support/Euro Truck Simulator 2/game.log.txt`
   - Confirm **`0` `[unit]` errors** and **`0` `[mods]` errors** for the mounted hidden Workshop package.
3. **Verify `SCS Workshop Uploader` (`421800`) Re-Adoption (Backup `mod_items_data.sii` First!):**

> **Important:** **Back up `<Documents>\SCS Workshop Uploader\mod_items_data.sii` BEFORE clearing or moving it** (for example, copy it to `<Documents>\SCS Workshop Uploader\mod_items_data.sii.bak`). Clearing `mod_items_data.sii` without a backup can lose local item-to-folder mappings for existing live Workshop items on account `76561198446171414`.

   - Close **SCS Workshop Uploader** (`421800`).
   - **Back up** `<Documents>\SCS Workshop Uploader\mod_items_data.sii` to `mod_items_data.sii.bak` in a safe folder.
   - Temporarily move or clear `<Documents>\SCS Workshop Uploader\mod_items_data.sii`.
   - Launch **SCS Workshop Uploader** (`421800`) and confirm it re-adopts the hidden test Workshop item cleanly (recognizing the existing item ID and allowing updates without creating a duplicate Workshop item).
   - Close **SCS Workshop Uploader** (`421800`) and **restore** your `mod_items_data.sii.bak` backup back to `<Documents>\SCS Workshop Uploader\mod_items_data.sii`.

---

## 5. Cloud Phase B Activation Gate Criteria

Per Phase 13/14 design decisions, staying on the zero-cloud-secret local Friday workflow in Section 1 (`ets2-realism publish local-sync` + optional Windows Task Scheduler or `SCS Workshop Uploader` `421800`) is the primary, zero-risk operating mode with `vars.ENABLE_CLOUD_PHASE_B` left unset.

Before flipping `vars.ENABLE_CLOUD_PHASE_B = 'true'` for a dedicated cloud publisher account, verify all 4 empirical spike criteria pass against `workshop-sandbox`:

1. **Multi-Day Auth Durability:** `>= 2-3` consecutive days of green `workshop-spike.yml` runs on `ubuntu-latest` with zero auth token rot, zero secret leakage in logs/artifacts, and verified `workshop-spike-receipt.json` (`ok: true`, `success_confirmed: true`, `publishedfileid_confirmed: true`).
2. **Metadata Preservation:** Confirmed live Steam Community title, description, preview image, and `visibility: 2` remained unchanged across strict 4-key update VDF uploads.
3. **Clean ETS2 `1.62+` Runtime Loading:** Subscribed hidden test item loaded in ETS2 `1.62+` with `0` `[unit]` and `0` `[mods]` errors in `game.log.txt`.
4. **Safe `421800` GUI Re-Adoption:** Confirmed `SCS Workshop Uploader` (`421800`) re-adopted the hidden item cleanly after backing up and temporarily clearing `mod_items_data.sii` (followed by restoring the backup).
