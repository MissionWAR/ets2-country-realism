# Phase 12: Real-World Summer & Winter Coach (`bus`) Speed Limits Audit - Research

**Researched:** 2026-12-13
**Domain:** European Statutory Coach (`bus`) Traffic-Law Realism, Clean-Room `CC BY 4.0` Law Registry & Allowlist Maintenance, Quarantined OSM `maxspeed:coach` Drift Auditing, and ETS2 `1.62+` Package Metadata/Doc Synchronization
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01 — Unified M3 Class III Belted Touring-Coach Persona:** Model `bus` speed limits consistently across all 56 audited European countries as a modern **M3 Class III touring coach** (all seats belted, zero standing passengers, `Tempo-100` certified where statutory, and governed by the mandatory EU/UK `100 km/h` speed-limitation device under Council Directive `92/6/EEC` as amended by Directive `2002/85/EC`). Primary-statute verification is still required during Phase 12 research/planning for the 4 `MEDIUM`-confidence non-EU clauses (`AL` *Kodi Rrugor Art. 140*, `ME` *ZOBS CG Art. 37* A1 motorway, `MK` heavy `>3.5t` vs light bus, `MD` *RCR HG 357/2009 Art. 47*) plus `CY` and `AD`.
- **D-02 — United Kingdom (`GB` / `uk.json`, `mph`) = `30 / 50 / 60 / 60 mph`:** Set UK `bus` motorway limit to **`60 mph`** (changing `uk.json` `bus.motorway` from `70` -> `60 mph`; `urban`/`local_road`/`expressway` stay `30 / 50 / 60 mph`), modeling `>12m` full-size European touring coaches under *RTRA 1984 Sch. 6* / *Highway Code Rule 124* and aligning with the mandatory `100 km/h` (`~62 mph`) UK/EU speed limiter.
- **D-03 — Romania (`RO` / `ro.json`) = `50 / 80 / 90 / 100` (+ `slow_road: 30`):** Fix Romania `bus` from vanilla `50 / 90 / 110 / 110` to **`50 / 80 / 90 / 100`** (preserving `slow_road: 30` and `uncommon`), matching *OUG 195/2002 Art. 50(1)(b)* Cat D (`80` rural, `90` expressway) and applying the EU Directive `2002/85/EC` `100 km/h` limiter uniformly across all EU member states (consistent with `CZ 130 -> 100` and `GB 60 mph`).
- **D-04 — Germany (`DE` / `de.json`) = `50 / 80 / 100 / 100`:** Raise Germany `bus.expressway` from `80` to **`100 km/h`** under *StVO §18 Abs. 5 Nr. 3* (`Tempo-100` on both *Autobahnen* and structurally separated dual-carriageway *Kraftfahrstraßen*), matching `de.json`'s existing dual-carriageway `car.expressway = 0` semantics and aligning with `AT`, `CH`, `NL`, and `PL`.
- **D-05 — Estonia (`EE` / `ee.json`) Seasonal `100 -> 90`:** Model Estonia `bus` seasonally as **Summer `50 / 90 / 100 / 100`** → **Winter `50 / 90 / 90 / 90`**, mirroring `ee.json`'s existing seasonal *Transpordiamet* 2+2 corridor modeling for `car` (`110 -> 90`) while capping Summer touring coaches at the EU `100 km/h` limiter and dropping to `90 km/h` in Winter.
- **D-06 — Latvia (`LV` / `lv.json`) = `50 / 90 / 90 / 90` Year-Round & Clean Seasonal Regime (`FI` + `EE`):** Set Latvia `bus` to **`50 / 90 / 90 / 90` year-round** (fixing solo-coach rural/expressway `80 -> 90` per *CSN Cabinet Reg. 279 §§101–102* while matching `lv.json`'s existing statutory-default `car = 90/90/90` year-round and eliminating the live `bus 100 > car 90` inversion without mutating `car`). Seasonal Winter Coach reductions are therefore cleanly **Finland (`FI` expressway `100 -> 80`, motorway stays `100`)** and **Estonia (`EE` expressway & motorway `100 -> 90`)**, while **Lithuania (`LT` *KET Art. 131.3*)** is verified year-round (`50 / 80 / 90 / 100`, no winter drop because winter car limits stay `110 >= 100`).
- **D-07 — Fix All 5 Live Vanilla-36 `bus > car` Inversions Strictly Inside `bus`:** Resolve every live `bus > car` inversion discovered across Vanilla-36 without editing `car`:
  - `ES` (`es.json`): clamp `bus.expressway` `100 -> 90` (matching Spain's 2019 *RGC Art. 48* `90 km/h` conventional-road `car.expressway` while keeping `bus.motorway = 100`).
  - `CZ`, `FI`, `GR`, `SK`: clamp `bus.motorway.urban_limit <= car.motorway.urban_limit` in both Summer & Winter (`CZ 130 -> 80`, `FI 100 -> 80`, `GR 100 -> 80`, `SK 100 -> 90`).
- **D-08 — ProMods EU `motorway.urban_limit` Alignment Across All 3 Classes (`IE`, `UA`, `BY`, `GE`, `CY`, `MD`):** In all 6 motorway-having European ProMods law files (`ie.json`, `ua.json`, `by.json`, `ge.json`, `cy.json`, `md.json`), align `motorway.urban_limit == motorway.limit` across **`car`, `truck`, and `bus`** (both Summer and Winter) to prevent false urban-motorway speed-camera fines while preserving strict `bus <= car` parity across every class. Leave non-motorway microstates/islands (`AD`, `AX`, `FO`, `GG`, `GI`, `IM`, `JE`, `LI`, `MC`, `MT`, `SJ`, `SM`, `VA`) untouched on `motorway.urban_limit`.
- **D-09 — Global + Pinned Regression Test Suite (`tests/test_coach_speed_limits.py`):** Enforce structural cross-class Coach invariants across **all `225` countries** in `data/laws/countries/` (`bus.limit <= car.limit` and `bus.urban_limit <= car.urban_limit` whenever `car > 0`, `winter <= summer` across all classes/lanes, `bus.max_limit == bus.limit` parity, `mph` upper bound `<= 75` on `speed_unit == "mph"` territories, `slow_road`/`uncommon` preservation on `BG`/`RO`/`TR`, `train`/`tram` preservation through `synthesize_speed_limits_sii()`, and zero `ETS2R-INV-LICENSE-TAINT` violations), plus pinned statutory Summer/Winter `bus` assertions covering all **56 audited European countries** (`36` Vanilla + `20` ProMods EU).
- **D-10 — `maxspeed:coach` Tag Precedence in `audit/osm_speeds.py`:** Update `tag_candidates["bus"]` in `src/ets2_realism/audit/osm_speeds.py` to `("maxspeed:coach", "maxspeed:coach:conditional", "maxspeed:bus", "maxspeed:bus:conditional")` so touring-coach tags win whenever `westnordost` distinguishes `coach` from city `bus`, cleanly falling back to `maxspeed:bus`. Preserve strict AST quarantine (`audit/` imported exclusively by `cli/audit_cmd.py`).
- **D-11 — Extend Taginfo & Overpass Spot-Checks for `maxspeed:coach`:** In `src/ets2_realism/audit/overpass.py` and `src/ets2_realism/audit/models.py`:
  - Add `"maxspeed:coach"` to `DEFAULT_TAGINFO_KEYS` (`("maxspeed", "maxspeed:hgv", "maxspeed:bus", "maxspeed:coach")`).
  - Add backward-compatible `top_maxspeed_coach_by_highway: dict[str, list[OverpassTagCount]] = Field(default_factory=dict)` to `OverpassSpotCheck`, populate it from `tags.get("maxspeed:coach")`, and render it alongside existing Overpass summaries if present.
- **D-12 — Exhaustive Clean-Room `speed_audit_allowlist.json` Sync & Offline-Only Unit Tests:** Perform a read-only advisory check against `westnordost` during Phase 12 verification and populate `data/laws/speed_audit_allowlist.json` with clean-room `vehicle_class: "bus"` entries (citing strictly primary EU/national statutes, zero OSM/`CC BY-SA` strings) for every verified intentional divergence across all 56 audited European countries (Tempo-100, EU `2002/85/EC` limiter, UK `>12m` `60 mph`, `FI`/`EE` seasonal regimes) so monthly `osm-speed-audit.yml` runs with zero false-positive `bus` alerts. Keep `maxspeed:coach` and allowlist verification deterministic and offline in `tests/test_audit_osm_speeds.py` and `tests/test_license_taint_gate.py` (do NOT add brittle content-equality live canaries in `tests/test_live_canaries.py`).
- **D-13 — All 3 `description.txt` Renderers Updated (`package/metadata.py`):** Update `render_description_txt()` (`Core`), `render_promods_description_txt()` (`ProMods`), and `render_combo_description_txt()` (`Combo`) in `src/ets2_realism/package/metadata.py` to concisely state the M3 Class III touring-coach Tempo-100 policy (`100 km/h` EU limiter, `60 mph` UK `>12m` motorway, and Summer/Winter seasonal Coach drops in `FI` and `EE`).
- **D-14 — Coach Policy Section in `docs/USER_GUIDE.md` + Bullet in `README.md` + Conditional Changelog Note:**
  - Add a dedicated **Coach (`bus`) Speed-Limit Policy** section in `docs/USER_GUIDE.md` explaining the M3 Class III belted touring-coach persona, EU `2002/85/EC` `100 km/h` limiter, Tempo-100 recognition (`DE`, `DK`, `NL`, `PL`, `HU`, `SE`, `NO`), UK `>12m` `60 mph`, seasonal Winter Coach drops (`FI`, `EE`) vs verified `LT` non-drop, and key Vanilla/ProMods fixes (no 56-row duplicated lookup table).
  - Add a concise Coach realism bullet in `README.md`.
  - Update `src/ets2_realism/publish/changelog.py` to emit a concise 1-line Coach policy note in the speed-limit diff section **only when `bus` speed limits changed** in that release (leaving fuel-only weekly changelogs uncluttered).
- **D-15 — Lightweight Doc & Copy Sync Regression Assertions:** Add structural/key-phrase assertions in `tests/test_docs_sync.py`, `tests/test_package_metadata.py`, and `tests/test_publish_release.py` confirming Coach Tempo-100 / seasonal policy copy stays present and clean-room taint-free across `docs/USER_GUIDE.md`, `README.md`, `description.txt`, and `changelog.py`.

### the agent's Discretion
- Exact statutory note wording and authoritative government URL formatting inside `data/laws/countries/*.json` `sources[]` / `statutory_notes[]` and `data/laws/speed_audit_allowlist.json` `statutory_rationale` (subject to strict `CC BY 4.0` / zero license-taint rules and UTF-8 no-BOM LF sorted JSON formatting).
- Exact wording of the 1-line conditional Coach policy callout in `publish/changelog.py` and the `description.txt` / `docs/USER_GUIDE.md` / `README.md` prose.
- Exact test helper organization inside `tests/test_coach_speed_limits.py` (following repo conventions: 100% function-based tests, `from __future__ import annotations`, full strict `basedpyright` annotations, zero `unittest.mock`).

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within Phase 12 scope (non-European ProMods `ME`/`MA`/`TGS` Coach audit remains tracked in `.planning/REQUIREMENTS.md` as `COACH-V2X-01`).
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| COACH-01 | Summer and Winter `bus` speed limits across all 36 Vanilla+DLC countries reflect verified real-world M3 Class III touring-coach statutes (EU Directive `2002/85/EC` 100 km/h limiter, Tempo-100 policies, verified seasonal Winter drops in `FI`/`EE`/`LV` and verified non-drop in `LT KET 131.3`, plus fixing `fi.json` urban motorway inversion) with clean-room primary statutory citations (`CC BY 4.0`, zero `CC BY-SA` taint) | Complete 36-country diff table verified against `data/laws/countries/*.json`, locked decisions D-01–D-07 (incl. D-06 `LV` year-round `90/90/90`), primary statute verification for `AL`, `ME`, `MK`, `XK`, plus critical `ee.json` `motorway.urban_limit = 90` guard |
| COACH-02 | Summer and Winter `bus` speed limits across all 20 European ProMods territories reflect verified national statutes with consistent `motorway.urban_limit` values (`IE`, `UA`, `BY`, `GE`) to prevent false urban speed-camera fines on urban motorway stretches | Complete 19 non-vanilla ProMods EU + `XK` (20 total) diff table verified against `data/laws/countries/*.json`, primary statute verification for `MD`, `CY`, `AD`, and D-08 3-class `motorway.urban_limit == motorway.limit` alignment across `BY`, `CY`, `GE`, `IE`, `MD`, `UA` |
| COACH-03 | Automated regression tests enforce cross-class Coach speed-limit invariants (`bus <= car`, `winter <= summer`, `limit`/`max_limit` parity, `mph` bounds on `GB`/`GG`/`IM`/`JE`, preservation of `slow_road`/`uncommon` and `train`/`tram` blocks, and zero license taint), and `data/laws/speed_audit_allowlist.json` documents clean-room statutory rationales for intentional Tempo-100 / EU-limiter divergences | Full 225-country live invariant audit confirming 0 non-EU violations and exact 16 current Vanilla violations; exact `55` unique audited ISO-2 set (`36` Vanilla + `19` non-vanilla ProMods EU, `XK` shared); clean-room `speed_audit_allowlist.json` schema and candidate `bus` entries; exact impacted existing test pins (`tests/test_registry_contracts.py:360`, `tests/test_audit_osm_speeds.py:478`) |
| COACH-04 | Quarantined monthly OSM speed audit (`audit/osm_speeds.py`, strictly behind `cli/audit_cmd.py`) supports read-only `maxspeed:coach` tag probing, and project docs / Workshop changelogs document the Coach Tempo-100 and seasonal speed-limit policy | Exact code seams verified in `audit/osm_speeds.py`, `audit/overpass.py`, `audit/models.py`, `package/metadata.py`, `publish/changelog.py`, `docs/USER_GUIDE.md`, `README.md`, plus AST quarantine (`tests/test_cli_scaffold.py:690-800`) and actual metadata test path `tests/test_package_icons_metadata.py` |
</phase_requirements>

## Summary

Phase 12 is a **data-first, zero-new-dependency** statutory realism audit and regression-hardening phase across `data/laws/countries/*.json`, `data/laws/speed_audit_allowlist.json`, the quarantined `src/ets2_realism/audit/` package, `src/ets2_realism/package/metadata.py`, `src/ets2_realism/publish/changelog.py`, `docs/USER_GUIDE.md`, and `README.md`. Direct inspection of all 225 committed country JSON files proves that **zero pipeline rewrites** are required (`registry/snapshot.py`, `package/synthesize.py`, `merge/policy.py`, `validate/invariants.py`, and `_ets2_realism_data` wheel bundling of `240` files remain untouched) `[VERIFIED: src/ets2_realism/package/synthesize.py:178-232, tests/test_wheel_packaging.py:23]`.

Pre-plan primary-statute verification of the 6 non-EU / MEDIUM-confidence territories (`AL`, `ME`, `MK`, `MD`, `CY`, `AD`) plus `XK` surfaced **three high-impact corrections** compared to the tentative `MEDIUM` rows in `.planning/research/FEATURES.md`:
1. **Albania (`AL`):** *Kodi Rrugor* (Law No. 8378/1998, as amended) **Neni 140(3)(f)** caps buses `> 8 t` at `70 km/h` outside built-up areas and `90 km/h` on motorways (NOT `80 / 90 / 100`), so `al.json` keeps `40 / 70 / 90 / 90` (refreshing `statutory_notes` and replacing `wikibooks.org` with `qbz.gov.al`) `[CITED: qeverisjavendore.gov.al, wikibooks.org]`.
2. **Moldova (`MD`):** *Regulamentul circulației rutiere* (HG nr. 357/2009) **pct. 47(2)** sets **`90 km/h` on all non-urban roads** explicitly for touring coaches (*autocare, autobuze interurbane și turistice*), so `md.json` keeps `50 / 90 / 90 / 90` (NOT `80` local_road) and only aligns `motorway.urban_limit` across `car`/`truck`/`bus` per D-08 `[CITED: legis.md]`.
3. **Kosovo (`XK`):** *Ligji Nr. 08/L-186* (2024, succeeding Law No. 05/L-088) **Neni 54(2)** sets `100 km/h` on **both** *autostradë* (motorway) and *motoristradë* (expressway), so `xk.json` fixes vanilla's erroneous `120 -> 100` motorway while keeping `expressway = 100` (`50 / 80 / 100 / 100`, staying `>= truck 85` and matching ex-Yugoslav neighbors `BA`/`HR`/`RS`/`SI`) `[CITED: kosovopolice.com]`. Meanwhile `ME` (`50 / 80 / 80 / 100` per ZOBS CG Art. 37–38), `MK` (`50 / 80 / 80 / 80` per ZBSRP Art. 40 heavy bus `>3.5t`), `CY` (`50 / 80 / 80 / 100` per Cyprus *gov.cy*), and `AD` (`40 / 70 / 70 / 70` unchanged per *Llei 12/2021 Art. 8*) are all confirmed `[CITED: paragraf.me, supcg.me, mdt.gov.mk, makedonijapat.com.mk, www.gov.cy, consellgeneral.ad]`.

Direct codebase scouting also caught **four concrete implementation traps** that planners must address explicitly:
1. **Estonia (`ee.json`) `motorway.urban_limit` inversion trap:** `ee.json` currently has `car.motorway.urban_limit = 90` (Summer & Winter). Raising Summer `bus.motorway.limit` to `100` under D-05 MUST keep `bus.motorway.urban_limit = 90` (NOT `100`), otherwise it creates a brand-new `bus.urban_limit (100) > car.urban_limit (90)` invariant failure `[VERIFIED: data/laws/countries/ee.json]`.
2. **Exact unique European country count is `55`, not `56`:** `36` Vanilla+DLC (including `XK`) + `19` non-vanilla ProMods EU = `55` unique JSON files (`20` ProMods EU counts `XK` twice) `[VERIFIED: data/mappings/ets2_countries.json]`.
3. **Actual metadata test file path:** The repo's metadata test module is `tests/test_package_icons_metadata.py` (there is no `tests/test_package_metadata.py`), and `render_combo_description_txt()` currently has zero unit tests there `[VERIFIED: tests/test_package_icons_metadata.py:1-285]`.
4. **Equal-specificity rule shadowing in `audit/osm_speeds.py`:** `_extract_osm_country_speeds()` currently skips subsequent rules of equal specificity (`specificity >= prev_spec`), which would allow an earlier `maxspeed:bus` rule to shadow a later `maxspeed:coach` rule in the same road bucket unless priority tracks `(specificity, tag_rank)` `[VERIFIED: src/ets2_realism/audit/osm_speeds.py:304-317]`.

**Primary recommendation:** Execute Phase 12 in three clean waves — (1) statutory JSON updates across the 17 modified Vanilla+DLC files (`BE`, `CZ`, `DE`, `DK`, `EE`, `ES`, `FI`, `GB`, `GR`, `LV`, `ME`, `MK`, `NL`, `RO`, `SE`, `SK`, `XK` + `AL` note/source refresh) and 6 motorway-having ProMods EU files (`BY`, `CY`, `GE`, `IE`, `MD`, `UA` + `AD` note refresh) serialized via `serialize_registry_json_bytes()` plus `tests/test_coach_speed_limits.py` and `tests/test_registry_contracts.py:360` sync; (2) `maxspeed:coach` support in `audit/{osm_speeds,overpass,models}.py`, clean-room `bus` allowlist sync in `data/laws/speed_audit_allowlist.json`, and offline `tests/test_audit_osm_speeds.py` coverage; (3) `package/metadata.py` (all 3 `description.txt` renderers), `publish/changelog.py` (conditional 1-line Coach diff note), `docs/USER_GUIDE.md`, `README.md`, and doc/metadata/changelog contract tests.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Statutory Summer/Winter `bus` speed rules & citations | Canonical Data Registry (`data/laws/countries/*.json`) | Registry Loader/Validator (`src/ets2_realism/registry/`) | Single clean-room `CC BY 4.0` source of truth consumed identically by Core, ProMods, and Combo builds |
| ETS2 `speed_limits.sii` emission & `train`/`tram`/`slow_road` preservation | Package Synthesis (`src/ets2_realism/package/synthesize.py`) & Merge Policy (`src/ets2_realism/merge/policy.py`) | Offline Validator (`src/ets2_realism/validate/invariants.py`) | Already consumes `resolved.speed_limits["bus"]` verbatim; zero synthesis code changes needed |
| Clean-room OSM drift allowlist & read-only `maxspeed:coach` probing | Quarantined Audit Subpackage (`src/ets2_realism/audit/`) | Quarantined CLI Entrypoint (`src/ets2_realism/cli/audit_cmd.py`) | Enforces AST DAG isolation wall (`audit/` never imported by `registry/`, `package/`, `merge/`, `publish/`, or `validate/`) |
| Workshop `description.txt` & conditional Coach release notes | Packaging & Publishing (`src/ets2_realism/package/metadata.py`, `src/ets2_realism/publish/changelog.py`) | User Docs (`docs/USER_GUIDE.md`, `README.md`) | Deterministic UTF-8 no-BOM LF copy rendered offline without timestamps or license taint |
| Cross-class Coach invariants & doc/copy regression guards | Offline Pytest Suite (`tests/test_coach_speed_limits.py`, `tests/test_audit_osm_speeds.py`, `tests/test_package_icons_metadata.py`, `tests/test_publish_release.py`, `tests/test_docs_sync.py`) | License Taint Gate (`tests/test_license_taint_gate.py`) | Offline-first verification (`pytest`, `ruff`, `basedpyright`, `sysmon` `>=85%` coverage) |

## Standard Stack

Phase 12 adds **zero new dependencies** (`uv.lock` and `pyproject.toml` dependencies remain completely untouched) `[VERIFIED: pyproject.toml:12-36, .planning/phases/ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit/12-CONTEXT.md:20]`.

### Core (Existing Project Stack)
| Library / Tool | Version | Purpose | Why Standard |
|----------------|---------|---------|--------------|
| Python | `3.12.13` (`>=3.12`) | Runtime & stdlib (`json`, `pathlib`, `re`, `collections`) | Locked repo baseline `[VERIFIED: pyproject.toml:10]` |
| Pydantic | `>=2.14,<3` | Strict frozen DTOs (`CountryLawRecord`, `LaneSpeedOverride`, `SpeedAuditAllowlist`, `OverpassSpotCheck`) | Enforces `strict=True, frozen=True, extra="forbid"` across registry & audit `[VERIFIED: src/ets2_realism/registry/models.py:26, src/ets2_realism/audit/models.py:18]` |
| httpx | `>=0.28,<0.29` | Quarantined Overpass/Taginfo/`westnordost` HTTP client + `httpx.MockTransport` offline testing | Already used exclusively in `fetch/` and `audit/`; zero `unittest.mock` needed `[VERIFIED: tests/test_audit_osm_speeds.py:159]` |
| pytest / pytest-cov | `9.2.0` (`>=9.2,<9.3`) | Function-based test suite & `sysmon` (`pyproject.toml` `[tool.coverage.run] core = "sysmon"`) `>=85%` coverage gate | Repo test runner `[VERIFIED: pyproject.toml:32-33,79-103]` |
| ruff | `0.17.5` (`>=0.16`) | Linting (`E,F,I,UP,B,SIM,RUF`, line-length `100`) & formatting | Repo quality gate `[VERIFIED: pyproject.toml:63-70]` |
| basedpyright | `1.40.2` (`>=1.40,<2`) | Strict static type checker across `src/` and `tests/` | Repo strict typing gate `[VERIFIED: pyproject.toml:72-77]` |
| hatchling | `>=1.27,<2` | Standalone wheel builder (`_ets2_realism_data` bundling exact `240` files) | Tested by `tests/test_wheel_packaging.py` `[VERIFIED: pyproject.toml:1-48]` |

### Package Legitimacy Audit

No external packages are added or upgraded in Phase 12 (`uv.lock` stays byte-identical). Package Legitimacy Gate is **N/A (0 packages installed)**.

## Primary-Statute Verification Results (Pre-Plan Check)

All 6 non-EU / `MEDIUM`-confidence clauses highlighted in D-01 plus `XK` were checked against official national legislation portals and European Commission road-safety documentation:

| ISO2 | Slug | Primary Statute Verified | Verbatim Statutory Rule for Touring Coach (`bus`) | Current `data/laws/` `bus` | Phase 12 Target `bus` (`u / loc / exp / mw`, `mwu`) | Delta vs `FEATURES.md`? | Confidence / Source |
|------|------|--------------------------|---------------------------------------------------|----------------------------|-----------------------------------------------------|-------------------------|---------------------|
| **AL** | `albania` | *Kodi Rrugor i Republikës së Shqipërisë* (Law No. 8378/1998, as amended) **Neni 140(3)(f)** | Heavy buses `> 8 t`: `35 km/h` urban (general urban `40` in Art. 140(1)), `70 km/h` outside built-up areas, `90 km/h` motorway | `40 / 70 / 90 / 90` (`mwu=90`) | **`40 / 70 / 90 / 90`** (`mwu=90`) *(numeric unchanged; refresh notes + replace `wikibooks.org` with `qbz.gov.al`)* | **YES — overturned** `FEATURES.md` tentative `80 / 90 / 100` (avoiding `bus 70 < truck 80` on expressway) | HIGH `[CITED: qeverisjavendore.gov.al, bashkiaroskovec.gov.al]` |
| **ME** | `montenegro` | *Zakon o bezbjednosti saobraćaja na putevima* (ZOBS CG) **Član 37 st. 2 t. 1** & **Član 38 st. 1 t. 1** | `100 km/h` for buses on motorway (*autoput*, A1); `80 km/h` for buses on other roads outside built-up areas; `50 km/h` urban | `50 / 80 / 80 / 80` (`mwu=80`) | **`50 / 80 / 80 / 100`** (`mwu=100`) | Confirmed (`mw +20`) | HIGH `[CITED: paragraf.me, supcg.me]` |
| **MK** | `macedonia` | *Закон за безбедност на сообраќајот на патиштата* (ZBSRP) **Член 35, 36, 40** | `80 km/h` for standard buses (`> 3.5 t`); `100 km/h` motorway exception applies **strictly** to light buses `<= 3,500 kg` | `50 / 80 / 80 / 100` (`mwu=100`) | **`50 / 80 / 80 / 80`** (`mwu=80`) | Confirmed (`mw -20`) | HIGH `[CITED: mdt.gov.mk, makedonijapat.com.mk]` |
| **XK** | `kosovo` | *Ligji Nr. 08/L-186 për Rregullat e Trafikut Rrugor* (2024, replacing Law 05/L-088) **Neni 54(1)–(2)** | `80 km/h` on other roads outside urban areas; `100 km/h` on **both** motorway (*autostradë*) and expressway (*motoristradë*) | `50 / 80 / 100 / 120` (`mwu=120`) | **`50 / 80 / 100 / 100`** (`mwu=100`) *(fixes glaring `120 -> 100` bug while preserving `expressway=100 >= truck 85`)* | **Refined** from `FEATURES.md` `80` expressway to `100` per Art. 54(2) *autostradë dhe motoristradë* | HIGH `[CITED: kosovopolice.com]` |
| **MD** | `moldova` | *Regulamentul circulației rutiere* (HG nr. 357/2009) **pct. 47(2)** | **`90 km/h` on all non-urban roads** explicitly for touring coaches & interurban/tourist buses (*autocare, autobuze interurbane și turistice*); `50 km/h` urban (`70` applies only to non-touring buses on ordinary roads) | `50 / 90 / 90 / 90` (`mwu=50`) | **`50 / 90 / 90 / 90`** (`mwu=90`, plus `car mwu=110`, `truck mwu=90` per D-08) | **YES — overturned** `FEATURES.md` tentative `80` local_road | HIGH `[CITED: legis.md]` |
| **CY** | `cyprus` | Cyprus *Motor Vehicles and Road Traffic Regulations* (*gov.cy*) | `50 km/h` urban, `80 km/h` rural/interurban, **`100 km/h`** motorway for standard buses/coaches (`80` for school/double-decker/trailer buses) | `50 / 80 / 80 / 80` (`mwu=50`) | **`50 / 80 / 80 / 100`** (`mwu=100`, plus `car mwu=100`, `truck mwu=80` per D-08) | Confirmed (`mw +20` + D-08 `mwu`) | HIGH `[CITED: www.gov.cy, europa.eu]` |
| **AD** | `andorra` | *Llei 12/2021, del 13 de maig, del Codi de la circulació* **Art. 8** | General limits `50` urban (`40` signed urban), `60` secondary, `90` general roads; Art. 8.2 delegates heavy-vehicle/coach ceilings to signs & homologation (no motorways; mountain network heavy-vehicle cap `70`) | `40 / 70 / 70 / 70` (`mwu=40`) | **`40 / 70 / 70 / 70`** (`mwu=40`) *(unchanged; refresh `statutory_notes` to cite Llei 12/2021 Art. 8)* | Confirmed (no change) | HIGH `[CITED: consellgeneral.ad, portaljuridicandorra.ad]` |

## Exact File Diff Matrix Across All 55 Unique Audited European Countries

**Count clarification (critical for tests):** The 36 Vanilla+DLC countries (which include `XK` Kosovo) and the 20 European ProMods territories (`AD, AX, BY, CY, FO, GE, GG, GI, IE, IM, JE, LI, MC, MD, MT, SJ, SM, UA, VA` + shared `XK`) form **55 unique ISO-2 files** in `data/laws/countries/` `[VERIFIED: data/mappings/ets2_countries.json]`.

### A. Vanilla+DLC Countries Modified (`17` numeric edits + `1` note/source-only refresh on `AL`; `18` verified unchanged)

*(All `bus` lanes maintain `max_limit == limit` and preserve existing `uncommon` / `slow_road` fields verbatim `[VERIFIED: data/laws/countries/*.json]`.)*

| ISO2 | File | Current `bus` (`loc / exp / mw` [u]) | Target Summer `bus` (`loc / exp / mw` [u]) | Target Winter `bus` (`loc / exp / mw` [u]) | Decision / Invariant Fixed |
|------|------|--------------------------------------|--------------------------------------------|--------------------------------------------|----------------------------|
| `AL` | `al.json` | `70(40) / 90(40) / 90(90)` | `70(40) / 90(40) / 90(90)` | Same as Summer | Verified *Kodi Rrugor Art. 140(3)(f)*; refresh notes & replace `wikibooks.org` with `https://qbz.gov.al/` |
| `BE` | `be.json` | `75(50) / 90(50) / 90(90)` | **`70(50) / 90(50) / 100(100)`** | Same as Summer | Fixes LU `75` bug; *KB 1 Dec 1975 Art. 11.2* belted `autocar` `100` motorway |
| `CZ` | `cz.json` | `90(50) / 110(50) / 130(130)` | **`90(50) / 100(50) / 100(80)`** | Same as Summer | D-01/D-07: *Act 361/2000 §18(5)* + EU `2002/85/EC` `100` cap; fixes `mw.u 130 > car 80` |
| `DE` | `de.json` | `80(50) / 80(50) / 100(100)` | **`80(50) / 100(50) / 100(100)`** | Same as Summer | D-04: *StVO §18 Abs. 5 Nr. 3* Tempo-100 on dual-carriageway *Kraftfahrstraßen* |
| `DK` | `dk.json` | `80(50) / 80(50) / 80(80)` | **`80(50) / 80(50) / 100(100)`** | Same as Summer | D-01: *Tempo 100-busser Bekendtgørelse* `100` motorway |
| `EE` | `ee.json` | `90(50) / 90(50) / 90(90)` | **`90(50) / 100(50) / 100(90)`** | **`90(50) / 90(50) / 90(90)`** | D-05: Seasonal `100 -> 90`; **CRITICAL:** Summer `mw.urban_limit = 90` (`<= car.mw.u = 90`) |
| `ES` | `es.json` | `90(50) / 100(50) / 100(100)` | **`90(50) / 90(50) / 100(100)`** | Same as Summer | D-07: Fixes `bus.exp 100 > car.exp 90` (*RGC Art. 48*) |
| `FI` | `fi.json` | `80(50) / 80(50) / 100(100)` | **`80(50) / 100(50) / 100(80)`** | **`80(50) / 80(50) / 100(80)`** | D-06/D-07: Class-100 Summer exp `100 -> 80` Winter; fixes `mw.u 100 > car 80` |
| `GB` | `gb.json` *(mph)* | `50(30) / 60(30) / 70(70)` | **`50(30) / 60(30) / 60(60)`** | Same as Summer | D-02: *RTRA 1984 Sch. 6* / *Rule 124* `>12m` coach `60 mph` + `100 km/h` limiter |
| `GR` | `gr.json` | `80(50) / 90(50) / 100(100)` | **`80(50) / 90(50) / 100(80)`** | Same as Summer | D-07: Fixes `mw.u 100 > car 80` (*KOK Art. 20*) |
| `LV` | `lv.json` | `80(50) / 80(50) / 100(100)` | **`90(50) / 90(50) / 90(90)`** | Same as Summer | D-06: *CSN Reg. 279 §§101–102* solo coach `90` year-round; fixes `mw 100 > car 90` |
| `ME` | `me.json` | `80(50) / 80(50) / 80(80)` | **`80(50) / 80(50) / 100(100)`** | Same as Summer | Verified *ZOBS CG Art. 37(2)(1)* `100` motorway |
| `MK` | `mk.json` | `80(50) / 80(50) / 100(100)` | **`80(50) / 80(50) / 80(80)`** | Same as Summer | Verified *ZBSRP Art. 40* heavy bus `>3.5t` `80` cap |
| `NL` | `nl.json` | `80(50) / 80(50) / 100(100)` | **`80(50) / 100(50) / 100(100)`** | Same as Summer | D-01: *RVV 1990 Art. 22* T100-bus `100` on *autowegen* & *autosnelwegen* |
| `RO` | `ro.json` | `90(50) / 110(50) / 110(110)` +`slow 30` | **`80(50) / 90(50) / 100(100)`** +`slow 30` | Same as Summer | D-03: *OUG 195/2002 Art. 50(1)(b)* + EU `2002/85/EC`; fixes `exp 110 > car 90`; preserves `slow_road` & `uncommon` |
| `SE` | `se.json` | `70(50) / 90(50) / 90(90)` | **`70(50) / 100(50) / 100(100)`** | Same as Summer | D-01: *Trafikförordningen 4 kap. 20 §* belted *tung buss* `100` |
| `SK` | `sk.json` | `90(50) / 100(50) / 100(100)` | **`90(50) / 100(50) / 100(90)`** | Same as Summer | D-07: Fixes `mw.u 100 > car 90` (*Act 8/2009 §16*) |
| `XK` | `xk.json` | `80(50) / 100(50) / 120(120)` | **`80(50) / 100(50) / 100(100)`** | Same as Summer | Verified *Law 08/L-186 Art. 54(2)* fixes `120 -> 100` motorway |

**18 Vanilla+DLC Countries Verified Statutorily Exact (no numeric change):**
`AT` (`80/100/100`), `BA` (`80/100/100`), `BG` (`80/90/100` + `slow_road 30`), `CH` (`80/100/100`), `FR` (`80/90/100`), `HR` (`80/100/100`), `HU` (`70/80/100`), `IS` (`90/90/90`, `mw.u=50`), `IT` (`80/100/100`), `LT` (`80/90/100` year-round — verified non-drop per *KET Art. 131.3*), `LU` (`75/90/90`), `NO` (`80/80/100`), `PL` (`70/100/100`), `PT` (`80/90/100`), `RS` (`80/100/100`), `RU` (`90/90/90`, `u=60`, `mw.u=60`), `SI` (`80/100/100`), `TR` (`80/90/100` + `slow_road 30`) `[VERIFIED: data/laws/countries/*.json]`.

### B. Non-Vanilla European ProMods Territories Modified (`6` motorway territories + `1` note refresh on `AD`; `12` unchanged)

Per **D-08**, all 6 motorway-having European ProMods files align `motorway.urban_limit == motorway.limit` across **`car`, `truck`, and `bus`** in both Summer and Winter `[VERIFIED: data/laws/countries/{by,cy,ge,ie,md,ua}.json]`:

| ISO2 | File | `car.mw.u` Change | `truck.mw.u` Change | `bus` Change (`loc / exp / mw` [u]) | Statutory Basis |
|------|------|-------------------|---------------------|-------------------------------------|-----------------|
| `BY` | `by.json` | `60 -> 120` | `60 -> 90` | `90(60)/100(60)/100(60)` -> **`90(60)/100(60)/100(100)`** | *ПДД РБ п. 89.2* + D-08 |
| `CY` | `cy.json` | `50 -> 100` | `50 -> 80` | `80(50)/80(50)/80(50)` -> **`80(50)/80(50)/100(100)`** | Cyprus *gov.cy* `100` coach motorway + D-08 |
| `GE` | `ge.json` | `60 -> 110` | `60 -> 80` | `80(60)/80(60)/80(60)` -> **`80(60)/80(60)/80(80)`** | *Law of Georgia on Road Traffic* + D-08 |
| `IE` | `ie.json` | `50 -> 120` | `50 -> 90` | `80(50)/100(50)/100(50)` -> **`80(50)/100(50)/100(100)`** | *S.I. No. 546/2008* + D-08 |
| `MD` | `md.json` | `50 -> 110` | `50 -> 90` | `90(50)/90(50)/90(50)` -> **`90(50)/90(50)/90(90)`** | Verified *RCR HG 357/2009 pct. 47(2)* + D-08 |
| `UA` | `ua.json` | `50 -> 130` | `50 -> 90` | `90(50)/90(50)/90(50)` -> **`90(50)/90(50)/90(90)`** | *ПДР України п. 12.6(г)* + D-08 |

**13 Non-Motorway ProMods Microstates/Islands Verified Unchanged (`motorway.urban_limit` untouched per D-08):**
`AD` (`40/70/70/70`, note refresh citing *Llei 12/2021 Art. 8*), `AX` (`50/80/80/80`), `FO` (`50/80/80/80`), `GG` (`25/35/35/35 mph`), `GI` (`50/50/50/50 kmh`), `IM` (`30/50/50/50 mph`), `JE` (`30/40/40/40 mph`), `LI` (`50/80/80/80`), `MC` (`50/50/50/50`), `MT` (`50/60/60/60`), `SJ` (`50/80/80/80`), `SM` (`50/70/70/70`), `VA` (`30/30/30/30`) `[VERIFIED: data/laws/countries/*.json]`.

## Architecture Patterns

### System Architecture Diagram

```text
  Primary National/EU Statutes (CC BY 4.0)             westnordost / Overpass / Taginfo (Quarantined Read-Only)
                   │                                                               │
                   ▼                                                               ▼
   data/laws/countries/*.json (225 files)                     src/ets2_realism/audit/{osm_speeds,overpass,models}.py
   data/laws/speed_audit_allowlist.json  ──────────────────►  (maxspeed:coach > maxspeed:bus, Overpass coach counts)
                   │                                                               │
                   ▼                                                               ▼
      registry/loader.py & snapshot.py                              cli/audit_cmd.py (SOLE importer of audit/)
      (RealismSnapshot schema_version=1)                            --> Markdown / JSON drift report (zero Git writes)
                   │
        ┌──────────┼──────────────┬──────────────────────┐
        ▼          ▼              ▼                      ▼
  package/     merge/         publish/              tests/
  synthesize   promods &      changelog.py          test_coach_speed_limits.py (225 global + 55 pinned EU)
  metadata.py  compose-local  (1-line Coach note    test_audit_osm_speeds.py (offline maxspeed:coach)
  (3 desc.txt)                iff bus changed)      test_license_taint_gate.py (ETS2R-INV-LICENSE-TAINT)
```

### Pattern 1: Canonical Registry Serialization (`serialize_registry_json_bytes`)
**What:** Never edit `data/laws/countries/*.json` or `data/laws/speed_audit_allowlist.json` with ad-hoc formatting. Always round-trip modified `CountryLawRecord` models through `serialize_registry_json_bytes()` (UTF-8 no-BOM, LF, `indent=2, sort_keys=True, ensure_ascii=False` + `"\n"`) and validate with `validate_law_registry()` `[VERIFIED: tests/test_registry_contracts.py:186-191]`.
**When to use:** Every edit to `data/laws/countries/*.json` or `data/laws/speed_audit_allowlist.json`.

### Pattern 2: `(specificity, tag_rank)` Precedence for `maxspeed:coach` in `audit/osm_speeds.py`
**What:** Extend `tag_candidates["bus"]` in `src/ets2_realism/audit/osm_speeds.py:298-302` and track `(specificity, tag_idx)` instead of raw `specificity` so `maxspeed:coach` beats `maxspeed:bus` both inside a single rule AND across equal-specificity rules in the same road bucket, while strictly keeping general rules (`specificity=0`) ahead of filtered sub-rules (`specificity=1`) `[VERIFIED: src/ets2_realism/audit/osm_speeds.py:285-317]`.
**Example:**
```python
# Source: src/ets2_realism/audit/osm_speeds.py:298-317 (verified pattern extension)
tag_candidates: dict[VehicleSpeedClass, tuple[str, ...]] = {
    "car": ("maxspeed",),
    "truck": ("maxspeed:hgv", "maxspeed:hgv:conditional", "maxspeed:goods"),
    "bus": (
        "maxspeed:coach",
        "maxspeed:coach:conditional",
        "maxspeed:bus",
        "maxspeed:bus:conditional",
    ),
}
# Priority tuple: (specificity, tag_rank) — smaller wins!
for tag_rank, tag_key in enumerate(tag_candidates[vehicle_cls]):
    if tag_key not in tags:
        continue
    candidate_priority = (specificity, tag_rank)
    prev_priority = extracted_priority.get(key)
    if prev_priority is not None and candidate_priority >= prev_priority:
        break  # Already have an equal-or-better specificity+rank match
    parsed = _parse_osm_speed_value(tags[tag_key], target_unit=target_unit)
    if parsed is not None:
        extracted[key] = parsed
        extracted_priority[key] = candidate_priority
        break
```

### Pattern 3: Backward-Compatible `maxspeed:coach` Extension in Overpass & Taginfo (`audit/models.py`, `audit/overpass.py`, `audit/osm_speeds.py`)
**What:**
- `src/ets2_realism/audit/models.py:92-95`: Add `top_maxspeed_coach_by_highway: dict[str, list[OverpassTagCount]] = Field(default_factory=dict)` to `OverpassSpotCheck`.
- `src/ets2_realism/audit/overpass.py:34`: Update `DEFAULT_TAGINFO_KEYS` to `("maxspeed", "maxspeed:hgv", "maxspeed:bus", "maxspeed:coach")`.
- `src/ets2_realism/audit/overpass.py:119-159`: Collect `coach_buckets` from `tags.get("maxspeed:coach")` and assign `top_maxspeed_coach_by_highway=_top_counts_by_highway(coach_buckets)`.
- `src/ets2_realism/audit/osm_speeds.py:644-660`: In `render_osm_speed_drift_markdown()`, when `spot.top_maxspeed_coach_by_highway` is non-empty, append sanitized coach modal counts alongside existing highway summaries (preserving exact existing Markdown format when `top_maxspeed_coach_by_highway` is empty).

### Pattern 4: Conditional 1-Line Coach Policy Note in `publish/changelog.py`
**What:** In `src/ets2_realism/publish/changelog.py:345-386` (`_render_snapshot_diff_lines`), check whether any common country had `prev_c.speed_limits.get("bus") != curr_c.speed_limits.get("bus")`. Emit a single concise clean-room Coach policy callout line inside `## Changes Since Previous Snapshot` **only when `bus_changed` is `True`** — leaving fuel-only weekly changelogs byte-unchanged `[VERIFIED: src/ets2_realism/publish/changelog.py:345-386]`.
**Example:**
```python
# Source: src/ets2_realism/publish/changelog.py:345-386 (verified extension point)
bus_speed_changed = False
for iso2 in common:
    prev_c = previous_snapshot.countries[iso2]
    curr_c = current_snapshot.countries[iso2]
    if prev_c.speed_limits.get("bus") != curr_c.speed_limits.get("bus"):
        bus_speed_changed = True
    ...
if bus_speed_changed:
    lines.insert(
        2,
        "> **Coach (`bus`) Speed-Limit Policy:** Models M3 Class III belted touring coaches "
        "(Tempo-100 where statutory, EU Directive 2002/85/EC 100 km/h limiter, UK >12m 60 mph "
        "motorway, and Finland/Estonia Winter reductions).",
    )
    lines.insert(3, "")
```

### Anti-Patterns to Avoid
- **Never import `ets2_realism.audit` from `registry/`, `package/`, `merge/`, `publish/`, `validate/`, or any `cli/` module other than `cli/audit_cmd.py`:** Strictly enforced by `test_phase5_ast_dag_isolation_walls` `[VERIFIED: tests/test_cli_scaffold.py:690-800]`.
- **Never cite OpenStreetMap, `westnordost`, `ODbL`, `CC BY-SA`, or `osm-legal-default-speeds` in `data/laws/`, `data/laws/speed_audit_allowlist.json`, `description.txt`, or `CHANGELOG_*.md`:** Trips `ETS2R-INV-LICENSE-TAINT` in both `validate/invariants.py:46-58` and `audit/taint.py:15-27` `[VERIFIED: tests/test_license_taint_gate.py:34-61]`.
- **Never edit `car` limits on Vanilla-36 to fix `bus > car` inversions (D-07) and never drop `max_limit`, `slow_road`, or `uncommon` on `BG`/`RO`/`TR`:** Breaks `ETS2R-INV-SPEED-BLOCKS` and `tests/test_registry_contracts.py:372-383` `[VERIFIED: src/ets2_realism/validate/invariants.py:311-335]`.
- **Never use `unittest.mock` or class-based tests:** Repo conventions require 100% function-based tests, `from __future__ import annotations`, strict `basedpyright` annotations, and `httpx.MockTransport` / `monkeypatch` `[VERIFIED: tests/test_audit_osm_speeds.py:1-792]`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Canonical JSON formatting for 225 law files | Manual JSON editing or custom dumper | `serialize_registry_json_bytes()` in `src/ets2_realism/registry/loader.py` | Enforces exact `indent=2, sort_keys=True, ensure_ascii=False` + LF no-BOM checked byte-for-byte by `test_registry_contracts.py:189-191` |
| License-taint verification | Custom grep script | `scan_repo_and_artifacts_for_taint()` & `check_license_taint_bytes()` | Already synced across `audit/taint.py` & `validate/invariants.py` with word-boundary regexes covering all 8 forbidden markers |
| `speed_limits.sii` synthesis & `train`/`tram` preservation | Custom SII string template | `synthesize_speed_limits_sii()` in `src/ets2_realism/package/synthesize.py` | Already round-trips `car`/`truck`/`bus` from `RealismSnapshot` while preserving baseline `train`/`tram`, `slow_road`, and `uncommon` |
| Overpass/Taginfo HTTP mocking | `unittest.mock.patch` | `create_http_client(transport=httpx.MockTransport(...))` | Existing repo pattern in `tests/test_audit_osm_speeds.py` with full host-allowlist & retry coverage |

## Common Pitfalls

### Pitfall 1: Creating a New `bus.urban_limit > car.urban_limit` Inversion on Estonia (`ee.json`)
**What goes wrong:** Under D-05, Summer `ee.json` raises `bus.motorway.limit` from `90` to `100`. If `bus.motorway.urban_limit` is blindly set equal to `limit` (`100`), it exceeds `ee.json`'s existing `car.motorway.urban_limit = 90` `[VERIFIED: data/laws/countries/ee.json]`.
**How to avoid:** Set Estonia Summer `bus.motorway` to `limit=100, urban_limit=90, max_limit=100` (and Winter `limit=90, urban_limit=90, max_limit=90`). Let `tests/test_coach_speed_limits.py` assert `bus.urban_limit <= car.urban_limit` across all 225 countries and both seasons.

### Pitfall 2: Off-by-One Country Count (`55` Unique Files vs `56` Mentioned in Prose)
**What goes wrong:** `12-CONTEXT.md` refers to "all 56 audited European countries (`36` Vanilla + `20` ProMods EU)", noting that `XK` (Kosovo) is shared between Vanilla West Balkans and ProMods Europe `[VERIFIED: 12-CONTEXT.md:12]`. A naive test asserting `len(PINNED_EUROPEAN_COACH_LIMITS) == 56` will either duplicate `"XK"` in a dict (failing with `55 != 56`) or invent a 56th country.
**How to avoid:** Explicitly define `VANILLA_36_ISO2S` (36), `PROMODS_EU_EXTRA_19_ISO2S` (19: `AD, AX, BY, CY, FO, GE, GG, GI, IE, IM, JE, LI, MC, MD, MT, SJ, SM, UA, VA`), and `PROMODS_EU_20_ISO2S = PROMODS_EU_EXTRA_19_ISO2S | {"XK"}` (20), so `AUDITED_EUROPEAN_ISO2S = VANILLA_36_ISO2S | PROMODS_EU_20_ISO2S` has exact length **55**.

### Pitfall 3: Stale Pinned Assertions & Wrong Test Module Filename
**What goes wrong:**
1. `tests/test_registry_contracts.py:357-361` hardcodes `GB` `bus` `[(50, 30), (60, 30), (70, 70)]` — will fail immediately after D-02 (`70 -> 60 mph`) unless updated to `(60, 60)` `[VERIFIED: tests/test_registry_contracts.py:357-361]`.
2. `tests/test_audit_osm_speeds.py:478` hardcodes `["maxspeed", "maxspeed:hgv", "maxspeed:bus"]` — will fail immediately after D-11 unless updated to include `"maxspeed:coach"` `[VERIFIED: tests/test_audit_osm_speeds.py:478]`.
3. `12-CONTEXT.md` D-15 mentions `tests/test_package_metadata.py`, whereas the actual committed file is **`tests/test_package_icons_metadata.py`** `[VERIFIED: tests/test_package_icons_metadata.py:1-285]`.
**How to avoid:** Update `tests/test_registry_contracts.py:360`, `tests/test_audit_osm_speeds.py:478`, and `tests/test_package_icons_metadata.py` (covering `render_description_txt`, `render_promods_description_txt`, AND `render_combo_description_txt`) in the same tasks that change the corresponding data/code.

### Pitfall 4: Unescaped/Tainted Strings in `speed_audit_allowlist.json` or Missing Clean-Room Entries
**What goes wrong:** Referencing "OSM `maxspeed:bus`" or "`westnordost`" inside `data/laws/speed_audit_allowlist.json` `statutory_rationale` trips `ETS2R-INV-LICENSE-TAINT` (`tests/test_license_taint_gate.py:51-61`) `[VERIFIED: src/ets2_realism/audit/taint.py:15-27]`. Conversely, omitting statutory Tempo-100 / EU-limiter / UK `>12m` / seasonal `bus` entries causes monthly `.github/workflows/osm-speed-audit.yml` to file false-positive GitHub Issues.
**How to avoid:** Phrase every `statutory_rationale` strictly in terms of EU Directive `2002/85/EC`, national traffic statutes (*StVO §18*, *RVV 1990 Art. 22*, *PoRD Art. 20 ust. 4*, *RTRA 1984 Sch. 6*, *Tieliikennelaki 729/2018*, *Liiklusseadus §15*, etc.), and verify via `ets2-realism audit taint --json`.

### Pitfall 5: `test_docs_sync.py` Hygiene, Anchor, and Token Guards on `README.md` & `docs/USER_GUIDE.md`
**What goes wrong:** `tests/test_docs_sync.py` enforces UTF-8 no-BOM LF, zero stale tokens (`0.1.0`, `cli.py`, `D:\`), valid relative links & GFM `#anchors`, standalone-install ordering (`uv tool install` before `From Source / Contributors`), and clean-room read-only OSM audit boundary phrasing `[VERIFIED: tests/test_docs_sync.py:207-447]`.
**How to avoid:** Write `docs/USER_GUIDE.md` and `README.md` edits in LF-only UTF-8 without altering existing section anchors or required tokens, and run `pytest tests/test_docs_sync.py` immediately after editing docs.

## Clean-Room `data/laws/speed_audit_allowlist.json` Candidate `bus` Entries

All existing 11 `car` entries stay intact `[VERIFIED: data/laws/speed_audit_allowlist.json:1-93]`. Because outbound DNS is sandboxed during offline research, the exact `westnordost` rule diff could not be queried live in this session `[ASSUMED]` (see Assumptions Log A1). Based on our verified M3 Class III Tempo-100, EU `2002/85/EC` limiter, UK `>12m`, and seasonal policies, pre-populate clean-room `vehicle_class: "bus"` entries (sorted deterministically by `(iso2, vehicle_class, lane_speed_class, field)`, `verified_date: "2026-12-13"`, zero OSM/ODbL wording) covering:

- **Tempo-100 / Class-100 / Belted Coach Statutory Ceilings (vs uncertified/standing defaults):**
  - `AT`: `(bus, expressway, limit)`, `(bus, motorway, limit)` (*StVO §58* touring coach `100 km/h`)
  - `BE`: `(bus, local_road, limit)` (Flanders `70 km/h` rural ceiling), `(bus, motorway, limit)` (*KB 1 Dec 1975 Art. 11.2* belted *autocar* `100 km/h`)
  - `CH`: `(bus, expressway, limit)`, `(bus, motorway, limit)` (*VRV Art. 5 Abs. 2 lit. a* *Gesellschaftswagen* `100 km/h`)
  - `DE`: `(bus, expressway, limit)`, `(bus, motorway, limit)` (*StVO §18 Abs. 5 Nr. 3* Tempo-100 `100 km/h`)
  - `DK`: `(bus, motorway, limit)` (*Tempo 100-busser Bekendtgørelse* `100 km/h`)
  - `FI`: `(bus, expressway, limit)`, `(bus, motorway, limit)` (*Tieliikennelaki 729/2018* Class-100 *linja-auto* Summer `100` / Winter `80` expressway)
  - `HU`: `(bus, motorway, limit)` (*KRESZ 1/1975 §26* Tempo-100 certified coach `100 km/h`)
  - `NL`: `(bus, expressway, limit)`, `(bus, motorway, limit)` (*RVV 1990 Art. 22* T100-bus `100 km/h` on *autowegen* and *autosnelwegen*)
  - `NO`: `(bus, motorway, limit)` (*Trafikkreglene* Class III touring coach `100 km/h`)
  - `PL`: `(bus, expressway, limit)`, `(bus, motorway, limit)` (*PoRD Art. 20 ust. 4* Tempo-100 certified coach `100 km/h`)
  - `SE`: `(bus, expressway, limit)`, `(bus, motorway, limit)` (*Trafikförordningen 4 kap. 20 §* belted *tung buss* `100 km/h`)
- **EU Directive `2002/85/EC` `100 km/h` Limiter & UK `>12m` `60 mph` Policy:**
  - `CZ`: `(bus, expressway, limit)`, `(bus, motorway, limit)` (*Act 361/2000 §18(5)* + EU `2002/85/EC` `100 km/h` technical ceiling)
  - `GB`: `(bus, motorway, limit)` (*RTRA 1984 Sch. 6* / *Highway Code Rule 124* `>12m` touring coach `60 mph` + `100 km/h` speed limiter)
  - `RO`: `(bus, motorway, limit)` (*OUG 195/2002 Art. 50(1)(b)* capped at `100 km/h` by EU Directive `2002/85/EC`)
- **Seasonal 2+2 Corridors & Verified National Heavy-Coach Clauses:**
  - `EE`: `(bus, expressway, limit)`, `(bus, motorway, limit)` (*Liiklusseadus §15* + *Transpordiamet* seasonal Summer `100` -> Winter `90` km/h)
  - `AL`: `(bus, local_road, urban_limit)` (general built-up `40 km/h` *Kodi Rrugor Art. 140(1)*), `(bus, expressway, limit)` (primary interurban `90 km/h` aligned `>= truck 80`)
  - `CY`: `(bus, motorway, limit)` (Cyprus *Motor Vehicles and Road Traffic Regulations* `100 km/h` motorway limit for standard coaches)
  - `ES`: `(bus, expressway, limit)` (*RGC Art. 48* `90 km/h` conventional-road ceiling aligned with `car.expressway = 90`)
  - `MK`: `(bus, motorway, limit)` (*ZBSRP Art. 40* `80 km/h` cap for heavy buses `>3.5t`)
  - `XK`: `(bus, expressway, limit)` (*Law 08/L-186 Art. 54(2)* `100 km/h` on *motoristradë* & *autostradë*)

*(During Phase 12 verification on a network-enabled machine or CI runner, run read-only `ets2-realism audit osm-speeds --iso2 <55-EU-ISO2s>` to verify `0` unacknowledged `bus` drift findings against live `westnordost` rules.)*

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Exact set of `(iso2, "bus", lane, field)` keys that diverge against live `westnordost/osm-legal-default-speeds` `legal_default_speeds.json` (outbound DNS is sandboxed in this research session, so live `ets2-realism audit osm-speeds` could not execute). | Clean-Room `speed_audit_allowlist.json` Candidate Entries | Low — extra clean-room allowlist entries are harmless no-ops, while any unanticipated live `westnordost` divergence in an unlisted European country would surface as an unacknowledged advisory row on the next monthly `osm-speed-audit.yml` run unless verified in a network-enabled shell. |

## Open Questions (RESOLVED)

1. **Optional Online Advisory Verification Before Final Commit — RESOLVED**
   - What we know: Offline unit tests (`tests/test_audit_osm_speeds.py`) prove `maxspeed:coach` precedence, Overpass/Taginfo parsing, and allowlist splitting deterministically without network access.
   - What's unclear: Whether any of the 55 European countries in live `westnordost` has an unexpected `maxspeed:bus` value outside the 28 pre-populated `bus` allowlist keys above (e.g., `LV` `local_road=80` vs our verified `90` — worth adding `LV` `(bus, local_road, limit)` and `(bus, expressway, limit)` proactively too if needed!).
   - Resolution (**RESOLVED**): Plan `12-04` proactively includes `LV` `(bus, local_road, limit)` and `(bus, expressway, limit)` among all 33 clean-room statutory `vehicle_class: "bus"` entries in `data/laws/speed_audit_allowlist.json` (verified offline across 24 synthetic default-bus rules in `tests/test_audit_osm_speeds.py` and zero-taint checks in `tests/test_license_taint_gate.py`), while Plan `12-05` `<verification>` and `12-VALIDATION.md` document the non-blocking optional manual online advisory command (`uv run --offline ets2-realism audit osm-speeds --allowlist data/laws/speed_audit_allowlist.json --iso2 ...`) for network-enabled shells while keeping all automated CI/pytest verification 100% offline.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| `uv` | Locked dev/test execution & offline wheel build | ✓ | `0.11.31` | — |
| Python | Runtime & test suite | ✓ | `3.12.13` | — |
| `ruff` | Lint & format gate | ✓ | `0.17.5` | — |
| `basedpyright` | Strict type-check gate | ✓ | `1.40.2` | — |
| `pytest` (`pytest-cov`) | Offline regression suite & `sysmon` `>=85%` coverage | ✓ | `9.2.0` | — |
| Outbound HTTPS (`westnordost.github.io`) | Optional advisory live `audit osm-speeds` run | ✗ (sandboxed DNS) | — | Offline `rules_file` fixtures + pre-populated statutory allowlist; run online check outside sandbox |

**Missing dependencies with no fallback:** None (all Phase 12 implementation and test requirements are 100% offline).

**Missing dependencies with fallback:** Outbound HTTPS for live `westnordost` advisory check (sandboxed here; verified offline via `--rules-file` fixtures and runnable in maintainer shell / monthly CI).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | `pytest 9.2.0` + `pytest-cov` (`core = "sysmon"` in `pyproject.toml`, `branch = false`, `--cov-fail-under=85`) `[VERIFIED: pyproject.toml:79-103]` |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` & `[tool.coverage.*]` |
| Quick run command | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_audit_osm_speeds.py tests/test_package_icons_metadata.py tests/test_publish_release.py tests/test_docs_sync.py tests/test_license_taint_gate.py -q --tb=short` |
| Full suite command | `uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` *(uses `core = "sysmon"` from `pyproject.toml`)* |
| Static & taint gates | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism audit taint --json` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| COACH-01 | All 36 Vanilla+DLC countries match pinned Summer/Winter M3 Class III Coach limits (incl. `FI`/`EE` seasonal, `LV` year-round `90`, `LT` non-drop, `GB 60 mph`, `RO 50/80/90/100`, `DE 100` exp, `AL`/`ME`/`MK`/`XK` verified statutes, zero `bus > car` inversions) | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_package_synthesize.py -q` | ❌ Wave 0 (`tests/test_coach_speed_limits.py`) / ✅ existing |
| COACH-02 | All 20 European ProMods territories (`19` non-vanilla + `XK`) match pinned Summer/Winter Coach limits & 6 motorway territories (`BY`, `CY`, `GE`, `IE`, `MD`, `UA`) enforce `motorway.urban_limit == motorway.limit` across `car`/`truck`/`bus` | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_promods_builder.py -q` | ❌ Wave 0 (`tests/test_coach_speed_limits.py`) / ✅ existing |
| COACH-03 | Global 225-country Coach invariants (`bus <= car`, `winter <= summer`, `bus.max_limit == bus.limit`, `mph <= 75`, `slow_road`/`uncommon` & `train`/`tram` preservation) + clean-room `speed_audit_allowlist.json` `bus` sync & zero `ETS2R-INV-LICENSE-TAINT` | unit / integration | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_validate_invariants.py tests/test_wheel_packaging.py -q` | ❌ Wave 0 (`tests/test_coach_speed_limits.py`) / ✅ existing |
| COACH-04 | Quarantined `maxspeed:coach` preference in `audit/osm_speeds.py`, Taginfo/Overpass `maxspeed:coach` probing, AST quarantine intact, all 3 `description.txt` renderers, conditional 1-line Coach changelog note, `docs/USER_GUIDE.md` & `README.md` sync | unit / contract | `uv run --offline python -u -m pytest tests/test_audit_osm_speeds.py tests/test_cli_scaffold.py tests/test_package_icons_metadata.py tests/test_publish_release.py tests/test_docs_sync.py -q` | ✅ all exist (extend assertions) |

### Sampling Rate
- **Per task commit:** Targeted `pytest` for modified modules + `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright`
- **Per wave merge:** Quick combined Phase 12 test command (`~30s`) + `uv run --offline ets2-realism audit taint --json`
- **Phase gate:** Full offline suite with `--cov-fail-under=85` (`core = "sysmon"` in `pyproject.toml`), `tests/test_wheel_packaging.py` (`240` bundled files), `ruff`, `basedpyright`, and `ets2-realism audit taint --json` all green before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `tests/test_coach_speed_limits.py` — NEW dedicated regression test suite covering all 225-country global Coach structural invariants, all 55 unique audited European countries (`36` Vanilla+DLC + `19` non-vanilla ProMods EU, with `XK` shared across both = `20` ProMods EU) pinned Summer/Winter assertions, 6-country ProMods `motorway.urban_limit` cross-class parity (`BY`, `CY`, `GE`, `IE`, `MD`, `UA`), `synthesize_speed_limits_sii()` `slow_road`/`train`/`tram` preservation, and zero license taint.

## Security Domain

### Applicable ASVS Categories (Level 2)

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | No | Offline data/audit/docs phase; zero credentials or auth flows |
| V3 Session Management | No | Stateless CLI/data pipeline |
| V4 Access Control | Yes (Code Boundary) | Strict AST DAG quarantine (`audit/` imported solely by `cli/audit_cmd.py`, enforced by `tests/test_cli_scaffold.py:690-800`) |
| V5 Input Validation | Yes | Strict frozen Pydantic v2 models (`extra="forbid"`, `^[A-Z]{2}$` ISO-2 validation, finite bounds) + `_sanitize_markdown_inline()` escaping on untrusted Overpass `maxspeed:coach` and `westnordost` raw tag strings |
| V6 Cryptography | No | No cryptographic operations added |

### Known Threat Patterns for This Phase

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Markdown / HTML / link injection via untrusted Overpass `maxspeed:coach` tag values in GitHub Issue reports | Tampering / Spoofing | Pass every `top_maxspeed_coach_by_highway` value through `_sanitize_markdown_inline(..., max_len=40)` in `render_osm_speed_drift_markdown()` (matching existing `top_maxspeed_by_highway` handling) `[VERIFIED: src/ets2_realism/audit/osm_speeds.py:112-126,652-659]` |
| `CC BY-SA` / `ODbL` / `OpenStreetMap` license contamination in `data/laws/` or `speed_audit_allowlist.json` | Repudiation / Legal Compliance | Enforce `ETS2R-INV-LICENSE-TAINT` via `tests/test_license_taint_gate.py` & `ets2-realism audit taint --json`; keep OSM strictly read-only in `audit/` `[VERIFIED: src/ets2_realism/audit/taint.py:15-27]` |
| Overpass QL injection via `iso2` parameter | Tampering | Preserve strict `_ISO2_RE = ^[A-Z]{2}$` validation & `MAX_OVERPASS_ISO2S = 10` cap in `audit/overpass.py` `[VERIFIED: src/ets2_realism/audit/overpass.py:28-44]` |

## Sources

### Primary (HIGH confidence)
- In-repo source & data files inspected verbatim: `data/laws/countries/*.json`, `data/laws/speed_audit_allowlist.json`, `src/ets2_realism/audit/{osm_speeds,overpass,models,taint,workflow_summary}.py`, `src/ets2_realism/cli/audit_cmd.py`, `src/ets2_realism/package/{metadata,synthesize}.py`, `src/ets2_realism/publish/changelog.py`, `src/ets2_realism/registry/models.py`, `src/ets2_realism/validate/invariants.py`, `docs/USER_GUIDE.md`, `README.md`, `pyproject.toml`, and `tests/test_{registry_contracts,audit_osm_speeds,docs_sync,package_icons_metadata,package_builder,package_synthesize,publish_release,validate_invariants,license_taint_gate,wheel_packaging,cli_scaffold,promods_builder}.py`
- Official national road-traffic statutes verified via web search:
  - Moldova *Regulamentul circulației rutiere* (HG nr. 357/2009, pct. 47) — `legis.md`
  - Montenegro *Zakon o bezbjednosti saobraćaja na putevima* (ZOBS CG, Član 37–38) — `paragraf.me`, `supcg.me`
  - North Macedonia *Закон за безбедност на сообраќајот на патиштата* (ZBSRP, Член 35–36, 40) — `mdt.gov.mk`, `makedonijapat.com.mk`
  - Kosovo *Ligji Nr. 08/L-186 për Rregullat e Trafikut Rrugor* (Neni 54) — `kosovopolice.com`
  - Cyprus *Motor Vehicles and Road Traffic Regulations* — `www.gov.cy`, `europa.eu`
  - Andorra *Llei 12/2021 del Codi de la circulació* (Art. 8) — `consellgeneral.ad`, `portaljuridicandorra.ad`
  - Albania *Kodi Rrugor* (Ligji Nr. 8378/1998, Neni 140) — `qeverisjavendore.gov.al`, `bashkiaroskovec.gov.al`

### Secondary (MEDIUM confidence)
- `.planning/research/FEATURES.md` (Pillar 2 Tables A & B) and `.planning/research/PITFALLS.md` (Pitfalls 7, 8, 9) — cross-checked against primary statutes above and locked decisions in `12-CONTEXT.md`.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — zero new dependencies; all local tools (`uv`, Python 3.12, `ruff`, `basedpyright`, `pytest`) verified installed and passing.
- Statutory data & architecture: HIGH — all 225 country JSONs inspected programmatically, all 6 non-EU / MEDIUM clauses + `XK` verified against primary statutes, and all code/test seams read verbatim.
- Pitfalls & live OSM allowlist parity: HIGH for offline seams / MEDIUM for exact live `westnordost` diff (sandboxed DNS; mitigated by comprehensive clean-room allowlist entries + optional online verification command).

**Research date:** 2026-12-13
**Valid until:** 2027-01-12 (30 days; national road-traffic codes and ETS2 `1.62` schemas are stable)
