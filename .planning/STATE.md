---
gsd_state_version: "1.0"
milestone: v2.0
milestone_name: Automated Workshop Publishing, Coach Realism & Patch Future-Proofing
current_phase: 13
current_phase_name: Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike
status: verifying
stopped_at: Completed 13-06-PLAN.md
last_updated: "2026-12-20T13:21:45.821Z"
last_activity: 2026-12-20
last_activity_desc: Phase 13 execution started
state_head: a309d69daf37aed00beefb3ab45a5e13ef7a9ccb
progress:
  total_phases: 4
  completed_phases: 2
  total_plans: 17
  completed_plans: 17
  percent: 50
---

# Project State

## Project Reference

See: [.planning/PROJECT.md](PROJECT.md) (updated 2026-12-13), [.planning/ROADMAP.md](ROADMAP.md), [.planning/REQUIREMENTS.md](REQUIREMENTS.md), and [.planning/MILESTONES.md](MILESTONES.md)

**Core value:** One public, open-source (`MIT` / `CC BY 4.0`), reproducible pipeline generating bug-free **Summer** and **Winter** ETS2 `1.62+` country realism mods and Zero-DDS multi-currency gas-station totems — preserving map-mod geometry, zones, and regions cleanly across Vanilla+DLC, ProMods (`EU + ME + MA + TGS`), and arbitrary global map combos via `ets2-realism compose-local`.
**Current focus:** Phase 13 — Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike

## Current Position

Phase: 13 (Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike) — EXECUTING
Plan: 6 of 6
Status: Phase complete — ready for verification
Last activity: 2026-12-20 — Phase 13 execution started

Progress: [█████░░░░░] 50%

## Performance Metrics

### v2.0 Current Milestone
- Total plans completed: 11 (`0/15` v2.0 requirements across Phases 11–14)

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 11. Patch Drift & Refresh | 0/TBD | - | - |
| 12. Coach Speed Audit | 0/TBD | - | - |
| 13. Phase B Spike | 0/TBD | - | - |
| 14. Phase B Cutover | 0/TBD | - | - |
| 11 | 5 | - | - |
| 12 | 6 | - | - |

### Shipped Baselines (Archived)
- **v1.1:** 27 plans (`20/20` reqs, `~9.4h`, `~21 min`/plan across Phases 6–10)
- **v1.0:** 21 plans (`24/24` reqs, `~10.3h`, `~29 min`/plan across Phases 1–5)

**Per-Plan Metrics:**

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 11 P01 | 8 min | 2 tasks | 2 files |
| Phase 11 P02 | 8 min | 2 tasks | 3 files |
| Phase 11 P03 | 9 min | 2 tasks | 2 files |
| Phase 11 P04 | 6 min | 2 tasks | 3 files |
| Phase 11 P05 | 23 min | 3 tasks | 4 files |
| Phase 13 P01 | 12 min | 3 tasks | 3 files |
| Phase 13 P02 | 9 min | 3 tasks | 2 files |
| Phase 13 P03 | 15 min | 3 tasks | 2 files |
| Phase 13 P04 | 22 min | 3 tasks | 4 files |
| Phase 13 P05 | 17 min | 3 tasks | 7 files |
| Phase 13 P06 | 19 min | 3 tasks | 4 files |

## Accumulated Context

### Decisions

