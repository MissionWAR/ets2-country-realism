"""Hardened HTTPS transport, SSRF allowlist, secret redaction, and XXE-safe XML helpers."""

from __future__ import annotations

import math
import re
import threading
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from typing import Final
from urllib.parse import urljoin, urlsplit

import httpx

from ets2_realism import __version__

DEFAULT_TIMEOUT_SECONDS: Final[float] = 20.0
DEFAULT_MAX_RETRIES: Final[int] = 2
DEFAULT_MAX_RESPONSE_BYTES: Final[int] = 31_457_280  # 30 MiB
DEFAULT_MAX_XML_BYTES: Final[int] = 2_097_152  # 2 MiB
DEFAULT_FETCH_MAX_WORKERS: Final[int] = 8
MAX_FETCH_WORKERS: Final[int] = 16
DEFAULT_MAX_CONCURRENT_PER_HOST: Final[int] = 2
TIER2_DEFAULT_TIMEOUT_SECONDS: Final[float] = 10.0
TIER2_DEFAULT_MAX_RETRIES: Final[int] = 1
DEFAULT_USER_AGENT: Final[str] = (
    f"ETS2-Country-Realism/{__version__} (+https://github.com/MissionWAR/ets2-country-realism)"
)

_RETRYABLE_STATUS_CODES: Final[frozenset[int]] = frozenset({429, 500, 502, 503, 504})
_REDIRECT_STATUS_CODES: Final[frozenset[int]] = frozenset({301, 302, 303, 307, 308})
_MAX_REDIRECTS: Final[int] = 5

_SECRET_QUERY_RE: Final[re.Pattern[str]] = re.compile(
    r"([?&]|^)(apikey|api_key|token|key|code)=([^&\s'\"`)]+)",
    flags=re.IGNORECASE,
)
_XML_FORBIDDEN_DECL_RE: Final[re.Pattern[str]] = re.compile(
    r"<!(?:DOCTYPE|ENTITY)\b",
    flags=re.IGNORECASE,
)
_XML_PROLOG_RE: Final[re.Pattern[str]] = re.compile(
    r"^\s*<\?xml\b[^>]*\?>",
    flags=re.IGNORECASE,
)


class HttpFetchError(RuntimeError):
    """Redacted HTTP transport or status error raised by hardened fetch helpers."""


def redact_url_secrets(text: str) -> str:
    """Mask query-parameter credentials (``apikey``, ``api_key``, ``token``, ``key``, ``code``)."""
    return _SECRET_QUERY_RE.sub(r"\1\2=***", text)


def validate_https_url(url: str, allowed_hosts: frozenset[str]) -> str:
    """Enforce HTTPS scheme, standard port 443, no credentials, and exact host allowlist."""
    parsed = urlsplit(url)
    if parsed.scheme.lower() != "https":
        raise ValueError(f"Only HTTPS URLs are permitted, got scheme {parsed.scheme!r}")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("URL must not contain embedded credentials")
    if parsed.port not in (None, 443):
        raise ValueError(f"Non-standard HTTPS port {parsed.port} is not permitted")
    hostname = parsed.hostname
    if not hostname:
        raise ValueError(f"URL is missing a valid hostname: {redact_url_secrets(url)!r}")
    normalized_allowed = {host.lower() for host in allowed_hosts}
    if hostname.lower() not in normalized_allowed:
        raise ValueError(f"Host {hostname.lower()!r} is not in HTTPS allowlist")
    return url


def validate_max_workers(max_workers: int) -> int:
    """Validate bounded concurrency worker count (``1..MAX_FETCH_WORKERS``)."""
    if isinstance(max_workers, bool) or not (1 <= max_workers <= MAX_FETCH_WORKERS):
        raise ValueError(
            f"max_workers must be between 1 and {MAX_FETCH_WORKERS}, got {max_workers!r}"
        )
    return max_workers


def run_bounded_tasks[T](
    tasks: Sequence[Callable[[], T]],
    *,
    max_workers: int = DEFAULT_FETCH_MAX_WORKERS,
) -> list[T]:
    """Run callables concurrently with bounded workers, preserving exact submission order."""
    workers = validate_max_workers(max_workers)
    if workers == 1 or len(tasks) <= 1:
        return [task() for task in tasks]
    pool = ThreadPoolExecutor(max_workers=min(workers, len(tasks)))
    try:
        futures = [pool.submit(task) for task in tasks]
        return [fut.result() for fut in futures]
    except BaseException:
        pool.shutdown(wait=True, cancel_futures=True)
        raise
    else:
        pool.shutdown(wait=True)


