---
phase: "09"
slug: "core-module-decomposition-shared-fast-fixtures-coverage-architecture"
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-06"
---

# Phase 09 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.2.0` + `pytest-cov 7.1.0` + `coverage 7.17.3` (Python 3.12.13) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`, adding `[tool.coverage.run]` & `[tool.coverage.report]` with `core = "sysmon"`, `branch = false`) |
| **Quick run command** | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_validate_workshop.py -q --tb=short` |
| **Full suite command** | `uv run --offline python -u -m pytest -q --tb=short -m "not local_ets2 and not local_promods"` |
| **Static quality gates** | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright` |
| **Coverage baseline command** | `uv run --offline python -u -m pytest -m "not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning` |
| **Estimated runtime** | ~45 seconds (accelerating significantly after `09-03`/`09-05`/`09-06` shared session fixtures) |

---

## Sampling Rate

- **After every task commit:** Run targeted domain pytest modules + `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright`
- **After every plan wave:** Run `uv run --offline python -u -m pytest -q --tb=short -m "not local_ets2 and not local_promods"` + `ruff` + `basedpyright`
- **Before `/gsd-verify-work`:** Full offline suite green under Python 3.12 `sysmon` (`--cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning`), `test_wheel_packaging.py` green, `ets2-realism audit taint --json` green, and baseline coverage % recorded in `09-08-SUMMARY.md`
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 09-01-01 | 01 | 1 | ARCH-01 | T-09-01, T-09-02, T-09-03 | Unified `_parse_and_record_sii_hygiene()` + `_manifest.py` preserve SCS path/symlink/JPEG/taint checks & Layer 8 isolation on `manifest.sii` and `versions.sii` | unit + integration | `uv run --offline python -u -m pytest tests/test_validate_workshop.py tests/test_validate_invariants.py tests/test_cli_scaffold.py -x` | ✅ | ✅ green |
| 09-01-02 | 01 | 1 | ARCH-01 | T-09-01, T-09-03 | `_contents.py` single-pass `_validate_sii_entry()` passes `SiiDocument` directly to Phase 6 parsers and `workshop.py` facade preserves `ZipArchive` seam & 10 constants | unit + integration | `uv run --offline python -u -m pytest tests/test_validate_workshop.py tests/test_validate_invariants.py tests/test_cli_scaffold.py -x` | ✅ | ✅ green |
| 09-01-03 | 01 | 1 | ARCH-01 | T-09-03 | Spy test proves strictly `577` Workshop / `576` local ZIP `scan_sii_structure()` calls and `doc is None` binary/invalid-UTF-8 short-circuit | unit | `uv run --offline python -u -m pytest tests/test_validate_workshop.py tests/test_validate_invariants.py -x` | ✅ | ✅ green |
| 09-02-01 | 02 | 1 | ARCH-01 | T-09-04 | Stages 1-2 (`_prepare_compose_context`, `_build_protected_abort_report`) preserve `assert_out_dir_not_tracked` and `--strict-protected` abort semantics | integration | `uv run --offline python -u -m pytest tests/test_compose_local.py tests/test_cli_scaffold.py -x` | ✅ | ✅ green |
| 09-02-02 | 02 | 1 | ARCH-01 | T-09-04, T-09-05 | Stages 3-5 preserve `ensure_contained`, `validate_local_zip(..., profile="combo")` hard gate, atomic `os.replace()`, and `merge/` AST wall | integration | `uv run --offline python -u -m pytest tests/test_compose_local.py tests/test_cli_scaffold.py -x` | ✅ | ✅ green |
| 09-03-01 | 03 | 1 | ARCH-04 | T-09-06 | `tests/__init__.py`, `tests/_fixtures.py`, `tests/conftest.py` guard `session_core_editions` & 76-file `session_minimal_workshop_summer` with canonical + raw `manifest.sii` + ZIP SHA-256 teardown checks | unit + integration | `uv run --offline python -u -m pytest tests/test_session_fixtures.py tests/test_cli_scaffold.py -x` | ✅ | ✅ green |
| 09-03-02 | 03 | 1 | ARCH-04 | T-09-07 | `[tool.coverage.*]` configures `core = "sysmon"`, `branch = false` (no `--cov` in `addopts`) and `.gitignore` ignores `.coverage*` | config + coverage | `uv run --offline python -u -m pytest tests/test_session_fixtures.py tests/test_cli_scaffold.py --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning` | ✅ | ✅ green |
| 09-04-01 | 04 | 2 | ARCH-02 | T-09-08, T-09-09, T-09-10 | `cli/` package tracer replaces `cli.py`, isolates `ets2_realism.audit` strictly to `cli/audit_cmd.py`, and preserves all 3 live monkeypatch seams (`run_price_fetch`, `validate_law_registry`, `resolve_bundled_path`) + `redact_url_secrets` | unit + integration | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_fetch_fx.py -x` | ✅ | ✅ green |
| 09-04-02 | 04 | 2 | ARCH-02 | T-09-09 | `vfs_cmd` and `baseline_cmd` extracted from `_legacy.py` into `cli/` with zero `audit` imports and exact VFS/baseline CLI parity | unit + integration | `uv run --offline python -u -m pytest tests/test_vfs_archives.py tests/test_vfs_stack.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py -x` | ✅ | ✅ green |
| 09-05-01 | 05 | 2 | ARCH-04 | T-09-11 | `test_validate_workshop.py` migrates to `session_core_editions` & 76-file `session_minimal_workshop_summer` (strictly `baseline_dir=None` negative tests) | integration | `uv run --offline python -u -m pytest tests/test_validate_workshop.py -x` | ✅ | ✅ green |
| 09-05-02 | 05 | 2 | ARCH-04 | T-09-11 | `test_validate_invariants.py` and `test_license_taint_gate.py` reuse session fixtures with full 4-package taint + Workshop/ZIP coverage preserved | integration | `uv run --offline python -u -m pytest tests/test_validate_invariants.py tests/test_license_taint_gate.py -x` | ✅ | ✅ green |
| 09-05-03 | 05 | 2 | ARCH-04 | T-09-11 | `test_package_builder.py` reuses `session_core_editions` with matching `package_version` on independent byte-determinism rebuild | integration | `uv run --offline python -u -m pytest tests/test_package_builder.py tests/test_validate_workshop.py tests/test_validate_invariants.py tests/test_license_taint_gate.py -x` | ✅ | ✅ green |
| 09-06-01 | 06 | 2 | ARCH-04 | T-09-12 | `test_publish_ledger.py` & `test_publish_release.py` reuse session fixtures + `clone_workshop` before 5-way byte-mutation tests | integration | `uv run --offline python -u -m pytest tests/test_publish_ledger.py tests/test_publish_release.py -x` | ✅ | ✅ green |
| 09-06-02 | 06 | 2 | ARCH-04 | T-09-12 | `test_promods_builder.py` shares teardown-guarded module-scoped `synthetic_promods_mod_dir` | integration | `uv run --offline python -u -m pytest tests/test_promods_builder.py -x` | ✅ | ✅ green |
| 09-06-03 | 06 | 2 | ARCH-04 | T-09-12 | `test_compose_local.py` keeps full totems on E2E/hardcoded-totem tests and uses `no_totems=True` on focused non-totem tests | integration | `uv run --offline python -u -m pytest tests/test_compose_local.py tests/test_publish_ledger.py tests/test_publish_release.py tests/test_promods_builder.py -x` | ✅ | ✅ green |
| 09-07-01 | 07 | 3 | ARCH-02 | T-09-15, T-09-16 | `registry_cmd`, `fetch_cmd`, `validate_cmd` preserve all 3 dynamic monkeypatch seams (verified live including `cli.resolve_bundled_path`), `redact_url_secrets`, and `LO-01` lazy baseline invariant | unit + integration | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_registry_snapshot.py tests/test_fetch_fx.py tests/test_fetch_pipeline.py tests/test_validate_workshop.py tests/test_publish_release.py -x` | ✅ | ✅ green |
| 09-07-02 | 07 | 3 | ARCH-02 | T-09-16 | `package_cmd`, `publish_cmd`, `compose_cmd` complete `cli/` split, remove `_legacy.py`, enforce 9-subcommand order, and pass `python -m ets2_realism.cli --version` + standalone wheel smoke | integration | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_package_builder.py tests/test_validate_workshop.py tests/test_publish_release.py tests/test_compose_local.py tests/test_wheel_packaging.py -x` | ✅ | ✅ green |
| 09-08-01 | 08 | 4 | ARCH-03 | T-09-14 | Dynamic version/layout/dep-floor/`[tool.coverage.*]` checks + dynamic universal `audit/`, top-of-DAG `cli/`, and intra-`cli/` `audit_cmd.py`-only AST walls | unit / contract | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py -x` | ✅ | ✅ green |
| 09-08-02 | 08 | 4 | ARCH-03 | T-09-13 | 3-header GPL-free `uv.lock` gate (`License-Expression`, `License`, `Classifier`) + copyleft regex unit tests | unit / contract | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py -x` | ✅ | ✅ green |
| 09-08-03 | 08 | 4 | ARCH-04 | T-09-13, T-09-14 | Full offline suite + wheel smoke + `ets2-realism audit taint --json` + measured Python 3.12 `sysmon` coverage baseline (`-W error::coverage.exceptions.CoverageWarning`) | integration + coverage | `uv run --offline python -u -m pytest -m "not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning && uv run --offline python -u -m ets2_realism.cli audit taint --json` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/__init__.py` — package marker enabling clean `from tests._fixtures import ...` under `pytest` and `basedpyright --strict` (Plan `09-03` Task 1)
- [x] `tests/_fixtures.py` — `SessionBaselines`, `clone_workshop()`, `rebuild_zip_with_mutations()`, `snapshot_workshop_integrity()`, `snapshot_edition_integrity()`, shared repo path constants (Plan `09-03` Task 1)
- [x] `tests/conftest.py` — `session_baselines`, `session_law_registry`, `session_core_editions` (teardown SHA-256 guard), `session_minimal_workshop_summer` (76-file clone + teardown SHA-256 guard) (Plan `09-03` Task 1)
- [x] `tests/test_session_fixtures.py` — unit proof of the 4 session fixtures, 76-file minimal Workshop validity, and anti-mutation digest detection (Plan `09-03` Task 1)
- [x] Single-pass `scan_sii_structure` call-count test in `tests/test_validate_workshop.py` (verifies `577` Workshop / `576` local ZIP scans, Plan `09-01` Task 3)
- [x] `test_zero_gpl_dependencies_in_lockfile_and_metadata` + top-of-DAG `cli/` & intra-`cli/` `audit_cmd.py`-only AST wall assertions in `tests/test_cli_scaffold.py` (Plan `09-08` Tasks 1-2)

---

## Manual-Only Verifications

*All phase behaviors have automated verification.*

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify with immediate `<fails_when>` siblings and Check 8g validate-only notation
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references (`09-03` Task 1 creates `tests/{__init__,_fixtures,conftest,test_session_fixtures}.py` in Wave 1 before Wave 2 consumers)
- [x] No watch-mode flags
- [x] Feedback latency < 60s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated (Nyquist-compliant)

## Validation Audit 2026-12-07

| Metric | Count |
|---|---|
| Gaps found | 2 |
| Resolved | 2 |
| Escalated | 0 |
