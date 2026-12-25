---
phase: 14
review: 14-REVIEW.md
titles: json
findings:
  - id: CR-01
    severity: critical
    disposition: fixed
    title: "`ets2-realism fetch` exit code 1 aborts `build-and-validate` before `publish gate` and `finalize-release`"
  - id: CR-02
    severity: critical
    disposition: fixed
    title: "`publish local-sync` queries `gh run list` without `--branch master`, allowing feature-branch `dry_run` artifacts to publish to live Steam Workshop"
  - id: CR-03
    severity: critical
    disposition: fixed
    title: "Symlinked `CHANGELOG_*.md` in `--bundle-dir` is read and uploaded to public Steam Workshop changenotes before `finalize_published_ledger()` rejects symlinks"
  - id: CR-04
    severity: critical
    disposition: fixed
    title: "Unresolved relative `--steamcmd` path with `working_dir=steamcmd_executable.parent` breaks `cached_login` subprocess execution"
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "`publish local-sync` overwrites `state/prices.lock.json` and runs `--git-commit` / `--git-push` even when all SteamCMD uploads fail"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "`scripts/local_workshop_sync.ps1` silently falls back on invalid JSON config values, ignores missing explicit `-ConfigPath`, and risks PowerShell 5.1 stderr / double-click UX failures"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "Windows Task Scheduler registration snippet uses PowerShell 7-only `?.` operator that fails to parse on Windows PowerShell 5.1"
  - id: WR-04
    severity: warning
    disposition: fixed
    title: "`phase-a-release.yml` omits `schedule || refs/heads/master` ref guards on live Workshop uploads and `workshop-publish-alert` issue mutations"
  - id: WR-05
    severity: warning
    disposition: fixed
    title: "`render_release_pr_body_markdown()` misreports pre-receipt job failure as Cloud Phase B success and lacks a 65,536-char truncation cap"
  - id: WR-06
    severity: warning
    disposition: fixed
    title: "Uncaught `KeyError` when `release_summary.json` omits a seasonal edition in `cli/publish_cmd.py` and `publish/local_sync.py`"
  - id: WR-07
    severity: warning
    disposition: fixed
    title: "`docs/CLI_REFERENCE.md` contradicts `publish local-sync` runtime requirements for `--steamcmd` and `--dry-run`"
  - id: IN-01
    severity: info
    disposition: fixed
    title: "Impossible-state guard — unreachable `gate_report.allow` check after early return in `run_local_workshop_sync()`"
  - id: IN-02
    severity: info
    disposition: fixed
    title: "Unreachable `else:` branch when appending `_CACHED_LOGIN_REFRESH_HINT` in `run_steamcmd_publish()`"
  - id: IN-03
    severity: info
    disposition: fixed
    title: "`_download_latest_phase_a_bundle()` does not propagate `repo_root` as `cwd` to `gh` CLI"
  - id: IN-04
    severity: info
    disposition: fixed
    title: "`classify_auth_failure()` labels Steamworks `EResult` code 5 / `Login Failure` as `cached_credentials_missing` even in `totp` mode"
  - id: IN-05
    severity: info
    disposition: fixed
    title: "Stale test function name (`six` vs `7` subcommands) and hardcoded module count in `docs/ARCHITECTURE.md`"
open: 0
total: 16
recorded: 2026-12-25T19:55:00.000Z
---

# Phase 14: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| CR-01 | critical | fixed | 14-REVIEW-FIX.md |
| CR-02 | critical | fixed | 14-REVIEW-FIX.md |
| CR-03 | critical | fixed | 14-REVIEW-FIX.md |
| CR-04 | critical | fixed | 14-REVIEW-FIX.md |
| WR-01 | warning | fixed | 14-REVIEW-FIX.md |
| WR-02 | warning | fixed | 14-REVIEW-FIX.md |
| WR-03 | warning | fixed | 14-REVIEW-FIX.md |
| WR-04 | warning | fixed | 14-REVIEW-FIX.md |
| WR-05 | warning | fixed | 14-REVIEW-FIX.md |
| WR-06 | warning | fixed | 14-REVIEW-FIX.md |
| WR-07 | warning | fixed | 14-REVIEW-FIX.md |
| IN-01 | info | fixed | `14.1-03` (`963aeed`) — removed unreachable `gate_report.allow` check after early return in `run_local_workshop_sync()` |
| IN-02 | info | fixed | `14.1-04` (`a7bda96`) — removed unreachable `else:` branch when appending `_CACHED_LOGIN_REFRESH_HINT` in `run_steamcmd_publish()` |
| IN-03 | info | fixed | `14.1-03` (`963aeed`) — forwarded `repo_root.resolve()` as `cwd` to `gh run list` and `gh run download` in `_download_latest_phase_a_bundle()` |
| IN-04 | info | fixed | `14.1-04` (`a7bda96`) — made `classify_auth_failure()` and `evaluate_steamcmd_output()` `auth_mode`-aware (`invalid_password` in `totp` mode vs `cached_credentials_missing`) and threaded `auth_mode` in `run_steamcmd_publish()` |
| IN-05 | info | fixed | `14.1-01` (`6f1a2f2`, `4e44ff6`), `14.1-02` (`9de21df`) — renamed 7-subcommand publish CLI audit test in `tests/test_publish_gate.py` and replaced hardcoded `90`-module count in `docs/ARCHITECTURE.md` with structural 12-subpackage + `paths.py` description |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
