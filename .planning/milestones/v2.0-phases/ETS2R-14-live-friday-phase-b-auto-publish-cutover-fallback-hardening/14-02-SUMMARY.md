---
phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
plan: 02
subsystem: publish
tags: [publish, ledger, workflow_summary, alert-issue, pr-body, tdd, security]

# Dependency graph
requires:
  - phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
    provides: "allow_core_anomalies and overridden_anomaly_reasons on AnomalyGateReport (14-01)"
  - phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
    provides: "Selective PublishedLedger finalizer (publish/ledger.py) and sanitized workflow summary renderers (publish/workflow_summary.py)"
provides:
  - "promote_candidates_without_receipts opt-in-off Phase A handoff mode on finalize_published_ledger() in publish/ledger.py (D-10, D-11)"
  - "Cycle-free DEFAULT_ALERT_ISSUE_MAX_CHARS and render_publish_alert_issue_markdown() plus optional Phase B context kwargs on render_release_pr_body_markdown() in publish/workflow_summary.py (D-09, D-11, D-12)"
affects: [14-03, 14-04, 14-05]

# Actuals (#2632, #3968)
actuals:
  tokens: 13029
  tasks: 2
  commits: 4
  plan_head_before: 14a6a47d1ffa53004674143c8565572135c1b6df
  plan_head_after: 24a31d7365de9db565c15541e738524119fb2b9b

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Mutually exclusive Phase A handoff vs receipt-gated Phase B ledger advancement sharing pre-validated symlink-safe atomic changelog promotion"
    - "TYPE_CHECKING-guarded cross-module typing in publish/workflow_summary.py to prevent circular imports with publish/gate.py"
    - "Allowlisted receipt summary rendering excluding raw SteamCMD diagnostics/logs with line-boundary truncation <= 58,000 chars and LF-only output"

key-files:
  created: []
  modified:
    - src/ets2_realism/publish/ledger.py
    - src/ets2_realism/publish/workflow_summary.py
    - tests/test_publish_ledger.py
    - tests/test_workflow_summary.py

key-decisions:
  - "Added keyword-only promote_candidates_without_receipts=False to finalize_published_ledger(), rejecting non-empty receipts with ValueError while reusing existing symlink/junction/escape checks and atomic temp+os.replace() writes"
  - "Guarded AnomalyGateReport, GateFinding, and LedgerFinalizationResult imports strictly under if TYPE_CHECKING: inside publish/workflow_summary.py to keep publish/gate.py <-> publish/workflow_summary.py 100% cycle-free"
  - "Restricted alert-issue and PR receipt summaries to allowlisted metadata (edition, status, publishedfileid, auth_mode, layout, exit codes, auth_failure_reason, sanitized error_summary), excluding receipt.diagnostics and raw SteamCMD logs"

patterns-established:
  - "Phase A Handoff vs Phase B Receipt Exclusivity: promote_candidates_without_receipts=True raises ValueError whenever any receipt is supplied so failed Phase B editions can never be silently advanced"
  - "Zero-Cycle Summary Formatting: publish/workflow_summary.py imports publish/gate.py and publish/ledger.py exclusively under TYPE_CHECKING while keeping 1-arg render_release_pr_body_markdown() and 6-key render_release_github_outputs() byte-identical"

requirements-completed: [PUB-06, PUB-07]

