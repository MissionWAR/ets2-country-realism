---
phase: ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
verified: 2026-12-27T14:35:00Z
status: gaps_found
score: 8/12 must-haves verified
covered_files:
  - ".github/workflows/phase-a-release.yml"
  - ".github/workflows/workshop-spike.yml"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-01-PLAN.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-01-SUMMARY.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-02-PLAN.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-02-SUMMARY.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-03-PLAN.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-03-SUMMARY.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-04-PLAN.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-04-SUMMARY.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-05-PLAN.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-05-SUMMARY.md"
  - "docs/CLI_REFERENCE.md"
  - "src/ets2_realism/cli/publish_cmd.py"
  - "src/ets2_realism/publish/__init__.py"
  - "src/ets2_realism/publish/local_sync.py"
  - "src/ets2_realism/publish/smoke_probe.py"
  - "src/ets2_realism/publish/steamcmd.py"
  - "src/ets2_realism/publish/workflow_summary.py"
  - "tests/test_publish_local_sync.py"
  - "tests/test_publish_smoke_probe.py"
  - "tests/test_publish_steamcmd.py"
  - "tests/test_publish_workflow.py"
  - "tests/test_workflow_summary.py"
covered_digest: "v5:sha256:74a758dfe30741ba8724b9ed6949f9346e81e4ce3634bdb09933d64e8c5996e2"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "run_post_upload_smoke_probe() handles transient HTTP 429/5xx/timeouts/connection/HTTP-protocol errors cleanly within the 5-attempt retry budget without crashing, and classifies non-1 Steam item error codes cleanly as api_error (PROBE-01 / D-06, D-08, D-09)."
    status: failed
    reason: "CR-01 (BLOCKER): _execute_single_probe_attempt() catches only (TimeoutError, urllib.error.URLError, OSError) and does not catch http.client.HTTPException (IncompleteRead, BadStatusLine, LineTooLong), which urllib.request raises directly without wrapping in URLError/OSError (reproduced live: IncompleteRead escapes uncaught). WR-01 (WARNING): _parse_published_file_details_response() checks time_updated is None before steam_result != 1, misclassifying Steam error codes like result=2/result=20 as inaccessible_or_private instead of api_error (reproduced live: result=2 -> inaccessible_or_private)."
    artifacts:
      - path: "src/ets2_realism/publish/smoke_probe.py"
        issue: "Lines 559-568 omit http.client.HTTPException from retryable exception tuple; lines 491-514 check time_updated is None before steam_result != 1."
    missing:
      - "Import stdlib http.client in src/ets2_realism/publish/smoke_probe.py and catch http.client.HTTPException in _execute_single_probe_attempt() as a retryable_error."
      - "Reorder _parse_published_file_details_response() so steam_result != 1 (after steam_result == 9) is checked before time_updated is None."
      - "Add offline regression tests in tests/test_publish_smoke_probe.py for http.client.IncompleteRead, http.client.BadStatusLine, and non-1 Steam result=2/result=20 error classification."
  - truth: "run_steamcmd_publish() never aborts uploads on pre-upload probe errors (Hook A) and never loses confirmed receipts or blocks state/published.json advancement on transient Steam Web API errors in warn-by-default mode (Hook B, PROBE-02 / D-06, D-13)."
    status: failed
    reason: "Downstream impact of CR-01 and WR-03: an uncaught http.client.HTTPException (IncompleteRead/BadStatusLine) or Latin-1 Content-Length ValueError from publish/smoke_probe.py escapes Hook A (steamcmd.py:728, aborting upload before SteamCMD starts) and escapes Hook B (steamcmd.py:1031) plus cli/publish_cmd.py::_handle_publish_steamcmd_run() (line 600) after a confirmed upload even when strict_smoke_probe=False, skipping --receipt-out, preventing state/published.json advancement, and falsely triggering workshop-publish-alert in Cloud Phase B."
    artifacts:
      - path: "src/ets2_realism/publish/smoke_probe.py"
        issue: "Uncaught http.client.HTTPException (line 559) and non-ASCII Content-Length ValueError (line 372) escape query_published_file_details() and run_post_upload_smoke_probe()."
      - path: "src/ets2_realism/publish/steamcmd.py"
        issue: "Lines 728 and 1031 rely on smoke_probe.py returning SmokeProbeResult rather than raising transport-layer HTTPException/ValueError."
    missing:
      - "Fix CR-01 and WR-03 in publish/smoke_probe.py and add integration regression tests in tests/test_publish_steamcmd.py verifying IncompleteRead in Hook A never aborts upload and IncompleteRead in Hook B warn-only still returns receipt.ok=True and advances state/published.json."
  - truth: "query_published_file_details() enforces an exact allowlist for https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/, blocks HTTP 3xx redirects without leaking sockets, and caps response reads safely at <= 256 KiB (PROBE-01 / D-05 / T-16-01, T-16-02)."
    status: failed
    reason: "WR-02: _validate_endpoint_url() accepts WHATWG-stripped whitespace/CRLF (e.g. '  https://api.steampowered.com/.../v1/\\r\\n') and returns the untainted raw string instead of rejecting it (reproduced live). WR-03: _default_steam_web_api_post() calls int(stripped_len) guarded only by .isdigit() without .isascii(), raising uncaught ValueError on Latin-1 superscript Content-Length bytes like '\\u00b2' (reproduced live). WR-05: _NoRedirectHandler raises _RedirectBlockedError without closing response stream fp (reproduced live: fp.closed is False)."
    artifacts:
      - path: "src/ets2_realism/publish/smoke_probe.py"
        issue: "_validate_endpoint_url() (lines 271-289) permits control/whitespace/trailing '?' or '#'; _default_steam_web_api_post() (lines 369-376) lacks .isascii(); _NoRedirectHandler (lines 128-196) does not close fp."
    missing:
      - "Reject control/whitespace characters and '?'/'#' in _validate_endpoint_url() and return canonical STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL."
      - "Require stripped_len.isascii() and stripped_len.isdigit() before int(stripped_len) in _default_steam_web_api_post()."
      - "Close fp safely in _NoRedirectHandler before raising _RedirectBlockedError, and add regression tests for WR-02, WR-03, and WR-05."
  - truth: "SteamCmdPublishReceipt._validate_ok_invariants() prevents tampered strict-mode receipts (including mismatched publishedfileid) from passing validation and advancing state/published.json (PROBE-02 / D-14 / T-16-07)."
    status: failed
    reason: "WR-04: SteamCmdPublishReceipt._validate_ok_invariants() checks strict unverified ok=True but never checks self.smoke_probe.publishedfileid == self.publishedfileid (reproduced live: receipt for item 3677355841 accepted strict verified smoke_probe for item 999 with ok=True)."
    artifacts:
      - path: "src/ets2_realism/publish/steamcmd.py"
        issue: "Lines 233-256 omit cross-field publishedfileid parity check when self.smoke_probe is not None."
    missing:
      - "Enforce self.smoke_probe.publishedfileid == self.publishedfileid in SteamCmdPublishReceipt._validate_ok_invariants() whenever self.smoke_probe is not None, with a unit test in tests/test_publish_steamcmd.py."
