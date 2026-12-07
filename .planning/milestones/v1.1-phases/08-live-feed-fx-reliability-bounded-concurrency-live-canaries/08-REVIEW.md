---
phase: 08-live-feed-fx-reliability-bounded-concurrency-live-canaries
reviewed: 2026-12-02T15:30:00Z
depth: deep
files_reviewed: 29
files_reviewed_list:
  - data/curated/tier3_fuel_baselines.json
  - data/mappings/currencies.json
  - pyproject.toml
  - src/ets2_realism/cli.py
  - src/ets2_realism/fetch/__init__.py
  - src/ets2_realism/fetch/ec_bulletin.py
  - src/ets2_realism/fetch/fx.py
  - src/ets2_realism/fetch/global_tier1.py
  - src/ets2_realism/fetch/http.py
  - src/ets2_realism/fetch/national.py
  - src/ets2_realism/fetch/pipeline.py
  - src/ets2_realism/fetch/tier2_portals.py
  - src/ets2_realism/normalize/__init__.py
  - src/ets2_realism/normalize/currencies.py
  - src/ets2_realism/normalize/fx.py
  - src/ets2_realism/normalize/lockfile.py
  - src/ets2_realism/publish/changelog.py
  - tests/test_cli_scaffold.py
  - tests/test_fetch_fuel.py
  - tests/test_fetch_fx.py
  - tests/test_fetch_global_tier1.py
  - tests/test_fetch_http.py
  - tests/test_fetch_pipeline.py
  - tests/test_fetch_tier2_portals.py
  - tests/test_global_registry_expansion.py
  - tests/test_live_canaries.py
  - tests/test_normalize_fuel.py
  - tests/test_normalize_fx.py
  - tests/test_publish_release.py
findings:
  critical: 0
  high: 0
  medium: 3
  low: 3
  warning: 6
  info: 2
  total: 8
  resolved: 8
  open: 0
status: resolved
verdict: PASS — ALL FINDINGS RESOLVED
resolved_at: 2026-12-02T17:40:00Z
---

# Phase 08: Code Review Report

**Reviewed:** 2026-12-02T15:30:00Z
**Resolved:** 2026-12-02T17:40:00Z
**Depth:** deep (ASVS Level 2 security enforcement, bounded HTTP concurrency & semaphore lifecycle audit, cross-module pipeline/lockfile/FX call-chain verification, parser robustness & SSRF/XXE/gzip-bomb hardening, and opt-in live canary review)
**Files Reviewed:** 29 (all 29 non-`.planning` source, data, config, and test files added or modified in `master..HEAD` [`9530f24..2150248`], plus cross-file inspection of `src/ets2_realism/fetch/_parsing.py`, `src/ets2_realism/normalize/fuel.py`, `src/ets2_realism/vfs/types.py`, and `state/prices.lock.json`)
**Status:** **PASS — ALL FINDINGS RESOLVED** (all 8 findings — `MD-01`..`MD-03`, `LO-01`..`LO-03`, `IN-01`..`IN-02` — fixed with dedicated TDD regression tests and verified across all static and offline test gates)

## Summary

