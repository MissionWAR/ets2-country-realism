---
phase: 08-live-feed-fx-reliability-bounded-concurrency-live-canaries
plan: "06"
subsystem: live-network-canaries-and-triage-demotion
tags: [pytest, live-canaries, sla, triage, demotion, feed-03, feed-05, d-07, d-10]
dependency_graph:
  requires:
    - "08-01 (_HostLimitedTransport, run_bounded_tasks, DEFAULT_FETCH_MAX_WORKERS=8)"
    - "08-02 (4-provider FX sanity/exclusion cross-validation incl. IRR/VES/SYP/KPW)"
    - "08-03 (fuel_prices_eu D2 .csv.gz incl. 4-grade IT/IS and zero unlicensed GB, nl_cbs_80416ned 30d $filter)"
    - "08-04 (5 active Tier 2 portals incl. ch_bfs_lik BFS DAM .xlsx, RETIRED_LIVE_SOURCES migration, refreshed tier3_fuel_baselines.json)"
    - "08-05 (6-stage bounded-concurrent run_price_fetch with max_workers=8)"
  provides:
    - "Offline-default pytest configuration in pyproject.toml (addopts ['-ra', '--strict-markers', '-m', 'not live_network'] + registered live_network marker) locked in tests/test_cli_scaffold.py (D-10)"
    - "30-test opt-in @pytest.mark.live_network canary suite in tests/test_live_canaries.py covering Core FX, EU/Global Tier 1, fuel_prices_eu D2 .csv.gz, 5 active Tier 2 portals, optional keyed feeds with secret non-leakage, westnordost OSM speed rules, and < 90.0s concurrent dry-run SLA (D-10)"
    - "Live ubuntu-latest triage outcome (D-07): ar_energia, it_mimit, br_anp, and jp_meti cleanly demoted from default _run_fuel_feeds_stage() and added to RETIRED_LIVE_SOURCES while keeping standalone fetch_*() helpers, fetch/__init__.py exports, and standalone unit tests intact"
    - "Seamless lockfile transition: IT receives live 4-grade prices via EC WOB + fuel_prices_eu D2 supplementation and AR/BR/JP migrate cleanly to verified_date=2026-12-02 curated Tier 3 baselines with zero outage or price_lockfile_retained alerts"
  affects:
    - "Weekly CI fetch workflow (zero permanent warning noise on ubuntu-latest)"
    - "Phase 9 (inherits finalized active feed schedule, offline-default pytest addopts, and opt-in live_network canary suite)"
tech-stack:
  added: []
  patterns:
    - "Offline-default marker deselection via pyproject.toml addopts ('-m', 'not live_network') verified by collect-only exit code 5 (0 selected / 30 deselected)"
    - "Diagnostic xfail boundary for D-07 demoted standalone canaries (_assert_demoted_standalone_feed) and WAF-sensitive Tier 2 portals (_assert_waf_sensitive_tier2_feed) preserving strict failure on parser/schema drift and unexpected exceptions"
    - "RETIRED_LIVE_SOURCES seamless migration from demoted live feeds to curated Tier 3 baselines without price_lockfile_retained alerts"
key-files:
  created:
    - tests/test_live_canaries.py
  modified:
    - pyproject.toml
    - tests/test_cli_scaffold.py
    - src/ets2_realism/fetch/pipeline.py
    - src/ets2_realism/normalize/lockfile.py
    - data/curated/tier3_fuel_baselines.json
    - tests/test_fetch_pipeline.py
decisions:
  - "Registered live_network in pyproject.toml markers and deselected it by default via addopts = ['-ra', '--strict-markers', '-m', 'not live_network'], locked in tests/test_cli_scaffold.py (D-10)."
  - "Executed live ubuntu-latest triage on GitHub Actions run 46903937109 (matching local Windows canary findings): demoted ar_energia, it_mimit, br_anp, and jp_meti from default run_price_fetch() per approved D-07 decision while retaining standalone fetch_*() functions, fetch/__init__.py exports, and standalone unit tests."
  - "Added ar_energia, br_anp, jp_meti, and it_mimit to RETIRED_LIVE_SOURCES in src/ets2_realism/normalize/lockfile.py and updated _FIONNHUGHES_INSERT_SLOT from 8 to 7 in src/ets2_realism/fetch/pipeline.py so Stage 2b fallback still inserts immediately after the 6 active EU national feeds."
  - "Marked the 4 demoted standalone canaries in tests/test_live_canaries.py to emit diagnostic pytest.xfail on known cloud-IP/403/404/timeout/empty-parse failures while strict-failing on unexpected exceptions or contract drift; kept test_live_eu_fionnhughes_ec_wob as Strict FAIL to track upstream CSV column drift."
