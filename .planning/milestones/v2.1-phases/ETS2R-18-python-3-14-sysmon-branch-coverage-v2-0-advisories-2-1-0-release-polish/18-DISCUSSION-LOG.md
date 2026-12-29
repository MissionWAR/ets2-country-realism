# Phase 18: Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-29
**Phase:** 18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish
**Areas discussed:** Workflow & local Python 3.14 rollout, Branch-gap closure & coverage policy, v2.0 advisory fixes & scope, 2.1.0 version bump & v2.1 doc sync

---

## Workflow & local Python 3.14 rollout

### Q1: How should Python 3.14 roll out across the other 3 GitHub Actions workflows?

| Option | Description | Selected |
|--------|-------------|----------|
| Upgrade all 4 workflows uniformly to Python 3.14 | `ci.yml` `quality` + `phase-a-release.yml` + `osm-speed-audit.yml` + `workshop-spike.yml` all run `3.14`, while `compat-py312` guards `3.12` | ✓ |
| Upgrade `ci.yml` only | Keep `phase-a-release.yml`, `osm-speed-audit.yml`, and `workshop-spike.yml` pinned to Python `3.12` | |
| Upgrade `ci.yml` and `osm-speed-audit.yml` to `3.14` | Keep publishing workflows (`phase-a-release.yml`, `workshop-spike.yml`) on Python `3.12` | |

**User's choice:** Upgrade all 4 workflows uniformly to Python 3.14.

### Q2: How should local Python 3.14 be managed during and after Phase 18?

| Option | Description | Selected |
|--------|-------------|----------|
| Install Python 3.14 via `uv` and switch local `.venv` to 3.14 (no committed `.python-version`) | Local dev gets fast `sysmon` `--cov-branch` by default while still testing `3.12` via `uv run --python 3.12` | ✓ |
| Install Python 3.14 via `uv` and commit `.python-version = 3.14` | Pins local `uv` defaults explicitly (CI overrides per job via `setup-uv` `python-version`) | |
| Install Python 3.14 side-by-side only | Keep default local `.venv` on `3.12` and invoke `3.14` explicitly with `--python 3.14` | |

**User's choice:** Install Python 3.14 via `uv` and switch local `.venv` to 3.14 (no committed `.python-version`).

### Q3: How should the `compat-py312` job in `.github/workflows/ci.yml` be structured relative to `quality`?

| Option | Description | Selected |
|--------|-------------|----------|
| Parallel lightweight job | Runs checkout, `setup-uv` `3.12`, `uv sync --locked`, un-instrumented offline `pytest`, and `--python 3.12` external-CWD wheel smoke test (skips redundant lint/typecheck/taint) | ✓ |
| Sequential job (`needs: quality`) | Same lightweight `3.12` `pytest` + wheel smoke steps, starting after `quality` passes | |
| Parallel full-mirror job | Runs `ruff`, `basedpyright`, and `taint` on `3.12` in addition to `pytest` + wheel smoke | |

**User's choice:** Parallel lightweight job.

### Q4: How strict should the CI and `pyproject.toml` coverage/runtime contract tests be?

| Option | Description | Selected |
|--------|-------------|----------|
| Job-scoped contract assertions | Verify `pyproject.toml` `branch = true` with no hardcoded `core`, `ci.yml` `quality` (`3.14` + `--cov-branch`) vs `compat-py312` (`3.12`, strictly no `--cov`), and `3.14` across the other 3 workflows | ✓ |
| Keep flat substring assertions in `test_ci_workflow_configuration` | Check key fragments without job-block isolation | |

**User's choice:** Job-scoped contract assertions.

---

## Branch-gap closure & coverage policy

### Q1: Should Phase 18 explicitly include dedicated unit tests for Phase 17's `17-REVIEW-FIX.md` edge cases (`CR-01` & `WR-01`–`WR-05`)?

| Option | Description | Selected |
|--------|-------------|----------|
| Yes | Add dedicated unit tests for Phase 17 `CR-01` and `WR-01`–`WR-05` alongside general branch-gap closure | ✓ |
| Conditional on top branch gaps | Only add if `promods_sync.py` / `publish_cmd.py` appear as top branch-gap modules after Python `3.14` measurement | |
| Skip Phase 17 review-fix tests | Focus strictly on hitting `>= 87%` combined coverage with minimal new tests | |

**User's choice:** Yes — add dedicated unit tests for Phase 17 `CR-01` and `WR-01`–`WR-05` alongside general branch-gap closure.

### Q2: What policy should govern unit tests vs `# pragma: no branch` when closing Python 3.14 branch coverage gaps?

