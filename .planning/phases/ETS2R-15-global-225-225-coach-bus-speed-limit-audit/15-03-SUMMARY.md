---
phase: 15-global-225-225-coach-bus-speed-limit-audit
plan: 03
subsystem: registry
tags: [coach, bus, speed-limits, americas, caribbean, mph, dom, clean-room, cc-by-4.0]

requires:
  - phase: 15-global-225-225-coach-bus-speed-limit-audit
    provides: "Wave 1 ProMods non-EU Coach audit pattern and clean-room Coach (bus): statutory_notes[] convention (15-01)"
provides:
  - "All 48 Americas & Caribbean territories (34 North/Central America & Caribbean + 14 South America/Atlantic) audited with clean-room primary-statute Summer and Winter M3 Class III touring-coach (bus) speed limits"
  - "7 statutory bus updates: AR (90/90/100 per Ley 24.449 Art. 51), PR (35/45/55 mph per Ley 22-2000 Art. 5.02(f)), French DOM sovereign parity on GP/MQ/GF (80/90/100 matching FR per Code de la Route Art. R413-10), and strict D-03 heavy-vehicle fallbacks removing unverified bus > truck uplifts on DM (30 mph) and VC (25 mph) with bus.motorway.urban_limit lockstep"
  - "All 14 Americas imperial mph territories (AG, BM, BS, DM, FK, GD, KN, KY, LC, PR, TC, US, VC, VG) preserved on speed_unit == 'mph' with limit/urban_limit/max_limit <= 75 mph and car/truck frozen"
affects:
  - 15-05
  - 15-06

actuals:
  tokens: 10286
  tasks: 2
  commits: 2
  plan_head_before: f44b82cb7b45c301ec22ac8b7b8731b66a10cb7b
  plan_head_after: fefdad177ece8c063434d0ca633ec2e538c3c1d7

tech-stack:
  added: []
  patterns:
    - "Pydantic CountryLawRecord.model_copy() + serialize_registry_json_bytes() deterministic UTF-8 no-BOM LF sorted JSON updates"
    - "French DOM sovereign parity (GP, MQ, GF matching FR 80/90/100) and strict D-03 heavy-vehicle fallback removing unverified island bus > truck uplifts (DM 30 mph, VC 25 mph) with bus.motorway.urban_limit lockstep"

key-files:
  created: []
  modified:
    - data/laws/countries/ag.json
    - data/laws/countries/ar.json
    - data/laws/countries/aw.json
    - data/laws/countries/bb.json
    - data/laws/countries/bm.json
    - data/laws/countries/bo.json
    - data/laws/countries/br.json
    - data/laws/countries/bs.json
    - data/laws/countries/bz.json
    - data/laws/countries/ca.json
    - data/laws/countries/cl.json
    - data/laws/countries/co.json
    - data/laws/countries/cr.json
    - data/laws/countries/cu.json
    - data/laws/countries/cw.json
    - data/laws/countries/dm.json
    - data/laws/countries/do.json
    - data/laws/countries/ec.json
    - data/laws/countries/fk.json
    - data/laws/countries/gd.json
    - data/laws/countries/gf.json
    - data/laws/countries/gp.json
    - data/laws/countries/gt.json
    - data/laws/countries/gy.json
    - data/laws/countries/hn.json
    - data/laws/countries/ht.json
    - data/laws/countries/jm.json
    - data/laws/countries/kn.json
    - data/laws/countries/ky.json
    - data/laws/countries/lc.json
    - data/laws/countries/mq.json
    - data/laws/countries/mx.json
    - data/laws/countries/ni.json
    - data/laws/countries/pa.json
    - data/laws/countries/pe.json
    - data/laws/countries/pm.json
    - data/laws/countries/pr.json
    - data/laws/countries/py.json
    - data/laws/countries/sr.json
    - data/laws/countries/sv.json
    - data/laws/countries/sx.json
    - data/laws/countries/tc.json
    - data/laws/countries/tt.json
    - data/laws/countries/us.json
    - data/laws/countries/uy.json
    - data/laws/countries/vc.json
    - data/laws/countries/ve.json
    - data/laws/countries/vg.json

