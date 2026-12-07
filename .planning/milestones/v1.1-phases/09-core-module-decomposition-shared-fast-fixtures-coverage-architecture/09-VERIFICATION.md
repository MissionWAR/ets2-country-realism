---
phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
verified: 2026-12-06T18:02:00Z
status: passed
score: 14/14 must-haves verified
covered_files:
  - ".gitignore"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-01-PLAN.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-01-SUMMARY.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-02-PLAN.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-02-SUMMARY.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-03-PLAN.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-03-SUMMARY.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-04-PLAN.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-04-SUMMARY.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-05-PLAN.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-05-SUMMARY.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-06-PLAN.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-06-SUMMARY.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-07-PLAN.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-07-SUMMARY.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-08-PLAN.md"
  - ".planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-08-SUMMARY.md"
  - "pyproject.toml"
  - "src/ets2_realism/cli/__init__.py"
  - "src/ets2_realism/cli/__main__.py"
  - "src/ets2_realism/cli/_common.py"
  - "src/ets2_realism/cli/audit_cmd.py"
  - "src/ets2_realism/cli/baseline_cmd.py"
  - "src/ets2_realism/cli/compose_cmd.py"
  - "src/ets2_realism/cli/fetch_cmd.py"
  - "src/ets2_realism/cli/package_cmd.py"
  - "src/ets2_realism/cli/publish_cmd.py"
  - "src/ets2_realism/cli/registry_cmd.py"
  - "src/ets2_realism/cli/validate_cmd.py"
  - "src/ets2_realism/cli/vfs_cmd.py"
  - "src/ets2_realism/merge/compose.py"
  - "src/ets2_realism/validate/_contents.py"
  - "src/ets2_realism/validate/_manifest.py"
  - "src/ets2_realism/validate/workshop.py"
  - "tests/__init__.py"
  - "tests/_fixtures.py"
  - "tests/conftest.py"
  - "tests/test_baseline_extractor.py"
  - "tests/test_cli_scaffold.py"
  - "tests/test_compose_local.py"
  - "tests/test_license_taint_gate.py"
  - "tests/test_package_builder.py"
  - "tests/test_promods_builder.py"
  - "tests/test_publish_ledger.py"
  - "tests/test_publish_release.py"
  - "tests/test_session_fixtures.py"
  - "tests/test_validate_invariants.py"
  - "tests/test_validate_workshop.py"
covered_digest: "v4:sha256:31808c5f32306d7f8edd5d96aff3ed43a1b4062155c11d7074ce96d65c09447a"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 09: Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture Verification Report

