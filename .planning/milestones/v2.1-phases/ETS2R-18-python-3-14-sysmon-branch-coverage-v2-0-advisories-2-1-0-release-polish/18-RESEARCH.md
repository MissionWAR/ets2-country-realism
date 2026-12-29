# Phase 18: Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish - Research

**Researched:** 2026-12-28
**Domain:** Python 3.14 PEP 669 `sysmon` branch coverage, multi-version GitHub Actions CI (`3.14` primary + `3.12` compat), v2.0 advisory remediation, Phase 17 code-review edge-case regression testing, atomic `2.1.0` release packaging, and v2.1 documentation sync
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Upgrade all 4 GitHub Actions workflows uniformly to `python-version: "3.14"` as the primary runtime — `.github/workflows/ci.yml` (`quality`), `.github/workflows/phase-a-release.yml` (all 4 jobs), `.github/workflows/osm-speed-audit.yml`, and `.github/workflows/workshop-spike.yml` (both jobs) — while `.github/workflows/ci.yml`'s `compat-py312` job explicitly guards Python `3.12`.
- **D-02:** Provision Python `3.14` locally via `uv python install 3.14` and switch the local dev `.venv` to Python `3.14` without committing a `.python-version` file, keeping local development on fast `sysmon` `--cov-branch` by default while verifying Python `3.12` compatibility via `uv run --python 3.12` / `uv venv --python 3.12`.
- **D-03:** Structure `compat-py312` in `.github/workflows/ci.yml` as an independent parallel lightweight job (`runs-on: ubuntu-latest`, `timeout-minutes: 15`, `permissions: { contents: read }`) running checkout (`persist-credentials: false`), `astral-sh/setup-uv` (`python-version: "3.12"`, 40-char SHA-pinned), `uv sync --locked`, un-instrumented offline `pytest` (`-m "not live_network and not local_ets2 and not local_promods"`, strictly no `--cov`, no `--cov-branch`, no `COVERAGE_CORE`), offline wheel build (`uv build --wheel --no-build-isolation --offline`), and isolated external-CWD wheel smoke test on `--python 3.12` (skipping redundant `ruff`, `basedpyright`, and `audit taint` steps already enforced in `quality` targeting `py312`/`3.12`).
- **D-04:** Enforce job-scoped CI and `pyproject.toml` contract assertions in `tests/test_cli_scaffold.py` and `tests/test_publish_workflow.py`: assert `pyproject.toml` `[tool.coverage.run]` sets `branch = true` and omits hardcoded `core` (`"core" not in cov_run`), `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, and `basedpyright.pythonVersion = "3.12"`; assert `ci.yml` `quality` pins `python-version: "3.14"`, `COVERAGE_CORE: sysmon`, `--cov-branch`, `--cov-fail-under=85`, and `--python 3.14` wheel smoke; assert `ci.yml` `compat-py312` pins `python-version: "3.12"`, `--python 3.12` wheel smoke, and contains zero `--cov` / `--cov-branch` / `COVERAGE_CORE` tokens; and assert all jobs in `phase-a-release.yml`, `osm-speed-audit.yml`, and `workshop-spike.yml` use `python-version: "3.14"` with zero `"3.12"` leaks.
- **D-05:** Explicitly include dedicated offline regression tests for Phase 17's `17-REVIEW-FIX.md` hardened edge cases (`CR-01` VFS `ProtectedPayloadError`/`UnsupportedCompressionError`/`zlib.error` catch preserving Core-vs-ProMods isolation; `WR-01` backslash rejection & `manifest.sii` rollback in `restamp_promods_manifest_version()`; `WR-02` `countries_patched >= 1`, post-upload `SteamCmdPublishReceipt` preservation & guarded `write_local_promods_ledger()`; `WR-03` spaced-path and `promods-*.zip` literal scrubbing; `WR-04` mixed/uppercase PowerShell enum `.ToLowerInvariant()` normalization; `WR-05` explicit PowerShell `-Switch:$false` overrides and upfront JSON contradiction validation) as part of `PY314-01` branch-gap closure.
- **D-06:** Follow a unit-tests-first branch-closure policy: write deterministic offline unit tests for every reachable production error or business-logic branch, reserving narrowly scoped inline `# pragma: no branch` strictly for genuinely unreachable structural guards or OS-only branches unavailable on the CI runner (never adding blanket `# pragma: no cover` or weakening existing coverage exclusions).
- **D-07:** Keep the CI coverage gate at `--cov-fail-under=85` while targeting `>= 87%` empirical combined line+branch coverage locally under Python `3.14` `sysmon`, preserving `~2` percentage points of Windows-vs-`ubuntu-latest` OS-branch headroom.
- **D-08:** After measuring the empirical Python `3.14` combined line+branch baseline and landing `D-05` and advisory tests, prioritize remaining branch-gap tests by highest missing-branch count across v2.0/v2.1 core modules first (`publish/`, `baseline/`, `cli/`, `validate/`, `merge/`) using 100% offline, function-based (`def test_...`), `basedpyright`-strict tests with zero `unittest.mock` usage until aggregate combined coverage reaches `>= 87%`.
- **D-09:** Simplify all **3** legacy Python `< 3.12` `getattr(path, "is_junction", None)` helpers — `src/ets2_realism/publish/_io.py:is_dir_junction()`, `src/ets2_realism/validate/workshop.py:_is_dir_junction()`, and `src/ets2_realism/vfs/dir_archive.py:_is_dir_junction()` — to call `return path.is_junction()` directly, retaining the thin 1-line helper functions so existing monkeypatch seams (including `tests/test_publish_promods_sync.py`) stay green while removing all 3 dead `callable()` false branches.
- **D-10:** Add regression tests verifying both `True` and `False` outcomes on `is_dir_junction()` / `_is_dir_junction()` AND an AST/source assertion confirming zero legacy `getattr(..., "is_junction", ...)` fallbacks remain anywhere under `src/ets2_realism/`.
- **D-11:** Fix `src/ets2_realism/publish/vdf.py:_MD_ITALIC_ASTERISK_RE` so `format_plain_text_changenote()` preserves wildcard extension and filename globs (`(*.sii) and (*.sui)`, `*.scs and *.zip`, `def/country/*.sui`, `*.json`) while continuing to strip standard Markdown italics (`*italic text*`, `Updated *Summer*.`, `(*note*)`, `*Summer* and *Winter*`), verified by parametrized regression tests in `tests/test_publish_vdf.py`.
- **D-12:** Add `--retry 3 --retry-delay 5 --max-time 60` to both SteamCMD `curl` downloads (`publish-workshop-summer` and `publish-workshop-winter`) in `.github/workflows/phase-a-release.yml`, mirroring `.github/workflows/workshop-spike.yml` verbatim, and lock both jobs with the matching exact command contract assertion in `tests/test_publish_workflow.py`.
- **D-13:** Bump package version atomically to `2.1.0` across `pyproject.toml`, `src/ets2_realism/__init__.py` (`PackageNotFoundError` fallback), and `uv.lock` (self-version node `ets2-country-realism` `1.1.0` -> `2.1.0` only via `uv lock --offline` / `uv version 2.1.0 --offline`, followed by `uv sync --locked --offline` to refresh `.venv` `dist-info`), verifying via `git diff uv.lock` and existing lockfile/GPL gates that zero third-party packages or hashes changed. — **Reversibility:** costly — version string propagates across `pyproject.toml`, `uv.lock`, wheel filename (`ets2_country_realism-2.1.0-py3-none-any.whl`), and all `USER_DOCS`.
- **D-14:** Refactor hardcoded `"1.1.0"` assertions in `tests/test_paths_discovery.py` and `tests/test_wheel_packaging.py` to read `[project].version` dynamically from `pyproject.toml` via `tomllib` (zero hardcoded release version strings left in tests), asserting that `ets2_realism.__version__`, `importlib.metadata.version("ets2-country-realism")`, and the `PackageNotFoundError` fallback in `src/ets2_realism/__init__.py` all match `pyproject.toml` dynamically.
- **D-15:** Perform a full v2.1 documentation sync across all 6 `USER_DOCS` (`README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`, `docs/WORKSHOP_PUBLISHING.md`): update all `1.1.0` wheel/version strings to `2.1.0`; document Python `3.14` `COVERAGE_CORE=sysmon --cov-branch --cov-fail-under=85` and `compat-py312` in `CONTRIBUTING.md`, `README.md`, and `docs/ARCHITECTURE.md`; document Phase 16 `publish/smoke_probe.py` and Phase 17 `publish/promods_sync.py` (and `publish local-sync` 4-edition ProMods auto-sync) in `docs/ARCHITECTURE.md` and `README.md`; add `("legacy version 1.1.0", re.compile(r"\b1\.1\.0\b"))` to `_STALE_TOKEN_PATTERNS` in `tests/test_docs_sync.py`; and add a v2.1 doc-sync test asserting live `pyproject.toml` version parity and key v2.1 tokens across `USER_DOCS` with zero taint violations.
- **D-16:** Verify the built standalone `ets2_country_realism-2.1.0-py3-none-any.whl` (`uv build --wheel --no-build-isolation --offline`) passes the full 5-command isolated external-CWD smoke suite on **both** Python `3.14` and Python `3.12` locally before phase completion.

