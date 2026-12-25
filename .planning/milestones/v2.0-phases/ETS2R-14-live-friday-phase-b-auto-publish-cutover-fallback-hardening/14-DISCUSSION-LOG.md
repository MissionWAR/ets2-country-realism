# Phase 14: Live Friday Phase B Auto-Publish Cutover & Fallback Hardening - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-21
**Phase:** 14-Live Friday Phase B Auto-Publish Cutover & Fallback Hardening
**Areas discussed:** Cloud cutover mode, Local 1-command updater, Ledger & fallback strategy, Dispatch controls & spike lifecycle

---

## Pending Todo Cross-Reference

| Option | Description | Selected |
|--------|-------------|----------|
| Yes, fold it into Phase 14 alongside the opt-in cloud Phase B workflow | Fold `2026-12-20-phase-14-one-click-local-steamcmd-updater-and-task-scheduler.md` into Phase 14 | ✓ |
| No, keep it deferred for later and scope Phase 14 strictly to PUB-06 / PUB-07 | Keep todo deferred | |

**User's choice:** Yes, fold it into Phase 14 alongside the opt-in cloud Phase B workflow
**Notes:** Matches Phase 13 `D-12` maintainer preference to protect primary Steam account `76561198446171414`.

---

## Cloud cutover mode

### Q1: Scheduled Friday 06:00 UTC default behavior
| Option | Description | Selected |
|--------|-------------|----------|
| Opt-in via repository variable (`vars.ENABLE_CLOUD_PHASE_B == 'true'`) | Phase A keeps running Friday builds & Release PR by default; cloud SteamCMD jobs auto-skip cleanly when unset | ✓ |
| Always attempt cloud SteamCMD jobs on Fridays | Fails over to Release PR + alert issue if secrets are unset or upload fails | |
| Keep cloud Phase B strictly manual (`workflow_dispatch` only) | Scheduled Friday runs never touch `publish-workshop-{summer,winter}` | |

**User's choice:** Opt-in via repository variable (`vars.ENABLE_CLOUD_PHASE_B == 'true'`)
**Notes:** Safe default for forks and for the maintainer's local-only setup.

### Q2: Live Workshop `PublishedFileID` and `auth_mode` storage
| Option | Description | Selected |
|--------|-------------|----------|
| Per-environment secrets (`STEAM_ITEM_ID` inside `workshop-summer` / `workshop-winter`) + `vars.STEAM_AUTH_MODE` (`totp` default) | Matches `workshop-spike.yml` environment secret pattern | ✓ |
| Repo variables for item IDs + environment secrets only for credentials | Public IDs stored in `vars.*` | |
| Hardcode the two public Workshop PublishedFileIDs in YAML + environment secrets only for credentials | Public IDs hardcoded in workflow | |

**User's choice:** Per-environment secrets (`STEAM_ITEM_ID` inside `workshop-summer` / `workshop-winter`) + `vars.STEAM_AUTH_MODE` (`totp` default)
**Notes:** Clean isolation per Workshop item environment.

### Q3: Sequential chaining behavior if Summer fails
| Option | Description | Selected |
|--------|-------------|----------|
| Continue to Winter even if Summer fails | `needs: [build-and-validate, publish-workshop-summer]` with `if: !cancelled()`, then `finalize-release` handles partial success | ✓ |
| Fail fast on Summer | Skip Winter completely and jump straight to `finalize-release` | |

**User's choice:** Continue to Winter even if Summer fails
**Notes:** Prevents concurrent Steam sessions while allowing independent partial-publish recovery.

### Q4: Workshop payload layout for cloud Phase B
| Option | Description | Selected |
|--------|-------------|----------|
| Keep `dir` default (`versions.sii` + `universal/`, matching `421800`) + optional `vars.WORKSHOP_LAYOUT` override | Supports `'dir'` or `'zip'` via repo variable | ✓ |
| Always use `dir` layout in `phase-a-release.yml` | No layout override var | |
| Switch cloud Phase B default to `zip` layout | Uses `versions.sii` + `universal.zip` | |

**User's choice:** Keep `dir` default + optional `vars.WORKSHOP_LAYOUT` override
**Notes:** Preserves parity with Phase 13 `D-04` and `421800`.

---

## Local 1-command updater

