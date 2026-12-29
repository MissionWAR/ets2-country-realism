---
phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
fixed_at: 2026-12-27T17:25:00Z
review: 16-REVIEW.md
review_path: .planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-REVIEW.md
fix_scope: all
iteration: 1
findings_in_scope: 9
fixed: 9
skipped: 0
status: all_fixed
---

# Phase 16: Code Review Fix Report

**Fixed at:** 2026-12-27T17:25:00Z
**Source review:** `.planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-REVIEW.md`
**Fix scope:** `all`
**Iteration:** 1

**Summary:**
- Findings in scope: 9
- Fixed: 9
- Skipped: 0

## Fixes Applied

### CR-01: Uncaught `http.client.HTTPException` crashes probe, aborts uploads in Hook A, and drops confirmed upload receipts in Hook B

**Status:** fixed
**Files modified:** `src/ets2_realism/publish/smoke_probe.py`, `tests/test_publish_smoke_probe.py`, `tests/test_publish_steamcmd.py`
**Commit:** `b06ae0c`
**Applied fix:** Imported pure-stdlib `http.client` in `src/ets2_realism/publish/smoke_probe.py` (preserving AST leaf purity) and added `http.client.HTTPException` to the retryable exception tuple in `_execute_single_probe_attempt()`. Added offline regression tests covering `http.client.IncompleteRead` and `http.client.BadStatusLine` in one-shot and polling probe paths (`tests/test_publish_smoke_probe.py`) as well as Hook A (never aborts upload) and Hook B warn-only mode (returns `receipt.ok=True` and advances `state/published.json`) in `tests/test_publish_steamcmd.py`.

### WR-01: Misordered `time_updated is None` check misclassifies non-1 Steam item error results as `inaccessible_or_private`

**Status:** fixed
**Files modified:** `src/ets2_realism/publish/smoke_probe.py`, `tests/test_publish_smoke_probe.py`
**Commit:** `c119357`
**Applied fix:** Reordered `_parse_published_file_details_response()` so `if steam_result != 1:` is evaluated immediately after `if steam_result == 9:` and before `if time_updated is None:`. Added regression tests confirming `result=2`, `result=20`, and missing `result` without `time_updated` classify as `api_error` (failing fast on attempt 1), while `result=1` with missing/null `time_updated` remains `inaccessible_or_private`.

### WR-02: `_validate_endpoint_url()` allows WHATWG-stripped whitespace/CRLF and returns untainted raw string

**Status:** fixed
**Files modified:** `src/ets2_realism/publish/smoke_probe.py`, `tests/test_publish_smoke_probe.py`
**Commit:** `f259882`
**Applied fix:** Hardened `_validate_endpoint_url()` to reject empty inputs, any character with `ord(ch) <= 0x20 or ord(ch) == 0x7F`, and raw `'?'`/`'#'` delimiters, and to return the canonical `STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL` constant. Added regression tests for whitespace/CRLF/tab/DEL-tainted URLs, trailing `'?'`/`'#'`, and canonical host normalization.

### WR-03: Non-ASCII Latin-1 `Content-Length` header causes uncaught `ValueError` in `_default_steam_web_api_post()`

**Status:** fixed
**Files modified:** `src/ets2_realism/publish/smoke_probe.py`, `tests/test_publish_smoke_probe.py`
**Commit:** `ebddf5d`
**Applied fix:** Guarded `int(stripped_len)` in `_default_steam_web_api_post()` with `stripped_len.isascii() and stripped_len.isdigit()`. Added a regression test verifying Latin-1 superscript `Content-Length: "\u00b2"` falls back to bounded stream reading without raising `ValueError`.

### WR-04: `SteamCmdPublishReceipt._validate_ok_invariants()` does not verify `smoke_probe.publishedfileid` parity

**Status:** fixed
**Files modified:** `src/ets2_realism/publish/steamcmd.py`, `tests/test_publish_steamcmd.py`
**Commit:** `b569ceb`
**Applied fix:** Enforced `self.smoke_probe.publishedfileid == self.publishedfileid` inside `SteamCmdPublishReceipt._validate_ok_invariants()` whenever `self.smoke_probe is not None`. Added regression tests covering `ok=True`, `ok=False`, and JSON deserialization via `load_publish_receipt()`.

### WR-05: `_NoRedirectHandler` leaks underlying HTTP response socket `fp` when blocking `3xx` redirects

**Status:** fixed
**Files modified:** `src/ets2_realism/publish/smoke_probe.py`, `tests/test_publish_smoke_probe.py`
**Commit:** `b8837b2`
**Applied fix:** Added `_NoRedirectHandler._reject_redirect(fp, code)` using `contextlib.suppress(OSError)` to close `fp` defensively before raising `_RedirectBlockedError(code)`, and deduplicated `http_error_301..308` handlers. Extended redirect tests across all 301/302/303/307/308 codes to verify `fp.closed is True` for both `redirect_request()` and `http_error_30x()`.

### IN-01: `render_smoke_probe_result_text()` does not sanitize CR/LF or control characters in `result.detail`

**Status:** fixed
**Files modified:** `src/ets2_realism/publish/smoke_probe.py`, `tests/test_publish_smoke_probe.py`
**Commit:** `8826773`
**Applied fix:** Routed `result.detail` through `_sanitize_probe_detail()` inside `render_smoke_probe_result_text()` (omitting the `Detail:` line if control-only sanitization yields an empty string). Added a unit test verifying JSON-deserialized `SmokeProbeResult` with `\r\n`, `\t`, `\x00`, `\x1b`, and `\x7f` renders clean single-line LF-only output.

### IN-02: Repeated skipped `SmokeProbeResult` construction across 5 early returns in `run_steamcmd_publish()`

**Status:** fixed
**Files modified:** `src/ets2_realism/publish/steamcmd.py`
**Commit:** `a07cfdd`
**Applied fix:** Computed `skipped_probe = _make_skipped_smoke_probe(...) if smoke_probe else None` once after Hook A in `run_steamcmd_publish()` and reused `skipped_probe` across all five early-return failure paths and the post-`finally` failed-upload branch.

### WR-06: Generality without instantiation — unused `include_detail` parameter on `_format_smoke_probe_inline()`

**Status:** fixed: requires human verification (Category: necessity)
**Files modified:** `src/ets2_realism/publish/workflow_summary.py`
**Commit:** `0bc12d1`
**Applied fix:** Removed the unused `include_detail: bool = True` parameter from `_format_smoke_probe_inline()` and updated both call sites (`_format_receipt_summary_bullet()` and `render_publish_receipt_step_summary_markdown()`).

## Verification

**Environment:** Main checkout (`workflow.use_worktrees=false` in `.planning/config.json`) on branch `gsd/phase-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01`.

- `uv run --offline python -u -m pytest --no-cov tests/test_publish_smoke_probe.py tests/test_publish_steamcmd.py tests/test_workflow_summary.py tests/test_cli_scaffold.py` -> **204 passed** (0 failed)
- `uv run --offline python -u -m pytest --no-cov tests/test_publish_local_sync.py -k "smoke_probe or barrel"` -> **5 passed** (22 deselected, 0 failed)
- `uv run --offline ruff check` -> **All checks passed!** (0 errors)
- `uv run --offline ruff format --check` -> **170 files already formatted** (0 changes needed)
- `uv run --offline basedpyright` -> **0 errors, 0 warnings, 0 notes**

---

_Fixed: 2026-12-27T17:25:00Z_
_Fixer: the agent (gsd-code-fixer)_
_Iteration: 1_
