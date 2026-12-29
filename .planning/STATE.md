---
gsd_state_version: "1.0"
milestone: v2.1
milestone_name: Local ProMods Sync, Global 225-Country Coach Realism & Python 3.14 Branch Coverage
current_phase: 18
current_phase_name: Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish
status: executing
stopped_at: Completed 18-05-PLAN.md
last_updated: "2026-12-29T13:39:46.978Z"
last_activity: 2026-12-29
last_activity_desc: Completed 18-04-PLAN.md (Python 3.14 sysmon branch coverage 89.91% & Python 3.12 compat / PY314-01, PY314-02)
state_head: b89222032dffacca760da0b41a9f463fe7afb489
progress:
  total_phases: 4
  completed_phases: 3
  total_plans: 21
  completed_plans: 21
  percent: 99
---

# Project State

## Project Reference

See: [.planning/PROJECT.md](PROJECT.md) (updated 2026-12-29), [.planning/ROADMAP.md](ROADMAP.md), [.planning/REQUIREMENTS.md](REQUIREMENTS.md), and [.planning/MILESTONES.md](MILESTONES.md)

**Core value:** One public, open-source (`MIT` / `CC BY 4.0`), reproducible pipeline generating bug-free **Summer** and **Winter** ETS2 `1.62+` country realism mods and Zero-DDS multi-currency gas-station totems — preserving map-mod geometry, zones, and regions cleanly across Vanilla+DLC, ProMods (`EU + ME + MA + TGS`), and arbitrary global map combos via `ets2-realism compose-local`.
**Current focus:** Phase ETS2R-18 — Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish

## Current Position

Phase: ETS2R-18 (Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish) — EXECUTING
Plan: 5 of 5
Status: Executing Phase ETS2R-18
Last activity: 2026-12-29 — Completed 18-04-PLAN.md (Python 3.14 sysmon branch coverage 89.91% & Python 3.12 compat)

Progress: [█████████░] 99%

## Performance Metrics

### v2.1 Velocity
- Total plans completed: 18
- Average duration: ~15 min active (~18 min wall)
- Total execution time: ~3.5 hours active (~4.1 hours wall)

### Shipped Baselines (Archived)
- **v2.0:** 27 plans (`61` tasks, `15/15` reqs, `~6.8h`, `~15 min`/plan across Phases 11–14.1)
- **v1.1:** 27 plans (`20/20` reqs, `~9.4h`, `~21 min`/plan across Phases 6–10)
- **v1.0:** 21 plans (`24/24` reqs, `~10.3h`, `~29 min`/plan across Phases 1–5)

**Per-Plan Metrics:**

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 15 P01 | 9min | 2 tasks | 23 files |
| Phase 15 P02 | 4min | 2 tasks | 32 files |
| Phase 15 P03 | 5 min | 2 tasks | 48 files |
| Phase 15 P04 | 5min | 2 tasks | 68 files |
| Phase 15 P05 | 11min | 2 tasks | 4 files |
| Phase 15 P06 | 44min | 2 tasks | 5 files |
| Phase 16 P01 | 9min | 2 tasks | 2 files |
| Phase 16 P02 | 22min | 2 tasks | 3 files |
| Phase 16 P03 | 16min | 2 tasks | 4 files |
| Phase 16 P04 | 9min | 2 tasks | 3 files |
| Phase 16 P05 | 4min | 2 tasks | 3 files |
| Phase ETS2R-17 P01 | 18min | 2 tasks | 6 files |
| Phase ETS2R-17 P02 | 11min | 2 tasks | 2 files |
| Phase ETS2R-17 P03 | 28min | 2 tasks | 4 files |
| Phase ETS2R-17 P04 | 21min | 2 tasks | 3 files |
| Phase ETS2R-17 P05 | 26min | 2 tasks | 4 files |
| Phase ETS2R-18 P01 | 13min | 3 tasks | 7 files |
| Phase ETS2R-18 P02 | 24min | 2 tasks | 2 files |
| Phase 18 P03 | 9min | 3 tasks | 7 files |
| Phase 18 P04 | 94min | 2 tasks | 5 files |
| Phase 18 P05 | 47min | 3 tasks | 11 files |

## Accumulated Context

### Decisions

