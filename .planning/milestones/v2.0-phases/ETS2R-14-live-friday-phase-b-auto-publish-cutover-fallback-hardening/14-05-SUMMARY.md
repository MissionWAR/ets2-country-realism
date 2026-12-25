---
phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
plan: 05
subsystem: docs
tags: [docs, cli-reference, runbook, architecture, task-scheduler, contract-tests, verification-gate]

# Dependency graph
requires:
  - phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
    provides: "publish/local_sync.py, RUF022 publish/__init__.py barrel, Phase 14 CLI flags, and scripts/local_workshop_sync.{ps1,cmd} (14-03)"
  - phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
    provides: "4-job opt-in Phase A->B workflow in .github/workflows/phase-a-release.yml and job-scoped workflow tests (14-04)"
provides:
  - "100% live-parser-synchronized docs/CLI_REFERENCE.md covering all 7 publish subcommands (incl. publish local-sync) and Phase 14 flags/env vars"
  - "Updated local-first + Windows Task Scheduler + opt-in Cloud Phase B operator runbook in docs/WORKSHOP_PUBLISHING.md preserving primary account 76561198446171414 protection and mod_items_data.sii backup warning"
  - "Synchronized docs/ARCHITECTURE.md reflecting 4-job opt-in Phase A->B pipeline, publish/local_sync.py, and workshop-publish-alert lifecycle"
  - "Aligned cross-cutting contract tests in tests/test_publish_gate.py, tests/test_publish_workflow.py, and tests/test_workflow_summary.py"
  - "Verified full Phase 14 offline release gate (1,015 passed, 91.44% sysmon coverage >= 85%, 0 lint/format/type/taint issues, PS1_AST_OK, frozen uv.lock and dormant workshop-spike.yml)"
affects: []

# Actuals (#2632, #3968)
actuals:
  tokens: 20386
  tasks: 3
  commits: 2
  plan_head_before: 0c7ab7ed38585476dd2c0614fec48a8f6d2e1c77
  plan_head_after: a3588b09d18619b2623dc5c8c1a85924557f53c8

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Live build_parser() parity enforcement across all 7 publish subcommands and 19 publish local-sync flags via tests/test_docs_sync.py"
    - "Local-first runbook ordering (Easy Local Friday Upload -> Opt-In Cloud Phase B -> Optional Cloud Hidden-Item Spike) with explicit same-user Task Scheduler and mod_items_data.sii backup guardrails"

key-files:
  created: []
  modified:
    - docs/CLI_REFERENCE.md
    - docs/WORKSHOP_PUBLISHING.md
    - docs/ARCHITECTURE.md
    - tests/test_publish_gate.py
    - tests/test_publish_workflow.py
    - tests/test_workflow_summary.py

key-decisions:
  - "Kept local-first 1-command publish local-sync + Windows Task Scheduler guidance ahead of Opt-In Cloud Phase B and dormant workshop-sandbox spike in docs/WORKSHOP_PUBLISHING.md, preserving the mod_items_data.sii backup warning window and primary account 76561198446171414 isolation"
  - "Documented all 19 registered publish local-sync flags (including --baseline-dir) and every new Phase 14 flag on format-summary, gate, steamcmd-run, and finalize-ledger to maintain 100% live build_parser() parity"

patterns-established:
  - "Full Phase 14 Offline Release Gate: ruff check + ruff format --check + basedpyright + COVERAGE_CORE=sysmon full offline pytest (--cov-fail-under=85) + audit taint --json (0 violations) + PowerShell AST parse (PS1_AST_OK) + frozen pyproject.toml/uv.lock/workshop-spike.yml diff check"

requirements-completed: [PUB-06, PUB-07]

