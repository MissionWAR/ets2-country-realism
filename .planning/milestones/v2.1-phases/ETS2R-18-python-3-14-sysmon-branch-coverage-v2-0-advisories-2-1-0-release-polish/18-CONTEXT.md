# Phase 18: Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish - Context

**Gathered:** 2026-12-29
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 18 upgrades primary CI and local developer tooling to Python `3.14` with fast `sysmon` combined line+branch coverage across the entire v2.1 codebase while guarding Python `3.12` compatibility, closes all 3 remaining minor v2.0 advisory items with regression tests, and ships an atomically synchronized `2.1.0` release with zero third-party dependency additions. Specifically, it delivers:
- **Python `3.14` `sysmon` Branch Coverage & Uniform Workflow Rollout (`PY314-01`):** Upgrades `.github/workflows/ci.yml`'s `quality` job (and uniformly upgrades `.github/workflows/phase-a-release.yml`, `.github/workflows/osm-speed-audit.yml`, and `.github/workflows/workshop-spike.yml`) to Python `3.14`, configures `[tool.coverage.run]` with `branch = true` and no hardcoded `core = "sysmon"` in `pyproject.toml`, pins `COVERAGE_CORE: sysmon` + `--cov-branch --cov-fail-under=85` and `--python 3.14` external-CWD wheel smoke testing in `ci.yml` `quality`, provisions local Python `3.14` via `uv` for empirical measurement, and adds targeted offline branch-gap tests (including Phase 17 `17-REVIEW-FIX.md` edge cases `CR-01` & `WR-01`–`WR-05`) targeting `>= 87%` combined line+branch coverage.
- **Python `3.12` Compatibility Guard (`PY314-02`):** Adds a parallel lightweight `compat-py312` job to `.github/workflows/ci.yml` running un-instrumented offline `pytest` (no `--cov` / no `--cov-branch` / no `COVERAGE_CORE`) and `--python 3.12` external-CWD wheel smoke testing, while keeping `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, and `basedpyright.pythonVersion = "3.12"` locked to block 3.13/3.14-only regressions.
- **v2.0 Advisory Closures (`PY314-03`):** Simplifies all 3 Python `< 3.12` `getattr(path, "is_junction", None)` helpers (`src/ets2_realism/publish/_io.py`, `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/vfs/dir_archive.py`) to call `path.is_junction()` directly; fixes `src/ets2_realism/publish/vdf.py:_MD_ITALIC_ASTERISK_RE` to preserve extension/filename globs (e.g., `(*.sii) and (*.sui)`, `*.scs and *.zip`, `path/*.sui`) while still stripping real Markdown italics; and adds `--retry 3 --retry-delay 5 --max-time 60` to both SteamCMD `curl` downloads in `.github/workflows/phase-a-release.yml`, each locked with regression/contract tests.
- **Atomic `2.1.0` Version Bump & v2.1 Documentation Sync (`PY314-04`):** Bumps package version atomically to `2.1.0` across `pyproject.toml`, `src/ets2_realism/__init__.py`, and `uv.lock` (self-version node only, zero third-party/GPL changes), refactors hardcoded `"1.1.0"` test assertions in `tests/test_paths_discovery.py` and `tests/test_wheel_packaging.py` to read `pyproject.toml` dynamically, adds legacy `1.1.0` to `_STALE_TOKEN_PATTERNS` in `tests/test_docs_sync.py`, synchronizes all 6 `USER_DOCS` to v2.1 (`2.1.0`, Python `3.14` `sysmon` branch coverage + `compat-py312`, `publish/smoke_probe.py`, `publish/promods_sync.py`), and verifies external-CWD `2.1.0` wheel smoke tests on both Python `3.14` and Python `3.12`.

Out of scope for Phase 18 (belongs in future milestones or explicitly excluded):
- ETS2 `1.63+` or future map DLC baseline refresh (deferred until SCS ships `1.63+`).
- Standalone Windows GUI / `.exe` launcher (`UX-V3-01`, deferred to v3.0+).
- Adding, upgrading, or removing any third-party runtime or dev dependencies in `pyproject.toml` or `uv.lock`, or weakening any AST DAG isolation wall in `tests/test_cli_scaffold.py`.
- Running `--cov-branch` on the Python `3.12` compatibility CI job (CPython `3.12` lacks PEP 669 branch-arc hooks and falls back to slow `ctrace` with `no-sysmon` warnings).
- Committing a static `.python-version` file that could conflict with contributors/users on Python `3.12`/`3.13`.

</domain>

<decisions>
## Implementation Decisions

### 1. Workflow & Local Python 3.14 Rollout (`PY314-01`, `PY314-02`)
- **D-01:** Upgrade all 4 GitHub Actions workflows uniformly to `python-version: "3.14"` as the primary runtime — `.github/workflows/ci.yml` (`quality`), `.github/workflows/phase-a-release.yml` (all 4 jobs), `.github/workflows/osm-speed-audit.yml`, and `.github/workflows/workshop-spike.yml` (both jobs) — while `.github/workflows/ci.yml`'s `compat-py312` job explicitly guards Python `3.12`.
- **D-02:** Provision Python `3.14` locally via `uv python install 3.14` and switch the local dev `.venv` to Python `3.14` without committing a `.python-version` file, keeping local development on fast `sysmon` `--cov-branch` by default while verifying Python `3.12` compatibility via `uv run --python 3.12` / `uv venv --python 3.12`.
- **D-03:** Structure `compat-py312` in `.github/workflows/ci.yml` as an independent parallel lightweight job (`runs-on: ubuntu-latest`, `timeout-minutes: 15`, `permissions: { contents: read }`) running checkout (`persist-credentials: false`), `astral-sh/setup-uv` (`python-version: "3.12"`, 40-char SHA-pinned), `uv sync --locked`, un-instrumented offline `pytest` (`-m "not live_network and not local_ets2 and not local_promods"`, strictly no `--cov`, no `--cov-branch`, no `COVERAGE_CORE`), offline wheel build (`uv build --wheel --no-build-isolation --offline`), and isolated external-CWD wheel smoke test on `--python 3.12` (skipping redundant `ruff`, `basedpyright`, and `audit taint` steps already enforced in `quality` targeting `py312`/`3.12`).
- **D-04:** Enforce job-scoped CI and `pyproject.toml` contract assertions in `tests/test_cli_scaffold.py` and `tests/test_publish_workflow.py`: assert `pyproject.toml` `[tool.coverage.run]` sets `branch = true` and omits hardcoded `core` (`"core" not in cov_run`), `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, and `basedpyright.pythonVersion = "3.12"`; assert `ci.yml` `quality` pins `python-version: "3.14"`, `COVERAGE_CORE: sysmon`, `--cov-branch`, `--cov-fail-under=85`, and `--python 3.14` wheel smoke; assert `ci.yml` `compat-py312` pins `python-version: "3.12"`, `--python 3.12` wheel smoke, and contains zero `--cov` / `--cov-branch` / `COVERAGE_CORE` tokens; and assert all jobs in `phase-a-release.yml`, `osm-speed-audit.yml`, and `workshop-spike.yml` use `python-version: "3.14"` with zero `"3.12"` leaks.

### 2. Branch-Gap Closure & Coverage Policy (`PY314-01`)
- **D-05:** Explicitly include dedicated offline regression tests for Phase 17's `17-REVIEW-FIX.md` hardened edge cases (`CR-01` VFS `ProtectedPayloadError`/`UnsupportedCompressionError`/`zlib.error` catch preserving Core-vs-ProMods isolation; `WR-01` backslash rejection & `manifest.sii` rollback in `restamp_promods_manifest_version()`; `WR-02` `countries_patched >= 1`, post-upload `SteamCmdPublishReceipt` preservation & guarded `write_local_promods_ledger()`; `WR-03` spaced-path and `promods-*.zip` literal scrubbing; `WR-04` mixed/uppercase PowerShell enum `.ToLowerInvariant()` normalization; `WR-05` explicit PowerShell `-Switch:$false` overrides and upfront JSON contradiction validation) as part of `PY314-01` branch-gap closure.
- **D-06:** Follow a unit-tests-first branch-closure policy: write deterministic offline unit tests for every reachable production error or business-logic branch, reserving narrowly scoped inline `# pragma: no branch` strictly for genuinely unreachable structural guards or OS-only branches unavailable on the CI runner (never adding blanket `# pragma: no cover` or weakening existing coverage exclusions).
- **D-07:** Keep the CI coverage gate at `--cov-fail-under=85` while targeting `>= 87%` empirical combined line+branch coverage locally under Python `3.14` `sysmon`, preserving `~2` percentage points of Windows-vs-`ubuntu-latest` OS-branch headroom.
- **D-08:** After measuring the empirical Python `3.14` combined line+branch baseline and landing `D-05` and advisory tests, prioritize remaining branch-gap tests by highest missing-branch count across v2.0/v2.1 core modules first (`publish/`, `baseline/`, `cli/`, `validate/`, `merge/`) using 100% offline, function-based (`def test_...`), `basedpyright`-strict tests with zero `unittest.mock` usage until aggregate combined coverage reaches `>= 87%`.

### 3. v2.0 Advisory Fixes & Scope (`PY314-03`)
- **D-09:** Simplify all **3** legacy Python `< 3.12` `getattr(path, "is_junction", None)` helpers — `src/ets2_realism/publish/_io.py:is_dir_junction()`, `src/ets2_realism/validate/workshop.py:_is_dir_junction()`, and `src/ets2_realism/vfs/dir_archive.py:_is_dir_junction()` — to call `return path.is_junction()` directly, retaining the thin 1-line helper functions so existing monkeypatch seams (including `tests/test_publish_promods_sync.py`) stay green while removing all 3 dead `callable()` false branches.
- **D-10:** Add regression tests verifying both `True` and `False` outcomes on `is_dir_junction()` / `_is_dir_junction()` AND an AST/source assertion confirming zero legacy `getattr(..., "is_junction", ...)` fallbacks remain anywhere under `src/ets2_realism/`.
- **D-11:** Fix `src/ets2_realism/publish/vdf.py:_MD_ITALIC_ASTERISK_RE` so `format_plain_text_changenote()` preserves wildcard extension and filename globs (`(*.sii) and (*.sui)`, `*.scs and *.zip`, `def/country/*.sui`, `*.json`) while continuing to strip standard Markdown italics (`*italic text*`, `Updated *Summer*.`, `(*note*)`, `*Summer* and *Winter*`), verified by parametrized regression tests in `tests/test_publish_vdf.py`.
- **D-12:** Add `--retry 3 --retry-delay 5 --max-time 60` to both SteamCMD `curl` downloads (`publish-workshop-summer` and `publish-workshop-winter`) in `.github/workflows/phase-a-release.yml`, mirroring `.github/workflows/workshop-spike.yml` verbatim, and lock both jobs with the matching exact command contract assertion in `tests/test_publish_workflow.py`.

### 4. `2.1.0` Version Bump, Dynamic Tests & v2.1 Documentation Sync (`PY314-04`)
- **D-13:** Bump package version atomically to `2.1.0` across `pyproject.toml`, `src/ets2_realism/__init__.py` (`PackageNotFoundError` fallback), and `uv.lock` (self-version node `ets2-country-realism` `1.1.0` → `2.1.0` only via `uv lock --offline` / `uv version 2.1.0 --offline`, followed by `uv sync --locked --offline` to refresh `.venv` `dist-info`), verifying via `git diff uv.lock` and existing lockfile/GPL gates that zero third-party packages or hashes changed. — **Reversibility:** costly — version string propagates across `pyproject.toml`, `uv.lock`, wheel filename (`ets2_country_realism-2.1.0-py3-none-any.whl`), and all `USER_DOCS`.
- **D-14:** Refactor hardcoded `"1.1.0"` assertions in `tests/test_paths_discovery.py` and `tests/test_wheel_packaging.py` to read `[project].version` dynamically from `pyproject.toml` via `tomllib` (zero hardcoded release version strings left in tests), asserting that `ets2_realism.__version__`, `importlib.metadata.version("ets2-country-realism")`, and the `PackageNotFoundError` fallback in `src/ets2_realism/__init__.py` all match `pyproject.toml` dynamically.
- **D-15:** Perform a full v2.1 documentation sync across all 6 `USER_DOCS` (`README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`, `docs/WORKSHOP_PUBLISHING.md`): update all `1.1.0` wheel/version strings to `2.1.0`; document Python `3.14` `COVERAGE_CORE=sysmon --cov-branch --cov-fail-under=85` and `compat-py312` in `CONTRIBUTING.md`, `README.md`, and `docs/ARCHITECTURE.md`; document Phase 16 `publish/smoke_probe.py` and Phase 17 `publish/promods_sync.py` (and `publish local-sync` 4-edition ProMods auto-sync) in `docs/ARCHITECTURE.md` and `README.md`; add `("legacy version 1.1.0", re.compile(r"\b1\.1\.0\b"))` to `_STALE_TOKEN_PATTERNS` in `tests/test_docs_sync.py`; and add a v2.1 doc-sync test asserting live `pyproject.toml` version parity and key v2.1 tokens across `USER_DOCS` with zero taint violations.
- **D-16:** Verify the built standalone `ets2_country_realism-2.1.0-py3-none-any.whl` (`uv build --wheel --no-build-isolation --offline`) passes the full 5-command isolated external-CWD smoke suite on **both** Python `3.14` and Python `3.12` locally before phase completion.

### the agent's Discretion
- Exact regex formulation of `_MD_ITALIC_ASTERISK_RE` in `src/ets2_realism/publish/vdf.py` (subject to passing the full glob-preservation + Markdown-italic parametrized matrix in `D-11`).
- Exact selection of additional branch-gap test cases beyond `D-05` and `D-10`/`D-11` after measuring the empirical Python `3.14` `sysmon` combined coverage report (subject to `D-06`, `D-07`, `D-08` and `>= 87%` aggregate combined coverage).
- Plan decomposition and wave ordering (e.g., Wave 1: v2.0 advisory fixes `PY314-03` + Phase 17 review-fix tests; Wave 2: Python `3.14` local provisioning, `pyproject.toml` `branch = true`, CI `quality` + `compat-py312` & uniform 4-workflow rollout + empirical branch measurement & gap closure to `>= 87%`; Wave 3: atomic `2.1.0` bump, dynamic test version checks, full v2.1 doc sync & dual `3.14`/`3.12` wheel smoke verification).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing Phase 18:**

### Project & Milestone Specs
- `.planning/PROJECT.md` — Core value, v2.1 Python `3.14` `sysmon` branch coverage & `2.1.0` polish goal, zero-new-PyPI-deps and AST DAG constraints.
- `.planning/REQUIREMENTS.md` — Requirements `PY314-01`, `PY314-02`, `PY314-03`, `PY314-04` and explicit v2.1 Out-of-Scope constraints.
- `.planning/ROADMAP.md` — Phase 18 goal, 4 success criteria, and "Research: Skip" directive (measure empirical Python `3.14` branch coverage at execution start).
- `.planning/STATE.md` — Locked v2.1 coverage decisions (`branch = true`, omit hardcoded `core = "sysmon"` in `pyproject.toml`) and Phase 17 `17-REVIEW-FIX.md` edge-case follow-up note.

### Prior Phase & v2.1 Research Blueprints
- `.planning/research/SUMMARY.md` — Cross-research reconciliation locking `branch = true` without hardcoded `core = "sysmon"` in `pyproject.toml`, `cp314` wheel verification in `uv.lock`, and Phase 18 scope.
- `.planning/research/STACK.md` — Python `3.14` `coverage 7.17.3` `SYSMON_DEFAULT`, `astral-sh/setup-uv`, and `ruff`/`basedpyright` `3.12` floor enforcement.
- `.planning/research/PITFALLS.md` — Pitfalls 8 & 9 (`--cov-branch` floor drop, Python `3.12` `no-sysmon`/`ctrace` slowdown, hardcoded `"1.1.0"` & `branch = false` assertions, stale `.venv` `dist-info`, glob-italic regex).
- `.planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-REVIEW-FIX.md` — Exact `CR-01` & `WR-01`–`WR-05` Phase 17 review fixes to cover with dedicated regression tests (`D-05`).

### Existing Source, Workflow, Packaging, Doc & Test Files
- `pyproject.toml` & `uv.lock` & `src/ets2_realism/__init__.py` — Version `1.1.0` → `2.1.0`, `[tool.coverage.run]` (`branch = true`, remove `core = "sysmon"`), locked `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, `basedpyright.pythonVersion = "3.12"`.
- `.github/workflows/ci.yml` — Primary `quality` job (`3.14` + `COVERAGE_CORE: sysmon` + `--cov-branch --cov-fail-under=85` + `--python 3.14` wheel smoke) + new parallel lightweight `compat-py312` job.
- `.github/workflows/phase-a-release.yml` — Upgrade all 4 jobs to Python `3.14` + add `--retry 3 --retry-delay 5 --max-time 60` to both SteamCMD `curl` downloads (lines `341` and `495`).
- `.github/workflows/osm-speed-audit.yml` & `.github/workflows/workshop-spike.yml` — Upgrade remaining `python-version: "3.12"` entries to `"3.14"`.
- `src/ets2_realism/publish/_io.py`, `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/vfs/dir_archive.py` — All 3 `getattr(path, "is_junction", None)` sites to simplify to `return path.is_junction()`.
- `src/ets2_realism/publish/vdf.py` — `_MD_ITALIC_ASTERISK_RE` and `format_plain_text_changenote()`.
- `README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`, `docs/WORKSHOP_PUBLISHING.md` — All 6 `USER_DOCS` guarded by `tests/test_docs_sync.py`.
- `tests/test_cli_scaffold.py`, `tests/test_paths_discovery.py`, `tests/test_wheel_packaging.py`, `tests/test_docs_sync.py`, `tests/test_publish_workflow.py`, `tests/test_publish_vdf.py`, `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `tests/test_cli_scaffold.py::test_pyproject_metadata_and_quality_gates()` — Already parses `pyproject.toml` with stdlib `tomllib` and checks `project_version == ets2_realism.__version__`; exact pattern to mirror in `tests/test_paths_discovery.py` and `tests/test_wheel_packaging.py`.
- `tests/test_publish_workflow.py` (line `821`) — Already enforces the exact `curl -fsSL --retry 3 --retry-delay 5 --max-time 60 -o "$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" "https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz"` contract on `workshop-spike.yml`; reuse identically for both `phase-a-release.yml` publish jobs.
- `tests/test_publish_local_sync.py::_run_pwsh_redirected()` — Non-interactive Windows PowerShell test harness ready for adding `WR-04` (mixed-case enum normalization) and `WR-05` (`-Switch:$false` overrides & upfront JSON contradictions) regression tests without pipe-EOF hangs.
- `tests/test_docs_sync.py` — Already guards all 6 `USER_DOCS` (`README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`, `docs/WORKSHOP_PUBLISHING.md`) for UTF-8 no-BOM LF, GFM link/anchor integrity, live `build_parser()` CLI parity, stale tokens, and zero clean-room license taint.

### Established Patterns & Empirical Baseline (Verified on HEAD)
- **Three Identical Junction Helpers:** `publish/_io.py:17` (`is_dir_junction`), `validate/workshop.py:85` (`_is_dir_junction`), and `vfs/dir_archive.py:24` (`_is_dir_junction`) all use the identical 3-line `getattr(path, "is_junction", None)` pattern; simplifying all 3 to `return path.is_junction()` preserves every existing monkeypatch seam (`Path.is_junction` and `promods_sync.is_dir_junction`) while eliminating 3 dead `callable()` branches.
- **Exact `1.1.0` Sites Found via `git grep`:** `pyproject.toml:7`, `src/ets2_realism/__init__.py:10`, `uv.lock` (self-package entry), `tests/test_paths_discovery.py:45,75,76`, `tests/test_wheel_packaging.py:24`, `README.md:68,69`, `docs/ARCHITECTURE.md:7,112`, `docs/CLI_REFERENCE.md:5,60,91`, and `docs/USER_GUIDE.md:73,74`.
- **Exact `pyproject.toml` Coverage Test Gate:** `tests/test_cli_scaffold.py:387-389` currently asserts `cov_run["branch"] is False` and `cov_run["core"] == "sysmon"`; must be updated atomically alongside `pyproject.toml` to assert `cov_run["branch"] is True` and `"core" not in cov_run`.
- **Local Runtime State:** `uv python list --only-installed` currently shows only `cpython-3.12.13-windows-x86_64-none`; Phase 18 execution will run `uv python install 3.14` (outside sandbox if network download is required) and switch `.venv` to Python `3.14` before measuring empirical combined line+branch coverage.
- **Glob-Italic Bug Root Cause:** In `src/ets2_realism/publish/vdf.py:44`, `_MD_ITALIC_ASTERISK_RE = re.compile(r"(?<![\w/\\*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w/*])")` matches across `*.sii) and (*` inside `(*.sii) and (*.sui)` because `(` precedes the first `*` and `.` follows both `*` characters.

### Integration Points
- `pyproject.toml`, `src/ets2_realism/__init__.py`, `uv.lock` — Atomic `2.1.0` version bump and `[tool.coverage.run]` (`branch = true`, no `core`).
- `.github/workflows/{ci,phase-a-release,osm-speed-audit,workshop-spike}.yml` — Uniform Python `3.14` rollout, parallel lightweight `compat-py312` job in `ci.yml`, and SteamCMD `curl` retry flags in `phase-a-release.yml`.
- `src/ets2_realism/publish/_io.py`, `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/vfs/dir_archive.py` — Direct `return path.is_junction()`.
- `src/ets2_realism/publish/vdf.py` — Fixed `_MD_ITALIC_ASTERISK_RE`.
- `tests/test_cli_scaffold.py`, `tests/test_publish_workflow.py`, `tests/test_publish_vdf.py`, `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`, `tests/test_paths_discovery.py`, `tests/test_wheel_packaging.py`, `tests/test_docs_sync.py` (+ targeted branch-gap test files identified by Python `3.14` `sysmon` measurement).
- `README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`, `docs/WORKSHOP_PUBLISHING.md`.

</code_context>

<specifics>
## Specific Ideas

- Never pass `--upgrade` when syncing `uv.lock` for `2.1.0`; use `uv lock --offline` (or `uv version 2.1.0 --offline`) and confirm `git diff uv.lock` changes only the `ets2-country-realism` self-version line (`1.1.0` → `2.1.0`) with zero third-party dependency or hash mutations.
- Run `uv sync --locked --offline` immediately after bumping `pyproject.toml` to `2.1.0` so `.venv`'s installed editable `dist-info` metadata updates before running `pytest`.
- Preserve all 40-char SHA-pinned GitHub Actions (`actions/checkout`, `astral-sh/setup-uv`, etc.) across all 4 workflows, including the new `compat-py312` job in `.github/workflows/ci.yml`.
- Keep all new tests 100% offline, function-based (`def test_...`), `basedpyright` strict-clean, and free of `unittest.mock`, matching `tests/` conventions.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within Phase 18 scope.

</deferred>

---

*Phase: 18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish*
*Context gathered: 2026-12-29*
