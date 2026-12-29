---
phase: 18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish
plan: 03
subsystem: ci-and-runtime
tags: [python-3.14, sysmon, branch-coverage, compat-py312, github-actions, uv, pyproject, py314-01, py314-02]

# Dependency graph
requires:
  - phase: 18-01
    provides: "Direct path.is_junction() helpers removing dead callable() branches and bounded phase-a-release.yml SteamCMD curl retries"
  - phase: 18-02
    provides: "Phase 17 CR-01 and WR-01..WR-05 offline regression tests ahead of Python 3.14 branch-coverage measurement"
provides:
  - "Local CPython 3.14.6 provisioned via uv and active in .venv via uv sync --locked --python 3.14 without committing .python-version (with CPython 3.12.13 retained)"
  - "Branch-enabled pyproject.toml [tool.coverage.run] (branch = true, hardcoded core omitted) with requires-python, ruff target-version, and basedpyright pythonVersion locked at 3.12"
  - "Python 3.14 quality job (COVERAGE_CORE: sysmon, --cov-branch --cov-fail-under=85, --python 3.14 wheel smoke) and parallel un-instrumented compat-py312 job in .github/workflows/ci.yml"
  - "Uniform Python 3.14 and UV_PYTHON 3.14 rollout across all 4 GitHub Actions workflows with zero 3.12 leaks outside ci.yml compat-py312"
  - "Job-scoped workflow and pyproject.toml contract assertions in tests/test_cli_scaffold.py and tests/test_publish_workflow.py"
affects: [18-04, 18-05]

# Actuals (#2632)
actuals:
  tokens: 37500
  basis: touched
  tasks: 3
  commits: 6
  plan_head_before: 05c167feaf9122df332c819296eca723a24ffda6
  plan_head_after: 3ccad2a4c5c7e333a291422647cabd0b6a5b2ad3

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "CPython 3.14 PEP 669 sysmon branch coverage (--cov-branch + COVERAGE_CORE: sysmon in CI, branch = true with omitted core in pyproject.toml)"
    - "Parallel un-instrumented compat-py312 CI job guarding >=3.12 runtime and external-CWD wheel smoke without ctrace slowdown"
    - "Job-scoped _extract_job_block() contract tests locking Python version pins, UV_PYTHON, SHA pins, permissions, and zero-cov isolation across all 4 workflows"

key-files:
  created: []
  modified:
    - pyproject.toml
    - .github/workflows/ci.yml
    - .github/workflows/phase-a-release.yml
    - .github/workflows/osm-speed-audit.yml
    - .github/workflows/workshop-spike.yml
    - tests/test_cli_scaffold.py
    - tests/test_publish_workflow.py

key-decisions:
  - "Set job-level UV_PYTHON: '3.14' across every job in phase-a-release.yml, osm-speed-audit.yml, and workshop-spike.yml (mirroring ci.yml quality and compat-py312) so every job block independently enforces its Python runtime for uv"
  - "Kept version = '1.1.0' untouched in pyproject.toml and uv.lock clean (zero lockfile diff) so atomic 2.1.0 release bump remains cleanly isolated to Wave 4 Plan 18-05"

patterns-established:
  - "Primary CI and local .venv run CPython 3.14 with native sysmon branch coverage while static checks (ruff py312, basedpyright 3.12) and parallel ci.yml compat-py312 enforce Python 3.12 compatibility"

requirements-completed: [PY314-01, PY314-02]

coverage:
  - id: D1
    description: "Local CPython 3.14.6 provisioned via uv and active in .venv via uv sync --locked --python 3.14 with zero .python-version file and CPython 3.12.13 retained; pyproject.toml [tool.coverage.run] sets branch = true and omits core while keeping requires-python, ruff, and basedpyright locked at 3.12"
    requirement: "PY314-01"
    verification:
      - kind: unit
        ref: "tests/test_cli_scaffold.py#test_pyproject_metadata_and_quality_gates"
        status: pass
      - kind: integration
        ref: "COVERAGE_CORE=sysmon uv run --offline python -u -m pytest tests/test_cli_scaffold.py -k test_pyproject_metadata_and_quality_gates --cov=ets2_realism --cov-branch -W error::coverage.exceptions.CoverageWarning"
        status: pass
    human_judgment: false
  - id: D2
    description: ".github/workflows/ci.yml upgrades job quality to Python 3.14 + UV_PYTHON 3.14 + sysmon --cov-branch --cov-fail-under=85 + --python 3.14 wheel smoke and adds parallel lightweight un-instrumented compat-py312 job (contents: read, persist-credentials: false, 40-char SHA pins, --python 3.12 offline pytest & wheel smoke, zero --cov)"
    requirement: "PY314-02"
    verification:
      - kind: unit
        ref: "tests/test_cli_scaffold.py#test_ci_workflow_configuration"
        status: pass
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene"
        status: pass
    human_judgment: false
  - id: D3
    description: "All 4 GitHub Actions workflows (ci.yml quality, phase-a-release.yml all 4 jobs, osm-speed-audit.yml, workshop-spike.yml both jobs) pin python-version: '3.14' and UV_PYTHON: '3.14' uniformly with zero 3.12 leaks outside ci.yml compat-py312 while preserving D-12 SteamCMD curl retries"
    requirement: "PY314-01"
    verification:
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_all_workflows_pin_python_3_14_and_ci_compat_py312_guard"
        status: pass
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_phase_a_workflow_jobs2_and_3_workshop_publish_isolation_and_chaining"
        status: pass
    human_judgment: false

