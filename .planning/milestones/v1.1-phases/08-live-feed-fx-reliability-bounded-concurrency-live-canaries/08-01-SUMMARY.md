---
phase: 08-live-feed-fx-reliability-bounded-concurrency-live-canaries
plan: "01"
subsystem: fetch-transport-and-fx-concurrency
tags: [http, httpx, concurrency, semaphore, timeout, fx, tdd]
dependency-graph:
  requires: []
  provides:
    - "_SemaphoreReleasingStream and _HostLimitedTransport(max_per_host=2) in fetch/http.py"
    - "Pool-sized create_http_client() with verify=True and double-wrap guard"
    - "Validated per-request timeout union (float | httpx.Timeout | None) on GET/POST retry helpers"
    - "validate_max_workers() and canonical-order run_bounded_tasks() concurrency primitives"
    - "Bounded concurrent fetch_all_fx_quotes() and run_fx_only_fetch() with preserved 2-kwarg create_http_client seam"
  affects:
    - "08-03 (consumes per-request timeout overrides and run_bounded_tasks in EU/Global Tier 1 feeds)"
    - "08-04 (consumes TIER2_DEFAULT_TIMEOUT_SECONDS, TIER2_DEFAULT_MAX_RETRIES, and run_bounded_tasks in Tier 2 portals)"
    - "08-05 (consumes validate_max_workers, run_bounded_tasks, and FX concurrency in 6-stage fetch/pipeline.py)"
tech-stack:
  added: []
  patterns:
    - "_HostLimitedTransport per-host BoundedSemaphore(2) wrapping both httpx.HTTPTransport and MockTransport"
    - "_SemaphoreReleasingStream lock-guarded single-release stream wrapper + immediate release for pre-closed MockTransport responses"
    - "PEP 695 generic run_bounded_tasks[T] with max_workers=1 inline bypass and submission-ordered [fut.result() for fut in futures]"
key-files:
  created:
    - tests/test_fetch_http.py
  modified:
    - src/ets2_realism/fetch/http.py
    - src/ets2_realism/fetch/fx.py
    - tests/test_fetch_fx.py
key-decisions:
  - "Release per-host semaphore immediately in _HostLimitedTransport.handle_request() when response.is_closed is True (materialized MockTransport content= responses), while wrapping open SyncByteStream responses in _SemaphoreReleasingStream so semaphore permits stay held through streaming body reads."
  - "Use PEP 695 generic syntax def run_bounded_tasks[T](...) instead of typing.TypeVar to satisfy ruff UP047 on Python 3.12."
  - "Keep run_fx_only_fetch() calling create_http_client(timeout=timeout, transport=transport) with only 2 kwargs so all existing test monkeypatch stubs remain 100% compatible."
metrics:
  duration: "~8 min"
  completed: "2026-12-02"
status: complete
actuals:
  tokens: 20197
  tasks: 3
  commits: 0
---

# Phase 8 Plan 01: Transport Concurrency Primitives & FX Bounded Concurrency Summary

**Per-host `BoundedSemaphore(2)` transport wrapper (`_HostLimitedTransport` + `_SemaphoreReleasingStream`), pool-sized `create_http_client()`, validated per-request `float | httpx.Timeout | None` overrides across GET/POST retry helpers, `run_bounded_tasks()` concurrency primitive, and bounded concurrent FX fetching in `fetch/fx.py`.**

## Performance

- **Duration:** ~8 min
- **Tasks:** 3 / 3 complete (RED → GREEN verified per task)
- **Files created:** 1 (`tests/test_fetch_http.py`)
- **Files modified:** 3 (`src/ets2_realism/fetch/http.py`, `src/ets2_realism/fetch/fx.py`, `tests/test_fetch_fx.py`)
- **Commits:** Deferred to Wave 1 orchestrator per parallel-wave coordination with Plan `08-02`

## Accomplishments

