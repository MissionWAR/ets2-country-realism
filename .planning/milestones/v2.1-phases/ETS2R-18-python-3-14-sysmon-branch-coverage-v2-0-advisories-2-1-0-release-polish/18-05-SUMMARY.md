---
phase: 18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish
plan: 05
subsystem: release-packaging-and-docs
tags: [version-2.1.0, uv-lock, tomllib, ast-fallback, wheel-smoke, python-3.14, python-3.12, docs-sync, py314-04]

# Dependency graph
requires:
  - phase: 18-04
    provides: "Verified Python 3.14.6 sysmon combined line+branch coverage (89.91%) and Python 3.12.13 offline compat across 1,205 tests"
provides:
  - "Atomic 2.1.0 version bump across pyproject.toml, src/ets2_realism/__init__.py (PackageNotFoundError fallback), and uv.lock (single self-version line delta, zero third-party/hash/GPL mutations)"
  - "Dynamic tomllib [project].version lookup in tests/test_paths_discovery.py (with AST PackageNotFoundError fallback assertion) and tests/test_wheel_packaging.py leaving zero hardcoded release version literals"
  - "Full v2.1 synchronization across all 6 USER_DOCS (README.md, CONTRIBUTING.md, docs/USER_GUIDE.md, docs/CLI_REFERENCE.md, docs/ARCHITECTURE.md, and audited docs/WORKSHOP_PUBLISHING.md) + hardened tests/test_docs_sync.py banning legacy 1.1.0"
  - "Standalone ets2_country_realism-2.1.0-py3-none-any.whl (726,364 bytes) verified end-to-end across all 5 isolated external-CWD CLI smoke commands on BOTH CPython 3.14.6 and CPython 3.12.13"
affects: []

# Actuals (#2632)
actuals:
  tokens: 42000
  basis: touched
  tasks: 3
  commits: 3
  plan_head_before: 3f4a4760435dfafab41f075b5ea931873562716a
  plan_head_after: b89222032dffacca760da0b41a9f463fe7afb489

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Dynamic tomllib [project].version + AST PackageNotFoundError fallback verification in test suites so future releases require zero hardcoded test version edits"
    - "Dual-Python (CPython 3.14.6 + CPython 3.12.13) isolated external-CWD standalone wheel smoke verification with strict VIRTUAL_ENV stripping and automatic temp cleanup"

key-files:
  created: []
  modified:
    - pyproject.toml
    - src/ets2_realism/__init__.py
    - uv.lock
    - tests/test_paths_discovery.py
    - tests/test_wheel_packaging.py
    - README.md
    - CONTRIBUTING.md
    - docs/ARCHITECTURE.md
    - docs/USER_GUIDE.md
    - docs/CLI_REFERENCE.md
    - tests/test_docs_sync.py

key-decisions:
  - "Synced uv.lock strictly offline via uv lock --offline + uv sync --locked --offline (never --upgrade), verifying a 2-line unified=0 diff touching only the ets2-country-realism self-version entry (1.1.0 -> 2.1.0)"
  - "Parsed src/ets2_realism/__init__.py with stdlib ast inside tests/test_paths_discovery.py::_init_fallback_version() so PackageNotFoundError fallback parity stays enforced automatically against pyproject.toml"
  - "Scoped check_license_taint_bytes in test_docs_document_v2_1_sysmon_branch_coverage_promods_sync_and_version_parity() to docs/USER_GUIDE.md and docs/WORKSHOP_PUBLISHING.md (preserving read-only OSM audit boundary docs in README/CONTRIBUTING/CLI_REFERENCE/ARCHITECTURE while ets2-realism audit taint guards repo data)"

patterns-established:
  - "Word-boundary stale release version ban ('legacy version 1.1.0', re.compile(r'\\b1\\.1\\.0\\b')) in tests/test_docs_sync.py with explicit adjacency assertions (matches 1.1.0 and 1.1.0 wheel filenames, ignores 2.1.0 and 11.1.0)"

requirements-completed: [PY314-04]

