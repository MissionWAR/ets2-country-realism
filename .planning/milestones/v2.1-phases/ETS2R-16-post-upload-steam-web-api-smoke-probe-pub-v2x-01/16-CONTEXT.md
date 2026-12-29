# Phase 16: Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`) - Context

**Gathered:** 2026-12-27
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 16 delivers read-only, zero-dependency post-upload Steam Workshop visibility confirmation proving live `time_updated` advanced after `workshop_build_item`, without risking 30-second TOTP expiry, weakening AST DAG isolation walls, or rolling back confirmed uploads on transient Steam CDN lag. Specifically, it delivers:
- **Pure Stdlib Smoke Probe Leaf (`PROBE-01`):** New `src/ets2_realism/publish/smoke_probe.py` using Python stdlib `urllib.request` + `ssl.create_default_context()` (zero new PyPI deps, preserving `publish/ -/-> {httpx, fetch}` AST DAG wall) querying unauthenticated `POST https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/` with strict URL allowlist, no-redirect handler, bounded response read (`<= 256 KiB`), injectable transport/sleeper, pre-upload `time_updated` capture, and bounded post-upload polling.
- **Pre-TOTP & Post-Upload SteamCMD Wiring (`PROBE-02`):** Pre-upload capture in `publish/steamcmd.py::run_steamcmd_publish()` strictly before `steamcmd +quit` and `mint_steam_totp()`, post-upload polling strictly after a confirmed 5-part SteamCMD receipt (skipping `--dry-run`, `skipped_unchanged`, and failed uploads), backward-compatible optional `smoke_probe: SmokeProbeResult | None = None` on `SteamCmdPublishReceipt` (`schema_version: 1`), warn-by-default semantics without rolling back confirmed uploads, and `--strict-smoke-probe` hard-fail blocking ledger advancement and returning exit code `1`.
- **CLI, Telemetry & Opt-In Cloud Phase B Integration (`PROBE-03`):** Standalone `ets2-realism publish smoke-probe` command, `--smoke-probe` / `--no-smoke-probe` and `--strict-smoke-probe` on `publish local-sync` and `publish steamcmd-run`, sanitized allowlisted telemetry in `publish/workflow_summary.py` and `publish/local_sync.py` (text, JSON, Markdown), and `--smoke-probe` forwarding in `.github/workflows/phase-a-release.yml` and `.github/workflows/workshop-spike.yml` passing all `tests/test_publish_workflow.py` gates.

Out of scope for Phase 16 (belongs in Phases 17–18 or explicitly excluded):
- Windows launcher (`scripts/local_workshop_sync.{ps1,cmd}` and `scripts/local_workshop_sync.local.json`) `-StrictSmokeProbe` & ProMods sync flags (**Phase 17** `PMSYNC-05`).
- 4-Edition Local ProMods Auto-Sync (`publish/promods_sync.py`, `profile="promods"` in `publish/vdf.py`, `state/promods_published.local.json` — **Phase 17**).
- Python `3.14` `sysmon` branch coverage, v2.0 advisory fixes (`_io.py`, `vdf.py` glob regex, `phase-a-release.yml` `curl` retries), and `2.1.0` version bump (**Phase 18**).
- Authenticated Steam Web API keys (`STEAM_WEB_API_KEY`), adding `httpx` or any new PyPI dependency to `publish/` or `uv.lock`, or relaxing `wall_specs["publish"]` in `tests/test_cli_scaffold.py`.

</domain>

<decisions>
## Implementation Decisions

