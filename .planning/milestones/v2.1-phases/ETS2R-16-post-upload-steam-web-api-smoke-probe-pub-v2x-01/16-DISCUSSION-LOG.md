# Phase 16: Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`) - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-27
**Phase:** 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
**Areas discussed:** CLI Defaults & Standalone Command, Polling Budget / Clock Skew & Private Items, Strict-Mode Receipt & Ledger Semantics, Summary Telemetry & Cloud Workflow Wiring

---

## CLI Defaults & Standalone Command

### Q1: Default `--smoke-probe` posture on `publish local-sync` vs `publish steamcmd-run`

| Option | Description | Selected |
|--------|-------------|----------|
| `local-sync` ON by default (warn-only) / `steamcmd-run` OFF by default | Operators get automatic post-upload verification in `local-sync` (disable with `--no-smoke-probe`), while low-level `steamcmd-run` and existing unit/CLI tests stay strictly offline unless `--smoke-probe` is passed. | ✓ |
| Both OFF by default | Require explicit `--smoke-probe` on both `local-sync` and `steamcmd-run`. | |
| Both ON by default | Enable warn-only smoke probing on both `local-sync` and `steamcmd-run`. | |

**User's choice:** `local-sync` ON by default (warn-only) / `steamcmd-run` OFF by default
**Notes:** Preserves offline backward compatibility for low-level `steamcmd-run` callers and tests while making `local-sync` safe and informative out of the box.

### Q2: `--strict-smoke-probe` flag interaction with `--smoke-probe` / `--no-smoke-probe`

| Option | Description | Selected |
|--------|-------------|----------|
| Reject `--no-smoke-probe` + `--strict-smoke-probe`; otherwise `--strict-smoke-probe` implies `--smoke-probe` | Passing `--strict-smoke-probe` alone enables strict probing cleanly; explicit contradiction fails fast with exit code `1`. | ✓ |
| Require explicit `--smoke-probe` alongside `--strict-smoke-probe` | Reject `--strict-smoke-probe` without `--smoke-probe` on `steamcmd-run`. | |
| You decide | Follow standard CLI validation consistency across `cli/publish_cmd.py`. | |

**User's choice:** Reject `--no-smoke-probe` + `--strict-smoke-probe`; otherwise `--strict-smoke-probe` implies `--smoke-probe`

### Q3: Standalone `ets2-realism publish smoke-probe` capabilities

| Option | Description | Selected |
|--------|-------------|----------|
| Single-item query + optional `--pre-time-updated` polling | Required `--publishedfileid <id>`, optional `--pre-time-updated <epoch>`, `--max-attempts`, `--timeout`, `--json`, and `--out`. | ✓ |
| Minimal one-shot lookup only | Required `--publishedfileid <id>`, `--timeout`, `--json`, `--out` (no polling). | |
| Multi-item batch support | Repeatable `--publishedfileid <id>` plus `--json` and `--out`. | |

**User's choice:** Single-item query + optional `--pre-time-updated` polling

### Q4: Standalone `ets2-realism publish smoke-probe` exit codes

| Option | Description | Selected |
|--------|-------------|----------|
| Exit `0` when verified/readable, exit `1` on stale/private/API error | Without `--pre-time-updated`: exit `0` if `result == 1` with `time_updated > 0`. With `--pre-time-updated`: exit `0` only if `post_time_updated > pre_time_updated`. Stale, `result == 9`, or API error exits `1`. | ✓ |
| Warn-by-default exit `0` unless `--strict` is passed | Mirror `local-sync` warn-by-default semantics on the standalone command too. | |
| You decide | Match `publish` diagnostic conventions cleanly. | |

**User's choice:** Exit `0` when verified/readable, exit `1` on stale/private/API error

---

## Polling Budget, Clock Skew & Private Items

### Q1: Default post-upload polling budget and backoff schedule

| Option | Description | Selected |
|--------|-------------|----------|
| `5` attempts, backoff `[3, 6, 12, 24]`s (`~45s` wait, `10s` per-request timeout) | Gives Steam CDN edge caches up to ~45–60s to propagate before warning, while staying bounded for Task Scheduler and CI runs. | ✓ |
| `4` attempts, backoff `[2, 5, 10]`s (`~17s` wait, `10s` per-request timeout) | Faster turnaround (~20s max), higher chance of warn-only stale notices on slower CDN propagation. | |
| `3` attempts, backoff `[3, 6]`s (`~9s` wait, `10s` per-request timeout) | Minimal delay (~12s max), assumes fast CDN refresh. | |

**User's choice:** `5` attempts, backoff `[3, 6, 12, 24]`s (`~45s` wait, `10s` per-request timeout)

### Q2: Fallback verification when pre-upload baseline query fails (`pre_time_updated` unavailable)

