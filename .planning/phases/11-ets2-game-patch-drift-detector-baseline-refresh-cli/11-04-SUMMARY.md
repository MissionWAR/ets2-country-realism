---
phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli
plan: 04
subsystem: baseline-refresh
tags: [baseline-refresh, atomic-staging, os-replace, pydantic-v2, clean-room, path-guards, tdd]

# Dependency graph
requires:
  - phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli
    provides: "DlcArchiveProbe, probe_dlc_archives(), assert_safe_baseline_out_dir(), write_baseline_bundle(), verify_baseline_bundle() from Plan 11-01; load_baseline_bundle(), diff_baseline_bundles(), BaselineDiffReport from Plan 11-03"
provides:
  - "Guarded Windows-safe sibling-staged atomic refresh engine (PAYLOAD_FILENAMES, STAGING_DIR_PREFIX, RefreshStatus, frozen BaselineRefreshResult, resolve_refresh_out_dir, refresh_baseline_bundle) in src/ets2_realism/baseline/refresh.py"
  - "Transactional pre-commit verify_build_fn callback hook preserving zero upward AST DAG imports in baseline/"
  - "Clean idempotent noop handling, fresh nested explicit directory bootstrap, dry-run staging in system temp, manifest.json-last per-file os.replace() commit, pre/post-commit SHA-256 verification, and unconditional finally: cleanup"
  - "Unified 37-symbol RUF022-sorted public barrel facade in src/ets2_realism/baseline/__init__.py covering models.py, extractor.py, diff.py, and refresh.py"
affects:
  - 11-05-cli-baseline-cmd

# Measured execution actuals (#2632, #3968)
actuals:
  tokens: 8037
  tasks: 2
  commits: 4
commits: 4
plan_head_before: 6db5ac1e5c0536ff1f867b72b0fe1819b261a2c8
plan_head_after: 8fbf31e0d9f78943c2400b3885eca0097bc4bad7

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Sibling temp directory staging (tempfile.mkdtemp(dir=target.parent, prefix='.ets2r-baseline-stage-')) + per-file os.replace() swapping 4 payload JSONs first and manifest.json last for Windows-safe atomic refresh"
    - "DAG-clean transactional pre-commit build verification via Callable[[Path], None] callback injected from top-of-DAG CLI callers"
    - "Fail-fast default target resolution strictly via find_repo_root() / DEFAULT_BASELINE_REL + assert_safe_baseline_out_dir() before opening any game archive"
    - "Strict frozen Pydantic v2 BaselineRefreshResult DTO (ConfigDict(strict=True, frozen=True, extra='forbid')) with Literal RefreshStatus and zero print()/logging/Enum"

key-files:
  created:
    - src/ets2_realism/baseline/refresh.py
  modified:
    - src/ets2_realism/baseline/__init__.py
    - tests/test_baseline_diff_refresh.py

key-decisions:
  - "Omitted raw_cache_dir entirely from refresh_baseline_bundle() so refresh stays strictly clean-room JSON only (D-10, T-11-10)."
  - "Resolved staging_parent=None (system temp outside target.parent) when dry_run=True with verify_build_fn supplied, and avoided creating any directory at all when dry_run=True without verify_build_fn."
  - "Exported all 37 public symbols from models.py, extractor.py, diff.py, and refresh.py in RUF022-sorted __all__ order inside src/ets2_realism/baseline/__init__.py with zero upward AST imports."

patterns-established:
  - "Bottom-of-DAG atomic multi-file refresh state machine (noop | dry_run | updated | bootstrapped) ready for direct CLI orchestration in Plan 11-05"
  - "candidate_bundle + dlc_probes optional fast-path parameters on refresh_baseline_bundle() avoiding duplicate archive extraction when the CLI has already extracted/probed"

requirements-completed:
  - PATCH-03

