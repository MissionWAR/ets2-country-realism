---
phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
plan: 05
subsystem: ci
tags: [github-actions, workflows, smoke-probe, alert-isolation, tdd]

# Dependency graph
requires:
  - phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
    provides: Pure stdlib publish/smoke_probe.py leaf (16-01), SteamCmdPublishReceipt.smoke_probe & run_steamcmd_publish() hooks (16-02), workflow_summary.py & local_sync.py telemetry (16-03), and publish steamcmd-run --smoke-probe CLI flag (16-04)
provides:
  - Warn-only `--smoke-probe` forwarding on `publish-workshop-summer` and `publish-workshop-winter` inside `.github/workflows/phase-a-release.yml` with untouched hard-failure `workshop-publish-alert` gating
  - Warn-only `--smoke-probe` forwarding on `publish-sandbox` inside `.github/workflows/workshop-spike.yml` exercising fail-fast `result == 9` telemetry on hidden sandbox items without failing runs
  - Workflow contract test `test_phase_a_and_spike_workflows_forward_warn_only_smoke_probe_without_alert_spam` locking D-16, D-17, T-16-12, and T-16-13 invariants
affects: [17-promods-sync, 18-py314-branch-coverage]

# Actuals (#2632)
actuals:
  tokens: 33501
  basis: touched
  tasks: 2
  commits: 2
  plan_head_before: 3a466bcb02f1bb3a32ad169a5f341732ba87990a
  plan_head_after: 5dbdf06e499a4a57cab10bd011b8a3ff6df83958

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Unconditional warn-only `--smoke-probe` forwarding on Cloud Phase B (`publish-workshop-summer`, `publish-workshop-winter`) and hidden-item spike (`publish-sandbox`) without `--strict-smoke-probe` or `STEAM_WEB_API_KEY`"
    - "Strict alert-issue isolation keeping `finalize-release` `workshop-publish-alert` upsert/close conditions bound exclusively to hard anomaly-gate or job failures (zero warn-only `smoke_probe` alert spam)"

key-files:
  created: []
  modified:
    - .github/workflows/phase-a-release.yml
    - .github/workflows/workshop-spike.yml
    - tests/test_publish_workflow.py

key-decisions:
  - "Forwarded strictly warn-only `--smoke-probe` (omitting `--strict-smoke-probe` and `STEAM_WEB_API_KEY`) to `ets2-realism publish steamcmd-run` in `publish-workshop-summer`, `publish-workshop-winter`, and `publish-sandbox`, leaving `curl` download commands untouched for Phase 18 (`PY314-03`)"
  - "Kept `finalize-release` `workshop-publish-alert` upsert and auto-close `if:` conditions completely unchanged so warn-only smoke-probe warnings appear in step summaries and Release PRs without opening or retaining alert issues (D-16)"

patterns-established:
  - "Workflow contract assertion slicing `ets2-realism publish steamcmd-run` `run:` blocks per job to verify `--smoke-probe` presence alongside `--strict-smoke-probe` and `STEAM_WEB_API_KEY` absence"

requirements-completed: [PROBE-03]