Deep adversarial code and security review of Phase 8 (`08-live-feed-fx-reliability-bounded-concurrency-live-canaries`, branch `gsd/phase-08-live-feed-fx-reliability-bounded-concurrency-live-canaries`, git range `9530f24..2150248`, Plans `08-01`..`08-06`) covering:
- **Plan `08-01` (`FEED-04` transport & FX concurrency):** `_SemaphoreReleasingStream`, `_HostLimitedTransport(max_per_host=2)`, `run_bounded_tasks()`, `validate_max_workers()`, per-request `timeout` overrides on GET/POST helpers, `TIER2_DEFAULT_TIMEOUT_SECONDS = 10.0` / `TIER2_DEFAULT_MAX_RETRIES = 1`, and concurrent `fetch_all_fx_quotes()` / `run_fx_only_fetch()`.
- **Plan `08-02` (`FEED-02` FX dual-regime & sanity envelopes):** `excluded_providers` and `regime_note` schema additions in `normalize/currencies.py` + `data/mappings/currencies.json` (`IRR`, `VES`, `SYP`, `KPW`), pre-sanity provider exclusion and single-source promotion in `normalize/fx.py`.
- **Plan `08-03` (`FEED-01` EU/Global Tier 1 & D2 migration):** `fuel_prices_eu` migration to open `CC BY 4.0` D2 `.csv.gz` with bounded gzip decompression and license-terms filtering, `nl_cbs_80416ned` OData `$filter` 30d/90d lookback, `no_ssb_09654` PxWebApi v2 non-eliminable dimensions, `ar_energia` allowlisted `http->https` upgrade and 40s timeout, and `it_mimit`/`br_anp`/`jp_meti` timeout/header tuning.
- **Plan `08-04` (`FEED-01`, `FEED-03` Tier 2 overhaul & Tier 3 refresh):** `ch_bfs_lik` BFS DAM `su-d-05.02.91` `.xlsx` parser (`OPEN-BY` + OOXML safety), `sa_aramco` table + card-block parser, complete removal of 5 defunct portals (`ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, `za_dmre_cef`), explicit curated `RU` baseline + refreshed `data/curated/tier3_fuel_baselines.json`, and `RETIRED_LIVE_SOURCES` / `CURATED_TIER3_SOURCES` lockfile migration.
- **Plan `08-05` (`FEED-04` 6-stage pipeline & CLI `--max-workers`):** Decomposition of `fetch/pipeline.py` into 6 typed stages with flat canonical Stage 2 concurrency, Stage 2b `_FIONNHUGHES_INSERT_SLOT`, `fuel_prices_eu` `EU27_ISO2S` primary/fallback semantics, and `ets2-realism fetch --max-workers` (`1..16`).
- **Plan `08-06` (`FEED-03`, `FEED-05` live canaries & D-07 demotion):** Offline-default `live_network` marker in `pyproject.toml`, 30-test `tests/test_live_canaries.py`, and D-07 demotion of `ar_energia`, `it_mimit`, `br_anp`, and `jp_meti` from default `run_price_fetch()` while retaining standalone fetchers.

Note on reference docs: `~/.gemini/antigravity/gsd-core/references/necessity-review.md` was unreadable due to system protection boundaries. Per review rules, `necessity:` is omitted from frontmatter.

**Key positive verifications:**
- **Zero TLS weakening & complete Tier 2 retirement (`D-05`):** `git grep` confirmed zero occurrences of `verify=False` across `src/`, `tests/`, `data/`, and `state/`. All 5 defunct portals (`ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, `za_dmre_cef`) are completely removed from `fetch/`, `publish/changelog.py`, and `MONTHLY_LIVE_SOURCES`, appearing only in `RETIRED_LIVE_SOURCES` (migration set) and negative/migration tests.
- **SSRF, XXE, and decompression bomb hygiene:** `_discover_ar_energia_csv_url()` restricts `http://` -> `https://` rewrites strictly to `AR_ENERGIA_ALLOWED_HOSTS` with `username is None`, `password is None`, and `port in (None, 80)` before re-validating via `validate_https_url()`. `fetch_fuel_prices_eu()` enforces a 5 MiB compressed cap + 16 MiB `read_stream_bounded()` gzip-bomb cap and drops `"does not grant a licence"` rows (`GB`). `parse_ch_bfs_lik_xlsx()` enforces `TIER2_MAX_XLSX_BYTES` (20 MiB), `validate_ooxml_zip_safety()` (64 MiB uncompressed / 256 entries / UTF-16 XXE), and `TIER2_MAX_XLSX_ROWS` (5000).
- **FX cross-validation invariants (`D-04`):** `CurrencyMetadataEntry` forbids `excluded_providers` on `pinned` and `core` tiers, preserving the strict 10% (`DIVERGENCE_REJECT_PCT`) cross-validation gate on all convertible currencies. Both `data/mappings/currencies.json` (151 currencies / 225 territories) and `data/curated/tier3_fuel_baselines.json` (187 entries including `RU`) round-trip byte-identically to canonical sorted JSON.
- **Offline-default canary isolation (`D-10`) & static gates:** `ruff check` (`All checks passed!`), `ruff format --check` (`125 files already formatted`), `basedpyright` (`0 errors, 0 warnings, 0 notes`), `pytest --collect-only -q tests/test_live_canaries.py` (`no tests collected (30 deselected)`), and all reviewed offline test suites (`217 passed` + `15 passed` in `test_publish_release.py`) pass cleanly.
- **Shared `httpx.Client` thread safety check:** Verified `httpx.Cookies.__init__` iterates `http.cookiejar.deepvalues()` over a `list(mapping.values())` snapshot, avoiding `RuntimeError: dictionary changed size during iteration` under CPython GIL; `de_tankerkoenig` retains its sequential 5-city loop inside a single worker thread; same-host redirects in `fetch_bytes_with_retry()` exit the `with client.stream(...)` context before the next hop (no deadlock even at `max_per_host=1`).

