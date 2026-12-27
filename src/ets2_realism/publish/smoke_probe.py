"""Pure-stdlib read-only Steam Web API Workshop smoke probe leaf."""

from __future__ import annotations

import http.client
import json
import math
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Final, Literal, Protocol, cast

from pydantic import BaseModel, ConfigDict, Field, model_validator

DEFAULT_SMOKE_PROBE_BACKOFF_SECONDS: Final[tuple[float, ...]] = (3.0, 6.0, 12.0, 24.0)
DEFAULT_SMOKE_PROBE_CLOCK_SKEW_SECONDS: Final[int] = 120
DEFAULT_SMOKE_PROBE_MAX_ATTEMPTS: Final[int] = 5
DEFAULT_SMOKE_PROBE_TIMEOUT_SECONDS: Final[float] = 10.0
MAX_SMOKE_PROBE_DETAIL_LEN: Final[int] = 200
MAX_SMOKE_PROBE_RESPONSE_BYTES: Final[int] = 256 * 1024
STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL: Final[str] = (
    "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/"
)

_ALLOWED_HOST: Final[str] = "api.steampowered.com"
_ALLOWED_PATH: Final[str] = "/ISteamRemoteStorage/GetPublishedFileDetails/v1/"
_READ_CHUNK_BYTES: Final[int] = 64 * 1024
_USER_AGENT: Final[str] = "ets2-country-realism-smoke-probe"

SmokeProbeStatus = Literal[
    "verified",
    "stale_timestamp",
    "inaccessible_or_private",
    "baseline_unavailable",
    "api_error",
    "skipped",
]

__all__ = [
    "DEFAULT_SMOKE_PROBE_BACKOFF_SECONDS",
    "DEFAULT_SMOKE_PROBE_CLOCK_SKEW_SECONDS",
    "DEFAULT_SMOKE_PROBE_MAX_ATTEMPTS",
    "DEFAULT_SMOKE_PROBE_TIMEOUT_SECONDS",
    "MAX_SMOKE_PROBE_DETAIL_LEN",
    "MAX_SMOKE_PROBE_RESPONSE_BYTES",
    "STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL",
    "SmokeProbeResult",
    "SmokeProbeStatus",
    "SteamWebApiPostTransport",
    "SteamWebApiResponse",
    "query_published_file_details",
    "render_smoke_probe_result_text",
    "run_post_upload_smoke_probe",
    "serialize_smoke_probe_result_bytes",
]


@dataclass(frozen=True, slots=True)
class SteamWebApiResponse:
    """Minimal immutable HTTP response returned by a Steam Web API transport."""

    status_code: int
    headers: Mapping[str, str]
    body: bytes


class SteamWebApiPostTransport(Protocol):
    """Injectable HTTPS POST transport callable for deterministic offline tests."""

    def __call__(
        self,
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
        /,
    ) -> SteamWebApiResponse: ...


