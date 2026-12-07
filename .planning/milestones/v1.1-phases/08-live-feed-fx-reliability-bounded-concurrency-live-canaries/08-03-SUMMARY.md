---
phase: 08-live-feed-fx-reliability-bounded-concurrency-live-canaries
plan: "03"
subsystem: eu-and-global-tier1-feeds
tags: [fuel-prices-eu, nl-cbs, no-ssb, it-mimit, ar-energia, br-anp, jp-meti, concurrency, gzip, tdd]
dependency-graph:
  requires:
    - "08-01 (per-request timeout overrides, validate_max_workers, and run_bounded_tasks in fetch/http.py)"
  provides:
    - "Public EU27_ISO2S export (preserving _EU27_ISO2S alias) and official open CC BY 4.0 D2 daily CSV.GZ parser for fuel_prices_eu with bounded 16 MiB gzip decompression and license-terms filtering"
    - "Fixed nl_cbs_80416ned raw OData v3 $filter URL with 30d/90d fallback and injectable now_date"
    - "Fixed no_ssb_09654 PxWebApi v2 URL with non-eliminable PetroleumProd and ContentsCode dimensions"
    - "Tuned it_mimit 45s read timeout (IT_MIMIT_TIMEOUT) + Italian Accept/Accept-Language headers"
    - "Fixed ar_energia CKAN slug (precios-en-surtidor), allowlisted-only http:// -> https:// upgrade, and 40.0s timeout"
    - "Tuned br_anp and jp_meti Accept/Accept-Language headers"
    - "Bounded concurrent fetch_all_national_feeds() (keeping de_tankerkoenig 5-city loop sequential) and fetch_all_global_tier1_feeds() preserving canonical order"
  affects:
    - "08-04 (consumes EU27_ISO2S and proceeds cleanly on tests/test_fetch_pipeline.py without merge conflicts)"
    - "08-05 (consumes now_date and max_workers on fetch_all_national_feeds and fetch_all_global_tier1_feeds)"
    - "08-06 (exercises live D2 CSV.GZ, nl_cbs, no_ssb, ar_energia, and it_mimit/br_anp/jp_meti triage)"
tech-stack:
  added: []
  patterns:
    - "Bounded gzip.GzipFile + read_stream_bounded(..., max_bytes=16 MiB) gzip-bomb protection in fetch/ec_bulletin.py"
    - "Raw OData v3 query construction (_build_nl_cbs_url) avoiding httpx params= percent-encoding of $filter and quotes"
    - "Allowlisted-only http:// -> https:// scheme upgrade rejecting credentials and non-standard ports before unconditional validate_https_url()"
    - "Delegated canonical-order concurrency via run_bounded_tasks() across national and global Tier 1 collectors"
key-files:
  created: []
  modified:
    - src/ets2_realism/fetch/ec_bulletin.py
    - src/ets2_realism/fetch/national.py
    - src/ets2_realism/fetch/global_tier1.py
    - tests/test_fetch_fuel.py
    - tests/test_fetch_global_tier1.py
    - tests/test_fetch_pipeline.py
key-decisions:
  - "Caught EOFError alongside zlib.error and OSError in fetch_fuel_prices_eu() so truncated gzip streams also fault-isolate cleanly into ok=False."
  - "Tested ar_energia unsafe http:// rejections and allowlisted http:// (:80 and default port) upgrades end-to-end through public fetch_ar_energia() with zero-outbound-CSV-call assertions so strict basedpyright reportPrivateUsage passes with zero ignore pragmas."
metrics:
  duration: "~12 min (excluding 17m full offline pytest wall time)"
  completed: "2026-12-02"
status: complete
actuals:
  tokens: 15445
  tasks: 3
  commits: 0
---

# Phase 8 Plan 03: EU & Global Tier 1 PR #1 Feed Fixes & Header/Timeout Tuning Summary

**Migrated `fuel_prices_eu` to the official open `CC BY 4.0` D2 daily `.csv.gz` dataset with 16 MiB bounded gzip decompression and license-terms filtering, fixed `nl_cbs_80416ned`, `no_ssb_09654`, and `ar_energia`, added `D-07` timeout/header tunings on `it_mimit`/`br_anp`/`jp_meti`, wired bounded canonical-order concurrency into `fetch_all_national_feeds()` and `fetch_all_global_tier1_feeds()`, and updated pipeline test mocks in lockstep.**

## Performance

- **Duration:** ~12 min active execution (+ 17 min full offline 759-test verification sweep)
- **Tasks:** 3 / 3 complete (RED -> GREEN verified per task)
- **Files created:** 0
- **Files modified:** 6 (`src/ets2_realism/fetch/{ec_bulletin,national,global_tier1}.py`, `tests/{test_fetch_fuel,test_fetch_global_tier1,test_fetch_pipeline}.py`)
- **Commits:** Deferred to orchestrator per Wave 2 git-coordination constraint (no `git add` / `git commit` executed by subagent)

## Accomplishments

