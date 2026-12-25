---
phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
plan: 01
subsystem: law-registry
tags: [coach-speed-limits, statutory-data, cc-by-4.0, seasonal-winter, tempo-100, ets2]

requires: []
provides:
  - "Verified M3 Class III touring-coach (bus) speed limits in gb.json, ro.json, de.json (headline policy) and ee.json, fi.json (seasonal Summer/Winter)"
  - "Headline Vanilla bus > car inversions resolved strictly inside bus (RO expressway 90, FI motorway urban_limit 80) plus EE Summer motorway urban_limit 90 guard"
  - "Synced GB touring-coach motorway contract pin (60, 60) mph in tests/test_registry_contracts.py"
affects:
  - 12-04-coach-regression-tests
  - 12-06-remaining-vanilla-dlc-coach
  - core-promods-combo-builds

actuals:
  tokens: 2113
  tasks: 2
  commits: 3

plan_head_before: a767c10715e6e076be0b99c0982cc5229d57f55b
plan_head_after: 53abe8ce11e8208910a90d7c71cb3727c6818d4f

tech-stack:
  added: []
  patterns:
    - "Canonical UTF-8 no-BOM LF sorted registry JSON serialization via serialize_registry_json_bytes()"
    - "Strict bus-only inversion clamping preserving car, truck, slow_road, and uncommon lane structures"

key-files:
  created: []
  modified:
    - data/laws/countries/de.json
    - data/laws/countries/ee.json
    - data/laws/countries/fi.json
    - data/laws/countries/gb.json
    - data/laws/countries/ro.json
    - tests/test_registry_contracts.py

key-decisions:
  - "GB (gb.json, mph): modeled >12m touring coaches at 50/60/60 mph (urban 30/30/60) under RTRA 1984 Sch. 6 / Highway Code Rule 124 and mandatory 100 km/h (~62 mph) speed limiter (D-02)."
  - "RO (ro.json): set Cat D touring coaches to 80/90/100 km/h (urban 50/50/100) under OUG 195/2002 Art. 50(1)(b) and EU Directive 2002/85/EC while preserving slow_road 30 and uncommon [false, false, false, true] (D-03, D-07)."
  - "DE (de.json): raised Tempo-100 M3 Class III touring-coach expressway limit to 100 km/h (80/100/100, urban 50/50/100) under StVO §18 Abs. 5 Nr. 3 leaving unlimited car == 0 untouched (D-04)."
  - "EE (ee.json): modeled seasonal Summer 90/100/100 (motorway urban_limit kept at 90 == car) dropping to Winter 90/90/90 under Liiklusseadus §15 & Transpordiamet (D-05)."
  - "FI (fi.json): modeled Class-100 Summer 80/100/100 -> Winter 80/80/100 clamping motorway urban_limit 100 -> 80 in both seasons under Tieliikennelaki (729/2018) (D-06, D-07)."

patterns-established:
  - "Every modified country law JSON round-trips byte-identically through CountryLawRecord.model_validate_json() and serialize_registry_json_bytes()."
  - "TDD RED -> GREEN discipline maintained on contract pin sync (acc5c26 -> 7b98a6d)."

requirements-completed:
  - COACH-01

coverage:
  - id: D1
    description: "Headline policy Vanilla+DLC Coach speed limits updated for GB (50/60/60 mph), RO (80/90/100 + slow_road 30), and DE (80/100/100) with GB 60 mph test contract pin synced"
    requirement: "COACH-01"
    verification:
      - kind: unit
        ref: "tests/test_registry_contracts.py#test_committed_registry_statutory_speed_fixes_and_seasonal_drops"
        status: pass
      - kind: integration
        ref: "uv run --offline python -u -m pytest -q tests/test_registry_contracts.py tests/test_package_synthesize.py tests/test_validate_invariants.py tests/test_license_taint_gate.py -m 'not local_ets2'"
        status: pass
    human_judgment: false
  - id: D2
    description: "Seasonal Winter Coach speed limits and urban-motorway guards updated for EE (Summer 90/100/100 u=90 -> Winter 90/90/90) and FI (Summer 80/100/100 u=80 -> Winter 80/80/100 u=80)"
    requirement: "COACH-01"
    verification:
      - kind: integration
        ref: "uv run --offline ets2-realism registry validate"
        status: pass
      - kind: integration
        ref: "uv run --offline python -u -m pytest -q tests/test_registry_contracts.py tests/test_package_synthesize.py tests/test_license_taint_gate.py tests/test_wheel_packaging.py -m 'not local_ets2' && uv run --offline python -u -m pytest -q tests/test_validate_invariants.py -m 'not local_ets2'"
        status: pass
    human_judgment: false
  - id: D3
    description: "Clean-room CC BY 4.0 statutory citations and canonical JSON serialization verified with zero ETS2R-INV-LICENSE-TAINT violations and 240 wheel bundled files intact"
    requirement: "COACH-01"
    verification:
      - kind: integration
        ref: "uv run --offline ets2-realism audit taint --json"
        status: pass
      - kind: unit
        ref: "tests/test_wheel_packaging.py"
        status: pass
    human_judgment: false

duration: 17min
completed: 2026-12-14
status: complete
---

# Phase 12 Plan 01: Headline & Seasonal Vanilla+DLC Coach Speed Limits Summary