coverage:
  - id: D1
    description: "resolve_refresh_out_dir() resolves omitted out_dir exclusively via find_repo_root() / DEFAULT_BASELINE_REL, fails fast outside an ets2-country-realism checkout, rejects non-directory targets, and enforces assert_safe_baseline_out_dir() before opening any game archive"
    requirement: PATCH-03
    verification:
      - kind: unit
        ref: "tests/test_baseline_diff_refresh.py#test_resolve_refresh_out_dir_default_checkout_outside_fail_fast_and_safe_guards"
        status: pass
      - kind: unit
        ref: "tests/test_baseline_diff_refresh.py#test_refresh_baseline_bundle_fresh_explicit_bootstrap"
        status: pass
    human_judgment: false
  - id: D2
    description: "refresh_baseline_bundle() updates existing baselines in place even with BREAKING drift (1.62 -> 1.63 + Ireland DLC), handles idempotent noop without rewriting files (still invoking verify_build_fn when supplied), and supports fresh nested explicit directory bootstrap"
    requirement: PATCH-03
    verification:
      - kind: integration
        ref: "tests/test_baseline_diff_refresh.py#test_refresh_baseline_bundle_end_to_end_update_and_idempotent_noop"
        status: pass
      - kind: integration
        ref: "tests/test_baseline_diff_refresh.py#test_refresh_baseline_bundle_fresh_explicit_bootstrap"
        status: pass
    human_judgment: false
  - id: D3
    description: "Windows-safe sibling staging runs pre-commit verify_baseline_bundle() and transactional verify_build_fn(staging_dir) before touching target, supports dry_run with system-temp staging, swaps the 4 payload JSONs first and manifest.json last via per-file os.replace(), runs post-commit verify_baseline_bundle(), and unconditionally removes staging_dir in finally:"
    requirement: PATCH-03
    verification:
      - kind: unit
        ref: "tests/test_baseline_diff_refresh.py#test_refresh_baseline_bundle_dry_run_and_transactional_verify_build_callback"
        status: pass
      - kind: unit
        ref: "tests/test_baseline_diff_refresh.py#test_refresh_baseline_bundle_commit_order_manifest_last_and_cleanup_on_mid_commit_error"
        status: pass
      - kind: unit
        ref: "tests/test_baseline_diff_refresh.py#test_refresh_baseline_bundle_rejects_pre_and_post_commit_verification_errors"
        status: pass
    human_judgment: false
  - id: D4
    description: "src/ets2_realism/baseline/__init__.py re-exports all 37 public symbols across models.py, extractor.py, diff.py, and refresh.py in RUF022-sorted __all__ order with zero upward AST imports, zero print()/logging/Enum calls, and candidate_bundle/dlc_probes fast-path support"
    requirement: PATCH-03
    verification:
      - kind: unit
        ref: "tests/test_baseline_diff_refresh.py#test_baseline_package_public_barrel_exports_and_zero_upward_imports"
        status: pass
    human_judgment: false

# Metrics
duration: 6min
completed: 2026-12-13
status: complete
---

# Phase 11 Plan 04: Guarded Sibling-Staged Atomic Baseline Refresh & Public Barrel Exports Summary

**Guarded Windows-safe sibling-staged atomic baseline refresh engine (`resolve_refresh_out_dir()`, `refresh_baseline_bundle()`, `BaselineRefreshResult`, transactional `verify_build_fn` callback, `manifest.json`-last `os.replace()` commit, `100%` line coverage) and `37`-symbol `RUF022`-sorted public `ets2_realism.baseline` barrel facade.**

## Performance

- **Duration:** 6 min
- **Started:** 2026-12-13T15:38:42Z
- **Completed:** 2026-12-13T15:44:47Z
- **Tasks:** 2 (1 tracer TDD + 1 auto TDD)
- **Files modified:** 3 (`src/ets2_realism/baseline/refresh.py`, `src/ets2_realism/baseline/__init__.py`, `tests/test_baseline_diff_refresh.py`)

## Accomplishments

