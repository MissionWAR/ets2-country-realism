---
phase: "16"
slug: "post-upload-steam-web-api-smoke-probe-pub-v2x-01"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 2
created: "2026-12-27"
---

# Phase 16 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| `publish/smoke_probe.py` -> Steam Web API (`api.steampowered.com`) | Outbound unauthenticated HTTPS POST crosses host network boundary to external Valve API; responses (status, headers, body) are untrusted input. | PublishedFileId form body (outbound, no secrets); untrusted HTTP status/headers/JSON body (inbound). |
| `SmokeProbeResult` JSON -> downstream receipt/summary/GitHub Markdown consumers | Serialized probe telemetry enters `workshop-receipt-*.json`, `GITHUB_STEP_SUMMARY`, Release PR bodies, and alert issues. | Allowlisted status, integer timestamps, attempt counts, and sanitized `<= 200`-char detail string. |
| `publish/steamcmd.py` <-> SteamCMD subprocess & ephemeral `0600` secrets | Ephemeral runscript/TOTP/`config.vdf` secrets exist on disk during SteamCMD execution and must never outlive the upload phase into post-upload HTTP polling. | Ephemeral Steam credentials / TOTP codes (shredded & removed before Hook B). |
| `SteamCmdPublishReceipt` JSON -> `publish/ledger.py::finalize_published_ledger()` | Receipt files drive irreversible `state/published.json` ledger advancement and changelog promotion. | Strict validated receipt JSON (`schema_version: 1`, `publishedfileid` parity, strict-probe `ok` invariant). |
| CLI argv -> `cli/publish_cmd.py` -> `publish/` | Operator or CI scripts pass flags and numeric arguments controlling strictness, timeouts, and atomic output writes. | CLI arguments, numeric bounds, and `GITHUB_ACTIONS` masking constraints. |
| GitHub Actions runners (`publish-workshop-{summer,winter}`, `publish-sandbox`) -> `finalize-release` | Workflow jobs hold environment-scoped Steam credentials during SteamCMD upload and pass sanitized receipts downstream. | Sanitized receipt artifacts (`finalize-release` holds zero Steam secrets). |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-16-01 | Tampering / Information Disclosure | `publish/smoke_probe.py::_validate_endpoint_url` & `_NoRedirectHandler` | high | mitigate | Exact `https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/` allowlist rejecting empty/control/whitespace/DEL/userinfo/port/query/fragment/`?`/`#` and returning canonical URL (`smoke_probe.py:216-237`); `ssl.create_default_context()` (`L276-289`); `_NoRedirectHandler._reject_redirect` closing `fp` and blocking `301`/`302`/`303`/`307`/`308` (`L124-159,553-582`). Verified by `test_smoke_probe_rejects_disallowed_endpoint_before_transport`, `test_smoke_probe_validate_endpoint_returns_canonical_url`, `test_smoke_probe_no_redirect_handler_blocks_3xx`. | closed |
| T-16-02 | Denial of Service | `publish/smoke_probe.py::_read_bounded_http_body` & `_default_steam_web_api_post` | high | mitigate | Upfront ASCII-only `Content-Length > 262144` rejection (`smoke_probe.py:306-322`), `64 KiB` chunked read capped at `256 KiB` (`L25,33,248-266,338-346`), and `http.client.HTTPException` caught cleanly as retryable (`L552-571`). Verified by `test_smoke_probe_bounded_response_size_exact_boundary`, `test_smoke_probe_default_transport_rejects_oversized_content_length_and_sanitizes_http_error`, `test_smoke_probe_catches_http_client_exceptions_as_retryable`, `test_run_steamcmd_publish_smoke_probe_handles_http_client_exceptions`. | closed |
| T-16-03 | Denial of Service | `publish/smoke_probe.py::run_post_upload_smoke_probe` | medium | mitigate | `_parse_retry_after_seconds` accepts only finite non-negative numbers on HTTP `429`/`503` (`smoke_probe.py:194-206,584-595`) and clamps every sleep to `remaining_budget <= sum(scheduled_delays)` (`45.0s` default, `L692-700,811-822`). Verified by `test_run_post_upload_smoke_probe_transient_retries_and_retry_after_clamping`. | closed |
| T-16-04 | Information Disclosure / Tampering | `publish/smoke_probe.py::SmokeProbeResult` & `_sanitize_probe_detail` | medium | mitigate | Frozen strict `ConfigDict(strict=True, frozen=True, extra="forbid")`, `verified == (status == "verified")` (`smoke_probe.py:85-108`), raw HTTP HTML discarded (`L290-300,573-605`), CR/LF/control chars stripped and capped `<= 200` chars in `_sanitize_probe_detail` and `render_smoke_probe_result_text` (`L240-245,859-862`). Verified by `test_smoke_probe_result_dto_strict_validation_and_invariants`, `test_render_smoke_probe_result_text_sanitizes_control_chars_in_detail`. | closed |
| T-16-05 | Denial of Service | `publish/steamcmd.py::run_steamcmd_publish` (Hook A timing) | medium | mitigate | 1-attempt Hook A `query_published_file_details()` executes strictly before `work_dir` creation, `steamcmd +quit`, and `mint_steam_totp()` (`steamcmd.py:739-749,762,786-792,867-873`); pre-probe failures never abort upload and fall back via `upload_started_epoch`. Verified by `test_run_steamcmd_publish_smoke_probe_pre_totp_and_post_shred_order`, `test_run_steamcmd_publish_smoke_probe_pre_failure_uses_clock_skew_fallback`, `test_run_steamcmd_publish_smoke_probe_handles_http_client_exceptions`. | closed |
| T-16-06 | Information Disclosure | `publish/steamcmd.py::run_steamcmd_publish` (`finally:` shredding) | high | mitigate | `0600` `config.vdf` and `upload.runscript` registered in `shred_targets` (`steamcmd.py:776-779,885-887`), unconditionally shredded via `secure_shred_file()` + `shutil.rmtree(work_dir)` in `finally:` (`L990-994`) strictly before Hook B polling (`L1004-1013`). Verified by `test_run_steamcmd_publish_smoke_probe_pre_totp_and_post_shred_order` (`totp` & `config_vdf`). | closed |
| T-16-07 | Tampering / Elevation of Privilege | `publish/steamcmd.py::SteamCmdPublishReceipt._validate_ok_invariants` | high | mitigate | Rejects `ok=True` whenever `smoke_probe.strict and not smoke_probe.verified` (`steamcmd.py:232-240`) and enforces `smoke_probe.publishedfileid == self.publishedfileid` (`L241-248`). Verified by `test_receipt_strict_smoke_probe_ok_invariants`, `test_steamcmd_publish_receipt_rejects_mismatched_smoke_probe_publishedfileid`, `test_run_steamcmd_publish_smoke_probe_warn_vs_strict_and_ledger_finalization`. | closed |
| T-16-08 | Information Disclosure / Tampering | `publish/workflow_summary.py::_format_smoke_probe_inline` | medium | mitigate | Renders allowlisted fields only, routing `status` (`<=160`) and `detail` (`<=240`) through `_sanitize_markdown_inline` (`workflow_summary.py:31-32,203-223`, `changelog.py:66-79`) across `receipt-summary`, `pr-body`, and `alert-issue`. Verified by `test_workflow_summary_smoke_probe_sanitization_and_length_bounds`. | closed |
| T-16-09 | Information Disclosure / Availability | `publish/local_sync.py::run_local_workshop_sync` | low | mitigate | Python default `smoke_probe=False` (`local_sync.py:478-492`), early gate-blocked return (`L582-627`), and early `continue` on `skipped_not_targeted`, `skipped_unchanged`, and `dry_run` (`L638-736`) strictly before `run_steamcmd_publish` (`L742-763`). Verified by `test_local_sync_smoke_probe_zero_http_bypasses_dry_run_gate_and_skips`. | closed |
| T-16-10 | Tampering / Misconfiguration | `cli/publish_cmd.py::_resolve_smoke_probe_flags` & `_handle_publish_smoke_probe` | medium | mitigate | `BooleanOptionalAction(default=None)` + `_resolve_smoke_probe_flags` rejecting `--no-smoke-probe --strict-smoke-probe` with exit `1` (`publish_cmd.py:424-436,498-502,698-702`), upfront numeric validation (`L448-460`). Verified by `test_cli_publish_smoke_probe_standalone_and_flag_matrix`. | closed |
| T-16-11 | Information Disclosure | `cli/publish_cmd.py::register_publish_parser` & `_handle_publish_steamcmd_run` | medium | mitigate | Zero credential/API-key CLI flags (`publish_cmd.py:989-1371`), intact `GITHUB_ACTIONS=true` + `--json` + `totp` guard (`L504-509`), atomic `--out` via `_emit_text_output` (`L475,745`, `_common.py:45-78`). Verified by `test_cli_publish_smoke_probe_steamcmd_summary_github_guard_and_zero_secret_flags`. | closed |
| T-16-12 | Availability / Integrity | `.github/workflows/phase-a-release.yml` & `.github/workflows/workshop-spike.yml` | medium | mitigate | Strictly warn-only `--smoke-probe` (never `--strict-smoke-probe`), zero `${{ }}` in `run:`, zero inline Python, and untouched hard-failure `workshop-publish-alert` gates (`phase-a-release.yml:394-404,542-552,733-740,807-814`, `workshop-spike.yml:181-190`). Verified by `test_phase_a_and_spike_workflows_forward_warn_only_smoke_probe_without_alert_spam`. | closed |
| T-16-13 | Information Disclosure | `.github/workflows/phase-a-release.yml` & `.github/workflows/workshop-spike.yml` | medium | mitigate | Zero `STEAM_WEB_API_KEY` references; step-scoped Steam secrets strictly isolated to publish jobs and absent from `build-and-validate` and `finalize-release`. Verified by `tests/test_publish_workflow.py`. | closed |
| T-16-SC | Tampering | Supply chain (`pyproject.toml`, `uv.lock`, `.github/workflows/*.yml`) | high | mitigate | Zero package installs (`git diff --stat ff917f3..HEAD -- pyproject.toml uv.lock` empty; pure stdlib + locked `pydantic`); all GitHub Actions pinned to 40-char commit SHAs. Verified by `test_publish_smoke_probe_ast_purity_and_ruf022_all` and `test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene`. | closed |

*Status: open · closed · open — below medium threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

No accepted risks.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-27 | 14 | 14 | 0 | gsd-security-auditor (ASVS L2) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-27
