---
phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
plan: "04"
subsystem: ci-supply-chain
tags: [github-actions, sha-pinning, zero-inline-python, publish-format-summary, audit-format-summary, contract-tests]

requires:
  - phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
    provides: publish format-summary CLI (10-01), audit format-summary CLI (10-02), and hardened ci.yml SHA pins (10-03)
provides:
  - Hardened .github/workflows/phase-a-release.yml with verified 40-char SHA pins and all 3 inline Python heredocs replaced by ets2-realism publish format-summary
  - Hardened .github/workflows/osm-speed-audit.yml with verified 40-char SHA pins, persist-credentials: false, and all 3 inline Python heredocs replaced by ets2-realism audit format-summary
  - Modernized tests/test_publish_workflow.py enforcing universal 40-char SHA pinning, zero inline Python (heredocs + python -c + python -), and checkout credential hygiene across all 3 workflows
affects: [10-05, 10-06]

actuals:
  tokens: 5200
  tasks: 3
  commits: 3

tech-stack:
  added: []
  patterns:
    - Universal workflow supply-chain contract test scanning sorted(.github/workflows/*.y*ml) for 40-char SHA pins, UTF-8 no-BOM LF hygiene, zero inline Python, and least-privilege checkout credentials

key-files:
  created: []
  modified:
    - .github/workflows/phase-a-release.yml
    - .github/workflows/osm-speed-audit.yml
    - tests/test_publish_workflow.py

key-decisions:
  - "Pinned actions/checkout@11d5960a326750d5838078e36cf38b85af677262 (# v4), astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 (# v5), and actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 (# v4) consistently across all 3 workflows (D-07)"
  - "Added persist-credentials: false to read-only osm-speed-audit.yml while deliberately keeping credentials enabled on phase-a-release.yml for git push --force origin HEAD:release/phase-a-weekly (D-08)"
  - "Eliminated all 6 inline Python heredocs across phase-a-release.yml and osm-speed-audit.yml in favor of uv run --offline ets2-realism {publish,audit} format-summary (D-02)"
  - "Kept phase-a-release.yml pytest invocation fast and un-instrumented (no --cov) while preserving all security, concurrency, and ordering invariants (D-05)"

patterns-established:
  - "Zero inline Python in .github/workflows/*.yml enforced automatically via _extract_embedded_python_snippets() catching heredocs, single/double-quoted python -c, and stdin python -"

requirements-completed: [CI-01, CI-02, CI-03]

coverage:
  - id: D1
    description: "Hardened .github/workflows/phase-a-release.yml and .github/workflows/osm-speed-audit.yml with 40-char SHA pins, persist-credentials: false on osm-speed-audit.yml, and all 6 inline Python heredocs replaced by format-summary CLI subcommands"
    requirement: "CI-01"
    verification:
      - kind: integration
        ref: "tests/test_publish_workflow.py (12 passed) + tests/test_workflow_summary.py (33 passed; 99% combined sysmon coverage)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Modernized tests/test_publish_workflow.py enforcing universal 40-char SHA pinning, zero inline Python, and least-privilege checkout credential hygiene across all 3 workflows"
    requirement: "CI-02"
    verification:
      - kind: unit
        ref: "tests/test_publish_workflow.py + tests/test_cli_scaffold.py (60 passed, 0 CoverageWarning, audit taint 0 violations)"
        status: pass
    human_judgment: false

duration: 11 min
completed: 2026-12-07
status: complete
---

# Phase 10 Plan 04: Hardened Release & Audit Workflows + Universal Workflow Contract Tests Summary

**All 3 GitHub Actions workflows pinned to immutable 40-char commit SHAs with zero inline Python heredocs across the repository (`-253` lines of embedded YAML scripts replaced by `publish format-summary` and `audit format-summary`) and universal supply-chain contract enforcement**

## Performance

- **Duration:** 11 min
- **Started:** 2026-12-07T09:37:00Z
- **Completed:** 2026-12-07T09:48:00Z
- **Tasks:** 3
- **Files modified:** 3 (`+184 / -335`)

## Accomplishments

- Hardened `.github/workflows/phase-a-release.yml` (`+8 / -175`): pinned `actions/checkout`, `astral-sh/setup-uv`, and `actions/upload-artifact` to verified 40-char SHAs, preserved push credentials for `release/phase-a-weekly` and fast un-instrumented `pytest`, and replaced all 3 inline Python heredocs with `uv run --offline ets2-realism publish format-summary`.
- Hardened `.github/workflows/osm-speed-audit.yml` (`+10 / -78`): pinned all 3 actions to the exact same 40-char SHAs, added `persist-credentials: false`, and replaced all 3 inline Python heredocs with `uv run --offline ets2-realism audit format-summary` (`github-output`, `step-summary`, `issue-body` with `--max-chars 58000`).
- Modernized `tests/test_publish_workflow.py` (`+166 / -82`): added universal `test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene()`, extended `_extract_embedded_python_snippets()` to detect heredocs + `python -c` + `python -` (backed by unit test), and updated release/audit contract tests.

## Task Commits

1. **Task 1 (Tracer):** `f95ae06` (`ci(10-04): harden phase-a-release.yml with SHA pins and publish format-summary CLI`)
2. **Task 2:** `cf836ee` (`ci(10-04): harden osm-speed-audit.yml with SHA pins, persist-credentials: false, and audit format-summary CLI`)
3. **Task 3:** `b53385a` (`test(10-04): enforce universal workflow SHA pinning, zero inline Python, and format-summary CLI contracts`)

## Verification Results

- `uv run --offline ruff check` → `All checks passed!`
- `uv run --offline ruff format --check` → `151 files already formatted`
- `uv run --offline basedpyright` → `0 errors, 0 warnings, 0 notes`
- `uv run --offline python -u -m pytest tests/test_publish_workflow.py tests/test_workflow_summary.py tests/test_cli_scaffold.py -x -v` → `60 passed in 1.59s`
- `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest ... --cov=ets2_realism.publish.workflow_summary --cov=ets2_realism.audit.workflow_summary` → `60 passed in 3.72s`, `99%` combined coverage (`publish/workflow_summary.py`: 99%, `audit/workflow_summary.py`: 100%, `0` `CoverageWarning`)
- `uv run --offline python -u -m ets2_realism.cli audit taint --json` → `PASSED` (`231` files scanned, `0` violations)

## Files Created/Modified

- `.github/workflows/phase-a-release.yml` — SHA-pinned actions and 3 `publish format-summary` invocations replacing inline heredocs.
- `.github/workflows/osm-speed-audit.yml` — SHA-pinned actions, `persist-credentials: false`, and 3 `audit format-summary` invocations replacing inline heredocs.
- `tests/test_publish_workflow.py` — Universal workflow SHA pinning, zero-inline-Python, checkout credential hygiene, and format-summary CLI contract tests.

## Decisions Made

- Kept checkout credentials enabled strictly on `phase-a-release.yml` (needed for force-pushing `release/phase-a-weekly`), while enforcing `persist-credentials: false` on read-only `ci.yml` and `osm-speed-audit.yml`.

## Deviations from Plan

None - plan executed as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

All CI/code deliverables (`CI-01`, `CI-02`, `CI-03`) are complete; ready for documentation & config refresh plans `10-05` and `10-06` (`CI-04`).

## Self-Check: PASSED

- Modified files verified on disk: `.github/workflows/phase-a-release.yml`, `.github/workflows/osm-speed-audit.yml`, `tests/test_publish_workflow.py`
- Plan commits present on branch: `f95ae06`, `cf836ee`, `b53385a`
- All linters, strict typechecks, 99% `sysmon` coverage on new modules, clean-room taint check, and 60 targeted tests passed (`0` failures).

---
*Phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs*
*Completed: 2026-12-07*
