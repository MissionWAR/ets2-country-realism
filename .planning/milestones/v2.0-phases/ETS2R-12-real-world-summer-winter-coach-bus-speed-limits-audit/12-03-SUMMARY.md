---
phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
plan: 03
subsystem: audit
tags: [osm-audit, maxspeed-coach, overpass, taginfo, markdown-sanitization, tdd, ast-quarantine]

requires:
  - phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
    provides: "Wave 3 Plan 12-02 European ProMods statutory law updates completed prior to sequential audit/ edits"
provides:
  - "(specificity, tag_rank) priority tuple precedence in src/ets2_realism/audit/osm_speeds.py preferring maxspeed:coach and maxspeed:coach:conditional over maxspeed:bus while preserving specificity=0 > specificity=1 protection and maxspeed:bus fallback (D-10)"
  - "Backward-compatible OverpassSpotCheck.top_maxspeed_coach_by_highway frozen Pydantic v2 field in src/ets2_realism/audit/models.py (D-11)"
  - "4-key DEFAULT_TAGINFO_KEYS including 'maxspeed:coach' and Overpass coach_buckets modal aggregation in src/ets2_realism/audit/overpass.py (D-11)"
  - "Sanitized top_maxspeed_coach_by_highway Markdown rendering via _sanitize_markdown_inline() (max_len=32/40) leaving empty-coach lines byte-identical (D-11, T-12-06)"
  - "Offline deterministic TDD unit tests in tests/test_audit_osm_speeds.py (12 tests, 1160 lines, zero unittest.mock, zero live network) with intact AST DAG quarantine wall and zero license taint (D-10, D-11, D-12)"
affects:
  - 12-04-coach-regression-tests
  - 12-05-coach-policy-docs-and-metadata
  - monthly-osm-speed-audit-ci

actuals:
  tokens: 5752
  tasks: 2
  commits: 4

plan_head_before: a8c3bdae9d8937a8544aa9d0e63af406bf98b26c
plan_head_after: c36cd24e7a56633d03954264a5abc53c7b4feb22

tech-stack:
  added: []
  patterns:
    - "(specificity, tag_rank) tuple priority ordering in _extract_osm_country_speeds()"
    - "Backward-compatible frozen Pydantic v2 Field(default_factory=dict) DTO extension on OverpassSpotCheck"
    - "Inline Markdown sanitization via _sanitize_markdown_inline(max_len=32/40) for untrusted Overpass tags"

key-files:
  created: []
  modified:
    - src/ets2_realism/audit/models.py
    - src/ets2_realism/audit/overpass.py
    - src/ets2_realism/audit/osm_speeds.py
    - tests/test_audit_osm_speeds.py

key-decisions:
  - "Replaced raw specificity int tracking with (specificity, tag_rank) priority tuples in _extract_osm_country_speeds() so equal-specificity maxspeed:coach overrides earlier maxspeed:bus while general (specificity=0) rules still beat filtered sub-rules (specificity=1) in either order (D-10, T-12-09)."
  - "Extended OverpassSpotCheck with backward-compatible top_maxspeed_coach_by_highway: dict[str, list[OverpassTagCount]] = Field(default_factory=dict) and DEFAULT_TAGINFO_KEYS with 'maxspeed:coach' without altering _ISO2_RE, MAX_OVERPASS_ISO2S = 10, or out tags 500; (D-11, T-12-08)."
  - "Appended sanitized '; maxspeed:coach: ...' summaries in render_osm_speed_drift_markdown() only when top_maxspeed_coach_by_highway is non-empty, keeping empty-coach Overpass Markdown output byte-identical (D-11, T-12-06)."

patterns-established:
  - "Strict TDD RED -> GREEN commits with gitignored JUnit XML RED evidence under .gsd/tdd-evidence/12-03/."
  - "All audit/ verification tests remain 100% offline, function-based, strictly basedpyright-typed, and backed by rules_file / httpx.MockTransport."

requirements-completed:
  - COACH-04

