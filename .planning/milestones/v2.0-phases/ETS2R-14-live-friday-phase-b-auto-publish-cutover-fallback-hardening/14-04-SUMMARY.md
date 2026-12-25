---
phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
plan: 04
subsystem: ci
tags: [github-actions, workflow, steamcmd, phase-b, security, secret-isolation, fallback-pr, alert-issue]

# Dependency graph
requires:
  - phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
    provides: "allow_core_anomalies gate override partitioning and cached_login SteamCMD primitives (14-01)"
  - phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
    provides: "Phase A handoff ledger promotion and cycle-free alert-issue/Phase B PR summary renderers (14-02)"
  - phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
    provides: "CLI wiring for gate --allow-core-anomalies, steamcmd-run --release-summary, finalize-ledger --phase-a-handoff, and format-summary --mode alert-issue / pr-body (14-03)"
provides:
  - "Hardened 4-job opt-in Phase A->B Friday 06:00 UTC workflow in .github/workflows/phase-a-release.yml (build-and-validate -> publish-workshop-summer -> publish-workshop-winter -> finalize-release)"
  - "Job-scoped workflow security, trigger, and secret-isolation contract tests in tests/test_publish_workflow.py preserving dormant .github/workflows/workshop-spike.yml"
affects: [14-05]

# Actuals (#2632, #3968)
actuals:
  tokens: 17749
  tasks: 2
  commits: 2
  plan_head_before: 8a0f3b18e64068e01554656ef342e43f6939ae58
  plan_head_after: 501f0a3edbfbbfedfb643c7125209dd8ca54657b

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "4-job least-privilege GitHub Actions workflow topology separating read-only build/validation, per-environment SteamCMD publish jobs, and secret-free write-scoped release finalization"
    - "Consistent opt-in vars.ENABLE_CLOUD_PHASE_B == 'true' gate across schedule and workflow_dispatch (including dry_run: true) so unconfigured Steam environments are never entered"
    - "Gate-first publish finalize-ledger guard skipping state/published.json advancement on any gate-blocked run while preserving state/prices.lock.json fallback PR commits and deduplicated workshop-publish-alert issue lifecycle"

key-files:
  created: []
  modified:
    - .github/workflows/phase-a-release.yml
    - tests/test_publish_workflow.py

key-decisions:
  - "Gated publish-workshop-summer and publish-workshop-winter consistently on vars.ENABLE_CLOUD_PHASE_B == 'true' for both schedule and workflow_dispatch (including dry_run: true) so unconfigured GitHub Environments are never activated when Cloud Phase B is disabled"
  - "Uploaded phase-a-release-bundle strictly under dist/ paths on every green build-and-validate run so finalize-release always receives dist/gate_report.json, dist/fetch_summary.json, dist/release_summary.json, and dist/prices.lock.json across changed, gate-blocked, and clean alert-auto-close runs"
  - "Guarded publish finalize-ledger --write-state strictly on GATE_ALLOWED == 'true' before branching between Cloud Phase B --receipt args and opt-in-off --phase-a-handoff so zero state/published.json fields advance on blocked runs"

patterns-established:
  - "Job-Scoped Checkout & Secret Isolation: persist-credentials: false on build-and-validate, publish-workshop-summer, and publish-workshop-winter; write permissions (contents, pull-requests, issues) and push credentials scoped strictly onto secret-free finalize-release"
  - "Per-Job Workflow Security Testing: _extract_job_block() asserts SHA-40 Action pins, zero ${{ }} in run:, zero inline Python, step-scoped STEAM_* secrets, sequential !cancelled() Winter chaining, and clean-room zero-taint hygiene across all 4 jobs"

requirements-completed: [PUB-06, PUB-07]