class SmokeProbeResult(BaseModel):
    """Sanitized, allowlisted outcome of a read-only Steam Web API smoke probe."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    publishedfileid: int = Field(gt=0)
    status: SmokeProbeStatus
    verified: bool
    strict: bool = False
    pre_time_updated: int | None = Field(default=None, ge=0)
    post_time_updated: int | None = Field(default=None, ge=0)
    attempts: int = Field(ge=0)
    http_status: int | None = Field(default=None, ge=100, le=599)
    steam_result: int | None = None
    detail: str | None = Field(default=None, max_length=MAX_SMOKE_PROBE_DETAIL_LEN)

    @model_validator(mode="after")
    def _validate_verified_matches_status(self) -> SmokeProbeResult:
        expected_verified = self.status == "verified"
        if self.verified != expected_verified:
            raise ValueError(
                f"SmokeProbeResult.verified={self.verified!r} is inconsistent with "
                f"status={self.status!r}"
            )
        return self


class _RedirectBlockedError(ValueError):
    """Raised when an HTTP 3xx redirect is blocked by smoke-probe policy."""

    def __init__(self, status_code: int) -> None:
        self.status_code = status_code
        super().__init__(f"HTTP {status_code} redirect rejected by smoke probe policy")


class _ResponseTooLargeError(ValueError):
    """Raised when a Steam Web API response exceeds MAX_SMOKE_PROBE_RESPONSE_BYTES."""


class _ReadableBinaryStream(Protocol):
    """Minimal structural protocol accepted by ``_read_bounded_http_body()``."""

    def read(self, size: int = ..., /) -> bytes: ...


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject all HTTP 3xx redirects without following Location headers."""

    def redirect_request(  # type: ignore[override]
        self,
        req: urllib.request.Request,
        fp: object,
        code: int,
        msg: str,
        headers: Mapping[str, str],
        newurl: str,
    ) -> urllib.request.Request | None:
        _ = (req, fp, msg, headers, newurl)
        raise _RedirectBlockedError(code)

    def http_error_301(  # type: ignore[override]
        self,
        req: urllib.request.Request,
        fp: object,
        code: int,
        msg: str,
        headers: Mapping[str, str],
    ) -> object:
        _ = (req, fp, msg, headers)
        raise _RedirectBlockedError(code)

    def http_error_302(  # type: ignore[override]
        self,
        req: urllib.request.Request,
        fp: object,
        code: int,
        msg: str,
        headers: Mapping[str, str],
    ) -> object:
        _ = (req, fp, msg, headers)
        raise _RedirectBlockedError(code)

    def http_error_303(  # type: ignore[override]
        self,
        req: urllib.request.Request,
        fp: object,
        code: int,
        msg: str,
        headers: Mapping[str, str],
    ) -> object:
        _ = (req, fp, msg, headers)
        raise _RedirectBlockedError(code)

    def http_error_307(  # type: ignore[override]
        self,
        req: urllib.request.Request,
        fp: object,
        code: int,
        msg: str,
        headers: Mapping[str, str],
    ) -> object:
        _ = (req, fp, msg, headers)
        raise _RedirectBlockedError(code)

    def http_error_308(  # type: ignore[override]
        self,
        req: urllib.request.Request,
        fp: object,
        code: int,
        msg: str,
        headers: Mapping[str, str],
    ) -> object:
        _ = (req, fp, msg, headers)
        raise _RedirectBlockedError(code)


@dataclass(frozen=True, slots=True)
class _ParsedFileDetails:
    outcome: Literal["ok", "inaccessible_or_private", "api_error"]
    steam_result: int | None
    time_updated: int | None
    detail: str | None


@dataclass(frozen=True, slots=True)
class _SingleAttemptOutcome:
    kind: Literal["ok", "inaccessible_or_private", "retryable_error", "fatal_error"]
    http_status: int | None
    steam_result: int | None
    time_updated: int | None
    retry_after_seconds: float | None
    detail: str | None


def _validate_positive_int(value: int, *, name: str) -> int:
    if isinstance(value, bool) or value <= 0:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")
    return value


def _validate_non_negative_int(value: int, *, name: str) -> int:
    if isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer, got {value!r}")
    return value


def _validate_optional_non_negative_int(value: int | None, *, name: str) -> int | None:
    if value is None:
        return None
    return _validate_non_negative_int(value, name=name)


def _validate_backoff_seconds(backoff_seconds: Sequence[float]) -> tuple[float, ...]:
    validated: list[float] = []
    for raw in backoff_seconds:
        if isinstance(raw, bool):
            raise ValueError(f"backoff_seconds entries must be finite floats >= 0, got {raw!r}")
        numeric = float(raw)
        if not math.isfinite(numeric) or numeric < 0.0:
            raise ValueError(f"backoff_seconds entries must be finite floats >= 0, got {raw!r}")
        validated.append(numeric)
    return tuple(validated)


def _parse_retry_after_seconds(headers: Mapping[str, str]) -> float | None:
    raw_value = _lookup_header_ci(headers, "Retry-After")
    if raw_value is None:
        return None
    stripped = raw_value.strip()
    if not stripped:
        return None
    try:
        numeric = float(stripped)
    except ValueError:
        return None
    if not math.isfinite(numeric) or numeric < 0.0:
        return None
    return numeric


def _validate_timeout_seconds(value: float) -> float:
    if isinstance(value, bool):
        raise ValueError(f"timeout_seconds must be a positive finite float, got {value!r}")
    numeric = float(value)
    if not math.isfinite(numeric) or numeric <= 0.0:
        raise ValueError(f"timeout_seconds must be a positive finite float, got {value!r}")
    return numeric


