---
phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
plan: 02
subsystem: law-registry
tags: [coach-speed-limits, statutory-data, cc-by-4.0, promods-eu, urban-motorway, ets2]

requires:
  - phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
    provides: "Wave 2 Plan 12-06 Vanilla+DLC Coach audit including shared xk.json ownership"
provides:
  - "Verified M3 Class III touring-coach (bus) Summer & Winter speed limits and primary statutory citations across all 7 modified European ProMods territories (ad, by, cy, ge, ie, md, ua)"
  - "Lockstep 3-class motorway.urban_limit == motorway.limit alignment across car, truck, and bus in all 6 motorway-having European ProMods territories (BY 120/90/100, CY 100/80/100, GE 110/80/80, IE 120/90/100, MD 110/90/90, UA 130/90/90)"
  - "Cyprus bus.motorway raised 80 -> 100 km/h (max_limit: 100, https://www.gov.cy/), Moldova verified touring-coach 50/90/90/90 & seasonal headlights preserved (RCR HG 357/2009 pct. 47(2)), and Andorra Llei 12/2021 Art. 8 primary citation added with motorway.urban_limit: 40 preserved"
affects:
  - 12-04-coach-regression-tests
  - promods-and-combo-builds

actuals:
  tokens: 3046
  tasks: 2
  commits: 2

plan_head_before: 636d35f18926b40c06c33af5a62316049073e49c
plan_head_after: a1c05376195a0aa7a1dbc863e6b5f98365a5a0e4

tech-stack:
  added: []
  patterns:
    - "Canonical UTF-8 no-BOM LF sorted registry JSON serialization via serialize_registry_json_bytes()"
    - "Lockstep 3-class motorway.urban_limit == motorway.limit alignment on motorway-having ProMods territories (preserving bus <= car parity)"

key-files:
  created: []
  modified:
    - data/laws/countries/ad.json
    - data/laws/countries/by.json
    - data/laws/countries/cy.json
    - data/laws/countries/ge.json
    - data/laws/countries/ie.json
    - data/laws/countries/md.json
    - data/laws/countries/ua.json

key-decisions:
  - "Aligned motorway.urban_limit == motorway.limit across car, truck, and bus in both Summer and Winter for all 6 motorway-having European ProMods territories (BY 120/90/100, CY 100/80/100, GE 110/80/80, IE 120/90/100, MD 110/90/90, UA 130/90/90) per D-08."
  - "Raised Cyprus (cy.json) bus.motorway limit and max_limit from 80 to 100 km/h under Cyprus Motor Vehicles and Road Traffic Regulations (https://www.gov.cy/) per D-01."
  - "Retained Moldova (md.json) verified 50/90/90/90 touring-coach limits under RCR HG 357/2009 pct. 47(2) and preserved seasonal lights_mandatory (Summer false / Winter true) per D-01."
  - "Refreshed Andorra (ad.json) with Llei 12/2021 Art. 8 and https://www.consellgeneral.ad/ while keeping all numeric limits (40/70/70/70) and motorway.urban_limit: 40 unchanged, and left all 12 other non-motorway European ProMods microstates/islands (ax, fo, gg, gi, im, je, li, mc, mt, sj, sm, va) plus xk.json byte-untouched per D-08."

patterns-established:
  - "Every modified European ProMods country law JSON round-trips byte-identically through CountryLawRecord.model_validate() and serialize_registry_json_bytes()."
  - "Only motorway-having ProMods EU territories align motorway.urban_limit == motorway.limit; non-motorway microstates/islands preserve urban defaults."

requirements-completed:
  - COACH-02