coverage:
  - id: D1
    description: ".github/workflows/phase-a-release.yml implements the secret-isolated 4-job opt-in Friday 06:00 UTC Phase A->B pipeline (build-and-validate -> publish-workshop-summer -> publish-workshop-winter -> finalize-release) with top-level read-only permissions, concurrency guard, and step-scoped Steam secrets"
    requirement: PUB-06
    verification:
      - kind: contract
        ref: "tests/test_publish_workflow.py#test_phase_a_workflow_triggers_top_level_permissions_concurrency_and_ci_isolation"
        status: pass
      - kind: contract
        ref: "tests/test_publish_workflow.py#test_phase_a_workflow_job1_build_and_validate_isolation_inputs_and_gate"
        status: pass
      - kind: contract
        ref: "tests/test_publish_workflow.py#test_phase_a_workflow_jobs2_and_3_workshop_publish_isolation_and_chaining"
        status: pass
    human_judgment: false
  - id: D2
    description: "finalize-release gathers 0/1/2 per-edition receipts via pattern: workshop-receipt-* and merge-multiple: true, publishes rolling snapshots-latest when gate passes, guards publish finalize-ledger --write-state on GATE_ALLOWED == 'true' first before branching between Cloud Phase B receipts and --phase-a-handoff, upserts the persistent release/phase-a-weekly PR via --body-file, and upserts/auto-closes the deduplicated workshop-publish-alert issue via native gh CLI"
    requirement: PUB-06
    verification:
      - kind: contract
        ref: "tests/test_publish_workflow.py#test_phase_a_workflow_job4_finalize_release_reconciliation_pr_and_alert_issue"
        status: pass
    human_judgment: false
  - id: D3
    description: "Safe schedule vs workflow_dispatch normalization (dry_run default true, target_edition all|summer|winter, force_publish_override default false) with zero ${{ }} in run:, 40-char SHA Action pins, UTF-8 no-BOM LF with trailing LF, zero inline Python, zero third-party SteamCMD/PR/issue Actions or Docker, zero license taint, and dormant .github/workflows/workshop-spike.yml untouched"
    requirement: PUB-07
    verification:
      - kind: contract
        ref: "tests/test_publish_workflow.py#test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene"
        status: pass
      - kind: contract
        ref: "tests/test_publish_workflow.py#test_phase_a_workflow_exists_uses_utf8_lf_trailing_lf_and_zero_taint"
        status: pass
      - kind: contract
        ref: "tests/test_publish_workflow.py#test_workshop_spike_workflow_exists_dormant_triggers_read_only_and_zero_git_writes"
        status: pass
      - kind: integration
        ref: "uv run --offline python -u -m pytest -q tests/test_publish_workflow.py && ruff check && ruff format --check && basedpyright && git diff --exit-code pyproject.toml uv.lock .github/workflows/workshop-spike.yml (12 passed)"
        status: pass
    human_judgment: false

# Metrics
duration: 6min
completed: 2026-12-21
status: complete
---

# Phase 14 Plan 04: 4-Job Opt-In Phase A->B Release Workflow & Security Contracts Summary

**Refactored `.github/workflows/phase-a-release.yml` into a secret-isolated 4-job opt-in Friday `06:00 UTC` Phase A→B pipeline (`build-and-validate` → `publish-workshop-summer` → `publish-workshop-winter` → `finalize-release`) with gate-guarded ledger finalization, persistent Release PR, and deduplicated `workshop-publish-alert` issue lifecycle, and upgraded `tests/test_publish_workflow.py` to job-scoped `_extract_job_block()` security contracts while keeping `.github/workflows/workshop-spike.yml` untouched.**

## Performance

- **Duration:** 6 min
- **Started:** 2026-12-21T18:31:49Z
- **Completed:** 2026-12-21T18:37:21Z
- **Tasks:** 2 (1 tracer + 1 auto)
- **Files modified:** 2 (`.github/workflows/phase-a-release.yml`, `tests/test_publish_workflow.py`)

## Accomplishments

- Refactored `.github/workflows/phase-a-release.yml` (UTF-8 no-BOM LF with trailing LF, zero `${{ }}` inside `run:`, zero inline Python, 40-char SHA-pinned Actions reused verbatim from `workshop-spike.yml`):
  - **Top-level:** `schedule` (`cron: "0 6 * * 5"`) + `workflow_dispatch` (`dry_run` default `true`, `target_edition` `all|summer|winter` default `all`, `force_publish_override` default `false`), top-level `permissions: { contents: read }`, and `concurrency: { group: phase-a-release, cancel-in-progress: false }`.
  - **Job 1 (`build-and-validate`):** Read-only (`persist-credentials: false`), zero Steam secrets/environments, explicit `schedule`-vs-`workflow_dispatch` input normalization, offline quality gates (without `--cov`), live `fetch --lock-path dist/prices.lock.json`, read-only `publish release` (no `--write-state`), `validate workshop --json`, `validate local`, `audit taint`, `registry snapshot-verify`, `publish gate` (`--allow-core-anomalies` only on `force_publish_override`), and `phase-a-release-bundle` upload strictly under `dist/`.
  - **Jobs 2 & 3 (`publish-workshop-summer`, `publish-workshop-winter`):** Gated consistently on `vars.ENABLE_CLOUD_PHASE_B == 'true'` and `gate_allowed == 'true'`, chained sequentially via `needs: [build-and-validate, publish-workshop-summer]` with `!cancelled()` so a Summer failure never skips Winter, `environment: workshop-{summer,winter}`, `persist-credentials: false`, step-scoped `STEAM_*` secrets, `vars.WORKSHOP_LAYOUT || 'dir'` & `vars.STEAM_AUTH_MODE || 'totp'` validated with bash `case`, dry-run safe `steamcmd-prep` preview, conditional native `steamcmd_linux.tar.gz` + `steamcmd-run --release-summary`, and receipt-only `workshop-receipt-{summer,winter}` uploads.
  - **Job 4 (`finalize-release`):** Runs when `!cancelled() && build-and-validate == 'success' && effective_dry_run != 'true'` with job-scoped `contents: write`, `pull-requests: write`, `issues: write` and zero Steam secrets/environments; gathers 0/1/2 receipts via `pattern: workshop-receipt-*` + `merge-multiple: true`, updates rolling `snapshots-latest` when gate passes, guards `publish finalize-ledger --write-state` strictly on `GATE_ALLOWED == 'true'` before branching between Cloud Phase B receipts and `--phase-a-handoff`, upserts persistent `release/phase-a-weekly` PR via `gh pr --body-file`, and upserts/auto-closes the deduplicated `workshop-publish-alert` issue via native `gh issue`.