**Phase Goal:** Monolithic v1.0 core modules are decomposed into cohesive units with preserved public/test seams, dynamic AST & GPL-free lockfile isolation gates, and fast session-fixture + `sysmon` coverage infrastructure.
**Verified:** 2026-12-06T18:02:00Z
**Status:** passed
**Re-verification:** Yes — fingerprint and regression checks refreshed after `/gsd-code-review 9 --fix --all` (`96e3191`..`7de56d6`; `ruff`, `ruff format --check`, `basedpyright`, `113 passed` targeted suite, `51 passed` `-k cli`, `23 passed` sysmon smoke check)

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | `validate/workshop.py` is split into `_manifest.py`, `_contents.py`, and facade `workshop.py` preserving all 10 public constants, `validate/__init__.py` exports, direct `ZipArchive`/`DirectoryArchive` mounting in `workshop.py`, and Layer 8 AST isolation (SC-1, `D-01`) | ✓ VERIFIED | Inspected `src/ets2_realism/validate/{_manifest,_contents,workshop,__init__}.py`. Facade `workshop.py` (552 LOC) exports all 10 constants + `validate_workshop_package`/`validate_local_zip` in `__all__` and instantiates `DirectoryArchive`/`ZipArchive` directly (lines 312, 341, 523). Live `test_validate_internal_dag_and_public_constants` and `test_phase5_ast_dag_isolation_walls` pass. |
| 2 | All three SII validation paths (`_contents.py`, `_manifest.py`, `workshop.py` `versions.sii`) use unified single-pass `_parse_and_record_sii_hygiene()` + `doc.all_diagnostics` and pass `doc` directly into Phase 6 `SiiDocument` domain parser overloads, cutting scans 3× to strictly `577` (Workshop) / `576` (local ZIP) with `doc is None` binary/invalid-UTF-8 short-circuiting (SC-1, `D-02`) | ✓ VERIFIED | Inspected `_manifest.py:119-154`, `_contents.py:283-431` (`parse_country_data(doc)`, `parse_speed_limits(doc)`, `parse_sign_board(doc)`, `parse_localization_db(doc)` with per-branch `if doc is None: return` preserving `00003` rogue/duplicate checks per `WR-02` `594bc71`), and `workshop.py:222-229`. Live `tests/test_validate_workshop.py` passed (`scan_calls == 577` / `576`, `35` parsed country units, zero redundant `"00008"` on `3nK`/invalid UTF-8, and `00003` preserved on rogue/duplicate malformed SII files). |
| 3 | `merge/compose.py` is decomposed in-place into 5 typed internal stages (`_prepare_compose_context`, `_build_protected_abort_report`, `_patch_scanned_countries`, `_compile_combo_totems`, `_stage_validate_and_emit_combo_scs`) backed by 3 frozen dataclasses (`_ComposeContext`, `_CountryPatchResult`, `_TotemStageResult`) with zero new files in `merge/` and preserved public exports / guards / AST wall (SC-1, `D-03`) | ✓ VERIFIED | Verified `src/ets2_realism/merge/` contains no new modules. Inspected `merge/compose.py:150-191,258-858` and `merge/__init__.py:11-17`. Stage 1 enforces `snapshot_path`/`anchor_year` mutual exclusion and `assert_out_dir_not_tracked()`; Stage 5 enforces `ensure_contained()`, `write_deterministic_zip()`, `validate_local_zip(..., profile="combo")`, and atomic `os.replace()`. Live `tests/test_compose_local.py` (`9 passed, 1 local_promods deselected`) and AST wall tests pass. |
| 4 | `src/ets2_realism/cli.py` (and temporary `_legacy.py`) are removed and replaced by modular `src/ets2_realism/cli/` (`__init__.py`, `__main__.py`, `_common.py`, and 9 per-domain `*_cmd.py`) preserving `ets2_realism.cli:main`, `build_parser`, `python -m ets2_realism.cli`, and exact 9-subcommand order (SC-2, `D-04`) | ✓ VERIFIED | Directory listing confirms strictly 12 `.py` files under `src/ets2_realism/cli/` and neither `src/ets2_realism/cli.py` nor `src/ets2_realism/cli/_legacy.py` exists. Inspected `cli/__init__.py` (registers `vfs`, `baseline`, `registry`, `package`, `validate`, `publish`, `fetch`, `compose-local`, `audit`), `cli/__main__.py`, `cli/_common.py`, and all 9 `*_cmd.py` files. Live `python -u -m ets2_realism.cli --version` printed `ets2-realism 1.1.0`; `tests/test_wheel_packaging.py` passed. |
| 5 | `cli/__init__.py` exports all 3 live monkeypatch seams (`run_price_fetch`, `validate_law_registry`, `resolve_bundled_path`) in `__all__`, domain handlers resolve them dynamically via function-local `import ets2_realism.cli as cli_pkg`, and `cli/fetch_cmd.py` preserves `redact_url_secrets` + `LO-01` lazy baseline invariant (SC-2, `D-04`) | ✓ VERIFIED | Inspected `cli/__init__.py:72-79`, `cli/fetch_cmd.py:55-71` (uses `cli_pkg.run_price_fetch`, `redact_url_secrets`, zero `resolve_bundled_path` references), `cli/registry_cmd.py:48-61,115-123` (`cli_pkg.validate_law_registry`, `cli_pkg.resolve_bundled_path`), `cli/validate_cmd.py:50-54,72-76`, and `cli/audit_cmd.py:61-66`. Verified `basedpyright` (`0 errors`) and `09-07` / `09-08` full suite green on HEAD `f03d017`. |
| 6 | `src/ets2_realism/cli/audit_cmd.py` is the SOLE repository module outside `src/ets2_realism/audit/` importing `ets2_realism.audit`, and Phase 10's `publish format-summary` / `audit format-summary` remain deferred (SC-2, `D-04`) | ✓ VERIFIED | Inspected `cli/audit_cmd.py` (only `osm-speeds` and `taint`), `cli/publish_cmd.py` (only `release`), `cli/__init__.py` (imports only `register_audit_parser`), and all other `cli/*.py`. Enforced dynamically by live `test_phase5_ast_dag_isolation_walls` (intra-`cli/` + universal `audit/` quarantine walls). Live `python -u -m ets2_realism.cli audit taint --json` returned `ok: true, violation_count: 0`. |
| 7 | `tests/test_cli_scaffold.py` removes brittle exact-subpackage and exact-version-pin assertions, dynamically derives `[project].version`, enforces hygienic layout (`cli` present, `cli.py` absent), checks normalized runtime/dev dep sets + minimum version floors, verifies `[tool.coverage.*]` config, and leaves `test_ci_workflow_configuration()` aligned with current `ci.yml` (SC-3, `D-05`, `D-08`) | ✓ VERIFIED | Inspected `tests/test_cli_scaffold.py:43-202,326-371`. Zero hardcoded `"1.1.0"` literals or brittle upper-bound pin strings; asserts `[tool.coverage.run]` (`source=["ets2_realism"]`, `branch=False`, `core="sysmon"`, `"*/__main__.py"` omit), `[tool.coverage.report]`, and zero `--cov` in `addopts`. Live `tests/test_cli_scaffold.py` passed (`15/15`). |
| 8 | `tests/test_cli_scaffold.py` dynamically enforces all 5 AST DAG wall families (6 offline domain walls, `audit/` outbound wall, universal `audit/` quarantine, top-of-DAG `cli/` wall, intra-`cli/` `audit_cmd.py`-only quarantine) plus stdlib-only leaf `paths.py` (SC-3, `D-05`) | ✓ VERIFIED | Inspected `tests/test_cli_scaffold.py:373-582`. Uses `src_root.iterdir()` dynamic subpackage discovery, `_scan_file_forbidden_imports()`, positive sanity check on `cli/audit_cmd.py`, and `test_paths_module_is_stdlib_only_leaf()`. Passed live in `tests/test_cli_scaffold.py`. |
| 9 | Automated 3-header `uv.lock` GPL-free dependency gate (`License-Expression`, `License`, `Classifier`) rejects copyleft tokens (`GPL`/`AGPL`/`LGPL`/`GPLv3`/`LGPLv2.1`/`GNU ... General Public License`) and empty license metadata across all locked packages while requiring all direct runtime dependencies (SC-3, `D-06`) | ✓ VERIFIED | Inspected `tests/test_cli_scaffold.py:22-25,235-324`. Both `test_copyleft_license_matcher_rejects_gpl_variants_and_accepts_permissive` and `test_zero_gpl_dependencies_in_lockfile_and_metadata` passed live against all 32 locked packages. |
| 10 | Read-only AST DAG and `uv.lock` license contract tests in `tests/test_cli_scaffold.py` perform zero filesystem writes and remain safe under concurrent or interrupted test runs (`09-08` `verification: backstop` truth) | ✓ VERIFIED | Direct observation: inspected all 582 lines of `tests/test_cli_scaffold.py` confirming zero write primitives (`write_text`, `write_bytes`, `mkdir`, `unlink`, `rmdir`, `open(..., "w")`), and directly observed concurrent live executions (`task-67` and `task-69`) both passing identically with zero working-tree mutations. |
| 11 | `tests/__init__.py`, `tests/_fixtures.py`, `tests/conftest.py`, and `tests/test_session_fixtures.py` provide 4 session-scoped read-only fixtures (`session_baselines`, `session_law_registry`, `session_core_editions`, 76-file `session_minimal_workshop_summer`) with teardown SHA-256 anti-mutation guards (canonical + raw `universal/manifest.sii` + local ZIP) under strict `basedpyright` without touching `pythonpath = ["src"]` (SC-4, `D-07`) | ✓ VERIFIED | Inspected `tests/__init__.py`, `tests/_fixtures.py`, `tests/conftest.py`, and `tests/test_session_fixtures.py`. Live `tests/test_session_fixtures.py` (`7 passed`) verified all 4 fixtures, 76-file minimal Workshop validity, clone isolation, and both country-byte + `package_version`-only `manifest.sii` mutation detection with 0 teardown errors and 0 `basedpyright` errors. |
| 12 | All 8 heavy test modules (`test_validate_workshop.py`, `test_validate_invariants.py`, `test_license_taint_gate.py`, `test_package_builder.py`, `test_publish_ledger.py`, `test_publish_release.py`, `test_promods_builder.py`, `test_compose_local.py`) are migrated to shared guarded session/module fixtures without weakening assertions or mutating shared fixtures (SC-4, `D-07`) | ✓ VERIFIED | Inspected all 8 migrated test modules directly: `test_validate_workshop.py` (minimal clone strictly for `baseline_dir=None`), `test_validate_invariants.py` (`session_core_editions` + `session_baselines`), `test_license_taint_gate.py` (`packages_scanned == 4` + Workshop & ZIP standalone scans), `test_package_builder.py` (matching `package_version` on leg 2 determinism), `test_publish_ledger.py` (`clone_workshop` for 5-way byte mutation), `test_publish_release.py` (`session_law_registry` + `session_baselines`), `test_promods_builder.py` (teardown-guarded `synthetic_promods_mod_dir`), and `test_compose_local.py` (teardown-guarded `synthetic_combo_fixture` + targeted `no_totems=True` keeping full totems on E2E & hardcoded-totem tests). |
| 13 | `pyproject.toml` configures `[tool.coverage.run]` (`source = ["ets2_realism"]`, `branch = false`, `core = "sysmon"`, `omit = ["*/__main__.py"]`) and `[tool.coverage.report]` (`show_missing = true`, `skip_covered = true`, `exclude_also`) while keeping `addopts` free of `--cov`, and `.gitignore` ignores `.coverage` and `.coverage.*` (SC-4, `D-08`) | ✓ VERIFIED | Inspected `pyproject.toml:79-102` and `.gitignore:7-8`. Live `pytest tests/test_cli_scaffold.py tests/test_session_fixtures.py --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning` exited 0 (`22 passed`, `0` `CoverageWarning`, `13,861` stmts). |
| 14 | Full offline suite passes under Python 3.12 `sysmon` line coverage with zero `CoverageWarning` and exact measured baseline recorded in `09-08-SUMMARY.md` on current HEAD (SC-4, `D-08`) | ✓ VERIFIED | Verified via `git log --oneline dcf7cd1..HEAD` that HEAD is `f03d017` (`docs(09-08)`) directly atop `46a2978` (`test(09-08)`) with zero code/test changes after `09-08`'s measured run (`788 passed, 34 deselected`, `0` `CoverageWarning`, `TOTAL 90%` / `90.31%` exact, `13,861` stmts / `1,343` missed, `+5.31` pp above Phase 10's `85%` gate). Re-verified `13,861` statement count and zero `CoverageWarning` live in our scoped `sysmon` run. |

