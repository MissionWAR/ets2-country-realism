---
phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
plan: 06
subsystem: law-registry
tags: [coach-speed-limits, statutory-data, cc-by-4.0, tempo-100, vanilla-dlc, ets2]

requires:
  - phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
    provides: "Wave 1 Plan 12-01 headline and seasonal Vanilla+DLC Coach speed limits (de, ee, fi, gb, ro)"
provides:
  - "Verified M3 Class III belted touring-coach (bus) speed limits across the remaining 13 modified Vanilla+DLC countries (al, be, cz, dk, es, gr, lv, me, mk, nl, se, sk, xk)"
  - "All remaining Vanilla-36 bus > car inversions resolved strictly inside bus (ES expressway 90, CZ/GR motorway urban_limit 80, SK motorway urban_limit 90, LV motorway 90) with zero car/truck mutations"
  - "Replaced secondary wikibooks.org citation in al.json with official primary portal https://qbz.gov.al/ under Kodi Rrugor (Law 8378/1998) Neni 140(1) & 140(3)(f)"
affects:
  - 12-02-promods-eu-coach
  - 12-04-coach-regression-tests
  - core-promods-combo-builds

actuals:
  tokens: 4729
  tasks: 2
  commits: 2

plan_head_before: e8e5adb35d91777cb593af120b4942daedb17c07
plan_head_after: c8d15b5efed8ebf2cf74d13a83d18cdf2de18f84

tech-stack:
  added: []
  patterns:
    - "Canonical UTF-8 no-BOM LF sorted registry JSON serialization via serialize_registry_json_bytes()"
    - "Strict bus-only inversion clamping preserving car, truck, axle ladders, and lights_mandatory"

key-files:
  created: []
  modified:
    - data/laws/countries/al.json
    - data/laws/countries/be.json
    - data/laws/countries/cz.json
    - data/laws/countries/dk.json
    - data/laws/countries/es.json
    - data/laws/countries/gr.json
    - data/laws/countries/lv.json
    - data/laws/countries/me.json
    - data/laws/countries/mk.json
    - data/laws/countries/nl.json
    - data/laws/countries/se.json
    - data/laws/countries/sk.json
    - data/laws/countries/xk.json

key-decisions:
  - "EU Tempo-100 & Vanilla bus > car inversion fixes (BE 70/90/100, CZ 90/100/100 u=80, DK 80/80/100, ES 90/90/100, GR 80/90/100 u=80, SK 90/100/100 u=90) applied strictly inside bus with zero car/truck edits (D-01, D-07)."
  - "Latvia (lv.json) set to 90/90/90 (urban 50/50/90) year-round per CSN Cabinet Reg. 279 §§101-102, eliminating bus.motorway 100 > car 90 while leaving Lithuania (lt.json KET Art. 131.3 80/90/100) and all 17 other unchanged Vanilla+DLC countries untouched (D-06, D-07)."
  - "Albania (al.json) preserved verified heavy-bus >8t limits 70/90/90 (urban 40/40/90) under Kodi Rrugor Neni 140(1) & 140(3)(f) and replaced secondary wikibooks.org URL with official primary portal https://qbz.gov.al/ (D-01)."
  - "Non-EU Balkan & Nordic/Benelux touring-coach statutes updated for ME (80/80/100 ZOBS CG Art. 37-38), MK (80/80/80 heavy >3.5t ZBSRP Art. 35, 36, 40), NL (80/100/100 RVV 1990 Art. 22 T100-bus), SE (70/100/100 Trafikförordningen 4 kap. 20 §, keeping truck local_road.max_limit == 80 untouched), and XK (80/100/100 Law 08/L-186 Art. 54(1)-(2)) (D-01)."

patterns-established:
  - "Every modified country law JSON round-trips byte-identically through CountryLawRecord.model_validate() and serialize_registry_json_bytes()."
  - "Zero secondary wiki citations remain in modified Vanilla+DLC country law files."

requirements-completed:
  - COACH-01

