---
phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
fixed_at: 2026-12-25T01:28:56Z
review_path: .planning/phases/ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening/14-REVIEW.md
iteration: 1
fix_scope: critical_warning
findings_in_scope: 11
fixed: 11
skipped: 0
status: all_fixed
---

# Phase 14: Code Review Fix Report

**Fixed at:** 2026-12-25T01:28:56Z
**Source review:** `.planning/phases/ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening/14-REVIEW.md`
**Iteration:** 1
**Fix scope:** `critical_warning` (`CR-01`..`CR-04`, `WR-01`..`WR-07`; 5 out-of-scope Info findings `IN-01`..`IN-05` remain in `14-REVIEW.md`)

**Summary:**
- Findings in scope: 11
- Fixed: 11
- Skipped: 0
- Verification environment: Main checkout (`workflow.use_worktrees` is `false` in `.planning/config.json`)

## Verification Summary

All verification gates ran in the main checkout on branch `gsd/phase-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening` after all 11 atomic commits:

- `uv run --offline ruff check`: **PASS** (`All checks passed!`)
- `uv run --offline ruff format --check`: **PASS** (`167 files already formatted`)
- `uv run --offline basedpyright`: **PASS** (`0 errors, 0 warnings, 0 notes`)
- `uv run --offline ets2-realism audit taint --json`: **PASS** (`files_scanned: 233`, `ok: true`, `violation_count: 0`)
- `git diff --exit-code pyproject.toml uv.lock .github/workflows/workshop-spike.yml`: **PASS** (exit `0`, untouched)
- PowerShell AST parse (`scripts/local_workshop_sync.ps1`): **PASS** (`PS1_AST_OK`)
- UTF-8 no-BOM LF + trailing LF hygiene (`.github/workflows/phase-a-release.yml`, `scripts/local_workshop_sync.{ps1,cmd}`, `docs/WORKSHOP_PUBLISHING.md`, `docs/CLI_REFERENCE.md`): **PASS**
- Fast suites (`tests/test_publish_workflow.py`, `tests/test_workflow_summary.py`, `tests/test_docs_sync.py`, `tests/test_cli_scaffold.py`): **85 passed**
- Publish suites (`tests/test_publish_gate.py`, `tests/test_publish_ledger.py`, `tests/test_publish_steamcmd.py`, `tests/test_publish_local_sync.py`): **133 passed**

## Fixed Issues

### CR-01: `ets2-realism fetch` exit code 1 aborts `build-and-validate` before `publish gate` and `finalize-release`

**Files modified:** `.github/workflows/phase-a-release.yml`, `tests/test_publish_workflow.py`
**Commit:** `45c2adb`
**Applied fix:** Captured `fetch_rc` from `ets2-realism fetch` in `build-and-validate`, failing fast only if `dist/fetch_summary.json` is missing or empty and emitting a workflow warning when `fetch_rc != 0` so `publish format-summary`, `publish gate` (including `--allow-core-anomalies`), and `finalize-release` (`workshop-publish-alert` issue + fallback PR) execute as designed on total FX or EU Tier 1 outages. Added contract assertions in `tests/test_publish_workflow.py`.

### CR-02: `publish local-sync` queries `gh run list` without `--branch master`, allowing feature-branch `dry_run` artifacts to publish to live Steam Workshop

**Files modified:** `src/ets2_realism/publish/local_sync.py`, `src/ets2_realism/publish/__init__.py`, `src/ets2_realism/cli/publish_cmd.py`, `docs/CLI_REFERENCE.md`, `tests/test_publish_local_sync.py`
**Commit:** `81ac1f9`
**Applied fix:** Added `DEFAULT_PHASE_A_BRANCH = "master"` (exported in RUF022 order), validated `branch` against empty/flag-like inputs, passed `--branch <branch>` in `_download_latest_phase_a_bundle()`, wired `--branch` (default `master`) into `publish local-sync` CLI and `docs/CLI_REFERENCE.md`, and added unit tests covering default `master`, custom branch overrides, and invalid branch rejection.