---

# Phase 16: Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`) Verification Report

**Phase Goal:** Maintainer and automated workflows receive read-only, zero-dependency post-upload Steam Workshop visibility confirmation proving live `time_updated` advanced after `workshop_build_item` without risking TOTP expiry, weakening AST DAG isolation walls, or rolling back confirmed uploads on transient CDN lag.
**Verified:** 2026-12-27T14:35:00Z
**Status:** gaps_found
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Pure stdlib leaf `src/ets2_realism/publish/smoke_probe.py` uses only Python stdlib + `pydantic` with zero internal `ets2_realism.*`, `httpx`, `openpyxl`, `logging`, or `print()` violations, zero `pyproject.toml`/`uv.lock` changes, RUF022 3-group `__all__`, and preserves `publish/ -/-> {httpx, fetch}` in `test_phase5_ast_dag_isolation_walls` (ROADMAP SC-1 / D-05). | ✓ VERIFIED | Direct inspection of [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L1-L58); `test_publish_smoke_probe_ast_purity_and_ruf022_all` and `test_phase5_ast_dag_isolation_walls` pass; `git diff --name-only 5fe044aa..HEAD -- pyproject.toml uv.lock` is empty. |
| 2 | `query_published_file_details()` enforces an exact allowlist for `https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/`, uses `ssl.create_default_context()`, blocks HTTP `3xx` redirects cleanly without socket leaks, caps response reads at `<= 256 KiB`, sends zero auth headers/API keys, and exposes injectable transport/clock/sleeper callables (ROADMAP SC-1 / D-05 / T-16-01, T-16-02). | ✗ FAILED | Direct inspection & live Python reproduction against [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L128-L380): `WR-02` allows `"  https://api.steampowered.com/.../v1/\r\n"` past `_validate_endpoint_url()`; `WR-03` raises uncaught `ValueError` on Latin-1 `Content-Length: '\u00b2'`; `WR-05` leaves `fp` unclosed (`fp.closed == False`) when blocking `3xx` redirects. |
| 3 | `run_post_upload_smoke_probe()` defaults to 5 attempts with `[3, 6, 12, 24]`s backoff (`45s` cap) and `10.0s` timeout, handles transient HTTP `429`/`5xx`/timeouts/connection/HTTP-protocol errors cleanly with bounded `Retry-After` clamping, fails fast on `result == 9`/missing `time_updated` as `inaccessible_or_private` while classifying other non-1 Steam errors as `api_error`, enforces exact `post > pre` and `post >= upload_started_epoch - 120` boundaries, and propagates `KeyboardInterrupt` (ROADMAP SC-1 / D-06..D-09). | ✗ FAILED | **BLOCKER (`CR-01`)** & **WARNING (`WR-01`)** reproduced live against [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L491-L568): `_execute_single_probe_attempt()` omits `http.client.HTTPException`, so `http.client.IncompleteRead` / `BadStatusLine` crashes uncaught (`CR01_UNCAUGHT: IncompleteRead`); `_parse_published_file_details_response()` checks `time_updated is None` before `steam_result != 1`, misclassifying `result=2` as `inaccessible_or_private` instead of `api_error` (`WR01_STATUS: inaccessible_or_private`). |
| 4 | Frozen strict `SmokeProbeResult` (`ConfigDict(strict=True, frozen=True, extra='forbid')`) enforces all 6 statuses, cross-validates `verified == (status == 'verified')`, caps `detail` at `<= 200` chars with zero raw HTTP HTML leakage, and serializes to canonical UTF-8 no-BOM LF sorted JSON (D-11). | ✓ VERIFIED | Direct inspection of [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L79-L108) and `serialize_smoke_probe_result_bytes()`; `test_smoke_probe_result_dto_strict_validation_and_invariants` passes. (Minor `IN-01`: `render_smoke_probe_result_text()` does not strip `\r` if present in a deserialized `detail`.) |
| 5 | `SteamCmdPublishReceipt` (`schema_version: 1`) adds backward-compatible `smoke_probe: SmokeProbeResult | None = None`, enforces tamper-resistant strict-probe invariants before `finalize_published_ledger()`, and `publish/__init__.py` exports all 15 `smoke_probe` symbols in RUF022 3-group order while `steamcmd.__all__` stays ASCII-sorted (ROADMAP SC-2 / D-11, D-12, D-14 / T-16-07). | ✗ FAILED | v2.0 compat, strict unverified `ok=True` rejection, and RUF022 barrel exports pass (`tests/test_publish_steamcmd.py`, `tests/test_publish_local_sync.py`), **but `WR-04` reproduced live against [steamcmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/steamcmd.py#L233-L256):** `_validate_ok_invariants()` does not validate `smoke_probe.publishedfileid == self.publishedfileid` (`WR04_ACCEPTED_MISMATCH_ID: 3677355841 999`). |
| 6 | `run_steamcmd_publish()` defaults to `smoke_probe=False`, rejects `strict_smoke_probe=True` when `smoke_probe=False`, captures pre-upload `time_updated` strictly before `steamcmd +quit` and `mint_steam_totp()` (never aborting upload on pre-query error), shreds `0600` secrets & removes `work_dir` in `finally:` before post-upload polling, attaches `status='skipped'` on failed uploads, keeps `receipt.ok=True` and advances `state/published.json` on warn-only errors, and flips `receipt.ok=False` (retaining 5 SteamCMD proofs `True`, blocking `finalize_published_ledger()`) only under `strict_smoke_probe=True` (ROADMAP SC-2 / D-01, D-06, D-07, D-10, D-12, D-13). | ✗ FAILED | Pre-TOTP/post-shred ordering, `skipped` across 7 failure modes, clock-skew fallback, and warn/strict ledger tests pass for mocked `URLError`/`TimeoutError`/HTTP statuses, **but `CR-01` (and `WR-03`) breaks Hook A and Hook B guarantees:** a transient `http.client.IncompleteRead`/`BadStatusLine` in Hook A ([steamcmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/steamcmd.py#L728)) aborts upload before SteamCMD runs, and in Hook B ([steamcmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/steamcmd.py#L1031)) crashes out of `run_steamcmd_publish()` and `_handle_publish_steamcmd_run()` ([publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L600)) after a confirmed upload even in warn-only mode, losing `--receipt-out` and blocking `state/published.json` advancement. |
| 7 | `publish/workflow_summary.py` renders compact sanitized allowlisted smoke-probe telemetry across `receipt-summary`, `pr-body`, and `alert-issue` via `_sanitize_markdown_inline()` (`<=160`/`<=240` chars, LF-only) and omits it cleanly when `smoke_probe is None` for v2.0 parity (ROADMAP SC-3 / D-15). | ✓ VERIFIED | Direct inspection of [workflow_summary.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/workflow_summary.py#L212-L265) and [workflow_summary.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/workflow_summary.py#L658-L662); all `tests/test_workflow_summary.py` smoke-probe and sanitization tests pass. (Non-blocking `WR-06` unused `include_detail` parameter logged in Anti-Patterns.) |
| 8 | `publish/local_sync.py` records `smoke_probe`/`strict_smoke_probe` on `LocalSyncSummary`, defaults `smoke_probe=False`, rejects `strict_smoke_probe=True` when `smoke_probe=False`, dispatches zero HTTP calls on `--dry-run`, gate-blocked, `skipped_unchanged`, and `skipped_not_targeted`, isolates strict partial-edition failures cleanly, and renders compact `smoke_probe=` tokens in `render_local_sync_summary_text()` omitted when `None` (ROADMAP SC-3 / D-01, D-10, D-13, D-14, D-15). | ✓ VERIFIED | Direct inspection of [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py#L100-L120), [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py#L465-L931), and `5 passed` in `tests/test_publish_local_sync.py -k 'smoke_probe or barrel'`. |
| 9 | Standalone `ets2-realism publish smoke-probe` CLI supports `--publishedfileid`, optional `--pre-time-updated`, `--max-attempts`, `--timeout`, `--json`, and atomic `--out`, maps exit `0`/`1`, and defines zero credential/API-key flags (ROADMAP SC-3 / D-03, D-04). | ✓ VERIFIED | Direct inspection of [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L422-L463) and [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L1348-L1393); `test_cli_publish_smoke_probe_standalone_and_flag_matrix` and live `build_parser()` zero-secret introspection pass. (Inherits `CR-01` crash fix from Truth 3.) |
| 10 | Tri-state `--smoke-probe`/`--no-smoke-probe`/`--strict-smoke-probe` flags on `publish local-sync` (default enabled) and `publish steamcmd-run` (default disabled) reject `--no-smoke-probe --strict-smoke-probe` with exit `1` and implicitly enable `smoke_probe=True` on bare `--strict-smoke-probe` (ROADMAP SC-3 / D-01, D-02). | ✓ VERIFIED | Direct inspection of `_resolve_smoke_probe_flags()` in [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L404-L419) and `BooleanOptionalAction(default=None)` registration; full matrix verified in `tests/test_publish_smoke_probe.py`. |
| 11 | `docs/CLI_REFERENCE.md` documents `publish smoke-probe` (TOC, Command Overview, options, exit behavior, examples) plus `--smoke-probe`, `--no-smoke-probe`, and `--strict-smoke-probe` on both `publish steamcmd-run` and `publish local-sync` in UTF-8 no-BOM LF-only encoding, passing `tests/test_docs_sync.py` and `tests/test_license_taint_gate.py` (ROADMAP SC-3 / PROBE-03). | ✓ VERIFIED | Direct inspection of [CLI_REFERENCE.md](file:///D:/CODE/Ets2%20Mod%20V2/docs/CLI_REFERENCE.md#L33-L45), [CLI_REFERENCE.md](file:///D:/CODE/Ets2%20Mod%20V2/docs/CLI_REFERENCE.md#L739-L742), and [CLI_REFERENCE.md](file:///D:/CODE/Ets2%20Mod%20V2/docs/CLI_REFERENCE.md#L835-L895); `test_cli_reference_matches_live_build_parser_version_commands_and_options`, taint tests, and `ets2-realism audit taint --json` (`0` violations) pass. |
| 12 | `.github/workflows/phase-a-release.yml` (`publish-workshop-summer`, `publish-workshop-winter`) and `.github/workflows/workshop-spike.yml` (`publish-sandbox`) forward warn-only `--smoke-probe` (never `--strict-smoke-probe`, zero `STEAM_WEB_API_KEY`), keeping `finalize-release` `workshop-publish-alert` triggers strictly on hard failures and passing all `tests/test_publish_workflow.py` security/contract gates (ROADMAP SC-4 / D-16, D-17). | ✓ VERIFIED | Direct inspection of [phase-a-release.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/phase-a-release.yml#L364-L376), [phase-a-release.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/phase-a-release.yml#L517-L529), [phase-a-release.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/phase-a-release.yml#L738-L747), and [workshop-spike.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/workshop-spike.yml#L177-L188); all `tests/test_publish_workflow.py` tests pass. (Note: indirect `CR-01` crash flipping a Cloud Phase B job to `failure` is closed by fixing Truth 3 / Truth 6.) |

**Score:** 8/12 truths verified (0 present, behavior-unverified)

### Prohibitions Review (ADR-550 D3/D4)

All 6 `must_haves.prohibitions` across `16-01-PLAN.md`–`16-05-PLAN.md` are `verification: judgment` negative checks:

| Plan / Req | Category | Prohibition Statement | Verification Status |
| --- | --- | --- | --- |
| `16-01` (`PROBE-01`) | `values` | MUST NOT require or transmit Steam Web API keys (`STEAM_WEB_API_KEY`), `Authorization` headers, or cookies. | ⚠️ **unverified-prohibition — human review recommended** (automated checks pass: `_build_request_payload()` sends only `Content-Type`/`Accept`/`User-Agent`, zero `STEAM_WEB_API_KEY` in codebase/workflows). |
| `16-02` (`PROBE-02`) | `safety` | MUST NOT roll back confirmed SteamCMD uploads or block `state/published.json` advancement on transient Steam Web API lag in default warn-only mode (`strict_smoke_probe=False`). | ✗ **FAILED (`CR-01` / `WR-03`)** — uncaught `http.client.HTTPException` (e.g., `IncompleteRead`/`BadStatusLine`) or Latin-1 `Content-Length` `ValueError` in Hook B crashes after a confirmed upload even when `strict_smoke_probe=False`, skipping `--receipt-out` and blocking ledger advancement. |
| `16-02` (`PROBE-02`) | `safety` | MUST NOT dispatch any outbound HTTP requests to `api.steampowered.com` when `smoke_probe=False` or after a failed SteamCMD upload. | ⚠️ **unverified-prohibition — human review recommended** (automated checks pass across `smoke_probe=False` and all 7 SteamCMD failure modes in `tests/test_publish_steamcmd.py`). |
| `16-03` (`PROBE-02`) | `safety` | MUST NOT dispatch any outbound HTTP requests to `api.steampowered.com` during `--dry-run`, gate-blocked, `skipped_unchanged`, or `skipped_not_targeted` runs in `run_local_workshop_sync()`. | ⚠️ **unverified-prohibition — human review recommended** (automated checks pass in `test_local_sync_smoke_probe_zero_http_bypasses_dry_run_gate_and_skips`). |
| `16-04` (`PROBE-03`) | `values` | MUST NOT add any credential or Steam Web API key CLI flags (`--api-key`, `--password`, `--shared-secret`, `--token`) to `publish smoke-probe`, `publish steamcmd-run`, or `publish local-sync`. | ⚠️ **unverified-prohibition — human review recommended** (automated live `build_parser()` introspection passes). |
| `16-05` (`PROBE-03`) | `transparency` | MUST NOT open or retain the `workshop-publish-alert` GitHub issue solely because of a warn-only smoke-probe warning in `.github/workflows/phase-a-release.yml`. | ✗ **INDIRECTLY AT RISK (`CR-01`)** — YAML `if:` triggers in `finalize-release` are strictly hard-failure-gated, but an uncaught `http.client.HTTPException` during warn-only `--smoke-probe` crashes the upload job (`result == 'failure'`), which would falsely open `workshop-publish-alert` until `CR-01` is fixed. |

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `src/ets2_realism/publish/smoke_probe.py` | Pure stdlib + pydantic leaf, SSRF/redirect/256 KiB hardened transport, polling state machine, DTO & formatters | ✗ FAILED (`CR-01`, `WR-01`, `WR-02`, `WR-03`, `WR-05`) | Exists, substantive (882 lines), AST-pure, wired; fails on uncaught `http.client.HTTPException`, misordered `steam_result != 1`, WHATWG whitespace/CRLF URL pass-through, non-ASCII `Content-Length` `ValueError`, and unclosed `fp` in `_NoRedirectHandler`. |
| `src/ets2_realism/publish/steamcmd.py` | `SteamCmdPublishReceipt.smoke_probe`, strict-probe invariants, pre-TOTP / post-shred hooks | ✗ FAILED (`WR-04` + `CR-01` downstream) | Exists, substantive, wired; `_validate_ok_invariants()` omits `smoke_probe.publishedfileid == self.publishedfileid`, and Hook A/B inherit `CR-01`/`WR-03` crash from `smoke_probe.py`. |
| `src/ets2_realism/publish/__init__.py` | RUF022 3-group barrel exports for all 15 `smoke_probe` symbols | ✓ VERIFIED | All 15 symbols imported and sorted in strict RUF022 3-group order; barrel tests pass. |
| `src/ets2_realism/publish/workflow_summary.py` | Sanitized allowlisted smoke-probe Markdown rendering (`receipt-summary`, `pr-body`, `alert-issue`) | ✓ VERIFIED | `_format_smoke_probe_inline()` wired across all 3 surfaces with `_sanitize_markdown_inline()` and `None` omission parity (`WR-06` unused `include_detail` param noted as warning). |
| `src/ets2_realism/publish/local_sync.py` | `LocalSyncSummary` flags, zero-HTTP dry-run/skip bypasses, warn/strict forwarding & text telemetry | ✓ VERIFIED | Implemented and verified by 5 passing tests in `tests/test_publish_local_sync.py`. |
| `src/ets2_realism/cli/publish_cmd.py` | `publish smoke-probe` subcommand + tri-state `--smoke-probe`/`--no-smoke-probe`/`--strict-smoke-probe` flags | ✓ VERIFIED | Implemented and verified by CLI matrix & parser introspection tests (`CR-01` fix in `smoke_probe.py` also protects CLI handlers). |
| `docs/CLI_REFERENCE.md` | Live-parser-synced docs for `publish smoke-probe` and all 3 flags on `steamcmd-run` / `local-sync` | ✓ VERIFIED | UTF-8 no-BOM LF-only; passes `tests/test_docs_sync.py` and `tests/test_license_taint_gate.py`. |
| `.github/workflows/phase-a-release.yml` & `.github/workflows/workshop-spike.yml` | Warn-only `--smoke-probe` forwarding with untouched `finalize-release` alert gating | ✓ VERIFIED | Verified directly in YAML and by `tests/test_publish_workflow.py`. |
| `tests/test_publish_smoke_probe.py`, `tests/test_publish_steamcmd.py`, `tests/test_workflow_summary.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_workflow.py` | Offline unit, integration, security, CLI & workflow contract test suites | ⚠️ PARTIAL (missing regression tests for `CR-01`, `WR-01`–`WR-05`) | Existing 132 targeted tests pass (`127 + 5`), but none cover `http.client.IncompleteRead`/`BadStatusLine`, `result=2`, CRLF URLs, Latin-1 `Content-Length`, `fp.close()`, or mismatched receipt `smoke_probe.publishedfileid`. |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `publish/smoke_probe.py` | `tests/test_cli_scaffold.py` | `test_phase5_ast_dag_isolation_walls` (`publish/ -/-> {httpx, fetch, merge, audit}`) | ✓ WIRED | Passes with 0 violations. |
| `publish/steamcmd.py` | `publish/smoke_probe.py` | Hook A `query_published_file_details()` & Hook B `run_post_upload_smoke_probe()` | ⚠️ PARTIAL | Hook order & secret shredding verified, but uncaught `http.client.HTTPException` / `ValueError` breaks failure containment across the call seam (`CR-01`, `WR-03`). |
| `publish/steamcmd.py` | `publish/ledger.py` | `SteamCmdPublishReceipt.ok=False` under strict failure blocking `finalize_published_ledger()` | ⚠️ PARTIAL | Warn vs strict advancement verified in `ledger.py:274-292`, but `WR-04` leaves cross-item `publishedfileid` tampering unguarded. |
| `publish/workflow_summary.py` | `publish/changelog.py` | `_sanitize_markdown_inline()` escaping `smoke_probe.status` & `smoke_probe.detail` | ✓ WIRED | Verified in `workflow_summary.py:217-230` and adversarial tests. |
| `publish/local_sync.py` | `publish/steamcmd.py` | `run_local_workshop_sync()` forwarding `smoke_probe`, `strict_smoke_probe`, `smoke_probe_transport` | ✓ WIRED | Verified in `local_sync.py:733-755` and `tests/test_publish_local_sync.py`. |
| `cli/publish_cmd.py` | `publish/smoke_probe.py` & `docs/CLI_REFERENCE.md` | `_handle_publish_smoke_probe()`, `_resolve_smoke_probe_flags()`, and `tests/test_docs_sync.py` | ✓ WIRED | All subcommands & options match live `build_parser()`. |
| `.github/workflows/{phase-a-release,workshop-spike}.yml` | `tests/test_publish_workflow.py` | `_extract_job_block()` assertions for warn-only `--smoke-probe` & alert-issue isolation | ✓ WIRED | Verified directly in YAML and passing contract tests. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| `publish/smoke_probe.py` | `SmokeProbeResult.post_time_updated` | Live stdlib HTTPS `POST` -> `_read_bounded_http_body()` -> `_parse_published_file_details_response()` | Yes (parsed from `response.publishedfiledetails[].time_updated`) | ✓ FLOWING |
| `publish/steamcmd.py` | `SteamCmdPublishReceipt.smoke_probe` | Hook A `pre_time_updated` + Hook B `run_post_upload_smoke_probe()` (or `_make_skipped_smoke_probe()`) | Yes (serialized into `--receipt-out` JSON) | ✓ FLOWING |
| `publish/workflow_summary.py` | `_format_smoke_probe_inline(receipt.smoke_probe)` | Loaded `SteamCmdPublishReceipt` -> `_sanitize_markdown_inline()` -> Markdown output | Yes (flows to `receipt-summary`, `pr-body`, `alert-issue`) | ✓ FLOWING |
| `publish/local_sync.py` | `LocalSyncSummary.{smoke_probe,strict_smoke_probe}` & edition `receipt.smoke_probe` | CLI/Python args + `run_steamcmd_publish()` receipts -> JSON & text summary | Yes (flows to stdout / `--out` / `--receipts-dir`) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Lint, format & strict type check | `cmd /c "uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright"` | `All checks passed!`, `170 files already formatted`, `0 errors, 0 warnings, 0 notes` (exit 0) | ✓ PASS |
| Fast Phase 16 unit, CLI, workflow, docs, taint & AST suite | `uv run --offline python -u -m pytest --no-cov tests/test_publish_smoke_probe.py tests/test_publish_workflow.py tests/test_docs_sync.py tests/test_license_taint_gate.py tests/test_cli_scaffold.py tests/test_publish_steamcmd.py tests/test_workflow_summary.py -k 'smoke_probe or ast_dag_isolation or cli_reference or workflow or barrel or receipt_v20 or receipt_strict or purity or taint' -q --tb=short` | `127 passed, 113 deselected in 19.58s` | ✓ PASS |
| Phase 16 `local_sync` integration & barrel tests | `uv run --offline python -u -m pytest --no-cov tests/test_publish_local_sync.py -k 'smoke_probe or barrel' -q --tb=short` | `5 passed, 22 deselected in 138.63s` | ✓ PASS |
| License taint CLI audit | `uv run --offline ets2-realism audit taint --json` | `files_scanned: 233, ok: true, violation_count: 0` (exit 0) | ✓ PASS |
| Debt-marker scan across all 14 Phase 16 files | `git grep -n -E '\b(TBD\|FIXME\|XXX\|TODO\|HACK\|PLACEHOLDER)\b' -- ...` | `0` matches (exit 1) | ✓ PASS |
| Empirical reproduction of `CR-01`, `WR-01`, `WR-02`, `WR-04` | `uv run --offline python -u -c "..."` (calling `query_published_file_details` & `SteamCmdPublishReceipt`) | `CR01_UNCAUGHT: IncompleteRead`, `WR01_STATUS: inaccessible_or_private steam_result: 2`, `WR02_ACCEPTED: api_error`, `WR04_ACCEPTED_MISMATCH_ID: 3677355841 999` | ✗ FAIL (defects confirmed) |
| Empirical reproduction of `WR-03`, `WR-05`, `IN-01` | `uv run --offline python -u -c "..."` (Latin-1 `Content-Length: '\u00b2'`, `_NoRedirectHandler`, CR in `detail`) | `WR03_UNCAUGHT_VALUEERROR`, `WR05_FP_CLOSED: False`, `IN01_HAS_CR: True` | ✗ FAIL (defects confirmed) |

### Probe Execution

N/A — Phase 16 declares no `scripts/*/tests/probe-*.sh` shell probes.

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `PROBE-01` | `16-01` | Pure stdlib `publish/smoke_probe.py` leaf (`urllib.request` + `ssl`, no-redirect, strict allowlist, bounded read, injectable transport/sleeper, zero new deps, AST wall, bounded polling & error handling) | ✗ BLOCKED | AST purity & happy/retry paths work, but `CR-01` (uncaught `http.client.HTTPException`), `WR-01` (`result != 1` ordering), `WR-02` (CRLF/whitespace URL allowlist), `WR-03` (Latin-1 `Content-Length` `ValueError`), and `WR-05` (unclosed redirect `fp`) must be closed. |
| `PROBE-02` | `16-02, 16-03` | Pre-TOTP capture & post-shred polling in `publish/steamcmd.py`, backward-compatible `SteamCmdPublishReceipt.smoke_probe`, warn-by-default non-rollback, strict-mode hard-fail, zero-HTTP dry-run/skip bypasses | ✗ BLOCKED | Pre-TOTP/post-shred ordering & zero-HTTP bypasses pass, but `CR-01`/`WR-03` violate warn-only non-rollback & Hook A non-abort invariants, and `WR-04` leaves cross-item `publishedfileid` tampering open in `_validate_ok_invariants()`. |
| `PROBE-03` | `16-03, 16-04, 16-05` | Sanitized telemetry in `workflow_summary.py` & `local_sync.py`, standalone `publish smoke-probe`, tri-state CLI flags, synced `docs/CLI_REFERENCE.md`, warn-only `--smoke-probe` in `phase-a-release.yml` & `workshop-spike.yml` | ⚠️ PARTIAL (blocked indirectly by `CR-01`) | All CLI, docs-sync, telemetry, and workflow contract checks pass; standalone `publish smoke-probe` and Cloud Phase B alert-issue isolation remain exposed to `CR-01` until `smoke_probe.py` catches `http.client.HTTPException`. |

**Orphaned requirements in `REQUIREMENTS.md` for Phase 16:** None (`PROBE-01`, `PROBE-02`, `PROBE-03` are all claimed and accounted for).

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| `src/ets2_realism/publish/smoke_probe.py` | 559–568 | Missing `http.client.HTTPException` in retryable `except` tuple (`CR-01`) | 🛑 Blocker | Uncaught `IncompleteRead`/`BadStatusLine` aborts Hook A upload, crashes Hook B after confirmed upload (losing `--receipt-out`, blocking ledger advancement, triggering false `workshop-publish-alert`), and crashes standalone `publish smoke-probe`. |
| `src/ets2_realism/publish/smoke_probe.py` | 369–376 | `stripped_len.isdigit()` without `.isascii()` (`WR-03`) | 🛑 Blocker | Latin-1 superscript byte (`0xB2`/`²`) in `Content-Length` raises uncaught `ValueError` crashing probe. |
| `src/ets2_realism/publish/smoke_probe.py` | 271–289 | `_validate_endpoint_url()` permits WHATWG-stripped whitespace/CRLF and returns raw string (`WR-02`) | ⚠️ Warning | Weakens `T-16-01` strict endpoint allowlist; whitespace/CRLF URLs reach `Request()` and trigger `http.client.InvalidURL`. |
| `src/ets2_realism/publish/smoke_probe.py` | 491–514 | `time_updated is None` checked before `steam_result != 1` (`WR-01`) | ⚠️ Warning | Non-1 Steam API errors (`result=2`, `result=20`, missing `result`) misclassified as `inaccessible_or_private` instead of `api_error`. |
| `src/ets2_realism/publish/steamcmd.py` | 233–256 | `_validate_ok_invariants()` omits `smoke_probe.publishedfileid == self.publishedfileid` (`WR-04`) | ⚠️ Warning | Tampered receipt JSON can pair verified strict `smoke_probe` from another Workshop item with `ok=True` (`T-16-07`). |
| `src/ets2_realism/publish/smoke_probe.py` | 128–196 | `_NoRedirectHandler` raises `_RedirectBlockedError` without closing `fp` (`WR-05`) | ⚠️ Warning | Leaks underlying HTTP response socket on blocked `3xx` redirects. |
| `src/ets2_realism/publish/workflow_summary.py` | 212–232 | Unused `include_detail: bool = True` parameter on `_format_smoke_probe_inline()` (`WR-06`) | ⚠️ Warning | Dead generality (`False` branch never instantiated anywhere). |
| `src/ets2_realism/publish/smoke_probe.py` | 865–882 | `render_smoke_probe_result_text()` interpolates `result.detail` without sanitizing `\r`/`\n` (`IN-01`) | ℹ️ Info | Deserialized `SmokeProbeResult.detail` containing `\r` breaks LF-only promise of text renderer. |
| `src/ets2_realism/publish/steamcmd.py` | 789–962 | Repeated 9-line `_make_skipped_smoke_probe(...)` conditional across 5 early returns (`IN-02`) | ℹ️ Info | Minor maintainability duplication in `run_steamcmd_publish()`. |

### Human Verification Required (Post-Gap-Closure UAT)

After the blocking code gaps above are fixed and re-verified, the following items will require end-of-phase human verification:

### 1. Live Steam Web API Public Workshop Item Smoke Probe (`PROBE-01` / `PROBE-03`)

**Test:** On a network-enabled host, run `uv run --offline ets2-realism publish smoke-probe --publishedfileid 3677355841 --json` (and optionally against Winter `3677360442`).
**Expected:** Exits `0`, emits canonical sorted JSON with `status: "verified"`, `verified: true`, `http_status: 200`, `steam_result: 1`, `post_time_updated > 0`, and zero credentials or API keys required.
**Why human:** Offline `pytest` runs with `-m "not live_network"` and injectable fake transports; verifying live Valve `api.steampowered.com` response parsing requires a real outbound HTTPS request.

### 2. ADR-550 D4 Judgment-Tier Prohibitions Sign-Off (`PROBE-01`, `PROBE-02`, `PROBE-03`)

**Test:** Review all 6 judgment-tier prohibitions (unauthenticated zero-API-key probe, non-rollback warn-by-default semantics after `CR-01`/`WR-03` fix, zero HTTP on `smoke_probe=False`/failed upload/`--dry-run`/skips, zero credential CLI flags, and zero warn-only `workshop-publish-alert` spam).
**Expected:** Confirm every prohibition holds cleanly after gap closure and re-verification.
**Why human:** ADR-550 D4 requires explicit human sign-off on `verification: judgment` prohibitions before marking the phase `passed`.

### Gaps Summary

Phase 16 delivers strong architectural foundations — `publish/smoke_probe.py` is AST-pure with zero new dependencies, pre-TOTP capture and post-shred polling ordering are verified, all 4 summary surfaces render sanitized allowlisted telemetry, standalone `publish smoke-probe` and tri-state CLI flags match `docs/CLI_REFERENCE.md` 100%, and both GitHub Actions workflows forward warn-only `--smoke-probe` cleanly (`132` targeted tests, `ruff`, `basedpyright`, and `ets2-realism audit taint` all pass).

However, direct codebase inspection and empirical live reproduction confirmed **1 critical blocker (`CR-01`) and 5 security/correctness warnings (`WR-01`–`WR-05`)** across `src/ets2_realism/publish/smoke_probe.py` and `src/ets2_realism/publish/steamcmd.py` (matching [16-REVIEW.md](file:///D:/CODE/Ets2%20Mod%20V2/.planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-REVIEW.md)):
1. **`CR-01` (BLOCKER):** `http.client.HTTPException` (`IncompleteRead`, `BadStatusLine`, `LineTooLong`) is uncaught in `_execute_single_probe_attempt()`, aborting uploads in Hook A and crashing Hook B after confirmed uploads even in warn-only mode (violating `PROBE-01`, `PROBE-02`, D-06, D-13, and indirect alert-issue isolation).
2. **`WR-03` (BLOCKER/WARNING):** Non-ASCII Latin-1 `Content-Length` digits (`\u00b2`) raise an uncaught `ValueError` in `_default_steam_web_api_post()`.
3. **`WR-02`, `WR-01`, `WR-05`:** `_validate_endpoint_url()` allows WHATWG-stripped whitespace/CRLF, `_parse_published_file_details_response()` misclassifies non-1 Steam error codes (`result=2`) as `inaccessible_or_private`, and `_NoRedirectHandler` leaks `fp` sockets on blocked `3xx` redirects.
4. **`WR-04`:** `SteamCmdPublishReceipt._validate_ok_invariants()` does not enforce `smoke_probe.publishedfileid == self.publishedfileid` (`T-16-07`).

Running `/gsd-code-review 16 --fix` (or a focused gap-closure pass addressing `CR-01`, `WR-01`–`WR-06`, and `IN-01`–`IN-02` with regression tests) will cleanly close all 4 gaps, after which re-verification can advance to end-of-phase UAT. (`16-VALIDATION.md` already has `nyquist_compliant: false` per `#7233`.)

---

_Verified: 2026-12-27T14:35:00Z_
_Verifier: the agent (gsd-verifier)_