**Summary of defects found (`0` CRITICAL, `0` HIGH, `3` MEDIUM, `3` LOW, `2` INFO — ALL 8 RESOLVED):**
No critical or high security vulnerabilities were found. All three **MEDIUM** defects (`MD-01`..`MD-03`), all three **LOW** defects (`LO-01`..`LO-03`), and both **INFO** items (`IN-01`..`IN-02`) have been **RESOLVED** and covered by targeted TDD regression tests:
1. **`MD-01` (`src/ets2_realism/fetch/pipeline.py:782-807`) — RESOLVED:** `_merge_territory_prices()` now advances `curated_data_date = max(previous_entry.data_date, t3_entry.verified_date)` when repricing existing `CURATED_TIER3_SOURCES` / `SEEDED_LOCKFILE_SOURCES` entries from `data/curated/tier3_fuel_baselines.json`, preserving `previous_entry.data_date` whenever `t3_entry.verified_date` is not newer (no false bump to `today_iso`). Regression test: `tests/test_fetch_pipeline.py::test_run_price_fetch_tier3_refresh_advances_data_date_and_clears_staleness_md01`.
2. **`MD-02` (`src/ets2_realism/fetch/http.py:305-352, 396-462`) — RESOLVED:** Both `fetch_bytes_with_retry()` and `_post_bytes_with_retry()` now record `retry_delay`, `break` out of `with client.stream(...)` so `response.close()` releases both `_HostLimitedTransport`'s per-host `BoundedSemaphore` permit and the HTTP connection-pool socket first, and only then invoke `sleeper(retry_delay)` outside the stream context. Regression test: `tests/test_fetch_http.py::test_retry_backoff_releases_stream_and_host_semaphore_before_sleeping_md02`.
3. **`MD-03` (`src/ets2_realism/fetch/tier2_portals.py:650-788`) — RESOLVED:** Added `_is_concise_sa_card_label()` (max 32 chars, no multi-fuel punctuation, single fuel kind, at most one octane token), bare 4-digit year rejection (`1900..2199` without decimal separator) in `_extract_sa_standalone_price_block()`, full-document orientation voting in `_detect_sa_card_orientation()`, and concise-label guards on Pass 2 & Pass 3 of `fetch_sa_aramco()`. Regression test: `tests/test_fetch_tier2_portals.py::test_fetch_sa_aramco_intro_prose_and_bare_year_cannot_shift_grades_or_bleed_kerosene_md03`.
4. **`LO-01` (`src/ets2_realism/fetch/http.py:228-251`) — RESOLVED:** `_validate_request_timeout()` now rejects `None` phase components (`connect`/`read`/`write`/`pool`) inside `httpx.Timeout`. Regression test: `tests/test_fetch_http.py::test_validate_request_timeout_rejects_none_components_lo01`.
5. **`LO-02` (`src/ets2_realism/fetch/http.py:86-103`) — RESOLVED:** `run_bounded_tasks()` now shuts down the `ThreadPoolExecutor` with `cancel_futures=True` on any `BaseException` during result collection. Regression test: `tests/test_fetch_http.py::test_run_bounded_tasks_cancels_queued_futures_on_error_lo02`.
6. **`LO-03` (`src/ets2_realism/fetch/national.py:830-834`) — RESOLVED:** `_build_nl_cbs_url()` now explicitly zero-pads 4-digit years (`f"{cutoff_date.year:04d}{cutoff_date.month:02d}{cutoff_date.day:02d}"`) and raises `$top=250` so 90-day year-boundary fallbacks with 17 summary rows never truncate newest daily rows. Regression test: `tests/test_fetch_fuel.py::test_fetch_nl_cbs_80416ned_90d_year_boundary_no_top_truncation_lo03`.
7. **`IN-01` (`src/ets2_realism/fetch/pipeline.py:466-537`) — RESOLVED:** Removed hardcoded `_FIONNHUGHES_INSERT_SLOT = 7`; `_run_fuel_feeds_stage()` now computes `fionnhughes_slot = len(tasks)` dynamically immediately before appending `fetch_fuel_prices_eu`. Regression test: `tests/test_fetch_pipeline.py::test_fionnhughes_slot_computed_dynamically_after_eu_nationals_in01`.
8. **`IN-02` (`src/ets2_realism/normalize/fx.py:293`) — RESOLVED:** Narrowed `is_single_source_extended = is_extended and currency not in _ALL_ECB_COVERED` (removing redundant `or bool(excluded)`). Regression test: `tests/test_normalize_fx.py::test_ecb_covered_extended_currency_secondary_exclusion_still_emits_primary_fallback_in02`.

## Narrative Findings (AI reviewer)

## Medium Issues

### MD-01: Stage 5 Tier 3 refresh updates EUR/L prices from `tier3_fuel_baselines.json` but leaves `data_date` permanently frozen at `previous_entry.data_date` [MEDIUM / WARNING — **RESOLVED**]

**Status:** **RESOLVED** at `src/ets2_realism/fetch/pipeline.py:782-807` (`curated_data_date = max(previous_entry.data_date, t3_entry.verified_date)` when `t3_entry is not None`, preserving `previous_entry.data_date` otherwise so unchanged baselines never falsely bump to `today_iso`). Verified by `tests/test_fetch_pipeline.py::test_run_price_fetch_tier3_refresh_advances_data_date_and_clears_staleness_md01` (plus updated `test_run_price_fetch_preserves_76_territories_and_reprices_promods_with_live_fx` and `test_ru_and_retired_tier2_migrate_to_curated_tier3_and_preserve_existing_dates_d06`).