### Task 1 (Tracer, TDD): `fuel_prices_eu` D2 Daily `.csv.gz` Migration & Public `EU27_ISO2S` Export (`fetch/ec_bulletin.py`, `tests/test_fetch_fuel.py`)
- Exported public `EU27_ISO2S: Final[frozenset[str]]` (preserving `_EU27_ISO2S` backwards-compatible alias) and `FUEL_PRICES_EU_LICENSE: Final[str] = "Data: fuel-prices.eu, CC BY 4.0"`.
- Updated `FUEL_PRICES_EU_URL` to `https://www.fuel-prices.eu/research/data/d2-national-daily/fp-d2-national-daily.csv.gz` (`_FUEL_PRICES_EU_MAX_GZ_BYTES = 5 MiB`, `_FUEL_PRICES_EU_MAX_CSV_BYTES = 16 MiB`).
- Rewrote `fetch_fuel_prices_eu()` to support both gzipped (`raw[:2] == b"\x1f\x8b"` via `gzip.GzipFile` + `read_stream_bounded(..., max_bytes=_FUEL_PRICES_EU_MAX_CSV_BYTES, error_message=...)`) and plain UTF-8 CSV payloads, strip empty lines and `#` metadata comment lines, skip rows whose `source_terms` contain `"does not grant a licence"` (case-insensitive, excluding GB UK Fuel Finder), map all 5 grades (`diesel`, `sp95`/`petrol95` priority 2 > `e10` priority 1 -> `petrol_95`, `sp98`/`petrol_premium`/`e5` -> `petrol_98`, `gpl`/`lpg` -> `lpg`, `e85` -> `e85`, ignoring `diesel_premium`/`hvo`), rank per `(iso2, grade)` by `(is_full_coverage, row_date, priority)`, prefer `mean_eur` with `median_eur` fallback, isolate `zlib.error`, `EOFError`, and `csv.Error` into `ok=False`, and remove obsolete `json`/`math`/`cast`/timestamp constants.
- Verified RED -> GREEN in `tests/test_fetch_fuel.py` covering gzipped & plain CSV parsing, GB licence exclusion, 4-grade `IT`, non-EU `IS`, `sp95`/`petrol95` > `e10` tie-break, `e10`-only `DK`, `low_coverage` vs full-coverage precedence, `median_eur` fallback, >16 MiB gzip-bomb rejection, corrupt gzip (`zlib.error`), and NUL-byte CSV (`csv.Error`).

### Task 2 (TDD): `nl_cbs_80416ned`, `no_ssb_09654`, `it_mimit` Tuning & National Concurrency (`fetch/national.py`, `tests/test_fetch_fuel.py`)
- Updated `NO_SSB_09654_URL` to include `valueCodes[PetroleumProd]=*&valueCodes[ContentsCode]=Priser&valueCodes[Tid]=top(3)`.
- Updated `NL_CBS_80416NED_URL` to clean base URL `https://opendata.cbs.nl/ODataApi/odata/80416ned/TypedDataSet` and added `_build_nl_cbs_url(cutoff_date)` building raw `?$filter=Perioden%20ge%20'{YYYYMMDD}'&$top=100` validated through `validate_https_url(..., NL_CBS_ALLOWED_HOSTS)` without `httpx` `params=` percent-encoding.
- Added injectable `now_date: date | None = None` and `(30, 90)`-day lookback fallback to `fetch_nl_cbs_80416ned()` (retrying once at 90 days when the 30-day window returns empty or non-daily rows).
- Defined `IT_MIMIT_TIMEOUT = httpx.Timeout(connect=10.0, read=45.0, write=10.0, pool=10.0)` and `_IT_MIMIT_HEADERS` (`Accept: text/csv,*/*;q=0.8`, `Accept-Language: it-IT,it;q=0.9`) and passed both into `fetch_bytes_with_retry()` inside `fetch_it_mimit()`.
- Threaded `now_date` and validated `max_workers: int = DEFAULT_FETCH_MAX_WORKERS` through `fetch_all_national_feeds()` via `run_bounded_tasks()`, preserving exact canonical order and keeping `de_tankerkoenig`'s 5-city loop strictly sequential inside its worker thread (verified peak in-flight == 1 across 5 calls at `max_workers=4`).

