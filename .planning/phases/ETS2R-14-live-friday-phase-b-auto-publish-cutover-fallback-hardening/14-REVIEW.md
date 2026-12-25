---
phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
reviewed: 2026-12-25T00:35:00Z
depth: deep
files_reviewed: 20
files_reviewed_list:
  - .github/workflows/phase-a-release.yml
  - .gitignore
  - docs/ARCHITECTURE.md
  - docs/CLI_REFERENCE.md
  - docs/WORKSHOP_PUBLISHING.md
  - scripts/local_workshop_sync.cmd
  - scripts/local_workshop_sync.ps1
  - src/ets2_realism/cli/publish_cmd.py
  - src/ets2_realism/publish/__init__.py
  - src/ets2_realism/publish/gate.py
  - src/ets2_realism/publish/ledger.py
  - src/ets2_realism/publish/local_sync.py
  - src/ets2_realism/publish/steamcmd.py
  - src/ets2_realism/publish/workflow_summary.py
  - tests/test_publish_gate.py
  - tests/test_publish_ledger.py
  - tests/test_publish_local_sync.py
  - tests/test_publish_steamcmd.py
  - tests/test_publish_workflow.py
  - tests/test_workflow_summary.py
findings:
  critical: 4
  warning: 7
  info: 5
  total: 16
  necessity: 1
status: issues_found
---

# Phase 14: Code Review Report

**Reviewed:** 2026-12-25T00:35:00Z
**Depth:** deep
**Files Reviewed:** 20
**Status:** issues_found

## Summary

Deep adversarial cross-file review of all 20 Phase 14 files across the 4-job opt-in Phase A→B workflow (`.github/workflows/phase-a-release.yml`), domain publishing modules (`publish/{gate,ledger,steamcmd,workflow_summary,local_sync,__init__}.py`), CLI wiring (`cli/publish_cmd.py`), Windows launchers (`scripts/local_workshop_sync.{ps1,cmd}` + `.gitignore`), documentation (`docs/{WORKSHOP_PUBLISHING,CLI_REFERENCE,ARCHITECTURE}.md`), and 6 test suites.

The core security architecture is strong: 40-char SHA-pinned GitHub Actions, zero inline Python in workflows, zero `${{ }}` inside `run:` blocks, least-privilege job-scoped permissions, `TYPE_CHECKING`-only imports preventing circularity between `publish/gate.py` and `publish/workflow_summary.py`, AST DAG isolation, zero-shredded `0600` SteamCMD runscripts, and non-bypassable Offline SCS Workshop Validator/taint blockers under `allow_core_anomalies=True`.

However, cross-file call-chain tracing uncovered **4 Critical (BLOCKER)** defects and **7 Warnings** that break real-world failure recovery, branch isolation, symlink containment, relative executable handling, PowerShell 5.1 compatibility, and partial-failure reporting:

1. **Workflow fetch-outage dead path (`CR-01`):** `ets2-realism fetch` exits `1` when `report.ok == False`, aborting `build-and-validate` before `publish gate` and `finalize-release` — silently breaking both `workshop-publish-alert` issue creation and `force_publish_override` (`--allow-core-anomalies`) on total FX or EU Tier 1 outages.
2. **Unfiltered branch download in `local-sync` (`CR-02`):** `gh run list` omits `--branch master`, allowing a green `dry_run` test on a feature branch to be downloaded and published to live Steam Workshop.
3. **Pre-ledger symlink exfiltration (`CR-03`):** `local_sync.py` reads `CHANGELOG_*.md` (and bundle JSONs) without checking symlinks/containment, allowing a symlinked changelog in `--bundle-dir` to be published to Steam Workshop changenotes before `finalize_published_ledger()` rejects it.
4. **Relative `--steamcmd` path breakage (`CR-04`):** Passing an unresolved relative `steamcmd_executable` alongside `working_dir=steamcmd_executable.parent` causes the OS to resolve the executable relative to `cwd` (`dir/dir/steamcmd.exe` -> `FileNotFoundError`), and breaks `PATH`-based `steamcmd.exe` lookups.

