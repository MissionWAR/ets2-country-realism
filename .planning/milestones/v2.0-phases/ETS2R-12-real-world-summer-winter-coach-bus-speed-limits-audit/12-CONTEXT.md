# Phase 12: Real-World Summer & Winter Coach (`bus`) Speed Limits Audit - Context

**Gathered:** 2026-12-13
**Status:** Ready for planning
**Scope:** Requirements `COACH-01`, `COACH-02`, `COACH-03`, `COACH-04`

<domain>
## Phase Boundary

Phase 12 delivers verified real-world M3 Class III belted touring-coach (`bus`) Summer and Winter speed limits across all **36 Vanilla+DLC countries** and all **20 European ProMods territories** (`data/laws/countries/*.json`), resolves existing `bus > car` inversions and ProMods urban-motorway inconsistencies, locks cross-class regression invariants and clean-room `speed_audit_allowlist.json` statutory rationales, extends quarantined OSM speed auditing for `maxspeed:coach`, and updates Workshop/user policy documentation. Specifically, it delivers:
- **36 Vanilla+DLC Statutory Coach Audit (`COACH-01`):** Unified M3 Class III belted touring-coach policy (Tempo-100 where applicable, EU Directive `2002/85/EC` `100 km/h` limiter enforced uniformly across EU states, verified seasonal Winter Coach reductions in `FI` and `EE`, verified year-round `LV` CSN §101 default and verified non-drop in `LT` KET 131.3, plus fixing all 5 live Vanilla-36 `bus > car` inversions) backed strictly by clean-room primary national/EU statutes (`CC BY 4.0`, zero `CC BY-SA` taint).
- **20 European ProMods Territory Audit (`COACH-02`):** Verified Summer and Winter `bus` speed limits across all 20 European ProMods territories (`AD`, `AX`, `BY`, `CY`, `FO`, `GE`, `GG`, `GI`, `IE`, `IM`, `JE`, `LI`, `MC`, `MD`, `MT`, `SJ`, `SM`, `UA`, `VA`, plus `XK` shared with Vanilla West Balkans) and `motorway.urban_limit == motorway.limit` alignment across `car`, `truck`, and `bus` in all 6 motorway-having ProMods EU territories (`IE`, `UA`, `BY`, `GE`, `CY`, `MD`).
- **Automated Cross-Class Regression Suite & Clean-Room Allowlist (`COACH-03`):** Dedicated `tests/test_coach_speed_limits.py` enforcing global structural Coach invariants across all `225` countries plus pinned Summer/Winter statutory assertions for all `56` audited European countries, alongside an exhaustive clean-room `vehicle_class: "bus"` sync in `data/laws/speed_audit_allowlist.json` (zero OSM text, zero `ETS2R-INV-LICENSE-TAINT` violations).
- **Quarantined `maxspeed:coach` Probing & Coach Policy Documentation (`COACH-04`):** Read-only `maxspeed:coach` preference in `audit/osm_speeds.py` plus Taginfo/Overpass `maxspeed:coach` probing in `audit/overpass.py` (strictly behind `cli/audit_cmd.py`), updated `description.txt` across all 3 package types (`Core`, `ProMods`, `Combo`), conditional 1-line Coach policy note in `publish/changelog.py`, dedicated Coach policy section in `docs/USER_GUIDE.md` + summary bullet in `README.md`, and lightweight doc/metadata contract tests.

Out of scope for Phase 12 (deferred to later phases or explicitly excluded):
- Non-European ProMods territories (`ME`, `MA`, `TGS` — tracked as `COACH-V2X-01` for v2.x).
- SteamCMD VDF/TOTP/runner primitives, anomaly gate, selective ledger finalizer, hidden-item spike, and Friday Phase B cutover (**Phases 13–14**, `PUB-01`..`PUB-07`).
- Copying `CC BY-SA` / `ODbL` OSM speed tables or OSM strings into `data/laws/` or `data/laws/speed_audit_allowlist.json` (`ETS2R-INV-LICENSE-TAINT`).
- Bumping `RealismSnapshot` past `schema_version: 1`, modifying `_ets2_realism_data` bundled file count (`240`), relaxing AST DAG isolation walls, or adding any new PyPI dependencies (`uv.lock` stays untouched).

