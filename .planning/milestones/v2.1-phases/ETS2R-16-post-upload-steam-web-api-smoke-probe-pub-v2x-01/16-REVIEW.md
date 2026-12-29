---
phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
reviewed: 2026-12-27T14:25:00Z
depth: deep
files_reviewed: 14
files_reviewed_list:
  - src/ets2_realism/publish/smoke_probe.py
  - src/ets2_realism/publish/steamcmd.py
  - src/ets2_realism/publish/__init__.py
  - src/ets2_realism/publish/workflow_summary.py
  - src/ets2_realism/publish/local_sync.py
  - src/ets2_realism/cli/publish_cmd.py
  - docs/CLI_REFERENCE.md
  - .github/workflows/phase-a-release.yml
  - .github/workflows/workshop-spike.yml
  - tests/test_publish_smoke_probe.py
  - tests/test_publish_steamcmd.py
  - tests/test_workflow_summary.py
  - tests/test_publish_local_sync.py
  - tests/test_publish_workflow.py
findings:
  critical: 1
  warning: 6
  info: 2
  total: 9
  necessity: 1
status: issues_found
---

# Phase 16: Code Review Report

**Reviewed:** 2026-12-27T14:25:00Z
**Depth:** deep
**Files Reviewed:** 14
**Status:** issues_found

## Summary

Deep cross-file review of Phase 16 (`ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01`) covering the pure-stdlib Steam Web API smoke-probe leaf (`publish/smoke_probe.py`), pre-TOTP / post-shred SteamCMD orchestration (`publish/steamcmd.py`), workflow/local telemetry renderers (`publish/workflow_summary.py`, `publish/local_sync.py`), CLI command/flag wiring (`cli/publish_cmd.py`, `docs/CLI_REFERENCE.md`), Cloud Phase B and hidden-item spike workflows (`.github/workflows/phase-a-release.yml`, `.github/workflows/workshop-spike.yml`), and 5 test suites.

**What holds up cleanly:**
- **AST DAG & dependency walls:** `publish/smoke_probe.py` is a true zero-internal-import leaf (stdlib + `pydantic` only; zero `httpx`, `fetch`, `merge`, `audit`, `cli`, `logging`, or `print()`). `publish/__init__.py` exports all 15 new symbols in RUF022 3-group order with zero cycles. `ruff check` and `basedpyright` pass with 0 errors.
- **Pre-TOTP & post-shred sequencing (`D-10`, `T-16-05`, `T-16-06`):** Hook A runs strictly before `work_dir` creation, `steamcmd +quit`, and `mint_steam_totp()`; `finally:` unconditionally shreds `0600` runscripts/`config.vdf` and deletes `work_dir` before Hook B polling begins.
- **CLI & CI/CD contracts (`D-01..D-04`, `D-15..D-17`, `T-16-08..T-16-13`):** Tri-state `--smoke-probe`/`--no-smoke-probe` + `--strict-smoke-probe` flag resolution, standalone `publish smoke-probe`, sanitized Markdown rendering across all 4 summary surfaces, zero-HTTP dry-run/skip bypasses, SHA-pinned workflow actions, job timeouts, build-once artifact promotion, warn-only `--smoke-probe` forwarding, and `workshop-publish-alert` isolation are cleanly wired.

