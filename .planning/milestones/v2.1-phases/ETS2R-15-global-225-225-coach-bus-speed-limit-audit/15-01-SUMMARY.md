---
phase: 15-global-225-225-coach-bus-speed-limit-audit
plan: 01
subsystem: registry
tags: [coach, bus, speed-limits, promods, clean-room, cc-by-4.0, tdd]

requires:
  - phase: 12-real-world-summer-winter-coach-bus-speed-limits-audit
    provides: "55 audited European Coach (bus) speed-limit pins, ProMods EU 3-class motorway.urban_limit parity pattern, and clean-room taint gate"
provides:
  - "All 22 active non-European ProMods territories (AM, AZ, GL, EG, IL, IQ, JO, LB, PS, SA, SY, DZ, LY, MA, TN, CN, KG, KZ, MN, TJ, TM, UZ) audited with primary-statute Summer and Winter M3 Class III touring-coach (bus) speed limits"
  - "5 statutory ProMods non-EU bus limit updates (EG mw 100->90, KZ 90/100/110 per D-01, MN 70/70/70, TN mw 90->100, UZ 90/90/90) with winter == summer"
  - "Uniform 3-class (car/truck/bus) motorway.urban_limit == motorway.limit parity across all 20 motorway-bearing ProMods non-EU territories and motorway.urban_limit == 50 preservation on no-motorway GL and PS"
  - "PROMODS_NON_EU_22_ISO2S, PROMODS_NON_EU_MOTORWAY_20_EXPECTED_MWU, PROMODS_NON_EU_NO_MOTORWAY_2_ISO2S, PINNED_PROMODS_NON_EU_BUS_SUMMER, and global RealismSnapshot regression test in tests/test_coach_speed_limits.py"
affects:
  - 15-02
  - 15-03
  - 15-04
  - 15-05
  - 15-06

actuals:
  tokens: 13604
  tasks: 2
  commits: 4
  plan_head_before: d5b38c1fb217359711e6afbc9d8a13d2fe032465
  plan_head_after: 2c343d304526a8f9ea8d232b6929257ec3fabe96

tech-stack:
  added: []
  patterns:
    - "Pydantic CountryLawRecord.model_copy() + serialize_registry_json_bytes() deterministic UTF-8 no-BOM LF sorted JSON updates"
    - "3-class motorway.urban_limit == motorway.limit parity for motorway-bearing ProMods non-EU territories paired with explicit no-motorway preservation (GL, PS)"
    - "Global 225-country RealismSnapshot verification using load_prices_lockfile(LOCK_PATH)"

key-files:
  created: []
  modified:
    - data/laws/countries/am.json
    - data/laws/countries/az.json
    - data/laws/countries/cn.json
    - data/laws/countries/dz.json
    - data/laws/countries/eg.json
    - data/laws/countries/gl.json
    - data/laws/countries/il.json
    - data/laws/countries/iq.json
    - data/laws/countries/jo.json
    - data/laws/countries/kg.json
    - data/laws/countries/kz.json
    - data/laws/countries/lb.json
    - data/laws/countries/ly.json
    - data/laws/countries/ma.json
    - data/laws/countries/mn.json
    - data/laws/countries/ps.json
    - data/laws/countries/sa.json
    - data/laws/countries/sy.json
    - data/laws/countries/tj.json
    - data/laws/countries/tm.json
    - data/laws/countries/tn.json
    - data/laws/countries/uz.json
    - tests/test_coach_speed_limits.py

key-decisions:
  - "Honored Kazakhstan's national intercity bus ceiling (90/100/110 km/h under PDD s. 10.3) rather than capping at EU 100 km/h (D-01)"
  - "Aligned 3-class motorway.urban_limit == motorway.limit on all 20 motorway-bearing non-EU ProMods territories while preserving motorway.urban_limit == 50 on verified no-motorway GL and PS (D-05, D-06)"
  - "Passed load_prices_lockfile(LOCK_PATH) into build_realism_snapshot() in test_promods_non_eu_pinned_coach_limits_and_motorway_urban_limit_parity so non-vanilla ProMods territories are verified end-to-end inside the full 225-country snapshot"

patterns-established:
  - "Clean-room 'Coach (bus): ...' statutory_notes[] entry on every audited non-EU territory file (D-10)"
  - "Strict TDD RED -> GREEN commit sequence with JUnit XML evidence validated via gsd-tools check tdd-red-evidence"

requirements-completed:
  - COACH-05