### Task 1 (Tracer, TDD): Transport Concurrency Primitives & Pool Sizing (`fetch/http.py`, `tests/test_fetch_http.py`)
- Added concurrency and Tier 2 budget constants to `src/ets2_realism/fetch/http.py`: `DEFAULT_FETCH_MAX_WORKERS = 8`, `MAX_FETCH_WORKERS = 16`, `DEFAULT_MAX_CONCURRENT_PER_HOST = 2`, `TIER2_DEFAULT_TIMEOUT_SECONDS = 10.0`, `TIER2_DEFAULT_MAX_RETRIES = 1`.
- Implemented `validate_max_workers()` (rejecting `bool` and values outside `1..16` with `ValueError`) and generic `run_bounded_tasks[T]()` (inline execution bypass when `max_workers == 1` or `len(tasks) <= 1`; `ThreadPoolExecutor` gathering strictly via `[fut.result() for fut in futures]`, never `as_completed()`).
- Implemented `_SemaphoreReleasingStream(httpx.SyncByteStream)` with `threading.Lock`-guarded `_release_once()` ensuring permits are released at most once across normal `close()`, mid-stream `max_bytes` aborts, and `__iter__()` exceptions.
- Implemented `_HostLimitedTransport(httpx.BaseTransport)` capping concurrent in-flight requests per lowercased hostname via `threading.BoundedSemaphore(max_per_host)`, releasing immediately on `handle_request()` exceptions, non-`SyncByteStream` streams, or already-closed responses.
- Hardened `create_http_client()` with optional `max_connections: int | None = None` and `max_per_host: int = DEFAULT_MAX_CONCURRENT_PER_HOST`, parameter validation (rejecting `bool`, `<= 0`, `NaN`/`Inf`), `httpx.HTTPTransport(verify=True, limits=httpx.Limits(max_connections=max(24, max_connections or 24), max_keepalive_connections=16))`, non-double-wrapping `_HostLimitedTransport` wrapping for both real and injected transports, and unconditional `verify=True` and `follow_redirects=False`.
- Created `tests/test_fetch_http.py` verifying per-host cap (`<= 2`), cross-host concurrency, open-stream semaphore holding across body reads, error/byte-cap single permit release without deadlock, `create_http_client()` validation/wrapping/no-double-wrap, and `validate_max_workers()` / `run_bounded_tasks()` inline bypass & canonical ordering.

### Task 2 (TDD): Validated Per-Request Timeout Union on GET & POST Helpers (`fetch/http.py`, `tests/test_fetch_http.py`)
- Implemented `_validate_request_timeout(timeout: float | httpx.Timeout | None) -> httpx.Timeout | None` validating finite positive floats and every non-`None` `(connect, read, write, pool)` component of `httpx.Timeout` (rejecting `bool`, `<= 0.0`, `NaN`, `Inf` before issuing any HTTP request).
- Added keyword-only `timeout: float | httpx.Timeout | None = None` to `fetch_bytes_with_retry()`, `_post_bytes_with_retry()`, `post_form_bytes_with_retry()`, and `post_json_bytes_with_retry()`, forwarding `resolved_timeout if resolved_timeout is not None else httpx.USE_CLIENT_DEFAULT` to `client.stream(...)` with zero private `httpx._client` imports.
- Added offline tests in `tests/test_fetch_http.py` proving default timeout preservation, float and structured `httpx.Timeout` propagation on GET, form POST, and JSON POST, and fail-fast rejection (0 HTTP requests issued) on all invalid timeout inputs.

### Task 3 (TDD): Bounded Concurrent FX Fetching (`fetch/fx.py`, `tests/test_fetch_fx.py`)
- Extracted `_fetch_single_fx_provider()` in `src/ets2_realism/fetch/fx.py` preserving isolated fault handling (`HttpFetchError`, `httpx.HTTPError`, `ValueError`, `KeyError`, `TypeError`, `ET.ParseError`, `json.JSONDecodeError`, `OSError`) and secret redaction.
- Threaded validated `max_workers: int = DEFAULT_FETCH_MAX_WORKERS` through `fetch_all_fx_quotes()` and `run_fx_only_fetch()`, executing the 4 FX providers (`frankfurter_v2`, `ecb_xml`, `fawazahmed0`, `cbr_xml`) via `run_bounded_tasks(..., max_workers=min(workers, len(tasks)))` over one shared `httpx.Client` while gathering in exact canonical submission order.
- Preserved the exact 2-kwarg `create_http_client(timeout=timeout, transport=transport)` call in `run_fx_only_fetch()` for full compatibility with existing monkeypatch test stubs.
- Added tests in `tests/test_fetch_fx.py` proving 4-way `threading.Barrier(4)` parallelism, reversed-delay canonical order determinism and byte-identical `model_dump_json()` output across `max_workers=1` vs `max_workers=4`, inline execution on the main thread when `max_workers=1`, invalid `max_workers` fail-fast rejection, and preserved 2-kwarg `create_http_client` monkeypatch compatibility.

