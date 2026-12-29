---
phase: 15-global-225-225-coach-bus-speed-limit-audit
plan: 02
subsystem: registry
tags: [coach, bus, speed-limits, gcc, asia, clean-room, cc-by-4.0]

requires:
  - phase: 15-global-225-225-coach-bus-speed-limit-audit
    provides: "Wave 1 ProMods non-EU Coach audit pattern and clean-room Coach (bus): statutory_notes[] convention (15-01)"
provides:
  - "All 32 GCC/Iran/Yemen (7) and East/South/Southeast Asia (25) territories audited with clean-room primary-statute Summer and Winter M3 Class III touring-coach (bus) speed limits"
  - "India (IN) MoRTH Notification S.O. 1522(E) M3 statutory coach update (60/90/100 km/h with bus.motorway.urban_limit == 100 lockstep, car/truck frozen)"
  - "Clean-room Coach (bus): statutory_notes[] across all 32 GCC/Asia files documenting non-EU ceilings (IR 110, PK 110, KR 100), mandatory hardware limiters (SG 60, HK 70, MY 90, AE/OM 100), and strict D-03 heavy-vehicle fallbacks"
affects:
  - 15-05
  - 15-06

actuals:
  tokens: 6187
  tasks: 2
  commits: 2
  plan_head_before: 2d5c372de019bd8cdc08d1d5767b0e05969407ef
  plan_head_after: 87d8d9a1e469ed3d727e528767fe3ad3561551e9

tech-stack:
  added: []
  patterns:
    - "Pydantic CountryLawRecord.model_copy() + serialize_registry_json_bytes() deterministic UTF-8 no-BOM LF sorted JSON updates"
    - "Lockstep bus.motorway.urban_limit == bus.motorway.limit maintenance on non-ProMods global files while keeping car/truck frozen (D-04, D-07)"

key-files:
  created: []
  modified:
    - data/laws/countries/ae.json
    - data/laws/countries/af.json
    - data/laws/countries/bd.json
    - data/laws/countries/bh.json
    - data/laws/countries/bn.json
    - data/laws/countries/bt.json
    - data/laws/countries/hk.json
    - data/laws/countries/id.json
    - data/laws/countries/in.json
    - data/laws/countries/ir.json
    - data/laws/countries/jp.json
    - data/laws/countries/kh.json
    - data/laws/countries/kp.json
    - data/laws/countries/kr.json
    - data/laws/countries/kw.json
    - data/laws/countries/la.json
    - data/laws/countries/lk.json
    - data/laws/countries/mm.json
    - data/laws/countries/mo.json
    - data/laws/countries/mv.json
    - data/laws/countries/my.json
    - data/laws/countries/np.json
    - data/laws/countries/om.json
    - data/laws/countries/ph.json
    - data/laws/countries/pk.json
    - data/laws/countries/qa.json
    - data/laws/countries/sg.json
    - data/laws/countries/th.json
    - data/laws/countries/tl.json
    - data/laws/countries/tw.json
    - data/laws/countries/vn.json
    - data/laws/countries/ye.json

key-decisions:
  - "Applied India MoRTH Notification S.O. 1522(E) M3 bus limits (60/90/100 km/h with bus.motorway.urban_limit == 100 lockstep and urban 50 <= car 50) while leaving car and truck completely untouched (D-02, D-04, D-07)"
  - "Preserved national non-EU ceilings (IR 110, PK 110, KR 100), mandatory hardware speed limiters (SG 60, HK 70, MY 90, AE/OM 100), and strict D-03 heavy-vehicle parity across sparse GCC/Asia codes with winter == summer and zero speed_unit flips"

patterns-established:
  - "Clean-room 'Coach (bus): ...' statutory_notes[] provenance entry on all 32 GCC/IR/YE and East/South/SE Asia country JSON files (D-10)"

requirements-completed:
  - COACH-06

coverage:
  - id: D1
    description: "India (IN) updated to MoRTH Notification S.O. 1522(E) M3 touring-coach limits (60(50)/90(50)/100(100)) in both Summer and Winter with car/truck untouched and canonical JSON formatting"
    requirement: COACH-06
    verification:
      - kind: unit
        ref: "tests/test_coach_speed_limits.py + tests/test_registry_contracts.py + tests/test_global_registry_expansion.py"
        status: pass
    human_judgment: false
  - id: D2
    description: "All 32 GCC/IR/YE (7) and East/South/SE Asia (25) territories verified for non-EU ceilings (IR 110, PK 110, KR 100), hardware limiters (SG 60, HK 70, MY 90, AE/OM 100), strict D-03 heavy-vehicle fallbacks, winter == summer, bus.mw.u == bus.mw.limit, max_limit == limit, and speed_unit == kmh"
    requirement: COACH-06
    verification:
      - kind: unit
        ref: "tests/test_coach_speed_limits.py + tests/test_registry_contracts.py + tests/test_global_registry_expansion.py"
        status: pass
    human_judgment: false
  - id: D3
    description: "All 32 GCC/Asia files carry clean-room 'Coach (bus):' statutory_notes[] with 0 CC BY-SA/ODbL taint violations under ets2-realism audit taint and tests/test_license_taint_gate.py"
    requirement: COACH-06
    verification:
      - kind: unit
        ref: "tests/test_license_taint_gate.py + uv run --offline ets2-realism audit taint --json"
        status: pass
    human_judgment: false

