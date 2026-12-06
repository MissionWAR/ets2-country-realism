---
phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
plan: "08"
subsystem: testing
tags: [pytest, ast, quarantine, license-compliance, coverage, sysmon, uv-lock]

# Dependency graph
requires:
  - phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
    provides: "09-03 Wave 0 session fixtures (tests/_fixtures.py, tests/conftest.py) and Python 3.12 sysmon [tool.coverage.*] config"
  - phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
    provides: "09-04 & 09-07 modular src/ets2_realism/cli/ package with audit_cmd.py as sole repository importer of ets2_realism.audit"
  - phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
    provides: "09-05 & 09-06 migration of all 8 heavy test modules to SHA-256 anti-mutation-guarded session fixtures"
provides:
  - "Modernized tests/test_cli_scaffold.py with dynamic [project].version checks, hygienic package layout (requiring cli/ and forbidding cli.py), normalized runtime/dev dep sets + minimum version floors, and [tool.coverage.*] sysmon assertions"
  - "Dynamic AST DAG isolation walls across all discovered subpackages enforcing 6 offline domain walls, audit/ outbound wall, universal audit/ quarantine, top-of-DAG cli/ wall, intra-cli/ audit_cmd.py-only quarantine, and stdlib-only paths.py leaf wall"
  - "Automated 3-header (License-Expression, License, Classifier) uv.lock GPL-free dependency gate + _COPYLEFT_LICENSE_RE positive/negative matcher unit tests"
  - "Measured Python 3.12 sysmon line coverage baseline: 90% (90.31% exact; 13,861 statements, 1,343 missed, 22 files at 100%) across 788 passing offline tests with zero CoverageWarning"
affects:
  - "Phase 10 CI-02/CI-03 (pins GitHub Actions SHAs, wires COVERAGE_CORE=sysmon --cov=ets2_realism --cov-fail-under=85 --no-cov-on-fail into ci.yml, and updates test_ci_workflow_configuration() in lockstep)"

# Actuals (#2632) & measured commit ledger (#3968)
actuals:
  tokens: 6177
  tasks: 3
  commits: 2
plan_head_before: dc56b57ff1d46d7cff7aa8bb917f1714c3cb937c
plan_head_after: 46a2978ec4a852829374d6abf97d5e768008fd72

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Dynamic subpackage discovery via Path.iterdir() for universal audit/ quarantine and top-of-DAG cli/ AST DAG walls plus single-file _scan_file_forbidden_imports() for intra-cli/ audit_cmd.py-only quarantine"
    - "3-header (License-Expression, License, Classifier) uv.lock copyleft gate rejecting empty metadata and GPL/LGPL/AGPL/GPLv3/LGPLv2.1/GNU General Public License tokens while skipping non-direct OS-conditional PackageNotFoundError"
    - "Un-instrumented local pytest default with opt-in Python 3.12 PEP 669 sysmon line coverage (-W error::coverage.exceptions.CoverageWarning)"

key-files:
  created: []
  modified:
    - tests/test_cli_scaffold.py

key-decisions:
  - "Kept test_ci_workflow_configuration() untouched in Phase 9 so Phase 10 (CI-02/CI-03) updates .github/workflows/ci.yml and its workflow contract assertions in lockstep"
  - "Retained fail-closed copyleft regex (_COPYLEFT_LICENSE_RE) catching GPL/LGPL/AGPL/GPLv3/LGPLv2.1/GNU General Public License across all 3 metadata headers while explicitly verifying permissive SPDX OR dual-license (Apache-2.0 OR BSD-2-Clause from packaging) and MIT-CMU (from pillow)"
  - "Included a built-in scanner sanity check confirming cli/audit_cmd.py is detected as importing ets2_realism.audit while all other cli/*.py files report zero audit imports"

patterns-established:
  - "Any new future subpackage added under src/ets2_realism/ is automatically audited by both the universal audit/ quarantine wall and the top-of-DAG cli/ wall without editing hardcoded package lists"
  - "Every uv.lock dependency must declare non-empty permissive license metadata in at least one of License-Expression, License, or License :: Classifier headers, and every direct runtime dependency in [project].dependencies must be installed and audited on every platform"

requirements-completed:
  - ARCH-03
  - ARCH-04