def _validate_endpoint_url(endpoint_url: str) -> str:
    if not endpoint_url or any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in endpoint_url):
        raise ValueError(
            f"endpoint_url does not match allowlist {STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL!r}"
        )
    parsed = urllib.parse.urlsplit(endpoint_url)
    if (
        parsed.scheme != "https"
        or parsed.netloc.lower() != _ALLOWED_HOST
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port is not None
        or parsed.path != _ALLOWED_PATH
        or parsed.query != ""
        or parsed.fragment != ""
        or "?" in endpoint_url
        or "#" in endpoint_url
    ):
        raise ValueError(
            f"endpoint_url does not match allowlist {STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL!r}"
        )
    return STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL


def _sanitize_probe_detail(message: str) -> str:
    cleaned = "".join(ch if ord(ch) >= 32 and ord(ch) != 127 else " " for ch in message)
    collapsed = " ".join(cleaned.split())
    if len(collapsed) > MAX_SMOKE_PROBE_DETAIL_LEN:
        return collapsed[:MAX_SMOKE_PROBE_DETAIL_LEN].rstrip()
    return collapsed


def _read_bounded_http_body(
    stream: _ReadableBinaryStream,
    *,
    max_bytes: int = MAX_SMOKE_PROBE_RESPONSE_BYTES,
) -> bytes:
    """Read an HTTP response stream in 64 KiB chunks capped at ``max_bytes``."""
    chunks: list[bytes] = []
    total = 0
    while True:
        read_size = min(_READ_CHUNK_BYTES, (max_bytes - total) + 1)
        chunk = stream.read(read_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise _ResponseTooLargeError(
                f"Steam Web API response exceeded {max_bytes} byte safety limit"
            )
        chunks.append(chunk)
    return b"".join(chunks)


def _lookup_header_ci(headers: Mapping[str, str], target_name: str) -> str | None:
    needle = target_name.lower()
    for key, value in headers.items():
        if key.lower() == needle:
            return value
    return None


def _default_steam_web_api_post(
    url: str,
    body: bytes,
    headers: Mapping[str, str],
    timeout_seconds: float,
) -> SteamWebApiResponse:
    """Execute an unauthenticated, no-redirect, bounded stdlib HTTPS POST."""
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ssl.create_default_context()),
        _NoRedirectHandler(),
    )
    request = urllib.request.Request(
        url,
        data=body,
        headers=dict(headers),
        method="POST",
    )
    try:
        response_obj = opener.open(request, timeout=timeout_seconds)
    except urllib.error.HTTPError as exc:
        status_code = int(exc.code)
        raw_err_headers: object = getattr(exc, "headers", None)
        resp_headers: dict[str, str] = (
            {str(k): str(v) for k, v in cast(Mapping[object, object], raw_err_headers).items()}
            if raw_err_headers is not None and hasattr(raw_err_headers, "items")
            else {}
        )
        exc.close()
        return SteamWebApiResponse(status_code=status_code, headers=resp_headers, body=b"")

    with response_obj as resp:
        status_raw: object = getattr(resp, "status", 200)
        status_code = int(status_raw) if isinstance(status_raw, int) else 200
        raw_headers = getattr(resp, "headers", None)
        resp_headers = (
            {str(k): str(v) for k, v in raw_headers.items()}
            if raw_headers is not None and hasattr(raw_headers, "items")
            else {}
        )
        content_length_raw = _lookup_header_ci(resp_headers, "Content-Length")
        if content_length_raw is not None:
            stripped_len = content_length_raw.strip()
            if (
                stripped_len.isascii()
                and stripped_len.isdigit()
                and int(stripped_len) > MAX_SMOKE_PROBE_RESPONSE_BYTES
            ):
                raise _ResponseTooLargeError(
                    "Steam Web API Content-Length exceeded "
                    f"{MAX_SMOKE_PROBE_RESPONSE_BYTES} byte safety limit"
                )
        payload = _read_bounded_http_body(
            cast(_ReadableBinaryStream, resp),
            max_bytes=MAX_SMOKE_PROBE_RESPONSE_BYTES,
        )
        return SteamWebApiResponse(status_code=status_code, headers=resp_headers, body=payload)


