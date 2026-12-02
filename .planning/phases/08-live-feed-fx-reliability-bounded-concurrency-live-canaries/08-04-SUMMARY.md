---
phase: 08-live-feed-fx-reliability-bounded-concurrency-live-canaries
plan: "04"
subsystem: tier2-portals-and-curated-tier3-migration
tags: [tier2, ch-bfs-lik, sa-aramco, tier3, lockfile, changelog, feed-01, feed-03, feed-04]
dependency_graph:
  requires:
    - "08-01 (Bounded HTTP transport concurrency, TIER2_DEFAULT_TIMEOUT_SECONDS=10.0, TIER2_DEFAULT_MAX_RETRIES=1, run_bounded_tasks)"
    - "08-02 (Dual-regime FX excluded_providers and updated IRR/VES/SYP/KPW envelopes)"
    - "08-03 (Public EU27_ISO2S export and fuel_prices_eu D2 .csv.gz migration)"
  provides:
    - "Live-verified BFS DAM su-d-05.02.91 (.xlsx, OPEN-BY) parser for fetch_ch_bfs_lik() with TIER2_MAX_XLSX_BYTES + validate_ooxml_zip_safety() and 3-pass card/table parser for fetch_sa_aramco()"
    - "Complete removal of 5 defunct Tier 2 portals (ru_rosstat, ae_moei, il_moe, ng_nbs, za_dmre_cef) across tier2_portals.py, fetch/__init__.py, pipeline.py, normalize/lockfile.py, publish/changelog.py, and all 5 test suites with zero TLS verify=True weakening"
    - "Refreshed 187-territory data/curated/tier3_fuel_baselines.json including explicit clean-room RU entry plus refreshed AE, IL, NG, ZA, AR, BR, JP"
    - "RETIRED_LIVE_SOURCES migration seam and tier3_baselines-first precedence in seed_initial_lockfile() + fetch/pipeline.py preserving existing CURATED_TIER3_SOURCES data_date"
    - "EU27_ISO2S-based fuel_prices_eu fallback_used=(iso2 in EU27_ISO2S) semantics in fetch/pipeline.py"
  affects:
    - "08-05 (6-stage fetch/pipeline.py decomposition and flat concurrent Stage 2 worker pool over the 5 active Tier 2 portals)"
    - "08-06 (@pytest.mark.live_network canary suite aligned with the 5 active Tier 2 portals)"
tech-stack:
  added: []
  patterns:
    - "BFS DAM su-d-05.02.91 .xlsx 'Monat - Mois' sheet parsing with strict OOXML ZIP safety guard, heating-oil exclusion, trailing None/footer filtering, and OPEN-BY attribution"
    - "3-pass Aramco card text-block parser prioritizing price-before-label while excluding Kerosene and octane literals (91/95/98)"
    - "RETIRED_LIVE_SOURCES + tier3_baselines-first migration guaranteeing zero permanent price_lockfile_retained or 30d stale_fallback alerts when transitioning retired Tier 2 portals and RU to 180-day curated Tier 3"
key-files:
  created: []
  modified:
    - src/ets2_realism/fetch/tier2_portals.py
    - src/ets2_realism/fetch/__init__.py
    - src/ets2_realism/fetch/pipeline.py
    - src/ets2_realism/normalize/lockfile.py
    - src/ets2_realism/publish/changelog.py
    - data/curated/tier3_fuel_baselines.json
    - tests/test_fetch_tier2_portals.py
    - tests/test_normalize_fuel.py
    - tests/test_global_registry_expansion.py
    - tests/test_publish_release.py
    - tests/test_fetch_pipeline.py
decisions:
  - "Migrated ch_bfs_lik to live-verified BFS DAM asset su-d-05.02.91 (.xlsx, OPEN-BY) and hardened sa_aramco with HTML table + 3-pass price-before-label card parsing."
  - "Deleted the 5 defunct Tier 2 portals (ru_rosstat, ae_moei, il_moe, ng_nbs, za_dmre_cef) across production modules, barrel exports, changelog attribution, and test suites while keeping strict TLS verify=True everywhere."
  - "Added explicit clean-room RU entry (187 entries total) and refreshed AE, IL, NG, ZA, AR, BR, JP in data/curated/tier3_fuel_baselines.json with RETIRED_LIVE_SOURCES and tier3_baselines-first lockfile precedence."
  - "Switched fuel_prices_eu fallback_used semantics in fetch/pipeline.py to (iso2 in EU27_ISO2S) so open-licensed non-EU27 D2 territories count as primary live updates."
metrics:
  completed: "2026-12-02"
status: complete
---

# Phase 8 Plan 04: Tier 2 Fixes (`ch_bfs_lik`, `sa_aramco`), 5 Defunct Portal Retirements & Curated Tier 3 Migration Summary

Updated `ch_bfs_lik` to the live-verified BFS DAM `su-d-05.02.91` `.xlsx` workbook (`Monat - Mois`, `OPEN-BY`), hardened `sa_aramco` with HTML table + 3-pass price-before-label card extraction (skipping Kerosene and never misreading octane numbers as prices), completely removed the 5 defunct Tier 2 portals (`ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, `za_dmre_cef`) from active code and tests without weakening TLS `verify=True`, added explicit clean-room `RU` (`187` total) and refreshed `AE`, `IL`, `NG`, `ZA`, `AR`, `BR`, `JP` in `data/curated/tier3_fuel_baselines.json`, wired `RETIRED_LIVE_SOURCES` + `tier3_baselines`-first precedence across `normalize/lockfile.py` and `fetch/pipeline.py`, updated `fuel_prices_eu` `fallback_used=(iso2 in EU27_ISO2S)` semantics, and updated `publish/changelog.py` attribution to the 5 active Tier 2 portals.

## Verification

- `uv run --offline ruff check` → **All checks passed!**
- `uv run --offline ruff format --check` → **130 files already formatted**
- `uv run --offline basedpyright` → **0 errors, 0 warnings, 0 notes**
- `uv run --offline python -u -m pytest tests/test_fetch_tier2_portals.py tests/test_normalize_fuel.py tests/test_global_registry_expansion.py tests/test_publish_release.py tests/test_fetch_pipeline.py -v --tb=short` → **112 passed**
- `uv run --offline python -u -m pytest tests/test_fetch_tier2_portals.py tests/test_cli_scaffold.py tests/test_license_taint_gate.py -q --tb=short` → **49 passed**
- Verified zero `verify=False` anywhere under `src/`, and retired portal names appear in `src/` strictly inside `RETIRED_LIVE_SOURCES`.

## Deviations

- Executor subagent hit a transient runtime `NOT_FOUND (code 404)` API error immediately after editing all 11 files; orchestrator applied a 1-line `typing.cast` narrowing fix in `tests/test_fetch_tier2_portals.py` for strict `basedpyright`, ran full lint/format/type/test verification (all passing), and recorded this summary.