coverage:
  - id: D1
    description: "All 22 active non-European ProMods territories audited with primary-statute Summer & Winter M3 Class III touring-coach limits (including EG 80/90/90, KZ 90/100/110, MN 70/70/70, TN 80/90/100, UZ 90/90/90) and winter == summer"
    requirement: COACH-05
    verification:
      - kind: unit
        ref: "tests/test_coach_speed_limits.py#test_promods_non_eu_pinned_coach_limits_and_motorway_urban_limit_parity"
        status: pass
      - kind: integration
        ref: "tests/test_registry_contracts.py + tests/test_global_registry_expansion.py"
        status: pass
    human_judgment: false
  - id: D2
    description: "20 motorway-bearing ProMods non-EU territories enforce 3-class motorway.urban_limit == motorway.limit parity; verified no-motorway GL and PS preserve motorway.urban_limit == 50 across car/truck/bus"
    requirement: COACH-05
    verification:
      - kind: unit
        ref: "tests/test_coach_speed_limits.py#test_promods_non_eu_pinned_coach_limits_and_motorway_urban_limit_parity"
        status: pass
    human_judgment: false
  - id: D3
    description: "All 22 ProMods non-EU files carry clean-room 'Coach (bus):' statutory_notes[] with zero CC BY-SA/ODbL taint violations and canonical deterministic JSON serialization"
    requirement: COACH-05
    verification:
      - kind: unit
        ref: "tests/test_license_taint_gate.py + uv run --offline ets2-realism audit taint --json"
        status: pass
    human_judgment: false

duration: 9min
completed: 2026-12-26
status: complete
---

# Phase 15 Plan 01: ProMods Non-EU 22/22 Coach (`bus`) Speed-Limit Audit Summary

**Audited all 22 active non-European ProMods territories (`COACH-05`) with 5 statutory touring-coach limit fixes (`EG`, `KZ`, `MN`, `TN`, `UZ`), 20-country 3-class `motorway.urban_limit` parity, `GL`/`PS` no-motorway preservation, and global `RealismSnapshot` regression pins**

## Performance

- **Duration:** 9 min
- **Started:** 2026-12-26T16:30:56Z
- **Completed:** 2026-12-26T16:39:18Z
- **Tasks:** 2 (1 tracer + 1 expansion)
- **Files modified:** 23

## Accomplishments
- Completed the Wave 1 vertical tracer slice across 11 EU-fringe + ProMods Middle East territories (`AM, AZ, GL, EG, IL, IQ, JO, LB, PS, SA, SY`), correcting `EG` motorway coach limit (`100 -> 90 km/h`), enforcing 3-class `motorway.urban_limit == motorway.limit` on all 9 motorway-bearing territories, and preserving `motorway.urban_limit == 50` on no-motorway `GL` and `PS` (`D-05`, `D-06`).
- Expanded cleanly to all 11 ProMods Maghreb + The Great Steppe territories (`DZ, LY, MA, TN, CN, KG, KZ, MN, TJ, TM, UZ`), applying statutory coach corrections for `KZ` (`90/100/110` per `D-01`), `MN` (`70/70/70`), `TN` (`80/90/100`), and `UZ` (`90/90/90`) plus 3-class `motorway.urban_limit` parity across all 20 motorway-bearing ProMods non-EU territories.
- Appended clean-room `"Coach (bus): ..."` primary-statute notes to `statutory_notes[]` across all 22 JSON files (`D-10`), preserved all `car`/`truck` non-motorway limits and `speed_unit` values (`D-04`), serialized every file byte-identically under `serialize_registry_json_bytes()`, and verified `65/65` pytest tests + `ruff` + `basedpyright` + `ets2-realism audit taint --json` (`0` violations across `233` files).

## Task Commits

Each task followed strict TDD RED -> GREEN atomic commit ordering:

1. **Task 1 (RED): ProMods non-EU tracer tests (EU-fringe + ME)** - `51c8170` (`test`)
   - Verified RED (`RED_EVIDENCE_OK` via JUnit XML classifier): `test_promods_non_eu_pinned_coach_limits_and_motorway_urban_limit_parity` failed on `AM summer bus mismatch (('motorway', 90, 60) != ('motorway', 90, 90))` with zero collection/fixture faults.
2. **Task 1 (GREEN): Audit 11 ProMods EU-fringe and Middle East coach speed limits** - `dc02bc8` (`feat`)
   - Tracer feedback gate re-verified end-to-end (`30 passed`, `0` taint violations) before expanding to Task 2.
