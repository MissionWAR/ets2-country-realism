---
last_mapped_commit: fc0737e7d6e48474331f16c17967ccfa76788d4d
last_mapped_at: 2026-12-13
---
# External Integrations

**Analysis Date:** 2026-12-13

## APIs & External Services

All outbound HTTP traffic uses a single hardened synchronous transport in `src/ets2_realism/fetch/http.py` (`create_http_client`, `fetch_bytes_with_retry`, `post_form_bytes_with_retry`): unconditional TLS verification (`verify=True`), HTTPS port-443 enforcement, exact per-feed hostname allowlists (`validate_https_url`), allowlisted redirect validation (max 5 hops), strict response byte caps (`30 MiB` default, `50 MiB` ES MITECO, `20 MiB` OOXML `.xlsx`, `2 MiB` XML), per-host concurrency semaphore (`2` in-flight requests per host), bounded thread pool (`1..16` workers, default `8`), exponential backoff retries on `429/500/502/503/504`, secret query redaction (`redact_url_secrets`), and XXE-safe XML parsing (`parse_xml_safe`).

**FX Reference Rate Providers (`src/ets2_realism/fetch/fx.py`):**
- Frankfurter v2 (`https://api.frankfurter.dev/v2/rates?base=EUR`) - Primary EUR-base FX reference feed (MIT)
  - SDK/Client: `httpx` via `fetch_frankfurter_v2`
  - Auth: None (public keyless API)
- European Central Bank Daily XML (`https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml`) - Secondary ECB FX cross-validation feed
  - SDK/Client: `httpx` + `parse_xml_safe` via `fetch_ecb_daily_xml`
  - Auth: None
- `@fawazahmed0/currency-api` (`https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/eur.json`, fallback mirror `https://latest.currency-api.pages.dev/v1/currencies/eur.json`) - Extended global currency coverage (CC0)
  - SDK/Client: `httpx` via `fetch_fawazahmed0_eur`
  - Auth: None
- Central Bank of Russia Daily XML (`https://www.cbr.ru/scripts/XML_daily.asp`, `windows-1251`) - EUR/RUB cross-validation feed
  - SDK/Client: `httpx` + `parse_xml_safe` via `fetch_cbr_daily_xml`
  - Auth: None

**European & EEA Tier 1 + Fallback Fuel Feeds (`src/ets2_realism/fetch/ec_bulletin.py`, `src/ets2_realism/fetch/national.py`):**
- European Commission Weekly Oil Bulletin (`https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en` -> dynamically discovered `.xlsx` on `energy.ec.europa.eu` / `ec.europa.eu`) - Primary EU-27 fuel prices (CC BY 4.0)
  - SDK/Client: `httpx` + `openpyxl` (OOXML ZIP-bomb guarded) via `fetch_ec_weekly_oil_bulletin`
  - Auth: None
- FionnHughes EC WOB CSV Mirror (`https://huggingface.co/datasets/FionnHughes/eu-weekly-oil-bulletin/raw/main/eu_oil_bulletin.csv`, hosts `huggingface.co`, `cdn-lfs*.hf.co`) - Conditional fallback when EC WOB fails or returns <27 countries (CC BY 4.0)
  - SDK/Client: `httpx` + stdlib `csv` via `fetch_fionnhughes_fallback`
  - Auth: None
- `fuel-prices.eu` D2 National Daily Dataset (`https://www.fuel-prices.eu/research/data/d2-national-daily/fp-d2-national-daily.csv.gz`) - Multi-country European fallback & supplemental grades (CC BY 4.0, 5 MiB gzip / 16 MiB CSV bomb caps)
  - SDK/Client: `httpx` + `gzip` + `csv` via `fetch_fuel_prices_eu`
  - Auth: None
- UK DESNZ Weekly Road Fuel Prices (`https://www.gov.uk/government/statistical-data-sets/oil-and-petroleum-products-weekly-statistics` -> CSV on `assets.publishing.service.gov.uk`) - GB fuel prices (OGL v3.0)
  - SDK/Client: `httpx` + `csv` via `fetch_uk_desnz`
  - Auth: None