### the agent's Discretion
- Exact regex formulation of `_MD_ITALIC_ASTERISK_RE` in `src/ets2_realism/publish/vdf.py` (subject to passing the full glob-preservation + Markdown-italic parametrized matrix in `D-11`).
- Exact selection of additional branch-gap test cases beyond `D-05` and `D-10`/`D-11` after measuring the empirical Python `3.14` `sysmon` combined coverage report (subject to `D-06`, `D-07`, `D-08` and `>= 87%` aggregate combined coverage).
- Plan decomposition and wave ordering (e.g., Wave 1: v2.0 advisory fixes `PY314-03` + Phase 17 review-fix tests; Wave 2: Python `3.14` local provisioning, `pyproject.toml` `branch = true`, CI `quality` + `compat-py312` & uniform 4-workflow rollout + empirical branch measurement & gap closure to `>= 87%`; Wave 3: atomic `2.1.0` bump, dynamic test version checks, full v2.1 doc sync & dual `3.14`/`3.12` wheel smoke verification).

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within Phase 18 scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| PY314-01 | Primary CI `quality` job in `.github/workflows/ci.yml` upgrades to Python `3.14` with `COVERAGE_CORE=sysmon`, `[tool.coverage.run] branch = true` (omitting hardcoded `core = "sysmon"` in `pyproject.toml`), `--cov-branch --cov-fail-under=85`, and Python `3.14` external-CWD wheel smoke test, backed by targeted branch-gap tests keeping combined line+branch coverage comfortably above the floor (`>= 87%` target) | Verified `cp314` wheels in `uv.lock` (`coverage==7.17.3`, `pillow==13.0.0`, `pydantic-core==2.50.4`), exact `pyproject.toml:89-93` & `tests/test_cli_scaffold.py:385-390` delta, all 4 workflow `python-version: "3.12"` sites, and exact line ranges for all 6 Phase 17 `17-REVIEW-FIX.md` edge cases (`CR-01`, `WR-01`–`WR-05`) |
| PY314-02 | Lightweight `compat-py312` job in `.github/workflows/ci.yml` runs offline `pytest` (un-instrumented, no `--cov`) and external-CWD wheel smoke test on Python `3.12`, while `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, and `basedpyright.pythonVersion = "3.12"` stay locked to prevent 3.13/3.14-only regressions | Verified `.github/workflows/ci.yml:1-80`, SHA-pinned actions (`checkout@11d5960a...`, `setup-uv@d4b2f3b6...`), job-scoped `_extract_job_block` contract pattern in `tests/test_publish_workflow.py` and `tests/test_cli_scaffold.py:538-600`, and locked `pyproject.toml:10,64,72` targets |
| PY314-03 | All 3 minor v2.0 advisory items are closed with regression tests: `publish/_io.py:is_dir_junction()` & `validate/workshop.py:_is_dir_junction()` (plus `vfs/dir_archive.py:_is_dir_junction()` per D-09) call `path.is_junction()` directly; `publish/vdf.py:_MD_ITALIC_ASTERISK_RE` preserves `*` in extension globs like `(*.sii) and (*.sui)`; and `.github/workflows/phase-a-release.yml` adds `--retry 3 --retry-delay 5 --max-time 60` to both SteamCMD `curl` downloads | Verified all 3 exact `is_junction` helper definitions and monkeypatch seams, empirically verified 28-case `_MD_ITALIC_ASTERISK_RE` regex fix, discovered `tests/test_publish_vdf.py` does not yet exist (create new dedicated test module for D-11), and verified exact `curl` lines `341` and `495` in `phase-a-release.yml` matching `workshop-spike.yml:137` |
| PY314-04 | Package version bumps atomically to `2.1.0` across `pyproject.toml`, `src/ets2_realism/__init__.py`, `uv.lock` (self-version sync only, zero third-party/GPL changes), hardcoded `"1.1.0"` test assertions refactored to read `pyproject.toml` dynamically, and all `tests/test_docs_sync.py`-guarded docs synchronized to v2.1 | Verified every `1.1.0` line across `pyproject.toml:7`, `src/ets2_realism/__init__.py:10`, `uv.lock:178-179`, `tests/test_paths_discovery.py:45,75-76`, `tests/test_wheel_packaging.py:24`, and all 6 `USER_DOCS`, plus verified `tests/test_docs_sync.py:396` (`"branch = false"`) that must update atomically |
</phase_requirements>

## Summary

Phase 18 is a low-risk, high-precision release-engineering, CI-hardening, advisory-closure, and documentation-sync phase that closes milestone v2.1 (`2.1.0`) with **zero new PyPI dependencies** and **zero third-party mutations to `uv.lock`**. Direct inspection of `uv.lock` confirms all 32 locked packages — including all three C-extension packages (`coverage==7.17.3`, `pillow==13.0.0`, `pydantic-core==2.50.4`) — already ship both `cp314-cp314-manylinux*x86_64` and `cp314-cp314-win_amd64` wheels `[VERIFIED: uv.lock probe]`. Every file, line range, test assertion, and workflow job touched by `PY314-01` through `PY314-04` has been audited verbatim on HEAD (`77b1fc6`).

Two important codebase discoveries affect planning directly:
1. **`tests/test_publish_vdf.py` does not exist yet** — all existing `publish/vdf.py` tests live inside the 5,497-line `tests/test_publish_steamcmd.py` (including `test_changenote_strips_italic_asterisks_while_preserving_bullets_arithmetic_and_globs()` at lines 381–398) `[VERIFIED: tests/test_publish_steamcmd.py:381-398]`. Per locked decision **D-11**, Wave 1 should create a clean, dedicated `tests/test_publish_vdf.py` for the parametrized glob-preservation + Markdown-italic matrix (and optionally also cover `is_dir_junction` / AST junction assertions cleanly) while keeping existing `tests/test_publish_steamcmd.py` tests untouched and green.
2. **Coordinated test-gate coupling across `branch = true` and `2.1.0`:** Two existing test gates actively pin v1.1/v2.0 state and must be updated atomically in the exact same plan as their targets: `tests/test_cli_scaffold.py:388-389` asserts `cov_run["branch"] is False` and `cov_run["core"] == "sysmon"`, and `tests/test_docs_sync.py:396` asserts `"branch = false"` in both `CONTRIBUTING.md` and `docs/ARCHITECTURE.md` `[VERIFIED: tests/test_cli_scaffold.py:386-390, tests/test_docs_sync.py:394-403]`. Additionally, local machine inspection confirms only `cpython-3.12.13` is currently installed under `uv`, so Wave 2 requires an explicit `uv python install 3.14` step (outside sandbox if network access is required) before switching `.venv` and measuring the empirical Python `3.14` `sysmon` combined line+branch baseline.

**Primary recommendation:** Execute in 3 tightly scoped waves: **(Wave 1)** close all 3 v2.0 advisories (`PY314-03`) + land dedicated Phase 17 `17-REVIEW-FIX.md` edge-case tests (`D-05`); **(Wave 2)** provision local Python `3.14`, enable `[tool.coverage.run] branch = true` (removing `core = "sysmon"`), roll out Python `3.14` across all 4 workflows + parallel lightweight `compat-py312` job in `ci.yml` with job-scoped contract tests (`PY314-01`, `PY314-02`), and measure + close remaining Python `3.14` branch gaps to `>= 87%` combined coverage; **(Wave 3)** atomically bump to `2.1.0` across `pyproject.toml`, `__init__.py`, and `uv.lock` (`--offline`), refactor version tests dynamically, synchronize all 6 `USER_DOCS` + `tests/test_docs_sync.py`, and run dual Python `3.14` + `3.12` isolated external-CWD wheel smoke tests (`PY314-04`).

## Project Constraints (from GEMINI.md & Skills)

- **Repository `GEMINI.md`:** Neither `./GEMINI.md` nor `./.agents/GEMINI.md` exists in the workspace `[VERIFIED: Test-Path check]`.
- **Project Skills (`.agents/skills/scs-modding-wiki/SKILL.md`):** Read and accounted for. All SCS Workshop Uploader rules (`manifest.sii` / `versions.sii` / `validate/workshop.py` error codes `00001`–`00010` and `ETS2R-INV-*`) remain untouched; simplifying `_is_dir_junction()` in `validate/workshop.py` and `vfs/dir_archive.py` and testing `restamp_promods_manifest_version()` preserves SCS Modding Wiki compliance verbatim.
- **Global Windows Agent Rules (active for execution):** Use `WaitMsBeforeAsync: 10000` and `NotificationTimeoutSeconds: 30` (or `45` for full pytest runs) with unbuffered Python (`python -u -m pytest ...`) on Windows `pwsh` commands.
- **Repo Testing & Code Style Conventions (enforced by CI):**
  - 100% offline default suite (`-m "not live_network and not local_ets2 and not local_promods"`), function-based tests (`def test_...`), `basedpyright` `typeCheckingMode = "strict"` across `src` and `tests`, `ruff` (`target-version = "py312"`, `line-length = 100`, `select = ["E", "F", "I", "UP", "B", "SIM", "RUF"]`), and zero `unittest.mock` usage (use `monkeypatch` and typed fakes/callables).
  - Zero AST DAG isolation wall weakenings (`tests/test_cli_scaffold.py:690-836`).
  - Zero third-party dependency additions or GPL/LGPL/AGPL packages (`tests/test_cli_scaffold.py:487-535`).
  - Zero license taint (`ETS2R-INV-LICENSE-TAINT`) across all code, workflows, and docs.
  - UTF-8 no-BOM, LF-only with trailing LF across all `.yml`, `.md`, `.ps1`, and `.py` files.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Python `3.14` `sysmon` branch coverage & `compat-py312` CI gating (`PY314-01`, `PY314-02`) | CI / Build Tooling (`.github/workflows/`, `pyproject.toml`) | Test Contract Suite (`tests/test_cli_scaffold.py`, `tests/test_publish_workflow.py`) | Workflow YAML + `pyproject.toml` own runtime provisioning and coverage instrumentation; static tests enforce job-scoped SHA/runtime invariants offline |
| NTFS directory junction checks (`PY314-03` D-09/D-10) | Offline Publish / Validation / VFS Leaf Helpers (`publish/_io.py`, `validate/workshop.py`, `vfs/dir_archive.py`) | Offline Unit Tests (`tests/test_publish_vdf.py` / `tests/test_cli_scaffold.py`) | Each subpackage keeps its independent 1-line `path.is_junction()` helper to preserve strict AST DAG isolation (`validate/` cannot import `publish/` and `vfs/` cannot import `validate/` or `publish/`) |
| Plain-text Steam changenote Markdown conversion (`PY314-03` D-11) | Offline Publish VDF Layer (`src/ets2_realism/publish/vdf.py`) | Offline Unit Tests (`tests/test_publish_vdf.py`, `tests/test_publish_steamcmd.py`) | `publish/vdf.py` owns Steamworks plain-text sanitization (`<= 8,000` UTF-8 bytes) with zero external dependencies |
| SteamCMD download resilience (`PY314-03` D-12) | Release CI Workflow (`.github/workflows/phase-a-release.yml`) | Workflow Contract Tests (`tests/test_publish_workflow.py`) | Transient Valve CDN retries belong in workflow shell commands with identical contract parity to `workshop-spike.yml` |
| Atomic `2.1.0` versioning & standalone wheel distribution (`PY314-04`) | Packaging Metadata (`pyproject.toml`, `src/ets2_realism/__init__.py`, `uv.lock`) | Wheel & Path Packaging Tests (`tests/test_paths_discovery.py`, `tests/test_wheel_packaging.py`) + Docs (`USER_DOCS`) | `pyproject.toml` is the single source of truth for version metadata; tests read it via `tomllib` and docs stay verified via `tests/test_docs_sync.py` |

## Standard Stack

### Core
| Library / Runtime | Version | Purpose | Why Standard |
|-------------------|---------|---------|--------------|
| **CPython (Primary CI & Dev)** | `3.14` (via `uv python install 3.14`) | Primary test, `sysmon` branch coverage, and wheel smoke runtime | First CPython implementing PEP 669 `BRANCH_LEFT`/`BRANCH_RIGHT` hooks for fast native `sysmon` branch coverage `[CITED: .planning/research/STACK.md]` |
| **CPython (Compat Floor)** | `3.12` (`cpython-3.12.13` local) | Minimum supported runtime verified by `compat-py312` CI job | Matches locked `requires-python = ">=3.12"` `[VERIFIED: pyproject.toml:10]` |
| **`coverage` + `pytest-cov`** | `7.17.3` / `7.1.0` (already locked) | PEP 669 `sysmon` combined line+branch coverage (`--cov-branch`) | Already locked with 19 `cp314` wheels (`linux_x86_64` + `win_amd64`); `SYSMON_DEFAULT` auto-selects `sysmon` on `>= 3.14` `[VERIFIED: uv.lock probe; CITED: .planning/research/STACK.md]` |
| **`uv` + `astral-sh/setup-uv`** | `0.11.31` local / `d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5` | Deterministic lockfile sync, Python `3.14`/`3.12` provisioning, offline wheel builds | Already 40-char SHA-pinned across all 4 workflows `[VERIFIED: .github/workflows/ci.yml:24]` |
| **`ruff` + `basedpyright`** | `0.17.5` / `1.40.2` (already locked) | Lint/format (`target-version = "py312"`) & strict type checking (`pythonVersion = "3.12"`) | Locks syntax and typeshed surface to Python `3.12` even when executed inside Python `3.14` `.venv` `[VERIFIED: pyproject.toml:64,72]` |
| **`hatchling`** | `1.33.0` (already locked) | Offline `.whl` build (`uv build --wheel --no-build-isolation --offline`) | Emits `ets2_country_realism-2.1.0-py3-none-any.whl` with 240 `_ets2_realism_data` clean-room files `[VERIFIED: pyproject.toml:1-3,38-47; tests/test_wheel_packaging.py:23,199-245]` |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| **Python stdlib `pathlib.Path.is_junction()`** | Stdlib (`>= 3.12`) | Direct NTFS junction detection in `publish/_io.py`, `validate/workshop.py`, `vfs/dir_archive.py` | Replaces legacy `< 3.12` `getattr(path, "is_junction", None)` fallback (always returns `False` on POSIX, `O(1)` stat check on Windows) |
| **Python stdlib `tomllib` & `ast`** | Stdlib (`>= 3.12`) | Dynamic `[project].version` lookup in tests and AST guard assertions | Replaces hardcoded `"1.1.0"` test strings and guards zero legacy `getattr(..., "is_junction", ...)` fallbacks |

### Alternatives Considered
All choices are locked by `18-CONTEXT.md` (`D-01`–`D-16`) — zero alternative packages or dependency changes are permitted.

**Installation (zero new PyPI packages):**
```bash
# Provision Python 3.14 locally and switch .venv (requires network only for python standalone download)
uv python install 3.14
uv sync --locked --python 3.14

