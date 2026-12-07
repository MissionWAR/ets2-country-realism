---
phase: "10"
slug: "ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs"
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-07"
---

# Phase 10 — Validation Strategy

> Per-phase validation contract reconstructed and audited for Phase 10 (`CI-01`, `CI-02`, `CI-03`, `CI-04`).

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.2.0` (`pytest-cov 7.1.0`, `COVERAGE_CORE=sysmon`, `ruff`, `basedpyright`) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`, `[tool.coverage.*]`) |
| **Quick run command** | `uv run --offline python -u -m pytest tests/test_workflow_summary.py tests/test_publish_workflow.py tests/test_cli_scaffold.py tests/test_docs_sync.py -x -v` |
| **Full suite command** | `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail -q --tb=short` |
| **Estimated runtime** | ~2 seconds (quick Phase 10 suite: 76 tests) / ~9 min (full 842-test offline coverage suite) |

---

## Sampling Rate

- **After every task commit:** Run `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright` + targeted `pytest` module(s)
- **After every plan wave:** Run Phase 10 contract suite + `ets2-realism audit taint --json` + schema/codebase drift checks
- **Before `/gsd-audit-milestone`:** Full offline `COVERAGE_CORE=sysmon` suite green (`>= 85%` coverage, currently `90.54%`)
- **Max feedback latency:** 15 seconds (targeted suites)

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 10-01-01 | 01 | 1 | CI-01 | T-10-01, T-10-03 | Quarantined `publish/workflow_summary.py` (zero `fetch/`/`audit/` imports), `_emit_text_output()` UTF-8 LF atomic/append writer, `publish format-summary` CLI | unit + integration | `uv run --offline python -u -m pytest tests/test_workflow_summary.py tests/test_cli_scaffold.py -x -v` | ✅ | ✅ green |
| 10-01-02 | 01 | 1 | CI-01 | T-10-02, T-10-04 | Markdown/backslash sanitization (`WR-02`), `GITHUB_OUTPUT` CR/LF guard, rollup boundary `5` vs `6`, fail-fast corrupt JSON, graceful `pr-body` fallback | unit + integration | `uv run --offline python -u -m pytest tests/test_workflow_summary.py tests/test_publish_release.py -k "workflow_summary or changelog" -x -v` | ✅ | ✅ green |
| 10-02-01 | 02 | 2 | CI-01 | T-10-05, T-10-07 | Quarantined `audit/workflow_summary.py` (zero `publish/` imports), `cli/audit_cmd.py` sole `audit/` importer, `audit format-summary` CLI | unit + integration | `uv run --offline python -u -m pytest tests/test_workflow_summary.py tests/test_cli_scaffold.py -x -v` | ✅ | ✅ green |
| 10-02-02 | 02 | 2 | CI-01 | T-10-06, T-10-08 | `58,000`/`50`/`1` `max_chars` line-boundary clamp (`WR-01`), `top_n` bounds, backslash/Markdown sanitization, fail-fast missing/corrupt inputs | unit + integration | `uv run --offline python -u -m pytest tests/test_workflow_summary.py tests/test_audit_osm_speeds.py -x -v` | ✅ | ✅ green |
| 10-03-01 | 03 | 3 | CI-02, CI-03 | T-10-09, T-10-10, T-10-11, T-10-12 | SHA-pinned `ci.yml`, `persist-credentials: false`, `COVERAGE_CORE: sysmon` `>=85%` preserving `not live_network`, `audit taint`, isolated `/tmp` offline wheel smoke (`CR-01` fixed) | integration | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_wheel_packaging.py -x -v` | ✅ | ✅ green |
| 10-03-02 | 03 | 3 | CI-02, CI-03 | T-10-09, T-10-10 | Lockstep `test_ci_workflow_configuration()` enforcing 40-char SHA regex, `persist-credentials: false`, `sysmon` coverage, `audit taint`, and offline wheel smoke | unit | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py -x -v` | ✅ | ✅ green |
| 10-04-01 | 04 | 4 | CI-01, CI-02, CI-03 | T-10-13, T-10-14 | SHA-pinned `phase-a-release.yml`, credentials kept for release bot push, zero `--cov`, all 3 heredocs replaced by `publish format-summary` | integration | `uv run --offline python -u -m pytest tests/test_publish_workflow.py -x -v` | ✅ | ✅ green |
| 10-04-02 | 04 | 4 | CI-01, CI-02 | T-10-13, T-10-15 | SHA-pinned `osm-speed-audit.yml`, `persist-credentials: false`, all 3 heredocs replaced by `audit format-summary` | integration | `uv run --offline python -u -m pytest tests/test_publish_workflow.py -x -v` | ✅ | ✅ green |
| 10-04-03 | 04 | 4 | CI-01, CI-02, CI-03 | T-10-16 | Universal workflow contract test across all 3 workflows: 40-char SHA pins, zero inline Python (`IN-02` broadened regexes), checkout credential hygiene | unit | `uv run --offline python -u -m pytest tests/test_publish_workflow.py tests/test_workflow_summary.py tests/test_cli_scaffold.py -x -v` | ✅ | ✅ green |
| 10-05-01 | 05 | 4 | CI-04 | T-10-17 | `.planning/config.json` `project_code: "ETS2R"`, standalone-first `README.md`, zero stale tokens/workstation paths, valid relative links | integration | `uv run --offline python -u -m pytest tests/test_docs_sync.py tests/test_cli_scaffold.py -x -v` | ✅ | ✅ green |
| 10-05-02 | 05 | 4 | CI-04 | T-10-17 | `CONTRIBUTING.md` v1.1 `sysmon` coverage, `live_network` canaries, 3-header `uv.lock` GPL-free gate, clean-room OSM audit boundary | integration | `uv run --offline python -u -m pytest tests/test_docs_sync.py tests/test_cli_scaffold.py -x -v` | ✅ | ✅ green |
| 10-06-01 | 06 | 4 | CI-04 | T-10-18 | `docs/USER_GUIDE.md` standalone-first install, `_ets2_realism_data`, cross-platform `paths.py` discovery, `--anchor-year`, zero `D:\` paths | integration | `uv run --offline python -u -m pytest tests/test_docs_sync.py tests/test_cli_scaffold.py -x -v` | ✅ | ✅ green |
| 10-06-02 | 06 | 4 | CI-04 | T-10-18 | `docs/CLI_REFERENCE.md` 100% two-way parity with live `build_parser()` (`18` leaf commands, all registered `--...` flags, version `1.1.0`) | integration | `uv run --offline python -u -m pytest tests/test_docs_sync.py tests/test_cli_scaffold.py -x -v` | ✅ | ✅ green |
| 10-06-03 | 06 | 4 | CI-04 | T-10-18 | `docs/ARCHITECTURE.md` v1.1 modular DAG/AST quarantine, all 5 docs UTF-8 no-BOM LF, relative links & GFM `#anchor` resolution, `audit taint` `0` violations | integration | `uv run --offline python -u -m pytest tests/test_docs_sync.py tests/test_cli_scaffold.py -x -v` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/test_workflow_summary.py` — 34 unit & CLI tests covering `CI-01` (100% `sysmon` line coverage on both `workflow_summary.py` modules)
- [x] `tests/test_cli_scaffold.py` & `tests/test_publish_workflow.py` — 27 contract tests covering `CI-01`, `CI-02`, `CI-03`
- [x] `tests/test_docs_sync.py` — 15 Nyquist regression tests covering `CI-04` (added during `/gsd-validate-phase 10`)

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Audit

- **Date:** 2026-12-07
- **Gaps found:** 1 (`CI-04` lacked a committed `pytest` regression suite guarding doc hygiene, live `build_parser()` parity, and Markdown link/anchor integrity)
- **Resolved:** 1 (`tests/test_docs_sync.py` created by `gsd-nyquist-auditor`: `15 passed in 0.36s`; `30 passed in 1.13s` with `tests/test_cli_scaffold.py`; `ruff check`, `ruff format --check`, `basedpyright`, and `audit taint` all 0 errors/0 violations)
- **Escalated:** 0

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or committed pytest regression coverage
- [x] Sampling continuity: no 3 consecutive tasks without automated verify (14/14 tasks covered)
- [x] Wave 0 / Nyquist audit covers all previously MISSING references (`tests/test_docs_sync.py` added)
- [x] No watch-mode flags
- [x] Feedback latency < 15s (quick suite ~2s)
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-12-07