coverage:
  - id: D1
    description: "docs/CLI_REFERENCE.md matches live build_parser() 100% across all 7 publish subcommands (including all 19 publish local-sync flags) and every Phase 14 flag/env var with UTF-8 no-BOM LF hygiene, zero stale tokens, and valid relative links"
    requirement: PUB-07
    verification:
      - kind: contract
        ref: "tests/test_docs_sync.py#test_cli_reference_matches_live_build_parser_version_commands_and_options"
        status: pass
      - kind: contract
        ref: "tests/test_docs_sync.py#test_user_docs_relative_markdown_links_and_anchors_resolve_on_disk"
        status: pass
    human_judgment: false
  - id: D2
    description: "docs/WORKSHOP_PUBLISHING.md preserves local-first ordering and mandatory mod_items_data.sii backup warning while documenting 1-command publish local-sync + cached_login, scripts/local_workshop_sync.{ps1,cmd}, gitignored scripts/local_workshop_sync.local.json, same-user Windows Task Scheduler (never SYSTEM, Start in = SteamCMD dir, -NoPause), opt-in Cloud Phase B (vars.ENABLE_CLOUD_PHASE_B, workshop-summer/winter, workshop-publish-alert), and primary account 76561198446171414 protection"
    requirement: PUB-06
    verification:
      - kind: contract
        ref: "tests/test_publish_workflow.py#test_workshop_publishing_runbook_exists_hygiene_sections_and_zero_taint"
        status: pass
    human_judgment: false
  - id: D3
    description: "docs/ARCHITECTURE.md documents the 4-job opt-in Phase A->B pipeline, publish/local_sync.py, cached_login, workshop-publish-alert lifecycle, and dormant workshop-spike.yml with zero stale tokens or license taint"
    requirement: PUB-07
    verification:
      - kind: contract
        ref: "tests/test_docs_sync.py#test_user_docs_contain_zero_stale_tokens_and_workstation_paths"
        status: pass
      - kind: contract
        ref: "tests/test_docs_sync.py#test_docs_document_v1_1_ci_coverage_summary_helpers_and_ast_quarantine"
        status: pass
    human_judgment: false
  - id: D4
    description: "Cross-cutting contract tests enforce all 7 publish subcommands, full publish/ AST no-print/logging purity, Phase 14 runbook tokens, and RUF022 publish/__init__.py barrel exports"
    requirement: PUB-06
    verification:
      - kind: contract
        ref: "tests/test_publish_gate.py#test_cli_publish_help_lists_all_six_subcommands_and_domain_modules_have_no_print_or_logging"
        status: pass
      - kind: contract
        ref: "tests/test_workflow_summary.py#test_publish_barrel_exports_workflow_summary_renderers"
        status: pass
    human_judgment: false
  - id: D5
    description: "Complete Phase 14 offline verification gate passes with zero regressions across lint, format, strict typing, full pytest coverage (>= 85%), zero license taint, PowerShell AST parse, and untouched pyproject.toml / uv.lock / workshop-spike.yml"
    requirement: PUB-07
    verification:
      - kind: integration
        ref: "ruff check (0), ruff format --check (167 files), basedpyright (0 errors, 0 warnings), COVERAGE_CORE=sysmon pytest -m 'not live_network and not local_ets2 and not local_promods' --cov=ets2_realism --cov-fail-under=85 (1015 passed, 35 deselected, 91.44% coverage), ets2-realism audit taint --json (233 files, 0 violations), PS1_AST_OK, git diff --exit-code pyproject.toml uv.lock .github/workflows/workshop-spike.yml"
        status: pass
    human_judgment: false

# Metrics
duration: 27min
completed: 2026-12-21
status: complete
---

# Phase 14 Plan 05: Docs Synchronization, Cross-Cutting Contracts & Offline Verification Gate Summary

**Synchronized `docs/CLI_REFERENCE.md`, `docs/WORKSHOP_PUBLISHING.md`, and `docs/ARCHITECTURE.md` with all Phase 14 deliverables (`D-01`–`D-16`), aligned cross-cutting contract tests across `test_publish_gate.py`/`test_publish_workflow.py`/`test_workflow_summary.py`, and passed the complete Phase 14 offline verification gate (`1,015 passed`, `91.44%` `sysmon` coverage, `0` lint/type/taint issues, `PS1_AST_OK`, frozen `uv.lock` & dormant `workshop-spike.yml`).**