coverage:
  - id: D1
    description: "Atomic 2.1.0 version bump across pyproject.toml, src/ets2_realism/__init__.py, and uv.lock (self-version-only 2-line diff, zero third-party/hash/GPL mutations) with refreshed .venv metadata"
    requirement: "PY314-04"
    verification:
      - kind: unit
        ref: "tests/test_cli_scaffold.py#test_package_version"
        status: pass
      - kind: unit
        ref: "tests/test_cli_scaffold.py#test_zero_gpl_dependencies_in_lockfile_and_metadata"
        status: pass
      - kind: integration
        ref: "git diff --unified=0 3f4a4760435dfafab41f075b5ea931873562716a..0dc5c38 -- uv.lock (single -version = '1.1.0' / +version = '2.1.0' delta)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Dynamic tomllib [project].version lookup in tests/test_paths_discovery.py (with AST PackageNotFoundError fallback parity) and tests/test_wheel_packaging.py leaving zero hardcoded release version literals"
    requirement: "PY314-04"
    verification:
      - kind: unit
        ref: "tests/test_paths_discovery.py#test_version_single_sourced_from_pyproject"
        status: pass
      - kind: integration
        ref: "tests/test_wheel_packaging.py#test_isolated_wheel_external_cwd_cli_smoke_matrix"
        status: pass
    human_judgment: false
  - id: D3
    description: "All 6 USER_DOCS synchronized to v2.1 (2.1.0 wheels/CLI, Python 3.14 sysmon --cov-branch + branch = true + compat-py312, publish/smoke_probe.py, publish/promods_sync.py) and locked by tests/test_docs_sync.py with legacy 1.1.0 ban and zero taint"
    requirement: "PY314-04"
    verification:
      - kind: unit
        ref: "tests/test_docs_sync.py#test_docs_document_v2_1_sysmon_branch_coverage_promods_sync_and_version_parity"
        status: pass
      - kind: unit
        ref: "tests/test_docs_sync.py#test_user_docs_contain_zero_stale_tokens_and_workstation_paths"
        status: pass
      - kind: integration
        ref: "ets2-realism audit taint (files_scanned=233, violations=0)"
        status: pass
    human_judgment: false
  - id: D4
    description: "Built standalone ets2_country_realism-2.1.0-py3-none-any.whl passes all 5 isolated external-CWD CLI smoke commands (--version printing 2.1.0, registry validate --json, package build --edition summer, validate local, compose-local --dry-run --json) on BOTH CPython 3.14.6 and CPython 3.12.13"
    requirement: "PY314-04"
    verification:
      - kind: e2e
        ref: "uv build --wheel --no-build-isolation --offline -> isolated external-CWD 5-command wheel smoke on Python 3.14.6 (SMOKE_OK py=3.14 version='ets2-realism 2.1.0' commands=5/5)"
        status: pass
      - kind: e2e
        ref: "uv build --wheel --no-build-isolation --offline -> isolated external-CWD 5-command wheel smoke on Python 3.12.13 (SMOKE_OK py=3.12 version='ets2-realism 2.1.0' commands=5/5)"
        status: pass
    human_judgment: false

# Metrics
duration: 47min
completed: 2026-12-29
status: complete
---

# Phase 18 Plan 05: Atomic `2.1.0` Release Bump, Dynamic Version Tests, v2.1 Doc Sync & Dual-Python Wheel Smoke Summary

**Bumped `ets2-country-realism` atomically from `1.1.0` to `2.1.0` across `pyproject.toml`, `src/ets2_realism/__init__.py`, and `uv.lock` (single self-version line delta, zero third-party/hash changes), refactored version tests to dynamic `tomllib` + AST fallback checks, synchronized all 6 `USER_DOCS` and `tests/test_docs_sync.py` to v2.1 with legacy `1.1.0` banned, and verified standalone `ets2_country_realism-2.1.0-py3-none-any.whl` passes all 5 isolated external-CWD CLI smoke commands on both Python `3.14.6` and Python `3.12.13`.**

## Performance