**File:** `src/ets2_realism/fetch/pipeline.py:783-805` (`D-06`, Tier 3 180-day refresh lifecycle)
**Issue:** In `_merge_territory_prices()`, when a territory has an existing lockfile entry whose `source` is already in `CURATED_TIER3_SOURCES` (`"tier3_curated_baseline"` or `"promods_curated_seed"`), lines 787–789 correctly pull the refreshed `t3_entry.diesel_eur_per_liter` and `t3_entry.petrol_95_eur_per_liter` from `data/curated/tier3_fuel_baselines.json`, **but line 801 passes `data_date=previous_entry.data_date`** instead of advancing to `t3_entry.verified_date`:

```python
            elif (
                previous_entry.source in CURATED_TIER3_SOURCES
                or previous_entry.source in SEEDED_LOCKFILE_SOURCES
            ):
                if t3_entry is not None:
                    curated_diesel = t3_entry.diesel_eur_per_liter
                    curated_petrol: float | None = t3_entry.petrol_95_eur_per_liter
                ...
                countries[iso2] = _build_baseline_entry(
                    iso2,
                    diesel_eur=curated_diesel,
                    petrol_95_eur=curated_petrol,
                    fx_entry=fx_entry,
                    data_date=previous_entry.data_date,  # <-- freezes stale date!
```

Because `state/prices.lock.json` already stores `AE`, `IL`, `NG`, `ZA`, `AR`, `BR`, `JP` (and 170+ other Tier 3 territories) under `tier3_curated_baseline` / `promods_curated_seed` with `data_date="2026-11-20"`, refreshing `data/curated/tier3_fuel_baselines.json` to `verified_date="2026-12-02"` updates their pump prices while leaving their `data_date` permanently stuck at `"2026-11-20"`. Consequently, after 180 days from the initial seed, refreshing `tier3_fuel_baselines.json` will never clear `stale_tier3_curated` warnings unless `state/prices.lock.json` is manually edited or deleted.

**Directly reproduced against committed `state/prices.lock.json`:**
```text
RU: before=(baseline_1.62_seeded,2026-11-20,0.851) -> after=(tier3_curated_baseline,2026-12-02,0.74) vs t3.verified_date=2026-12-02
AE: before=(tier3_curated_baseline,2026-11-20,0.67) -> after=(tier3_curated_baseline,2026-11-20,0.67) vs t3.verified_date=2026-12-02
IL: before=(promods_curated_seed,2026-11-20,1.92) -> after=(promods_curated_seed,2026-11-20,1.92) vs t3.verified_date=2026-12-02
NG: before=(tier3_curated_baseline,2026-11-20,0.82) -> after=(tier3_curated_baseline,2026-11-20,0.85) vs t3.verified_date=2026-12-02
ZA: before=(tier3_curated_baseline,2026-11-20,1.04) -> after=(tier3_curated_baseline,2026-11-20,1.06) vs t3.verified_date=2026-12-02
AR: before=(tier3_curated_baseline,2026-11-20,1.05) -> after=(tier3_curated_baseline,2026-11-20,1.06) vs t3.verified_date=2026-12-02
BR: before=(tier3_curated_baseline,2026-11-20,0.99) -> after=(tier3_curated_baseline,2026-11-20,0.98) vs t3.verified_date=2026-12-02
JP: before=(tier3_curated_baseline,2026-11-20,0.94) -> after=(tier3_curated_baseline,2026-11-20,0.95) vs t3.verified_date=2026-12-02
```

**Fix:** Advance `data_date` whenever `t3_entry is not None` in lines 787–805 (using `max(previous_entry.data_date, t3_entry.verified_date)` or `t3_entry.verified_date` directly since prices are taken verbatim from `t3_entry`), and add a regression test in `tests/test_fetch_pipeline.py` verifying that refreshing `tier3_fuel_baselines.json` advances `data_date` on existing `tier3_curated_baseline` / `promods_curated_seed` entries:
```python
                if t3_entry is not None:
                    curated_diesel = t3_entry.diesel_eur_per_liter
                    curated_petrol: float | None = t3_entry.petrol_95_eur_per_liter
                    curated_data_date = max(previous_entry.data_date, t3_entry.verified_date)
                elif extra_seed is not None:
                    curated_diesel = previous_entry.eur_per_liter
                    curated_petrol = extra_seed[1]
                    curated_data_date = previous_entry.data_date
                else:
                    curated_diesel = previous_entry.eur_per_liter
                    curated_petrol = None
                    curated_data_date = previous_entry.data_date
                countries[iso2] = _build_baseline_entry(
                    iso2,
                    diesel_eur=curated_diesel,
                    petrol_95_eur=curated_petrol,
                    fx_entry=fx_entry,
                    data_date=curated_data_date,
                    fetched_at=ctx.now_iso,
                    source=previous_entry.source,
                    license_name=previous_entry.license,
                )
```

