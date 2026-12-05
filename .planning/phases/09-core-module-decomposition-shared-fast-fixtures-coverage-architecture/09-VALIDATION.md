---
phase: "09"
slug: "core-module-decomposition-shared-fast-fixtures-coverage-architecture"
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-06"
---

# Phase 09 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.2.0` + `pytest-cov 7.1.0` + `coverage 7.17.3` (Python 3.12.13) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`, adding `[tool.coverage.run]` & `[tool.coverage.report]`) |
| **Quick run command** | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_validate_workshop.py -q --tb=short` |
| **Full suite command** | `uv run --offline python -u -m pytest -q --tb=short -m "not local_ets2 and not local_promods"` |
| **Static quality gates** | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright` |
| **Coverage baseline command** | `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest -m "not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning` |
| **Estimated runtime** | ~45 seconds (accelerating significantly after `ARCH-04` shared session fixtures) |

---

## Sampling Rate

- **After every task commit:** Run targeted domain pytest modules + `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright`
- **After every plan wave:** Run `uv run --offline python -u -m pytest -q --tb=short -m "not local_ets2 and not local_promods"` + `ruff` + `basedpyright`
- **Before `/gsd-verify-work`:** Full offline suite green under `COVERAGE_CORE=sysmon --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning`, `test_wheel_packaging.py` green, `ets2-realism audit taint --json` green, and baseline coverage % recorded
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 09-01-01 | 01 | 1 | ARCH-01 | T-09-01 | Preserve SCS path-traversal, junction/symlink, ZIP bomb, JPEG bomb, 3nK/AEM!, and Layer 8 isolation while cutting SII lex scans 3× (`577` Workshop / `576` local ZIP) | unit + integration | `uv run --offline python -u -m pytest tests/test_validate_workshop.py tests/test_validate_invariants.py -q --tb=short` | ✅ | ⬜ pending |
| 09-02-01 | 02 | 1 | ARCH-01 | T-09-02 | Preserve `assert_out_dir_not_tracked`, `ensure_contained`, combo validation gate, and `merge/` AST wall across 5-stage decomposition | integration | `uv run --offline python -u -m pytest tests/test_compose_local.py tests/test_cli_scaffold.py -q --tb=short` | ✅ | ⬜ pending |
| 09-03-01 | 03 | 1 | ARCH-02 | T-09-03 | Isolate `ets2_realism.audit` strictly to `cli/audit_cmd.py`, preserve `redact_url_secrets`, 3 monkeypatch seams, and standalone wheel packaging | unit + integration | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_fetch_fx.py tests/test_fetch_pipeline.py tests/test_publish_release.py tests/test_wheel_packaging.py -q --tb=short` | ✅ | ⬜ pending |
| 09-04-01 | 04 | 2 | ARCH-03 | T-09-04 | Dynamically enforce AST DAG walls (`paths.py`, universal `audit/`, top-of-DAG `cli/`, intra-`cli/` `audit_cmd.py`-only) and 3-header GPL-free `uv.lock` gate | unit / contract | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py -q --tb=short` | ✅ | ⬜ pending |
| 09-05-01 | 05 | 2 | ARCH-04 | T-09-05 | Guard session fixtures with canonical + raw `manifest.sii` + ZIP SHA-256 teardown anti-mutation checks across 8 heavy test modules; verify `sysmon` line coverage with zero `CoverageWarning` | integration + coverage | `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest -m "not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/__init__.py` — package marker enabling clean `from tests._fixtures import ...` under `pytest` and `basedpyright --strict`
- [ ] `tests/_fixtures.py` — `SessionBaselines`, `clone_workshop()`, `rebuild_zip_with_mutations()`, shared repo path constants
- [ ] `tests/conftest.py` — `session_baselines`, `session_law_registry`, `session_core_editions` (teardown SHA-256 guard), `session_minimal_workshop_summer` (76-file clone + teardown SHA-256 guard)
- [ ] Single-pass `scan_sii_structure` call-count test in `tests/test_validate_workshop.py` (verifies `577` Workshop / `576` local ZIP scans)
- [ ] `test_zero_gpl_dependencies_in_lockfile_and_metadata` + top-of-DAG `cli/` & intra-`cli/` `audit_cmd.py`-only AST wall assertions in `tests/test_cli_scaffold.py`

---

## Manual-Only Verifications

*All phase behaviors have automated verification.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
