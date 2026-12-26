---
phase: 15-global-225-225-coach-bus-speed-limit-audit
plan: 05
subsystem: testing
tags: [coach, bus, speed-limits, allowlist, pins, taint, clean-room, cc-by-4.0, tdd]

requires:
  - phase: 15-global-225-225-coach-bus-speed-limit-audit
    provides: "All 170 audited non-European country JSON files (22 ProMods non-EU in 15-01 + 148 Global Rest in 15-02, 15-03, 15-04)"
provides:
  - "Exhaustive clean-room primary-statute speed_audit_allowlist.json synced via live read-only ets2-realism audit osm-speeds (11 car + 119 bus = 130 entries; 0 unacknowledged bus alerts across all 225/225 territories)"
  - "Full 3-dict 225/225 Coach (bus) regression pin architecture in tests/test_coach_speed_limits.py (PINNED_EUROPEAN_BUS_SUMMER 55 + PINNED_PROMODS_NON_EU_BUS_SUMMER 22 + PINNED_GLOBAL_REST_BUS_SUMMER 148 == 225)"
  - "Global 225/225 invariants verified offline: 148-country 3-class mw.u == mw.limit, exact 19 mph <= 75 (4 EU + 15 non-EU, US 70 mph) + 206 kmh partition, seasonal_bus_diff_iso2s == {EE, FI}, 225/225 non-empty statutory_notes[], 170/170 non-EU Coach (bus): notes, exact boundary negative tests (car + 1, summer + 1, 76/80 mph), 240 bundled wheel files unchanged, and 0 license-taint violations"
  - "Updated allowlist schema/hygiene checks in tests/test_audit_osm_speeds.py and full 225/225 country JSON + global allowlist taint gate in tests/test_license_taint_gate.py"
affects:
  - 15-06

actuals:
  tokens: 39650
  basis: touched
  tasks: 2
  commits: 3
  plan_head_before: 9ee1f70bf8a7cc773a0bc3a566cce19d00b3d31e
  plan_head_after: c5e792ce7814768c1f5be25498cbda445fc662af

tech-stack:
  added: []
  patterns:
    - "Clean-room primary-statute SpeedAuditAllowlist sync via read-only ets2-realism audit osm-speeds preserving existing entries byte-for-byte and sorting strictly by match_key()"
    - "Pairwise-disjoint 3-dict 225/225 regional pin partition (55 + 22 + 148 = 225) with explicit 19 mph / 206 kmh partition, global seasonal_bus_diff_iso2s == {EE, FI}, and 225/225 statutory_notes[] provenance assertions"

key-files:
  created: []
  modified:
    - data/laws/speed_audit_allowlist.json
    - tests/test_coach_speed_limits.py
    - tests/test_audit_osm_speeds.py
    - tests/test_license_taint_gate.py

key-decisions:
  - "Preserved all 11 car (2026-11-25) and 33 Phase 12 EU bus (2026-12-13) allowlist entries byte-for-byte while adding all 86 live unacknowledged bus drift entries (55 non-EU + 31 newly-divergent EU entries, 2026-12-26) with clean-room primary-statute rationales so live ets2-realism audit osm-speeds reports 0 unacknowledged bus alerts across all 225/225 territories (D-08)"
  - "Completed pairwise-disjoint 3-dict 225/225 Coach pin architecture (55 EU + 22 ProMods non-EU + 148 Global Rest) and exact boundary negative sensitivity checks (car + 1, summer + 1, 76/80 mph) in tests/test_coach_speed_limits.py (D-09, D-10)"

patterns-established:
  - "Global 225/225 clean-room Coach allowlist + 3-dict regression pin + 225-file taint gate regression lock"

requirements-completed:
  - COACH-07

