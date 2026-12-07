---
phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
plan: "03"
subsystem: testing
tags: [pytest, fixtures, sha256, anti-mutation, coverage, sysmon, python312]

# Dependency graph
requires:
  - phase: 05-phase-a-publishing-release-orchestration-ci-cd
    provides: "compute_workshop_canonical_sha256() in publish/ledger.py and build_core_editions() in package/builder.py"
  - phase: 07-standalone-wheel-packaging-platform-discovery-dynamic-anchor-year
    provides: "Baseline JSON assets under data/baselines/ets2_1.62_def and clean-room 225-country law registry"
provides:
  - "tests/__init__.py package marker enabling strict `from tests._fixtures import ...` without altering pyproject.toml pythonpath"
  - "tests/_fixtures.py exporting repo path constants, SESSION_PACKAGE_VERSION, frozen SessionBaselines, clone_workshop(), rebuild_zip_with_mutations(), snapshot_workshop_integrity(), and snapshot_edition_integrity()"
  - "tests/conftest.py providing 4 session-scoped read-only fixtures (session_baselines, session_law_registry, session_core_editions, 76-file session_minimal_workshop_summer) with teardown SHA-256 anti-mutation guards"
  - "tests/test_session_fixtures.py contract test suite verifying all 4 fixtures, 76-file minimal Workshop validation, clone isolation, and canonical + raw manifest.sii SHA-256 mutation detection"
  - "pyproject.toml [tool.coverage.run] (core='sysmon', branch=false) and [tool.coverage.report] configuration with zero --cov in pytest addopts, plus .coverage/.coverage.* rules in .gitignore"
affects:
  - "09-05-PLAN (heavy test module migration batch 1)"
  - "09-06-PLAN (heavy test module migration batch 2)"
  - "09-08-PLAN (test_cli_scaffold coverage contract assertions & measured sysmon baseline)"
  - "Phase 10 CI-03 (--cov-fail-under=85 gate in ci.yml)"

# Actuals (#2632) & measured commit ledger (#3968)
actuals:
  tokens: 4241
  tasks: 2
  commits: 3
plan_head_before: ea1a0cefa9b9b8654eec97b1ee855b0cb3910f4b
plan_head_after: be8bc98666875687ff675c3f7cf548100b219800

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Session-scoped read-only fixture sharing paired with teardown SHA-256 anti-mutation guards (canonical Workshop SHA-256 + raw universal/manifest.sii SHA-256 + local ZIP SHA-256)"
    - "Python 3.12 PEP 669 sysmon line-only coverage configured via pyproject.toml [tool.coverage.*] while keeping default pytest addopts un-instrumented"

key-files:
  created:
    - tests/__init__.py
    - tests/_fixtures.py
    - tests/conftest.py
    - tests/test_session_fixtures.py
  modified:
    - pyproject.toml
    - .gitignore

key-decisions:
  - "Typed session_law_registry as LawRegistryBundle (the actual return type of load_law_registry) and asserted 461 fuel boards in session_baselines matching data/baselines/ets2_1.62_def/manifest.json"
  - "Paired compute_workshop_canonical_sha256() with raw universal/manifest.sii SHA-256 in snapshot_workshop_integrity() so package_version-only mutations cannot bypass teardown anti-mutation checks"

patterns-established:
  - "Test modules import shared helpers and types via `from tests._fixtures import ...` while consuming session fixtures via pytest injection from `tests/conftest.py`"
  - "Mutation tests clone read-only session Workshop trees into function-scoped tmp_path via clone_workshop() or mutate ZIPs via rebuild_zip_with_mutations()"

requirements-completed:
  - ARCH-04