## Verification

All required checks passed with 0 errors and 0 warnings:
- `uv run --offline python -u -m pytest tests/test_fetch_http.py tests/test_fetch_fx.py -q --tb=short` → **24 passed in 1.17s** (8 in `test_fetch_http.py`, 16 in `test_fetch_fx.py`)
- `uv run --offline ruff check src/ets2_realism/fetch/http.py src/ets2_realism/fetch/fx.py tests/test_fetch_http.py tests/test_fetch_fx.py` → **All checks passed!**
- `uv run --offline ruff format --check src/ets2_realism/fetch/http.py src/ets2_realism/fetch/fx.py tests/test_fetch_http.py tests/test_fetch_fx.py` → **4 files already formatted**
- `uv run --offline basedpyright src/ets2_realism/fetch/http.py src/ets2_realism/fetch/fx.py tests/test_fetch_http.py tests/test_fetch_fx.py` → **0 errors, 0 warnings, 0 notes**
- Cross-module fetch regression check (`tests/test_fetch_{http,fx,fuel,global_tier1,tier2_portals,pipeline}.py`) → **100 passed in 3.11s**

## TDD Gate Compliance

- **Task 1 (RED → GREEN):** Created `tests/test_fetch_http.py` first → confirmed RED `ImportError` → implemented concurrency primitives & `_HostLimitedTransport` → 6/6 GREEN.
- **Task 2 (RED → GREEN):** Added per-request timeout tests to `tests/test_fetch_http.py` → confirmed RED `TypeError: fetch_bytes_with_retry() got an unexpected keyword argument 'timeout'` → implemented `_validate_request_timeout()` and timeout forwarding → 8/8 GREEN.
- **Task 3 (RED → GREEN):** Added barrier-parallelism, determinism, and `max_workers` validation tests to `tests/test_fetch_fx.py` → confirmed RED `TypeError: fetch_all_fx_quotes() got an unexpected keyword argument 'max_workers'` → implemented `max_workers` via `run_bounded_tasks()` → 16/16 GREEN.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Immediate semaphore release for pre-closed `httpx.Response` objects from `MockTransport`**
- **Found during:** Task 1 TDD verification (`test_host_limited_transport_caps_same_host_and_allows_distinct_hosts`)
- **Issue:** In `httpx 0.28.1`, materialized responses created with `httpx.Response(200, content=...)` (used across `MockTransport` handlers) already have `response.is_closed == True`. Consequently `httpx.Response.close()` skips calling `response.stream.close()`, which would leak per-host semaphore permits and deadlock after 2 requests to the same host.
- **Fix:** Updated `_HostLimitedTransport.handle_request()` to release `sem` immediately when `response.is_closed` is `True` (after `_inner.handle_request()` completes), while continuing to wrap open (`not response.is_closed`) `httpx.SyncByteStream` responses in `_SemaphoreReleasingStream`. Added `test_host_limited_transport_holds_semaphore_across_streaming_body_reads()` in `tests/test_fetch_http.py` to explicitly verify both paths.
- **Files modified:** `src/ets2_realism/fetch/http.py`, `tests/test_fetch_http.py`

**2. [Rule 3 - Lint] PEP 695 generic syntax for `run_bounded_tasks`**
- **Found during:** Task 1 implementation
- **Issue:** `pyproject.toml` enforces `ruff` `UP` rules targeting Python 3.12 (`UP047`), which prefers PEP 695 `def run_bounded_tasks[T](...)` over `typing.TypeVar`.
- **Fix:** Used `def run_bounded_tasks[T](...) -> list[T]:` directly without importing `TypeVar`.
- **Files modified:** `src/ets2_realism/fetch/http.py`

## Known Stubs

None.

## Self-Check: PASSED

- `src/ets2_realism/fetch/http.py`: FOUND
- `src/ets2_realism/fetch/fx.py`: FOUND
- `tests/test_fetch_http.py`: FOUND
- `tests/test_fetch_fx.py`: FOUND
- `.planning/phases/08-live-feed-fx-reliability-bounded-concurrency-live-canaries/08-01-SUMMARY.md`: FOUND
- Git commits: Intentionally skipped per Wave 1 parallel-execution constraint (orchestrator commits after Wave 1 completes).