---

### MD-02: Retry backoff `sleeper()` executes inside `with client.stream(...)`, pinning per-host semaphore permits and HTTP pool connections across backoff sleeps [MEDIUM / WARNING — **RESOLVED**]

**Status:** **RESOLVED** at `src/ets2_realism/fetch/http.py:305-352` (`fetch_bytes_with_retry`) and `src/ets2_realism/fetch/http.py:396-462` (`_post_bytes_with_retry`) by recording `retry_delay`, breaking out of `with client.stream(...)` so `response.close()` releases both the `_HostLimitedTransport` permit and pool socket first, and calling `sleeper(retry_delay)` outside the stream context. Verified for both GET and POST streaming 503 responses under `max_per_host=1` by `tests/test_fetch_http.py::test_retry_backoff_releases_stream_and_host_semaphore_before_sleeping_md02`.

**File:** `src/ets2_realism/fetch/http.py:322-328, 428-434` (`FEED-04`, `_HostLimitedTransport` permit lifecycle)
**Issue:** Both `fetch_bytes_with_retry()` (lines 322–325) and `_post_bytes_with_retry()` (lines 428–431) invoke `sleeper(backoff_seconds * (2**attempt))` **inside** the `with client.stream(...) as response:` context manager on retryable `429`/`500`/`502`/`503`/`504` responses:

```python
                with client.stream(...) as response:
                    ...
                    if status in _RETRYABLE_STATUS_CODES:
                        if attempt < max_retries:
                            sleeper(backoff_seconds * (2**attempt))
                            break
```

Because `response.close()` only runs when the `with` block exits:
1. On live streaming responses from `httpx.HTTPTransport` (`response.is_closed == False`), `_SemaphoreReleasingStream.close()` is **not** called until after `sleeper()` finishes. The worker holds its `_HostLimitedTransport` per-host `BoundedSemaphore` permit idle for the entire backoff sleep (`0.5s`, `1.0s`, ...), unnecessarily starving concurrent requests to the same host.
2. Simultaneously, the underlying `httpx.HTTPTransport` TCP connection-pool slot remains checked out and unclosed while sleeping on a rate-limited/overloaded upstream.
3. Existing unit tests in `tests/test_fetch_http.py` did not catch this because `httpx.Response(503, text=...)` on `MockTransport` eagerly sets `is_closed = True`, whereas real streaming responses (`stream=...` / `httpx.HTTPTransport`) have `is_closed = False`.

**Directly reproduced:**
```text
# SyncByteStream 503 response with max_per_host=1:
# task1 sleeps inside retry backoff; task2 issues GET https://a.example/other
REPRO 1 (streaming 503 holds semaphore + socket during retry backoff sleep): True
Note: httpx.Response(503, text='x').is_closed = True
Note: httpx.Response(503, stream=_StreamingBody(b'x')).is_closed = False
```

**Fix:** Record `retry_delay` inside the `with` block and `break` out of the redirect loop so `response.close()` releases both the per-host semaphore and the TCP socket **before** sleeping, then invoke `sleeper(retry_delay)` outside the `with` block (mirroring the `except httpx.TransportError:` path). Apply identically to both `fetch_bytes_with_retry()` and `_post_bytes_with_retry()`, and add a streaming-503 regression test in `tests/test_fetch_http.py`:
```python
            retry_delay: float | None = None
            for _redirect_hop in range(_MAX_REDIRECTS + 1):
                with client.stream(...) as response:
                    ...
                    if status in _RETRYABLE_STATUS_CODES:
                        if attempt < max_retries:
                            retry_delay = backoff_seconds * (2**attempt)
                            break
                        raise HttpFetchError(
                            f"HTTP {status} for {redact_url_secrets(str(response.url))}"
                        )
                    ...
                    return _read_bounded_response(response, max_bytes=max_bytes)
            else:
                raise HttpFetchError(
                    f"Exceeded maximum redirects ({_MAX_REDIRECTS}) for {redact_url_secrets(url)}"
                )
            if retry_delay is not None:
                sleeper(retry_delay)
                continue
```

---

### MD-03: `fetch_sa_aramco()` card orientation heuristic can be hijacked by prose/headings mentioning fuel names, silently shifting every grade by one card and assigning Kerosene's price to `diesel` [MEDIUM / WARNING — **RESOLVED**]