**Score:** 14/14 truths verified (0 present, behavior-unverified)

### Prohibitions Verification

All 4 `verification: test` prohibitions declared across Phase 9 plans have wired, passing enforcement verified directly:

| Plan | Prohibition | Tier | Status | Enforcement Evidence |
| --- | --- | --- | --- | --- |
| `09-03` | MUST NOT accelerate heavy test modules by weakening validator/taint/totem assertions or allowing in-place mutation of shared session fixtures across tests | `test` | ✓ VERIFIED | Teardown SHA-256 guards in `tests/conftest.py`, `tests/test_promods_builder.py`, `tests/test_compose_local.py`; mutation detection verified live in `tests/test_session_fixtures.py` (`7/7 passed`); `packages_scanned == 4` preserved in `tests/test_license_taint_gate.py`; `no_totems=False` preserved on E2E & hardcoded-totem tests in `tests/test_compose_local.py` (`9/9 passed`). |
| `09-04` | MUST NOT import `ets2_realism.audit` from `cli/__init__.py`, `cli/_common.py`, any non-audit `cli/*_cmd.py`, or any non-audit domain subpackage | `test` | ✓ VERIFIED | Dynamic universal `audit/` quarantine and intra-`cli/` `audit_cmd.py`-only AST wall enforced live by `tests/test_cli_scaffold.py::test_phase5_ast_dag_isolation_walls` (passed). |
| `09-07` | MUST NOT import `ets2_realism.audit` from any non-audit `cli/*_cmd.py` or call `resolve_bundled_path()` inside `cli/fetch_cmd.py` | `test` | ✓ VERIFIED | Enforced live by `tests/test_cli_scaffold.py::test_phase5_ast_dag_isolation_walls` (passed); inspected `src/ets2_realism/cli/fetch_cmd.py` confirming zero `resolve_bundled_path` references (`LO-01` lazy baseline invariant tested in `tests/test_fetch_pipeline.py`). |
| `09-08` | MUST NOT silently pass a `uv.lock` package with empty license metadata across all three headers or miss copyleft tokens (`GPL`/`AGPL`/`LGPL`/`GPLv3`/`LGPLv2.1`/`GNU General Public License`) | `test` | ✓ VERIFIED | Enforced live by `tests/test_cli_scaffold.py::test_zero_gpl_dependencies_in_lockfile_and_metadata` and `test_copyleft_license_matcher_rejects_gpl_variants_and_accepts_permissive` (both passed). |

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `src/ets2_realism/validate/_manifest.py` | 6 manifest constants, `_parse_and_record_sii_hygiene()`, decomposed `_validate_manifest_*` helpers | ✓ VERIFIED | 597 LOC; explicit `__all__`; Layer 8 isolated; wired into `_contents.py` and `workshop.py`. |
| `src/ets2_realism/validate/_contents.py` | 4 asset/country constants, `_ParsedPackagePayloads`, single-pass `_validate_sii_entry()`, `_check_expected_core_files()`, `_validate_package_contents()`, `_dispatch_profile_invariants()` | ✓ VERIFIED | 682 LOC; passes `doc` directly into all 4 Phase 6 domain parsers; `doc is None` short-circuits; wired into `workshop.py`. |
| `src/ets2_realism/validate/workshop.py` | Facade preserving 10 public constants in `__all__`, direct `ZipArchive`/`DirectoryArchive` mounting, `_validate_versions_sii()`, `_validate_declared_package_target()`, `_validate_workshop_root_entries()` | ✓ VERIFIED | 552 LOC (down from 1,681); `validate/__init__.py` untouched; `ZipArchive` monkeypatch seam intact. |
| `src/ets2_realism/merge/compose.py` | Single-file 5-stage typed decomposition + 3 frozen dataclasses (`_ComposeContext`, `_CountryPatchResult`, `_TotemStageResult`) | ✓ VERIFIED | 858 LOC; zero new files in `merge/`; `merge/__init__.py` untouched; `__all__` preserved verbatim. |
| `src/ets2_realism/cli/{__init__,__main__,_common}.py` | Modular CLI root router (3 monkeypatch seams in `__all__`), module entrypoint, shared helpers & `_SubparsersRegistrar` Protocol | ✓ VERIFIED | `cli.py` and `_legacy.py` deleted; 0 `ets2_realism.audit` imports; `python -m ets2_realism.cli --version` verified live. |
| `src/ets2_realism/cli/{audit,baseline,compose,fetch,package,publish,registry,validate,vfs}_cmd.py` | 9 per-domain CLI command modules; `audit_cmd.py` sole repo importer of `ets2_realism.audit` | ✓ VERIFIED | All 9 modules present, strictly typed, wired in exact original registration order in `cli/__init__.py`; wheel packaging verified live. |
| `tests/__init__.py`, `tests/_fixtures.py`, `tests/conftest.py`, `tests/test_session_fixtures.py` | Wave 0 package marker, shared helpers/integrity snapshots, 4 guarded session fixtures, 7 contract tests | ✓ VERIFIED | All 4 files exist, strictly typed (`basedpyright` 0 errors), and pass live (`7/7`). |
| `pyproject.toml`, `.gitignore` | `[tool.coverage.run]` (`core = "sysmon"`, `branch = false`) & `[tool.coverage.report]`, no `--cov` in `addopts`, `.coverage`/`.coverage.*` ignored | ✓ VERIFIED | Inspected directly; verified zero `CoverageWarning` under `-W error::coverage.exceptions.CoverageWarning`. |
| `tests/test_cli_scaffold.py` | Dynamic version/layout/dep-floor/coverage contracts, dynamic AST DAG walls (incl. top-of-DAG `cli/` and intra-`cli/`), 3-header GPL-free `uv.lock` gate | ✓ VERIFIED | 582 LOC; all 15 tests pass live; strictly read-only. |
| 8 migrated heavy test modules (`tests/test_{validate_workshop,validate_invariants,license_taint_gate,package_builder,publish_ledger,publish_release,promods_builder,compose_local}.py`) | Consume guarded session/module fixtures and `tests._fixtures` helpers without weakening assertions | ✓ VERIFIED | Directly inspected all 8 files; zero teardown SHA-256 anti-mutation failures. |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `src/ets2_realism/validate/workshop.py` | `src/ets2_realism/validate/_contents.py` | `from ets2_realism.validate._contents import ...` | ✓ WIRED | Invokes `_validate_package_contents()` -> `_ParsedPackagePayloads` and `_dispatch_profile_invariants()`. |
| `src/ets2_realism/validate/_contents.py` | `src/ets2_realism/validate/_manifest.py` | `from ets2_realism.validate._manifest import ...` | ✓ WIRED | Calls `_parse_and_record_sii_hygiene()` and `_validate_manifest()`. |
| `src/ets2_realism/validate/_contents.py` | `src/ets2_realism/sii/{country,speed_limits,sign_board,localization}.py` | `parse_*(doc)` | ✓ WIRED | Lines 333, 354, 375, 390, 407 pass `SiiDocument` directly; verified `577`/`576` scans live. |
| `src/ets2_realism/validate/workshop.py` | `src/ets2_realism/vfs/zip_archive.py` | `ZipArchive(...)` | ✓ WIRED | Instantiated directly at lines 341 & 523 preserving monkeypatch seam. |
| `src/ets2_realism/merge/compose.py` | `src/ets2_realism/merge/promods_builder.py` & `validate/workshop.py` | `assert_out_dir_not_tracked(...)`, `validate_local_zip(..., profile="combo")` | ✓ WIRED | Stage 1 line 298 and Stage 5 line 688. |
| `src/ets2_realism/cli/__init__.py` | `src/ets2_realism/cli/*_cmd.py` | `register_*_parser(subparsers)` | ✓ WIRED | All 9 domain registrars imported and called in exact order (lines 38-46). |
| `src/ets2_realism/cli/{fetch,registry,validate,audit}_cmd.py` | `src/ets2_realism/cli/__init__.py` | Function-local `import ets2_realism.cli as cli_pkg` | ✓ WIRED | Dynamic lookups for `cli_pkg.run_price_fetch`, `cli_pkg.validate_law_registry`, `cli_pkg.resolve_bundled_path`. |
| `src/ets2_realism/cli/audit_cmd.py` | `src/ets2_realism/audit/__init__.py` | `from ets2_realism.audit import ...` | ✓ WIRED | Sole repository importer outside `audit/`; enforced by intra-`cli/` AST wall. |
| `tests/conftest.py` | `tests/_fixtures.py` -> `src/ets2_realism/publish/ledger.py` | `snapshot_workshop_integrity()` / `compute_workshop_canonical_sha256()` | ✓ WIRED | Teardown SHA-256 anti-mutation checks execute cleanly on session teardown. |
| `tests/test_cli_scaffold.py` | `pyproject.toml`, `uv.lock`, `src/ets2_realism/cli/audit_cmd.py` | `tomllib.loads()`, `importlib.metadata.metadata()`, `_scan_file_forbidden_imports()` | ✓ WIRED | Verified live (`15/15` passing). |