**Verified M3 Class III touring-coach Summer and Winter speed limits across headline Vanilla+DLC countries (GB, RO, DE, EE, FI) with zero bus > car inversions, canonical sorted JSON serialization, and synced GB 60 mph contract pin.**

## Performance

- **Duration:** 17 min
- **Started:** 2026-12-14T13:45:53Z
- **Completed:** 2026-12-14T14:03:07Z
- **Tasks:** 2
- **Files modified:** 6

## Accomplishments
- Updated headline Vanilla+DLC touring-coach (`bus`) statutory tables and clean-room `statutory_notes` for **GB** (`50/60/60 mph`, urban `30/30/60`), **RO** (`80/90/100 km/h` + `slow_road 30`, preserving `uncommon: [false, false, false, true]` and `truck.expressway.max_limit: 100`), and **DE** (`80/100/100 km/h` Tempo-100 while leaving unlimited `car == 0` untouched).
- Updated seasonal Summer/Winter Coach statutory tables for **EE** (`Summer 90/100/100` with `motorway.urban_limit: 90 == car` -> `Winter 90/90/90`) and **FI** (`Summer 80/100/100` -> `Winter 80/80/100`, clamping `motorway.urban_limit` from `100 -> 80` in both seasons).
- Synced `tests/test_registry_contracts.py` (`GB` bus motorway tuple `(70, 70) -> (60, 60)`) using TDD RED -> GREEN commits, round-tripped all 5 modified country JSON files through `serialize_registry_json_bytes()`, and verified registry validation (`225 countries`), SII synthesis, offline invariants, wheel packaging (`240` bundled files unchanged), `ruff`, `basedpyright`, and `ets2-realism audit taint --json` (`0` violations across `233` files).

## Task Commits

Each task was committed atomically:

1. **Task 1 (RED): Pin GB touring-coach motorway limit to 60 mph** - `acc5c26` (`test`)
2. **Task 1 (GREEN): Update headline Coach speed limits for GB, RO, and DE** - `7b98a6d` (`feat`)
3. **Task 2: Update seasonal Coach speed limits for EE and FI** - `53abe8c` (`feat`)

## Files Created/Modified
- `data/laws/countries/gb.json` - Set Summer & Winter `bus.motorway` to `60/60 mph` (`max_limit == limit`) and refreshed `statutory_notes[0]` citing RTRA 1984 Sch. 6 / Highway Code Rule 124 `>12m` touring coach.
- `data/laws/countries/ro.json` - Set Summer & Winter `bus` to `80/90/100` (`urban 50/50/100`) preserving `slow_road 30` & `uncommon` flags; refreshed `statutory_notes[1]` citing OUG 195/2002 Art. 50(1)(b) & EU Directive 2002/85/EC.
- `data/laws/countries/de.json` - Raised Summer & Winter `bus.expressway` to `100` (`80/100/100`); refreshed `statutory_notes[0]` citing StVO §18 Abs. 5 Nr. 3 Tempo-100.
- `data/laws/countries/ee.json` - Raised Summer `bus` to `90/100/100` preserving `motorway.urban_limit: 90` (`<= car 90`), keeping Winter `90/90/90`; refreshed `statutory_notes[0]` citing Liiklusseadus §15 & Transpordiamet.
- `data/laws/countries/fi.json` - Set Class-100 `bus` to Summer `80/100/100` -> Winter `80/80/100` with `motorway.urban_limit: 80` in both seasons; refreshed `statutory_notes[0]` citing Tieliikennelaki (729/2018).
- `tests/test_registry_contracts.py` - Updated pinned GB summer `bus` motorway assertion from `(70, 70)` to `(60, 60)` mph.

## Decisions Made
None - followed plan `12-01-PLAN.md` and locked decisions `D-01`–`D-07` verbatim.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- On Windows `pwsh`, long-running `pytest` background tasks occasionally missed their automatic exit wakeup notification even after printing completion; tasks were verified via `manage_task(status)` and cleared cleanly without impacting any code or verification outcomes.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Wave 1 Plan `12-01` headline and seasonal Vanilla+DLC Coach files (`gb`, `ro`, `de`, `ee`, `fi`) are complete and verified.
- Ready for sibling Wave 1/Wave 2 plans (`12-02` ProMods EU territories, `12-06` remaining 13 modified Vanilla+DLC files, and `12-04` comprehensive 225-country / 55-country Coach regression test suite).
- Note: `COACH-01` is shared with Plan `12-06`; orchestrator should mark `COACH-01` complete in `REQUIREMENTS.md` once Plan `12-06` finishes.

## Self-Check: PASSED

- Verified all 6 modified files exist on disk (`data/laws/countries/{gb,ro,de,ee,fi}.json`, `tests/test_registry_contracts.py`).
- Verified all 3 task commits (`acc5c26`, `7b98a6d`, `53abe8c`) are ancestors of `HEAD` (`53abe8ce11e8208910a90d7c71cb3727c6818d4f`).
- Verified `ruff check`, `ruff format --check`, `basedpyright`, `ets2-realism registry validate` (`225 countries`), `pytest` (`34 passed` across registry/synthesis/taint/wheel + `19 passed` across offline invariants), and `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0`, `files_scanned: 233`).

---
*Phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit*
*Completed: 2026-12-14*