Full historical decision log lives in [.planning/PROJECT.md](PROJECT.md) and [.planning/MILESTONES.md](MILESTONES.md).
Key v2.1 architectural decisions locked during research/roadmapping:
- Pure stdlib `publish/smoke_probe.py` (`urllib.request` + `ssl`) preserves `publish/ -/-> {httpx, fetch}` AST DAG wall with zero new PyPI dependencies.
- CLI-injected `ProModsBuildCallback` from `cli/publish_cmd.py` preserves `publish/ -/-> merge/` AST DAG wall; ProMods sync state lives in gitignored `state/promods_published.local.json`, keeping `state/published.json` Vanilla-only (`schema_version: 1`).
- Programmatic `170` unaudited non-European territories (`ALL_225_ISO2S - AUDITED_EUROPEAN_ISO2S`, `55 + 170 = 225`) audited across Phase 15 regional waves (`22` ProMods non-EU + `148` global) with zero `CC BY-SA`/`ODbL` taint.
- `[tool.coverage.run] branch = true` without hardcoded `core = "sysmon"` in `pyproject.toml`, `COVERAGE_CORE=sysmon` on Python 3.14 CI `quality`, and un-instrumented `compat-py312` CI job.
- [Phase 15]: Honored KZ national intercity bus ceiling (90/100/110 km/h, PDD s. 10.3) and aligned 3-class motorway.urban_limit == motorway.limit on all 20 motorway-bearing ProMods non-EU territories while preserving 50 on GL/PS (D-01, D-05, D-06)
- [Phase 15]: Applied India MoRTH S.O. 1522(E) M3 coach limits (60/90/100 km/h, mw.u=100 lockstep) with car/truck frozen across all 32 GCC/Asia files (15-02)
- [Phase 15]: Applied French DOM sovereign Code de la Route Art. R413-10 parity (80/90/100 matching FR) to GP, MQ, GF while keeping autonomous overseas ordinances distinct (D-03)
- [Phase 15]: Applied PR Ley 22-2000 Art. 5.02(f) (-10 mph -> 35/45/55 mph), AR Ley 24.449 Art. 51 (90/90/100), and strict D-03 heavy-vehicle fallbacks on DM (30 mph) and VC (25 mph) with mw.u lockstep and 14 mph units <= 75 (D-03, D-04, D-07)
- [Phase 15]: Applied French DOM sovereign Code de la Route Art. R413-10 parity to Reunion (RE 80/90/100) and Mayotte (YT 80/90/90 capped at car 90 with mw.u=90 lockstep) while preserving autonomous Pacific ordinances (NC, PF), AU ADR 65/00, NZ 90 km/h, EAC PSV 80 km/h, RW 60 km/h, SADC 100 km/h, and LR mph <= 75 (15-04)
- [Phase 15]: Synced data/laws/speed_audit_allowlist.json via live read-only audit osm-speeds (11 car + 119 bus = 130 entries; 0 unacknowledged bus alerts across all 225 territories) preserving all 44 existing entries byte-for-byte
- [Phase 15]: Completed 3-dict 225/225 Coach pin architecture (55 EU + 22 ProMods non-EU + 148 Global Rest) and exact boundary negative checks in tests/test_coach_speed_limits.py
- [Phase 15]: Kept Core _COACH_POLICY_HIGHLIGHT and render_description_txt() byte-identical (D-11) while updating ProMods (EU + ME + MA + TGS) and Combo (225/225) description.txt highlights
- [Phase 15]: Expanded docs/USER_GUIDE.md §7 with a compact 6-region non-EU speed-limiter summary table (15 rows <= 20) and transparent D-03 fallback disclosure plus 225/225 README Coach bullet (D-12)
- [Phase 16]: Implemented pure stdlib + pydantic leaf src/ets2_realism/publish/smoke_probe.py with positional-only SteamWebApiPostTransport, shared _execute_single_probe_attempt(), _NoRedirectHandler 3xx blocking, 256 KiB bounded reads, and Retry-After budget clamping <= 45.0s (16-01)
- [Phase 16]: Extended SteamCmdPublishReceipt (schema_version 1) with optional smoke_probe and strict-probe ok invariant, exported all 15 smoke_probe symbols in RUF022 order from publish/__init__.py, and wired pre-TOTP baseline capture + post-shred bounded polling into run_steamcmd_publish() (16-02)
- [Phase 16]: Wired sanitized allowlisted smoke_probe Markdown telemetry across receipt-summary, pr-body, and alert-issue in workflow_summary.py and integrated offline-by-default smoke_probe orchestration, zero-HTTP dry-run/skip bypasses, strict partial-edition isolation, and text/JSON telemetry into local_sync.py (16-03)
- [Phase 16]: Added standalone publish smoke-probe CLI subcommand, tri-state --smoke-probe/--no-smoke-probe/--strict-smoke-probe flags on publish local-sync (default enabled) and steamcmd-run (default disabled), and 100% live-parser-synced docs/CLI_REFERENCE.md (16-04)
- [Phase 16]: Forwarded warn-only --smoke-probe to publish steamcmd-run in phase-a-release.yml (Summer/Winter) and workshop-spike.yml (publish-sandbox) with zero --strict-smoke-probe, zero STEAM_WEB_API_KEY, and untouched hard-failure workshop-publish-alert gating locked by workflow contract tests (16-05)
- [Phase ETS2R-17]: Defined ProModsEditionStatus in publish/promods_sync.py so local_sync.py imports promods_sync.py unidirectionally with zero circular imports
- [Phase ETS2R-17]: Kept _VersionedEditionState private in publish/ledger.py so ledger.__all__ remains lexicographically sorted while LocalProModsEditionState reuses resolve_next_package_version()
- [Phase ETS2R-17]: Supported both legacy ProModsSyncConfig positional invocation and explicit keyword-only parameters in run_local_promods_sync() for Wave 1 tracer compatibility and Wave 3 local_sync.py integration
- [Phase ETS2R-17]: Isolated Tier 3 gh downloads and ephemeral ProMods builds inside per-run ExitStack TemporaryDirectory scopes with unconditional finally cleanup
- [Phase ETS2R-17]: Preserved byte-identical render_local_sync_summary_text() on sync_scope='core' while rendering Scope, SKIPPED (promods-only) gate verdict, ProMods Editions:, and ProMods Ledger: whenever ProMods runs
- [Phase ETS2R-17]: Finalized Core ledger, prices.lock.json, changelogs, and opt-in Git commit/push strictly on core_ok before running ProMods on sync_scope='all', then combined ok = core_ok and promods_ok
- [Phase ETS2R-17]: Guarded optional _ResolvedBundlePaths.snapshots_dir against symlinks/junctions while deferring fail-closed SHA256SUMS.txt checks to resolve_promods_snapshots() so Core-only stub fixtures remain green
- [Phase ETS2R-17]: Resolved _resolve_sync_scope() and _resolve_smoke_probe_flags() before reading env vars so contradictory flag combinations fail fast with exit code 1
- [Phase ETS2R-17]: Gated STEAM_PROMODS_SUMMER_ITEM_ID, STEAM_PROMODS_WINTER_ITEM_ID, and ETS2_MOD_DIR reads strictly on sync_scope in {'promods', 'all'} so ambient or malformed ProMods env vars never affect Core-only runs (D-02)
- [Phase ETS2R-17]: Asserted report.validation_ok inside _build_promods_for_local_sync() before constructing frozen ProModsBuildOutput(validation_ok=True), preserving publish/ -/-> merge/ AST DAG isolation
- [Phase ETS2R-17]: Validated all four JSON boolean settings upfront via Resolve-JsonBoolSetting in scripts/local_workshop_sync.ps1 so string/integer type mistakes fail fast even when CLI switches override scope or smoke-probe mode
- [Phase ETS2R-17]: Scoped Core-only pre-flight ProMods item ID uniqueness checks in local_workshop_sync.ps1 to explicit CLI -ProModsItemId parameters so ambient env/JSON ProMods IDs never affect Core-only runs (D-02)
- [Phase ETS2R-18]: Preserved format_plain_text_changenote() ValueError rejection on empty/whitespace-only inputs while fixing _MD_ITALIC_ASTERISK_RE to preserve extension/filename globs (18-01)
- [Phase ETS2R-18]: Simplified all 3 Python < 3.12 getattr(..., 'is_junction', None) helpers (publish/_io.py, validate/workshop.py, vfs/dir_archive.py) to direct path.is_junction() while preserving independent 1-line subpackage helpers and AST DAG walls (18-01)
- [Phase ETS2R-18]: Used a single batched PowerShell scriptblock harness via _run_pwsh_redirected() for WR-04/WR-05 so explicit -Switch:$false overrides evaluate natively while running all 6 subcases in one pwsh invocation (18-02)
- [Phase 18]: Set job-level UV_PYTHON: '3.14' across every job in phase-a-release.yml, osm-speed-audit.yml, and workshop-spike.yml alongside ci.yml quality/compat-py312
- [Phase 18]: Closed 73 missing branches and 85 missing statements across publish/{vdf,promods_sync,local_sync,smoke_probe} and validate/{workshop,_contents,_manifest} purely via 6 offline unit tests (89.28% -> 89.91% Python 3.14 sysmon line+branch coverage, zero pragmas or src/ changes, 1,205/1,205 passing on both Python 3.14.6 and Python 3.12.13)
- [Phase 18]: Bumped package version atomically to 2.1.0 across pyproject.toml, src/ets2_realism/__init__.py, and uv.lock (self-version-only offline diff), refactored version tests to dynamic tomllib + AST fallback checks, synced all 6 USER_DOCS + test_docs_sync.py, and verified ets2_country_realism-2.1.0-py3-none-any.whl across 5 external-CWD CLI smoke commands on both Python 3.14.6 and Python 3.12.13 (18-05)

### Pending Todos

- *(none)*

### Blockers/Concerns

- *(none — empirical Python 3.14.6 sysmon combined line+branch coverage reached 89.91% [90% display, +4.91pp above 85% CI floor, 0 CoverageWarning] and all 1,205 offline tests pass un-instrumented on Python 3.12.13)*

## Deferred Items

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| *(none)* | | | | |

## Session Continuity

Last session: 2026-12-29T13:39:46.094Z
Stopped at: Completed 18-05-PLAN.md
Resume file: None
Next action: Execute 18-05-PLAN.md (Wave 4)
