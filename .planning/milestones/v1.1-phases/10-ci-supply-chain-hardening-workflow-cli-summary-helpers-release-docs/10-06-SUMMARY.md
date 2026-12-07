---
phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
plan: "06"
subsystem: release-docs
tags: [documentation, user-guide, cli-reference, architecture, v1.1-sync, build-parser]

requires:
  - phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
    provides: Hardened CI workflows, format-summary CLIs, and updated root docs (Plans 10-01 to 10-05)
provides:
  - v1.1 docs/USER_GUIDE.md with standalone wheel/uv tool/pip installation, cross-platform paths.py discovery, and --anchor-year guidance
  - v1.1 docs/CLI_REFERENCE.md synchronized programmatically against live build_parser() (18 leaf commands, 149 options)
  - v1.1 docs/ARCHITECTURE.md reflecting modular cli/, stdlib-only paths.py, _ets2_realism_data, 3-module single-pass validate/, 5-stage merge/compose.py, 6-stage concurrent fetch/pipeline.py, quarantined workflow_summary.py, and SHA-pinned zero-inline-Python CI
affects: []

actuals:
  tokens: 8200
  tasks: 3
  commits: 3

tech-stack:
  added: []
  patterns:
    - Programmatic CLI reference parity against live argparse build_parser() and cross-doc UTF-8/LF/link/anchor/stale-token validation

key-files:
  created: []
  modified:
    - docs/USER_GUIDE.md
    - docs/CLI_REFERENCE.md
    - docs/ARCHITECTURE.md

key-decisions:
  - "Verified every leaf subcommand (18) and option (149) in docs/CLI_REFERENCE.md directly against live build_parser() so CLI docs have zero drift from code (D-10)"
  - "Eliminated all hardcoded personal workstation paths (D:\\SteamLibrary, D:\\ETS2Data), stale 0.1.0 / monolithic cli.py references, and retired Tier 2 portal names across all 5 user/contributor docs (D-10)"

patterns-established:
  - "Cross-doc automated audit checking UTF-8 no-BOM LF hygiene, zero stale tokens/workstation paths, disk-resolved relative Markdown links, and valid GFM intra-document #anchors"

requirements-completed: [CI-04]

coverage:
  - id: D1
    description: "v1.1 docs/USER_GUIDE.md refreshed with standalone installation, _ets2_realism_data, paths.py cross-platform discovery, and --anchor-year guidance"
    requirement: "CI-04"
    verification:
      - kind: integration
        ref: "Task 1 & Task 3 cross-doc hygiene/stale-token/link/anchor verification (TASK1_VERIFY_OK + ALL_5_DOCS_HYGIENE_STALE_LINKS_AND_ARCH_CHECKS_PASSED)"
        status: pass
    human_judgment: false
  - id: D2
    description: "v1.1 docs/CLI_REFERENCE.md synchronized against live build_parser() covering all 18 leaf commands and 149 options including publish/audit format-summary, --anchor-year, and --max-workers"
    requirement: "CI-04"
    verification:
      - kind: integration
        ref: "Task 2 live build_parser() parity check (PER_SECTION_SYNC_OK: 18 leaf commands, 149 options verified)"
        status: pass
    human_judgment: false
  - id: D3
    description: "v1.1 docs/ARCHITECTURE.md refreshed with modular cli/, paths.py, _ets2_realism_data, 3-module validate/, 5-stage compose.py, 6-stage concurrent fetch/pipeline.py, quarantined workflow_summary.py, sysmon coverage, and SHA-pinned CI"
    requirement: "CI-04"
    verification:
      - kind: integration
        ref: "Task 3 cross-doc check (ALL_5_DOCS_HYGIENE_STALE_LINKS_AND_ARCH_CHECKS_PASSED + ALL_INTRA_DOC_GFM_ANCHORS_VALID) + audit taint --json (0 violations)"
        status: pass
    human_judgment: false

duration: 15 min
completed: 2026-12-07
status: complete
---

# Phase 10 Plan 06: Full v1.1 `docs/` Refresh (`USER_GUIDE.md`, `CLI_REFERENCE.md`, `ARCHITECTURE.md`) Summary

**Refreshed `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md` (18 leaf commands / 149 options verified against live `build_parser()`), and `docs/ARCHITECTURE.md` for v1.1 with zero stale versions, monolithic `cli.py`, retired portals, or hardcoded workstation paths across all 5 project docs**

