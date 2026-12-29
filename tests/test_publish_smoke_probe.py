"""Offline unit, security, retry, boundary, and AST purity tests for publish/smoke_probe.py."""

from __future__ import annotations

import ast
import http.client
import io
import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_ITEM_ID = 3677355841


def _make_details_body(details: list[dict[str, Any]], *, top_result: int = 1) -> bytes:
    payload = {
        "response": {
            "result": top_result,
            "resultcount": len(details),
            "publishedfiledetails": details,
        }
    }
    return json.dumps(payload).encode("utf-8")


# ---------------------------------------------------------------------------
# Task 1 (Tracer): Pure stdlib leaf, DTO, transport hardening, formatters, AST
# ---------------------------------------------------------------------------


def test_smoke_probe_tracer_one_shot_happy_path_and_formatters() -> None:
    """End-to-end tracer: one-shot lookup -> SmokeProbeResult -> canonical JSON & text."""
    from ets2_realism.publish.smoke_probe import (
        STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL,
        SmokeProbeResult,
        SteamWebApiResponse,
        query_published_file_details,
        render_smoke_probe_result_text,
        serialize_smoke_probe_result_bytes,
    )

    captured: list[tuple[str, bytes, dict[str, str], float]] = []

    def fake_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        captured.append((url, body, dict(headers), timeout_seconds))
        return SteamWebApiResponse(
            status_code=200,
            headers={"Content-Type": "application/json"},
            body=_make_details_body(
                [
                    {
                        "publishedfileid": str(SAMPLE_ITEM_ID),
                        "result": 1,
                        "time_updated": 1770000100,
                    }
                ]
            ),
        )

    result = query_published_file_details(
        SAMPLE_ITEM_ID,
        timeout_seconds=7.5,
        transport=fake_transport,
    )

    assert len(captured) == 1
    req_url, req_body, req_headers, req_timeout = captured[0]
    assert req_url == STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL
    assert req_body == f"itemcount=1&publishedfileids[0]={SAMPLE_ITEM_ID}".encode("ascii")
    assert urllib.parse.parse_qs(req_body.decode("ascii")) == {
        "itemcount": ["1"],
        "publishedfileids[0]": [str(SAMPLE_ITEM_ID)],
    }
    lower_headers = {k.lower(): v for k, v in req_headers.items()}
    assert lower_headers["content-type"] == "application/x-www-form-urlencoded"
    assert lower_headers["accept"] == "application/json"
    assert "authorization" not in lower_headers
    assert "cookie" not in lower_headers
    assert b"key=" not in req_body.lower()
    assert req_timeout == 7.5

    assert result == SmokeProbeResult(
        publishedfileid=SAMPLE_ITEM_ID,
        status="verified",
        verified=True,
        strict=False,
        pre_time_updated=None,
        post_time_updated=1770000100,
        attempts=1,
        http_status=200,
        steam_result=1,
        detail=result.detail,
    )

    raw_json = serialize_smoke_probe_result_bytes(result)
    assert not raw_json.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw_json
    assert raw_json.endswith(b"\n")
    decoded_text = raw_json.decode("utf-8")
    parsed = json.loads(decoded_text)
    assert list(parsed.keys()) == sorted(parsed.keys())
    assert SmokeProbeResult.model_validate_json(raw_json) == result

    rendered = render_smoke_probe_result_text(result)
    assert "\r" not in rendered
    assert rendered.endswith("\n")
    assert str(SAMPLE_ITEM_ID) in rendered
    assert "verified" in rendered
    assert "1770000100" in rendered


def test_render_smoke_probe_result_text_sanitizes_control_chars_in_detail() -> None:
    """IN-01: Deserialized SmokeProbeResult.detail with CR/LF/controls stays single-line LF."""
    from ets2_realism.publish.smoke_probe import SmokeProbeResult, render_smoke_probe_result_text

    deserialized = SmokeProbeResult.model_validate_json(
        json.dumps(
            {
                "publishedfileid": SAMPLE_ITEM_ID,
                "status": "api_error",
                "verified": False,
                "attempts": 1,
                "detail": "First line\r\nSecond\tline\x00\x1b\x7fEnd",
            }
        )
    )
    rendered = render_smoke_probe_result_text(deserialized)
    assert "\r" not in rendered
    assert rendered.endswith("\n")
    assert all(ch == "\n" or (ord(ch) >= 32 and ord(ch) != 127) for ch in rendered)
    detail_lines = [line for line in rendered.splitlines() if line.startswith("Detail: ")]
    assert detail_lines == ["Detail: First line Second line End"]

    # Control-only detail omits blank Detail line cleanly
    blank_detail = SmokeProbeResult(
        publishedfileid=SAMPLE_ITEM_ID,
        status="api_error",
        verified=False,
        attempts=1,
        detail="\r\n\t\x00\x7f",
    )
    rendered_blank = render_smoke_probe_result_text(blank_detail)
    assert "\r" not in rendered_blank
    assert "Detail:" not in rendered_blank


def test_smoke_probe_result_dto_strict_validation_and_invariants() -> None:
    """SmokeProbeResult enforces frozen strict schema, verified==status, and <=200 char detail."""
    from ets2_realism.publish.smoke_probe import MAX_SMOKE_PROBE_DETAIL_LEN, SmokeProbeResult

    assert MAX_SMOKE_PROBE_DETAIL_LEN == 200

    valid_verified = SmokeProbeResult(
        publishedfileid=SAMPLE_ITEM_ID,
        status="verified",
        verified=True,
        attempts=1,
        post_time_updated=1770000100,
        http_status=200,
        steam_result=1,
        detail="x" * MAX_SMOKE_PROBE_DETAIL_LEN,
    )
    with pytest.raises(ValidationError):
        valid_verified.verified = False  # type: ignore[misc]

    for non_verified_status in (
        "stale_timestamp",
        "inaccessible_or_private",
        "baseline_unavailable",
        "api_error",
        "skipped",
    ):
        ok_non_verified = SmokeProbeResult(
            publishedfileid=SAMPLE_ITEM_ID,
            status=non_verified_status,
            verified=False,
            attempts=0,
        )
        assert ok_non_verified.status == non_verified_status
        with pytest.raises(ValidationError, match="inconsistent"):
            SmokeProbeResult(
                publishedfileid=SAMPLE_ITEM_ID,
                status=non_verified_status,
                verified=True,
                attempts=1,
            )

    with pytest.raises(ValidationError, match="inconsistent"):
        SmokeProbeResult(
            publishedfileid=SAMPLE_ITEM_ID,
            status="verified",
            verified=False,
            attempts=1,
        )

    with pytest.raises(ValidationError):
        SmokeProbeResult.model_validate(
            {
                "publishedfileid": True,
                "status": "verified",
                "verified": True,
                "attempts": 1,
            }
        )

    with pytest.raises(ValidationError):
        SmokeProbeResult.model_validate(
            {
                "publishedfileid": SAMPLE_ITEM_ID,
                "status": "verified",
                "verified": True,
                "attempts": 1,
                "unexpected_extra": "nope",
            }
        )

    with pytest.raises(ValidationError):
        SmokeProbeResult(
            publishedfileid=SAMPLE_ITEM_ID,
            status="api_error",
            verified=False,
            attempts=1,
            detail="a" * (MAX_SMOKE_PROBE_DETAIL_LEN + 1),
        )


@pytest.mark.parametrize(
    "bad_url",
    [
        "",
        "http://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/",
        "https://evil.example/ISteamRemoteStorage/GetPublishedFileDetails/v1/",
        "https://api.steampowered.com:443/ISteamRemoteStorage/GetPublishedFileDetails/v1/",
        "https://user:pass@api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/",
        "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/?key=secret",
        "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/?",
        "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/#frag",
        "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/#",
        "https://api.steampowered.com/ISteamRemoteStorage/OtherEndpoint/v1/",
        "  https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/",
        "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/\r\n",
        "https://api.steampowered.com/\tISteamRemoteStorage/GetPublishedFileDetails/v1/",
        "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/\x7f",
    ],
)
def test_smoke_probe_rejects_disallowed_endpoint_before_transport(bad_url: str) -> None:
    """Strict endpoint allowlist rejects any non-canonical URL prior to calling transport."""
    from ets2_realism.publish.smoke_probe import SteamWebApiResponse, query_published_file_details

    calls = 0

    def fail_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        nonlocal calls
        calls += 1
        raise AssertionError("Transport must not be invoked for disallowed endpoint")

    with pytest.raises(ValueError, match=r"allowlist|endpoint"):
        query_published_file_details(
            SAMPLE_ITEM_ID,
            endpoint_url=bad_url,
            transport=fail_transport,
        )
    assert calls == 0