key-decisions:
  - "Applied French DOM sovereign Code de la Route Art. R413-10 parity (80/90/100 km/h matching metropolitan FR) to Guadeloupe (GP), Martinique (MQ), and French Guiana (GF) while keeping autonomous overseas ordinances (AW, BM, CW, FK, KY, PM, PR, SX, TC, VG) distinct (D-03)"
  - "Applied Puerto Rico Ley 22-2000 Art. 5.02(f) (-10 mph -> 35/45/55 mph), Argentina Ley 24.449 Art. 51 omnibus autopista 100 km/h (90/90/100), and strict D-03 heavy-vehicle fallbacks removing unverified bus > truck uplifts on Dominica (DM 30 mph) and St. Vincent & Grenadines (VC 25 mph) with bus.motorway.urban_limit lockstep and car/truck frozen (D-03, D-04, D-07)"

patterns-established:
  - "Clean-room 'Coach (bus): ...' statutory_notes[] provenance entry across all 48 Americas & Caribbean country JSON files with all 14 imperial mph assignments preserved <= 75 mph (D-10)"

requirements-completed:
  - COACH-06

coverage:
  - id: D1
    description: "All 34 North/Central America & Caribbean territories audited with 5 statutory bus updates (GP/MQ 80/90/100, PR 35/45/55 mph, DM 30 mph, VC 25 mph with mw.u lockstep), 13 preserved mph units <= 75, and clean-room Coach (bus): statutory_notes[]"
    requirement: COACH-06
    verification:
      - kind: unit
        ref: "tests/test_coach_speed_limits.py + tests/test_global_registry_expansion.py + tests/test_license_taint_gate.py"
        status: pass
    human_judgment: false
  - id: D2
    description: "All 14 South America & South Atlantic territories audited with 2 statutory bus updates (AR 90/90/100 with mw.u=100 lockstep, GF 80/90/100 French DOM parity), preserved FK mph unit <= 75, and clean-room Coach (bus): statutory_notes[]"
    requirement: COACH-06
    verification:
      - kind: unit
        ref: "tests/test_coach_speed_limits.py + tests/test_registry_contracts.py + tests/test_global_registry_expansion.py"
        status: pass
    human_judgment: false
  - id: D3
    description: "All 48 Americas & Caribbean JSON files maintain car/truck freeze, winter == summer parity, canonical 3-lane ordering, byte-identical serialize_registry_json_bytes() formatting, validate_law_registry() zero issues, and 0 CC BY-SA/ODbL taint violations"
    requirement: COACH-06
    verification:
      - kind: unit
        ref: "tests/test_license_taint_gate.py + uv run --offline ets2-realism audit taint --json"
        status: pass
    human_judgment: false

duration: 5min
completed: 2026-12-26
status: complete
---

# Phase 15 Plan 03: Americas & Caribbean (48) Coach (`bus`) Speed-Limit Audit Summary

**Audited all 48 Americas & Caribbean territories (`COACH-06` Part 2: 34 North/Central America & Caribbean + 14 South America/Atlantic), applying all 7 verified statutory `bus` fixes (`AR`, `PR`, `GP`, `MQ`, `GF`, `DM`, `VC`), preserving all 14 imperial `mph` units (`<= 75 mph`), freezing `car`/`truck`, and recording clean-room `Coach (bus):` statutory notes with zero license taint**

## Performance

- **Duration:** 5 min
- **Started:** 2026-12-26T17:31:26Z
- **Completed:** 2026-12-26T17:36:03Z
- **Tasks:** 2
- **Files modified:** 48

