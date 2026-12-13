# Stack Research — ETS2 Country Realism v2.0

**Domain:** Automated SteamCMD Workshop Publishing (CI/CD), Statutory Coach Speed-Limit Auditing, and ETS2 Game-Patch Baseline Drift Detection
**Researched:** 2026-12-13
**Confidence:** HIGH

> **Scope Note:** This document covers **ONLY** stack additions, CI/CD mechanisms, and tooling changes required for the **v2.0 milestone** (`PUB-V2-01`, `PUB-V2-02`, `COACH-V2`, `PATCH-V2`). The validated v1.0/v1.1 foundation (`Python 3.12+`, `uv`, `hatchling`, `httpx`, `openpyxl`, `pillow`, `pydantic>=2.14,<3`, `tzdata`, `pytest`, `coverage` `sysmon`, `ruff`, `basedpyright` strict, pure-Python HashFS v1/v2 VFS, surgical SII engine, Offline SCS Workshop Validator, 40-char SHA-pinned GitHub Actions, AST DAG walls, and 3-header `uv.lock` GPL-free gate) remains unchanged and is not re-researched here.

## Executive Verdict

**Add ZERO new PyPI runtime or dev dependencies for v2.0.** Every new v2.0 capability should be built on **Python 3.12 stdlib + existing Pydantic v2** plus **native Valve SteamCMD (`steamcmd_linux.tar.gz`)** installed directly on `ubuntu-latest` runners and orchestrated by first-party `ets2-realism` CLI subcommands (`publish workshop`, `publish check-anomalies`, `baseline diff`, `baseline refresh`).