## Performance

- **Duration:** 15 min
- **Started:** 2026-12-07T09:56:00Z
- **Completed:** 2026-12-07T10:11:18Z
- **Tasks:** 3
- **Files modified:** 3 (`+463 / -274`)

## Accomplishments

- Refreshed `docs/USER_GUIDE.md` (`+82 / -47`): led with standalone installation (`uv tool install`, `pip install`, `.whl`), documented `_ets2_realism_data` resolution and CWD-relative writes, separated `From Source / Contributors`, documented `paths.py` cross-platform Steam/ETS2 discovery (`winreg`, `SHGetKnownFolderPath`, bounded `1 MiB` UNC-rejecting `libraryfolders.vdf`, Linux XDG/Flatpak/Snap/Proton, macOS), and documented `--anchor-year` (`1970..2100`) and `--snapshot` mutual exclusion.
- Synchronized `docs/CLI_REFERENCE.md` (`+263 / -142`) programmatically against live `build_parser()` across all 18 leaf commands and 149 options: updated version to `1.1.0`, bundled `None` read-only defaults, `--anchor-year` across all 5 commands, `--max-workers` (`1..16`, default `8`) on `fetch`, and full subsections for `publish format-summary` and `audit format-summary`.
- Refreshed `docs/ARCHITECTURE.md` (`+118 / -85`): documented modular 12-module `cli/` package (`cli/audit_cmd.py` sole `audit/` importer), stdlib-only leaf `paths.py`, Hatchling `_ets2_realism_data`, `64 KiB` `read_stream_bounded()`, 3-module single-pass `validate/`, 5-stage `merge/compose.py`, 6-stage concurrent `fetch/pipeline.py` (5 active Tier 2 portals, dual-regime FX `excluded_providers`), quarantined `publish/workflow_summary.py` & `audit/workflow_summary.py`, SHA-pinned zero-inline-Python workflows, `COVERAGE_CORE=sysmon` (`branch = false`), 3-header `uv.lock` GPL-free gate, and live module counts (`90` src modules, `52` test modules).

## Task Commits

1. **Task 1 (Tracer):** `e5358d2` (`docs(10-06): refresh USER_GUIDE.md for v1.1 standalone install, auto-discovery, and --anchor-year`)
2. **Task 2:** `b55360c` (`docs(10-06): synchronize CLI_REFERENCE.md with live v1.1 build_parser()`)
3. **Task 3:** `ec00bd6` (`docs(10-06): refresh ARCHITECTURE.md for v1.1 modular architecture and hardened CI`)

## Verification Results

- Live `build_parser()` parity check on `docs/CLI_REFERENCE.md` → `PER_SECTION_SYNC_OK: 18 leaf commands, 149 options verified`
- Cross-doc hygiene, stale-token, disk link, GFM `#anchor`, and architecture audit across all 5 docs (`README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`) → `ALL_5_DOCS_HYGIENE_STALE_LINKS_AND_ARCH_CHECKS_PASSED`, `ALL_INTRA_DOC_GFM_ANCHORS_VALID`
- `uv run --offline python -u -m ets2_realism.cli audit taint --json` → `PASSED` (`231` files scanned, `0` violations)

## Files Created/Modified

- `docs/USER_GUIDE.md` — Standalone installation, cross-platform discovery, generic placeholders, `--anchor-year`.
- `docs/CLI_REFERENCE.md` — Full v1.1 CLI reference synced against live `build_parser()`.
- `docs/ARCHITECTURE.md` — Full v1.1 modular architecture, DAG/AST isolation walls, concurrent pipeline, and hardened CI.

## Decisions Made

- Enforced zero occurrences of `0.1.0`, `cli.py`, `D:\`, `ETS2Data`, and all 5 retired Tier 2 portals across all 5 project docs.

## Deviations from Plan

None - plan executed as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

All 6 plans of Phase 10 (Waves 1–4) are complete; ready for Phase 10 verification gates (`verify_phase_goal`, `code_review_gate`, `regression_gate`, `gsd-verifier`, `phase.complete`).

## Self-Check: PASSED

- Modified files verified on disk: `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`
- Plan commits present on branch: `e5358d2`, `b55360c`, `ec00bd6`
- All 5 docs passed UTF-8/LF/link/anchor/stale-token checks, live `build_parser()` parity, and clean-room `audit taint`.

---
*Phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs*
*Completed: 2026-12-07*
