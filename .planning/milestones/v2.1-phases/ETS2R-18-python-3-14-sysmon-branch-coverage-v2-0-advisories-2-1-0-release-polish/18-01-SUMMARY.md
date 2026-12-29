---
phase: 18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish
plan: 01
subsystem: publishing-and-ci
tags: [vdf, regex, junction, pathlib, github-actions, steamcmd, tdd, py314-03]

# Dependency graph
requires:
  - phase: 14.1-v2-0-tech-debt
    provides: "publish/_io.py internal leaf, workshop-spike.yml bounded SteamCMD curl retries"
  - phase: 17-4-edition-local-promods-workshop-auto-sync
    provides: "promods_sync.py is_dir_junction monkeypatch seams and profile='promods' VDF pipeline"
provides:
  - "Glob-safe, linear-time _MD_ITALIC_ASTERISK_RE in src/ets2_realism/publish/vdf.py preserving (*.sii)/(*.sui)/*.scs/*.zip/*.json globs"
  - "Direct path.is_junction() delegation across publish/_io.py, validate/workshop.py, and vfs/dir_archive.py with zero dead callable() branches"
  - "Dedicated tests/test_publish_vdf.py regression suite (28 parametrized glob/italic cases, edge/idempotency, junction True/False, AST zero-getattr guard)"
  - "Bounded --retry 3 --retry-delay 5 --max-time 60 SteamCMD curl downloads on both phase-a-release.yml publish jobs locked by job-scoped workflow tests"
affects: [18-03, 18-04, 18-05]

# Actuals (#2632)
actuals:
  tokens: 30000
  basis: touched
  tasks: 3
  commits: 6
  plan_head_before: 94e3a61870a436099bcbe8ccbf4aee322952dada
  plan_head_after: 027330457a46ecbd25d38a942c31a761656a8d0d

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Anchored lookaround italic regex (?<![\\w/\\\\*])\\*(?![\\s.])([^*\n]+?)(?<=[^\\s/\\\\*])\\*(?![\\w/\\\\*]|\\.\\w) preventing extension-glob stripping without catastrophic backtracking"
    - "Independent 1-line path.is_junction() helpers per subpackage preserving validate/ -/-> publish/ and vfs/ -/-> publish/ AST DAG walls"
    - "AST zero-getattr('is_junction') regression gate under src/ets2_realism/"

key-files:
  created:
    - tests/test_publish_vdf.py
  modified:
    - src/ets2_realism/publish/vdf.py
    - src/ets2_realism/publish/_io.py
    - src/ets2_realism/validate/workshop.py
    - src/ets2_realism/vfs/dir_archive.py
    - .github/workflows/phase-a-release.yml
    - tests/test_publish_workflow.py

key-decisions:
  - "Preserved format_plain_text_changenote() ValueError rejection on empty/whitespace-only inputs (matching existing test_publish_steamcmd.py and WorkshopUpdateVdfSpec min_length=1 contract) rather than returning ('', False)"
  - "Kept independent 1-line is_dir_junction/_is_dir_junction wrappers across publish/_io.py, validate/workshop.py, and vfs/dir_archive.py to preserve AST DAG walls and existing monkeypatch seams"

patterns-established:
  - "Glob-safe changenote italic regex locked in dedicated tests/test_publish_vdf.py"
  - "AST scan test_zero_legacy_getattr_is_junction_fallbacks_in_src preventing reintroduction of Python < 3.12 junction shims"

requirements-completed: [PY314-03]

coverage:
  - id: D1
    description: "Glob-safe, ReDoS-safe _MD_ITALIC_ASTERISK_RE preserves wildcard extension/filename globs while stripping Markdown italics, verified by 28 parametrized cases and edge/idempotency tests in tests/test_publish_vdf.py"
    requirement: "PY314-03"
    verification:
      - kind: unit
        ref: "tests/test_publish_vdf.py#test_changenote_preserves_globs_and_strips_markdown_italics"
        status: pass
      - kind: unit
        ref: "tests/test_publish_vdf.py#test_changenote_empty_whitespace_ordering_and_idempotency"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_changenote_strips_italic_asterisks_while_preserving_bullets_arithmetic_and_globs"
        status: pass
    human_judgment: false
  - id: D2
    description: "All 3 Python < 3.12 getattr(..., 'is_junction', None) helpers (publish/_io.py, validate/workshop.py, vfs/dir_archive.py) delegate directly to path.is_junction() while preserving AST DAG isolation walls and monkeypatch seams"
    requirement: "PY314-03"
    verification:
      - kind: unit
        ref: "tests/test_publish_vdf.py#test_all_three_junction_helpers_delegate_directly_to_path_is_junction"
        status: pass
      - kind: unit
        ref: "tests/test_publish_vdf.py#test_zero_legacy_getattr_is_junction_fallbacks_in_src"
        status: pass
      - kind: integration
        ref: "tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false
  - id: D3
    description: "Both publish-workshop-summer and publish-workshop-winter jobs in .github/workflows/phase-a-release.yml enforce --retry 3 --retry-delay 5 --max-time 60 on SteamCMD curl downloads, locked by job-scoped assertions"
    requirement: "PY314-03"
    verification:
      - kind: unit
        ref: "tests/test_publish_workflow.py#test_phase_a_workflow_jobs2_and_3_workshop_publish_isolation_and_chaining"
        status: pass
    human_judgment: false