Specifically:
1. **Phase B Workshop Publishing (`PUB-V2-01` / `PUB-V2-02`):** Do **not** adopt third-party SteamCMD GitHub Actions (`m00nl1ght-dev/steam-workshop-deploy`, `buildalon/setup-steamcmd`, `CyberAndrii/steam-totp`) or Dockerized SteamCMD. Two real high-severity advisories hit third-party SteamCMD Actions (`GHSA-c5qx-p38x-qf5w` CVSS 8.7 in July 2025 leaked `config.vdf` tokens to public job logs; `GHSA-x6gv-2rvh-qmp6` leaked `.git/` into Workshop items), and `game-ci/steam-deploy` itself migrated off Docker (PR #98) due to a 32-bit SteamCMD Docker seccomp failure on Ubuntu 26.04. Instead, install Valve's official `steamcmd_linux.tar.gz` natively on `ubuntu-latest` (`lib32gcc-s1`), pass artifacts between isolated jobs via official `actions/download-artifact` (v4, 40-char SHA-pinned), scope credentials with **GitHub Environments**, and drive `+workshop_build_item` from a strictly typed, log-sanitizing Python stdlib module inside `src/ets2_realism/publish/`.
2. **Coach (`bus`) Speed Limits Audit (`COACH-V2`):** Zero stack additions needed. `CountryLawRecord`, `sii/speed_limits.py`, `package/synthesize.py`, `merge/compose.py`, and `audit/osm_speeds.py` (`_VEHICLE_ORDER = ("car", "truck", "bus")`) already support the `bus` class end-to-end.
3. **ETS2 Baseline Drift Detector & Refresh (`PATCH-V2`):** Zero stack additions needed. Implement domain-semantic diffing directly on the existing frozen Pydantic v2 `BaselineBundle` models (`src/ets2_realism/baseline/models.py`) plus stdlib `json`/`tempfile`/`shutil` for atomic `baseline refresh`.

---

## Recommended Stack

### Core Technologies (v2.0 Additions & Integration)

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| **Valve SteamCMD (Linux native tarball)** | Official rolling (`steamcmd_linux.tar.gz`) + `lib32gcc-s1` | Headless `+workshop_build_item` uploads to ETS2 Workshop (`appid 227300`) | First-party Valve binary fetched directly from Valve CDN (`steamcdn-a.akamaihd.net` / `client-update.steamstatic.com`). Avoids Ubuntu `multiverse` EULA `debconf` prompts, avoids Docker seccomp failures on newer Ubuntu kernels (Ubuntu 26.04+), keeps a single deterministic `config/config.vdf` root under `$RUNNER_TEMP/steamcmd`, and removes third-party Action supply-chain exposure. |
| **SteamCMD `config.vdf` Cached Session Auth** *(primary)* | Valve SteamCMD `ConnectCache` | Non-interactive headless Steam Guard auth on ephemeral `ubuntu-latest` runners | Standard 2025–2026 CI auth mechanism that works with **both** Steam Guard Email and Steam Guard Mobile Authenticator without needing to extract a mobile `shared_secret`. Generated once locally (`steamcmd +login <user> <pass> +quit` + verify `+login <user> +quit`), Base64-encoded into a GitHub Environment secret (`STEAM_CONFIG_VDF`), and decoded with `0600` permissions strictly during the publish step. Cross-OS compatible (Windows-generated `config.vdf` works on Linux `steamcmd`). |
| **Native Python Steam Guard TOTP** *(optional secondary mode)* | Python 3.12 stdlib (`hmac`, `hashlib`, `base64`, `struct`, `time`) | Optional zero-expiry fallback if using a dedicated Steam account with an extracted `shared_secret` | ~20 lines of pure stdlib implementing Steam's custom 5-char alphanumeric TOTP (`HMAC-SHA1` + 26-char charset `23456789BCDFGHJKMNPQRTVWXY`). Unlike `config.vdf`, TOTP never expires due to IP drift, and implementing it in stdlib eliminates `CyberAndrii/steam-totp` and `pyotp` (which does not natively emit Steam's 5-char alphabet anyway). |
| **GitHub Actions `actions/download-artifact`** | `v4` *(pin exact 40-char commit SHA at implementation)* | Pass validated `dist/workshop/{summer,winter}` bundles from `build-and-gate` to isolated `publish-summer` / `publish-winter` jobs | Required companion to the repo's already-pinned `actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02` (`v4`). Keeps `STEAM_*` secrets completely absent from the build/fetch/test job and satisfies `tests/test_publish_workflow.py` 40-char SHA pinning rules. |
| **GitHub Environments** | GitHub native (`workshop-hidden-spike`, `workshop-live-summer`, `workshop-live-winter`) | Secret isolation, branch protection (`master` only), and optional manual approval gates | Prevents PRs, forks, or the `build-and-gate` job from ever accessing `STEAM_CONFIG_VDF` / `STEAM_USERNAME` / live Workshop IDs. Allows separate credentials/item IDs for the `PUB-V2-02` hidden-item spike vs live Summer/Winter publishing. |
| **GitHub CLI (`gh`)** | Pre-installed on `ubuntu-latest` | Deduplicated anomaly/auth-expiry alert issues (`gh issue`) + existing fallback Release PR (`gh pr`) and `snapshots-latest` (`gh release`) | Already proven in `.github/workflows/phase-a-release.yml` with zero extra Actions. Adding `issues: write` exclusively on the fallback/alert job enables automatic anomaly & auth-rot issue alerts when Phase B pauses. |

### Supporting Libraries (Python Runtime & Dev)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| **Python 3.12 Standard Library** (`subprocess`, `hmac`, `hashlib`, `base64`, `struct`, `time`, `re`, `tempfile`, `shutil`, `difflib`, `json`, `pathlib`) | Python `>=3.12` (PSF-2.0) | VDF serialization (`publish/vdf.py`), Steam Guard 5-char TOTP (`publish/totp.py`), sanitized SteamCMD runner (`publish/steamcmd.py`), anomaly gate (`publish/anomaly.py`), atomic baseline refresh (`baseline/refresh.py`) | Always — replaces `vdf`, `pyotp`, `deepdiff`, and third-party shell wrappers with zero-dependency, strictly typed (`basedpyright`), 100% offline-testable modules that pass the `publish/` AST DAG wall and 3-header `uv.lock` GPL-free gate. |
| **Pydantic** *(already installed)* | `>=2.14,<3` (MIT) | Structured anomaly reports, SteamCMD publish result models, and domain-semantic `BaselineDiffReport` models | Already in `pyproject.toml`; provides deterministic JSON serialization, strict schema validation, and clean diffing over existing frozen `BaselineBundle` models (`countries`, `speed_limits`, `fuel_boards`, `locales`, `manifest`). |
| **Existing `ets2_realism` packages** (`vfs`, `sii`, `baseline`, `validate`, `package`, `audit`, `paths`) | In-repo `1.1.0+` (MIT) | Baseline extraction/diffing (`PATCH-V2`), Offline SCS Workshop validation before SteamCMD upload (`PUB-V2-01`), Coach `bus` OSM drift auditing (`COACH-V2`) | Reuse directly; observe existing AST DAG walls (`publish/` must never import `httpx`, `openpyxl`, `fetch`, `merge`, or `audit`; only `cli/audit_cmd.py` may import `audit/`). |

