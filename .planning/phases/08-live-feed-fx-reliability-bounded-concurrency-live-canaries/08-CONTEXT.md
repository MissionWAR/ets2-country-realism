# Phase 8: Live-Feed & FX Reliability, Bounded Concurrency & Live Canaries - Context

**Gathered:** 2026-12-02
**Status:** Ready for pre-plan check & planning
**Scope:** Requirements `FEED-01`, `FEED-02`, `FEED-03`, `FEED-04`, `FEED-05`

<domain>
## Phase Boundary

Phase 8 makes weekly live fuel and FX collection reliable, deterministic, and fast enough to run well inside CI budgets with zero PR `#1` alert noise, strict TLS hygiene, bounded concurrent HTTP fetching, and opt-in live-network canary verification. Specifically, it delivers:
- **PR `#1` Deterministic Feed Fixes (`FEED-01`):** Fix all 6 deterministically broken live feeds (`nl_cbs_80416ned`, `no_ssb_09654`, `fuel_prices_eu`, `ch_bfs_lik`, `sa_aramco`, `ar_energia`) against their live-verified upstream APIs/formats while retaining `CC BY 4.0` / BFS `OPEN-BY` attributions and strict TLS `verify=True`.
- **Extended FX Sanity Envelopes & Dual-Regime `excluded_providers` (`FEED-02`):** Update `IRR`/`VES`/`SYP` sanity bands and reference rates in `data/mappings/currencies.json` and add optional per-currency `excluded_providers` (and `regime_note`) support in `normalize/currencies.py` + `normalize/fx.py` (`SYP` excluding legacy-scale `fawazahmed0` post-2026-01-01 100:1 redenomination; `KPW` excluding state-peg `frankfurter_v2`) without weakening the 10% cross-validation gate on convertible currencies.
- **Tier 2 Retirement, Curated Tier 3 Refresh & Live `ubuntu-latest` Triage (`FEED-03`):** Completely remove the 5 persistently non-public-CA/WAF/HTML-broken Tier 2 portals (`ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, `za_dmre_cef`) without ever weakening TLS `verify=True`, add an explicit curated `RU` baseline and refresh `data/curated/tier3_fuel_baselines.json`, and triage `ar_energia`, `it_mimit`, `br_anp`, and `jp_meti` against live `ubuntu-latest` (demoting any persistently Azure-IP-blocked feed from the default pipeline for zero permanent weekly alert noise).
- **6-Stage `fetch/pipeline.py` & Bounded Concurrent HTTP Fetching (`FEED-04`):** Decompose `fetch/pipeline.py` into 6 typed internal stages and implement bounded two-stage `ThreadPoolExecutor` concurrency over one shared hardened sync `httpx.Client` wrapped in `_HostLimitedTransport(max_per_host=2)`, configurable `--max-workers` (`1..16`, default `8`, inline bypass at `1`), per-request `timeout: float | httpx.Timeout | None` overrides (including Tier 2 `10s`/1-retry caps), and strictly deterministic canonical output and alert ordering.
- **Opt-In `@pytest.mark.live_network` Canary Suite (`FEED-05`):** Register `live_network` in `pyproject.toml` (deselected by default via `addopts = ["-ra", "--strict-markers", "-m", "not live_network"]`) and implement `tests/test_live_canaries.py` verifying live Core FX, active EU/Global Tier 1 & Tier 2 feeds, `< 90s` concurrent dry-run fetch, and `westnordost` OSM speed rules.

Out of scope for Phase 8 (explicitly deferred to later v1.1 phases):
- Splitting `validate/workshop.py`, decomposing `merge/compose.py`, splitting `cli.py` into `cli/`, full `tests/test_cli_scaffold.py` modernization + automated `uv.lock` GPL-free gate, `tests/conftest.py` session fixtures, and `[tool.coverage.*]` `sysmon` config (**Phase 9**, `ARCH-01`..`ARCH-04`).
- GitHub Actions 40-char SHA pinning, `publish`/`audit` workflow summary CLI subcommands, CI wheel-smoke / `--cov-fail-under=85` workflow wiring, and v1.1 docs/config sync (**Phase 10**, `CI-01`..`CI-04`).
- Weakening TLS `verify=True`, installing non-public state root CAs, adding paid proxies/headless browsers, or scraping non-open sites (`GlobalPetrolPrices.com`, `MyLPG.eu`, `IEA`).

</domain>

<decisions>
## Implementation Decisions

### 1. PR `#1` Live-Feed Fixes & `fuel_prices_eu` Scope (`FEED-01`)
- **D-01 — Deterministic Upstream API/Parser Fixes (5 Ready + 1 Pre-Plan Checked):**
  - `nl_cbs_80416ned` (`src/ets2_realism/fetch/national.py`): Replace `$orderby=Perioden%20desc&$top=5` (ignored by CBS OData v3) with dynamic `$filter=Perioden%20ge%20'{cutoff_yyyymmdd}'&$top=100` using a 30-day lookback window and a single 90-day fallback retry if `value` is empty; keep `now_date: date | None = None` injectable for deterministic unit tests.
  - `no_ssb_09654` (`src/ets2_realism/fetch/national.py`): Update `NO_SSB_09654_URL` to include non-eliminable PxWebApi v2 dimensions: `valueCodes[PetroleumProd]=*&valueCodes[ContentsCode]=Priser&valueCodes[Tid]=top(3)` (existing JSON-stat2 parser unchanged).
  - `ch_bfs_lik` (`src/ets2_realism/fetch/tier2_portals.py`): Replace retired PxWeb cube (`px-x-0501000000_105.px`) with official BFS DAM asset `su-d-05.02.91` `.xlsx` (`OPEN-BY`, `dam-api.bfs.admin.ch`, adding `www.bfs.admin.ch` if asset-page fallback is used), parsed via `openpyxl` + `validate_ooxml_zip_safety()` for `Bleifrei 95`, `Bleifrei 98`, and `Diesel` (CHF/L). **Pre-plan requirement:** Download and inspect one live copy of `su-d-05.02.91` `.xlsx` during Phase 8 research/pre-plan to confirm exact sheet names and date/column layout before finalizing the parser and offline unit fixture.
  - `sa_aramco` (`src/ets2_realism/fetch/tier2_portals.py`): Retain HTML `<table>` scanning and add block-sequence scanning over `extract_html_text(html)` pairing adjacent price tokens with `Gasoline 91` -> `petrol_92`, `Gasoline 95` -> `petrol_95`, `Gasoline 98` -> `petrol_98`, and `Diesel` -> `diesel` (explicitly skipping `Kerosene`).
  - `ar_energia` (`src/ets2_realism/fetch/global_tier1.py`): Fix CKAN package slug to `precios-en-surtidor`, rewrite `http://` -> `https://` in `_discover_ar_energia_csv_url()` **only** when the hostname is in `AR_ENERGIA_ALLOWED_HOSTS` before calling `validate_https_url()`, and pass a `40.0s` per-request timeout on CKAN + CSV fetches.
- **D-02 — `fuel_prices_eu` Migration to Official Open D2 Research Dataset *(2026-12-02 Live Pre-Plan Amendment)*:**
  - **Live upstream change verified `2026-12-02`:** Both `/live/api.php?action=summary` and `/live/board_now.php` now return `HTTP 403` (`"This endpoint is for internal fuel-prices.eu site use only. No public API is offered. Open EU weekly research data: https://www.fuel-prices.eu/research/"`). Per clean-room/access-control rules, do NOT spoof headers or scrape restricted `/live/` endpoints.
  - Switch `FUEL_PRICES_EU_URL` from `/board_now.php` (404) to the official, unauthenticated, daily-rebuilt, `CC BY 4.0` D2 dataset: `https://www.fuel-prices.eu/research/data/d2-national-daily/fp-d2-national-daily.csv.gz` (verified live `2026-12-02`: HTTP 200, `137.8 kB`, rebuilt every morning).
  - Decompress with a bounded decompression cap via `gzip.GzipFile` + `read_stream_bounded()` (gzip-bomb guard), strip trailing `#` metadata comment lines, skip rows whose `source_terms` state `"does not grant a licence"` (excludes `GB` UK Fuel Finder, already covered under OGL v3.0 by `uk_desnz`), and map `fuel` values to our 5 grades in EUR/L (`mean_eur`, fallback `median_eur`): `diesel` -> `diesel`, `sp95`/`petrol95`/`e10` -> `petrol_95` (preferring `sp95` over `e10` on same date), `sp98`/`petrol_premium`/`e5` -> `petrol_98`, `gpl`/`lpg` -> `lpg`, `e85` -> `e85` (ignoring `diesel_premium`/`hvo`). Prefer latest full-coverage (`flag == ""`) date per `(country_code, grade)`.
  - Preserve `"Data: fuel-prices.eu, CC BY 4.0"` attribution in `RawCountryFuelQuote.license` / license metadata.
  - Keep `fuel_prices_eu` at `_FEED_PRECEDENCE = 10` so EC WOB (`30`), Tier 1 national (`40`), and Tier 2 (`25`) win the primary entry while `fuel_prices_eu` automatically supplements missing grades (e.g., 4-grade `IT` `diesel`/`petrol_95`/`petrol_98`/`lpg`, plus `DK`, `GR`, `HR`, `RO`, `SI`).
- **D-03 — `fuel_prices_eu` `fallback_used` Semantics for Non-EU Markets (`IS` + Future Non-EU):**
  - Treat `fuel_prices_eu` as a primary live source (`fallback_used=False`, counted in `countries_updated`) for **all non-EU27 territories** it covers (i.e. `iso2 not in EU27_ISO2S` — currently `IS` in D2 plus any future open-licensed non-EU markets re-added to D2 such as `AU`/`CH`), and mark `fallback_used=True` **only** when `fuel_prices_eu` acts as a fallback for an EU-27 member state whose EC WOB / national Tier 1 feed failed. (`AU` is currently excluded from D2 pending license review and stays cleanly on `tier3_fuel_baselines.json`.)

### 2. Extended FX Sanity Bands & Dual-Regime `excluded_providers` (`FEED-02`)
- **D-04 — Updated FX Envelopes & Optional `excluded_providers` Schema:**
  - Update `data/mappings/currencies.json` (and `CurrencyMetadataEntry` in `src/ets2_realism/normalize/currencies.py`) with optional `excluded_providers: tuple[str, ...] = ()` (or `list[str]`, normalized/immutable on the frozen Pydantic model) and optional `regime_note: str | None = None`:
    - `IRR`: `reference_rate_per_eur: 2140000.0`, `sanity_min: 400000.0`, `sanity_max: 6000000.0`
    - `VES`: `reference_rate_per_eur: 1012.0`, `sanity_min: 200.0`, `sanity_max: 5000.0`
    - `SYP`: `reference_rate_per_eur: 135.0`, `sanity_min: 70.0`, `sanity_max: 350.0`, `excluded_providers: ["fawazahmed0"]` (2026-01-01 100:1 redenomination; `fawazahmed0` lags on legacy 100× scale)
    - `KPW`: `reference_rate_per_eur: 985.0`, `sanity_min: 500.0`, `sanity_max: 2500.0`, `excluded_providers: ["frankfurter_v2"]` (permanent 592% dual-regime split vs DPRK official peg)
  - In `src/ets2_realism/normalize/fx.py` (`_validate_single_currency`):
    1. Skip any provider listed in `excluded_providers` for that currency **before** sanity checks (emitting zero `fx_sanity_rejected` or `fx_divergence_rejected` alerts for excluded providers).
    2. When `PRIMARY_FX_PROVIDER` is intentionally in `excluded_providers` (as for `KPW`) and a non-excluded validator passes sanity checks, treat that validator as the intentional single live source (`fallback_used=False`, zero `fx_primary_fallback` warning).
    3. Preserve the strict 10% (`DIVERGENCE_REJECT_PCT`) cross-validation gate unchanged on all convertible currencies.

### 3. Tier 2 Retirement, Curated Tier 3 Refresh & Live `ubuntu-latest` Triage (`FEED-03`)
- **D-05 — Complete Removal of 5 Defunct Tier 2 Portals:**
  - Remove `ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, and `za_dmre_cef` **completely** — delete their scraper functions, helper functions, URL/host constants, `fetch/__init__.py` exports, `_FEED_PRECEDENCE` entries, `MONTHLY_LIVE_SOURCES` entries, and defunct unit tests.
  - Narrow `TIER2_PORTAL_FEED_NAMES` and `fetch_all_tier2_portals()` to the **5 active Tier 2 portals**: `is_gasvaktin`, `ch_bfs_lik`, `md_anre`, `mk_erc`, `sa_aramco`.
  - Never weaken TLS `verify=True` or add non-public state root CAs.
- **D-06 — Explicit Curated `RU` Tier 3 Baseline & Refresh of `tier3_fuel_baselines.json`:**
  - Add an explicit `CC BY 4.0` curated `RU` entry to `data/curated/tier3_fuel_baselines.json` and refresh `verified_date` and curated EUR/L prices for `RU`, `AE`, `IL`, `NG`, `ZA` (plus any triage countries demoted from live CI).
  - Ensure territories explicitly curated in `tier3_fuel_baselines.json` (including `RU`, even though `RU` is in the 36 Vanilla baseline countries) resolve to `source="tier3_curated_baseline"` (`license="CC BY 4.0"`, `data_date=t3_entry.verified_date`, 180-day `TIER3_CURATED_STALE_DAYS` staleness window) rather than falling back to `baseline_1.62_seeded` (30-day `stale_fallback` window) or emitting `price_lockfile_retained` alerts when migrating away from retired `ru_rosstat` / `ae_moei` / `il_moe` / `ng_nbs` / `za_dmre_cef` lockfile entries.
- **D-07 — Live `ubuntu-latest` Triage & Clean Demotion for `it_mimit`, `ar_energia`, `br_anp`, `jp_meti`:**
  - Tune `it_mimit` (`httpx.Timeout(connect=10.0, read=45.0, write=10.0, pool=10.0)` + `Accept: text/csv,*/*;q=0.8` + `Accept-Language: it-IT,it;q=0.9`), `ar_energia` (`40.0s` timeout + fixed slug/HTTPS upgrade), `br_anp` (`Accept` + `Accept-Language: pt-BR,pt;q=0.9`), and `jp_meti` (`Accept` + `Accept-Language: ja,en;q=0.8`).
  - Verify all 4 feeds against live `ubuntu-latest` (GitHub Actions Azure runner IPs) during Phase 8 verification/triage.
  - For any feed confirmed persistently blocked/timed-out on Azure runner IPs: **remove it from the default `run_price_fetch()` schedule** (so weekly CI runs emit **0 permanent warning alerts**, relying cleanly on `tier3_fuel_baselines.json` for `BR`/`JP`/`AR` and EC WOB + `fuel_prices_eu` 4-grade summary for `IT`), while **keeping its working standalone `fetch_*()` helper callable locally** (and re-exported for manual/residential use rather than deleting working parsers).

### 4. Bounded Concurrency, Per-Request Timeouts & 6-Stage `fetch/pipeline.py` (`FEED-04`)
- **D-08 — `_HostLimitedTransport(max_per_host=2)` & Per-Request Timeouts (`fetch/http.py`):**
  - Add `_SemaphoreReleasingStream` and `_HostLimitedTransport(max_per_host: int = DEFAULT_MAX_CONCURRENT_PER_HOST)` (`DEFAULT_MAX_CONCURRENT_PER_HOST = 2`) in `src/ets2_realism/fetch/http.py`.
  - Update `create_http_client()` to accept optional `max_connections: int | None = None` and `max_per_host: int = DEFAULT_MAX_CONCURRENT_PER_HOST`, wrapping **both** real `httpx.HTTPTransport(verify=True, limits=httpx.Limits(max_connections=max(24, max_connections or 24), max_keepalive_connections=16))` and injected test `transport` (e.g., `httpx.MockTransport`) in `_HostLimitedTransport` while preserving existing call-site compatibility.
  - Add optional `timeout: float | httpx.Timeout | None = None` to `fetch_bytes_with_retry()`, `_post_bytes_with_retry()`, `post_form_bytes_with_retry()`, and `post_json_bytes_with_retry()` (validating finite positive floats or `httpx.Timeout`, passing `httpx.USE_CLIENT_DEFAULT` when `None`).
  - Set Tier 2 defaults: `TIER2_DEFAULT_TIMEOUT_SECONDS = 10.0` and `TIER2_DEFAULT_MAX_RETRIES = 1`, passing `min(timeout, TIER2_DEFAULT_TIMEOUT_SECONDS)` from `pipeline.py` so tighter CLI `--timeout` values are respected.
- **D-09 — 6-Stage `fetch/pipeline.py` & Full `max_workers` Threading:**
  - Decompose `run_price_fetch()` into 6 typed internal stages (`~75` LOC orchestrator) while preserving all public and test monkeypatch seams (`fetch.pipeline.{run_price_fetch,create_http_client,fetch_fuel_prices_eu,...}`):
    1. Input/context setup & offline seed / `--fx-only` routing
    2. Stage 1 concurrent FX fetch (`ThreadPoolExecutor(max_workers=min(max_workers, 4))`) & FX cross-validation gate
    3. Stage 2 concurrent independent fuel feeds (`ThreadPoolExecutor(max_workers=max_workers)`, fixed canonical slot submission, gathered via `[fut.result() for fut in futures]` — **never** `as_completed()`) + Stage 2b conditional sequential `fionnhughes_ec_wob` fallback inserted in its canonical slot
    4. Provider status & outage alert compilation + EU Tier 1 total-outage abort gate
    5. Deterministic single-threaded candidate precedence, supplemental-grade merging & Tier 3/lockfile fallback resolution across `sorted(ALL_LOCKFILE_TERRITORY_ISO2S)`
    6. Staleness evaluation, canonical alert sorting (`(severity, code, scope, detail)`), atomic lockfile write & `FetchRunReport` assembly
  - Thread `max_workers: int = DEFAULT_FETCH_MAX_WORKERS` (`DEFAULT_FETCH_MAX_WORKERS = 8`, validated `1 <= max_workers <= 16`, bypassing `ThreadPoolExecutor` inline when `max_workers == 1`) through `run_price_fetch()`, `run_fx_only_fetch()`, `fetch_all_fx_quotes()`, `fetch_all_national_feeds()`, `fetch_all_global_tier1_feeds()`, and `fetch_all_tier2_portals()`.
  - Keep `de_tankerkoenig`'s internal 5-city loop sequential inside its worker thread.
  - Expose `--max-workers` (`type=int`, default `8`, validated `1..16` with clean CLI exit code `1` on invalid values) on `ets2-realism fetch` in `src/ets2_realism/cli.py`.

### 5. Opt-In `@pytest.mark.live_network` Canaries (`FEED-05`)
- **D-10 — Offline-Default Marker & Canary Failure Policy (`pyproject.toml`, `tests/test_live_canaries.py`):**
  - Update `[tool.pytest.ini_options]` in `pyproject.toml`:
    - `addopts = ["-ra", "--strict-markers", "-m", "not live_network"]`
    - Register marker: `"live_network: opt-in live HTTPS canary tests against upstream FX/fuel/OSM endpoints (deselected by default)"`
  - Keep default `pytest` / `uv run --offline pytest` 100% offline with zero network calls; update `tests/test_cli_scaffold.py` minimally if needed for `pyproject.toml` lockstep (deferring full `ARCH-03` modernization to Phase 9).
  - Implement `tests/test_live_canaries.py` (`pytestmark = pytest.mark.live_network`, module-scoped `create_http_client(timeout=20.0)`) aligned with the post-PR `#1` active feed set:
    - **Strict FAIL:** Core FX providers (`frankfurter_v2`, `ecb_daily_xml`, `fawazahmed0`, `cbr_daily_xml`, and `cross_validate_fx_rates()` with zero `fx_divergence_halt`/`fx_sanity_rejected` errors), active EU & Global Tier 1 feeds, `fuel_prices_eu` (D2 daily CSV.GZ `fp-d2-national-daily.csv.gz` incl. 4-grade `IT` + `DK`/`GR`/`HR`/`RO`/`SI`), `is_gasvaktin`, `ch_bfs_lik` (BFS DAM `.xlsx`), `DEFAULT_WESTNORDOST_RULES_URL` OSM speed rules, and end-to-end concurrent dry-run `run_price_fetch(lock_path=tmp_path / "prices.lock.json", write_lock=False, max_workers=8)` completing in `< 90.0s` with zero `error`-severity alerts.
    - **Skip when env var unset / Strict FAIL when set:** Optional keyed feeds (`de_tankerkoenig`, `us_eia_v2`, `kr_opinet`, `cl_cne`), verifying secrets never leak into `res.error` or serialized reports.
    - **WAF-sensitive active Tier 2 portals (`md_anre`, `mk_erc`, `sa_aramco`):** **Strict FAIL** on parser/selector/encoding drift (`tier2_selector_drift`, `tier2_encoding_error`), and diagnostic `pytest.xfail(reason=...)` **only** on transient HTTP `403`/`429` rate-limiting (`tier2_rate_limited`).

### Agent's Discretion
- Exact internal helper names and typed stage dataclasses in `src/ets2_realism/fetch/pipeline.py` (while preserving all existing public exports and monkeypatch targets).
- Exact BFS DAM `su-d-05.02.91` `.xlsx` row/sheet parser details (to be determined empirically from the live `.xlsx` download during Phase 8 pre-plan research).
- Exact wording of `regime_note` strings in `data/mappings/currencies.json` and `source_note` updates in `data/curated/tier3_fuel_baselines.json`.
- Exact concurrency test structures (barrier-based parallelism proof, randomized delay byte-identical determinism proof, per-host in-flight peak counter) in `tests/test_fetch_http.py` and `tests/test_fetch_pipeline.py`.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before researching, planning, or executing Phase 8:**

### Project & Milestone Specs
- `.planning/PROJECT.md` — Core value, v1.1 live-feed reliability & concurrency goals, clean-room/license invariants.
- `.planning/REQUIREMENTS.md` — Requirements `FEED-01`..`FEED-05` and Out-of-Scope boundaries (no TLS weakening, no `CC BY-NC-ND`/`CC BY-SA` scraping).
- `.planning/ROADMAP.md` — Phase 8 goal, 5 success criteria, pre-plan check requirements (BFS DAM `su-d-05.02.91` `.xlsx` + live `ubuntu-latest` triage), and handoff boundaries to Phases 9–10.
- `.planning/STATE.md` — Locked v1.0 and v1.1 architectural decisions.

### v1.1 Research Blueprints
- `.planning/research/v1.1-LIVE-FEEDS.md` — Root-cause analysis and exact fix specifications for all 15 PR `#1` alerts (`nl_cbs_80416ned`, `no_ssb_09654`, `fuel_prices_eu`, `ch_bfs_lik`, `sa_aramco`, `ar_energia`, `IRR`/`VES`/`SYP`/`KPW`, 5 Tier 2 → Tier 3 reclassifications, and 3 conditional CI-triage feeds).
- `.planning/research/v1.1-PACKAGING-CONCURRENCY.md` — Section `3` (`_HostLimitedTransport`, `_SemaphoreReleasingStream`, per-request timeout, Tier 2 `10s`/1-retry budget, two-stage `ThreadPoolExecutor` deterministic pipeline) and Section `4` (`pyproject.toml` `live_network` marker & `tests/test_live_canaries.py` matrix).
- `.planning/research/v1.1-SUMMARY.md` — Sections `2.2`, `2.3`, `4`, and `5` (cross-cutting pitfalls, monkeypatch seams, pre-plan checks).

### Existing Source, Data & Test Files
- `pyproject.toml`, `data/mappings/currencies.json`, `data/curated/tier3_fuel_baselines.json`, `state/prices.lock.json`
- `src/ets2_realism/normalize/currencies.py`, `src/ets2_realism/normalize/fx.py`, `src/ets2_realism/normalize/lockfile.py`, `src/ets2_realism/normalize/fuel.py`
- `src/ets2_realism/fetch/__init__.py`, `src/ets2_realism/fetch/http.py`, `src/ets2_realism/fetch/fx.py`, `src/ets2_realism/fetch/ec_bulletin.py`, `src/ets2_realism/fetch/national.py`, `src/ets2_realism/fetch/global_tier1.py`, `src/ets2_realism/fetch/tier2_portals.py`, `src/ets2_realism/fetch/pipeline.py`
- `src/ets2_realism/cli.py` (`_handle_fetch`, `fetch_parser`)
- `tests/test_fetch_http.py`, `tests/test_fetch_fx.py`, `tests/test_fetch_ec_and_national.py`, `tests/test_global_tier1.py`, `tests/test_tier2_portals.py`, `tests/test_fetch_pipeline.py`, `tests/test_normalize_fx.py`, `tests/test_cli_scaffold.py`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets & Patterns
- `src/ets2_realism/fetch/ec_bulletin.py:69-99` — Already defines `_EU27_ISO2S` (all 27 EU member states), reusable (or exported as `EU27_ISO2S`) so `fetch/pipeline.py` can cleanly distinguish EU-27 fallback usage vs non-EU primary live usage for `fuel_prices_eu` (D-03).
- `src/ets2_realism/fetch/_parsing.py` — Already provides `validate_ooxml_zip_safety()`, `extract_iso_date()`, and `parse_positive_float()` (updated in Phase 6 to use 64 KiB `read_stream_bounded()`), ready for `ch_bfs_lik` BFS DAM `.xlsx` parsing.
- `src/ets2_realism/fetch/_html.py` — Already provides `extract_html_text()` and `decode_with_fallbacks()`, already imported in `tier2_portals.py` for `sa_aramco`'s heading/card block parser.
- `src/ets2_realism/normalize/fx.py:294-296` — Already handles intentional single-source extended currencies with `fallback_used = False` and zero `fx_primary_fallback` warning, giving a clean seam for `excluded_providers` (D-04).

### Critical Code Seams Discovered During Scouting
- **`RU` Tier 3 Baseline Precedence (`normalize/lockfile.py:268-291` & `fetch/pipeline.py:604-663`):** `seed_initial_lockfile()` currently checks `if iso2 in baseline_eur_by_iso2:` *before* `elif iso2 in tier3_baselines:`, and `pipeline.py` preserves `previous_entry.source` (`baseline_1.62_seeded`) when refreshing from `t3_entry`. Because `RU` is in the 36 Vanilla countries (`baseline_eur_by_iso2`), adding `RU` to `tier3_fuel_baselines.json` requires updating both seams so explicitly curated Tier 3 entries win over `baseline_1.62_seeded` and retire stale lockfile entries from removed Tier 2 scrapers (`ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, `za_dmre_cef`) cleanly into `tier3_curated_baseline` without emitting `price_lockfile_retained` or 30-day `stale_fallback` alerts.
- **`httpx.MockTransport` Shared-Client Seam (`tests/test_fetch_pipeline.py`):** Existing tests inject a single `httpx.MockTransport` into `run_price_fetch(..., transport=...)` and monkeypatch module-level attributes on `ets2_realism.fetch.pipeline`. Wrapping `transport` in `_HostLimitedTransport` on one shared `httpx.Client` preserves 100% compatibility and makes `max_per_host` enforcement unit-testable offline.
- **Frozen Pydantic & Strict Typing:** All models use `ConfigDict(strict=True, frozen=True, extra="forbid")`, `basedpyright` runs in `strict` mode on Python `3.12`, and `ruff` checks `E, F, I, UP, B, SIM, RUF`.

### Integration Points
- Phase 9 (`ARCH-02`) will split `cli.py` into `src/ets2_realism/cli/`; adding `--max-workers` in Phase 8 ensures `cli/fetch_cmd.py` splits cleanly once with its final flag set.
- Phase 9 (`ARCH-03`) will modernize `tests/test_cli_scaffold.py`; Phase 8 should only make minimal lockstep updates if required.
- Phase 10 (`CI-01`, `CI-02`, `CI-03`) will harden `.github/workflows/phase-a-release.yml`; because `--max-workers` defaults to `8`, weekly CI automatically benefits from Phase 8 concurrency without requiring workflow YAML churn in Phase 8.

</code_context>

<deferred>
## Deferred Ideas

- Opt-in CLI flag (e.g. `--include-cloud-blocked`) to re-enable Azure-IP-blocked feeds from CLI — not needed for Phase 8; demoted feeds remain callable via their standalone Python `fetch_*()` helpers while default `run_price_fetch()` stays alert-free in CI.
- Updating `.github/workflows/phase-a-release.yml` to replace inline Python heredocs or pin 40-char Action SHAs — kept in **Phase 10 (`CI-01`, `CI-02`)**.
- Full `tests/test_cli_scaffold.py` modernization and automated `uv.lock` GPL-free dependency gate — kept in **Phase 9 (`ARCH-03`)**.
- Paid proxies or headless browser scrapers for WAF-blocked government portals (`br_anp`, `jp_meti`, `ae_moei`, `il_moe`) — permanently out of scope (`tier3_fuel_baselines.json` handles them cleanly).

</deferred>

---
*Phase: 08-live-feed-fx-reliability-bounded-concurrency-live-canaries*
*Context gathered: 2026-12-02*