**Key defects found (1 Critical / BLOCKER, 6 Warnings including 1 necessity finding, 2 Info):**
1. **`CR-01` (BLOCKER):** `_execute_single_probe_attempt()` does not catch `http.client.HTTPException` (`IncompleteRead`, `BadStatusLine`, `LineTooLong`), which Python's `urllib.request` raises raw without wrapping in `URLError` or `OSError`. A transient truncated/malformed CDN response aborts uploads during Hook A pre-probe (violating `D-06`), crashes Hook B after a **confirmed** upload even in warn-only mode (escaping `_handle_publish_steamcmd_run`, skipping `--receipt-out`, triggering false `workshop-publish-alert` / duplicate re-uploads, violating `D-13`), and crashes standalone `publish smoke-probe`.
2. **`WR-01` (WARNING):** `_parse_published_file_details_response()` checks `if time_updated is None:` before `if steam_result != 1:`, misclassifying Steam item error codes (`result: 2`, `result: 20`, or missing `result`) that omit `time_updated` as `inaccessible_or_private` instead of `api_error`.
3. **`WR-02` (WARNING):** `_validate_endpoint_url()` relies on WHATWG `urllib.parse.urlsplit()` (which strips `\t`/`\r`/`\n` and leading/trailing whitespace) and returns the unmodified raw string, permitting whitespace/CRLF-tainted URLs through allowlist validation into `urllib.request.Request()`.
4. **`WR-03` (WARNING):** `_default_steam_web_api_post()` uses `stripped_len.isdigit()` without `.isascii()`, so Latin-1 superscript bytes (`0xB2`/`0xB3`/`0xB9` -> `²`/`³`/`¹`) pass `.isdigit()` and raise an uncaught `ValueError` in `int()`.
5. **`WR-04` (WARNING):** `SteamCmdPublishReceipt._validate_ok_invariants()` does not verify `smoke_probe.publishedfileid == self.publishedfileid`, leaving a cross-field tampering gap against `T-16-07`.
6. **`WR-05` (WARNING):** `_NoRedirectHandler` raises `_RedirectBlockedError` without closing the HTTP response stream `fp`, leaking sockets on rejected `3xx` redirects.
7. **`WR-06` (WARNING, necessity):** `_format_smoke_probe_inline()` defines an unused `include_detail: bool = True` parameter whose `False` branch is never instantiated anywhere in the repository.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Uncaught `http.client.HTTPException` crashes probe, aborts uploads in Hook A, and drops confirmed upload receipts in Hook B

**Classification:** BLOCKER
**File:** `src/ets2_realism/publish/smoke_probe.py:559-568` (call chain: `src/ets2_realism/publish/steamcmd.py:728`, `src/ets2_realism/publish/steamcmd.py:1031`, `src/ets2_realism/publish/local_sync.py:752`, `src/ets2_realism/cli/publish_cmd.py:495`, `src/ets2_realism/cli/publish_cmd.py:500`, `src/ets2_realism/cli/publish_cmd.py:600`)
**Issue:** `_execute_single_probe_attempt()` only catches `(TimeoutError, urllib.error.URLError, OSError)` as retryable network failures. In Python stdlib `urllib.request.AbstractHTTPHandler.do_open()`, `h.getresponse()` and subsequent `resp.read()` inside `_read_bounded_http_body()` raise `http.client.HTTPException` subclasses (`http.client.IncompleteRead`, `http.client.BadStatusLine`, `http.client.LineTooLong`, etc.) **directly** without wrapping them in `URLError`, and `issubclass(http.client.HTTPException, OSError)` is `False`.

Because neither `run_steamcmd_publish()` nor `_handle_publish_steamcmd_run()` / `_handle_publish_smoke_probe()` catches `http.client.HTTPException`:
1. **Hook A (`steamcmd.py:728`):** A transient `IncompleteRead` or `BadStatusLine` from Steam's API aborts `run_steamcmd_publish()` before SteamCMD even runs, violating `D-06` ("never aborts the upload if the pre-query fails").
2. **Hook B (`steamcmd.py:1031`):** After a **confirmed** Workshop upload succeeds and secrets are shredded, a transient `IncompleteRead` or `BadStatusLine` escapes `run_post_upload_smoke_probe()`, `run_steamcmd_publish()`, and `cli/publish_cmd.py::_handle_publish_steamcmd_run()` (`except (OSError, ValueError, ValidationError)` at line 600) **even in warn-by-default mode** (`strict_smoke_probe=False`). `--receipt-out` is never written, the GitHub Actions publish job exits non-zero (falsely triggering `workshop-publish-alert` and preventing `state/published.json` advancement, causing duplicate re-uploads), and `run_local_workshop_sync()` aborts before `finalize_published_ledger()`, losing the confirmed receipt and skipping subsequent editions.
3. **Standalone CLI (`cli/publish_cmd.py:495,500`):** `ets2-realism publish smoke-probe` terminates with an unhandled traceback instead of emitting a sanitized `api_error` `SmokeProbeResult`.