### Data-Flow Trace (Level 4)

Not applicable to UI rendering (backend CLI / offline library refactoring phase); all runtime data flows (single-pass `SiiDocument` -> domain parsers -> `_ParsedPackagePayloads` -> invariant dispatchers; `_ComposeContext` -> 5 compose stages -> validated `.scs`; `cli_pkg` dynamic seam dispatch -> domain handlers; `uv.lock` -> `importlib.metadata` 3-header audit; session fixtures -> teardown SHA-256 guards) were traced end-to-end and confirmed live with real data (no static stubs or mocks on production paths).

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Static lint, formatting, and strict typing | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright` | `All checks passed!`, `148 files already formatted`, `0 errors, 0 warnings, 0 notes` | ✓ PASS |
| Module CLI entrypoint & version | `uv run --offline python -u -m ets2_realism.cli --version` | `ets2-realism 1.1.0` (exit 0) | ✓ PASS |
| Quarantined taint audit CLI | `uv run --offline python -u -m ets2_realism.cli audit taint --json` | `{"files_scanned": 231, "ok": true, "packages_scanned": 0, "snapshots_scanned": 0, "violation_count": 0, "violations": []}` (exit 0) | ✓ PASS |
| Single-pass 577/576 scan count, `doc is None` short-circuit & internal `validate/` DAG | `uv run --offline python -u -m pytest tests/test_validate_workshop.py -k "test_single_pass or test_validate_internal_dag" -q --tb=short` | `3 passed, 45 deselected in 50.83s` (exit 0) | ✓ PASS |
| Scaffold AST/GPL gates, session fixtures, standalone wheel packaging & combo composer | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_session_fixtures.py tests/test_wheel_packaging.py tests/test_compose_local.py -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` | `34 passed, 1 deselected in 52.04s` | ✓ PASS |
| Python 3.12 `sysmon` coverage zero-`CoverageWarning` | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_session_fixtures.py --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning -q` | `22 passed in 22.55s`, `0` `CoverageWarning`, `TOTAL 13,861 stmts` (exit 0) | ✓ PASS |
| Git HEAD continuity with `09-08` full 788-test `sysmon` baseline | `git log --oneline dcf7cd1..HEAD` | HEAD `f03d017` (`docs(09-08)`) directly atop `46a2978` (`test(09-08)`); zero code/test modifications since `788 passed, 34 deselected, 90% (90.31%) coverage` run | ✓ PASS |

### Probe Execution

No `scripts/*/tests/probe-*.sh` probes exist or are declared for Phase 9 (N/A).

### Requirements Coverage

Cross-referenced every requirement ID declared across `09-01-PLAN.md`..`09-08-PLAN.md` against `.planning/REQUIREMENTS.md` (`ARCH-01`, `ARCH-02`, `ARCH-03`, `ARCH-04`). Zero orphaned requirements.

| Requirement | Source Plan(s) | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `ARCH-01` | `09-01`, `09-02` | Split `validate/workshop.py` into `_manifest.py`, `_contents.py` (single-pass SII validation), and facade `workshop.py`, and decompose `merge/compose.py` into 5 typed internal stages while preserving public exports and monkeypatch seams | ✓ SATISFIED | 3-module acyclic `validate/` split (`577`/`576` scan spy passing), 5-stage `merge/compose.py` with 3 frozen DTOs and zero new files in `merge/`, all exports & seams preserved. |
| `ARCH-02` | `09-04`, `09-07` | Split `src/ets2_realism/cli.py` into modular `src/ets2_realism/cli/` package with `cli/audit_cmd.py` as sole repo importer of `ets2_realism.audit`, preserving `ets2_realism.cli:main`, `build_parser`, and test monkeypatch seams | ✓ SATISFIED | 12-file `src/ets2_realism/cli/` package (`cli.py` & `_legacy.py` deleted), all 3 dynamic seams preserved, `audit_cmd.py` quarantined, `python -m ets2_realism.cli` & standalone wheel tests passing. |
| `ARCH-03` | `09-08` | Modernize `tests/test_cli_scaffold.py` removing brittle exact-subpackage and exact-version-pin coupling while enforcing dynamic AST DAG isolation walls and automated `uv.lock` GPL-free dependency gate | ✓ SATISFIED | Dynamic version/layout/dep-floor/coverage checks, 5 dynamic AST wall families + `paths.py` leaf wall, and 3-header 32-package GPL-free `uv.lock` gate all passing live (`15/15`). |
| `ARCH-04` | `09-03`, `09-05`, `09-06`, `09-08` | Introduce shared session-scoped read-only fixtures in `tests/conftest.py` (guarded by teardown SHA-256 anti-mutation checks) across heavy test modules, and configure `[tool.coverage.*]` (`core = "sysmon"`, `branch = false`) | ✓ SATISFIED | `tests/{__init__,_fixtures,conftest,test_session_fixtures}.py` + all 8 heavy modules migrated with 0 teardown errors; `[tool.coverage.*]` `sysmon` verified zero `CoverageWarning` and `90%` (`90.31%`) full-suite baseline on HEAD. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| *(None)* | — | Zero `TBD`/`FIXME`/`XXX`/`TODO`/`HACK`/`PLACEHOLDER` debt markers or stub implementations found across all 31 modified/created files | — | Clean |

### Human Verification Required

None — all phase behaviors, AST walls, single-pass scan counts, session-fixture anti-mutation guards, GPL-free lockfile checks, standalone wheel smoke checks, and `sysmon` coverage invariants have deterministic automated verification.

### Gaps Summary

No gaps found. All 4 Roadmap Success Criteria, all 14 merged observable truths, all 4 test-tier prohibitions, and all 4 Phase 9 requirements (`ARCH-01`..`ARCH-04`) are verified against the live codebase with zero regressions and clean handoff boundaries to Phase 10 (`CI-01`..`CI-04`).

---

_Verified: 2026-12-06T17:16:00Z_
_Verifier: the agent (gsd-verifier)_