class _SemaphoreReleasingStream(httpx.SyncByteStream):
    """Wrap a synchronous response stream to release a per-host semaphore at most once."""

    def __init__(self, inner: httpx.SyncByteStream, semaphore: threading.BoundedSemaphore) -> None:
        self._inner = inner
        self._semaphore = semaphore
        self._release_lock = threading.Lock()
        self._released = False

    def _release_once(self) -> None:
        with self._release_lock:
            if not self._released:
                self._released = True
                self._semaphore.release()

    def __iter__(self) -> Iterator[bytes]:
        try:
            yield from self._inner
        except BaseException:
            self._release_once()
            raise

    def close(self) -> None:
        try:
            self._inner.close()
        finally:
            self._release_once()


class _HostLimitedTransport(httpx.BaseTransport):
    """Synchronous ``httpx`` transport capping concurrent in-flight requests per host."""

    def __init__(
        self,
        inner: httpx.BaseTransport,
        *,
        max_per_host: int = DEFAULT_MAX_CONCURRENT_PER_HOST,
    ) -> None:
        if isinstance(max_per_host, bool) or max_per_host < 1:
            raise ValueError(f"max_per_host must be >= 1, got {max_per_host!r}")
        self._inner = inner
        self._max_per_host = max_per_host
        self._guard = threading.Lock()
        self._semaphores: dict[str, threading.BoundedSemaphore] = {}

    @property
    def max_per_host(self) -> int:
        return self._max_per_host

    def _semaphore_for(self, host: str) -> threading.BoundedSemaphore:
        key = host.lower()
        with self._guard:
            sem = self._semaphores.get(key)
            if sem is None:
                sem = threading.BoundedSemaphore(self._max_per_host)
                self._semaphores[key] = sem
            return sem

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        sem = self._semaphore_for(request.url.host or "")
        sem.acquire()
        try:
            response = self._inner.handle_request(request)
        except BaseException:
            sem.release()
            raise
        if response.is_closed:
            sem.release()
            return response
        if not isinstance(response.stream, httpx.SyncByteStream):
            sem.release()
            raise TypeError(
                "Expected httpx.SyncByteStream response stream, "
                f"got {type(response.stream).__name__}"
            )
        response.stream = _SemaphoreReleasingStream(response.stream, sem)
        return response

    def close(self) -> None:
        self._inner.close()


def create_http_client(
    *,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    transport: httpx.BaseTransport | None = None,
    max_connections: int | None = None,
    max_per_host: int = DEFAULT_MAX_CONCURRENT_PER_HOST,
) -> httpx.Client:
    """Create a hardened synchronous ``httpx.Client`` with TLS verification unconditionally on."""
    if isinstance(timeout, bool) or not math.isfinite(timeout) or timeout <= 0.0:
        raise ValueError(f"HTTP timeout must be finite and > 0.0, got {timeout!r}")
    if max_connections is not None and (isinstance(max_connections, bool) or max_connections < 1):
        raise ValueError(f"max_connections must be >= 1, got {max_connections!r}")
    if isinstance(max_per_host, bool) or max_per_host < 1:
        raise ValueError(f"max_per_host must be >= 1, got {max_per_host!r}")

    if isinstance(transport, _HostLimitedTransport):
        wrapped_transport: httpx.BaseTransport = transport
    else:
        base_transport: httpx.BaseTransport = (
            transport
            if transport is not None
            else httpx.HTTPTransport(
                verify=True,
                limits=httpx.Limits(
                    max_connections=max(24, max_connections or 24),
                    max_keepalive_connections=16,
                ),
            )
        )
        wrapped_transport = _HostLimitedTransport(base_transport, max_per_host=max_per_host)

    return httpx.Client(
        verify=True,
        timeout=httpx.Timeout(timeout),
        headers={"User-Agent": DEFAULT_USER_AGENT},
        follow_redirects=False,
        transport=wrapped_transport,
    )


def _validate_request_timeout(timeout: float | httpx.Timeout | None) -> httpx.Timeout | None:
    """Validate optional per-request timeout float or ``httpx.Timeout`` components."""
    if timeout is None:
        return None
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
    if isinstance(timeout, bool) or not math.isfinite(timeout) or timeout <= 0.0:
        raise ValueError(f"HTTP timeout must be finite and > 0.0, got {timeout!r}")
    return httpx.Timeout(float(timeout))


def _read_bounded_response(response: httpx.Response, *, max_bytes: int) -> bytes:
    content_length = response.headers.get("content-length")
    if content_length is not None:
        try:
            declared = int(content_length)
        except ValueError:
            declared = -1
        if declared > max_bytes:
            raise ValueError(f"Response Content-Length {declared} exceeds max_bytes ({max_bytes})")

    chunks: list[bytes] = []
    total = 0
    for chunk in response.iter_bytes():
        total += len(chunk)
        if total > max_bytes:
            raise ValueError(f"Response body exceeded max_bytes ({max_bytes})")
        chunks.append(chunk)
    return b"".join(chunks)