**Fix:** Import stdlib `http.client` in `src/ets2_realism/publish/smoke_probe.py` (preserving pure stdlib leaf purity) and include `http.client.HTTPException` in the retryable exception tuple of `_execute_single_probe_attempt()`, plus add regression tests covering `http.client.IncompleteRead` and `http.client.BadStatusLine` in both one-shot and polling/SteamCMD paths:
```python
import http.client
...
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
```

## Warnings

### WR-01: Misordered `time_updated is None` check misclassifies non-1 Steam item error results as `inaccessible_or_private`

**Classification:** WARNING
**File:** `src/ets2_realism/publish/smoke_probe.py:491-514`
**Issue:** In `_parse_published_file_details_response()`, `if time_updated is None:` (line 498) runs **before** `if steam_result != 1:` (line 506):
```python
    if steam_result == 9:
        return _ParsedFileDetails(outcome="inaccessible_or_private", ...)
    if time_updated is None:
        return _ParsedFileDetails(outcome="inaccessible_or_private", ...)
    if steam_result != 1:
        return _ParsedFileDetails(outcome="api_error", ...)
```
When Steam's `GetPublishedFileDetails/v1/` returns any non-1 error `EResult` (such as `result=2` `k_EResultFail`, `result=8` `k_EResultInvalidParam`, `result=20` `k_EResultServiceUnavailable`) or a malformed entry missing `result` (`steam_result is None`), Steam omits `time_updated`. Because `time_updated is None` is checked first, all such API/protocol errors are misclassified as `inaccessible_or_private` instead of `api_error`, and the `if steam_result != 1:` branch is effectively unreachable for standard Steam error payloads.

**Fix:** Check `steam_result != 1` immediately after `steam_result == 9` and before `time_updated is None`:
```python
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
```

### WR-02: `_validate_endpoint_url()` allows WHATWG-stripped whitespace/CRLF and returns untainted raw string

**Classification:** WARNING
**File:** `src/ets2_realism/publish/smoke_probe.py:271-289`
**Issue:** `urllib.parse.urlsplit()` silently removes ASCII `\t`, `\r`, `\n` anywhere in the input and trims leading/trailing C0 controls and spaces per WHATWG URL parsing. Because `_validate_endpoint_url()` checks only `parsed` components and returns the raw `endpoint_url` unchanged, inputs such as `"  https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/\r\n"` or `"https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/?"` pass validation and are returned verbatim (verified live in Python 3.12). Passing a whitespace/CRLF-tainted URL to `urllib.request.Request()` then triggers `http.client.InvalidURL` inside `http.client` instead of being rejected at the allowlist boundary (`T-16-01`).

**Fix:** Reject any URL containing control/whitespace characters or differing from the canonical allowlisted URL (and return the canonical constant):
```python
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
```

### WR-03: Non-ASCII Latin-1 `Content-Length` header causes uncaught `ValueError` in `_default_steam_web_api_post()`

