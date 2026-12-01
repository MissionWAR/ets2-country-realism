# Phase 8: Live-Feed & FX Reliability, Bounded Concurrency & Live Canaries - Research

**Researched:** 2026-12-02
**Domain:** Hardened HTTPS live-feed ingestion, multi-provider FX cross-validation, bounded concurrent `httpx` transport, deterministic pipeline orchestration, and opt-in live-network pytest canaries
**Confidence:** HIGH (all in-repo contracts, `httpx 0.28.1` / `pydantic 2.14.3` / `openpyxl 3.1.5` behavior, and live BFS DAM `su-d-05.02.91` `.xlsx` layout verified directly; one pre-execution check flagged on `fuel-prices.eu/api/docs` policy update plus planned `ubuntu-latest` CI triage for 4 cloud-IP-sensitive feeds)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### 1. PR `#1` Live-Feed Fixes & `fuel_prices_eu` Scope (`FEED-01`)
- **D-01 — Deterministic Upstream API/Parser Fixes (5 Ready + 1 Pre-Plan Checked):**
  - `nl_cbs_80416ned` (`src/ets2_realism/fetch/national.py`): Replace `$orderby=Perioden%20desc&$top=5` (ignored by CBS OData v3) with dynamic `$filter=Perioden%20ge%20'{cutoff_yyyymmdd}'&$top=100` using a 30-day lookback window and a single 90-day fallback retry if `value` is empty; keep `now_date: date | None = None` injectable for deterministic unit tests.
  - `no_ssb_09654` (`src/ets2_realism/fetch/national.py`): Update `NO_SSB_09654_URL` to include non-eliminable PxWebApi v2 dimensions: `valueCodes[PetroleumProd]=*&valueCodes[ContentsCode]=Priser&valueCodes[Tid]=top(3)` (existing JSON-stat2 parser unchanged).
  - `ch_bfs_lik` (`src/ets2_realism/fetch/tier2_portals.py`): Replace retired PxWeb cube (`px-x-0501000000_105.px`) with official BFS DAM asset `su-d-05.02.91` `.xlsx` (`OPEN-BY`, `dam-api.bfs.admin.ch`, adding `www.bfs.admin.ch` if asset-page fallback is used), parsed via `openpyxl` + `validate_ooxml_zip_safety()` for `Bleifrei 95`, `Bleifrei 98`, and `Diesel` (CHF/L). **Pre-plan requirement:** Download and inspect one live copy of `su-d-05.02.91` `.xlsx` during Phase 8 research/pre-plan to confirm exact sheet names and date/column layout before finalizing the parser and offline unit fixture.
  - `sa_aramco` (`src/ets2_realism/fetch/tier2_portals.py`): Retain HTML `<table>` scanning and add block-sequence scanning over `extract_html_text(html)` pairing adjacent price tokens with `Gasoline 91` -> `petrol_92`, `Gasoline 95` -> `petrol_95`, `Gasoline 98` -> `petrol_98`, and `Diesel` -> `diesel` (explicitly skipping `Kerosene`).
  - `ar_energia` (`src/ets2_realism/fetch/global_tier1.py`): Fix CKAN package slug to `precios-en-surtidor`, rewrite `http://` -> `https://` in `_discover_ar_energia_csv_url()` **only** when the hostname is in `AR_ENERGIA_ALLOWED_HOSTS` before calling `validate_https_url()`, and pass a `40.0s` per-request timeout on CKAN + CSV fetches.
