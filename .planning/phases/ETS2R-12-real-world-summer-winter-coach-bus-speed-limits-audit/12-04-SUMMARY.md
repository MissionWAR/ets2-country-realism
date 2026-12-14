---
phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
plan: 04
subsystem: testing
tags: [coach-speed-limits, regression-tests, allowlist, cc-by-4.0, license-taint, tdd]

requires:
  - phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
    provides: "Waves 1-4 audited Vanilla+DLC (36) and ProMods EU (20) country law JSONs plus quarantined maxspeed:coach audit extension"
provides:
  - "Wave 0 automated Coach regression test suite tests/test_coach_speed_limits.py covering all 225 countries, 55 unique audited European statutory Summer & Winter bus tables, 6-country ProMods 3-class motorway.urban_limit parity, 13-microstate non-mutation, slow_road/uncommon/train/tram SII synthesis preservation, and zero license taint (D-09)"
  - "33 clean-room primary-statute vehicle_class='bus' entries in data/laws/speed_audit_allowlist.json (44 total entries: 11 car + 33 bus) with deterministic (iso2, vehicle_class, lane_speed_class, field) sort order and zero taint (D-12)"
  - "Offline allowlist schema hygiene, 24-drift bus absorption, and 55-country + bus-allowlist license-taint regression tests in tests/test_audit_osm_speeds.py and tests/test_license_taint_gate.py (D-09, D-12)"
affects:
  - 12-05-coach-policy-docs-and-metadata
  - monthly-osm-speed-audit-ci

actuals:
  tokens: 11986
  tasks: 2
  commits: 3

plan_head_before: b642c24bf9d4761938d7b82ef9677963ca776b6e
plan_head_after: 8360e494416d107636796371f14b0be71efb0958

tech-stack:
  added: []
  patterns:
    - "Wave 0 function-based Coach statutory regression suite reusing session_law_registry and session_baselines"
    - "Clean-room primary-statute speed_audit_allowlist.json entries sorted by (iso2, vehicle_class, lane_speed_class, field)"

key-files:
  created:
    - tests/test_coach_speed_limits.py
  modified:
    - data/laws/speed_audit_allowlist.json
    - tests/test_audit_osm_speeds.py
    - tests/test_license_taint_gate.py

key-decisions:
  - "Locked all 55 unique audited European countries (36 Vanilla+DLC + 19 non-vanilla ProMods EU, with XK shared = 20 ProMods EU) in tests/test_coach_speed_limits.py against exact Summer/Winter bus tables, 6-country ProMods 3-class motorway.urban_limit parity, 13-microstate non-mutation, and SII lane preservation."
  - "Populated 33 clean-room primary-statute vehicle_class='bus' allowlist entries (preserving all 11 existing car entries unchanged = 44 total, verified_date 2026-12-13) with zero OSM/ODbL/wiki/westnordost terminology."

patterns-established:
  - "TDD RED -> GREEN discipline enforced for allowlist schema hygiene, 24-drift bus absorption, and taint gate tests (cca07a1 -> 8360e49)."

requirements-completed:
  - COACH-03

coverage:
  - id: D1
    description: "Automated Coach regression test suite tests/test_coach_speed_limits.py verifies 225-country invariants, 55-country Summer/Winter bus tables, 6-country ProMods 3-class urban motorway parity, 13-microstate non-mutation, SII slow_road/uncommon/train/tram preservation, and zero taint"
    requirement: "COACH-03"
    verification:
      - kind: unit
        ref: "uv run --offline python -u -m pytest -q tests/test_coach_speed_limits.py tests/test_validate_invariants.py -m 'not live_network and not local_ets2 and not local_promods'"
        status: pass
    human_judgment: false
  - id: D2
    description: "33 clean-room primary-statute vehicle_class='bus' entries synced in data/laws/speed_audit_allowlist.json (44 total) with offline allowlist/taint tests in tests/test_audit_osm_speeds.py and tests/test_license_taint_gate.py"
    requirement: "COACH-03"
    verification:
      - kind: unit
        ref: "uv run --offline python -u -m pytest -q tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_wheel_packaging.py -m 'not live_network and not local_ets2 and not local_promods'"
        status: pass
      - kind: integration
        ref: "uv run --offline ets2-realism audit taint --json"
        status: pass
    human_judgment: false

duration: 10min
completed: 2026-12-14
status: complete
---

# Phase 12 Plan 04: Automated Coach Regression Suite & Clean-Room Allowlist Summary

**Created the automated 225-country / 55-country European Coach speed-limit regression test suite (`tests/test_coach_speed_limits.py`) and synced 33 clean-room primary-statute `vehicle_class: "bus"` entries in `data/laws/speed_audit_allowlist.json` via RED -> GREEN TDD with zero license-taint violations.**

## Performance