**Classification:** WARNING
**File:** `src/ets2_realism/publish/smoke_probe.py:369-376`
**Issue:** `_default_steam_web_api_post()` validates `Content-Length` using `if stripped_len.isdigit() and int(stripped_len) > MAX_SMOKE_PROBE_RESPONSE_BYTES:`. Because `http.client` decodes HTTP header values using ISO-8859-1 (`latin-1`), bytes `0xB2` (`²`), `0xB3` (`³`), and `0xB9` (`¹`) decode to Unicode superscript digits for which `str.isdigit()` returns `True` while `int(...)` raises `ValueError`. Since `ValueError` is not caught by `_execute_single_probe_attempt()`, a malformed `Content-Length` header containing those Latin-1 bytes crashes the probe instead of falling back to `_read_bounded_http_body()`. (Compare `src/ets2_realism/cli/publish_cmd.py:183`, which already guards `.isdigit()` with `.isascii()`.)

**Fix:** Require ASCII digits before calling `int()`:
```python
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
```

### WR-04: `SteamCmdPublishReceipt._validate_ok_invariants()` does not verify `smoke_probe.publishedfileid` parity

**Classification:** WARNING
**File:** `src/ets2_realism/publish/steamcmd.py:233-256`
**Issue:** `SteamCmdPublishReceipt._validate_ok_invariants()` enforces that `ok=True` cannot pair with `smoke_probe.strict=True` and `smoke_probe.verified=False`, but never checks that `self.smoke_probe.publishedfileid == self.publishedfileid`. A tampered or mismatched receipt JSON loaded via `load_publish_receipt()` (and consumed by `finalize_published_ledger()`) can embed a `verified=True, strict=True` `SmokeProbeResult` belonging to a completely different Workshop item ID while still passing strict Pydantic validation (`T-16-07`).

**Fix:** Enforce `publishedfileid` parity inside `SteamCmdPublishReceipt._validate_ok_invariants()` whenever `self.smoke_probe is not None`:
```python
        if (
            self.smoke_probe is not None
            and self.smoke_probe.publishedfileid != self.publishedfileid
        ):
            raise ValueError(
                f"SteamCmdPublishReceipt.smoke_probe.publishedfileid "
                f"({self.smoke_probe.publishedfileid}) does not match "
                f"receipt.publishedfileid ({self.publishedfileid})"
            )
```

### WR-05: `_NoRedirectHandler` leaks underlying HTTP response socket `fp` when blocking `3xx` redirects

**Classification:** WARNING
**File:** `src/ets2_realism/publish/smoke_probe.py:128-196`
**Issue:** When `opener.open()` encounters an HTTP `301`/`302`/`303`/`307`/`308` response, `urllib.request.HTTPErrorProcessor.http_response()` calls `_NoRedirectHandler.http_error_30x(req, fp, code, msg, headers)` without a `try/finally` closing `fp`. All six overridden methods ignore `fp` (`_ = (req, fp, msg, headers)`) and raise `_RedirectBlockedError(code)`, leaving the live `http.client.HTTPResponse` and its socket unclosed until garbage collection (producing `ResourceWarning` under `-W default`).

**Fix:** Close `fp` defensively in a shared helper method before raising `_RedirectBlockedError(code)` (which also deduplicates the 6 handler bodies):
```python
class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject all HTTP 3xx redirects without following Location headers."""

    @staticmethod
    def _reject_redirect(fp: object, code: int) -> NoReturn:
        close_fn = getattr(fp, "close", None)
        if callable(close_fn):
            with contextlib.suppress(OSError):
                close_fn()
        raise _RedirectBlockedError(code)

    def redirect_request(  # type: ignore[override]
        self,
        req: urllib.request.Request,
        fp: object,
        code: int,
        msg: str,
        headers: Mapping[str, str],
        newurl: str,
    ) -> urllib.request.Request | None:
        _ = (req, msg, headers, newurl)
        self._reject_redirect(fp, code)

    def http_error_301(  # type: ignore[override]
        self,
        req: urllib.request.Request,
        fp: object,
        code: int,
        msg: str,
        headers: Mapping[str, str],
    ) -> object:
        _ = (req, msg, headers)
        self._reject_redirect(fp, code)

    http_error_302 = http_error_301  # type: ignore[assignment]
    http_error_303 = http_error_301  # type: ignore[assignment]
    http_error_307 = http_error_301  # type: ignore[assignment]
    http_error_308 = http_error_301  # type: ignore[assignment]
```