- **D-02 — `fuel_prices_eu` Migration to `/live/api.php?action=summary`:**
  - Switch `FUEL_PRICES_EU_URL` from `/board_now.php` (404) to `https://www.fuel-prices.eu/live/api.php?action=summary` (avoiding `/live/board_now.php`'s corrupt `DE: 1.009` quote).
  - Map all 5 multi-grade fields from `fuels.{diesel, sp95, sp98, gpl, e85}.avg` (`diesel`, `petrol_95`, `petrol_98`, `lpg`, `e85`) in EUR/L using each country's `last_fetched_iso` for `data_date`.
  - Preserve `"Data: fuel-prices.eu, CC BY 4.0"` attribution in `RawCountryFuelQuote.license` / license metadata.
  - Keep `fuel_prices_eu` at `_FEED_PRECEDENCE = 10` so EC WOB (`30`), Tier 1 national (`40`), and Tier 2 (`25`) win the primary entry while `fuel_prices_eu` automatically supplements missing grades (e.g., `IT` `petrol_98`/`lpg`, plus `DK`, `GR`, `HR`, `SI`).
- **D-03 — `fuel_prices_eu` `fallback_used` Semantics for Non-EU Markets (`AU` + Future Non-EU):**
  - Treat `fuel_prices_eu` as a primary live source (`fallback_used=False`, counted in `countries_updated`) for **all non-EU27 territories** it covers (including `AU` and non-EU Europe/ProMods territories — i.e. `iso2 not in EU27_ISO2S`), and mark `fallback_used=True` **only** when `fuel_prices_eu` acts as a fallback for an EU-27 member state whose EC WOB / national Tier 1 feed failed.

#### 2. Extended FX Sanity Bands & Dual-Regime `excluded_providers` (`FEED-02`)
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

#### 3. Tier 2 Retirement, Curated Tier 3 Refresh & Live `ubuntu-latest` Triage (`FEED-03`)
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

#### 4. Bounded Concurrency, Per-Request Timeouts & 6-Stage `fetch/pipeline.py` (`FEED-04`)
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

#### 5. Opt-In `@pytest.mark.live_network` Canaries (`FEED-05`)
- **D-10 — Offline-Default Marker & Canary Failure Policy (`pyproject.toml`, `tests/test_live_canaries.py`):**
  - Update `[tool.pytest.ini_options]` in `pyproject.toml`:
    - `addopts = ["-ra", "--strict-markers", "-m", "not live_network"]`
    - Register marker: `"live_network: opt-in live HTTPS canary tests against upstream FX/fuel/OSM endpoints (deselected by default)"`
  - Keep default `pytest` / `uv run --offline pytest` 100% offline with zero network calls; update `tests/test_cli_scaffold.py` minimally if needed for `pyproject.toml` lockstep (deferring full `ARCH-03` modernization to Phase 9).
  - Implement `tests/test_live_canaries.py` (`pytestmark = pytest.mark.live_network`, module-scoped `create_http_client(timeout=20.0)`) aligned with the post-PR `#1` active feed set:
    - **Strict FAIL:** Core FX providers (`frankfurter_v2`, `ecb_daily_xml`, `fawazahmed0`, `cbr_daily_xml`, and `cross_validate_fx_rates()` with zero `fx_divergence_halt`/`fx_sanity_rejected` errors), active EU & Global Tier 1 feeds, `fuel_prices_eu` (`/live/api.php?action=summary` incl. `AU` + `IT`), `is_gasvaktin`, `ch_bfs_lik` (BFS DAM `.xlsx`), `DEFAULT_WESTNORDOST_RULES_URL` OSM speed rules, and end-to-end concurrent dry-run `run_price_fetch(lock_path=tmp_path / "prices.lock.json", write_lock=False, max_workers=8)` completing in `< 90.0s` with zero `error`-severity alerts.
    - **Skip when env var unset / Strict FAIL when set:** Optional keyed feeds (`de_tankerkoenig`, `us_eia_v2`, `kr_opinet`, `cl_cne`), verifying secrets never leak into `res.error` or serialized reports.
    - **WAF-sensitive active Tier 2 portals (`md_anre`, `mk_erc`, `sa_aramco`):** **Strict FAIL** on parser/selector/encoding drift (`tier2_selector_drift`, `tier2_encoding_error`), and diagnostic `pytest.xfail(reason=...)` **only** on transient HTTP `403`/`429` rate-limiting (`tier2_rate_limited`).

### Agent's Discretion
- Exact internal helper names and typed stage dataclasses in `src/ets2_realism/fetch/pipeline.py` (while preserving all existing public exports and monkeypatch targets).
- Exact BFS DAM `su-d-05.02.91` `.xlsx` row/sheet parser details (to be determined empirically from the live `.xlsx` download during Phase 8 pre-plan research).
- Exact wording of `regime_note` strings in `data/mappings/currencies.json` and `source_note` updates in `data/curated/tier3_fuel_baselines.json`.
- Exact concurrency test structures (barrier-based parallelism proof, randomized delay byte-identical determinism proof, per-host in-flight peak counter) in `tests/test_fetch_http.py` and `tests/test_fetch_pipeline.py`.

### Deferred Ideas (OUT OF SCOPE)
- Opt-in CLI flag (e.g. `--include-cloud-blocked`) to re-enable Azure-IP-blocked feeds from CLI — not needed for Phase 8; demoted feeds remain callable via their standalone Python `fetch_*()` helpers while default `run_price_fetch()` stays alert-free in CI.
- Updating `.github/workflows/phase-a-release.yml` to replace inline Python heredocs or pin 40-char Action SHAs — kept in **Phase 10 (`CI-01`, `CI-02`)**.
- Full `tests/test_cli_scaffold.py` modernization and automated `uv.lock` GPL-free dependency gate — kept in **Phase 9 (`ARCH-03`)**.
- Paid proxies or headless browser scrapers for WAF-blocked government portals (`br_anp`, `jp_meti`, `ae_moei`, `il_moe`) — permanently out of scope (`tier3_fuel_baselines.json` handles them cleanly).
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| FEED-01 | Fix all 6 deterministically broken live feeds surfaced by PR `#1`: `nl_cbs_80416ned`, `no_ssb_09654`, `fuel_prices_eu`, `ch_bfs_lik`, `sa_aramco`, `ar_energia` | Live-verified BFS DAM `su-d-05.02.91` `.xlsx` layout & parser spec (§4.1); raw-URL `$filter` OData v3 pitfall & 30d/90d lookback + `now_date` injection (§4.2); PxWebApi v2 `NO_SSB_09654_URL` (§4.3); `fuel_prices_eu` `/live/api.php?action=summary` dual-shape parser + `EU27_ISO2S` `fallback_used` rule (§4.4); `sa_aramco` price-before-label priority parser avoiding Kerosene bleed (§4.5); `ar_energia` allowlisted `http://`→`https://` scheme upgrade + `40s` timeout (§4.6) |
| FEED-02 | Update live-verified extended FX sanity envelopes (`IRR`, `VES`) and add optional per-currency `excluded_providers` (`SYP` excluding `fawazahmed0`; `KPW` excluding `frankfurter_v2`) without weakening 10% cross-validation on convertible currencies | Verified Pydantic v2 `strict=True` `list[str]` vs `tuple[str, ...]` coercion trap (§5.1); exact `data/mappings/currencies.json` canonical JSON round-trip contract with `tests/test_global_registry_expansion.py` (§5.2); exact `_validate_single_currency` exclusion/promotion logic preserving `fx_sanity_rejected` on non-excluded providers (§5.3) |
| FEED-03 | Cleanly reclassify 5 persistently broken Tier 2 portals (`ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, `za_dmre_cef`) to Tier 3 without weakening TLS `verify=True`, refresh `data/curated/tier3_fuel_baselines.json`, and triage `ar_energia`, `it_mimit`, `br_anp`, `jp_meti` on live `ubuntu-latest` | Complete codebase reference audit across `fetch/`, `normalize/`, `publish/changelog.py`, and 5 test modules (§6.1); `RU` + retired-source Tier 3 migration precedence fix in `normalize/lockfile.py` and `fetch/pipeline.py` avoiding 30d `stale_fallback` and `price_lockfile_retained` (§6.2); structured `ubuntu-latest` triage & clean demotion protocol (§6.3) |
| FEED-04 | Decompose `fetch/pipeline.py` into 6 typed internal stages and implement bounded concurrent HTTP fetching via two-stage `ThreadPoolExecutor` sharing one hardened sync `httpx.Client` wrapped in `_HostLimitedTransport(max_per_host=2)`, configurable `--max-workers`, per-request `timeout`, and deterministic output/alert ordering | Verified `httpx 0.28.1` `SyncByteStream` / `BaseTransport` / `HTTPTransport(verify=True, limits=...)` / `USE_CLIENT_DEFAULT` / `httpx.Timeout` mechanics (§7.1); critical 2-kwarg `create_http_client()` call-site preservation for 6 existing test monkeypatches (§7.2); flat Stage 2 canonical slot layout, 6 typed internal stages, and `--max-workers` CLI contract (§7.3) |
| FEED-05 | Register opt-in `@pytest.mark.live_network` (deselected by default via `pyproject.toml` `addopts`) and implement `tests/test_live_canaries.py` verifying live Core FX, active Tier 1/Tier 2 feeds, `< 90s` concurrent dry-run fetch, and `westnordost` OSM speed rules | Exact `pyproject.toml` `addopts`/`markers` contract + offline deselection verification (§8.1); full canary matrix aligned to post-PR `#1` active feed set, keyed-secret non-leakage checks, WAF `xfail`-only-on-`403`/`429` contract, and `DEFAULT_WESTNORDOST_RULES_URL` check (§8.2) |
</phase_requirements>

## Summary

Phase 8 eliminates all 15 live weekly release alerts from PR `#1` while cutting worst-case fetch runtime from ~20 minutes serial down to well under 90 seconds via bounded concurrent HTTP fetching — with **zero new external dependencies** and **zero weakening of TLS `verify=True` or clean-room license boundaries**. All required runtime libraries (`httpx 0.28.1`, `httpcore 1.0.9`, `openpyxl 3.1.5`, `pydantic 2.14.3`, `pytest 9.2.0` on Python `3.12.13`) are already locked in `uv.lock` and verified offline `[VERIFIED: uv run --offline python]`.

The live pre-plan check of the Swiss BFS DAM `su-d-05.02.91` `.xlsx` workbook (`2026-12-02`) confirmed an essential parser edge case: `'Monat - Mois'` contains trailing future month rows (`2026-11-01`, `2026-12-01`) whose date column holds valid Python `datetime` values while all fuel columns are `None`, followed by a `'Quelle: LIK / Source: IPC'` footer row. Deep codebase auditing also uncovered five high-impact integration traps that would otherwise break existing contract tests during implementation:
1. `tests/test_global_registry_expansion.py:118-121` enforces byte-exact canonical JSON round-tripping against `CurrencyRegistry.model_dump(mode="json")`, and `pydantic 2.14.3` `ConfigDict(strict=True)` rejects Python `list` inputs into `tuple[str, ...]` fields during `model_validate()` (`list[str] = Field(default_factory=list)` works for both JSON and dict validation while exposing immutable `frozenset[str]` via `CURRENCY_EXCLUDED_PROVIDERS`) `[VERIFIED: uv run --offline python]`.
2. `tests/test_global_registry_expansion.py:196-198` hard-asserts `len(baselines_reg.baselines) == 186` (`ALL_LOCKFILE_TERRITORY_ISO2S - EUROPEAN_TERRITORY_ISO2S`), so adding curated `RU` requires updating that test in lockstep to `187` (`| {"RU"}`) alongside `tests/test_fetch_pipeline.py:429` `[VERIFIED: tests/test_global_registry_expansion.py:196-198]`.
3. Six test monkeypatches in `tests/test_fetch_pipeline.py` and `tests/test_fetch_fx.py` stub `create_http_client` with a 2-kwarg signature `(*, timeout: float = 20.0, transport: httpx.BaseTransport | None = None)`. Calling `create_http_client(timeout=timeout, transport=transport)` inside `pipeline.py` and `fx.py` (letting `create_http_client()` default `max_connections=24` and `max_per_host=2`) keeps every existing monkeypatch intact `[VERIFIED: tests/test_fetch_pipeline.py:490-498]`.
4. `src/ets2_realism/publish/changelog.py:51-64,508-510` and `tests/test_publish_release.py:824,927-932,991` still reference the 5 retired Tier 2 portals (`ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, `za_dmre_cef`) `[VERIFIED: src/ets2_realism/publish/changelog.py:51-64]`.
5. `https://www.fuel-prices.eu/api/docs` fetched on `2026-12-02` now states *"fuel-prices.eu does not offer a public or free REST API for live station prices... open-licensed daily market aggregates under CC BY 4.0"* `[CITED: https://www.fuel-prices.eu/api/docs]`. Because `/live/api.php?action=summary` is a country-level daily aggregate rather than station-level GeoJSON, Phase 8 execution must live-verify `/live/api.php?action=summary` HTTP 200 status and confirm TOS alignment during the live triage checkpoint.

**Primary recommendation:** Implement Phase 8 in focused waves — (1) `fetch/http.py` transport/timeout primitives + `normalize/{currencies,fx,lockfile}.py` + JSON registries (`FEED-02`, `FEED-03` data); (2) all 6 `FEED-01` feed fixes + 5 Tier 2 removals + 4 triage feed tunings (`FEED-01`, `FEED-03` code); (3) 6-stage concurrent `fetch/pipeline.py` + CLI `--max-workers` + `FEED-05` `live_network` marker & `tests/test_live_canaries.py`; (4) live `ubuntu-latest` triage verification & clean demotion of any persistently Azure-IP-blocked feed.

## Project Constraints (from GEMINI.md / Repo Gates)

No project-root `./GEMINI.md` exists in `d:\CODE\Ets2 Mod V2` `[VERIFIED: read_file ENOENT]`. Enforceable repository-wide engineering constraints verified directly from `pyproject.toml`, `.planning/config.json`, and `tests/test_cli_scaffold.py`:

- **Quality gate commands (`build_command` / `test_command`):**
  - `uv run --offline ruff check` (rules `["E", "F", "I", "UP", "B", "SIM", "RUF"]`, `line-length = 100`, `target-version = "py312"`) `[VERIFIED: pyproject.toml:63-70]`
  - `uv run --offline ruff format --check` `[VERIFIED: .planning/config.json:47]`
  - `uv run --offline basedpyright` (`typeCheckingMode = "strict"`, `pythonVersion = "3.12"`, covering `["src", "tests"]`) `[VERIFIED: pyproject.toml:72-77]`
  - `uv run --offline pytest -q --tb=short` (must stay 100% offline with zero network calls) `[VERIFIED: .planning/config.json:48]`
- **AST DAG isolation walls (`tests/test_cli_scaffold.py:295-382`):**
  - `paths.py` is a stdlib-only leaf (`test_paths_module_is_stdlib_only_leaf`).
  - `normalize/`, `registry/`, `package/`, `validate/`, `merge/`, `publish/` must **never** import `httpx`, `openpyxl`, `fetch`, or `audit` `[VERIFIED: tests/test_cli_scaffold.py:298-343]`.
  - `fetch/` must **never** import `audit` `[VERIFIED: tests/test_cli_scaffold.py:323-343]`.
  - `src/ets2_realism/` top-level entries are currently restricted to `allowed_phase5_entries` (Phase 8 does **not** add new top-level entries) `[VERIFIED: tests/test_cli_scaffold.py:86-106]`.
- **Clean-room JSON & taint hygiene (`tests/test_global_registry_expansion.py:90-110`):**
  - All JSON registries (`currencies.json`, `tier3_fuel_baselines.json`, `state/prices.lock.json`) must be UTF-8 without BOM, LF-only, `indent=2, sort_keys=True, ensure_ascii=False` + trailing `\n`, with zero forbidden license/source strings (`CC BY-SA`, `ODbL`, `OpenStreetMap`, `GlobalPetrolPrices`, `CC BY-NC-ND`, `MyLPG`, `IEA`) `[VERIFIED: tests/test_global_registry_expansion.py:90-110]`.
- **Frozen strict Pydantic v2 models:** Every model in `normalize/` and `fetch/` uses `ConfigDict(strict=True, frozen=True, extra="forbid")` `[VERIFIED: src/ets2_realism/normalize/currencies.py:31; src/ets2_realism/fetch/models.py:26]`.
- **TLS & security hard walls:** Never disable `verify=True`, never add non-public state root CAs, never leak API keys/tokens into errors, reports, or lockfiles `[VERIFIED: src/ets2_realism/fetch/http.py:47-84]`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| TLS `verify=True`, SSRF host allowlist, per-host semaphore cap (`max_per_host=2`), per-request `timeout`, bounded body streaming, secret redaction | `fetch/http.py` (Transport Layer) | — | Centralizing `_HostLimitedTransport` and `_resolve_request_timeout` inside `fetch/http.py` ensures every GET, POST, and redirect hop across all collectors enforces identical security and politeness bounds without per-collector boilerplate |
| Upstream API/HTML/CSV/XLSX fetching & fault-isolated parsing | `fetch/{fx,ec_bulletin,national,global_tier1,tier2_portals}.py` (Collector Layer) | `fetch/{_parsing,_html}.py` | Each collector stays synchronous, isolated (returns `RawFuelFeedResult` / `RawFxProviderQuote`), and independently testable with `httpx.MockTransport` |
| Bounded two-stage concurrency, canonical slot ordering, candidate precedence, Tier 3/retired-source migration, staleness & atomic lockfile persistence | `fetch/pipeline.py` (6-Stage Orchestrator) | `fetch/fx.py` (`--fx-only`) | Keeps all thread scheduling in Stages 2–3 and all precedence/fallback/persistence in single-threaded Stages 4–6 for byte-identical determinism across `max_workers` `1..16` |
| Pure offline currency metadata, `excluded_providers` dual-regime FX cross-validation, ±25% WoW & `[0.01, 5.00]` EUR/L bounds, lockfile seeding & 5-tier staleness rules | `normalize/{currencies,fx,fuel,lockfile}.py` (Pure Offline Domain) | `data/mappings/currencies.json`, `data/curated/tier3_fuel_baselines.json` | Strictly quarantined from `httpx`/`openpyxl`/`fetch` by AST DAG walls; guarantees offline reproducibility and zero network coupling |
| CLI argument validation (`--max-workers 1..16`, `--timeout`) & human/JSON exit reporting | `cli.py` (`_handle_fetch`, `fetch_parser`) | — | Thin CLI boundary delegating directly to `run_price_fetch()`; returns exit code `1` cleanly on invalid bounds |
| Live-network upstream contract & `< 90s` SLA verification | `tests/test_live_canaries.py` (Opt-In Canary Suite) | `pyproject.toml` (`-m "not live_network"`) | Deselected by default so PR CI and offline dev remain 100% deterministic and network-free |

## Standard Stack

### Core (All Already Locked — Zero New Installations)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `httpx` | `0.28.1` `[VERIFIED: uv run --offline python]` | Sync HTTP client, `BaseTransport`, `SyncByteStream`, `HTTPTransport`, `Limits`, `Timeout`, `USE_CLIENT_DEFAULT`, `MockTransport` | Already project transport; `httpcore 1.0.9` `ConnectionPool` uses `ThreadLock` and `CookieJar` uses `RLock` for safe multi-threaded sync sharing `[VERIFIED: v1.1-PACKAGING-CONCURRENCY.md:392]` |
| `openpyxl` | `3.1.5` `[VERIFIED: uv run --offline python]` | Streaming read-only `.xlsx` parsing (`read_only=True, data_only=True`) for BFS DAM `su-d-05.02.91` | Already project OOXML parser; paired with `validate_ooxml_zip_safety()` |
| `pydantic` | `2.14.3` `[VERIFIED: uv run --offline python]` | Strict frozen schema validation (`CurrencyMetadataEntry`, `PricesLockfile`, `FetchRunReport`) | Already project domain model layer |
| `pytest` | `9.2.0` `[VERIFIED: uv run --offline python]` | Offline unit/integration suite + opt-in `@pytest.mark.live_network` marker | Already project test runner with `--strict-markers` |
| Python stdlib | `3.12.13` `[VERIFIED: uv run --offline python]` | `concurrent.futures.ThreadPoolExecutor`, `threading.{BoundedSemaphore,Lock,Barrier}`, `urllib.parse.{urlsplit,urlunsplit}`, `html.parser`, `datetime`, `decimal` | Zero external dependencies, zero AST DAG risk, strict `basedpyright` typed |

### Alternatives Considered (Locked Out by CONTEXT.md)
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `ThreadPoolExecutor` + shared sync `httpx.Client` | `asyncio` + `httpx.AsyncClient` | Would rewrite all ~20 sync collectors, break sync `httpx.MockTransport` tests, and add `pytest-asyncio` (rejected in D-08/D-09) |
| Tier 3 curated baseline for CA/WAF-blocked portals | Disabling `verify=True`, state root CAs, paid proxies, Playwright | Violates ASVS L2 TLS hygiene and `ETS2R-INV-LICENSE-TAINT` (explicitly out of scope in D-05 and `REQUIREMENTS.md`) |

**Installation:** None — zero packages added or upgraded in Phase 8.

## Package Legitimacy Audit

> **Status:** No new external packages are installed in Phase 8 (`pyproject.toml` dependencies and `uv.lock` remain unchanged). All libraries used (`httpx 0.28.1`, `httpcore 1.0.9`, `openpyxl 3.1.5`, `pydantic 2.14.3`, `pytest 9.2.0`) are already locked and verified in the existing repository `uv.lock` `[VERIFIED: pyproject.toml:12-36; uv run --offline python]`.

## Architecture Patterns

### System Architecture Diagram

```text
CLI (`ets2-realism fetch --max-workers 1..16 --timeout T`)
  │
  ▼
Stage 1: Context & Routing (`_prepare_fetch_context`)
  ├─ --seed-offline ──► seed_initial_lockfile() ──► atomic write / report
  ├─ --fx-only      ──► run_fx_only_fetch(max_workers=...)
  └─ full fetch     ──► load existing_lock + baseline_seed + tier3_baselines
  │
  ▼
Single Shared Hardened Client (`create_http_client(timeout=T, transport=...)`)
  └─ _HostLimitedTransport(max_per_host=2)
       ├─ Real: httpx.HTTPTransport(verify=True, limits=Limits(max_connections>=24, keepalive=16))
       └─ Test: httpx.MockTransport  (wrapped identically -> unit-testable per-host cap)
       └─ Response stream wrapped in _SemaphoreReleasingStream (releases once on close/error)
  │
  ▼
Stage 2: Concurrent FX (`ThreadPoolExecutor(min(max_workers, 4))`, inline if max_workers==1)
  ├─ Submit canonical slots: [frankfurter_v2, ecb_xml, fawazahmed0, cbr_xml]
  ├─ Gather strictly in submission order: [fut.result() for fut in futures]
  └─ cross_validate_fx_rates(include_extended=True)
       ├─ Skip currency's excluded_providers BEFORE sanity check (SYP->fawaz, KPW->frankfurter)
       ├─ Intentional single-source promotion -> fallback_used=False, 0 warnings
       ├─ Strict 10% DIVERGENCE_REJECT_PCT preserved on all convertible currencies
       └─ If !fx_validation.ok ──► abort cleanly (previous lockfile untouched)
  │
  ▼
Stage 3: Concurrent Fuel Feeds (`ThreadPoolExecutor(max_workers)`, inline if max_workers==1)
  ├─ Canonical flat slots (gathered via [fut.result() for fut in futures] — NEVER as_completed):
  │    [0]       ec_weekly_oil_bulletin
  │    [1..N]    active EU national feeds (de_tankerkoenig 5-city loop stays sequential inside worker;
  │                                        nl_cbs receives now_date; it_mimit uses 45s read timeout)
  │    [N+1]     fuel_prices_eu (/live/api.php?action=summary, CC BY 4.0)
  │    [N+2..M]  active Global Tier 1 feeds (if include_global; ar_energia 40s timeout)
  │    [M+1..K]  5 active Tier 2 portals (if include_tier2; timeout=min(T, 10.0), max_retries=1)
  └─ Stage 3b (conditional sequential):
       if not ec_wob.ok or len(ec_wob.quotes) < 27:
           fionnhughes_ec_wob ──► insert in canonical slot right after national_results
  │
  ▼
Stage 4: Provider Status, Outage Alerts & EU Tier 1 Gate (single-threaded)
  └─ If eu_tier1_feeds_succeeded == 0 ──► emit total_tier1_outage, abort preserving lockfile
  │
  ▼
Stage 5: Deterministic Territory Resolution (`sorted(ALL_LOCKFILE_TERRITORY_ISO2S)`, single-threaded)
  ├─ Sort ok feeds by (-_FEED_PRECEDENCE[name], name)
  ├─ Primary candidate normalization:
  │    └─ fuel_prices_eu: fallback_used = (iso2 in EU27_ISO2S)  [AU & non-EU -> False]
  ├─ Lower-precedence supplemental grade validation (bounds + ±25% WoW)
  └─ Uncovered territory fallback:
       ├─ Curated Tier 3 (t3_entry exists & previous is None / seeded / retired source)
       │    ──► tier3_curated_baseline / promods_curated_seed (180d window, 0 retention alerts)
       ├─ Active live source transient outage ──► retain previous + price_lockfile_retained
       └─ Vanilla baseline-only territory ──► reprice via live FX (baseline_1.62_seeded)
  │
  ▼
Stage 6: Staleness, Canonical Alert Sort & Atomic Write (single-threaded)
  ├─ evaluate_lockfile_staleness(preliminary_lock, now_dt.date())
  ├─ _sort_alerts() by (severity, code, scope, detail)
  └─ write_prices_lockfile() (atomic os.replace when write_lock=True) ──► FetchRunReport
```

---

### 4. Detailed Technical Specifications — `FEED-01` (6 Deterministic Feed Fixes)

#### 4.1 `ch_bfs_lik` — BFS DAM `su-d-05.02.91` `.xlsx` (LIVE-VERIFIED 2026-12-02)

**Verified Upstream Contract:**
- **URL:** `CH_BFS_LIK_URL: Final[str] = "https://dam-api.bfs.admin.ch/hub/api/dam/assets/orderNr:su-d-05.02.91/master"` `[VERIFIED: live pre-plan check 2026-12-02 — HTTP 200 OK, Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet, 91,204 bytes]`
- **Allowed hosts:** `CH_BFS_LIK_ALLOWED_HOSTS: Final[frozenset[str]] = frozenset({"dam-api.bfs.admin.ch", "www.bfs.admin.ch"})` (retires defunct `"www.pxweb.bfs.admin.ch"`, allows optional asset-page host if ever needed per D-01).
- **License metadata:** `license="Swiss Open Data (BFS/LIK, OPEN-BY)"` (retains BFS `OPEN-BY` attribution per D-01).
- **OOXML Zip safety:** `validate_ooxml_zip_safety(raw)` passed cleanly on the live 91,204-byte workbook; enforce `len(raw_xlsx) <= TIER2_MAX_XLSX_BYTES` (`20_971_520`) before calling `validate_ooxml_zip_safety(raw_xlsx)`.
- **Live workbook geometry (`['Monat - Mois', 'Jahr - Année', 'Info']`):**
  - Target sheet `'Monat - Mois'` (418 rows × 24 columns):
    - Row 4 (group header): `col 21 = 'Treibstoff / Carburants'`
    - Row 5 (column header):
      - `col 0 = 'Monat / Mois'`
      - `col 21 = 'Bleifrei 95 / sans plomb 95'`
      - `col 22 = 'Bleifrei 98 / sans plomb 98'`
      - `col 23 = 'Diesel'`
    - Row 6 (units): `col 21..23 = '1 l'`
    - Data rows `R7..R414`: `col 0` is Python `datetime.datetime(YYYY, M, 1, 0, 0)` from `1993-01-01` through `2026-12-01`.
    - **CRITICAL EDGE CASE:** Trailing future months in the current calendar year (`R413: datetime(2026, 11, 1, 0, 0)`, `R414: datetime(2026, 12, 1, 0, 0)`) contain valid `datetime` cells in `col 0` with `None` in cols `21..23`, followed by blank rows and footer `R416: col 23 = 'Quelle: LIK / Source: IPC'`.
    - Latest populated row (`R412`, `datetime(2026, 10, 1, 0, 0)`): `Bleifrei 95 = 2.12`, `Bleifrei 98 = 2.23`, `Diesel = 2.41` CHF/L.

**Prescriptive Parser Algorithm (`parse_ch_bfs_lik_xlsx`):**
1. Enforce `len(raw_xlsx) <= TIER2_MAX_XLSX_BYTES` (raise `ValueError` → `tier2_portal_outage` if exceeded) and call `validate_ooxml_zip_safety(raw_xlsx)` (64 KiB chunked streaming cap, ≤256 entries, ≤64 MiB uncompressed, DOCTYPE/ENTITY reject).
2. Open via `openpyxl.load_workbook(io.BytesIO(raw_xlsx), read_only=True, data_only=True)` in `try ... finally: wb.close()`.
3. **Sheet selection:** Prefer a sheet whose `_fold_ascii(name)` contains `"monat"` or `"mois"` (and does **not** contain `"jahr"`, `"annee"`, or `"info"`). If no matching monthly sheet exists, raise `Tier2SelectorDriftError("CH BFS LIK workbook missing 'Monat - Mois' sheet")`.
4. **Dynamic header detection (within first 30 rows, bounded by `TIER2_MAX_XLSX_ROWS`):**
   - Locate `date_col`: first cell where `_fold_ascii(cell)` contains `"monat"` or `"mois"`.
   - Match fuel headers via `_match_ch_grade(cell)`:
     - Immediately return `None` if `_fold_ascii(cell)` contains `"heizol"`, `"mazout"`, `"brennstoff"`, or `"combustible"` (guaranteeing heating oil columns earlier in the 24-column sheet can NEVER match!).
     - `"diesel" in folded` → `"diesel"`
     - `("bleifrei" in folded or "sans plomb" in folded or "benzin" in folded) and "95" in folded` → `"petrol_95"`
     - `("bleifrei" in folded or "sans plomb" in folded or "benzin" in folded) and "98" in folded` → `"petrol_98"`
   - Lock header row once `date_col is not None` and `"diesel" in grade_cols and "petrol_95" in grade_cols`. If header scan completes without finding them, raise `Tier2SelectorDriftError`.
5. **Data row scan (bounded by `TIER2_MAX_XLSX_ROWS`):**
   - For each subsequent row, extract `raw_date = row[date_col]` (skipping rows shorter than `date_col + 1`).
   - Parse date:
     - `isinstance(raw_date, datetime)` → `raw_date.date().isoformat()`
     - `isinstance(raw_date, date)` → `raw_date.isoformat()`
     - `isinstance(raw_date, str)` → `_parse_ch_month_key(raw_date)` (handles `YYYY-MM`, `YYYYMmm`, `YYYY-MM-DD`, `DD.MM.YYYY`)
     - Otherwise `None` → skip (cleanly ignores `'1 l'` units row, empty rows, and `'Quelle: LIK / Source: IPC'` footer).
   - Extract positive finite floats via `parse_positive_float()` for each column in `grade_cols`.
   - **Skip row unless BOTH `"diesel"` and `"petrol_95"` are present and positive** (cleanly skips future `2026-11-01` / `2026-12-01` rows with `None` prices!).
   - Keep the row with the maximum `iso_date` (`iso_date > best_date`; capture `"petrol_98"` when present).
6. If `not best_date or not best_prices`, raise `Tier2SelectorDriftError("CH BFS LIK workbook contained no populated monthly fuel price rows")`.
7. **Cleanup in `tier2_portals.py`:** Delete retired `CH_BFS_PXWEB_QUERY`, `_parse_ch_json_stat2`, `_parse_ch_csv`, `_json_stat2_index_map`, `_json_stat2_label_map`, and unused `post_json_bytes_with_retry` import. Keep `fetch_ch_bfs_lik(client, *, url=CH_BFS_LIK_URL, timeout=TIER2_DEFAULT_TIMEOUT_SECONDS, max_retries=TIER2_DEFAULT_MAX_RETRIES, sleep_fn=None)` calling `fetch_bytes_with_retry(..., max_bytes=TIER2_MAX_XLSX_BYTES, timeout=timeout, max_retries=max_retries)`.

**Offline Unit Test Fixture Design (`tests/test_fetch_tier2_portals.py`):**
- Construct an in-memory `openpyxl.Workbook()` faithfully mirroring the live BFS DAM workbook:
  - 3 sheets: `'Monat - Mois'`, `'Jahr - Année'` (distractor with stale/higher prices that must be ignored), `'Info'`
  - `'Monat - Mois'` rows:
    - Rows 1–3: title/blank metadata
    - Row 4: group headers including `'Heizöl / Mazout'` at col 1 and `'Treibstoff / Carburants'` at col 3
    - Row 5: `['Monat / Mois', 'Heizöl extraleicht / Mazout', 'Bleifrei 95 / sans plomb 95', 'Bleifrei 98 / sans plomb 98', 'Diesel']`
    - Row 6: `[None, '100 l', '1 l', '1 l', '1 l']`
    - Row 7: `[datetime(2026, 9, 1, 0, 0), 99.5, 2.08, 2.19, 2.35]`
    - Row 8: `[datetime(2026, 10, 1, 0, 0), 101.2, 2.12, 2.23, 2.41]` (expected winner!)
    - Row 9: `[datetime(2026, 11, 1, 0, 0), None, None, None, None]` (trailing future month!)
    - Row 10: `[datetime(2026, 12, 1, 0, 0), None, None, None, None]` (trailing future month!)
    - Row 11: `[None, None, None, None, 'Quelle: LIK / Source: IPC']` (footer text!)
- Test assertions:
  - Happy path returns `ok=True`, `data_date="2026-10-01"`, `currency="CHF"`, `license="Swiss Open Data (BFS/LIK, OPEN-BY)"`, `petrol_95=2.12`, `petrol_98=2.23`, `diesel=2.41` (ignoring heating oil and skipping `2026-11`/`2026-12` `None` rows).
  - Drift paths (missing `'Monat - Mois'` sheet, missing `Diesel` column, or all-`None` rows) return `ok=False`, `error_code="tier2_selector_drift"`.
  - OOXML XXE (`<!ENTITY ...>`) / corrupt ZIP returns `ok=False`, `error_code="tier2_portal_outage"`.

#### 4.2 `nl_cbs_80416ned` (`src/ets2_realism/fetch/national.py`)
- **Current code `[VERIFIED: src/ets2_realism/fetch/national.py:76-78]`:**
  `NL_CBS_80416NED_URL = "https://opendata.cbs.nl/ODataApi/odata/80416ned/TypedDataSet?$orderby=Perioden%20desc&$top=5"`
- **Fix:**
  - Change `NL_CBS_80416NED_URL` to the clean base URL `"https://opendata.cbs.nl/ODataApi/odata/80416ned/TypedDataSet"` (preserving the public export name in `fetch/__init__.py:97,180`).
  - Add helper `_build_nl_cbs_url(cutoff_date: date) -> str`:
    ```python
    f"{NL_CBS_80416NED_URL}?$filter=Perioden%20ge%20'{cutoff_date.strftime('%Y%m%d')}'&$top=100"
    ```
    **CRITICAL PITFALL:** Build the query string directly on the URL rather than passing `params={"$filter": ...}` to `httpx`, because `httpx` percent-encodes `$` (`%24`) and `'` (`%27`) in `params`, whereas CBS StatLine OData v3 expects literal `$filter=Perioden%20ge%20'YYYYMMDD'&$top=100` `[CITED: v1.1-LIVE-FEEDS.md:54-58]`.
  - Add `now_date: date | None = None` to `fetch_nl_cbs_80416ned()` and thread `now_date: date | None = None` through `fetch_all_national_feeds()` (and from `pipeline.py` using `now_dt.date()`).
  - Iterate `lookback_days in (30, 90)`: fetch `_build_nl_cbs_url(ref_date - timedelta(days=lookback_days))`. Parse `value` rows filtering strictly `_CBS_DAILY_RE` (`^\d{8}$`, rejecting `2026JJ00`/`2026MM11`). If `value` is empty **or** contains zero valid daily `YYYYMMDD` rows with positive `BenzineEuro95_1` + `Diesel_2`, retry once with the 90-day cutoff before raising `ValueError`.
  - **Lockstep test update:** Update `tests/test_fetch_pipeline.py:358` (`if url == NL_CBS_80416NED_URL:` → `if url.startswith(NL_CBS_80416NED_URL):`) and `tests/test_fetch_fuel.py:570` to assert exact 30d `$filter` query URL and test the 30d-empty → 90d-retry path with injected `now_date=date(2026, 11, 20)`.

#### 4.3 `no_ssb_09654` (`src/ets2_realism/fetch/national.py`)
- **Current code `[VERIFIED: src/ets2_realism/fetch/national.py:40-42]`:**
  `NO_SSB_09654_URL = "https://data.ssb.no/api/pxwebapi/v2/tables/09654/data?lang=en&valueCodes[Tid]=top(3)"`
- **Fix:**
  ```python
  NO_SSB_09654_URL: Final[str] = (
      "https://data.ssb.no/api/pxwebapi/v2/tables/09654/data"
      "?lang=en&valueCodes[PetroleumProd]=*&valueCodes[ContentsCode]=Priser"
      "&valueCodes[Tid]=top(3)"
  )
  ```
  Existing JSON-stat2 parser (`national.py:268-459`) needs zero changes; it already resolves `PetroleumProd` (`"031": "Motor gasoline, leadfree 95 octan"`, `"035": "Dutiable diesel"`) and single-element `ContentsCode` (`"Priser"`).

#### 4.4 `fuel_prices_eu` (`src/ets2_realism/fetch/ec_bulletin.py` & `fetch/pipeline.py`) — **LIVE-VERIFIED 2026-12-02 D2 MIGRATION**
- **Current code `[VERIFIED: src/ets2_realism/fetch/ec_bulletin.py:66-99,474-568]`:**
  `FUEL_PRICES_EU_URL = "https://www.fuel-prices.eu/board_now.php"` (returns 404); `_EU27_ISO2S` is private in `ec_bulletin.py:69-99`; `pipeline.py:67-70` uses `_NON_EU_PRIMARY_LIVE_ISO2S`.
- **Live `2026-12-02` upstream verification (CRITICAL):**
  - Both `https://www.fuel-prices.eu/live/api.php?action=summary` and `/live/board_now.php` now return **`HTTP 403`** (`{"ok":false,"error":"This endpoint is for internal fuel-prices.eu site use only. No public API is offered. Open EU weekly research data: https://www.fuel-prices.eu/research/ — inquiries: https://www.fuel-prices.eu/contact/"}`).
  - Official open `CC BY 4.0` replacement verified live `2026-12-02`: **`https://www.fuel-prices.eu/research/data/d2-national-daily/fp-d2-national-daily.csv.gz`** (`HTTP 200`, `137,831` bytes, `application/gzip`, rebuilt every morning, covering `DK`, `ES`, `FR`, `GB`, `GR`, `HR`, `IS`, `IT`, `RO`, `SI`).
- **Exact fix:**
  1. Export `EU27_ISO2S: Final[frozenset[str]]` in `ec_bulletin.py` (keeping `_EU27_ISO2S = EU27_ISO2S` for backwards compatibility, and exporting `EU27_ISO2S` in `fetch/__init__.py`).
  2. Update `FUEL_PRICES_EU_URL: Final[str] = "https://www.fuel-prices.eu/research/data/d2-national-daily/fp-d2-national-daily.csv.gz"`.
  3. Bounded gzip decompression (ASVS L2 gzip-bomb protection):
     - Download raw bytes with `max_bytes=5 * 1024 * 1024` (compressed is ~138 KiB).
     - Support both gzipped (`raw[:2] == b"\x1f\x8b"`) and plain CSV bytes cleanly; for gzipped bytes, decompress through `gzip.GzipFile(fileobj=io.BytesIO(raw))` + `read_stream_bounded(..., max_bytes=16 * 1024 * 1024, label="fuel_prices_eu D2 CSV")` (reusing Phase 6's 64 KiB chunked reader from `ets2_realism.vfs.types`? Wait: check AST DAG! `fetch/` imports `vfs`? Verify: `fetch/_parsing.py` ALREADY imports `read_stream_bounded` from `ets2_realism.vfs.types`! Verified in Phase 6!).
  4. Strip empty lines and `#` comment footer lines before parsing with `csv.DictReader`.
  5. **License hygiene filter:** Skip any row where `"does not grant a licence"` (case-insensitive) appears in `row.get("source_terms", "")` (cleanly excludes `GB` UK Fuel Finder rows; `GB` is already served directly under OGL v3.0 by `uk_desnz`).
  6. **Exact live-verified `fuel` column mapping (`2026-12-02`):**
     - `"diesel"` -> `"diesel"` (explicitly ignore `"diesel_premium"` and `"hvo"`)
     - `"sp95"` -> `"petrol_95"` (priority 2)
     - `"petrol95"` -> `"petrol_95"` (priority 2)
     - `"e10"` -> `"petrol_95"` (priority 1 — so `FR` prefers `sp95` over `e10` when both exist on the same latest date, while `e10`-only markets still populate `petrol_95`)
     - `"sp98"`, `"petrol_premium"`, `"e5"` -> `"petrol_98"`
     - `"gpl"`, `"lpg"` -> `"lpg"`
     - `"e85"` -> `"e85"`
  7. **Coverage & latest-date selection:**
     - Parse `row_date = extract_iso_date(row.get("date"))`; skip rows without valid ISO date.
     - Parse `price_eur = parse_positive_float(row.get("mean_eur")) or parse_positive_float(row.get("median_eur"))`; skip non-positive/missing values.
     - Track `is_full_coverage = (row.get("flag") or "").strip() == ""`.
     - Per `(iso2, grade)`, retain the winner comparing `(is_full_coverage, row_date, fuel_priority)` so full-coverage latest-day rows always beat `low_coverage` rows, and deterministic priority breaks same-day `sp95` vs `e10` ties.
     - Only emit a `RawCountryFuelQuote` for countries with valid `diesel` or `petrol_95` (or supplemental grades), using `country_date = max(selected dates for iso2)`, `unit_basis="eur_per_liter"`, `source="fuel_prices_eu"`, `license="Data: fuel-prices.eu, CC BY 4.0"`. Set `RawFuelFeedResult.data_date = max(q.data_date for q in quotes)`.
  8. **D-03 `fallback_used` rule in `pipeline.py:528-530`:**
     Replace `iso2 in _NON_EU_PRIMARY_LIVE_ISO2S` with `iso2 not in EU27_ISO2S` (and delete obsolete `_NON_EU_VANILLA_ISO2S` / `_NON_EU_PRIMARY_LIVE_ISO2S`). Non-EU27 territories in D2 (`IS`, plus any future open-licensed non-EU markets re-added by fuel-prices.eu) get `fallback_used=False` and count toward `countries_updated`, while EU-27 states (`DK`, `ES`, `FR`, `GR`, `HR`, `IT`, `RO`, `SI`) get `fallback_used=True` only when `fuel_prices_eu` acts as primary fallback and seamlessly receive supplemental `petrol_98`/`lpg`/`e85` grades (including 4-grade `IT`) when EC WOB / national Tier 1 wins! (`AU` is excluded from D2 pending license review and cleanly uses `tier3_fuel_baselines.json`.)

#### 4.5 `sa_aramco` (`src/ets2_realism/fetch/tier2_portals.py`)
- **Current code `[VERIFIED: src/ets2_realism/fetch/tier2_portals.py:1226-1297]`:** Scans only `extract_html_tables(html)`.
- **Live HTML structure `[CITED: v1.1-LIVE-FEEDS.md:143-150]`:**
  ```text
  ## Prices for the month of November 2026 (﷼ /liter)
  ### 2.18   -> Gasoline 91
  ### 2.33   -> Gasoline 95
  ### 5.09   -> Gasoline 98
  ### 1.79   -> Diesel
  ### 1.75   -> Kerosene
  ```
- **CRITICAL PARSER EDGE CASE (Kerosene Bleed Prevention):**
  In the live block sequence `[..., "1.79", "Diesel", "1.75", "Kerosene"]`, `"Diesel"` sits immediately **after** its own price `"1.79"` AND immediately **before** Kerosene's price `"1.75"`! A naive scanner that checks `blocks[i + 1]` before `blocks[i - 1]` would assign `"1.75"` (Kerosene) to `diesel`!
- **Prescriptive 3-Pass Algorithm:**
  - Helper `_match_sa_aramco_grade(text: str) -> FuelGrade | None`:
    - `folded = _fold_ascii(text)`
    - If `"kerosene"` in `folded`: return `None` (explicit exclusion).
    - `"diesel" in folded` → `"diesel"`
    - `("gasoline" in folded or "octane" in folded) and "91" in folded` → `"petrol_92"`
    - `("gasoline" in folded or "octane" in folded) and "95" in folded` → `"petrol_95"`
    - `("gasoline" in folded or "octane" in folded) and "98" in folded` → `"petrol_98"`
  - Helper `_extract_standalone_price_block(block: str) -> float | None`:
    - Return `None` if `_match_sa_aramco_grade(block)` is not `None` or `"kerosene"` in `_fold_ascii(block)` or `_MONTH_YEAR_RE.search(block)` is not `None` (never misread `"91"`, `"95"`, `"98"`, or `"2026"` as a SAR/L price!).
    - Require the block (after stripping currency/unit words like `sar`, `riyal`, `﷼`, `/liter`, `/l`, `liter`, `litre`) to match a standalone numeric price token `^\s*\d+(?:[.,]\d+)?\s*$`, parsed via `parse_positive_float()`.
  - **Pass 1:** Keep existing HTML `<table>` scanner (backwards-compatible with table layouts).
  - **Pass 2 (Price-before-label card blocks — Aramco's live layout):** If `"diesel" not in prices or "petrol_95" not in prices`, scan `i in range(len(blocks) - 1)`: if `price := _extract_standalone_price_block(blocks[i])` is not `None` and `grade := _match_sa_aramco_grade(blocks[i + 1])` is not `None`, record `prices.setdefault(grade, price)`. (Notice `"1.75"` followed by `"Kerosene"` matches `grade is None` and is skipped cleanly!)
  - **Pass 3 (Label-before-price fallback):** Only if Pass 2 found **zero** grades, scan `i in range(len(blocks) - 1)` for `(grade := _match_sa_aramco_grade(blocks[i]))` followed by `(price := _extract_standalone_price_block(blocks[i + 1]))`.
  - `_extract_portal_date("\n".join(blocks))` already resolves `"November 2026"` → `"2026-11-01"` `[VERIFIED: src/ets2_realism/fetch/tier2_portals.py:168-176]`.

#### 4.6 `ar_energia` (`src/ets2_realism/fetch/global_tier1.py`)
- **Current code `[VERIFIED: src/ets2_realism/fetch/global_tier1.py:65-73,461-491,508-540]`:**
  - Uses retired slug `precios-en-surtidor-resolucion-314` (404).
  - Calls `validate_https_url(url, AR_ENERGIA_ALLOWED_HOSTS)` directly on CKAN's `http://datos.energia.gob.ar/...csv` resource URL, raising `Only HTTPS URLs are permitted`.
- **Fix:**
  - Update both CKAN URLs to slug `precios-en-surtidor`:
    - `AR_ENERGIA_CKAN_PRIMARY_URL = "https://datos.gob.ar/api/3/action/package_show?id=precios-en-surtidor"`
    - `AR_ENERGIA_CKAN_FALLBACK_URL = "https://datos.energia.gob.ar/api/3/action/package_show?id=precios-en-surtidor"`
  - Add `AR_ENERGIA_TIMEOUT_SECONDS: Final[float] = 40.0`.
  - In `_discover_ar_energia_csv_url()`:
    ```python
    parsed = urlsplit(url)
    candidate_url = url
    if (
        parsed.scheme.lower() == "http"
        and parsed.hostname is not None
        and parsed.hostname.lower() in AR_ENERGIA_ALLOWED_HOSTS
        and parsed.username is None
        and parsed.password is None
        and parsed.port in (None, 80)
    ):
        candidate_url = urlunsplit(
            ("https", parsed.hostname, parsed.path, parsed.query, parsed.fragment)
        )
    return validate_https_url(candidate_url, AR_ENERGIA_ALLOWED_HOSTS)
    ```
    Notice: non-allowlisted `http://evil.example/...`, non-standard ports (`http://datos.energia.gob.ar:8080/...`), and credentialed URLs (`http://user:pass@datos.energia.gob.ar/...`) are **never** upgraded and remain strictly rejected by `validate_https_url()`.
  - Pass `timeout=AR_ENERGIA_TIMEOUT_SECONDS` to both CKAN and CSV `fetch_bytes_with_retry()` calls.

---

### 5. Detailed Technical Specifications — `FEED-02` (`currencies.json` & `normalize/fx.py`)

#### 5.1 Pydantic `strict=True` Field Type Choice (`src/ets2_realism/normalize/currencies.py`)
- **Verified trap `[VERIFIED: uv run --offline python]`:** Under `ConfigDict(strict=True, frozen=True, extra="forbid")` (`currencies.py:31`):
  - `excluded_providers: tuple[str, ...] = ()` passes `model_validate_json('{"excluded_providers": ["fawazahmed0"]}')`, **but fails `model_validate({"excluded_providers": ["fawazahmed0"]})` with `ValidationError: tuple_type`!**
  - `excluded_providers: list[str] = Field(default_factory=list)` passes **both** `model_validate_json()` and `model_validate({...})` (matching existing `derived_grades: list[FuelGrade] = Field(default_factory=list)` in `normalize/models.py:77`).
- **Prescriptive schema addition on `CurrencyMetadataEntry` (`normalize/currencies.py:28-54`):**
  ```python
  KNOWN_FX_PROVIDERS: Final[frozenset[str]] = frozenset(
      {"frankfurter_v2", "ecb_xml", "fawazahmed0", "cbr_xml"}
  )
  ```
  Add fields:
  ```python
  excluded_providers: list[str] = Field(default_factory=list)
  regime_note: str | None = Field(default=None, min_length=1)
  ```
  Add `@field_validator("excluded_providers")`:
  - Reject unknown provider names (`provider not in KNOWN_FX_PROVIDERS`), duplicates (`len(set(v)) != len(v)`), or unsorted lists (or normalize/assert `v == sorted(set(v))` for canonical JSON hygiene).
  - In `_validate_sanity_band`: forbid non-empty `excluded_providers` on `tier == "pinned"` (`EUR`) or `tier == "core"` (guarding against accidentally weakening Core European convertible currency cross-validation!).
  - Export immutable lookup at module level:
    ```python
    CURRENCY_EXCLUDED_PROVIDERS: Final[dict[str, frozenset[str]]] = {
        code: frozenset(meta.excluded_providers)
        for code, meta in sorted(_DEFAULT_CURRENCY_REG.currencies.items())
        if meta.excluded_providers
    }
    ```

#### 5.2 Exact `data/mappings/currencies.json` Updates & Canonical Round-Trip Contract
- **Current values `[VERIFIED: data/mappings/currencies.json:525-533,606-614,1101-1109,1245-1253]`:**
  - `IRR`: `reference_rate_per_eur: 45500.0`, `sanity_min: 25000.0`, `sanity_max: 1200000.0`
  - `VES`: `reference_rate_per_eur: 55.0`, `sanity_min: 20.0`, `sanity_max: 500.0`
  - `SYP`: `reference_rate_per_eur: 140.0`, `sanity_min: 80.0`, `sanity_max: 250.0`
  - `KPW`: `reference_rate_per_eur: 972.0`, `sanity_min: 500.0`, `sanity_max: 2500.0`
- **Target values (locked by D-04):**
  - `IRR`: `reference_rate_per_eur: 2140000.0`, `sanity_min: 400000.0`, `sanity_max: 6000000.0`, `excluded_providers: []`, `regime_note: "Commercial/market FX band (~2.14M IRR/EUR); both frankfurter_v2 and fawazahmed0 agree within <1%."`
  - `VES`: `reference_rate_per_eur: 1012.0`, `sanity_min: 200.0`, `sanity_max: 5000.0`, `excluded_providers: []`, `regime_note: "Post-2025/2026 devaluation band (~1,012 VES/EUR); both frankfurter_v2 and fawazahmed0 agree within <1%."`
  - `SYP`: `reference_rate_per_eur: 135.0`, `sanity_min: 70.0`, `sanity_max: 350.0`, `excluded_providers: ["fawazahmed0"]`, `regime_note: "Post-2026-01-01 100:1 redenomination (Decree 293); fawazahmed0 lags on legacy 100x scale."`
  - `KPW`: `reference_rate_per_eur: 985.0`, `sanity_min: 500.0`, `sanity_max: 2500.0`, `excluded_providers: ["frankfurter_v2"]`, `regime_note: "Closed dual-regime currency (592% split); frankfurter_v2 tracks DPRK official peg (~142) vs international synthetic cross (~985)."`
- **CRITICAL CANONICAL JSON CONTRACT `[VERIFIED: tests/test_global_registry_expansion.py:102-121]`:**
  `_assert_clean_room_canonical_json(DEFAULT_CURRENCIES_JSON_PATH, registry.model_dump(mode="json"))` requires `data/mappings/currencies.json` to match `json.dumps(registry.model_dump(mode="json"), indent=2, sort_keys=True, ensure_ascii=False) + "\n"` **byte-for-byte**. Because `fixed_peg_per_eur: null` is already emitted on all 150 non-BAM entries, re-serializing `data/mappings/currencies.json` via `registry.model_dump(mode="json")` (emitting `"excluded_providers": []` and `"regime_note": null` on the other 147 entries) keeps the canonical round-trip test 100% green!
- **Totem integer formatting check `[VERIFIED: src/ets2_realism/normalize/totem_format.py:96,101,125]`:** `IR`, `KP`, and `SY` are all already in `EXTENDED_INTEGER_CURRENCY_ISO2S`; `VE` diesel is clamped to `0.01 EUR/L` (`0.01 * 1012 = 10.12 VES/L < 100.0`), so `test_all_high_unit_global_territories_format_as_integers_in01` stays green!
- **Lockstep test update:** Update `tests/test_global_registry_expansion.py:143-144` from `80.0 / 250.0` to `70.0 / 350.0` and assert updated `IRR`/`VES`/`SYP`/`KPW` bands + `excluded_providers`.

#### 5.3 `_validate_single_currency` Exclusion Logic (`src/ets2_realism/normalize/fx.py:242-413`)
Exact behavior to implement in `_validate_single_currency()`:
1. `excluded = CURRENCY_EXCLUDED_PROVIDERS.get(currency, frozenset())`
2. `primary_excluded = PRIMARY_FX_PROVIDER in excluded`
3. If `primary_excluded`: set `primary_data = None`, `primary_err = None` (do **not** call `_extract_provider_rate()` for `PRIMARY_FX_PROVIDER` — zero `fx_sanity_rejected` emitted for `KPW`'s `142.49`).
4. In validator loop `for candidate_provider in _validator_chain_for(currency):`:
   `if candidate_provider in excluded: continue` (zero `fx_sanity_rejected` or `fx_divergence_rejected` emitted for `SYP`'s `fawazahmed0` `14,255.49`).
5. When `primary_data is None` and `validator_candidates` is non-empty (`fx.py:291-314`):
   ```python
   if (is_single_source_extended or primary_excluded) and primary_err is None:
       fallback_used = False
   ```
   Result for `KPW`: `fawazahmed0` (`986.77`) becomes `active_provider`, `fallback_used=False`, zero `fx_primary_fallback` warning.
6. When `remaining_validators` is empty (`fx.py:389-402`):
   `if not is_single_source_extended and not excluded:` emit `fx_validator_unavailable`. (Both `SYP` and `KPW` are already `is_single_source_extended=True` since neither is in `_ALL_ECB_COVERED`, and `and not excluded` also protects any future excluded extended currency cleanly.)
7. **Preserved regression guard:** Because `SYP` excludes `fawazahmed0` (NOT `frankfurter_v2`), `test_global_registry_expansion.py:362-389` (which feeds poisoned `SYP=14000.0` via `frankfurter_v2`) STILL triggers `fx_sanity_rejected` and passes without modification!

---

### 6. Detailed Technical Specifications — `FEED-03` (Tier 2 Retirement, Curated `RU` & Live Triage)

#### 6.1 Complete Codebase Removal Inventory for the 5 Retired Tier 2 Portals
Audit verified across all `src/` and `tests/` modules `[VERIFIED: codebase audit + read_file]`:

| File | Exact Lines / Symbols to Remove or Update |
|------|-------------------------------------------|
| `src/ets2_realism/fetch/tier2_portals.py` | Delete `RU_ROSSTAT_*`, `IL_MOE_*`, `AE_MOEI_*`, `ZA_DMRE_CEF_*`, `NG_NBS_*` (L73–101), `_discover_xlsx_links`, `_NG_*_RE`, `_iter_xlsx_rows` (L284–334), `fetch_ru_rosstat`, `fetch_il_moe`, `fetch_ae_moei`, `fetch_za_dmre_cef`, `fetch_ng_nbs` + their helpers (L832–1429). Narrow `TIER2_PORTAL_FEED_NAMES` (L103–116) and `fetch_all_tier2_portals()` (L1431–1448) to `{"is_gasvaktin", "ch_bfs_lik", "md_anre", "mk_erc", "sa_aramco"}`. |
| `src/ets2_realism/fetch/__init__.py` | Remove the 5 `*_URL` and 5 `fetch_*` imports and `__all__` entries (L113–137, 140–246). |
| `src/ets2_realism/fetch/pipeline.py` | Remove the 5 keys from `_FEED_PRECEDENCE` (L78–83). |
| `src/ets2_realism/normalize/lockfile.py` | Remove `"il_moe"`, `"ae_moei"`, `"za_dmre_cef"`, `"ng_nbs"` from `MONTHLY_LIVE_SOURCES` (L62–66); add `RETIRED_LIVE_SOURCES: Final[frozenset[str]]` containing the 5 retired Tier 2 sources (plus any triage-demoted live sources). |
| `src/ets2_realism/publish/changelog.py` | Remove the 5 sources from `_TIER2_PORTAL_SOURCES` (L57–63) and remove `Russia Rosstat, Israel MoE, UAE MOEI, South Africa DMRE/CEF, Nigeria NBS` from the Tier 2 Attribution & Licensing line (L508–510). |
| `tests/test_fetch_tier2_portals.py` | Remove defunct portal tests (`test_fetch_ae_moei_*`, `test_fetch_ru_rosstat_*`, `test_fetch_il_moe_*`, `test_fetch_za_dmre_cef_*`, NG NBS blocks); retarget circuit-breaker tests (L165, 188, 201) to `fetch_sa_aramco` / `fetch_md_anre`; update `TIER2_PORTAL_FEED_NAMES` and `fetch_all_tier2_portals` assertions to the 5 active portals. |
| `tests/test_fetch_pipeline.py` | Remove imports of the 5 retired URLs (L50–60); update `test_run_price_fetch_tier2_all_10_failing...` (L1265–1342) to 5 active portals (`tier2_feeds_failed == 5`); update `test_run_price_fetch_tier2_live_updates...` (L1344–1482) to exercise active portals (`is_gasvaktin`, `ch_bfs_lik`, `md_anre`, `mk_erc`, `sa_aramco`) for bounds/WoW guards; update `test_cli_no_tier2_flag...` (L1522–1524) to check active portal names. |
| `tests/test_normalize_fuel.py` | Update parametrized monthly staleness rows (L336–337, 341, 362) from `ae_moei`/`za_dmre_cef` to `sa_aramco`/`ch_bfs_lik`. |
| `tests/test_publish_release.py` | Update synthetic Tier 2 lock entry & alert scope (L824, 991) from `ae_moei` to `sa_aramco` / `ch_bfs_lik`, and update D-12 attribution list (L927–932) to the 5 active Tier 2 portals. |

#### 6.2 Curated `RU` Tier 3 Baseline & Retired-Source Migration Seam (D-06)
- **Current verified state:**
  - `data/curated/tier3_fuel_baselines.json`: 186 entries (`RU` absent); `AE` (`0.67/0.69`), `IL` (`1.92/1.978`), `NG` (`0.82/0.58`), `ZA` (`1.04/1.14`), `BR` (`0.99/1.01`), `JP` (`0.94/1.06`), `AR` (`1.05/1.02`), all `verified_date: "2026-11-25"` `[VERIFIED: data/curated/tier3_fuel_baselines.json:10-15,45-50,143-148,500-505,556-561,836-841,1284-1289]`.
  - `state/prices.lock.json:5134-5163`: `RU` currently has `"source": "baseline_1.62_seeded"`, `"data_date": "2026-11-20"`, `"eur_per_liter": 0.851`, `"fallback_used": true` `[VERIFIED: state/prices.lock.json:5134-5163]`.
  - `src/ets2_realism/normalize/lockfile.py:268-291`: `seed_initial_lockfile()` checks `if iso2 in baseline_eur_by_iso2:` **before** `elif iso2 in tier3_baselines:`!
  - `src/ets2_realism/fetch/pipeline.py:604-663`: preserves `previous_entry.source` (`baseline_1.62_seeded`) and `previous_entry.data_date` (`2026-11-20`) for seeded entries, AND retains any non-seeded retired source (`ru_rosstat`, `ae_moei`, etc.) forever with a `price_lockfile_retained` alert!
- **Prescriptive fix across all 3 touchpoints:**
  1. **`data/curated/tier3_fuel_baselines.json`:** Add `"RU"` (e.g. `diesel_eur_per_liter: 0.74`, `petrol_95_eur_per_liter: 0.67`, `clamped_to_floor: false`, `verified_date: "2026-12-02"`, `source_note: "Russia Rosstat weekly consumer fuel bulletin curated baseline (reclassified to Tier 3; non-public state TLS root CA)."`) and refresh `verified_date: "2026-12-02"` and current EUR/L figures for `RU`, `AE`, `IL`, `NG`, `ZA` (plus `BR`, `JP`, `AR` and top-level `verified_date: "2026-12-02"`). Keep canonical `sort_keys=True, indent=2`, LF-only, no BOM.
  2. **`src/ets2_realism/normalize/lockfile.py`:**
     - Add `RETIRED_LIVE_SOURCES: Final[frozenset[str]] = frozenset({"ru_rosstat", "ae_moei", "il_moe", "ng_nbs", "za_dmre_cef"})` (extend if any triage feed is demoted).
     - In `seed_initial_lockfile()` (`lockfile.py:268-291`), reorder precedence to:
       1. `if iso2 in tier3_baselines:` → `PROMODS_CURATED_SEED_SOURCE` if `iso2 in PROMODS_EXTENDED_ISO2S` else `TIER3_CURATED_BASELINE_SOURCE` (`license = TIER3_CURATED_BASELINE_LICENSE`, `data_date = seed_date if seed_date is not None else t3_entry.verified_date`).
       2. `elif iso2 in baseline_eur_by_iso2:` → `BASELINE_SEEDED_SOURCE` (for the remaining 35 Vanilla countries).
       3. `elif iso2 in EXTRA_EU_SEED_EUR_PRICES:` → `BASELINE_SEEDED_SOURCE` (`CY`, `IE`, `MT`).
  3. **`src/ets2_realism/fetch/pipeline.py` (Stage 5 uncovered-territory resolution):**
     When no live candidate succeeded for `iso2`:
     - If `t3_entry is not None` and (`previous_entry is None` or `previous_entry.source in SEEDED_LOCKFILE_SOURCES` or `previous_entry.source in RETIRED_LIVE_SOURCES`):
       - Build entry directly from `t3_entry` using:
         - `source = PROMODS_CURATED_SEED_SOURCE if iso2 in PROMODS_EXTENDED_ISO2S else TIER3_CURATED_BASELINE_SOURCE`
         - `license_name = PROMODS_CURATED_SEED_LICENSE if iso2 in PROMODS_EXTENDED_ISO2S else TIER3_CURATED_BASELINE_LICENSE`
         - `data_date = t3_entry.verified_date`
       - Emits **zero** `price_lockfile_retained` alerts and moves `RU` (and any retired `ru_rosstat`/`ae_moei`/`il_moe`/`ng_nbs`/`za_dmre_cef` entry) seamlessly onto the 180-day `TIER3_CURATED_STALE_DAYS` window!
     - Else if `previous_entry is not None`:
       - If `previous_entry.source in SEEDED_LOCKFILE_SOURCES` (Vanilla non-EU without Tier 3 entry, e.g. `AL`, `BA`, `CH`, `ME`, `MK`, `RS`, `TR`, `XK`): reprice via live FX keeping `previous_entry.data_date`, `previous_entry.source`, `previous_entry.license`.
       - Else (transient outage on an **active** live feed): retain `previous_entry.model_copy(update={"fallback_used": True})` and emit `price_lockfile_retained` if `not candidates`.
     - Else (fresh bootstrap without `t3_entry`): build from `baseline_seed.countries[iso2]` / `EXTRA_EU_SEED_EUR_PRICES`.
  4. **Lockstep test updates:**
     - `tests/test_global_registry_expansion.py:196-198`: update `expected_iso2s = (ALL_LOCKFILE_TERRITORY_ISO2S - EUROPEAN_TERRITORY_ISO2S) | {"RU"}` (`187` territories).
     - `tests/test_fetch_pipeline.py:429-431`: remove `"RU"` from the `BASELINE_SEEDED_SOURCE` loop and assert `loaded.countries["RU"].source == TIER3_CURATED_BASELINE_SOURCE`.
     - Add dedicated unit tests verifying migration from (a) `RU` `baseline_1.62_seeded` → `tier3_curated_baseline` with zero `stale_fallback` after 40 days, and (b) `AE`/`IL`/`NG`/`ZA`/`RU` legacy lockfile entries with `source in RETIRED_LIVE_SOURCES` → `tier3_curated_baseline` / `promods_curated_seed` with zero `price_lockfile_retained` alerts!

#### 6.3 Live `ubuntu-latest` Triage Plan for `it_mimit`, `ar_energia`, `br_anp`, `jp_meti` (D-07)
1. **Per-feed tunings applied in Wave 2:**
   - `it_mimit` (`fetch/national.py`): `IT_MIMIT_TIMEOUT = httpx.Timeout(connect=10.0, read=45.0, write=10.0, pool=10.0)` and `IT_MIMIT_HEADERS = {"Accept": "text/csv,*/*;q=0.8", "Accept-Language": "it-IT,it;q=0.9"}`.
   - `ar_energia` (`fetch/global_tier1.py`): fixed slug `precios-en-surtidor`, allowlisted `http://`→`https://` upgrade, `timeout=40.0`.
   - `br_anp` (`fetch/global_tier1.py`): `BR_ANP_HEADERS = {"Accept": "text/csv,*/*;q=0.8", "Accept-Language": "pt-BR,pt;q=0.9"}`.
   - `jp_meti` (`fetch/global_tier1.py`): `JP_METI_HTML_HEADERS = {"Accept": "text/html,application/xhtml+xml,*/*;q=0.8", "Accept-Language": "ja,en;q=0.8"}` and `JP_METI_XLSX_HEADERS = {"Accept": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*;q=0.8", "Accept-Language": "ja,en;q=0.8"}`.
2. **How Phase 8 runs `ubuntu-latest` triage cleanly during execution:**
   - Local Windows/residential tests cannot replicate GitHub Actions Azure US datacenter IP WAF filtering (where `br_anp` got `Errno 104` TCP RST, `jp_meti` got HTTP 403, `it_mimit` timed out, and `ar_energia` hit SSL handshake timeout in PR `#1`).
   - Plan an explicit **human-verify / live-runner triage checkpoint** after Waves 1–3 complete: push the Phase 8 branch and trigger a live `ubuntu-latest` run (either via `gh workflow run phase-a-release.yml --ref <branch>` or running `uv run pytest -m live_network -k "ar_energia or it_mimit or br_anp or jp_meti or fuel_prices_eu"` on an `ubuntu-latest` workflow dispatch), inspecting the per-feed outcomes from real Azure runner IPs.
3. **Clean demotion contract (for any feed confirmed blocked on `ubuntu-latest`):**
   - Remove the blocked feed's task from the default schedule in `fetch/pipeline.py` (and default `fetch_all_national_feeds()` / `fetch_all_global_tier1_feeds()` if desired — **recommended:** keep `fetch_it_mimit`, `fetch_ar_energia`, `fetch_br_anp`, `fetch_jp_meti` exported in `fetch/__init__.py` and fully unit-tested as standalone helpers for residential/local use, while removing blocked feeds from default `fetch_all_*` / `run_price_fetch()` schedule and adding their source names to `RETIRED_LIVE_SOURCES` so weekly CI runs emit **0 permanent warning alerts**!).
   - Zero coverage regression: `BR`, `JP`, `AR` fall cleanly onto refreshed `data/curated/tier3_fuel_baselines.json`, and `IT` retains full live 4-grade coverage via `ec_weekly_oil_bulletin` + `fuel_prices_eu`!

---

### 7. Detailed Technical Specifications — `FEED-04` (Bounded Concurrency & 6-Stage `pipeline.py`)

#### 7.1 `fetch/http.py` — `_HostLimitedTransport`, `_SemaphoreReleasingStream` & `timeout` Union
- **Verified against `httpx 0.28.1` `[VERIFIED: uv run --offline python]`:**
  - `httpx.SyncByteStream`, `httpx.BaseTransport`, `httpx.HTTPTransport(verify=True, limits=httpx.Limits(max_connections=24, max_keepalive_connections=16))`, `httpx.Timeout`, and `httpx.USE_CLIENT_DEFAULT` all typecheck cleanly and operate synchronously.
  - Export constants:
    - `DEFAULT_FETCH_MAX_WORKERS: Final[int] = 8`
    - `MAX_FETCH_MAX_WORKERS: Final[int] = 16`
    - `DEFAULT_MAX_CONCURRENT_PER_HOST: Final[int] = 2`
- **Per-request timeout helper `_resolve_request_timeout(timeout: float | httpx.Timeout | None)`:**
  - `None` → `httpx.USE_CLIENT_DEFAULT`
  - `httpx.Timeout` → validate every non-`None` component (`timeout.connect`, `timeout.read`, `timeout.write`, `timeout.pool`) is `not isinstance(v, bool)` and `math.isfinite(v) and v > 0.0`, then return `timeout`.
  - `int | float` (not `bool`) → validate `math.isfinite(timeout) and timeout > 0.0`, return `httpx.Timeout(float(timeout))`.
  - Otherwise raise `ValueError`.
  - Add `timeout: float | httpx.Timeout | None = None` to `fetch_bytes_with_retry()`, `_post_bytes_with_retry()`, `post_form_bytes_with_retry()`, and `post_json_bytes_with_retry()`, passing `timeout=resolved_timeout` into `client.stream(...)`.
- **`_HostLimitedTransport` edge cases:**
  - Guard against empty `request.url.host` (fallback key `""`) and normalize `host.lower()`.
  - Guard double-wrapping in `create_http_client()`: if `isinstance(transport, _HostLimitedTransport)`, use as-is; otherwise wrap both real `httpx.HTTPTransport(verify=True, limits=...)` and caller-injected `transport` (e.g. `httpx.MockTransport`) in `_HostLimitedTransport(base_transport, max_per_host=max_per_host)`.
  - Ensure `sem.release()` executes **exactly once** via `_SemaphoreReleasingStream._release_once()` guarded by `threading.Lock()` in BOTH `close()` (always invoked by `client.stream(...)` context manager exit, even when `_read_bounded_response()` raises `ValueError` on byte cap) AND exception paths in `handle_request()` / `__iter__()`.

#### 7.2 Preserving All 6 Existing `create_http_client` Monkeypatch Seams (CRITICAL PITFALL)
- **Verified in repo `[VERIFIED: tests/test_fetch_pipeline.py:490,1234,1496,1608,1665; tests/test_fetch_fx.py:457,485]`:**
  All 7 existing test stubs monkeypatch `pipeline_mod.create_http_client` or `fx_mod.create_http_client` with:
  ```python
  def _patched_create(*, timeout: float = 20.0, transport: httpx.BaseTransport | None = None) -> httpx.Client:
  ```
- **Rule:** Inside `fetch/pipeline.py` and `fetch/fx.py`, call `create_http_client(timeout=timeout, transport=transport)` **without** passing extra `max_connections=` or `max_per_host=` kwargs! Because `create_http_client()` already defaults `max_connections` to `max(24, max_connections or 24)` (`24 >= 16 == MAX_FETCH_MAX_WORKERS`) and `max_per_host=DEFAULT_MAX_CONCURRENT_PER_HOST` (`2`), real clients get full connection pool sizing and per-host capping automatically while 100% of existing monkeypatches keep working untouched!

#### 7.3 6-Stage `fetch/pipeline.py`, `max_workers` Threading & Determinism Invariants
- Add shared helper `run_bounded_tasks` (in `fetch/http.py` or a small internal `fetch/_concurrency.py` helper — zero AST DAG impact):
  ```python
  def validate_max_workers(max_workers: int) -> int:
      if isinstance(max_workers, bool) or not (1 <= max_workers <= MAX_FETCH_MAX_WORKERS):
          raise ValueError(
              f"max_workers must be an integer between 1 and {MAX_FETCH_MAX_WORKERS}, "
              f"got {max_workers!r}"
          )
      return max_workers

  def run_bounded_tasks(
      tasks: Sequence[Callable[[], T]],
      *,
      max_workers: int = DEFAULT_FETCH_MAX_WORKERS,
  ) -> list[T]:
      workers = validate_max_workers(max_workers)
      if workers == 1 or len(tasks) <= 1:
          return [task() for task in tasks]
      with ThreadPoolExecutor(max_workers=min(workers, len(tasks))) as pool:
          futures = [pool.submit(task) for task in tasks]
          return [fut.result() for fut in futures]
  ```
- **Tier 2 budget constants (`fetch/tier2_portals.py`):**
  - `TIER2_DEFAULT_TIMEOUT_SECONDS: Final[float] = 10.0`
  - `TIER2_DEFAULT_MAX_RETRIES: Final[int] = 1`
  - Thread `timeout: float | None = TIER2_DEFAULT_TIMEOUT_SECONDS` and `max_retries: int = TIER2_DEFAULT_MAX_RETRIES` into all 5 active Tier 2 collectors and `fetch_all_tier2_portals()`.
  - In `pipeline.py`, pass `tier2_timeout = min(timeout, TIER2_DEFAULT_TIMEOUT_SECONDS)` so tighter CLI `--timeout 5` is honored!
- **Canonical slot ordering in Stage 3 (`_run_fuel_feeds_stage`):**
  Submit ONE flat task list to `run_bounded_tasks(tasks, max_workers=max_workers)` (never nested `ThreadPoolExecutor`s!):
  1. `ec_weekly_oil_bulletin` (via `pipeline.py`'s module-global `fetch_ec_weekly_oil_bulletin`)
  2. Active national feeds (referencing `national.py` task list, keeping `de_tankerkoenig` 5-city loop sequential inside its worker thread and passing `now_date=now_dt.date()` to `nl_cbs_80416ned`)
  3. `fuel_prices_eu` (via `pipeline.py`'s module-global `fetch_fuel_prices_eu` — preserves `monkeypatch.setattr("ets2_realism.fetch.pipeline.fetch_fuel_prices_eu", ...)` in `tests/test_fetch_pipeline.py`!)
  4. Active Global Tier 1 feeds (when `include_global=True`)
  5. 5 active Tier 2 portals with `timeout=min(timeout, TIER2_DEFAULT_TIMEOUT_SECONDS)` and `max_retries=TIER2_DEFAULT_MAX_RETRIES` (when `include_tier2=True`)
  Then Stage 3b (sequential): if `not ec_wob.ok or len(ec_wob.quotes) < 27`, invoke `fetch_fionnhughes_fallback(client, sleep_fn=sleep_fn)` and assemble `all_fuel_results = [ec_wob, *national_results, *([fionnhughes] if fionnhughes else []), fuel_prices_eu, *global_tier1_results, *tier2_results]` — preserving exact v1.0 slot order!
- **6 typed internal stages in `fetch/pipeline.py`:**
  1. `_prepare_fetch_context()` → `_FetchContext` (handles `seed_offline` and `fx_only` routing, validates `max_workers` and `timeout`)
  2. `_run_fx_stage()` → `_FxStageResult` (Stage 1 concurrent FX `min(max_workers, 4)` + `cross_validate_fx_rates(include_extended=True)`)
  3. `_run_fuel_feeds_stage()` → `list[RawFuelFeedResult]` (Stage 2 flat concurrent feeds + Stage 2b conditional `fionnhughes`)
  4. `_compile_feed_status_and_outage_gate()` → `_FeedStatusSummary` (statuses, outage alerts, tier counts, `eu_tier1_feeds_succeeded == 0` abort check)
  5. `_resolve_territory_prices()` → `_ResolvedTerritories` (single-threaded precedence, D-03 `EU27_ISO2S` fallback flag, supplemental grades, D-06 Tier 3 / retired-source migration)
  6. `_finalize_lockfile_and_report()` → `FetchRunReport` (staleness, canonical `_sort_alerts()`, atomic lockfile write)
- **CLI flag (`src/ets2_realism/cli.py:675-739,1591-1650`):**
  - Add `--max-workers` (`type=int`, `default=DEFAULT_FETCH_MAX_WORKERS`, help `"Maximum concurrent HTTP fetch workers (1..16, default: 8)."`) to `fetch_parser`.
  - In `_handle_fetch()`: validate `1 <= max_workers <= MAX_FETCH_MAX_WORKERS`; on invalid value print clear error to `sys.stderr` and return `1`. Forward `max_workers=max_workers` to `run_price_fetch()`.

---

### 8. Detailed Technical Specifications — `FEED-05` (Opt-In `live_network` Canaries)

#### 8.1 `pyproject.toml` Offline-Default Configuration
```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
addopts = ["-ra", "--strict-markers", "-m", "not live_network"]
markers = [
    "local_ets2: tests requiring local ETS2 1.62.3.3s archives",
    "local_promods: tests requiring local ProMods or user map-combo archives",
    "live_network: opt-in live HTTPS canary tests against upstream FX/fuel/OSM endpoints (deselected by default)",
]
```
- `uv run --offline pytest` and `.github/workflows/ci.yml` (`uv run pytest`) automatically deselect every `live_network` test (zero network traffic).
- `uv run pytest tests/test_live_canaries.py` without `-m live_network` collects and deselects all tests (safe against accidental execution).
- `uv run pytest -m live_network tests/test_live_canaries.py` overrides `addopts` `-m` and executes the live canaries.
- Add minimal lockstep assertion in `tests/test_cli_scaffold.py:154-156` verifying `"not live_network"` is in `addopts` and `any(m.startswith("live_network:") for m in markers)`.

#### 8.2 `tests/test_live_canaries.py` Matrix
- Module-level `pytestmark = pytest.mark.live_network` and `@pytest.fixture(scope="module") def live_client() -> Iterator[httpx.Client]: with create_http_client(timeout=20.0) as client: yield client`.
- **Group 1 — Core FX & Cross-Validation (Strict FAIL):**
  - `test_live_fx_frankfurter_v2`, `test_live_fx_ecb_daily_xml`, `test_live_fx_fawazahmed0`, `test_live_fx_cbr_daily_xml`: HTTP 200, valid ISO `data_date`, expected currency coverage (`ECB_COVERED_CURRENCIES`, `RUB`, `>= 120` on `fawazahmed0`), rates inside `ALL_CURRENCY_SANITY_BANDS` (respecting `CURRENCY_EXCLUDED_PROVIDERS` for `SYP`/`KPW`!).
  - `test_live_fx_cross_validation_clean`: `fetch_all_fx_quotes(live_client)` → `cross_validate_fx_rates(..., include_extended=True)` returns `ok=True`, `len(rates) == len(ALL_REFERENCE_FX_RATES)`, zero `fx_sanity_rejected` / `fx_divergence_rejected` alerts (explicitly verifying `IRR`, `VES`, `SYP`, `KPW` succeed cleanly!).
- **Group 2 — Active EU Core & Fallbacks (Strict FAIL):**
  - `ec_weekly_oil_bulletin` (all 27 EU member states, `GR` present, `EL` absent), `fuel_prices_eu` (`/live/api.php?action=summary`, `AU` + `IT` + `"Data: fuel-prices.eu, CC BY 4.0"`), `fionnhughes_ec_wob`, `uk_desnz`, `no_ssb_09654`, `fr_economie_ods`, `es_miteco`, `nl_cbs_80416ned` (verifying `data_date` is recent, not `2006-01-05`!).
- **Group 3 — Active Keyless Global Tier 1 (Strict FAIL on active CI feeds):**
  - `co_sicom`, `my_opendosm` (plus `ar_energia`, `br_anp`, `jp_meti`, `it_mimit` aligned with `ubuntu-latest` triage outcome — demoted cloud-blocked feeds clearly separated or marked diagnostic `xfail` on known cloud-IP WAF/timeout errors while still strict-failing on parser drift!).
- **Group 4 — Optional Keyed Feeds (Skip if unset; Strict FAIL + Secret Non-Leakage if set):**
  - `de_tankerkoenig` (`TANKERKOENIG_API_KEY`), `us_eia_v2` (`EIA_API_KEY`), `kr_opinet` (`OPINET_API_KEY`), `cl_cne` (`CNE_API_TOKEN`): `pytest.skip()` when env var unset; when set, assert `res.ok is True`, `res.skipped is False`, valid quotes, and raw secret value never appears in `res.error` or `res.model_dump_json()`.
- **Group 5 — Active Tier 2 Portals (5 only):**
  - **Strict FAIL:** `is_gasvaktin` (`IS`, ISK/L), `ch_bfs_lik` (`CH`, BFS DAM `.xlsx`, CHF/L `petrol_95`/`diesel`, zero `tier2_selector_drift`).
  - **Strict FAIL on parser/encoding drift; `pytest.xfail` ONLY on transient `403`/`429` (`tier2_rate_limited`):** `md_anre`, `mk_erc`, `sa_aramco`.
- **Group 6 — End-to-End Concurrent Dry-Run SLA (Strict FAIL):**
  - `run_price_fetch(lock_path=tmp_path / "prices.lock.json", write_lock=False, max_workers=8)` timed via `time.monotonic()`: assert `elapsed < 90.0`, `report.ok is True`, `report.eu_tier1_feeds_succeeded >= 5`, `report.fx_currencies_validated >= 140`, `report.countries_updated >= 35`, zero `error`-severity alerts, and `not (tmp_path / "prices.lock.json").exists()`.
- **Group 7 — `westnordost` OSM Speed Rules Canary (Strict FAIL):**
  - Fetch `DEFAULT_WESTNORDOST_RULES_URL` with `WESTNORDOST_ALLOWED_HOSTS` via `fetch_bytes_with_retry()` (never touches Overpass); assert valid JSON dict containing `"DE"`, `"FR"`, `"GB"`, `"NO"`, `"PL"`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| OOXML ZIP-bomb / XXE protection for `ch_bfs_lik` | Custom `zipfile` validation loop | `validate_ooxml_zip_safety()` in `src/ets2_realism/fetch/_parsing.py` | Already hardened with 64 KiB chunked `read_stream_bounded()`, entry count cap, encryption rejection, and UTF-8/UTF-16 `DOCTYPE`/`ENTITY` scanning |
| HTML text/table extraction for `sa_aramco` | Regex scraping over raw HTML tags | `extract_html_tables()` + `extract_html_text()` in `src/ets2_realism/fetch/_html.py` | Strips `<script>`/`<style>`, decodes HTML entities, normalizes whitespace deterministically using stdlib `HTMLParser` |
| HTTP connection pooling & TLS verification | Custom `urllib.request` / `http.client` pools or per-worker `httpx.Client` | Single shared `httpx.Client` + `_HostLimitedTransport` wrapping `httpx.HTTPTransport(verify=True, limits=...)` | `httpcore 1.0.9` `ConnectionPool` is thread-safe (`ThreadLock`), avoids `MockTransport` double-close races, and guarantees uniform TLS + per-host limits |
| Deterministic concurrent aggregation | `concurrent.futures.as_completed()` + post-hoc sorting hacks | Fixed-slot submission + `[fut.result() for fut in futures]` + `_sort_alerts()` | Preserves exact `provider_statuses` and candidate order across all `max_workers` values (`1..16`) |
| Decimal rounding & FX divergence math | Binary `float` rounding or ad-hoc `abs(a-b)/a` | Existing `round_eur_per_liter()`, `round_local_price()`, `_compute_divergence_pct_decimal()` | Exact `Decimal` `ROUND_HALF_UP` prevents IEEE-754 tie-breaking drift |

## Common Pitfalls

### Pitfall 1: Pydantic v2 `strict=True` Rejects `list` for `tuple[str, ...]` in `model_validate()`
- **What goes wrong:** Declaring `excluded_providers: tuple[str, ...] = ()` on `CurrencyMetadataEntry` causes `CurrencyMetadataEntry.model_validate({"excluded_providers": ["fawazahmed0"], ...})` to raise `ValidationError: tuple_type` under `ConfigDict(strict=True)`.
- **How to avoid:** Declare `excluded_providers: list[str] = Field(default_factory=list)` on `CurrencyMetadataEntry` (matching existing repo models) and expose immutable `CURRENCY_EXCLUDED_PROVIDERS: Final[dict[str, frozenset[str]]]` at module level `[VERIFIED: uv run --offline python]`.

### Pitfall 2: `currencies.json` Canonical Round-Trip & `tier3_fuel_baselines.json` Exact Count Assertions
- **What goes wrong:** Editing `currencies.json` manually without emitting default `"excluded_providers": []` / `"regime_note": null` on all 151 entries fails `_assert_clean_room_canonical_json` in `tests/test_global_registry_expansion.py:118-121`; adding `"RU"` to `tier3_fuel_baselines.json` fails `assert len(expected_iso2s) == 186` at line `197`.
- **How to avoid:** Re-serialize both JSON registries canonically via `model_dump(mode="json")` with `indent=2, sort_keys=True, ensure_ascii=False` + `\n`, and update `tests/test_global_registry_expansion.py:143-144,196-198` in lockstep.

### Pitfall 3: Breaking 7 Existing `create_http_client` Test Monkeypatches
- **What goes wrong:** Passing `max_connections=` or `max_per_host=` from `pipeline.py` / `fx.py` into `create_http_client(...)` crashes 7 existing tests whose `_patched_create` only accepts `(*, timeout=20.0, transport=None)`.
- **How to avoid:** Give `create_http_client()` optional `max_connections: int | None = None` and `max_per_host: int = DEFAULT_MAX_CONCURRENT_PER_HOST` defaults (`24` and `2`), and call `create_http_client(timeout=timeout, transport=transport)` inside `pipeline.py` and `fx.py`.

### Pitfall 4: CBS OData v3 `$filter` Percent-Encoding via `httpx` `params=`
- **What goes wrong:** Passing `params={"$filter": "Perioden ge '20261021'", "$top": "100"}` causes `httpx` to encode `$` → `%24` and `'` → `%27`, which OData v3 gateways often reject or ignore.
- **How to avoid:** Build the exact literal query string `f"{NL_CBS_80416NED_URL}?$filter=Perioden%20ge%20'{cutoff_yyyymmdd}'&$top=100"` and pass `params=None`.

### Pitfall 5: Saudi Aramco Adjacent-Block Kerosene Bleed into Diesel
- **What goes wrong:** In Aramco's live card sequence `[..., "1.79", "Diesel", "1.75", "Kerosene"]`, checking `blocks[i + 1]` before `blocks[i - 1]` assigns Kerosene's `1.75` to `Diesel` instead of `1.79`.
- **How to avoid:** Scan price-before-label (`blocks[i]` = standalone price, `blocks[i + 1]` = grade label) across all blocks FIRST, and only fall back to label-before-price if Pass 2 yields zero grades.

### Pitfall 6: BFS DAM `su-d-05.02.91` Trailing Future `None` Rows
- **What goes wrong:** Picking the last row with a valid `datetime` in `col 0` selects `2026-12-01` where all price cells are `None`, throwing `tier2_selector_drift`.
- **How to avoid:** Require both positive `diesel` and positive `petrol_95` on a row before updating `(best_date, best_prices)`, skipping trailing future `None` rows and `'Quelle: LIK / Source: IPC'` footer rows.

### Pitfall 7: `RU` Staying on `baseline_1.62_seeded` (30d Stale Window) & Retired Portal `price_lockfile_retained`
- **What goes wrong:** `seed_initial_lockfile()` checks `baseline_eur_by_iso2` before `tier3_baselines`, and `pipeline.py` preserves `previous_entry.source` for seeded/retired entries — causing `RU` to remain `baseline_1.62_seeded` and emit `stale_fallback` after 30 days, and retired Tier 2 entries (`ae_moei`, etc.) to emit `price_lockfile_retained` forever.
- **How to avoid:** Check `tier3_baselines` before `baseline_eur_by_iso2` in `seed_initial_lockfile()`, define `RETIRED_LIVE_SOURCES` in `normalize/lockfile.py`, and upgrade any `None` / `SEEDED_LOCKFILE_SOURCES` / `RETIRED_LIVE_SOURCES` territory with a `t3_entry` directly to `tier3_curated_baseline` (`promods_curated_seed` for ProMods extended) using `t3_entry.verified_date`.

### Pitfall 8: Per-Worker `httpx.Client(transport=transport)` Double-Close Race
- **What goes wrong:** Creating one `httpx.Client` per thread over a shared `MockTransport` causes the first finishing thread's `__exit__()` to close the shared transport while other threads are still in flight.
- **How to avoid:** Always share ONE `httpx.Client` across all Stage 1 FX and Stage 2 fuel worker threads.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `https://www.fuel-prices.eu/live/api.php?action=summary` (country-level daily aggregate) still returns HTTP 200 publicly despite the `2026-12-02` `/api/docs` wording restricting station-level JSON/GeoJSON endpoints | §4.4, §10 | If `/live/api.php?action=summary` now returns HTTP 403/404, `fuel_prices_eu` would fail in live CI; mitigate by live-checking it during the Phase 8 triage step before locking final CI schedule |
| A2 | `data.countries` in `/live/api.php?action=summary` is either a list of country objects or a dict keyed by ISO-2 code containing `fuels.{diesel,sp95,sp98,gpl,e85}.avg` and `last_fetched_iso` | §4.4 | Defensive dual-shape parser handles both dict and list; live canary verifies exact live payload before merge |
| A3 | Exact `ubuntu-latest` Azure runner IP behavior for tuned `ar_energia`, `it_mimit`, `br_anp`, `jp_meti` cannot be predicted from local Windows residential IP | §6.3 | Resolved empirically by the planned `ubuntu-latest` triage checkpoint in Phase 8 |

## Open Questions

1. **`fuel-prices.eu/live/api.php?action=summary` live availability & TOS alignment (`2026-12-02` `/api/docs` change) — (RESOLVED)**
   - *Live resolution (`2026-12-02`):* Verified directly that both `/live/api.php?action=summary` and `/live/board_now.php` now return `HTTP 403` (`"This endpoint is for internal fuel-prices.eu site use only"`). Amended `08-CONTEXT.md` `D-02`/`D-03` and `08-RESEARCH.md` §4.4 migrate `fuel_prices_eu` to the official, unauthenticated, daily-rebuilt `CC BY 4.0` D2 dataset (`https://www.fuel-prices.eu/research/data/d2-national-daily/fp-d2-national-daily.csv.gz`, verified live HTTP 200, `137.8 kB`), with bounded 16 MiB gzip decompression and `"does not grant a licence"` row filtering.
2. **`ubuntu-latest` triage verdict for `ar_energia`, `it_mimit`, `br_anp`, `jp_meti` — (SCHEDULED IN 08-06)**
   - *What we know:* All 4 feeds have verified working parsers locally/historically, but failed from Azure runner IPs in PR `#1` (`ar_energia` SSL timeout, `it_mimit` timeout, `br_anp` TCP RST, `jp_meti` HTTP 403).
   - *Scheduled plan:* Tuned in `08-03` per `D-07` and triaged live against `ubuntu-latest` at the blocking decision checkpoint in `08-06` Task 2, with clean demotion of any persistently Azure-IP-blocked feed(s) out of default `run_price_fetch()` in `08-06` Task 3 while retaining standalone `fetch_*()` helpers and refreshed Tier 3 baselines.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | All runtime & tests | ✓ | `3.12.13` | — |
| `uv` | Offline test/lint/typecheck runner | ✓ | installed (`C:\Users\User\.local\bin\uv.EXE`) | — |
| `git` | Branching & atomic commits | ✓ | installed (`C:\tools\git\bin\git.EXE`) | — |
| `gh` CLI | Optional live `ubuntu-latest` workflow dispatch / log inspection | ✓ | installed (`C:\Program Files\GitHub CLI\gh.EXE`) | Manual GitHub Actions UI dispatch |
| `httpx` / `httpcore` | Hardened transport & concurrency | ✓ | `0.28.1` / `1.0.9` | — |
| `openpyxl` | BFS DAM `.xlsx` parser | ✓ | `3.1.5` | — |
| `pydantic` | Strict frozen models | ✓ | `2.14.3` | — |
| `pytest` | Offline & opt-in live test suite | ✓ | `9.2.0` | — |

**Missing dependencies with no fallback:** None.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | `pytest 9.2.0` (`pyproject.toml` `[tool.pytest.ini_options]`) |
| Config file | `pyproject.toml` (updating `addopts = ["-ra", "--strict-markers", "-m", "not live_network"]`) |
| Quick run command | `uv run --offline python -u -m pytest tests/test_fetch_http.py tests/test_fetch_fx.py tests/test_fetch_fuel.py tests/test_fetch_global_tier1.py tests/test_fetch_tier2_portals.py tests/test_fetch_pipeline.py tests/test_normalize_fx.py tests/test_normalize_fuel.py tests/test_global_registry_expansion.py -q --tb=short` |
| Full offline suite command | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q --tb=short` |
| Opt-in live canary command | `uv run python -u -m pytest -m live_network tests/test_live_canaries.py -v --tb=short` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|--------------|
| FEED-01 | `nl_cbs_80416ned` 30d `$filter` + 90d fallback + `now_date`; `no_ssb_09654` PxWebApi v2 URL; `fuel_prices_eu` `/live/api.php?action=summary` (5 grades, `AU` primary vs EU-27 fallback, `CC BY 4.0`); `ch_bfs_lik` BFS DAM `.xlsx` (future `None` rows, `Heizöl` skip, OOXML safety); `sa_aramco` heading cards + Kerosene exclusion; `ar_energia` slug + allowlisted `http→https` + `40s` timeout | unit + integration | `uv run --offline python -u -m pytest tests/test_fetch_fuel.py tests/test_fetch_global_tier1.py tests/test_fetch_tier2_portals.py tests/test_fetch_pipeline.py -q --tb=short` | ✅ (update & expand) |
| FEED-02 | `currencies.json` canonical round-trip, updated `IRR`/`VES`/`SYP`/`KPW` envelopes, `excluded_providers` skipping before sanity checks, `KPW` intentional single-source (`fallback_used=False`, 0 warnings), strict 10% gate preserved on convertible currencies | unit | `uv run --offline python -u -m pytest tests/test_global_registry_expansion.py tests/test_normalize_fx.py -q --tb=short` | ✅ (update & expand) |
| FEED-03 | 5 defunct Tier 2 portals completely removed (`TIER2_PORTAL_FEED_NAMES` == 5 active); curated `RU` + refreshed Tier 3 baselines; `RU` & retired-source migration to `tier3_curated_baseline` with 0 `price_lockfile_retained` / 30d `stale_fallback`; tuned headers/timeouts for triage feeds | unit + integration | `uv run --offline python -u -m pytest tests/test_fetch_tier2_portals.py tests/test_fetch_pipeline.py tests/test_normalize_fuel.py tests/test_publish_release.py tests/test_global_registry_expansion.py -q --tb=short` | ✅ (update & expand) |
| FEED-04 | `_HostLimitedTransport(max_per_host=2)` peak in-flight <= 2, `_SemaphoreReleasingStream` release on error/byte-cap, `timeout: float \| httpx.Timeout \| None` overrides, Tier 2 `10s`/1-retry cap, barrier-proven parallelism, byte-identical determinism (`max_workers=8` with reversed/random delays vs `max_workers=1`), CLI `--max-workers` `1..16` validation | unit + concurrency | `uv run --offline python -u -m pytest tests/test_fetch_http.py tests/test_fetch_pipeline.py tests/test_fetch_fx.py -q --tb=short` | ❌ Wave 0 (`tests/test_fetch_http.py`) / ✅ (`test_fetch_pipeline.py`) |
| FEED-05 | Default `pytest` deselects `live_network` (0 tests collected from `test_live_canaries.py` without `-m live_network`); opt-in `tests/test_live_canaries.py` covers Core FX, active EU/Global/Tier 2 feeds, keyed secret non-leakage, `< 90s` concurrent dry-run, and `westnordost` OSM speed rules | contract (offline) + canary (opt-in live) | Offline: `uv run --offline python -u -m pytest tests/test_cli_scaffold.py -q` & `uv run --offline python -u -m pytest --collect-only -q tests/test_live_canaries.py`<br>Live: `uv run python -u -m pytest -m live_network tests/test_live_canaries.py -v` | ❌ Wave 0 (`tests/test_live_canaries.py`) |

### Concurrency & Determinism Test Invariants (Offline)
1. **True parallelism proof (`tests/test_fetch_pipeline.py`):** Inject a `threading.Barrier(2, timeout=2.0)` across two distinct feed hostnames inside `httpx.MockTransport` with `max_workers=8` (passes cleanly; proves simultaneous execution).
2. **Per-host in-flight cap proof (`tests/test_fetch_http.py`):** Track `in_flight[host]` and `peak_in_flight[host]` under a `threading.Lock` with 6 concurrent requests to the same host + `time.sleep(0.03)` inside `MockTransport`; assert `peak_in_flight[host] <= 2` AND verify semaphore is never leaked after simulated `ValueError` (oversized body cap) or `httpx.ReadTimeout` (subsequent requests still succeed without deadlock).
3. **Byte-identical determinism proof (`tests/test_fetch_pipeline.py`):** Run `run_price_fetch(..., max_workers=1)` vs `run_price_fetch(..., max_workers=8)` with staggered/reversed per-feed artificial delays (`0.005s..0.04s`) and identical `now_utc`; assert `lock_a.read_bytes() == lock_b.read_bytes()` and `report_a == report_b` (identical `provider_statuses`, `alerts`, `countries`, `fx_rates`).
4. **Tier 2 timeout/retry budget proof (`tests/test_fetch_pipeline.py` & `tests/test_fetch_tier2_portals.py`):** Inspect `request.extensions["timeout"]` inside `MockTransport` to verify Tier 2 calls receive `min(pipeline_timeout, 10.0)` and attempt at most `2` requests (`max_retries=1`) on `503`, while `ar_energia` receives `40.0s` and `it_mimit` receives `httpx.Timeout(connect=10.0, read=45.0, write=10.0, pool=10.0)`.

### Sampling Rate
- **Per task commit:** Quick run command (`~6s` offline) + `uv run --offline ruff check` + `uv run --offline basedpyright`
- **Per wave merge:** Full offline suite command (`ruff check`, `ruff format --check`, `basedpyright`, full `pytest`)
- **Phase gate:** Full offline suite green + live `ubuntu-latest` triage & `pytest -m live_network tests/test_live_canaries.py` verified before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_fetch_http.py` — dedicated offline unit suite for `_HostLimitedTransport`, `_SemaphoreReleasingStream`, `timeout: float | httpx.Timeout | None` validation & overrides, and `run_bounded_tasks` / `validate_max_workers`
- [ ] `tests/test_live_canaries.py` — opt-in `@pytest.mark.live_network` canary suite covering `FEED-05`

## Security Domain

### Applicable ASVS L2 Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|------------------|
| V2 Authentication | no | No inbound user auth; optional outbound API keys read from env vars only |
| V3 Session Management | no | Stateless CLI / batch pipeline |
| V4 Access Control | no | Local CLI / GitHub Actions workflow |
| V5 Input Validation & Sanitization | yes | Strict frozen Pydantic v2 (`ConfigDict(strict=True, frozen=True, extra="forbid")`), `validate_https_url()` exact host allowlist + port 443 + no credentials, `validate_ooxml_zip_safety()` 64 KiB bounded stream + XXE reject, `parse_xml_safe()`, `±25%` WoW & `[0.01, 5.00]` EUR/L bounds, `--max-workers 1..16` & finite positive timeout validation |
| V6 / V9 Cryptography & Communications (TLS) | yes | Unconditional `verify=True` on `httpx.HTTPTransport` and `httpx.Client`; zero custom/state CAs; `ru_rosstat` permanently retired to Tier 3 |

### Known Threat Patterns for Phase 8 Stack
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| SSRF via untrusted CKAN / redirect URLs (`ar_energia` `http://` upgrade, BFS DAM redirects) | Elevation of Privilege / Info Disclosure | Upgrade `http://` → `https://` in `_discover_ar_energia_csv_url()` **only** after verifying `hostname.lower() in AR_ENERGIA_ALLOWED_HOSTS`, `port in (None, 80)`, and `username is None and password is None`, then unconditionally pass through `validate_https_url(url, AR_ENERGIA_ALLOWED_HOSTS)`; check every redirect hop against `allowed_hosts` |
| OOXML ZIP bomb & XXE via untrusted `.xlsx` (`ch_bfs_lik`) | Denial of Service / Info Disclosure | Enforce `TIER2_MAX_XLSX_BYTES` (`20 MiB`) on download and run `validate_ooxml_zip_safety()` (≤256 entries, ≤64 MiB uncompressed via 64 KiB `read_stream_bounded()`, reject encrypted/non-DEFLATED entries and `<!DOCTYPE`/`<!ENTITY` in UTF-8/UTF-16) before `openpyxl.load_workbook(..., read_only=True, data_only=True)` |
| Secret leakage in error messages, canary outputs, or lockfile (`TANKERKOENIG_API_KEY`, `EIA_API_KEY`, `OPINET_API_KEY`, `CNE_API_TOKEN`) | Information Disclosure | Scrub via `redact_url_secrets()` + explicit `_scrub_secret()` across all error/report paths; verify non-leakage in both offline tests and `tests/test_live_canaries.py` |
| Semaphore leak / threadpool deadlock under concurrent errors | Denial of Service | Release `_HostLimitedTransport` semaphore via `_SemaphoreReleasingStream._release_once()` inside `try...finally` on `close()`, `__iter__`, and `handle_request` error paths; unit-test error/byte-cap recovery |
| Upstream data poisoning / dual-regime FX corruption | Tampering | Keep strict 10% `DIVERGENCE_REJECT_PCT` on all convertible currencies; restrict `excluded_providers` to `tier == "extended"` currencies validated against `KNOWN_FX_PROVIDERS`; retain `[0.01, 5.00]` EUR/L hard bounds on all live quotes |
| License taint (`ETS2R-INV-LICENSE-TAINT`) | Compliance / Supply Chain | Preserve `"Data: fuel-prices.eu, CC BY 4.0"` and `"Swiss Open Data (BFS/LIK, OPEN-BY)"` attributions; never scrape non-open sites; confirm `fuel-prices.eu/live/api.php?action=summary` policy alignment before relying on it |

## Sources

### Primary (HIGH confidence)
- Live BFS DAM `su-d-05.02.91` `.xlsx` pre-plan download & inspection (`2026-12-02`, `https://dam-api.bfs.admin.ch/hub/api/dam/assets/orderNr:su-d-05.02.91/master`) — sheet names, header rows, units, latest populated row, trailing future `None` rows, footer row, OOXML safety check
- Repository source & tests read directly this session: `pyproject.toml`, `src/ets2_realism/fetch/{http,fx,ec_bulletin,national,global_tier1,tier2_portals,pipeline,_parsing,_html,models,__init__}.py`, `src/ets2_realism/normalize/{currencies,fx,fuel,lockfile,models,totem_format}.py`, `src/ets2_realism/publish/changelog.py`, `src/ets2_realism/audit/osm_speeds.py`, `src/ets2_realism/cli.py`, `data/mappings/currencies.json`, `data/curated/tier3_fuel_baselines.json`, `state/prices.lock.json`, `tests/test_{cli_scaffold,global_registry_expansion,fetch_fx,fetch_fuel,fetch_global_tier1,fetch_tier2_portals,fetch_pipeline,normalize_fuel,publish_release}.py`
- Installed runtime probes via `uv run --offline python`: `httpx 0.28.1` (`SyncByteStream`/`BaseTransport`/`HTTPTransport`/`Timeout`/`USE_CLIENT_DEFAULT`), `pydantic 2.14.3` (`strict=True` `list` vs `tuple`), `openpyxl 3.1.5`, `pytest 9.2.0`
- `https://www.fuel-prices.eu/api/docs` (fetched `2026-12-02` via Jina) — updated live station vs daily aggregate policy notice

### Secondary (MEDIUM confidence)
- `.planning/research/v1.1-LIVE-FEEDS.md` (`2026-11-26`) — live PR `#1` root-cause analysis across all 15 alerts
- `.planning/research/v1.1-PACKAGING-CONCURRENCY.md` (§3–§4) & `.planning/research/v1.1-SUMMARY.md` (§2.2–§2.3, §4–§5)

## Metadata

**Confidence breakdown:**
- Standard stack & concurrency (`FEED-04`): HIGH — verified directly against installed `httpx 0.28.1`, `httpcore 1.0.9`, and existing test monkeypatch seams
- Live-feed & FX specifications (`FEED-01`, `FEED-02`, `FEED-03`): HIGH — live BFS DAM `.xlsx`, Pydantic `strict=True` behavior, and all in-repo data/test contracts verified; two live-network checks (`fuel-prices.eu` summary TOS/200 check & `ubuntu-latest` 4-feed triage) explicitly planned as execution checkpoints
- Validation & security (`FEED-05`, ASVS L2): HIGH — all test commands, concurrency invariants, and ASVS L2 controls verified against repo state

**Research date:** 2026-12-02
**Valid until:** 2026-12-16 (14 days — upstream government portals and `fuel-prices.eu` policy can shift faster than static libraries)