def _build_request_payload(publishedfileid: int) -> tuple[bytes, dict[str, str]]:
    body = f"itemcount=1&publishedfileids[0]={publishedfileid}".encode("ascii")
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
        "User-Agent": _USER_AGENT,
    }
    return body, headers


def _parse_published_file_details_response(
    body: bytes,
    *,
    publishedfileid: int,
) -> _ParsedFileDetails:
    if len(body) > MAX_SMOKE_PROBE_RESPONSE_BYTES:
        return _ParsedFileDetails(
            outcome="api_error",
            steam_result=None,
            time_updated=None,
            detail=_sanitize_probe_detail(
                f"Steam Web API response exceeded {MAX_SMOKE_PROBE_RESPONSE_BYTES} "
                "byte safety limit"
            ),
        )
    if not body.strip():
        return _ParsedFileDetails(
            outcome="api_error",
            steam_result=None,
            time_updated=None,
            detail="Empty response body from Steam Web API",
        )
    try:
        decoded: object = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return _ParsedFileDetails(
            outcome="api_error",
            steam_result=None,
            time_updated=None,
            detail="Malformed JSON response from Steam Web API",
        )

    if not isinstance(decoded, dict):
        return _ParsedFileDetails(
            outcome="api_error",
            steam_result=None,
            time_updated=None,
            detail="Unexpected non-object JSON payload from Steam Web API",
        )

    decoded_dict = cast(dict[str, object], decoded)
    response_obj = decoded_dict.get("response")
    if not isinstance(response_obj, dict):
        return _ParsedFileDetails(
            outcome="api_error",
            steam_result=None,
            time_updated=None,
            detail="Missing 'response' object in Steam Web API payload",
        )

    response_dict = cast(dict[str, object], response_obj)
    details_obj = response_dict.get("publishedfiledetails")
    if not isinstance(details_obj, list) or not details_obj:
        return _ParsedFileDetails(
            outcome="api_error",
            steam_result=None,
            time_updated=None,
            detail="Missing or empty 'publishedfiledetails' list in Steam Web API payload",
        )

    target_id_str = str(publishedfileid)
    matched_entry: dict[str, object] | None = None
    for raw_item in cast(list[object], details_obj):
        if not isinstance(raw_item, dict):
            continue
        item_dict = cast(dict[str, object], raw_item)
        raw_id = item_dict.get("publishedfileid")
        if isinstance(raw_id, bool) or not isinstance(raw_id, (str, int)):
            continue
        if str(raw_id) == target_id_str:
            matched_entry = item_dict
            break

    if matched_entry is None:
        return _ParsedFileDetails(
            outcome="api_error",
            steam_result=None,
            time_updated=None,
            detail=_sanitize_probe_detail(
                f"Steam Web API response did not include publishedfileid={publishedfileid}"
            ),
        )

    raw_result = matched_entry.get("result")
    steam_result: int | None = (
        raw_result if isinstance(raw_result, int) and not isinstance(raw_result, bool) else None
    )

    raw_time_updated = matched_entry.get("time_updated")
    time_updated: int | None = (
        raw_time_updated
        if isinstance(raw_time_updated, int)
        and not isinstance(raw_time_updated, bool)
        and raw_time_updated > 0
        else None
    )

    if steam_result == 9:
        return _ParsedFileDetails(
            outcome="inaccessible_or_private",
            steam_result=9,
            time_updated=None,
            detail="Steam Web API returned result=9 (item hidden, private, or not found)",
        )
    if steam_result != 1:
        return _ParsedFileDetails(
            outcome="api_error",
            steam_result=steam_result,
            time_updated=None,
            detail=_sanitize_probe_detail(
                f"Steam Web API returned unexpected item result={steam_result}"
            ),
        )
    if time_updated is None:
        return _ParsedFileDetails(
            outcome="inaccessible_or_private",
            steam_result=1,
            time_updated=None,
            detail="Steam Web API item response missing valid positive time_updated",
        )

    return _ParsedFileDetails(
        outcome="ok",
        steam_result=1,
        time_updated=time_updated,
        detail=None,
    )


def _normalize_http_status(code: int | None) -> int | None:
    if code is None or isinstance(code, bool):
        return None
    return code if 100 <= code <= 599 else None