coverage:
  - id: D1
    description: "EU Tempo-100 and Vanilla bus > car inversion slice updated for BE, CZ, DK, ES, GR, SK strictly inside bus with clean-room statutory notes"
    requirement: "COACH-01"
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest -q tests/test_package_synthesize.py tests/test_license_taint_gate.py -m 'not local_ets2' && cmd /c uv run --offline python -u -m pytest -q tests/test_validate_invariants.py -m 'not local_ets2'"
        status: pass
    human_judgment: false
  - id: D2
    description: "Baltic, Benelux, Nordic, and Balkan Vanilla+DLC Coach audit completed for AL, LV, ME, MK, NL, SE, XK (with AL qbz.gov.al primary portal, LV year-round 90/90/90, SE truck local_road.max_limit=80 preserved, and LT untouched)"
    requirement: "COACH-01"
    verification:
      - kind: integration
        ref: "uv run --offline ets2-realism registry validate"
        status: pass
      - kind: integration
        ref: "uv run --offline python -u -m pytest -q tests/test_package_synthesize.py tests/test_license_taint_gate.py tests/test_wheel_packaging.py -m 'not local_ets2' && cmd /c uv run --offline python -u -m pytest -q tests/test_validate_invariants.py -m 'not local_ets2'"
        status: pass
    human_judgment: false
  - id: D3
    description: "Canonical JSON serialization, zero bus > car inversions across all 14 verified countries, 240 bundled wheel files, and zero ETS2R-INV-LICENSE-TAINT violations verified"
    requirement: "COACH-01"
    verification:
      - kind: integration
        ref: "uv run --offline ets2-realism audit taint --json"
        status: pass
      - kind: unit
        ref: "tests/test_wheel_packaging.py"
        status: pass
    human_judgment: false

duration: 6min
completed: 2026-12-14
status: complete
---

# Phase 12 Plan 06: Remaining 13 Modified Vanilla+DLC Coach Speed Limits Summary

**Verified M3 Class III belted touring-coach Summer and Winter speed limits across all 13 remaining modified Vanilla+DLC countries (AL, BE, CZ, DK, ES, GR, LV, ME, MK, NL, SE, SK, XK) with zero bus > car inversions, official primary `qbz.gov.al` citation for Albania, and canonical sorted JSON serialization.**

## Performance

- **Duration:** 6 min
- **Started:** 2026-12-14T14:08:47Z
- **Completed:** 2026-12-14T14:15:00Z
- **Tasks:** 2
- **Files modified:** 13

## Accomplishments
- Updated the 6 EU Tempo-100 & Vanilla inversion files (**BE** `70/90/100` fixing `75` rural typo, **CZ** `90/100/100` urban motorway `80`, **DK** `80/80/100`, **ES** `90/90/100` fixing `expressway 100 > car 90`, **GR** `80/90/100` urban motorway `80`, **SK** `90/100/100` urban motorway `90`) strictly inside `bus` and `statutory_notes`.
- Updated the 7 Baltic, Benelux, Nordic, and Balkan Vanilla+DLC files (**AL** `70/90/90` urban `40` with `https://qbz.gov.al/` replacing `wikibooks.org` and *Kodi Rrugor* Neni 140(1) & 140(3)(f) notes, **LV** `90/90/90` year-round eliminating motorway `100 > car 90`, **ME** `80/80/100`, **MK** `80/80/80` heavy `>3.5t`, **NL** `80/100/100` T100-bus, **SE** `70/100/100` preserving `truck.local_road.max_limit == 80`, **XK** `80/100/100` fixing motorway `120 -> 100`) while keeping `lt.json` (`80/90/100` year-round) and all 17 other unchanged Vanilla+DLC countries untouched.
- Round-tripped all 13 modified country JSON files through `CountryLawRecord.model_validate()` and `serialize_registry_json_bytes()` and verified `ets2-realism registry validate` (`225 countries`), `test_package_synthesize.py`, `test_license_taint_gate.py`, `test_wheel_packaging.py` (`29 passed`, `240` bundled files unchanged), `test_validate_invariants.py` (`19 passed`), and `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0`, `files_scanned: 233`).

## Task Commits

Each task was committed atomically:

1. **Task 1: EU Tempo-100 and Vanilla bus > car inversion slice (be, cz, dk, es, gr, sk)** - `0dbe009` (`feat`)
2. **Task 2: Baltic, Benelux, Nordic, and Balkan Vanilla+DLC Coach audit (al, lv, me, mk, nl, se, xk)** - `c8d15b5` (`feat`)