coverage:
  - id: D1
    description: "finalize_published_ledger(..., promote_candidates_without_receipts=True) promotes changed candidate editions and symlink-safe CHANGELOG_{EDITION}.md files atomically when receipts is empty, handles mixed snapshot-only and idempotent retention cleanly, and raises ValueError if combined with non-empty receipts"
    requirement: PUB-06
    verification:
      - kind: unit
        ref: "tests/test_publish_ledger.py#test_tracer_finalize_ledger_phase_a_handoff_promotes_editions_and_changelogs"
        status: pass
      - kind: unit
        ref: "tests/test_publish_ledger.py#test_finalize_ledger_phase_a_handoff_rejects_non_empty_receipts_without_mutating_files"
        status: pass
      - kind: unit
        ref: "tests/test_publish_ledger.py#test_finalize_ledger_phase_a_handoff_mixed_changed_and_snapshot_only_editions"
        status: pass
      - kind: unit
        ref: "tests/test_publish_ledger.py#test_finalize_ledger_phase_a_handoff_retains_identical_candidate_and_rejects_symlink_changelog"
        status: pass
    human_judgment: false
  - id: D2
    description: "finalize_published_ledger(..., promote_candidates_without_receipts=False) preserves selective Phase B advancement strictly for receipt.ok == True editions while retaining failed editions atomically for idempotent retry"
    requirement: PUB-06
    verification:
      - kind: unit
        ref: "tests/test_publish_ledger.py#test_finalize_ledger_cloud_phase_b_partial_failure_advances_only_succeeded_edition"
        status: pass
    human_judgment: false
  - id: D3
    description: "render_publish_alert_issue_markdown() renders a sanitized, length-bounded (<= 58,000 chars, LF-only) workshop-publish-alert issue body covering gate findings, overridden anomalies, 0/1/2 receipts, ledger status, job outcomes, and sanitized run URL with zero raw SteamCMD logs or secrets"
    requirement: PUB-06
    verification:
      - kind: unit
        ref: "tests/test_workflow_summary.py#test_render_publish_alert_issue_markdown_gate_receipts_ledger_and_no_raw_logs"
        status: pass
      - kind: unit
        ref: "tests/test_workflow_summary.py#test_render_publish_alert_issue_markdown_sanitizes_injections_and_truncates_cleanly"
        status: pass
    human_judgment: false
  - id: D4
    description: "render_release_pr_body_markdown() stays byte-identical for 1-arg Phase A callers while supporting optional Phase B context (gate_report, finalization_result, receipts, cloud_phase_b_enabled, run_url), render_release_github_outputs() preserves its exact 6-key contract, and publish/workflow_summary.py introduces zero circular imports or print/logging calls"
    requirement: PUB-07
    verification:
      - kind: unit
        ref: "tests/test_workflow_summary.py#test_publish_workflow_summary_zero_circular_imports_exports_and_purity"
        status: pass
      - kind: unit
        ref: "tests/test_workflow_summary.py#test_render_release_pr_body_markdown_backward_compat_and_phase_b_modes"
        status: pass
      - kind: integration
        ref: "uv run --offline python -u -m pytest -q tests/test_publish_ledger.py tests/test_workflow_summary.py tests/test_cli_scaffold.py -m \"not live_network and not local_ets2 and not local_promods\" (70 passed)"
        status: pass
    human_judgment: false

# Metrics
duration: 12min
completed: 2026-12-21
status: complete
---

# Phase 14 Plan 02: Ledger Handoff & Sanitized Alert/PR Summary Renderers Summary

**Added opt-in-off Phase A candidate handoff (`promote_candidates_without_receipts=True`) to `publish/ledger.py` (`D-10`, `D-11`) and cycle-free sanitized `workshop-publish-alert` issue + Phase B PR body renderers to `publish/workflow_summary.py` (`D-09`, `D-11`, `D-12`) under strict RED→GREEN TDD.**

## Performance

- **Duration:** 12 min
- **Started:** 2026-12-21T17:19:00Z
- **Completed:** 2026-12-21T17:31:06Z
- **Tasks:** 2 (1 tracer + 1 auto, both strict TDD)
- **Files modified:** 4 (`src/ets2_realism/publish/ledger.py`, `src/ets2_realism/publish/workflow_summary.py`, `tests/test_publish_ledger.py`, `tests/test_workflow_summary.py`)

## Accomplishments

