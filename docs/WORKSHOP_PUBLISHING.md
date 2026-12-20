<!-- generated-by: gsd-doc-writer -->
# ETS2 Country Realism — Steam Workshop Publishing Runbook

This runbook documents how to publish **ETS2 Country Realism** Core editions (**Summer** and **Winter**) to Steam Workshop (`AppID 227300`), starting with the recommended zero-secret local Friday workflow and followed by the optional isolated `workshop-sandbox` cloud verification spike.

| Publishing Mode | Cloud Secrets Required? | Tooling | Best For |
| --- | --- | --- | --- |
| **A. Local `SCS Workshop Uploader` (`421800`) GUI** *(Recommended Default)* | **None** | Steam `SCS Workshop Uploader` (`421800`) + weekly `phase-a-release-bundle` | Effortless, zero-risk Friday uploads on your own PC — zero rotating runner IPs, zero second `$5+` Steam account |
| **B. Local SteamCMD CLI (`ets2-realism publish`)** | **None** | Local `steamcmd` + `ets2-realism publish` (`gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`) | Scripted local updates using strict 4-key VDFs and selective per-edition ledger recovery without cloud secrets |
| **C. Optional Cloud `workshop-sandbox` Spike** | Optional (`workshop-sandbox` environment only) | `.github/workflows/workshop-spike.yml` + Valve native `steamcmd_linux.tar.gz` | Maintainer-gated multi-day (`>= 2-3` days) empirical verification against a separate `visibility: 2` hidden test item prior to Phase 14 |

> **Important:** **NEVER** test against, overwrite, or delete existing live Steam Workshop items on the maintainer's main Steam account (`76561198446171414`). All Phase 13 cloud spike runs MUST target a separate hidden (`visibility: 2`) test Workshop item ID stored only in `workshop-sandbox`, and `.github/workflows/phase-a-release.yml` remains completely untouched throughout Phase 13.

*(The CLI examples below invoke standalone `ets2-realism`; from a source checkout, prefix commands with `uv run --offline ets2-realism ...`.)*

---

## 1. Easy Local Friday Upload (Zero Cloud Secrets)

Phase A runs automatically every Friday at `06:00 UTC` via `.github/workflows/phase-a-release.yml`, compiling, validating, and bundling both Core editions with zero Steam credentials in GitHub Actions.

### Step 1: Download the Weekly `phase-a-release-bundle` Artifact

Open the completed Friday **Phase A Weekly Release** run in GitHub Actions (or use `gh run download`) and download the **`phase-a-release-bundle`** artifact into a local working directory (for example `release-bundle/`). It contains:

- `dist/workshop/summer/` (`versions.sii` + `universal/`)
- `dist/workshop/winter/` (`versions.sii` + `universal/`)
- `dist/fetch_summary.json` and `dist/release_summary.json`
- `CHANGELOG_SUMMER.md` and `CHANGELOG_WINTER.md`

### Step 2: Optionally Run the Core-vs-Extended Anomaly Gate (`publish gate`)

Before uploading, you can run the offline Core-vs-Extended anomaly gate against `dist/fetch_summary.json`, Offline SCS Validator JSON reports, and `state/prices.lock.json`:

```bash
ets2-realism validate workshop dist/workshop/summer --json > dist/validation-summer.json
ets2-realism validate workshop dist/workshop/winter --json > dist/validation-winter.json

ets2-realism publish gate \
  --fetch-summary dist/fetch_summary.json \
  --validation-report dist/validation-summer.json \
  --validation-report dist/validation-winter.json \
  --prices-lock state/prices.lock.json \
  --json
```

`ets2-realism publish gate` uses deterministic POSIX exit codes:

- **`0` (Allow):** Core 36 feeds, FX, circuit breakers, and Offline SCS Validator reports are all clean (benign non-Core Tier 3 staleness and extended-FX warnings are logged without blocking).
- **`2` (Blocked / Paused):** A Core 36 feed outage, Core `±25%` fuel-price jump trip, Core FX error alert, `> 6` of `36` live Core fallbacks, or any Offline SCS Validator error/warning (`00001`–`00010`, `WARN 00001`/`00002`, `ETS2R-INV-LICENSE-TAINT`) triggered — pause and inspect before uploading.
- **`1` (Runtime / Parse / I/O Error):** Missing, BOM-prefixed, unreadable, or schema-invalid input JSON.

### Step 3A: Upload via `SCS Workshop Uploader` (`421800`) GUI (Zero Secrets, Recommended)

1. Launch **SCS Workshop Uploader** (Steam Tool AppID `421800`) logged into your Steam client.
2. Select your existing **Summer** (or **Winter**) Steam Workshop item.
3. Point **Mod Data** at the unpacked `dist/workshop/summer/` (or `dist/workshop/winter/`) folder containing `versions.sii` and `universal/`.
4. Paste the latest release summary from `CHANGELOG_SUMMER.md` (or `CHANGELOG_WINTER.md`) into the Change Note box.
5. Click **Upload** and confirm the uploader finishes cleanly with zero warnings or errors.

### Step 3B: Upload via Local SteamCMD CLI (`steamcmd-prep` + `steamcmd-run` + `finalize-ledger`)

If you prefer a reproducible local CLI upload without storing any secrets in GitHub:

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
  --changelog CHANGELOG_SUMMER.md \
  --layout dir \
  --json
