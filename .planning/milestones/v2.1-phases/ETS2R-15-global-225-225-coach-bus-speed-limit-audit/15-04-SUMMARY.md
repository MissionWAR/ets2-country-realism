---
phase: 15-global-225-225-coach-bus-speed-limit-audit
plan: 04
subsystem: registry
tags: [coach, bus, speed-limits, africa, oceania, dom, limiters, mph, clean-room, cc-by-4.0]

requires:
  - phase: 15-global-225-225-coach-bus-speed-limit-audit
    provides: "Wave 1 ProMods non-EU Coach audit pattern and clean-room Coach (bus): statutory_notes[] convention (15-01)"
provides:
  - "All 68 Sub-Saharan Africa/Western Sahara (52) and Oceania (16) territories audited with clean-room primary-statute Summer and Winter M3 Class III touring-coach (bus) speed limits"
  - "2 French DOM sovereign Code de la Route Art. R413-10 parity updates: RE (80/90/100, exp 100->90 matching FR) and YT (80/90/90, 70/80/80->80/90/90 capped at car 90 with bus.motorway.urban_limit=90 lockstep)"
  - "Statutory hardware speed-limiter regimes documented across AU (ADR 65/00 100 km/h), KE/TZ/UG (EAC PSV 80 km/h), RW (RURA/RNP 60 km/h), and NG (FRSC), plus SADC 100 km/h (ZA, BW, NA, MZ, SZ, ZM), NZ 90 km/h Road User Rule 2004, autonomous Pacific ordinances (NC, PF), LR mph <= 75 preservation, and strict D-03 heavy-vehicle fallbacks"
affects:
  - 15-05
  - 15-06

actuals:
  tokens: 11710
  tasks: 2
  commits: 2
  plan_head_before: bac4dee3b33a6dfa1b7c6641e8da6b69deaee487
  plan_head_after: 48323c725cdf9d499bb9f063b537af78ac03253b

tech-stack:
  added: []
  patterns:
    - "Pydantic CountryLawRecord.model_copy() + serialize_registry_json_bytes() deterministic UTF-8 no-BOM LF sorted JSON updates"
    - "French DOM sovereign parity (RE 80/90/100, YT 80/90/90 capped at car 90 with mw.u=90 lockstep) alongside autonomous Pacific ordinances (NC, PF) and strict D-03 heavy-vehicle fallbacks"

key-files:
  created: []
  modified:
    - data/laws/countries/ao.json
    - data/laws/countries/au.json
    - data/laws/countries/bf.json
    - data/laws/countries/bi.json
    - data/laws/countries/bj.json
    - data/laws/countries/bw.json
    - data/laws/countries/cd.json
    - data/laws/countries/cf.json
    - data/laws/countries/cg.json
    - data/laws/countries/ci.json
    - data/laws/countries/cm.json
    - data/laws/countries/cv.json
    - data/laws/countries/dj.json
    - data/laws/countries/eh.json
    - data/laws/countries/er.json
    - data/laws/countries/et.json
    - data/laws/countries/fj.json
    - data/laws/countries/fm.json
    - data/laws/countries/ga.json
    - data/laws/countries/gh.json
    - data/laws/countries/gm.json
    - data/laws/countries/gn.json
    - data/laws/countries/gq.json
    - data/laws/countries/gw.json
    - data/laws/countries/ke.json
    - data/laws/countries/ki.json
    - data/laws/countries/km.json
    - data/laws/countries/lr.json
    - data/laws/countries/ls.json
    - data/laws/countries/mg.json
    - data/laws/countries/mh.json
    - data/laws/countries/ml.json
    - data/laws/countries/mr.json
    - data/laws/countries/mu.json
    - data/laws/countries/mw.json
    - data/laws/countries/mz.json
    - data/laws/countries/na.json
    - data/laws/countries/nc.json
    - data/laws/countries/ne.json
    - data/laws/countries/ng.json
    - data/laws/countries/nr.json
    - data/laws/countries/nz.json
    - data/laws/countries/pf.json
    - data/laws/countries/pg.json
    - data/laws/countries/pw.json
    - data/laws/countries/re.json
    - data/laws/countries/rw.json
    - data/laws/countries/sb.json
    - data/laws/countries/sc.json
    - data/laws/countries/sd.json
    - data/laws/countries/sl.json
    - data/laws/countries/sn.json
    - data/laws/countries/so.json
    - data/laws/countries/ss.json
    - data/laws/countries/st.json
    - data/laws/countries/sz.json
    - data/laws/countries/td.json
    - data/laws/countries/tg.json
    - data/laws/countries/to.json
    - data/laws/countries/tv.json
    - data/laws/countries/tz.json
    - data/laws/countries/ug.json
    - data/laws/countries/vu.json
    - data/laws/countries/ws.json
    - data/laws/countries/yt.json
    - data/laws/countries/za.json
    - data/laws/countries/zm.json
    - data/laws/countries/zw.json