- Extended `finalize_published_ledger()` in `src/ets2_realism/publish/ledger.py` with `promote_candidates_without_receipts: bool = False`, enabling opt-in-off Phase A candidate advancement and symlink-safe atomic `CHANGELOG_{EDITION}.md` promotion when `receipts` is empty while rejecting any non-empty `receipts` sequence with `ValueError` and preserving `schema_version: 1`.
- Preserved exact selective Cloud Phase B ledger finalization (`promote_candidates_without_receipts=False`): Summer `ok=True` + Winter `ok=False` advances only Summer and promotes only `CHANGELOG_SUMMER.md`, retaining Winter at its prior ledger state for idempotent retry.
- Added `DEFAULT_ALERT_ISSUE_MAX_CHARS = 58_000` and `render_publish_alert_issue_markdown()` in `src/ets2_realism/publish/workflow_summary.py` with `TYPE_CHECKING`-guarded `AnomalyGateReport` / `LedgerFinalizationResult` imports (zero circular imports with `publish/gate.py`), `_sanitize_markdown_inline()` neutralization across all dynamic fields, strict allowlisted receipt summaries (excluding `receipt.diagnostics` and raw SteamCMD logs), and LF-only line-boundary truncation (`<= max_chars`).
- Extended `render_release_pr_body_markdown()` with optional keyword-only Phase B context (`gate_report`, `finalization_result`, `receipts`, `cloud_phase_b_enabled`, `run_url`) while keeping single-argument Phase A output and the 6-key `render_release_github_outputs()` contract byte-identical to Phase 13.
- Verified `70 passed` across `tests/test_publish_ledger.py`, `tests/test_workflow_summary.py`, and `tests/test_cli_scaffold.py`, zero circular imports across all 3 import orderings, zero `ruff check`/`ruff format`/`basedpyright` issues, and untouched `pyproject.toml` / `uv.lock`.

## TDD RED / GREEN / REFACTOR Evidence

- **Task 1 (Tracer — `publish/ledger.py`):**
  - **RED (`6d0c26f`):** Added 5 failing tests in `tests/test_publish_ledger.py` covering the Phase A handoff end-to-end tracer, non-empty receipt conflict guard, mixed changed vs snapshot-only editions, idempotent retention + symlink changelog guard, and Cloud Phase B partial failure. Executed with `--junitxml=.gsd/tdd-evidence/14-02/task1-red.xml` (`5 failed, 9 passed`, `exitCode=1`, `TypeError` on missing `promote_candidates_without_receipts` parameter). Validated via `gsd-tools.cjs check tdd-red-evidence` -> `RED_EVIDENCE_OK`.
  - **GREEN (`aa523e4`):** Implemented `promote_candidates_without_receipts: bool = False` and its conflict guard inside `src/ets2_realism/publish/ledger.py`. Verified `32 passed` (`tests/test_publish_ledger.py` + `tests/test_cli_scaffold.py`), `ruff check`, `ruff format --check`, and `basedpyright` (`0 errors, 0 warnings, 0 notes`). Tracer gate passed end-to-end (`⚡ Tracer verified end-to-end — expanding`).
  - **REFACTOR:** None required.
- **Task 2 (`publish/workflow_summary.py`):**
  - **RED (`d31b4cd`):** Added 4 failing tests in `tests/test_workflow_summary.py` covering circular-import AST checks & domain purity, alert-issue rendering across 0/1/2 receipts with zero raw SteamCMD logs, injection neutralization + truncation caps + `max_chars` validation, and `render_release_pr_body_markdown()` backward compatibility + Phase B success/partial/blocked modes. Executed with `--junitxml=.gsd/tdd-evidence/14-02/task2-red.xml` (`4 failed, 34 passed`, `exitCode=1`, `AttributeError` / `TypeError`). Validated via `gsd-tools.cjs check tdd-red-evidence` -> `RED_EVIDENCE_OK`.
  - **GREEN (`24a31d7`):** Implemented `DEFAULT_ALERT_ISSUE_MAX_CHARS`, `render_publish_alert_issue_markdown()`, and optional Phase B kwargs on `render_release_pr_body_markdown()` with `TYPE_CHECKING`-only imports of `publish/gate.py` and `publish/ledger.py`. Verified zero circular imports in all 3 import orderings, `56 passed` (`tests/test_workflow_summary.py` + `tests/test_cli_scaffold.py`), `ruff check`, `ruff format --check`, and `basedpyright` (`0 errors, 0 warnings, 0 notes`).
  - **REFACTOR:** None required.