def fetch_bytes_with_retry(
    client: httpx.Client,
    url: str,
    *,
    allowed_hosts: frozenset[str],
    params: Mapping[str, str] | Sequence[tuple[str, str]] | None = None,
    headers: Mapping[str, str] | None = None,
    timeout: float | httpx.Timeout | None = None,
    max_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
    max_retries: int = DEFAULT_MAX_RETRIES,
    backoff_seconds: float = 0.5,
    sleep_fn: Callable[[float], None] | None = None,
) -> bytes:
    """Perform a hardened GET with allowlisted redirect checking, byte cap, and bounded retries."""
    if max_retries < 0:
        raise ValueError(f"max_retries must be >= 0, got {max_retries!r}")
    if max_bytes <= 0:
        raise ValueError(f"max_bytes must be > 0, got {max_bytes!r}")
    resolved_timeout = _validate_request_timeout(timeout)
    validate_https_url(url, allowed_hosts)
    sleeper = sleep_fn if sleep_fn is not None else time.sleep

    resolved_params: Mapping[str, str] | tuple[tuple[str, str], ...] | None = (
        params if params is None or isinstance(params, Mapping) else tuple(params)
    )

    last_error: Exception | None = None
    for attempt in range(max_retries + 1):
        current_url = url
        current_params: Mapping[str, str] | tuple[tuple[str, str], ...] | None = resolved_params
        try:
            retry_delay: float | None = None
            for _redirect_hop in range(_MAX_REDIRECTS + 1):
                with client.stream(
                    "GET",
                    current_url,
                    params=current_params,
                    headers=headers,
                    timeout=(
                        resolved_timeout
                        if resolved_timeout is not None
                        else httpx.USE_CLIENT_DEFAULT
                    ),
                ) as response:
                    status = response.status_code
                    if status in _REDIRECT_STATUS_CODES:
                        location = response.headers.get("location")
                        if not location:
                            raise HttpFetchError(
                                f"HTTP {status} redirect missing Location header for "
                                f"{redact_url_secrets(current_url)}"
                            )
                        next_url = urljoin(current_url, location)
                        validate_https_url(next_url, allowed_hosts)
                        current_url = next_url
                        current_params = None
                        continue

                    if status in _RETRYABLE_STATUS_CODES:
                        if attempt < max_retries:
                            retry_delay = backoff_seconds * (2**attempt)
                            break
                        raise HttpFetchError(
                            f"HTTP {status} for {redact_url_secrets(str(response.url))}"
                        )

                    if status >= 400:
                        raise HttpFetchError(
                            f"HTTP {status} for {redact_url_secrets(str(response.url))}"
                        )

                    return _read_bounded_response(response, max_bytes=max_bytes)
            else:
                raise HttpFetchError(
                    f"Exceeded maximum redirects ({_MAX_REDIRECTS}) for {redact_url_secrets(url)}"
                )
            if retry_delay is not None:
                sleeper(retry_delay)
                continue
        except httpx.TransportError as exc:
            last_error = HttpFetchError(redact_url_secrets(str(exc)))
            if attempt < max_retries:
                sleeper(backoff_seconds * (2**attempt))
                continue
            raise last_error from None
        except (httpx.DecodingError, httpx.StreamError) as exc:
            raise HttpFetchError(redact_url_secrets(str(exc))) from None
        except HttpFetchError:
            raise

    assert last_error is not None
    raise last_error


