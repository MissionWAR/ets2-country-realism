---
phase: "16"
slug: "post-upload-steam-web-api-smoke-probe-pub-v2x-01"
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-27"
---

# Phase 16 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.2.0` (`pyproject.toml` `[tool.pytest.ini_options]`, `-m "not live_network"`) |
| **Config file** | `pyproject.toml` |
| **Quick run command** | `uv run --offline python -u -m pytest tests/test_publish_smoke_probe.py tests/test_publish_steamcmd.py tests/test_publish_local_sync.py tests/test_workflow_summary.py tests/test_publish_workflow.py tests/test_cli_scaffold.py tests/test_docs_sync.py -q --tb=short` |
| **Full suite command** | `uv run --offline python -u -m pytest -q --tb=short` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run targeted pytest files + `uv run --offline ruff check && uv run --offline basedpyright`
- **After every plan wave:** Run the quick run command above
- **Before `/gsd-verify-work`:** Full suite (`uv run --offline python -u -m pytest -q --tb=short`) + `ruff check` + `ruff format --check` + `basedpyright` + `ets2-realism audit taint` must be green
- **Max feedback latency:** 20 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 16-01-01 | 01 | 1 | PROBE-01 | T-16-01 / T-16-02 / T-16-03 | Strict `https://api.steampowered.com/` allowlist, `_NoRedirectHandler` blocks `3xx`, `<= 256 KiB` bounded chunked read, `ssl.create_default_context()`, bounded `Retry-After` clamping, zero `httpx`/`fetch`/`logging`/`print()` | unit + AST | `uv run --offline python -u -m pytest tests/test_publish_smoke_probe.py tests/test_cli_scaffold.py -k "smoke_probe or ast_dag_isolation" -q --tb=short` | ❌ W0 | ⬜ pending |
| 16-02-01 | 02 | 2 | PROBE-02 | T-16-04 / T-16-05 / T-16-06 | Pre-upload capture before `steamcmd +quit` & `mint_steam_totp()`, ephemeral `0600` files shredded in `finally:` before post-upload polling, strict-mode `ok=False` invariant in `_validate_ok_invariants()` blocking `finalize_published_ledger()`, warn-by-default keeps `ok=True` | unit + integration | `uv run --offline python -u -m pytest tests/test_publish_smoke_probe.py tests/test_publish_steamcmd.py tests/test_publish_local_sync.py -q --tb=short` | ❌ W0 / ✅ | ⬜ pending |
| 16-03-01 | 03 | 3 | PROBE-03 | T-16-07 / T-16-08 | Tri-state `BooleanOptionalAction(default=None)` CLI flags (D-01/D-02), standalone `publish smoke-probe`, sanitized allowlisted telemetry across 4 summary surfaces, warn-only `--smoke-probe` in Cloud Phase B workflows without alert spam, `docs/CLI_REFERENCE.md` sync | unit + CLI + contract | `uv run --offline python -u -m pytest tests/test_publish_smoke_probe.py tests/test_workflow_summary.py tests/test_publish_local_sync.py tests/test_publish_workflow.py tests/test_docs_sync.py -q --tb=short` | ❌ W0 / ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_publish_smoke_probe.py` — offline unit, security, retry, pre-TOTP/post-shred timing, strict/warn receipt, and CLI tests for `PROBE-01`, `PROBE-02`, `PROBE-03`
- [ ] Extend `tests/test_publish_steamcmd.py`, `tests/test_publish_local_sync.py`, `tests/test_workflow_summary.py`, and `tests/test_publish_workflow.py` for receipt invariants, local-sync dry-run/skip 0-HTTP, sanitized Markdown/text telemetry, and workflow `--smoke-probe` assertions

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live Steam Workshop CDN propagation against public Workshop items (`3677355841`, `3677360442`) | PROBE-01 / PROBE-03 | Requires live outbound HTTPS to `api.steampowered.com` (offline pytest defaults to `-m "not live_network"`) | Run `uv run --offline ets2-realism publish smoke-probe --publishedfileid 3677355841 --json` on a network-enabled host and confirm `status: "verified"` and `time_updated > 0`. |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 20s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