### Development & Verification Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| **Local SteamCMD (Windows or Linux/WSL)** | One-time `config.vdf` generation for `STEAM_CONFIG_VDF` secret & local hidden-item smoke tests | Run `steamcmd +login <user> <pass> +quit`, complete Steam Guard, verify `steamcmd +login <user> +quit` succeeds without prompt, Base64-encode `config/config.vdf` without line breaks. Never reuse that local SteamCMD profile interactively after uploading to CI (re-logging in locally can invalidate the CI token). |
| **SCS Workshop Uploader (Steam Tool)** | Initial creation of the hidden spike item (`PUB-V2-02`) and re-adoption verification | Required in `PUB-V2-02` to confirm that after `steamcmd +workshop_build_item` updates an existing ETS2 Workshop item, SCS Workshop Uploader still opens, recognizes tags/metadata, and can re-upload the same `publishedfileid` cleanly. |
| **ETS2 `1.62+` local install + `game.log.txt`** | End-to-end verification of SteamCMD-published hidden Workshop item & local `baseline diff`/`refresh` testing | Confirm zero `[unit]`/`[mods]` errors when subscribing to the SteamCMD-updated hidden item; run `ets2-realism baseline diff` against local `def.scs` / `locale.scs` / `version.scs` / `dlc_*.scs`. |
| **Existing `pytest` + `ruff` + `basedpyright` + `coverage (sysmon)`** | Unit testing mocked `steamcmd` subprocess, log redaction, VDF escaping, TOTP vectors, anomaly gates, Coach speed laws, and baseline diff/refresh | Keep `--cov-fail-under=85` and `tests/test_publish_workflow.py` security invariants (40-char SHA pins, zero `${{ }}` in `run:`, zero inline Python, UTF-8 no-BOM LF) enforced on all new v2.0 workflows and modules. |

---

## Installation

### Python Dependencies (Unchanged — Zero Additions)

```bash
# No pyproject.toml or uv.lock dependency additions are required for v2.0.
uv sync --locked
```

### CI Runner SteamCMD Bootstrap (`ubuntu-latest` / Ubuntu 24.04 Noble)

Install 32-bit runtime dependencies and Valve's official SteamCMD tarball directly in the isolated publish job (`publish-summer` / `publish-winter`), inside `$RUNNER_TEMP/steamcmd`:

```bash
sudo dpkg --add-architecture i386
sudo apt-get update -qq
sudo apt-get install -y --no-install-recommends lib32gcc-s1 ca-certificates curl tar
mkdir -p "$RUNNER_TEMP/steamcmd"
curl -fsSL "https://steamcdn-a.akamaihd.net/client/installer/steamcmd_linux.tar.gz" \
  | tar -xz -C "$RUNNER_TEMP/steamcmd"
```