- Implemented `src/ets2_realism/baseline/refresh.py` (`200` lines, `100%` line coverage: `84/84` statements) with `PAYLOAD_FILENAMES`, `STAGING_DIR_PREFIX`, `RefreshStatus`, strict frozen Pydantic v2 `BaselineRefreshResult` (`major_minor_changed` property), `resolve_refresh_out_dir()`, and `refresh_baseline_bundle()` strictly at the bottom of the AST DAG with zero upward imports and zero `print()`/`logging`/`enum.Enum` usage.
- Enforced safe target resolution exclusively via `find_repo_root() / DEFAULT_BASELINE_REL` (failing fast outside an `ets2-country-realism` checkout), non-directory rejection, and `assert_safe_baseline_out_dir()` validation before opening any game archive (`T-11-08`), while omitting `raw_cache_dir` entirely (`T-11-10`).
- Implemented the Windows-safe sibling staging commit protocol (`tempfile.mkdtemp(dir=target.parent, prefix=".ets2r-baseline-stage-")`), pre-commit `verify_baseline_bundle()` and optional transactional `verify_build_fn(staging_dir)` before touching `target`, per-file `os.replace()` committing `countries.json`, `speed_limits.json`, `fuel_boards.json`, `locales.json` first and `manifest.json` strictly last, post-commit `verify_baseline_bundle()`, clean idempotent `noop` without file rewrites, fresh nested bootstrap, `dry_run` system-temp staging, and unconditional `finally: shutil.rmtree(staging_dir, ignore_errors=True)` cleanup (`T-11-09`).
- Updated `src/ets2_realism/baseline/__init__.py` to export all `37` public constants, models, types, and functions across `models.py`, `extractor.py`, `diff.py`, and `refresh.py` in `RUF022`-sorted `__all__` order.
- Extended `tests/test_baseline_diff_refresh.py` (`1,953` lines total, `14` passing tests) with 7 new offline TDD tests covering non-blocking `BREAKING` refresh, idempotent `noop`, fresh bootstrap, outside-checkout and site-packages guards, `dry_run` + transactional `verify_build_fn` rollback/ordering, `manifest.json`-last `os.replace()` ordering + mid-commit `OSError` cleanup, pre/post-commit verification rejection, `candidate_bundle`/`dlc_probes` fast-path, barrel exports, and AST import/hygiene checks.

## TDD Gate Compliance

| Task | RED Commit | RED Evidence (JUnit XML) | RED Failure Verified | GREEN Commit | GREEN Verification |
|------|------------|--------------------------|----------------------|--------------|--------------------|
| Task 1 (tracer) | `018539b` | `.gsd/tdd-evidence/11-04/task1-red.xml` (gitignored) | 3/3 new tests failed cleanly with `ModuleNotFoundError: No module named 'ets2_realism.baseline.refresh'` | `8f14f19` | `ruff check`, `ruff format --check`, `basedpyright` (`0 errors`), `pytest tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py -m "not local_ets2"`: `29 passed, 2 deselected in 1.29s` |
| Task 2 (auto) | `ea806cf` | `.gsd/tdd-evidence/11-04/task2-red.xml` (gitignored) | 1 failed (`AssertionError` on missing `ets2_realism.baseline.__all__` exports), 3 edge tests verified `refresh.py` rollback/commit/cleanup invariants | `8fbf31e` | Repo-wide `ruff check`, `ruff format --check` (`157 files`), `basedpyright` (`0 errors`), `pytest tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py -m "not local_ets2"`: `51 passed, 2 deselected in 3.99s` (`100%` line coverage on `refresh.py`) |

No separate REFACTOR commit was required — both GREEN implementations passed strict `basedpyright`, `ruff check`, `ruff format --check`, and `100%` line coverage on the first pass.

## Task Commits

Each task was committed atomically following strict TDD (`test(11-04):` -> `feat(11-04):`):

1. **Task 1 (RED):** `018539b` — `test(11-04): add failing tests for atomic baseline refresh tracer and guards`
2. **Task 1 (GREEN):** `8f14f19` — `feat(11-04): implement guarded sibling-staged atomic baseline refresh engine`
3. **Task 2 (RED):** `ea806cf` — `test(11-04): add failing tests for transactional refresh edge cases and baseline barrel exports`
4. **Task 2 (GREEN):** `8fbf31e` — `feat(11-04): expose baseline public barrel exports and finalize atomic refresh contracts`

**Plan metadata:** committed separately in `docs(11-04): ...` after self-check.

## Files Created/Modified

- `src/ets2_realism/baseline/refresh.py` - Guarded Windows-safe sibling-staged atomic baseline refresh engine (`PAYLOAD_FILENAMES`, `STAGING_DIR_PREFIX`, `RefreshStatus`, `BaselineRefreshResult`, `resolve_refresh_out_dir`, `refresh_baseline_bundle`) with `RUF022`-sorted `__all__` (`6` exports).
- `src/ets2_realism/baseline/__init__.py` - Unified public `ets2_realism.baseline` barrel re-exporting all `37` public symbols from `models.py`, `extractor.py`, `diff.py`, and `refresh.py` in `RUF022`-sorted `__all__` order.
- `tests/test_baseline_diff_refresh.py` - Appended 7 offline TDD test functions (`1,953` lines total, `14` passing tests) verifying refresh state machine, idempotency, bootstrap, guards, transactional `verify_build_fn` rollback, `manifest.json`-last swap ordering, pre/post-commit verification errors, `candidate_bundle`/`dlc_probes` fast-path, barrel exports, and zero upward AST imports.