duration: 4min
completed: 2026-12-26
status: complete
---

# Phase 15 Plan 02: GCC/IR/YE & East/South/SE Asia (32) Coach (`bus`) Speed-Limit Audit Summary

**Audited all 32 GCC/Iran/Yemen (7) and East/South/Southeast Asia (25) territories (`COACH-06` Part 1), applying India's MoRTH S.O. 1522(E) M3 coach update (`60/90/100` with `mw.u=100` lockstep) and clean-room `Coach (bus):` statutory notes with zero `car`/`truck` drift and zero license taint**

## Performance

- **Duration:** 4 min
- **Started:** 2026-12-26T17:24:08Z
- **Completed:** 2026-12-26T17:28:22Z
- **Tasks:** 2
- **Files modified:** 32

## Accomplishments
- Audited all 7 GCC/Iran/Yemen territories (`AE, BH, IR, KW, OM, QA, YE`) plus India (`IN`), updating `in.json` `bus` lanes in both Summer and Winter from `70(50)/90(50)/90(90)` to `60(50)/90(50)/100(100)` under *India MoRTH Notification S.O. 1522(E)* (`Motor Vehicles Act 1988 s. 112`) with `bus.motorway.urban_limit == 100` lockstep and `car`/`truck` completely frozen (`D-02`, `D-04`, `D-07`).
- Audited all 24 remaining East, South, and Southeast Asia territories (`AF, BD, BN, BT, HK, ID, JP, KH, KP, KR, LA, LK, MM, MO, MV, MY, NP, PH, PK, SG, TH, TL, TW, VN`), verifying statutory hardware speed limiters (`SG 60`, `HK 70`, `MY 90`, `AE/OM 100`), non-EU national ceilings (`IR 110`, `PK 110`, `KR 100`), national coach statutes (`JP, TW, VN, TH, BD, KH, LA, MM`), and strict `D-03` heavy-vehicle fallbacks (`AF, BN, BT, ID, KP, LK, MO, MV, NP, PH, TL`).
- Appended clean-room `"Coach (bus): ..."` primary-statute notes to `statutory_notes[]` across all 32 files (`D-10`), preserved canonical 3-lane ordering, `speed_unit == "kmh"`, `winter == summer`, `max_limit == limit`, and byte-identical `serialize_registry_json_bytes()` formatting, passing `65/65` pytest checks and `ets2-realism audit taint --json` (`0` violations across `233` files).

## Task Commits

Each task was committed atomically:

1. **Task 1: Audit 7 GCC/IR/YE territories and India MoRTH S.O. 1522(E) statutory Coach update** - `bfa294b` (`feat`)
2. **Task 2: Audit remaining 24 East, South and Southeast Asia territories with limiter rationales and D-03 fallbacks** - `87d8d9a` (`feat`)

## Files Created/Modified
- `data/laws/countries/{ae,bh,in,ir,kw,om,qa,ye}.json` - GCC/IR/YE + India statutory Coach limits (`IN` updated to `60/90/100` with `mw.u=100` lockstep) and clean-room `Coach (bus):` statutory notes.
- `data/laws/countries/{af,bd,bn,bt,hk,id,jp,kh,kp,kr,la,lk,mm,mo,mv,my,np,ph,pk,sg,th,tl,tw,vn}.json` - Verified East/South/SE Asia Coach limits, hardware limiter rationales, and strict D-03 heavy-vehicle fallback `Coach (bus):` statutory notes.

## Decisions Made
- Applied India's *MoRTH Notification S.O. 1522(E)* M3 highway ceiling (`60/90/100 km/h`, `mw.u=100`, urban `50 <= car 50`) while keeping `car` (`80/100/120`) and `truck` (`60/80/80`) frozen (`D-02`, `D-04`, `D-07`).
- Honored true non-EU ceilings (`IR 110`, `PK 110`, `KR 100`), statutory physical limiters (`SG 60`, `HK 70`, `MY 90`, `AE/OM 100`), and strict `D-03` heavy-vehicle parity across sparse GCC/Asia codes with zero fabricated winter coach speed drops (`D-01`, `D-02`, `D-03`, `D-04`).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- None.

## Known Stubs
None — all 32 GCC/IR/YE and East/South/SE Asia country records carry verified integer speed limits (`max_limit == limit`, `uncommon: null`, `winter == summer`) and clean-room `Coach (bus):` statutory notes.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Wave 2 Part 1 (`15-02`, 32 GCC/IR/YE + East/South/SE Asia files) is complete and verified; ready for `15-03` (Americas/Caribbean 48 files) and `15-04` (Africa/Oceania 68 files) to complete `COACH-06`, followed by `15-05` (allowlist + 225/225 pins) and `15-06` (docs + metadata).

## Self-Check: PASSED
- Verified all 32 modified country JSON files exist on disk and match canonical `serialize_registry_json_bytes()` formatting.
- Verified both task commits (`bfa294b`, `87d8d9a`) are ancestors of `HEAD` (`plan_head_before: 2d5c372de019bd8cdc08d1d5767b0e05969407ef`, `commits: 2`).
- Verified `65/65` pytest tests (`test_coach_speed_limits.py`, `test_registry_contracts.py`, `test_global_registry_expansion.py`, `test_license_taint_gate.py`) and `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0`).

---
*Phase: 15-global-225-225-coach-bus-speed-limit-audit*
*Completed: 2026-12-26*