- Statistics Norway SSB Table 09654 (`https://data.ssb.no/api/pxwebapi/v2/tables/09654/data`) - NO monthly retail fuel prices in JSON-stat2 (CC BY 4.0 / NLOD)
  - SDK/Client: `httpx` via `fetch_no_ssb_09654`
  - Auth: None
- France `data.economie.gouv.fr` OpenDataSoft v2.1 (`https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/prix-des-carburants-en-france-flux-instantane-v2/records`) - FR multi-grade averages (Licence Ouverte v2.0)
  - SDK/Client: `httpx` via `fetch_fr_economie`
  - Auth: None
- Germany Tankerkönig (`https://creativecommons.tankerkoenig.de/json/list.php`) - Optional 5-city DE station medians (CC BY 4.0)
  - SDK/Client: `httpx` via `fetch_de_tankerkoenig`
  - Auth: Optional `TANKERKOENIG_API_KEY` (query param `apikey`; silently skips to EC WOB if unset)
- Spain MITECO EstacionesTerrestres (`https://sedeaplicaciones.minetur.gob.es/ServiciosRESTCarburantes/PreciosCarburantes/EstacionesTerrestres/`) - ES ~12,000-station medians (50 MiB response cap)
  - SDK/Client: `httpx` via `fetch_es_miteco`
  - Auth: None
- Netherlands CBS StatLine OData v3 (`https://opendata.cbs.nl/ODataApi/odata/80416ned/TypedDataSet`) - NL daily fuel prices (CC BY 4.0)
  - SDK/Client: `httpx` via `fetch_nl_cbs_80416ned`
  - Auth: None
- Italy MIMIT Osservaprezzi CSV (`https://www.mimit.gov.it/images/exportCSV/prezzo_alle_8.csv`, IODL 2.0) - Standalone/opt-in helper (`fetch_it_mimit`), excluded from default weekly pipeline (`src/ets2_realism/fetch/pipeline.py`)

**Global Tier 1 Fuel Feeds (`src/ets2_realism/fetch/global_tier1.py`):**
- US EIA Open Data API v2 (`https://api.eia.gov/v2/petroleum/pri/gnd/data/`) - US weekly retail prices (Public Domain)
  - SDK/Client: `httpx` via `fetch_us_eia_v2`
  - Auth: Optional `EIA_API_KEY` (query param `api_key`; silently skips if unset)
- Colombia MinMinas/SICOM Socrata + CREG Fallback (`https://www.datos.gov.co/api/catalog/v1` -> `/resource/<id>.json`, fallback `https://creg.gov.co/publicaciones/15565/precios-de-combustibles-liquidos`) - CO retail prices
  - SDK/Client: `httpx` + HTML table extractor via `fetch_co_sicom`
  - Auth: None
- Chile CNE Bencina en Línea (`https://api.cne.cl/api/v4/estaciones`, fallback `https://api.cne.cl/v3/combustibles/vehicular/estaciones`) - CL station medians
  - SDK/Client: `httpx` via `fetch_cl_cne`
  - Auth: Optional `CNE_API_TOKEN` (`Authorization: Bearer` header on v4, query param `token` on v3; silently skips if unset)
- Malaysia OpenDOSM (`https://api.data.gov.my/data-catalogue`) - MY weekly national fuel prices (CC BY 4.0)
  - SDK/Client: `httpx` via `fetch_my_opendosm`
  - Auth: None
- South Korea KNOC Opinet (`https://www.opinet.co.kr/api/avgAllPrice.do`) - KR daily national averages
  - SDK/Client: `httpx` via `fetch_kr_opinet`
  - Auth: Optional `OPINET_API_KEY` (query param `code`; silently skips if unset)
- Standalone/demoted Global Tier 1 helpers (retained in `src/ets2_realism/fetch/global_tier1.py`, excluded from default weekly run): Brazil ANP CSVs (`www.gov.br`, `fetch_br_anp`), Argentina Secretaría de Energía CKAN (`datos.gob.ar` / `datos.energia.gob.ar`, `fetch_ar_energia`), Japan METI `.xlsx` (`www.enecho.meti.go.jp`, `fetch_jp_meti`).

