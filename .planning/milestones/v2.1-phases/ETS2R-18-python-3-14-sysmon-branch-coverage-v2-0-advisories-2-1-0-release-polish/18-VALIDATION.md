---
phase: "18"
slug: "python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-29"
validated: "2026-12-29"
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
| 18-01-01 | 01 | 1 | PY314-03 | T-18-02 | Linear ReDoS-safe `_MD_ITALIC_ASTERISK_RE` (`WR-01`) & `_MD_BOLD_ASTERISK_RE` (`IN-02`) preserving extension/hyphen/recursive globs (`(*.sii) and (*.sui)`, `promods-*.zip`, `promods-*-v285.scs`, `**/*.sii`) while stripping standard Markdown italics/bold (`D-11`) | unit (parametrized) | `uv run --offline python -u -m pytest tests/test_publish_vdf.py tests/test_publish_steamcmd.py -k "changenote or italic or glob" -q --tb=short` | ✅ | ✅ green |
| 18-01-02 | 01 | 1 | PY314-03 | T-18-01 | Direct `path.is_junction()` across all 3 subpackages (`publish/_io.py:is_dir_junction` retained; `validate/workshop.py` and `vfs/dir_archive.py` inlined per maintainer-approved `IN-01`), `True`/`False` unit checks & AST zero-`getattr` guard preserving AST DAG walls (`D-09`, `D-10`) | unit / AST contract | `uv run --offline python -u -m pytest tests/test_publish_vdf.py tests/test_publish_ledger.py tests/test_validate_workshop.py tests/test_vfs_archives.py tests/test_cli_scaffold.py -k "junction or ast_dag or changenote" -q --tb=short` | ✅ | ✅ green |
| 18-01-03 | 01 | 1 | PY314-03 | T-18-03 | Bounded SteamCMD `curl --retry 3 --retry-delay 5 --max-time 60` on both Summer & Winter publish jobs in `phase-a-release.yml` (`D-12`) | workflow contract | `uv run --offline python -u -m pytest tests/test_publish_workflow.py -q --tb=short` | ✅ | ✅ green |
| 18-02-01 | 02 | 1 | PY314-01 | T-18-04 / T-18-05 / T-18-06 | Phase 17 `17-REVIEW-FIX.md` fixes `CR-01` & `WR-01`–`WR-03`: VFS error isolation, backslash rejection & `manifest.sii` rollback, `countries_patched >= 1`, post-upload receipt preservation, guarded ledger write, spaced-path/`promods-*.zip` scrubbing (`D-05`) | unit / integration (offline) | `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py -q --tb=short` | ✅ | ✅ green |
| 18-02-02 | 02 | 1 | PY314-01 | T-18-04 / T-18-06 | Phase 17 `17-REVIEW-FIX.md` fixes `CR-01` (CLI exit-1 catch), `WR-04` (PowerShell enum `.ToLowerInvariant()` normalization), `WR-05` (upfront JSON contradiction rejection & `-Switch:$false` overrides) (`D-05`) | CLI / PowerShell integration (offline) | `uv run --offline python -u -m pytest tests/test_publish_local_sync.py -k "cr01 or wr04 or wr05 or windows_local_sync_ps1" -q --tb=short` | ✅ | ✅ green |
| 18-03-01 | 03 | 2 | PY314-01, PY314-02 | T-18-09 / T-18-SC | Local CPython `3.14` (`3.14.6`) provisioned via `uv` (zero `.python-version`), `[tool.coverage.run] branch = true` (no hardcoded `core`), locked `3.12` floor, zero `CoverageWarning` tracer (`D-02`, `D-04`) | runtime / config tracer | `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest tests/test_cli_scaffold.py -k "test_pyproject_metadata_and_quality_gates" --cov=ets2_realism --cov-branch -W error::coverage.exceptions.CoverageWarning -q --tb=short` | ✅ | ✅ green |
| 18-03-02 | 03 | 2 | PY314-01, PY314-02 | T-18-07 / T-18-08 | `ci.yml` `quality` on Python `3.14` (`COVERAGE_CORE: sysmon`, `--cov-branch --cov-fail-under=85`, `--python "$UV_PYTHON"` smoke per `IN-03`) + parallel SHA-pinned least-privilege `compat-py312` (`contents: read`, `persist-credentials: false`, zero `--cov`) (`D-01`, `D-03`, `D-04`) | workflow contract | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_publish_workflow.py -q --tb=short` | ✅ | ✅ green |
| 18-03-03 | 03 | 2 | PY314-01 | T-18-07 | Uniform `python-version: "3.14"` rollout across `phase-a-release.yml`, `osm-speed-audit.yml`, and `workshop-spike.yml` with zero `"3.12"` leaks (`D-01`, `D-04`) | workflow contract | `uv run --offline python -u -m pytest tests/test_publish_workflow.py tests/test_cli_scaffold.py -q --tb=short` | ✅ | ✅ green |
| 18-04-01 | 04 | 3 | PY314-01, PY314-02 | — | Empirical full-suite Python `3.14` `sysmon` `--cov-branch` baseline (`89.28%`, `1,199 passed`, `0` `CoverageWarning`) + full un-instrumented Python `3.12` offline pytest verification (`1,199 passed`) (`D-07`, `D-08`) | full-suite baseline + compat | `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning -q --tb=short && uv run --python 3.12 --locked --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` | ✅ | ✅ green |
| 18-04-02 | 04 | 3 | PY314-01, PY314-02 | T-18-10 | Unit-tests-first branch-gap closure across top missing-branch core modules to `89.91%` (`>= 87.0%` target, `+4.91pp` headroom above `--cov-fail-under=85`, zero `CoverageWarning`, zero blanket `# pragma: no cover`) + green Python `3.12` compat (`1,205/1,205`) (`D-06`, `D-07`, `D-08`) | full-suite coverage + compat | `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under=87 --no-cov-on-fail -W error::coverage.exceptions.CoverageWarning -q --tb=short && uv run --python 3.12 --locked --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` | ✅ | ✅ green |
| 18-05-01 | 05 | 4 | PY314-04 | T-18-11 / T-18-SC | Atomic `2.1.0` bump across `pyproject.toml`, `__init__.py`, `uv.lock` (`--offline` self-version only, zero third-party/GPL changes) + dynamic `tomllib` version tests & AST fallback check (`D-13`, `D-14`) | unit / lockfile / packaging | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_paths_discovery.py tests/test_wheel_packaging.py -q --tb=short` | ✅ | ✅ green |
| 18-05-02 | 05 | 4 | PY314-04 | T-18-12 | `README.md`, `CONTRIBUTING.md`, and `docs/ARCHITECTURE.md` synced to `2.1.0`, Python `3.14` `sysmon` `--cov-branch` + `compat-py312`, `smoke_probe.py` (`WR-02` fixed), `promods_sync.py` with zero taint (`D-15`) | doc hygiene / taint | `uv run --offline ets2-realism audit taint` | ✅ | ✅ green |
| 18-05-03 | 05 | 4 | PY314-04 | T-18-12 | `docs/USER_GUIDE.md` & `docs/CLI_REFERENCE.md` synced to `2.1.0`, `tests/test_docs_sync.py` bans `\b1\.1\.0\b` & checks `branch = true` + v2.1 parity, and `2.1.0` wheel passes 5-command isolated external-CWD smoke on BOTH Python `3.14` and Python `3.12` (`D-15`, `D-16`) | doc-sync / taint / e2e wheel smoke | `uv run --offline python -u -m pytest tests/test_docs_sync.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/test_publish_vdf.py` — new dedicated test module for `D-11` (`_MD_ITALIC_ASTERISK_RE`/`_MD_BOLD_ASTERISK_RE` glob preservation + Markdown italic/bold matrix) and `D-10` (direct `path.is_junction()` `True`/`False` & AST zero-`getattr` assertions) — created in Plan 18-01 Wave 1 (`47` tests green)
- [x] Local CPython `3.14` (`3.14.6`) provisioning (`uv python install 3.14 && uv sync --locked --python 3.14`, no `.python-version`) — executed at start of Wave 2 before empirical `sysmon` branch-coverage measurement

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved (2026-12-29)

## Validation Audit 2026-12-29

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