| Option | Description | Selected |
|--------|-------------|----------|
| Clock-skew-tolerant fallback (`post >= upload_started - 120s`) | Proceed with upload and confirm post-upload if `post_time_updated >= upload_started_epoch - 120`; otherwise record `baseline_unavailable` (warns by default, fails under `--strict-smoke-probe`). | ✓ |
| Strictly clock-skew-immune (never compare local clock) | Verify only `result == 1` and `post_time_updated > 0`, and always record `baseline_unavailable`. | |
| You decide | Pick the cleanest clock-skew fallback invariant. | |

**User's choice:** Clock-skew-tolerant fallback (`post >= upload_started - 120s`)

### Q3: Steam HTTP `200` with inner `result == 9` (hidden/private/not-found item)

| Option | Description | Selected |
|--------|-------------|----------|
| Fail-fast on first `result == 9` (`inaccessible_or_private`) | Stop immediately on attempt `1` without waiting 45s; warn by default, hard-fail under `--strict-smoke-probe`. | ✓ |
| Retry across full 5-attempt backoff on `result == 9` | Poll all 5 attempts before classifying as `inaccessible_or_private`. | |
| Treat `result == 9` as generic `api_error` | Collapse non-1 Steam `EResult` codes into `api_error`. | |

**User's choice:** Fail-fast on first `result == 9` (`inaccessible_or_private`)

### Q4: Transient HTTP errors (`429`, `5xx`, timeouts) vs non-retryable errors (`4xx`, redirects, malformed JSON)

| Option | Description | Selected |
|--------|-------------|----------|
| Retry transient `429`/`5xx`/timeouts within the 5-attempt budget; fail-fast on `4xx`/redirects/malformed JSON | Honors bounded `Retry-After` (clamped to remaining budget) on `429`/`503`, retries transient network errors, and fails fast on non-429 `4xx`, rejected `3xx` redirects, oversized responses (`> 256 KiB`), or invalid JSON. | ✓ |
| Fail-fast on all HTTP/network errors | Retry only on stale `time_updated`. | |
| You decide | Use standard resilient HTTP retry semantics within the bounded attempt cap. | |

**User's choice:** Retry transient `429`/`5xx`/timeouts within the 5-attempt budget; fail-fast on `4xx`/redirects/malformed JSON

---

## Strict-Mode Receipt & Ledger Semantics

### Q1: `--strict-smoke-probe` effect on `SteamCmdPublishReceipt.ok` and `finalize_published_ledger()`

| Option | Description | Selected |
|--------|-------------|----------|
| Flip `receipt.ok = False` (blocks ledger advance + exit `1`) | Preserves all 5 SteamCMD proof flags `True`, sets `ok = False` and `error_summary = "Strict smoke probe failed: ..."`, returns exit code `1`, and blocks `finalize_published_ledger()` from advancing that edition. | ✓ |
| Keep `receipt.ok = True` (advances ledger, CLI exits `1`) | Advances `state/published.json` even in strict mode while failing CLI exit code. | |
| You decide | Follow the cleanest receipt-to-ledger contract. | |

**User's choice:** Flip `receipt.ok = False` (blocks ledger advance + exit `1`)

### Q2: `SmokeProbeResult.status` taxonomy

| Option | Description | Selected |
|--------|-------------|----------|
| 6 explicit statuses (`verified`, `stale_timestamp`, `inaccessible_or_private`, `baseline_unavailable`, `api_error`, `skipped`) | Cleanly distinguishes CDN lag, hidden items (`result == 9`), missing pre-upload baseline fallback, network/HTTP errors, and skipped probes alongside boolean `verified` and `strict`. | ✓ |
| Compact 4 statuses (`verified`, `stale_timestamp`, `api_error`, `skipped`) | Collapses `result == 9` and `baseline_unavailable` into `api_error` / `stale_timestamp`. | |
| You decide | Pick the cleanest strict Pydantic status enum for `SmokeProbeResult`. | |

**User's choice:** 6 explicit statuses (`verified`, `stale_timestamp`, `inaccessible_or_private`, `baseline_unavailable`, `api_error`, `skipped`)

### Q3: `SteamCmdPublishReceipt.smoke_probe` when disabled vs skipped after SteamCMD failure

| Option | Description | Selected |
|--------|-------------|----------|
| `None` when disabled; `SmokeProbeResult(status="skipped")` when enabled but upload failed | Keeps `smoke_probe=None` on disabled/legacy v2.0 receipts while recording `status="skipped"` (preserving any captured `pre_time_updated`) when probing was enabled on a failed SteamCMD run. | ✓ |
| Always `None` whenever post-upload polling did not run | Keep `smoke_probe=None` both when disabled and on failed uploads. | |
| Always attach `SmokeProbeResult(status="skipped")` even when disabled | Never leave `smoke_probe=None` on new receipts. | |

**User's choice:** `None` when disabled; `SmokeProbeResult(status="skipped")` when enabled but upload failed

### Q4: Pydantic invariant enforcement and `LocalSyncSummary` flags

