---
gsd_state_version: "1.0"
milestone: v2.0
milestone_name: Automated Workshop Publishing, Coach Realism & Patch Future-Proofing
current_phase: "14.1"
current_phase_name: "Address v2.0 tech debt: Phase 13-14 info review items, README/ARCHITECTURE sync & release hygiene"
status: executing
stopped_at: Completed 14.1-04-PLAN.md
last_updated: "2026-12-25T19:41:48.811Z"
last_activity: 2026-12-25
last_activity_desc: Completed 14.1-01-PLAN.md
state_head: 6188ca05b73a37cdfe16a6255e5ec5ca51c3470d
progress:
  total_phases: 5
  completed_phases: 4
  total_plans: 27
  completed_plans: 26
  percent: 80
---

# Project State

## Project Reference

See: [.planning/PROJECT.md](PROJECT.md) (updated 2026-12-25), [.planning/ROADMAP.md](ROADMAP.md), [.planning/REQUIREMENTS.md](REQUIREMENTS.md), and [.planning/MILESTONES.md](MILESTONES.md)

**Core value:** One public, open-source (`MIT` / `CC BY 4.0`), reproducible pipeline generating bug-free **Summer** and **Winter** ETS2 `1.62+` country realism mods and Zero-DDS multi-currency gas-station totems — preserving map-mod geometry, zones, and regions cleanly across Vanilla+DLC, ProMods (`EU + ME + MA + TGS`), and arbitrary global map combos via `ets2-realism compose-local`.
**Current focus:** Phase 14.1 — Address v2.0 tech debt: Phase 13-14 info review items, README/ARCHITECTURE sync & release hygiene

## Current Position

Phase: 14.1 (Address v2.0 tech debt: Phase 13-14 info review items, README/ARCHITECTURE sync & release hygiene) — EXECUTING
Plan: 5 of 5
Status: Ready to execute
Last activity: 2026-12-25 — Completed 14.1-01-PLAN.md

Progress: [████████░░] 80%

## Performance Metrics

### v2.0 Current Milestone
- Total plans completed: 22 (`0/15` v2.0 requirements across Phases 11–14)

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 11. Patch Drift & Refresh | 0/TBD | - | - |
| 12. Coach Speed Audit | 0/TBD | - | - |
| 13. Phase B Spike | 0/TBD | - | - |
| 14. Phase B Cutover | 0/TBD | - | - |
| 11 | 5 | - | - |
| 12 | 6 | - | - |
| 13 | 6 | - | - |
| 14 | 5 | - | - |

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
| Phase 14 P01 | 12min | 2 tasks | 4 files |
| Phase 14 P02 | 12min | 2 tasks | 4 files |
| Phase 14 P03 | 47min | 3 tasks | 7 files |
| Phase ETS2R-14 P04 | 6min | 2 tasks | 2 files |
| Phase 14 P05 | 27min | 3 tasks | 6 files |
| Phase 14.1 P01 | 26min | 2 tasks | 9 files |
| Phase 14.1 P02 | 5min | 2 tasks | 4 files |
| Phase 14.1 P03 | 18min | 2 tasks | 2 files |
| Phase 14.1 P04 | 8min | 2 tasks | 4 files |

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
- [Phase 14]: Partitioned evaluate_publish_anomaly_gate() into overridable anomaly_findings and unconditionally blocking validator_findings (allow_core_anomalies, D-13)
- [Phase 14]: Added cached_login SteamAuthMode with SubprocessRunnerWithCwd conditional cwd propagation and steamcmd.exe +login refresh guidance without username leakage (D-05)
- [Phase 14]: Added promote_candidates_without_receipts=False to finalize_published_ledger() (rejecting non-empty receipts with ValueError) for D-10 Phase A handoff
- [Phase 14]: Guarded AnomalyGateReport and LedgerFinalizationResult under TYPE_CHECKING in publish/workflow_summary.py to prevent circular imports with publish/gate.py, and restricted alert/PR receipts to allowlisted metadata
- [Phase 14]: Implemented AST-DAG-clean publish/local_sync.py with dual-layout bundle resolution, fresh local SCS validation, idempotent SHA-256 skip, cached_login working_dir=steamcmd.parent, selective local ledger update, and opt-in allowlisted git commit/push (never --force)
- [Phase 14]: Wired publish/__init__.py in strict RUF022 3-group order and exposed Phase 14 CLI flags across local-sync, gate, steamcmd-run, finalize-ledger, and format-summary
- [Phase 14]: Authored UTF-8 no-BOM LF Windows launchers scripts/local_workshop_sync.{ps1,cmd} reading gitignored JSON via ConvertFrom-Json with forbidden secret-key rejection and -NoPause
- [Phase ETS2R-14]: Gated publish-workshop-summer and publish-workshop-winter consistently on vars.ENABLE_CLOUD_PHASE_B == 'true' across schedule and workflow_dispatch (including dry_run: true), uploaded dist/-only phase-a-release-bundle unconditionally, and guarded publish finalize-ledger --write-state on GATE_ALLOWED == 'true' first
- [Phase 14]: Synchronized CLI_REFERENCE.md (all 7 publish subcommands / 19 local-sync flags), local-first WORKSHOP_PUBLISHING.md (cached_login + Task Scheduler + opt-in Cloud Phase B), and ARCHITECTURE.md with 100% offline gate pass (1015 passed, 91.44% coverage)
- [Phase 14.1]: Extracted stdlib-only internal leaf publish/_io.py exporting non-underscore is_dir_junction, read_utf8_no_bom, write_bytes_atomic via module os.replace() to satisfy strict basedpyright and preserve ledger.os.replace crash-recovery monkeypatching
- [Phase 14.1]: Moved fail-closed UTF-8 no-BOM enforcement into workflow_summary.load_fetch_summary_json() so publish/gate.py reads fetch_summary.json strictly once, cleaned format_plain_text_changenote() signature & *italic* stripping, and guarded totp._validate_timestamp() 64-bit counter overflow with ValueError

### Pending Todos

- *(none — Phase 14 local SteamCMD updater todo closed into `.planning/todos/completed/`)*

### Blockers/Concerns

- **Phase 14 post-execution sign-offs (all complete):**
  - ✓ `14-REVIEW.md` Critical + Warning findings (`11/11`) fixed & reconciled (`14-REVIEW-FIX.md`, `14-REVIEW-DISPOSITION.md`; `14-VERIFICATION.md` fingerprint refreshed & `passed`).
  - ✓ `14-SECURITY.md` verified (`17/17` ASVS L2 threats closed, `threats_open: 0`).
  - ✓ `14-VALIDATION.md` audited (`status: validated`, `nyquist_compliant: true`).
  - ✓ `14-UAT.md` complete (`20/20 passed`, `0 issues`, `phase uat-passed 14 --require-verification` passed).

### Roadmap Evolution

- Phase 14.1 inserted after Phase 14: Address v2.0 tech debt: Phase 13-14 info review items, README/ARCHITECTURE sync & release hygiene (URGENT)

## Deferred Items

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| *(none)* | | | | |

## Session Continuity

Last session: 2026-12-25T19:41:47.671Z
Stopped at: Completed 14.1-04-PLAN.md
Resume file: None
Next action: Execute 14.1-02-PLAN.md
