---
phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
reviewed: 2026-12-19T22:40:50Z
depth: deep
files_reviewed: 40
files_reviewed_list:
  - README.md
  - data/laws/countries/ad.json
  - data/laws/countries/al.json
  - data/laws/countries/be.json
  - data/laws/countries/by.json
  - data/laws/countries/cy.json
  - data/laws/countries/cz.json
  - data/laws/countries/de.json
  - data/laws/countries/dk.json
  - data/laws/countries/ee.json
  - data/laws/countries/es.json
  - data/laws/countries/fi.json
  - data/laws/countries/gb.json
  - data/laws/countries/ge.json
  - data/laws/countries/gr.json
  - data/laws/countries/ie.json
  - data/laws/countries/lv.json
  - data/laws/countries/md.json
  - data/laws/countries/me.json
  - data/laws/countries/mk.json
  - data/laws/countries/nl.json
  - data/laws/countries/ro.json
  - data/laws/countries/se.json
  - data/laws/countries/sk.json
  - data/laws/countries/ua.json
  - data/laws/countries/xk.json
  - data/laws/speed_audit_allowlist.json
  - docs/USER_GUIDE.md
  - src/ets2_realism/audit/models.py
  - src/ets2_realism/audit/osm_speeds.py
  - src/ets2_realism/audit/overpass.py
  - src/ets2_realism/package/metadata.py
  - src/ets2_realism/publish/changelog.py
  - tests/test_audit_osm_speeds.py
  - tests/test_coach_speed_limits.py
  - tests/test_docs_sync.py
  - tests/test_license_taint_gate.py
  - tests/test_package_icons_metadata.py
  - tests/test_publish_release.py
  - tests/test_registry_contracts.py
findings:
  critical: 0
  warning: 3
  info: 2
  total: 5
  necessity: 0
status: issues_found
---

# Phase 12: Code Review Report

**Reviewed:** 2026-12-19T22:40:50Z
**Depth:** deep
**Files Reviewed:** 40
**Status:** issues_found

## Summary

Deep cross-file review of all 40 Phase 12 changed files (`diff_base: a767c10`): 5 Python source modules (`audit/models.py`, `audit/osm_speeds.py`, `audit/overpass.py`, `package/metadata.py`, `publish/changelog.py`), 7 test modules, `data/laws/speed_audit_allowlist.json`, 25 European country law JSONs, and 2 user docs (`docs/USER_GUIDE.md`, `README.md`).

**Cross-file & security checks passed with zero BLOCKER/Critical defects:**
- **AST DAG Quarantine:** Confirmed via repository-wide import inspection that `ets2_realism.audit` is imported exclusively inside `src/ets2_realism/audit/` and `src/ets2_realism/cli/audit_cmd.py`.
- **Injection & Markdown Sanitization:** Overpass QL queries enforce strict `^[A-Z]{2}$` validation, `<=10` ISO-2 cap, `out tags 500;`, HTTPS host allowlists, and secret redaction. Markdown rendering for `top_maxspeed_coach_by_highway` neutralizes `\`, `` ` ``, `<`, `>`, `|`, `[`, `]`, and whitespace/newlines with bounded lengths (`max_len=32` highway, `max_len=40` value).
- **License-Taint Hygiene & Data Integrity:** All 25 modified country JSONs, all 44 `speed_audit_allowlist.json` entries, `docs/USER_GUIDE.md`, `README.md`, `package/metadata.py`, and `publish/changelog.py` are free of forbidden taint markers, use canonical UTF-8 no-BOM LF formatting, and satisfy all cross-class and seasonal speed invariants across all 225 territories (`al.json` also replaced `en.wikibooks.org` with `https://qbz.gov.al/`).
- **Static Checks:** `ruff check` and `basedpyright` pass with 0 errors/warnings across all Phase 12 Python files; necessity review (`necessity-review.md`) found 0 unnecessary guards or dead abstractions.