## Files Created/Modified
- `data/laws/countries/be.json` - Set Summer & Winter `bus` to `70/90/100` (`urban 50/50/100`), fixing `75` rural typo; cited *KB 1 Dec 1975 Art. 11.2*.
- `data/laws/countries/cz.json` - Set Summer & Winter `bus` to `90/100/100` (`urban 50/50/80`), clamping motorway `130 -> 100` and urban motorway `130 -> 80`; cited *Act 361/2000 §18(5)* & EU Directive `2002/85/EC`.
- `data/laws/countries/dk.json` - Set Summer & Winter `bus` to `80/80/100` (`urban 50/50/100`); cited *Færdselsloven §43* & *Tempo 100-busser Bekendtgørelse*.
- `data/laws/countries/es.json` - Set Summer & Winter `bus` to `90/90/100` (`urban 50/50/100`), clamping expressway `100 -> 90 == car`; cited *RGC Art. 48*.
- `data/laws/countries/gr.json` - Set Summer & Winter `bus` to `80/90/100` (`urban 50/50/80`), clamping urban motorway `100 -> 80 == car`; cited *KOK Art. 20*.
- `data/laws/countries/sk.json` - Set Summer & Winter `bus` to `90/100/100` (`urban 50/50/90`), clamping urban motorway `100 -> 90 == car`; cited *Act 8/2009 §16*.
- `data/laws/countries/al.json` - Preserved verified `70/90/90` (`urban 40/40/90`) heavy bus `>8t`; replaced secondary wiki URL with `https://qbz.gov.al/`; cited *Kodi Rrugor* (Law 8378/1998) Neni 140(1) & 140(3)(f).
- `data/laws/countries/lv.json` - Set Summer & Winter `bus` to `90/90/90` (`urban 50/50/90`) year-round, fixing motorway `100 > car 90`; cited *CSN Cabinet Reg. 279 §§101-102*.
- `data/laws/countries/me.json` - Set Summer & Winter `bus` to `80/80/100` (`urban 50/50/100`); cited *ZOBS CG Član 37 st. 2 t. 1 & Član 38 st. 1 t. 1*.
- `data/laws/countries/mk.json` - Set Summer & Winter `bus` to `80/80/80` (`urban 50/50/80`) heavy bus `>3.5t`; cited *ZBSRP Art. 35, 36, 40*.
- `data/laws/countries/nl.json` - Set Summer & Winter `bus` to `80/100/100` (`urban 50/50/100`); cited *RVV 1990 Art. 22* T100-bus.
- `data/laws/countries/se.json` - Set Summer & Winter `bus` to `70/100/100` (`urban 50/50/100`) while keeping `truck.local_road.max_limit == 80` untouched; cited *Trafikförordningen 4 kap. 20 §*.
- `data/laws/countries/xk.json` - Set Summer & Winter `bus` to `80/100/100` (`urban 50/50/100`), fixing motorway `120 -> 100`; cited *Law No. 08/L-186 Art. 54(1)-(2)*.

## Decisions Made
None - followed plan `12-06-PLAN.md` and locked decisions `D-01`, `D-06`, and `D-07` verbatim.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- On Windows `pwsh`, backgrounded `pytest` runs occasionally missed their automatic exit wakeup notification even after printing completion; tasks were polled via `manage_task(status)` after timeout notification and cleared cleanly with zero impact on verification outcomes.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Together with Wave 1 Plan `12-01` (`de`, `ee`, `fi`, `gb`, `ro`), all **36 Vanilla+DLC** countries now satisfy `COACH-01` with zero remaining `bus > car` inversions.
- Orchestrator can now mark `COACH-01` complete in `REQUIREMENTS.md` and proceed to Wave 3 Plan `12-02` (ProMods EU territories), Wave 4 Plan `12-03` (`maxspeed:coach` audit tooling), and Wave 5 Plan `12-04` (Coach regression suite & allowlist).

## Self-Check: PASSED

- Verified all 13 modified files exist on disk (`data/laws/countries/{al,be,cz,dk,es,gr,lv,me,mk,nl,se,sk,xk}.json`).
- Verified both task commits (`0dbe009`, `c8d15b5`) are ancestors of `HEAD` (`c8d15b5efed8ebf2cf74d13a83d18cdf2de18f84`).
- Verified zero changes to `car`/`truck` lanes across all 13 files (`se.json` `truck.local_road.max_limit == 80` preserved), zero edits to `lt.json` or any non-plan file, canonical `serialize_registry_json_bytes()` byte parity across all 14 verified countries, `ets2-realism registry validate` (`225 countries`), `pytest` (`29 passed` across synthesis/taint/wheel + `19 passed` across offline invariants), and `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0`, `files_scanned: 233`).

---
*Phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit*
*Completed: 2026-12-14*