def _execute_single_probe_attempt(
    *,
    publishedfileid: int,
    endpoint_url: str,
    req_body: bytes,
    req_headers: Mapping[str, str],
    timeout_seconds: float,
    post_fn: SteamWebApiPostTransport,
) -> _SingleAttemptOutcome:
    try:
        response = post_fn(endpoint_url, req_body, req_headers, timeout_seconds)
    except _RedirectBlockedError as exc:
        return _SingleAttemptOutcome(
            kind="fatal_error",
            http_status=_normalize_http_status(exc.status_code),
            steam_result=None,
            time_updated=None,
            retry_after_seconds=None,
            detail=_sanitize_probe_detail(str(exc)),
        )
    except _ResponseTooLargeError as exc:
        return _SingleAttemptOutcome(
            kind="fatal_error",
            http_status=None,
            steam_result=None,
            time_updated=None,
            retry_after_seconds=None,
            detail=_sanitize_probe_detail(str(exc)),
        )
    except (TimeoutError, urllib.error.URLError, http.client.HTTPException, OSError) as exc:
        return _SingleAttemptOutcome(
            kind="retryable_error",
            http_status=None,
            steam_result=None,
            time_updated=None,
            retry_after_seconds=None,
            detail=_sanitize_probe_detail(
                f"Network error querying Steam Web API: {type(exc).__name__}"
            ),
        )

    status_code = response.status_code
    norm_status = _normalize_http_status(status_code)
    if 300 <= status_code <= 399:
        return _SingleAttemptOutcome(
            kind="fatal_error",
            http_status=norm_status,
            steam_result=None,
            time_updated=None,
            retry_after_seconds=None,
            detail=f"HTTP {status_code} redirect rejected by smoke probe policy",
        )
    if status_code == 429 or 500 <= status_code <= 599:
        retry_after = (
            _parse_retry_after_seconds(response.headers) if status_code in (429, 503) else None
        )
        return _SingleAttemptOutcome(
            kind="retryable_error",
            http_status=norm_status,
            steam_result=None,
            time_updated=None,
            retry_after_seconds=retry_after,
            detail=f"HTTP {status_code} from Steam Web API",
        )
    if status_code != 200:
        return _SingleAttemptOutcome(
            kind="fatal_error",
            http_status=norm_status,
            steam_result=None,
            time_updated=None,
            retry_after_seconds=None,
            detail=f"HTTP {status_code} from Steam Web API",
        )

    parsed = _parse_published_file_details_response(response.body, publishedfileid=publishedfileid)
    if parsed.outcome == "ok":
        return _SingleAttemptOutcome(
            kind="ok",
            http_status=200,
            steam_result=parsed.steam_result,
            time_updated=parsed.time_updated,
            retry_after_seconds=None,
            detail=None,
        )
    if parsed.outcome == "inaccessible_or_private":
        return _SingleAttemptOutcome(
            kind="inaccessible_or_private",
            http_status=200,
            steam_result=parsed.steam_result,
            time_updated=None,
            retry_after_seconds=None,
            detail=parsed.detail,
        )
    return _SingleAttemptOutcome(
        kind="fatal_error",
        http_status=200,
        steam_result=parsed.steam_result,
        time_updated=None,
        retry_after_seconds=None,
        detail=parsed.detail,
    )