Full historical decision log lives in [.planning/PROJECT.md](PROJECT.md) and [.planning/MILESTONES.md](MILESTONES.md).
Key v2.0 planning decisions from [SUMMARY.md](research/SUMMARY.md):
- Zero new PyPI dependencies for v2.0 (`uv.lock` untouched; stdlib + Pydantic v2 only)
- Native Valve `steamcmd_linux.tar.gz` + `lib32gcc-s1` (no third-party SteamCMD Actions or Docker)
- Dual-mode headless Steam auth (post-bootstrap inline 30s TOTP primary; `config.vdf` secondary) with strict 4-key update VDFs outside `contentfolder`
- Offline `PATCH` (Phase 11) and `COACH` (Phase 12) precede mandatory multi-day hidden-item spike (Phase 13) before live Friday cutover (Phase 14)
- [Phase 13]: Preserved unpacked versions.sii + universal/ (layout='dir') as default and added deterministic versions.sii + universal.zip (layout='zip') via write_deterministic_zip() alongside it (D-04)
- [Phase 13]: Implemented dedicated KeyValues tokenizer for parse_vdf_publishedfileid() so quoted 'publishedfileid' text inside multiline changenotes cannot spoof parsed Workshop IDs
- [Phase 13]: Excluded SEEDED_LOCKFILE_SOURCES Core entries (AL/BA/ME/RS/RU/TR/XK) from publish/gate.py runtime fallback counts so committed state/prices.lock.json passes cleanly while enforcing exact >6 runtime Core fallback blocking (D-07)
- [Phase 13]: Enforced fail-closed UTF-8 no-BOM parsing across all 4 anomaly gate JSON inputs and strict bool/non-negative-int validation for POSIX exit code 1 mapping at CLI boundary (D-08)
- [Phase 13]: Dual-mode SteamCMD runner preserves post-bootstrap TOTP primary while adding isolated 0700 temp HOME config_vdf fallback (D-02, T-13-13)
- [Phase 13]: SteamCmdPublishReceipt.ok requires 5-part proof: bootstrap==0, exit==0, Success. without ERROR!/FAILED (, non-command-echo publishedfileid, and post-run VDF parity (D-03, T-13-14)
- [Phase 13]: Zero blind auth retry loops: classify Invalid Login Auth Code, Access Denied, Rate Limit Exceeded, and Cached credentials not found on single invocation (D-02, T-13-15)
- [Phase 13]: Kept EditionReleaseResult.candidate_state optional (default None) while populating both editions in run_phase_a_release() regardless of write_state for 100% Phase A compatibility (D-09)
- [Phase 13]: Accepted Mapping[Season, PublishedEditionState | None] in finalize_published_ledger() so publish/ledger.py stays strictly below publish/release.py in the acyclic import DAG (D-09)
- [Phase 13]: Pre-validated promoted CHANGELOG_{EDITION}.md sources (rejecting missing/symlinks) before writing state/published.json via crash-safe tempfile + os.replace() (T-13-19)
- [Phase 13]: Enforced Ruff RUF022 isort-style __all__ ordering across the 82-export ets2_realism.publish barrel and updated test_workflow_summary.py accordingly
- [Phase 13]: Passed runner=subprocess.run, clock=time.time, sleeper=time.sleep explicitly from _handle_publish_steamcmd_run() into run_steamcmd_publish() so runtime monkeypatching works cleanly
- [Phase 13]: Synchronized docs/CLI_REFERENCE.md in Wave 4 for all 4 new publish subcommands, receipt-summary, Exit Code 2, and STEAM_* env vars while deferring the relative WORKSHOP_PUBLISHING.md link to Plan 13-06
- [Phase 13]: Kept .github/workflows/workshop-spike.yml dormant by default (workflow_dispatch active, daily cron commented out, contents: read, persist-credentials: false, zero Git writes) so zero failed scheduled runs fire while workshop-sandbox is unconfigured (D-10)
- [Phase 13]: Structured docs/WORKSHOP_PUBLISHING.md local-first (zero-secret Friday 421800 GUI + local SteamCMD before optional workshop-sandbox spike) with live account 76561198446171414 protection and mandatory mod_items_data.sii backup before clearing (D-01, D-11, D-12)

### Pending Todos

None yet.

### Blockers/Concerns

- **Phase 12 pre-plan:** Lock 4 Coach edge-case policies (`GB` `60`/`70 mph`, `RO` `100`/`110`, `DE` expressway `100`/`80`, `EE` seasonal) and verify primary statute text for `AL`, `ME`, `MK`, `MD`.
- **Phase 13 pre-plan:** Confirm Steam publisher account & auth mode (`STEAM_SHARED_SECRET` TOTP vs `STEAM_CONFIG_VDF`), pin 40-char `actions/download-artifact@v4` SHA, and empirically prove `universal.zip` vs `universal/` + `421800` re-adoption.
- **Phase 14 pre-plan:** Confirm `master` branch protection behavior for `finalize-release` ledger commits and live `workshop-summer`/`workshop-winter` GitHub Environments.

## Deferred Items

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| *(none)* | | | | |

## Session Continuity

Last session: 2026-12-20T13:21:44.889Z
Stopped at: Completed 13-06-PLAN.md
Resume file: .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-CONTEXT.md
Next action: Plan Phase 13 (`/gsd-plan-phase 13`)