### 1. CLI Defaults, Flag Interactions & Standalone Command (`PROBE-03`)
- **D-01:** Default `ets2-realism publish local-sync` CLI to `--smoke-probe` enabled (warn-only; operators can disable with `--no-smoke-probe` via `argparse.BooleanOptionalAction`), while defaulting low-level `ets2-realism publish steamcmd-run` CLI (and Python defaults on `run_steamcmd_publish()` / `run_local_workshop_sync()`) to `smoke_probe=False` (opt-in via `--smoke-probe`) so existing low-level callers and offline unit/CLI tests remain strictly offline unless enabled.
- **D-02:** Reject contradictory `--no-smoke-probe` combined with `--strict-smoke-probe` as a validation error (exit code `1`); passing `--strict-smoke-probe` without `--no-smoke-probe` implicitly enables `--smoke-probe` on both `publish local-sync` and `publish steamcmd-run`.
- **D-03:** Implement standalone `ets2-realism publish smoke-probe` supporting single-item lookup via required `--publishedfileid <id>`, optional `--pre-time-updated <unix_epoch>` to poll with bounded retries until `post_time_updated > pre_time_updated`, optional `--max-attempts` and `--timeout`, plus `--json` and `--out` (matching existing `publish` subcommand conventions).
- **D-04:** Return POSIX exit code `0` from standalone `ets2-realism publish smoke-probe` when the item is verified/readable (`result == 1` with `time_updated > 0` in one-shot mode, or `post_time_updated > pre_time_updated` when `--pre-time-updated` is supplied), and exit code `1` on stale timestamp, `result == 9` (`inaccessible_or_private`), or any API/network/validation failure.

### 2. Pure Stdlib Probe, Polling Budget, Clock-Skew Fallback & Error Policy (`PROBE-01`)
- **D-05:** Implement `src/ets2_realism/publish/smoke_probe.py` as a pure stdlib leaf (`urllib.request`, `urllib.parse`, `ssl.create_default_context()`, `json`, `time`, and `pydantic` only; zero `httpx`, `fetch`, `merge`, `audit`, `cli`, `logging`, or `print()`), enforcing an exact `https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/` allowlist, blocking all HTTP `3xx` redirects via a custom `HTTPRedirectHandler`, capping response body reads at `<= 256 KiB` via bounded chunked reads, and exposing injectable `transport`, `clock`, and `sleeper` callables for fast offline unit tests.
- **D-06:** Default post-upload polling to **`5` attempts** with exponential backoff delays **`[3, 6, 12, 24]` seconds** (`45s` total sleep budget) and **`10.0s` per-request socket timeout**; pre-upload baseline capture uses `1` attempt with the same `10.0s` timeout and never aborts the upload if the pre-query fails.
- **D-07:** When pre-upload baseline capture fails (`pre_time_updated is None`), proceed with the upload and evaluate post-upload `post_time_updated` using a clock-skew-tolerant fallback: confirm `verified` if `post_time_updated >= upload_started_epoch - 120`, otherwise classify as `baseline_unavailable` (warns by default; fails under `--strict-smoke-probe`).
- **D-08:** Classify HTTP `200` responses with Steam inner `result == 9` (or missing `time_updated` on private/hidden/not-found items) immediately on attempt `1` as `inaccessible_or_private` (fail-fast with zero wasted retry polling; warns by default and fails under `--strict-smoke-probe`).
- **D-09:** Retry transient HTTP `429` / `5xx` responses, socket timeouts, and transient connection errors within the same `5`-attempt budget (honoring bounded numeric `Retry-After` headers clamped to the remaining backoff budget on `429`/`503`), and fail-fast without retrying on non-`429` HTTP `4xx`, rejected `3xx` redirects, oversized responses (`> 256 KiB`), invalid JSON, or mismatched `publishedfileid`.

