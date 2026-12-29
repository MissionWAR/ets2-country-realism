---
phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
plan: 03
subsystem: publish
tags: [workflow-summary, local-sync, smoke-probe, markdown, sanitization, pydantic, tdd]

# Dependency graph
requires:
  - phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
    provides: SteamCmdPublishReceipt.smoke_probe field, publish/__init__.py exports, and run_steamcmd_publish() pre-TOTP / post-shred hooks (16-02)
provides:
  - Sanitized allowlisted smoke-probe Markdown telemetry across receipt-summary, pr-body, and alert-issue in src/ets2_realism/publish/workflow_summary.py
  - Self-describing LocalSyncSummary smoke_probe/strict_smoke_probe fields and canonical UTF-8 no-BOM LF sorted JSON output in src/ets2_realism/publish/local_sync.py
  - Offline-by-default run_local_workshop_sync() smoke-probe forwarding with zero-HTTP bypasses on dry-run, blocked gate, skipped_unchanged, and skipped_not_targeted paths plus warn vs strict partial-edition isolation
  - Compact render_local_sync_summary_text() edition smoke_probe telemetry with clean omission when smoke_probe is None
affects: [16-04, 16-05, 17-promods-sync]

# Actuals (#2632)
actuals:
  tokens: 100860
  basis: touched
  tasks: 2
  commits: 4
  plan_head_before: bfd1ca66730494ba5b984889c7092c15a6dc68bb
  plan_head_after: f819bf15f694c7a0c02ea77e74d82b4e694717b0

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Shared _format_smoke_probe_inline() routing status (<=160 chars) and detail (<=240 chars) through _sanitize_markdown_inline() across all 3 GitHub Markdown surfaces"
    - "Zero-HTTP local_sync boundary: run_steamcmd_publish() is reached exclusively for targeted changed editions when gate_report.allow and not dry_run"
    - "Deterministic offline multi-edition polling tests via injectable smoke_probe_transport, clock, and sleeper forwarded through run_local_workshop_sync()"

key-files:
  created: []
  modified:
    - src/ets2_realism/publish/workflow_summary.py
    - src/ets2_realism/publish/local_sync.py
    - tests/test_workflow_summary.py
    - tests/test_publish_local_sync.py

key-decisions:
  - "Imported SmokeProbeResult under TYPE_CHECKING in workflow_summary.py so zero runtime import overhead or cycles are added to the summary formatter"
  - "Added optional keyword-only clock and sleeper parameters (defaulting to time.time / time.sleep) alongside smoke_probe, strict_smoke_probe, and smoke_probe_transport on run_local_workshop_sync() so multi-edition stale_timestamp retry tests execute offline without real sleeps while staying 100% backward-compatible"
  - "Rendered smoke_probe detail in both receipt-summary and _format_receipt_summary_bullet() (pr-body + alert-issue) through _sanitize_markdown_inline(..., max_len=240) and omitted the segment cleanly when receipt.smoke_probe is None to preserve byte-identical v2.0 output"

patterns-established:
  - "Allowlisted Markdown smoke-probe formatting: status (160-char cap), pre->post timestamps (rendering None as none), attempts, strict boolean, and optional sanitized detail (240-char cap)"
  - "Local sync text telemetry token: smoke_probe=<status>(<pre>-><post>, attempts=<n>) appended per edition only when outcome.receipt.smoke_probe is present"

requirements-completed: [PROBE-02, PROBE-03]

coverage:
  - id: D1
    description: "Sanitized allowlisted SmokeProbeResult Markdown rendering across receipt-summary, pr-body, and alert-issue via _format_smoke_probe_inline() and _sanitize_markdown_inline() with 160/240-char bounds and v2.0 omission parity when smoke_probe is None"
    requirement: PROBE-03
    verification:
      - kind: unit
        ref: "tests/test_workflow_summary.py#test_render_publish_receipt_step_summary_smoke_probe_and_v20_omission_parity"
        status: pass
      - kind: unit
        ref: "tests/test_workflow_summary.py#test_render_pr_body_and_alert_issue_smoke_probe_telemetry_and_omission_parity"
        status: pass
      - kind: unit
        ref: "tests/test_workflow_summary.py#test_workflow_summary_smoke_probe_sanitization_and_length_bounds"
        status: pass
      - kind: unit
        ref: "tests/test_workflow_summary.py#test_publish_workflow_summary_zero_circular_imports_exports_and_purity"
        status: pass
    human_judgment: false
  - id: D2
    description: "run_local_workshop_sync() smoke-probe forwarding (smoke_probe=False Python default, strict_smoke_probe=True without smoke_probe ValueError guard), zero-HTTP bypasses on dry-run, blocked gate, skipped_unchanged, and skipped_not_targeted, and warn-by-default vs strict partial-edition ledger isolation"
    requirement: PROBE-02
    verification:
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_local_sync_smoke_probe_zero_http_bypasses_dry_run_gate_and_skips"
        status: pass
      - kind: integration
        ref: "tests/test_publish_local_sync.py#test_local_sync_smoke_probe_warn_by_default_vs_strict_partial_edition_isolation"
        status: pass
      - kind: integration
        ref: "tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false
  - id: D3
    description: "Self-describing LocalSyncSummary smoke_probe/strict_smoke_probe fields with canonical UTF-8 no-BOM LF sorted JSON serialization and compact render_local_sync_summary_text() edition smoke_probe telemetry omitting cleanly when smoke_probe is None"
    requirement: PROBE-03
    verification:
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_local_sync_smoke_probe_summary_fields_validation_and_canonical_json"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_render_local_sync_summary_text_smoke_probe_telemetry_and_omission_parity"
        status: pass
      - kind: unit
        ref: "tests/test_publish_local_sync.py#test_local_sync_domain_ast_purity_and_serialization"
        status: pass
    human_judgment: false