**Status:** **RESOLVED** at `src/ets2_realism/fetch/tier2_portals.py:650-788` via `_is_concise_sa_card_label()` (max 32 chars, no `,`/`:`/`;`, single fuel kind, at most one octane token), bare 4-digit year (`1900..2199` integer) rejection in `_extract_sa_standalone_price_block()`, full-document voting in `_detect_sa_card_orientation()`, and concise-label guards in Pass 2 & Pass 3 of `fetch_sa_aramco()`. Verified by `tests/test_fetch_tier2_portals.py::test_fetch_sa_aramco_intro_prose_and_bare_year_cannot_shift_grades_or_bleed_kerosene_md03`.

**File:** `src/ets2_realism/fetch/tier2_portals.py:666-754` (`FEED-01`, Kerosene-safe Saudi Aramco card parser)
**Issue:** Three interacting flaws in the Saudi Aramco card-block parser allow a benign marketing sentence or section heading above the price cards to invert the detected card orientation and corrupt every parsed fuel grade silently (`ok=True`):
1. `_match_sa_aramco_grade()` (lines 650–663) and `_is_sa_fuel_label_block()` (lines 666–667) match **any** arbitrarily long prose block containing `"diesel"`, `"kerosene"`, or `"gasoline"+"95"` (no block length cap or check that the block is a single fuel card label rather than a multi-grade sentence).
2. `_detect_sa_card_orientation()` (lines 680–691) returns immediately on the **very first** adjacent `(label, price)` or `(price, label)` pair (`i = 0`) instead of voting across clean standalone card pairs.
3. `_extract_sa_standalone_price_block()` (lines 670–677) accepts bare 4-digit years (e.g., `"2026"` without a decimal point) as standalone SAR/L prices (`2026.0`), which can similarly hijack orientation in label-first layouts.

When a price-before-label card section (`2.18 / Gasoline 91`, `2.33 / Gasoline 95`, `5.09 / Gasoline 98`, `1.79 / Diesel`, `1.75 / Kerosene`) is preceded by an intro paragraph mentioning the fuel types, `_detect_sa_card_orientation()` pairs `(intro_paragraph, "2.18")` as `"label_first"` and Pass 3 shifts every single grade by one card — assigning **Kerosene (`1.75`) directly to `diesel`** and **Gasoline 98 (`5.09`) to `petrol_95`** with zero error or selector-drift detection.

**Directly reproduced:**
```text
# Input: <p>Current retail prices for Gasoline 91, Gasoline 95, Gasoline 98, Diesel, and Kerosene:</p>
#        followed by live price-first cards (2.18/91, 2.33/95, 5.09/98, 1.79/Diesel, 1.75/Kerosene)
REPRO 4 (sa_aramco shifted grades -> diesel=Kerosene!):
  ok=True
  prices_by_grade={'petrol_92': 2.33, 'petrol_95': 5.09, 'petrol_98': 1.79, 'diesel': 1.75}
```

**Fix:**
1. Restrict card-label matching in `_is_sa_fuel_label_block()` / Pass 2–3 to concise standalone label blocks (e.g., `_is_concise_sa_card_label(block)` requiring `len(folded) <= 32` and matching exactly one fuel label with no comma/colon-separated multi-fuel prose).
2. Reject bare 4-digit year integers (`1900 <= val <= 2199` when `"." not in token and "," not in token`) in `_extract_sa_standalone_price_block()`.
3. Vote across all concise card pairs in `_detect_sa_card_orientation()` rather than returning on the first match, preferring `"price_first"` on ties:
```python
_SA_CARD_LABEL_MAX_LEN: Final[int] = 32
_SA_CARD_LABEL_KEYWORDS: Final[tuple[str, ...]] = ("kerosene", "diesel", "gasoline", "octane")


def _is_concise_sa_card_label(block: str) -> bool:
    folded = _fold_ascii(block)
    if not folded or len(folded) > _SA_CARD_LABEL_MAX_LEN:
        return False
    matched_kinds = sum(1 for kw in _SA_CARD_LABEL_KEYWORDS if kw in folded)
    if matched_kinds != 1:
        return False
    return _match_sa_aramco_grade(block) is not None or "kerosene" in folded


def _detect_sa_card_orientation(blocks: list[str]) -> str | None:
    price_first_votes = 0
    label_first_votes = 0
    for i in range(len(blocks) - 1):
        if _extract_sa_standalone_price_block(blocks[i]) is not None and _is_concise_sa_card_label(
            blocks[i + 1]
        ):
            price_first_votes += 1
        elif _is_concise_sa_card_label(blocks[i]) and _extract_sa_standalone_price_block(
            blocks[i + 1]
        ) is not None:
            label_first_votes += 1
    if price_first_votes == 0 and label_first_votes == 0:
        return None
    return "price_first" if price_first_votes >= label_first_votes else "label_first"
```

---

## Low Issues