## Task Commits

Each task was committed atomically in strict TDD order (`test` preceding `feat`):

1. **Task 1 (RED): Phase A handoff ledger promotion & partial-failure tests** - `6d0c26f` (`test(14-02)`)
2. **Task 1 (GREEN): Phase A handoff mode in `finalize_published_ledger()`** - `aa523e4` (`feat(14-02)`)
3. **Task 2 (RED): Alert-issue and Phase B PR renderer tests** - `d31b4cd` (`test(14-02)`)
4. **Task 2 (GREEN): Cycle-free alert-issue and Phase B PR body renderers** - `24a31d7` (`feat(14-02)`)

**Plan metadata:** recorded in final `docs(14-02)` commit.

## Files Created/Modified

- `src/ets2_realism/publish/ledger.py` - Added `promote_candidates_without_receipts: bool = False`, non-empty receipts conflict guard, and Phase A handoff edition promotion branch reusing symlink-safe atomic changelog promotion.
- `src/ets2_realism/publish/workflow_summary.py` - Added `DEFAULT_ALERT_ISSUE_MAX_CHARS`, `render_publish_alert_issue_markdown()`, optional Phase B kwargs on `render_release_pr_body_markdown()`, and `TYPE_CHECKING`-guarded imports of `publish/gate.py` and `publish/ledger.py`.
- `tests/test_publish_ledger.py` - Added 5 unit tests covering Phase A handoff promotion, receipt conflict rejection, mixed snapshot-only updates, idempotent retention + symlink rejection, and Cloud Phase B partial failure.
- `tests/test_workflow_summary.py` - Added 4 unit tests covering circular-import/purity invariants, sanitized alert-issue rendering & truncation caps, zero raw SteamCMD log leakage, and Phase A/B PR body rendering.

## Decisions Made

- Kept `AnomalyGateReport`, `GateFinding`, and `LedgerFinalizationResult` imports strictly under `if TYPE_CHECKING:` inside `publish/workflow_summary.py` so `publish/gate.py` can continue top-level importing `load_fetch_summary_json` with zero circular imports.
- Excluded `receipt.diagnostics` completely from `render_publish_alert_issue_markdown()` and `render_release_pr_body_markdown()` so public GitHub issues and PRs emit only sanitized allowlisted receipt metadata (`edition`, `status`, `publishedfileid`, `auth_mode`, `layout`, exit codes, `auth_failure_reason`, sanitized `error_summary`).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `publish/ledger.py` (`promote_candidates_without_receipts`) and `publish/workflow_summary.py` (`render_publish_alert_issue_markdown`, Phase B `render_release_pr_body_markdown`) are locked, typed, cycle-free, and verified offline — ready for Plan `14-03` (`publish/local_sync.py`, barrel exports in `publish/__init__.py`, CLI wiring in `cli/publish_cmd.py`, and Windows launchers) and Plan `14-04` (`.github/workflows/phase-a-release.yml` 4-job refactor).

## Self-Check: PASSED

- All 4 modified files verified present on disk (`src/ets2_realism/publish/ledger.py`, `src/ets2_realism/publish/workflow_summary.py`, `tests/test_publish_ledger.py`, `tests/test_workflow_summary.py`).
- All 4 TDD commits verified as ancestors of `HEAD` (`6d0c26f`, `aa523e4`, `d31b4cd`, `24a31d7`) with `test(14-02)` preceding `feat(14-02)`.
- Combined offline verification passed (`70 passed`, zero circular imports, `ruff check`, `ruff format --check`, `basedpyright`, `git diff --exit-code pyproject.toml uv.lock`).

---
*Phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening*
*Completed: 2026-12-21*