coverage:
  - id: D1
    description: "Synced data/laws/speed_audit_allowlist.json with 86 clean-room primary-statute bus rationales (55 non-EU + 31 newly-divergent EU; 11 car + 119 bus = 130 total) via live read-only ets2-realism audit osm-speeds, confirming 0 unacknowledged bus alerts across all 225/225 territories and canonical sorted JSON formatting"
    requirement: COACH-07
    verification:
      - kind: unit
        ref: "tests/test_audit_osm_speeds.py#test_committed_speed_audit_allowlist_schema_hygiene_and_zero_taint"
        status: pass
      - kind: integration
        ref: "uv run --offline ets2-realism audit osm-speeds (0 unacknowledged bus alerts across 225 territories)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Completed 3-dict 225/225 Coach pin architecture (PINNED_EUROPEAN_BUS_SUMMER 55 + PINNED_PROMODS_NON_EU_BUS_SUMMER 22 + PINNED_GLOBAL_REST_BUS_SUMMER 148 == 225), 148-country 3-class mw.u == mw.limit, 19 mph <= 75 (US 70 mph) + 206 kmh partition, seasonal_bus_diff_iso2s == {EE, FI}, exact boundary negative checks (car + 1, summer + 1, 76/80 mph), and 225/225 statutory_notes[] + 170/170 Coach (bus): provenance assertions"
    requirement: COACH-07
    verification:
      - kind: unit
        ref: "tests/test_coach_speed_limits.py#test_global_225_coach_speed_limits_three_dict_completeness_and_provenance"
        status: pass
      - kind: unit
        ref: "tests/test_coach_speed_limits.py#test_global_225_country_coach_structural_invariants"
        status: pass
    human_judgment: false
  - id: D3
    description: "Verified all 225/225 country JSONs and global synced allowlist pass clean-room license-taint gates with 0 violations and _ets2_realism_data standalone wheel bundle count stays exactly 240 files"
    requirement: COACH-07
    verification:
      - kind: unit
        ref: "tests/test_license_taint_gate.py#test_all_225_country_laws_and_global_allowlist_pass_license_taint_gate"
        status: pass
      - kind: integration
        ref: "tests/test_wheel_packaging.py + uv run --offline ets2-realism audit taint --json"
        status: pass
    human_judgment: false

duration: 11min
completed: 2026-12-26
status: complete
---

# Phase 15 Plan 05: Clean-Room Global Bus Allowlist & 225/225 Coach Regression Pins Summary

**Synced `data/laws/speed_audit_allowlist.json` via live read-only `ets2-realism audit osm-speeds` to `0` unacknowledged `bus` alerts across all `225/225` territories (`11` car + `119` bus = `130` entries), expanded `tests/test_coach_speed_limits.py` to the complete pairwise-disjoint 3-dict `225/225` pin & provenance suite (`55 + 22 + 148 = 225`), and verified `240` wheel files unchanged with `0` taint violations**

## Performance

- **Duration:** 11 min
- **Started:** 2026-12-26T22:35:18Z
- **Completed:** 2026-12-26T22:46:22Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- Ran live read-only `ets2-realism audit osm-speeds` against all `225` territories, discovering `86` unacknowledged `bus` divergences (`55` non-EU + `31` newly-divergent EU entries from upstream ruleset updates). Preserved all `11` `car` (`2026-11-25`) and `33` Phase 12 EU `bus` (`2026-12-13`) entries byte-for-byte, added `86` clean-room primary-statute `bus` entries (`2026-12-26`) sorted strictly by `match_key()` via `serialize_registry_json_bytes()`, and re-ran live read-only `ets2-realism audit osm-speeds` confirming **`0` unacknowledged `bus` alerts** across all `225/225` territories (`92` acknowledged `bus` differences).
- Updated `tests/test_audit_osm_speeds.py` (`test_committed_speed_audit_allowlist_schema_hygiene_and_zero_taint`) for exact synced counts (`11` car, `119` bus, `130` total; `33` at `2026-12-13` + `86` at `2026-12-26`), retained all `26` EU `bus` keys, added `13` representative non-EU `bus` key assertions, and added `test_all_225_country_laws_and_global_allowlist_pass_license_taint_gate` in `tests/test_license_taint_gate.py` scanning all `225/225` country JSONs plus `speed_audit_allowlist.json` with `0` `ETS2R-INV-LICENSE-TAINT` violations.
- Expanded `tests/test_coach_speed_limits.py` with `NON_EU_MPH_15_ISO2S` (`15`), `PINNED_GLOBAL_REST_BUS_SUMMER` (`148`), tightened negative boundary sensitivity tests (`car + 1`, `summer + 1`, `76`/`80 mph`), and `test_global_225_coach_speed_limits_three_dict_completeness_and_provenance` verifying `55 + 22 + 148 == 225` pairwise-disjoint completeness, 148-country 3-class `motorway.urban_limit == motorway.limit`, exact `19` `mph <= 75` (`US 70 mph`) + `206` `kmh` partition, `seasonal_bus_diff_iso2s == {"EE", "FI"}`, `225/225` non-empty `statutory_notes[]`, `170/170` non-EU `"Coach (bus):"` notes, and `0` taint violations.
- Verified full 6-suite pytest gate (`85 passed`, including `tests/test_wheel_packaging.py` confirming `240` bundled `_ets2_realism_data` files unchanged and `uv.lock` untouched), `ruff check`, `ruff format --check`, `basedpyright` (`0` errors), and `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0` across `233` files).

## Task Commits

Each task was committed atomically following strict TDD RED -> GREEN ordering:

