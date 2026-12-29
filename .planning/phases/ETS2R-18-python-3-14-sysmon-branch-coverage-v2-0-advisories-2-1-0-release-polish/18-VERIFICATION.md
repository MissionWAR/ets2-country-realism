---
phase: ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish
verified: 2026-12-29T14:58:00Z
status: human_needed
score: 10/10 must-haves verified
covered_files:
  - ".github/workflows/ci.yml"
  - ".github/workflows/osm-speed-audit.yml"
  - ".github/workflows/phase-a-release.yml"
  - ".github/workflows/workshop-spike.yml"
  - "CONTRIBUTING.md"
  - "README.md"
  - "docs/ARCHITECTURE.md"
  - "docs/CLI_REFERENCE.md"
  - "docs/USER_GUIDE.md"
  - "docs/WORKSHOP_PUBLISHING.md"
  - "pyproject.toml"
  - "src/ets2_realism/__init__.py"
  - "src/ets2_realism/publish/_io.py"
  - "src/ets2_realism/publish/vdf.py"
  - "src/ets2_realism/validate/workshop.py"
  - "src/ets2_realism/vfs/dir_archive.py"
  - "tests/test_cli_scaffold.py"
  - "tests/test_docs_sync.py"
  - "tests/test_paths_discovery.py"
  - "tests/test_publish_local_sync.py"
  - "tests/test_publish_promods_sync.py"
  - "tests/test_publish_smoke_probe.py"
  - "tests/test_publish_vdf.py"
  - "tests/test_publish_workflow.py"
  - "tests/test_validate_workshop.py"
  - "tests/test_wheel_packaging.py"
  - "uv.lock"
covered_digest: "v5:sha256:a64a61002cdfc2885773072ebd72201890cfa4a22a3296913c5ec080d0265c71"
behavior_unverified: 0
overrides_applied: 0
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
human_verification:
  - test: "Review and explicitly sign off all 10 ADR-550 D4 judgment-tier must_haves.prohibitions across 18-01-PLAN.md through 18-05-PLAN.md (AST DAG isolation, ReDoS-safe regex & curl timeouts, ProMods scrubbing & Core isolation, zero unittest.mock/network in offline tests, no hardcoded core='sysmon' or .python-version, compat-py312 un-instrumented & py312 floor locked, zero blanket pragmas/exclude_also weakening, Python 3.12 test compat, zero uv.lock third-party/GPL mutations, zero taint or legacy 1.1.0 in USER_DOCS)."
    expected: "Maintainer confirms all 10 judgment-tier prohibitions hold (unverified-prohibition — human review recommended; every underlying automated guard already passes)."
    why_human: "ADR-550 D4 requires explicit human resolution for verification: judgment prohibitions; flagged prohibitions must never be silently absorbed into a passed verdict."
  - test: "Observe the first live GitHub Actions push/PR run of .github/workflows/ci.yml on ubuntu-latest (quality on Python 3.14 with COVERAGE_CORE=sysmon --cov-branch --cov-fail-under=85 and parallel un-instrumented compat-py312 on Python 3.12)."
    expected: "Both parallel jobs pass on ubuntu-latest with >= 85% combined line+branch coverage (zero CoverageWarning) and 5/5 isolated external-CWD 2.1.0 wheel smoke commands green on both Python 3.14 and Python 3.12."
    why_human: "Actual ubuntu-latest runner execution and Linux-specific OS-branch coverage headroom cannot be observed locally on Windows until pushed to GitHub."
  - test: "Triage the 2 open WARNING findings logged in 18-REVIEW.md / 18-REVIEW-DISPOSITION.md (WR-01: hyphen-bounded globs like promods-*-v285.scs in publish/vdf.py:_MD_ITALIC_ASTERISK_RE; WR-02: non-existent symbol name probe_workshop_item_updated in docs/ARCHITECTURE.md:216 instead of query_published_file_details / run_post_upload_smoke_probe)."
    expected: "Decide whether to resolve WR-01 and WR-02 via /gsd-code-review 18 --fix before tagging v2.1.0 or explicitly defer them in 18-REVIEW-DISPOSITION.md."
    why_human: "Both findings are non-blocking warnings outside Phase 18's failed-truth criteria; maintainer decides whether to polish prior to release tag."
---

# Phase 18: Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish Verification Report