# After bumping version to 2.1.0 in pyproject.toml:
uv lock --offline
uv sync --locked --offline
```

## Package Legitimacy Audit

> **Zero external packages are added, upgraded, or removed in Phase 18** (`uv.lock` remains locked at 32 packages; only the editable self-package node `name = "ets2-country-realism"` bumps `version = "1.1.0"` -> `version = "2.1.0"` at `uv.lock:177-180`).

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| *(none added)* | — | — | — | — | N/A | Zero new external packages installed |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### Phase 18 Execution & Verification Flow

```text
  [Wave 1: Advisories & P17 Review-Fix Tests]
    ├── 3 junction helpers -> path.is_junction() + True/False & AST tests (D-09, D-10)
    ├── publish/vdf.py:_MD_ITALIC_ASTERISK_RE -> glob-safe regex + tests/test_publish_vdf.py (D-11)
    ├── phase-a-release.yml -> curl --retry 3 --retry-delay 5 --max-time 60 (Summer & Winter) (D-12)
    └── 17-REVIEW-FIX.md edge-case tests (CR-01, WR-01..WR-05) (D-05)
                                  │
                                  ▼
  [Wave 2: Python 3.14 Rollout, compat-py312 & Branch Coverage >= 87%]
    ├── Local: uv python install 3.14 && uv sync --locked --python 3.14 (no .python-version) (D-02)
    ├── pyproject.toml: branch = true, remove core = "sysmon"; lock py312/3.12 targets (D-04)
    ├── Workflows: all 4 -> python-version: "3.14" + parallel ci.yml compat-py312 (D-01, D-03)
    ├── Job-scoped contract tests in test_cli_scaffold.py & test_publish_workflow.py (D-04)
    └── Measure empirical Py3.14 sysmon --cov-branch -> close highest-gap branches to >= 87% (D-06..D-08)
                                  │
                                  ▼
  [Wave 3: Atomic 2.1.0 Bump, Dynamic Tests & Full v2.1 Doc Sync]
    ├── Bump 1.1.0 -> 2.1.0: pyproject.toml, __init__.py, uv.lock (--offline) + uv sync --locked --offline (D-13)
    ├── Refactor hardcoded 1.1.0 in test_paths_discovery.py & test_wheel_packaging.py to tomllib (D-14)
    ├── Sync all 6 USER_DOCS + update test_docs_sync.py (stale 1.1.0, branch = true, v2.1 tokens) (D-15)
    └── Build 2.1.0 .whl offline -> 5-command external-CWD smoke on BOTH Python 3.14 and Python 3.12 (D-16)