coverage:
  - id: D1
    description: "Modernized scaffold contracts in tests/test_cli_scaffold.py (dynamic _pyproject_version(), hygienic package layout requiring cli/ and forbidding cli.py, normalized runtime/dev dep sets + minimum installed version floors, [tool.coverage.*] sysmon config assertions, zero --cov in addopts) and dynamic AST DAG isolation walls (6 offline walls, audit/ outbound wall, universal audit/ quarantine, top-of-DAG cli/ wall, intra-cli/ audit_cmd.py-only quarantine, stdlib-only paths.py leaf)"
    requirement: "ARCH-03"
    verification:
      - kind: unit
        ref: "uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest tests/test_cli_scaffold.py -x (0 ruff/basedpyright errors, 13 passed in 0.97s)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Added 3-header uv.lock GPL-free dependency gate (test_zero_gpl_dependencies_in_lockfile_and_metadata) and _COPYLEFT_LICENSE_RE positive/negative matcher unit tests (covering GPL/LGPL/AGPL/GPLv3/LGPLv2.1/GNU General Public License rejection and permissive MIT/Apache-2.0/BSD/MPL-2.0/PSF-2.0/MIT-CMU/SPDX OR acceptance) verified idempotent across consecutive runs"
    requirement: "ARCH-03"
    verification:
      - kind: unit
        ref: "uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest tests/test_cli_scaffold.py -x (run twice consecutively: 15 passed in 1.02s and 15 passed in 1.01s, zero untracked artifacts)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Executed full Phase 9 offline verification suite under Python 3.12 sysmon line coverage (-W error::coverage.exceptions.CoverageWarning), standalone wheel packaging smoke, all 8 session-fixture-migrated test modules with zero teardown SHA-256 errors, and ets2-realism audit taint --json, recording the exact 90% (90.31%) coverage baseline for Phase 10 CI-03"
    requirement: "ARCH-04"
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest -m \"not live_network and not local_ets2 and not local_promods\" --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning (788 passed, 34 deselected, 0 CoverageWarning, TOTAL 90% [13,861 stmts / 1,343 miss] in 914.28s)"
        status: pass
      - kind: integration
        ref: "uv run --offline python -u -m ets2_realism.cli audit taint --json (ok=true, files_scanned=231, violation_count=0)"
        status: pass
    human_judgment: false

# Metrics
duration: 22min
completed: 2026-12-06
status: complete
---

# Phase 09 Plan 08: Scaffold Modernization, Dynamic AST DAG Walls, GPL-Free `uv.lock` Gate & `sysmon` Coverage Baseline Summary

**Modernized `tests/test_cli_scaffold.py` with dynamic version/layout/coverage contracts, dynamic AST DAG quarantine walls (including top-of-DAG `cli/` and intra-`cli/` `audit_cmd.py`-only), a 3-header `uv.lock` GPL-free dependency gate across all 32 locked packages, and verified a `90%` (`90.31%`) Python 3.12 `sysmon` line coverage baseline across all 788 offline tests with zero `CoverageWarning`.**

## Performance

- **Duration:** 22 min
- **Started:** 2026-12-06T16:40:30Z
- **Completed:** 2026-12-06T17:02:45Z
- **Tasks:** 3 (2 code commits + 1 read-only full verification & baseline capture)
- **Files modified:** 1 (`tests/test_cli_scaffold.py`)

## Accomplishments