# Metrics
duration: 13min
completed: 2026-12-29
status: complete
---

# Phase 18 Plan 01: v2.0 Advisory Closures Summary

**Closed all 3 minor v2.0 advisories (`PY314-03`): glob-safe `_MD_ITALIC_ASTERISK_RE` regex, direct `path.is_junction()` helpers across 3 subpackages with AST guard, and bounded `--retry 3 --retry-delay 5 --max-time 60` SteamCMD `curl` downloads in `phase-a-release.yml`.**

## Performance

- **Duration:** 13 min
- **Started:** 2026-12-29T09:58:32Z
- **Completed:** 2026-12-29T10:11:30Z
- **Tasks:** 3 (strict RED -> GREEN TDD per task)
- **Files modified:** 7 (1 created, 6 modified)

## Accomplishments
- Fixed `src/ets2_realism/publish/vdf.py::_MD_ITALIC_ASTERISK_RE` using anchored lookarounds (`(?<![\w/\\*])\*(?![\s.])([^*\n]+?)(?<=[^\s/\\*])\*(?![\w/\\*]|\.\w)`) so wildcard globs (`(*.sii) and (*.sui)`, `*.scs and *.zip`, `def/country/*.sui`, `promods-*.zip and promods-*.scs`) stay intact while standard Markdown italics (`*italic*`, `Updated *Summer*.`, `(*note*)`, `*a*`, `***bold italic***`) are stripped, verified by 28 parametrized cases and edge/idempotency tests in new `tests/test_publish_vdf.py`.
- Replaced legacy Python `< 3.12` `getattr(path, "is_junction", None)` shims with direct `return path.is_junction()` across `src/ets2_realism/publish/_io.py`, `src/ets2_realism/validate/workshop.py`, and `src/ets2_realism/vfs/dir_archive.py`, removing 3 dead `callable()` false branches ahead of Python 3.14 `--cov-branch` while keeping independent 1-line helpers, AST DAG isolation walls, and all monkeypatch seams green.
- Hardened both `publish-workshop-summer` and `publish-workshop-winter` SteamCMD `curl` downloads in `.github/workflows/phase-a-release.yml` with `--retry 3 --retry-delay 5 --max-time 60` verbatim matching `.github/workflows/workshop-spike.yml`, locked by job-scoped assertions in `tests/test_publish_workflow.py`.

## Task Commits

Each task was executed under strict RED -> GREEN TDD with atomic commits:

1. **Task 1 (RED): Changenote glob-preservation regression tests** - `7dcbe51` (`test(18-01): add failing changenote glob-preservation regression tests`) — 6 glob cases failed on HEAD before regex fix
2. **Task 1 (GREEN): Glob-safe `_MD_ITALIC_ASTERISK_RE` fix** - `a611c52` (`fix(18-01): preserve file globs in _MD_ITALIC_ASTERISK_RE`) — 31/31 changenote/italic/glob tests passed; tracer gate passed
3. **Task 2 (RED): Junction helper True/False and AST zero-getattr tests** - `5685c9d` (`test(18-01): add failing AST and behavior tests for junction helpers`) — AST test failed reporting `publish/_io.py:19`, `validate/workshop.py:86`, `vfs/dir_archive.py:25`
4. **Task 2 (GREEN): Direct `path.is_junction()` simplification** - `19c6e25` (`fix(18-01): simplify directory junction helpers to direct path.is_junction()`) — 37/37 junction/AST-DAG/changenote tests passed
5. **Task 3 (RED): Job-scoped SteamCMD `curl` retry contract test** - `c15dbb2` (`test(18-01): add failing SteamCMD curl retry contract test for phase-a-release.yml`) — failed on HEAD in `test_phase_a_workflow_jobs2_and_3_workshop_publish_isolation_and_chaining`
6. **Task 3 (GREEN): Bounded SteamCMD `curl` retries in `phase-a-release.yml`** - `0273304` (`fix(18-01): add bounded SteamCMD curl retries to phase-a-release.yml`) — 13/13 workflow contract tests passed