### Q1: Authentication mode for local SteamCMD updater
| Option | Description | Selected |
|--------|-------------|----------|
| Add new `'cached_login'` auth mode to `publish/steamcmd.py` | Uses PC's native `steamcmd.exe` cached session with `login "<user>"` and `@NoPromptForPassword 1` — zero secrets on disk | ✓ |
| Keep only existing `'totp'` and `'config_vdf'` modes | Prompt for env vars locally | |

**User's choice:** Add new `'cached_login'` auth mode to `publish/steamcmd.py`
**Notes:** Eliminates plaintext passwords and TOTP secrets on the maintainer's PC.

### Q2: Weekly bundle source for `ets2-realism publish local-sync`
| Option | Description | Selected |
|--------|-------------|----------|
| Default to downloading latest green `phase-a-release-bundle` via `gh` CLI + `--bundle-dir` override | Never runs slow live fetch locally unless asked | ✓ |
| Require an already-downloaded `--bundle-dir` path | No `gh` CLI call inside Python | |
| Default to downloading via `gh`, plus `--build-local` fallback | Compiles locally from committed `state/prices.lock.json` | |

**User's choice:** Default to downloading latest green `phase-a-release-bundle` via `gh` CLI + `--bundle-dir` override
**Notes:** Keeps local runtime fast and reuses CI's validated artifacts.

### Q3: Git commit/push behavior after confirmed local upload
| Option | Description | Selected |
|--------|-------------|----------|
| Update `state/published.json` + changelogs locally by default, with opt-in `--git-commit` / `--git-push` | Never force-pushes or commits unexpectedly during scheduled Task Scheduler runs | ✓ |
| Never touch git | Only run `finalize-ledger` locally and print git command | |
| Automatically commit and push to current branch | Always pushes after confirmed upload | |

**User's choice:** Update locally by default, with opt-in `--git-commit` / `--git-push`
**Notes:** Safe for unattended scheduled runs.

### Q4: Windows wrapper and Task Scheduler packaging
| Option | Description | Selected |
|--------|-------------|----------|
| Checked-in `scripts/local_workshop_sync.ps1` (+ thin `scripts/local_workshop_sync.cmd`) + Task Scheduler snippet in `docs/WORKSHOP_PUBLISHING.md` | Double-click launcher plus documented scheduled task setup | ✓ |
| CLI-only + docs snippets | No checked-in `scripts/` | |
| Checked-in `scripts/local_workshop_sync.ps1` + `scripts/register_workshop_task.ps1` | Automated installer script for Task Scheduler | |

**User's choice:** Checked-in `scripts/local_workshop_sync.ps1` (+ thin `scripts/local_workshop_sync.cmd`) + Task Scheduler snippet in `docs/WORKSHOP_PUBLISHING.md`
**Notes:** Minimal checked-in surface while still 1-click on Windows.

---

## Ledger & fallback strategy

### Q1: How `finalize-release` records updated ledger & changelogs
| Option | Description | Selected |
|--------|-------------|----------|
| Always use existing `release/phase-a-weekly` bot PR via native `gh` CLI | Works regardless of `master` branch protection, zero elevated PATs/GitHub Apps | ✓ |
| Direct push to `master` via default `GITHUB_TOKEN`, falling back to PR if rejected | Mixed path | |
| Direct push to `master` only | Requires bot bypass in branch protection | |

**User's choice:** Always use existing `release/phase-a-weekly` bot PR via native `gh` CLI
**Notes:** Zero elevated credentials and clean audit trail.

### Q2: Deduplicated `workshop-publish-alert` issue lifecycle
| Option | Description | Selected |
|--------|-------------|----------|
| Mirror `osm-speed-audit.yml`: create/edit single open issue labeled `'workshop-publish-alert'` on failure, auto-close on next clean run | Sanitized summary + run URL only | ✓ |
| Create a new issue for every failed run | No deduplication | |
| Edit/create single open issue on failure, manual close only | Never auto-closes | |

**User's choice:** Mirror `osm-speed-audit.yml` (deduplicated + auto-close on clean run)
**Notes:** Consistent with existing repo automation conventions.