### Task 3 (TDD): `ar_energia` Fix, `br_anp`/`jp_meti` Headers, Global Tier 1 Concurrency & Pipeline Lockstep (`fetch/global_tier1.py`, `tests/test_fetch_global_tier1.py`, `tests/test_fetch_pipeline.py`)
- Updated `AR_ENERGIA_CKAN_PRIMARY_URL` and `AR_ENERGIA_CKAN_FALLBACK_URL` to slug `id=precios-en-surtidor` and defined `AR_ENERGIA_TIMEOUT_SECONDS = 40.0`.
- Hardened `_discover_ar_energia_csv_url()` to upgrade `http://` -> `https://` **only** when `parsed.hostname` is in `AR_ENERGIA_ALLOWED_HOSTS`, `username is None`, `password is None`, and `port in (None, 80)`, followed unconditionally by `validate_https_url(..., AR_ENERGIA_ALLOWED_HOSTS)`.
- Passed `timeout=AR_ENERGIA_TIMEOUT_SECONDS` to both CKAN and CSV `fetch_bytes_with_retry()` calls in `fetch_ar_energia()`.
- Added `Accept` and `Accept-Language` headers to `fetch_br_anp()` (`pt-BR,pt;q=0.9`) and `fetch_jp_meti()` (`ja,en;q=0.8` on HTML and `.xlsx` requests).
- Threaded validated `max_workers: int = DEFAULT_FETCH_MAX_WORKERS` through `fetch_all_global_tier1_feeds()` via `run_bounded_tasks()`, preserving exact 8-feed canonical order.
- Applied minimal lockstep mock updates in `tests/test_fetch_pipeline.py`: migrated the 4 `FUEL_PRICES_EU_URL` mock responses to D2 CSV rows matching each test's prices/dates and updated line 358 `if url == NL_CBS_80416NED_URL:` -> `if url.startswith(NL_CBS_80416NED_URL):`.

## Verification

All required targeted and full-repo checks passed with 0 errors and 0 warnings:
- `uv run --offline python -u -m pytest tests/test_fetch_fuel.py tests/test_fetch_global_tier1.py tests/test_fetch_pipeline.py -q --tb=short` -> **55 passed in 2.39s**
- `uv run --offline ruff check src/ets2_realism/fetch/ec_bulletin.py src/ets2_realism/fetch/national.py src/ets2_realism/fetch/global_tier1.py tests/test_fetch_fuel.py tests/test_fetch_global_tier1.py tests/test_fetch_pipeline.py` -> **All checks passed!**
- `uv run --offline ruff format --check src/ets2_realism/fetch/ec_bulletin.py src/ets2_realism/fetch/national.py src/ets2_realism/fetch/global_tier1.py tests/test_fetch_fuel.py tests/test_fetch_global_tier1.py tests/test_fetch_pipeline.py` -> **6 files already formatted**
- `uv run --offline basedpyright src/ets2_realism/fetch/ec_bulletin.py src/ets2_realism/fetch/national.py src/ets2_realism/fetch/global_tier1.py tests/test_fetch_fuel.py tests/test_fetch_global_tier1.py tests/test_fetch_pipeline.py` -> **0 errors, 0 warnings, 0 notes**
- Full-repo quality & offline regression sweep (`ruff check`, `ruff format --check` across 130 files, `basedpyright`, `pytest -q --tb=short -m "not local_ets2 and not local_promods"`) -> **0 ruff/format/basedpyright errors; 759 passed, 4 deselected**

## TDD Gate Compliance

- **Task 1 (RED -> GREEN):** Updated `tests/test_fetch_fuel.py` first -> confirmed RED `ImportError: cannot import name 'EU27_ISO2S'` -> implemented D2 `.csv.gz` parser & `EU27_ISO2S` -> 16/16 GREEN.
- **Task 2 (RED -> GREEN):** Added `NO_SSB_09654_URL`, `nl_cbs` raw `$filter` + 30d/90d fallback, `it_mimit` headers/timeout, and `fetch_all_national_feeds` tests to `tests/test_fetch_fuel.py` -> confirmed RED `AssertionError` on `NO_SSB_09654_URL` -> implemented `fetch/national.py` updates -> 17/17 GREEN.
- **Task 3 (RED -> GREEN):** Updated `tests/test_fetch_global_tier1.py` with `AR_ENERGIA_TIMEOUT_SECONDS`, slug, allowlisted `http://` upgrade + unsafe rejection, `br_anp`/`jp_meti` headers, and `max_workers` tests -> confirmed RED `ImportError: cannot import name 'AR_ENERGIA_TIMEOUT_SECONDS'` -> implemented `fetch/global_tier1.py` and lockstep `tests/test_fetch_pipeline.py` mocks -> 55/55 targeted & 759/759 full offline GREEN.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Robustness] Added `EOFError` to `fetch_fuel_prices_eu()` fault-isolation tuple**
- **Found during:** Task 1 implementation
- **Issue:** Python's stdlib `gzip.GzipFile` raises `EOFError` on truncated gzip streams in addition to `zlib.error` / `OSError`.
- **Fix:** Added `EOFError` to `fetch_fuel_prices_eu()`'s `except (...)` tuple so truncated upstream `.csv.gz` responses isolate cleanly into `ok=False`.
- **Files modified:** `src/ets2_realism/fetch/ec_bulletin.py`

## Known Stubs

None.

## Self-Check: PASSED

- `src/ets2_realism/fetch/ec_bulletin.py`: FOUND
- `src/ets2_realism/fetch/national.py`: FOUND
- `src/ets2_realism/fetch/global_tier1.py`: FOUND
- `tests/test_fetch_fuel.py`: FOUND
- `tests/test_fetch_global_tier1.py`: FOUND
- `tests/test_fetch_pipeline.py`: FOUND
- `.planning/phases/08-live-feed-fx-reliability-bounded-concurrency-live-canaries/08-03-SUMMARY.md`: FOUND
- Git commits: Intentionally skipped per orchestrator git-coordination constraint.
