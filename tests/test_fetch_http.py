"""100% offline unit tests for hardened transport concurrency and timeout controls."""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from typing import cast

import httpx
import pytest

from ets2_realism.fetch.http import (
    DEFAULT_FETCH_MAX_WORKERS,
    DEFAULT_MAX_CONCURRENT_PER_HOST,
    MAX_FETCH_WORKERS,
    TIER2_DEFAULT_MAX_RETRIES,
    TIER2_DEFAULT_TIMEOUT_SECONDS,
    HttpFetchError,
    _HostLimitedTransport,  # pyright: ignore[reportPrivateUsage]
    _SemaphoreReleasingStream,  # pyright: ignore[reportPrivateUsage]
    create_http_client,
    fetch_bytes_with_retry,
    post_form_bytes_with_retry,
    post_json_bytes_with_retry,
    run_bounded_tasks,
    validate_max_workers,
)


def test_concurrency_and_tier2_constants() -> None:
    assert DEFAULT_FETCH_MAX_WORKERS == 8
    assert MAX_FETCH_WORKERS == 16
    assert DEFAULT_MAX_CONCURRENT_PER_HOST == 2
    assert TIER2_DEFAULT_TIMEOUT_SECONDS == 10.0
    assert TIER2_DEFAULT_MAX_RETRIES == 1


def test_host_limited_transport_caps_same_host_and_allows_distinct_hosts() -> None:
    lock = threading.Lock()
    in_flight: dict[str, int] = {"host-a.example": 0, "host-b.example": 0}
    max_seen: dict[str, int] = {"host-a.example": 0, "host-b.example": 0}
    cross_host_barrier = threading.Barrier(2, timeout=3.0)
    cross_host_overlap = False

    def _handler(request: httpx.Request) -> httpx.Response:
        nonlocal cross_host_overlap
        host = request.url.host.lower()
        with lock:
            in_flight[host] = in_flight.get(host, 0) + 1
            if in_flight[host] > max_seen.get(host, 0):
                max_seen[host] = in_flight[host]
        try:
            if request.url.path == "/cross":
                cross_host_barrier.wait()
                with lock:
                    if in_flight["host-a.example"] >= 1 and in_flight["host-b.example"] >= 1:
                        cross_host_overlap = True
            else:
                time.sleep(0.05)
            return httpx.Response(200, content=f"{host}:{request.url.path}".encode())
        finally:
            with lock:
                in_flight[host] -= 1

    allowed = frozenset({"host-a.example", "host-b.example"})
    with create_http_client(transport=httpx.MockTransport(_handler)) as client:
        # 6 concurrent requests to host-a.example must never exceed 2 in-flight
        same_host_tasks = [
            (
                lambda idx=i: fetch_bytes_with_retry(
                    client,
                    f"https://host-a.example/item/{idx}",
                    allowed_hosts=allowed,
                    max_retries=0,
                    sleep_fn=lambda _: None,
                )
            )
            for i in range(6)
        ]
        results = run_bounded_tasks(same_host_tasks, max_workers=6)
        assert results == [f"host-a.example:/item/{i}".encode() for i in range(6)]
        assert max_seen["host-a.example"] == 2
        assert in_flight["host-a.example"] == 0

        # Simultaneous requests to host-a.example and host-b.example run in parallel
        cross_results = run_bounded_tasks(
            [
                lambda: fetch_bytes_with_retry(
                    client,
                    "https://host-a.example/cross",
                    allowed_hosts=allowed,
                    max_retries=0,
                    sleep_fn=lambda _: None,
                ),
                lambda: fetch_bytes_with_retry(
                    client,
                    "https://host-b.example/cross",
                    allowed_hosts=allowed,
                    max_retries=0,
                    sleep_fn=lambda _: None,
                ),
            ],
            max_workers=2,
        )
        assert cross_results == [b"host-a.example:/cross", b"host-b.example:/cross"]
        assert cross_host_overlap is True
        assert in_flight["host-a.example"] == 0
        assert in_flight["host-b.example"] == 0