def test_smoke_probe_validate_endpoint_returns_canonical_url() -> None:
    """WR-02: Mixed-case allowlisted scheme/host resolves to canonical constant URL."""
    from ets2_realism.publish.smoke_probe import (
        STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL,
        SteamWebApiResponse,
        query_published_file_details,
    )

    seen_urls: list[str] = []

    def capture_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        _ = (body, headers, timeout_seconds)
        seen_urls.append(url)
        return SteamWebApiResponse(
            200,
            {},
            _make_details_body(
                [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1770000100}]
            ),
        )

    res = query_published_file_details(
        SAMPLE_ITEM_ID,
        endpoint_url="HTTPS://API.STEAMPOWERED.COM/ISteamRemoteStorage/GetPublishedFileDetails/v1/",
        transport=capture_transport,
    )
    assert res.verified is True
    assert seen_urls == [STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL]


@pytest.mark.parametrize("status_code", [301, 302, 303, 307, 308])
def test_smoke_probe_no_redirect_handler_blocks_3xx(status_code: int) -> None:
    """_NoRedirectHandler and query_published_file_details both reject HTTP 3xx redirects."""
    from ets2_realism.publish.smoke_probe import (
        STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL,
        SteamWebApiResponse,
        _NoRedirectHandler,  # pyright: ignore[reportPrivateUsage]
        _RedirectBlockedError,  # pyright: ignore[reportPrivateUsage]
        query_published_file_details,
    )

    handler = _NoRedirectHandler()
    req = urllib.request.Request(STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL, method="POST")
    fp_redirect = io.BytesIO(b"")
    with pytest.raises(_RedirectBlockedError) as exc_info:
        handler.redirect_request(
            req,
            fp_redirect,
            status_code,
            "Redirect",
            {"Location": "http://169.254.169.254/latest/meta-data/"},  # type: ignore[arg-type]
            "http://169.254.169.254/latest/meta-data/",
        )
    assert exc_info.value.status_code == status_code
    assert fp_redirect.closed is True

    fp_http_err = io.BytesIO(b"")
    http_error_method = getattr(handler, f"http_error_{status_code}")
    with pytest.raises(_RedirectBlockedError) as err_exc_info:
        http_error_method(
            req,
            fp_http_err,
            status_code,
            "Redirect",
            {"Location": "http://169.254.169.254/latest/meta-data/"},
        )
    assert err_exc_info.value.status_code == status_code
    assert fp_http_err.closed is True

    def transport_3xx(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        return SteamWebApiResponse(
            status_code=status_code,
            headers={"Location": "http://169.254.169.254/latest/meta-data/"},
            body=b"",
        )

    result = query_published_file_details(SAMPLE_ITEM_ID, transport=transport_3xx)
    assert result.status == "api_error"
    assert result.verified is False
    assert result.attempts == 1
    assert result.http_status == status_code
    assert result.detail is not None
    assert "169.254.169.254" not in result.detail


def test_smoke_probe_bounded_response_size_exact_boundary() -> None:
    """Exactly 256 KiB succeeds while 256 KiB + 1 byte fails fast as api_error."""
    from ets2_realism.publish.smoke_probe import (
        MAX_SMOKE_PROBE_RESPONSE_BYTES,
        SteamWebApiResponse,
        _read_bounded_http_body,  # pyright: ignore[reportPrivateUsage]
        _ResponseTooLargeError,  # pyright: ignore[reportPrivateUsage]
        query_published_file_details,
    )

    assert MAX_SMOKE_PROBE_RESPONSE_BYTES == 256 * 1024

    base = _make_details_body(
        [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1770000100}]
    )
    pad_len = MAX_SMOKE_PROBE_RESPONSE_BYTES - len(base)
    assert pad_len > 0
    exact_body = base + (b" " * pad_len)
    assert len(exact_body) == MAX_SMOKE_PROBE_RESPONSE_BYTES

    over_body = exact_body + b" "
    assert len(over_body) == MAX_SMOKE_PROBE_RESPONSE_BYTES + 1

    # Direct bounded chunk reader boundary check
    assert (
        _read_bounded_http_body(io.BytesIO(exact_body), max_bytes=MAX_SMOKE_PROBE_RESPONSE_BYTES)
        == exact_body
    )
    with pytest.raises(_ResponseTooLargeError):
        _read_bounded_http_body(io.BytesIO(over_body), max_bytes=MAX_SMOKE_PROBE_RESPONSE_BYTES)

    # Transport boundary check
    ok_res = query_published_file_details(
        SAMPLE_ITEM_ID,
        transport=lambda u, b, h, t: SteamWebApiResponse(200, {}, exact_body),
    )
    assert ok_res.status == "verified"
    assert ok_res.verified is True
    assert ok_res.post_time_updated == 1770000100

    fail_res = query_published_file_details(
        SAMPLE_ITEM_ID,
        transport=lambda u, b, h, t: SteamWebApiResponse(200, {}, over_body),
    )
    assert fail_res.status == "api_error"
    assert fail_res.verified is False
    assert fail_res.attempts == 1