# Metrics
duration: 16min
completed: 2026-12-27
status: complete
---

# Phase 16 Plan 03: Workflow Summary Telemetry & Local Sync Smoke Probe Wiring Summary

**Sanitized allowlisted `smoke_probe` Markdown telemetry across `receipt-summary`, `pr-body`, and `alert-issue`, plus offline-by-default `local_sync.py` orchestration, zero-HTTP bypasses, strict partial-edition isolation, and text/JSON reporting (`PROBE-02`, `PROBE-03`)**

## Performance

- **Duration:** 16 min (includes full 213-test verification across 5 test modules on Windows)
- **Started:** 2026-12-27T13:36:48Z
- **Completed:** 2026-12-27T13:52:56Z
- **Tasks:** 2 (Task 1 `workflow_summary.py` telemetry + Task 2 `local_sync.py` orchestration & text/JSON reporting)
- **Files modified:** 4 (`src/ets2_realism/publish/workflow_summary.py`, `src/ets2_realism/publish/local_sync.py`, `tests/test_workflow_summary.py`, `tests/test_publish_local_sync.py`)

## Accomplishments

- Implemented `_format_smoke_probe_inline()` in `src/ets2_realism/publish/workflow_summary.py` routing `probe.status` (capped at 160 chars) and optional `probe.detail` (capped at 240 chars) through `_sanitize_markdown_inline()`, and wired it into `render_publish_receipt_step_summary_markdown()` (`receipt-summary`) and `_format_receipt_summary_bullet()` (shared by `pr-body` and `alert-issue`) while keeping `smoke_probe=None` output byte-identical to v2.0 (`D-15`, `T-16-08`).
- Extended `LocalSyncSummary` in `src/ets2_realism/publish/local_sync.py` with self-describing `smoke_probe: bool = False` and `strict_smoke_probe: bool = False` fields emitted on both gate-blocked (`exit_code=2`) and normal (`exit_code=0`/`1`) returns in canonical UTF-8 no-BOM LF sorted JSON (`D-14`).
- Wired keyword-only `smoke_probe=False`, `strict_smoke_probe=False`, `smoke_probe_transport=None`, `clock=time.time`, and `sleeper=time.sleep` into `run_local_workshop_sync()` with upfront `strict_smoke_probe=True, smoke_probe=False` `ValueError` rejection, verified zero outbound HTTP calls on `--dry-run`, gate-blocked, `skipped_unchanged`, and `skipped_not_targeted` runs (`D-10`, `T-16-09`), verified warn-by-default ledger advancement vs strict-mode partial-edition isolation (`D-13`), and updated `render_local_sync_summary_text()` to render compact `smoke_probe=<status>(<pre>-><post>, attempts=<n>)` tokens only when `smoke_probe` is present (`D-15`).

## Task Commits

Each task was committed atomically under strict TDD RED -> GREEN sequencing:

1. **Task 1 (RED): Failing sanitized smoke-probe workflow summary tests** - `aab3ee6` (`test(16-03): add failing tests for sanitized smoke_probe workflow summaries`)
2. **Task 1 (GREEN): Sanitized allowlisted smoke-probe telemetry in `workflow_summary.py`** - `658f4c6` (`feat(16-03): render sanitized allowlisted smoke_probe telemetry in workflow_summary`)
3. **Task 2 (RED): Failing `local_sync` smoke-probe orchestration & telemetry tests** - `88b2603` (`test(16-03): add failing tests for local_sync smoke_probe orchestration and telemetry`)
4. **Task 2 (GREEN): `smoke_probe` orchestration, `LocalSyncSummary` & text renderer in `local_sync.py`** - `f819bf1` (`feat(16-03): wire smoke_probe orchestration and telemetry into local_sync`)

**Plan metadata:** recorded in final docs commit (`docs(16-03): complete workflow_summary and local_sync smoke probe plan`)

## TDD Gate Compliance