def _post_bytes_with_retry(
    client: httpx.Client,
    url: str,
    *,
    allowed_hosts: frozenset[str],
    form_data: Mapping[str, str] | None = None,
    json_body: object | None = None,
    headers: Mapping[str, str] | None = None,
    timeout: float | httpx.Timeout | None = None,
    max_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
    max_retries: int = DEFAULT_MAX_RETRIES,
    backoff_seconds: float = 0.5,
    sleep_fn: Callable[[float], None] | None = None,
) -> bytes:
    """Shared hardened POST helper with allowlist checking, byte cap, and retries."""
    if max_retries < 0:
        raise ValueError(f"max_retries must be >= 0, got {max_retries!r}")
    if max_bytes <= 0:
        raise ValueError(f"max_bytes must be > 0, got {max_bytes!r}")
    resolved_timeout = _validate_request_timeout(timeout)
    validate_https_url(url, allowed_hosts)
    sleeper = sleep_fn if sleep_fn is not None else time.sleep
    normalized_form = dict(form_data) if form_data is not None else None

    last_error: Exception | None = None
    for attempt in range(max_retries + 1):
        current_url = url
        try:
            retry_delay: float | None = None
            for _redirect_hop in range(_MAX_REDIRECTS + 1):
                if normalized_form is not None:
                    stream_cm = client.stream(
                        "POST",
                        current_url,
                        data=normalized_form,
                        headers=headers,
                        timeout=(
                            resolved_timeout
                            if resolved_timeout is not None
                            else httpx.USE_CLIENT_DEFAULT
                        ),
                    )
                else:
                    stream_cm = client.stream(
                        "POST",
                        current_url,
                        json=json_body,
                        headers=headers,
                        timeout=(
                            resolved_timeout
                            if resolved_timeout is not None
                            else httpx.USE_CLIENT_DEFAULT
                        ),
                    )
                with stream_cm as response:
                    status = response.status_code
                    if status in {307, 308}:
                        location = response.headers.get("location")
                        if not location:
                            raise HttpFetchError(
                                f"HTTP {status} redirect missing Location header for "
                                f"{redact_url_secrets(current_url)}"
                            )
                        next_url = urljoin(current_url, location)
                        validate_https_url(next_url, allowed_hosts)
                        current_url = next_url
                        continue

                    if status in _REDIRECT_STATUS_CODES:
                        raise HttpFetchError(
                            f"HTTP {status} non-POST-preserving redirect for "
                            f"{redact_url_secrets(current_url)}"
                        )

                    if status in _RETRYABLE_STATUS_CODES:
                        if attempt < max_retries:
                            retry_delay = backoff_seconds * (2**attempt)
                            break
                        raise HttpFetchError(
                            f"HTTP {status} for {redact_url_secrets(str(response.url))}"
                        )

                    if status >= 400:
                        raise HttpFetchError(
                            f"HTTP {status} for {redact_url_secrets(str(response.url))}"
                        )

                    return _read_bounded_response(response, max_bytes=max_bytes)
            else:
                raise HttpFetchError(
                    f"Exceeded maximum redirects ({_MAX_REDIRECTS}) for {redact_url_secrets(url)}"
                )
            if retry_delay is not None:
                sleeper(retry_delay)
                continue
        except httpx.TransportError as exc:
            last_error = HttpFetchError(redact_url_secrets(str(exc)))
            if attempt < max_retries:
                sleeper(backoff_seconds * (2**attempt))
                continue
            raise last_error from None
        except (httpx.DecodingError, httpx.StreamError) as exc:
            raise HttpFetchError(redact_url_secrets(str(exc))) from None
        except HttpFetchError:
            raise

    assert last_error is not None
    raise last_error


def post_form_bytes_with_retry(
    client: httpx.Client,
    url: str,
    *,
    allowed_hosts: frozenset[str],
    data: Mapping[str, str],
    headers: Mapping[str, str] | None = None,
    timeout: float | httpx.Timeout | None = None,
    max_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
    max_retries: int = DEFAULT_MAX_RETRIES,
    backoff_seconds: float = 0.5,
    sleep_fn: Callable[[float], None] | None = None,
) -> bytes:
    """Perform a hardened form-encoded POST with allowlist checking, byte cap, and retries."""
    return _post_bytes_with_retry(
        client,
        url,
        allowed_hosts=allowed_hosts,
        form_data=data,
        headers=headers,
        timeout=timeout,
        max_bytes=max_bytes,
        max_retries=max_retries,
        backoff_seconds=backoff_seconds,
        sleep_fn=sleep_fn,
    )


def post_json_bytes_with_retry(
    client: httpx.Client,
    url: str,
    *,
    allowed_hosts: frozenset[str],
    json_body: object,
    headers: Mapping[str, str] | None = None,
    timeout: float | httpx.Timeout | None = None,
    max_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
    max_retries: int = DEFAULT_MAX_RETRIES,
    backoff_seconds: float = 0.5,
    sleep_fn: Callable[[float], None] | None = None,
) -> bytes:
    """Perform a hardened JSON POST with allowlist checking, byte cap, and retries."""
    return _post_bytes_with_retry(
        client,
        url,
        allowed_hosts=allowed_hosts,
        json_body=json_body,
        headers=headers,
        timeout=timeout,
        max_bytes=max_bytes,
        max_retries=max_retries,
        backoff_seconds=backoff_seconds,
        sleep_fn=sleep_fn,
    )


def parse_xml_safe(
    raw: bytes,
    *,
    encoding: str = "utf-8",
    max_bytes: int = DEFAULT_MAX_XML_BYTES,
) -> ET.Element:
    """Safely parse untrusted XML enforcing a byte cap and rejecting DOCTYPE/ENTITY (T-03-02)."""
    if len(raw) > max_bytes:
        raise ValueError(f"XML payload size {len(raw)} exceeds max_bytes ({max_bytes})")
    text = raw.decode(encoding).removeprefix("\ufeff")
    if _XML_FORBIDDEN_DECL_RE.search(text):
        raise ValueError("XML payload contains forbidden DOCTYPE or ENTITY declaration")
    cleaned = _XML_PROLOG_RE.sub("", text, count=1)
    return ET.fromstring(cleaned)