**Active Tier 2 National Fuel Portals (`src/ets2_realism/fetch/tier2_portals.py`):**
All 5 run under fault-isolated per-portal circuit breakers (`10s` timeout, `1` retry, distinct error codes for WAF/rate-limiting `403/429`, encoding errors, and selector drift):
- Iceland Gasvaktin (`https://raw.githubusercontent.com/gasvaktin/gasvaktin/master/vaktin/gas.min.json`, MIT) - `fetch_is_gasvaktin`
- Switzerland BFS/LIK DAM (`https://dam-api.bfs.admin.ch/hub/api/dam/assets/orderNr:su-d-05.02.91/master`, `OPEN-BY` `.xlsx`) - `fetch_ch_bfs_lik`
- Moldova ANRE (`https://anre.md/`) - `fetch_md_anre`
- North Macedonia ERC (`https://www.erc.org.mk/`) - `fetch_mk_erc`
- Saudi Aramco (`https://www.aramco.com/en/what-we-do/energy-products/retail-fuels`) - `fetch_sa_aramco`

**Quarantined Read-Only OSM Speed-Limit Audit APIs (`src/ets2_realism/audit/osm_speeds.py`, `src/ets2_realism/audit/overpass.py`):**
Strictly quarantined to `ets2-realism audit osm-speeds` (never used as mod-build input; AST-enforced sole importer `src/ets2_realism/cli/audit_cmd.py` to prevent ODbL license taint):
- `westnordost/osm-legal-default-speeds` (`https://westnordost.github.io/osm-legal-default-speeds/legal_default_speeds.json`) - Monthly drift advisory baseline
  - SDK/Client: `httpx` via `run_osm_speed_audit`
  - Auth: None
- Overpass API (`https://overpass-api.de/api/interpreter`) - Opt-in tags-only (`out tags 500;`) spot-checks capped at `<=10` ISO-2 codes per run with `1.5s` pacing
  - SDK/Client: `httpx` form POST via `fetch_overpass_speed_spot_checks`
  - Auth: None
- OSM Taginfo API v4 (`https://taginfo.openstreetmap.org/api/4/key/values`) - Opt-in `maxspeed`/`maxspeed:hgv`/`maxspeed:bus` way tag distributions
  - SDK/Client: `httpx` via `fetch_taginfo_maxspeed_distributions`
  - Auth: None

**Local Game, Steam & Desktop Integrations:**
- Steam Client & Library Discovery (`src/ets2_realism/paths.py`) - Reads Windows Registry (`HKCU\Software\Valve\Steam`, `HKLM\SOFTWARE\WOW6432Node\Valve\Steam`, `HKLM\SOFTWARE\Valve\Steam`), Windows Known Folder `FOLDERID_Documents` via `shell32`/`ole32` `ctypes`, macOS `Application Support`, Linux XDG/Flatpak/Snap/Proton (`compatdata/227300`), and parses `libraryfolders.vdf` (strictly capped at `1 MiB`, UNC paths rejected)
- Euro Truck Simulator 2 (`AppID 227300`) - Reads HashFS v1/v2 (`def.scs`, `locale.scs`, DLC archives), ZIP/SCS mod archives, `game.log.txt` active load order (`src/ets2_realism/merge/load_order.py`), and Steam Workshop mod content under `steamapps/workshop/content/227300/`
- SCS Workshop Uploader (`AppID 421800`) - Offline package validation enforces SCS error codes `00001`–`00010`, warnings `WARN 00001`/`00002`, `276x162` RGB JPEG icon rules, and `versions.sii` / `manifest.sii` contracts (`src/ets2_realism/validate/workshop.py`, `src/ets2_realism/validate/_manifest.py`). Actual Steam Workshop uploads are performed manually by the maintainer; zero Steam credentials exist in code or CI.
- GitHub CLI (`gh`) - Used by `.github/workflows/phase-a-release.yml`, `.github/workflows/osm-speed-audit.yml`, and end users (`README.md`) to download/upload rolling `snapshots-latest` releases, upsert the `release/phase-a-weekly` PR, and open/update/close rolling `osm-audit` issues.

## Data Storage

**Databases:**
- None (pure file-based JSON registries, baselines, and state lockfiles)