### 3. Pre-TOTP Timing, Strict-Mode Receipt & Ledger Semantics (`PROBE-02`)
- **D-10:** In `publish/steamcmd.py::run_steamcmd_publish()`, capture pre-upload `time_updated` strictly **before** `steamcmd +quit` bootstrap and 30-second TOTP minting (`mint_steam_totp()`), and run post-upload polling **only** after the 5-part SteamCMD receipt check succeeds (never executing on `--dry-run`, `skipped_unchanged`, `skipped_not_targeted`, or failed SteamCMD uploads).
- **D-11:** Define frozen strict `SmokeProbeResult` (`ConfigDict(strict=True, frozen=True, extra="forbid")`) with 6 explicit statuses (`verified`, `stale_timestamp`, `inaccessible_or_private`, `baseline_unavailable`, `api_error`, `skipped`), boolean `verified` and `strict` fields, and allowlisted sanitized telemetry (`publishedfileid`, `pre_time_updated`, `post_time_updated`, `attempts`, `http_status`, `steam_result`, `detail`), attached as optional `smoke_probe: SmokeProbeResult | None = None` on `SteamCmdPublishReceipt` (`schema_version: Literal[1] = 1`). — **Reversibility:** costly — `SteamCmdPublishReceipt` JSON schema is consumed by `publish/ledger.py`, `publish/workflow_summary.py`, `publish/local_sync.py`, and Phase 17 ProMods sync.
- **D-12:** Leave `SteamCmdPublishReceipt.smoke_probe = None` when smoke probing is disabled (preserving legacy/disabled v2.0 receipt parity), and attach `SmokeProbeResult(status="skipped", ...)` (preserving any captured `pre_time_updated`) when smoke probing was enabled on a run whose SteamCMD upload failed before post-upload polling.
- **D-13:** In warn-by-default mode (`strict_smoke_probe=False`), keep `SteamCmdPublishReceipt.ok = True` even when post-upload smoke probing warns (`stale_timestamp`, `inaccessible_or_private`, `baseline_unavailable`, `api_error`) so confirmed uploads still advance `state/published.json` without rollback or duplicate re-uploads; under `--strict-smoke-probe` (`strict_smoke_probe=True`), flip `SteamCmdPublishReceipt.ok = False` (retaining all 5 SteamCMD proof flags `True` and setting `error_summary = "Strict smoke probe failed: ..."`) so both CLI exit code `1` is returned and `finalize_published_ledger()` blocks advancing that edition.
- **D-14:** Enforce the strict-probe invariant inside `SteamCmdPublishReceipt._validate_ok_invariants()` (rejecting `ok=True` whenever `smoke_probe is not None and smoke_probe.strict and not smoke_probe.verified`), and record `smoke_probe: bool = False` and `strict_smoke_probe: bool = False` on `LocalSyncSummary` for self-describing JSON/text reporting.

### 4. Summary Telemetry & Cloud Phase B Workflow Wiring (`PROBE-03`)
- **D-15:** Render compact, sanitized, allowlisted smoke-probe telemetry (`status`, `pre -> post` delta, `attempts`, sanitized detail; omitted cleanly when `smoke_probe is None`) across all 4 summary surfaces: `render_publish_receipt_step_summary_markdown()` (`receipt-summary`), `_format_receipt_summary_bullet()` (used by both `pr-body` and `alert-issue`), and `render_local_sync_summary_text()` + `LocalSyncSummary` JSON.
- **D-16:** Do NOT open or keep open the `workshop-publish-alert` GitHub issue on warn-only smoke-probe warnings in `.github/workflows/phase-a-release.yml`; keep `workshop-publish-alert` strictly for hard failures (blocked anomaly gate, failed SteamCMD job, or failed receipt including strict smoke-probe failure).
- **D-17:** Forward `--smoke-probe` (warn-only) unconditionally to `ets2-realism publish steamcmd-run` in both `publish-workshop-summer` and `publish-workshop-winter` inside `.github/workflows/phase-a-release.yml` and in `publish-sandbox` inside `.github/workflows/workshop-spike.yml` (exercising fail-fast `result == 9` `inaccessible_or_private` telemetry on hidden sandbox items without failing the run), while passing all `tests/test_publish_workflow.py` security and contract gates.

### the agent's Discretion
- Exact helper function names, internal `urllib.request` opener/handler structure, and sanitized `detail` message phrasing inside `src/ets2_realism/publish/smoke_probe.py` (subject to zero secret/HTML leakage and `basedpyright` strict compliance).
- Exact Markdown/text formatting of the compact smoke-probe line/token inside `workflow_summary.py` and `local_sync.py` (subject to `_sanitize_markdown_inline()` bounds and clean omission when `smoke_probe is None`).
- Plan decomposition and wave ordering (e.g., leaf `smoke_probe.py` + tests → `steamcmd.py` + `workflow_summary.py` + `local_sync.py` wiring → `cli/publish_cmd.py` + workflows + contract tests).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing Phase 16:**