## Accomplishments
- Audited all 34 North/Central America and Caribbean territories (`AG, AW, BB, BM, BS, BZ, CA, CR, CU, CW, DM, DO, GD, GP, GT, HN, HT, JM, KN, KY, LC, MQ, MX, NI, PA, PM, PR, SV, SX, TC, TT, US, VC, VG`), applying 5 verified statutory `bus` corrections: French DOM parity matching `FR` on `GP` and `MQ` (`80(50)/90(50)/100(100)`), Puerto Rico *Ley 22-2000 Art. 5.02(f)* `-10 mph` heavy-vehicle/bus limits on `PR` (`35(25)/45(25)/55(55) mph`), and strict `D-03` heavy-vehicle fallbacks removing unverified `bus > truck` uplifts on `DM` (`30 mph`, `mw.u=30`) and `VC` (`25 mph`, `mw.u=25`).
- Audited all 14 South America and South Atlantic territories (`AR, BO, BR, CL, CO, EC, FK, GF, GY, PE, PY, SR, UY, VE`), applying 2 verified statutory `bus` corrections: Argentina *Ley Nacional de Transito 24.449 Art. 51* omnibus `100 km/h` autopista limit on `AR` (`90(60)/90(60)/100(100)` with `mw.u=100` lockstep) and French DOM parity on `GF` (`80(50)/90(50)/100(100)`).
- Preserved all 14 Americas `speed_unit == "mph"` territories (`AG, BM, BS, DM, FK, GD, KN, KY, LC, PR, TC, US, VC, VG`) strictly `<= 75 mph` (including `US` `70 mph` per `D-01`), kept `car`/`truck` untouched (`D-04`), verified `winter == summer`, `max_limit == limit`, `bus.motorway.urban_limit == bus.motorway.limit` (`D-07`), canonical 3-lane ordering, `validate_law_registry()` zero issues, `65/65` pytest passes, and `ets2-realism audit taint --json` (`0` violations across `233` files).

## Task Commits

Each task was committed atomically:

1. **Task 1: Audit 34 North/Central America and Caribbean territories (including GP, MQ, PR, DM, VC statutory fixes)** - `2a729e1` (`feat`)
2. **Task 2: Audit 14 South America and South Atlantic territories (including AR and GF statutory fixes)** - `fefdad1` (`feat`)

## Files Created/Modified
- `data/laws/countries/{ag,aw,bb,bm,bs,bz,ca,cr,cu,cw,dm,do,gd,gp,gt,hn,ht,jm,kn,ky,lc,mq,mx,ni,pa,pm,pr,sv,sx,tc,tt,us,vc,vg}.json` - 34 North/Central America & Caribbean territories with 5 statutory `bus` fixes (`GP, MQ, PR, DM, VC`), 13 preserved `mph` units `<= 75`, and clean-room `Coach (bus):` statutory notes.
- `data/laws/countries/{ar,bo,br,cl,co,ec,fk,gf,gy,pe,py,sr,uy,ve}.json` - 14 South America & South Atlantic territories with 2 statutory `bus` fixes (`AR, GF`), preserved `FK` `mph` unit `<= 75`, and clean-room `Coach (bus):` statutory notes.

## Decisions Made
- Applied French DOM sovereign *Code de la Route Art. R413-10* parity (`80/90/100 km/h` matching metropolitan `FR`) across `GP`, `MQ`, and `GF` while keeping autonomous local traffic ordinances (`AW, BM, CW, FK, KY, PM, PR, SX, TC, VG`) modeled under their own codes (`D-03`).
- Removed unverified `bus > truck` uplifts on `DM` (`35 -> 30 mph`) and `VC` (`30 -> 25 mph`) under strict `D-03` heavy-vehicle fallback, updated `PR` (`35/45/55 mph`) and `AR` (`90/90/100 km/h`), and kept `bus.motorway.urban_limit == bus.motorway.limit` in lockstep with `car`/`truck` frozen (`D-04`, `D-07`).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- None.

## Known Stubs
None — all 48 Americas & Caribbean country records carry verified integer speed limits (`max_limit == limit`, `uncommon: null`, `winter == summer`) and clean-room `Coach (bus):` statutory notes.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Wave 2 Part 2 (`15-03`, 48 Americas & Caribbean files) is complete and verified; ready for `15-04` (Africa/Oceania 68 files) to complete `COACH-06`, followed by `15-05` (allowlist + `225/225` pins) and `15-06` (docs + metadata).

## Self-Check: PASSED
- Verified all 48 modified country JSON files exist on disk and match canonical `serialize_registry_json_bytes()` formatting.
- Verified both task commits (`2a729e1`, `fefdad1`) are ancestors of `HEAD` (`plan_head_before: f44b82cb7b45c301ec22ac8b7b8731b66a10cb7b`, `commits: 2`).
- Verified `validate_law_registry()` (`0` issues), `65/65` pytest tests (`test_coach_speed_limits.py`, `test_registry_contracts.py`, `test_global_registry_expansion.py`, `test_license_taint_gate.py`), and `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0`).

---
*Phase: 15-global-225-225-coach-bus-speed-limit-audit*
*Completed: 2026-12-26*