- **Modernized Scaffold & Packaging Contracts (`ARCH-03`, `D-05`, `D-08`):** Removed all hardcoded `"1.1.0"` literals and brittle exact dependency specifier / upper-bound version pins from `tests/test_cli_scaffold.py`. Version checks now dynamically compare `ets2_realism.__version__`, `importlib.metadata.version("ets2-country-realism")`, and `main(["--version"])` against `pyproject.toml`'s `[project].version`. Layout checks enforce required core entries (including `"cli"`), forbid `"cli.py"`, and validate directory/file hygiene (`__init__.py`, `.py`, or `py.typed`) without a brittle closed upper-bound set. Added `[tool.coverage.run]` (`source = ["ets2_realism"]`, `branch = false`, `core = "sysmon"`, `"*/__main__.py"` omit), `[tool.coverage.report]` (`show_missing = true`, `skip_covered = true`), and `not any(arg.startswith("--cov") for arg in addopts)` assertions while leaving `test_ci_workflow_configuration()` untouched for Phase 10.
- **Dynamic AST DAG Isolation Walls (`ARCH-03`, `D-05`, `T-09-14`):** Extracted `_scan_file_forbidden_imports()` and switched `test_phase5_ast_dag_isolation_walls()` to dynamically discover all subpackages under `src/ets2_realism/` via `iterdir()`. Enforced all 5 wall families: (1) all 6 offline `wall_specs`, (2) `audit/` outbound wall, (3) universal `audit/` quarantine on every non-`audit`/non-`cli` subpackage + `src/ets2_realism/__init__.py`, (4) top-of-DAG `cli/` wall forbidding any domain subpackage or `__init__.py` from importing `ets2_realism.cli`, and (5) intra-`cli/` quarantine verifying `src/ets2_realism/cli/audit_cmd.py` is the sole importer of `ets2_realism.audit` inside `cli/`. Kept `test_paths_module_is_stdlib_only_leaf()` intact.
- **3-Header GPL-Free `uv.lock` Gate (`ARCH-03`, `D-06`, `T-09-13`):** Added `_COPYLEFT_LICENSE_RE`, positive/negative unit tests (`test_copyleft_license_matcher_rejects_gpl_variants_and_accepts_permissive`), and `test_zero_gpl_dependencies_in_lockfile_and_metadata()` auditing all 32 locked packages across `License-Expression`, `License`, and `License ::` `Classifier` headers, failing on empty metadata or copyleft tokens (`GPL`/`AGPL`/`LGPL`/`GPLv3`/`LGPLv2.1`/`GNU ... General Public License`), skipping non-direct platform-conditional `PackageNotFoundError` (e.g., Windows-only `colorama` on Linux CI), and strictly requiring every direct runtime dependency in `[project].dependencies` to be installed and audited.
- **Measured Python 3.12 `sysmon` Line Coverage Baseline (`ARCH-04`, `D-08`):** Verified the entire Phase 9 codebase and test suite end-to-end under strict static gates, Python 3.12 `sysmon` line coverage (`-W error::coverage.exceptions.CoverageWarning`), wheel packaging smoke (`tests/test_wheel_packaging.py`), session fixture anti-mutation guards (`tests/test_session_fixtures.py` + all 8 migrated heavy modules), and `ets2-realism audit taint --json`.

## Measured Python 3.12 `sysmon` Coverage Baseline (Handoff to Phase 10 `CI-03`)

- **Command:** `uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning`
- **Environment:** Python `3.12.13` (`win32`), `pytest 9.2.0`, `pytest-cov 7.1.0`, `coverage` `core = "sysmon"`, `branch = false`
- **Result:** **`788 passed, 34 deselected, 1 warning`** in **`914.28s` (`15m 14s`)**
  - The 1 warning is the intentional `zipfile.UserWarning: Duplicate name: 'manifest.sii'` in `tests/test_validate_workshop.py::test_hi03_pkg_zip_mount_errors_root_links_and_duplicate_noncanonical_zip_entries`.
  - **`0` `CoverageWarning`** (strictly enforced via `-W error::coverage.exceptions.CoverageWarning`, confirming native PEP 669 `sysmon` execution with zero fallback to `ctrace`).
  - **`0` session-fixture teardown SHA-256 anti-mutation errors** across all 8 migrated heavy test modules.
- **Coverage Summary:**
  - **TOTAL:** **`90%`** (**`90.31%`** exact — `13,861` statements, `1,343` missed, `12,518` covered; `22` modules at `100%` skipped by `skip_covered = true`)
  - **Headroom above Phase 10 `--cov-fail-under=85` gate (`CI-03`):** **`+5.31` percentage points**
- **Per-Subpackage Highlights (Phase 9 Refactored Modules):**
  - `src/ets2_realism/cli/`: `__init__.py` `94%`, `_common.py` `98%`, `audit_cmd.py` `94%`, `compose_cmd.py` `99%`, `package_cmd.py` `87%`, `publish_cmd.py` `87%`, `registry_cmd.py` `87%`, `validate_cmd.py` `91%`, `vfs_cmd.py` `89%` (`baseline_cmd.py`, `fetch_cmd.py` `100%`)
  - `src/ets2_realism/merge/compose.py`: `95%` (`299` stmts, `15` missed)
  - `src/ets2_realism/validate/`: `_contents.py` `88%`, `_manifest.py` `82%`, `invariants.py` `88%`, `workshop.py` `76%` (`models.py`, `__init__.py` `100%`)
  - `src/ets2_realism/paths.py`: `95%` (`321` stmts, `15` missed)
  - Lowest individual modules (all defensive error/edge paths): `merge/scanner.py` (`73%`), `registry/loader.py` (`74%`), `validate/workshop.py` (`76%`), `vfs/dir_archive.py` (`80%`), `validate/_manifest.py` (`82%`), `audit/osm_speeds.py` (`83%`), `normalize/fuel.py` (`84%`).