3. **Task 2 (RED): Expand ProMods non-EU pins to all 22 Maghreb and TGS territories** - `bc574f0` (`test`)
   - Verified RED (`RED_EVIDENCE_OK` via JUnit XML classifier): `test_promods_non_eu_pinned_coach_limits_and_motorway_urban_limit_parity` failed on `CN summer bus mismatch (('motorway', 100, 50) != ('motorway', 100, 100))` with zero collection/fixture faults.
4. **Task 2 (GREEN): Audit 11 ProMods Maghreb and The Great Steppe coach speed limits** - `2c343d3` (`feat`)

## Files Created/Modified
- `data/laws/countries/{am,az,eg,gl,il,iq,jo,lb,ps,sa,sy}.json` - Wave 1 tracer EU-fringe + ProMods Middle East statutory Coach limits, 9-country 3-class `motorway.urban_limit` parity, `GL`/`PS` `50` preservation, and clean-room `Coach (bus):` statutory notes.
- `data/laws/countries/{cn,dz,kg,kz,ly,ma,mn,tj,tm,tn,uz}.json` - ProMods Maghreb + The Great Steppe statutory Coach limits (`KZ 90/100/110`, `MN 70/70/70`, `TN 80/90/100`, `UZ 90/90/90`), 11-country 3-class `motorway.urban_limit` parity, and clean-room `Coach (bus):` statutory notes.
- `tests/test_coach_speed_limits.py` - Added `PROMODS_NON_EU_22_ISO2S`, `PROMODS_NON_EU_NO_MOTORWAY_2_ISO2S`, `PROMODS_NON_EU_MOTORWAY_20_EXPECTED_MWU`, `PINNED_PROMODS_NON_EU_BUS_SUMMER`, and `test_promods_non_eu_pinned_coach_limits_and_motorway_urban_limit_parity`.

## Decisions Made
- Honored Kazakhstan's national statutory ceiling (`90/100/110 km/h` under PDD s. 10.3) without imposing an artificial EU `100 km/h` cap (`D-01`).
- Kept all `car`/`truck` non-motorway values, `lights_mandatory`, `speed_unit`, and `sources` frozen (`D-04`), mutating `car`/`truck` exclusively for `motorway.urban_limit == motorway.limit` on the 20 motorway-bearing ProMods non-EU territories (`D-05`) and keeping `GL`/`PS` untouched at `50` (`D-06`).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Passed `prices_lock=load_prices_lockfile(LOCK_PATH)` into global `build_realism_snapshot()` verification**
- **Found during:** Task 1 GREEN verification
- **Issue:** Calling `build_realism_snapshot()` without `prices_lock` defaults to `vanilla_only=True` (36 Vanilla+DLC countries only), causing `KeyError: 'AM'` when checking non-vanilla ProMods territories in the snapshot.
- **Fix:** Loaded `LOCK_PATH` via `load_prices_lockfile(LOCK_PATH)` and passed `prices_lock=prices_lock` into `build_realism_snapshot()` so all 22 ProMods non-EU territories are resolved and verified inside the full 225-country Summer and Winter snapshots.
- **Files modified:** `tests/test_coach_speed_limits.py`
- **Verification:** `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_license_taint_gate.py -q --tb=short` passed (`30 passed`).
- **Committed in:** `dc02bc8` (part of Task 1 GREEN commit)

---

**Total deviations:** 1 auto-fixed (1 Rule 1 bug in test snapshot fixture call)
**Impact on plan:** Strengthened end-to-end tracer verification against the real 225-country `RealismSnapshot` pipeline with zero scope creep.

## Issues Encountered
- None beyond the `build_realism_snapshot(..., prices_lock=...)` test call fix documented above.

## Known Stubs
None — all 22 ProMods non-EU country records carry verified integer speed limits (`max_limit == limit`, `uncommon: null`) and clean-room `Coach (bus):` statutory notes.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Wave 1 (`15-01`, `COACH-05`) is complete and verified; ready for Wave 2 global expansion plans (`15-02` GCC/Asia, `15-03` Americas/Caribbean, `15-04` Africa/Oceania).

## Self-Check: PASSED
- Verified all 23 modified files exist on disk (`22` ProMods non-EU country JSONs + `tests/test_coach_speed_limits.py`).
- Verified all 4 commits (`51c8170`, `dc02bc8`, `bc574f0`, `2c343d3`) are ancestors of `HEAD` (`plan_head_before: d5b38c1fb217359711e6afbc9d8a13d2fe032465`, `commits: 4`).
- Verified `65/65` pytest tests, `ruff check`, `ruff format --check`, `basedpyright`, and `ets2-realism audit taint --json` (`violation_count: 0`).

---
*Phase: 15-global-225-225-coach-bus-speed-limit-audit*
*Completed: 2026-12-26*