### CR-03: Symlinked `CHANGELOG_*.md` in `--bundle-dir` is read and uploaded to public Steam Workshop changenotes before `finalize_published_ledger()` rejects symlinks

**Files modified:** `src/ets2_realism/publish/local_sync.py`, `tests/test_publish_local_sync.py`
**Commit:** `77c5052`
**Applied fix:** Added `_is_symlink_or_junction()` and `_assert_safe_bundle_path()` checking target paths, all intermediate segments inside the bundle root, and resolved containment (`is_relative_to`) for `dist/`, `release_summary.json`, `fetch_summary.json`, `prices.lock.json`, `workshop/{summer,winter}`, `changelogs/`, and `CHANGELOG_{EDITION}.md` before reading or invoking SteamCMD. Added regression tests proving symlinked/escaped bundle changelogs and JSON files fail before any SteamCMD call.

### CR-04: Unresolved relative `--steamcmd` path with `working_dir=steamcmd_executable.parent` breaks `cached_login` subprocess execution

**Files modified:** `src/ets2_realism/publish/steamcmd.py`, `src/ets2_realism/publish/__init__.py`, `src/ets2_realism/publish/local_sync.py`, `src/ets2_realism/cli/publish_cmd.py`, `tests/test_publish_steamcmd.py`, `tests/test_publish_local_sync.py`
**Commit:** `88ca36c`
**Applied fix:** Added and exported `resolve_steamcmd_executable()` (handling relative paths via `.resolve()` and bare `PATH` executable names via `shutil.which()`) and applied it in `local_sync.py`, `cli/publish_cmd.py` (`cached_login`), and defensively inside `run_steamcmd_publish()` when `working_dir` is set with a non-absolute path so `args[0]` is always absolute and `cwd` targets SteamCMD's real install directory. Added regression tests in both test suites.

### WR-01: `publish local-sync` overwrites `state/prices.lock.json` and runs `--git-commit` / `--git-push` even when all SteamCMD uploads fail

**Files modified:** `src/ets2_realism/publish/local_sync.py`, `tests/test_publish_local_sync.py`
**Commit:** `15411f8`
**Applied fix:** Guarded `finalize_published_ledger()`, `prices.lock.json` writes, and `_run_opt_in_git_sync()` against total upload failure (`all_uploads_failed`), gated `git push` strictly on `ok is True`, and added `_select_allowlisted_updated_git_paths()` so `git add` stages only allowlisted release files actually modified during the current run. Added regression tests covering total failure, partial failure (no push), no-op runs, and unrelated `CHANGELOG_WINTER.md` edits.

### WR-02: `scripts/local_workshop_sync.ps1` silently falls back on invalid JSON config values, ignores missing explicit `-ConfigPath`, and risks PowerShell 5.1 stderr / double-click UX failures

**Files modified:** `scripts/local_workshop_sync.ps1`, `tests/test_publish_local_sync.py`
**Commit:** `d46301f`
**Applied fix:** Hardened `scripts/local_workshop_sync.ps1` to throw explicitly on missing explicit `-ConfigPath`, non-`PSCustomObject` JSON (`[]`, `null`), and invalid `target_edition`/`layout` JSON values; wrapped config parsing and execution in `try/catch` above the interactive `-NoPause` pause check so double-clicked windows stay visible on error; and scoped `$ErrorActionPreference = 'Continue'` strictly around `& uv @uvArgs` for Windows PowerShell 5.1 stderr safety. Added live PowerShell regression tests.

### WR-03: Windows Task Scheduler registration snippet uses PowerShell 7-only `?.` operator that fails to parse on Windows PowerShell 5.1

**Files modified:** `docs/WORKSHOP_PUBLISHING.md`, `tests/test_publish_workflow.py`
**Commit:** `1713bf5`
**Applied fix:** Replaced `(Get-Command pwsh.exe -ErrorAction SilentlyContinue)?.Source` with PowerShell 5.1+ compatible `$pwshCmd = Get-Command pwsh.exe -ErrorAction SilentlyContinue; $pwshExe = if ($pwshCmd) { $pwshCmd.Source } else { ... }` and added a regression check in `tests/test_publish_workflow.py` rejecting `?.` in PowerShell doc snippets.