def test_smoke_probe_default_transport_rejects_oversized_content_length_and_sanitizes_http_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Default stdlib opener enforces Content-Length cap, no-redirect, and strips HTML errors."""
    from ets2_realism.publish import smoke_probe as sp

    class _FakeHeaderMap(dict[str, str]):
        def items(self) -> Any:
            return super().items()

    class _FakeResponse:
        def __init__(self, status: int, headers: dict[str, str], payload: bytes) -> None:
            self.status = status
            self.headers = _FakeHeaderMap(headers)
            self._stream = io.BytesIO(payload)
            self.read_called = False

        def read(self, size: int = -1) -> bytes:
            self.read_called = True
            return self._stream.read(size)

        def __enter__(self) -> _FakeResponse:
            return self

        def __exit__(self, *args: object) -> None:
            self._stream.close()

    oversized_resp = _FakeResponse(
        200,
        {"Content-Length": str(sp.MAX_SMOKE_PROBE_RESPONSE_BYTES + 1)},
        b"should-never-be-read",
    )

    class _OversizedOpener:
        def open(self, req: urllib.request.Request, timeout: float = 0.0) -> _FakeResponse:
            assert req.get_method() == "POST"
            assert req.full_url == sp.STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL
            assert "Authorization" not in req.headers
            assert "Cookie" not in req.headers
            assert timeout == 10.0
            return oversized_resp

    def _build_oversized_opener(*_handlers: object) -> _OversizedOpener:
        return _OversizedOpener()

    monkeypatch.setattr(urllib.request, "build_opener", _build_oversized_opener)
    res_oversized = sp.query_published_file_details(SAMPLE_ITEM_ID)
    assert res_oversized.status == "api_error"
    assert res_oversized.verified is False
    assert oversized_resp.read_called is False

    # HTTP error with raw HTML body must NOT leak HTML into detail
    class _HtmlErrorOpener:
        def open(self, req: urllib.request.Request, timeout: float = 0.0) -> Any:
            raise urllib.error.HTTPError(
                req.full_url,
                502,
                "Bad Gateway",
                {"Content-Type": "text/html"},  # type: ignore[arg-type]
                io.BytesIO(b"<html><body><script>alert(1)</script>secret</body></html>"),
            )

    def _build_html_error_opener(*_handlers: object) -> _HtmlErrorOpener:
        return _HtmlErrorOpener()

    monkeypatch.setattr(urllib.request, "build_opener", _build_html_error_opener)
    res_http_err = sp.query_published_file_details(SAMPLE_ITEM_ID)
    assert res_http_err.status == "api_error"
    assert res_http_err.http_status == 502
    assert res_http_err.detail is not None
    assert "<html" not in res_http_err.detail.lower()
    assert "<script" not in res_http_err.detail.lower()

    # WR-03: Non-ASCII Latin-1 superscript Content-Length ("\u00b2") must not raise ValueError
    latin1_len_body = _make_details_body(
        [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1770000777}]
    )
    latin1_len_resp = _FakeResponse(
        200,
        {"Content-Length": "\u00b2"},
        latin1_len_body,
    )

    class _Latin1LenOpener:
        def open(self, req: urllib.request.Request, timeout: float = 0.0) -> _FakeResponse:
            _ = (req, timeout)
            return latin1_len_resp

    def _build_latin1_len_opener(*_handlers: object) -> _Latin1LenOpener:
        return _Latin1LenOpener()

    monkeypatch.setattr(urllib.request, "build_opener", _build_latin1_len_opener)
    res_latin1 = sp.query_published_file_details(SAMPLE_ITEM_ID)
    assert latin1_len_resp.read_called is True
    assert res_latin1.status == "verified"
    assert res_latin1.verified is True
    assert res_latin1.post_time_updated == 1770000777


def test_smoke_probe_one_shot_inaccessible_and_empty_malformed_inputs() -> None:
    """Empty/malformed JSON -> api_error; result==9 or missing time_updated -> inaccessible."""
    from ets2_realism.publish.smoke_probe import SteamWebApiResponse, query_published_file_details

    # result == 9 -> inaccessible_or_private
    hidden = query_published_file_details(
        SAMPLE_ITEM_ID,
        transport=lambda u, b, h, t: SteamWebApiResponse(
            200,
            {},
            _make_details_body([{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 9}]),
        ),
    )
    assert hidden.status == "inaccessible_or_private"
    assert hidden.verified is False
    assert hidden.steam_result == 9
    assert hidden.attempts == 1

    # missing/null time_updated -> inaccessible_or_private
    missing_ts = query_published_file_details(
        SAMPLE_ITEM_ID,
        transport=lambda u, b, h, t: SteamWebApiResponse(
            200,
            {},
            _make_details_body(
                [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": None}]
            ),
        ),
    )
    assert missing_ts.status == "inaccessible_or_private"
    assert missing_ts.verified is False

    # empty body, empty details list, missing response key, invalid JSON, mismatched ID -> api_error
    for bad_body in (
        b"",
        b"{not json",
        b"{}",
        _make_details_body([]),
        _make_details_body([{"publishedfileid": "999999", "result": 1, "time_updated": 1770000}]),
    ):
        err = query_published_file_details(
            SAMPLE_ITEM_ID,
            transport=lambda u, b, h, t, payload=bad_body: SteamWebApiResponse(200, {}, payload),
        )
        assert err.status == "api_error"
        assert err.verified is False
        assert err.attempts == 1


def test_smoke_probe_input_validation_rejects_booleans_and_bad_numbers() -> None:
    """publishedfileid and timeout_seconds reject booleans, <=0, and non-finite values."""
    from ets2_realism.publish.smoke_probe import query_published_file_details

    for bad_id in (True, False, 0, -42):
        with pytest.raises(ValueError, match="publishedfileid"):
            query_published_file_details(bad_id)  # type: ignore[arg-type]

    for bad_timeout in (True, 0.0, -1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="timeout"):
            query_published_file_details(SAMPLE_ITEM_ID, timeout_seconds=bad_timeout)


def test_publish_smoke_probe_ast_purity_and_ruf022_all() -> None:
    """Enforce zero internal imports, no httpx/openpyxl/logging/print, and RUF022 __all__."""
    from ets2_realism.publish import smoke_probe as smoke_probe_module

    rel_path = Path("src/ets2_realism/publish/smoke_probe.py")
    source = (REPO_ROOT / rel_path).read_text("utf-8")
    tree = ast.parse(source, filename=str(rel_path))

    forbidden_roots = {"ets2_realism", "logging", "httpx", "openpyxl"}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".", 1)[0]
                assert root not in forbidden_roots, f"Forbidden import {alias.name}"
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, f"Relative import forbidden in leaf module: {rel_path}"
            if node.module is not None:
                root = node.module.split(".", 1)[0]
                assert root not in forbidden_roots, f"Forbidden import from {node.module}"
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "print"
        ):
            pytest.fail(f"Domain module {rel_path} must not call print()")

    exported = smoke_probe_module.__all__
    expected_sorted = sorted(
        exported,
        key=lambda name: (0 if name.isupper() else (1 if name[:1].isupper() else 2), name),
    )
    assert exported == expected_sorted, f"__all__ not in RUF022 3-group order: {exported}"
    for symbol in exported:
        assert hasattr(smoke_probe_module, symbol), f"Missing exported symbol {symbol}"


# ---------------------------------------------------------------------------
# Task 2 (Expansion): Polling state machine, Retry-After clamping & edges
# ---------------------------------------------------------------------------


def test_run_post_upload_smoke_probe_happy_retry_advances_timestamp() -> None:
    """D-06: Stale attempts 1-2 sleep [3.0, 6.0], attempt 3 updated timestamp verifies."""
    from ets2_realism.publish.smoke_probe import (
        SteamWebApiResponse,
        run_post_upload_smoke_probe,
    )

    timestamps = iter([1000, 1000, 1050])
    sleeps: list[float] = []

    def fake_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        _ = (url, body, headers, timeout_seconds)
        ts = next(timestamps)
        return SteamWebApiResponse(
            200,
            {},
            _make_details_body(
                [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": ts}]
            ),
        )

    result = run_post_upload_smoke_probe(
        SAMPLE_ITEM_ID,
        pre_time_updated=1000,
        transport=fake_transport,
        sleeper=sleeps.append,
    )

    assert sleeps == [3.0, 6.0]
    assert result.status == "verified"
    assert result.verified is True
    assert result.strict is False
    assert result.attempts == 3
    assert result.pre_time_updated == 1000
    assert result.post_time_updated == 1050
    assert result.http_status == 200
    assert result.steam_result == 1


def test_run_post_upload_smoke_probe_equal_timestamp_exhausts_as_stale() -> None:
    """PROBE-01 adjacency: post == pre is NOT verified and resolves to stale_timestamp."""
    from ets2_realism.publish.smoke_probe import (
        SteamWebApiResponse,
        run_post_upload_smoke_probe,
    )

    sleeps: list[float] = []
    result = run_post_upload_smoke_probe(
        SAMPLE_ITEM_ID,
        pre_time_updated=1000,
        strict=True,
        transport=lambda u, b, h, t: SteamWebApiResponse(
            200,
            {},
            _make_details_body(
                [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1000}]
            ),
        ),
        sleeper=sleeps.append,
    )

    assert sleeps == [3.0, 6.0, 12.0, 24.0]
    assert sum(sleeps) == 45.0
    assert result.status == "stale_timestamp"
    assert result.verified is False
    assert result.strict is True
    assert result.attempts == 5
    assert result.pre_time_updated == 1000
    assert result.post_time_updated == 1000


def test_run_post_upload_smoke_probe_clock_skew_fallback_exact_boundaries() -> None:
    """D-07: pre=None uses inclusive upload_started_epoch - 120; clock captured once pre-loop."""
    from ets2_realism.publish.smoke_probe import (
        SteamWebApiResponse,
        run_post_upload_smoke_probe,
    )

    # Exact inclusive boundary: 2000 - 120 == 1880 -> verified on attempt 1
    sleeps_ok: list[float] = []
    res_ok = run_post_upload_smoke_probe(
        SAMPLE_ITEM_ID,
        pre_time_updated=None,
        upload_started_epoch=2000,
        transport=lambda u, b, h, t: SteamWebApiResponse(
            200,
            {},
            _make_details_body(
                [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1880}]
            ),
        ),
        sleeper=sleeps_ok.append,
    )
    assert sleeps_ok == []
    assert res_ok.status == "verified"
    assert res_ok.verified is True
    assert res_ok.attempts == 1
    assert res_ok.post_time_updated == 1880

    # Boundary - 1: 2000 - 121 == 1879 -> retries 5 attempts, resolves to baseline_unavailable
    sleeps_fail: list[float] = []
    res_fail = run_post_upload_smoke_probe(
        SAMPLE_ITEM_ID,
        pre_time_updated=None,
        upload_started_epoch=2000,
        transport=lambda u, b, h, t: SteamWebApiResponse(
            200,
            {},
            _make_details_body(
                [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1879}]
            ),
        ),
        sleeper=sleeps_fail.append,
    )
    assert sleeps_fail == [3.0, 6.0, 12.0, 24.0]
    assert res_fail.status == "baseline_unavailable"
    assert res_fail.verified is False
    assert res_fail.attempts == 5
    assert res_fail.post_time_updated == 1879

    # upload_started_epoch omitted -> clock() captured ONCE before retry loop
    clock_ticks = iter([2000.0, 5000.0, 9000.0])
    clock_calls = 0

    def advancing_clock() -> float:
        nonlocal clock_calls
        clock_calls += 1
        return next(clock_ticks)

    ts_seq = iter([1879, 1880])
    sleeps_clock: list[float] = []
    res_clock = run_post_upload_smoke_probe(
        SAMPLE_ITEM_ID,
        pre_time_updated=None,
        upload_started_epoch=None,
        clock=advancing_clock,
        sleeper=sleeps_clock.append,
        transport=lambda u, b, h, t: SteamWebApiResponse(
            200,
            {},
            _make_details_body(
                [
                    {
                        "publishedfileid": str(SAMPLE_ITEM_ID),
                        "result": 1,
                        "time_updated": next(ts_seq),
                    }
                ]
            ),
        ),
    )
    assert clock_calls == 1
    assert sleeps_clock == [3.0]
    assert res_clock.status == "verified"
    assert res_clock.verified is True
    assert res_clock.attempts == 2


def test_run_post_upload_smoke_probe_hidden_or_missing_timestamp_fails_fast() -> None:
    """D-08: HTTP 200 result==9 or missing/null time_updated fails fast on attempt 1."""
    from ets2_realism.publish.smoke_probe import (
        SteamWebApiResponse,
        run_post_upload_smoke_probe,
    )

    for item_payload, expected_steam_result in (
        ({"publishedfileid": str(SAMPLE_ITEM_ID), "result": 9}, 9),
        ({"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": None}, 1),
        ({"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1}, 1),
    ):
        sleeps: list[float] = []
        result = run_post_upload_smoke_probe(
            SAMPLE_ITEM_ID,
            pre_time_updated=1000,
            transport=lambda u, b, h, t, item=item_payload: SteamWebApiResponse(
                200,
                {},
                _make_details_body([item]),
            ),
            sleeper=sleeps.append,
        )
        assert sleeps == []
        assert result.status == "inaccessible_or_private"
        assert result.verified is False
        assert result.attempts == 1
        assert result.steam_result == expected_steam_result
        assert result.pre_time_updated == 1000


@pytest.mark.parametrize(
    ("item_payload", "expected_steam_result"),
    [
        ({"publishedfileid": str(SAMPLE_ITEM_ID), "result": 2}, 2),
        ({"publishedfileid": str(SAMPLE_ITEM_ID), "result": 20}, 20),
        ({"publishedfileid": str(SAMPLE_ITEM_ID)}, None),
    ],
)
def test_smoke_probe_non_one_or_missing_result_without_timestamp_classifies_as_api_error(
    item_payload: dict[str, Any],
    expected_steam_result: int | None,
) -> None:
    """WR-01: result=2/20 or missing result without time_updated classifies as api_error."""
    from ets2_realism.publish.smoke_probe import (
        SteamWebApiResponse,
        query_published_file_details,
        run_post_upload_smoke_probe,
    )

    body = _make_details_body([item_payload])

    one_shot = query_published_file_details(
        SAMPLE_ITEM_ID,
        transport=lambda u, b, h, t: SteamWebApiResponse(200, {}, body),
    )
    assert one_shot.status == "api_error"
    assert one_shot.verified is False
    assert one_shot.attempts == 1
    assert one_shot.steam_result == expected_steam_result

    sleeps: list[float] = []
    polled = run_post_upload_smoke_probe(
        SAMPLE_ITEM_ID,
        pre_time_updated=1000,
        transport=lambda u, b, h, t: SteamWebApiResponse(200, {}, body),
        sleeper=sleeps.append,
    )
    assert sleeps == []
    assert polled.status == "api_error"
    assert polled.verified is False
    assert polled.attempts == 1
    assert polled.steam_result == expected_steam_result


def test_run_post_upload_smoke_probe_transient_retries_and_retry_after_clamping() -> None:
    """D-09: Retries 429/5xx/timeouts/URLError while clamping hostile Retry-After <= 45.0s."""
    from ets2_realism.publish.smoke_probe import (
        SteamWebApiResponse,
        run_post_upload_smoke_probe,
    )

    # 1. Hostile Retry-After: 86400 on 429 is strictly clamped to 45.0s total budget
    sleeps_hostile: list[float] = []
    res_hostile = run_post_upload_smoke_probe(
        SAMPLE_ITEM_ID,
        pre_time_updated=1000,
        transport=lambda u, b, h, t: SteamWebApiResponse(
            429,
            {"Retry-After": "86400"},
            b"<html>rate limited</html>",
        ),
        sleeper=sleeps_hostile.append,
    )
    assert sum(sleeps_hostile) <= 45.0
    assert sleeps_hostile == [45.0]
    assert res_hostile.status == "api_error"
    assert res_hostile.verified is False
    assert res_hostile.attempts == 5
    assert res_hostile.http_status == 429
    assert res_hostile.detail is not None
    assert "<html" not in res_hostile.detail.lower()

    # 2. Mixed 503 (Retry-After: 10) -> TimeoutError -> URLError -> 500 -> 200 verified
    outcomes: list[SteamWebApiResponse | Exception] = [
        SteamWebApiResponse(503, {"retry-after": "10"}, b"<html>unavailable</html>"),
        TimeoutError("timed out"),
        urllib.error.URLError("temporary dns failure"),
        SteamWebApiResponse(500, {}, b"<html><script>bad</script></html>"),
        SteamWebApiResponse(
            200,
            {},
            _make_details_body(
                [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1050}]
            ),
        ),
    ]
    idx = 0

    def mixed_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        nonlocal idx
        _ = (url, body, headers, timeout_seconds)
        event = outcomes[idx]
        idx += 1
        if isinstance(event, Exception):
            raise event
        return event

    sleeps_mixed: list[float] = []
    res_mixed = run_post_upload_smoke_probe(
        SAMPLE_ITEM_ID,
        pre_time_updated=1000,
        transport=mixed_transport,
        sleeper=sleeps_mixed.append,
    )
    # Budget: 45.0 -> 10.0 (rem 35) -> 6.0 (rem 29) -> 12.0 (rem 17) -> min(24.0, 17.0)=17.0
    assert sleeps_mixed == [10.0, 6.0, 12.0, 17.0]
    assert sum(sleeps_mixed) == 45.0
    assert res_mixed.status == "verified"
    assert res_mixed.verified is True
    assert res_mixed.attempts == 5
    assert res_mixed.post_time_updated == 1050

    # 3. Garbage / negative / non-finite Retry-After falls back to scheduled backoff
    bad_retry_headers = iter(["not-a-number", "-5", "nan", "inf"])
    sleeps_fallback: list[float] = []
    res_fallback = run_post_upload_smoke_probe(
        SAMPLE_ITEM_ID,
        pre_time_updated=1000,
        transport=lambda u, b, h, t: SteamWebApiResponse(
            429,
            {"Retry-After": next(bad_retry_headers, "bad")},
            b"",
        ),
        sleeper=sleeps_fallback.append,
    )
    assert sleeps_fallback == [3.0, 6.0, 12.0, 24.0]
    assert res_fallback.status == "api_error"
    assert res_fallback.attempts == 5


def test_smoke_probe_catches_http_client_exceptions_as_retryable() -> None:
    """CR-01: http.client.IncompleteRead and BadStatusLine are caught and retried cleanly."""
    from ets2_realism.publish.smoke_probe import (
        SteamWebApiResponse,
        query_published_file_details,
        run_post_upload_smoke_probe,
    )

    # 1. One-shot query converts IncompleteRead and BadStatusLine into sanitized api_error
    for exc_factory, expected_name in (
        (lambda: http.client.IncompleteRead(b'{"response":'), "IncompleteRead"),
        (lambda: http.client.BadStatusLine("HTTP/1.1"), "BadStatusLine"),
    ):

        def _raise_exc(
            url: str,
            body: bytes,
            headers: Mapping[str, str],
            timeout_seconds: float,
            *,
            factory: Callable[[], Exception] = exc_factory,
        ) -> SteamWebApiResponse:
            _ = (url, body, headers, timeout_seconds)
            raise factory()

        one_shot = query_published_file_details(SAMPLE_ITEM_ID, transport=_raise_exc)
        assert one_shot.status == "api_error"
        assert one_shot.verified is False
        assert one_shot.attempts == 1
        assert one_shot.http_status is None
        assert one_shot.detail is not None
        assert expected_name in one_shot.detail

    # 2. Polling retries IncompleteRead -> BadStatusLine -> 200 verified with scheduled backoff
    events: list[SteamWebApiResponse | Exception] = [
        http.client.IncompleteRead(b'{"response":'),
        http.client.BadStatusLine("truncated"),
        SteamWebApiResponse(
            200,
            {},
            _make_details_body(
                [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1080}]
            ),
        ),
    ]
    call_idx = 0

    def _recovering_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        nonlocal call_idx
        _ = (url, body, headers, timeout_seconds)
        event = events[call_idx]
        call_idx += 1
        if isinstance(event, Exception):
            raise event
        return event

    sleeps: list[float] = []
    polled = run_post_upload_smoke_probe(
        SAMPLE_ITEM_ID,
        pre_time_updated=1000,
        transport=_recovering_transport,
        sleeper=sleeps.append,
    )
    assert sleeps == [3.0, 6.0]
    assert polled.status == "verified"
    assert polled.verified is True
    assert polled.attempts == 3
    assert polled.post_time_updated == 1080


def test_run_post_upload_smoke_probe_non_retryable_errors_fail_fast() -> None:
    """Non-429 4xx, 3xx, >256 KiB, bad JSON, empty body/list, and ID mismatch fail on attempt 1."""
    from ets2_realism.publish.smoke_probe import (
        MAX_SMOKE_PROBE_RESPONSE_BYTES,
        SteamWebApiResponse,
        run_post_upload_smoke_probe,
    )

    fail_fast_responses: list[SteamWebApiResponse] = [
        SteamWebApiResponse(400, {}, b"<html><script>x</script>bad request</html>"),
        SteamWebApiResponse(403, {}, b"<html>forbidden</html>"),
        SteamWebApiResponse(404, {}, b"<html>not found</html>"),
        SteamWebApiResponse(302, {"Location": "https://evil.example/"}, b""),
        SteamWebApiResponse(200, {}, b"x" * (MAX_SMOKE_PROBE_RESPONSE_BYTES + 1)),
        SteamWebApiResponse(200, {}, b""),
        SteamWebApiResponse(200, {}, b"{malformed"),
        SteamWebApiResponse(200, {}, _make_details_body([])),
        SteamWebApiResponse(
            200,
            {},
            _make_details_body(
                [{"publishedfileid": "999999999", "result": 1, "time_updated": 1050}]
            ),
        ),
    ]

    for resp in fail_fast_responses:
        sleeps: list[float] = []
        result = run_post_upload_smoke_probe(
            SAMPLE_ITEM_ID,
            pre_time_updated=1000,
            transport=lambda u, b, h, t, r=resp: r,
            sleeper=sleeps.append,
        )
        assert sleeps == []
        assert result.status == "api_error"
        assert result.verified is False
        assert result.attempts == 1
        assert result.detail is not None
        assert "<html" not in result.detail.lower()
        assert "<script" not in result.detail.lower()


def test_run_post_upload_smoke_probe_ordering_concurrency_and_keyboard_interrupt() -> None:
    """Multi-entry first-match, thread-isolated runs, and KeyboardInterrupt propagation."""
    from concurrent.futures import ThreadPoolExecutor

    from ets2_realism.publish.smoke_probe import (
        SteamWebApiResponse,
        run_post_upload_smoke_probe,
    )

    # 1. Deterministic first matching entry selection
    multi_body = _make_details_body(
        [
            {"publishedfileid": "111111", "result": 1, "time_updated": 9999},
            {"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1500},
            {"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 2500},
        ]
    )
    ordered = run_post_upload_smoke_probe(
        SAMPLE_ITEM_ID,
        pre_time_updated=1000,
        transport=lambda u, b, h, t: SteamWebApiResponse(200, {}, multi_body),
    )
    assert ordered.status == "verified"
    assert ordered.post_time_updated == 1500

    # 2. Parallel invocations share zero mutable module state
    def _worker(idx: int) -> tuple[int, int | None]:
        item_id = SAMPLE_ITEM_ID + idx
        target_ts = 2000 + idx
        res = run_post_upload_smoke_probe(
            item_id,
            pre_time_updated=1500,
            transport=lambda u, b, h, t: SteamWebApiResponse(
                200,
                {},
                _make_details_body(
                    [{"publishedfileid": str(item_id), "result": 1, "time_updated": target_ts}]
                ),
            ),
        )
        return res.publishedfileid, res.post_time_updated

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(_worker, range(8)))
    assert results == [(SAMPLE_ITEM_ID + i, 2000 + i) for i in range(8)]

    # 3. KeyboardInterrupt inside sleeper must propagate cleanly (never swallowed as api_error)
    def interrupting_sleeper(seconds: float) -> None:
        _ = seconds
        raise KeyboardInterrupt("user interrupted")

    with pytest.raises(KeyboardInterrupt):
        run_post_upload_smoke_probe(
            SAMPLE_ITEM_ID,
            pre_time_updated=1000,
            transport=lambda u, b, h, t: SteamWebApiResponse(
                200,
                {},
                _make_details_body(
                    [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1000}]
                ),
            ),
            sleeper=interrupting_sleeper,
        )


def test_run_post_upload_smoke_probe_validates_numeric_arguments() -> None:
    """Rejects booleans, <=0 max_attempts/timeout, negative epochs/skew/backoffs, and non-finite."""
    from ets2_realism.publish.smoke_probe import run_post_upload_smoke_probe

    with pytest.raises(ValueError, match="max_attempts"):
        run_post_upload_smoke_probe(SAMPLE_ITEM_ID, max_attempts=0)
    with pytest.raises(ValueError, match="max_attempts"):
        run_post_upload_smoke_probe(SAMPLE_ITEM_ID, max_attempts=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="pre_time_updated"):
        run_post_upload_smoke_probe(SAMPLE_ITEM_ID, pre_time_updated=-1)
    with pytest.raises(ValueError, match="pre_time_updated"):
        run_post_upload_smoke_probe(SAMPLE_ITEM_ID, pre_time_updated=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="upload_started_epoch"):
        run_post_upload_smoke_probe(SAMPLE_ITEM_ID, upload_started_epoch=-10)
    with pytest.raises(ValueError, match="upload_started_epoch"):
        run_post_upload_smoke_probe(
            SAMPLE_ITEM_ID,
            upload_started_epoch=False,  # type: ignore[arg-type]
        )
    with pytest.raises(ValueError, match="clock_skew"):
        run_post_upload_smoke_probe(SAMPLE_ITEM_ID, clock_skew_tolerance_seconds=-1)
    with pytest.raises(ValueError, match="backoff"):
        run_post_upload_smoke_probe(SAMPLE_ITEM_ID, backoff_seconds=(-1.0,))
    with pytest.raises(ValueError, match="backoff"):
        run_post_upload_smoke_probe(SAMPLE_ITEM_ID, backoff_seconds=(float("inf"),))
    with pytest.raises(ValueError, match="timeout"):
        run_post_upload_smoke_probe(SAMPLE_ITEM_ID, timeout_seconds=float("nan"))


# ---------------------------------------------------------------------------
# Phase 16 Plan 04 (CLI): Standalone publish smoke-probe & tri-state flags
# ---------------------------------------------------------------------------


def test_cli_publish_smoke_probe_standalone_and_flag_matrix(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """D-01..D-04: Standalone publish smoke-probe (one-shot/polling) & tri-state flag matrix."""
    import ets2_realism.cli.publish_cmd as publish_cmd_mod
    from ets2_realism.cli import main
    from ets2_realism.publish import smoke_probe as sp
    from ets2_realism.publish.gate import AnomalyGateReport
    from ets2_realism.publish.local_sync import LocalSyncEditionOutcome, LocalSyncSummary
    from ets2_realism.publish.smoke_probe import SmokeProbeResult, SteamWebApiResponse
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt

    # --- 1. Standalone `publish smoke-probe` one-shot mode ---
    transport_calls: list[tuple[str, bytes, float]] = []
    next_responses: list[SteamWebApiResponse] = []

    def fake_default_post(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
    ) -> SteamWebApiResponse:
        _ = headers
        transport_calls.append((url, body, timeout_seconds))
        assert next_responses, "Unexpected transport call with empty fake response queue"
        return next_responses.pop(0)

    monkeypatch.setattr(sp, "_default_steam_web_api_post", fake_default_post)

    # 1a. One-shot --json --out -> exit 0, canonical UTF-8 no-BOM LF sorted JSON
    out_json = tmp_path / "probe.json"
    next_responses.append(
        SteamWebApiResponse(
            200,
            {"Content-Type": "application/json"},
            _make_details_body(
                [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1770001234}]
            ),
        )
    )
    rc_ok_json = main(
        [
            "publish",
            "smoke-probe",
            "--publishedfileid",
            str(SAMPLE_ITEM_ID),
            "--json",
            "--out",
            str(out_json),
        ]
    )
    cap_ok_json = capsys.readouterr()
    assert rc_ok_json == 0, cap_ok_json.err
    assert cap_ok_json.out == ""
    raw_out = out_json.read_bytes()
    assert not raw_out.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw_out
    assert raw_out.endswith(b"\n")
    parsed_json = json.loads(raw_out.decode("utf-8"))
    assert list(parsed_json.keys()) == sorted(parsed_json.keys())
    validated = SmokeProbeResult.model_validate_json(raw_out)
    assert validated.verified is True
    assert validated.status == "verified"
    assert validated.post_time_updated == 1770001234

    # 1b. One-shot text stdout -> exit 0
    next_responses.append(
        SteamWebApiResponse(
            200,
            {},
            _make_details_body(
                [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1770001235}]
            ),
        )
    )
    rc_ok_text = main(["publish", "smoke-probe", "--publishedfileid", str(SAMPLE_ITEM_ID)])
    cap_ok_text = capsys.readouterr()
    assert rc_ok_text == 0, cap_ok_text.err
    assert "Steam Workshop smoke probe: verified" in cap_ok_text.out
    assert str(SAMPLE_ITEM_ID) in cap_ok_text.out
    assert "1770001235" in cap_ok_text.out

    # 1c. One-shot result == 9 (inaccessible_or_private) -> exit 1
    next_responses.append(
        SteamWebApiResponse(
            200,
            {},
            _make_details_body([{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 9}]),
        )
    )
    rc_hidden = main(["publish", "smoke-probe", "--publishedfileid", str(SAMPLE_ITEM_ID), "--json"])
    cap_hidden = capsys.readouterr()
    assert rc_hidden == 1
    hidden_payload = json.loads(cap_hidden.out)
    assert hidden_payload["status"] == "inaccessible_or_private"
    assert hidden_payload["verified"] is False
    assert hidden_payload["steam_result"] == 9

    # 1d. One-shot api_error (HTTP 500) -> exit 1
    next_responses.append(SteamWebApiResponse(500, {}, b"<html>err</html>"))
    rc_api_err = main(
        ["publish", "smoke-probe", "--publishedfileid", str(SAMPLE_ITEM_ID), "--json"]
    )
    cap_api_err = capsys.readouterr()
    assert rc_api_err == 1
    assert json.loads(cap_api_err.out)["status"] == "api_error"

    # 1e. Invalid numeric CLI arguments fail fast with exit 1 and zero transport calls
    calls_before_invalid = len(transport_calls)
    for bad_argv in (
        ["publish", "smoke-probe", "--publishedfileid", "0"],
        ["publish", "smoke-probe", "--publishedfileid", "-5"],
        ["publish", "smoke-probe", "--publishedfileid", str(SAMPLE_ITEM_ID), "--timeout", "0"],
        ["publish", "smoke-probe", "--publishedfileid", str(SAMPLE_ITEM_ID), "--timeout", "nan"],
        ["publish", "smoke-probe", "--publishedfileid", str(SAMPLE_ITEM_ID), "--timeout", "inf"],
        [
            "publish",
            "smoke-probe",
            "--publishedfileid",
            str(SAMPLE_ITEM_ID),
            "--max-attempts",
            "0",
        ],
        [
            "publish",
            "smoke-probe",
            "--publishedfileid",
            str(SAMPLE_ITEM_ID),
            "--pre-time-updated",
            "-1",
        ],
    ):
        rc_bad = main(bad_argv)
        cap_bad = capsys.readouterr()
        assert rc_bad == 1, f"Expected exit 1 for {bad_argv}, got {rc_bad}"
        assert cap_bad.err.strip() != ""
    assert len(transport_calls) == calls_before_invalid

    # --- 2. Standalone `publish smoke-probe` polling mode (--pre-time-updated) ---
    polling_calls: list[dict[str, object]] = []
    real_run_post_upload = sp.run_post_upload_smoke_probe

    def wrapped_run_post_upload(
        publishedfileid: int,
        *,
        pre_time_updated: int | None = None,
        max_attempts: int = sp.DEFAULT_SMOKE_PROBE_MAX_ATTEMPTS,
        timeout_seconds: float = sp.DEFAULT_SMOKE_PROBE_TIMEOUT_SECONDS,
    ) -> SmokeProbeResult:
        polling_calls.append(
            {
                "publishedfileid": publishedfileid,
                "pre_time_updated": pre_time_updated,
                "max_attempts": max_attempts,
                "timeout_seconds": timeout_seconds,
            }
        )
        return real_run_post_upload(
            publishedfileid,
            pre_time_updated=pre_time_updated,
            max_attempts=max_attempts,
            timeout_seconds=timeout_seconds,
            transport=fake_default_post,
            sleeper=lambda _s: None,
        )

    monkeypatch.setattr(
        publish_cmd_mod,
        "run_post_upload_smoke_probe",
        wrapped_run_post_upload,
        raising=False,
    )

    # 2a. Polling succeeds on attempt 2 -> exit 0
    next_responses.extend(
        [
            SteamWebApiResponse(
                200,
                {},
                _make_details_body(
                    [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1000}]
                ),
            ),
            SteamWebApiResponse(
                200,
                {},
                _make_details_body(
                    [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1050}]
                ),
            ),
        ]
    )
    rc_poll_ok = main(
        [
            "publish",
            "smoke-probe",
            "--publishedfileid",
            str(SAMPLE_ITEM_ID),
            "--pre-time-updated",
            "1000",
            "--max-attempts",
            "3",
            "--timeout",
            "5.0",
            "--json",
        ]
    )
    cap_poll_ok = capsys.readouterr()
    assert rc_poll_ok == 0, cap_poll_ok.err
    assert polling_calls[-1] == {
        "publishedfileid": SAMPLE_ITEM_ID,
        "pre_time_updated": 1000,
        "max_attempts": 3,
        "timeout_seconds": 5.0,
    }
    poll_ok_data = json.loads(cap_poll_ok.out)
    assert poll_ok_data["status"] == "verified"
    assert poll_ok_data["verified"] is True
    assert poll_ok_data["attempts"] == 2
    assert poll_ok_data["pre_time_updated"] == 1000
    assert poll_ok_data["post_time_updated"] == 1050

    # 2b. Polling exhausts attempts on stale_timestamp -> exit 1
    next_responses.extend(
        [
            SteamWebApiResponse(
                200,
                {},
                _make_details_body(
                    [{"publishedfileid": str(SAMPLE_ITEM_ID), "result": 1, "time_updated": 1000}]
                ),
            )
            for _ in range(3)
        ]
    )
    rc_poll_stale = main(
        [
            "publish",
            "smoke-probe",
            "--publishedfileid",
            str(SAMPLE_ITEM_ID),
            "--pre-time-updated",
            "1000",
            "--max-attempts",
            "3",
            "--timeout",
            "5.0",
            "--json",
        ]
    )
    cap_poll_stale = capsys.readouterr()
    assert rc_poll_stale == 1
    stale_data = json.loads(cap_poll_stale.out)
    assert stale_data["status"] == "stale_timestamp"
    assert stale_data["verified"] is False
    assert stale_data["attempts"] == 3

    # --- 3. D-01 & D-02 tri-state flag matrix on `publish local-sync` ---
    local_sync_calls: list[dict[str, object]] = []

    def fake_run_local_sync(**kwargs: object) -> LocalSyncSummary:
        local_sync_calls.append(dict(kwargs))
        return LocalSyncSummary(
            bundle_dir=tmp_path / "bundle",
            downloaded_run_id=None,
            target_edition="all",
            layout="dir",
            dry_run=bool(kwargs.get("dry_run")),
            force=False,
            allow_core_anomalies=False,
            smoke_probe=bool(kwargs.get("smoke_probe")),
            strict_smoke_probe=bool(kwargs.get("strict_smoke_probe")),
            gate_report=AnomalyGateReport(
                allow=True,
                exit_code=0,
                max_core_fallbacks=6,
                core_runtime_fallback_count=0,
                eu_tier1_feeds_succeeded=8,
                validation_reports_checked=2,
            ),
            editions={
                "summer": LocalSyncEditionOutcome(edition="summer", status="dry_run_prepared"),
                "winter": LocalSyncEditionOutcome(edition="winter", status="dry_run_prepared"),
            },
            ok=True,
            exit_code=0,
        )

    monkeypatch.setattr(publish_cmd_mod, "run_local_workshop_sync", fake_run_local_sync)

    local_sync_matrix: list[tuple[list[str], bool, bool]] = [
        ([], True, False),
        (["--smoke-probe"], True, False),
        (["--no-smoke-probe"], False, False),
        (["--strict-smoke-probe"], True, True),
        (["--smoke-probe", "--strict-smoke-probe"], True, True),
    ]
    for extra_flags, exp_probe, exp_strict in local_sync_matrix:
        local_sync_calls.clear()
        rc_ls = main(
            [
                "publish",
                "local-sync",
                "--bundle-dir",
                str(tmp_path / "bundle"),
                "--dry-run",
                *extra_flags,
            ]
        )
        cap_ls = capsys.readouterr()
        assert rc_ls == 0, f"local-sync {extra_flags} failed: {cap_ls.err}"
        assert len(local_sync_calls) == 1
        assert local_sync_calls[0]["smoke_probe"] is exp_probe
        assert local_sync_calls[0]["strict_smoke_probe"] is exp_strict

    local_sync_calls.clear()
    rc_ls_conflict = main(
        [
            "publish",
            "local-sync",
            "--bundle-dir",
            str(tmp_path / "bundle"),
            "--dry-run",
            "--no-smoke-probe",
            "--strict-smoke-probe",
        ]
    )
    cap_ls_conflict = capsys.readouterr()
    assert rc_ls_conflict == 1
    assert "--no-smoke-probe" in cap_ls_conflict.err
    assert "--strict-smoke-probe" in cap_ls_conflict.err
    assert local_sync_calls == []

    # --- 4. D-01 & D-02 tri-state flag matrix on `publish steamcmd-run` ---
    steamcmd_calls: list[dict[str, object]] = []

    def fake_run_steamcmd(**kwargs: object) -> SteamCmdPublishReceipt:
        steamcmd_calls.append(dict(kwargs))
        return SteamCmdPublishReceipt(
            edition="summer",
            auth_mode="cached_login",
            layout="dir",
            publishedfileid=SAMPLE_ITEM_ID,
            ok=True,
            exit_code=0,
            bootstrap_exit_code=0,
            success_confirmed=True,
            publishedfileid_confirmed=True,
            vdf_publishedfileid_matched=True,
        )

    monkeypatch.setattr(publish_cmd_mod, "run_steamcmd_publish", fake_run_steamcmd)
    monkeypatch.setenv("STEAM_USERNAME", "test_user")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)

    fake_exe = tmp_path / "steamcmd.exe"
    fake_exe.write_bytes(b"")
    fake_vdf = tmp_path / "summer.vdf"
    fake_vdf.write_text('"workshopitem" {}\n', encoding="utf-8")
    receipt_out = tmp_path / "summer-receipt.json"

    steamcmd_base = [
        "publish",
        "steamcmd-run",
        "--steamcmd",
        str(fake_exe),
        "--vdf",
        str(fake_vdf),
        "--edition",
        "summer",
        "--publishedfileid",
        str(SAMPLE_ITEM_ID),
        "--auth-mode",
        "cached_login",
        "--receipt-out",
        str(receipt_out),
    ]
    steamcmd_matrix: list[tuple[list[str], bool, bool]] = [
        ([], False, False),
        (["--smoke-probe"], True, False),
        (["--no-smoke-probe"], False, False),
        (["--strict-smoke-probe"], True, True),
        (["--smoke-probe", "--strict-smoke-probe"], True, True),
    ]
    for extra_flags, exp_probe, exp_strict in steamcmd_matrix:
        steamcmd_calls.clear()
        rc_sc = main(steamcmd_base + extra_flags)
        cap_sc = capsys.readouterr()
        assert rc_sc == 0, f"steamcmd-run {extra_flags} failed: {cap_sc.err}"
        assert len(steamcmd_calls) == 1
        assert steamcmd_calls[0]["smoke_probe"] is exp_probe
        assert steamcmd_calls[0]["strict_smoke_probe"] is exp_strict

    steamcmd_calls.clear()
    rc_sc_conflict = main([*steamcmd_base, "--no-smoke-probe", "--strict-smoke-probe"])
    cap_sc_conflict = capsys.readouterr()
    assert rc_sc_conflict == 1
    assert "--no-smoke-probe" in cap_sc_conflict.err
    assert "--strict-smoke-probe" in cap_sc_conflict.err
    assert steamcmd_calls == []


def test_cli_publish_smoke_probe_steamcmd_summary_github_guard_and_zero_secret_flags(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify steamcmd-run stdout smoke_probe summary, GHA JSON/totp guard, and zero API keys."""
    import argparse
    from typing import cast

    import ets2_realism.cli.publish_cmd as publish_cmd_mod
    from ets2_realism.cli import build_parser, main
    from ets2_realism.publish.smoke_probe import SmokeProbeResult
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt

    fake_exe = tmp_path / "steamcmd.exe"
    fake_exe.write_bytes(b"")
    fake_vdf = tmp_path / "summer.vdf"
    fake_vdf.write_text('"workshopitem" {}\n', encoding="utf-8")
    receipt_out = tmp_path / "receipt.json"

    monkeypatch.setenv("STEAM_USERNAME", "test_user")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)

    base_argv = [
        "publish",
        "steamcmd-run",
        "--steamcmd",
        str(fake_exe),
        "--vdf",
        str(fake_vdf),
        "--edition",
        "summer",
        "--publishedfileid",
        str(SAMPLE_ITEM_ID),
        "--auth-mode",
        "cached_login",
        "--receipt-out",
        str(receipt_out),
    ]

    def _make_receipt_stub(
        receipt: SteamCmdPublishReceipt,
    ) -> Callable[..., SteamCmdPublishReceipt]:
        def _stub(**_kw: object) -> SteamCmdPublishReceipt:
            return receipt

        return _stub

    # 1. Non-JSON stdout omits smoke_probe= when receipt.smoke_probe is None
    monkeypatch.setattr(
        publish_cmd_mod,
        "run_steamcmd_publish",
        _make_receipt_stub(
            SteamCmdPublishReceipt(
                edition="summer",
                auth_mode="cached_login",
                layout="dir",
                publishedfileid=SAMPLE_ITEM_ID,
                ok=True,
                exit_code=0,
                bootstrap_exit_code=0,
                success_confirmed=True,
                publishedfileid_confirmed=True,
                vdf_publishedfileid_matched=True,
                smoke_probe=None,
            )
        ),
    )
    rc_none = main(base_argv)
    cap_none = capsys.readouterr()
    assert rc_none == 0, cap_none.err
    assert "smoke_probe=" not in cap_none.out

    # 2. Non-JSON stdout appends smoke_probe=<status> when receipt.smoke_probe is present
    monkeypatch.setattr(
        publish_cmd_mod,
        "run_steamcmd_publish",
        _make_receipt_stub(
            SteamCmdPublishReceipt(
                edition="summer",
                auth_mode="cached_login",
                layout="dir",
                publishedfileid=SAMPLE_ITEM_ID,
                ok=True,
                exit_code=0,
                bootstrap_exit_code=0,
                success_confirmed=True,
                publishedfileid_confirmed=True,
                vdf_publishedfileid_matched=True,
                smoke_probe=SmokeProbeResult(
                    publishedfileid=SAMPLE_ITEM_ID,
                    status="verified",
                    verified=True,
                    strict=False,
                    pre_time_updated=1000,
                    post_time_updated=1050,
                    attempts=2,
                    http_status=200,
                    steam_result=1,
                ),
            )
        ),
    )
    rc_verified = main([*base_argv, "--smoke-probe"])
    cap_verified = capsys.readouterr()
    assert rc_verified == 0, cap_verified.err
    assert "smoke_probe=verified" in cap_verified.out

    # 3. Strict probe failure returns exit 1 and prints FAILED + smoke_probe=stale_timestamp
    monkeypatch.setattr(
        publish_cmd_mod,
        "run_steamcmd_publish",
        _make_receipt_stub(
            SteamCmdPublishReceipt(
                edition="summer",
                auth_mode="cached_login",
                layout="dir",
                publishedfileid=SAMPLE_ITEM_ID,
                ok=False,
                exit_code=0,
                bootstrap_exit_code=0,
                success_confirmed=True,
                publishedfileid_confirmed=True,
                vdf_publishedfileid_matched=True,
                error_summary="Strict smoke probe failed (stale_timestamp)",
                smoke_probe=SmokeProbeResult(
                    publishedfileid=SAMPLE_ITEM_ID,
                    status="stale_timestamp",
                    verified=False,
                    strict=True,
                    pre_time_updated=1000,
                    post_time_updated=1000,
                    attempts=5,
                    http_status=200,
                    steam_result=1,
                ),
            )
        ),
    )
    rc_strict_fail = main([*base_argv, "--strict-smoke-probe"])
    cap_strict_fail = capsys.readouterr()
    assert rc_strict_fail == 1
    assert "SteamCMD publish FAILED:" in cap_strict_fail.out
    assert "smoke_probe=stale_timestamp" in cap_strict_fail.out

    # 4. GITHUB_ACTIONS=true + --json + totp guard remains intact with --smoke-probe
    called_in_gha = False

    def fail_if_called(**_kw: object) -> SteamCmdPublishReceipt:
        nonlocal called_in_gha
        called_in_gha = True
        raise AssertionError("run_steamcmd_publish must not be called")

    monkeypatch.setattr(publish_cmd_mod, "run_steamcmd_publish", fail_if_called)
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    rc_gha = main(
        [
            "publish",
            "steamcmd-run",
            "--steamcmd",
            str(fake_exe),
            "--vdf",
            str(fake_vdf),
            "--edition",
            "summer",
            "--publishedfileid",
            str(SAMPLE_ITEM_ID),
            "--auth-mode",
            "totp",
            "--receipt-out",
            str(receipt_out),
            "--smoke-probe",
            "--json",
        ]
    )
    cap_gha = capsys.readouterr()
    assert rc_gha == 1
    assert "GITHUB_ACTIONS=true" in cap_gha.err
    assert called_in_gha is False

    # 5. Live build_parser() introspection: expected flags & zero credential/API-key flags
    parser = build_parser()

    def _find_subparser(
        root: argparse.ArgumentParser,
        name: str,
    ) -> argparse.ArgumentParser:
        for action in root._actions:  # pyright: ignore[reportPrivateUsage]
            choices = getattr(action, "choices", None)
            if isinstance(choices, dict) and name in choices:
                return cast(argparse.ArgumentParser, choices[name])
        raise AssertionError(f"Subparser {name!r} not found")

    def _long_flags(sub: argparse.ArgumentParser) -> set[str]:
        return {
            opt
            for action in sub._actions  # pyright: ignore[reportPrivateUsage]
            for opt in action.option_strings
            if opt.startswith("--") and opt != "--help"
        }

    publish_parser = _find_subparser(parser, "publish")
    smoke_probe_parser = _find_subparser(publish_parser, "smoke-probe")
    steamcmd_run_parser = _find_subparser(publish_parser, "steamcmd-run")
    local_sync_parser = _find_subparser(publish_parser, "local-sync")

    sp_flags = _long_flags(smoke_probe_parser)
    assert sp_flags == {
        "--publishedfileid",
        "--pre-time-updated",
        "--max-attempts",
        "--timeout",
        "--out",
        "--json",
    }

    for sub_name, flags in (
        ("steamcmd-run", _long_flags(steamcmd_run_parser)),
        ("local-sync", _long_flags(local_sync_parser)),
    ):
        assert {"--smoke-probe", "--no-smoke-probe", "--strict-smoke-probe"} <= flags, (
            f"publish {sub_name} missing tri-state smoke-probe flags: {flags}"
        )

    forbidden_credential_flags = {
        "--api-key",
        "--steam-api-key",
        "--web-api-key",
        "--password",
        "--steam-password",
        "--shared-secret",
        "--steam-shared-secret",
        "--config-vdf",
        "--token",
        "--secret",
    }
    for sub_name, sub_flags in (
        ("smoke-probe", sp_flags),
        ("steamcmd-run", _long_flags(steamcmd_run_parser)),
        ("local-sync", _long_flags(local_sync_parser)),
    ):
        overlap = sub_flags & forbidden_credential_flags
        assert overlap == set(), (
            f"publish {sub_name} must not expose credential/API-key flags: {overlap}"
        )