coverage:
  - id: D1
    description: "Wave 0 shared read-only session fixtures (session_baselines, session_law_registry, session_core_editions, 76-file session_minimal_workshop_summer) with teardown SHA-256 anti-mutation guards and helper module tests/_fixtures.py"
    requirement: "ARCH-04"
    verification:
      - kind: unit
        ref: "tests/test_session_fixtures.py (7 passed, teardown anti-mutation guards verified)"
        status: pass
      - kind: integration
        ref: "uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest tests/test_session_fixtures.py tests/test_cli_scaffold.py -x (20 passed, 0 diagnostics)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Python 3.12 PEP 669 sysmon [tool.coverage.run] & [tool.coverage.report] config in pyproject.toml (keeping addopts free of --cov) and .coverage/.coverage.* ignore rules in .gitignore"
    requirement: "ARCH-04"
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest tests/test_session_fixtures.py tests/test_cli_scaffold.py --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning (20 passed, 0 CoverageWarning, 37% scoped TOTAL)"
        status: pass
    human_judgment: false

# Metrics
duration: 7min
completed: 2026-12-06
status: complete
---

# Phase 09 Plan 03: Shared Fast Session Fixtures & Python 3.12 `sysmon` Coverage Config Summary

**Established anti-mutation-guarded session-scoped test fixtures (`tests/__init__.py`, `tests/_fixtures.py`, `tests/conftest.py`, 7 contract tests) and configured Python 3.12 PEP 669 `sysmon` line coverage in `pyproject.toml` with `.coverage*` ignore rules in `.gitignore`.**

## Performance

- **Duration:** 7 min
- **Started:** 2026-12-06T11:45:37Z
- **Completed:** 2026-12-06T11:52:28Z
- **Tasks:** 2
- **Files modified:** 6 (4 created, 2 modified)

## Accomplishments
- Created `tests/__init__.py` and `tests/_fixtures.py` exporting repo path constants (`REPO_ROOT`, `BASELINE_DIR`, `LAWS_DIR`, `MAPPINGS_PATH`, `ICONS_DIR`, `LOCK_PATH`), `SESSION_PACKAGE_VERSION = "1.62-2026.47"`, frozen `SessionBaselines`, `clone_workshop()`, deterministic `rebuild_zip_with_mutations()`, `snapshot_workshop_integrity()`, and `snapshot_edition_integrity()`.
- Created `tests/conftest.py` providing `session_baselines`, `session_law_registry`, `session_core_editions`, and the 76-file `session_minimal_workshop_summer` clone (omitting `universal/def/sign/board/` and `universal/locale/`), guarding both disk-backed session fixtures with teardown SHA-256 anti-mutation checks covering canonical Workshop SHA-256, raw `universal/manifest.sii` SHA-256, and `local_zip_path` SHA-256.
- Verified the Wave 0 contract with 7 dedicated TDD tests in `tests/test_session_fixtures.py` (including proof that `snapshot_workshop_integrity()` catches both country-file byte flips and `package_version`-only `manifest.sii` edits), alongside all 13 existing `tests/test_cli_scaffold.py` tests, with 0 `ruff` and 0 `basedpyright --strict` diagnostics.
- Added `[tool.coverage.run]` (`source = ["ets2_realism"]`, `branch = false`, `core = "sysmon"`, `omit = ["*/__main__.py"]`) and `[tool.coverage.report]` (`show_missing = true`, `skip_covered = true`, `exclude_also`) to `pyproject.toml` without modifying `[tool.pytest.ini_options].addopts`, added `.coverage` and `.coverage.*` to `.gitignore`, and verified zero `CoverageWarning` under `-W error::coverage.exceptions.CoverageWarning`.

## Task Commits

Each task was committed atomically:

1. **Task 1 (RED): Contract tests for shared session fixtures** - `865d952` (`test`)
2. **Task 1 (GREEN): Shared read-only session fixtures & integrity helpers** - `201555c` (`feat`)
3. **Task 2: Python 3.12 `sysmon` coverage config & `.gitignore` rules** - `be8bc98` (`chore`)