def test_host_limited_transport_releases_semaphore_once_on_errors_and_byte_cap() -> None:
    calls = 0

    class _ChunkedOversizedStream(httpx.SyncByteStream):
        def __iter__(self) -> Iterator[bytes]:
            yield b"a" * 64
            yield b"b" * 64

        def close(self) -> None:
            return None

    def _handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if request.url.path == "/connect-error":
            raise httpx.ConnectError("simulated connect failure", request=request)
        if request.url.path == "/oversized":
            return httpx.Response(200, stream=_ChunkedOversizedStream())
        return httpx.Response(200, content=b"ok")

    allowed = frozenset({"flaky.example"})
    with create_http_client(transport=httpx.MockTransport(_handler), max_per_host=1) as client:
        # 1. ConnectError inside handle_request() releases the permit immediately
        with pytest.raises(HttpFetchError, match="simulated connect failure"):
            fetch_bytes_with_retry(
                client,
                "https://flaky.example/connect-error",
                allowed_hosts=allowed,
                max_retries=0,
                sleep_fn=lambda _: None,
            )

        # 2. Streaming max_bytes overflow aborts mid-read and releases the permit exactly once
        with pytest.raises(ValueError, match="max_bytes"):
            fetch_bytes_with_retry(
                client,
                "https://flaky.example/oversized",
                allowed_hosts=allowed,
                max_bytes=80,
                max_retries=0,
                sleep_fn=lambda _: None,
            )

        # 3. Subsequent requests to the same host succeed immediately without deadlock
        body = fetch_bytes_with_retry(
            client,
            "https://flaky.example/healthy",
            allowed_hosts=allowed,
            max_retries=0,
            sleep_fn=lambda _: None,
        )
        assert body == b"ok"
        assert calls == 3

    # Direct unit test: _SemaphoreReleasingStream releases at most once on iter error + close()
    class _FailingStream(httpx.SyncByteStream):
        def __iter__(self) -> Iterator[bytes]:
            yield b"first"
            raise RuntimeError("boom during stream")

        def close(self) -> None:
            return None

    sem = threading.BoundedSemaphore(1)
    sem.acquire()
    wrapped = _SemaphoreReleasingStream(_FailingStream(), sem)
    with pytest.raises(RuntimeError, match="boom during stream"):
        list(wrapped)
    # Repeated close() must be a no-op (BoundedSemaphore raises ValueError if over-released)
    wrapped.close()
    wrapped.close()
    assert sem.acquire(blocking=False) is True
    sem.release()


def test_host_limited_transport_holds_semaphore_across_streaming_body_reads() -> None:
    lock = threading.Lock()
    active_streams = 0
    max_active_streams = 0

    class _SlowBodyStream(httpx.SyncByteStream):
        def __init__(self, payload: bytes) -> None:
            self._payload = payload
            self._entered = False

        def __iter__(self) -> Iterator[bytes]:
            nonlocal active_streams, max_active_streams
            self._entered = True
            with lock:
                active_streams += 1
                max_active_streams = max(max_active_streams, active_streams)
            time.sleep(0.04)
            yield self._payload

        def close(self) -> None:
            nonlocal active_streams
            if self._entered:
                self._entered = False
                with lock:
                    active_streams -= 1

    def _stream_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=_SlowBodyStream(request.url.path.encode()))

    allowed = frozenset({"stream.example"})
    with create_http_client(transport=httpx.MockTransport(_stream_handler)) as client:
        tasks = [
            (
                lambda idx=i: fetch_bytes_with_retry(
                    client,
                    f"https://stream.example/chunk/{idx}",
                    allowed_hosts=allowed,
                    max_retries=0,
                    sleep_fn=lambda _: None,
                )
            )
            for i in range(6)
        ]
        results = run_bounded_tasks(tasks, max_workers=6)

    assert results == [f"/chunk/{i}".encode() for i in range(6)]
    assert max_active_streams == 2
    assert active_streams == 0