def query_published_file_details(
    publishedfileid: int,
    *,
    timeout_seconds: float = DEFAULT_SMOKE_PROBE_TIMEOUT_SECONDS,
    endpoint_url: str = STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL,
    transport: SteamWebApiPostTransport | None = None,
) -> SmokeProbeResult:
    """Perform a single read-only Steam Web API lookup for ``publishedfileid``."""
    valid_id = _validate_positive_int(publishedfileid, name="publishedfileid")
    valid_timeout = _validate_timeout_seconds(timeout_seconds)
    valid_url = _validate_endpoint_url(endpoint_url)
    post_fn = _default_steam_web_api_post if transport is None else transport
    req_body, req_headers = _build_request_payload(valid_id)

    outcome = _execute_single_probe_attempt(
        publishedfileid=valid_id,
        endpoint_url=valid_url,
        req_body=req_body,
        req_headers=req_headers,
        timeout_seconds=valid_timeout,
        post_fn=post_fn,
    )
    if outcome.kind == "ok":
        return SmokeProbeResult(
            publishedfileid=valid_id,
            status="verified",
            verified=True,
            attempts=1,
            http_status=outcome.http_status,
            steam_result=outcome.steam_result,
            post_time_updated=outcome.time_updated,
            detail=None,
        )
    if outcome.kind == "inaccessible_or_private":
        return SmokeProbeResult(
            publishedfileid=valid_id,
            status="inaccessible_or_private",
            verified=False,
            attempts=1,
            http_status=outcome.http_status,
            steam_result=outcome.steam_result,
            detail=outcome.detail,
        )
    return SmokeProbeResult(
        publishedfileid=valid_id,
        status="api_error",
        verified=False,
        attempts=1,
        http_status=outcome.http_status,
        steam_result=outcome.steam_result,
        detail=outcome.detail,
    )


def run_post_upload_smoke_probe(
    publishedfileid: int,
    *,
    pre_time_updated: int | None = None,
    upload_started_epoch: int | None = None,
    strict: bool = False,
    max_attempts: int = DEFAULT_SMOKE_PROBE_MAX_ATTEMPTS,
    backoff_seconds: Sequence[float] = DEFAULT_SMOKE_PROBE_BACKOFF_SECONDS,
    timeout_seconds: float = DEFAULT_SMOKE_PROBE_TIMEOUT_SECONDS,
    clock_skew_tolerance_seconds: int = DEFAULT_SMOKE_PROBE_CLOCK_SKEW_SECONDS,
    endpoint_url: str = STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL,
    transport: SteamWebApiPostTransport | None = None,
    clock: Callable[[], float] = time.time,
    sleeper: Callable[[float], None] = time.sleep,
) -> SmokeProbeResult:
    """Poll Steam Web API with bounded backoff to confirm live ``time_updated`` advanced."""
    valid_id = _validate_positive_int(publishedfileid, name="publishedfileid")
    valid_pre = _validate_optional_non_negative_int(pre_time_updated, name="pre_time_updated")
    valid_start_arg = _validate_optional_non_negative_int(
        upload_started_epoch,
        name="upload_started_epoch",
    )
    valid_max_attempts = _validate_positive_int(max_attempts, name="max_attempts")
    valid_backoffs = _validate_backoff_seconds(backoff_seconds)
    valid_timeout = _validate_timeout_seconds(timeout_seconds)
    valid_skew = _validate_non_negative_int(
        clock_skew_tolerance_seconds,
        name="clock_skew_tolerance_seconds",
    )
    valid_url = _validate_endpoint_url(endpoint_url)

    effective_start: int | None = None
    if valid_pre is None:
        effective_start = valid_start_arg if valid_start_arg is not None else int(clock())

    retry_gaps = valid_max_attempts - 1
    if retry_gaps > 0 and valid_backoffs:
        scheduled_delays = [
            valid_backoffs[idx] if idx < len(valid_backoffs) else valid_backoffs[-1]
            for idx in range(retry_gaps)
        ]
    else:
        scheduled_delays = [0.0] * retry_gaps
    remaining_budget = sum(scheduled_delays)

    post_fn = _default_steam_web_api_post if transport is None else transport
    req_body, req_headers = _build_request_payload(valid_id)

    last_status: SmokeProbeStatus = "api_error"
    last_http_status: int | None = None
    last_steam_result: int | None = None
    last_post_time_updated: int | None = None
    last_detail: str | None = None

    for attempt in range(1, valid_max_attempts + 1):
        outcome = _execute_single_probe_attempt(
            publishedfileid=valid_id,
            endpoint_url=valid_url,
            req_body=req_body,
            req_headers=req_headers,
            timeout_seconds=valid_timeout,
            post_fn=post_fn,
        )

        if outcome.kind == "fatal_error":
            return SmokeProbeResult(
                publishedfileid=valid_id,
                status="api_error",
                verified=False,
                strict=strict,
                pre_time_updated=valid_pre,
                post_time_updated=None,
                attempts=attempt,
                http_status=outcome.http_status,
                steam_result=outcome.steam_result,
                detail=outcome.detail,
            )

        if outcome.kind == "inaccessible_or_private":
            return SmokeProbeResult(
                publishedfileid=valid_id,
                status="inaccessible_or_private",
                verified=False,
                strict=strict,
                pre_time_updated=valid_pre,
                post_time_updated=None,
                attempts=attempt,
                http_status=outcome.http_status,
                steam_result=outcome.steam_result,
                detail=outcome.detail,
            )

        if outcome.kind == "ok":
            post_ts = outcome.time_updated
            last_http_status = outcome.http_status
            last_steam_result = outcome.steam_result
            last_post_time_updated = post_ts

            if valid_pre is not None:
                if post_ts is not None and post_ts > valid_pre:
                    return SmokeProbeResult(
                        publishedfileid=valid_id,
                        status="verified",
                        verified=True,
                        strict=strict,
                        pre_time_updated=valid_pre,
                        post_time_updated=post_ts,
                        attempts=attempt,
                        http_status=outcome.http_status,
                        steam_result=outcome.steam_result,
                        detail=None,
                    )
                last_status = "stale_timestamp"
                last_detail = _sanitize_probe_detail(
                    f"Steam Web API time_updated={post_ts} did not advance past "
                    f"pre-upload baseline {valid_pre}"
                )
            else:
                assert effective_start is not None
                min_expected = effective_start - valid_skew
                if post_ts is not None and post_ts >= min_expected:
                    return SmokeProbeResult(
                        publishedfileid=valid_id,
                        status="verified",
                        verified=True,
                        strict=strict,
                        pre_time_updated=None,
                        post_time_updated=post_ts,
                        attempts=attempt,
                        http_status=outcome.http_status,
                        steam_result=outcome.steam_result,
                        detail=None,
                    )
                last_status = "baseline_unavailable"
                last_detail = _sanitize_probe_detail(
                    f"Pre-upload baseline unavailable and time_updated={post_ts} "
                    f"precedes upload window ({min_expected})"
                )
        else:
            last_status = "api_error"
            last_http_status = outcome.http_status
            last_steam_result = outcome.steam_result
            last_post_time_updated = None
            last_detail = outcome.detail

        if attempt < valid_max_attempts:
            scheduled = scheduled_delays[attempt - 1]
            desired = (
                scheduled
                if outcome.retry_after_seconds is None
                else max(scheduled, outcome.retry_after_seconds)
            )
            delay = min(desired, remaining_budget)
            if delay > 0.0:
                remaining_budget = max(0.0, remaining_budget - delay)
                sleeper(delay)

    return SmokeProbeResult(
        publishedfileid=valid_id,
        status=last_status,
        verified=False,
        strict=strict,
        pre_time_updated=valid_pre,
        post_time_updated=last_post_time_updated,
        attempts=valid_max_attempts,
        http_status=last_http_status,
        steam_result=last_steam_result,
        detail=last_detail,
    )