**Phase Goal:** CI and developer tooling run fast Python `3.14` `sysmon` combined line+branch coverage across the entire v2.1 codebase while guarding Python `3.12` compatibility, closing the remaining 3 minor v2.0 advisories, and shipping an atomically synchronized `2.1.0` release with zero third-party dependency additions.
**Verified:** 2026-12-29T14:58:00Z
**Status:** human_needed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Local CPython `3.14` (`3.14.6`) is provisioned via `uv` and active in `.venv` with zero `.python-version` file committed (while `3.12.13` remains installed); `pyproject.toml` `[tool.coverage.run]` sets `branch = true` and omits hardcoded `core`; `.github/workflows/ci.yml` `quality` pins `python-version: "3.14"`, `UV_PYTHON: "3.14"`, `COVERAGE_CORE: sysmon`, `--cov-branch --cov-fail-under=85`, and `--python 3.14` wheel smoke; and all 4 workflows (`ci.yml` `quality`, `phase-a-release.yml` all 4 jobs, `osm-speed-audit.yml`, `workshop-spike.yml` both jobs) uniformly pin Python `3.14` with zero `"3.12"` leaks outside `ci.yml` `compat-py312` (ROADMAP SC-1 / `PY314-01` / `D-01`, `D-02`, `D-04`). | ✓ VERIFIED | Directly inspected [pyproject.toml](file:///D:/CODE/Ets2%20Mod%20V2/pyproject.toml#L89-L92), [ci.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/ci.yml#L14-L82), [phase-a-release.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/phase-a-release.yml), [osm-speed-audit.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/osm-speed-audit.yml), and [workshop-spike.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/workshop-spike.yml). Verified `.venv` runs `(3, 14, 6)`, `.python-version` is `ABSENT`, `uv python list --only-installed` shows `3.14.6` & `3.12.13`, and `test_pyproject_metadata_and_quality_gates`, `test_ci_workflow_configuration`, and `test_all_workflows_pin_python_3_14_and_ci_compat_py312_guard` all pass (`140 passed` batch under `COVERAGE_CORE=sysmon --cov-branch -W error::coverage.exceptions.CoverageWarning`). |
| 2 | Dedicated 100%-offline, function-based, `basedpyright`-strict, zero-`unittest.mock` regression tests in `tests/test_publish_promods_sync.py` and `tests/test_publish_local_sync.py` lock all 6 Phase 17 `17-REVIEW-FIX.md` hardened edge cases (`CR-01` builder & CLI VFS/zlib isolation preserving Core ledger advancement in `sync_scope="all"`, `WR-01` backslash rejection & byte-exact `manifest.sii` rollback, `WR-02` `countries_patched >= 1`, receipt preservation & guarded ledger write, `WR-03` spaced Windows/POSIX/UNC paths, `local_paths` literals & `promods-*.zip` scrubbing, `WR-04` PowerShell `.ToLowerInvariant()` enum normalization, `WR-05` upfront JSON contradiction rejection & explicit `-Switch:$false` overrides) (ROADMAP SC-1 / `PY314-01` / `D-05`). | ✓ VERIFIED | Directly inspected all 6 test functions in [test_publish_promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_publish_promods_sync.py#L1752-L2318) and [test_publish_local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_publish_local_sync.py#L5135-L5396). Executed targeted pytest suite covering all 6 functions (`18 passed, 144 deselected in 44.41s`, `DONE_EXIT=0`), `0` `unittest.mock` hits, `0` ruff/basedpyright errors. |
| 3 | Unit-tests-first offline branch-gap closure adds 6 deterministic tests across `tests/test_publish_vdf.py`, `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_smoke_probe.py`, and `tests/test_validate_workshop.py` with zero `# pragma: no cover`, zero `# pragma: no branch`, zero `[tool.coverage.report].exclude_also` weakenings, and zero `src/` edits, achieving `89.91%` (`>= 87.0%` target, `+4.91pp` headroom above `--cov-fail-under=85`, `0` `CoverageWarning`) under Python `3.14` `sysmon` `--cov-branch` (ROADMAP SC-1 / `PY314-01` / `D-06`, `D-07`, `D-08`). | ✓ VERIFIED | Directly inspected `git diff 94e3a618..HEAD -- src/ pyproject.toml` (zero pragma or `exclude_also` mutations) and read all 6 added branch-gap test functions across [test_publish_vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_publish_vdf.py#L186-L321), [test_publish_promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_publish_promods_sync.py#L2321-L2455), [test_publish_local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_publish_local_sync.py#L5399-L5577), [test_publish_smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_publish_smoke_probe.py#L1826-L1868), and [test_validate_workshop.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_validate_workshop.py#L1600-L1708). All 6 executed and passed live (`140 passed` + `18 passed` targeted suites, `6,792` branches natively instrumented via `sysmon` with `0` `CoverageWarning`); Plan `18-04` full-suite run recorded `1,205 passed` at `89.91%` (`90%` display). |
| 4 | `.github/workflows/ci.yml` adds an independent parallel lightweight `compat-py312` job (`runs-on: ubuntu-latest`, `timeout-minutes: 15`, `permissions: { contents: read }`, `persist-credentials: false`, 40-char SHA-pinned `checkout` & `setup-uv`, `python-version: "3.12"`, `UV_PYTHON: "3.12"`, un-instrumented offline pytest with zero `--cov`/`--cov-branch`/`COVERAGE_CORE`, offline wheel build, and `--python 3.12` isolated external-CWD 5-command wheel smoke) while `pyproject.toml` locks `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, and `basedpyright.pythonVersion = "3.12"` (ROADMAP SC-2 / `PY314-02` / `D-03`, `D-04`). | ✓ VERIFIED | Directly inspected [ci.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/ci.yml#L84-L140) and [pyproject.toml](file:///D:/CODE/Ets2%20Mod%20V2/pyproject.toml#L10-L72). Verified `ruff check` (`All checks passed!`), `basedpyright` (`pythonVersion = "3.12"`, `0 errors, 0 warnings, 0 notes`), `test_ci_workflow_configuration` & `test_all_workflows_pin_python_3_14_and_ci_compat_py312_guard` passing, and `cpython-3.12.13` retained locally (Plans `18-04` & `18-05` empirically passed `1,205/1,205` offline tests and `5/5` wheel smoke commands on Python `3.12.13`). |
| 5 | All 3 legacy Python `< 3.12` `getattr(path, "is_junction", None)` helpers (`publish/_io.py:is_dir_junction`, `validate/workshop.py:_is_dir_junction`, `vfs/dir_archive.py:_is_dir_junction`) call `return path.is_junction()` directly as independent 1-line helpers preserving AST DAG isolation walls and monkeypatch seams, verified by True/False delegation tests and AST zero-`getattr` guard in `tests/test_publish_vdf.py` (ROADMAP SC-3 / `PY314-03` / `D-09`, `D-10`). | ✓ VERIFIED | Directly inspected [_io.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/_io.py#L17-L19), [workshop.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/validate/workshop.py#L85-L86), [dir_archive.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/vfs/dir_archive.py#L24-L25), and [test_publish_vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_publish_vdf.py#L126-L183). Verified live in `140 passed` batch (including `test_all_three_junction_helpers_delegate_directly_to_path_is_junction`, `test_zero_legacy_getattr_is_junction_fallbacks_in_src`, and `test_phase5_ast_dag_isolation_walls`). |
| 6 | `src/ets2_realism/publish/vdf.py:_MD_ITALIC_ASTERISK_RE` uses linear non-backtracking lookarounds preserving wildcard extension and filename globs (`(*.sii) and (*.sui)`, `*.scs and *.zip`, `def/country/*.sui`, `*.json`, `promods-*.zip and promods-*.scs`) while stripping standard Markdown italics (`*italic text*`, `Updated *Summer*.`, `(*note*)`, `*Summer* and *Winter*`, `*a*`, `***bold italic***`), preserving `ValueError` on empty/whitespace changenotes, line ordering, 8,000-byte budget, and idempotency, verified by `tests/test_publish_vdf.py` (ROADMAP SC-3 / `PY314-03` / `D-11`). | ✓ VERIFIED | Directly inspected [vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/vdf.py#L43-L45) and [test_publish_vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_publish_vdf.py#L31-L123). All 28 parametrized + edge/idempotency cases passed live in `140 passed` batch. *(See non-blocking Warning `WR-01` from `18-REVIEW.md` regarding hyphen-bounded `promods-*-v285.scs` globs.)* |
| 7 | Both `publish-workshop-summer` and `publish-workshop-winter` jobs in `.github/workflows/phase-a-release.yml` enforce `curl -fsSL --retry 3 --retry-delay 5 --max-time 60 -o "$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" "https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz"` verbatim matching `.github/workflows/workshop-spike.yml`, locked by job-scoped assertions in `tests/test_publish_workflow.py` (ROADMAP SC-3 / `PY314-03` / `D-12`). | ✓ VERIFIED | Directly inspected [phase-a-release.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/phase-a-release.yml#L343), [phase-a-release.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/phase-a-release.yml#L499), and [workshop-spike.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/workshop-spike.yml#L139); `tests/test_publish_workflow.py` passed live in `140 passed` batch. |
| 8 | Package version bumps atomically from `1.1.0` to `2.1.0` across `pyproject.toml`, `src/ets2_realism/__init__.py` (`PackageNotFoundError` fallback), `uv.lock` (exact 2-line unified=0 diff touching only `ets2-country-realism` self-version, zero third-party/hash/GPL mutations), and `.venv` installed `dist-info` (ROADMAP SC-4 / `PY314-04` / `D-13`). | ✓ VERIFIED | Directly inspected [pyproject.toml](file:///D:/CODE/Ets2%20Mod%20V2/pyproject.toml#L7), [__init__.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/__init__.py#L10), and [uv.lock](file:///D:/CODE/Ets2%20Mod%20V2/uv.lock#L177-L180). `git diff --unified=0 94e3a618..HEAD -- uv.lock` showed strictly `-version = "1.1.0"` / `+version = "2.1.0"`; `uv lock --check --offline` exited `0` (`Resolved 32 packages`); live runtime printed `(3, 14, 6) 2.1.0 2.1.0` and `ets2-realism 2.1.0`; `test_zero_gpl_dependencies_in_lockfile_and_metadata` passed. |
| 9 | Hardcoded `"1.1.0"` assertions in `tests/test_paths_discovery.py` and `tests/test_wheel_packaging.py` are refactored to read `[project].version` dynamically from `pyproject.toml` via `tomllib` (rejecting empty/whitespace strings and AST-verifying the `PackageNotFoundError` fallback in `src/ets2_realism/__init__.py`), leaving zero hardcoded `"1.1.0"` release literals in tests or `src/` (ROADMAP SC-4 / `PY314-04` / `D-14`). | ✓ VERIFIED | Directly inspected [test_paths_discovery.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_paths_discovery.py#L43-L119) and [test_wheel_packaging.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_wheel_packaging.py#L25-L41). `git grep -E '\b1\.1\.0\b'` returned 0 hits across `src/`, `pyproject.toml`, `uv.lock`, `USER_DOCS`, `test_paths_discovery.py`, and `test_wheel_packaging.py`; both test files passed live in `140 passed` batch. |
| 10 | All 6 `USER_DOCS` (`README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`, and audited `docs/WORKSHOP_PUBLISHING.md`) are synchronized to v2.1 (`2.1.0` wheel/CLI strings, Python `3.14` `COVERAGE_CORE=sysmon --cov-branch --cov-fail-under=85` + `branch = true` + `compat-py312`, `publish/smoke_probe.py`, `publish/promods_sync.py`, 4-edition `publish local-sync`), `tests/test_docs_sync.py` bans legacy `\b1\.1\.0\b` with adjacency checks, enforces `branch = true`, and passes `ets2-realism audit taint` (`0` violations), and standalone `ets2_country_realism-2.1.0-py3-none-any.whl` passes isolated external-CWD 5-command smoke testing (ROADMAP SC-4 / `PY314-04` / `D-15`, `D-16`). | ✓ VERIFIED | Directly inspected all 6 `USER_DOCS` and [test_docs_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_docs_sync.py#L29-L662). `tests/test_docs_sync.py`, `tests/test_license_taint_gate.py`, and `tests/test_wheel_packaging.py` (live isolated external-CWD `2.1.0` wheel smoke on Python `3.14.6`) passed in `140 passed` batch; `ets2-realism audit taint --json` returned `files_scanned: 233, ok: true, violation_count: 0`; Plan `18-05` verified dual Python `3.14.6` & `3.12.13` 5-command wheel smoke. *(See non-blocking Warning `WR-02` from `18-REVIEW.md` regarding `probe_workshop_item_updated` at `docs/ARCHITECTURE.md:216`.)* |

**Score:** 10/10 truths verified (0 present, behavior-unverified; 0 gaps; 3 end-of-phase human verification items pending)

### Decision Coverage

All 16 `18-CONTEXT.md` decisions (`D-01` through `D-16`) are verified honored (`16/16` honored, `0` not honored).

### Prohibitions Review (ADR-550 D3/D4)

All 10 `must_haves.prohibitions` across `18-01-PLAN.md`–`18-05-PLAN.md` are `verification: judgment` negative checks. Every automated guard backing them passes cleanly; per ADR-550 D4, all 10 carry a non-authoritative verifier assessment and remain **`unverified-prohibition — human review recommended`** until explicitly signed off by the maintainer:

| Plan / Req | Category | Prohibition Statement | Automated Guard / Judgment Status |
| --- | --- | --- | --- |
| `18-01` (`PY314-03`) | `architecture` | MUST NOT consolidate `is_dir_junction`/`_is_dir_junction` across `publish/`, `validate/`, and `vfs/` subpackages or weaken any AST DAG isolation wall in `tests/test_cli_scaffold.py`. | ✓ Independent 1-line helpers in all 3 subpackages; `test_phase5_ast_dag_isolation_walls` passed — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `18-01` (`PY314-03`) | `security` | MUST NOT introduce nested or catastrophic-backtracking regex quantifiers in `_MD_ITALIC_ASTERISK_RE` or remove bounded timeouts on SteamCMD `curl` downloads. | ✓ Linear `[^*\n]+?` quantifier; `--retry 3 --retry-delay 5 --max-time 60` verified in both publish jobs — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `18-02` (`PY314-01`) | `privacy` | MUST NOT weaken ProMods local-path/username/archive scrubbing or allow ProMods builder/ledger failures to abort Core ledger advancement in `sync_scope='all'`. | ✓ Zero `src/ets2_realism/publish/promods_sync.py` weakening; `CR-01`/`WR-03` tests pass — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `18-02` (`PY314-01`) | `testing` | MUST NOT introduce `unittest.mock` imports, class-based test suites, or live network/SteamCMD calls in default offline tests. | ✓ `git grep 'unittest\.mock'` returned `0` hits; all 19 new tests are offline `def test_...` — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `18-03` (`PY314-01`) | `configuration` | MUST NOT hardcode `core = 'sysmon'` in `pyproject.toml` alongside `branch = true` and MUST NOT commit a static `.python-version` file to Git. | ✓ `pyproject.toml` omits `core`; `.python-version` is `ABSENT` — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `18-03` (`PY314-02`) | `compatibility` | MUST NOT run `--cov`, `--cov-branch`, or set `COVERAGE_CORE` inside `ci.yml` `compat-py312`, and MUST NOT raise `requires-python`, `ruff.target-version`, or `basedpyright.pythonVersion` above Python `3.12`. | ✓ Directly inspected `ci.yml` & `pyproject.toml`; contract tests pass — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `18-04` (`PY314-01`) | `integrity` | MUST NOT add blanket `# pragma: no cover` annotations, weaken `[tool.coverage.report].exclude_also`, or introduce `unittest.mock` / live network calls in default offline tests. | ✓ `git diff 94e3a618..HEAD -- src/ pyproject.toml` confirms `0` pragma and `0` `exclude_also` changes; `0` `unittest.mock` — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `18-04` (`PY314-02`) | `compatibility` | MUST NOT introduce Python 3.13/3.14-only syntax or stdlib calls in new branch-gap tests that break Python `3.12` compatibility. | ✓ `ruff` (`target-version = "py312"`) & `basedpyright` (`pythonVersion = "3.12"`) `0` errors; Plan `18-04` verified all 6 new tests pass on `3.12.13` — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `18-05` (`PY314-04`) | `supply-chain` | MUST NOT pass `--upgrade` to `uv lock`, MUST NOT add, upgrade, or remove any third-party or GPL/LGPL/AGPL package in `pyproject.toml` or `uv.lock`. | ✓ `git diff --unified=0 94e3a618..HEAD -- uv.lock` shows strictly `-version = "1.1.0"` / `+version = "2.1.0"`; `uv lock --check --offline` exits `0`; GPL gate passes — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `18-05` (`PY314-04`) | `licensing` | MUST NOT introduce `CC BY-SA`, `ODbL`, `GlobalPetrolPrices`, or other license-taint tokens or leave legacy `1.1.0` version references in any of the 6 `USER_DOCS`. | ✓ `git grep -E '\b1\.1\.0\b'` returned `0` hits; `test_docs_sync.py`, `test_license_taint_gate.py`, and `ets2-realism audit taint` (`233 files, 0 violations`) pass — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `pyproject.toml` | `version = "2.1.0"`, `[tool.coverage.run]` `branch = true` (no `core`), locked `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, `basedpyright.pythonVersion = "3.12"` | ✓ VERIFIED | Lines `7`, `10`, `64`, `72`, `89-92` inspected directly; `test_pyproject_metadata_and_quality_gates` passes. |
| `src/ets2_realism/__init__.py` | `PackageNotFoundError` fallback `__version__ = "2.1.0"` | ✓ VERIFIED | Line `10` inspected directly; AST-verified in `test_version_single_sourced_from_pyproject`. |
| `uv.lock` | Single self-version bump `1.1.0 -> 2.1.0`, zero third-party/hash/GPL mutations | ✓ VERIFIED | Line `179` only in `git diff 94e3a618..HEAD`; `uv lock --check --offline` exits `0` (`32 packages`). |
| `src/ets2_realism/publish/vdf.py` | Glob-safe linear `_MD_ITALIC_ASTERISK_RE` | ✓ VERIFIED | Lines `43-45` inspected directly; 28 parametrized + edge cases pass in `tests/test_publish_vdf.py`. |
| `src/ets2_realism/publish/_io.py`, `validate/workshop.py`, `vfs/dir_archive.py` | Direct 1-line `return path.is_junction()` preserving AST DAG isolation | ✓ VERIFIED | All 3 files inspected directly; True/False & AST zero-`getattr` checks pass. |
| `.github/workflows/ci.yml` | Python `3.14` `quality` (`COVERAGE_CORE: sysmon`, `--cov-branch --cov-fail-under=85`, `--python 3.14` smoke) + parallel un-instrumented `compat-py312` | ✓ VERIFIED | Full file (`140` lines) inspected directly; SHA-pinned, UTF-8 no-BOM LF, contract tests pass. |
| `.github/workflows/phase-a-release.yml` | All 4 jobs on Python `3.14` + `UV_PYTHON: "3.14"`; both Summer & Winter SteamCMD `curl` commands with `--retry 3 --retry-delay 5 --max-time 60` | ✓ VERIFIED | Inspected directly (`lines 61-65, 274-278, 343, 430-434, 499, 586-590`); contract tests pass. |
| `.github/workflows/osm-speed-audit.yml` & `.github/workflows/workshop-spike.yml` | Uniform `python-version: "3.14"` + `UV_PYTHON: "3.14"`, zero `"3.12"` leaks | ✓ VERIFIED | Both full files inspected directly; contract tests pass. |
| `tests/test_publish_vdf.py` *(new)* | Glob/italic matrix, empty/ordering/idempotency, junction True/False, AST zero-`getattr`, VDF edge branches | ✓ VERIFIED | Full file (`321` lines) inspected directly; all tests pass live under `sysmon --cov-branch`. |
| `tests/test_publish_promods_sync.py`, `test_publish_local_sync.py`, `test_publish_smoke_probe.py`, `test_validate_workshop.py` | Phase 17 `CR-01` & `WR-01`–`WR-05` tests + Plan `18-04` branch-gap tests | ✓ VERIFIED | All newly added functions inspected directly and passed live (`18 passed in 44.41s`). |
| `tests/test_cli_scaffold.py`, `test_publish_workflow.py`, `test_paths_discovery.py`, `test_wheel_packaging.py`, `test_docs_sync.py` | Job-scoped workflow/coverage contracts, dynamic `tomllib` version checks, legacy `1.1.0` ban & v2.1 doc parity | ✓ VERIFIED | All 5 files inspected directly and passed live (`140 passed` batch). |
| `README.md`, `CONTRIBUTING.md`, `docs/ARCHITECTURE.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/WORKSHOP_PUBLISHING.md` | All 6 `USER_DOCS` synced to v2.1 (`2.1.0`, Python `3.14` `--cov-branch`, `branch = true`, `compat-py312`, `smoke_probe.py`, `promods_sync.py`) | ✓ VERIFIED | Inspected directly; zero `1.1.0` hits; `test_docs_sync.py` & `audit taint` pass (`0` violations). *(Minor doc symbol typo `WR-02` at `docs/ARCHITECTURE.md:216` logged below.)* |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `src/ets2_realism/publish/vdf.py` | `tests/test_publish_vdf.py` | `format_plain_text_changenote()` exercises `_MD_ITALIC_ASTERISK_RE` across 28+ glob/italic/edge cases | ✓ WIRED | Passed live in `140 passed` batch. |
| `publish/_io.py`, `validate/workshop.py`, `vfs/dir_archive.py` | `tests/test_publish_vdf.py` | Direct `Path.is_junction` delegation & AST zero-`getattr` scan | ✓ WIRED | Passed live in `140 passed` batch; `test_phase5_ast_dag_isolation_walls` passed. |
| `.github/workflows/phase-a-release.yml` | `tests/test_publish_workflow.py` | Job-scoped SteamCMD `curl --retry 3 --retry-delay 5 --max-time 60` & uniform `3.14` assertions | ✓ WIRED | Passed live in `140 passed` batch. |
| `pyproject.toml` & `.github/workflows/ci.yml` | `tests/test_cli_scaffold.py` | `test_pyproject_metadata_and_quality_gates()` (`branch = true`, `"core" not in cov_run`, `3.12` floor) & job-scoped `_extract_job_block()` (`quality` vs `compat-py312`) | ✓ WIRED | Passed live in `140 passed` batch. |
| `tests/test_publish_promods_sync.py` & `tests/test_publish_local_sync.py` | `publish/promods_sync.py`, `cli/publish_cmd.py`, `scripts/local_workshop_sync.ps1` | Direct `CR-01` & `WR-01`–`WR-05` regression & branch-gap coverage | ✓ WIRED | Passed live in `18 passed` targeted batch. |
| `pyproject.toml` | `src/ets2_realism/__init__.py`, `tests/test_paths_discovery.py`, `tests/test_wheel_packaging.py` | Dynamic `tomllib` `[project].version` + AST `_init_fallback_version()` + live `2.1.0` wheel smoke | ✓ WIRED | Passed live in `140 passed` batch. |
| `tests/test_docs_sync.py` | All 6 `USER_DOCS` | `_STALE_TOKEN_PATTERNS` (`legacy version 1.1.0`), `"branch = true"`, live version & v2.1 token parity | ✓ WIRED | Passed live in `140 passed` batch. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| `src/ets2_realism/__init__.py` & version tests | `__version__` / `EXPECTED_VERSION` | `pyproject.toml` `[project].version` (`tomllib`) -> `uv.lock` -> installed `.venv` `dist-info` -> `importlib.metadata.version("ets2-country-realism")` & AST fallback | Yes (`"2.1.0"` live across all 4 layers) | ✓ FLOWING |
| `tests/test_docs_sync.py` | `live_version` & `expected_wheel` | `pyproject.toml` `[project].version` (`tomllib`) -> compared dynamically against `README.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md` | Yes (`ets2_country_realism-2.1.0-py3-none-any.whl`) | ✓ FLOWING |
| `tests/test_wheel_packaging.py` | Built `.whl` & external-CWD CLI outputs | Live Hatchling `build_wheel()` -> isolated venv install -> external-CWD `ets2-realism --version` (`ets2-realism 2.1.0`) + `registry`/`package`/`validate`/`compose-local` | Yes (real wheel & 579-file summer build validated) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Local Python `3.14.6` `.venv`, `2.1.0` metadata, `3.12.13` retained, `.python-version` absent, `uv.lock` self-version-only diff | `.venv\Scripts\python.exe -u -c "..."` + `uv python list --only-installed` + `uv lock --check --offline` + `git diff --unified=0 94e3a618..HEAD -- uv.lock` | `(3, 14, 6) 2.1.0 2.1.0`; `ets2-realism 2.1.0`; `3.14.6` & `3.12.13` installed; `.python-version` `ABSENT`; `uv.lock` exact 2-line self-version diff; `Resolved 32 packages in 1ms` | ✓ PASS |
| Static lint, format, strict `py312`/`3.12` typing & clean-room taint audit | `.venv\Scripts\ruff.exe check`, `ruff format --check`, `basedpyright`, `ets2-realism audit taint --json` | `All checks passed!`; `173 files already formatted`; `0 errors, 0 warnings, 0 notes`; `files_scanned: 233, ok: true, violation_count: 0` | ✓ PASS |
| Targeted Phase 18 core suites under Python `3.14.6` `COVERAGE_CORE=sysmon --cov-branch` | `$env:COVERAGE_CORE='sysmon'; .venv\Scripts\python.exe -u -m pytest tests/test_publish_vdf.py tests/test_publish_workflow.py tests/test_cli_scaffold.py tests/test_paths_discovery.py tests/test_docs_sync.py tests/test_license_taint_gate.py tests/test_wheel_packaging.py --cov=ets2_realism --cov-branch -W error::coverage.exceptions.CoverageWarning -q --tb=short` | `140 passed in 37.93s` (`DONE_EXIT=0`, `0` `CoverageWarning`, `6,792` branches natively instrumented via `sysmon`) | ✓ PASS |
| Targeted Phase 17 review-fix (`CR-01`, `WR-01`–`WR-05`) & Plan `18-04` branch-gap tests | `.venv\Scripts\python.exe -u -m pytest --no-cov tests/test_publish_promods_sync.py tests/test_publish_local_sync.py tests/test_publish_smoke_probe.py tests/test_validate_workshop.py -k "cr01 or wr01 or wr02 or wr03 or wr04 or wr05 or edge_branches" -q --tb=short` | `18 passed, 144 deselected in 44.41s` (`DONE_EXIT=0`) | ✓ PASS |
| Anti-pattern scans (debt markers, `unittest.mock`, legacy `1.1.0` leaks) | `git grep` across all 26 modified files & `USER_DOCS` | `0` `TBD`/`FIXME`/`XXX` hits; `0` `unittest.mock` hits; `0` legacy `1.1.0` hits | ✓ PASS |

### Probe Execution

N/A — Phase 18 declares no `scripts/*/tests/probe-*.sh` shell probes.

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `PY314-01` | `18-02, 18-03, 18-04` | Primary CI `quality` job upgraded to Python `3.14` with `COVERAGE_CORE=sysmon`, `[tool.coverage.run] branch = true` (omitting hardcoded `core`), `--cov-branch --cov-fail-under=85`, Python `3.14` wheel smoke, uniform `3.14` workflow rollout, and branch-gap tests reaching `>= 87%` (`89.91%` empirical) | ? NEEDS HUMAN (automated ✓) | Truths #1, #2, #3 verified; awaiting ADR-550 D4 human sign-off on `18-02`/`18-03`/`18-04` prohibitions & live `ubuntu-latest` CI observation. |
| `PY314-02` | `18-03, 18-04` | Parallel lightweight un-instrumented `compat-py312` job in `ci.yml` + locked `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, `basedpyright.pythonVersion = "3.12"` | ? NEEDS HUMAN (automated ✓) | Truth #4 verified; awaiting ADR-550 D4 human sign-off on `18-03`/`18-04` prohibitions & live `ubuntu-latest` CI observation. |
| `PY314-03` | `18-01` | All 3 minor v2.0 advisories closed with regression tests: direct `path.is_junction()` across all 3 helpers, glob-preserving `_MD_ITALIC_ASTERISK_RE`, and bounded SteamCMD `curl` retries in `phase-a-release.yml` | ? NEEDS HUMAN (automated ✓) | Truths #5, #6, #7 verified; awaiting ADR-550 D4 human sign-off on `18-01` prohibitions & triage of `18-REVIEW.md` `WR-01`. |
| `PY314-04` | `18-05` | Atomic `2.1.0` bump across `pyproject.toml`, `__init__.py`, `uv.lock` (self-version only), dynamic `tomllib` version tests, synced `USER_DOCS` + `test_docs_sync.py`, and dual `3.14`/`3.12` wheel smoke | ? NEEDS HUMAN (automated ✓) | Truths #8, #9, #10 verified; awaiting ADR-550 D4 human sign-off on `18-05` prohibitions & triage of `18-REVIEW.md` `WR-02`. |

**Orphaned requirements in `REQUIREMENTS.md` for Phase 18:** None (`PY314-01`, `PY314-02`, `PY314-03`, `PY314-04` are all claimed across Plans `18-01`–`18-05`).

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| `src/ets2_realism/publish/vdf.py` | 44 | `_MD_ITALIC_ASTERISK_RE` omits `-` from outer lookbehind/lookahead (`18-REVIEW.md` `WR-01`) | ⚠️ Warning | Hyphen-bounded wildcard globs like `promods-*-v285.scs and promods-*-v286.scs` lose `*` (all `D-11` extension/prefix globs `(*.sii)`, `promods-*.zip` pass). |
| `docs/ARCHITECTURE.md` | 216 | Documents non-existent symbol `probe_workshop_item_updated` (`18-REVIEW.md` `WR-02`) | ⚠️ Warning | Actual public exports in `src/ets2_realism/publish/smoke_probe.py:56-58` are `query_published_file_details` and `run_post_upload_smoke_probe`. |

*(Zero blockers, zero `TBD`/`FIXME`/`XXX` debt markers, zero stub implementations, zero `unittest.mock` imports, zero license-taint violations, and zero third-party dependency mutations.)*

### Human Verification Required

All 10/10 must-have truths, 16/16 context decisions, static gates, taint audit, and targeted Python `3.14.6` `sysmon` `--cov-branch` suites are verified green. The following 3 end-of-phase human verification items remain before flipping Phase 18 to `passed`:

### 1. ADR-550 D4 Judgment-Tier Prohibitions Sign-Off (`18-01`–`18-05`)

**Test:** Review and confirm all 10 judgment-tier prohibitions listed in the **Prohibitions Review** table above (every automated backing check already passed).
**Expected:** Maintainer explicitly signs off on all 10 `verification: judgment` prohibitions (`unverified-prohibition — human review recommended`).
**Why human:** ADR-550 D4 requires explicit human resolution per `verification: judgment` prohibition; a flagged prohibition must never be silently absorbed into `passed`.

### 2. Live GitHub Actions `ubuntu-latest` CI Verification (`quality` + `compat-py312`)

**Test:** Push the Phase 18 branch / open PR to trigger `.github/workflows/ci.yml` on GitHub-hosted `ubuntu-latest` runners.
**Expected:** Both parallel jobs (`quality` on Python `3.14` with `COVERAGE_CORE=sysmon --cov-branch --cov-fail-under=85` and zero `CoverageWarning`, plus un-instrumented `compat-py312` on Python `3.12`) pass 100%, including isolated external-CWD `2.1.0` wheel smoke on both runtimes.
**Why human:** Actual `ubuntu-latest` GitHub Actions execution and Linux OS-branch coverage headroom cannot be observed locally on Windows prior to push.

### 3. Triage Open `18-REVIEW.md` Warnings (`WR-01` & `WR-02`)

**Test:** Decide whether to fix `WR-01` (add `-` to outer lookbehind/lookahead of `_MD_ITALIC_ASTERISK_RE` in `src/ets2_realism/publish/vdf.py:44` for hyphen-bounded `promods-*-v285.scs` globs) and `WR-02` (replace `probe_workshop_item_updated` with `query_published_file_details` / `run_post_upload_smoke_probe` in `docs/ARCHITECTURE.md:216`) via `/gsd-code-review 18 --fix` or explicitly defer them in `18-REVIEW-DISPOSITION.md`.
**Expected:** Clear maintainer disposition recorded before tagging `v2.1.0`.
**Why human:** Non-blocking polish warnings surfaced by deep code review; maintainer chooses fix-now vs defer.

### Gaps Summary

Zero blocking gaps remain (`10/10` observable truths verified, `16/16` context decisions honored, `0` blockers, `0` debt markers, `0` license-taint violations, `0` third-party `uv.lock` mutations). Overall status is `human_needed` strictly due to the 10 ADR-550 D4 `verification: judgment` prohibitions (`unverified-prohibition — human review recommended`), live GitHub Actions `ubuntu-latest` CI observation on push, and optional triage of the 2 non-blocking `18-REVIEW.md` warnings (`WR-01`, `WR-02`).

---

_Verified: 2026-12-29T14:58:00Z_
_Verifier: the agent (gsd-verifier)_