coverage:
  - id: D1
    description: "Tracer slice updated Ireland (ie.json, S.I. No. 546/2008, 120/90/100 urban motorway) and Cyprus (cy.json, gov.cy, bus motorway 80 -> 100 km/h, 100/80/100 urban motorway) end-to-end"
    requirement: "COACH-02"
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest -q tests/test_promods_builder.py tests/test_validate_invariants.py tests/test_license_taint_gate.py -m 'not local_ets2 and not local_promods'"
        status: pass
    human_judgment: false
  - id: D2
    description: "Expanded 3-class motorway.urban_limit parity and verified primary coach citations to BY (PDD RB p. 89.2), GE (Law on Road Traffic), MD (RCR HG 357/2009 pct. 47(2), seasonal headlights preserved), UA (PDR Ukraine p. 12.6(g)), and AD (Llei 12/2021 Art. 8, motorway.urban_limit: 40 preserved) with zero edits to the 12 non-motorway microstates or xk.json"
    requirement: "COACH-02"
    verification:
      - kind: integration
        ref: "uv run --offline ets2-realism registry validate"
        status: pass
      - kind: integration
        ref: "cmd /c uv run --offline python -u -m pytest -q tests/test_promods_builder.py tests/test_validate_invariants.py tests/test_license_taint_gate.py -m 'not local_ets2 and not local_promods'"
        status: pass
    human_judgment: false
  - id: D3
    description: "Canonical JSON byte parity, zero bus > car inversions, untouched microstate boundary guard, and zero ETS2R-INV-LICENSE-TAINT violations verified"
    requirement: "COACH-02"
    verification:
      - kind: integration
        ref: "uv run --offline ets2-realism audit taint --json"
        status: pass
    human_judgment: false

duration: 15min
completed: 2026-12-14
status: complete
---

# Phase 12 Plan 02: European ProMods Coach & Urban-Motorway Audit Summary

**Verified M3 Class III touring-coach Summer and Winter speed limits, primary national government citations, and 3-class `motorway.urban_limit == motorway.limit` parity across all 7 modified European ProMods territories (`ad`, `by`, `cy`, `ge`, `ie`, `md`, `ua`) while keeping all 12 other non-motorway microstates/islands and `xk.json` byte-untouched.**

## Performance

- **Duration:** 15 min
- **Started:** 2026-12-14T14:18:05Z
- **Completed:** 2026-12-14T14:32:40Z
- **Tasks:** 2
- **Files modified:** 7

## Accomplishments
- Completed the Task 1 tracer slice for **Ireland** (`ie.json`: `S.I. No. 546/2008` + EU Directive `2002/85/EC`, `bus` `50/80/100/100`, 3-class `motorway.urban_limit` `120/90/100`) and **Cyprus** (`cy.json`: `https://www.gov.cy/`, raised `bus.motorway` `limit`/`max_limit` `80 -> 100 km/h`, 3-class `motorway.urban_limit` `100/80/100`), verified end-to-end (`TRACER_OK`, `51 passed, 1 deselected`, `violation_count: 0`).
- Expanded to **Belarus** (`by.json`: `PDD RB p. 89.2`, `bus` `60/90/100/100`, 3-class `motorway.urban_limit` `120/90/100`), **Georgia** (`ge.json`: *Georgia Law on Road Traffic*, `bus` `60/80/80/80`, 3-class `motorway.urban_limit` `110/80/80`), **Moldova** (`md.json`: `RCR HG 357/2009 pct. 47(2)`, preserving verified touring-coach `50/90/90/90` and seasonal `lights_mandatory` Summer `false` / Winter `true`, 3-class `motorway.urban_limit` `110/90/90`), **Ukraine** (`ua.json`: `PDR Ukraine p. 12.6(g)`, `bus` `50/90/90/90`, year-round DRL preserved, 3-class `motorway.urban_limit` `130/90/90`), and **Andorra** (`ad.json`: added `https://www.consellgeneral.ad/` and *Llei 12/2021 Art. 8* citation while preserving all numeric limits `40/70/70/70` and `motorway.urban_limit: 40`).
- Verified canonical `serialize_registry_json_bytes()` byte parity across all 7 files, `ets2-realism registry validate` (`225 countries`), zero diffs on all 12 untouched European ProMods microstates/islands (`ax, fo, gg, gi, im, je, li, mc, mt, sj, sm, va`) and `xk.json`, offline pytest verification (`51 passed, 1 deselected` across `test_promods_builder.py`, `test_validate_invariants.py`, `test_license_taint_gate.py`), and `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0`, `files_scanned: 233`).

## Task Commits

Each task was committed atomically:

1. **Task 1: End-to-end ProMods EU Coach & 3-class motorway.urban_limit tracer slice (`ie.json`, `cy.json`)** - `64ed6bf` (`feat`)
2. **Task 2: Expand to `by.json`, `ge.json`, `md.json`, `ua.json` + `ad.json` statute refresh and verify 12 non-motorway microstates untouched** - `a1c0537` (`feat`)