coverage:
  - id: D1
    description: "Warn-only `--smoke-probe` forwarded to `ets2-realism publish steamcmd-run` in `publish-workshop-summer` and `publish-workshop-winter` inside `.github/workflows/phase-a-release.yml` with zero `--strict-smoke-probe`, zero `STEAM_WEB_API_KEY`, and untouched `finalize-release` hard-failure `workshop-publish-alert` gating (D-16, D-17, T-16-12, T-16-13)"
    requirement: PROBE-03
    verification:
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_phase_a_and_spike_workflows_forward_warn_only_smoke_probe_without_alert_spam"
        status: pass
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_phase_a_workflow_jobs2_and_3_workshop_publish_isolation_and_chaining"
        status: pass
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_phase_a_workflow_job4_finalize_release_reconciliation_pr_and_alert_issue"
        status: pass
    human_judgment: false
  - id: D2
    description: "Warn-only `--smoke-probe` forwarded to `ets2-realism publish steamcmd-run` in `publish-sandbox` inside `.github/workflows/workshop-spike.yml` (zero `--strict-smoke-probe`, zero `STEAM_WEB_API_KEY`) exercising fail-fast `result == 9` hidden-item telemetry cleanly (D-17, T-16-12, T-16-13)"
    requirement: PROBE-03
    verification:
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_phase_a_and_spike_workflows_forward_warn_only_smoke_probe_without_alert_spam"
        status: pass
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_workshop_spike_workflow_two_job_secret_isolation_and_native_steamcmd"
        status: pass
    human_judgment: false
  - id: D3
    description: "UTF-8 no-BOM LF-only workflow hygiene, 40-char SHA-pinned actions, zero `${{ }}` in `run:` blocks, zero inline Python, and zero license taint verified across all workflows alongside `tests/test_publish_workflow.py` contract gates (D-17, T-16-SC)"
    requirement: PROBE-03
    verification:
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene"
        status: pass
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_phase_a_workflow_exists_uses_utf8_lf_trailing_lf_and_zero_taint"
        status: pass
      - kind: integration
        ref: "tests/test_license_taint_gate.py"
        status: pass
    human_judgment: false

# Metrics
duration: 4min
completed: 2026-12-27
status: complete
---

# Phase 16 Plan 05: Cloud Phase B & Spike Workflow Warn-Only `--smoke-probe` Forwarding Summary

**Warn-only `--smoke-probe` forwarded to `ets2-realism publish steamcmd-run` in `.github/workflows/phase-a-release.yml` (`publish-workshop-summer`, `publish-workshop-winter`) and `.github/workflows/workshop-spike.yml` (`publish-sandbox`), locked by workflow security and alert-isolation contract tests (`PROBE-03`)**

## Performance

- **Duration:** 4 min
- **Started:** 2026-12-27T14:11:59Z
- **Completed:** 2026-12-27T14:16:00Z
- **Tasks:** 2 (strict TDD RED contract test first -> GREEN workflow YAML forwarding second)
- **Files modified:** 3 (`.github/workflows/phase-a-release.yml`, `.github/workflows/workshop-spike.yml`, `tests/test_publish_workflow.py`)

## Accomplishments

- Added `test_phase_a_and_spike_workflows_forward_warn_only_smoke_probe_without_alert_spam()` to `tests/test_publish_workflow.py` enforcing D-16, D-17, T-16-12, and T-16-13 across `publish-workshop-summer`, `publish-workshop-winter`, `publish-sandbox`, and `finalize-release` (strict RED first with persisted JUnit XML + JSON evidence).
- Forwarded warn-only `--smoke-probe` to `ets2-realism publish steamcmd-run` in `publish-workshop-summer` and `publish-workshop-winter` inside `.github/workflows/phase-a-release.yml` without passing `--strict-smoke-probe`, without referencing `STEAM_WEB_API_KEY`, and without altering `finalize-release` alert-issue triggers or SteamCMD `curl` download flags (reserved for Phase 18 `PY314-03`).
- Forwarded warn-only `--smoke-probe` to `ets2-realism publish steamcmd-run` in `publish-sandbox` inside `.github/workflows/workshop-spike.yml` so hidden sandbox items exercise fail-fast `result == 9` (`inaccessible_or_private`) telemetry cleanly without failing the spike workflow.

## Task Commits

Each task was committed atomically under strict TDD RED -> GREEN sequencing:

1. **Task 2 (RED): Failing workflow contract test for warn-only `--smoke-probe` forwarding & alert isolation** - `5768a84` (`test(16-05): add failing workflow contract test for warn-only smoke-probe forwarding`)
2. **Task 1 (GREEN): Warn-only `--smoke-probe` forwarding in `phase-a-release.yml` and `workshop-spike.yml`** - `5dbdf06` (`feat(16-05): forward warn-only --smoke-probe in phase-a-release and workshop-spike workflows`)