def test_create_http_client_validation_wrapping_and_no_double_wrap() -> None:
    # Reject invalid timeout values (including bool, <=0, NaN, Inf)
    for bad_timeout in (True, False, 0.0, -1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="timeout"):
            create_http_client(timeout=bad_timeout)  # type: ignore[arg-type]

    # Reject invalid max_connections and max_per_host
    for bad_conn in (True, False, 0, -4):
        with pytest.raises(ValueError, match="max_connections"):
            create_http_client(max_connections=bad_conn)  # type: ignore[arg-type]

    for bad_host_cap in (True, False, 0, -2):
        with pytest.raises(ValueError, match="max_per_host"):
            create_http_client(max_per_host=bad_host_cap)  # type: ignore[arg-type]

    # Default transport is wrapped in _HostLimitedTransport over httpx.HTTPTransport
    with create_http_client(max_connections=32, max_per_host=2) as default_client:
        transport = default_client._transport  # pyright: ignore[reportPrivateUsage]
        assert isinstance(transport, _HostLimitedTransport)
        assert transport.max_per_host == 2
        inner = transport._inner  # pyright: ignore[reportPrivateUsage]
        assert isinstance(inner, httpx.HTTPTransport)
        assert default_client.follow_redirects is False

    # Caller-injected MockTransport is wrapped in _HostLimitedTransport
    mock_transport = httpx.MockTransport(lambda _req: httpx.Response(200, content=b"ok"))
    with create_http_client(transport=mock_transport, max_per_host=3) as mock_client:
        wrapped = mock_client._transport  # pyright: ignore[reportPrivateUsage]
        assert isinstance(wrapped, _HostLimitedTransport)
        assert wrapped.max_per_host == 3
        assert wrapped._inner is mock_transport  # pyright: ignore[reportPrivateUsage]

    # Already-wrapped _HostLimitedTransport is NOT double-wrapped
    pre_wrapped = _HostLimitedTransport(mock_transport, max_per_host=2)
    with create_http_client(transport=pre_wrapped) as reused_client:
        assert reused_client._transport is pre_wrapped  # pyright: ignore[reportPrivateUsage]


def test_validate_max_workers_and_run_bounded_tasks_determinism() -> None:
    for valid in (1, 2, 8, 16):
        assert validate_max_workers(valid) == valid

    for invalid in (0, -1, 17, True, False):
        with pytest.raises(ValueError, match="max_workers"):
            validate_max_workers(invalid)  # type: ignore[arg-type]

    # Empty list returns []
    assert run_bounded_tasks([], max_workers=4) == []

    # max_workers=1 bypasses ThreadPoolExecutor inline on calling thread
    main_tid = threading.get_ident()
    tids_inline = run_bounded_tasks(
        [threading.get_ident, threading.get_ident, threading.get_ident],
        max_workers=1,
    )
    assert tids_inline == [main_tid, main_tid, main_tid]

    # max_workers=4 preserves exact submission order even with reversed per-task sleeps
    delays = (0.06, 0.04, 0.02, 0.0)

    def _make_task(idx: int, delay: float) -> str:
        time.sleep(delay)
        return f"slot-{idx}"

    ordered = run_bounded_tasks(
        [lambda i=i, d=d: _make_task(i, d) for i, d in enumerate(delays)],
        max_workers=4,
    )
    assert ordered == ["slot-0", "slot-1", "slot-2", "slot-3"]


