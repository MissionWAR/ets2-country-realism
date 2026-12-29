<!-- generated-by: gsd-doc-writer -->
# ETS2 Country Realism

[![ETS2 1.62.3.3s+](https://img.shields.io/badge/ETS2-1.62.3.3s%2B-1f6feb)](https://github.com/MissionWAR/ets2-country-realism)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776ab)](pyproject.toml)
[![License: MIT / CC BY 4.0](https://img.shields.io/badge/License-MIT%20%2F%20CC%20BY%204.0-2ea043)](LICENSE)

Open-source (**MIT** code / **CC BY 4.0** curated data), clean-room Python `3.12+` realism pipeline, mod compiler, and offline map-combo composer for **Euro Truck Simulator 2 `1.62.3.3s+`**, maintained by **MissionWAR**.

ETS2 Country Realism updates country-level speed limits, axle mass ladders, dynamic seasonal DST timezones, weekly real-world FX and fuel prices, and roadside fuel totem signage across **36** Vanilla + DLC countries and **225** canonical global territories — without baking a single `.dds` texture or storing proprietary map files in Git.

---

## Editions at a Glance

| Edition | Target Setup | Coverage | Output Artifact(s) | How You Get It |
| --- | --- | --- | --- | --- |
| **Vanilla + DLC Core** (`Summer` & `Winter`) | Base game + official SCS map DLCs | **36** SCS `1.62` countries, **460** Zero-DDS fuel boards, **43** active locales | Steam Workshop roots (`dist/workshop/{summer,winter}/`) & local ZIPs (`ETS2_Country_Realism_Core_{Summer,Winter}.zip`) | Steam Workshop or build offline via `ets2-realism package build` |
| **ProMods Companion** (`Summer` & `Winter`) | ProMods `EU` + `ME` + `MA` + `TGS` | All Vanilla + installed ProMods countries & `local_module.{pm_fuel,pm_me_fuel,pm_tgs_fuel}.sii` across **43** locales | Workshop roots (`dist/workshop/promods-{summer,winter}/`) & local ZIPs (`ETS2_Country_Realism_ProMods_{Summer,Winter}.zip`) | Built locally from your own ProMods archives via `ets2-realism package promods` |
| **Local Map Combo Auto-Composer** (`Summer` & `Winter`) | Any multi-map combo (*ProMods*, *RusMap*, *TST*, *UMCF*, *Beyond*, *EAA*, *SEA*, *RoC*, *Project Japan*, *JRR*, Africa maps, etc.) | Up to **225** global territories from `realism-snapshot-{summer,winter}.json` (`schema_version=1`) | Single top-priority patch archive `zz_ETS2_Realism_ComboPatch_{Summer,Winter}.scs` | Composed 100% offline from your `mod/` load order via `ets2-realism compose-local` |

### Key Technical Capabilities

- **Standalone Wheel Distribution & Cross-Platform Auto-Discovery:** Bundled clean-room registries, ETS2 `1.62` baselines, icons, and read-only `prices.lock.json` ship inside `_ets2_realism_data`, while Steam/ETS2 directories auto-discover across Windows, Linux, and macOS — so `ets2-realism` runs cleanly from any working directory.
- **Dynamic Seasonal DST Timezones:** Resolves `Summer` and `Winter` UTC offsets via Python `zoneinfo` + `tzdata`, honoring ETS2's 12 built-in `@@tz_*@@` localization keys and emitting plain abbreviations (`"CET"`, `"WET"`, `"AST"`, etc.) elsewhere.
- **Verified Touring-Coach (`bus`) Speed-Limit Policy:** Models M3 Class III belted touring coaches across all **225/225** canonical global territories (**55** European + **170** non-European) with Tempo-100 recognition where statutory, EU Directive `2002/85/EC` `100 km/h` speed-limiter enforcement, UK `>12m` `60 mph` motorway ceiling, seasonal Summer/Winter reductions in Finland and Estonia, regional non-EU speed-limiter regimes (no artificial `100 km/h` cap outside Europe), and zero invented non-EU winter drops — see [Coach (`bus`) Speed-Limit Policy](docs/USER_GUIDE.md#7-coach-bus-speed-limit-policy).
- **Option 4b Zero-DDS Fuel Totems:** Rewrites all **460** single-text `1.62` `def/sign/board/*.sii` boards to namespaced `@@fp_*_ets2r@@` tokens backed by synchronized `locale/<lang>/local_module.ets2r_fuel.sii` files across all **43** active ETS2 `1.62` locales (`fr_ca` included, dead `fr_qc` excluded) with **zero `.dds`/`.tobj` texture baking**.
- **Independent Offline SCS Workshop Validator:** Checks generated packages against SCS error codes `00001`–`00010`, warnings `WARN 00001`/`00002`, `276x162` RGB JPEG icons, `mp_mod_optional: true`, Zero-DDS purity, 43-locale parity, and license-taint invariants (`ETS2R-INV-*`).
- **Conflict-Free Map Combo Merging (`FieldOwnershipPolicy`):** Preserves map-owned identity and geometry (`country_id`, `pos`, `regions[]` including UK `scotland`/`wales`, `train`/`tram`, `leftside_traffic`, `imperial_units`), applies `max_of_map_and_real` axle ladders (never downgrading heavy-haul maps), skips single-TZ shifts on multi-TZ definitions (`patch_if_single_tz`), transparently reports protected `AEM!`/`3nK`/encrypted ZIP archives with `--unpacked-defs` support (zero cracking or decryption), and supports opt-in `--patch-hardcoded-totems`.
- **ETS2 Patch Drift Detection & Atomic Baseline Refresh (`baseline diff` / `baseline refresh`):** Compares a local ETS2 installation against bundled clean-room baselines across 6 domains (countries, speed limits, fuel boards, locales, axle ladders, and regions) and atomically refreshes `data/baselines/` for future ETS2 `1.63+` patches and map DLCs.
- **Local-First 4-Edition Workshop Publishing, Smoke Probing & Opt-In Cloud Phase B:** Supports zero-cloud-secret Friday 2-edition (Core) or 4-edition (Core + ProMods Summer/Winter) Workshop syncs via `ets2-realism publish local-sync` (`--include-promods` / `--promods-only`, backed by `publish/promods_sync.py` and gitignored `state/promods_published.local.json`) and Windows launchers (`scripts/local_workshop_sync.{ps1,cmd}` using native `cached_login` or **SCS Workshop Uploader** `421800`), read-only post-upload Steam Web API verification (`publish smoke-probe` / `--smoke-probe`, backed by stdlib `publish/smoke_probe.py`), plus strictly opt-in Cloud Phase B automation gated behind repository variable `vars.ENABLE_CLOUD_PHASE_B` — see [Workshop Publishing & Local Sync Runbook](docs/WORKSHOP_PUBLISHING.md).

---

## Documentation Map

| Guide | Audience | What It Covers |
| --- | --- | --- |
| [**Player & Map Combo User Guide**](docs/USER_GUIDE.md) | ETS2 players & map-combo users | Standalone install, choosing an edition, Mod Manager load order, installing Core / ProMods / Combo patches, protected archives, and troubleshooting |
| [**Complete CLI Reference**](docs/CLI_REFERENCE.md) | Power users & developers | Every `ets2-realism` subcommand, flag, default path, exit code, and JSON output schema |
| [**Architecture & Pipeline Design**](docs/ARCHITECTURE.md) | Contributors & reviewers | Bundled `_ets2_realism_data`, cross-platform `paths.py`, VFS stack, SII/SUI parser, modular `cli/`, 225-territory registry, merge policies, and ODbL quarantine |
| [**Contributing & Maintainer Guide**](CONTRIBUTING.md) | Contributors & maintainers | Local dev setup, `sysmon` coverage gate, live canaries, GPL-free `uv.lock` gate, offline wheel smoke, PR checklist, and weekly Workshop upload handoff |
| [**Workshop Publishing & Local Sync Runbook**](docs/WORKSHOP_PUBLISHING.md) | Maintainers & release operators | Local-first Friday `publish local-sync` / `421800` uploads, Windows Task Scheduler setup, optional `workshop-sandbox` spike, and opt-in Cloud Phase B cutover |
| [**License & Data Attribution**](LICENSE) | Everyone | MIT source license and CC BY 4.0 curated data license terms |

---

## Requirements & Quick Start

### Prerequisites

- Python `>= 3.12`
- [`uv`](https://docs.astral.sh/uv/) (recommended) or `pip`
- Optional: [GitHub CLI (`gh`)](https://cli.github.com/) to download verified public `snapshots-latest` releases

### Standalone Installation (Recommended — runnable from any directory)

Install `ets2-realism` as a standalone CLI tool using `uv`, `pip`, or a locally built `.whl` archive:

```bash
# Recommended: isolated tool install via uv
uv tool install git+https://github.com/MissionWAR/ets2-country-realism.git

# Alternative: install with pip (inside your preferred virtualenv)
pip install git+https://github.com/MissionWAR/ets2-country-realism.git

# Alternative: install from a prebuilt local wheel (.whl)
uv tool install dist-wheel/ets2_country_realism-2.1.0-py3-none-any.whl
# or: pip install dist-wheel/ets2_country_realism-2.1.0-py3-none-any.whl

# Verify standalone installation from any directory
ets2-realism --version
ets2-realism --help
```

Bundled clean-room registries (`data/laws`, `data/mappings`, `data/curated`), ETS2 `1.62` baselines, Workshop icons, and a read-only `prices.lock.json` ship inside `_ets2_realism_data`. ETS2 and Steam install/mod paths auto-discover across Windows, Linux, and macOS, while all generated output directories and files stay relative to your current working directory (or the explicit `--out-dir` you pass).

### Quick Start (Standalone CLI)

1. **Download and verify the latest public realism snapshots (`snapshots-latest`):**

   ```bash
   gh release download snapshots-latest \
     --repo MissionWAR/ets2-country-realism \
     --pattern 'realism-snapshot-*.json' \
     --pattern 'SHA256SUMS.txt' \
     --dir snapshots \
     --clobber

   ets2-realism registry snapshot-verify \
     snapshots/realism-snapshot-summer.json \
     --checksums snapshots/SHA256SUMS.txt \
     --expected-edition summer
   ```

2. **Build or compose the edition you need (100% offline, from any directory):**

   - **Local Map Combo Auto-Composer** (writes `zz_ETS2_Realism_ComboPatch_Summer.scs`; place it at the **very top** of Mod Manager; omit `--mod-dir` / `--game-log` to use cross-platform ETS2 auto-discovery):

     ```bash
     ets2-realism compose-local \
       --season summer \
       --mod-dir "<ETS2_MOD_DIR>" \
       --game-log "<ETS2_GAME_LOG>" \
       --snapshot snapshots/realism-snapshot-summer.json \
       --checksums snapshots/SHA256SUMS.txt \
       --out-dir "<ETS2_MOD_DIR>"
     ```

   - **ProMods Companion Edition** (reads your locally installed ProMods archives; pass `--edition summer` or `--edition winter` when using `--snapshot`, or omit `--snapshot` to build both seasons from the bundled/override `prices.lock.json` with optional `--anchor-year` in `1970..2100`):

     ```bash
     ets2-realism package promods \
       --edition summer \
       --mod-dir "<ETS2_MOD_DIR>" \
       --snapshot snapshots/realism-snapshot-summer.json \
       --checksums snapshots/SHA256SUMS.txt \
       --out-dir dist/promods
     ```

   - **Vanilla + DLC Core Edition** (builds both `Summer` & `Winter` Workshop directories and local ZIPs):

     ```bash
     ets2-realism package build --out-dir dist
     ```

### From Source / Contributors

For local development, running tests, or modifying registries and code:

```bash
git clone https://github.com/MissionWAR/ets2-country-realism.git
cd ets2-country-realism
uv sync --locked
uv run --offline ets2-realism --version
uv run --offline ets2-realism --help
```

---

## Common CLI Commands

See [**docs/CLI_REFERENCE.md**](docs/CLI_REFERENCE.md) for the complete flag reference across all top-level command groups (`vfs`, `baseline`, `registry`, `package`, `validate`, `publish`, `fetch`, `compose-local`, `audit`).

```bash
# Validate the 225-territory canonical country law & mapping registry
ets2-realism registry validate

# Build Vanilla+DLC Core Summer & Winter Workshop + Local ZIP packages offline
ets2-realism package build --out-dir dist

# Run the Offline SCS Workshop Validator on staged Workshop roots and local ZIPs
ets2-realism validate workshop dist/workshop/summer
ets2-realism validate local dist/local/ETS2_Country_Realism_Core_Summer.zip

# Build both ProMods Companion Editions offline (optional --anchor-year 1970..2100, default current UTC year)
ets2-realism package promods --mod-dir "<ETS2_MOD_DIR>" --out-dir dist/promods

# Compose a conflict-free local multi-map combo patch offline (optional --anchor-year 1970..2100 when not using --snapshot)
ets2-realism compose-local \
  --season summer \
  --mod-dir "<ETS2_MOD_DIR>" \
  --game-log "<ETS2_GAME_LOG>" \
  --out-dir "<ETS2_MOD_DIR>"

# Run online weekly FX & multi-tier fuel price collection (--max-workers 1..16, default 8)
ets2-realism fetch --lock-path state/prices.lock.json --max-workers 8

# Detect ETS2 game-patch drift and dry-run atomic baseline refresh against a local Steam install
ets2-realism baseline diff --check-registry
ets2-realism baseline refresh --dry-run --verify-build

# Preview zero-cloud-secret local Friday Steam Workshop sync (uses native cached_login)
ets2-realism publish local-sync --dry-run

# Run clean-room provenance & license-taint audit
ets2-realism audit taint --json
```

**CI & Maintainer Summary Helpers:**

```bash
# Render Phase A workflow step summary / PR body / GITHUB_OUTPUT lines
ets2-realism publish format-summary --mode step-summary --fetch-summary dist/fetch_summary.json

# Render quarantined OSM speed-audit workflow step summary / issue body / GITHUB_OUTPUT lines
ets2-realism audit format-summary --mode step-summary --report-json dist/audit/osm_speed_drift_report.json
```

---

## Automated Weekly Pipeline

GitHub Actions drives the weekly release cadence with strict supply-chain, clean-room, and credential isolation:

- **SHA-Pinned Workflows & Zero Inline Python:** All four workflows ([`.github/workflows/ci.yml`](.github/workflows/ci.yml), [`.github/workflows/phase-a-release.yml`](.github/workflows/phase-a-release.yml), [`.github/workflows/workshop-spike.yml`](.github/workflows/workshop-spike.yml), and [`.github/workflows/osm-speed-audit.yml`](.github/workflows/osm-speed-audit.yml)) pin every third-party GitHub Action to immutable 40-character commit SHAs and invoke `ets2-realism publish format-summary` / `ets2-realism audit format-summary` with zero inline Python heredocs.
- **Weekly Release Schedule ([`.github/workflows/phase-a-release.yml`](.github/workflows/phase-a-release.yml)):** Runs automatically every **Friday at `06:00 UTC`** (plus manual `workflow_dispatch`). It executes all offline quality gates, fetches live multi-tier FX & fuel prices into `state/prices.lock.json`, runs diff-gated `ets2-realism publish release`, and verifies all staged packages and `SHA256SUMS.txt` manifests offline.
- **Rolling Public `snapshots-latest` Release:** Whenever canonical payloads or snapshots change, CI automatically updates the public `snapshots-latest` GitHub Release with verified `schema_version=1` `realism-snapshot-summer.json`, `realism-snapshot-winter.json`, and `SHA256SUMS.txt` assets for offline `compose-local` and ProMods Companion builds.
- **Zero ProMods Files in Git:** Neither the repository nor CI ever stores or redistributes proprietary ProMods `.scs`, `.sii`, or `.sui` files.
- **Local-First 4-Edition Workshop Publishing, Post-Upload Smoke Probe & Opt-In Cloud Phase B:** By default (`vars.ENABLE_CLOUD_PHASE_B` unset), CI requires zero Steam secrets — it uploads the validated `phase-a-release-bundle` artifact and opens/updates a persistent `release/phase-a-weekly` PR, while the maintainer runs passwordless Friday 2-edition (Core) or 4-edition (Core + ProMods Summer/Winter) uploads locally via `ets2-realism publish local-sync` (`--include-promods` / `--promods-only` via `publish/promods_sync.py` with gitignored `state/promods_published.local.json`, `scripts/local_workshop_sync.{ps1,cmd}` using native `cached_login`) or **SCS Workshop Uploader** (AppID `421800`), with read-only post-upload Steam Web API verification (`publish smoke-probe` / `--smoke-probe` via stdlib `publish/smoke_probe.py`). Strictly opt-in Cloud Phase B automation can be enabled via repository variable `vars.ENABLE_CLOUD_PHASE_B` after validating the dormant `workshop-spike.yml` sandbox — see [**docs/WORKSHOP_PUBLISHING.md**](docs/WORKSHOP_PUBLISHING.md).
- **Quarantined Monthly OSM Speed-Limit Audit ([`.github/workflows/osm-speed-audit.yml`](.github/workflows/osm-speed-audit.yml)):** Runs read-only on the first Monday of each month (`07:00 UTC`) to flag potential statutory speed-limit drift for human verification against official government statutes — with zero automated Git writes and never used as an input to mod builds, keeping `data/laws/` strictly free of ODbL taint.

---

## Development & Quality Gates

All pull requests and pushes to `master`/`main` are gated by [`.github/workflows/ci.yml`](.github/workflows/ci.yml): the primary `quality` job runs on **Python 3.14** with `COVERAGE_CORE=sysmon --cov-branch --cov-fail-under=85` and Python `3.14` wheel smoke testing, while the parallel un-instrumented `compat-py312` job guards Python `3.12` runtime and wheel compatibility. Run the full offline check suite locally from a source checkout before opening a PR:

```bash
uv run --offline ruff check
uv run --offline ruff format --check
uv run --offline basedpyright
COVERAGE_CORE=sysmon uv run --offline pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail
uv run --offline ets2-realism audit taint --json
uv build --wheel --no-build-isolation --offline --out-dir dist-wheel
uv run --offline pytest tests/test_wheel_packaging.py
```

For setup details, opt-in live canary markers, GPL-free `uv.lock` verification, coding conventions, and maintainer release steps, see [**CONTRIBUTING.md**](CONTRIBUTING.md).

---

## Licensing & Open Data Attribution

- **Source code & tooling (`src/`, `scripts/`, `tests/`):** [MIT License](LICENSE).
- **Curated statutory registries & snapshots (`data/laws/`, `data/mappings/`, `data/curated/`):** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Open FX & Fuel Data Sources:**
  - **FX reference rates:** Frankfurter v2 (MIT), European Central Bank (`eurofxref-daily.xml`), `@fawazahmed0/currency-api` (CC0), Central Bank of Russia daily XML.
  - **European & EEA Tier 1 fuel feeds:** European Commission Weekly Oil Bulletin (CC BY 4.0), UK DESNZ (OGL v3.0), Statistics Norway SSB (CC BY 4.0), France `data.economie.gouv.fr` OpenDataSoft v2.1 API (Licence Ouverte 2.0), Germany Tankerkönig (CC BY 4.0, optional API key), Spain MITECO, Netherlands CBS StatLine (CC BY 4.0), with the `fuel-prices.eu` open `CC BY 4.0` D2 daily dataset (`fp-d2-national-daily.csv.gz`) and FionnHughes EC WOB CSV mirror fallbacks.
  - **Global Tier 1 national feeds:** US EIA v2 (optional API key), Colombia SICOM/CREG, Chile CNE (optional API token), Malaysia OpenDOSM (CC BY 4.0), Korea KNOC Opinet (optional API key).
  - **Active Tier 2 national portals (5):** Iceland Gasvaktin (MIT, `is_gasvaktin`), Switzerland BFS/LIK (BFS DAM `OPEN-BY`, `ch_bfs_lik`), Moldova ANRE (`md_anre`), North Macedonia ERC (`mk_erc`), and Saudi Aramco (`sa_aramco`).
  - **Standalone / opt-in helpers & Tier 3 baselines:** `ar_energia`, `it_mimit` (IODL 2.0), `br_anp`, and `jp_meti` remain available as standalone/opt-in helpers outside the default weekly run; territories without an active live portal use refreshed Tier 3 curated baselines.