Additional warnings cover unconditional `prices.lock.json` / `git commit` / `git push` on failed `local-sync` runs (`WR-01`), PowerShell 5.1 launcher hazards and silent JSON config fallback (`WR-02`), PowerShell 7-only `?.` syntax in the Windows Task Scheduler doc snippet (`WR-03`), missing `master` ref guards on live publish/alert steps (`WR-04`), PR-body misreporting on pre-receipt job failure + missing 65,536-char truncation (`WR-05`), uncaught `KeyError` on partial `release_summary.json` (`WR-06`), and CLI documentation drift (`WR-07`).

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: `ets2-realism fetch` exit code 1 aborts `build-and-validate` before `publish gate` and `finalize-release`

**Classification:** BLOCKER
**File:** `.github/workflows/phase-a-release.yml:136-139` (cross-referenced with `src/ets2_realism/cli/fetch_cmd.py:79`, `src/ets2_realism/fetch/pipeline.py:966-1007`)
**Issue:** When FX validation fails (`not fx_outcome.validation.ok`) or all EU Core Tier 1 fuel feeds fail (`tally.eu_ok == 0`), `run_price_fetch()` preserves `dist/prices.lock.json` untouched and returns `FetchRunReport(ok=False, ...)`. `_handle_fetch()` writes valid JSON to stdout (`dist/fetch_summary.json`) and returns exit code `1` (`src/ets2_realism/cli/fetch_cmd.py:79`). Because `.github/workflows/phase-a-release.yml:136-139` runs under `set -euo pipefail` without capturing the return code (unlike `validate workshop` on lines 186-191), `build-and-validate` immediately fails at the fetch step. As a result:
- `publish format-summary --mode step-summary` never renders the fetch alerts.
- `publish gate` never runs to evaluate `fetch_run_failed` / `eu_core_tier1_total_outage`, making `force_publish_override` (`--allow-core-anomalies`, `D-13`) non-functional for Core fetch outages.
- `finalize-release` (`if: !cancelled() && needs.build-and-validate.result == 'success' ...`, line 537) is skipped, so no `workshop-publish-alert` issue (`D-12`) is ever created or updated during a total FX or EU Tier 1 outage.
**Fix:** Capture the fetch exit code and fail fast only if `fetch` crashed without producing a non-empty `dist/fetch_summary.json`, allowing `publish gate` to enforce exit `2` (or apply `--allow-core-anomalies` when `force_publish_override == 'true'`) and hand off cleanly to `finalize-release`:
```yaml
        run: |
          set -euo pipefail
          mkdir -p dist
          cp state/prices.lock.json dist/prices.lock.json
          fetch_rc=0
          uv run --offline ets2-realism fetch --lock-path dist/prices.lock.json --json > dist/fetch_summary.json || fetch_rc=$?
          if [ ! -s dist/fetch_summary.json ]; then
            echo "error: ets2-realism fetch failed without emitting dist/fetch_summary.json (rc=$fetch_rc)" >&2
            exit 1
          fi
          if [ "$fetch_rc" -ne 0 ]; then
            echo "::warning::ets2-realism fetch exited $fetch_rc with fetch_summary.json emitted; delegating anomaly evaluation to publish gate."
          fi
```

### CR-02: `publish local-sync` queries `gh run list` without `--branch master`, allowing feature-branch `dry_run` artifacts to publish to live Steam Workshop

**Classification:** BLOCKER
**File:** `src/ets2_realism/publish/local_sync.py:255-266` (cross-referenced with `.github/workflows/phase-a-release.yml:237-254`)
**Issue:** `build-and-validate` uploads `phase-a-release-bundle` on every green run, including manual `workflow_dispatch` runs with `dry_run: true` executed from non-`master` feature branches. `_download_latest_phase_a_bundle()` calls `gh run list --workflow phase-a-release.yml --status success --limit 1` with no `--branch` filter. If a developer runs a `dry_run: true` test on an experimental branch between Friday `06:00 UTC` and the local sync (or unattended Windows Task Scheduler run), `ets2-realism publish local-sync` will download the experimental branch's bundle and upload it directly to **live production Steam Workshop items**.
**Fix:** Add a `branch: str = "master"` parameter (and optional `--branch` CLI flag defaulting to `"master"`) and pass `"--branch", branch` in `_download_latest_phase_a_bundle()`:
```python
    list_cmd = [
        gh_executable,
        "run",
        "list",
        "--workflow",
        workflow_name,
        "--branch",
        branch,
        "--status",
        "success",
        "--limit",
        "1",
        "--json",
        "databaseId,headSha,url",
    ]
```