def serialize_smoke_probe_result_bytes(result: SmokeProbeResult) -> bytes:
    """Serialize ``SmokeProbeResult`` to canonical UTF-8 no-BOM LF sorted JSON bytes."""
    payload: object = result.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")


def render_smoke_probe_result_text(result: SmokeProbeResult) -> str:
    """Render a deterministic LF-terminated human-readable summary of ``SmokeProbeResult``."""
    pre_text = str(result.pre_time_updated) if result.pre_time_updated is not None else "none"
    post_text = str(result.post_time_updated) if result.post_time_updated is not None else "none"
    lines: list[str] = [
        f"Steam Workshop smoke probe: {result.status} (verified={str(result.verified).lower()})",
        (
            f"Item: {result.publishedfileid} | Attempts: {result.attempts} | "
            f"Strict: {str(result.strict).lower()}"
        ),
        f"Timestamps: pre={pre_text} -> post={post_text}",
    ]
    if result.http_status is not None or result.steam_result is not None:
        http_part = str(result.http_status) if result.http_status is not None else "none"
        steam_part = str(result.steam_result) if result.steam_result is not None else "none"
        lines.append(f"HTTP status: {http_part} | Steam result: {steam_part}")
    if result.detail is not None:
        lines.append(f"Detail: {result.detail}")
    return "\n".join(lines) + "\n"