def test_smoke_probe_input_validators_and_detail_sanitization_edge_branches() -> None:
    """Cover numeric, Retry-After, endpoint allowlist, and detail truncation guard branches."""
    from ets2_realism.publish import smoke_probe as smoke_probe_mod

    val_backoff = smoke_probe_mod._validate_backoff_seconds  # pyright: ignore[reportPrivateUsage]
    for bad_backoff in ([True], [-1.0], [float("nan")], [float("inf")]):
        with pytest.raises(ValueError, match="backoff_seconds"):
            val_backoff(bad_backoff)

    parse_ra = smoke_probe_mod._parse_retry_after_seconds  # pyright: ignore[reportPrivateUsage]
    assert parse_ra({}) is None
    assert parse_ra({"Retry-After": "   "}) is None
    assert parse_ra({"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"}) is None
    assert parse_ra({"Retry-After": "-5"}) is None
    assert parse_ra({"Retry-After": "inf"}) is None
    assert parse_ra({"retry-after": "2.5"}) == 2.5

    val_timeout = smoke_probe_mod._validate_timeout_seconds  # pyright: ignore[reportPrivateUsage]
    for bad_timeout in (True, 0.0, -3.0, float("inf")):
        with pytest.raises(ValueError, match="timeout_seconds"):
            val_timeout(bad_timeout)

    val_endpoint = smoke_probe_mod._validate_endpoint_url  # pyright: ignore[reportPrivateUsage]
    for bad_url in (
        "",
        "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/\n",
        "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/?k=1",
        "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/#frag",
        "https://api.steampowered.com:8443/ISteamRemoteStorage/GetPublishedFileDetails/v1/",
    ):
        with pytest.raises(ValueError, match="endpoint_url does not match allowlist"):
            val_endpoint(bad_url)

    sanitize = smoke_probe_mod._sanitize_probe_detail  # pyright: ignore[reportPrivateUsage]
    long_sanitized = sanitize(
        "a\x00b\x7fc " + ("Z" * (smoke_probe_mod.MAX_SMOKE_PROBE_DETAIL_LEN + 50))
    )
    assert len(long_sanitized) <= smoke_probe_mod.MAX_SMOKE_PROBE_DETAIL_LEN
    assert "\x00" not in long_sanitized
    assert "\x7f" not in long_sanitized