### CR-03: Symlinked `CHANGELOG_*.md` in `--bundle-dir` is read and uploaded to public Steam Workshop changenotes before `finalize_published_ledger()` rejects symlinks

**Classification:** BLOCKER
**File:** `src/ets2_realism/publish/local_sync.py:514-519` (and `_resolve_bundle_paths` / `_read_utf8_no_bom`, lines 142-148, 200-244)
**Issue:** While `finalize_published_ledger()` (`src/ets2_realism/publish/ledger.py:362-368`) explicitly rejects symlinked/junctioned source changelogs and directory escapes, `run_local_workshop_sync()` checks `if cl_file.is_file():` (which follows symlinks) and calls `_read_utf8_no_bom(cl_file)` with zero symlink, junction, or containment checks. It then passes the resulting content into `prepare_steamcmd_upload(..., changenote_markdown=changelog_md)` and uploads it via `run_steamcmd_publish()`. A crafted or tampered `--bundle-dir` containing a symlinked `CHANGELOG_SUMMER.md` pointing to an arbitrary local file will have up to 8,000 bytes of that file published publicly as a Steam Workshop changenote *before* `finalize_published_ledger()` later aborts on the symlink. The same symlink/containment guard is missing for `fetch_summary.json`, `release_summary.json`, and `prices.lock.json` inside `--bundle-dir`.
**Fix:** Add symlink/junction and containment validation (`not path.is_symlink()`, `not _is_dir_junction(path)`, `path.resolve().is_relative_to(bundle_root_resolved)`) before reading any file discovered under `effective_bundle_dir`:
```python
def _assert_safe_bundle_file(path: Path, resolved_bundle_root: Path, *, label: str) -> None:
    is_junction = getattr(path, "is_junction", None)
    if path.is_symlink() or (callable(is_junction) and bool(is_junction())):
        raise ValueError(f"Symlinked or junctioned {label} is not allowed: {path}")
    if not path.resolve().is_relative_to(resolved_bundle_root):
        raise ValueError(f"{label} escapes bundle directory: {path}")
```

### CR-04: Unresolved relative `--steamcmd` path with `working_dir=steamcmd_executable.parent` breaks `cached_login` subprocess execution

**Classification:** BLOCKER
**File:** `src/ets2_realism/publish/local_sync.py:546` and `src/ets2_realism/cli/publish_cmd.py:394` (cross-referenced with `src/ets2_realism/publish/steamcmd.py:485-496`)
**Issue:** Both `run_local_workshop_sync()` (`local_sync.py:537, 546`) and `_handle_publish_steamcmd_run()` (`cli/publish_cmd.py:394-404`) pass `steamcmd_executable` verbatim as `args[0]` while setting `working_dir=steamcmd_executable.parent`. When a user passes a relative path (e.g., `--steamcmd tools/steamcmd/steamcmd.exe`), `_invoke_runner()` calls `subprocess.run(["tools/steamcmd/steamcmd.exe", "+quit"], cwd="tools/steamcmd")`, causing the OS to resolve the relative executable relative to `cwd` (`tools/steamcmd/tools/steamcmd/steamcmd.exe`) and fail with `FileNotFoundError` / `OSError`. Conversely, when a user passes a bare executable name on `PATH` (`--steamcmd steamcmd.exe`), `steamcmd_executable.parent` evaluates to `Path(".")` (the repository root) instead of SteamCMD's actual install directory, breaking native `config/` cache discovery.
**Fix:** Resolve `steamcmd_executable` once before invoking `run_steamcmd_publish()` and pass both the resolved executable path and its parent as `working_dir`:
```python
def _resolve_steamcmd_executable(executable: Path) -> Path:
    if len(executable.parts) == 1 and not executable.exists():
        found = shutil.which(str(executable))
        if found is not None:
            return Path(found).resolve()
    return executable.resolve()
```

## Warnings

### WR-01: `publish local-sync` overwrites `state/prices.lock.json` and runs `--git-commit` / `--git-push` even when all SteamCMD uploads fail