metrics:
  completed: "2026-12-02"
status: complete
---

# Phase 8 Plan 06: Opt-In `live_network` Canary Suite & Live `ubuntu-latest` Triage Summary

Registered the opt-in `live_network` pytest marker deselected by default in `pyproject.toml` (locked in `tests/test_cli_scaffold.py`), implemented the 30-test `tests/test_live_canaries.py` suite covering Core FX, EU/Global Tier 1, `fuel_prices_eu` D2 `.csv.gz`, all 5 active Tier 2 portals, optional keyed feeds with secret non-leakage, `westnordost` OSM speed rules, and the `< 90.0s` concurrent dry-run SLA, executed live `ubuntu-latest` triage (GitHub Actions run `46903937109`), and applied the approved `D-07` demotion of `ar_energia`, `it_mimit`, `br_anp`, and `jp_meti` from default `run_price_fetch()` while preserving all standalone `fetch_*()` helpers and achieving zero permanent CI alert noise.

## Tasks Completed

1. **Task 1 (Tracer, TDD — committed at `e158619`):** Added minimal Phase 8 lockstep assertions in `tests/test_cli_scaffold.py`, configured `addopts = ["-ra", "--strict-markers", "-m", "not live_network"]` and registered `live_network` in `pyproject.toml`, and created `tests/test_live_canaries.py` (30 opt-in canary tests across 7 groups, 0 selected / 30 deselected by default).
2. **Task 2 (Live `ubuntu-latest` Triage Decision — Approved by User):**
   - **Triage targets (identical failures on local Windows `pytest -m live_network` and GitHub Actions `ubuntu-latest` run [`46903937109`](https://github.com/MissionWAR/ets2-country-realism/actions/runs/46903937109)):**
     - `ar_energia` — **FAIL** (`HTTP 404 for https://datos.gob.ar/api/3/action/package_show?id=precios-en-surtidor; timed out`)
     - `it_mimit` — **FAIL** (`IT MIMIT CSV yielded no valid self-service diesel/petrol_95 prices`)
     - `br_anp` — **FAIL** (`BR ANP yielded no valid recent diesel or petrol_95 prices`)
     - `jp_meti` — **FAIL** (`HTTP 403 for https://www.enecho.meti.go.jp/statistics/petroleum_and_lpgas/pl007/results.html`)
   - **Verified live active passes on `ubuntu-latest` run `46903937109`:**
     - All 4 FX providers (`frankfurter_v2`, `ecb_xml`, `fawazahmed0`, `cbr_xml`) succeeded with `151/151` currencies validated and **0 FX alerts** (including `IRR`, `VES`, `SYP`, `KPW`).
     - All 5 active Tier 2 portals (`is_gasvaktin`, `ch_bfs_lik`, `md_anre`, `mk_erc`, `sa_aramco`) succeeded (`5/5`, `tier2_feeds_failed=0`).
     - `ec_weekly_oil_bulletin`, `uk_desnz`, `no_ssb_09654`, `fr_economie_ods`, `nl_cbs_80416ned`, `fuel_prices_eu` (D2 `.csv.gz`), `co_sicom`, and `my_opendosm` all succeeded.
     - Local dry-run SLA (`test_live_pipeline_concurrent_dry_run_sla`, `max_workers=8`) **PASSED** (`< 90.0s`, 0 `error`-severity alerts).
   - **Local canary smoke observation (upstream drift note):** `fionnhughes_ec_wob` (`test_live_eu_fionnhughes_ec_wob`) reported upstream CSV column drift on the third-party mirror. Because `fionnhughes_ec_wob` is strictly a conditional Stage 2b fallback (never called when primary `ec_weekly_oil_bulletin` returns all 27 EU states), its canary remains Strict FAIL as an upstream drift detector for future mirror maintenance.
   - **Approved `D-07` decision:** `demoted_feeds = {"ar_energia", "it_mimit", "br_anp", "jp_meti"}`.
3. **Task 3 (TDD — Apply `D-07` Demotion & Final Verification):**
   - `src/ets2_realism/fetch/pipeline.py`: Removed the 4 demoted task slots (`it_mimit`, `br_anp`, `ar_energia`, `jp_meti`) and their unused module imports from `_run_fuel_feeds_stage()` and updated `_FIONNHUGHES_INSERT_SLOT` from `8` to `7`. Standalone `fetch_ar_energia`, `fetch_br_anp`, `fetch_it_mimit`, `fetch_jp_meti` functions, `ets2_realism.fetch` exports, and standalone unit tests in `tests/test_fetch_fuel.py` and `tests/test_fetch_global_tier1.py` remain completely intact.
   - `src/ets2_realism/normalize/lockfile.py`: Added `"ar_energia"`, `"br_anp"`, `"jp_meti"`, and `"it_mimit"` to `RETIRED_LIVE_SOURCES`.
   - `data/curated/tier3_fuel_baselines.json`: Verified `AR`, `BR`, `JP` carry fresh `verified_date = "2026-12-02"` and clean-room EUR/L baselines, updated their `source_note` strings to document D-07 demotion with retained standalone fetchers, and verified byte-for-byte canonical `model_dump(mode="json")` serialization with zero taint strings.
   - `tests/test_fetch_pipeline.py`: Updated active schedule counts (`6` keyless / `7` keyed EU Tier 1 feeds; `5` active / `2` keyless Global Tier 1 feeds) and added TDD test `test_d07_demoted_feeds_standalone_callable_zero_default_outage_and_clean_migration` proving standalone exports/callability, zero default pipeline calls/alerts, live 4-grade `IT` prices via EC WOB + `fuel_prices_eu` D2, and seamless `AR`/`BR`/`JP` migration from `RETIRED_LIVE_SOURCES` to curated Tier 3 with zero `price_lockfile_retained` alerts.
   - `tests/test_live_canaries.py`: Added `_assert_demoted_standalone_feed()` for `test_live_eu_it_mimit`, `test_live_global_ar_energia`, `test_live_global_br_anp`, and `test_live_global_jp_meti` (diagnostic `pytest.xfail` on known cloud-IP/403/404/timeout/empty-parse failures while unexpected exceptions or schema drift strict-fail) and asserted in `test_live_pipeline_concurrent_dry_run_sla` that none of the 4 demoted feeds are scheduled or emit alerts.

## Verification

- `cmd /c "uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright"` → **All checks passed! / 131 files already formatted / 0 errors, 0 warnings, 0 notes**
- `cmd /c 'uv run --offline python -u -c "import pytest, sys; sys.exit(0 if pytest.main([\"--collect-only\", \"-q\", \"tests/test_live_canaries.py\"]) == 5 else 1)"'` → **exit 0 (`no tests collected (30 deselected)`)**
- `cmd /c "uv run --offline python -u -m pytest tests/test_fetch_pipeline.py tests/test_normalize_fuel.py tests/test_global_registry_expansion.py tests/test_cli_scaffold.py tests/test_license_taint_gate.py -q --tb=short"` → **123 passed** (0 errors, 0 warnings)
- `cmd /c 'uv run --offline python -u -m pytest -q --tb=short -m "not live_network and not local_ets2 and not local_promods"'` → **767 passed, 34 deselected** (only pre-existing `zipfile` duplicate-name UserWarning in `tests/test_validate_workshop.py`)
- Canonical `data/curated/tier3_fuel_baselines.json` check via `load_tier3_fuel_baselines().model_dump(mode="json")` → **canonical byte-identical OK; `AR`/`BR`/`JP` `verified_date == "2026-12-02"`**

## Deviations from Plan

None - plan executed exactly as written. (Git staging and commits left to the orchestrator per execution instructions.)

## Self-Check: PASSED

- Verified only the 5 Task 3 files (`src/ets2_realism/fetch/pipeline.py`, `src/ets2_realism/normalize/lockfile.py`, `data/curated/tier3_fuel_baselines.json`, `tests/test_fetch_pipeline.py`, `tests/test_live_canaries.py`) plus `08-06-SUMMARY.md` were modified/created since commit `e158619`.
- Zero stubs, placeholders, or unmitigated threat surfaces introduced.