</domain>

<decisions>
## Implementation Decisions

### 1. Edge-Case Tempo-100 & Statutory Coach Policies (`COACH-01`)
- **D-01 — Unified M3 Class III Belted Touring-Coach Persona:** Model `bus` speed limits consistently across all 56 audited European countries as a modern **M3 Class III touring coach** (all seats belted, zero standing passengers, `Tempo-100` certified where statutory, and governed by the mandatory EU/UK `100 km/h` speed-limitation device under Council Directive `92/6/EEC` as amended by Directive `2002/85/EC`). Primary-statute verification is still required during Phase 12 research/planning for the 4 `MEDIUM`-confidence non-EU clauses (`AL` *Kodi Rrugor Art. 140*, `ME` *ZOBS CG Art. 37* A1 motorway, `MK` heavy `>3.5t` vs light bus, `MD` *RCR HG 357/2009 Art. 47*) plus `CY` and `AD`.
- **D-02 — United Kingdom (`GB` / `uk.json`, `mph`) = `30 / 50 / 60 / 60 mph`:** Set UK `bus` motorway limit to **`60 mph`** (changing `uk.json` `bus.motorway` from `70` -> `60 mph`; `urban`/`local_road`/`expressway` stay `30 / 50 / 60 mph`), modeling `>12m` full-size European touring coaches under *RTRA 1984 Sch. 6* / *Highway Code Rule 124* and aligning with the mandatory `100 km/h` (`~62 mph`) UK/EU speed limiter.
- **D-03 — Romania (`RO` / `ro.json`) = `50 / 80 / 90 / 100` (+ `slow_road: 30`):** Fix Romania `bus` from vanilla `50 / 90 / 110 / 110` to **`50 / 80 / 90 / 100`** (preserving `slow_road: 30` and `uncommon`), matching *OUG 195/2002 Art. 50(1)(b)* Cat D (`80` rural, `90` expressway) and applying the EU Directive `2002/85/EC` `100 km/h` limiter uniformly across all EU member states (consistent with `CZ 130 -> 100` and `GB 60 mph`).
- **D-04 — Germany (`DE` / `de.json`) = `50 / 80 / 100 / 100`:** Raise Germany `bus.expressway` from `80` to **`100 km/h`** under *StVO §18 Abs. 5 Nr. 3* (`Tempo-100` on both *Autobahnen* and structurally separated dual-carriageway *Kraftfahrstraßen*), matching `de.json`'s existing dual-carriageway `car.expressway = 0` semantics and aligning with `AT`, `CH`, `NL`, and `PL`.
- **D-05 — Estonia (`EE` / `ee.json`) Seasonal `100 -> 90`:** Model Estonia `bus` seasonally as **Summer `50 / 90 / 100 / 100`** → **Winter `50 / 90 / 90 / 90`**, mirroring `ee.json`'s existing seasonal *Transpordiamet* 2+2 corridor modeling for `car` (`110 -> 90`) while capping Summer touring coaches at the EU `100 km/h` limiter and dropping to `90 km/h` in Winter.