## Files Created/Modified
- `data/laws/countries/ie.json` - Aligned Summer & Winter `motorway.urban_limit == motorway.limit` (`car: 120`, `truck: 90`, `bus: 100`) and cited *S.I. No. 546/2008* & EU Directive `2002/85/EC` for `50/80/100/100 km/h` M3 Class III touring coaches.
- `data/laws/countries/cy.json` - Raised Summer & Winter `bus.motorway` `limit` and `max_limit` from `80` to `100 km/h`, aligned 3-class `motorway.urban_limit` (`car: 100`, `truck: 80`, `bus: 100`), added `https://www.gov.cy/`, and cited Cyprus *Motor Vehicles and Road Traffic Regulations*.
- `data/laws/countries/by.json` - Aligned Summer & Winter `motorway.urban_limit == motorway.limit` (`car: 120`, `truck: 90`, `bus: 100`) and cited *PDD RB p. 89.2* (`60/90/100/100 km/h`).
- `data/laws/countries/ge.json` - Aligned Summer & Winter `motorway.urban_limit == motorway.limit` (`car: 110`, `truck: 80`, `bus: 80`) and cited *Georgia Law on Road Traffic* (`60/80/80/80 km/h`).
- `data/laws/countries/md.json` - Aligned Summer & Winter `motorway.urban_limit == motorway.limit` (`car: 110`, `truck: 90`, `bus: 90`), preserved verified touring-coach `50/90/90/90` and seasonal headlights (`summer: false`, `winter: true`), and cited *RCR HG 357/2009 pct. 47(2)*.
- `data/laws/countries/ua.json` - Aligned Summer & Winter `motorway.urban_limit == motorway.limit` (`car: 130`, `truck: 90`, `bus: 90`), preserved year-round DRL, and cited *PDR Ukraine p. 12.6(g)* (`50/90/90/90 km/h`).
- `data/laws/countries/ad.json` - Added `https://www.consellgeneral.ad/` and cited *Llei 12/2021 Art. 8* while keeping all numeric limits (`40/70/70/70`) and `motorway.urban_limit: 40` unchanged.

## Decisions Made
None - followed plan `12-02-PLAN.md` and locked decisions `D-01` and `D-08` verbatim.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- On Windows `pwsh`, long backgrounded `pytest` runs (`~5 min` for `test_promods_builder.py` + `test_validate_invariants.py` + `test_license_taint_gate.py`) occasionally missed their automatic exit wakeup notification even after printing their final summary; tasks were checked via `manage_task(status)` after timeout notification and cleared cleanly with zero impact on verification results.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Together with Plans `12-01` and `12-06`, all **55 unique audited European files** (`36` Vanilla+DLC + `20` ProMods EU with shared `xk.json`) now satisfy `COACH-01` and `COACH-02` with zero `bus > car` inversions and zero license-taint violations.
- Orchestrator can now mark `COACH-02` complete in `REQUIREMENTS.md` and proceed to Wave 4 Plan `12-03` (`maxspeed:coach` audit tooling & docs) and Wave 5 Plan `12-04` (Coach regression suite & clean-room allowlist).

## Self-Check: PASSED

- Verified all 7 modified files exist on disk (`data/laws/countries/{ad,by,cy,ge,ie,md,ua}.json`).
- Verified both task commits (`64ed6bf`, `a1c0537`) are ancestors of `HEAD` (`a1c05376195a0aa7a1dbc863e6b5f98365a5a0e4`).
- Verified `git diff --name-only 636d35f18926b40c06c33af5a62316049073e49c..HEAD` lists strictly the 7 declared Plan `12-02` files (zero diffs on `ax, fo, gg, gi, im, je, li, mc, mt, sj, sm, va` and `xk.json`).
- Verified canonical `serialize_registry_json_bytes()` byte parity, `PROMODS_EU_COACH_OK`, `ets2-realism registry validate` (`225 countries`), offline `pytest` (`51 passed, 1 deselected` across `test_promods_builder.py`, `test_validate_invariants.py`, `test_license_taint_gate.py`), and `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0`, `files_scanned: 233`).

---
*Phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit*
*Completed: 2026-12-14*
