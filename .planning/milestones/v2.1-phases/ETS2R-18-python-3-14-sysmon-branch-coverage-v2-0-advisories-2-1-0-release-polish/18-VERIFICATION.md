---
phase: ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish
verified: 2026-12-29T16:10:00Z
status: passed
score: 10/10 must-haves verified
covered_files:
  - ".github/workflows/ci.yml"
  - ".github/workflows/osm-speed-audit.yml"
  - ".github/workflows/phase-a-release.yml"
  - ".github/workflows/workshop-spike.yml"
  - ".planning/phases/ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish/18-REVIEW-DISPOSITION.md"
  - ".planning/phases/ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish/18-REVIEW-FIX.md"
  - ".planning/phases/ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish/18-SECURITY.md"
  - ".planning/phases/ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish/18-UAT.md"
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
  - "tests/test_vfs_archives.py"
  - "tests/test_wheel_packaging.py"
  - "uv.lock"
covered_digest: "v5:sha256:02f1298124222ba2a86876418f28724c621dcf255f02cdc8a004dd51fdce0e94"
behavior_unverified: 0
overrides_applied: 1
overrides:
  - must_have: "All 3 legacy Python < 3.12 getattr(path, 'is_junction', None) helpers (publish/_io.py:is_dir_junction, validate/workshop.py:_is_dir_junction, vfs/dir_archive.py:_is_dir_junction) call return path.is_junction() directly as independent 1-line helpers"
    reason: "Code-review fix IN-01 (commit e2f50b6) inlined the 1-line private _is_dir_junction wrappers directly to path.is_junction() / dpath.is_junction() across all 5 call sites in validate/workshop.py and vfs/dir_archive.py while preserving publish/_io.py:is_dir_junction as the active monkeypatch seam; zero getattr fallbacks, intact AST DAG isolation walls, and direct Path.is_junction True/False coverage across all 3 subpackages satisfy the exact PY314-03 intent."
    accepted_by: "maintainer (18-UAT.md)"
    accepted_at: "2026-12-29T15:39:36.825Z"
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
re_verification:
  previous_status: human_needed
  previous_score: 10/10
  gaps_closed:
    - "WR-01 (commit 55a0fcf): Added '-' to outer lookbehind/lookahead of _MD_ITALIC_ASTERISK_RE in src/ets2_realism/publish/vdf.py:47 so hyphen-bounded globs (promods-*-v285.scs, (*-summer)) stay intact while hyphen-containing italics (*--dry-run*, *-5%*, *foo-bar*) still strip cleanly."
    - "WR-02 (commit fc4abac): Replaced non-existent probe_workshop_item_updated in docs/ARCHITECTURE.md:216 with actual public exports query_published_file_details / run_post_upload_smoke_probe."
    - "IN-02 (commit e9d754f): Replaced unconditional line.replace('**', '') with linear-time _MD_BOLD_ASTERISK_RE in src/ets2_realism/publish/vdf.py:42-44,183 preserving recursive globstars (**/*.sii, def/country/**/*.sui) and arithmetic (2 ** 3 ** 4)."
    - "IN-03 (commit 45ff733): Parameterized ci.yml wheel smoke venv creation via --python \"$UV_PYTHON\" across quality (3.14) and compat-py312 (3.12) with verbatim block-parity assertions in tests/test_cli_scaffold.py and tests/test_publish_workflow.py."
    - "IN-01 (commit e2f50b6): Inlined redundant private 1-line _is_dir_junction wrappers directly to path.is_junction()/dpath.is_junction() in validate/workshop.py and vfs/dir_archive.py while preserving publish/_io.py:is_dir_junction and removing legacy raising=False monkeypatch kwargs."
    - "18-UAT.md (commit f4471d9): Maintainer completed and explicitly signed off all 3 human verification items (3/3 passed), including all 10 ADR-550 D4 judgment-tier prohibitions, CI rollout, and WR-01/WR-02/IN-01/IN-02/IN-03 resolution."
    - "18-SECURITY.md (commit 66f3015): ASVS Level 2 security verification closed 13/13 threats (threats_open: 0)."
  gaps_remaining: []
  regressions: []
---

# Phase 18: Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish Verification Report

**Phase Goal:** CI and developer tooling run fast Python `3.14` `sysmon` combined line+branch coverage across the entire v2.1 codebase while guarding Python `3.12` compatibility, closing the remaining 3 minor v2.0 advisories, and shipping an atomically synchronized `2.1.0` release with zero third-party dependency additions.
**Verified:** 2026-12-29T16:10:00Z
**Status:** passed
**Re-verification:** Yes — after `18-REVIEW-FIX.md` fixes (`55a0fcf`, `fc4abac`, `e9d754f`, `45ff733`, `e2f50b6`), `18-REVIEW-DISPOSITION.md` (`open: 0`), `18-UAT.md` (`status: complete`, `3/3 passed`), and `18-SECURITY.md` (`status: verified`, ASVS Level 2, `13/13` closed, `threats_open: 0`).