## Files Created/Modified
- `tests/test_publish_vdf.py` *(created)* - 28 parametrized glob/italic cases, empty/ordering/idempotency test, 3-helper junction True/False test, and AST zero-`getattr(..., "is_junction", ...)` guard.
- `src/ets2_realism/publish/vdf.py` - Updated `_MD_ITALIC_ASTERISK_RE` to preserve wildcard extension/filename globs without catastrophic backtracking.
- `src/ets2_realism/publish/_io.py` - Simplified `is_dir_junction()` to `return path.is_junction()`.
- `src/ets2_realism/validate/workshop.py` - Simplified `_is_dir_junction()` to `return path.is_junction()`.
- `src/ets2_realism/vfs/dir_archive.py` - Simplified `_is_dir_junction()` to `return path.is_junction()`.
- `.github/workflows/phase-a-release.yml` - Added `--retry 3 --retry-delay 5 --max-time 60` to both `publish-workshop-summer` and `publish-workshop-winter` SteamCMD `curl` downloads.
- `tests/test_publish_workflow.py` - Added exact job-scoped SteamCMD `curl` retry contract assertion for both `summer` and `winter` jobs.

## Decisions Made
- Preserved `format_plain_text_changenote()`'s existing `ValueError("Changenote must not be empty or whitespace-only")` contract rather than returning `("", False)` so `WorkshopUpdateVdfSpec(changenote=Field(min_length=1))` and `test_publish_steamcmd.py::test_changenote_multibyte_utf8_truncation_and_empty_rejection` remain strictly enforced.
- Retained independent 1-line junction helpers in each of `publish/_io.py`, `validate/workshop.py`, and `vfs/dir_archive.py` to satisfy AST DAG isolation walls and preserve existing `monkeypatch` seams across `test_publish_promods_sync.py`, `test_publish_ledger.py`, `test_publish_steamcmd.py`, `test_validate_workshop.py`, and `test_vfs_archives.py`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Aligned empty/whitespace changenote test assertion with existing `ValueError` contract**
- **Found during:** Task 1 (`test_changenote_empty_whitespace_ordering_and_idempotency`)
- **Issue:** Plan `<behavior>`/`<action>` text stated empty/whitespace inputs return `("", False)`, whereas `src/ets2_realism/publish/vdf.py:183-184` and existing `tests/test_publish_steamcmd.py:338-340` strictly raise `ValueError("Changenote must not be empty or whitespace-only")` to uphold `WorkshopUpdateVdfSpec(changenote=Field(min_length=1))`.
- **Fix:** Asserted `pytest.raises(ValueError, match="empty")` on `""` and `"   \n\t\n"` in `test_changenote_empty_whitespace_ordering_and_idempotency()` instead of weakening `vdf.py`'s empty-changenote guard.
- **Files modified:** `tests/test_publish_vdf.py`
- **Verification:** `tests/test_publish_vdf.py` and `tests/test_publish_steamcmd.py` both pass cleanly (`31 passed`).
- **Committed in:** `7dcbe51` (part of Task 1 RED commit)

---

**Total deviations:** 1 auto-fixed (1 Rule 1 contract alignment)
**Impact on plan:** Preserved security/validation invariant (`min_length=1` changenotes) and existing regression tests with zero scope creep.

## Verification Summary
- `pytest tests/test_publish_vdf.py tests/test_publish_workflow.py tests/test_publish_steamcmd.py tests/test_publish_ledger.py tests/test_validate_workshop.py tests/test_vfs_archives.py tests/test_cli_scaffold.py -q --tb=short`: **251 passed** (1 pre-existing stdlib `zipfile` duplicate-name warning in `test_validate_workshop.py`)
- `pytest tests/test_publish_promods_sync.py -q --tb=short`: **13 passed** (verified all `promods_sync_mod.is_dir_junction` monkeypatch seams intact)
- `ruff check` on all 6 Python files: **All checks passed!**
- `ruff format --check` on all 6 Python files: **6 files already formatted**
- `basedpyright` strict on all 6 Python files: **0 errors, 0 warnings, 0 notes**
- UTF-8 no-BOM LF hygiene verified on all created/modified Python and workflow YAML files.

## Issues Encountered
- Windows `pwsh` backgrounded `pytest` tasks occasionally lingered after printing their final summary without firing an exit wakeup notification; resolved cleanly via `manage_task(Action="status")` + wrapping shorter commands with `cmd /c` per workspace Windows rules.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Requirement `PY314-03` is 100% complete and verified.
- All 3 dead `callable()` junction branches are eliminated ahead of Wave 2/3 Python `3.14` `sysmon` `--cov-branch` rollout (`18-03`, `18-04`).
- Ready for parallel Wave 1 Plan `18-02` (Phase 17 `17-REVIEW-FIX.md` edge-case regression tests).

## Self-Check: PASSED
- Created/modified files verified on disk (`tests/test_publish_vdf.py`, `src/ets2_realism/publish/vdf.py`, `src/ets2_realism/publish/_io.py`, `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/vfs/dir_archive.py`, `.github/workflows/phase-a-release.yml`, `tests/test_publish_workflow.py`).
- All 6 RED/GREEN commits verified as ancestors of `HEAD` (`7dcbe51`, `a611c52`, `5685c9d`, `19c6e25`, `c15dbb2`, `0273304`).
- Coverage block validated against `gsd-core/templates/summary.md` contract (`D1`–`D3`, all `human_judgment: false` with non-empty `status: pass` verification entries).

---
*Phase: 18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish*
*Completed: 2026-12-29*