- Upgraded `tests/test_publish_workflow.py` with `_extract_job_block()` job-scoped security, trigger, checkout-hygiene, secret-isolation, step-ordering, and clean-room zero-taint assertions across all 4 jobs while confirming `.github/workflows/workshop-spike.yml` remains 100% untouched (`D-16`).
- Verified `12 passed` in `tests/test_publish_workflow.py`, `ruff check`, `ruff format --check`, `basedpyright` (`0 errors, 0 warnings, 0 notes`), and `git diff --exit-code pyproject.toml uv.lock .github/workflows/workshop-spike.yml`.

## Task Commits

Each task was committed atomically:

1. **Task 1 (Tracer): Refactor `.github/workflows/phase-a-release.yml` into 4-job opt-in Phase A->B pipeline** - `e4c6f79` (`feat(14-04)`)
2. **Task 2: Upgrade `tests/test_publish_workflow.py` to 4-job security contracts** - `501f0a3` (`test(14-04)`)

**Plan metadata:** recorded in final `docs(14-04)` commit.

## Files Created/Modified

- `.github/workflows/phase-a-release.yml` - Hardened 4-job opt-in Phase A→B Friday `06:00 UTC` workflow with isolated SteamCMD environments, gate-guarded selective ledger finalization, persistent Release PR, and deduplicated `workshop-publish-alert` issue + auto-close.
- `tests/test_publish_workflow.py` - Job-scoped `_extract_job_block()` security, trigger, SHA-pin, checkout-hygiene, and secret-isolation contract tests across all 4 jobs and dormant `workshop-spike.yml`.

## Decisions Made

- Uploaded `phase-a-release-bundle` unconditionally on every passing `build-and-validate` run (strictly under `dist/` subpaths with `if-no-files-found: ignore`) so `finalize-release` never fails trying to download the bundle during gate-blocked fallback runs or clean no-op alert-issue auto-close runs.
- Enforced `GATE_ALLOWED == 'true'` before invoking `publish finalize-ledger --write-state` inside `finalize-release` so zero fields of `state/published.json` (including `snapshot_sha256`) advance on any gate-blocked run while still allowing `state/prices.lock.json` updates to land on the fallback PR.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- None.

## User Setup Required

None - Cloud Phase B remains strictly opt-in behind repository variable `vars.ENABLE_CLOUD_PHASE_B == 'true'` (`D-01`), keeping the maintainer's primary Steam account untouched unless explicitly enabled with dedicated `workshop-summer` / `workshop-winter` GitHub Environments.

## Next Phase Readiness

- `.github/workflows/phase-a-release.yml` and `tests/test_publish_workflow.py` are verified offline and green — ready for final Plan `14-05` (`docs/WORKSHOP_PUBLISHING.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md` synchronization and full Phase 14 regression verification).

## Self-Check: PASSED

- Both modified files verified present on disk (`.github/workflows/phase-a-release.yml`, `tests/test_publish_workflow.py`).
- Both task commits verified as ancestors of `HEAD` (`e4c6f79`, `501f0a3`).
- Offline verification passed (`12 passed` in `tests/test_publish_workflow.py`, `ruff check`, `ruff format --check`, `basedpyright`, and `git diff --exit-code pyproject.toml uv.lock .github/workflows/workshop-spike.yml`).

---
*Phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening*
*Completed: 2026-12-21*