### Project & Milestone Specs
- `.planning/PROJECT.md` — Core value, v2.1 smoke-probe goal (`PUB-V2X-01`), zero-new-PyPI-deps and AST DAG constraints.
- `.planning/REQUIREMENTS.md` — Requirements `PROBE-01`, `PROBE-02`, `PROBE-03`, and explicit v2.1 Out-of-Scope boundaries.
- `.planning/ROADMAP.md` — Phase 16 goal, 4 success criteria, and "Research: Skip" directive (Steam Web API contract & stdlib leaf fully specified).
- `.planning/STATE.md` — Locked v2.1 architectural decisions (`publish/ -/-> {httpx, fetch}` AST wall).

### v2.1 Research Blueprints
- `.planning/research/SUMMARY.md` — Cross-research reconciliation locking stdlib `publish/smoke_probe.py` leaf.
- `.planning/research/ARCHITECTURE.md` — Pattern 2 (Pre-TOTP hook timing diagram, AST DAG matrix, `SmokeProbeResult` wiring).
- `.planning/research/FEATURES.md` — Section 2 (`PUB-V2X-01` observable operator behavior and anti-features).
- `.planning/research/PITFALLS.md` — Pitfall 1 (`publish/ -> httpx` AST wall) and Pitfall 6 (CDN lag, `result: 9` hidden items, clock skew, SSRF/redirect defense).