key-decisions:
  - "Applied French DOM sovereign Code de la Route Art. R413-10 parity to Reunion (RE 80/90/100 matching metropolitan FR) and Mayotte (YT 80/90/90 capped at Mayotte's 90 km/h car ceiling with bus.motorway.urban_limit=90 lockstep) while keeping autonomous Pacific ordinances (NC 80/90/90, PF 70/80/80) distinct (D-03, D-07)"
  - "Documented mandatory hardware speed-limiter regimes (AU ADR 65/00 100 km/h, KE/TZ/UG EAC PSV 80 km/h, RW RURA/RNP 60 km/h, NG FRSC), SADC 100 km/h codes (ZA, BW, NA, MZ, SZ, ZM), NZ Road User Rule 2004 90 km/h heavy-vehicle cap, LR imperial mph <= 75 preservation, and strict D-03 heavy-vehicle fallbacks across sparse African and Pacific island codes with car/truck frozen and winter == summer (D-02, D-03, D-04)"

patterns-established:
  - "Clean-room 'Coach (bus): ...' statutory_notes[] provenance entry completed across all 170/170 audited non-European country JSON files (D-10)"

requirements-completed:
  - COACH-06

coverage:
  - id: D1
    description: "All 52 Sub-Saharan Africa and Western Sahara territories audited with 2 French DOM statutory bus updates (RE 80/90/100, YT 80/90/90 with mw.u=90 lockstep), EAC PSV & FRSC limiter rationales (KE/TZ/UG 80, RW 60, NG), SADC 100 km/h codes, LR mph <= 75 preservation, and clean-room Coach (bus): statutory_notes[]"
    requirement: COACH-06
    verification:
      - kind: unit
        ref: "tests/test_coach_speed_limits.py + tests/test_global_registry_expansion.py + tests/test_license_taint_gate.py"
        status: pass
    human_judgment: false
  - id: D2
    description: "All 16 Oceania territories audited with AU ADR 65/00 100 km/h limiter, NZ Road User Rule 2004 90 km/h cap, autonomous NC/PF ordinances, strict D-03 Pacific island heavy-vehicle fallbacks, and clean-room Coach (bus): statutory_notes[]"
    requirement: COACH-06
    verification:
      - kind: unit
        ref: "tests/test_coach_speed_limits.py + tests/test_registry_contracts.py + tests/test_global_registry_expansion.py"
        status: pass
    human_judgment: false
  - id: D3
    description: "All 68 Africa/Western Sahara and Oceania JSON files maintain car/truck freeze, winter == summer parity, canonical 3-lane ordering, byte-identical serialize_registry_json_bytes() formatting, validate_law_registry() zero issues, and 0 CC BY-SA/ODbL taint violations"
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

# Phase 15 Plan 04: Sub-Saharan Africa & Oceania (68) Coach (`bus`) Speed-Limit Audit Summary

**Audited all 68 Sub-Saharan Africa/Western Sahara (52) and Oceania (16) territories (`COACH-06` Part 3), completing all 170/170 non-European JSON audits with French DOM parity on `RE` (`80/90/100`) and `YT` (`80/90/90`, `mw.u=90` lockstep), statutory limiter regimes (`AU`, `KE`, `TZ`, `UG`, `RW`, `NG`), `LR` `mph <= 75` preservation, frozen `car`/`truck`, and clean-room `Coach (bus):` notes with zero license taint**

## Performance

- **Duration:** 5 min
- **Started:** 2026-12-26T17:38:41Z
- **Completed:** 2026-12-26T17:43:29Z
- **Tasks:** 2
- **Files modified:** 68