# Metrics
duration: 9min
completed: 2026-12-29
status: complete
---

# Phase 18 Plan 03: Python 3.14 Provisioning, `branch = true`, Uniform Workflow Rollout & `compat-py312` Summary

**Provisioned local CPython `3.14.6` in `.venv` (`--locked`, zero `.python-version`), enabled `[tool.coverage.run] branch = true` without hardcoded `core` in `pyproject.toml`, upgraded all 4 GitHub Actions workflows uniformly to Python `3.14`, added the parallel lightweight un-instrumented `compat-py312` CI job, and locked all job-scoped invariants in `tests/test_cli_scaffold.py` and `tests/test_publish_workflow.py`.**

## Performance

- **Duration:** 9 min
- **Started:** 2026-12-29T10:58:19Z
- **Completed:** 2026-12-29T11:07:19Z
- **Tasks:** 3 (strict RED -> GREEN TDD per task, including Task 1 tracer feedback gate)
- **Files modified:** 7

## Accomplishments
- Provisioned `cpython-3.14.6-windows-x86_64-none` via `uv python install 3.14` and synced `.venv` via one-time `uv sync --locked --python 3.14` (zero `uv.lock` mutations, zero `.python-version` file, `cpython-3.12.13` retained), switched `pyproject.toml` `[tool.coverage.run]` to `branch = true` omitting hardcoded `core` while preserving `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, and `basedpyright.pythonVersion = "3.12"`, and passed the Python `3.14` `COVERAGE_CORE=sysmon --cov-branch` tracer check with zero `CoverageWarning` (6,792 branches instrumented natively).
- Upgraded `.github/workflows/ci.yml` `quality` to `python-version: "3.14"`, `UV_PYTHON: "3.14"`, `COVERAGE_CORE: sysmon`, `--cov-branch --cov-fail-under=85`, and `--python 3.14` external-CWD wheel smoke testing, and added the parallel sibling `compat-py312` job (`runs-on: ubuntu-latest`, `timeout-minutes: 15`, `permissions: { contents: read }`, `persist-credentials: false`, 40-char SHA-pinned `checkout` & `setup-uv`, `python-version: "3.12"`, `UV_PYTHON: "3.12"`, un-instrumented offline pytest, offline wheel build, and `--python 3.12` 5-command wheel smoke) locked by job-scoped `_extract_job_block()` assertions in `tests/test_cli_scaffold.py`.
- Upgraded `.github/workflows/phase-a-release.yml` (all 4 jobs, preserving D-12 SteamCMD `curl --retry 3 --retry-delay 5 --max-time 60`), `.github/workflows/osm-speed-audit.yml`, and `.github/workflows/workshop-spike.yml` (both jobs) uniformly to `python-version: "3.14"` and `UV_PYTHON: "3.14"` with zero `"3.12"` leaks, locked by `test_all_workflows_pin_python_3_14_and_ci_compat_py312_guard()` in `tests/test_publish_workflow.py`.

## Task Commits

Each task was committed atomically following strict RED -> GREEN TDD:

1. **Task 1 (RED): Require `branch = true` without hardcoded `core` in `pyproject.toml`** - `e3fba7b` (`test(18-03): require branch = true without hardcoded core in pyproject.toml`)
2. **Task 1 (GREEN): Provision local Python 3.14 and enable `branch = true` in `pyproject.toml`** - `0e39e6d` (`feat(18-03): enable branch = true without hardcoded core in pyproject.toml`) — tracer feedback gate passed end-to-end with zero `CoverageWarning`
3. **Task 2 (RED): Job-scoped `ci.yml` `quality` 3.14 and `compat-py312` contract tests** - `0a77a48` (`test(18-03): add job-scoped ci.yml quality 3.14 and compat-py312 contract tests`)
4. **Task 2 (GREEN): Upgrade `ci.yml` `quality` to Python 3.14 and add parallel `compat-py312` job** - `ed3bccd` (`feat(18-03): upgrade ci.yml quality to Python 3.14 and add compat-py312 job`)
5. **Task 3 (RED): Uniform Python 3.14 and zero `3.12` leak workflow contract test** - `a0b932f` (`test(18-03): add uniform Python 3.14 and zero 3.12 leak workflow contract test`)
6. **Task 3 (GREEN): Upgrade release, audit, and spike workflows to Python 3.14** - `3ccad2a` (`feat(18-03): upgrade release, audit, and spike workflows to Python 3.14`)

## Files Created/Modified
- `pyproject.toml` - Enabled `branch = true` and removed hardcoded `core = "sysmon"` under `[tool.coverage.run]` while preserving the Python `3.12` floor (`requires-python`, `ruff.target-version`, `basedpyright.pythonVersion`).
- `.github/workflows/ci.yml` - Upgraded `quality` to Python `3.14` + `UV_PYTHON: "3.14"` + `--cov-branch` + `--python 3.14` smoke; added parallel un-instrumented `compat-py312` job.
- `.github/workflows/phase-a-release.yml` - Upgraded all 4 jobs (`build-and-validate`, `publish-workshop-summer`, `publish-workshop-winter`, `finalize-release`) to Python `3.14` and `UV_PYTHON: "3.14"`, preserving D-12 SteamCMD `curl` retries and secret isolation.
- `.github/workflows/osm-speed-audit.yml` - Upgraded `osm-speed-audit` to Python `3.14` and `UV_PYTHON: "3.14"`.
- `.github/workflows/workshop-spike.yml` - Upgraded `build-and-validate` and `publish-sandbox` to Python `3.14` and `UV_PYTHON: "3.14"`.
- `tests/test_cli_scaffold.py` - Updated `test_pyproject_metadata_and_quality_gates()` for `branch = true` / `"core" not in cov_run`, added `_extract_job_block()`, and tightened `test_ci_workflow_configuration()` with job-scoped `quality` vs `compat-py312` checks.
- `tests/test_publish_workflow.py` - Added `test_all_workflows_pin_python_3_14_and_ci_compat_py312_guard()` enforcing uniform Python `3.14` across all 4 workflows and zero `"3.12"` leaks outside `ci.yml` `compat-py312`.

## Decisions Made
- Placed `UV_PYTHON: "3.14"` at job level in every job of `phase-a-release.yml`, `osm-speed-audit.yml`, and `workshop-spike.yml` to mirror `ci.yml`'s `quality`/`compat-py312` job blocks and ensure job-scoped contract tests verify runtime isolation cleanly per job.
- Left `pyproject.toml` `version = "1.1.0"` and `uv.lock` completely unchanged so the atomic `2.1.0` version bump and v2.1 documentation sync remain cleanly scoped to Plan `18-05`.

## Deviations from Plan

None - plan executed exactly as written.

## Verification Summary
- `uv run --offline python -u -c "import pathlib, sys; assert sys.version_info[:2] == (3, 14); assert not pathlib.Path('.python-version').exists()"`: **PASS** (`Python 3.14.6`, zero `.python-version`, `uv python list --only-installed` shows both `3.14.6` and `3.12.13`)
- `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest tests/test_cli_scaffold.py -k "test_pyproject_metadata_and_quality_gates" --cov=ets2_realism --cov-branch -W error::coverage.exceptions.CoverageWarning -q --tb=short`: **1 passed** (zero `CoverageWarning`, 6,792 branches instrumented via PEP 669 `sysmon`)
- `uv run --offline python -u -m pytest tests/test_publish_workflow.py tests/test_cli_scaffold.py -q --tb=short`: **32 passed in 3.39s**
- `uv run --offline ruff check`: **All checks passed!**
- `uv run --offline ruff format --check`: **173 files already formatted**
- `uv run --offline basedpyright`: **0 errors, 0 warnings, 0 notes**
- `uv run --offline ets2-realism audit taint`: **PASSED** (`files_scanned=233, violations=0`)

## Issues Encountered
- One-time `uv python install 3.14` and `uv sync --locked --python 3.14` required unsandboxed network/AppData access on Windows to download standalone CPython `3.14.6` and the locked `cp314` binary wheels (`pydantic-core`, `pillow`) verified against committed `uv.lock` SHA-256 hashes; all subsequent commands ran strictly `--offline` inside the sandbox.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Local Python `3.14.6` `.venv` with native `sysmon` `--cov-branch` and Python `3.12.13` compat runtime are both ready.
- Ready for Wave 3 Plan `18-04` (measure full offline Python `3.14` `sysmon` combined line+branch coverage baseline, close branch gaps to `>= 87%`, and run un-instrumented Python `3.12` compatibility suite).

## Self-Check: PASSED
- All 7 modified files verified on disk (`pyproject.toml`, `.github/workflows/ci.yml`, `.github/workflows/phase-a-release.yml`, `.github/workflows/osm-speed-audit.yml`, `.github/workflows/workshop-spike.yml`, `tests/test_cli_scaffold.py`, `tests/test_publish_workflow.py`).
- All 6 RED/GREEN commits verified as ancestors of `HEAD` (`e3fba7b`, `0e39e6d`, `0a77a48`, `ed3bccd`, `a0b932f`, `3ccad2a`), matching measured `commits: 6` (`05c167feaf9122df332c819296eca723a24ffda6..3ccad2a4c5c7e333a291422647cabd0b6a5b2ad3`).
- Coverage block (`D1`–`D3`) contains non-empty `status: pass` verification entries with `human_judgment: false` for all shipped deliverables.

---
*Phase: 18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish*
*Completed: 2026-12-29*