### Existing Source, Workflow & Test Files
- `src/ets2_realism/publish/steamcmd.py` — `SteamCmdPublishReceipt`, `_validate_ok_invariants()`, `run_steamcmd_publish()`, `serialize_receipt_bytes()`, `load_publish_receipt()`.
- `src/ets2_realism/publish/local_sync.py` — `LocalSyncSummary`, `LocalSyncEditionOutcome`, `run_local_workshop_sync()`, `render_local_sync_summary_text()`.
- `src/ets2_realism/publish/workflow_summary.py` — `render_publish_receipt_step_summary_markdown()`, `_format_receipt_summary_bullet()`, `render_release_pr_body_markdown()`, `render_publish_alert_issue_markdown()`.
- `src/ets2_realism/publish/__init__.py` — RUF022-sorted public exports for `publish/`.
- `src/ets2_realism/cli/publish_cmd.py` — `register_publish_parser()`, `_handle_publish_steamcmd_run()`, `_handle_publish_local_sync()`.
- `.github/workflows/phase-a-release.yml` — `publish-workshop-summer` & `publish-workshop-winter` `publish steamcmd-run` invocations and `finalize-release` alert-issue gating.
- `.github/workflows/workshop-spike.yml` — `publish-sandbox` hidden-item `publish steamcmd-run` invocation.
- `tests/test_cli_scaffold.py` — `test_phase5_ast_dag_isolation_walls` (`wall_specs["publish"]`).
- `tests/test_publish_steamcmd.py`, `tests/test_publish_local_sync.py`, `tests/test_workflow_summary.py`, `tests/test_publish_workflow.py`, `tests/test_docs_sync.py`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/ets2_realism/publish/changelog.py::_sanitize_markdown_inline()` — Already imported by `publish/workflow_summary.py` for length-bounded, single-line Markdown-safe field sanitization.
- `src/ets2_realism/vfs/types.py::read_stream_bounded()` — Existing 64 KiB chunked bounded stream reader (note: verify `publish/ -> vfs` is permitted in `wall_specs["publish"]`, or use an equivalent local 64 KiB chunked reader inside pure leaf `smoke_probe.py` so `smoke_probe.py` has zero internal imports at all!).
- `src/ets2_realism/cli/_common.py::_emit_text_output()` & `add_json_arg()` — Shared CLI helpers for atomic `--out` writing and `--json` formatting across `cli/publish_cmd.py`.
- `src/ets2_realism/publish/steamcmd.py` (`clock`, `sleeper` injection pattern) — Existing deterministic time/sleep injection convention used by `mint_steam_totp()` and `run_steamcmd_publish()`.

### Established Patterns
- **Zero-import leaf inside `publish/`:** Keeping `publish/smoke_probe.py` free of sibling `publish.*` imports (just like `publish/_io.py` and `publish/totp.py`) prevents any cycle with `steamcmd.py`, `local_sync.py`, or `workflow_summary.py` and satisfies `test_phase5_ast_dag_isolation_walls` and per-module AST purity tests (`no logging`, `no print()`, `no httpx`, `no fetch`).
- **Frozen Strict Pydantic v2 DTOs:** Every DTO in `publish/` uses `ConfigDict(strict=True, frozen=True, extra="forbid")` with canonical `json.dumps(..., indent=2, sort_keys=True, ensure_ascii=False) + "\n"` serialization.
- **No-Credential CLI & Sanitized Receipts:** `GetPublishedFileDetails/v1/` sends zero auth headers or API keys; only allowlisted numeric/enum/bounded-string fields persist on `SmokeProbeResult` so public `workshop-receipt-*.json` artifacts never leak raw HTTP payloads.

### Integration Points
- `src/ets2_realism/publish/smoke_probe.py` [NEW] — `SmokeProbeStatus`, `SmokeProbeResult`, `SteamWebApiPostTransport`, `query_published_file_details()`, `run_post_upload_smoke_probe()`, `serialize_smoke_probe_result_bytes()`, `render_smoke_probe_result_text()`.
- `src/ets2_realism/publish/steamcmd.py` — Optional `smoke_probe: SmokeProbeResult | None = None` on `SteamCmdPublishReceipt`, updated `_validate_ok_invariants()`, and `smoke_probe` / `strict_smoke_probe` / `smoke_probe_transport` parameters on `run_steamcmd_publish()` with pre-bootstrap capture and post-upload polling.
- `src/ets2_realism/publish/local_sync.py` — `smoke_probe` / `strict_smoke_probe` / `smoke_probe_transport` parameters on `run_local_workshop_sync()` (default `smoke_probe=False` in Python to preserve existing offline test calls; CLI defaults `True`), top-level `smoke_probe` / `strict_smoke_probe` flags on `LocalSyncSummary`, and smoke-probe status in `render_local_sync_summary_text()`.
- `src/ets2_realism/publish/workflow_summary.py` — Allowlisted smoke-probe rendering in `render_publish_receipt_step_summary_markdown()` and `_format_receipt_summary_bullet()`.
- `src/ets2_realism/cli/publish_cmd.py` — New `publish smoke-probe` subcommand + `--smoke-probe`/`--no-smoke-probe` (`BooleanOptionalAction`) and `--strict-smoke-probe` on `publish local-sync` (default `True`) and `publish steamcmd-run` (default `False`).
- `.github/workflows/phase-a-release.yml` & `.github/workflows/workshop-spike.yml` — Append `--smoke-probe` to `publish steamcmd-run` invocations (warn-only; no alert-issue trigger on warn-only probe).
- `docs/CLI_REFERENCE.md` — Sync with `build_parser()` (enforced by `tests/test_docs_sync.py`!).

</code_context>

<specifics>
## Specific Ideas

- Keep `publish/smoke_probe.py` completely free of internal `ets2_realism.*` imports (stdlib + `pydantic` only) with its own bounded 64 KiB chunked reader capped at `256 KiB` (`MAX_SMOKE_PROBE_RESPONSE_BYTES = 256 * 1024`), so it is a true zero-dependency leaf inside `publish/`.
- When `publish local-sync` runs in `--dry-run` mode or skips an edition (`skipped_unchanged` / `skipped_not_targeted`), verify zero HTTP requests are ever dispatched to `api.steampowered.com`.
- Ensure `tests/test_docs_sync.py` stays green by syncing `docs/CLI_REFERENCE.md` for the new `publish smoke-probe` subcommand and new `--smoke-probe` / `--no-smoke-probe` / `--strict-smoke-probe` flags on `publish local-sync` and `publish steamcmd-run`.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within Phase 16 scope. (Windows `.ps1`/`.cmd` `-StrictSmokeProbe` launcher wiring is already scheduled in Phase 17 `PMSYNC-05`, and `phase-a-release.yml` `curl` retry flags are already scheduled in Phase 18 `PY314-03`.)

</deferred>

---

*Phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01*
*Context gathered: 2026-12-27*