Three non-blocking **Warnings** and two **Info** items were identified and should be addressed: (1) OSM `opening_hours` month-range conditionals (`Nov-Mar`, `Oct 15-Apr 15`) bypass `_CONDITIONAL_NON_GENERAL_RE` and can cause `maxspeed:coach:conditional` to override unconditional `maxspeed:bus`, (2) `fetch_taginfo_maxspeed_distributions` lacks upfront key validation and crashes inside its own `except` block on an empty key, and (3) `tests/test_coach_speed_limits.py` does not flag the `0 == unlimited` sentinel when a finite `car` or Summer lane is paired with a `0` `bus` or Winter lane.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: Month-range seasonal conditionals bypass `_CONDITIONAL_NON_GENERAL_RE` and override unconditional `maxspeed:bus`

**Classification:** WARNING
**File:** `src/ets2_realism/audit/osm_speeds.py:62-66` (interacts with `src/ets2_realism/audit/osm_speeds.py:301-323`)
**Issue:** Phase 12 placed `"maxspeed:coach:conditional"` (`tag_rank=1`) ahead of unconditional `"maxspeed:bus"` (`tag_rank=2`) in `_extract_osm_country_speeds`, relying on `_CONDITIONAL_NON_GENERAL_RE` inside `_parse_osm_speed_value` to skip non-general weather/time/seasonal conditionals so evaluation falls back to `maxspeed:bus`. However, `_CONDITIONAL_NON_GENERAL_RE` only matches `winter|summer`, weekdays (`mo..su`), and `HH:MM` times — it omits OSM `opening_hours` month tokens (`jan`–`dec`). In OSM conditional syntax, Nordic/Baltic seasonal speed drops are routinely encoded as month ranges (e.g., `"80 @ (Nov-Mar)"` or `"80 @ (Oct 15-Apr 15)"`). Empirically verified: given `{"maxspeed:bus": "100", "maxspeed:coach:conditional": "80 @ (Nov-Mar)"}`, `_extract_osm_country_speeds` returns `(80, "80 @ (Nov-Mar)")` instead of `(100, "100")`, producing false drift against `law.summer`.
**Fix:** Add the 12 OSM month abbreviations (and full month names) to `_CONDITIONAL_NON_GENERAL_RE` and add a regression case in `tests/test_audit_osm_speeds.py`:
```python
_CONDITIONAL_NON_GENERAL_RE: Final[re.Pattern[str]] = re.compile(
    r"\b(?:wet|snow|rain|fog|ice|winter|summer|night|dusk|dawn|sunrise|sunset|school|"
    r"mo|tu|we|th|fr|sa|su|"
    r"jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|"
    r"january|february|march|april|june|july|august|september|october|november|december)\b"
    r"|\b\d{1,2}:\d{2}\b",
    re.IGNORECASE,
)
```

### WR-02: `fetch_taginfo_maxspeed_distributions` crashes inside `except` on empty/blank key

**Classification:** WARNING
**File:** `src/ets2_realism/audit/overpass.py:193-260` (cross-referenced with `src/ets2_realism/audit/models.py:114`)
**Issue:** Unlike `fetch_overpass_speed_spot_checks`, which validates every `iso2` input before issuing HTTP requests (`overpass.py:87-95`), `fetch_taginfo_maxspeed_distributions` (exported in `ets2_realism.audit.__all__`) validates `rp` and `sleep_seconds` up front (`lines 193-196`) but never validates `keys`. Because `TaginfoDistribution.key` enforces `Field(min_length=1)` (`models.py:114`), passing an empty string `""` in `keys` issues an HTTP request with `key=""`, triggers a Pydantic `ValidationError` on line 251, enters `except (..., ValueError, ...)`, and then raises an unhandled `ValidationError` on line 254 when attempting to build `TaginfoDistribution(key="", ok=False, ...)`.
**Fix:** Validate and normalize `keys` up front before the network loop:
```python
    normalized_keys: list[str] = []
    for raw_key in keys:
        key = raw_key.strip()
        if not key:
            raise ValueError(f"Taginfo key must be non-empty, got {raw_key!r}")
        normalized_keys.append(key)
```
Iterate over `normalized_keys` in the loop on line 201.

