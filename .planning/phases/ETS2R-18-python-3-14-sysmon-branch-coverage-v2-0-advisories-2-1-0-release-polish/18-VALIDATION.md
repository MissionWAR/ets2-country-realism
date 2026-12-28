---
phase: "18"
slug: "python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-29"
---

# Phase 18 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.2.0` + `pytest-cov 7.1.0` + `coverage 7.17.3` (locked in `uv.lock`) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`, `[tool.coverage.run]`, `[tool.coverage.report]`) |
| **Quick run command** | `uv run --offline python -u -m pytest <test_file> -q --tb=short` |
| **Full suite command** | `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` |
| **Static gates command** | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright` |
| **Py3.12 compat command** | `uv run --python 3.12 --locked --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` |
| **Estimated runtime** | ~20 seconds |

---

## Sampling Rate

- **After every task commit:** Run targeted test file(s) + `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright`
- **After every plan wave:** Run full offline suite (`pytest -m "not live_network and not local_ets2 and not local_promods"`) + `uv run --offline ets2-realism audit taint`
- **Before `/gsd-verify-work`:** Full Python `3.14` `sysmon` `--cov-branch --cov-fail-under=85` (`>= 87%` actual) + full Python `3.12` un-instrumented offline pytest + `ruff` + `basedpyright` + `audit taint` + dual Python `3.14` & `3.12` isolated external-CWD `2.1.0` wheel smoke must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 18-01-01 | 01 | 1 | PY314-03 | T-18-01 / T-18-02 | Direct `path.is_junction()` across all 3 helpers with zero `getattr` fallbacks; ReDoS-safe linear `_MD_ITALIC_ASTERISK_RE` preserving globs; bounded SteamCMD `curl` retry/timeout in `phase-a-release.yml` | unit / AST / workflow contract | `uv run --offline python -u -m pytest tests/test_publish_vdf.py tests/test_publish_workflow.py tests/test_publish_steamcmd.py tests/test_validate_workshop.py tests/test_vfs_archives.py -q --tb=short` | ❌ W1 (`tests/test_publish_vdf.py` new) | ⬜ pending |
| 18-01-02 | 01 | 1 | PY314-01 | T-18-03 | Phase 17 `17-REVIEW-FIX.md` edge cases (`CR-01`, `WR-01`–`WR-05`): VFS error isolation, `manifest.sii` rollback, post-upload receipt preservation, spaced-path/`promods-*.zip` scrubbing, PowerShell enum normalization & contradiction rejection | unit / integration (offline) | `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py tests/test_publish_local_sync.py -q --tb=short` | ✅ | ⬜ pending |
| 18-02-01 | 02 | 2 | PY314-01, PY314-02 | T-18-04 / T-18-05 | Local Python `3.14` provisioned via `uv` (no `.python-version`); `[tool.coverage.run] branch = true` (no hardcoded `core`); all 4 workflows on `3.14` + SHA-pinned least-privilege `compat-py312` job (`contents: read`, `persist-credentials: false`, zero `--cov`) | contract / compat | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_publish_workflow.py -q --tb=short` | ✅ | ⬜ pending |
| 18-02-02 | 02 | 2 | PY314-01, PY314-02 | — | Empirical Python `3.14` `sysmon` combined line+branch coverage `>= 87%` (`--cov-fail-under=85` green with zero `CoverageWarning`) + Python `3.12` un-instrumented offline pytest green | full-suite coverage + compat | `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` | ✅ | ⬜ pending |
| 18-03-01 | 03 | 3 | PY314-04 | T-18-06 | Atomic `2.1.0` bump across `pyproject.toml`, `__init__.py`, and `uv.lock` (`--offline` self-version only, zero third-party/GPL changes); dynamic `tomllib` assertions in `test_paths_discovery.py` & `test_wheel_packaging.py` | unit / lockfile / packaging | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_paths_discovery.py tests/test_wheel_packaging.py -q --tb=short` | ✅ | ⬜ pending |
| 18-03-02 | 03 | 3 | PY314-04 | T-18-07 | All 6 `USER_DOCS` synced to `2.1.0` & v2.1 features, legacy `1.1.0` banned in `_STALE_TOKEN_PATTERNS`, zero license taint, and `2.1.0` wheel 5-command external-CWD smoke passes on BOTH Python `3.14` and Python `3.12` | doc-sync / taint / e2e wheel smoke | `uv run --offline python -u -m pytest tests/test_docs_sync.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_publish_vdf.py` — new dedicated test module for `D-11` (`_MD_ITALIC_ASTERISK_RE` glob preservation + Markdown italic matrix) and `D-10` (direct `path.is_junction()` `True`/`False` & AST zero-`getattr` assertions) — created in Plan 18-01 Wave 1
- [ ] Local CPython `3.14` provisioning (`uv python install 3.14 && uv sync --locked --python 3.14`, no `.python-version`) — executed at start of Wave 2 before empirical `sysmon` branch-coverage measurement

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