### WR-06: Generality without instantiation — unused `include_detail` parameter on `_format_smoke_probe_inline()`

**Classification:** WARNING
**File:** `src/ets2_realism/publish/workflow_summary.py:212-232`
**Category:** necessity
**Issue:** Private helper `_format_smoke_probe_inline(probe: SmokeProbeResult, *, include_detail: bool = True)` introduces a boolean switch whose `False` branch is never instantiated anywhere in the repository. Both call sites (`src/ets2_realism/publish/workflow_summary.py:252` in `_format_receipt_summary_bullet()` and `src/ets2_realism/publish/workflow_summary.py:660` in `render_publish_receipt_step_summary_markdown()`) explicitly pass `include_detail=True`, and no test or external caller invokes `_format_smoke_probe_inline()` (`git grep _format_smoke_probe_inline`).

**Fix:** Remove the unused `include_detail` parameter and unconditionally format sanitized `probe.detail` when `probe.detail is not None`:
```python
def _format_smoke_probe_inline(probe: SmokeProbeResult) -> str:
    """Format allowlisted, Markdown-sanitized smoke-probe telemetry."""
    safe_status = _sanitize_markdown_inline(probe.status, max_len=_MAX_RECEIPT_FIELD_LEN)
    pre_str = str(probe.pre_time_updated) if probe.pre_time_updated is not None else "none"
    post_str = str(probe.post_time_updated) if probe.post_time_updated is not None else "none"
    summary = (
        f"`{safe_status}` "
        f"(pre=`{pre_str}` -> post=`{post_str}`, "
        f"attempts=`{probe.attempts}`, "
        f"strict=`{str(probe.strict).lower()}`)"
    )
    if probe.detail is not None:
        safe_detail = _sanitize_markdown_inline(
            probe.detail,
            max_len=_MAX_DIAGNOSTIC_LINE_LEN,
        )
        if safe_detail:
            summary = f"{summary}: {safe_detail}"
    return summary
```

## Info

### IN-01: `render_smoke_probe_result_text()` does not sanitize CR/LF or control characters in `result.detail`

**File:** `src/ets2_realism/publish/smoke_probe.py:865-882`
**Issue:** `render_smoke_probe_result_text()` promises a deterministic LF-terminated summary, but `SmokeProbeResult.detail` is only capped at `max_length=200` in Pydantic and does not forbid `\r`/`\n` when deserialized from JSON. Line 881 interpolates `result.detail` verbatim (`lines.append(f"Detail: {result.detail}")`), whereas `workflow_summary.py::_format_smoke_probe_inline()` sanitizes `probe.detail` before rendering.
**Fix:** Sanitize `result.detail` via `_sanitize_probe_detail(result.detail)` before appending the `Detail:` line.

### IN-02: Repeated skipped `SmokeProbeResult` construction across 5 early returns in `run_steamcmd_publish()`

**File:** `src/ets2_realism/publish/steamcmd.py:789-962`
**Issue:** The identical 9-line conditional `_make_skipped_smoke_probe(publishedfileid, strict=strict_smoke_probe, pre_time_updated=pre_time_updated) if smoke_probe else None` is duplicated across five early-return failure paths (`lines 789-797`, `821-829`, `862-870`, `922-930`, and `954-962`) inside the already lengthy `run_steamcmd_publish()` function.
**Fix:** Compute `skipped_probe = _make_skipped_smoke_probe(publishedfileid, strict=strict_smoke_probe, pre_time_updated=pre_time_updated) if smoke_probe else None` once after Hook A (before `try:`) and reuse `smoke_probe=skipped_probe` across all five early returns and the post-`finally` failed-upload branch.

---

_Reviewed: 2026-12-27T14:25:00Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_