**Classification:** WARNING
**File:** `src/ets2_realism/publish/local_sync.py:596-616` and `310-314`
**Issue:** When `dry_run=False`, `run_local_workshop_sync()` unconditionally copies `bundle_paths.prices_lock_path` into `state/prices.lock.json` and runs `_run_opt_in_git_sync()` (`git add`, `git commit -m "chore(publish): sync local Workshop release (...)"`, `git push`) even when every targeted SteamCMD upload failed (e.g., expired `cached_login` credentials returning `ok=False, exit_code=1`). In addition, `_run_opt_in_git_sync()` stages every existing file in `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` regardless of which files were actually modified by this sync run (so `--target-edition summer` can commit unrelated local edits in `CHANGELOG_WINTER.md` or ignore custom `--state` / `--prices-lock` paths).
**Fix:** Only run `git_push` when `ok` is `True` (and skip `git_commit` when zero editions succeeded and no ledger advancement occurred), and stage only allowlisted paths actually updated during the current run.

### WR-02: `scripts/local_workshop_sync.ps1` silently falls back on invalid JSON config values, ignores missing explicit `-ConfigPath`, and risks PowerShell 5.1 stderr / double-click UX failures

**Classification:** WARNING
**File:** `scripts/local_workshop_sync.ps1:67-110, 145-169`
**Issue:** Three robustness defects in the Windows launcher:
1. **Silent fallback on typo (lines 95-110):** If `local_workshop_sync.local.json` contains a typo such as `"target_edition": "sumer"` or `"layout": "zpi"`, `if ($cfgTarget -in @('all', 'summer', 'winter'))` silently ignores it and falls back to `'all'`/`'dir'`, potentially uploading both editions when the user intended only one.
2. **Missing explicit `-ConfigPath` and non-object JSON (lines 67-70):** Passing `-ConfigPath C:\typo\missing.json` is silently ignored because `Test-Path` returns `$false`; a JSON file containing `null` or `[]` crashes on `$configObject.PSObject.Properties`.
3. **PowerShell 5.1 native stderr & double-click error visibility (lines 34, 145-169):** With `$ErrorActionPreference = 'Stop'`, Windows PowerShell 5.1 (`powershell.exe` fallback in `local_workshop_sync.cmd`) can turn redirected native stderr lines from `& uv @uvArgs` into terminating `RemoteException` errors before `$exitCode = $LASTEXITCODE` is read. Additionally, any `throw` during config parsing bypasses the `Read-Host 'Press Enter to close'` pause at line 167, closing a double-clicked console window before the user can read the error.
**Fix:** Throw explicitly when `$PSBoundParameters.ContainsKey('ConfigPath')` points to a missing file, when `$configObject -isnot [PSCustomObject]`, or when non-empty `target_edition`/`layout` is invalid; wrap the main execution in `try/catch` above the `-NoPause` pause check; set `$ErrorActionPreference = 'Continue'` strictly around `& uv @uvArgs`.

### WR-03: Windows Task Scheduler registration snippet uses PowerShell 7-only `?.` operator that fails to parse on Windows PowerShell 5.1

**Classification:** WARNING
**File:** `docs/WORKSHOP_PUBLISHING.md:107-108`
**Issue:** Line 107 writes:
```powershell
$pwshExe     = (Get-Command pwsh.exe -ErrorAction SilentlyContinue)?.Source
if (-not $pwshExe) { $pwshExe = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" }
```
The null-conditional operator `?.` was added in PowerShell 7.0 and is a syntax error (`ParserError`) in Windows PowerShell 5.1 — the exact shell used by Windows users who do not have `pwsh.exe` installed and need the line 108 fallback.
**Fix:** Replace lines 107-108 with PowerShell 5.1+ compatible syntax:
```powershell
$pwshCmd = Get-Command pwsh.exe -ErrorAction SilentlyContinue
$pwshExe = if ($pwshCmd) { $pwshCmd.Source } else { "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" }
```

### WR-04: `phase-a-release.yml` omits `schedule || refs/heads/master` ref guards on live Workshop uploads and `workshop-publish-alert` issue mutations

**Classification:** WARNING
**File:** `.github/workflows/phase-a-release.yml:260-264, 392-398, 708-711, 783-787`
**Issue:** `finalize-release` restricts `snapshots-latest` (line 570) and the persistent `release/phase-a-weekly` PR (line 646) to `github.event_name == 'schedule' || github.ref == 'refs/heads/master'`. However, neither the live upload steps in `publish-workshop-summer` / `publish-workshop-winter` (lines 322, 336, 455, 469) nor the `Upsert` / `Close` `workshop-publish-alert` issue steps (lines 708, 783) enforce that branch guard. Running `workflow_dispatch` with `dry_run: false` from a non-`master` branch when `vars.ENABLE_CLOUD_PHASE_B == 'true'` (if GitHub Environment branch protection is not manually configured) could upload unmerged branch artifacts to live Steam Workshop and open or prematurely close production alert issues.
**Fix:** Add `&& (github.event_name == 'schedule' || github.ref == 'refs/heads/master')` to the live upload steps (when `effective_dry_run != 'true'`) and both `workshop-publish-alert` issue steps, and document configuring `master`-only deployment branch rules on `workshop-summer` and `workshop-winter` in `docs/WORKSHOP_PUBLISHING.md`.