| Option | Description | Selected |
|--------|-------------|----------|
| Unit tests first; narrowly scoped `# pragma: no branch` only for genuinely unreachable or OS-only structural guards | Never blanket `pragma: no cover` | ✓ |
| Strict zero-pragma policy | Close branch gaps exclusively with unit tests/monkeypatching without adding any `# pragma: no branch` annotations | |
| Allow pragmatic `# pragma: no branch` on defensive fallback guards once `>= 87%` | More permissive pragma usage after threshold is met | |

**User's choice:** Unit tests first; narrowly scoped `# pragma: no branch` only for genuinely unreachable or OS-only structural guards (never blanket `pragma: no cover`).

### Q3: How should we balance the CI `--cov-fail-under` gate against Windows-vs-Linux branch variance?

| Option | Description | Selected |
|--------|-------------|----------|
| Keep CI `--cov-fail-under=85` with `>= 87%` empirical target | Preserves `~2%` Windows-vs-`ubuntu-latest` OS-branch headroom while staying comfortably above the gate | ✓ |
| Raise CI `--cov-fail-under` to `87%` if empirical combined coverage reaches `>= 89%` | Locks a tighter permanent floor | |
| Keep CI `--cov-fail-under=85` and accept `>= 86%` empirical coverage | Minimizes test additions | |

**User's choice:** Keep CI `--cov-fail-under=85` with `>= 87%` empirical target.

### Q4: How should we prioritize branch-gap test additions after measuring Python 3.14 combined coverage?

| Option | Description | Selected |
|--------|-------------|----------|
| Prioritize highest missing-branch modules starting with v2.0/v2.1 core (`publish/`, `baseline/`, `cli/`, `validate/`, `merge/`) | Use 100% offline function-based tests (no `unittest.mock`) until `>= 87%` aggregate | ✓ |
| Focus only on new v2.1 modules if `>= 87%` is already met | Skip older modules if threshold is met early | |
| Enforce a per-module floor (e.g., `>= 80%`) in addition to `>= 87%` aggregate | Adds per-module coverage thresholds | |

**User's choice:** Prioritize highest missing-branch modules starting with v2.0/v2.1 core (`publish/`, `baseline/`, `cli/`, `validate/`, `merge/`) using 100% offline function-based tests (no `unittest.mock`) until `>= 87%` aggregate.

---

## v2.0 advisory fixes & scope

### Q1: How should the Python `>= 3.12` `path.is_junction()` cleanup be scoped?

| Option | Description | Selected |
|--------|-------------|----------|
| Simplify all 3 sites (`publish/_io.py`, `validate/workshop.py`, `vfs/dir_archive.py`) to `return path.is_junction()` directly | Keeps the thin 1-line helper wrapper for existing monkeypatch seams and removes all 3 dead branches | ✓ |
| Simplify only the 2 sites named in `PY314-03` (`publish/_io.py` and `validate/workshop.py`) | Leave `vfs/dir_archive.py` untouched | |
| Inline `path.is_junction()` everywhere and remove the wrapper helpers | Update monkeypatch tests in `test_publish_promods_sync.py` to patch `Path.is_junction` | |

**User's choice:** Simplify all 3 sites (`publish/_io.py`, `validate/workshop.py`, `vfs/dir_archive.py`) to `return path.is_junction()` directly.

### Q2: What behavior should `publish/vdf.py:_MD_ITALIC_ASTERISK_RE` guarantee for globs vs Markdown italics?

| Option | Description | Selected |
|--------|-------------|----------|
| Preserve extension/filename globs (`(*.sii) and (*.sui)`, `*.scs and *.zip`, `path/*.sui`) while still stripping real Markdown italics (`*italic*`, `*Summer*.`, `(*note*)`, `*A* and *B*`) | Verified with parametrized regression tests | ✓ |
| Targeted fix only for parenthesized extension globs like `(*.sii) and (*.sui)` | Narrower regex tweak | |
| Stop stripping single-asterisk `*italic*` in `format_plain_text_changenote()` altogether | Leaves raw `*italic*` markers in Steam changenotes | |

**User's choice:** Preserve extension/filename globs while still stripping real Markdown italics with parametrized regression tests.

### Q3: How should the `phase-a-release.yml` SteamCMD `curl` retry hardening be verified?

| Option | Description | Selected |
|--------|-------------|----------|
| Mirror exact `workshop-spike.yml` `curl` flags (`--retry 3 --retry-delay 5 --max-time 60`) on both `phase-a-release.yml` publish jobs and lock both with the matching contract test in `test_publish_workflow.py` | Full parity with `workshop-spike.yml` contract test | ✓ |
| Add the `curl` flags to `phase-a-release.yml` only | No matching contract test assertion | |

**User's choice:** Mirror exact `workshop-spike.yml` `curl` flags on both `phase-a-release.yml` publish jobs and lock both with the matching contract test in `test_publish_workflow.py`.

### Q4: How should we regress-test the `path.is_junction()` advisory closure?

