# Phase 15: Global 225/225 Coach (`bus`) Speed-Limit Audit - Research

**Researched:** 2026-12-26
**Domain:** Global Statutory M3 Class III Touring-Coach (`bus`) Traffic-Law Realism across `170` Non-European Territories (`55 + 170 = 225`), Clean-Room `CC BY 4.0` Law Registry & Allowlist Maintenance, ProMods Non-EU `motorway.urban_limit` Parity, and ETS2 `1.62+` Package Metadata/Doc Synchronization
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01 — Honor True National Statutory Ceilings Outside Europe (No Global `100 km/h` Cap):** EU Directive `2002/85/EC` (`100 km/h`) applies only to Europe; do NOT cap non-EU countries at `100 km/h` where national statutes permit higher touring-coach motorway speeds (e.g., `US` `70 mph` interstates, `IR` `110 km/h` daytime, `PK` NHMP `110 km/h`). When a federal or multi-tier country splits highway limits by province or select toll corridors, model the standard national/representative highway tier (e.g., `CA` `100 km/h` matching `ca.json` `car`, `KR` `100 km/h` standard expressway).
- **D-02 — Statutory Hardware Limiter Wins Globally:** Apply the same statutory-limiter-wins principle used for EU Directive `2002/85/EC` whenever a non-EU nation mandates a statutory physical speed limiter/governor on heavy touring coaches (e.g., `AU` ADR 65/00 `100 km/h`, `SG` LTA/SPF `60 km/h`, `HK` `70 km/h`, `KE`/`TZ`/`UG` EAC PSV `80 km/h`). For split/exempt regimes like India (`MoRTH S.O. 1522(E)` M3 `100 km/h` access-controlled expressway / `90 km/h` 4-lane highway vs `AIS-018` `80 km/h` governor), apply the statutory M3 coach highway ceiling unless the hardware governor explicitly caps M3 touring coaches lower.
- **D-03 — Sovereign-Code Parity for Overseas Departments & Strict Heavy-Vehicle Fallback for Sparse Codes:** Apply sovereign highway codes where legally binding (e.g., French *Code de la Route* in French DOMs `GP, MQ, GF, RE, YT`), apply autonomous local traffic ordinances in self-governing overseas territories (`BM, FK, KY, TC, VG, NC, PF, PM, AW, CW, SX, PR`), and fall back strictly to the national heavy-vehicle (`truck`) or uniform general island limit — never inventing an unverified `bus > truck` uplift — whenever a small-island or developing-nation statute has no separate touring-coach clause, documenting the fallback explicitly in `statutory_notes[]`.
- **D-04 — Freeze `car` and `truck` Limits Across All 170 Non-EU Files (Except `motorway.urban_limit` Parity):** Mirroring Phase 12 `D-07`, keep existing `car` and `truck` `limit` and non-motorway `urban_limit` values frozen across all `170` non-European files so Phase 15 introduces zero unintended `car`/`truck` regressions. Mutate `car`/`truck` **only** for the 3-class `motorway.urban_limit` parity fix in `D-05`. Also enforce `winter == summer` across all non-EU territories unless a primary national statute mandates a fixed calendar-based winter coach speed drop.
- **D-05 — Uniform 3-Class `motorway.urban_limit == motorway.limit` on All 20 Motorway-Bearing Non-EU ProMods Territories:** Mirroring Phase 12 `D-08` (`BY, CY, GE, IE, MD, UA`), align `motorway.urban_limit == motorway.limit` across all three classes (`car`, `truck`, `bus`) in both Summer and Winter on the **20** motorway-bearing non-EU ProMods territories (`AM, AZ, CN, DZ, EG, IL, IQ, JO, KG, KZ, LB, LY, MA, MN, SA, SY, TJ, TM, TN, UZ`) to eliminate ETS2 urban-motorway speed-camera fine traps while preserving `bus <= car`.
- **D-06 — Preserve No-Motorway `motorway.urban_limit == local_road.urban_limit` on `GL` & `PS` Only:** Within the 22 non-EU ProMods territories, treat **`GL`** (Greenland — zero motorways) and **`PS`** (Palestine — no dedicated national motorway network) as verified no-motorway territories, preserving `motorway.urban_limit == local_road.urban_limit` (`50`) across `car`, `truck`, and `bus`.
- **D-07 — Leave All 148 Non-ProMods Global Files' `car`/`truck` `motorway.urban_limit` Untouched:** All `148` non-ProMods global files already enforce `motorway.urban_limit == motorway.limit` across `car`, `truck`, and `bus`. Keep `car` and `truck` untouched on all `148` files, and whenever `bus.motorway.limit` changes during the audit, update `bus.motorway.urban_limit` in lockstep (`bus.motorway.urban_limit == bus.motorway.limit`).
- **D-08 — Exhaustive Read-Only Drift Sync for `data/laws/speed_audit_allowlist.json`:** Mirroring Phase 12 `D-12`, after auditing all `170` non-European files strictly from primary statutes, run read-only `ets2-realism audit osm-speeds` and populate `data/laws/speed_audit_allowlist.json` with clean-room primary-statute `vehicle_class: "bus"` rationales for **every** verified intentional non-EU divergence so monthly `.github/workflows/osm-speed-audit.yml` reports `0` false-positive `bus` alerts. Zero OSM/`ODbL`/`CC BY-SA`/`westnordost`/Wikipedia strings allowed; `ets2-realism audit taint` must pass with `0` violations.
- **D-09 — Regional 3-Dict Pin Architecture in `tests/test_coach_speed_limits.py` (`55 + 22 + 148 = 225`):** Keep `PINNED_EUROPEAN_BUS_SUMMER` (`55`) intact from Phase 12, and add `PINNED_PROMODS_NON_EU_BUS_SUMMER` (`22`) and `PINNED_GLOBAL_REST_BUS_SUMMER` (`148`) directly in `tests/test_coach_speed_limits.py` with programmatic disjointness and completeness assertions (`len(55 | 22 | 148) == 225 == set(laws.keys())`). Add explicit assertions verifying 3-class `motorway.urban_limit == motorway.limit` parity on all `20` motorway-bearing non-EU ProMods territories, `motorway.urban_limit == local_road.urban_limit` preservation on `GL` and `PS`, `motorway.urban_limit == motorway.limit` across all `148` global files, `mph <= 75` across all `19` (`4` EU + `15` non-EU) `mph` territories, and `winter == summer` across non-EU territories (unless statutorily overridden).
- **D-10 — Clean-Room Coach `statutory_notes[]` Across All 170 Audited Files & 225/225 Provenance Assertion:** Record a concise primary-statute / speed-limiter (or explicit heavy-vehicle/general fallback) rationale inside `statutory_notes[]` on every one of the `170` audited non-European `data/laws/countries/<iso2>.json` files, and assert non-empty `statutory_notes` + `0` `ETS2R-INV-LICENSE-TAINT` violations across all `225/225` files in `tests/test_coach_speed_limits.py`.
- **D-11 — Update `ProMods` & `Combo` `description.txt` Only (Keep `Core` Untouched):** In `src/ets2_realism/package/metadata.py`, update `render_promods_description_txt()` (covering all ProMods `EU + ME + MA + TGS` `motorway.urban_limit` alignment and non-EU statutory Coach limits) and `render_combo_description_txt()` (covering the `225/225` global statutory Coach audit and regional non-EU speed-limiter regimes). Leave `render_description_txt()` (`Core`) untouched so Vanilla+DLC Core canonical SHA-256 hashes incur zero unnecessary Workshop payload churn.
- **D-12 — Compact 6-Region Taxonomy in `docs/USER_GUIDE.md` §7 + `225/225` Bullet in `README.md`:**
  - Expand `docs/USER_GUIDE.md` §7 (`## 7. Coach (\`bus\`) Speed-Limit Policy`) to cover all `225/225` territories (`55` European + `170` non-European), keeping the existing EU Core Statutory Rules table and adding a compact **6-region non-EU speed-limiter summary table** (ProMods ME/MA/TGS, GCC/Iran, East/South/SE Asia, Americas/Caribbean, Sub-Saharan Africa, Oceania) plus concise notes on zero invented non-EU calendar winter drops and 20-country ProMods non-EU `motorway.urban_limit` parity (no duplicated 225-row lookup table).
  - Update the single `Coach (\`bus\`)` capability bullet in `README.md` to reflect full `225/225` global coverage while retaining all existing Phase 12 tokens.
  - Update `tests/test_docs_sync.py` (adjusting the §7 table-row cap cleanly if needed, e.g., `<= 20` vs `<= 15`, and asserting the new global `225`, non-EU limiter, and zero-invented-winter-drop tokens) plus `ProMods`/`Combo` description assertions where tested, keeping `0` taint violations.

### the agent's Discretion
- Regional wave/plan grouping during Phase 15 planning and execution (e.g., 4–5 focused plans: Wave 1 ProMods non-EU `22` territories, Wave 2 GCC/Asia `32`, Wave 3 Americas/Caribbean `48`, Wave 4 Africa/Oceania `68`, Wave 5 Allowlist + `225/225` Pins + Docs/Metadata — or similar clean batches).
- Exact statutory note phrasing and primary-statute URL/citation formatting inside `data/laws/countries/*.json` `sources[]` / `statutory_notes[]` and `data/laws/speed_audit_allowlist.json` `statutory_rationale` (subject to strict `CC BY 4.0` / zero taint rules and deterministic `serialize_registry_json_bytes` formatting).
- Exact wording of the updated `ProMods` / `Combo` `description.txt` highlights, `docs/USER_GUIDE.md` §7 regional table prose, and `README.md` bullet.

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within Phase 15 scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| COACH-05 | All 22 active non-European ProMods territories (`AM, AZ, GL` EU-fringe + 8 ProMods ME + 4 ProMods MA + 7 ProMods TGS) carry clean-room primary-statute Summer & Winter M3 Class III touring-coach (`bus`) speed limits, enforcing 3-class (`car`/`truck`/`bus`) `motorway.urban_limit` parity on motorway-bearing territories and preserving `motorway.urban_limit == local_road.urban_limit` on verified no-motorway territories (`GL`, verified microstates) | Complete 22-territory primary-statute verification matrix below: `5` statutory `bus` limit updates (`EG 100->90`, `KZ 90/90/90->90/100/110`, `MN 70/70/80->70/70/70`, `TN 80/90/90->80/90/100`, `UZ 80/80/80->90/90/90`), `20` 3-class `motorway.urban_limit == motorway.limit` fixes, `GL`/`PS` `50` preservation, and `22` Coach `statutory_notes[]` |
| COACH-06 | All 148 remaining non-European global territories (`7` GCC/IR/YE + `25` East/South/SE Asia + `34` North/Central America & Caribbean + `14` South America/Atlantic + `52` Sub-Saharan Africa/Western Sahara + `16` Oceania) carry clean-room primary-statute Summer & Winter M3 Class III touring-coach (`bus`) speed limits respecting regional non-EU speed-limiter regimes, `mph <= 75` bounds on all `15` non-EU `mph` territories, and zero unverified calendar-based winter drops | Complete 148-territory verified audit tables across all 6 regional groups: `10` statutory `bus` updates (`AR`, `DM`, `GF`, `GP`, `IN`, `MQ`, `PR`, `RE`, `VC`, `YT`) with `bus.motorway.urban_limit == bus.motorway.limit` lockstep (D-07), `car`/`truck` frozen (D-04), `15` `mph` territories strictly `<= 75`, zero non-EU winter drops, and `148` Coach `statutory_notes[]` |
| COACH-07 | `tests/test_coach_speed_limits.py` pins all `225/225` Summer & Winter `bus` tuples (`55` European + `170` Global = `225`, `bus <= car`, `winter <= summer`, `max_limit == limit`, `mph` bounds, 3-class `motorway.urban_limit` parity), `data/laws/speed_audit_allowlist.json` documents clean-room statutory rationales for intentional non-EU `bus` divergences, and `ets2-realism audit taint` passes with `0` violations | Exact 3-dict pin architecture (`55 + 22 + 148 = 225`) in `tests/test_coach_speed_limits.py`, identified hardcoded assertion updates in `tests/test_audit_osm_speeds.py:242-246` (`len == 33 / 44` & `"2026-12-13"` date pin) and `tests/test_license_taint_gate.py:267-292`, clean-room read-only drift sync procedure (D-08), and `ets2-realism audit taint` gate |
| COACH-08 | Project and Workshop documentation (`docs/USER_GUIDE.md` §7, `README.md`, and package metadata where applicable) documents the `225/225` global Coach statutory audit, regional non-EU speed-limiter regimes, and zero-invented-winter-drop policy, passing `tests/test_docs_sync.py` | Verified exact target sites in `docs/USER_GUIDE.md:416-444`, `README.md:27`, `src/ets2_realism/package/metadata.py:26-37,208-307` (updating ProMods & Combo only, leaving Core `render_description_txt()` untouched per D-11), `tests/test_docs_sync.py:456-515` (adjusting `<= 15` cap to `<= 20`), and `tests/test_package_icons_metadata.py:290-324` |
</phase_requirements>