## Performance

- **Duration:** 27 min (including 15m24s full single-threaded Windows `sysmon` coverage run)
- **Started:** 2026-12-21T18:43:05Z
- **Completed:** 2026-12-21T19:09:51Z
- **Tasks:** 3 (1 tracer + 2 auto)
- **Files modified:** 6 (`docs/CLI_REFERENCE.md`, `docs/WORKSHOP_PUBLISHING.md`, `docs/ARCHITECTURE.md`, `tests/test_publish_gate.py`, `tests/test_publish_workflow.py`, `tests/test_workflow_summary.py`)

## Accomplishments

- Synchronized `docs/CLI_REFERENCE.md` (UTF-8 no-BOM LF with trailing LF, zero stale tokens) to 100% live `build_parser()` parity across all 7 `publish` subcommands, documenting `--mode alert-issue` and Phase B `pr-body` flags on `publish format-summary`, `--allow-core-anomalies` on `publish gate`, `cached_login` + `--release-summary` on `publish steamcmd-run`, `--phase-a-handoff` on `publish finalize-ledger`, all 19 registered flags (including `--baseline-dir`) on `publish local-sync`, and `STEAM_SUMMER_ITEM_ID` / `STEAM_WINTER_ITEM_ID` / `ETS2R_STEAMCMD` environment variables.
- Updated `docs/WORKSHOP_PUBLISHING.md` preserving local-first ordering (`Easy Local Friday Upload` before `Optional Cloud Hidden-Item Spike`), primary account `76561198446171414` cloud isolation, and the mandatory `mod_items_data.sii` backup warning while adding complete guides for 1-command `ets2-realism publish local-sync` + `cached_login`, `scripts/local_workshop_sync.{ps1,cmd}`, gitignored `scripts/local_workshop_sync.local.json`, copy-paste Windows Task Scheduler registration (explicit same-user account, never `NT AUTHORITY\SYSTEM`, `Start in` = SteamCMD directory, `-NoPause`), and opt-in Cloud Phase B cutover (`vars.ENABLE_CLOUD_PHASE_B`, `workshop-summer`/`workshop-winter`, `STEAM_ITEM_ID`, `vars.STEAM_AUTH_MODE`, `vars.WORKSHOP_LAYOUT`, `workflow_dispatch` controls, persistent `release/phase-a-weekly` PR, deduplicated `workshop-publish-alert` issue, and retained dormant `workshop-spike.yml`).
- Updated `docs/ARCHITECTURE.md` to reflect the 4-job opt-in Phase A→B pipeline (`build-and-validate` → `publish-workshop-summer` → `publish-workshop-winter` → `finalize-release`), `publish/local_sync.py`, `cached_login`, `workshop-publish-alert` lifecycle, and `scripts/local_workshop_sync.{ps1,cmd}`. Tracer verification passed (`28 passed` in `test_docs_sync.py` + `test_publish_workflow.py`, `⚡ Tracer verified end-to-end — expanding`).
- Aligned cross-cutting contract tests: 7-subcommand `publish --help` + full `publish/` AST no-`print()`/no-`logging` scan in `tests/test_publish_gate.py`, full Phase 14 runbook token contract in `tests/test_publish_workflow.py`, and Phase 14 RUF022 barrel assertions (`DEFAULT_ALERT_ISSUE_MAX_CHARS`, `render_publish_alert_issue_markdown`, `run_local_workshop_sync`) in `tests/test_workflow_summary.py` (`135 passed` targeted suite).
- Passed the complete Phase 14 offline verification gate cleanly:
  - `uv run --offline ruff check` -> `All checks passed!`
  - `uv run --offline ruff format --check` -> `167 files already formatted`
  - `uv run --offline basedpyright` -> `0 errors, 0 warnings, 0 notes`
  - `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest -q -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-fail-under=85` -> **`1,015 passed, 35 deselected`**, **`91.44%`** line coverage (`16,993` statements, `1,454` missed, `24` files at `100%`)
  - `uv run --offline ets2-realism audit taint --json` -> `233` files scanned, `0` violations
  - PowerShell AST check on `scripts/local_workshop_sync.ps1` -> `PS1_AST_OK`
  - `git diff --exit-code pyproject.toml uv.lock .github/workflows/workshop-spike.yml` -> exit `0` (zero diff)

