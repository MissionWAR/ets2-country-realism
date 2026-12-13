---
gsd_state_version: "1.0"
milestone: v2.0
milestone_name: Automated Workshop Publishing, Coach Realism & Patch Future-Proofing
current_phase: 12
current_phase_name: Real-World Summer & Winter Coach (`bus`) Speed Limits Audit
status: planning
stopped_at: Phase 11 complete, ready to plan Phase 12
last_updated: "2026-12-13T16:41:46.556Z"
last_activity: 2026-12-13
last_activity_desc: Phase 11 complete, transitioned to Phase 12
state_head: c848b46c15a037c24f9c70550773fe55e35f496b
progress:
  total_phases: 4
  completed_phases: 1
  total_plans: 5
  completed_plans: 5
  percent: 25
---

# Project State

## Project Reference

See: [.planning/PROJECT.md](PROJECT.md) (updated 2026-12-13), [.planning/ROADMAP.md](ROADMAP.md), [.planning/REQUIREMENTS.md](REQUIREMENTS.md), and [.planning/MILESTONES.md](MILESTONES.md)

**Core value:** One public, open-source (`MIT` / `CC BY 4.0`), reproducible pipeline generating bug-free **Summer** and **Winter** ETS2 `1.62+` country realism mods and Zero-DDS multi-currency gas-station totems — preserving map-mod geometry, zones, and regions cleanly across Vanilla+DLC, ProMods (`EU + ME + MA + TGS`), and arbitrary global map combos via `ets2-realism compose-local`.
**Current focus:** Phase 11 — ETS2 Game-Patch Drift Detector & Baseline Refresh CLI

## Current Position

Phase: 12 — Real-World Summer & Winter Coach (`bus`) Speed Limits Audit
Plan: Not started
Status: Ready to plan
Last activity: 2026-12-13 — Phase 11 complete, transitioned to Phase 12

Progress: [███░░░░░░░] 25%

## Performance Metrics

### v2.0 Current Milestone
- Total plans completed: 5 (`0/15` v2.0 requirements across Phases 11–14)

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 11. Patch Drift & Refresh | 0/TBD | - | - |
| 12. Coach Speed Audit | 0/TBD | - | - |
| 13. Phase B Spike | 0/TBD | - | - |
| 14. Phase B Cutover | 0/TBD | - | - |
| 11 | 5 | - | - |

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

## Accumulated Context

### Decisions

Full historical decision log lives in [.planning/PROJECT.md](PROJECT.md) and [.planning/MILESTONES.md](MILESTONES.md).
Key v2.0 planning decisions from [SUMMARY.md](research/SUMMARY.md):
- Zero new PyPI dependencies for v2.0 (`uv.lock` untouched; stdlib + Pydantic v2 only)
- Native Valve `steamcmd_linux.tar.gz` + `lib32gcc-s1` (no third-party SteamCMD Actions or Docker)
- Dual-mode headless Steam auth (post-bootstrap inline 30s TOTP primary; `config.vdf` secondary) with strict 4-key update VDFs outside `contentfolder`
- Offline `PATCH` (Phase 11) and `COACH` (Phase 12) precede mandatory multi-day hidden-item spike (Phase 13) before live Friday cutover (Phase 14)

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

Last session: 2026-12-13T16:18:15.272Z
Stopped at: Phase 11 complete, ready to plan Phase 12
Resume file: .planning/ROADMAP.md
Next action: Review roadmap and begin Phase 11 (`/gsd-discuss-phase 11` or `/gsd-plan-phase 11`)