coverage:
  - id: D1
    description: "Tracer Task 1: (specificity, tag_rank) maxspeed:coach precedence, specificity guard, maxspeed:bus fallback, and kmh/mph rounding verified offline via rules_file tests"
    requirement: "COACH-04"
    verification:
      - kind: unit
        ref: "uv run --offline python -u -m pytest -q tests/test_audit_osm_speeds.py -m 'not live_network and not local_ets2'"
        status: pass
    human_judgment: false
  - id: D2
    description: "Task 2: Backward-compatible OverpassSpotCheck.top_maxspeed_coach_by_highway, 4-key DEFAULT_TAGINFO_KEYS, Overpass coach_buckets modal tie-breaking, and sanitized Markdown rendering verified offline via httpx.MockTransport"
    requirement: "COACH-04"
    verification:
      - kind: unit
        ref: "uv run --offline python -u -m pytest -q tests/test_audit_osm_speeds.py tests/test_cli_scaffold.py tests/test_license_taint_gate.py -m 'not live_network and not local_ets2'"
        status: pass
    human_judgment: false
  - id: D3
    description: "AST DAG quarantine boundary, strict ruff/basedpyright compliance, zero PyPI dependency changes, and zero license taint verified"
    requirement: "COACH-04"
    verification:
      - kind: integration
        ref: "uv run --offline ets2-realism audit taint --json"
        status: pass
    human_judgment: false

duration: 8min
completed: 2026-12-14
status: complete
---

# Phase 12 Plan 03: Quarantined `maxspeed:coach` Audit Precedence, Taginfo/Overpass Probing & Sanitized Markdown Summary

**Extended the quarantined `src/ets2_realism/audit/` subpackage with `(specificity, tag_rank)` `maxspeed:coach` precedence, 4-key Taginfo and Overpass `coach_buckets` probing, backward-compatible `OverpassSpotCheck.top_maxspeed_coach_by_highway`, and `_sanitize_markdown_inline()`-escaped Markdown rendering backed by strict RED->GREEN offline TDD tests.**

## Performance

- **Duration:** 8 min
- **Started:** 2026-12-14T14:40:19Z
- **Completed:** 2026-12-14T14:47:52Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- **Task 1 (Tracer, TDD):** Updated `_extract_osm_country_speeds()` in `src/ets2_realism/audit/osm_speeds.py` to rank `tag_candidates["bus"]` as `("maxspeed:coach", "maxspeed:coach:conditional", "maxspeed:bus", "maxspeed:bus:conditional")` using `(specificity, tag_rank)` priority tuples (`extracted_priority`). Verified within-rule precedence, cross-rule equal-specificity override, first-match tie preservation, `specificity=0` > `specificity=1` protection in both orderings, `maxspeed:bus` fallback, and exact integer `kmh`/`mph` rounding (`100 kmh -> 62 mph`, `60 mph -> 97 kmh`, `65 mph -> 65 mph`) offline via `run_osm_speed_audit(rules_file=...)` on `FR` and `US`.
- **Task 2 (TDD):** Added backward-compatible `top_maxspeed_coach_by_highway: dict[str, list[OverpassTagCount]] = Field(default_factory=dict)` to `OverpassSpotCheck` (`src/ets2_realism/audit/models.py`), expanded `DEFAULT_TAGINFO_KEYS` to `("maxspeed", "maxspeed:hgv", "maxspeed:bus", "maxspeed:coach")` and aggregated `coach_buckets` in `fetch_overpass_speed_spot_checks()` (`src/ets2_realism/audit/overpass.py`), and appended sanitized `; maxspeed:coach: ...` summaries via `_sanitize_markdown_inline(hw, max_len=32)` and `_sanitize_markdown_inline(c.value, max_len=40)` in `render_osm_speed_drift_markdown()` (`src/ets2_realism/audit/osm_speeds.py`) while leaving empty-coach lines byte-identical.
- **Verification & Quarantine:** Confirmed `ruff check` (`All checks passed!`), `ruff format --check` (`4 files already formatted`), `basedpyright` (`0 errors, 0 warnings, 0 notes`), `pytest` across `tests/test_audit_osm_speeds.py`, `tests/test_cli_scaffold.py`, and `tests/test_license_taint_gate.py` (`49 passed in 13.76s`, including all 12 audit tests and AST DAG quarantine walls), `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0`, `files_scanned: 233`), and zero diffs on `pyproject.toml`, `uv.lock`, `data/laws/`, or `tests/test_live_canaries.py`.

## Task Commits

Each TDD task was committed atomically in strict RED -> GREEN order:

1. **Task 1 RED (`test`):** `2159b05` — `test(12-03): add failing offline tests for maxspeed:coach tag precedence and unit precision`
2. **Task 1 GREEN (`feat`):** `753e99a` — `feat(12-03): prefer maxspeed:coach via (specificity, tag_rank) precedence in audit/osm_speeds.py`
3. **Task 2 RED (`test`):** `ad36586` — `test(12-03): add failing offline tests for Taginfo/Overpass maxspeed:coach and sanitized Markdown`
4. **Task 2 GREEN (`feat`):** `c36cd24` — `feat(12-03): add maxspeed:coach Taginfo/Overpass probing and sanitized Markdown rendering`

