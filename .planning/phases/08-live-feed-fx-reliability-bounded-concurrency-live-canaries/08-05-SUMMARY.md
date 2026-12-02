---
phase: 08-live-feed-fx-reliability-bounded-concurrency-live-canaries
plan: "05"
subsystem: concurrent-fetch-pipeline-and-cli
tags: [pipeline, concurrency, bounded-workers, cli, tier2-budget, determinism, feed-04]
dependency_graph:
  requires:
    - "08-01 (_HostLimitedTransport, run_bounded_tasks, validate_max_workers, DEFAULT_FETCH_MAX_WORKERS=8, MAX_FETCH_WORKERS=16, TIER2_DEFAULT_TIMEOUT_SECONDS=10.0, TIER2_DEFAULT_MAX_RETRIES=1)"
    - "08-03 (nl_cbs_80416ned now_date parameter, de_tankerkoenig sequential 5-city loop, public EU27_ISO2S)"
    - "08-04 (5 active Tier 2 portals with timeout/max_retries kwargs and RETIRED_LIVE_SOURCES migration)"
  provides:
    - "6-stage typed fetch orchestrator in src/ets2_realism/fetch/pipeline.py with frozen @dataclass DTOs (_PipelineContext, _FxStageOutcome, _FuelStageOutcome, _ProviderTally, _TerritoryMergeOutcome)"
    - "Bounded two-stage concurrency sharing one hardened httpx.Client across Stage 1 FX (min(max_workers, 4)) and ONE flat canonical Stage 2 fuel slot list via run_bounded_tasks() gathered in canonical order (never as_completed())"
    - "Stage 2b conditional sequential fionnhughes_ec_wob fallback inserted right after national_results, nl_cbs_80416ned now_utc.date() forwarding, sequential de_tankerkoenig 5-city loop inside its worker, and Tier 2 min(timeout, 10.0) / max_retries=1 enforcement"
    - "Validated --max-workers (1..16, default 8, exit code 1 with stderr error on invalid values) on ets2-realism fetch in src/ets2_realism/cli.py forwarded to run_price_fetch() including --fx-only"
    - "Offline concurrency test proofs in tests/test_fetch_pipeline.py: Stage 2 threading.Barrier(4) parallelism, reversed-delay byte-identical prices.lock.json & FetchRunReport JSON across max_workers=1, 4, 8, per-host <=2 cap, Tier 2 timeout/retry budget, nl_cbs now_utc.date(), and CLI --max-workers tests"
  affects:
    - "08-06 (@pytest.mark.live_network < 90s concurrent dry-run canary using run_price_fetch(..., max_workers=8))"
    - "Phase 9 ARCH-02 (cli.py -> cli/ split inherits final fetch --max-workers flag set)"
tech-stack:
  added: []
  patterns:
    - "6-stage typed pipeline with frozen dataclass DTOs separating short-circuit/context load, FX validation gate, flat canonical concurrent fuel fetch, provider tally/abort gate, deterministic single-threaded territory merge, and staleness/atomic lockfile write"
    - "Single shared httpx.Client (strictly 2-kwarg create_http_client(timeout=timeout, transport=transport) seam) + dynamic module-global collector resolution preserving all existing test monkeypatch seams"
    - "Flat canonical task slot submission via run_bounded_tasks() with inline bypass at max_workers=1 and fixed Stage 2b fionnhughes_ec_wob slot insertion guaranteeing byte-identical lockfile and report output across worker counts"
key-files:
  created: []
  modified:
    - src/ets2_realism/fetch/pipeline.py
    - src/ets2_realism/cli.py
    - tests/test_fetch_pipeline.py
decisions:
  - "Decomposed run_price_fetch() into 6 typed internal stage functions (_prepare_or_short_circuit, _run_fx_stage, _run_fuel_feeds_stage, _compile_provider_statuses_and_tallies, _merge_territory_prices, _finalize_and_persist_lockfile) with 5 frozen @dataclass DTOs while preserving every public export and test monkeypatch seam."
  - "Submitted all independent Stage 2 fuel feeds as one flat canonical slot list via run_bounded_tasks() (avoiding nested ThreadPoolExecutors and never using as_completed()), with conditional sequential Stage 2b fionnhughes_ec_wob inserted at canonical slot 8 right after the 7 EU national feeds."
  - "Enforced Tier 2 min(timeout, TIER2_DEFAULT_TIMEOUT_SECONDS) and max_retries=TIER2_DEFAULT_MAX_RETRIES on all 5 active Tier 2 portals and forwarded ctx.now_dt.date() to fetch_nl_cbs_80416ned()."
  - "Exposed --max-workers (type=int, default=DEFAULT_FETCH_MAX_WORKERS=8, validated 1..16 with exit code 1 and stderr error) on ets2-realism fetch and forwarded max_workers through run_price_fetch() including --fx-only without eagerly resolving bundled baseline_dir."