| Option | Description | Selected |
|--------|-------------|----------|
| Enforce strict-probe invariant in `SteamCmdPublishReceipt._validate_ok_invariants()` + record `smoke_probe` / `strict_smoke_probe` flags on `LocalSyncSummary` | Rejects malformed receipts with `ok=True` when `smoke_probe.strict and not smoke_probe.verified`, and keeps `LocalSyncSummary` self-describing alongside `dry_run`, `force`, and `allow_core_anomalies`. | ✓ |
| Enforce invariant in `SteamCmdPublishReceipt` only | Leave `LocalSyncSummary` top-level fields unchanged. | |
| You decide | Match existing Pydantic strictness conventions. | |

**User's choice:** Enforce strict-probe invariant in `SteamCmdPublishReceipt._validate_ok_invariants()` + record `smoke_probe` / `strict_smoke_probe` flags on `LocalSyncSummary`

---

## Summary Telemetry & Cloud Workflow Wiring

### Q1: Summary outputs rendering smoke-probe telemetry

| Option | Description | Selected |
|--------|-------------|----------|
| All 4 surfaces (`receipt-summary`, `pr-body`, `alert-issue`, and `local-sync` text/JSON) | Render compact allowlisted smoke-probe status in `render_publish_receipt_step_summary_markdown()`, `_format_receipt_summary_bullet()`, and `render_local_sync_summary_text()` (omitted cleanly when `smoke_probe is None`). | ✓ |
| `receipt-summary` and `local-sync` text/JSON only | Omit smoke-probe status from `_format_receipt_summary_bullet()`. | |
| You decide | Keep all summary surfaces consistent and backward-compatible. | |

**User's choice:** All 4 surfaces (`receipt-summary`, `pr-body`, `alert-issue`, and `local-sync` text/JSON)

### Q2: Warn-only smoke probe vs `workshop-publish-alert` GitHub issue

| Option | Description | Selected |
|--------|-------------|----------|
| Do NOT open `workshop-publish-alert` on warn-only smoke probe | Reserve `workshop-publish-alert` strictly for hard failures (blocked gate, failed SteamCMD job, or failed receipt including strict smoke-probe failure); warn-only CDN lag surfaces in step summary and Release PR body without issue spam. | ✓ |
| Open `workshop-publish-alert` whenever smoke probe warns | Treat any unverified `time_updated` as an alert-issue trigger even in warn-only mode. | |
| You decide | Align with existing `phase-a-release.yml` alert-issue gating. | |

**User's choice:** Do NOT open `workshop-publish-alert` on warn-only smoke probe

### Q3: `.github/workflows/phase-a-release.yml` `--smoke-probe` forwarding

| Option | Description | Selected |
|--------|-------------|----------|
| Always pass `--smoke-probe` (warn-only) in Cloud Phase B | Both `publish-workshop-summer` and `publish-workshop-winter` pass `--smoke-probe` directly to `publish steamcmd-run` with zero extra repo variables. | ✓ |
| Pass `--smoke-probe` plus opt-in `vars.STRICT_SMOKE_PROBE == 'true'` | Conditionally append `--strict-smoke-probe` when repo variable is `'true'`. | |
| Gate behind `vars.ENABLE_SMOKE_PROBE == 'true'` | Only pass `--smoke-probe` when an additional repo variable is enabled. | |

**User's choice:** Always pass `--smoke-probe` (warn-only) in Cloud Phase B

### Q4: `.github/workflows/workshop-spike.yml` `--smoke-probe` forwarding

| Option | Description | Selected |
|--------|-------------|----------|
| Always pass `--smoke-probe` (warn-only) in `workshop-spike.yml` | Matches `phase-a-release.yml` cleanly and exercises fail-fast `result == 9` (`inaccessible_or_private`) warn-only telemetry on hidden sandbox items without slowing down or failing the run. | ✓ |
| Opt-in `workflow_dispatch` boolean input `smoke_probe` (default `true`) | Lets operators toggle during manual dispatches. | |
| Opt-in `workflow_dispatch` boolean input `smoke_probe` (default `false`) | Skips probing hidden sandbox items unless opted in. | |

**User's choice:** Always pass `--smoke-probe` (warn-only) in `workshop-spike.yml`

---

## the agent's Discretion

- Internal helper structure, `urllib.request` no-redirect handler, and sanitized `detail` wording inside `src/ets2_realism/publish/smoke_probe.py`.
- Exact Markdown/text formatting of the compact smoke-probe line/token across `workflow_summary.py` and `local_sync.py`.
- Plan decomposition and wave ordering during Phase 16 planning.

## Deferred Ideas

None — discussion stayed within Phase 16 scope. (Windows `.ps1`/`.cmd` `-StrictSmokeProbe` launcher wiring belongs in Phase 17 `PMSYNC-05`, and `phase-a-release.yml` `curl` retry flags belong in Phase 18 `PY314-03`.)