### WR-04: `phase-a-release.yml` omits `schedule || refs/heads/master` ref guards on live Workshop uploads and `workshop-publish-alert` issue mutations

**Files modified:** `.github/workflows/phase-a-release.yml`, `docs/WORKSHOP_PUBLISHING.md`, `tests/test_publish_workflow.py`
**Commit:** `0fa22f7`
**Applied fix:** Added `&& (github.event_name == 'schedule' || github.ref == 'refs/heads/master')` to SteamCMD install and live upload steps in `publish-workshop-summer` and `publish-workshop-winter` as well as both `Upsert` and `Close` `workshop-publish-alert` issue steps in `finalize-release`; documented `master`-only deployment branch policies on `workshop-summer` and `workshop-winter` environments in `docs/WORKSHOP_PUBLISHING.md`; and added job-scoped workflow contract assertions.

### WR-05: `render_release_pr_body_markdown()` misreports pre-receipt job failure as Cloud Phase B success and lacks a 65,536-char truncation cap

**Files modified:** `src/ets2_realism/publish/workflow_summary.py`, `src/ets2_realism/cli/publish_cmd.py`, `.github/workflows/phase-a-release.yml`, `docs/CLI_REFERENCE.md`, `tests/test_workflow_summary.py`, `tests/test_publish_workflow.py`
**Commit:** `c487722`
**Applied fix:** Extended `render_release_pr_body_markdown()` with `summer_job_result`, `winter_job_result`, and `max_chars` (default `58_000`), requiring neither publish job to be in `{"failure", "cancelled", "timed_out"}` before reporting Cloud Phase B success, rendering sanitized job status bullets, and applying clean line-boundary truncation via `_truncate_alert_markdown()`. Wired `--summer-job-result`, `--winter-job-result`, and `--max-chars 58000` in `cli/publish_cmd.py`, `.github/workflows/phase-a-release.yml`, and `docs/CLI_REFERENCE.md`, with unit, CLI, and workflow contract tests.

### WR-06: Uncaught `KeyError` when `release_summary.json` omits a seasonal edition in `cli/publish_cmd.py` and `publish/local_sync.py`

**Files modified:** `src/ets2_realism/cli/publish_cmd.py`, `src/ets2_realism/publish/local_sync.py`, `tests/test_publish_local_sync.py`
**Commit:** `d41b44c`
**Applied fix:** Replaced direct `release_summary.editions[edition]` indexing with `.get(edition)` plus an explicit `ValueError(f"Release summary is missing edition {edition!r}")` (and safe `skipped_not_targeted` handling for omitted non-targeted editions in `local_sync.py`), returning exit code `1` with a clean error message instead of an unhandled `KeyError` traceback. Added CLI and domain regression tests.

### WR-07: `docs/CLI_REFERENCE.md` contradicts `publish local-sync` runtime requirements for `--steamcmd` and `--dry-run`

**Files modified:** `src/ets2_realism/publish/local_sync.py`, `docs/CLI_REFERENCE.md`, `tests/test_publish_local_sync.py`
**Commit:** `4339d19`
**Applied fix:** Deferred `steamcmd_executable`, `steam_username`, and targeted `publishedfileid` enforcement in `run_local_workshop_sync()` until an edition actually requires upload (while still validating any explicitly supplied item IDs up front), allowed `--dry-run` without item IDs to run Offline SCS Validation and `publish gate` while skipping `steamcmd-prep` cleanly (matching `phase-a-release.yml`), clarified the `--dry-run` note in `docs/CLI_REFERENCE.md`, and added regression tests.

---

_Fixed: 2026-12-25T01:28:56Z_
_Fixer: the agent (gsd-code-fixer)_
_Iteration: 1_
