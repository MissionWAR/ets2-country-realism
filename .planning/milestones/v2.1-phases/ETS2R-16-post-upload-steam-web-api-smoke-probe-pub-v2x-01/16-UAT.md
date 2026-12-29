---
status: complete
phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
source: [16-VERIFICATION.md]
started: 2026-12-27T17:46:00Z
updated: 2026-12-27T17:56:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Live Steam Web API Public Workshop Item Smoke Probe (`PROBE-01` / `PROBE-03`)
expected: On a network-enabled host, running `uv run --offline ets2-realism publish smoke-probe --publishedfileid 3846827813 --json` (and `3846828948`) exits 0, emits canonical sorted UTF-8 no-BOM LF JSON with `status: "verified"`, `verified: true`, `http_status: 200`, `steam_result: 1`, `post_time_updated > 0`, and zero credentials or API keys required.
result: pass
notes: Executed live against Valve `api.steampowered.com` (`BypassSandbox: true`, zero API keys/credentials): public items `3846827813` (`post_time_updated=1795799387`) and `3846828948` (`post_time_updated=1795799507`) both exited `0` with `status="verified"`, `verified=true`, `http_status=200`, `steam_result=1`, `attempts=1`; non-public/missing IDs `3677355841` and `3677360442` both exited `1` failing fast on attempt `1` with `status="inaccessible_or_private"`, `steam_result=9`. User approved.

### 2. ADR-550 D4 Judgment-Tier Prohibitions Sign-Off (`PROBE-01`, `PROBE-02`, `PROBE-03`)
expected: Confirm all 6 judgment-tier prohibitions across `16-01-PLAN.md`–`16-05-PLAN.md` hold cleanly in code and workflow configuration (unauthenticated zero-API-key probe, warn-by-default non-rollback after `CR-01`/`WR-03` closure, zero HTTP on `smoke_probe=False`/failed upload/`--dry-run`/skips, zero credential CLI flags, and zero warn-only `workshop-publish-alert` spam).
result: pass
notes: All 6 prohibitions verified in code, offline tests, and ASVS L2 `16-SECURITY.md` (`14/14` closed); explicitly approved by user.

### 3. `WR-06` Necessity Sign-Off (`16-REVIEW-FIX.md`, commit `0bc12d1`)
expected: Confirm removing the unused `include_detail: bool = True` parameter from `_format_smoke_probe_inline(probe: SmokeProbeResult) -> str` in `src/ets2_realism/publish/workflow_summary.py` matches intended telemetry behavior (always including sanitized `detail` when non-empty across `receipt-summary`, `pr-body`, and `alert-issue`).
result: pass
notes: Explicitly approved by user.

## Summary

total: 3
passed: 3
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

[none]
