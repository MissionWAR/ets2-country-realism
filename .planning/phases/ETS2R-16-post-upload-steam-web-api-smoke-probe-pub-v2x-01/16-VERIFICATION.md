---
phase: ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
verified: 2026-12-27T17:44:00Z
status: human_needed
score: 12/12 must-haves verified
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
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-REVIEW-FIX.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-SECURITY.md"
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
covered_digest: "v5:sha256:044798ebc11587e44c4d6dac3fa2eb8de0b9ffc2014fa82818a30331e03b8c02"
behavior_unverified: 0
overrides_applied: 0
decision_coverage:
  honored: 17
  total: 17
  not_honored: []
re_verification:
  previous_status: gaps_found
  previous_score: 8/12
  gaps_closed:
    - "run_post_upload_smoke_probe() handles transient HTTP 429/5xx/timeouts/connection/HTTP-protocol errors cleanly within the 5-attempt retry budget without crashing, and classifies non-1 Steam item error codes cleanly as api_error (CR-01 commit b06ae0c, WR-01 commit c119357)."
    - "run_steamcmd_publish() never aborts uploads on pre-upload probe errors (Hook A) and never loses confirmed receipts or blocks state/published.json advancement on transient Steam Web API errors in warn-by-default mode (Hook B) (CR-01 commit b06ae0c, WR-03 commit ebddf5d, IN-02 commit a07cfdd)."
    - "query_published_file_details() enforces an exact allowlist for https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/, blocks HTTP 3xx redirects without leaking sockets, and caps response reads safely at <= 256 KiB (WR-02 commit f259882, WR-03 commit ebddf5d, WR-05 commit b8837b2)."
    - "SteamCmdPublishReceipt._validate_ok_invariants() prevents tampered strict-mode receipts (including mismatched publishedfileid) from passing validation and advancing state/published.json (WR-04 commit b569ceb)."
  gaps_remaining: []
  regressions: []
human_verification:
  - test: "On a network-enabled host, run `uv run --offline ets2-realism publish smoke-probe --publishedfileid 3677355841 --json` (and optionally against Winter `3677360442`)."
    expected: "Exits 0, emits canonical sorted UTF-8 no-BOM LF JSON with `status: \"verified\"`, `verified: true`, `http_status: 200`, `steam_result: 1`, `post_time_updated > 0`, and zero credentials or API keys required."
    why_human: "Offline pytest defaults to `-m \"not live_network\"` with injectable transports; verifying live Valve `api.steampowered.com` HTTPS response parsing requires a real outbound network request (`16-VALIDATION.md` Manual-Only Verifications)."
  - test: "Review and sign off all 6 ADR-550 D4 judgment-tier prohibitions across `16-01-PLAN.md`..`16-05-PLAN.md` (zero API keys/auth headers, warn-by-default non-rollback after CR-01/WR-03 fix, zero HTTP on `smoke_probe=False`/failed upload/`--dry-run`/skips, zero credential CLI flags, and zero warn-only `workshop-publish-alert` spam)."
    expected: "Confirm every prohibition holds cleanly in code and workflow configuration."
    why_human: "ADR-550 D4 requires explicit end-of-phase human sign-off on `verification: judgment` prohibitions before marking the phase `passed`."
  - test: "Confirm `WR-06` necessity sign-off (`16-REVIEW-FIX.md`, commit `0bc12d1`): removing the unused `include_detail: bool = True` parameter from `_format_smoke_probe_inline()` in `src/ets2_realism/publish/workflow_summary.py` matches intended telemetry behavior (always including sanitized `detail` when non-empty across `receipt-summary`, `pr-body`, and `alert-issue`)."
    expected: "Confirm the simplified signature `_format_smoke_probe_inline(probe: SmokeProbeResult) -> str` is appropriate and no future caller needs a `detail`-omitting toggle."
    why_human: "`16-REVIEW-FIX.md` flagged `WR-06` as `fixed: requires human verification (Category: necessity)`."
---

# Phase 16: Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`) Verification Report

**Phase Goal:** Maintainer and automated workflows receive read-only, zero-dependency post-upload Steam Workshop visibility confirmation proving live `time_updated` advanced after `workshop_build_item` without risking TOTP expiry, weakening AST DAG isolation walls, or rolling back confirmed uploads on transient CDN lag.
**Verified:** 2026-12-27T17:44:00Z
**Status:** human_needed
**Re-verification:** Yes — after code-review fixes (`16-REVIEW-FIX.md`, commits `b06ae0c`..`0bc12d1`, `9/9` fixed) and ASVS Level 2 security verification (`16-SECURITY.md`, `14/14` closed, `threats_open: 0`)

## Re-Verification Delta Summary

