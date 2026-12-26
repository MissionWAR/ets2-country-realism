---
gsd_state_version: "1.0"
milestone: v2.1
milestone_name: Local ProMods Sync, Global 225-Country Coach Realism & Python 3.14 Branch Coverage
current_phase: 15
current_phase_name: Global 225/225 Coach (`bus`) Speed-Limit Audit
status: planning
stopped_at: Phase 15 context gathered
last_updated: "2026-12-26T14:52:29.113Z"
last_activity: 2026-12-26
last_activity_desc: Roadmap created for milestone v2.1 (Phases 15–18, 16/16 requirements mapped)
state_head: 0696f795776143e26b67c76dc44142f6db5c50c0
progress:
  total_phases: 4
  completed_phases: 0
  total_plans: 6
  completed_plans: 0
  percent: 0
---

# Project State

## Project Reference

See: [.planning/PROJECT.md](PROJECT.md) (updated 2026-12-26), [.planning/ROADMAP.md](ROADMAP.md), [.planning/REQUIREMENTS.md](REQUIREMENTS.md), and [.planning/MILESTONES.md](MILESTONES.md)

**Core value:** One public, open-source (`MIT` / `CC BY 4.0`), reproducible pipeline generating bug-free **Summer** and **Winter** ETS2 `1.62+` country realism mods and Zero-DDS multi-currency gas-station totems — preserving map-mod geometry, zones, and regions cleanly across Vanilla+DLC, ProMods (`EU + ME + MA + TGS`), and arbitrary global map combos via `ets2-realism compose-local`.
**Current focus:** Milestone v2.1 — Phase 15: Global 225/225 Coach (`bus`) Speed-Limit Audit

## Current Position

Phase: 15 (Global 225/225 Coach (`bus`) Speed-Limit Audit) — READY TO EXECUTE
Plan: 0 of TBD in current phase
Status: Ready to discuss/plan
Last activity: 2026-12-26 — Roadmap created for milestone v2.1 (Phases 15–18, 16/16 requirements mapped)

Progress: [░░░░░░░░░░] 0%

## Performance Metrics

### v2.1 Velocity
- Total plans completed: 0
- Average duration: —
- Total execution time: 0.0 hours

### Shipped Baselines (Archived)
- **v2.0:** 27 plans (`61` tasks, `15/15` reqs, `~6.8h`, `~15 min`/plan across Phases 11–14.1)
- **v1.1:** 27 plans (`20/20` reqs, `~9.4h`, `~21 min`/plan across Phases 6–10)
- **v1.0:** 21 plans (`24/24` reqs, `~10.3h`, `~29 min`/plan across Phases 1–5)

## Accumulated Context

### Decisions

Full historical decision log lives in [.planning/PROJECT.md](PROJECT.md) and [.planning/MILESTONES.md](MILESTONES.md).
Key v2.1 architectural decisions locked during research/roadmapping:
- Pure stdlib `publish/smoke_probe.py` (`urllib.request` + `ssl`) preserves `publish/ -/-> {httpx, fetch}` AST DAG wall with zero new PyPI dependencies.
- CLI-injected `ProModsBuildCallback` from `cli/publish_cmd.py` preserves `publish/ -/-> merge/` AST DAG wall; ProMods sync state lives in gitignored `state/promods_published.local.json`, keeping `state/published.json` Vanilla-only (`schema_version: 1`).
- Programmatic `170` unaudited non-European territories (`ALL_225_ISO2S - AUDITED_EUROPEAN_ISO2S`, `55 + 170 = 225`) audited across Phase 15 regional waves (`22` ProMods non-EU + `148` global) with zero `CC BY-SA`/`ODbL` taint.
- `[tool.coverage.run] branch = true` without hardcoded `core = "sysmon"` in `pyproject.toml`, `COVERAGE_CORE=sysmon` on Python 3.14 CI `quality`, and un-instrumented `compat-py312` CI job.

### Pending Todos

- *(none)*

### Blockers/Concerns

- *(none — empirical Python 3.14 combined line+branch coverage % will be measured at the start of Phase 18 to target `>= 87%` against the `85%` CI floor)*

## Deferred Items

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| *(none)* | | | | |

## Session Continuity

Last session: 2026-12-26T12:57:25.494Z
Stopped at: Phase 15 context gathered
Resume file: None
Next action: /gsd-discuss-phase 15