## Accomplishments
- Audited all 52 Sub-Saharan Africa and Western Sahara territories (`AO, BF, BI, BJ, BW, CD, CF, CG, CI, CM, CV, DJ, EH, ER, ET, GA, GH, GM, GN, GQ, GW, KE, KM, LR, LS, MG, ML, MR, MU, MW, MZ, NA, NE, NG, RE, RW, SC, SD, SL, SN, SO, SS, ST, SZ, TD, TG, TZ, UG, YT, ZA, ZM, ZW`), applying the 2 verified French DOM sovereign *Code de la Route Art. R413-10* parity updates on `RE` (`exp 100 -> 90` -> `80(50)/90(50)/100(100)`, matching `FR`) and `YT` (`70/80/80 -> 80/90/90`, `mw.u 80 -> 90` lockstep, capped at Mayotte `car 90 km/h`), preserving `LR` `speed_unit == "mph"` (`40(25)/45(25)/45(45)` `<= 75 mph`), and documenting mandatory EAC PSV / FRSC hardware governors (`KE, TZ, UG, RW, NG`), SADC `100 km/h` codes (`ZA, BW, NA, MZ, SZ, ZM`), Moroccan Law 52-05 alignment on `EH`, and strict `D-03` fallbacks.
- Audited all 16 Oceania territories (`AU, FJ, FM, KI, MH, NC, NR, NZ, PF, PG, PW, SB, TO, TV, VU, WS`), documenting Australia Federal ADR 65/00 mandatory `100 km/h` heavy omnibus speed limiter (`AU`), New Zealand *Land Transport (Road User) Rule 2004* `90 km/h` heavy-vehicle ceiling (`NZ`), autonomous overseas ordinances (`NC 80/90/90`, `PF 70/80/80`), and strict `D-03` Pacific island heavy-vehicle fallbacks (`FJ, FM, KI, MH, NR, PG, PW, SB, TO, TV, VU, WS`).
- Verified all 68 files maintain frozen `car`/`truck` rules (`D-04`), `winter == summer`, `max_limit == limit`, `uncommon: null`, `bus.motorway.urban_limit == bus.motorway.limit` (`D-07`), canonical 3-lane ordering, byte-identical `serialize_registry_json_bytes()` formatting, `validate_law_registry()` (`0` issues), `65/65` pytest passes (`test_coach_speed_limits.py`, `test_registry_contracts.py`, `test_global_registry_expansion.py`, `test_license_taint_gate.py`), and `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0` across `233` files).

## Task Commits

Each task was committed atomically:

1. **Task 1: Audit 52 Sub-Saharan Africa and Western Sahara territories (including RE and YT French DOM parity)** - `5b6e381` (`feat`)
2. **Task 2: Audit 16 Oceania territories (AU ADR 65/00, NZ Road User Rule 2004, autonomous territories and Pacific D-03 fallbacks)** - `48323c7` (`feat`)

## Files Created/Modified
- `data/laws/countries/{ao,bf,bi,bj,bw,cd,cf,cg,ci,cm,cv,dj,eh,er,et,ga,gh,gm,gn,gq,gw,ke,km,lr,ls,mg,ml,mr,mu,mw,mz,na,ne,ng,re,rw,sc,sd,sl,sn,so,ss,st,sz,td,tg,tz,ug,yt,za,zm,zw}.json` - 52 Sub-Saharan Africa & Western Sahara territories with `RE`/`YT` French DOM parity fixes, `LR` preserved as `mph <= 75`, and clean-room `Coach (bus):` statutory notes.
- `data/laws/countries/{au,fj,fm,ki,mh,nc,nr,nz,pf,pg,pw,sb,to,tv,vu,ws}.json` - 16 Oceania territories with AU ADR 65/00, NZ Road User Rule 2004, autonomous NC/PF ordinances, Pacific D-03 fallbacks, and clean-room `Coach (bus):` statutory notes.

## Decisions Made
- Applied French DOM sovereign *Code de la Route Art. R413-10* parity to Reunion (`RE 80/90/100` matching `FR`) and Mayotte (`YT 80/90/90` capped at Mayotte's `90 km/h` `car` ceiling with `bus.motorway.urban_limit == 90` lockstep) while preserving autonomous overseas traffic codes in New Caledonia (`NC`) and French Polynesia (`PF`) (`D-03`, `D-07`).
- Documented statutory hardware speed-limiter regimes (`AU` ADR 65/00 `100`, `KE/TZ/UG` EAC PSV `80`, `RW` `60`, `NG` FRSC), SADC `100 km/h` regimes, `NZ` `90 km/h`, `LR` `mph <= 75`, and strict `D-03` heavy-vehicle fallbacks across all 68 files with `car`/`truck` frozen and `winter == summer` (`D-02`, `D-03`, `D-04`).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- None.

## Known Stubs
None — all 68 Sub-Saharan Africa/Western Sahara and Oceania country records carry verified integer speed limits (`max_limit == limit`, `uncommon: null`, `winter == summer`) and clean-room `Coach (bus):` statutory notes.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Wave 2 (`15-02`, `15-03`, `15-04`) is now 100% complete (`148/148` Global Rest + `22/22` ProMods Non-EU = `170/170` non-European JSON files audited), completing `COACH-06`; ready for Wave 3 (`15-05` allowlist + `225/225` pins and `15-06` docs + metadata).

## Self-Check: PASSED
- Verified all 68 modified country JSON files exist on disk and match canonical `serialize_registry_json_bytes()` formatting.
- Verified both task commits (`5b6e381`, `48323c7`) are ancestors of `HEAD` (`plan_head_before: bac4dee3b33a6dfa1b7c6641e8da6b69deaee487`, `commits: 2`).
- Verified `validate_law_registry()` (`0` issues), `65/65` pytest tests (`test_coach_speed_limits.py`, `test_registry_contracts.py`, `test_global_registry_expansion.py`, `test_license_taint_gate.py`), and `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0`).

---
*Phase: 15-global-225-225-coach-bus-speed-limit-audit*
*Completed: 2026-12-26*