- **Previous status:** `gaps_found` (`8/12` truths verified; `4` gaps driven by `CR-01` and `WR-01`–`WR-05`).
- **All 9 code-review findings verified directly in codebase, via empirical Python spot-checks, and via offline pytest (`9/9` closed, `0` open in `16-REVIEW-DISPOSITION.md`):**
  - **`CR-01` (`b06ae0c`):** `src/ets2_realism/publish/smoke_probe.py` imports stdlib `http.client` (preserving AST leaf purity) and catches `http.client.HTTPException` alongside `(TimeoutError, urllib.error.URLError, OSError)` in `_execute_single_probe_attempt()` (`L560-571`). Verified empirically (`IncompleteRead` -> `api_error`, `verified=False`) and by `test_smoke_probe_catches_http_client_exceptions_as_retryable` + `test_run_steamcmd_publish_smoke_probe_handles_http_client_exceptions` (Hook A never aborts upload; Hook B warn-only keeps `receipt.ok=True` and advances `state/published.json`).
  - **`WR-01` (`c119357`):** `_parse_published_file_details_response()` checks `if steam_result != 1:` immediately after `if steam_result == 9:` and before `if time_updated is None:` (`smoke_probe.py:489-515`). Verified empirically (`result=2` -> `api_error`) and by `test_smoke_probe_non_one_or_missing_result_without_timestamp_classifies_as_api_error`.
  - **`WR-02` (`f259882`):** `_validate_endpoint_url()` rejects empty input, any `ord(ch) <= 0x20 or ord(ch) == 0x7F`, and raw `'?'`/`'#'`, returning the canonical `STEAM_WEB_API_PUBLISHED_FILE_DETAILS_URL` constant (`smoke_probe.py:216-237`). Verified empirically (whitespace/CRLF rejected; uppercase host canonicalized) and by `test_smoke_probe_rejects_disallowed_endpoint_before_transport` + `test_smoke_probe_validate_endpoint_returns_canonical_url`.
  - **`WR-03` (`ebddf5d`):** `_default_steam_web_api_post()` guards `int(stripped_len)` with `stripped_len.isascii() and stripped_len.isdigit()` (`smoke_probe.py:310-316`). Verified empirically (Latin-1 `Content-Length: '\u00b2'` falls back cleanly to bounded stream reading without `ValueError`) and in `test_smoke_probe_default_transport_rejects_oversized_content_length_and_sanitizes_http_error`.
  - **`WR-04` (`b569ceb`):** `SteamCmdPublishReceipt._validate_ok_invariants()` enforces `self.smoke_probe.publishedfileid == self.publishedfileid` whenever `self.smoke_probe is not None` (`steamcmd.py:241-248`). Verified empirically (mismatched `3677355841` vs `999` raises `ValidationError`) and by `test_steamcmd_publish_receipt_rejects_mismatched_smoke_probe_publishedfileid` (`ok=True`, `ok=False`, and `load_publish_receipt()`).
  - **`WR-05` (`b8837b2`):** `_NoRedirectHandler._reject_redirect(fp, code)` closes `fp` via `contextlib.suppress(OSError)` before raising `_RedirectBlockedError(code)`, deduplicating `http_error_301..308` (`smoke_probe.py:124-159`). Verified empirically (`fp.closed == True` on 302) and across all 5 `3xx` codes in `test_smoke_probe_no_redirect_handler_blocks_3xx`.
  - **`WR-06` (`0bc12d1`):** Removed unused `include_detail: bool = True` parameter from `_format_smoke_probe_inline()` in `src/ets2_realism/publish/workflow_summary.py` (`L211-230`), updating both call sites (`L248`, `L654`). Signature verified empirically (`['probe']`); surfaced for human necessity sign-off per `16-REVIEW-FIX.md`.
  - **`IN-01` (`8826773`):** `render_smoke_probe_result_text()` routes `result.detail` through `_sanitize_probe_detail()` and omits `Detail:` when sanitization yields an empty string (`smoke_probe.py:859-862`). Verified empirically (`\r` stripped, single-line `Detail: foo bar`) and in `tests/test_publish_smoke_probe.py`.
  - **`IN-02` (`a07cfdd`):** `run_steamcmd_publish()` computes `skipped_probe` once after Hook A (`steamcmd.py:732-740`) and reuses it across all 5 early-return failure paths and the post-`finally` failed-upload branch (`L805, 829, 862, 916, 940, 1005`).