**File Storage:**
- Local filesystem + Git-tracked canonical JSON files:
  - `data/laws/countries/*.json` (225 ISO-2 statutory country law records) and `data/laws/speed_audit_allowlist.json`
  - `data/mappings/ets2_countries.json`, `data/mappings/country_aliases.json`, `data/mappings/currencies.json`
  - `data/curated/tier3_fuel_baselines.json`
  - `data/baselines/ets2_1.62_def/*.json` (extracted clean-room ETS2 `1.62` metadata)
  - `state/prices.lock.json` (canonical FX + fuel price lockfile with atomic temp-file replacement in `src/ets2_realism/normalize/lockfile.py`)
  - `state/published.json` (diff-gated SHA-256 release ledger in `src/ets2_realism/publish/ledger.py`)
  - `assets/icons/*.jpg` (pre-rendered `276x162` RGB JPEG icons)
  - All read-only registries, baselines, icons, and `prices.lock.json` are bundled into the wheel under `_ets2_realism_data` (`pyproject.toml`, resolved via `src/ets2_realism/paths.py`).
- Generated mod outputs written to user-specified `--out-dir` (default `dist/`): Workshop directories (`dist/workshop/`), local ZIPs (`dist/local/`), v1 realism snapshots + `SHA256SUMS.txt` (`dist/snapshots/`), and single-archive combo patches (`zz_ETS2_Realism_ComboPatch_{Summer,Winter}.scs`).

**Caching:**
- Persistent cross-run fallback cache: `state/prices.lock.json` retains previous live quotes on feed outages and enforces staleness windows (`14d` Tier 1, `45d` monthly, `105d` quarterly, `30d` fallback, `180d` Tier 3 curated in `src/ets2_realism/normalize/lockfile.py`)
- In-memory process caches: `functools.lru_cache` for checkout detection and `ExitStack`-managed `importlib.resources.as_file` materialization cache in `src/ets2_realism/paths.py`
- CI dependency cache: `astral-sh/setup-uv` with `enable-cache: true` in `.github/workflows/*.yml`

## Authentication & Identity

**Auth Provider:**
- None (no user accounts or interactive auth; CLI operates locally and offline for all build/validate/compose operations)
- **Upstream Feed Credentials:** 4 optional API keys/tokens (`TANKERKOENIG_API_KEY`, `EIA_API_KEY`, `OPINET_API_KEY`, `CNE_API_TOKEN`) read from environment variables; omitted keys trigger graceful silent skips with fallback to EC WOB / lockfile / Tier 3 baselines. Secrets are scrubbed from URLs and exception messages (`redact_url_secrets` in `src/ets2_realism/fetch/http.py`).
- **CI Authentication:** Ephemeral GitHub Actions `${{ github.token }}` passed as `GH_TOKEN` only to steps that read/write GitHub Releases, PRs, or Issues; read-only workflows set `persist-credentials: false` on `actions/checkout`. Zero Steam or Workshop secrets are stored in CI.

## Monitoring & Observability

**Error Tracking:**
- None (no Sentry, Datadog, or external telemetry SDK)
- Structured domain diagnostics: frozen Pydantic report DTOs (`FetchRunReport`, `LockAlert`, `ValidationReport`, `TaintScanReport`, `OsmSpeedAuditReport`, `ReleaseSummary`) serialized to JSON files (`dist/fetch_summary.json`, `dist/release_summary.json`, `dist/audit/osm_speed_drift_report.json`) and rendered into GitHub Actions Step Summaries (`$GITHUB_STEP_SUMMARY`), PR bodies, and rolling `osm-audit` GitHub Issues via `ets2-realism publish format-summary` (`src/ets2_realism/publish/workflow_summary.py`) and `ets2-realism audit format-summary` (`src/ets2_realism/audit/workflow_summary.py`).

**Logs:**
- No Python `logging` framework is used. CLI subcommands print human-readable status or `--json` payloads to `stdout` and errors/warnings to `stderr` (`src/ets2_realism/cli/*_cmd.py`), applying `redact_url_secrets()` on network-facing commands (`fetch_cmd.py`, `audit_cmd.py`).

## CI/CD & Deployment