## Decisions Made

- Kept `refresh_baseline_bundle()` strictly free of `raw_cache_dir` so refresh can only produce verified clean-room JSON bundles (`D-10`, `T-11-10`).
- Treated `dry_run=True` without `verify_build_fn` as a zero-filesystem-footprint return (no directory created), while `dry_run=True` with `verify_build_fn` stages in system temp (`dir=None`) outside `target.parent` and deletes it in `finally:`.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- Strict `basedpyright` flagged an untyped lambda in `test_resolve_refresh_out_dir_default_checkout_outside_fail_fast_and_safe_guards` during Task 1 GREEN verification; replaced with an explicitly typed helper function `_no_repo_root(_start: pathlib.Path | None = None) -> pathlib.Path | None` and re-verified with `0` diagnostics.

## Threat Mitigations Verified

- **T-11-08 (Tampering — refresh output guards):** `resolve_refresh_out_dir()` uses `find_repo_root() / DEFAULT_BASELINE_REL` exclusively (failing fast outside a checkout) and enforces `assert_safe_baseline_out_dir()` before opening any game archive; non-directory targets raise `ValueError`.
- **T-11-09 (Tampering — atomic sibling staging & rollback):** `refresh_baseline_bundle()` stages in a unique `.ets2r-baseline-stage-*` sibling directory (or system temp for `dry_run`), validates pre-commit `verify_baseline_bundle()` and optional `verify_build_fn(staging_dir)` before mutating `target`, swaps the 4 payload JSONs before `manifest.json` via per-file `os.replace()`, runs post-commit `verify_baseline_bundle()`, and unconditionally removes `staging_dir` in `finally:`.
- **T-11-10 (Information Disclosure — clean-room boundary):** `raw_cache_dir` is omitted from `refresh_baseline_bundle()`, and pre/post-commit `verify_baseline_bundle()` rejects raw `.sii`/`.sui` files, UTF-8 BOM, and CR/CRLF line endings.
- **T-11-SC (Supply chain):** `git diff pyproject.toml uv.lock` is empty (zero new PyPI dependencies).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `ets2_realism.baseline` exposes the complete bottom-of-DAG public facade (`37` exports including `resolve_refresh_out_dir`, `refresh_baseline_bundle`, `BaselineRefreshResult`, `diff_baseline_bundles`, `load_baseline_bundle`, `render_baseline_diff_markdown`, `probe_dlc_archives`, `DlcArchiveProbe`, and `assert_safe_baseline_out_dir`) ready for direct consumption by Plan `11-05` (`src/ets2_realism/cli/baseline_cmd.py`, `docs/CLI_REFERENCE.md`, and `tests/test_cli_scaffold.py`).
- No blockers or deferred issues.

## Self-Check: PASSED

- Verified created/modified files exist on disk:
  - `FOUND: src/ets2_realism/baseline/refresh.py` (`200` lines, `100%` line coverage)
  - `FOUND: src/ets2_realism/baseline/__init__.py` (`89` lines, `37` public exports)
  - `FOUND: tests/test_baseline_diff_refresh.py` (`1,953` lines >= `650`, `14` passing tests)
- Verified all 4 TDD commits are ancestors of `HEAD` (`8fbf31e0d9f78943c2400b3885eca0097bc4bad7`):
  - `FOUND: 018539b`
  - `FOUND: 8f14f19`
  - `FOUND: ea806cf`
  - `FOUND: 8fbf31e`
- Verified RED JUnit XML evidence exists under gitignored `.gsd/tdd-evidence/11-04/` (`task1-red.xml`, `task2-red.xml`) and zero untracked `.gsd/` files appear in `git status --short`.
- Verified repo-wide `ruff check`, `ruff format --check` (`157` files), `basedpyright` (`0` errors), and `pytest` (`51 passed, 2 deselected`) all exit `0`.
- Verified `git diff pyproject.toml uv.lock` is empty.

---
*Phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli*
*Completed: 2026-12-13*