*(Bootstrap note: invoke via `$RUNNER_TEMP/steamcmd/steamcmd.sh` from `ets2-realism publish workshop --steamcmd-bin "$RUNNER_TEMP/steamcmd/steamcmd.sh"`, which runs SteamCMD's self-update once if needed, stages `config/config.vdf` with `0600` permissions in both `$RUNNER_TEMP/steamcmd/config/config.vdf` and `~/.local/share/Steam/config/config.vdf` + `~/Steam/config/config.vdf`, executes `+workshop_build_item`, sanitizes output, and shreds `config.vdf` in a `finally:` block.)*

### Local Maintainer One-Time `config.vdf` Generation

```powershell
# Windows (dedicated CI-only SteamCMD directory — do NOT reuse for interactive logins)
.\steamcmd.exe +login <steam_username> <steam_password> +quit
# Complete Steam Guard prompt, then verify cached session succeeds with zero prompt:
.\steamcmd.exe +login <steam_username> +quit
# Encode cleanly without line breaks for GitHub Environment Secret STEAM_CONFIG_VDF:
[Convert]::ToBase64String([IO.File]::ReadAllBytes(".\config\config.vdf")) | Set-Clipboard
```

```bash
# Linux / macOS / WSL
./steamcmd.sh +login <steam_username> <steam_password> +quit
./steamcmd.sh +login <steam_username> +quit
base64 -w 0 ./config/config.vdf
```

---

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| **Native `steamcmd_linux.tar.gz` + first-party Python CLI (`ets2-realism publish workshop`)** | `m00nl1ght-dev/steam-workshop-deploy@v4` (MIT, Docker-based) | Only for simple repos without an existing Python CLI/validator that don't need ETS2-specific pre-flight checks, custom log sanitization, anomaly gating, or Ubuntu 26.04 Docker seccomp immunity. Even on `v4`, it wraps `steamcmd` inside a Docker container and gives less control over stdout redaction and error classification. |
| **Native `steamcmd_linux.tar.gz`** | Ubuntu `apt` `multiverse` `steamcmd` package | Reasonable if you prefer distro-managed updates, but requires `add-apt-repository multiverse` + non-interactive `debconf-set-selections` for Valve's EULA and scatters state across `/usr/games/steamcmd`, `/usr/lib/games/steam`, and `~/.local/share/Steam/steamcmd`. The official tarball is cleaner and self-contained in `$RUNNER_TEMP`. |
| **Native `steamcmd_linux.tar.gz`** | `steamcmd/steamcmd:ubuntu-24` Docker container (`ghcr.io/steamcmd/steamcmd:ubuntu-24`) | Useful for local macOS/Windows Linux-parity testing of `config.vdf` generation. Avoid in GitHub Actions jobs because `game-ci/steam-deploy` (PR #98) hit 32-bit SteamCMD Docker seccomp failures on Ubuntu 26.04 runners, and container jobs complicate `uv`/Python tooling + workspace file ownership (`steam` UID). |
| **Cached `config.vdf` (`STEAM_CONFIG_VDF`) as primary auth** | Extracted `STEAM_SHARED_SECRET` + stdlib 5-char TOTP (`+login <user> <pass> <totp>`) | Use TOTP mode if `PUB-V2-02` (multi-day spike) shows Valve's cloud-IP heuristics invalidating `config.vdf` too frequently AND the maintainer uses a dedicated Steam account with an extracted `shared_secret`. Supporting **both** modes cleanly in `ets2-realism publish workshop` (`config.vdf` primary, optional `STEAM_SHARED_SECRET` TOTP fallback) costs only ~20 lines of stdlib and de-risks token rot completely. |
| **Pure Python stdlib VDF writer (`publish/vdf.py`)** | `vdf` PyPI package (MIT) | Only if parsing arbitrary complex nested binary/text Steam VDF trees. The `vdf` PyPI package has been unmaintained since 2021 and lacks strict type annotations (`basedpyright` strict); generating a 4-key `workshopitem` VDF takes ~30 lines of strictly typed stdlib. |
| **Domain-semantic Pydantic diff (`baseline/diff.py`)** | `deepdiff` PyPI package (MIT) | Only for ad-hoc exploratory JSON diffing. For `baseline diff`, domain-semantic categories (added/removed countries, new `gas_*` boards, changed locales, changed `mass_limit_per_axle_count[]`, `regions[]`, `speed_limits.sii` vehicle classes) are vastly clearer, deterministic, zero-dependency, and cleanly typed. |
| **Sequential isolated jobs (`publish-summer` -> `publish-winter` via `needs:`)** | Parallel `matrix: [summer, winter]` publish jobs | Only if Summer and Winter are owned by **two separate Steam accounts**. When sharing one Steam account, running two concurrent `steamcmd +login` jobs from two different Azure runner IPs risks session invalidation or Steam rate limiting. Sequential isolated jobs preserve full VM/secret/artifact isolation while serializing Steam logins cleanly. |

---

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| **`RageAgainstThePixel/setup-steamcmd` / `buildalon/setup-steamcmd` (`< 1.3.0`)** | **CVSS 8.7 HIGH security advisory (`GHSA-c5qx-p38x-qf5w` / `GHSA-mj96-mh85-r574`, published 2025-07-21):** post-job cleanup printed `config/config.vdf` (full Steam account auth token) into public GitHub Actions logs. Even patched versions add unnecessary third-party trust surface over a 5-line tarball install. | Native `steamcmd_linux.tar.gz` install into `$RUNNER_TEMP/steamcmd` + first-party Python cleanup & redaction. |
| **`m00nl1ght-dev/steam-workshop-deploy@v1`–`v3`** | **Security advisory (`GHSA-x6gv-2rvh-qmp6`):** silently uploaded `.git/` (including remotes/PATs) into public Steam Workshop packages; `v1`–`v3` are deprecated/disabled. | First-party `ets2-realism publish workshop` targeting strictly the Offline-SCS-Validated `dist/workshop/{edition}` directory (which already fails `ERROR [00003]` if any stray files/dirs exist outside `versions.sii` and `universal/`). |
| **`game-ci/steam-deploy`** | Targets Steamworks Partner **game depot builds (`+run_app_build`)**, NOT Steam Workshop UGC items (`+workshop_build_item`). Also requires Steamworks Partner build-account permissions that ETS2 modders do not have. | Direct `steamcmd +workshop_build_item <item.vdf>` via `ets2-realism publish workshop`. |
| **`CyberAndrii/steam-totp` GitHub Action** | Unnecessary third-party Action handling raw `STEAM_SHARED_SECRET` credentials; violates least-trust supply-chain hygiene when the entire Steam Guard 5-char TOTP algorithm is 20 lines of Python stdlib. | First-party `ets2_realism.publish.totp` using Python stdlib `hmac` + `hashlib.sha1` + `base64` + `struct`. |
| **`pyotp` PyPI package** | Implements standard 6-digit numeric RFC 6238 TOTP (`0-9`), **NOT** Steam Guard's custom 5-character alphanumeric alphabet (`23456789BCDFGHJKMNPQRTVWXY`), and unnecessarily mutates `uv.lock`. | First-party stdlib `ets2_realism.publish.totp`. |
| **Dockerized SteamCMD in GitHub Actions (`container: steamcmd/steamcmd`)** | `game-ci/steam-deploy` (PR #98) documented a **Docker seccomp failure on Ubuntu 26.04** for 32-bit SteamCMD inside containers; also introduces UID/permission friction with `actions/checkout` and `astral-sh/setup-uv`. | Native runner execution with `lib32gcc-s1` + `steamcmd_linux.tar.gz`. |
| **Including `title`, `description`, `visibility`, or `previewfile` in update VDFs** | Overwrites live Steam Workshop BBCode descriptions, visibility settings, or thumbnails managed via Steam Web UI / SCS Workshop Uploader on every weekly upload (and risks `Limit Exceeded` / preview-size failures). | Per official Steamworks docs (`partner.steamgames.com/doc/features/workshop/implementation`), include **only** `appid`, `publishedfileid`, `contentfolder`, and `changenote` when updating an existing item. |
| **Inline Python heredocs or `${{ }}` inside `run:` blocks** | Explicitly forbidden by `tests/test_publish_workflow.py` (`test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene`) due to command-injection and untestable YAML script risks. | Pass all GitHub context/secrets via step `env:` and invoke quarantined CLI subcommands (`uv run --offline ets2-realism publish ...`). |
| **GPL / Copyleft packages or `CC BY-SA` / OSM data in runtime outputs** | Violates `tests/test_cli_scaffold.py` 3-header `uv.lock` GPL-free gate and `ETS2R-INV-LICENSE-TAINT`. Coach (`bus`) speed-limit updates in `data/laws/countries/*.json` MUST cite official statutory/government sources (`CC BY 4.0` clean-room), using `audit/osm_speeds.py` strictly as a quarantined read-only drift checker. | Zero new PyPI deps; clean-room statutory sources in `data/laws/countries/*.json` + `data/laws/speed_audit_allowlist.json`. |

---

## Stack Patterns by Variant

### 1. SteamCMD Authentication Mode (`PUB-V2-01` & `PUB-V2-02`)

**Primary (Default — `STEAM_CONFIG_VDF`):**
- Use when the Steam account uses standard Steam Guard Email or official Steam Mobile App (no extracted `shared_secret`).
- Workflow passes `STEAM_USERNAME` and `STEAM_CONFIG_VDF` (Base64) via step `env:` (never `${{ }}` in `run:`).
- `ets2-realism publish workshop` decodes `STEAM_CONFIG_VDF` into `config/config.vdf` (`0600`) inside the SteamCMD root and `~/.local/share/Steam/config/config.vdf` + `~/Steam/config/config.vdf`, invokes `steamcmd +login <user> +workshop_build_item <vdf> +quit`, checks both exit code (`0`) and stdout (`Success.` without `ERROR! Failed to update workshop item` / `Invalid Password` / `Rate Limit Exceeded` / `License expired`), and unconditionally deletes `config.vdf` in `finally:`.
- On auth failure (e.g., token rot / Steam Guard prompt / `License expired`), classify as `AUTH_EXPIRED`, auto-pause publishing, open/update a deduplicated GitHub Issue (`gh issue`) instructing `STEAM_CONFIG_VDF` regeneration, and fall back to the Phase A Release PR.

**Secondary Fallback (Optional — `STEAM_SHARED_SECRET` + `STEAM_PASSWORD`):**
- Use if the multi-day `PUB-V2-02` spike reveals unacceptable `config.vdf` invalidation frequency across rotating Azure runner IPs AND the maintainer sets up a Steam account with an extracted Base64 `shared_secret`.
- `ets2-realism publish workshop` computes the 5-char Steam Guard code in-process right before invocation (retrying across a 30-second boundary if within `< 3s` of step rollover) and passes it via stdin or `+set_steam_guard_code <code> +login <user> <pass>` while masking code/password from all logs and exception tracebacks.

### 2. Hidden-Item Spike (`PUB-V2-02`) vs Live Friday Auto-Publish (`PUB-V2-01`)

**Hidden-Item Verification Spike (`PUB-V2-02`):**
- Separate manual/scheduled workflow (or dedicated `target: hidden-spike` dispatch mode) targeting GitHub Environment `workshop-hidden-spike` with a dedicated hidden/unlisted `WORKSHOP_ITEM_ID_SPIKE`.
- Runs across multiple consecutive days on fresh `ubuntu-latest` VMs to empirically prove: (1) zero `config.vdf` token rot across distinct runner IPs, (2) clean ETS2 `1.62+` subscription & `game.log.txt` loading of the SteamCMD-uploaded `versions.sii` + `universal/` payload, and (3) clean re-adoption by SCS Workshop Uploader without tag/metadata loss.

**Live Friday Hands-Off Pipeline (`PUB-V2-01`):**
- Job 1 (`build-and-gate`, zero Steam secrets): Runs offline quality gates, live fetch, Phase A build, Offline SCS Workshop Validator (`00001`–`00010` + `WARN 00001`/`00002`), snapshot verify, and new **anomaly gate** (`ets2-realism publish check-anomalies` checking fetch outages, price/FX circuit-breaker trips, validator warnings/errors, unexpected country/board drops). Uploads per-edition artifacts (`workshop-summer`, `workshop-winter`, `release-meta`) via `actions/upload-artifact@v4`.
- Job 2 (`publish-summer`, `environment: workshop-live-summer`, `needs: [build-and-gate]`, runs only when `summer_changed == 'true'` AND `anomalies_ok == 'true'`): Downloads `workshop-summer` via `actions/download-artifact@v4`, runs `ets2-realism publish workshop --edition summer`.
- Job 3 (`publish-winter`, `environment: workshop-live-winter`, `needs: [build-and-gate, publish-summer]`, `if: always() && ...` when `winter_changed == 'true'` AND `anomalies_ok == 'true'`): Downloads `workshop-winter` via `actions/download-artifact@v4`, runs `ets2-realism publish workshop --edition winter` **sequentially** after Summer finishes to avoid concurrent Steam account logins.
- Job 4 (`finalize-or-fallback`, `needs: [build-and-gate, publish-summer, publish-winter]`, `if: always()`): Updates `snapshots-latest` release and ledger on success; if anomaly gate paused OR either SteamCMD upload failed, preserves Phase A fallback Release PR + opens/updates a deduplicated alert issue via `gh issue`.

### 3. ETS2 Baseline Drift Detection & Refresh (`PATCH-V2`)

**Read-only Drift Inspection (`ets2-realism baseline diff`):**
- Uses existing `extract_baseline(game_dir)` (auto-discovering ETS2 via `ets2_realism.paths.resolve_game_dir`) and compares the live extracted `BaselineBundle` against the committed `data/baselines/ets2_1.62_def` (or `--baseline-dir`) bundle.
- Emits deterministic Markdown / human summary + `--json` report covering: game version change, added/removed countries, DLC `def/country` audit changes, new/removed/reclassified `gas_*` fuel boards, changed locales / `tz_*` / `fp_*` keys, changed `mass_limit_per_axle_count[]`, `regions[]`, `region_areas[]`, and `speed_limits.sii` vehicle classes (`car`/`truck`/`bus`/`train`/`tram`). Non-zero exit code option (`--fail-on-drift`) for scripted checks.

**Atomic Clean-Room Refresh (`ets2-realism baseline refresh`):**
- Reuses `extract_baseline` + `baseline diff`, stages output into a temporary sibling directory, verifies `verify_baseline_bundle` + clean-room license taint check, then atomically swaps into `--out-dir` (preserving zero raw `.sii`/`.sui` files in Git), and prints actionable follow-up checklists (e.g., if a new DLC country needs a `data/laws/countries/<iso2>.json` record or `data/mappings/ets2_countries.json` entry).

---

## Version Compatibility

| Component A | Compatible With | Notes |
|-------------|-----------------|-------|
| `actions/upload-artifact@v4` (already pinned: `ea165f8d65b6e75b540449e92b4886f43607fa02`) | `actions/download-artifact@v4` *(pin 40-char SHA)* | **Hard requirement:** `v4` download cannot read `v3` artifacts and vice versa. Both must stay on `v4`. |
| `ubuntu-latest` (Ubuntu 24.04 Noble; future Ubuntu 26.04 Resolute) | Native `steamcmd_linux.tar.gz` + `lib32gcc-s1` | Native execution works on Ubuntu 24.04 and avoids the Ubuntu 26.04 32-bit Docker seccomp failure documented by `game-ci/steam-deploy` PR #98. |
| Linux SteamCMD `config.vdf` lookup paths | Tarball `<root>/config/config.vdf` + `~/.local/share/Steam/config/config.vdf` + `~/Steam/config/config.vdf` | Per `ValveSoftware/steam-for-linux#6976`, SteamCMD looks in `~/Steam` or `~/.local/share/Steam` (with `~/.steam/{root,steam}` symlinks) depending on packaging/runtime. Staging `config.vdf` consistently in the tarball root + standard user Steam dirs (and removing all copies in `finally:`) prevents path-mismatch auth failures. |
| `steamcmd +workshop_build_item` (`appid 227300`) | ETS2 `1.62+` & SCS Workshop Uploader (`versions.sii` + `universal/`) | `contentfolder` must contain **only** `versions.sii` and `universal/` (or `universal.zip`) matching `package_version_info : .universal`. Omitting `title`/`description`/`visibility`/`previewfile` preserves live Workshop page metadata. Must be empirically validated in `PUB-V2-02`. |
| New `src/ets2_realism/publish/*.py` & `baseline/*.py` | `tests/test_cli_scaffold.py` AST DAG walls & 3-header `uv.lock` GPL gate | `publish/` is forbidden from importing `httpx`, `openpyxl`, `fetch`, `merge`, `audit`; `baseline/` must stay offline and never import `audit` or `cli`. Zero new PyPI deps keeps `uv.lock` 100% compliant without touching the license whitelist. |
| Existing `ets2_realism/audit/osm_speeds.py` | Coach (`bus`) speed-limit audit (`COACH-V2`) | `_VEHICLE_ORDER` already includes `"bus"`; keep `audit/` strictly quarantined behind `cli/audit_cmd.py` and keep `data/laws/` 100% clean-room (`CC BY 4.0`). |

---

## Sources

- **Steamworks Official Documentation — Steam Workshop Implementation Guide (`workshop_build_item` VDF schema & update omission semantics):** https://partner.steamgames.com/doc/features/workshop/implementation — verified `appid`, `publishedfileid`, `contentfolder`, `previewfile`, `visibility`, `title`, `description`, `changenote` and that omitting metadata keys preserves existing item fields on update (**HIGH confidence**).
- **SCS Modding Wiki (local bundled skill `.agents/skills/scs-modding-wiki`):** `docs/tools/scs_workshop_uploader/workshop_mod_structure.md` and `docs/tools/scs_workshop_uploader/versions.sii.md` — verified `versions.sii` + `universal/` package layout and root-folder validation rules (**HIGH confidence**).
- **GitHub Security Advisory `GHSA-c5qx-p38x-qf5w` / `GHSA-mj96-mh85-r574` (CVSS 8.7 HIGH, published 2025-07-21):** https://github.com/RageAgainstThePixel/setup-steamcmd/security/advisories/GHSA-c5qx-p38x-qf5w — verified `buildalon/setup-steamcmd` `< 1.3.0` leaked `config/config.vdf` auth tokens into public GitHub Actions job logs (**HIGH confidence**).
- **GitHub Security Advisory `GHSA-x6gv-2rvh-qmp6`:** https://github.com/advisories/GHSA-x6gv-2rvh-qmp6 — verified `m00nl1ght-dev/steam-workshop-deploy` `v1`–`v3` `.git/` directory leak into Steam Workshop uploads (**HIGH confidence**).
- **GameCI `steam-deploy` Marketplace / README (PR #98 native runner migration & `config.vdf` / TOTP docs):** https://github.com/game-ci/steam-deploy and https://game.ci/docs/github/deployment/steam — verified Ubuntu 26.04 Docker seccomp failure driving native runner SteamCMD execution, `config.vdf` cross-OS generation & `License expired` / concurrent-login constraints, and depot-only scope (**HIGH confidence**).
- **Valve `steam-for-linux#6976` & Ubuntu 24.04 SteamCMD directory layout:** https://github.com/ValveSoftware/steam-for-linux/issues/6976 and https://developer.valvesoftware.com/wiki/SteamCMD — verified `lib32gcc-s1`, `steamcmd_linux.tar.gz`, and `~/Steam` vs `~/.local/share/Steam` vs `~/.steam` symlink behavior (**HIGH confidence**).
- **GitHub Actions `actions/download-artifact` v4 documentation:** https://github.com/actions/download-artifact — verified `v4` upload/download backend pairing requirement (**HIGH confidence**).
- **Codebase primary verification:** `pyproject.toml`, `.github/workflows/phase-a-release.yml`, `.github/workflows/ci.yml`, `tests/test_publish_workflow.py`, `tests/test_cli_scaffold.py`, `src/ets2_realism/baseline/models.py`, `src/ets2_realism/audit/osm_speeds.py`, `data/laws/countries/de.json` (**HIGH confidence**).

---
*Stack research for: ETS2 Country Realism v2.0 (Automated Workshop Publishing, Coach Realism & Patch Future-Proofing)*
*Researched: 2026-12-13*