- **Duration:** 47 min (wall time dominated by Windows full-suite verification and missed-exit wakeup waits)
- **Started:** 2026-12-29T12:51:34Z
- **Completed:** 2026-12-29T13:38:06Z
- **Tasks:** 3 (Task 1 tracer + Tasks 2–3 auto)
- **Files modified:** 11

## Accomplishments
- Executed atomic `2.1.0` version bump in strict dependency order (`pyproject.toml` + `src/ets2_realism/__init__.py` -> `uv lock --offline` -> `uv sync --locked --offline`), confirming `git diff --unified=0 uv.lock` changed strictly the single `ets2-country-realism` version line (`-version = "1.1.0"` / `+version = "2.1.0"`) with zero third-party, hash, or GPL mutations (`D-13`).
- Refactored `tests/test_paths_discovery.py` and `tests/test_wheel_packaging.py` to read `[project].version` dynamically from `pyproject.toml` via stdlib `tomllib` (rejecting empty/whitespace strings), added AST inspection `_init_fallback_version()` verifying `except PackageNotFoundError: __version__ = "2.1.0"` parity in `src/ets2_realism/__init__.py`, and removed all hardcoded `"1.1.0"` release literals (`D-14`).
- Synchronized all 6 `USER_DOCS` (`README.md`, `CONTRIBUTING.md`, `docs/ARCHITECTURE.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, and audited `docs/WORKSHOP_PUBLISHING.md`) to v2.1 (`2.1.0` wheel/CLI strings, Python `3.14` `COVERAGE_CORE=sysmon --cov-branch --cov-fail-under=85` + `branch = true` + `compat-py312`, Phase 16 `publish/smoke_probe.py`, and Phase 17 `publish/promods_sync.py` 4-edition `publish local-sync`), and hardened `tests/test_docs_sync.py` with `("legacy version 1.1.0", re.compile(r"\b1\.1\.0\b"))`, `"branch = true"`, and `test_docs_document_v2_1_sysmon_branch_coverage_promods_sync_and_version_parity()` (`D-15`).
- Built standalone `ets2_country_realism-2.1.0-py3-none-any.whl` (`726,364` bytes) offline via `uv build --wheel --no-build-isolation --offline` and verified all 5 isolated external-CWD CLI smoke commands pass identically on BOTH CPython `3.14.6` and CPython `3.12.13`, with all temporary wheel/venv directories cleaned up and `.venv` preserved on Python `3.14.6` (`D-16`).

## Dual-Python Standalone Wheel Smoke Matrix (`D-16`)

| Runtime | Wheel Artifact | `--version` Output | `registry validate --json` | `package build --edition summer` | `validate local` | `compose-local --dry-run --json` | Cleanup |
|---------|----------------|--------------------|----------------------------|----------------------------------|------------------|----------------------------------|---------|
| **CPython `3.14.6`** | `ets2_country_realism-2.1.0-py3-none-any.whl` (`726,364` bytes) | `ets2-realism 2.1.0` | `ok: true` (exit `0`) | `579` files (exit `0`) | `0 errors, 0 warnings` (exit `0`) | `ok: true` (exit `0`) | Temp dir deleted (`exists=False`) |
| **CPython `3.12.13`** | `ets2_country_realism-2.1.0-py3-none-any.whl` (`726,364` bytes) | `ets2-realism 2.1.0` | `ok: true` (exit `0`) | `579` files (exit `0`) | `0 errors, 0 warnings` (exit `0`) | `ok: true` (exit `0`) | Temp dir deleted (`exists=False`) |

## Task Commits

Each task was committed atomically:

1. **Task 1: Bump version atomically to 2.1.0 and refactor version tests to dynamic tomllib lookup (`D-13`, `D-14`)** - `0dc5c38` (`chore(18-05): bump version atomically to 2.1.0 and load version dynamically in tests`)
2. **Task 2: Sync README.md, CONTRIBUTING.md, and docs/ARCHITECTURE.md to v2.1 (`D-15`)** - `c490174` (`docs(18-05): sync README.md, CONTRIBUTING.md, and docs/ARCHITECTURE.md to v2.1`)
3. **Task 3: Sync USER_GUIDE.md & CLI_REFERENCE.md, harden test_docs_sync.py, and run dual Python 3.14 + 3.12 2.1.0 wheel smoke (`D-15`, `D-16`)** - `b892220` (`docs(18-05): sync USER_GUIDE.md & CLI_REFERENCE.md to 2.1.0 and harden test_docs_sync.py`)

## Files Created/Modified
- `pyproject.toml` - Bumped `[project].version` from `"1.1.0"` to `"2.1.0"`.
- `src/ets2_realism/__init__.py` - Updated `PackageNotFoundError` fallback `__version__ = "2.1.0"`.
- `uv.lock` - Updated single `ets2-country-realism` self-version line (`1.1.0` -> `2.1.0`) via `uv lock --offline`.
- `tests/test_paths_discovery.py` - Added `_pyproject_version()` (`tomllib`) and `_init_fallback_version()` (`ast`), updated `_make_fake_checkout()`, and renamed `test_version_single_sourced_1_1_0` -> `test_version_single_sourced_from_pyproject`.
- `tests/test_wheel_packaging.py` - Replaced hardcoded `EXPECTED_VERSION = "1.1.0"` with `_load_expected_version()` reading `[project].version` via `tomllib`.
- `README.md` - Updated wheel install examples to `2.1.0`, documented 4-edition ProMods auto-sync (`publish/promods_sync.py`) and read-only post-upload smoke probing (`publish/smoke_probe.py`), and synced Python `3.14` `--cov-branch` + `compat-py312` CI gates.
- `CONTRIBUTING.md` - Updated CI & local pytest coverage instructions to Python `3.14` `COVERAGE_CORE=sysmon --cov-branch --cov-fail-under=85` (`branch = true`, omitted `core`) + `compat-py312`, and noted automated 4-edition `publish local-sync --include-promods` in Friday Handoff.
- `docs/ARCHITECTURE.md` - Updated package version references to `2.1.0`, documented `publish/smoke_probe.py` and `publish/promods_sync.py` across AST wall table, data flow, abstractions, and directory tree, and updated CI description to Python `3.14` `sysmon` combined line+branch coverage (`branch = true`) + parallel `compat-py312`.
- `docs/USER_GUIDE.md` - Updated standalone wheel install commands to `ets2_country_realism-2.1.0-py3-none-any.whl` while preserving §7 Coach policy intact.
- `docs/CLI_REFERENCE.md` - Updated all three `1.1.0` version/wheel references to `2.1.0`.
- `tests/test_docs_sync.py` - Added `("legacy version 1.1.0", re.compile(r"\b1\.1\.0\b"))` to `_STALE_TOKEN_PATTERNS`, updated `"branch = false"` -> `"branch = true"`, and added `test_docs_document_v2_1_sysmon_branch_coverage_promods_sync_and_version_parity()`.

## Decisions Made
- Kept `uv.lock` strictly offline-synced (`uv lock --offline` + `uv sync --locked --offline`) with a verified 2-line self-version diff and zero third-party or hash mutations.
- Added explicit adjacency boundary assertions on `legacy version 1.1.0` inside `test_docs_document_v2_1_sysmon_branch_coverage_promods_sync_and_version_parity()` proving `\b1\.1\.0\b` catches standalone `1.1.0` and `ets2_country_realism-1.1.0-py3-none-any.whl` while ignoring `2.1.0` and `11.1.0`.

## Deviations from Plan

None - plan executed exactly as written.

## Verification Summary
- **Task 1 (`pyproject.toml` / `__init__.py` / `uv.lock` / dynamic version tests):** `53 passed in 14.03s` (`tests/test_cli_scaffold.py`, `tests/test_paths_discovery.py`, `tests/test_wheel_packaging.py`); `uv.lock` diff strictly `['-version = "1.1.0"', '+version = "2.1.0"']`.
- **Task 2 (`README.md` / `CONTRIBUTING.md` / `docs/ARCHITECTURE.md`):** UTF-8 no-BOM, LF-only, trailing LF, zero `1.1.0`, v2.1 tokens verified; `ets2-realism audit taint` PASSED (`233` files, `0` violations).
- **Task 3 (`USER_GUIDE.md` / `CLI_REFERENCE.md` / `test_docs_sync.py` / `test_license_taint_gate.py`):** `40 passed in 13.75s`; `ruff check` (`All checks passed!`), `ruff format --check` (`173 files already formatted`), `basedpyright` (`0 errors, 0 warnings, 0 notes`), `ets2-realism audit taint` (`PASSED`, `0` violations).
- **Dual-Python External-CWD Wheel Smoke (`D-16`):** `ets2_country_realism-2.1.0-py3-none-any.whl` (`726,364` bytes) passed `5/5` isolated external-CWD CLI commands on BOTH Python `3.14.6` and Python `3.12.13`.
- **Full Python `3.14.6` `sysmon` Branch Coverage & Python `3.12.13` Compat Re-verification:**
  - Full Python `3.14.6` `COVERAGE_CORE=sysmon --cov=ets2_realism --cov-branch -W error::coverage.exceptions.CoverageWarning` run: `1,205 passed` (`0` `CoverageWarning`, including newly added v2.1 doc-sync test; 1 transient Windows `%TEMP%` `shutil.rmtree` flake in unrelated `test_publish_steamcmd.py`, confirmed passing on re-run below).
  - Targeted `tests/test_publish_steamcmd.py` re-run (`test_wr06_secret_files_registered_for_shredding_before_write_on_chmod_failure` and `test_steamcmd_config_vdf_uses_isolated_temp_home_and_never_mutates_real_home`): `2 passed in 0.45s`.
  - Python `3.12.13` un-instrumented verification across all 5 Plan `18-05` touched/related suites (`test_cli_scaffold.py`, `test_paths_discovery.py`, `test_wheel_packaging.py`, `test_docs_sync.py`, `test_license_taint_gate.py`): `93 passed in 104.35s` with `ets2_realism.__version__ == "2.1.0"`, followed by `.venv` restoration to CPython `3.14.6` (`uv sync --locked --python 3.14 --offline`).

## Issues Encountered
- **Transient Windows `%TEMP%` directory-cleanup race in `tests/test_publish_steamcmd.py`:** During long consecutive runs under Windows, two pre-existing `tests/test_publish_steamcmd.py` tests asserting `list(temp_root.iterdir()) == []` after `shutil.rmtree(..., ignore_errors=True)` transiently saw a lingering `ets2r-steamcmd-*` temp directory (classic Windows file-handle/indexer hold; unrelated to Plan `18-05` which made zero edits to `publish/steamcmd.py`). Both tests passed immediately when re-run (`2 passed in 0.45s`).
- **Windows `pwsh` missed exit wakeup:** Long-running backgrounded `pytest` and wheel-smoke commands occasionally missed their post-exit wakeup signal after completing cleanly; checking `manage_task(Action="status")` and killing completed handles kept execution moving cleanly.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Phase 18 (`5/5` plans) and all 4 Phase 18 requirements (`PY314-01`, `PY314-02`, `PY314-03`, `PY314-04`) are complete.
- All 16 v2.1 milestone requirements across Phases 15–18 are satisfied and ready for phase verification and milestone closure.

## Self-Check: PASSED
- All 11 modified files verified on disk (`pyproject.toml`, `src/ets2_realism/__init__.py`, `uv.lock`, `tests/test_paths_discovery.py`, `tests/test_wheel_packaging.py`, `README.md`, `CONTRIBUTING.md`, `docs/ARCHITECTURE.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `tests/test_docs_sync.py`).
- All 3 task commits (`0dc5c38`, `c490174`, `b892220`) verified as ancestors of `HEAD`, matching measured `commits: 3` (`3f4a4760435dfafab41f075b5ea931873562716a..b89222032dffacca760da0b41a9f463fe7afb489`).
- Coverage block (`D1`–`D4`) validated via `uat.classify-coverage` with non-empty `status: pass` entries and `human_judgment: false` for all shipped deliverables.

---
*Phase: 18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish*
*Completed: 2026-12-29*