```

2. **Execute sanitized upload (`publish steamcmd-run`):**
   - Credentials are read **strictly from environment variables** (`STEAM_USERNAME` plus `STEAM_PASSWORD` + `STEAM_SHARED_SECRET` for `--auth-mode totp`, or `STEAM_CONFIG_VDF` for `--auth-mode config_vdf`) — never passed on CLI argv.
   - Runs `steamcmd +quit` self-update internally before minting any 30-second TOTP code, executes via a `0600` shredded `+runscript`, scrubs credentials/tokens from output, and writes a sanitized `SteamCmdPublishReceipt` JSON on both pass and fail.

```powershell
# PowerShell example (local workstation, zero cloud secrets)
$env:STEAM_USERNAME = "<steam_account>"
$env:STEAM_PASSWORD = "<steam_password>"
$env:STEAM_SHARED_SECRET = "<base64_shared_secret>"

ets2-realism publish steamcmd-run `
  --steamcmd "<PATH_TO_STEAMCMD>\steamcmd.exe" `
  --vdf "$env:TEMP\workshop-vdf\summer.vdf" `
  --edition summer `
  --publishedfileid "<YOUR_ITEM_ID>" `
  --auth-mode totp `
  --layout dir `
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

## 2. Optional Cloud Hidden-Item Spike Setup (`workshop-sandbox`)

`.github/workflows/workshop-spike.yml` is **dormant by default**: only manual `workflow_dispatch` is active while its daily `schedule` cron stays commented out, so zero failed scheduled runs or alert emails occur while `workshop-sandbox` is unconfigured.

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
| `STEAM_USERNAME` | All runs | Steam account name for the hidden test item publisher. |
| `STEAM_PASSWORD` | `totp` *(primary)* | Password for a dedicated unrestricted `$5+` Steam publisher account. |
| `STEAM_SHARED_SECRET` | `totp` *(primary)* | Base64 Steam Guard TOTP shared secret; 5-char code is minted post-bootstrap inside `steamcmd-run` and masked via `::add-mask::`. |
| `STEAM_CONFIG_VDF` | `config_vdf` *(fallback)* | Base64-encoded cached `config.vdf` (`ConnectCache`), decoded into an isolated `0700` temp `HOME` (`0600` file permissions) and zero-overwritten/deleted in `finally:`. Useful for testing without disabling the official Steam Mobile App. |

### Step 3: Trigger Manual Dispatch & Optional Multi-Day Cron

1. Open **Actions -> Workshop Hidden-Item Verification Spike -> Run workflow** and select:
   - `edition`: `summer` or `winter` (default: `summer`)
   - `layout`: `dir` or `zip` (default: `dir`)
   - `auth_mode`: `totp` or `config_vdf` (default: `totp`)
2. **Day-1 Empirical Linux SteamCMD Stdout Confirmation:** On the first green run, inspect the **GitHub Step Summary** and download the sanitized **`workshop-spike-receipt`** artifact (`dist/receipts/workshop-spike-receipt.json`). Confirm `ok: true`, `bootstrap_exit_code: 0`, `exit_code: 0`, `success_confirmed: true` (Valve Linux `steamcmd_linux.tar.gz` emitted `Committing update...Success.`), and `publishedfileid_confirmed: true` (exact target ID echoed in non-command stdout and preserved in post-run VDF), with zero secrets or raw tokens in `diagnostics`.
3. **Optional 2-3 Day Scheduled Run:** To prove zero headless auth token rot across consecutive days on rotating `ubuntu-latest` runners, temporarily uncomment `# schedule:` and `#   - cron: "0 9 * * *"` in `.github/workflows/workshop-spike.yml` for `>= 2-3` consecutive days, verify consecutive green `workshop-spike-receipt` artifacts, and **re-comment** the `schedule:` block once the spike concludes.

---

## 3. ETS2 `1.62+` Runtime & `SCS Workshop Uploader` (`421800`) Re-Adoption Checklist

After at least one successful hidden-item upload (`ok: true`), perform these workstation verification checks before considering Phase 14 live cutover:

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

## 4. Phase 14 Live Cutover Gate Criteria

Per Phase 13 planning decisions (`D-12`), executing the cloud `workshop-sandbox` spike is **maintainer-gated and optional**. Staying on the zero-secret local Friday workflow in Section 1 is a first-class, fully supported operating mode with zero risk to live Workshop items.

Before Phase 14 (`PUB-06` / `PUB-07`) modifies `.github/workflows/phase-a-release.yml` for automated live Friday publishing, **all 4 empirical spike gate criteria** must either be marked **PASS** or explicitly bypassed via a maintainer decision to remain local-only:

1. **Multi-Day Auth Durability:** `>= 2-3` consecutive days of green `workshop-spike.yml` runs on `ubuntu-latest` with zero auth token rot, zero secret leakage in logs/artifacts, and verified `workshop-spike-receipt.json` (`ok: true`, `success_confirmed: true`, `publishedfileid_confirmed: true`).
2. **Metadata Preservation:** Confirmed live Steam Community title, description, preview image, and `visibility: 2` remained unchanged across strict 4-key update VDF uploads.
3. **Clean ETS2 `1.62+` Runtime Loading:** Subscribed hidden test item loaded in ETS2 `1.62+` with `0` `[unit]` and `0` `[mods]` errors in `game.log.txt`.
4. **Safe `421800` GUI Re-Adoption:** Confirmed `SCS Workshop Uploader` (`421800`) re-adopted the hidden item cleanly after backing up and temporarily clearing `mod_items_data.sii` (followed by restoring the backup).