- **ASVS Level 2 security verification (`16-SECURITY.md`):** `14/14` threats closed (`T-16-01`..`T-16-13`, `T-16-SC`), `threats_open: 0`, `status: verified`.
- **Regressions:** None (`256 passed in 92.62s` across 7 core test suites + `5 passed` in `tests/test_publish_local_sync.py -k "smoke_probe or barrel"` = `261` passing tests; `ruff check`, `ruff format --check`, `basedpyright`, and `ets2-realism audit taint --json` all passed with `0` errors and `0` violations).
- **Remaining gate before `passed`:** `3` end-of-phase human verification items (live Steam Web API public item smoke probe, ADR-550 D4 judgment-tier prohibitions sign-off, and `WR-06` necessity sign-off).

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Pure stdlib leaf `src/ets2_realism/publish/smoke_probe.py` uses only Python stdlib + `pydantic` with zero internal `ets2_realism.*`, `httpx`, `openpyxl`, `logging`, or `print()` violations, zero `pyproject.toml`/`uv.lock` changes, RUF022 3-group `__all__`, and preserves `publish/ -/-> {httpx, fetch}` in `test_phase5_ast_dag_isolation_walls` (ROADMAP SC-1 / D-05). | ✓ VERIFIED | Direct inspection of [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L1-L60) (added `http.client` is pure stdlib); `test_publish_smoke_probe_ast_purity_and_ruf022_all` and `test_phase5_ast_dag_isolation_walls` pass in `256 passed` run; `git diff --name-only 5fe044aa..HEAD -- pyproject.toml uv.lock` is empty. |
| 2 | `query_published_file_details()` enforces an exact allowlist for `https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/`, uses `ssl.create_default_context()`, blocks HTTP `3xx` redirects cleanly without socket leaks, caps response reads at `<= 256 KiB`, sends zero auth headers/API keys, and exposes injectable transport/clock/sleeper callables (ROADMAP SC-1 / D-05 / T-16-01, T-16-02). | ✓ VERIFIED | **Gap closed (`WR-02`, `WR-03`, `WR-05`):** [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L124-L347) rejects empty/whitespace/control/DEL/`?`/`#` URLs and returns canonical URL (`f259882`), requires `stripped_len.isascii() and stripped_len.isdigit()` before `int()` (`ebddf5d`), and closes `fp` in `_NoRedirectHandler._reject_redirect()` across `301`/`302`/`303`/`307`/`308` (`b8837b2`). Verified empirically and by `tests/test_publish_smoke_probe.py`. |
| 3 | `run_post_upload_smoke_probe()` defaults to 5 attempts with `[3, 6, 12, 24]`s backoff (`45s` cap) and `10.0s` timeout, handles transient HTTP `429`/`5xx`/timeouts/connection/HTTP-protocol errors cleanly with bounded `Retry-After` clamping, fails fast on `result == 9`/missing `time_updated` as `inaccessible_or_private` while classifying other non-1 Steam errors as `api_error`, enforces exact `post > pre` and `post >= upload_started_epoch - 120` boundaries, and propagates `KeyboardInterrupt` (ROADMAP SC-1 / D-06..D-09). | ✓ VERIFIED | **Gap closed (`CR-01`, `WR-01`):** [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L489-L571) checks `steam_result != 1` before `time_updated is None` (`c119357`) and catches `http.client.HTTPException` as `retryable_error` (`b06ae0c`). Verified empirically (`IncompleteRead` -> `api_error`, `result=2` -> `api_error`) and by new regression tests in `tests/test_publish_smoke_probe.py`. |
| 4 | Frozen strict `SmokeProbeResult` (`ConfigDict(strict=True, frozen=True, extra='forbid')`) enforces all 6 statuses, cross-validates `verified == (status == 'verified')`, caps `detail` at `<= 200` chars with zero raw HTTP HTML leakage, and serializes to canonical UTF-8 no-BOM LF sorted JSON and sanitized LF-only text (D-11). | ✓ VERIFIED | Direct inspection of [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L79-L108) and [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L844-L863) (`IN-01` `8826773` sanitizes `result.detail` in `render_smoke_probe_result_text()`); empirically verified `has_cr=False` and passing unit tests. |
| 5 | `SteamCmdPublishReceipt` (`schema_version: 1`) adds backward-compatible `smoke_probe: SmokeProbeResult | None = None`, enforces tamper-resistant strict-probe invariants (including `publishedfileid` parity) before `finalize_published_ledger()`, and `publish/__init__.py` exports all 15 `smoke_probe` symbols in RUF022 3-group order while `steamcmd.__all__` stays ASCII-sorted (ROADMAP SC-2 / D-11, D-12, D-14 / T-16-07). | ✓ VERIFIED | **Gap closed (`WR-04`):** [steamcmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/steamcmd.py#L225-L250) enforces `self.smoke_probe.publishedfileid == self.publishedfileid` (`b569ceb`). Verified empirically (`ValidationError` on `3677355841` vs `999`), by `test_steamcmd_publish_receipt_rejects_mismatched_smoke_probe_publishedfileid`, and by [\_\_init\_\_.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/__init__.py#L56-L72) RUF022 barrel tests. |
| 6 | `run_steamcmd_publish()` defaults to `smoke_probe=False`, rejects `strict_smoke_probe=True` when `smoke_probe=False`, captures pre-upload `time_updated` strictly before `steamcmd +quit` and `mint_steam_totp()` (never aborting upload on pre-query error), shreds `0600` secrets & removes `work_dir` in `finally:` before post-upload polling, attaches `status='skipped'` on failed uploads, keeps `receipt.ok=True` and advances `state/published.json` on warn-only errors, and flips `receipt.ok=False` (retaining 5 SteamCMD proofs `True`, blocking `finalize_published_ledger()`) only under `strict_smoke_probe=True` (ROADMAP SC-2 / D-01, D-06, D-07, D-10, D-12, D-13). | ✓ VERIFIED | **Gap closed (`CR-01`, `WR-03`, `IN-02`):** [steamcmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/steamcmd.py#L720-L1045) + `b06ae0c` / `ebddf5d` / `a07cfdd` guarantee Hook A never aborts on `http.client.HTTPException` or Latin-1 `Content-Length`, Hook B warn-only keeps `ok=True` and advances `state/published.json`, and `skipped_probe` is reused across all failed-upload returns. Verified by `test_run_steamcmd_publish_smoke_probe_handles_http_client_exceptions` and full `tests/test_publish_steamcmd.py`. |
| 7 | `publish/workflow_summary.py` renders compact sanitized allowlisted smoke-probe telemetry across `receipt-summary`, `pr-body`, and `alert-issue` via `_sanitize_markdown_inline()` (`<=160`/`<=240` chars, LF-only) and omits it cleanly when `smoke_probe is None` for v2.0 parity (ROADMAP SC-3 / D-15). | ✓ VERIFIED | Direct inspection of [workflow_summary.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/workflow_summary.py#L211-L260) and [workflow_summary.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/workflow_summary.py#L653-L656) (`WR-06` `0bc12d1` removed dead `include_detail` param); all `tests/test_workflow_summary.py` tests pass. |
| 8 | `publish/local_sync.py` records `smoke_probe`/`strict_smoke_probe` on `LocalSyncSummary`, defaults `smoke_probe=False`, rejects `strict_smoke_probe=True` when `smoke_probe=False`, dispatches zero HTTP calls on `--dry-run`, gate-blocked, `skipped_unchanged`, and `skipped_not_targeted`, isolates strict partial-edition failures cleanly, and renders compact `smoke_probe=` tokens in `render_local_sync_summary_text()` omitted when `None` (ROADMAP SC-3 / D-01, D-10, D-13, D-14, D-15). | ✓ VERIFIED | Direct inspection of [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py#L710-L780) (unchanged since initial verification); `5 passed, 22 deselected in 141.07s` in `tests/test_publish_local_sync.py -k "smoke_probe or barrel"`. |
| 9 | Standalone `ets2-realism publish smoke-probe` CLI supports `--publishedfileid`, optional `--pre-time-updated`, `--max-attempts`, `--timeout`, `--json`, and atomic `--out`, maps exit `0`/`1`, and defines zero credential/API-key flags (ROADMAP SC-3 / D-03, D-04). | ✓ VERIFIED | Direct inspection of [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L422-L465) (now also protected from `CR-01` crash via `b06ae0c`); `tests/test_publish_smoke_probe.py` CLI tests pass. |
| 10 | Tri-state `--smoke-probe`/`--no-smoke-probe`/`--strict-smoke-probe` flags on `publish local-sync` (default enabled) and `publish steamcmd-run` (default disabled) reject `--no-smoke-probe --strict-smoke-probe` with exit `1` and implicitly enable `smoke_probe=True` on bare `--strict-smoke-probe` (ROADMAP SC-3 / D-01, D-02). | ✓ VERIFIED | Direct inspection of `_resolve_smoke_probe_flags()` in [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L404-L419); full CLI flag matrix passes in `tests/test_publish_smoke_probe.py`. |
| 11 | `docs/CLI_REFERENCE.md` documents `publish smoke-probe` (TOC, Command Overview, options, exit behavior, examples) plus `--smoke-probe`, `--no-smoke-probe`, and `--strict-smoke-probe` on both `publish steamcmd-run` and `publish local-sync` in UTF-8 no-BOM LF-only encoding, passing `tests/test_docs_sync.py` and `tests/test_license_taint_gate.py` (ROADMAP SC-3 / PROBE-03). | ✓ VERIFIED | Direct inspection of [CLI_REFERENCE.md](file:///D:/CODE/Ets2%20Mod%20V2/docs/CLI_REFERENCE.md#L834-L895); `tests/test_docs_sync.py`, `tests/test_license_taint_gate.py`, and `ets2-realism audit taint --json` (`233 files, 0 violations`) all pass. |
| 12 | `.github/workflows/phase-a-release.yml` (`publish-workshop-summer`, `publish-workshop-winter`) and `.github/workflows/workshop-spike.yml` (`publish-sandbox`) forward warn-only `--smoke-probe` (never `--strict-smoke-probe`, zero `STEAM_WEB_API_KEY`), keeping `finalize-release` `workshop-publish-alert` triggers strictly on hard failures and passing all `tests/test_publish_workflow.py` security/contract gates (ROADMAP SC-4 / D-16, D-17). | ✓ VERIFIED | Direct inspection of [phase-a-release.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/phase-a-release.yml#L375-L386), [phase-a-release.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/phase-a-release.yml#L528-L539), [phase-a-release.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/phase-a-release.yml#L738-L746), and [workshop-spike.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/workshop-spike.yml#L186-L196); `tests/test_publish_workflow.py` passes and indirect `CR-01` crash risk is eliminated by `b06ae0c`. |

**Score:** 12/12 truths verified (0 present, behavior-unverified; 3 human verification items pending)

### Advisory (New Scope, Unevidenced)

None.

### Decision Coverage

All 17 `16-CONTEXT.md` decisions (`D-01` through `D-17`) are honored (`17/17` honored, `0` not honored).

### Prohibitions Review (ADR-550 D3/D4)

All 6 `must_haves.prohibitions` across `16-01-PLAN.md`–`16-05-PLAN.md` are `verification: judgment` negative checks. Every automated guard now passes cleanly after `CR-01` and `WR-03` closure; explicit end-of-phase human sign-off is required in UAT per ADR-550 D4:

| Plan / Req | Category | Prohibition Statement | Verification Status |
| --- | --- | --- | --- |
| `16-01` (`PROBE-01`) | `values` | MUST NOT require or transmit Steam Web API keys (`STEAM_WEB_API_KEY`), `Authorization` headers, or cookies. | ⚠️ **unverified-prohibition — human review recommended** (automated checks pass: `_build_request_payload()` sends only `Content-Type`/`Accept`/`User-Agent`, zero `STEAM_WEB_API_KEY` across codebase/workflows). |
| `16-02` (`PROBE-02`) | `safety` | MUST NOT roll back confirmed SteamCMD uploads or block `state/published.json` advancement on transient Steam Web API lag in default warn-only mode (`strict_smoke_probe=False`). | ⚠️ **unverified-prohibition — human review recommended** (`CR-01`/`WR-03` closed: automated checks including `test_run_steamcmd_publish_smoke_probe_handles_http_client_exceptions` and `test_run_steamcmd_publish_smoke_probe_warn_vs_strict_and_ledger_finalization` pass). |
| `16-02` (`PROBE-02`) | `safety` | MUST NOT dispatch any outbound HTTP requests to `api.steampowered.com` when `smoke_probe=False` or after a failed SteamCMD upload. | ⚠️ **unverified-prohibition — human review recommended** (automated checks pass across `smoke_probe=False` and all 7 SteamCMD failure modes in `tests/test_publish_steamcmd.py`). |
| `16-03` (`PROBE-02`) | `safety` | MUST NOT dispatch any outbound HTTP requests to `api.steampowered.com` during `--dry-run`, gate-blocked, `skipped_unchanged`, or `skipped_not_targeted` runs in `run_local_workshop_sync()`. | ⚠️ **unverified-prohibition — human review recommended** (automated checks pass in `test_local_sync_smoke_probe_zero_http_bypasses_dry_run_gate_and_skips`). |
| `16-04` (`PROBE-03`) | `values` | MUST NOT add any credential or Steam Web API key CLI flags (`--api-key`, `--password`, `--shared-secret`, `--token`) to `publish smoke-probe`, `publish steamcmd-run`, or `publish local-sync`. | ⚠️ **unverified-prohibition — human review recommended** (automated live `build_parser()` introspection passes). |
| `16-05` (`PROBE-03`) | `transparency` | MUST NOT open or retain the `workshop-publish-alert` GitHub issue solely because of a warn-only smoke-probe warning in `.github/workflows/phase-a-release.yml`. | ⚠️ **unverified-prohibition — human review recommended** (`CR-01` closed + YAML `if:` triggers in `finalize-release` verified strictly hard-failure-gated by `test_phase_a_and_spike_workflows_forward_warn_only_smoke_probe_without_alert_spam`). |

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `src/ets2_realism/publish/smoke_probe.py` | Pure stdlib + pydantic leaf, SSRF/redirect/256 KiB hardened transport, polling state machine, DTO & sanitized formatters | ✓ VERIFIED | 863 lines, AST-pure, wired, and hardened by `b06ae0c` (`CR-01`), `c119357` (`WR-01`), `f259882` (`WR-02`), `ebddf5d` (`WR-03`), `b8837b2` (`WR-05`), and `8826773` (`IN-01`). |
| `src/ets2_realism/publish/steamcmd.py` | `SteamCmdPublishReceipt.smoke_probe`, strict-probe & `publishedfileid` invariants, pre-TOTP / post-shred hooks | ✓ VERIFIED | Hardened by `b569ceb` (`WR-04`) and deduplicated by `a07cfdd` (`IN-02`); Hook A/B transport resilience confirmed via `b06ae0c` / `ebddf5d`. |
| `src/ets2_realism/publish/__init__.py` | RUF022 3-group barrel exports for all 15 `smoke_probe` symbols | ✓ VERIFIED | All 15 symbols exported in strict RUF022 3-group order; barrel tests pass. |
| `src/ets2_realism/publish/workflow_summary.py` | Sanitized allowlisted smoke-probe Markdown rendering (`receipt-summary`, `pr-body`, `alert-issue`) | ✓ VERIFIED | `_format_smoke_probe_inline(probe)` cleaned (`WR-06`, `0bc12d1`), wired across all 3 surfaces with `_sanitize_markdown_inline()` and `None` omission parity. |
| `src/ets2_realism/publish/local_sync.py` | `LocalSyncSummary` flags, zero-HTTP dry-run/skip bypasses, warn/strict forwarding & text telemetry | ✓ VERIFIED | Verified by `5 passed` in `tests/test_publish_local_sync.py -k "smoke_probe or barrel"`. |
| `src/ets2_realism/cli/publish_cmd.py` | `publish smoke-probe` subcommand + tri-state `--smoke-probe`/`--no-smoke-probe`/`--strict-smoke-probe` flags | ✓ VERIFIED | Verified by CLI matrix & live parser introspection tests; protected from `CR-01`. |
| `docs/CLI_REFERENCE.md` | Live-parser-synced docs for `publish smoke-probe` and all 3 flags on `steamcmd-run` / `local-sync` | ✓ VERIFIED | UTF-8 no-BOM LF-only; passes `tests/test_docs_sync.py` and `tests/test_license_taint_gate.py`. |
| `.github/workflows/phase-a-release.yml` & `.github/workflows/workshop-spike.yml` | Warn-only `--smoke-probe` forwarding with untouched `finalize-release` alert gating | ✓ VERIFIED | Verified directly in YAML and by `tests/test_publish_workflow.py`. |
| `tests/test_publish_smoke_probe.py`, `tests/test_publish_steamcmd.py`, `tests/test_workflow_summary.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_workflow.py` | Offline unit, integration, security, CLI & workflow contract test suites including all gap-closure regressions | ✓ VERIFIED | Now includes dedicated regression tests for `CR-01`, `WR-01`–`WR-05`, and `IN-01`; `261` active targeted tests pass (`0` failed, `0` skipped). |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `publish/smoke_probe.py` | `tests/test_cli_scaffold.py` | `test_phase5_ast_dag_isolation_walls` (`publish/ -/-> {httpx, fetch, merge, audit}`) | ✓ WIRED | Passes with 0 violations. |
| `publish/steamcmd.py` | `publish/smoke_probe.py` | Hook A `query_published_file_details()` & Hook B `run_post_upload_smoke_probe()` | ✓ WIRED | Hook order, secret shredding, and transport exception containment (`CR-01`, `WR-03`) all verified by live offline tests. |
| `publish/steamcmd.py` | `publish/ledger.py` | `SteamCmdPublishReceipt.ok=False` under strict failure + `publishedfileid` parity (`WR-04`) blocking `finalize_published_ledger()` | ✓ WIRED | Verified by `test_run_steamcmd_publish_smoke_probe_warn_vs_strict_and_ledger_finalization` and `test_steamcmd_publish_receipt_rejects_mismatched_smoke_probe_publishedfileid`. |
| `publish/workflow_summary.py` | `publish/changelog.py` | `_sanitize_markdown_inline()` escaping `smoke_probe.status` & `smoke_probe.detail` | ✓ WIRED | Verified in `workflow_summary.py:211-230` and adversarial tests. |
| `publish/local_sync.py` | `publish/steamcmd.py` | `run_local_workshop_sync()` forwarding `smoke_probe`, `strict_smoke_probe`, `smoke_probe_transport` | ✓ WIRED | Verified in `local_sync.py:742-763` and `tests/test_publish_local_sync.py`. |
| `cli/publish_cmd.py` | `publish/smoke_probe.py` & `docs/CLI_REFERENCE.md` | `_handle_publish_smoke_probe()`, `_resolve_smoke_probe_flags()`, and `tests/test_docs_sync.py` | ✓ WIRED | All subcommands & options match live `build_parser()`. |
| `.github/workflows/{phase-a-release,workshop-spike}.yml` | `tests/test_publish_workflow.py` | `_extract_job_block()` assertions for warn-only `--smoke-probe` & alert-issue isolation | ✓ WIRED | Verified directly in YAML and passing contract tests. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| `publish/smoke_probe.py` | `SmokeProbeResult.post_time_updated` | Live stdlib HTTPS `POST` -> `_read_bounded_http_body()` -> `_parse_published_file_details_response()` | Yes (parsed from `response.publishedfiledetails[].time_updated`) | ✓ FLOWING |
| `publish/steamcmd.py` | `SteamCmdPublishReceipt.smoke_probe` | Hook A `pre_time_updated` + Hook B `run_post_upload_smoke_probe()` (or reused `skipped_probe`) | Yes (serialized into `--receipt-out` JSON) | ✓ FLOWING |
| `publish/workflow_summary.py` | `_format_smoke_probe_inline(receipt.smoke_probe)` | Loaded `SteamCmdPublishReceipt` -> `_sanitize_markdown_inline()` -> Markdown output | Yes (flows to `receipt-summary`, `pr-body`, `alert-issue`) | ✓ FLOWING |
| `publish/local_sync.py` | `LocalSyncSummary.{smoke_probe,strict_smoke_probe}` & edition `receipt.smoke_probe` | CLI/Python args + `run_steamcmd_publish()` receipts -> JSON & text summary | Yes (flows to stdout / `--out` / `--receipts-dir`) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Lint, format, strict type check & license taint audit | `cmd /c "uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism audit taint --json"` | `All checks passed!`, `170 files already formatted`, `0 errors, 0 warnings, 0 notes`, `files_scanned: 233, ok: true, violation_count: 0` (exit 0) | ✓ PASS |
| Full Phase 16 unit, CLI, SteamCMD, summary, workflow, docs, taint & AST suites | `cmd /c "uv run --offline python -u -m pytest --no-cov tests/test_publish_smoke_probe.py tests/test_publish_steamcmd.py tests/test_workflow_summary.py tests/test_publish_workflow.py tests/test_docs_sync.py tests/test_license_taint_gate.py tests/test_cli_scaffold.py -q --tb=short"` | `256 passed in 92.62s` (0 failed, 0 skipped) | ✓ PASS |
| Phase 16 `local_sync` integration & barrel tests | `uv run --offline python -u -m pytest --no-cov tests/test_publish_local_sync.py -k "smoke_probe or barrel" -q --tb=short` | `5 passed, 22 deselected in 141.07s` (0 failed) | ✓ PASS |
| Debt-marker scan across all 14 Phase 16 files | `git grep -n -E '\b(TBD\|FIXME\|XXX\|TODO\|HACK\|PLACEHOLDER)\b' -- ...` | `0` matches (exit 1) | ✓ PASS |
| Zero dependency drift (`pyproject.toml`, `uv.lock`) | `git diff --name-only 5fe044aa..HEAD -- pyproject.toml uv.lock` | Empty output (exit 0) | ✓ PASS |
| Empirical re-verification of all fixed defects (`CR-01`, `WR-01`–`WR-06`, `IN-01`) | `uv run --offline python -u -` running targeted probes against `smoke_probe.py`, `steamcmd.py`, and `workflow_summary.py` | `CR01: api_error False`, `WR01: api_error 2`, `WR02: REJECTED` + canonical URL, `WR03: verified True 1770000100`, `WR04: REJECTED`, `WR05: BLOCKED fp.closed=True code=302`, `WR06_SIG: ['probe']`, `IN01: has_cr=False detail_line=['Detail: foo bar']` (exit 0) | ✓ PASS |
| Live Steam Web API read-only lookup (`3677355841`) | `uv run --offline ets2-realism publish smoke-probe --publishedfileid 3677355841 --json` | Deferred to end-of-phase human UAT (requires real outbound HTTPS to `api.steampowered.com`) | ? SKIP |

### Probe Execution

N/A — Phase 16 declares no `scripts/*/tests/probe-*.sh` shell probes.

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `PROBE-01` | `16-01` | Pure stdlib `publish/smoke_probe.py` leaf (`urllib.request` + `ssl`, no-redirect, strict allowlist, bounded read, injectable transport/sleeper, zero new deps, AST wall, bounded polling & error handling) | ? NEEDS HUMAN (automated ✓ SATISFIED) | All automated unit, security (`T-16-01`..`T-16-04`), AST purity, and `CR-01`/`WR-01`–`WR-03`/`WR-05`/`IN-01` regression checks pass; awaiting live `api.steampowered.com` lookup & ADR-550 D4 sign-off in UAT. |
| `PROBE-02` | `16-02, 16-03` | Pre-TOTP capture & post-shred polling in `publish/steamcmd.py`, backward-compatible `SteamCmdPublishReceipt.smoke_probe`, warn-by-default non-rollback, strict-mode hard-fail, zero-HTTP dry-run/skip bypasses | ? NEEDS HUMAN (automated ✓ SATISFIED) | All automated integration, ordering, shredding (`T-16-05`–`T-16-07`, `T-16-09`), and `CR-01`/`WR-04`/`IN-02` regression checks pass; awaiting ADR-550 D4 prohibition sign-off in UAT. |
| `PROBE-03` | `16-03, 16-04, 16-05` | Sanitized telemetry in `workflow_summary.py` & `local_sync.py`, standalone `publish smoke-probe`, tri-state CLI flags, synced `docs/CLI_REFERENCE.md`, warn-only `--smoke-probe` in `phase-a-release.yml` & `workshop-spike.yml` | ? NEEDS HUMAN (automated ✓ SATISFIED) | All CLI, docs-sync, telemetry, security (`T-16-08`, `T-16-10`–`T-16-13`), and workflow contract checks pass; awaiting live `publish smoke-probe`, `WR-06` necessity, and ADR-550 D4 sign-off in UAT. |

**Orphaned requirements in `REQUIREMENTS.md` for Phase 16:** None (`PROBE-01`, `PROBE-02`, `PROBE-03` are all claimed and verified).

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| — | — | Zero `TBD`, `FIXME`, `XXX`, `TODO`, `HACK`, `PLACEHOLDER`, stub returns, license-taint violations, or open review/security findings across all 14 Phase 16 implementation/doc/workflow/test files (commits `b06ae0c`..`0bc12d1` closed all 9 findings from `16-REVIEW.md` and `16-SECURITY.md` closed 14/14 ASVS L2 threats) | — | None |

### Human Verification Required

### 1. Live Steam Web API Public Workshop Item Smoke Probe (`PROBE-01` / `PROBE-03`)

**Test:** On a network-enabled host, run `uv run --offline ets2-realism publish smoke-probe --publishedfileid 3677355841 --json` (and optionally against Winter `3677360442`).
**Expected:** Exits `0`, emits canonical sorted UTF-8 no-BOM LF JSON with `status: "verified"`, `verified: true`, `http_status: 200`, `steam_result: 1`, `post_time_updated > 0`, and zero credentials or API keys required.
**Why human:** Offline `pytest` runs with `-m "not live_network"` and injectable fake transports; verifying live Valve `api.steampowered.com` response parsing requires a real outbound HTTPS request (`16-VALIDATION.md` Manual-Only Verifications).

### 2. ADR-550 D4 Judgment-Tier Prohibitions Sign-Off (`PROBE-01`, `PROBE-02`, `PROBE-03`)

**Test:** Review all 6 judgment-tier prohibitions across `16-01-PLAN.md`–`16-05-PLAN.md` (unauthenticated zero-API-key probe, warn-by-default non-rollback semantics after `CR-01`/`WR-03` closure, zero HTTP on `smoke_probe=False`/failed upload/`--dry-run`/skips, zero credential CLI flags, and zero warn-only `workshop-publish-alert` spam).
**Expected:** Confirm every prohibition holds cleanly in code and workflow configuration.
**Why human:** ADR-550 D4 requires explicit human sign-off on `verification: judgment` prohibitions before marking the phase `passed`.

### 3. `WR-06` Necessity Sign-Off (`16-REVIEW-FIX.md`, commit `0bc12d1`)

**Test:** Review the removal of the unused `include_detail: bool = True` parameter from `_format_smoke_probe_inline(probe: SmokeProbeResult) -> str` in [workflow_summary.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/workflow_summary.py#L211-L230).
**Expected:** Confirm always rendering sanitized `detail` (when non-empty) across `receipt-summary`, `pr-body`, and `alert-issue` matches intended telemetry behavior and no caller requires a `detail`-suppression parameter.
**Why human:** `16-REVIEW-FIX.md` marked `WR-06` as `fixed: requires human verification (Category: necessity)`.

### Gaps Summary

Zero automated code or security gaps remain. All 4 previously failed gaps (`CR-01`, `WR-01`–`WR-05`) plus `WR-06`, `IN-01`, and `IN-02` are verified fixed directly in code, via live offline empirical spot-checks, and by `261` passing offline tests (`256 + 5`), `ruff check`, `ruff format --check`, `basedpyright` (`0` errors), and `ets2-realism audit taint --json` (`0` violations across `233` files), with `14/14` ASVS Level 2 security threats closed (`threats_open: 0` in `16-SECURITY.md`).

The report resolves to **`status: human_needed`** (`12/12` automated must-haves verified) pending end-of-phase human UAT sign-off on the 3 items above (following the same workflow standard as Phase 15 before `15-UAT.md` completion).

---

_Verified: 2026-12-27T17:44:00Z_
_Verifier: the agent (gsd-verifier)_