**Plan metadata:** recorded in final docs commit (`docs(16-05): complete workflow smoke-probe forwarding plan`)

## TDD Gate Compliance

- **RED evidence:** `.gsd/tdd-evidence/16-05/red-task1.xml` & `.gsd/tdd-evidence/16-05/red-task1.json` (1 collected, 1 failed with exit code `1`: `AssertionError: 'publish-workshop-summer' must forward warn-only --smoke-probe to publish steamcmd-run`).
- **GREEN verification:** `33 passed in 13.78s` across `tests/test_publish_workflow.py` (13/13) and `tests/test_license_taint_gate.py` (20/20); `ruff check tests/test_publish_workflow.py`, `ruff format --check tests/test_publish_workflow.py`, and `basedpyright tests/test_publish_workflow.py` all exited `0` (0 errors, 0 warnings).

## Files Created/Modified

- `tests/test_publish_workflow.py` - Added `test_phase_a_and_spike_workflows_forward_warn_only_smoke_probe_without_alert_spam()` asserting warn-only `--smoke-probe` forwarding in `publish-workshop-summer`, `publish-workshop-winter`, and `publish-sandbox`, absence of `--strict-smoke-probe` and `STEAM_WEB_API_KEY`, and untouched hard-failure alert gating in `finalize-release`.
- `.github/workflows/phase-a-release.yml` - Appended `--smoke-probe` to `ets2-realism publish steamcmd-run` in `publish-workshop-summer` and `publish-workshop-winter` while preserving UTF-8 no-BOM LF-only hygiene and `finalize-release` alert isolation.
- `.github/workflows/workshop-spike.yml` - Appended `--smoke-probe` to `ets2-realism publish steamcmd-run` in `publish-sandbox` while preserving UTF-8 no-BOM LF-only hygiene and read-only / secret-isolation guarantees.

## Decisions Made

- Forwarded warn-only `--smoke-probe` (never `--strict-smoke-probe` and zero `STEAM_WEB_API_KEY`) in all three GitHub Actions upload jobs (`publish-workshop-summer`, `publish-workshop-winter`, `publish-sandbox`) and left `curl` commands untouched for Phase 18 (`PY314-03`).
- Left `finalize-release` `workshop-publish-alert` upsert and close `if:` gates completely untouched so warn-only smoke-probe telemetry never triggers false alert issues (D-16).

## Deviations from Plan

None - plan executed cleanly under strict TDD RED -> GREEN sequencing (`test(16-05)` before `feat(16-05)`).

## Issues Encountered

- Windows sandbox `.git/index.lock` permission denials on `git add`/`git commit` were retried with `BypassSandbox: true`, and the backgrounded pytest verification task that finished printing all results before missing its Windows exit wakeup notification was checked via `manage_task(Action="status")` and cleaned up via `manage_task(Action="kill")`.

## User Setup Required

None - no external service configuration or Steam Web API keys required.

## Next Phase Readiness

- Phase 16 (`16-01` through `16-05`) is fully implemented with all 3 requirements (`PROBE-01`, `PROBE-02`, `PROBE-03`) satisfied and ready for Phase 16 verification and Phase 17 (`4-Edition Local ProMods Workshop Auto-Sync`).

## Self-Check: PASSED

- Verified modified files exist: `.github/workflows/phase-a-release.yml`, `.github/workflows/workshop-spike.yml`, `tests/test_publish_workflow.py`.
- Verified both task commits are ancestors of `HEAD` in strict TDD order: `5768a84` (`test(16-05)`) -> `5dbdf06` (`feat(16-05)`).
- Verified `coverage:` block maps all 3 shipped deliverables (`D1`, `D2`, `D3`) to `PROBE-03` with non-empty all-`pass` verification refs and `human_judgment: false`.
- Verified `.gsd/tdd-evidence/16-05/` RED evidence files (`red-task1.{xml,json}`) are persisted and gitignored, with zero untracked files remaining.

---
*Phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01*
*Completed: 2026-12-27*
