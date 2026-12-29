---
phase: "16"
slug: "post-upload-steam-web-api-smoke-probe-pub-v2x-01"
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-27"
validated: "2026-12-27"
---

# Phase 16 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.2.0` (`pyproject.toml` `[tool.pytest.ini_options]`, `-m "not live_network"`) |
| **Config file** | `pyproject.toml` |
| **Quick run command** | `uv run --offline python -u -m pytest --no-cov tests/test_publish_smoke_probe.py tests/test_workflow_summary.py tests/test_publish_workflow.py tests/test_docs_sync.py tests/test_license_taint_gate.py -q --tb=short` |
| **Full suite command** | `uv run --offline python -u -m pytest -q --tb=short` |
| **Estimated runtime** | ~20 seconds (quick `--no-cov` targeted run) |

---

## Sampling Rate

- **After every task commit:** Run targeted pytest files + `uv run --offline ruff check && uv run --offline basedpyright`
- **After every plan wave:** Run the quick run command above
- **Before `/gsd-verify-work`:** Full Phase 16 suite + `ruff check` + `ruff format --check` + `basedpyright` + `ets2-realism audit taint` must be green
- **Max feedback latency:** 20 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 16-01-01 | 01 | 1 | PROBE-01 | T-16-01 / T-16-02 / T-16-04 / T-16-SC | Pure stdlib + `pydantic` leaf (`publish/smoke_probe.py`), exact `https://api.steampowered.com/` allowlist (rejecting whitespace/CRLF/`?`/`#`), `ssl.create_default_context()`, `_NoRedirectHandler` closing `fp` on `3xx`, `<= 256 KiB` bounded chunked read, ASCII `Content-Length` guard, frozen strict `SmokeProbeResult`, sanitized formatters, zero `httpx`/`fetch`/`logging`/`print()` | unit + AST | `uv run --offline python -u -m pytest --no-cov tests/test_publish_smoke_probe.py tests/test_cli_scaffold.py -k "smoke_probe or ast_dag_isolation" -q --tb=short` | ✅ | ✅ green |
| 16-01-02 | 01 | 1 | PROBE-01 | T-16-02 / T-16-03 / T-16-04 | Bounded 5-attempt `[3,6,12,24]`s polling, `Retry-After` clamped `<= 45s`, `http.client.HTTPException` caught as retryable, `steam_result != 1` before missing `time_updated`, `post > pre` & `upload_started_epoch - 120` clock-skew boundaries, `result == 9` fail-fast, `KeyboardInterrupt` propagation | unit | `uv run --offline python -u -m pytest --no-cov tests/test_publish_smoke_probe.py -q --tb=short` | ✅ | ✅ green |
| 16-02-01 | 02 | 2 | PROBE-02 | T-16-07 / T-16-SC | Backward-compatible `SteamCmdPublishReceipt.smoke_probe` (`schema_version: 1`), strict-probe `ok=True` invariant + `smoke_probe.publishedfileid == receipt.publishedfileid` parity, RUF022 3-group barrel exports in `publish/__init__.py` | unit | `uv run --offline python -u -m pytest --no-cov tests/test_publish_steamcmd.py -k "v20_backward or smoke_probe" -q --tb=short` | ✅ | ✅ green |
| 16-02-02 | 02 | 2 | PROBE-02 | T-16-05 / T-16-06 / T-16-07 | Pre-TOTP Hook A capture (never aborting upload on errors incl. `HTTPException`), `finally:` `0600` shredding & `work_dir` removal strictly before Hook B polling, `skipped` across all failure modes, warn-by-default non-rollback vs strict `finalize_published_ledger()` blocking | unit + integration | `uv run --offline python -u -m pytest --no-cov tests/test_publish_steamcmd.py -k "smoke_probe" -q --tb=short` | ✅ | ✅ green |
| 16-03-01 | 03 | 3 | PROBE-03 | T-16-08 | Sanitized allowlisted `SmokeProbeResult` Markdown rendering across `receipt-summary`, `pr-body`, and `alert-issue` via `_sanitize_markdown_inline()` (`<=160`/`<=240` chars, LF-only), byte-identical omission when `smoke_probe is None` | unit | `uv run --offline python -u -m pytest --no-cov tests/test_workflow_summary.py -q --tb=short` | ✅ | ✅ green |
| 16-03-02 | 03 | 3 | PROBE-02 / PROBE-03 | T-16-09 | `LocalSyncSummary.{smoke_probe,strict_smoke_probe}` canonical JSON, `run_local_workshop_sync()` zero-HTTP bypasses on `--dry-run`, gate-blocked, `skipped_unchanged`, `skipped_not_targeted`, warn vs strict partial-edition isolation, compact text renderer | unit + integration | `uv run --offline python -u -m pytest --no-cov tests/test_publish_local_sync.py -k "smoke_probe or barrel" -q --tb=short` | ✅ | ✅ green |
| 16-04-01 | 04 | 4 | PROBE-03 | T-16-10 / T-16-11 | Standalone `ets2-realism publish smoke-probe` CLI (`0`/`1` exit codes, atomic `--out`, `--json`, upfront numeric validation), tri-state `--smoke-probe`/`--no-smoke-probe`/`--strict-smoke-probe` on `local-sync` & `steamcmd-run`, zero credential flags, intact `GITHUB_ACTIONS` + `--json` + `totp` guard | unit + CLI | `uv run --offline python -u -m pytest --no-cov tests/test_publish_smoke_probe.py -k "cli_publish_smoke_probe" -q --tb=short` | ✅ | ✅ green |
| 16-04-02 | 04 | 4 | PROBE-03 | T-16-11 | Live-parser-synced UTF-8 no-BOM LF-only `docs/CLI_REFERENCE.md` documenting `publish smoke-probe` and all three flags on `publish steamcmd-run` & `publish local-sync` with zero license taint | integration | `uv run --offline python -u -m pytest --no-cov tests/test_docs_sync.py tests/test_license_taint_gate.py -q --tb=short` | ✅ | ✅ green |
| 16-05-01 | 05 | 5 | PROBE-03 | T-16-12 / T-16-13 / T-16-SC | Warn-only `--smoke-probe` forwarded to `publish steamcmd-run` in `.github/workflows/phase-a-release.yml` (`publish-workshop-summer`, `publish-workshop-winter`) & `.github/workflows/workshop-spike.yml` (`publish-sandbox`) with zero `--strict-smoke-probe`, zero `STEAM_WEB_API_KEY`, and untouched `finalize-release` hard-failure alert triggers | contract | `uv run --offline python -u -m pytest --no-cov tests/test_publish_workflow.py tests/test_license_taint_gate.py -q --tb=short` | ✅ | ✅ green |
| 16-05-02 | 05 | 5 | PROBE-03 | T-16-12 / T-16-13 | Contract test `test_phase_a_and_spike_workflows_forward_warn_only_smoke_probe_without_alert_spam` locking D-16/D-17 invariants across all workflows | contract | `uv run --offline python -u -m pytest --no-cov tests/test_publish_workflow.py -q --tb=short` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/test_publish_smoke_probe.py` — offline unit, security, retry, `HTTPException`, `Content-Length`, redirect socket-cleanup, and CLI tests for `PROBE-01`, `PROBE-02`, `PROBE-03`
- [x] Extended `tests/test_publish_steamcmd.py`, `tests/test_publish_local_sync.py`, `tests/test_workflow_summary.py`, and `tests/test_publish_workflow.py` for receipt invariants (`WR-04`), Hook A/B `HTTPException` resilience (`CR-01`), local-sync dry-run/skip 0-HTTP, sanitized Markdown/text telemetry, and workflow `--smoke-probe` assertions

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions | Status |
|----------|-------------|------------|-------------------|--------|
| Live Steam Workshop CDN propagation against public Workshop items (`3846827813`, `3846828948`) and non-public/missing fail-fast (`3677355841`, `3677360442`) | PROBE-01 / PROBE-03 | Requires live outbound HTTPS to `api.steampowered.com` (offline pytest defaults to `-m "not live_network"`) | Run `uv run --offline ets2-realism publish smoke-probe --publishedfileid 3846827813 --json` on a network-enabled host and confirm `status: "verified"` and `post_time_updated > 0`. | ✅ Verified live (`3846827813` -> `1795799387`, `3846828948` -> `1795799507`, exit `0`; `3677355841`/`3677360442` -> `inaccessible_or_private` `result=9`, exit `1`; recorded in `16-UAT.md`) |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 20s (quick `--no-cov` suite: `137 passed in 20.02s` + `20 passed in 6.12s`)
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-12-27

## Validation Audit 2026-12-27

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