| Option | Description | Selected |
|--------|-------------|----------|
| Test `True`/`False` outcomes on `is_dir_junction()` / `_is_dir_junction()` AND assert zero legacy `getattr(..., "is_junction")` fallbacks remain under `src/ets2_realism/` | Prevents regression back to pre-3.12 fallbacks | ✓ |
| Test `True`/`False` outcomes on the junction helpers only | No source-scan assertion | |

**User's choice:** Test `True`/`False` outcomes AND assert zero legacy `getattr(..., "is_junction")` fallbacks remain under `src/ets2_realism/`.

---

## 2.1.0 version bump & v2.1 doc sync

### Q1: How should version assertions in `test_paths_discovery.py` and `test_wheel_packaging.py` be updated?

| Option | Description | Selected |
|--------|-------------|----------|
| Read expected version dynamically from `pyproject.toml` via `tomllib` in both test files | Assert `__version__`, `importlib.metadata.version()`, and `__init__.py` fallback all match it — zero hardcoded version strings left in tests | ✓ |
| Read dynamically plus keep one explicit pin asserting `pyproject.toml` version `== "2.1.0"` | Keeps one explicit release pin | |
| Simply update hardcoded `"1.1.0"` strings to `"2.1.0"` | Keeps hardcoded strings | |

**User's choice:** Read expected version dynamically from `pyproject.toml` via `tomllib` in both test files (and verify `__version__`, `importlib.metadata.version()`, and `__init__.py` fallback match it).

### Q2: Should `test_docs_sync.py` guard against stale `1.1.0` references and assert live version sync?

| Option | Description | Selected |
|--------|-------------|----------|
| Add legacy `1.1.0` to `_STALE_TOKEN_PATTERNS` in `test_docs_sync.py` AND assert key `USER_DOCS` reference the live `pyproject.toml` version (`2.1.0`) | Prevents future version drift in docs | ✓ |
| Update all `1.1.0` doc references to `2.1.0` and add `1.1.0` to `_STALE_TOKEN_PATTERNS` only | No dynamic live-version doc assertion | |
| Update `1.1.0` doc references to `2.1.0` without modifying `_STALE_TOKEN_PATTERNS` | Minimal change | |

**User's choice:** Add legacy `1.1.0` to `_STALE_TOKEN_PATTERNS` AND assert key `USER_DOCS` reference the live `pyproject.toml` version (`2.1.0`).

### Q3: How thorough should the v2.1 documentation synchronization be across `USER_DOCS`?

| Option | Description | Selected |
|--------|-------------|----------|
| Full v2.1 doc sync | Update version `2.1.0` across all `USER_DOCS`, document Python `3.14` `sysmon` `--cov-branch` + `compat-py312` in `CONTRIBUTING.md`/`README.md`/`ARCHITECTURE.md`, add `publish/smoke_probe.py` & `publish/promods_sync.py` to `ARCHITECTURE.md`/`README.md`, and lock in `test_docs_sync.py` | ✓ |
| Version + CI sync only | Update `1.1.0` -> `2.1.0` and Python `3.14`/`compat-py312` in `CONTRIBUTING.md` only | |
| Minimal version-only bump | Update `1.1.0` -> `2.1.0` strings only across `USER_DOCS` | |

**User's choice:** Full v2.1 doc sync across all `USER_DOCS` and lock in `test_docs_sync.py`.

### Q4: How should we verify the atomic `2.1.0` bump across `uv.lock` and standalone wheel builds?

| Option | Description | Selected |
|--------|-------------|----------|
| Verify `uv.lock` diff changes ONLY the `ets2-country-realism` self-version (`1.1.0` -> `2.1.0`) with zero third-party changes, and smoke-test the built `2.1.0` wheel from an isolated external CWD on both Python `3.14` and Python `3.12` | Full local parity with both CI jobs | ✓ |
| Verify `uv.lock` self-version diff and smoke-test on Python `3.14` only | Leave Python `3.12` wheel smoke strictly to CI `compat-py312` | |

**User's choice:** Verify `uv.lock` self-version diff AND smoke-test the built `2.1.0` wheel from an isolated external CWD on both Python `3.14` and Python `3.12`.

---

## the agent's Discretion

- Exact regex formulation of `_MD_ITALIC_ASTERISK_RE` in `src/ets2_realism/publish/vdf.py` (subject to passing the full glob-preservation + Markdown-italic parametrized matrix).
- Exact selection of additional branch-gap test cases beyond Phase 17 review-fix tests (`CR-01`, `WR-01`–`WR-05`) and advisory tests after measuring empirical Python `3.14` `sysmon` combined coverage.
- Plan decomposition and wave ordering for Phase 18.

## Deferred Ideas

None — discussion stayed within Phase 18 scope.