## Files Created/Modified
- `tests/__init__.py` - Package marker enabling strict `from tests._fixtures import ...` in both `pytest` and `basedpyright --strict` without changing `pythonpath = ["src"]`.
- `tests/_fixtures.py` - Shared repo path constants, `SESSION_PACKAGE_VERSION`, frozen `SessionBaselines`, `clone_workshop()`, deterministic `rebuild_zip_with_mutations()`, `snapshot_workshop_integrity()`, and `snapshot_edition_integrity()`.
- `tests/conftest.py` - 4 session-scoped read-only fixtures (`session_baselines`, `session_law_registry`, `session_core_editions`, `session_minimal_workshop_summer`) with teardown SHA-256 anti-mutation assertions and convenience re-exports.
- `tests/test_session_fixtures.py` - 7 contract tests verifying all 4 session fixtures, 76-file minimal Workshop validity, clone isolation, `rebuild_zip_with_mutations()`, and content + `package_version`-only mutation detection.
- `pyproject.toml` - Added `[tool.coverage.run]` (`core = "sysmon"`, `branch = false`) and `[tool.coverage.report]` beneath `[tool.pytest.ini_options]` while leaving `addopts` free of `--cov`.
- `.gitignore` - Added `.coverage` and `.coverage.*` under `# Python / tooling`.

## Decisions Made
- Used `LawRegistryBundle` (from `ets2_realism.registry`) as the return annotation for `session_law_registry` because `load_law_registry()` returns `LawRegistryBundle` (no `LawRegistry` symbol exists).
- Verified `len(session_baselines.fuel_boards.boards) == 461` matching `data/baselines/ets2_1.62_def/manifest.json` (`"fuel_board_count": 461`: 373 `active_fp` + 88 `placeholder_or_blank`).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Aligned `session_law_registry` return type and `fuel_boards` baseline count with codebase ground truth**
- **Found during:** Task 1 (`tests/conftest.py` and `tests/test_session_fixtures.py`)
- **Issue:** Plan prose referenced `LawRegistry` and `460 fuel boards`, whereas `load_law_registry()` returns `LawRegistryBundle` and `data/baselines/ets2_1.62_def/fuel_boards.json` contains `461` board entries (matching `manifest.json` `"fuel_board_count": 461`). Also replaced a constant `setattr` call in the frozen-dataclass test with a local variable to satisfy Ruff `B010` while remaining strict under `basedpyright`.
- **Fix:** Typed `session_law_registry` as `LawRegistryBundle`, asserted `len(session_baselines.fuel_boards.boards) == 461`, and used a local `field_name` variable for the `FrozenInstanceError` assertion.
- **Files modified:** `tests/conftest.py`, `tests/test_session_fixtures.py`
- **Verification:** `ruff check`, `ruff format --check`, `basedpyright`, and `pytest tests/test_session_fixtures.py tests/test_cli_scaffold.py` all pass (20 passed, 0 diagnostics).
- **Committed in:** `201555c` (Task 1 GREEN commit)

---

**Total deviations:** 1 auto-fixed (1 Rule 1 bug)
**Impact on plan:** Minor factual alignment with existing model types and baseline manifest counts; zero scope creep.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Wave 0 session fixture infrastructure is live and verified — ready for Wave 2 migration of all 8 heavy test modules (`09-05`, `09-06`) and Wave 4 `[tool.coverage.*]` contract assertions + full `sysmon` baseline measurement (`09-08`).
- `ARCH-04` remains shared across `09-03`, `09-05`, `09-06`, and `09-08`, so `REQUIREMENTS.md` checkbox stays pending until `09-08` completes.

## Self-Check: PASSED

- Files verified on disk: `tests/__init__.py`, `tests/_fixtures.py`, `tests/conftest.py`, `tests/test_session_fixtures.py`, `pyproject.toml`, `.gitignore`.
- Commits verified in ancestry of `HEAD`: `865d952` (RED), `201555c` (GREEN), `be8bc98` (Task 2).

---
*Phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture*
*Completed: 2026-12-06*