- **Taint Audit:** `uv run --offline python -u -m ets2_realism.cli audit taint --json` exited `0` with `{"files_scanned": 231, "ok": true, "packages_scanned": 0, "snapshots_scanned": 0, "violation_count": 0, "violations": []}`.
- **Cleanup:** Confirmed `.coverage` is ignored by `.gitignore` and deleted `.coverage` afterwards so the working tree remains clean.

## Task Commits

Each code task was committed atomically:

1. **Task 1: Modernize version, layout, dependency-floor, and `[tool.coverage.*]` contract assertions plus dynamic AST DAG walls in `tests/test_cli_scaffold.py`** - `84db804` (`test`)
2. **Task 2: Add automated 3-header GPL-free `uv.lock` dependency gate and copyleft regex unit tests in `tests/test_cli_scaffold.py`** - `46a2978` (`test`)
3. **Task 3: Execute full Phase 9 offline gate, standalone wheel smoke, taint audit, and measured Python 3.12 `sysmon` coverage baseline** - read-only verification run (no source/test edits required)

## Files Created/Modified

- `tests/test_cli_scaffold.py` - Added `_normalize_dep_name`, `_parse_version_prefix`, `_scan_file_forbidden_imports`, `_COPYLEFT_LICENSE_RE`, `test_copyleft_license_matcher_rejects_gpl_variants_and_accepts_permissive`, and `test_zero_gpl_dependencies_in_lockfile_and_metadata`; upgraded `test_package_version`, `test_cli_version`, `test_active_phase_only_package_layout`, `test_pyproject_metadata_and_quality_gates`, runtime distribution metadata tests, and `test_phase5_ast_dag_isolation_walls`.

## Decisions Made

- Used `re.split(r"[<>=!~;\s\[]", spec, maxsplit=1)` with explicit `maxsplit=1` keyword argument to comply with Ruff `B034`.
- Included real lockfile permissive formats (`"Apache-2.0 OR BSD-2-Clause"` from `packaging` and `"MIT-CMU"` from `pillow`) in `test_copyleft_license_matcher_rejects_gpl_variants_and_accepts_permissive` alongside all copyleft variants (`GPL`, `GPL-3.0`, `GPL-3.0-only`, `GPLv3`, `LGPL`, `LGPLv2.1`, `AGPL-3.0-only`, `AGPLv3`, `GNU ... General Public License`).
- Added a positive assertion inside the intra-`cli/` quarantine wall verifying `_scan_file_forbidden_imports` detects `ets2_realism.audit` inside `cli/audit_cmd.py` (preventing silent scanner regressions) while enforcing zero `ets2_realism.audit` imports across every other file in `src/ets2_realism/cli/`.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- Passing `-m "not live_network and not local_ets2 and not local_promods"` in Task 3 explicitly alongside the coverage flags was necessary because CLI `-m` overrides `pyproject.toml`'s default `addopts` `-m "not live_network"`, ensuring both live-network and local-SteamLibrary tests remained deselected inside the Windows sandbox.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- **Phase 9 Complete (`8/8` plans, `ARCH-01`..`ARCH-04` satisfied):** All monolithic core modules decomposed, modular `cli/` package locked behind dynamic AST DAG walls, 32-package `uv.lock` verified 100% GPL-free across all 3 metadata headers, all 8 heavy test modules migrated to SHA-256 anti-mutation-guarded session fixtures, and empirical `90%` (`90.31%`) Python 3.12 `sysmon` line coverage baseline established.
- **Ready for Phase 10 (`CI-01`..`CI-04`):** `ci.yml` and `test_ci_workflow_configuration()` remain aligned and ready for Phase 10 lockstep SHA-pinning (`CI-02`), `--cov-fail-under=85 --no-cov-on-fail` + external-CWD wheel smoke wiring (`CI-03`), `publish format-summary` / `audit format-summary` CLI helpers (`CI-01`), and release docs (`CI-04`).

## Self-Check: PASSED

- Verified `tests/test_cli_scaffold.py` exists and passes `ruff check`, `ruff format --check`, `basedpyright`, and consecutive `pytest tests/test_cli_scaffold.py` runs (`15/15` passed).
- Verified Task 1 commit `84db804` and Task 2 commit `46a2978` are ancestors of `HEAD` (`46a2978ec4a852829374d6abf97d5e768008fd72`).
- Verified full offline suite (`788 passed, 34 deselected`, `0 CoverageWarning`, `90%` coverage) and `audit taint --json` (`ok: true`, `0` violations).

---
*Phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture*
*Completed: 2026-12-06*
