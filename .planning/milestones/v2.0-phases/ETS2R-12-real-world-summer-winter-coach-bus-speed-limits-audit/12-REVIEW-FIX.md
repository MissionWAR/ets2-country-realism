---
phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
fixed_at: 2026-12-19T22:50:40Z
review_path: .planning/phases/ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit/12-REVIEW.md
iteration: 1
findings_in_scope: 5
fixed: 5
skipped: 0
status: all_fixed
---

# Phase 12: Code Review Fix Report

**Fixed at:** 2026-12-19T22:50:40Z
**Source review:** `.planning/phases/ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit/12-REVIEW.md`
**Iteration:** 1
**Verification environment:** Main checkout (`D:/CODE/Ets2 Mod V2` on branch `gsd/phase-12-real-world-summer-winter-coach-bus-speed-limits-audit`; `workflow.use_worktrees=false`)

**Summary:**
- Findings in scope: 5 (`WR-01`, `WR-02`, `WR-03`, `IN-01`, `IN-02`)
- Fixed: 5
- Skipped: 0

## Fixed

### WR-01: Month-range seasonal conditionals bypass `_CONDITIONAL_NON_GENERAL_RE` and override unconditional `maxspeed:bus`

**Status:** fixed
**Files modified:** `src/ets2_realism/audit/osm_speeds.py`, `tests/test_audit_osm_speeds.py`
**Commit:** `8eaf0bf`
**Applied fix:** Extended `_CONDITIONAL_NON_GENERAL_RE` with all 12 OSM `opening_hours` month abbreviations (`jan`–`dec`) and full month names (`january`–`december`, including `may`) so month-range seasonal conditionals (`Nov-Mar`, `Oct 15-Apr 15`, `November-March`, `May-Sep`) on `maxspeed:coach:conditional` are skipped and fall back cleanly to unconditional `maxspeed:bus` (while retaining non-seasonal conditionals such as `weight>3.5`). Added regression test `test_seasonal_month_range_conditionals_skipped_and_fall_back_to_maxspeed_bus`.
**Verification:** `ruff check` (All checks passed), `ruff format --check` (2 files already formatted), `basedpyright` (0 errors, 0 warnings), `pytest -q tests/test_audit_osm_speeds.py` (`14 passed in 1.80s`).

### WR-02: `fetch_taginfo_maxspeed_distributions` crashes inside `except` on empty/blank key

**Status:** fixed
**Files modified:** `src/ets2_realism/audit/overpass.py`, `tests/test_audit_osm_speeds.py`
**Commit:** `2dd36bf`
**Applied fix:** Validated and stripped all `keys` upfront in `fetch_taginfo_maxspeed_distributions()` before entering the network loop (`if not key: raise ValueError(...)`) and iterated over `normalized_keys`. Added regression test `test_taginfo_rejects_empty_or_whitespace_keys_before_http` confirming empty/whitespace keys raise `ValueError` with zero HTTP requests made and valid padded keys are normalized cleanly.
**Verification:** `ruff check` (All checks passed), `ruff format --check` (2 files already formatted), `basedpyright` (0 errors, 0 warnings), `pytest -q tests/test_audit_osm_speeds.py` (`15 passed in 27.88s`).

### WR-03: Coach speed-limit invariant helper misses `0` (unlimited) sentinel inversions

**Status:** fixed
**Files modified:** `tests/test_coach_speed_limits.py`
**Commit:** `90645b3`
**Applied fix:** Tightened `_collect_coach_invariant_violations()` to treat `0` (unlimited) as strictly higher than any finite positive limit for `bus.limit` vs `car.limit`, `bus.urban_limit` vs `car.urban_limit`, `winter.limit` vs `summer.limit`, and `winter.urban_limit` vs `summer.urban_limit`. Added four negative mutation checks in `test_global_225_country_coach_structural_invariants` proving `0 == unlimited` inversions on `bus` and `winter` lanes are caught.
**Verification:** `ruff check` (All checks passed), `ruff format --check` (1 file already formatted), `basedpyright` (0 errors, 0 warnings), `pytest -q tests/test_coach_speed_limits.py` (`4 passed in 0.59s`).

### IN-01: Duplicated Overpass highway tag-count formatting loop in `render_osm_speed_drift_markdown`

**Status:** fixed
**Files modified:** `src/ets2_realism/audit/osm_speeds.py`
**Commit:** `913d170`
**Applied fix:** Extracted private helper `_format_overpass_highway_counts(counts_by_highway: Mapping[str, Sequence[OverpassTagCount]]) -> str` in `src/ets2_realism/audit/osm_speeds.py` and used it for both `spot.top_maxspeed_by_highway` and `spot.top_maxspeed_coach_by_highway` in `render_osm_speed_drift_markdown()`, preserving byte-identical formatting and sanitization limits (`max_len=32` highway, `max_len=40` value).
**Verification:** `ruff check` (All checks passed), `ruff format --check` (1 file already formatted), `basedpyright` (0 errors, 0 warnings), `pytest -q tests/test_audit_osm_speeds.py` (`15 passed in 5.97s`).

### IN-02: Initial-release changelog highlights omit the Phase 12 Coach (`bus`) speed-limit policy

**Status:** fixed
**Files modified:** `src/ets2_realism/publish/changelog.py`, `tests/test_publish_release.py`
**Commit:** `97b76e3`
**Applied fix:** Added a concise clean-room `- **Touring-Coach (`bus`) Policy:** ...` bullet to `_render_initial_highlights()` in `src/ets2_realism/publish/changelog.py` aligning initial/fallback changelogs with `description.txt` and `README.md` without colliding with the conditional diff-only marker `"Coach (`bus`) Speed-Limit Policy"` (D-14). Updated `test_render_edition_changelog_initial_and_diff` in `tests/test_publish_release.py` to verify all policy tokens and zero license taint via `check_license_taint_bytes`.
**Verification:** `ruff check` (All checks passed), `ruff format --check` (2 files already formatted), `basedpyright` (0 errors, 0 warnings), `pytest -q tests/test_publish_release.py` (`16 passed in 138.29s`).

## Consolidated Post-Fix Taint Check

- `uv run --offline ets2-realism audit taint --json`: `files_scanned: 233`, `ok: true`, `violation_count: 0`, `violations: []`.

---

_Fixed: 2026-12-19T22:50:40Z_
_Fixer: the agent (gsd-code-fixer)_
_Iteration: 1_