metrics:
  completed: "2026-12-02"
status: complete
---

# Phase 8 Plan 05: 6-Stage Concurrent `fetch/pipeline.py` & CLI `--max-workers` Summary

Decomposed `run_price_fetch()` in `src/ets2_realism/fetch/pipeline.py` into 6 typed internal stages backed by 5 frozen `@dataclass` DTOs (`_PipelineContext`, `_FxStageOutcome`, `_FuelStageOutcome`, `_ProviderTally`, `_TerritoryMergeOutcome`) executing bounded two-stage concurrency over one shared hardened `httpx.Client` (`create_http_client(timeout=timeout, transport=transport)` 2-kwarg seam preserved), submitting independent Stage 2 fuel feeds as one flat canonical slot list via `run_bounded_tasks()` (inline bypass at `max_workers=1`, canonical submission-order gathering, conditional sequential Stage 2b `fionnhughes_ec_wob` insertion at slot 8, `now_utc.date()` forwarded to `nl_cbs_80416ned`, sequential 5-city `de_tankerkoenig` loop inside its worker, and `min(timeout, 10.0)` / `max_retries=1` enforced on all 5 active Tier 2 portals), exposed validated `--max-workers` (`1..16`, default `8`, exit code `1` on invalid values) on `ets2-realism fetch` in `src/ets2_realism/cli.py`, and proved barrier parallelism, reversed-delay byte-identical determinism across `max_workers=1, 4, 8`, Tier 2 timeout/retry budget enforcement, and CLI `--max-workers` handling in `tests/test_fetch_pipeline.py`.

## Tasks Completed

1. **Task 1 (Tracer, TDD):** Added RED tests for Stage 2 `threading.Barrier(4)` parallelism, `max_workers` bounds validation before HTTP client creation, Tier 2 `min(timeout, 10.0)` & `1`-retry budget enforcement, and `nl_cbs_80416ned` `now_utc.date()` forwarding; refactored `src/ets2_realism/fetch/pipeline.py` into 6 typed stages with frozen DTOs and flat canonical `run_bounded_tasks()` execution -> **29 passed**.
2. **Task 2 (TDD):** Added `test_run_price_fetch_byte_identical_across_worker_counts_with_reversed_delays()` proving byte-identical `prices.lock.json` and `FetchRunReport.model_dump_json()` across `max_workers=1, 4, 8` under monotonically reversed latencies, inline main-thread execution at `max_workers=1`, multi-thread fan-out at `max_workers=8`, per-host peak concurrency `<= 2`, and sequential `creativecommons.tankerkoenig.de` peak `== 1` -> **30 passed**.
3. **Task 3 (TDD):** Added RED CLI `--max-workers` tests (default `8`, valid forwarding on full fetch and `--fx-only` without eager baseline resolution, exit code `1` + stderr error on `0` and `17`); added `--max-workers` flag and validation in `src/ets2_realism/cli.py` -> **31 passed** in `tests/test_fetch_pipeline.py`.

## Verification

- `cmd /c "uv run --offline ruff check"` → **All checks passed!**
- `cmd /c "uv run --offline ruff format --check"` → **130 files already formatted**
- `cmd /c "uv run --offline basedpyright"` → **0 errors, 0 warnings, 0 notes**
- `cmd /c "uv run --offline python -u -m pytest tests/test_fetch_pipeline.py tests/test_fetch_http.py tests/test_fetch_fx.py tests/test_cli_scaffold.py -q --tb=short"` → **68 passed**
- `cmd /c 'uv run --offline python -u -m pytest -q --tb=short -m "not local_ets2 and not local_promods"'` → **766 passed, 4 deselected** (only pre-existing `zipfile` duplicate-name UserWarning in `tests/test_validate_workshop.py`)

## Deviations from Plan

None - plan executed exactly as written. (Git staging and commits left to the orchestrator per execution instructions.)

## Self-Check: PASSED

- Verified only the 3 planned files (`src/ets2_realism/fetch/pipeline.py`, `src/ets2_realism/cli.py`, `tests/test_fetch_pipeline.py`) plus `08-05-SUMMARY.md` were modified/created.
- Zero stubs, placeholders, or unmitigated threat surfaces introduced.