### WR-05: `render_release_pr_body_markdown()` misreports pre-receipt job failure as Cloud Phase B success and lacks a 65,536-char truncation cap

**Classification:** WARNING
**File:** `src/ets2_realism/publish/workflow_summary.py:433-440, 499-500` (cross-referenced with `.github/workflows/phase-a-release.yml:674-691`)
**Issue:**
1. In `render_release_pr_body_markdown()`, `all_succeeded_cloud` checks `bool(receipts) and all(receipt.ok for receipt in receipts) and (finalization_result is None or not finalization_result.failed_editions)`. If `cloud_phase_b_enabled=True` and Summer succeeds (`ok=True` receipt) while Winter fails *before* `steamcmd-run` writes a receipt (e.g., missing `STEAM_ITEM_ID`, `steamcmd-prep` failure, or `steamcmd_linux.tar.gz` HTTP 503), `receipts` has only Summer's passing receipt and `finalization_result.failed_editions` is `[]` (Winter is recorded in `retained_editions`). The PR body then erroneously prints `"Cloud Workshop publish succeeded"` with the merge checklist instead of the fallback checklist.
2. Unlike `render_publish_alert_issue_markdown()`, `render_release_pr_body_markdown()` applies no length cap; a gate report with many blocking findings can exceed GitHub's 65,536-character PR body limit and fail `gh pr edit` / `gh pr create` with HTTP 422.
**Fix:** Accept optional `summer_job_result` / `winter_job_result` kwargs on `render_release_pr_body_markdown()` (wired from `--summer-job-result` / `--winter-job-result` in `cli/publish_cmd.py` and `phase-a-release.yml`), require neither job result to be `'failure'` for `all_succeeded_cloud`, and truncate rendered PR bodies cleanly at `<= DEFAULT_ALERT_ISSUE_MAX_CHARS`.

### WR-06: Uncaught `KeyError` when `release_summary.json` omits a seasonal edition in `cli/publish_cmd.py` and `publish/local_sync.py`

**Classification:** WARNING
**File:** `src/ets2_realism/cli/publish_cmd.py:375` and `src/ets2_realism/publish/local_sync.py:486`
**Issue:** `PhaseAReleaseSummary.editions` (`dict[Season, EditionReleaseResult]`) does not enforce presence of both `"summer"` and `"winter"` keys. While `local_sync.py:457` safely uses `.get(edition)`, both `local_sync.py:486` and `cli/publish_cmd.py:375` index `release_summary.editions[edition]` directly. Because both CLI handlers catch only `(OSError, ValueError, ValidationError)`, a partial or malformed `release_summary.json` crashes with an unhandled `KeyError` traceback instead of a clean `error: ...` message and exit code `1`.
**Fix:** Use `.get(edition)` and raise `ValueError(f"Release summary is missing edition {edition!r}")` when `None`.

### WR-07: `docs/CLI_REFERENCE.md` contradicts `publish local-sync` runtime requirements for `--steamcmd` and `--dry-run`

**Classification:** WARNING
**File:** `docs/CLI_REFERENCE.md:807, 835` (cross-referenced with `src/ets2_realism/publish/local_sync.py:372-390`)
**Issue:**
1. `docs/CLI_REFERENCE.md:807` documents `--steamcmd` as *"Required unless `--dry-run` is set or no editions need upload."* However, `local_sync.py:386-388` raises `ValueError("steamcmd_executable is required when dry_run=False")` unconditionally before checking `state/published.json`, even when all targeted editions are already unchanged.
2. `docs/CLI_REFERENCE.md:835` shows `ets2-realism publish local-sync --dry-run` as a standalone example, yet `local_sync.py:372-383` unconditionally requires positive `summer_item_id` and `winter_item_id` even in `--dry-run` mode (exiting `1` unless `STEAM_SUMMER_ITEM_ID` and `STEAM_WINTER_ITEM_ID` are set in the environment).
**Fix:** Either defer the `steamcmd_executable`/`steam_username` requirement until an edition actually needs uploading (and allow `--dry-run` without item IDs to skip `steamcmd-prep`, mirroring `phase-a-release.yml:295-301`), or update `docs/CLI_REFERENCE.md:807, 835` to accurately document the required flags/env vars.