## TDD Gate Compliance

- **Task 1 RED evidence:** `.gsd/tdd-evidence/12-03/task1-red.xml` — `test_maxspeed_coach_tag_precedence_specificity_and_unit_precision` failed as planned with `AssertionError: assert 3 == 0` prior to `753e99a`; passed (`11 passed`) after `753e99a`.
- **Task 2 RED evidence:** `.gsd/tdd-evidence/12-03/task2-red.xml` — `test_overpass_and_taginfo_spot_checks_security_and_modal_counts` (`AssertionError: assert 'motorway' in {}`) and `test_overpass_maxspeed_coach_modal_tiebreak_and_markdown_sanitization` (`AssertionError: assert None == {}`) failed as planned prior to `c36cd24`; passed (`49 passed` across all 3 suites) after `c36cd24`.
- **Commit ordering verified:** `2159b05 (test) -> 753e99a (feat) -> ad36586 (test) -> c36cd24 (feat)`.

## Files Created/Modified
- `src/ets2_realism/audit/models.py` — Added `OverpassSpotCheck.top_maxspeed_coach_by_highway: dict[str, list[OverpassTagCount]] = Field(default_factory=dict)`.
- `src/ets2_realism/audit/overpass.py` — Added `"maxspeed:coach"` to `DEFAULT_TAGINFO_KEYS` and collected `coach_buckets` in `fetch_overpass_speed_spot_checks()` via `_top_counts_by_highway(coach_buckets)`.
- `src/ets2_realism/audit/osm_speeds.py` — Implemented `(specificity, tag_rank)` `extracted_priority` with `maxspeed:coach` / `maxspeed:coach:conditional` precedence in `_extract_osm_country_speeds()` and sanitized `top_maxspeed_coach_by_highway` rendering in `render_osm_speed_drift_markdown()`.
- `tests/test_audit_osm_speeds.py` — Added `test_maxspeed_coach_tag_precedence_specificity_and_unit_precision()`, synced `test_overpass_and_taginfo_spot_checks_security_and_modal_counts()` for 4-key Taginfo and Overpass coach counts, and added `test_overpass_maxspeed_coach_modal_tiebreak_and_markdown_sanitization()` (1,160 lines total).

## Decisions Made
None — executed locked decisions D-10, D-11, and D-12 directly as specified in `12-CONTEXT.md` and `12-03-PLAN.md`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed test parser split on escaped HTML entity semicolon inside sanitized Markdown assertion**
- **Found during:** Task 2 GREEN verification (`test_overpass_maxspeed_coach_modal_tiebreak_and_markdown_sanitization`)
- **Issue:** Splitting `coach_segment` with unbounded `.split("; ")` split inside `&lt;/script&gt; ` at the 40-char truncation boundary, producing 3 fragments instead of 2 highway entries.
- **Fix:** Changed `coach_segment.split("; ")` to `coach_segment.split("; ", 1)` and wrapped the 101-char assertion line to satisfy ruff E501 (`<= 100` chars).
- **Files modified:** `tests/test_audit_osm_speeds.py`
- **Commit:** `c36cd24`

## Issues Encountered
None.

## User Setup Required
None — no external service configuration required (`pyproject.toml` and `uv.lock` untouched).

## Next Phase Readiness
- Plan `12-03` audit subpackage portion of `COACH-04` is complete and verified; `.planning/STATE.md`, `.planning/ROADMAP.md`, and `.planning/REQUIREMENTS.md` were left untouched for the orchestrator to update after Wave 4 (`COACH-04` shared with Plan `12-05`).
- Ready for Plans `12-04` (coach regression test suite & allowlist sync) and `12-05` (Workshop `description.txt`, conditional changelog note, and Coach policy documentation).

## Self-Check: PASSED

- Verified all 4 modified source/test files (`src/ets2_realism/audit/models.py`, `src/ets2_realism/audit/overpass.py`, `src/ets2_realism/audit/osm_speeds.py`, `tests/test_audit_osm_speeds.py`) and both RED evidence XMLs (`.gsd/tdd-evidence/12-03/task1-red.xml`, `.gsd/tdd-evidence/12-03/task2-red.xml`) exist on disk.
- Verified all 4 atomic commits (`2159b05`, `753e99a`, `ad36586`, `c36cd24`) are ancestors of `HEAD`.
- Verified `ruff check`, `ruff format --check`, `basedpyright`, `pytest` (`49 passed`), and `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0`) all pass.