### LO-01: `_validate_request_timeout()` allows `None` phase components (`httpx.Timeout(None)`), permitting unbounded infinite hangs [LOW / WARNING — **RESOLVED**]

**Status:** **RESOLVED** at `src/ets2_realism/fetch/http.py:228-251` by rejecting `component is None` for all four `httpx.Timeout` phases (`connect`, `read`, `write`, `pool`). Verified by `tests/test_fetch_http.py::test_validate_request_timeout_rejects_none_components_lo01`.

**File:** `src/ets2_realism/fetch/http.py:222-242` (ASVS Level 2 resource/DoS timeout enforcement)
**Issue:** `_validate_request_timeout()` rejects `0.0`, negative floats, `NaN`, `Inf`, and `bool`, but lines 233–234 skip `if component is None: continue`. In `httpx`, a `None` timeout phase means **no timeout (infinite blocking wait)**, defeating the bounded-timeout guarantee if a caller passes `httpx.Timeout(None)` or `httpx.Timeout(10.0, read=None)`.

**Directly reproduced:**
```text
fetch_bytes_with_retry(..., timeout=httpx.Timeout(None))
-> forwarded request.extensions["timeout"] = {'connect': None, 'read': None, 'write': None, 'pool': None}
```

**Fix:** Reject `component is None` in `_validate_request_timeout()` (callers wanting the client's default finite timeout already pass `timeout=None`):
```python
    if isinstance(timeout, httpx.Timeout):
        for label, component in (
            ("connect", timeout.connect),
            ("read", timeout.read),
            ("write", timeout.write),
            ("pool", timeout.pool),
        ):
            if (
                component is None
                or isinstance(component, bool)
                or not math.isfinite(component)
                or component <= 0.0
            ):
                raise ValueError(
                    f"HTTP timeout.{label} must be finite and > 0.0, got {component!r}"
                )
        return timeout
```

---

### LO-02: `run_bounded_tasks()` does not cancel remaining queued futures when an earlier task raises [LOW / WARNING — **RESOLVED**]

**Status:** **RESOLVED** at `src/ets2_realism/fetch/http.py:86-103` via explicit `pool.shutdown(wait=True, cancel_futures=True)` in `except BaseException:`. Verified by `tests/test_fetch_http.py::test_run_bounded_tasks_cancels_queued_futures_on_error_lo02`.

**File:** `src/ets2_realism/fetch/http.py:86-98`
**Issue:** `run_bounded_tasks()` uses `with ThreadPoolExecutor(...) as pool:`, whose `__exit__` executes `pool.shutdown(wait=True, cancel_futures=False)`. If `futures[i].result()` raises an unhandled exception (or `KeyboardInterrupt`), all queued-but-unstarted tasks still run to completion before the exception propagates.

**Directly reproduced:**
```text
# 4 tasks [t_fail, t_slow, t_queued, t_queued] with max_workers=2:
REPRO 3 (queued tasks still ran after task 0 raised): ['queued', 'queued', 'slow']
```

**Fix:** Cancel pending futures on any `BaseException` during result collection:
```python
    pool = ThreadPoolExecutor(max_workers=min(workers, len(tasks)))
    try:
        futures = [pool.submit(task) for task in tasks]
        return [fut.result() for fut in futures]
    except BaseException:
        pool.shutdown(wait=True, cancel_futures=True)
        raise
    else:
        pool.shutdown(wait=True)
```

---

### LO-03: `nl_cbs_80416ned` `$top=100` can truncate newest daily rows on a 90-day fallback crossing a year boundary [LOW / WARNING — **RESOLVED**]

**Status:** **RESOLVED** at `src/ets2_realism/fetch/national.py:830-834` (`f"{cutoff_date.year:04d}{cutoff_date.month:02d}{cutoff_date.day:02d}"` and `$top=250`). Verified by `tests/test_fetch_fuel.py::test_fetch_nl_cbs_80416ned_90d_year_boundary_no_top_truncation_lo03`.

**File:** `src/ets2_realism/fetch/national.py:830-835, 850-896`
**Issue:** CBS StatLine OData v3 evaluates `Perioden ge '{cutoff}'` lexicographically in ascending `Perioden` order. Because `'J'`, `'K'`, and `'M'` sort *after* `'0'..'9'` in ASCII, all 17 non-daily summary rows of the cutoff year (`YYYYJJ00`, `YYYYKW01`..`04`, `YYYYMM01`..`12`) match `Perioden ge '{cutoff}'` and sort *between* Dec 31 and Jan 1. On the 90-day fallback (`_NL_CBS_LOOKBACK_WINDOWS_DAYS = (30, 90)`) crossing a year boundary (e.g., if the last 30 days contain null observations or on historical `now_date` queries), `90 daily + 17 non-daily = 107 rows > $top=100`, silently truncating the newest daily observations at the tail of the response. Also, `cutoff_date.strftime("%Y%m%d")` lacks guaranteed zero-padding for years `< 1000` across platforms.

**Fix:** Raise `$top=100` to `$top=250` (still ~50 KiB JSON) and format `cutoff` explicitly with `f"{cutoff_date.year:04d}{cutoff_date.month:02d}{cutoff_date.day:02d}"`:
```python
def _build_nl_cbs_url(cutoff_date: date) -> str:
    """Build raw OData v3 ``$filter`` URL without percent-encoding ``$`` or quotes (T-08-09)."""
    cutoff = f"{cutoff_date.year:04d}{cutoff_date.month:02d}{cutoff_date.day:02d}"
    url = f"{NL_CBS_80416NED_URL}?$filter=Perioden%20ge%20'{cutoff}'&$top=250"
    return validate_https_url(url, NL_CBS_ALLOWED_HOSTS)
```

---

## Info

### IN-01: Hardcoded `_FIONNHUGHES_INSERT_SLOT = 7` in `fetch/pipeline.py` is fragile against schedule changes [INFO — **RESOLVED**]

**Status:** **RESOLVED** at `src/ets2_realism/fetch/pipeline.py:466-537` by removing `_FIONNHUGHES_INSERT_SLOT` and computing `fionnhughes_slot = len(tasks)` immediately before appending `fetch_fuel_prices_eu`. Verified by `tests/test_fetch_pipeline.py::test_fionnhughes_slot_computed_dynamically_after_eu_nationals_in01`.

**File:** `src/ets2_realism/fetch/pipeline.py:136, 468-538`
**Issue:** `_FIONNHUGHES_INSERT_SLOT = 7` is a magic index that must be manually kept in lockstep with the number of EU Tier 1 tasks registered before `fetch_fuel_prices_eu` (it already had to be decremented from `8` to `7` when `it_mimit` was demoted in Plan `08-06`).
**Fix:** Compute `fionnhughes_slot = len(tasks)` immediately before appending `fetch_fuel_prices_eu` to `tasks` inside `_run_fuel_feeds_stage()`, removing the hardcoded constant.

### IN-02: `is_single_source_extended` `or bool(excluded)` in `normalize/fx.py` would suppress `fx_primary_fallback` if an ECB-covered extended currency ever excluded only a secondary validator [INFO — **RESOLVED**]

**Status:** **RESOLVED** at `src/ets2_realism/normalize/fx.py:293` (`is_single_source_extended = is_extended and currency not in _ALL_ECB_COVERED`). Verified by `tests/test_normalize_fx.py::test_ecb_covered_extended_currency_secondary_exclusion_still_emits_primary_fallback_in02`.

**File:** `src/ets2_realism/normalize/fx.py:293, 303, 399`
**Issue:** Line 293 sets `is_single_source_extended = is_extended and (currency not in _ALL_ECB_COVERED or bool(excluded))`. This is exact today because only non-ECB `SYP` and `KPW` have `excluded_providers`. However, if an ECB-covered extended currency (e.g., `USD`) ever excluded only `fawazahmed0` while keeping `frankfurter_v2` and `ecb_xml`, a `frankfurter_v2` outage would silently promote `ecb_xml` with `fallback_used=False` and zero `fx_primary_fallback` alert.
**Fix:** Narrow line 293 to `is_single_source_extended = is_extended and currency not in _ALL_ECB_COVERED` (line 303 already checks `or primary_excluded`, and line 399 already checks `and not excluded`, so `SYP` and `KPW` behavior remains identical).

---

## Post-Fix Verification (`PASS — ALL FINDINGS RESOLVED`)

Verified in the main checkout after resolving all 8 findings (`MD-01`..`MD-03`, `LO-01`..`LO-03`, `IN-01`..`IN-02`):
- `uv run --offline ruff check`: `All checks passed!` (0 errors, 0 warnings)
- `uv run --offline ruff format --check`: `131 files already formatted`
- `uv run --offline basedpyright`: `0 errors, 0 warnings, 0 notes`
- `uv run --offline basedpyright --pythonplatform Linux`: `0 errors, 0 warnings, 0 notes`
- `pytest --collect-only -q tests/test_live_canaries.py`: `no tests collected (30 deselected)` (exit code 5 as required)
- `uv run --offline python -u -m pytest -q --tb=short -m "not live_network and not local_ets2 and not local_promods"`: `776 passed, 34 deselected` (0 failures; 0 warnings across all modified and Phase 8 modules; 1 pre-existing stdlib `zipfile.UserWarning` inside `tests/test_validate_workshop.py` duplicate-entry fixture)

---

_Reviewed: 2026-12-02T15:30:00Z_
_Resolved: 2026-12-02T17:40:00Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Fixer: the agent (gsd-code-fixer)_
_Depth: deep_
_Verdict: PASS — ALL FINDINGS RESOLVED_