## Re-Verification Delta Summary

- **Previous status:** `human_needed` (`10/10` truths verified, `0` gaps, `2` non-blocking warnings `WR-01`/`WR-02`, `3` pending UAT items including 10 ADR-550 D4 judgment-tier prohibitions). Digest became `stale` when `18-REVIEW-FIX.md` landed 5 polish commits across 9 covered files plus `tests/test_vfs_archives.py`.
- **All 5 code-review fixes verified directly in the codebase and via live execution (`5/5` fixed, `0` open in `18-REVIEW-DISPOSITION.md`):**
  - **`WR-01` (`55a0fcf`):** [vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/vdf.py#L46-L48) adds `-` to outer lookbehind/lookahead of `_MD_ITALIC_ASTERISK_RE`; verified live (`47` tests in `tests/test_publish_vdf.py`, `2` changenote tests in `tests/test_publish_steamcmd.py`, ReDoS 25k-char timing `2.83ms`).
  - **`WR-02` (`fc4abac`):** [ARCHITECTURE.md](file:///D:/CODE/Ets2%20Mod%20V2/docs/ARCHITECTURE.md#L216) cites real public exports `` `query_published_file_details` / `run_post_upload_smoke_probe` ``; verified live (`tests/test_docs_sync.py` & `ets2-realism audit taint` passed).
  - **`IN-02` (`e9d754f`):** [vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/vdf.py#L42-L44) replaces `line.replace("**", "")` with linear `_MD_BOLD_ASTERISK_RE` (`L183`); verified live (recursive globstars `**/*.sii`, `def/country/**/*.sui`, `path\**\*.sii`, and `2 ** 3 ** 4` preserved; ReDoS 25k-char timing `4.54ms`).
  - **`IN-03` (`45ff733`):** [ci.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/ci.yml#L59) & [ci.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/ci.yml#L117) parameterize both wheel smoke venv creations via `--python "$UV_PYTHON"` using each job's `UV_PYTHON` pin (`"3.14"` / `"3.12"`), locked with verbatim block-parity checks in [test_cli_scaffold.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_cli_scaffold.py#L640-L685) and [test_publish_workflow.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_publish_workflow.py#L1110-L1135).
  - **`IN-01` (`e2f50b6`):** [workshop.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/validate/workshop.py#L85-L94) (plus `L189, L271-L272`) and [dir_archive.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/vfs/dir_archive.py#L98) inline `path.is_junction()` / `dpath.is_junction()` directly while preserving [publish/_io.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/_io.py#L17-L19) (`is_dir_junction`); [test_validate_workshop.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_validate_workshop.py#L807) and [test_vfs_archives.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_vfs_archives.py#L869) drop legacy `raising=False`; AST zero-`getattr` and AST DAG isolation walls pass live (`225 passed`, `DONE_EXIT=0`). Recorded transparently as 1 maintainer-approved override (`overrides_applied: 1`, `18-UAT.md`).
- **Prior Phases 15–17 regression check:** `15-VERIFICATION.md` (`passed`, `10/10`), `16-VERIFICATION.md` (`passed`, `12/12`), and `17-VERIFICATION.md` (`passed`, `10/10`) remain intact; zero regressions introduced (`225 passed` targeted sysmon branch batch + `2 passed` `test_publish_steamcmd.py -k changenote` + `ruff`/`basedpyright`/`audit taint`/`uv lock --check --offline` all exit `0`; orchestrator cross-phase gate also recorded `447/447` across all 14 Phase 15–18 suites).

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Local CPython `3.14` (`3.14.6`) is provisioned via `uv` and active in `.venv` with zero `.python-version` file committed (while `3.12.13` remains installed); `pyproject.toml` `[tool.coverage.run]` sets `branch = true` and omits hardcoded `core`; `.github/workflows/ci.yml` `quality` pins `python-version: "3.14"`, `UV_PYTHON: "3.14"`, `COVERAGE_CORE: sysmon`, `--cov-branch --cov-fail-under=85`, and `--python "$UV_PYTHON"` wheel smoke (`IN-03`, resolving to `3.14`); and all 4 workflows uniformly pin Python `3.14` with zero `"3.12"` leaks outside `ci.yml` `compat-py312` (ROADMAP SC-1 / `PY314-01` / `D-01`, `D-02`, `D-04`). | ✓ VERIFIED | Directly inspected [ci.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/ci.yml#L14-L82), `test_cli_scaffold.py`, and `test_publish_workflow.py`. Verified live `.venv` `(3, 14, 6)`, `.python-version` `False`, and `225 passed` under `COVERAGE_CORE=sysmon --cov=ets2_realism --cov-branch -W error::coverage.exceptions.CoverageWarning` (`0` `CoverageWarning`). |
| 2 | Dedicated 100%-offline, function-based, `basedpyright`-strict, zero-`unittest.mock` regression tests in `tests/test_publish_promods_sync.py` and `tests/test_publish_local_sync.py` lock all 6 Phase 17 `17-REVIEW-FIX.md` hardened edge cases (`CR-01`, `WR-01`–`WR-05`) (ROADMAP SC-1 / `PY314-01` / `D-05`). | ✓ VERIFIED | Regression check: both test files untouched since prior verification (`e3d5433`), `0` `unittest.mock` hits, `ruff check`/`ruff format --check`/`basedpyright` (`0` errors) verified live across full repo. |
| 3 | Unit-tests-first offline branch-gap closure adds 6 deterministic tests across `tests/test_publish_vdf.py`, `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_smoke_probe.py`, and `tests/test_validate_workshop.py` with zero `# pragma: no cover`, zero `# pragma: no branch`, zero `[tool.coverage.report].exclude_also` weakenings, achieving `89.91%` (`>= 87.0%` target, `+4.91pp` headroom above `--cov-fail-under=85`, `0` `CoverageWarning`) under Python `3.14` `sysmon` `--cov-branch` (ROADMAP SC-1 / `PY314-01` / `D-06`, `D-07`, `D-08`). | ✓ VERIFIED | Post-fix `18-REVIEW-FIX.md` removed 2 redundant 1-line defs (`18,255` statements, `6,792` branches natively instrumented via `sysmon` with `0` `CoverageWarning`) and added 19 new glob/bold/italic cases in `tests/test_publish_vdf.py`; zero pragma or `exclude_also` changes; `225 passed` live under `COVERAGE_CORE=sysmon --cov-branch -W error::coverage.exceptions.CoverageWarning`. |
| 4 | `.github/workflows/ci.yml` adds an independent parallel lightweight `compat-py312` job (`runs-on: ubuntu-latest`, `timeout-minutes: 15`, `permissions: { contents: read }`, `persist-credentials: false`, 40-char SHA-pinned `checkout` & `setup-uv`, `python-version: "3.12"`, `UV_PYTHON: "3.12"`, un-instrumented offline pytest with zero `--cov`/`--cov-branch`/`COVERAGE_CORE`, offline wheel build, and `--python "$UV_PYTHON"` isolated external-CWD 5-command wheel smoke resolving to `3.12` per `IN-03`) while `pyproject.toml` locks `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, and `basedpyright.pythonVersion = "3.12"` (ROADMAP SC-2 / `PY314-02` / `D-03`, `D-04`). | ✓ VERIFIED | Directly inspected [ci.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/ci.yml#L84-L140). Verified live: `ruff check` (`All checks passed!`), `basedpyright` (`pythonVersion = "3.12"`, `0 errors, 0 warnings, 0 notes`), and verbatim smoke-block parity + zero-cov contract tests passing in `225 passed` batch. |
| 5 | All 3 legacy Python `< 3.12` `getattr(path, "is_junction", None)` helpers (`publish/_io.py:is_dir_junction`, `validate/workshop.py:_is_dir_junction`, `vfs/dir_archive.py:_is_dir_junction`) call `return path.is_junction()` directly as independent 1-line helpers preserving AST DAG isolation walls and monkeypatch seams, verified by True/False delegation tests and AST zero-`getattr` guard in `tests/test_publish_vdf.py` (ROADMAP SC-3 / `PY314-03` / `D-09`, `D-10`). | PASSED (override) | Override: `IN-01` (commit `e2f50b6`) inlined the 1-line private `_is_dir_junction` wrappers directly to `path.is_junction()` / `dpath.is_junction()` across [workshop.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/validate/workshop.py#L85-L94) (`L86, L189, L271-L272`) and [dir_archive.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/vfs/dir_archive.py#L98) while retaining [publish/_io.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/_io.py#L17-L19) (`is_dir_junction`) — accepted by `maintainer (18-UAT.md)` on `2026-12-29T15:39:36.825Z`. Verified live in `225 passed` batch: `test_publish_io_is_dir_junction_delegates_directly_to_path_is_junction`, `test_zero_legacy_getattr_is_junction_fallbacks_in_src`, `test_phase5_ast_dag_isolation_walls`, `test_validate_workshop.py:807`, and `test_vfs_archives.py:869` all pass. |
| 6 | `src/ets2_realism/publish/vdf.py` uses linear non-backtracking `_MD_ITALIC_ASTERISK_RE` and `_MD_BOLD_ASTERISK_RE` (`WR-01` + `IN-02`) preserving extension, hyphen-bounded, and recursive globstar globs (`(*.sii) and (*.sui)`, `*.scs and *.zip`, `def/country/*.sui`, `*.json`, `promods-*.zip`, `promods-*-v285.scs`, `(*-summer)`, `**/*.sii`, `def/country/**/*.sui`, `2 ** 3 ** 4`) while stripping standard Markdown italics and bold (`*italic*`, `Updated *Summer*.`, `(*note*)`, `*--dry-run*`, `*-5%*`, `*foo-bar*`, `**bold**`, `***bold italic***`), preserving `ValueError` on empty/whitespace changenotes, line ordering, 8,000-byte budget, and idempotency, verified by `tests/test_publish_vdf.py` (ROADMAP SC-3 / `PY314-03` / `D-11`). | ✓ VERIFIED | Directly inspected [vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/vdf.py#L42-L48) and `L183`. Verified live: `47` tests in `tests/test_publish_vdf.py` + `2` changenote tests in `tests/test_publish_steamcmd.py` passed; 25,000-char ReDoS check ran in `4.54ms` (bold) and `2.83ms` (italic). |
| 7 | Both `publish-workshop-summer` and `publish-workshop-winter` jobs in `.github/workflows/phase-a-release.yml` enforce `curl -fsSL --retry 3 --retry-delay 5 --max-time 60 -o "$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" "https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz"` verbatim matching `.github/workflows/workshop-spike.yml`, locked by job-scoped assertions in `tests/test_publish_workflow.py` (ROADMAP SC-3 / `PY314-03` / `D-12`). | ✓ VERIFIED | Regression check: `.github/workflows/phase-a-release.yml` untouched since prior pass; `tests/test_publish_workflow.py` passed live in `225 passed` batch. |
| 8 | Package version bumps atomically from `1.1.0` to `2.1.0` across `pyproject.toml`, `src/ets2_realism/__init__.py` (`PackageNotFoundError` fallback), `uv.lock` (exact 2-line unified=0 diff touching only `ets2-country-realism` self-version, zero third-party/hash/GPL mutations), and `.venv` installed `dist-info` (ROADMAP SC-4 / `PY314-04` / `D-13`). | ✓ VERIFIED | Verified live: `git diff --unified=0 94e3a618..HEAD -- uv.lock` strictly `-version = "1.1.0"` / `+version = "2.1.0"`; `uv lock --check --offline` exited `0` (`Resolved 32 packages in 1ms`); live runtime `PY: (3, 14, 6) VER: 2.1.0 2.1.0`; GPL gate passed in `225 passed` batch. |
| 9 | Hardcoded `"1.1.0"` assertions in `tests/test_paths_discovery.py` and `tests/test_wheel_packaging.py` are refactored to read `[project].version` dynamically from `pyproject.toml` via `tomllib` (rejecting empty/whitespace strings and AST-verifying the `PackageNotFoundError` fallback in `src/ets2_realism/__init__.py`), leaving zero hardcoded `"1.1.0"` release literals in tests or `src/` (ROADMAP SC-4 / `PY314-04` / `D-14`). | ✓ VERIFIED | Directly inspected [test_wheel_packaging.py](file:///D:/CODE/Ets2%20Mod%20V2/tests/test_wheel_packaging.py#L27-L41); `git grep -E '\b1\.1\.0\b'` returned `0` hits across `pyproject.toml`, `uv.lock`, `src/`, all 6 `USER_DOCS`, `test_paths_discovery.py`, and `test_wheel_packaging.py`; both test suites passed live in `225 passed` batch. |
| 10 | All 6 `USER_DOCS` (`README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`, and audited `docs/WORKSHOP_PUBLISHING.md`) are synchronized to v2.1 (`2.1.0` wheel/CLI strings, Python `3.14` `COVERAGE_CORE=sysmon --cov-branch --cov-fail-under=85` + `branch = true` + `compat-py312`, `publish/smoke_probe.py` real exports `query_published_file_details` / `run_post_upload_smoke_probe` per `WR-02`, `publish/promods_sync.py`, 4-edition `publish local-sync`), `tests/test_docs_sync.py` bans legacy `\b1\.1\.0\b` with adjacency checks, enforces `branch = true`, and passes `ets2-realism audit taint` (`0` violations), and standalone `ets2_country_realism-2.1.0-py3-none-any.whl` passes isolated external-CWD 5-command smoke testing (ROADMAP SC-4 / `PY314-04` / `D-15`, `D-16`). | ✓ VERIFIED | Directly inspected [ARCHITECTURE.md](file:///D:/CODE/Ets2%20Mod%20V2/docs/ARCHITECTURE.md#L216) (`WR-02` fixed). Verified live: `tests/test_docs_sync.py`, `tests/test_license_taint_gate.py`, and `tests/test_wheel_packaging.py` passed in `225 passed` batch; `ets2-realism audit taint --json` returned `files_scanned: 233, ok: true, violation_count: 0`. |

**Score:** 10/10 truths verified (9 `✓ VERIFIED` + 1 `PASSED (override)` for maintainer-approved `IN-01`; 0 present, behavior-unverified; 0 gaps; 0 open human verification items)

### Decision Coverage

All 16 `18-CONTEXT.md` decisions (`D-01` through `D-16`) are verified honored (`16/16` honored, `0` not honored; `IN-01` wrapper inlining refinement of `D-09` and `IN-03` `$UV_PYTHON` parameterization refinement of `D-04` both preserve 100% of original intent and were explicitly approved by the maintainer in `18-UAT.md`).

### Prohibitions Review (ADR-550 D3/D4)

All 10 `must_haves.prohibitions` (`verification: judgment`) across `18-01-PLAN.md`–`18-05-PLAN.md` were **explicitly signed off by the maintainer** in [18-UAT.md](file:///D:/CODE/Ets2%20Mod%20V2/.planning/phases/ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish/18-UAT.md#L12-L16) (`status: complete`, `2026-12-29T15:39:36.825Z`, after all 5 `18-REVIEW-FIX.md` commits landed), and every backing automated guard was re-verified green post-fix:

| Plan / Req | Category | Prohibition Statement | Post-Fix Automated Guard & Maintainer Resolution |
| --- | --- | --- | --- |
| `18-01` (`PY314-03`) | `architecture` | MUST NOT consolidate `is_dir_junction`/`_is_dir_junction` across `publish/`, `validate/`, and `vfs/` subpackages or weaken any AST DAG isolation wall in `tests/test_cli_scaffold.py`. | ✓ Zero cross-subpackage consolidation (`validate/` and `vfs/` call stdlib `path.is_junction()` directly; `publish/_io.py:is_dir_junction` isolated); `test_phase5_ast_dag_isolation_walls` passed live — **Signed off in `18-UAT.md`**. |
| `18-01` (`PY314-03`) | `security` | MUST NOT introduce nested or catastrophic-backtracking regex quantifiers in `_MD_ITALIC_ASTERISK_RE` or remove bounded timeouts on SteamCMD `curl` downloads. | ✓ Linear `_MD_ITALIC_ASTERISK_RE` (`2.83ms` on 25k chars) & `_MD_BOLD_ASTERISK_RE` (`4.54ms` on 25k chars); bounded SteamCMD `curl` retries verified in `tests/test_publish_workflow.py` — **Signed off in `18-UAT.md`**. |
| `18-02` (`PY314-01`) | `privacy` | MUST NOT weaken ProMods local-path/username/archive scrubbing or allow ProMods builder/ledger failures to abort Core ledger advancement in `sync_scope='all'`. | ✓ `publish/promods_sync.py` untouched since prior pass; `CR-01`/`WR-03` tests intact — **Signed off in `18-UAT.md`**. |
| `18-02` (`PY314-01`) | `testing` | MUST NOT introduce `unittest.mock` imports, class-based test suites, or live network/SteamCMD calls in default offline tests. | ✓ `git grep 'unittest\.mock'` exited `1` (`0` hits) across all 11 touched test suites — **Signed off in `18-UAT.md`**. |
| `18-03` (`PY314-01`) | `configuration` | MUST NOT hardcode `core = 'sysmon'` in `pyproject.toml` alongside `branch = true` and MUST NOT commit a static `.python-version` file to Git. | ✓ `pyproject.toml` omits `core`; `.python-version` `False`; `test_pyproject_metadata_and_quality_gates` passed live — **Signed off in `18-UAT.md`**. |
| `18-03` (`PY314-02`) | `compatibility` | MUST NOT run `--cov`, `--cov-branch`, or set `COVERAGE_CORE` inside `ci.yml` `compat-py312`, and MUST NOT raise `requires-python`, `ruff.target-version`, or `basedpyright.pythonVersion` above Python `3.12`. | ✓ Directly inspected `ci.yml` (`compat-py312` un-instrumented); `ruff`/`basedpyright`/`test_ci_workflow_configuration` passed live — **Signed off in `18-UAT.md`**. |
| `18-04` (`PY314-01`) | `integrity` | MUST NOT add blanket `# pragma: no cover` annotations, weaken `[tool.coverage.report].exclude_also`, or introduce `unittest.mock` / live network calls in default offline tests. | ✓ `0` pragmas, `0` `exclude_also` mutations, `0` `unittest.mock` hits — **Signed off in `18-UAT.md`**. |
| `18-04` (`PY314-02`) | `compatibility` | MUST NOT introduce Python 3.13/3.14-only syntax or stdlib calls in new branch-gap tests that break Python `3.12` compatibility. | ✓ `ruff` (`py312`) & `basedpyright` (`3.12`) `0` errors across all 173 Python files — **Signed off in `18-UAT.md`**. |
| `18-05` (`PY314-04`) | `supply-chain` | MUST NOT pass `--upgrade` to `uv lock`, MUST NOT add, upgrade, or remove any third-party or GPL/LGPL/AGPL package in `pyproject.toml` or `uv.lock`. | ✓ `uv.lock` diff strictly 2-line self-version (`1.1.0 -> 2.1.0`); `uv lock --check --offline` exited `0`; GPL gate passed live — **Signed off in `18-UAT.md`**. |
| `18-05` (`PY314-04`) | `licensing` | MUST NOT introduce `CC BY-SA`, `ODbL`, `GlobalPetrolPrices`, or other license-taint tokens or leave legacy `1.1.0` version references in any of the 6 `USER_DOCS`. | ✓ `0` legacy `1.1.0` hits; `test_docs_sync.py`, `test_license_taint_gate.py`, and `ets2-realism audit taint` (`233 files, 0 violations`) passed live — **Signed off in `18-UAT.md`**. |

### Advisory (New Scope, Unevidenced)

None — re-verification scanned all modified files with zero new-scope unevidenced findings.

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `pyproject.toml` | `version = "2.1.0"`, `[tool.coverage.run]` `branch = true` (no `core`), locked `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, `basedpyright.pythonVersion = "3.12"` | ✓ VERIFIED | Untouched since prior pass; `test_pyproject_metadata_and_quality_gates` passes live. |
| `src/ets2_realism/__init__.py` | `PackageNotFoundError` fallback `__version__ = "2.1.0"` | ✓ VERIFIED | Untouched since prior pass; AST-verified in `test_version_single_sourced_from_pyproject`. |
| `uv.lock` | Single self-version bump `1.1.0 -> 2.1.0`, zero third-party/hash/GPL mutations | ✓ VERIFIED | `git diff --unified=0 94e3a618..HEAD -- uv.lock` strictly line `179`; `uv lock --check --offline` exits `0`. |
| `src/ets2_realism/publish/vdf.py` | Glob-safe linear `_MD_ITALIC_ASTERISK_RE` (`WR-01`) & `_MD_BOLD_ASTERISK_RE` (`IN-02`) | ✓ VERIFIED | Inspected directly (`L42-L48, L183`); `47` tests in `tests/test_publish_vdf.py` + `2` in `tests/test_publish_steamcmd.py` pass; ReDoS `<= 4.54ms` on 25k chars. |
| `src/ets2_realism/publish/_io.py`, `validate/workshop.py`, `vfs/dir_archive.py` | Direct `path.is_junction()` across all 3 subpackages preserving AST DAG isolation (`publish/_io.py:is_dir_junction` retained; `validate/` and `vfs/` inlined per `IN-01`) | PASSED (override) | Inspected directly; zero `getattr` fallbacks, AST DAG isolation walls intact, all 3 subpackage junction test suites pass live (`225 passed`). |
| `.github/workflows/ci.yml` | Python `3.14` `quality` (`COVERAGE_CORE: sysmon`, `--cov-branch --cov-fail-under=85`) + parallel un-instrumented `compat-py312`, both parameterized with `--python "$UV_PYTHON"` (`IN-03`) | ✓ VERIFIED | Full file (`140` lines) inspected directly; SHA-pinned, verbatim smoke-block parity passes live. |
| `.github/workflows/phase-a-release.yml`, `osm-speed-audit.yml`, `workshop-spike.yml` | Uniform `python-version: "3.14"` + `UV_PYTHON: "3.14"`, bounded SteamCMD `curl` retries on Summer & Winter | ✓ VERIFIED | Untouched since prior pass; `tests/test_publish_workflow.py` passes live. |
| `tests/test_publish_vdf.py` | Glob/globstar/italic/bold matrix (`WR-01`/`IN-02`), empty/ordering/idempotency, `publish._io.is_dir_junction` True/False, AST zero-`getattr`, VDF edge branches | ✓ VERIFIED | Passed live in `225 passed` batch under `sysmon --cov-branch`. |
| `tests/test_validate_workshop.py`, `tests/test_vfs_archives.py` | Direct `Path.is_junction` monkeypatches without legacy `raising=False` (`IN-01`) + branch-gap tests | ✓ VERIFIED | Passed live in `225 passed` batch under `sysmon --cov-branch`. |
| `tests/test_cli_scaffold.py`, `tests/test_publish_workflow.py`, `tests/test_paths_discovery.py`, `tests/test_wheel_packaging.py`, `tests/test_docs_sync.py` | Parameterized `--python "$UV_PYTHON"` smoke parity (`IN-03`), dynamic `tomllib` version checks, legacy `1.1.0` ban & v2.1 doc parity | ✓ VERIFIED | All 5 files passed live in `225 passed` batch. |
| `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_smoke_probe.py` | Phase 17 `CR-01` & `WR-01`–`WR-05` tests + Plan `18-04` branch-gap tests | ✓ VERIFIED | Untouched since prior pass; `ruff`/`basedpyright` `0` errors; `0` `unittest.mock`; `447/447` cross-phase gate green. |
| `README.md`, `CONTRIBUTING.md`, `docs/ARCHITECTURE.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/WORKSHOP_PUBLISHING.md` | All 6 `USER_DOCS` synced to v2.1 (`WR-02` fixed at `docs/ARCHITECTURE.md:216`) | ✓ VERIFIED | Inspected directly; `0` `1.1.0` hits; `test_docs_sync.py` & `audit taint` (`233 files, 0 violations`) pass live. |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `src/ets2_realism/publish/vdf.py` | `tests/test_publish_vdf.py`, `tests/test_publish_steamcmd.py` | `format_plain_text_changenote()` exercises `_MD_BOLD_ASTERISK_RE` (`IN-02`) and `_MD_ITALIC_ASTERISK_RE` (`WR-01`) across 47+ cases | ✓ WIRED | Passed live (`225 passed` + `2 passed`). |
| `publish/_io.py`, `validate/workshop.py`, `vfs/dir_archive.py` | `tests/test_publish_vdf.py`, `tests/test_validate_workshop.py`, `tests/test_vfs_archives.py` | Direct `Path.is_junction` delegation/inlining (`IN-01`) + AST zero-`getattr` & AST DAG isolation checks | ✓ WIRED | Passed live in `225 passed` batch. |
| `.github/workflows/phase-a-release.yml` | `tests/test_publish_workflow.py` | Job-scoped SteamCMD `curl --retry 3 --retry-delay 5 --max-time 60` & uniform `3.14` assertions | ✓ WIRED | Passed live in `225 passed` batch. |
| `pyproject.toml` & `.github/workflows/ci.yml` | `tests/test_cli_scaffold.py`, `tests/test_publish_workflow.py` | `branch = true` / omitted `core` / `3.12` floor + job-scoped `quality` vs `compat-py312` + `--python "$UV_PYTHON"` verbatim smoke parity (`IN-03`) | ✓ WIRED | Passed live in `225 passed` batch. |
| `tests/test_publish_promods_sync.py` & `tests/test_publish_local_sync.py` | `publish/promods_sync.py`, `cli/publish_cmd.py`, `scripts/local_workshop_sync.ps1` | Direct `CR-01` & `WR-01`–`WR-05` regression & branch-gap coverage | ✓ WIRED | Untouched since prior pass; verified clean in `ruff`/`basedpyright` & cross-phase gate. |
| `tests/test_paths_discovery.py`, `tests/test_wheel_packaging.py` | `pyproject.toml`, `src/ets2_realism/__init__.py` | Dynamic `tomllib` `[project].version` + AST `_init_fallback_version()` + live `2.1.0` wheel smoke | ✓ WIRED | Passed live in `225 passed` batch. |
| `tests/test_docs_sync.py` | All 6 `USER_DOCS` | `_STALE_TOKEN_PATTERNS` (`legacy version 1.1.0`), `"branch = true"`, live version & v2.1 token parity (with `WR-02` fixed in `docs/ARCHITECTURE.md:216`) | ✓ WIRED | Passed live in `225 passed` batch. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| `src/ets2_realism/__init__.py` & version tests | `__version__` / `EXPECTED_VERSION` | `pyproject.toml` `[project].version` (`tomllib`) -> `uv.lock` -> installed `.venv` `dist-info` -> `importlib.metadata.version("ets2-country-realism")` & AST fallback | Yes (`"2.1.0"` live across all 4 layers) | ✓ FLOWING |
| `tests/test_docs_sync.py` | `live_version` & `expected_wheel` | `pyproject.toml` `[project].version` (`tomllib`) -> compared dynamically against `USER_DOCS` | Yes (`ets2_country_realism-2.1.0-py3-none-any.whl`) | ✓ FLOWING |
| `tests/test_wheel_packaging.py` | Built `.whl` & external-CWD CLI outputs | Live Hatchling `build_wheel()` -> isolated venv install -> external-CWD `ets2-realism --version` (`ets2-realism 2.1.0`) + `registry`/`package`/`validate`/`compose-local` | Yes (real `2.1.0` wheel validated live) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Static lint, format, strict `py312`/`3.12` typing, clean-room taint audit & lockfile check | `.venv\Scripts\ruff.exe check`, `ruff format --check`, `basedpyright`, `ets2-realism audit taint --json`, `uv lock --check --offline` | `All checks passed!` (`0`); `173 files already formatted` (`0`); `0 errors, 0 warnings, 0 notes` (`0`); `files_scanned: 233, ok: true, violation_count: 0` (`0`); `Resolved 32 packages in 1ms` (`0`) | ✓ PASS |
| Runtime `3.14.6` / `2.1.0`, `.python-version` absent, `uv.lock` diff, ReDoS linear timing (`WR-01`/`IN-02`) | `.venv\Scripts\python.exe -u -c "..."` + `git diff --unified=0 94e3a618..HEAD -- uv.lock` + `git status --short` | `PY: (3, 14, 6) VER: 2.1.0 2.1.0`; `PYVER_FILE: False`; `REDOS_MS: bold=4.54 italic=2.83`; `uv.lock` exact 2-line self-version diff; clean working tree | ✓ PASS |
| Targeted Phase 18 + all `18-REVIEW-FIX.md`-modified test suites under Python `3.14.6` `COVERAGE_CORE=sysmon --cov-branch` | `$env:COVERAGE_CORE='sysmon'; .venv\Scripts\python.exe -u -m pytest tests/test_publish_vdf.py tests/test_publish_workflow.py tests/test_cli_scaffold.py tests/test_validate_workshop.py tests/test_vfs_archives.py tests/test_docs_sync.py tests/test_paths_discovery.py tests/test_license_taint_gate.py tests/test_wheel_packaging.py --cov=ets2_realism --cov-branch -W error::coverage.exceptions.CoverageWarning -q --tb=short` | `225 passed, 1 warning in 116.42s` (`DONE_EXIT=0`; `0` `CoverageWarning`; `6,792` branches natively instrumented via `sysmon`; 1 pre-existing stdlib `zipfile` duplicate-name warning in `test_validate_workshop.py`) | ✓ PASS |
| Existing `test_publish_steamcmd.py` changenote compatibility after `WR-01`/`IN-02` | `.venv\Scripts\python.exe -u -m pytest --no-cov tests/test_publish_steamcmd.py -k "changenote" -q --tb=short` | `2 passed, 103 deselected in 0.05s` (`STEAMCMD_CN_EXIT=0`) | ✓ PASS |
| Anti-pattern scans (debt markers `TBD`/`FIXME`/`XXX`, `unittest.mock`, legacy `1.1.0`) | `git grep` across all post-fix modified files, test suites & `USER_DOCS` | `DEBT_EXIT=1` (`0` hits); `MOCK_EXIT=1` (`0` hits); `VER110_EXIT=1` (`0` hits) | ✓ PASS |

### Probe Execution

N/A — Phase 18 declares no `scripts/*/tests/probe-*.sh` shell probes.

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `PY314-01` | `18-02, 18-03, 18-04` | Primary CI `quality` job upgraded to Python `3.14` with `COVERAGE_CORE=sysmon`, `[tool.coverage.run] branch = true` (omitting hardcoded `core`), `--cov-branch --cov-fail-under=85`, Python `3.14` wheel smoke (`--python "$UV_PYTHON"`), uniform `3.14` workflow rollout, and branch-gap tests reaching `>= 87%` (`89.91%` empirical) | ✓ SATISFIED | Truths #1, #2, #3 verified; `IN-03` verified; `18-UAT.md` `3/3` signed off; `18-SECURITY.md` `13/13` closed. |
| `PY314-02` | `18-03, 18-04` | Parallel lightweight un-instrumented `compat-py312` job in `ci.yml` + locked `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, `basedpyright.pythonVersion = "3.12"` | ✓ SATISFIED | Truth #4 verified; `IN-03` verified; `18-UAT.md` signed off; `basedpyright`/`ruff` `py312` `0` errors. |
| `PY314-03` | `18-01` | All 3 minor v2.0 advisories closed with regression tests: direct `path.is_junction()` across all 3 subpackages (`IN-01` inlining approved), glob- & globstar-preserving `_MD_ITALIC_ASTERISK_RE`/`_MD_BOLD_ASTERISK_RE` (`WR-01`/`IN-02`), and bounded SteamCMD `curl` retries in `phase-a-release.yml` | ✓ SATISFIED | Truths #5 (`PASSED (override)`), #6, #7 verified; `WR-01`, `IN-01`, `IN-02` verified live; `18-UAT.md` signed off. |
| `PY314-04` | `18-05` | Atomic `2.1.0` bump across `pyproject.toml`, `__init__.py`, `uv.lock` (self-version only), dynamic `tomllib` version tests, synced `USER_DOCS` (`WR-02` fixed) + `test_docs_sync.py`, and dual `3.14`/`3.12` wheel smoke | ✓ SATISFIED | Truths #8, #9, #10 verified; `WR-02` verified live; `18-UAT.md` signed off; `0` taint violations. |

**Orphaned requirements in `REQUIREMENTS.md` for Phase 18:** None (`PY314-01`, `PY314-02`, `PY314-03`, `PY314-04` are all claimed and satisfied).

### Anti-Patterns Found

None — `0` blockers, `0` warnings (`WR-01` and `WR-02` both fixed and verified), `0` `TBD`/`FIXME`/`XXX` debt markers, `0` stub implementations, `0` `unittest.mock` imports, `0` license-taint violations, and `0` third-party `uv.lock` mutations.

### Human Verification Required

None — all 3 end-of-phase human verification items (all 10 ADR-550 D4 judgment-tier prohibitions, CI rollout sign-off, and `WR-01`/`WR-02`/`IN-01`/`IN-02`/`IN-03` resolution) were completed and explicitly approved by the maintainer in [18-UAT.md](file:///D:/CODE/Ets2%20Mod%20V2/.planning/phases/ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish/18-UAT.md) (`status: complete`, `3/3 passed`, `2026-12-29T15:39:36.825Z`).

### Gaps Summary

Zero gaps remain. All `10/10` must-have truths (`9` `✓ VERIFIED`, `1` `PASSED (override)` for maintainer-approved `IN-01`), `16/16` context decisions, `4/4` phase requirements (`PY314-01`–`PY314-04`), `5/5` code-review fixes (`WR-01`, `WR-02`, `IN-01`, `IN-02`, `IN-03`), `13/13` ASVS Level 2 security threats (`threats_open: 0`), and `3/3` human UAT items (`10/10` ADR-550 D4 prohibitions signed off) are verified complete. Phase 18 goal achieved and ready for milestone completion.

---

_Verified: 2026-12-29T16:10:00Z_
_Verifier: the agent (gsd-verifier)_
