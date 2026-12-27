---
status: testing
phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
source: [16-VERIFICATION.md]
started: 2026-12-27T17:46:00Z
updated: 2026-12-27T17:46:00Z
---

## Current Test

number: 1
name: Live Steam Web API Public Workshop Item Smoke Probe (`PROBE-01` / `PROBE-03`)
expected: |
  On a network-enabled host, running `uv run --offline ets2-realism publish smoke-probe --publishedfileid 3677355841 --json` (and optionally against Winter `3677360442`) exits 0, emits canonical sorted UTF-8 no-BOM LF JSON with `status: "verified"`, `verified: true`, `http_status: 200`, `steam_result: 1`, `post_time_updated > 0`, and zero credentials or API keys required.
awaiting: user response

## Tests

### 1. Live Steam Web API Public Workshop Item Smoke Probe (`PROBE-01` / `PROBE-03`)
expected: On a network-enabled host, running `uv run --offline ets2-realism publish smoke-probe --publishedfileid 3677355841 --json` (and optionally against Winter `3677360442`) exits 0, emits canonical sorted UTF-8 no-BOM LF JSON with `status: "verified"`, `verified: true`, `http_status: 200`, `steam_result: 1`, `post_time_updated > 0`, and zero credentials or API keys required.
result: [pending]

### 2. ADR-550 D4 Judgment-Tier Prohibitions Sign-Off (`PROBE-01`, `PROBE-02`, `PROBE-03`)
expected: Confirm all 6 judgment-tier prohibitions across `16-01-PLAN.md`–`16-05-PLAN.md` hold cleanly in code and workflow configuration (unauthenticated zero-API-key probe, warn-by-default non-rollback after `CR-01`/`WR-03` closure, zero HTTP on `smoke_probe=False`/failed upload/`--dry-run`/skips, zero credential CLI flags, and zero warn-only `workshop-publish-alert` spam).
result: [pending]

### 3. `WR-06` Necessity Sign-Off (`16-REVIEW-FIX.md`, commit `0bc12d1`)
expected: Confirm removing the unused `include_detail: bool = True` parameter from `_format_smoke_probe_inline(probe: SmokeProbeResult) -> str` in `src/ets2_realism/publish/workflow_summary.py` matches intended telemetry behavior (always including sanitized `detail` when non-empty across `receipt-summary`, `pr-body`, and `alert-issue`).
result: [pending]

## Summary

total: 3
passed: 0
issues: 0
pending: 3
skipped: 0
blocked: 0

## Gaps