```

---

### Exact File & Line Inspection Inventory (Verified on HEAD `77b1fc6`)

#### 1. All 4 GitHub Actions Workflows (`D-01`, `D-03`, `D-04`, `D-12`)

| File | Current `3.12` / `curl` Lines (Verbatim) | Required Phase 18 Change |
|------|------------------------------------------|--------------------------|
| `.github/workflows/ci.yml` `[VERIFIED: .github/workflows/ci.yml:23-79]` | L23: `- name: Set up uv and Python 3.12`<br>L27: `python-version: "3.12"`<br>L43: `run: uv run pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail`<br>L57: `uv venv "$TMP_SMOKE_DIR/venv" --python 3.12` | **`quality` job:** Update L23 -> `Python 3.14`, L27 -> `python-version: "3.14"`, add `UV_PYTHON: "3.14"` (job or step env), add `--cov-branch` to L43 (keeping `COVERAGE_CORE: sysmon`), update L57 -> `--python 3.14`.<br>**New parallel `compat-py312` job:** `runs-on: ubuntu-latest`, `timeout-minutes: 15`, `permissions: { contents: read }`, SHA-pinned `checkout` (`persist-credentials: false`), SHA-pinned `setup-uv` (`python-version: "3.12"`, `enable-cache: true`), `UV_PYTHON: "3.12"`, `uv sync --locked`, un-instrumented `uv run --offline pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` (zero `--cov`/`--cov-branch`/`COVERAGE_CORE`), `uv build --wheel --no-build-isolation --offline --out-dir dist-wheel`, and isolated external-CWD 5-command wheel smoke on `--python 3.12`. |
| `.github/workflows/phase-a-release.yml` `[VERIFIED: .github/workflows/phase-a-release.yml:61-65,272-276,341,426-430,495,578-582]` | 4 jobs all have:<br>`- name: Set up uv and Python 3.12` + `python-version: "3.12"` at lines `61/65` (`build-and-validate`), `272/276` (`publish-workshop-summer`), `426/430` (`publish-workshop-winter`), `578/582` (`finalize-release`).<br>L341 (`publish-workshop-summer`) & L495 (`publish-workshop-winter`):<br>`curl -fsSL -o "$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" "https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz"` | Upgrade all 4 jobs to `Set up uv and Python 3.14` + `python-version: "3.14"` (zero `"3.12"` leaks).<br>Update both L341 and L495 verbatim to match `.github/workflows/workshop-spike.yml:137`:<br>`curl -fsSL --retry 3 --retry-delay 5 --max-time 60 -o "$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" "https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz"` |
| `.github/workflows/osm-speed-audit.yml` `[VERIFIED: .github/workflows/osm-speed-audit.yml:41-45]` | L41: `- name: Set up uv and Python 3.12`<br>L45: `python-version: "3.12"` | Upgrade to `Set up uv and Python 3.14` + `python-version: "3.14"` (zero `"3.12"` leaks). |
| `.github/workflows/workshop-spike.yml` `[VERIFIED: .github/workflows/workshop-spike.yml:57-61,103-107,137]` | L57/61 (`build-and-validate`) & L103/107 (`publish-sandbox`):<br>`- name: Set up uv and Python 3.12` + `python-version: "3.12"`<br>L137 already has: `curl -fsSL --retry 3 --retry-delay 5 --max-time 60 -o "$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" "https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz"` | Upgrade both jobs to `Set up uv and Python 3.14` + `python-version: "3.14"` (zero `"3.12"` leaks); keep L137 untouched. |

**Pinned 40-char Action SHAs (preserve verbatim across all jobs including `compat-py312`):**
- `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4` `[VERIFIED: .github/workflows/ci.yml:19]`
- `astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5` `[VERIFIED: .github/workflows/ci.yml:24]`

#### 2. All 3 Directory-Junction Helpers (`D-09`, `D-10`)

| File & Lines | Current Code (Verbatim) | Target Replacement | Existing Monkeypatch Seams to Preserve |
|--------------|-------------------------|--------------------|----------------------------------------|
| `src/ets2_realism/publish/_io.py:17-20` `[VERIFIED: src/ets2_realism/publish/_io.py:17-20]` | `def is_dir_junction(path: Path) -> bool:`<br>`    """Return True if ``path`` is a directory junction (Windows NTFS) without following it."""`<br>`    is_junction = getattr(path, "is_junction", None)`<br>`    return bool(is_junction()) if callable(is_junction) else False` | `def is_dir_junction(path: Path) -> bool:`<br>`    """Return True if ``path`` is a directory junction (Windows NTFS) without following it."""`<br>`    return path.is_junction()` | `tests/test_publish_promods_sync.py:461,465,468` monkeypatches `promods_sync_mod.is_dir_junction`; `tests/test_publish_ledger.py:171` & `tests/test_publish_steamcmd.py:438` monkeypatch `Path.is_junction` `[VERIFIED]` |
| `src/ets2_realism/validate/workshop.py:85-87` `[VERIFIED: src/ets2_realism/validate/workshop.py:85-87]` | `def _is_dir_junction(path: Path) -> bool:`<br>`    is_junction = getattr(path, "is_junction", None)`<br>`    return bool(is_junction()) if callable(is_junction) else False` | `def _is_dir_junction(path: Path) -> bool:`<br>`    return path.is_junction()` | `tests/test_validate_workshop.py:807` monkeypatches `pathlib.Path.is_junction` `[VERIFIED]`; MUST NOT import `publish._io` (`validate/ -/-> publish/` AST wall) |
| `src/ets2_realism/vfs/dir_archive.py:24-26` `[VERIFIED: src/ets2_realism/vfs/dir_archive.py:24-26]` | `def _is_dir_junction(path: Path) -> bool:`<br>`    is_junction = getattr(path, "is_junction", None)`<br>`    return bool(is_junction()) if callable(is_junction) else False` | `def _is_dir_junction(path: Path) -> bool:`<br>`    return path.is_junction()` | `tests/test_vfs_archives.py:869` monkeypatches `pathlib.Path.is_junction` `[VERIFIED]` |

#### 3. `_MD_ITALIC_ASTERISK_RE` Glob-Preservation Fix (`D-11`)

- **Source location:** `src/ets2_realism/publish/vdf.py:43-45` `[VERIFIED: src/ets2_realism/publish/vdf.py:43-45]`:
  ```python
  _MD_ITALIC_ASTERISK_RE: Final[re.Pattern[str]] = re.compile(
      r"(?<![\w/\\*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w/*])"
  )
  ```
- **Empirically reproduced failures on HEAD:**
  - `"Updated (*.sii) and (*.sui) files."` -> `"Updated (.sii) and (.sui) files."` (corrupted!)
  - `"Updated *.sui and def/country/*.sii files."` -> `"Updated .sui and def/country/.sii files."` (corrupted!)
  - `"Prefix glob promods-*.zip and promods-*.scs"` -> `"Prefix glob promods-.zip and promods-.scs"` (corrupted!)
- **Recommended verified replacement (passed 28/28 empirical edge cases including all D-11 + existing `tests/test_publish_steamcmd.py:381-398` cases):**
  ```python
  _MD_ITALIC_ASTERISK_RE: Final[re.Pattern[str]] = re.compile(
      r"(?<![\w/\\*])\*(?![\s.])([^*\n]+?)(?<=[^\s/\\*])\*(?![\w/\\*]|\.\w)"
  )
  ```
  - Opening `*`: `(?<![\w/\\*])` rejects word/path/bold-star prefixes; `(?![\s.])` rejects whitespace (math `2 * 3`) AND leading dot globs (`*.sii`, `*.sui`, `*.scs`, `*.zip`, `*.json`, `promods-*.zip`).
  - Closing `*`: `(?<=[^\s/\\*])` rejects trailing whitespace, path separators (`def/country/*.sii`, `path\*.sui`), and bold stars; `(?![\w/\\*]|\.\w)` rejects trailing word/path chars AND extension globs (`*.ext`), while **still allowing sentence punctuation** like `"Updated *Summer*."` (`.` followed by EOF or space, NOT `\w`) and `"Keep *Summer*..."`!
- **Test file note:** `tests/test_publish_vdf.py` does not currently exist on HEAD `[VERIFIED: tests/ listing]`. Create `tests/test_publish_vdf.py` for the D-11 parametrized matrix (plus D-10 junction `True`/`False` & AST check if grouped there) while preserving existing `tests/test_publish_steamcmd.py:381-398` untouched.

#### 4. Phase 17 `17-REVIEW-FIX.md` Edge Cases to Cover (`D-05`)

Every hardened code path from `17-REVIEW-FIX.md` was read verbatim and mapped to its exact test target:

| Fix ID | Production Code Location (Verified Verbatim) | Missing / Required Offline Unit Test Coverage | Target Test File |
|--------|----------------------------------------------|-----------------------------------------------|------------------|
| **CR-01** | `src/ets2_realism/publish/promods_sync.py:1214-1237` (`except (OSError, ValueError, ValidationError, ProtectedPayloadError, UnsupportedCompressionError, zlib.error, zipfile.BadZipFile)`) & `src/ets2_realism/cli/publish_cmd.py:840-850` | 1. Parametrize `promods_builder` raising `ProtectedPayloadError`, `UnsupportedCompressionError`, `zlib.error`, and `zipfile.BadZipFile` in `run_local_promods_sync()` -> verify structured `status="failed"` with scrubbed `error_summary` (no unhandled crash) AND verify Core-vs-ProMods isolation in `run_local_workshop_sync(sync_scope="all")` (Core ledger still advances when ProMods builder raises `ProtectedPayloadError`).<br>2. Test CLI `publish local-sync` catching `ProtectedPayloadError` / `UnsupportedCompressionError` / `zlib.error` cleanly with exit code `1` and stderr message. | `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py` |
| **WR-01** | `src/ets2_realism/publish/promods_sync.py:663-672` (`if ch in {'"', "\\"} or code < 0x20 or code == 0x7F`) & `705-744` (`original_bytes` captured before write; `except Exception:` restores `original_bytes` atomically) | 1. Verify `restamp_promods_manifest_version()` rejects `\` (e.g., `"1.62-2026\\52"`) alongside `"` and control chars (`\x00`, `\x1f`, `\x7f`) without mutating `manifest.sii`.<br>2. Trigger post-write failure (wrong `expected_canonical_sha256` AND failing `validate_workshop_package()` via monkeypatch) -> verify `ValueError` is raised AND `universal/manifest.sii` bytes on disk are restored byte-for-byte to `original_bytes`! | `tests/test_publish_promods_sync.py` |
| **WR-02** | `src/ets2_realism/publish/promods_sync.py:1145-1208` (`ProModsBuildOutput.countries_patched: int = Field(ge=1)`, pre-upload `candidate_state`, `receipt = None` before `try:`, post-upload `write_publish_receipt` failure) & `1485-1533` (`try: write_local_promods_ledger(...) except (OSError, ValueError)`) | 1. Assert `ProModsBuildOutput(countries_patched=0, ...)` raises `ValidationError`.<br>2. Simulate post-upload `OSError` inside `write_publish_receipt()` after `run_steamcmd_publish()` returned `receipt.ok == True` -> verify returned `LocalSyncProModsEditionOutcome` still preserves `receipt` (`receipt.ok is True`), `status == "failed"`, and ledger advances for the confirmed upload.<br>3. Simulate `OSError` inside `write_local_promods_ledger()` -> verify `run_local_promods_sync()` returns structured `failed_editions` with `wrote_ledger is False`, `ledger == existing_ledger`, scrubbed `error_summary`, and does NOT raise uncaught exception out of `--sync-scope all`. | `tests/test_publish_promods_sync.py` |
| **WR-03** | `src/ets2_realism/publish/promods_sync.py:85-97` (`_WINDOWS_SCS_PATH_RE`, `_WINDOWS_DRIVE_PATH_RE`, `_UNC_PATH_RE`, `_WINDOWS_USERS_REL_RE`, `_POSIX_HOME_PATH_RE`, `_SCS_FILENAME_RE` matching `promods-*.zip`) & `292-327` (`_scrub_sensitive_text(..., local_paths=...)`) | Parametrize `_scrub_sensitive_text()` with: Windows spaced paths (`C:\Users\Alice Smith\Documents\Euro Truck Simulator 2\mod\promods-v285.scs`), POSIX spaced paths (`/home/alice smith/Euro Truck Simulator 2/mod/promods-eu-v285.zip`), UNC spaced paths (`\\fileserver\My Mods\promods.scs`), exact `local_paths` literals (including POSIX-normalized & resolved variants, case-insensitive, longest-first), and bare `promods-me-v285.zip` archive filenames -> verify zero path/username/archive fragments survive. | `tests/test_publish_promods_sync.py` |
| **WR-04** | `scripts/local_workshop_sync.ps1:221,316,328` (`$resolvedScope.ToLowerInvariant()`, `$resolvedTarget.ToLowerInvariant()`, `$resolvedLayout.ToLowerInvariant()`) | Extend PowerShell harness in `tests/test_publish_local_sync.py` (using `_run_pwsh_redirected` + `_write_stub_uv_cmd`) passing mixed/uppercase CLI (`-SyncScope ALL -TargetEdition SUMMER -Layout ZIP`) AND mixed/uppercase JSON (`{"sync_scope": "ProMods", "target_edition": "Winter", "layout": "Zip"}`) -> verify forwarded `uv` args are strictly lowercase (`all`, `summer`, `zip`, `promods`, `winter`). | `tests/test_publish_local_sync.py` |
| **WR-05** | `scripts/local_workshop_sync.ps1:174-184,210-250` (upfront JSON contradictions `sync_scope: "all"` + `include_promods: false`, `smoke_probe: false` + `strict_smoke_probe: true`; `$PSBoundParameters.ContainsKey(...)` for `-IncludeProMods:$false`, `-AllowPartialPacks:$false`, `-NoSmokeProbe:$false`, `-StrictSmokeProbe:$false`) | Extend PowerShell harness in `tests/test_publish_local_sync.py`:<br>1. JSON contradictions rejected upfront with exit code `1` and zero `uv` invocation EVEN when CLI passes overriding flags (e.g., `{"sync_scope": "all", "include_promods": false}` + `-ProModsOnly`, and `{"smoke_probe": false, "strict_smoke_probe": true}` + `-NoSmokeProbe`).<br>2. Explicit `-Switch:$false` overrides beat JSON `true` values: JSON `{"include_promods": true, "allow_partial_packs": true, "strict_smoke_probe": true}` + `-IncludeProMods:$false -AllowPartialPacks:$false -StrictSmokeProbe:$false` emits Core-only args with zero `--allow-partial-packs` / `--strict-smoke-probe`; JSON `{"smoke_probe": false}` + `-NoSmokeProbe:$false` omits `--no-smoke-probe`. | `tests/test_publish_local_sync.py` |

#### 5. All `1.1.0` Version References Across the Entire Repository (`D-13`, `D-14`, `D-15`)

Verified via `git grep -n '1\.1\.0'` (plus `uv.lock:178-179`):

| File & Exact Line(s) | Current Content (Verbatim) | Required Phase 18 Change |
|----------------------|----------------------------|--------------------------|
| `pyproject.toml:7` `[VERIFIED]` | `version = "1.1.0"` | `version = "2.1.0"` |
| `src/ets2_realism/__init__.py:10` `[VERIFIED]` | `    __version__ = "1.1.0"` | `    __version__ = "2.1.0"` |
| `uv.lock:178-179` `[VERIFIED]` | `name = "ets2-country-realism"`<br>`version = "1.1.0"` | Run `uv lock --offline` -> `version = "2.1.0"` (verify `git diff uv.lock` mutates ONLY line 179!), then run `uv sync --locked --offline` to refresh `.venv` `dist-info`. |
| `tests/test_paths_discovery.py:45,74-76` `[VERIFIED]` | L45: `f'[project]\nname = "{project_name}"\nversion = "1.1.0"\n',`<br>L74-76: `def test_version_single_sourced_1_1_0() -> None:`<br>`    assert ets2_realism.__version__ == "1.1.0"`<br>`    assert importlib.metadata.version("ets2-country-realism") == "1.1.0"` | Read `[project].version` via `tomllib` helper `_pyproject_version()` (matching `tests/test_cli_scaffold.py:70-76`); use it in `_make_fake_checkout()` and rename `test_version_single_sourced_1_1_0` -> `test_version_single_sourced_from_pyproject`, asserting `ets2_realism.__version__`, `importlib.metadata.version("ets2-country-realism")`, AND AST-verified `PackageNotFoundError` fallback in `src/ets2_realism/__init__.py` all equal `_pyproject_version()`. |
| `tests/test_wheel_packaging.py:24` `[VERIFIED]` | `EXPECTED_VERSION: Final[str] = "1.1.0"` | Load dynamically via `tomllib.loads((REPO_ROOT / "pyproject.toml").read_text("utf-8"))["project"]["version"]` (zero hardcoded release version strings). |
| `README.md:68-69` `[VERIFIED]` | L68: `uv tool install dist-wheel/ets2_country_realism-1.1.0-py3-none-any.whl`<br>L69: `# or: pip install dist-wheel/ets2_country_realism-1.1.0-py3-none-any.whl` | Update to `ets2_country_realism-2.1.0-py3-none-any.whl`. |
| `docs/USER_GUIDE.md:73-74` `[VERIFIED]` | L73: `pip install ets2_country_realism-1.1.0-py3-none-any.whl`<br>L74: `# or: uv tool install ets2_country_realism-1.1.0-py3-none-any.whl` | Update to `ets2_country_realism-2.1.0-py3-none-any.whl`. |
| `docs/CLI_REFERENCE.md:5,60,91` `[VERIFIED]` | L5: `...version \`1.1.0\`, single-sourced from \`pyproject.toml\`...`<br>L60: `pip install ets2_country_realism-1.1.0-py3-none-any.whl`<br>L91: `| \`--version\` | Print \`ets2-realism 1.1.0\` and exit \`0\`. |` | Update all 3 to `2.1.0`. |
| `docs/ARCHITECTURE.md:7,112` `[VERIFIED]` | L7: `...version \`1.1.0\`...`<br>L112: `...single-sourced \`1.1.0\` version...` | Update both to `2.1.0`. |

#### 6. All 6 `USER_DOCS` Sync Targets (`D-15`)

| Doc File | Specific v2.1 Sync Updates Required | Guarded By `tests/test_docs_sync.py` |
|----------|-------------------------------------|--------------------------------------|
| `README.md` | 1. L68–69: `1.1.0` -> `2.1.0` wheel names.<br>2. L29 (Capabilities) & L200 (Weekly Pipeline): note 4-edition local ProMods auto-sync (`publish local-sync --include-promods` / `--promods-only`) + read-only post-upload Steam Web API smoke probe (`publish smoke-probe` / `--smoke-probe`).<br>3. L213 (Dev Quality Gates): add `--cov-branch` to pytest gate command and note Python `3.14` `COVERAGE_CORE=sysmon --cov-branch --cov-fail-under=85` + `compat-py312` job. | `USER_DOCS` UTF-8/LF, stale tokens (add `1.1.0`), links/anchors, standalone order, Coach bullet, v2.0 + new v2.1 tokens |
| `CONTRIBUTING.md` | 1. L25: update CI description from Python 3.12 line coverage to Python `3.14` `COVERAGE_CORE=sysmon` `--cov-branch --cov-fail-under=85` (`quality` job) + parallel un-instrumented `compat-py312` job guarding Python `3.12` compatibility.<br>2. L39–45: update heading & command to include `--cov-branch`; replace L45 (`branch = false` and `core = "sysmon"`) with `[tool.coverage.run]` setting `branch = true` (omitting hardcoded `core` so `coverage` auto-selects `sysmon` on Python `3.14+` without triggering `no-sysmon` warnings on Python `3.12`, while CI pins `COVERAGE_CORE=sysmon` on Python `3.14`).<br>3. L151 (PR checklist): add `--cov-branch` to the pytest command.<br>4. L191–198 (Friday Handoff step 5): note automated 4-edition `publish local-sync --include-promods` option alongside manual `package promods`. | `USER_DOCS`, stale tokens, links/anchors, **update `tests/test_docs_sync.py:396` `"branch = false"` -> `"branch = true"`** + new v2.1 tokens |
| `docs/USER_GUIDE.md` | 1. L73–74: `1.1.0` -> `2.1.0` wheel names.<br>2. Verify §7 Coach policy (`225`, `170`, `ADR 65/00`, `ProMods`, `GL`, `PS`) remains intact (already updated in Phase 15). | `USER_DOCS`, stale tokens, links/anchors, standalone order, Coach policy check |
| `docs/CLI_REFERENCE.md` | 1. L5, L60, L91: `1.1.0` -> `2.1.0`.<br>2. Verify all live `build_parser()` leaf commands & flags stay 100% synced (already updated in Phases 16–17). | `USER_DOCS`, stale tokens, live `build_parser()` & `__version__` parity test (`test_cli_reference_matches_live_build_parser_version_commands_and_options`) |
| `docs/ARCHITECTURE.md` | 1. L7, L112: `1.1.0` -> `2.1.0`.<br>2. L75 (`publish/` AST wall row), L86 (Data Flow #4), L216 (Key Abstractions), L238 (Directory Structure): document `publish/smoke_probe.py` (pure stdlib `urllib.request` + `ssl` leaf, zero `httpx`, preserving `publish/ -/-> {httpx, fetch}`) and `publish/promods_sync.py` (gitignored `state/promods_published.local.json`, CLI-injected `ProModsBuildCallback` preserving `publish/ -/-> merge/`, 4-edition `publish local-sync`).<br>3. L194 (`.github/workflows/ci.yml` description): update `Python 3.12 sysmon Line-Coverage Gate` (`branch = false`) -> `Python 3.14 sysmon Combined Line+Branch Coverage Gate` (`branch = true` in `pyproject.toml`, omitting hardcoded `core`, `COVERAGE_CORE=sysmon`, `--cov-branch --cov-fail-under=85`, `--python 3.14` wheel smoke) + parallel un-instrumented `compat-py312` job (`--python 3.12` offline pytest + wheel smoke). | `USER_DOCS`, stale tokens, links/anchors, **update `tests/test_docs_sync.py:396` `"branch = false"` -> `"branch = true"`** + new v2.1 tokens |
| `docs/WORKSHOP_PUBLISHING.md` | Audit for zero `1.1.0` / stale tokens (already updated in Phase 17 for 4-edition ProMods sync & `smoke_probe` — verified clean). Keep zero-taint & UTF-8/LF hygiene passing. | `USER_DOCS`, stale tokens, links/anchors, `test_workshop_publishing_runbook_exists_hygiene_sections_and_zero_taint` |

### Anti-Patterns to Avoid
- **Hardcoding `core = "sysmon"` in `pyproject.toml` alongside `branch = true`:** Triggers `CoverageWarning: Can't use core=sysmon: sys.monitoring can't measure branches in this version` on Python `3.12` local runs. Omit `core` from `pyproject.toml`; `coverage 7.17.3` auto-selects `sysmon` on `>= 3.14` and CI pins `COVERAGE_CORE: sysmon` in `quality`.
- **Running `--cov` or `--cov-branch` in `compat-py312`:** Falls back to `ctrace` on Python 3.12, causing 5–10× slowdown and redundant instrumentation.
- **Bumping `requires-python`, `ruff.target-version`, or `basedpyright.pythonVersion` to `3.14`:** Breaks `tests/test_cli_scaffold.py:352,374,377` and silently permits Python 3.13/3.14-only stdlib/syntax regressions.
- **Using `uv lock --upgrade` when bumping to `2.1.0`:** Mutates third-party package versions/hashes. Use strictly `uv lock --offline` followed by `uv sync --locked --offline` and verify `git diff uv.lock` touches ONLY the `ets2-country-realism` `version` line.
- **Sharing a single `is_dir_junction()` helper across `validate/`, `vfs/`, and `publish/`:** Violates AST DAG isolation walls (`validate/ -/-> publish/`, `vfs/ -/-> publish/`). Keep all 3 independent 1-line `return path.is_junction()` helpers.
- **Using `unittest.mock` or class-based test suites:** Violates repo test conventions; use function-based `def test_...` tests with `monkeypatch` and typed fakes that pass `basedpyright` strict mode.
- **Committing `.python-version`:** Excluded by `D-02` and Phase 18 scope boundary (breaks contributors on Python `3.12`/`3.13`).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| NTFS directory junction detection | Custom `ctypes` / `DeviceIoControl` / `getattr(..., "is_junction", None)` fallback | `path.is_junction()` (Python `>= 3.12` stdlib) | Built into `pathlib.Path` since 3.12, returns `False` on POSIX, eliminates 3 dead `callable()` false branches |
| Reading `[project].version` in tests | Regex scraping `pyproject.toml` or hardcoding `"2.1.0"` | `tomllib.loads((REPO_ROOT / "pyproject.toml").read_text("utf-8"))` | Already proven in `tests/test_cli_scaffold.py:70-76`; zero future breakage on version bumps |
| Syncing `uv.lock` self-version | Manual text editing of `uv.lock` | `uv lock --offline` + `uv sync --locked --offline` | Preserves `uv.lock` schema/formatting verbatim while refreshing editable `.venv` `dist-info` metadata |
| Job-scoped YAML contract checks | Full PyYAML third-party dependency (not in `uv.lock`) | `_extract_job_block(text, job_name)` helper already in `tests/test_publish_workflow.py` | Zero new PyPI deps; matches established repo pattern |

**Key insight:** Every tool needed for Phase 18 (`tomllib`, `ast`, `pathlib.Path.is_junction`, `coverage 7.17.3` `sysmon`, `uv`, `hatchling`) is already in stdlib or locked in `uv.lock` — zero new libraries or custom parsers are required.

## Common Pitfalls

### Pitfall 1: Combined Line+Branch Coverage Dipping Below 85% When Enabling `--cov-branch`
**What goes wrong:** Enabling `branch = true` adds every partial `if/else`, loop-exit, and defensive `except` arc to the denominator, typically dropping reported coverage 4–8 percentage points below Python 3.12 line coverage (~91.5%) — risking failure against `--cov-fail-under=85` on `ubuntu-latest` (where Windows-only branches like `winreg` / `ctypes` in `paths.py` don't execute natively unless monkeypatched).
**Why it happens:** Line coverage counts a single `if cond:` line as 100% covered even if only the `True` branch executed; branch coverage counts both `True` and `False` arcs separately.
**How to avoid:** Immediately after provisioning local Python `3.14`, run `COVERAGE_CORE=sysmon uv run --offline pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered` to inspect exact missing-branch counts per module, land `D-05` + `D-09`/`D-10`/`D-11` tests first, then close highest missing-branch modules (`publish/`, `baseline/`, `cli/`, `validate/`, `merge/`) via offline unit tests until empirical local combined coverage reaches **`>= 87%`** (`~2%` headroom above the `85%` CI floor per `D-07`).
**Warning signs:** Combined coverage lands at `85.0%–86.5%` on Windows — likely to dip under `85%` on Linux `ubuntu-latest`!

### Pitfall 2: Stale `.venv` `dist-info` Metadata After Bumping `pyproject.toml` to `2.1.0`
**What goes wrong:** Editing `pyproject.toml` to `version = "2.1.0"` and `src/ets2_realism/__init__.py` without re-syncing `.venv` leaves `importlib.metadata.version("ets2-country-realism")` returning `"1.1.0"`, immediately failing `test_package_version`, `test_cli_version`, `test_paths_discovery`, and `test_docs_sync`.
**Why it happens:** Editable installs cache package version metadata inside `.venv/Lib/site-packages/ets2_country_realism-1.1.0.dist-info/METADATA` until `uv sync --locked --offline` reinstalls the editable dist-info.
**How to avoid:** Immediately after editing `pyproject.toml` and running `uv lock --offline`, run `uv sync --locked --offline` before running `pytest`!
**Warning signs:** `AssertionError: '1.1.0' == '2.1.0'` in `test_package_version()`.

### Pitfall 3: `_MD_ITALIC_ASTERISK_RE` Breaking Sentence-Ending Italics (`Updated *Summer*.`) While Fixing Globs
**What goes wrong:** Blocking `.` unconditionally after closing `*` (`(?![\w/\\*.])`) protects `(*.sii) and (*.sui)` **but** silently breaks `"Updated *Summer*."` because `.` immediately follows the closing `*`.
**Why it happens:** Sentence-ending punctuation `.` is followed by whitespace/EOF, whereas file-extension globs (`*.sii`, `*.sui`, `*.scs`, `*.zip`) have `.` immediately followed by `\w`.
**How to avoid:** Use `(?![\w/\\*]|\.\w)` on the closing `*` alongside `(?![\s.])` on the opening `*` and `(?<=[^\s/\\*])` before the closing `*`, and verify all 28 cases in `tests/test_publish_vdf.py` (including `"Updated *Summer*."`, `"(*note*)"`, `"(*.sii) and (*.sui)"`, `"*.scs and *.zip"`, `"def/country/*.sui"`, `"promods-*.zip and promods-*.scs"`, and `"2 * 3 * 4"`).
**Warning signs:** `"Updated *Summer*."` retains literal `*` characters in changenote output.

### Pitfall 4: Coupled Test Assertions Breaking Mid-Phase (`branch = false`, `core = "sysmon"`, `"1.1.0"`)
**What goes wrong:** Updating `pyproject.toml` or docs without updating their paired contract tests in the same commit causes `pytest` failures:
- `tests/test_cli_scaffold.py:388-389` asserts `cov_run["branch"] is False` and `cov_run["core"] == "sysmon"`.
- `tests/test_docs_sync.py:396` asserts `"branch = false"` in `CONTRIBUTING.md` and `docs/ARCHITECTURE.md`.
- `tests/test_docs_sync.py:303-308` asserts live `ets2_realism.__version__` appears in `docs/CLI_REFERENCE.md`.
- `tests/test_paths_discovery.py:75-76` and `tests/test_wheel_packaging.py:24` hardcode `"1.1.0"`.
**How to avoid:** Update each config/doc change atomically alongside its paired contract test within the same wave/plan!

### Pitfall 5: `uv` Selecting Wrong System Python in CI (`quality` vs `compat-py312`) or Local Dual Smoke Test
**What goes wrong:** On `ubuntu-latest` (or Windows dev machines with both 3.12 and 3.14 installed), `uv sync --locked` or `uv venv` can pick the wrong interpreter unless `python-version` / `UV_PYTHON` / `--python` are explicitly aligned, or `dist-wheel/` can contain stale `1.1.0` wheels alongside `2.1.0` wheels (causing `test "${#wheels[@]}" -eq 1` to fail).
**Why it happens:** `dist-wheel/` is not auto-cleaned by `uv build --out-dir dist-wheel`, and `setup-uv` installs the requested Python while `UV_PYTHON` guarantees `uv` selects it unambiguously.
**How to avoid:** Pin job-level `UV_PYTHON: "3.14"` in `quality` (and the 3 other workflows) and `UV_PYTHON: "3.12"` in `compat-py312`, explicitly pass `--python 3.14` / `--python 3.12` to `uv venv`, and clean `dist-wheel` (or build into a fresh temp dir) before local dual-version wheel smoke verification.

## Code Examples

Verified patterns directly from repository source and empirically tested in this session:

### 1. Direct `path.is_junction()` Helper & AST Guard (`D-09`, `D-10`)
```python
# Source: src/ets2_realism/publish/_io.py (same 1-line body for validate/workshop.py & vfs/dir_archive.py)
def is_dir_junction(path: Path) -> bool:
    """Return True if ``path`` is a directory junction (Windows NTFS) without following it."""
    return path.is_junction()
```
```python
# AST assertion confirming zero legacy getattr(..., "is_junction", ...) anywhere under src/ets2_realism/
def test_zero_legacy_getattr_is_junction_fallbacks_in_src() -> None:
    src_root = REPO_ROOT / "src" / "ets2_realism"
    offenders: list[str] = []
    for py_file in sorted(src_root.rglob("*.py")):
        tree = ast.parse(py_file.read_text("utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "getattr"
                and len(node.args) >= 2
                and isinstance(node.args[1], ast.Constant)
                and node.args[1].value == "is_junction"
            ):
                offenders.append(f"{py_file.relative_to(REPO_ROOT).as_posix()}:{node.lineno}")
    assert offenders == [], f"Legacy getattr(..., 'is_junction', ...) found: {offenders}"
```

### 2. Refined `_MD_ITALIC_ASTERISK_RE` (`D-11`)
```python
# Source: src/ets2_realism/publish/vdf.py:43-45 (verified 28/28 empirical cases)
_MD_ITALIC_ASTERISK_RE: Final[re.Pattern[str]] = re.compile(
    r"(?<![\w/\\*])\*(?![\s.])([^*\n]+?)(?<=[^\s/\\*])\*(?![\w/\\*]|\.\w)"
)
```

### 3. Dynamic Version Lookup & `__init__.py` Fallback AST Check (`D-14`)
```python
# Source: mirrors tests/test_cli_scaffold.py:70-76
def _pyproject_version() -> str:
    raw: dict[str, object] = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text("utf-8"))
    project = raw["project"]
    assert isinstance(project, dict)
    version_value = cast(dict[str, object], project)["version"]
    assert isinstance(version_value, str) and version_value.strip()
    return version_value


def _init_fallback_version() -> str:
    init_path = REPO_ROOT / "src" / "ets2_realism" / "__init__.py"
    tree = ast.parse(init_path.read_text("utf-8"), filename=str(init_path))
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            for stmt in node.body:
                if (
                    isinstance(stmt, ast.Assign)
                    and len(stmt.targets) == 1
                    and isinstance(stmt.targets[0], ast.Name)
                    and stmt.targets[0].id == "__version__"
                    and isinstance(stmt.value, ast.Constant)
                    and isinstance(stmt.value.value, str)
                ):
                    return stmt.value.value
    raise AssertionError("PackageNotFoundError __version__ fallback not found in __init__.py")
```

### 4. Lightweight Parallel `compat-py312` Job in `.github/workflows/ci.yml` (`D-03`)
```yaml
  compat-py312:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    permissions:
      contents: read
    env:
      UV_PYTHON: "3.12"
    steps:
      - name: Checkout repository
        uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4
        with:
          persist-credentials: false

      - name: Set up uv and Python 3.12
        uses: astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5
        with:
          enable-cache: true
          python-version: "3.12"

      - name: Install locked dependencies
        run: uv sync --locked

      - name: Run un-instrumented offline pytest compatibility suite
        run: uv run --offline pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short

      - name: Build standalone wheel offline
        run: uv build --wheel --no-build-isolation --offline --out-dir dist-wheel

      - name: Smoke-test standalone wheel from isolated external CWD on Python 3.12
        run: |
          set -euo pipefail
          TMP_SMOKE_DIR=$(mktemp -d)
          trap 'rm -rf "$TMP_SMOKE_DIR"' EXIT
          uv venv "$TMP_SMOKE_DIR/venv" --python 3.12
          UV_PROJECT_ENVIRONMENT="$TMP_SMOKE_DIR/venv" uv sync --locked --offline --no-dev --no-install-project
          wheels=("$GITHUB_WORKSPACE"/dist-wheel/ets2_country_realism-*.whl)
          test "${#wheels[@]}" -eq 1
          WHEEL_PATH="${wheels[0]}"
          test -f "$WHEEL_PATH"
          uv pip install --python "$TMP_SMOKE_DIR/venv/bin/python" --offline --no-deps "$WHEEL_PATH"
          mkdir -p "$TMP_SMOKE_DIR/workdir/empty_mod"
          : > "$TMP_SMOKE_DIR/workdir/empty_modlist.txt"
          cd "$TMP_SMOKE_DIR/workdir"
          export PATH="$TMP_SMOKE_DIR/venv/bin:$PATH"
          CLI_BIN=$(command -v ets2-realism)
          case "$CLI_BIN" in
            "$TMP_SMOKE_DIR/venv/bin/"*) ;;
            *)
              echo "Expected ets2-realism inside $TMP_SMOKE_DIR/venv/bin, got: $CLI_BIN" >&2
              exit 1
              ;;
          esac
          ets2-realism --version
          ets2-realism registry validate --json
          ets2-realism package build --edition summer --out-dir out
          ets2-realism validate local out/local/ETS2_Country_Realism_Core_Summer.zip
          ets2-realism compose-local --season summer --modlist empty_modlist.txt --mod-dir empty_mod --dry-run --json
```

## State of the Art

| Old Approach (v1.1 / v2.0) | Current Approach (v2.1 / Phase 18) | When Changed | Impact |
|----------------------------|------------------------------------|--------------|--------|
| Python `3.12` CI with `branch = false` and `core = "sysmon"` in `pyproject.toml` | Python `3.14` primary CI with `COVERAGE_CORE=sysmon`, `[tool.coverage.run] branch = true` (no hardcoded `core`), `--cov-branch --cov-fail-under=85` + parallel un-instrumented `compat-py312` job | CPython `3.14` (PEP 669 `BRANCH_LEFT`/`BRANCH_RIGHT`) + `coverage 7.17.3` `SYSMON_DEFAULT` | Near-native branch coverage speed without `ctrace` slowdown or Python `3.12` `no-sysmon` warnings |
| Python `< 3.12` `getattr(path, "is_junction", None)` defensive wrapper | Direct `path.is_junction()` (`requires-python = ">=3.12"`) | Python `3.12` stdlib | Eliminates 3 dead `callable()` false branches under `--cov-branch` |
| Hardcoded `"1.1.0"` test assertions in `test_paths_discovery.py` & `test_wheel_packaging.py` | Dynamic `tomllib` lookup against `pyproject.toml` + AST check of `__init__.py` fallback | Phase 18 (`2.1.0`) | Zero manual version-string churn in tests on future `2.2.0`/`3.0.0` releases |

**Deprecated/outdated:**
- Hardcoded `core = "sysmon"` in `pyproject.toml`: redundant on Python `3.14+` (`SYSMON_DEFAULT`) and emits `CoverageWarning: no-sysmon` when `branch = true` on Python `3.12`.
- Legacy `"1.1.0"` version tokens across `USER_DOCS`: actively banned via `_STALE_TOKEN_PATTERNS` in `tests/test_docs_sync.py`.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Empirical Python `3.14` `sysmon` combined line+branch coverage starts near `84%–88%` (down 4–8 points from Python `3.12` line coverage) and reaches `>= 87%` after `D-05`, `D-09`–`D-11`, and targeted branch-gap unit tests `[ASSUMED]` | Summary, Common Pitfalls, Validation Architecture | If baseline starts significantly lower (e.g., `81%`), Wave 2's branch-gap closure task simply requires more targeted offline unit tests across the top missing-branch modules before finalizing Wave 2; handled empirically at Wave 2 start. |
| A2 | `uv python install 3.14` will download and install `cpython-3.14.x` cleanly on this Windows workstation when executed outside the offline sandbox `[ASSUMED]` | Environment Availability | If network access is restricted during execution, a human-assisted `uv python install 3.14` step or sandbox bypass is needed before Wave 2 empirical measurement. |

## Open Questions

None — all design decisions (`D-01`–`D-16`) are locked in `18-CONTEXT.md`, and the single empirical unknown (exact initial Python `3.14` combined line+branch percentage) is measured directly at the start of Wave 2 as already planned in `D-07` / `D-08`.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| `uv` | Lockfile sync, Python `3.14` provisioning, offline wheel build | ✓ | `0.11.31` `[VERIFIED]` | — |
| CPython `3.12` | `compat-py312` local verification & wheel smoke (`D-16`) | ✓ | `3.12.13` `[VERIFIED]` | — |
| CPython `3.14` | Primary dev `.venv`, empirical `sysmon` `--cov-branch`, `3.14` wheel smoke (`D-02`, `D-16`) | ✗ (not yet installed locally) | — | Install at start of Wave 2 via `uv python install 3.14` (requires network / `BypassSandbox: true`) |
| `pwsh` | PowerShell `WR-04`/`WR-05` tests (`tests/test_publish_local_sync.py`) | ✓ | `7.6.9` `[VERIFIED]` | Windows PowerShell `5.1` (`powershell.exe`) |
| `git` | `git diff uv.lock` & `git grep` verification | ✓ | `2.50.0.windows.1` `[VERIFIED]` | — |

**Missing dependencies with no fallback:**
- Local CPython `3.14` — must be installed via `uv python install 3.14` during Wave 2 execution (external network download from Astral standalone Python builds) to measure empirical `sysmon` branch coverage (`D-02`, `D-07`) and run local `3.14` external-CWD wheel smoke verification (`D-16`).

**Missing dependencies with fallback:**
- None (note: `gh` CLI config file returned `Access is denied` inside sandboxed command, which is irrelevant because Phase 18 is 100% offline except `uv python install 3.14`).

## Validation Architecture

`workflow.nyquist_validation` is `true` in `.planning/config.json` `[VERIFIED: .planning/config.json:21]`.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | `pytest 9.2.0` + `pytest-cov 7.1.0` + `coverage 7.17.3` (locked in `uv.lock`) `[VERIFIED]` |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options]`, `[tool.coverage.run]`, `[tool.coverage.report]`) `[VERIFIED: pyproject.toml:77-103]` |
| Static gates command | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright` `[VERIFIED: .planning/config.json:41]` |
| Quick targeted run command | `uv run --offline python -u -m pytest <test_file> -q --tb=short` |
| Full Py3.14 branch-coverage gate command | `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` |
| Full Py3.12 un-instrumented compat command | `uv run --python 3.12 --locked --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` |
| Clean-room taint command | `uv run --offline ets2-realism audit taint` |
| Offline wheel build & test command | `uv build --wheel --no-build-isolation --offline --out-dir dist-wheel && uv run --offline python -u -m pytest tests/test_wheel_packaging.py -q` |

### Phase Requirements -> Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|--------------|
| PY314-01 | `pyproject.toml` `[tool.coverage.run]` has `branch = true`, omits `core`; `ci.yml` `quality` pins `3.14`, `COVERAGE_CORE: sysmon`, `--cov-branch`, `--cov-fail-under=85`, `--python 3.14` wheel smoke; all 4 workflows use `3.14` | unit / contract | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_publish_workflow.py -q` | ✅ (extend) |
| PY314-01 (`D-05`) | Phase 17 `17-REVIEW-FIX.md` edge cases (`CR-01` VFS errors, `WR-01` backslash + rollback, `WR-02` `countries_patched >= 1` + post-upload receipt + guarded ledger write, `WR-03` spaced-path/`promods-*.zip` scrubbing, `WR-04` mixed-case PS enums, `WR-05` `-Switch:$false` + upfront JSON contradictions) | unit / integration (offline) | `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py tests/test_publish_local_sync.py -q` | ✅ (extend) |
| PY314-01 (`D-07`/`D-08`) | Empirical Python `3.14` `sysmon` combined line+branch coverage `>= 87%` (passing `--cov-fail-under=85` gate with zero `CoverageWarning`) | full-suite coverage gate | `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` | ✅ (extend branch-gap tests) |
| PY314-02 | `ci.yml` `compat-py312` job pins `python-version: "3.12"`, `--python 3.12` wheel smoke, zero `--cov`/`--cov-branch`/`COVERAGE_CORE`; `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, `basedpyright.pythonVersion = "3.12"` stay locked; Python `3.12` offline pytest passes | unit / contract + compat run | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_publish_workflow.py -q` & `uv run --python 3.12 --locked --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` | ✅ (extend) |
| PY314-03 (`D-09`/`D-10`) | All 3 junction helpers call `path.is_junction()` directly (`True` & `False` verified) + zero legacy `getattr(..., "is_junction", ...)` anywhere under `src/ets2_realism/` | unit / AST contract | `uv run --offline python -u -m pytest tests/test_publish_vdf.py tests/test_publish_ledger.py tests/test_publish_steamcmd.py tests/test_validate_workshop.py tests/test_vfs_archives.py -q` | ❌ Wave 1 (`tests/test_publish_vdf.py` new) |
| PY314-03 (`D-11`) | `_MD_ITALIC_ASTERISK_RE` preserves `(*.sii) and (*.sui)`, `*.scs and *.zip`, `def/country/*.sui`, `*.json`, `promods-*.zip` while stripping `*italic text*`, `Updated *Summer*.`, `(*note*)`, `*Summer* and *Winter*` | unit (parametrized) | `uv run --offline python -u -m pytest tests/test_publish_vdf.py tests/test_publish_steamcmd.py -k "changenote or italic or glob" -q` | ❌ Wave 1 (`tests/test_publish_vdf.py` new) |
| PY314-03 (`D-12`) | `phase-a-release.yml` both `publish-workshop-summer` & `publish-workshop-winter` include `curl -fsSL --retry 3 --retry-delay 5 --max-time 60 -o "$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" "https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz"` | workflow contract | `uv run --offline python -u -m pytest tests/test_publish_workflow.py -q` | ✅ (extend) |
| PY314-04 (`D-13`/`D-14`) | Atomic `2.1.0` across `pyproject.toml`, `__init__.py`, `uv.lock` (self-version only, zero third-party/GPL changes); dynamic `tomllib` assertions in `test_paths_discovery.py` & `test_wheel_packaging.py` + `__init__.py` fallback check | unit / lockfile / packaging | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_paths_discovery.py tests/test_wheel_packaging.py -q` | ✅ (refactor) |
| PY314-04 (`D-15`) | All 6 `USER_DOCS` synced to `2.1.0`, Python `3.14` `sysmon` `--cov-branch` + `compat-py312`, `smoke_probe.py`, `promods_sync.py`; legacy `1.1.0` banned in `_STALE_TOKEN_PATTERNS`; zero taint violations | doc-sync + taint | `uv run --offline python -u -m pytest tests/test_docs_sync.py tests/test_license_taint_gate.py -q` & `uv run --offline ets2-realism audit taint` | ✅ (extend) |
| PY314-04 (`D-16`) | Built `ets2_country_realism-2.1.0-py3-none-any.whl` passes 5-command external-CWD smoke matrix on BOTH Python `3.14` and Python `3.12` | e2e packaging smoke | `uv build --wheel --no-build-isolation --offline --out-dir dist-wheel` + isolated external-CWD 5-command smoke venv on `--python 3.14` and `--python 3.12` | ✅ (CLI smoke script) |

### Sampling Rate
- **Per task commit:** Targeted test file(s) + `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright`
- **Per wave merge:** Full offline suite (`pytest -m "not live_network and not local_ets2 and not local_promods"`) + `ets2-realism audit taint`
- **Phase gate:** Full Python `3.14` `sysmon` `--cov-branch --cov-fail-under=85` (`>= 87%` actual) + full Python `3.12` un-instrumented offline pytest + `ruff` + `basedpyright` + `audit taint` + dual Python `3.14` & `3.12` external-CWD `2.1.0` wheel smoke green before `/gsd-verify-work`

### Wave 0 / Wave 1 Gaps
- [ ] `tests/test_publish_vdf.py` — NEW file required by `D-11` (and ideal home for `D-10` direct `is_junction()` `True`/`False` + AST zero-`getattr` assertions)
- [ ] Local Python `3.14` provisioning (`uv python install 3.14 && uv sync --locked --python 3.14`) before Wave 2 empirical branch-coverage baseline measurement (`D-02`)

## Security Domain

`security_enforcement` is `true` (`security_asvs_level: 2`) in `.planning/config.json` `[VERIFIED: .planning/config.json:36-37]`.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | No auth logic changed; existing SteamCMD `cached_login` / TOTP / `config_vdf` isolation stays intact and untouched |
| V3 Session Management | no | No session handling changed |
| V4 Access Control | yes (CI & filesystem boundaries) | Least-privilege GitHub Actions `permissions: { contents: read }` + `persist-credentials: false` on new `compat-py312` job; NTFS junction & symlink containment preserved via direct `path.is_junction()` across `publish/_io.py`, `validate/workshop.py`, and `vfs/dir_archive.py`; ProMods ledger path isolation preserved (`WR-02`) |
| V5 Input Validation | yes | `_MD_ITALIC_ASTERISK_RE` non-backtracking linear regex (`[^*\n]+?` prevents ReDoS on plain-text changenotes); `WR-01` backslash rejection & rollback in `restamp_promods_manifest_version()`; `WR-04`/`WR-05` strict PowerShell enum normalization & upfront JSON contradiction validation |
| V6 Cryptography | no | No cryptographic primitives modified; `SHA256SUMS.txt` and canonical SHA-256 verification stay untouched |
| V14 Configuration & Supply Chain | yes | 40-char SHA-pinned GitHub Actions across all 4 workflows including `compat-py312`; zero `${{` interpolation in `run:` blocks; zero inline Python in YAML; zero third-party/GPL mutations in `uv.lock` (`test_zero_gpl_dependencies_in_lockfile_and_metadata`); SteamCMD `curl` bounded timeouts (`--retry 3 --retry-delay 5 --max-time 60`); zero `CC BY-SA`/`ODbL` taint across all 6 `USER_DOCS` |

### Known Threat Patterns for Python CI / Packaging / Release Engineering

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Supply-chain tag hijacking in new `compat-py312` CI job | Tampering | Pin `actions/checkout` and `astral-sh/setup-uv` to exact 40-char SHAs verified by `test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene` |
| Unintended token persistence in `compat-py312` checkout | Elevation of Privilege | Set `permissions: { contents: read }` and `persist-credentials: false` on `compat-py312` checkout |
| Dependency drift / copyleft injection during `2.1.0` `uv.lock` update | Tampering | Run strictly `uv lock --offline` (never `--upgrade`), inspect `git diff uv.lock` (single self-version line), and pass `test_zero_gpl_dependencies_in_lockfile_and_metadata` |
| Directory-junction path escape in `publish/`, `validate/`, `vfs/` | Tampering / Info Disclosure | Direct `path.is_junction()` verified for both `True` and `False` outcomes with AST check preventing regression |
| Regex catastrophic backtracking (ReDoS) on adversarial changenote lines | Denial of Service | Bounded `[^*\n]+?` character class (single non-nested quantifier, no overlapping alternatives) inside `_MD_ITALIC_ASTERISK_RE`, plus `MAX_CHANGENOTE_UTF8_BYTES = 8_000` budget |
| Hung SteamCMD download on transient Valve CDN stall in `phase-a-release.yml` | Denial of Service | `--retry 3 --retry-delay 5 --max-time 60` enforced on both Summer and Winter `curl` invocations |
| Local path / archive name leakage in ProMods error summaries (`WR-03`) | Information Disclosure | Tested literal + regex scrubbing of spaced Windows/POSIX/UNC paths and `promods-*.zip` filenames |

## Sources

### Primary (HIGH confidence)
- **Repository HEAD (`77b1fc6`) Direct File Reads (this session):**
  - `pyproject.toml:1-103`
  - `src/ets2_realism/__init__.py:1-12`
  - `src/ets2_realism/publish/_io.py:1-52`
  - `src/ets2_realism/validate/workshop.py:1-140`
  - `src/ets2_realism/vfs/dir_archive.py:1-100`
  - `src/ets2_realism/publish/vdf.py:1-260`
  - `src/ets2_realism/publish/promods_sync.py:1-140,250-355,645-745,880-1545`
  - `src/ets2_realism/publish/smoke_probe.py:1-45`
  - `src/ets2_realism/cli/publish_cmd.py:780-1200`
  - `scripts/local_workshop_sync.ps1:1-350`
  - `.github/workflows/ci.yml:1-80`
  - `.github/workflows/phase-a-release.yml:1-800`
  - `.github/workflows/osm-speed-audit.yml:1-132`
  - `.github/workflows/workshop-spike.yml:1-216`
  - `tests/test_cli_scaffold.py:70-115,330-450,535-610,690-836`
  - `tests/test_paths_discovery.py:1-800`
  - `tests/test_wheel_packaging.py:1-451`
  - `tests/test_docs_sync.py:1-603`
  - `tests/test_publish_workflow.py:140-250,405-525,750-950`
  - `tests/test_publish_steamcmd.py:330-450`
  - `tests/test_publish_promods_sync.py:440-520,1450-1744`
  - `tests/test_publish_local_sync.py:1500-2420,4700-5129`
  - `README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`, `docs/WORKSHOP_PUBLISHING.md`
  - `.planning/phases/ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish/18-CONTEXT.md`
  - `.planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-REVIEW-FIX.md`
  - `.planning/research/{SUMMARY,STACK,PITFALLS}.md`
  - `.planning/config.json`, `.planning/REQUIREMENTS.md`, `.planning/STATE.md`
- **Empirical Probes (this session):**
  - `uv.lock` `cp314` wheel check confirming `coverage==7.17.3`, `pillow==13.0.0`, and `pydantic-core==2.50.4` all ship `cp314-cp314-manylinux*x86_64` and `cp314-cp314-win_amd64` wheels.
  - Empirical reproduction of `_MD_ITALIC_ASTERISK_RE` glob bugs and 28/28 pass verification of `r"(?<![\w/\\*])\*(?![\s.])([^*\n]+?)(?<=[^\s/\\*])\*(?![\w/\\*]|\.\w)"`.
  - Local environment check (`uv 0.11.31`, `cpython-3.12.13`, `git 2.50.0.windows.1`, `pwsh 7.6.9`, CPython `3.14` not yet installed locally).

### Secondary (MEDIUM confidence)
- Prior v2.1 milestone research (`.planning/research/STACK.md`, `.planning/research/PITFALLS.md`, `.planning/research/SUMMARY.md`) documenting `coverage 7.17.3` `SYSMON_DEFAULT` and PEP 669 `BRANCH_LEFT`/`BRANCH_RIGHT` behavior on Python `3.14`.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — zero new dependencies; all 32 `uv.lock` packages and `cp314` platform wheels verified directly on disk.
- Architecture & exact line targets: HIGH — every workflow job, junction helper, regex, `17-REVIEW-FIX.md` code path, `1.1.0` site, and `USER_DOCS` guard was opened and verified verbatim on HEAD.
- Pitfalls & branch coverage baseline: MEDIUM-HIGH — all structural/test-coupling pitfalls are verified; only exact initial Python `3.14` combined line+branch % awaits empirical measurement once `uv python install 3.14` runs in Wave 2.

**Research date:** 2026-12-28
**Valid until:** 2027-01-28 (30 days — stable stdlib/tooling release-polish phase)