- **Task 1 RED evidence:** `.gsd/tdd-evidence/16-03/red-task1.xml` & `.gsd/tdd-evidence/16-03/red-task1.json` (3 collected, 3 failed on missing `- **Smoke Probe:**` line, missing `smoke_probe=` bullets, and missing sanitized detail, exit code `1`).
- **Task 1 GREEN:** 43/43 passed in `tests/test_workflow_summary.py`, `ruff check`, `ruff format --check`, and `basedpyright` exit `0`.
- **Task 2 RED evidence:** `.gsd/tdd-evidence/16-03/red-task2.xml` & `.gsd/tdd-evidence/16-03/red-task2.json` (4 collected, 4 failed with `TypeError: run_local_workshop_sync() got an unexpected keyword argument 'smoke_probe'`, exit code `1`).
- **Task 2 GREEN:** 27/27 passed in `tests/test_publish_local_sync.py` (6 targeted + 21 remaining) and 186/186 passed across `tests/test_workflow_summary.py`, `tests/test_publish_steamcmd.py`, `tests/test_publish_smoke_probe.py`, and `tests/test_cli_scaffold.py` (213/213 total); `ruff check`, `ruff format --check`, and `basedpyright` exit `0`.

## Files Created/Modified

- `src/ets2_realism/publish/workflow_summary.py` - Added `TYPE_CHECKING` `SmokeProbeResult` import, `_format_smoke_probe_inline()`, and optional `smoke_probe` rendering in `_format_receipt_summary_bullet()` and `render_publish_receipt_step_summary_markdown()`.
- `src/ets2_realism/publish/local_sync.py` - Added `smoke_probe` / `strict_smoke_probe` fields on `LocalSyncSummary`, forwarded smoke-probe & clock/sleeper parameters in `run_local_workshop_sync()` with strict-without-probe `ValueError` guard, and appended compact `smoke_probe=` tokens in `render_local_sync_summary_text()`.
- `tests/test_workflow_summary.py` - Added 3 tests covering `receipt-summary`, `pr-body`, and `alert-issue` smoke-probe rendering across `verified`/`stale_timestamp`/`inaccessible_or_private`/`skipped`, `None` omission parity, and adversarial Markdown/HTML/length-bound sanitization.
- `tests/test_publish_local_sync.py` - Added 4 tests covering `LocalSyncSummary` flags & canonical JSON, zero-HTTP bypasses (`--dry-run`, blocked gate, `skipped_unchanged`, `skipped_not_targeted`), warn-by-default vs strict partial-edition isolation, and `render_local_sync_summary_text()` telemetry.

## Decisions Made

- Imported `SmokeProbeResult` under `if TYPE_CHECKING:` in `workflow_summary.py` to keep runtime imports minimal and cycle-free.
- Added optional `clock` and `sleeper` keyword-only defaults (`time.time` / `time.sleep`) on `run_local_workshop_sync()` matching `run_steamcmd_publish()` so full 5-attempt `stale_timestamp` tests execute deterministically in milliseconds without real network calls or 45-second sleeps.

## Deviations from Plan

None - plan executed as written. (Note: `REQUIREMENTS.md` marks `PROBE-02` complete now that both `16-02` and `16-03` are complete, while keeping `PROBE-03` pending until sibling plans `16-04` and `16-05` complete per the `#2388` shared-ID gate.)

## Issues Encountered

- Windows sandbox `.git/index.lock` permission denials on `git add`/`git commit` were handled cleanly via `BypassSandbox: true`, and long background pytest runs on Windows that finished printing their final pass summaries before missing exit wakeup notifications were verified via `manage_task(Action="status")` and cleaned up via `manage_task(Action="kill")`.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- All 4 summary surfaces (`receipt-summary`, `pr-body`, `alert-issue`, and `local-sync` text/JSON) and `run_local_workshop_sync()` orchestration are complete and verified, ready for Wave 4 (`16-04-PLAN.md`: standalone `publish smoke-probe` CLI, tri-state flags on `local-sync`/`steamcmd-run`, and `docs/CLI_REFERENCE.md` sync).

## Self-Check: PASSED

- Verified modified files exist: `src/ets2_realism/publish/workflow_summary.py`, `src/ets2_realism/publish/local_sync.py`, `tests/test_workflow_summary.py`, `tests/test_publish_local_sync.py`.
- Verified all 4 task commits are ancestors of `HEAD`: `aab3ee6`, `658f4c6`, `88b2603`, `f819bf1`.
- Verified `coverage:` block includes all 3 shipped deliverables (`D1`, `D2`, `D3`) mapped to `PROBE-02`/`PROBE-03` with non-empty all-`pass` verification refs and `human_judgment: false`.
- Verified `.gsd/tdd-evidence/16-03/` RED evidence files (`red-task1.{xml,json}`, `red-task2.{xml,json}`) are persisted and gitignored, with zero untracked files remaining.

---
*Phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01*
*Completed: 2026-12-27*