def test_per_request_timeout_forwarding_on_get_and_post() -> None:
    seen_timeouts: list[dict[str, float | None]] = []

    def _handler(request: httpx.Request) -> httpx.Response:
        raw_ext: object = request.extensions.get("timeout")
        assert isinstance(raw_ext, dict)
        seen_timeouts.append(dict(cast(dict[str, float | None], raw_ext)))
        return httpx.Response(200, content=b"ok")

    allowed = frozenset({"timeout.example"})
    with create_http_client(timeout=20.0, transport=httpx.MockTransport(_handler)) as client:
        # 1. GET with timeout=None retains client default (20.0)
        assert (
            fetch_bytes_with_retry(
                client,
                "https://timeout.example/get-default",
                allowed_hosts=allowed,
                timeout=None,
                sleep_fn=lambda _: None,
            )
            == b"ok"
        )
        # 2. GET with float timeout=40.0 sets all components to 40.0
        assert (
            fetch_bytes_with_retry(
                client,
                "https://timeout.example/get-float",
                allowed_hosts=allowed,
                timeout=40.0,
                sleep_fn=lambda _: None,
            )
            == b"ok"
        )
        # 3. GET with per-phase httpx.Timeout propagates exact connect/read/write/pool
        assert (
            fetch_bytes_with_retry(
                client,
                "https://timeout.example/get-structured",
                allowed_hosts=allowed,
                timeout=httpx.Timeout(connect=10.0, read=45.0, write=10.0, pool=10.0),
                sleep_fn=lambda _: None,
            )
            == b"ok"
        )
        # 4. Form POST with float timeout=10.0
        assert (
            post_form_bytes_with_retry(
                client,
                "https://timeout.example/post-form",
                allowed_hosts=allowed,
                data={"k": "v"},
                timeout=10.0,
                sleep_fn=lambda _: None,
            )
            == b"ok"
        )
        # 5. JSON POST with per-phase httpx.Timeout
        assert (
            post_json_bytes_with_retry(
                client,
                "https://timeout.example/post-json",
                allowed_hosts=allowed,
                json_body={"k": "v"},
                timeout=httpx.Timeout(connect=5.0, read=15.0, write=5.0, pool=5.0),
                sleep_fn=lambda _: None,
            )
            == b"ok"
        )

    assert seen_timeouts == [
        {"connect": 20.0, "read": 20.0, "write": 20.0, "pool": 20.0},
        {"connect": 40.0, "read": 40.0, "write": 40.0, "pool": 40.0},
        {"connect": 10.0, "read": 45.0, "write": 10.0, "pool": 10.0},
        {"connect": 10.0, "read": 10.0, "write": 10.0, "pool": 10.0},
        {"connect": 5.0, "read": 15.0, "write": 5.0, "pool": 5.0},
    ]