### WR-03: Coach speed-limit invariant helper misses `0` (unlimited) sentinel inversions

**Classification:** WARNING
**File:** `tests/test_coach_speed_limits.py:193-201` and `tests/test_coach_speed_limits.py:229-239`
**Issue:** In ETS2 `speed_limits.sii`, `0` represents an **unlimited** speed ceiling (strictly higher than any positive finite limit). In `_collect_coach_invariant_violations`:
- Lines 193-201 check `if car_lane.limit > 0 and bus_lane.limit > car_lane.limit:` (and the same for `urban_limit`). If a finite `car` lane (e.g., `120`) were accidentally paired with `bus_lane.limit == 0` (unlimited), `0 > 120` evaluates to `False` and the invariant silently passes.
- Lines 229-239 check `if s_lane.limit > 0 and w_lane.limit > s_lane.limit:` (and the same for `urban_limit`). If a finite Summer lane (e.g., `100`) were accidentally mutated to `w_lane.limit == 0` (unlimited) in Winter, `0 > 100` evaluates to `False` and silently passes.
(All 225 committed country JSONs currently satisfy the tightened invariant.)
**Fix:** Treat `0` as higher than any finite positive limit in both checks and add a negative mutation case in `test_global_225_country_coach_structural_invariants`:
```python
if car_lane.limit > 0 and (bus_lane.limit == 0 or bus_lane.limit > car_lane.limit):
    violations.append(
        f"{iso2} {season} {lsc}: bus.limit={bus_lane.limit} > car.limit={car_lane.limit}"
    )
if car_lane.urban_limit > 0 and (
    bus_lane.urban_limit == 0 or bus_lane.urban_limit > car_lane.urban_limit
):
    violations.append(
        f"{iso2} {season} {lsc}: bus.urban_limit={bus_lane.urban_limit} "
        f"> car.urban_limit={car_lane.urban_limit}"
    )
```
Apply the same `w_lane.limit == 0 or w_lane.limit > s_lane.limit` and `w_lane.urban_limit == 0 or w_lane.urban_limit > s_lane.urban_limit` check on lines 229-239.

## Info

### IN-01: Duplicated Overpass highway tag-count formatting loop in `render_osm_speed_drift_markdown`

**Classification:** INFO
**File:** `src/ets2_realism/audit/osm_speeds.py:657-679`
**Issue:** The 7-line loop that sorts highway buckets, sanitizes each highway key (`max_len=32`) and tag value (`max_len=40`), and formats `` `val` (count) `` is duplicated verbatim for `spot.top_maxspeed_by_highway` (lines 657-663) and `spot.top_maxspeed_coach_by_highway` (lines 666-672).
**Fix:** Extract a module-private helper `_format_overpass_highway_counts(counts_by_highway: Mapping[str, Sequence[OverpassTagCount]]) -> str` and call it for both fields so sanitization parameters stay in sync.

### IN-02: Initial-release changelog highlights omit the Phase 12 Coach (`bus`) speed-limit policy

**Classification:** INFO
**File:** `src/ets2_realism/publish/changelog.py:402-438`
**Issue:** Phase 12 added `_COACH_POLICY_DIFF_NOTE` to `_render_snapshot_diff_lines` (when `previous_snapshot is not None`) and added Coach policy summaries to `package/metadata.py`, `docs/USER_GUIDE.md`, and `README.md`, but `_render_initial_highlights` (lines 402-438, used on initial releases or whenever the best-effort `gh release download snapshots-latest || true` step in `.github/workflows/phase-a-release.yml:71-76` yields no previous snapshot) still describes only car and truck speed rules.
**Fix:** Add a concise clean-room Coach (`bus`) policy bullet (matching `_COACH_POLICY_DIFF_NOTE`) to `_render_initial_highlights` so fallback/initial changelogs stay aligned with `description.txt` and `README.md`.

---

_Reviewed: 2026-12-19T22:40:50Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_