### 2. Seasonal Winter Drops, Vanilla Inversions & ProMods Urban Motorways (`COACH-01`, `COACH-02`, `COACH-03`)
- **D-06 — Latvia (`LV` / `lv.json`) = `50 / 90 / 90 / 90` Year-Round & Clean Seasonal Regime (`FI` + `EE`):** Set Latvia `bus` to **`50 / 90 / 90 / 90` year-round** (fixing solo-coach rural/expressway `80 -> 90` per *CSN Cabinet Reg. 279 §§101–102* while matching `lv.json`'s existing statutory-default `car = 90/90/90` year-round and eliminating the live `bus 100 > car 90` inversion without mutating `car`). Seasonal Winter Coach reductions are therefore cleanly **Finland (`FI` expressway `100 -> 80`, motorway stays `100`)** and **Estonia (`EE` expressway & motorway `100 -> 90`)**, while **Lithuania (`LT` *KET Art. 131.3*)** is verified year-round (`50 / 80 / 90 / 100`, no winter drop because winter car limits stay `110 >= 100`).
- **D-07 — Fix All 5 Live Vanilla-36 `bus > car` Inversions Strictly Inside `bus`:** Resolve every live `bus > car` inversion discovered across Vanilla-36 without editing `car`:
  - `ES` (`es.json`): clamp `bus.expressway` `100 -> 90` (matching Spain's 2019 *RGC Art. 48* `90 km/h` conventional-road `car.expressway` while keeping `bus.motorway = 100`).
  - `CZ`, `FI`, `GR`, `SK`: clamp `bus.motorway.urban_limit <= car.motorway.urban_limit` in both Summer & Winter (`CZ 130 -> 80`, `FI 100 -> 80`, `GR 100 -> 80`, `SK 100 -> 90`).
- **D-08 — ProMods EU `motorway.urban_limit` Alignment Across All 3 Classes (`IE`, `UA`, `BY`, `GE`, `CY`, `MD`):** In all 6 motorway-having European ProMods law files (`ie.json`, `ua.json`, `by.json`, `ge.json`, `cy.json`, `md.json`), align `motorway.urban_limit == motorway.limit` across **`car`, `truck`, and `bus`** (both Summer and Winter) to prevent false urban-motorway speed-camera fines while preserving strict `bus <= car` parity across every class. Leave non-motorway microstates/islands (`AD`, `AX`, `FO`, `GG`, `GI`, `IM`, `JE`, `LI`, `MC`, `MT`, `SJ`, `SM`, `VA`) untouched on `motorway.urban_limit`.
- **D-09 — Global + Pinned Regression Test Suite (`tests/test_coach_speed_limits.py`):** Enforce structural cross-class Coach invariants across **all `225` countries** in `data/laws/countries/` (`bus.limit <= car.limit` and `bus.urban_limit <= car.urban_limit` whenever `car > 0`, `winter <= summer` across all classes/lanes, `bus.max_limit == bus.limit` parity, `mph` upper bound `<= 75` on `speed_unit == "mph"` territories, `slow_road`/`uncommon` preservation on `BG`/`RO`/`TR`, `train`/`tram` preservation through `synthesize_speed_limits_sii()`, and zero `ETS2R-INV-LICENSE-TAINT` violations), plus pinned statutory Summer/Winter `bus` assertions covering all **56 audited European countries** (`36` Vanilla + `20` ProMods EU).

### 3. Quarantined OSM `maxspeed:coach` Probing & Clean-Room Allowlist (`COACH-03`, `COACH-04`)
- **D-10 — `maxspeed:coach` Tag Precedence in `audit/osm_speeds.py`:** Update `tag_candidates["bus"]` in `src/ets2_realism/audit/osm_speeds.py` to `("maxspeed:coach", "maxspeed:coach:conditional", "maxspeed:bus", "maxspeed:bus:conditional")` so touring-coach tags win whenever `westnordost` distinguishes `coach` from city `bus`, cleanly falling back to `maxspeed:bus`. Preserve strict AST quarantine (`audit/` imported exclusively by `cli/audit_cmd.py`).
- **D-11 — Extend Taginfo & Overpass Spot-Checks for `maxspeed:coach`:** In `src/ets2_realism/audit/overpass.py` and `src/ets2_realism/audit/models.py`:
  - Add `"maxspeed:coach"` to `DEFAULT_TAGINFO_KEYS` (`("maxspeed", "maxspeed:hgv", "maxspeed:bus", "maxspeed:coach")`).
  - Add backward-compatible `top_maxspeed_coach_by_highway: dict[str, list[OverpassTagCount]] = Field(default_factory=dict)` to `OverpassSpotCheck`, populate it from `tags.get("maxspeed:coach")`, and render it alongside existing Overpass summaries if present.
- **D-12 — Exhaustive Clean-Room `speed_audit_allowlist.json` Sync & Offline-Only Unit Tests:** Perform a read-only advisory check against `westnordost` during Phase 12 verification and populate `data/laws/speed_audit_allowlist.json` with clean-room `vehicle_class: "bus"` entries (citing strictly primary EU/national statutes, zero OSM/`CC BY-SA` strings) for every verified intentional divergence across all 56 audited European countries (Tempo-100, EU `2002/85/EC` limiter, UK `>12m` `60 mph`, `FI`/`EE` seasonal regimes) so monthly `osm-speed-audit.yml` runs with zero false-positive `bus` alerts. Keep `maxspeed:coach` and allowlist verification deterministic and offline in `tests/test_audit_osm_speeds.py` and `tests/test_license_taint_gate.py` (do NOT add brittle content-equality live canaries in `tests/test_live_canaries.py`).

### 4. Workshop Descriptions, Changelogs & Policy Documentation (`COACH-04`)
- **D-13 — All 3 `description.txt` Renderers Updated (`package/metadata.py`):** Update `render_description_txt()` (`Core`), `render_promods_description_txt()` (`ProMods`), and `render_combo_description_txt()` (`Combo`) in `src/ets2_realism/package/metadata.py` to concisely state the M3 Class III touring-coach Tempo-100 policy (`100 km/h` EU limiter, `60 mph` UK `>12m` motorway, and Summer/Winter seasonal Coach drops in `FI` and `EE`).
- **D-14 — Coach Policy Section in `docs/USER_GUIDE.md` + Bullet in `README.md` + Conditional Changelog Note:**
  - Add a dedicated **Coach (`bus`) Speed-Limit Policy** section in `docs/USER_GUIDE.md` explaining the M3 Class III belted touring-coach persona, EU `2002/85/EC` `100 km/h` limiter, Tempo-100 recognition (`DE`, `DK`, `NL`, `PL`, `HU`, `SE`, `NO`), UK `>12m` `60 mph`, seasonal Winter Coach drops (`FI`, `EE`) vs verified `LT` non-drop, and key Vanilla/ProMods fixes (no 56-row duplicated lookup table).
  - Add a concise Coach realism bullet in `README.md`.
  - Update `src/ets2_realism/publish/changelog.py` to emit a concise 1-line Coach policy note in the speed-limit diff section **only when `bus` speed limits changed** in that release (leaving fuel-only weekly changelogs uncluttered).
- **D-15 — Lightweight Doc & Copy Sync Regression Assertions:** Add structural/key-phrase assertions in `tests/test_docs_sync.py`, `tests/test_package_metadata.py`, and `tests/test_publish_release.py` confirming Coach Tempo-100 / seasonal policy copy stays present and clean-room taint-free across `docs/USER_GUIDE.md`, `README.md`, `description.txt`, and `changelog.py`.

### Agent's Discretion
- Exact statutory note wording and authoritative government URL formatting inside `data/laws/countries/*.json` `sources[]` / `statutory_notes[]` and `data/laws/speed_audit_allowlist.json` `statutory_rationale` (subject to strict `CC BY 4.0` / zero license-taint rules and UTF-8 no-BOM LF sorted JSON formatting).
- Exact wording of the 1-line conditional Coach policy callout in `publish/changelog.py` and the `description.txt` / `docs/USER_GUIDE.md` / `README.md` prose.
- Exact test helper organization inside `tests/test_coach_speed_limits.py` (following repo conventions: 100% function-based tests, `from __future__ import annotations`, full strict `basedpyright` annotations, zero `unittest.mock`).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing Phase 12:**

### Project & Milestone Specs
- `.planning/PROJECT.md` — Core value, v2.0 goals (`COACH-V2`), clean-room `MIT` / `CC BY 4.0` provenance, and Out-of-Scope boundaries (`RealismSnapshot` v1 compatibility, zero `CC BY-SA` taint, zero new PyPI deps).
- `.planning/REQUIREMENTS.md` — Requirements `COACH-01`, `COACH-02`, `COACH-03`, `COACH-04` and `COACH-V2X-01` (deferred non-EU ProMods).
- `.planning/ROADMAP.md` — Phase 12 goal, 4 success criteria, and pre-plan statute verification note (`AL`, `ME`, `MK`, `MD`).
- `.planning/STATE.md` — Locked v2.0 planning decisions and Phase 12 pre-plan notes.

### v2.0 Research Blueprints
- `.planning/research/SUMMARY.md` — Executive summary and Phase 2 (`COACH-V2`) deliverables.
- `.planning/research/FEATURES.md` — Pillar 2 deep dive (Table A: all 36 Vanilla+DLC countries; Table B: all 20 European ProMods territories; primary EU/national statute references).
- `.planning/research/PITFALLS.md` — Pitfalls 7 (Tempo-100 / seasonal policy & `fi.json` inversion), 8 (`limit`/`max_limit`/`uncommon`/UK `mph` & allowlist sync), and 9 (`CC BY-SA` / `ODbL` license taint prevention).

### Existing Source, Data & Test Files
- `data/laws/countries/*.json` — 36 Vanilla+DLC and 20 European ProMods statutory law files (notably `al`, `be`, `by`, `cy`, `cz`, `de`, `dk`, `ee`, `es`, `fi`, `gb`, `ge`, `gr`, `ie`, `lt`, `lv`, `md`, `me`, `mk`, `nl`, `ro`, `se`, `sk`, `ua`, `xk`).
- `data/laws/speed_audit_allowlist.json` — Clean-room statutory allowlist (`schema_version: 1`).
- `data/baselines/ets2_1.62_def/speed_limits.json` — ETS2 `1.62` baseline speed limits (incl. `slow_road`/`uncommon` and `train`/`tram` preservation reference).
- `src/ets2_realism/audit/osm_speeds.py`, `src/ets2_realism/audit/overpass.py`, `src/ets2_realism/audit/models.py`, `src/ets2_realism/audit/taint.py`
- `src/ets2_realism/package/metadata.py`, `src/ets2_realism/publish/changelog.py`, `src/ets2_realism/registry/models.py`, `src/ets2_realism/registry/loader.py`
- `docs/USER_GUIDE.md`, `README.md`
- `tests/test_registry_contracts.py`, `tests/test_audit_osm_speeds.py`, `tests/test_license_taint_gate.py`, `tests/test_docs_sync.py`, `tests/test_package_metadata.py`, `tests/test_publish_release.py`, `tests/test_validate_invariants.py`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/ets2_realism/registry/loader.py` — `load_law_registry()`, `validate_law_registry()`, and `serialize_registry_json_bytes()` handle strict Pydantic validation and deterministic UTF-8 no-BOM LF sorted JSON serialization for all `225` `data/laws/countries/*.json` files.
- `src/ets2_realism/audit/taint.py` (`scan_repo_and_artifacts_for_taint()`) & `src/ets2_realism/validate/invariants.py` (`FORBIDDEN_LICENSE_TAINT_PATTERNS`) — Enforce zero `openstreetmap`, `osm`, `ODbL`, `CC BY-SA`, or `westnordost` leakage across `data/laws/`, docs, and built packages.
- `src/ets2_realism/audit/osm_speeds.py` (`_extract_osm_country_speeds()`, `run_osm_speed_audit()`, `load_speed_audit_allowlist()`) — Already compares `car`/`truck`/`bus` against `westnordost` rules and splits findings via `SpeedAuditAllowlist` keyed by `(iso2, vehicle_class, lane_speed_class, field)`.
- `src/ets2_realism/audit/overpass.py` (`DEFAULT_TAGINFO_KEYS`, `fetch_overpass_speed_spot_checks()`, `fetch_taginfo_maxspeed_distributions()`) — Ready for `"maxspeed:coach"` extension with existing `httpx.MockTransport` unit test harnesses in `tests/test_audit_osm_speeds.py`.
- `tests/conftest.py` (`session_law_registry`, `session_core_editions`, `session_baselines`) — Pre-built session fixtures for fast offline invariant and synthesis verification.

### Established Patterns & Critical Seams Discovered During Scouting
- **Live Vanilla-36 `bus > car` Inversions Found Across All 225 Files:**
  - `limit`: `ES` (`bus.expressway 100 > car 90`), `LV` (`bus.motorway 100 > car 90`), `RO` (`bus.expressway 110 > car 90`).
  - `urban_limit`: `CZ` (`bus.motorway 130 > car 80`), `FI` (`bus.motorway 100 > car 80`), `GR` (`bus.motorway 100 > car 80`), `LV` (`bus.motorway 100 > car 90`), `SK` (`bus.motorway 100 > car 90`).
  - **Zero** `bus > car` violations exist in the other 169 non-EU countries, making global 225-country invariants in `tests/test_coach_speed_limits.py` immediately clean with zero false positives.
- **ProMods EU `motorway.urban_limit` Cross-Class Coupling:** In `ie.json`, `ua.json`, `by.json`, `ge.json`, `cy.json`, and `md.json`, **all three classes (`car`, `truck`, `bus`)** currently store `motorway.urban_limit = 50` (or `60`). Updating all three classes together to `motorway.urban_limit == motorway.limit` avoids creating new `bus > car` urban-motorway inversions.
- **Zero Pipeline Rewrites Needed:** `data/laws/countries/*.json` flows untouched through `registry/snapshot.py`, `package/synthesize.py`, `merge/policy.py`, `validate/invariants.py`, and `publish/changelog.py`; `_ets2_realism_data` wheel bundle count remains `240` files (`tests/test_wheel_packaging.py`).
- **AST Quarantine & Test Conventions:** `audit/` may only be imported by `src/ets2_realism/cli/audit_cmd.py` (enforced by `tests/test_cli_scaffold.py`). All tests are 100% function-based with strict `basedpyright` annotations and `httpx.MockTransport` / `monkeypatch` (zero `unittest.mock`).

### Integration Points
- `data/laws/countries/*.json` — Direct edits to audited Vanilla-36 and ProMods EU-20 statutory law files (serialized deterministically with `indent=2, sort_keys=True, ensure_ascii=False`, UTF-8 no-BOM LF).
- `data/laws/speed_audit_allowlist.json` — Clean-room `vehicle_class: "bus"` entries sorted deterministically.
- `src/ets2_realism/audit/{osm_speeds.py,overpass.py,models.py}` — `maxspeed:coach` probing across `westnordost`, Taginfo, and Overpass.
- `src/ets2_realism/package/metadata.py` & `src/ets2_realism/publish/changelog.py` — Updated `description.txt` renderers and conditional 1-line Coach changelog note.
- `docs/USER_GUIDE.md` & `README.md` — Dedicated Coach Speed-Limit Policy section and summary bullet.
- `tests/test_coach_speed_limits.py` (NEW) + updates to `tests/test_audit_osm_speeds.py`, `tests/test_docs_sync.py`, `tests/test_package_metadata.py`, `tests/test_publish_release.py`, `tests/test_registry_contracts.py` (as needed if existing pinned Vanilla `bus` expectations change).

</code_context>

<specifics>
## Specific Ideas

- Keep all `data/laws/countries/*.json` edits 100% deterministic UTF-8 no-BOM LF (`serialize_registry_json_bytes`) and verify `tests/test_wheel_packaging.py` stays green (`240` bundled files unchanged).
- Note that `tests/test_registry_contracts.py` or `tests/test_package_builder.py` / `tests/test_validate_invariants.py` may assert existing `bus` values (e.g., `GB` or `FI` or `CZ`); update any stale assertions cleanly in sync with the new verified statutory values.
- Ensure `data/laws/speed_audit_allowlist.json` contains **zero** OSM/ODbL/`westnordost` keywords — phrase every `statutory_rationale` strictly in terms of EU Directive `2002/85/EC`, national road-traffic statutes, Tempo-100 certification, UK `>12m` coach rules, and seasonal winter traffic acts.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within Phase 12 scope (non-European ProMods `ME`/`MA`/`TGS` Coach audit remains tracked in `.planning/REQUIREMENTS.md` as `COACH-V2X-01`).

</deferred>

---

*Phase: 12-real-world-summer-winter-coach-bus-speed-limits-audit*
*Context gathered: 2026-12-13*