- **Duration:** 10 min
- **Started:** 2026-12-14T14:53:40Z
- **Completed:** 2026-12-14T15:03:14Z
- **Tasks:** 2
- **Files created/modified:** 4 (1 created, 3 modified)

## Accomplishments
- Created `tests/test_coach_speed_limits.py` locking global structural Coach invariants across all 225 countries (`bus.limit <= car.limit` when `car > 0`, `bus.urban_limit <= car.urban_limit` when `car > 0`, `bus.max_limit == bus.limit`), pinned Summer and Winter `bus` speed limits across all 55 unique audited European countries (`36` Vanilla+DLC + `19` non-vanilla ProMods EU with `XK` shared), 6-country ProMods 3-class `motorway.urban_limit == motorway.limit` parity (`BY`, `CY`, `GE`, `IE`, `MD`, `UA`), 13-microstate non-mutation, `slow_road`/`uncommon`/`train`/`tram` preservation through `synthesize_speed_limits_sii()`, and zero `ETS2R-INV-LICENSE-TAINT` violations.
- Added RED failing tests in `tests/test_audit_osm_speeds.py` (canonical schema hygiene, sorted key order, 11 `car` + 33 `bus` counts, 24-drift offline bus allowlist absorption covering Tempo-100, EU Directive `2002/85/EC` limiter, UK `>12m` `60 mph`, and seasonal rules) and `tests/test_license_taint_gate.py` (bus allowlist + 55 audited European law files taint check), verified failing (`3 failed, 4 passed`, evidence in `.gsd/tdd-evidence/12-04/task2-red.xml`).
- Synced 33 clean-room primary-statute `vehicle_class: "bus"` entries into `data/laws/speed_audit_allowlist.json` (preserving all 11 existing `car` entries = 44 total, canonical UTF-8 no-BOM LF sorted JSON, `verified_date: "2026-12-13"`, zero license taint) and verified all tests green (`40 passed in 20.78s` + `23 passed in 94.92s`, `240` wheel bundled files intact, `ets2-realism audit taint --json` `violation_count: 0`).

## Task Commits

Each task was committed atomically:

1. **Task 1: Wave 0 Coach speed-limit invariant and 55-country statutory regression suite** - `237270c` (`test`)
2. **Task 2 (RED): Failing offline tests for clean-room bus allowlist and taint gate** - `cca07a1` (`test`)
3. **Task 2 (GREEN): Sync 33 clean-room statutory bus entries in `speed_audit_allowlist.json`** - `8360e49` (`feat`)

## Files Created/Modified
- `tests/test_coach_speed_limits.py` — New function-based Coach regression suite covering 225-country invariants, 55-country Summer/Winter tables, 6-country ProMods urban motorway parity, 13-microstate non-mutation, SII preservation, and taint gate.
- `data/laws/speed_audit_allowlist.json` — Added 33 clean-room primary-statute `vehicle_class: "bus"` entries alongside the 11 unchanged `car` entries (44 total, canonically sorted).
- `tests/test_audit_osm_speeds.py` — Extended allowlist schema hygiene test and added offline 24-drift bus allowlist absorption test.
- `tests/test_license_taint_gate.py` — Added explicit Coach allowlist and 55 audited European law files license-taint regression test.

## Decisions Made
None — followed `12-04-PLAN.md` and locked decisions `D-09` and `D-12` verbatim.

## Deviations from Plan
None — all 3 atomic task commits completed cleanly before a brief host network interruption; orchestrator reconciled the committed artifacts and finalized `12-04-SUMMARY.md` directly.

## Issues Encountered
- Brief network disconnect occurred immediately after Task 2 commit `8360e49` before the executor could write `12-04-SUMMARY.md`; all code, allowlist, and test commits were already verified green and on disk, so the orchestrator reconciled and closed out `12-04-SUMMARY.md` without re-running work.

## User Setup Required
None — `pyproject.toml` and `uv.lock` untouched.

## Next Phase Readiness
- `COACH-03` is complete and verified; ready for Wave 6 Plan `12-05` (package `description.txt` renderers, conditional Coach changelog callout, `docs/USER_GUIDE.md` & `README.md` policy docs, and full Phase 12 verification gate).

## Self-Check: PASSED

- Verified `tests/test_coach_speed_limits.py`, `data/laws/speed_audit_allowlist.json`, `tests/test_audit_osm_speeds.py`, and `tests/test_license_taint_gate.py` exist on disk.
- Verified all 3 task commits (`237270c`, `cca07a1`, `8360e49`) are ancestors of `HEAD`.
- Verified `ruff check`, `ruff format --check`, `basedpyright`, `pytest` (`40 passed` + `23 passed`), and `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0`, `files_scanned: 233`) all pass.

---
*Phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit*
*Completed: 2026-12-14*