## Summary

Phase 15 is a **pure data, allowlist, regression-test, and documentation/metadata phase** with **zero pipeline rewrites and zero new PyPI dependencies** (`uv.lock`, `RealismSnapshot` `schema_version: 1`, `package/synthesize.py`, `merge/policy.py`, `render_description_txt()` for Core, and `_ets2_realism_data`'s `240` bundled files all remain untouched) `[VERIFIED: src/ets2_realism/registry/models.py:1-188, tests/test_global_registry_expansion.py:766-783, tests/test_wheel_packaging.py:211]`. Direct inspection of all `225` committed files in `data/laws/countries/*.json` confirms that `AUDITED_EUROPEAN_ISO2S` contains **`55`** unique European territories (`36` Vanilla+DLC + `20` ProMods EU overlapping on `XK`), leaving **exactly `170`** unaudited non-European territories partitioned cleanly into **`22` ProMods Non-EU** (`AM, AZ, GL` + `8` PM ME + `4` PM MA + `7` PM TGS) and **`148` Global Rest** (`7` GCC/IR/YE + `25` East/South/SE Asia + `34` North/Central America & Caribbean + `14` South America/Atlantic + `52` Sub-Saharan Africa/Western Sahara + `16` Oceania) `[VERIFIED: tests/test_coach_speed_limits.py:25-90, data/laws/countries/*.json]`.

Empirical inspection of all `170` non-European JSON files also confirmed that **every single non-European file with `motorway.urban_limit != motorway.limit` is in the exact `22`-territory ProMods Non-EU set** (`20` motorway-bearing + `GL` + `PS`), while **all `148` remaining global files already enforce `motorway.urban_limit == motorway.limit`** across `car`, `truck`, and `bus` `[VERIFIED: data/laws/countries/*.json]`. Primary-statute research across national road codes, transport ministry portals, and regional speed-limiter frameworks surfaced **`15` concrete statutory `bus` speed-limit corrections** (`5` in ProMods Non-EU + `10` in Global Rest) plus **`20` 3-class `motorway.urban_limit` parity fixes** and **`170` clean-room Coach `statutory_notes[]` updates**:
- **5 ProMods Non-EU `bus` corrections:** `EG` (`mw 100->90` per *Traffic Law 66/1973 Executive Regs Art. 49/50*), `KZ` (`90/90/90 -> 90/100/110` per *Kazakhstan PDD §10.3* intercity bus), `MN` (`70/70/80 -> 70/70/70` per *Mongolian Road Traffic Rules* passenger-carrying bus), `TN` (`80/90/90 -> 80/90/100` per *Tunisia Code de la Route* / `transport.tn` `>10t` autocar), and `UZ` (`80/80/80 -> 90/90/90` per *Cabinet Resolution 172/2022* on `lex.uz` intercity bus) `[CITED: transport.tn, kodeksy-kz.com, lex.uz, traffic-institute.mn]`.
- **10 Global Rest `bus` corrections:** `IN` (`70/90/90 -> 60/90/100` per *MoRTH S.O. 1522(E)* M3), `AR` (`90/90/90 -> 90/90/100` per *Ley 24.449 Art. 51* autopista ómnibus), `PR` (`45/50/55 -> 35/45/55 mph` per *Ley 22-2000 Art. 5.02(f)* `-10 mph` below zone limit), French DOM sovereign parity under *Code de la Route Art. R413-10* on `GP`, `MQ`, `GF`, `RE` (`exp 100->90` matching `FR`) and `YT` (`70/80/80 -> 80/90/90`), and strict D-03 heavy-vehicle fallback removing unverified `bus > truck` uplifts on `DM` (`35->30 mph`) and `VC` (`30->25 mph`) `[CITED: pib.gov.in, derechoargentino.ar, justia.com, natinf.fr, dominica.gov.dm]`.

Direct codebase scouting also caught **two concrete test-sync traps** that must be updated alongside Phase 15 edits: (1) `tests/test_audit_osm_speeds.py:242-246` hardcodes `len(bus_entries) == 33`, `len(allowlist.entries) == 44`, and `all(entry.verified_date == "2026-12-13" for entry in bus_entries)` — it will fail as soon as non-EU `bus` allowlist entries are added unless updated in sync `[VERIFIED: tests/test_audit_osm_speeds.py:241-246]`; and (2) `tests/test_docs_sync.py:482` enforces `len(table_rows) <= 15` in `docs/USER_GUIDE.md` §7 (currently `7` rows; adding a 6-region non-EU table adds `8` rows = `15` exact, so raising the cap cleanly to `<= 20` per D-12 prevents brittle line-count failures) `[VERIFIED: tests/test_docs_sync.py:481-485]`. Zero other tests across `tests/test_registry_contracts.py`, `tests/test_global_registry_expansion.py`, `tests/test_promods_builder.py`, `tests/test_compose_local.py`, or `tests/test_package_builder.py` hardcode pre-audit non-EU `bus` numbers `[VERIFIED: tests/test_*.py]`.

**Primary recommendation:** Execute Phase 15 in **5 focused, sequential waves** — (1) `22` ProMods Non-EU territories (`COACH-05` + 20-country 3-class `motorway.urban_limit` parity + `GL`/`PS` preservation), (2) `32` GCC/IR/YE + East/South/SE Asia territories, (3) `48` North/Central America, Caribbean & South America/Atlantic territories, (4) `68` Sub-Saharan Africa/Western Sahara & Oceania territories, and (5) read-only `ets2-realism audit osm-speeds` clean-room `speed_audit_allowlist.json` sync + `225/225` 3-dict pins in `tests/test_coach_speed_limits.py` + `tests/test_audit_osm_speeds.py`/`test_license_taint_gate.py` sync + `metadata.py` (ProMods & Combo only), `docs/USER_GUIDE.md` §7, `README.md`, and `tests/test_docs_sync.py` / `tests/test_package_icons_metadata.py` updates.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Statutory Summer/Winter `bus` rules, `motorway.urban_limit` parity & clean-room Coach `statutory_notes[]` across all 225 territories | Canonical Data Registry (`data/laws/countries/*.json`) | Registry Loader/Validator (`src/ets2_realism/registry/loader.py`, `models.py`) | Single clean-room `CC BY 4.0` source of truth feeding Core, ProMods (`EU+ME+MA+TGS`), and global `compose-local` snapshots identically |
| Clean-room intentional divergence allowlist & read-only drift verification | Curated Allowlist (`data/laws/speed_audit_allowlist.json`) | Quarantined Audit CLI (`src/ets2_realism/audit/osm_speeds.py`, `taint.py`) | Keeps monthly `.github/workflows/osm-speed-audit.yml` at `0` false-positive `bus` alerts while enforcing `ETS2R-INV-LICENSE-TAINT` |
| ProMods & Combo Workshop/local `description.txt` copy (Core untouched) | Package Metadata (`src/ets2_realism/package/metadata.py`) | User Docs (`docs/USER_GUIDE.md` §7, `README.md`) | Deterministic UTF-8 no-BOM LF copy; leaving `render_description_txt()` untouched preserves zero Core Workshop SHA-256 churn (D-11) |
| `225/225` Coach regression pins, allowlist hygiene & doc-sync guards | Offline Pytest Suite (`tests/test_coach_speed_limits.py`, `test_audit_osm_speeds.py`, `test_license_taint_gate.py`, `test_docs_sync.py`, `test_package_icons_metadata.py`) | Registry & Wheel Packaging Suites (`tests/test_registry_contracts.py`, `test_global_registry_expansion.py`, `test_wheel_packaging.py`) | Fast offline verification (`pytest`, `ruff`, `basedpyright`, `audit taint`) guarding every invariant across all `225` territories |

## Standard Stack

Phase 15 adds **zero new PyPI dependencies** (`uv.lock` and `pyproject.toml` remain byte-identical) `[VERIFIED: 15-CONTEXT.md:20, pyproject.toml]`.

### Core (Existing Project Stack)
| Library / Tool | Version | Purpose | Why Standard |
|----------------|---------|---------|--------------|
| Python | `3.12.13` (`>=3.12`) | Runtime & deterministic registry serialization scripts | Verified local/CI baseline `[VERIFIED: local python --version]` |
| Pydantic | `>=2.14,<3` | Strict frozen DTOs (`CountryLawRecord`, `LaneSpeedOverride`, `SpeedAuditAllowlist`) | Enforces `strict=True, frozen=True, extra="forbid"` `[VERIFIED: src/ets2_realism/registry/models.py:26,75]` |
| `ets2_realism.registry.loader` | repo HEAD | `load_law_registry()`, `validate_law_registry()`, `serialize_registry_json_bytes()` | Guarantees UTF-8 no-BOM LF sorted JSON (`indent=2, sort_keys=True, ensure_ascii=False`) `[VERIFIED: tests/test_registry_contracts.py:189-191]` |
| `ets2_realism.audit` | repo HEAD | `run_osm_speed_audit()`, `load_speed_audit_allowlist()`, `scan_repo_and_artifacts_for_taint()` | Quarantined read-only drift advisor & `ETS2R-INV-LICENSE-TAINT` gate `[VERIFIED: src/ets2_realism/audit/taint.py:15-27]` |
| pytest / ruff / basedpyright | repo locked | Offline verification (`uv run --offline ...`) | Enforced by `.github/workflows/ci.yml` `[VERIFIED: .planning/config.json:45-46]` |

### Package Legitimacy Audit

No external packages are installed or upgraded in Phase 15 (`uv.lock` remains untouched). Package Legitimacy Gate is **N/A (0 packages installed)**.

## Complete 170-Territory Statutory Audit Matrix

### Baseline Telemetry & Partition Verification (`55 + 22 + 148 = 225`)

Verified directly by programmatic scan of `data/laws/countries/*.json` (`225` files) and `tests/test_coach_speed_limits.py:25-90` (`AUDITED_EUROPEAN_ISO2S` = `55`) `[VERIFIED: data/laws/countries/*.json, tests/test_coach_speed_limits.py:25-90]`:
- **Total non-European territories:** `170` (`225 - 55 = 170`).
- **Exact `motorway.urban_limit != motorway.limit` non-EU files:** `22` — 100% identical to `PROMODS_NON_EU_22_ISO2S` (`AM, AZ, CN, DZ, EG, GL, IL, IQ, JO, KG, KZ, LB, LY, MA, MN, PS, SA, SY, TJ, TM, TN, UZ`). All `148` remaining global files already satisfy `motorway.urban_limit == motorway.limit` across `car`, `truck`, and `bus`.
- **Exact `speed_unit == "mph"` non-EU territories (`15`):** `AG, BM, BS, DM, FK, GD, KN, KY, LC, LR, PR, TC, US, VC, VG` (plus `4` European `GB, GG, IM, JE` = `19` total). Zero `speed_unit` flips are permitted.
- **Seasonal winter rules (`winter == summer`):** `0/170` non-European jurisdictions mandate a statutory calendar-based winter speed-limit drop for touring coaches (snow-belt nations `CA, JP, KZ, KG, MN, CN, US` rely on dynamic VSL, winter tires/chains, or ad-hoc weather orders). Enforce `winter == summer` across all `170` territories (D-04).
- **Lane structure:** `170/170` use canonical 3-lane structure (`local_road`, `expressway`, `motorway`); zero `slow_road` outside `BG`/`RO`/`TR`; every `bus` lane maintains `max_limit == limit`.

---

### Wave 1 — 22 Active Non-European ProMods Territories (`COACH-05`)

All `20` motorway-bearing territories enforce **3-class (`car`, `truck`, `bus`) `motorway.urban_limit == motorway.limit` parity** in both Summer and Winter (D-05). **`GL`** and **`PS`** preserve `motorway.urban_limit == local_road.urban_limit` (`50`) across all 3 classes (D-06). **Bold** marks numeric `bus.limit` changes (`5` territories: `EG, KZ, MN, TN, UZ`).

| ISO2 | Slug | Pack | `car.mw.u` | `trk.mw.u` | Target `bus` (`loc(u) / exp(u) / mw(mwu)`) | Numeric `bus` Delta | Primary Statutory Basis & Limiter Policy | Confidence |
| --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| `AM` | `armenia` | PM EU | `60->110` | `60->90` | `90(60) / 90(60) / 90(90)` | `mw.u 60->90` | Armenia Road Traffic Rules Ch. VII: intercity buses `90 km/h` outside settlements & on motorways `[CITED: driveme.am]` | HIGH |
| `AZ` | `azerbaijan` | PM EU | `60->110` | `60->90` | `90(60) / 90(60) / 90(90)` | `mw.u 60->90` | Azerbaijan Law on Road Traffic Art. 50: intercity buses `90 km/h` outside built-up areas & motorways `[CITED: dyp.gov.az]` | HIGH |
| `GL` | `greenland` | PM EU | `50` *(keep)* | `50` *(keep)* | `80(50) / 80(50) / 80(50)` | None (D-06 preserved) | *Færdselslov for Grønland* (LBK 995/2009): uniform general limits, zero motorways (`mw.u == 50` preserved) `[CITED: retsinformation.dk]` | HIGH |
| `EG` | `egypt` | PM ME | `60->120` | `60->80` | **`80(60) / 90(60) / 90(90)`** | **`mw 100->90`**, `mw.u 60->90` | Egypt Traffic Law No. 66/1973 Executive Regs Art. 49/50: buses `80` inter-governorate, `90` desert highways/motorways `[CITED: egypt.gov.eg]` | HIGH |
| `IL` | `israel` | PM ME | `50->110` | `50->80` | `80(50) / 90(50) / 100(100)` | `mw.u 50->100` | Israel Traffic Regulations Reg. 54: buses `50` urban, `80` non-urban, `90` divided, `100` motorway (*derekh mehira*) `[CITED: gov.il]` | HIGH |
| `IQ` | `iraq` | PM ME | `60->120` | `60->80` | `80(60) / 90(60) / 100(100)` | `mw.u 60->100` | Iraq Traffic Law No. 8 of 2019: intercity passenger coaches `60` urban, `80` rural, `90` expressway, `100` motorway `[ASSUMED]` | MEDIUM |
| `JO` | `jordan` | PM ME | `60->110` | `60->80` | `80(60) / 90(60) / 100(100)` | `mw.u 60->100` | Jordan Traffic Law: large passenger coaches `60` urban, `80` rural, `90` divided highway, `100` desert motorway `[CITED: psd.gov.jo]` | MEDIUM |
| `LB` | `lebanon` | PM ME | `50->100` | `50->80` | `70(50) / 80(50) / 80(80)` | `mw.u 50->80` | Lebanon Traffic Law No. 243/2012: heavy passenger buses `50` urban, `70` rural, `80` major highways/motorways `[CITED: isf.gov.lb]` | MEDIUM |
| `PS` | `westbank` | PM ME | `50` *(keep)* | `50` *(keep)* | `80(50) / 80(50) / 80(50)` | None (D-06 preserved) | Palestinian Traffic Law No. 5/2000: `50` urban, `80` interurban coaches; no national motorway network (`mw.u == 50` preserved) `[CITED: mot.gov.ps]` | HIGH |
| `SA` | `saudia` | PM ME | `80->140` | `60->80` | `100(60) / 100(60) / 100(100)` | `mw.u 60->100` | Saudi Traffic Law & Transport General Authority (TGA): intercity coaches `100 km/h` highway ceiling (`60` urban) `[CITED: moi.gov.sa, arabnews.com]` | HIGH |
| `SY` | `syria` | PM ME | `50->110` | `50->80` | `80(50) / 90(50) / 90(90)` | `mw.u 50->90` | Syria Traffic Law No. 31/2004 (Decree 11/2008): intercity passenger coaches `50` urban, `80` rural, `90` highway/motorway `[ASSUMED]` | MEDIUM |
| `DZ` | `algeria` | PM MA | `50->120` | `50->80` | `80(50) / 80(50) / 100(100)` | `mw.u 50->100` | Algeria Code de la Route (Law 01-14 & ministerial speed decree): `>9`-seat passenger coaches `80` non-motorway, `100` autoroute `[CITED: mtpt.gov.dz, tsa-algerie.com]` | HIGH |
| `LY` | `libya` | PM MA | `50->130` | `50->80` | `80(50) / 90(50) / 100(100)` | `mw.u 50->100` | Libya Traffic Law No. 11/1984: intercity buses `50` urban, `80` rural, `90` expressway, `100` motorway `[ASSUMED]` | MEDIUM |
| `MA` | `morocco` | PM MA | `60->120` | `60->90` | `80(60) / 90(60) / 100(100)` | `mw.u 60->100` | Morocco Code de la Route (Law 52-05 & Decree 2-10-420): `autocar >3.5t` `60` urban, `80/90` rural/divided, `100` autoroute `[CITED: narsa.ma]` | HIGH |
| `TN` | `tunisia` | PM MA | `50->110` | `50->80` | **`80(50) / 90(50) / 100(100)`** | **`mw 90->100`**, `mw.u 50->100` | Tunisia Code de la Route (`transport.tn` motorway speed decree): `autocars >10t` `100 km/h` on autoroutes (`80/90` rural/expressway) `[CITED: transport.tn]` | HIGH |
| `CN` | `china` | PM TGS | `50->120` | `50->100` | `80(50) / 90(50) / 100(100)` | `mw.u 50->100` | PRC Regulations on the Implementation of the Road Traffic Safety Law Art. 78: large passenger buses max `100 km/h` expressway/motorway `[CITED: mps.gov.cn]` | HIGH |
| `KG` | `kyrgyzstan` | PM TGS | `60->110` | `60->90` | `90(60) / 90(60) / 90(90)` | `mw.u 60->90` | Kyrgyzstan Traffic Rules (PDD §10.3): intercity buses `90 km/h` outside populated areas & motorways (`60` urban) `[CITED: cbd.minjust.gov.kg]` | HIGH |
| `KZ` | `kazakhstan` | PM TGS | `60->140` | `60->90` | **`90(60) / 100(60) / 110(110)`** | **`exp 90->100, mw 90->110`**, `mw.u 60->110` | Kazakhstan Traffic Rules (PDD §10.3): intercity buses `90` ordinary rural, `100` divided highway, `110` motorway (honors D-01) `[CITED: adilet.zan.kz, kodeksy-kz.com]` | HIGH |
| `MN` | `mongolia` | PM TGS | `60->100` | `60->80` | **`70(60) / 70(60) / 70(70)`** | **`mw 80->70`**, `mw.u 60->70` | Mongolian Road Traffic Rules (Decree 239/2018): passenger-carrying buses `70 km/h` outside built-up areas & motorways (`80` empty/trucks only) `[CITED: legalinfo.mn, traffic-institute.mn]` | HIGH |
| `TJ` | `tajikistan` | PM TGS | `60->110` | `60->90` | `90(60) / 90(60) / 90(90)` | `mw.u 60->90` | Tajikistan Traffic Rules (PDD §10.3): intercity buses `90 km/h` outside populated areas & motorways (`60` urban) `[ASSUMED]` | MEDIUM |
| `TM` | `turkmenistan` | PM TGS | `60->110` | `60->90` | `90(60) / 90(60) / 90(90)` | `mw.u 60->90` | Turkmenistan Traffic Rules (PDD): intercity buses `90 km/h` outside populated areas & motorways (`60` urban) `[ASSUMED]` | MEDIUM |
| `UZ` | `uzbekistan` | PM TGS | `60->100` | `60->80` | **`90(60) / 90(60) / 90(90)`** | **`80/80/80->90/90/90`**, `mw.u 60->90` | Uzbekistan Traffic Rules (Cabinet Resolution No. 172/2022): intercity buses `90 km/h` outside built-up areas (`80` other buses/trucks) `[CITED: lex.uz]` | HIGH |

---

### Wave 2 — 7 GCC/IR/YE + 25 East/South/SE Asia Territories (`32` Files, `COACH-06`)

All `32` files keep `car` and `truck` untouched (D-04) and enforce `bus.motorway.urban_limit == bus.motorway.limit` in lockstep (D-07). **Bold** marks the `1` numeric `bus` update (`IN`).

#### Group 5: GCC, Iran & Yemen (`7` Territories)
| ISO2 | Target `bus` (`loc(u) / exp(u) / mw(mwu)`) | Delta | Statutory Basis / Limiter Regime |
| --- | --- | --- | --- |
| `AE` | `80(60) / 100(60) / 100(100)` | Notes | UAE Federal Traffic Law & GSO speed-limiter mandate: touring/highway buses governed at `100 km/h` (`80` school buses) `[CITED: u.ae]` |
| `BH` | `80(60) / 80(60) / 80(80)` | Notes | Bahrain Traffic Law (Law No. 23/2014): heavy passenger buses capped at `80 km/h` across highways `[CITED: traffic.gov.bh]` |
| `IR` | `95(60) / 100(60) / 110(110)` | Notes | Iran Driving Regulations Art. 126: daytime intercity buses `95` rural, `100` multi-lane highway, `110` freeway (honors D-01) `[CITED: takdriving.ir, khalafi.ir]` |
| `KW` | `80(60) / 80(60) / 80(80)` | Notes | Kuwait Traffic Law (Decree-Law 67/1976): heavy vehicles & buses capped at `80 km/h` on highways (D-03 heavy-vehicle parity) `[ASSUMED]` |
| `OM` | `80(60) / 100(60) / 100(100)` | Notes | Royal Oman Police Traffic Law: dual-signed `120/100` highway ceiling (`100 km/h` heavy buses with mandatory speed limiter) `[CITED: omandrivingtheorytest.com]` |
| `QA` | `80(60) / 80(60) / 80(80)` | Notes | Qatar Traffic Law No. 19/2007: heavy vehicles & coaches capped at `80 km/h` (D-03 heavy-vehicle parity) `[ASSUMED]` |
| `YE` | `70(50) / 80(50) / 80(80)` | Notes | Yemen Traffic Law No. 46/1991: strict heavy-vehicle fallback `70/80/80` (D-03) `[ASSUMED]` |

#### Group 6: East, South & Southeast Asia (`25` Territories)
| ISO2 | Target `bus` (`loc(u) / exp(u) / mw(mwu)`) | Delta | Statutory Basis / Limiter Regime |
| --- | --- | --- | --- |
| `AF` | `70(50) / 70(50) / 70(70)` | Notes | Afghanistan Road Traffic Law: strict heavy-vehicle fallback `70/70/70` (D-03) `[ASSUMED]` |
| `BD` | `80(40) / 80(40) / 80(80)` | Notes | Bangladesh Road Transport Act 2018 / BRTA Speed Limit Guidelines 2024: intercity buses `80 km/h` national highways (`40` urban) `[CITED: brta.gov.bd]` |
| `BN` | `65(50) / 80(50) / 80(80)` | Notes | Brunei Road Traffic Act (Cap. 68): heavy commercial/passenger vehicles `65/80/80` (D-03 heavy-vehicle parity) `[CITED: jpd.gov.bn]` |
| `BT` | `40(30) / 50(30) / 50(50)` | Notes | Bhutan Road Safety and Transport Regulations: mountain highway heavy-vehicle cap `40/50/50` (D-03) `[CITED: rsta.gov.bt]` |
| `HK` | `70(50) / 70(50) / 70(70)` | Notes | Hong Kong Road Traffic Ordinance (Cap. 374 s.40(5)): statutory `70 km/h` ceiling for all buses (D-02) `[CITED: td.gov.hk, info.gov.hk]` |
| `ID` | `60(50) / 80(50) / 80(80)` | Notes | Indonesia PP No. 79/2013 & Permenhub: heavy vehicles & buses `60` interurban, `80` toll roads/expressways (D-03 heavy-vehicle parity) `[ASSUMED]` |
| `IN` | **`60(50) / 90(50) / 100(100)`** | **`loc 70->60, mw 90->100, mw.u 90->100`** | India MoRTH Notification S.O. 1522(E) (Motor Vehicles Act 1988 s.112): M3 category buses `60` other roads, `90` 4-lane divided highway, `100` access-controlled expressway (`50` urban `<= car 50` per D-02/D-04) `[CITED: pib.gov.in]` |
| `JP` | `60(40) / 80(40) / 100(100)` | Notes | Japan Road Traffic Act Enforcement Order: large passenger buses `100 km/h` national expressways (vs `90` heavy trucks since Apr 2024) `[CITED: menkyopass.com]` |
| `KH` | `70(40) / 80(40) / 100(100)` | Notes | Cambodia Land Traffic Law & expressway decree: large passenger coaches `70` rural, `80` divided, `100` expressway (`40` urban) `[ASSUMED]` |
| `KP` | `60(50) / 70(50) / 80(80)` | Notes | DPRK Road Traffic Law: strict heavy-vehicle fallback `60/70/80` (D-03) `[ASSUMED]` |
| `KR` | `80(50) / 90(50) / 100(100)` | Notes | South Korea Road Traffic Act Enforcement Rule Art. 19 & MOLIT Art. 54 (`110 km/h` bus limiter): standard expressway `100 km/h` (D-01) `[CITED: koreatimes.co.kr]` |
| `LA` | `70(40) / 80(40) / 100(100)` | Notes | Laos Law on Land Traffic & Vientiane–Vang Vieng Expressway rules: coaches `70/80/100` (`40` urban) `[ASSUMED]` |
| `LK` | `60(50) / 60(50) / 80(80)` | Notes | Sri Lanka Motor Traffic Act (Speed Limit Regs): heavy vehicles & buses `60` non-urban, `80` expressways (D-03) `[ASSUMED]` |
| `MM` | `60(50) / 80(50) / 90(90)` | Notes | Myanmar Motor Vehicles Law & Yangon–Mandalay Expressway rules: express buses `90 km/h` expressway, `60/80` highway `[ASSUMED]` |
| `MO` | `60(50) / 60(50) / 60(60)` | Notes | Macao Road Traffic Law (Law No. 3/2007): heavy vehicles & buses capped at `60 km/h` (D-03) `[ASSUMED]` |
| `MV` | `40(30) / 50(30) / 50(50)` | Notes | Maldives Land Transport Act: island heavy-vehicle fallback `40/50/50` (D-03) `[ASSUMED]` |
| `MY` | `80(60) / 90(60) / 90(90)` | Notes | Malaysia JPJ mandatory UN R89 Speed Limitation Device (SLD): express & tour buses capped at `90 km/h` (D-02) `[CITED: jpjsld.my]` |
| `NP` | `50(40) / 50(40) / 50(50)` | Notes | Nepal Motor Vehicles and Transport Management Act: heavy vehicles & buses capped at `50 km/h` (D-03) `[ASSUMED]` |
| `PH` | `50(40) / 60(40) / 80(80)` | Notes | Philippines RA 4136 s.35 & JMC 2018-001: buses & heavy trucks `50` rural, `60` highway, `80` expressways (D-03) `[CITED: lawphil.net]` |
| `PK` | `90(50) / 100(50) / 110(110)` | Notes | Pakistan NHMP Motorway rules: PSV coaches `110 km/h` motorways, `100` expressways, `90` rural (honors D-01) `[CITED: idrive.pk]` |
| `SG` | `60(50) / 60(50) / 60(60)` | Notes | Singapore Road Traffic Act / LTA & SPF mandatory bus speed limiter: strict `60 km/h` vehicle ceiling (D-02) `[CITED: police.gov.sg, agc.gov.sg]` |
| `TH` | `80(60) / 90(60) / 90(90)` | Notes | Thailand Ministerial Regulation B.E. 2564 (2021): buses `>15` seats `80` rural, `90` divided highways/motorways (`60` urban) `[CITED: nationthailand.com]` |
| `TL` | `50(40) / 60(40) / 60(60)` | Notes | Timor-Leste Road Code (Decree-Law 6/2003): heavy-vehicle fallback `50/60/60` (D-03) `[ASSUMED]` |
| `TW` | `60(50) / 80(50) / 100(100)` | Notes | Taiwan MOTC Freeway Bureau / Road Traffic Security Rules: large buses `100 km/h` national freeways, `80` expressways, `60` rural `[CITED: freeway.gov.tw]` |
| `VN` | `70(50) / 80(50) / 100(100)` | Notes | Vietnam Circular 38/2024/TT-BGTVT (eff. 2025-01-01): coaches `>28` seats `70` two-way, `80` dual carriageway, `100` expressway `[CITED: thuvienphapluat.vn]` |

---

### Wave 3 — 34 North/Central America & Caribbean + 14 South America/Atlantic Territories (`48` Files, `COACH-06`)

All `48` files keep `car` and `truck` untouched (D-04), preserve all `14` `mph` `speed_unit` assignments (`13` NAM/Car + `FK`) with `mph <= 75`, and enforce `bus.motorway.urban_limit == bus.motorway.limit` in lockstep (D-07). **Bold** marks the `7` numeric `bus` updates (`AR, DM, GF, GP, MQ, PR, VC`).

#### Group 7: North America, Central America & Caribbean (`34` Territories, `13` `mph`)
| ISO2 | Unit | Target `bus` (`loc(u) / exp(u) / mw(mwu)`) | Delta | Statutory Basis / Limiter Regime |
| --- | --- | --- | --- | --- |
| `AG` | `mph` | `35(20) / 35(20) / 35(35)` | Notes | Antigua & Barbuda Vehicles and Road Traffic Act: heavy-vehicle fallback `35 mph` (D-03) `[CITED: laws.gov.ag]` |
| `AW` | `kmh` | `60(40) / 60(40) / 60(60)` | Notes | Aruba autonomous traffic ordinance (*Landsverordening wegverkeer*): heavy-vehicle cap `60 km/h` (D-03) `[CITED: government.aw]` |
| `BB` | `kmh` | `60(60) / 60(60) / 60(60)` | Notes | Barbados Road Traffic Act (Cap. 295): heavy vehicles & buses `60 km/h` island cap (D-03) `[CITED: gov.bb]` |
| `BM` | `mph` | `22(22) / 22(22) / 22(22)` | Notes | Bermuda Motor Car Act 1951 (autonomous): uniform island limit `35 km/h` (`22 mph`) across all classes (D-03) `[CITED: gov.bm]` |
| `BS` | `mph` | `40(25) / 40(25) / 40(40)` | Notes | Bahamas Road Traffic Act (Ch. 220): heavy-vehicle fallback `40 mph` (D-03) `[CITED: bahamas.gov.bs]` |
| `BZ` | `kmh` | `80(40) / 80(40) / 80(80)` | Notes | Belize Motor Vehicles and Road Traffic Act: passenger buses `80 km/h` (`50 mph` signed in km/h registry) `[CITED: gob.bz]` |
| `CA` | `kmh` | `80(50) / 100(50) / 100(100)` | Notes | Canada provincial highway codes (representative national tier `100 km/h`, matching `ca.json` `car` per D-01) `[CITED: tc.canada.ca]` |
| `CR` | `kmh` | `60(40) / 80(40) / 80(80)` | Notes | Costa Rica *Ley de Tránsito 9078*: heavy vehicles & buses `60/80/80` (D-03 heavy-vehicle parity) `[ASSUMED]` |
| `CU` | `kmh` | `80(50) / 80(50) / 90(90)` | Notes | Cuba *Ley 109 Código de Seguridad Vial*: intercity buses `80` highway, `90` autopista (`50` urban) `[ASSUMED]` |
| `CW` | `kmh` | `60(40) / 60(40) / 60(60)` | Notes | Curaçao autonomous *Wegenverkeersverordening*: heavy-vehicle cap `60 km/h` (D-03) `[ASSUMED]` |
| `DM` | `mph` | **`30(20) / 30(20) / 30(30)`** | **`35->30`, `mw.u 35->30`** | Dominica *Vehicles and Road Traffic Act* (Cap. 46:50): no distinct `bus > truck` statutory uplift; strict D-03 heavy-vehicle fallback `30 mph` `[CITED: dominica.gov.dm]` |
| `DO` | `kmh` | `70(40) / 80(40) / 80(80)` | Notes | Dominican Republic *Ley 63-17* (INTRANT): heavy passenger/cargo vehicles `70/80/80` (D-03) `[ASSUMED]` |
| `GD` | `mph` | `30(20) / 30(20) / 30(30)` | Notes | Grenada Road Traffic Act: strict heavy-vehicle fallback `30 mph` (D-03) `[ASSUMED]` |
| `GP` | `kmh` | **`80(50) / 90(50) / 100(100)`** | **`exp 100->90`** | Guadeloupe (French DOM, D-03): French *Code de la Route Art. R413-10* M3 `>10t` belted coach `80/90/100` (sovereign parity with `FR`) `[CITED: natinf.fr, securite-routiere.gouv.fr]` |
| `GT` | `kmh` | `70(60) / 80(60) / 80(80)` | Notes | Guatemala *Ley de Tránsito* (Decreto 132-96): heavy vehicles & buses `70/80/80` (D-03) `[ASSUMED]` |
| `HN` | `kmh` | `70(50) / 70(50) / 80(80)` | Notes | Honduras *Ley de Tránsito* (Decreto 205-2005): passenger coaches `70` rural/highway, `80` divided highway `[ASSUMED]` |
| `HT` | `kmh` | `60(50) / 60(50) / 60(60)` | Notes | Haiti Traffic Code: strict heavy-vehicle fallback `60/60/60` (D-03) `[ASSUMED]` |
| `JM` | `kmh` | `65(50) / 65(50) / 80(80)` | Notes | Jamaica Road Traffic Act 2018: heavy vehicles & buses `65` open road, `80` toll highway (D-03) `[ASSUMED]` |
| `KN` | `mph` | `30(20) / 30(20) / 30(30)` | Notes | St. Kitts & Nevis Vehicles and Road Traffic Act: heavy-vehicle fallback `30 mph` (D-03) `[ASSUMED]` |
| `KY` | `mph` | `35(25) / 40(25) / 40(40)` | Notes | Cayman Islands autonomous Traffic Act: heavy-vehicle fallback `35/40/40 mph` (D-03) `[ASSUMED]` |
| `LC` | `mph` | `35(25) / 35(25) / 35(35)` | Notes | Saint Lucia Motor Vehicles and Road Traffic Act: heavy-vehicle fallback `35 mph` (D-03) `[ASSUMED]` |
| `MQ` | `kmh` | **`80(50) / 90(50) / 100(100)`** | **`exp 100->90`** | Martinique (French DOM, D-03): French *Code de la Route Art. R413-10* M3 `>10t` belted coach `80/90/100` (sovereign parity with `FR`) `[CITED: natinf.fr, securite-routiere.gouv.fr]` |
| `MX` | `kmh` | `90(50) / 95(50) / 95(95)` | Notes | Mexico *Reglamento de Tránsito en Carreteras Federales Art. 134*: `autobuses` `95 km/h` daytime federal highways/autopistas (vs `80` trucks) `[CITED: justia.com]` |
| `NI` | `kmh` | `70(45) / 80(45) / 80(80)` | Notes | Nicaragua *Ley 431*: heavy vehicles & buses `70/80/80` (D-03) `[ASSUMED]` |
| `PA` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Panama *Reglamento de Tránsito* (Decreto Ejecutivo 640/2006): intercity buses `80 km/h` highways `[ASSUMED]` |
| `PM` | `kmh` | `70(50) / 70(50) / 70(70)` | Notes | Saint-Pierre & Miquelon autonomous local traffic rules (no motorways): heavy-vehicle fallback `70 km/h` (D-03) `[ASSUMED]` |
| `PR` | `mph` | **`35(25) / 45(25) / 55(55)`** | **`loc 45->35, exp 50->45`** | Puerto Rico *Ley 22-2000 Art. 5.02(f)*: heavy vehicles & public/private buses `10 mph` below zone limit (`45/55/65 -> 35/45/55 mph`, urban `25`) `[CITED: justia.com]` |
| `SV` | `kmh` | `70(50) / 70(50) / 70(70)` | Notes | El Salvador *Reglamento General de Tránsito*: heavy vehicles & buses `70 km/h` (D-03) `[ASSUMED]` |
| `SX` | `kmh` | `50(40) / 50(40) / 50(50)` | Notes | Sint Maarten autonomous *Wegenverkeersverordening*: heavy-vehicle cap `50 km/h` (D-03) `[ASSUMED]` |
| `TC` | `mph` | `30(20) / 30(20) / 30(30)` | Notes | Turks & Caicos autonomous Road Traffic Ordinance: heavy-vehicle fallback `30 mph` (D-03) `[ASSUMED]` |
| `TT` | `kmh` | `65(50) / 65(50) / 65(65)` | Notes | Trinidad & Tobago Motor Vehicles and Road Traffic Act: heavy vehicles & omnibuses `65 km/h` (D-03) `[ASSUMED]` |
| `US` | `mph` | `55(35) / 65(35) / 70(70)` | Notes | United States (no federal FMCSA speed limiter): representative state interstate motorcoach ceiling `70 mph` (`<= 75 mph`, D-01) `[CITED: fmcsa.dot.gov]` |
| `VC` | `mph` | **`25(20) / 25(20) / 25(25)`** | **`30->25`, `mw.u 30->25`** | St. Vincent & Grenadines *Motor Vehicles and Road Traffic Act*: no distinct `bus > truck` statutory uplift; strict D-03 heavy-vehicle fallback `25 mph` `[CITED: searchlight.vc]` |
| `VG` | `mph` | `30(20) / 30(20) / 30(30)` | Notes | British Virgin Islands autonomous Road Traffic Act: heavy-vehicle fallback `30 mph` (D-03) `[ASSUMED]` |

#### Group 8: South America & South Atlantic (`14` Territories, `1` `mph` `FK`)
| ISO2 | Unit | Target `bus` (`loc(u) / exp(u) / mw(mwu)`) | Delta | Statutory Basis / Limiter Regime |
| --- | --- | --- | --- | --- |
| `AR` | `kmh` | **`90(60) / 90(60) / 100(100)`** | **`mw 90->100`, `mw.u 90->100`** | Argentina *Ley Nacional de Tránsito 24.449 Art. 51*: `ómnibus` `90 km/h` rural & semiautopistas, `100 km/h` autopistas `[CITED: derechoargentino.ar]` |
| `BO` | `kmh` | `70(40) / 70(40) / 70(70)` | Notes | Bolivia *Código de Tránsito*: heavy vehicles & interdepartmental buses `70 km/h` (D-03) `[CITED: oopp.gob.bo]` |
| `BR` | `kmh` | `90(60) / 90(60) / 90(90)` | Notes | Brazil *Código de Trânsito Brasileiro (CTB) Art. 61 §1º II*: `ônibus` & heavy vehicles `90 km/h` single & dual highways `[CITED: gov.br]` |
| `CL` | `kmh` | `100(50) / 100(50) / 100(100)` | Notes | Chile *Ley 18.290 de Tránsito*: `buses interurbanos` `100 km/h` rural roads & motorways (vs `90` trucks) `[CITED: bcn.cl]` |
| `CO` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Colombia *Ley 2251 de 2022* (amending CNT Art. 107): public commercial/heavy transport capped at `80 km/h` `[CITED: funcionpublica.gov.co]` |
| `EC` | `kmh` | `70(40) / 90(40) / 90(90)` | Notes | Ecuador *LOTTTSV Reglamento General*: public passenger buses `40` urban, `70` perimetral, `90` highways (vs `70` trucks) `[CITED: mit.gob.ec]` |
| `FK` | `mph` | `40(25) / 40(25) / 40(40)` | Notes | Falkland Islands autonomous Road Traffic Ordinance: uniform `25` Stanley / `40 mph` open-road cap (D-03) `[ASSUMED]` |
| `GF` | `kmh` | **`80(50) / 90(50) / 100(100)`** | **`exp 100->90`** | French Guiana (French DOM, D-03): French *Code de la Route Art. R413-10* M3 `>10t` belted coach `80/90/100` (sovereign parity with `FR`) `[CITED: natinf.fr, securite-routiere.gouv.fr]` |
| `GY` | `kmh` | `65(50) / 80(50) / 80(80)` | Notes | Guyana Motor Vehicles and Road Traffic Act: heavy-vehicle fallback `65/80/80` (D-03) `[ASSUMED]` |
| `PE` | `kmh` | `80(50) / 90(50) / 90(90)` | Notes | Peru *TUO RNT (DS 016-2009-MTC) Art. 162* & SUTRAN GPS control: public passenger buses `90 km/h` highways (`80` rural) `[CITED: gob.pe]` |
| `PY` | `kmh` | `90(50) / 90(50) / 90(90)` | Notes | Paraguay *Ley 5016/2014 de Tránsito y Seguridad Vial*: intercity buses `90 km/h` national routes `[ASSUMED]` |
| `SR` | `kmh` | `60(40) / 60(40) / 60(60)` | Notes | Suriname *Rijbesluit*: heavy vehicles & buses `60 km/h` (D-03) `[ASSUMED]` |
| `UY` | `kmh` | `90(45) / 90(45) / 90(90)` | Notes | Uruguay *Reglamento Nacional de Circulación Vial (Decreto 118/984)*: licensed intercity `ómnibus` `90 km/h` (vs `80` trucks) `[CITED: impo.com.uy]` |
| `VE` | `kmh` | `70(40) / 70(40) / 80(80)` | Notes | Venezuela *Ley de Transporte Terrestre*: intercity buses `70` highways, `80` autopistas (`40` urban) `[ASSUMED]` |

---

### Wave 4 — 52 Sub-Saharan Africa & Western Sahara + 16 Oceania Territories (`68` Files, `COACH-06`)

All `68` files keep `car` and `truck` untouched (D-04), preserve `LR` `speed_unit: "mph"` (`<= 75`), and enforce `bus.motorway.urban_limit == bus.motorway.limit` in lockstep (D-07). **Bold** marks the `2` numeric `bus` updates (`RE, YT` — French DOM sovereign parity per D-03).

#### Group 9: Sub-Saharan Africa & Western Sahara (`52` Territories, `1` `mph` `LR`)
| ISO2 | Unit | Target `bus` (`loc(u) / exp(u) / mw(mwu)`) | Delta | Statutory Basis / Limiter Regime |
| --- | --- | --- | --- | --- |
| `AO` | `kmh` | `80(50) / 90(50) / 100(100)` | Notes | Angola *Código de Estrada*: heavy passenger coaches `50` urban, `80` rural, `90` expressway, `100` motorway `[CITED: mintrans.gov.ao]` |
| `BF` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Burkina Faso *Code de la Route* (UEMOA): intercity coaches `80 km/h` outside urban areas `[CITED: transports.gov.bf]` |
| `BI` | `kmh` | `60(50) / 60(50) / 60(60)` | Notes | Burundi Road Traffic Code: EAC heavy-vehicle fallback `60 km/h` (D-03) `[CITED: presidence.gov.bi]` |
| `BJ` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Benin *Code de la Route* (UEMOA): passenger coaches `80 km/h` non-urban `[CITED: gouv.bj]` |
| `BW` | `kmh` | `100(60) / 100(60) / 100(100)` | Notes | Botswana Road Traffic Act (SADC-aligned): heavy passenger buses `100 km/h` open road (vs `80` trucks) `[CITED: gov.bw]` |
| `CD` | `kmh` | `70(50) / 80(50) / 80(80)` | Notes | DR Congo *Code de la Route*: passenger coaches `50` urban, `70/80` interurban `[CITED: primature.gouv.cd]` |
| `CF` | `kmh` | `70(50) / 70(50) / 70(70)` | Notes | Central African Republic *Code de la Route* (CEMAC): heavy-vehicle fallback `70 km/h` (D-03) `[ASSUMED]` |
| `CG` | `kmh` | `80(50) / 90(50) / 90(90)` | Notes | Republic of the Congo *Code de la Route* (CEMAC): intercity coaches `80/90/90` `[CITED: gouv.cg]` |
| `CI` | `kmh` | `80(50) / 90(50) / 90(90)` | Notes | Côte d'Ivoire *Code de la Route*: intercity coaches `80` rural, `90` autoroute/expressway `[ASSUMED]` |
| `CM` | `kmh` | `90(50) / 90(50) / 90(90)` | Notes | Cameroon *Code de la Route* (CEMAC): intercity coaches `90 km/h` highways (`50` urban) `[ASSUMED]` |
| `CV` | `kmh` | `70(50) / 80(50) / 80(80)` | Notes | Cabo Verde *Código da Estrada*: heavy passenger vehicles `70` rural, `80` expressway `[ASSUMED]` |
| `DJ` | `kmh` | `70(50) / 80(50) / 80(80)` | Notes | Djibouti *Code de la Route*: passenger coaches `70` rural, `80` corridor highways `[ASSUMED]` |
| `EH` | `kmh` | `80(60) / 90(60) / 100(100)` | Notes | Western Sahara (aligned with Moroccan *Code de la Route* Law 52-05 on administered highway corridor): `80/90/100` `[CITED: narsa.ma]` |
| `ER` | `kmh` | `60(40) / 60(40) / 60(60)` | Notes | Eritrea Road Traffic Proclamation: heavy-vehicle fallback `60 km/h` (`40` urban, D-03) `[ASSUMED]` |
| `ET` | `kmh` | `70(40) / 80(40) / 90(90)` | Notes | Ethiopia Road Transport Regulation & Addis–Adama Expressway rules: coaches `40` urban, `70/80/90` `[ASSUMED]` |
| `GA` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Gabon *Code de la Route* (CEMAC): passenger coaches `80 km/h` highways `[ASSUMED]` |
| `GH` | `kmh` | `80(50) / 80(50) / 90(90)` | Notes | Ghana Road Traffic Regulations (L.I. 2180): buses `80` highways, `90` motorways (`50` urban) `[ASSUMED]` |
| `GM` | `kmh` | `60(50) / 70(50) / 70(70)` | Notes | The Gambia Motor Traffic Act: passenger buses `60/70/70` `[ASSUMED]` |
| `GN` | `kmh` | `70(50) / 80(50) / 80(80)` | Notes | Guinea *Code de la Route*: intercity coaches `70/80/80` `[ASSUMED]` |
| `GQ` | `kmh` | `80(50) / 90(50) / 90(90)` | Notes | Equatorial Guinea Traffic Code (CEMAC): passenger coaches `80` rural, `90` divided highways `[ASSUMED]` |
| `GW` | `kmh` | `70(50) / 70(50) / 70(70)` | Notes | Guinea-Bissau *Código da Estrada*: passenger coaches `70 km/h` highways `[ASSUMED]` |
| `KE` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Kenya Traffic Act / NTSA & KEBS KS 2295: mandatory tamper-evident `80 km/h` PSV speed governor (D-02) `[CITED: sps.co.ke]` |
| `KM` | `kmh` | `60(50) / 60(50) / 60(60)` | Notes | Comoros *Code de la Route*: island heavy-vehicle fallback `60 km/h` (D-03) `[ASSUMED]` |
| `LR` | `mph` | `40(25) / 45(25) / 45(45)` | Notes | Liberia Vehicle and Traffic Law: heavy-vehicle fallback `40/45/45 mph` (`<= 75 mph`, D-03) `[ASSUMED]` |
| `LS` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Lesotho Road Traffic Act: public passenger buses `80 km/h` highways `[ASSUMED]` |
| `MG` | `kmh` | `70(50) / 70(50) / 70(70)` | Notes | Madagascar *Code de la Route*: intercity passenger coaches `70 km/h` `[ASSUMED]` |
| `ML` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Mali *Code de la Route* (UEMOA): passenger coaches `80 km/h` highways `[ASSUMED]` |
| `MR` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Mauritania *Code de la Route*: passenger coaches `80 km/h` highways `[ASSUMED]` |
| `MU` | `kmh` | `60(40) / 80(40) / 80(80)` | Notes | Mauritius Road Traffic Act: heavy vehicles & buses `60` rural, `80` motorways (D-03) `[ASSUMED]` |
| `MW` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Malawi Road Traffic Act: passenger buses `80 km/h` open highways `[ASSUMED]` |
| `MZ` | `kmh` | `80(60) / 100(60) / 100(100)` | Notes | Mozambique *Código da Estrada* (SADC-aligned): heavy passenger coaches `80` rural, `100` highways `[ASSUMED]` |
| `NA` | `kmh` | `100(60) / 100(60) / 100(100)` | Notes | Namibia Road Traffic and Transport Act (SADC-aligned): buses `100 km/h` open roads (vs `80` heavy trucks) `[ASSUMED]` |
| `NE` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Niger *Code de la Route* (UEMOA): passenger coaches `80 km/h` highways `[ASSUMED]` |
| `NG` | `kmh` | `80(50) / 90(50) / 90(90)` | Notes | Nigeria FRSC National Road Traffic Regulations: commercial buses `50` urban, `80` highway, `90` expressway (with mandatory speed limiter) `[ASSUMED]` |
| `RE` | `kmh` | **`80(50) / 90(50) / 100(100)`** | **`exp 100->90`** | Réunion (French DOM, D-03): French *Code de la Route Art. R413-10* M3 `>10t` belted coach `80/90/100` (sovereign parity with `FR`) `[CITED: natinf.fr, securite-routiere.gouv.fr]` |
| `RW` | `kmh` | `60(40) / 60(40) / 60(60)` | Notes | Rwanda Presidential Order / RURA & RNP: mandatory tamper-proof `60 km/h` PSV speed governor (D-02) `[CITED: police.gov.rw, rlrc.gov.rw]` |
| `SC` | `kmh` | `50(40) / 65(40) / 65(65)` | Notes | Seychelles Road Transport Act: island heavy-vehicle fallback `50/65/65` (D-03) `[ASSUMED]` |
| `SD` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Sudan Traffic Act: intercity passenger buses `80 km/h` highways `[ASSUMED]` |
| `SL` | `kmh` | `60(50) / 70(50) / 70(70)` | Notes | Sierra Leone Road Traffic Act: passenger buses `60/70/70` `[ASSUMED]` |
| `SN` | `kmh` | `80(50) / 90(50) / 90(90)` | Notes | Senegal *Code de la Route* (UEMOA): intercity coaches `80` national road, `90` autoroute `[ASSUMED]` |
| `SO` | `kmh` | `60(50) / 60(50) / 60(60)` | Notes | Somalia Road Traffic Law: strict heavy-vehicle fallback `60 km/h` (D-03) `[ASSUMED]` |
| `SS` | `kmh` | `70(50) / 80(50) / 80(80)` | Notes | South Sudan Traffic Act: passenger coaches `70/80/80` `[ASSUMED]` |
| `ST` | `kmh` | `60(50) / 60(50) / 60(60)` | Notes | São Tomé & Príncipe *Código da Estrada*: island heavy-vehicle fallback `60 km/h` (D-03) `[ASSUMED]` |
| `SZ` | `kmh` | `80(60) / 100(60) / 100(100)` | Notes | Eswatini Road Traffic Act (SADC-aligned): buses `80` rural, `100` highways `[ASSUMED]` |
| `TD` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Chad *Code de la Route* (CEMAC): passenger coaches `80 km/h` highways `[ASSUMED]` |
| `TG` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Togo *Code de la Route* (UEMOA): passenger coaches `80 km/h` highways `[ASSUMED]` |
| `TZ` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Tanzania Road Traffic Act / LATRA & TBS (EAC): `80 km/h` PSV speed ceiling & speed governor (D-02) `[CITED: h-nec.com]` |
| `UG` | `kmh` | `80(50) / 80(50) / 80(80)` | Notes | Uganda Traffic and Road Safety Act (EAC): mandatory `80 km/h` PSV speed governor (D-02) `[CITED: h-nec.com]` |
| `YT` | `kmh` | **`80(50) / 90(50) / 90(90)`** | **`70/80/80->80/90/90`, `mw.u 80->90`** | Mayotte (French DOM, D-03): French *Code de la Route Art. R413-10* seated belted coaches `80` single-carriageway / `90` RN capped by Mayotte `car 90` ceiling `[CITED: natinf.fr, securite-routiere.gouv.fr]` |
| `ZA` | `kmh` | `100(60) / 100(60) / 100(100)` | Notes | South Africa *National Road Traffic Act Reg. 293*: buses `100 km/h` general rural/freeway cap (vs `80` heavy goods `>9t`) `[CITED: gov.za]` |
| `ZM` | `kmh` | `80(50) / 100(50) / 100(100)` | Notes | Zambia Road Traffic Act (SADC-aligned): public service buses `80` rural, `100` highways `[ASSUMED]` |
| `ZW` | `kmh` | `80(60) / 80(60) / 80(80)` | Notes | Zimbabwe Road Traffic Act: wide-tar PSV & heavy-vehicle `>4.6t` cap `80 km/h` `[CITED: yotracker.co.zw]` |

#### Group 10: Oceania (`16` Territories)
| ISO2 | Target `bus` (`loc(u) / exp(u) / mw(mwu)`) | Delta | Statutory Basis / Limiter Regime |
| --- | --- | --- | --- |
| `AU` | `100(50) / 100(50) / 100(100)` | Notes | Australia Federal ADR 65/00: mandatory `100 km/h` road speed limiter on heavy omnibuses `>5t`/`>14.5t` GVM (D-02) `[CITED: tmr.qld.gov.au, ntc.gov.au]` |
| `FJ` | `60(50) / 60(50) / 60(60)` | Notes | Fiji Land Transport Act (Traffic Regs): heavy vehicles & buses `60 km/h` (D-03) `[ASSUMED]` |
| `FM` | `45(40) / 45(40) / 45(45)` | Notes | Federated States of Micronesia state traffic codes: island heavy-vehicle fallback `45 km/h` (D-03) `[ASSUMED]` |
| `KI` | `50(40) / 50(40) / 50(50)` | Notes | Kiribati Traffic Ordinance: island heavy-vehicle fallback `50 km/h` (D-03) `[ASSUMED]` |
| `MH` | `45(40) / 45(40) / 45(45)` | Notes | Marshall Islands Motor Vehicle Act: island heavy-vehicle fallback `45 km/h` (D-03) `[ASSUMED]` |
| `NC` | `80(50) / 90(50) / 90(90)` | Notes | New Caledonia autonomous *Code de la Route de la Nouvelle-Calédonie*: coaches `80` rural, `90` expressways (D-03) `[ASSUMED]` |
| `NR` | `40(40) / 40(40) / 40(40)` | Notes | Nauru Motor Traffic Act: uniform island heavy-vehicle cap `40 km/h` (D-03) `[ASSUMED]` |
| `NZ` | `90(50) / 90(50) / 90(90)` | Notes | New Zealand *Land Transport (Road User) Rule 2004*: heavy motor vehicles `>3,500 kg` (incl. MD3/MD4/ME buses) `90 km/h` open road `[CITED: legislation.govt.nz, nzta.govt.nz]` |
| `PF` | `70(50) / 80(50) / 80(80)` | Notes | French Polynesia autonomous *Code de la Route de la Polynésie française*: coaches `70` rural, `80` expressway (D-03) `[ASSUMED]` |
| `PG` | `60(50) / 65(50) / 65(65)` | Notes | Papua New Guinea Road Traffic Act: heavy vehicles & PMV buses `60/65/65` (`50` urban, D-03) `[ASSUMED]` |
| `PW` | `55(40) / 55(40) / 55(55)` | Notes | Palau National Code Title 42: island heavy-vehicle fallback `55 km/h` (D-03) `[ASSUMED]` |
| `SB` | `50(40) / 50(40) / 50(50)` | Notes | Solomon Islands Road Transport Act: island heavy-vehicle fallback `50 km/h` (D-03) `[ASSUMED]` |
| `TO` | `50(40) / 50(40) / 50(50)` | Notes | Tonga Traffic Act: island heavy-vehicle fallback `50 km/h` (D-03) `[ASSUMED]` |
| `TV` | `35(30) / 35(30) / 35(35)` | Notes | Tuvalu Traffic Act: island heavy-vehicle fallback `35 km/h` (D-03) `[ASSUMED]` |
| `VU` | `60(50) / 60(50) / 60(60)` | Notes | Vanuatu Road Traffic (Control) Act: island heavy-vehicle fallback `60 km/h` (D-03) `[ASSUMED]` |
| `WS` | `45(40) / 45(40) / 45(45)` | Notes | Samoa Road Traffic Ordinance: island heavy-vehicle fallback `45 km/h` (D-03) `[ASSUMED]` |

---

## Architecture Patterns

### System Architecture Diagram

```text
  Primary National Statutes, Regional Limiter Regimes & WHO Road-Safety Tables (CC BY 4.0)
                                          │
                                          ▼
        data/laws/countries/*.json (55 EU + 22 ProMods Non-EU + 148 Global Rest = 225)
        data/laws/speed_audit_allowlist.json (Clean-room primary-statute rationales)
                     │                                           │
                     │ (deterministic build input)               │ (read-only drift advisory only)
                     ▼                                           ▼
       registry/loader.py & snapshot.py              audit/osm_speeds.py & audit/taint.py
       (RealismSnapshot schema_version=1)            (cli/audit_cmd.py — AST-quarantined)
                     │
       ┌─────────────┼──────────────────────┬──────────────────────────┐
       ▼             ▼                      ▼                          ▼
  Core Build     ProMods Build        compose-local             Offline Pytest Suite
  (36 Vanilla;   (EU+ME+MA+TGS;       (up to 225 global;        - test_coach_speed_limits.py (225 pins)
   Core desc     ProMods desc         Combo desc updated;       - test_audit_osm_speeds.py (allowlist)
   UNTOUCHED)    updated — D-11)      225/225 audited)          - test_license_taint_gate.py (225 taint)
                                                                - test_docs_sync.py + metadata tests
```

### Recommended 5-Wave Plan Structure
1. **Plan 15-01 (Wave 1 — `COACH-05`):** Update all `22` ProMods Non-EU JSON files (`AM, AZ, GL` + `8` PM ME + `4` PM MA + `7` PM TGS) — apply 3-class `motorway.urban_limit == motorway.limit` on the `20` motorway-bearing territories, preserve `GL` & `PS` `mw.u == 50`, apply the `5` statutory `bus` edits (`EG, KZ, MN, TN, UZ`), and add clean-room Coach `statutory_notes[]` across all `22` files via `serialize_registry_json_bytes()`.
2. **Plan 15-02 (Wave 2 — `COACH-06` Part 1):** Update `32` GCC/IR/YE (`7`) + East/South/SE Asia (`25`) JSON files — apply `IN` (`60/90/100`, `mw.u=100`) and clean-room Coach `statutory_notes[]` across all `32` files.
3. **Plan 15-03 (Wave 3 — `COACH-06` Part 2):** Update `48` North/Central America & Caribbean (`34`) + South America/Atlantic (`14`) JSON files — apply `AR, DM, GF, GP, MQ, PR, VC` statutory updates (with `bus.mw.u == bus.mw.limit` lockstep) and clean-room Coach `statutory_notes[]` across all `48` files.
4. **Plan 15-04 (Wave 4 — `COACH-06` Part 3):** Update `68` Sub-Saharan Africa/Western Sahara (`52`) + Oceania (`16`) JSON files — apply `RE` & `YT` French DOM statutory parity updates and clean-room Coach `statutory_notes[]` across all `68` files.
5. **Plan 15-05 (Wave 5 — `COACH-07` & `COACH-08`):**
   - Run read-only `ets2-realism audit osm-speeds` and sync `data/laws/speed_audit_allowlist.json` with clean-room primary-statute `vehicle_class: "bus"` rationales for all verified non-EU divergences (D-08), updating `tests/test_audit_osm_speeds.py:241-246` and `tests/test_license_taint_gate.py:267-292`.
   - Expand `tests/test_coach_speed_limits.py` with `PINNED_PROMODS_NON_EU_BUS_SUMMER` (`22`) and `PINNED_GLOBAL_REST_BUS_SUMMER` (`148`) alongside `PINNED_EUROPEAN_BUS_SUMMER` (`55`), enforcing `55 + 22 + 148 = 225` completeness, 20-country ProMods 3-class `motorway.urban_limit` parity, `GL`/`PS` non-mutation, 148-country `mw.u == mw.limit`, `19` `mph <= 75`, non-EU `winter == summer`, and `225/225` non-empty `statutory_notes[]` + `0` taint (D-09, D-10).
   - Update `render_promods_description_txt()` and `render_combo_description_txt()` in `src/ets2_realism/package/metadata.py` (leaving `render_description_txt()` Core byte-unchanged per D-11), expand `docs/USER_GUIDE.md` §7 with the compact 6-region non-EU summary table + `README.md` single Coach bullet to `225/225` (D-12), and update `tests/test_docs_sync.py` & `tests/test_package_icons_metadata.py`.

### Pattern 1: Deterministic Registry Serialization (`serialize_registry_json_bytes`)
**What:** Always mutate `CountryLawRecord` models in Python via `model_copy()` and write back using `serialize_registry_json_bytes(record)` (UTF-8 no-BOM, LF, `indent=2, sort_keys=True, ensure_ascii=False` + `"\n"`), then run `validate_law_registry()` `[VERIFIED: tests/test_registry_contracts.py:186-191]`.
**When to use:** Every Wave 1–4 batch edit and Wave 5 `speed_audit_allowlist.json` write.

### Pattern 2: 3-Dict Disjointness & Completeness Pinning (`55 + 22 + 148 = 225`)
**What:** Define `PROMODS_NON_EU_22_ISO2S` (`22`), `PROMODS_NON_EU_MOTORWAY_20_EXPECTED_MWU` (`20`), `PROMODS_NON_EU_NO_MOTORWAY_2_ISO2S = frozenset({"GL", "PS"})`, `PINNED_PROMODS_NON_EU_BUS_SUMMER` (`22`), and `PINNED_GLOBAL_REST_BUS_SUMMER` (`148`) in `tests/test_coach_speed_limits.py`. Assert pairwise disjointness across `{55, 22, 148}` and exact equality `set_55 | set_22 | set_148 == set(laws.keys())` (`len == 225`) `[VERIFIED: 15-CONTEXT.md:D-09]`.

### Pattern 3: Zero-Churn Core Metadata Guard (`package/metadata.py`)
**What:** Keep `_COACH_POLICY_HIGHLIGHT` and `render_description_txt()` byte-identical so Vanilla+DLC Core canonical SHA-256 hashes do not change. Update `_PROMODS_COACH_POLICY_HIGHLIGHT` (used by `render_promods_description_txt()`) and introduce `_COMBO_COACH_POLICY_HIGHLIGHT` (used by `render_combo_description_txt()`) `[VERIFIED: src/ets2_realism/package/metadata.py:26-37,208-307]`.

### Anti-Patterns to Avoid
- **Never copy OSM/`westnordost` or Wikipedia values into `data/laws/countries/*.json` or reference OSM/`ODbL`/`CC BY-SA`/`IEA` in any `statutory_notes[]` or `speed_audit_allowlist.json` rationale:** Trips `ETS2R-INV-LICENSE-TAINT` (`scan_repo_and_artifacts_for_taint()`) `[VERIFIED: src/ets2_realism/audit/taint.py:15-27]`.
- **Never flip `speed_unit` (`mph` <-> `kmh`) on any territory (e.g., `BM` or `BZ`):** Breaks `test_global_registry_expansion.py:678-704` (`expected_mph == 19`) and `merge/policy.py` `imperial_units` parity guards `[VERIFIED: tests/test_global_registry_expansion.py:678-704]`.
- **Never mutate `render_description_txt()` (`Core`) or any of the `55` Phase 12 European JSON files:** Violates D-11 and causes unnecessary Vanilla+DLC Core Workshop hash churn.
- **Never duplicate a 170- or 225-row speed table in `docs/USER_GUIDE.md` §7:** Violates D-12 and `tests/test_docs_sync.py:482`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Canonical JSON formatting for `170` law files & allowlist | Manual text edits or `json.dumps` with ad-hoc args | `serialize_registry_json_bytes()` in `src/ets2_realism/registry/loader.py` | Byte-for-byte enforced by `tests/test_registry_contracts.py:189-191` and `tests/test_audit_osm_speeds.py:236` |
| License-taint scanning across `225` JSONs, allowlist, docs & metadata | Custom regex script | `scan_repo_and_artifacts_for_taint()` & `check_license_taint_bytes()` | Single canonical `FORBIDDEN_LICENSE_TAINT_PATTERNS` source of truth `[VERIFIED: src/ets2_realism/audit/taint.py:15-27]` |
| Read-only drift discovery for `speed_audit_allowlist.json` | Manual JSON diffing | `uv run ets2-realism audit osm-speeds` | Automatically extracts `maxspeed:coach` > `maxspeed:bus`, converts units, and splits acknowledged vs unacknowledged drifts |
| Coach cross-class & `mph` invariant verification | Ad-hoc verification scripts | `_collect_coach_invariant_violations()` in `tests/test_coach_speed_limits.py` | Already verifies `bus <= car`, `winter <= summer`, `max_limit == limit`, `0`-unlimited sentinels, and `mph <= 75` across all `225` territories |

## Common Pitfalls

### Pitfall 1: Hardcoded Allowlist Count & Date Assertions in `tests/test_audit_osm_speeds.py:242-246`
**What goes wrong:** `tests/test_audit_osm_speeds.py:242-246` currently asserts:
```python
    assert len(car_entries) == 11
    assert len(bus_entries) == 33
    assert len(allowlist.entries) == 44
    assert all(entry.verified_date == "2026-12-13" for entry in bus_entries)
```
Adding verified non-EU `bus` allowlist entries in Wave 5 with `"2026-12-26"` will immediately fail all three `bus`/`total`/`verified_date` assertions `[VERIFIED: tests/test_audit_osm_speeds.py:241-246]`.
**How to avoid:** Update `tests/test_audit_osm_speeds.py:241-246` in Wave 5 to assert exact updated counts (or `>= 33` EU + exact non-EU count), valid ISO-date format `verified_date` (`>= "2026-12-13"`), deterministic `ordered_keys == sorted(ordered_keys)`, and sample non-EU allowlist keys (`KZ`, `IN`, `AU`, `SG`, `HK`, `JP`, `US`, `BR`, `AR`, `ZA`, `KE`, `RW`, etc.).

### Pitfall 2: `tests/test_docs_sync.py:482` `len(table_rows) <= 15` Boundary
**What goes wrong:** `docs/USER_GUIDE.md` §7 currently has `7` Markdown table lines (`| ...`). Adding a 6-region non-EU summary table adds `8` lines (header + separator + 6 regions) = **`15`** lines — sitting on the knife-edge of `assert len(table_rows) <= 15` `[VERIFIED: docs/USER_GUIDE.md:420-430, tests/test_docs_sync.py:481-485]`.
**How to avoid:** Update `tests/test_docs_sync.py:482` cleanly to `<= 20` (per D-12) while adding assertions for `225`, non-EU speed-limiter regimes, `ProMods`, and zero invented calendar winter drops outside Europe, and keeping `len(coach_bullets) == 1` in `README.md`.

### Pitfall 3: Accidentally Mutating `GL`/`PS` `motorway.urban_limit` or `car`/`truck` Non-Motorway Limits
**What goes wrong:** Running a blanket script over all `22` ProMods Non-EU territories that sets `mw.urban_limit = mw.limit` will wrongly mutate `GL` (`50 -> 80/70/80`) and `PS` (`50 -> 80/80/80`), violating D-06 `[VERIFIED: data/laws/countries/{gl,ps}.json]`.
**How to avoid:** Explicitly partition `PROMODS_NON_EU_22_ISO2S` into `PROMODS_NON_EU_MOTORWAY_20_ISO2S` (`20`) and `PROMODS_NON_EU_NO_MOTORWAY_2_ISO2S = {"GL", "PS"}` (`2`), and enforce dedicated assertions for both sets in `tests/test_coach_speed_limits.py`.

### Pitfall 4: Forgetting `bus.motorway.urban_limit` Lockstep on the 148 Global Files (D-07)
**What goes wrong:** Updating `bus.motorway.limit` on `AR` (`90->100`), `DM` (`35->30`), `IN` (`90->100`), `VC` (`30->25`), or `YT` (`80->90`) without also updating `bus.motorway.urban_limit` breaks the `148`-country `motorway.urban_limit == motorway.limit` invariant (and on `DM`/`VC` would even create `bus.urban_limit > bus.limit`).
**How to avoid:** Always set `bus.motorway.urban_limit = bus.motorway.limit` and `bus.motorway.max_limit = bus.motorway.limit` whenever mutating `bus.motorway.limit` on any of the `148` global files, verified directly in `tests/test_coach_speed_limits.py`.

### Pitfall 5: Accidental `IEA` or OSM Taint Token in `statutory_notes[]` or Allowlist
**What goes wrong:** Typing `"IEA"`, `"OpenStreetMap"`, `"ODbL"`, `"CC BY-SA"`, or `"westnordost"` anywhere in `data/laws/`, `docs/USER_GUIDE.md`, `README.md` coach bullet, or `metadata.py` fails `ETS2R-INV-LICENSE-TAINT` `[VERIFIED: src/ets2_realism/audit/taint.py:15-27]`.
**How to avoid:** Phrase every note exclusively in terms of primary national statutes, mandatory national speed-governor regulations (ADR 65/00, LTA/SPF, Cap. 374, JPJ UN R89, NTSA KS 2295, RURA, MOLIT Art. 54), UNECE/GCC/SADC/EAC frameworks, or WHO road-safety standards, and run `uv run --offline ets2-realism audit taint --json` at the end of EVERY wave.

## Code Examples

Verified patterns from existing repository modules:

### Deterministic Country Law Mutation Helper
```python
# Source: src/ets2_realism/registry/loader.py & tests/test_registry_contracts.py:186-191
from pathlib import Path
from ets2_realism.registry.loader import (
    load_law_registry,
    serialize_registry_json_bytes,
    validate_law_registry,
)
from ets2_realism.registry.models import CountryLawRecord, LaneSpeedOverride

def update_country_bus_and_mwu(
    rec: CountryLawRecord,
    *,
    bus_lanes_spec: list[tuple[str, int, int]],
    align_all_3_classes_mwu: bool,
    coach_note: str,
) -> CountryLawRecord:
    def _build_seasonal(seasonal):
        updated_map = dict(seasonal.speed_limits)
        updated_map["bus"] = [
            LaneSpeedOverride(
                lane_speed_class=lsc,
                limit=lim,
                urban_limit=ulim,
                max_limit=lim,
                uncommon=None,
            )
            for lsc, lim, ulim in bus_lanes_spec
        ]
        if align_all_3_classes_mwu:
            for cls in ("car", "truck"):
                lanes = list(updated_map[cls])
                mw = lanes[2]
                lanes[2] = mw.model_copy(update={"urban_limit": mw.limit})
                updated_map[cls] = lanes
        return seasonal.model_copy(update={"speed_limits": updated_map})

    notes = [n for n in rec.statutory_notes if not n.startswith("Coach (bus):")]
    notes.append(f"Coach (bus): {coach_note}")
    return rec.model_copy(
        update={
            "summer": _build_seasonal(rec.summer),
            "winter": _build_seasonal(rec.winter),
            "statutory_notes": notes,
        }
    )
```

### Updated ProMods & Combo `description.txt` Highlights (Core Untouched per D-11)
```python
# Source: src/ets2_realism/package/metadata.py:26-37 (verified extension point)
# _COACH_POLICY_HIGHLIGHT stays BYTE-IDENTICAL for render_description_txt() (Core)
_PROMODS_COACH_POLICY_HIGHLIGHT: Final[str] = (
    "- Touring-coach (bus) policy: models M3 Class III belted coaches across all ProMods\n"
    "  regions (EU + ME + MA + TGS) with Tempo-100 / EU 2002/85/EC 100 km/h limiter in\n"
    "  Europe, UK >12m 60 mph motorway, FI/EE Winter reductions, verified non-EU national\n"
    "  statutes (no artificial 100 km/h cap outside Europe, zero invented non-EU winter\n"
    "  drops), and 3-class motorway.urban_limit alignment across all motorway territories.\n"
)
_COMBO_COACH_POLICY_HIGHLIGHT: Final[str] = (
    "- Touring-coach (bus) policy: clean-room primary-statute M3 Class III coach limits\n"
    "  across all 225/225 global territories — EU Directive 2002/85/EC 100 km/h & Tempo-100\n"
    "  in Europe, UK >12m 60 mph, FI/EE Winter drops, and regional non-EU speed-limiter\n"
    "  regimes (AU ADR 65/00, SG 60, HK 70, EAC 80, MY 90, US 70 mph, KZ/IR/PK 110 km/h)\n"
    "  with zero invented calendar winter drops outside Europe.\n"
)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Phase 12 audited `55` European territories only; `170` non-EU territories carried unverified v1.0 baseline `bus` values (`74` `bus == truck`) and `20` ProMods non-EU urban-motorway traps | Full `225/225` clean-room primary-statute Coach (`bus`) audit covering `55` European + `22` ProMods Non-EU (with 3-class `motorway.urban_limit` parity on `20` motorway territories & `GL`/`PS` preservation) + `148` Global Rest | Phase 15 (v2.1) | Eliminates urban-motorway fine traps across ProMods ME/MA/TGS, corrects `15` non-EU statutory coach limits, and pins all `225/225` territories in offline regression tests |
| `data/laws/speed_audit_allowlist.json` contained `33` European `bus` entries and `0` non-EU entries | Exhaustive clean-room primary-statute allowlist across all `225` territories | Phase 15 (v2.1) | Keeps monthly `.github/workflows/osm-speed-audit.yml` at `0` false-positive `bus` alerts globally with `0` taint violations |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Exact set of unacknowledged non-EU `bus` drifts reported by `ets2-realism audit osm-speeds` against live `westnordost` rules cannot be observed offline during research; will be measured live in Wave 5 (D-08) before writing non-EU `speed_audit_allowlist.json` entries | Architecture Patterns / Wave 5 | Low — Wave 5 runs `ets2-realism audit osm-speeds` directly and adds clean-room primary-statute entries for every real divergence (if offline in sandbox, pre-populate verified regional limiter/statutory divergence entries for `KZ, UZ, MN, EG, TN, IL, SA, CN, IN, JP, KR, SG, HK, MY, TH, VN, IR, PK, AE, OM, US, CA, MX, PR, BR, AR, CL, CO, PE, EC, UY, GP, MQ, GF, RE, YT, ZA, KE, TZ, UG, RW, AU, NZ` and re-verify on first online monthly audit) |
| A2 | Developing nations and small island territories without publicly accessible online M3 touring-coach traffic-code clauses (~65 territories marked `[ASSUMED]` in Waves 1–4, e.g., `IQ, SY, LY, TJ, TM, AF, KH, LA, LK, MM, MO, MV, NP, TL, KW, QA, YE, AG, BB, BS, CR, CU, CW, DO, GD, GT, HN, HT, JM, KN, KY, LC, NI, PA, PM, SV, SX, TC, TT, VG, BO, FK, GY, PY, SR, VE`, West/Central African & Pacific island codes) follow their existing national heavy-vehicle (`truck`) or uniform general-island ceiling per locked decision D-03 | Complete 170-Territory Statutory Audit Matrix | Low — D-03 explicitly mandates strict heavy-vehicle or uniform general-island fallback with explicit `statutory_notes[]` documentation rather than inventing unverified `bus > truck` uplifts |

## Open Questions (RESOLVED)

1. **Online reachability of `westnordost` during Wave 5 allowlist sync** — RESOLVED: Encoded in `15-05-PLAN.md` Task 1 as a deterministic live-check + offline-fallback policy per D-08. Execute read-only `uv run ets2-realism audit osm-speeds --out-json dist/audit/phase15_osm_drift.json` (deleting the temporary output file after inspection) to enumerate every exact unacknowledged non-EU `vehicle_class == "bus"` drift and record clean-room primary-statute rationales for all of them; if outbound HTTPS to `westnordost.github.io` is blocked in the executor shell, populate clean-room primary-statute `bus` allowlist entries for all verified regional statutory/limiter divergence territories listed in Assumption A1 (`KZ, UZ, MN, EG, TN, IL, SA, CN, IN, JP, KR, SG, HK, MY, TH, VN, IR, PK, AE, OM, US, CA, MX, PR, BR, AR, CL, CO, PE, EC, UY, GP, MQ, GF, RE, YT, ZA, KE, TZ, UG, RW, AU, NZ`) and confirm zero remaining non-EU `bus` drifts on the next online `.github/workflows/osm-speed-audit.yml` run.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Registry validation, pytest, serialization | ✓ | `3.12.13` | — |
| `uv` | Offline test runner & linters (`uv run --offline`) | ✓ | `0.11.31` | — |
| `git` | Atomic commits & diff inspection | ✓ | `2.50.0.windows.1` | — |
| `pytest` / `ruff` / `basedpyright` | Offline quality & validation gates | ✓ | Locked in `.venv` (`64 passed in 8.26s` baseline verified) | — |
| Outbound HTTPS (`westnordost.github.io`) | Optional Wave 5 live read-only `audit osm-speeds` check (D-08) | Untested (offline research mode) | — | Pre-populate verified statutory non-EU allowlist entries and verify on live CI `osm-speed-audit.yml` |

**Missing dependencies with no fallback:** None.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | `pytest 9.2.0` (`pytest-cov` with `COVERAGE_CORE=sysmon`, `ruff`, `basedpyright`) `[VERIFIED: pyproject.toml, .planning/config.json:45-46]` |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_docs_sync.py tests/test_package_icons_metadata.py tests/test_registry_contracts.py tests/test_global_registry_expansion.py -q --tb=short` |
| Full suite command | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short && uv run --offline ets2-realism audit taint --json` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| COACH-05 | All `22` ProMods non-EU territories match verified Summer/Winter `bus` pins; `20` motorway territories enforce 3-class `motorway.urban_limit == motorway.limit`; `GL` & `PS` preserve `mw.u == 50` | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py -k "promods_non_eu" -q` | ✅ (extend in Wave 5) |
| COACH-06 | All `148` remaining global territories match verified Summer/Winter `bus` pins, `mw.u == mw.limit`, `15` non-EU `mph <= 75`, zero `speed_unit` flips, zero non-EU winter drops, `car`/`truck` untouched | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_global_registry_expansion.py -q` | ✅ (extend in Wave 5) |
| COACH-07 | `225/225` completeness (`55 + 22 + 148 = 225`), non-empty `statutory_notes[]` across all `225` files, canonical sorted `speed_audit_allowlist.json` with non-EU `bus` entries, `0` `ETS2R-INV-LICENSE-TAINT` violations, `240` bundled wheel files unchanged | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_registry_contracts.py tests/test_wheel_packaging.py -q && uv run --offline ets2-realism audit taint --json` | ✅ (extend in Wave 5) |
| COACH-08 | `docs/USER_GUIDE.md` §7 6-region non-EU summary table + `README.md` single `225/225` Coach bullet + updated ProMods & Combo `description.txt` (Core untouched) pass doc-sync, metadata, and taint checks | unit / contract | `uv run --offline python -u -m pytest tests/test_docs_sync.py tests/test_package_icons_metadata.py -q` | ✅ (extend in Wave 5) |

### Sampling Rate
- **Per task commit:** `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_global_registry_expansion.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json`
- **Per wave merge:** Quick run command (`test_coach_speed_limits`, `test_audit_osm_speeds`, `test_license_taint_gate`, `test_docs_sync`, `test_package_icons_metadata`, `test_registry_contracts`, `test_global_registry_expansion`)
- **Phase gate:** Full suite command (`ruff check`, `ruff format --check`, `basedpyright`, full offline `pytest`, `ets2-realism audit taint --json`, `tests/test_wheel_packaging.py`) green before `/gsd-verify-work`

### Wave 0 Gaps
None — existing test infrastructure (`tests/test_coach_speed_limits.py`, `tests/test_audit_osm_speeds.py`, `tests/test_license_taint_gate.py`, `tests/test_docs_sync.py`, `tests/test_package_icons_metadata.py`, `tests/test_registry_contracts.py`, `tests/test_global_registry_expansion.py`, `tests/test_wheel_packaging.py`) already exists and passes `64/64` baseline tests in `8.26s`.

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Pure offline data/tests/docs phase; zero auth surfaces |
| V3 Session Management | no | No sessions |
| V4 Access Control | no | No access-control changes |
| V5 Input Validation | yes | Strict Pydantic v2 `ConfigDict(strict=True, frozen=True, extra="forbid")` validation in `CountryLawRecord` & `SpeedAuditAllowlist`, plus `serialize_registry_json_bytes()` UTF-8 no-BOM LF canonicalization |
| V6 Cryptography | no | No cryptographic primitives modified |

### Known Threat Patterns for Clean-Room Statutory Registry & Packaging

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| License contamination (`CC BY-SA` / `ODbL` / `OpenStreetMap` / `westnordost` / `IEA` leakage into `CC BY 4.0` registry or mod copy) | Tampering / Repudiation | Enforced by `scan_repo_and_artifacts_for_taint()` (`ets2-realism audit taint`) and `check_license_taint_bytes()` across `data/laws/`, docs, metadata, and built packages (`ETS2R-INV-LICENSE-TAINT`) |
| Supply-chain dependency injection | Tampering | Zero new PyPI dependencies (`uv.lock` remains untouched, GPL-free gate preserved) |
| Accidental Core Workshop SHA-256 drift or bundled wheel file-count regression | Tampering | Core `render_description_txt()` untouched (D-11), `55` European JSONs untouched, and `tests/test_wheel_packaging.py` enforces exact `240` bundled files |

## Sources

### Primary (HIGH confidence)
- **Repository Source, Registry & Tests (HEAD):** `data/laws/countries/*.json` (all `225` files inspected programmatically), `data/laws/speed_audit_allowlist.json`, `src/ets2_realism/registry/{models,loader}.py`, `src/ets2_realism/audit/{osm_speeds,taint}.py`, `src/ets2_realism/package/metadata.py`, `docs/USER_GUIDE.md` §7, `README.md`, `tests/{test_coach_speed_limits,test_audit_osm_speeds,test_license_taint_gate,test_docs_sync,test_package_icons_metadata,test_registry_contracts,test_global_registry_expansion,test_promods_builder,test_compose_local,test_wheel_packaging}.py`
- **Primary National Road-Traffic Statutes & Government Transport Portals:**
  - Greenland: *Færdselslov for Grønland* (`retsinformation.dk`, `ina.gl`)
  - Israel: *Traffic Regulations Reg. 54* (`gov.il`)
  - Morocco: *Code de la Route Law 52-05 / Decree 2-10-420* (`narsa.ma`)
  - Tunisia: *Code de la Route* motorway speed decree (`transport.tn`)
  - Kazakhstan: *Traffic Rules (PDD §10.3)* (`adilet.zan.kz`, `kodeksy-kz.com`)
  - Uzbekistan: *Traffic Rules Cabinet Resolution No. 172/2022* (`lex.uz`)
  - Mongolia: *Road Traffic Rules Decree 239/2018* (`legalinfo.mn`, `traffic-institute.mn`)
  - China: *Regulations on the Implementation of the Road Traffic Safety Law Art. 78* (`mps.gov.cn`)
  - India: *MoRTH Notification S.O. 1522(E)* (`pib.gov.in`)
  - Singapore: *Road Traffic Act* / LTA & SPF `60 km/h` bus limiter (`police.gov.sg`, `agc.gov.sg`)
  - Hong Kong: *Road Traffic Ordinance Cap. 374 s.40(5)* (`td.gov.hk`, `info.gov.hk`)
  - Malaysia: *JPJ UN R89 Speed Limitation Device `90 km/h`* (`jpjsld.my`)
  - Vietnam: *Circular 38/2024/TT-BGTVT* (`thuvienphapluat.vn`)
  - Taiwan: *MOTC Freeway Bureau* (`freeway.gov.tw`)
  - Philippines: *Republic Act No. 4136 s.35* (`lawphil.net`)
  - Australia: *ADR 65/00* (`tmr.qld.gov.au`, `ntc.gov.au`)
  - New Zealand: *Land Transport (Road User) Rule 2004* (`legislation.govt.nz`, `nzta.govt.nz`)
  - France (for DOMs `GP, MQ, GF, RE, YT`): *Code de la Route Art. R413-10 & R413-2* (`securite-routiere.gouv.fr`, `natinf.fr`)
  - Mexico: *Reglamento de Tránsito en Carreteras Federales Art. 134* (`justia.com`)
  - Puerto Rico: *Ley 22-2000 Art. 5.02(f)* (`justia.com`)
  - Brazil: *Código de Trânsito Brasileiro Art. 61 §1º II* (`gov.br`)
  - Argentina: *Ley Nacional de Tránsito 24.449 Art. 51* (`derechoargentino.ar`)
  - Chile: *Ley 18.290 de Tránsito* (`bcn.cl`)
  - Colombia: *Ley 2251 de 2022* (`funcionpublica.gov.co`)
  - Peru: *TUO RNT DS 016-2009-MTC Art. 162* (`gob.pe`)
  - Ecuador: *LOTTTSV Reglamento General* (`mit.gob.ec`)
  - Uruguay: *Decreto 118/984* (`impo.com.uy`)
  - South Africa: *National Road Traffic Act Reg. 293* (`gov.za`)
  - Rwanda: *Presidential Order `60 km/h` speed governor* (`police.gov.rw`, `rlrc.gov.rw`)
  - Dominica: *Vehicles and Road Traffic Act Cap. 46:50* (`dominica.gov.dm`)

### Secondary (MEDIUM confidence)
- Cross-checked regional transport ministry summaries, legal digests, and news bulletins for `AM, AZ, EG, JO, LB, SA, DZ, JP, KR, TH, PK, IR, AE, OM, KE, TZ, UG, ZW, VC` (`driveme.am`, `arabnews.com`, `tsa-algerie.com`, `menkyopass.com`, `koreatimes.co.kr`, `nationthailand.com`, `idrive.pk`, `takdriving.ir`, `omandrivingtheorytest.com`, `sps.co.ke`, `h-nec.com`, `yotracker.co.zw`, `searchlight.vc`).

### Tertiary (LOW confidence)
- Sparse developing-nation and microstate codes without publicly digitized M3 coach clauses — governed explicitly by locked decision **D-03** (strict heavy-vehicle `truck` or uniform general-island fallback with explicit `statutory_notes[]`).

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — zero new dependencies, all existing registry/audit/test infrastructure directly verified on HEAD
- Architecture & test-sync surface: HIGH — every file path, line number, partition count (`55 + 22 + 148 = 225`), and hardcoded test pin (`tests/test_audit_osm_speeds.py:242-246`, `tests/test_docs_sync.py:482`) verified directly
- Statutory limits: HIGH for all major/ProMods/limiter-governed nations (`~105` territories); MEDIUM/D-03 fallback for sparse island/developing-nation codes (`~65` territories)
- Pitfalls: HIGH — all 5 concrete failure modes verified against live repo code and tests

**Research date:** 2026-12-26
**Valid until:** 2027-01-25 (30 days; statutory road-traffic codes change slowly)