## Info

### IN-01: Impossible-state guard — unreachable `gate_report.allow` check after early return in `run_local_workshop_sync()`

**File:** `src/ets2_realism/publish/local_sync.py:618-621`
**Category:** necessity
**Issue:** `run_local_workshop_sync()` returns early at lines 453-476 whenever `not gate_report.allow`, and `AnomalyGateReport` is immutable (`ConfigDict(strict=True, frozen=True, extra="forbid")` in `src/ets2_realism/publish/gate.py:57`). At lines 618-621, `gate_report.allow` is provably `True`, so `gate_report.allow and ...` guards an impossible state and the `2` branch of `(2 if not gate_report.allow else 1)` is dead code.
**Fix:** Simplify to:
```python
ok = all(outcome.status != "failed" for outcome in editions_outcomes.values())
exit_code: Literal[0, 1, 2] = 0 if ok else 1
```

### IN-02: Unreachable `else:` branch when appending `_CACHED_LOGIN_REFRESH_HINT` in `run_steamcmd_publish()`

**File:** `src/ets2_realism/publish/steamcmd.py:861-865`
**Issue:** Whenever `auth_failure_reason is not None`, `evaluate_steamcmd_output()` (`steamcmd.py:381-382`) unconditionally returns a non-`None` `error_summary`, making lines 864-865 (`else: error_summary = _CACHED_LOGIN_REFRESH_HINT`) unreachable dead code.
**Fix:** Simplify or replace with `error_summary = f"{error_summary}. {_CACHED_LOGIN_REFRESH_HINT}" if error_summary else _CACHED_LOGIN_REFRESH_HINT`.

### IN-03: `_download_latest_phase_a_bundle()` does not propagate `repo_root` as `cwd` to `gh` CLI

**File:** `src/ets2_realism/publish/local_sync.py:255-301, 405-413`
**Issue:** `run_local_workshop_sync()` accepts `repo_root: Path | None` and passes `cwd=effective_repo_root` to `_run_opt_in_git_sync()`, but calls `_download_latest_phase_a_bundle()` without `cwd=repo_root`. Programmatic callers running outside the repository CWD will fail `gh run list` even when passing `repo_root`.
**Fix:** Forward `cwd=repo_root.resolve() if repo_root is not None else None` to `_invoke_command()` inside `_download_latest_phase_a_bundle()`.

### IN-04: `classify_auth_failure()` labels Steamworks `EResult` code 5 / `Login Failure` as `cached_credentials_missing` even in `totp` mode

**File:** `src/ets2_realism/publish/steamcmd.py:61-62`
**Issue:** Steamworks result code `5` is `k_EResultInvalidPassword`. While `@NoPromptForPassword 1` emits result code `5` in `cached_login` mode when cached credentials are missing, a wrong `STEAM_PASSWORD` in `totp` mode emits the same string and will now report `auth_failure_reason="cached_credentials_missing"`, which can confuse cloud Phase B troubleshooting.
**Fix:** Make classification mode-aware (optional `auth_mode: SteamAuthMode | None = None`) or distinguish `invalid_password` in `totp` mode from `cached_credentials_missing` in `cached_login`/`config_vdf` modes.

### IN-05: Stale test function name (`six` vs `7` subcommands) and hardcoded module count in `docs/ARCHITECTURE.md`

**File:** `tests/test_publish_gate.py:2968` and `docs/ARCHITECTURE.md:11, 232`
**Issue:** `test_cli_publish_help_lists_all_six_subcommands_and_domain_modules_have_no_print_or_logging` now validates all 7 `publish` subcommands, and `docs/ARCHITECTURE.md` still reports `90` Python modules under `src/ets2_realism/` after Phase 14 added `publish/local_sync.py` (alongside Phase 11–13 additions).
**Fix:** Rename the test to reflect 7 subcommands and update or drop the hardcoded module count in `docs/ARCHITECTURE.md`.

---

_Reviewed: 2026-12-25T00:35:00Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_