**Hosting:**
- GitHub Releases (`MissionWAR/ets2-country-realism`, rolling public tag `snapshots-latest`) hosting verified `schema_version=1` `realism-snapshot-summer.json`, `realism-snapshot-winter.json`, and `SHA256SUMS.txt`
- GitHub Actions downloadable artifact `phase-a-release-bundle` for weekly validated Core Workshop roots, local ZIPs, snapshots, and changelogs
- Steam Workshop (Core & ProMods editions uploaded manually by maintainer via SCS Workshop Uploader, AppID `421800`)

**CI Pipeline:**
- GitHub Actions (all third-party actions pinned to immutable 40-char commit SHAs; zero inline Python in YAML; enforced by `tests/test_publish_workflow.py` and `tests/test_cli_scaffold.py`):
  - `.github/workflows/ci.yml` — Triggered on push to `master`/`main` and PRs; runs `ruff check`, `ruff format --check`, `basedpyright`, `pytest` (`COVERAGE_CORE=sysmon`, `>=85%` line coverage, offline markers), `ets2-realism audit taint`, offline wheel build, and isolated external-CWD wheel smoke tests
  - `.github/workflows/phase-a-release.yml` — Scheduled Fridays `06:00 UTC` (`cron: "0 6 * * 5"`) + `workflow_dispatch` (`force_run`); runs offline quality gates, `ets2-realism fetch`, diff-gated `ets2-realism publish release`, offline SCS Workshop/ZIP validation, `snapshot-verify`, uploads `phase-a-release-bundle`, updates rolling `snapshots-latest` GitHub Release, and creates/updates persistent `release/phase-a-weekly` PR
  - `.github/workflows/osm-speed-audit.yml` — Scheduled first Monday of each month `07:00 UTC` (`cron: "0 7 1-7 * 1"`) + `workflow_dispatch` (`iso2`, `overpass`); runs read-only `ets2-realism audit osm-speeds`, uploads `osm-speed-drift-report` artifact, and opens/updates/closes rolling `osm-audit` GitHub Issue with zero Git writes

## Environment Configuration

**Required env vars:**
- None required for offline builds, validation, ProMods compilation, or local map-combo composition.

**Optional env vars:**
- `ETS2_GAME_DIR` — Override auto-discovered ETS2 install directory (`src/ets2_realism/paths.py`)
- `ETS2_MOD_DIR` — Override auto-discovered ETS2 `mod/` directory (`src/ets2_realism/paths.py`)
- `ETS2_WORKSHOP_DIR` — Override auto-discovered Steam Workshop `content/227300` directory (`src/ets2_realism/paths.py`)
- `TANKERKOENIG_API_KEY` — Enables live Germany Tankerkönig fuel feed (`src/ets2_realism/fetch/national.py`)
- `EIA_API_KEY` — Enables live US EIA v2 fuel feed (`src/ets2_realism/fetch/global_tier1.py`)
- `OPINET_API_KEY` — Enables live South Korea KNOC Opinet fuel feed (`src/ets2_realism/fetch/global_tier1.py`)
- `CNE_API_TOKEN` — Enables live Chile CNE fuel feed (`src/ets2_realism/fetch/global_tier1.py`)
- `COVERAGE_CORE` — Set to `sysmon` for PEP 669 coverage runs (`.github/workflows/ci.yml`)
- `GH_TOKEN` — GitHub token used by `gh` CLI in `.github/workflows/phase-a-release.yml` and `.github/workflows/osm-speed-audit.yml`

**Secrets location:**
- GitHub Actions Repository Secrets (`TANKERKOENIG_API_KEY`, `EIA_API_KEY`, `OPINET_API_KEY`, `CNE_API_TOKEN`) configured under GitHub Settings -> Secrets and variables -> Actions. No `.env` or secret files exist in the repository.

## Webhooks & Callbacks

**Incoming:**
- None (workflows trigger solely via GitHub `push`, `pull_request`, `schedule` cron, and manual `workflow_dispatch`)

**Outgoing:**
- None (no webhook HTTP callbacks; CI updates GitHub Releases, PRs, and Issues directly via the `gh` CLI)

---

*Integration audit: 2026-12-13*