def test_per_request_invalid_timeout_fails_fast_before_issuing_http_request() -> None:
    request_count = 0

    def _handler(_request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1
        return httpx.Response(200, content=b"ok")

    allowed = frozenset({"timeout.example"})
    bad_timeouts: list[object] = [
        0.0,
        -5.0,
        float("nan"),
        float("inf"),
        True,
        False,
        httpx.Timeout(connect=-1.0, read=10.0, write=10.0, pool=10.0),
        httpx.Timeout(connect=10.0, read=float("nan"), write=10.0, pool=10.0),
        httpx.Timeout(connect=10.0, read=10.0, write=0.0, pool=10.0),
        httpx.Timeout(connect=10.0, read=10.0, write=10.0, pool=float("inf")),
    ]

    with create_http_client(transport=httpx.MockTransport(_handler)) as client:
        for bad in bad_timeouts:
            with pytest.raises(ValueError, match="timeout"):
                fetch_bytes_with_retry(
                    client,
                    "https://timeout.example/get",
                    allowed_hosts=allowed,
                    timeout=bad,  # type: ignore[arg-type]
                    sleep_fn=lambda _: None,
                )
            with pytest.raises(ValueError, match="timeout"):
                post_form_bytes_with_retry(
                    client,
                    "https://timeout.example/post-form",
                    allowed_hosts=allowed,
                    data={"a": "1"},
                    timeout=bad,  # type: ignore[arg-type]
                    sleep_fn=lambda _: None,
                )
            with pytest.raises(ValueError, match="timeout"):
                post_json_bytes_with_retry(
                    client,
                    "https://timeout.example/post-json",
                    allowed_hosts=allowed,
                    json_body={"a": 1},
                    timeout=bad,  # type: ignore[arg-type]
                    sleep_fn=lambda _: None,
                )

    assert request_count == 0


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_retry_backoff_releases_stream_and_host_semaphore_before_sleeping_md02(
    method: str,
) -> None:
    """MD-02: Retryable streaming 503 closes stream & releases host permit before backoff sleep."""
    attempts = 0
    entered_backoff = threading.Event()
    other_done = threading.Event()
    stream_closed_before_sleep: list[bool] = []
    stream_closed_flags: list[bool] = []

    class _Streaming503Body(httpx.SyncByteStream):
        def __init__(self) -> None:
            self.closed = False

        def __iter__(self) -> Iterator[bytes]:
            yield b"service unavailable"

        def close(self) -> None:
            self.closed = True
            stream_closed_flags.append(True)

    def _handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        if request.url.path == "/retry":
            attempts += 1
            if attempts == 1:
                return httpx.Response(503, stream=_Streaming503Body())
            return httpx.Response(200, content=b"retry-ok")
        return httpx.Response(200, content=b"other-ok")

    def _backoff_sleep(_delay: float) -> None:
        stream_closed_before_sleep.append(len(stream_closed_flags) == 1)
        entered_backoff.set()
        assert other_done.wait(timeout=2.0), (
            f"{method} retry backoff deadlocked: host semaphore was not released before sleep"
        )

    allowed = frozenset({"retry.example"})
    with create_http_client(
        transport=httpx.MockTransport(_handler),
        max_per_host=1,
    ) as client:

        def _task_retry() -> bytes:
            if method == "GET":
                return fetch_bytes_with_retry(
                    client,
                    "https://retry.example/retry",
                    allowed_hosts=allowed,
                    max_retries=1,
                    backoff_seconds=0.01,
                    sleep_fn=_backoff_sleep,
                )
            return post_json_bytes_with_retry(
                client,
                "https://retry.example/retry",
                allowed_hosts=allowed,
                json_body={"ping": True},
                max_retries=1,
                backoff_seconds=0.01,
                sleep_fn=_backoff_sleep,
            )

        def _task_other() -> bytes:
            assert entered_backoff.wait(timeout=2.0)
            try:
                return fetch_bytes_with_retry(
                    client,
                    "https://retry.example/other",
                    allowed_hosts=allowed,
                    max_retries=0,
                    sleep_fn=lambda _: None,
                )
            finally:
                other_done.set()

        results = run_bounded_tasks([_task_retry, _task_other], max_workers=2)

    assert results == [b"retry-ok", b"other-ok"]
    assert attempts == 2
    assert stream_closed_before_sleep == [True]


def test_validate_request_timeout_rejects_none_components_lo01() -> None:
    """LO-01: httpx.Timeout with any None phase component is rejected before any HTTP call."""
    request_count = 0

    def _handler(_request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1
        return httpx.Response(200, content=b"ok")

    allowed = frozenset({"timeout.example"})
    none_timeouts = [
        httpx.Timeout(None),
        httpx.Timeout(10.0, connect=None),
        httpx.Timeout(10.0, read=None),
        httpx.Timeout(10.0, write=None),
        httpx.Timeout(10.0, pool=None),
    ]

    with create_http_client(transport=httpx.MockTransport(_handler)) as client:
        for bad in none_timeouts:
            with pytest.raises(ValueError, match="timeout"):
                fetch_bytes_with_retry(
                    client,
                    "https://timeout.example/get",
                    allowed_hosts=allowed,
                    timeout=bad,
                    sleep_fn=lambda _: None,
                )
            with pytest.raises(ValueError, match="timeout"):
                post_form_bytes_with_retry(
                    client,
                    "https://timeout.example/post-form",
                    allowed_hosts=allowed,
                    data={"a": "1"},
                    timeout=bad,
                    sleep_fn=lambda _: None,
                )
            with pytest.raises(ValueError, match="timeout"):
                post_json_bytes_with_retry(
                    client,
                    "https://timeout.example/post-json",
                    allowed_hosts=allowed,
                    json_body={"a": 1},
                    timeout=bad,
                    sleep_fn=lambda _: None,
                )

    assert request_count == 0


def test_run_bounded_tasks_cancels_queued_futures_on_error_lo02() -> None:
    """LO-02: Unstarted queued futures are cancelled when an earlier task raises."""
    queued_ran: list[int] = []
    guard = threading.Lock()

    def _fail_fast() -> str:
        raise RuntimeError("task 0 failed")

    def _slow_occupant() -> str:
        time.sleep(0.08)
        return "slow"

    def _make_tail_task(idx: int) -> str:
        with guard:
            queued_ran.append(idx)
        return f"tail-{idx}"

    tasks = [
        _fail_fast,
        _slow_occupant,
        _slow_occupant,
        *[lambda i=i: _make_tail_task(i) for i in range(5)],
    ]

    with pytest.raises(RuntimeError, match="task 0 failed"):
        run_bounded_tasks(tasks, max_workers=2)

    assert queued_ran == []