1. **Task 1 (RED): Add failing tests for global bus allowlist sync and 225-country taint gate** - `f54b0a9` (`test`)
   - Verified RED (`RED_EVIDENCE_OK` via JUnit XML classifier): both `test_committed_speed_audit_allowlist_schema_hygiene_and_zero_taint` (`AssertionError: assert 33 == 119`) and `test_all_225_country_laws_and_global_allowlist_pass_license_taint_gate` (`AssertionError: assert 33 > 33`) failed cleanly on the planned assertions with zero collection/import/fixture faults.
2. **Task 1 (GREEN): Sync clean-room global bus speed audit allowlist** - `8b88431` (`feat`)
3. **Task 2: Complete 225/225 3-dict coach pins and global provenance checks** - `c5e792c` (`test`)

## Files Created/Modified
- `data/laws/speed_audit_allowlist.json` - Synced canonical allowlist (`11` car + `119` bus = `130` entries), sorted ascending by `match_key()`, zero duplicates, zero taint, achieving `0` unacknowledged `bus` alerts across all `225` territories on live `ets2-realism audit osm-speeds`.
- `tests/test_audit_osm_speeds.py` - Updated `test_committed_speed_audit_allowlist_schema_hygiene_and_zero_taint` for `119` bus / `130` total entries, `verified_date >= "2026-12-13"`, and representative non-EU `bus` keys.
- `tests/test_license_taint_gate.py` - Added `test_all_225_country_laws_and_global_allowlist_pass_license_taint_gate` scanning all `225/225` country JSONs plus `speed_audit_allowlist.json`.
- `tests/test_coach_speed_limits.py` - Added `NON_EU_MPH_15_ISO2S`, `PINNED_GLOBAL_REST_BUS_SUMMER` (`148`), exact `car + 1`/`summer + 1`/`76 mph` boundary negative checks, and `test_global_225_coach_speed_limits_three_dict_completeness_and_provenance`.

## Decisions Made
- Included all `31` newly-divergent European `bus` entries surfaced by live `ets2-realism audit osm-speeds` (mostly `local_road/urban_limit` and updated upstream rules) alongside all `55` non-EU `bus` entries while preserving all `33` Phase 12 EU entries (`2026-12-13`) and `11` `car` entries (`2026-11-25`) byte-for-byte, ensuring live monthly `.github/workflows/osm-speed-audit.yml` reports **`0` unacknowledged `bus` alerts across all `225/225` territories** (`D-08`).

## Deviations from Plan

None - plan executed as written (live read-only `ets2-realism audit osm-speeds` succeeded via outbound HTTPS and achieved `0` unacknowledged `bus` alerts across all `225` territories, including `31` newly-divergent EU entries alongside `55` non-EU entries while keeping all `44` pre-existing entries byte-for-byte untouched).

## Issues Encountered
- Temporary `dist/audit/phase15_osm_drift.json` created during read-only `ets2-realism audit osm-speeds` discovery and post-sync verification was removed immediately after inspection so zero untracked artifacts remain.

## Known Stubs
None — all `225/225` country records and `130` allowlist entries carry verified integer speed limits and clean-room primary-statute rationales.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- `COACH-07` is complete and locked behind `225/225` offline regression tests, canonical allowlist hygiene (`0` live unacknowledged `bus` alerts), `240` wheel-bundle verification, and `0` license-taint violations.
- Ready for Plan `15-06` (Wave 4 — `COACH-08`: `docs/USER_GUIDE.md` §7, `README.md`, `ProMods`/`Combo` `metadata.py`, and `tests/test_docs_sync.py` / `tests/test_package_icons_metadata.py`).

## Self-Check: PASSED
- Verified all 4 modified files exist on disk (`data/laws/speed_audit_allowlist.json`, `tests/test_coach_speed_limits.py`, `tests/test_audit_osm_speeds.py`, `tests/test_license_taint_gate.py`).
- Verified all 3 commits (`f54b0a9`, `8b88431`, `c5e792c`) are ancestors of `HEAD` (`plan_head_before: 9ee1f70bf8a7cc773a0bc3a566cce19d00b3d31e`, `commits: 3`).
- Verified `gsd-tools uat classify-coverage` passed with zero errors, `85/85` pytest tests (including `test_wheel_packaging.py` `240` bundled files), `ruff check`, `ruff format --check`, `basedpyright` (`0` errors), live `ets2-realism audit osm-speeds` (`0` unacknowledged `bus` alerts across `225` territories), and `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0`).

---
*Phase: 15-global-225-225-coach-bus-speed-limit-audit*
*Completed: 2026-12-26*