### Q3: Fallback Release PR contents on partial failure or gate block
| Option | Description | Selected |
|--------|-------------|----------|
| Commit updated `state/prices.lock.json` plus only finalized `state/published.json` & `CHANGELOG_{EDITION}.md` for succeeded editions | Failed/blocked editions stay at prior ledger state for idempotent retry | ✓ |
| Do not open/update Release PR at all on partial failure | Only open alert issue | |

**User's choice:** Commit `state/prices.lock.json` + only succeeded editions in ledger/changelogs
**Notes:** Preserves Phase 13 `D-09` idempotent partial-publish recovery.

### Q4: `snapshots-latest` placement and `--write-state` removal
| Option | Description | Selected |
|--------|-------------|----------|
| Switch `build-and-validate` to read-only (drop `--write-state`); `finalize-release` owns `snapshots-latest` + `finalize-ledger` | Pure read-only build/validate job | ✓ |
| Keep `snapshots-latest` in `build-and-validate` | Only defer `state/published.json` | |

**User's choice:** Read-only `build-and-validate`; `finalize-release` owns `snapshots-latest` + `finalize-ledger`
**Notes:** Cleanest least-privilege job boundary.

---

## Dispatch controls & spike lifecycle

### Q1: `force_publish_override` allowed scope
| Option | Description | Selected |
|--------|-------------|----------|
| Bypass hash no-op and Core anomaly gate blocks only | NEVER bypass Offline SCS Validator errors/warnings or `ETS2R-INV-LICENSE-TAINT` | ✓ |
| Bypass hash no-op only | Core anomaly gate stays hard-blocking | |
| Allow bypassing everything except license taint | Includes validator warnings | |

**User's choice:** Bypass hash no-op and Core anomaly gate blocks only — never validator errors/warnings or license taint
**Notes:** Hard engine/compliance invariants remain unbypassable.

### Q2: `workflow_dispatch` inputs and defaults
| Option | Description | Selected |
|--------|-------------|----------|
| `dry_run` defaults to `true` (false on schedule); `target_edition` is `all | summer | winter` (default `all`); `force_publish_override` replaces/maps legacy `force_run` | Safe fail-closed manual default | ✓ |
| `dry_run` defaults to `false`; `target_edition` is `both | summer | winter` | Less safe manual default | |
| Separate `force_run` and `force_publish_override` inputs | Two override booleans | |

**User's choice:** `dry_run` default `true`, `target_edition` `all | summer | winter`, `force_publish_override` replaces/maps legacy `force_run`
**Notes:** Clean, self-explanatory manual dispatch UI.

### Q3: `.github/workflows/workshop-spike.yml` lifecycle
| Option | Description | Selected |
|--------|-------------|----------|
| Keep dormant (cron commented out, `workflow_dispatch` only) as opt-in sandbox | Safe reference for contributors / future bot testing | ✓ |
| Delete `workshop-spike.yml` in Phase 14 | Remove temporary spike workflow | |

**User's choice:** Keep dormant as opt-in sandbox
**Notes:** Zero noise and useful for future SteamCMD testing.

### Q4: `dry_run: true` execution semantics
| Option | Description | Selected |
|--------|-------------|----------|
| Run `build-and-validate` + anomaly gate + `steamcmd-prep` preview (if item ID available; skip SteamCMD upload cleanly) and never mutate live items, `snapshots-latest`, Release PR, or alert issue | End-to-end safe rehearsal | ✓ |
| Skip `publish-workshop-{summer,winter}` completely when `dry_run` is `true` | Only build/validate/gate + upload artifact | |

**User's choice:** Run build/validate/gate + `steamcmd-prep` preview with zero live mutations
**Notes:** Validates VDF & changenote formatting during rehearsals without risking live Workshop items.

---

## the agent's Discretion

- Exact CLI flags & module placement for `local-sync` (preserving AST DAG walls & zero domain `print()`/`logging`).
- Exact `publish/gate.py` separation of Core fetch/price anomalies vs hard validator/taint blockers (`D-13`).
- Exact `publish format-summary` mode extensions for `workshop-publish-alert` issue body / fallback PR body.
- Exact local config format for `scripts/local_workshop_sync.ps1` and Task Scheduler snippet wording in `docs/WORKSHOP_PUBLISHING.md`.
- Exact job-level `permissions:` split in `.github/workflows/phase-a-release.yml`.

## Deferred Ideas

None — discussion stayed within Phase 14 scope plus the matched local SteamCMD updater todo.