## Task Commits

Each task was committed atomically:

1. **Task 1 (Tracer): Synchronize CLI, Workshop publishing, and architecture docs** - `bf35bed` (`docs(14-05)`)
2. **Task 2: Align cross-cutting publish gate, workflow, and barrel contract tests** - `a3588b0` (`test(14-05)`)
3. **Task 3: Full Phase 14 offline verification gate** - read-only verification pass (zero code fixes required; all 7 checks exited `0`)

**Plan metadata:** recorded in final `docs(14-05)` commit.

## Files Created/Modified

- `docs/CLI_REFERENCE.md` - Synchronized all 7 `publish` subcommands (adding `publish local-sync` with all 19 flags), Phase 14 options, and Steam/local-sync env vars.
- `docs/WORKSHOP_PUBLISHING.md` - Expanded local-first runbook with 1-command `cached_login` sync, `scripts/local_workshop_sync.{ps1,cmd}`, Task Scheduler setup, and opt-in Cloud Phase B cutover.
- `docs/ARCHITECTURE.md` - Documented 4-job opt-in Phase A→B workflow, `publish/local_sync.py`, `cached_login`, `workshop-publish-alert` lifecycle, and retained dormant `workshop-spike.yml`.
- `tests/test_publish_gate.py` - Updated `publish --help` check to all 7 subcommands and expanded AST no-`print()`/no-`logging` scan across `publish/`.
- `tests/test_publish_workflow.py` - Extended runbook contract test with all Phase 14 local-sync, Task Scheduler, and opt-in Cloud Phase B tokens.
- `tests/test_workflow_summary.py` - Added `DEFAULT_ALERT_ISSUE_MAX_CHARS`, `render_publish_alert_issue_markdown`, and `run_local_workshop_sync` to barrel export verification.

## Decisions Made

- Preserved local-first ordering and primary account `76561198446171414` isolation in `docs/WORKSHOP_PUBLISHING.md` while keeping the `mod_items_data.sii` backup warning directly adjacent to its first mention.
- Documented every registered `--long-flag` on `publish local-sync` (including `--baseline-dir`) so `tests/test_docs_sync.py` continues enforcing 100% live parser parity.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- None.

## User Setup Required

None - Cloud Phase B stays opt-in (`vars.ENABLE_CLOUD_PHASE_B` unset) and local automation uses optional gitignored `scripts/local_workshop_sync.local.json`.

## Next Phase Readiness

- Phase 14 (`ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening`) is 100% complete across all 5 plans (`14-01` through `14-05`) with both `PUB-06` and `PUB-07` verified offline — ready for `/gsd-verify-work` phase verification and v2.0 milestone progression.

## Self-Check: PASSED

- All 6 modified files verified present on disk (`docs/CLI_REFERENCE.md`, `docs/WORKSHOP_PUBLISHING.md`, `docs/ARCHITECTURE.md`, `tests/test_publish_gate.py`, `tests/test_publish_workflow.py`, `tests/test_workflow_summary.py`).
- Both task commits verified as ancestors of `HEAD` (`bf35bed`, `a3588b0`).
- Complete Phase 14 offline verification gate passed (`1,015 passed`, `91.44%` coverage `>= 85%`, `ruff check`, `ruff format --check`, `basedpyright`, `0` taint violations, `PS1_AST_OK`, zero diff on `pyproject.toml`/`uv.lock`/`.github/workflows/workshop-spike.yml`).

---
*Phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening*
*Completed: 2026-12-21*
