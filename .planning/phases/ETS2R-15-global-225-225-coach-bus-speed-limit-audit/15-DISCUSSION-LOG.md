# Phase 15: Global 225/225 Coach (`bus`) Speed-Limit Audit - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-26
**Phase:** 15-global-225-225-coach-bus-speed-limit-audit
**Areas discussed:** Non-EU coach policy & limiter regimes, ProMods motorway.urban_limit & borderline territories, Allowlist depth & 225/225 test pin structure, Docs & package metadata copy scope

---

## Non-EU coach policy & limiter regimes

### Q1: Non-EU statutory ceilings above 100 km/h (`US`, `IR`, `PK`, `KR`, `CA`)

| Option | Description | Selected |
|--------|-------------|----------|
| Honor true national statutory ceiling | Keep verified `>100 km/h` motorway coach limits (e.g., `US 70 mph`, `IR 110` daytime, `PK 110`) and use each nation's standard national/representative highway tier when split by province/corridor (e.g., `CA 100` matching `ca.json` car, `KR 100` standard expressway). | ✓ |
| Use highest provincial/corridor ceiling | Honor `>100 km/h` ceilings and pick the highest legal expressway/provincial tier (e.g., `KR 110` on high-speed expressways) wherever `bus <= car`. | |
| Global 100 km/h (62 mph) touring-coach cap | Cap all 225 countries at `<=100 km/h` (or `<=60/65 mph`) to mirror European touring-coach limiters worldwide, overriding higher non-EU national statutes. | |

**User's choice:** Honor true national statutory ceiling.
**Notes:** EU Directive `2002/85/EC` remains scoped to Europe; non-EU jurisdictions reflect their own primary statutes.

### Q2: Mandatory national statutory speed governors vs highway speed tables (`AU`, `SG`, `HK`, `EAC`, `IN`)

| Option | Description | Selected |
|--------|-------------|----------|
| Statutory hardware limiter wins globally (same rule as EU 2002/85/EC) | Enforce mandatory national bus speed-governor caps wherever enacted by statute (`AU 100`, `SG 60`, `HK 70`, `KE/TZ/UG 80`, etc.); for split/exempt cases like India (`MoRTH 2018` M3 `100` expressway vs `AIS-018` `80` governor), use the statutory M3 coach ceiling unless the governor explicitly caps M3 touring coaches lower. | ✓ |
| Always enforce the lowest physical governor | Cap at the strictest national speed-governor figure even where a separate M3 highway regulation lists a higher limit (e.g., cap India M3 coaches at `80 km/h` across all lanes). | |
| Follow road-class highway speed tables only | Ignore vehicle speed-governor statutes outside the EU and encode only general bus/heavy-vehicle highway speed-limit tables. | |

**User's choice:** Statutory hardware limiter wins globally (same rule as EU `2002/85/EC`).

### Q3: Overseas territories & sparse jurisdictions with no dedicated coach clause

| Option | Description | Selected |
|--------|-------------|----------|
| Sovereign-code parity for DOMs + strict heavy-vehicle fallback for sparse codes | Apply sovereign traffic codes where legally binding (e.g., French *Code de la Route* in `GP/MQ/GF/RE/YT`), local ordinances for autonomous territories (`BM/FK/KY/TC/VG/NC/PF/AW/CW/SX/PR`), and fall back to the national heavy-vehicle/general limit (never inventing an unverified `bus > truck` uplift) when a small-island or developing-nation statute has no separate coach clause, recording an explicit statutory note. | ✓ |
| Regional-bloc coach parity fallback | Inherit a regional bloc's typical coach tier (e.g., SADC `100`, Francophone West Africa `90`) when no explicit coach clause exists. | |
| You decide | Let Phase 15 statutory research resolve each territory case-by-case under clean-room rules. | |

**User's choice:** Sovereign-code parity for DOMs + strict heavy-vehicle fallback for sparse codes.

### Q4: Freezing `car` and `truck` limits across the 170 non-EU files

| Option | Description | Selected |
|--------|-------------|----------|
| Freeze `car` & `truck` limits (`bus`-only + Area 2 `motorway.urban_limit` parity) | Keep `car` and `truck` limits untouched across all 170 files (mirroring Phase 12 `D-07`) so Phase 15 never introduces unintended `car`/`truck` regressions; only mutate `car`/`truck` for the 3-class `motorway.urban_limit` parity rule agreed in Area 2. | ✓ |
| Allow `car`/`truck` fixes if `bus > car` would otherwise occur | Keep `car`/`truck` frozen by default, but allow adjusting a provably wrong `car` ceiling if a verified statutory `bus` limit exceeds it. | |
| Audit and update `car`/`truck` alongside `bus` when clearly outdated | Allow fixing verified statutory errors in `car` or `truck` discovered during the 170-country research pass. | |

**User's choice:** Freeze `car` & `truck` limits (`bus`-only + Area 2 `motorway.urban_limit` parity).

---

## ProMods motorway.urban_limit & borderline territories

### Q1: Motorway-bearing non-EU ProMods `motorway.urban_limit` rule

| Option | Description | Selected |
|--------|-------------|----------|
| Uniform 3-class `motorway.urban_limit == motorway.limit` (matches Phase 12 `D-08`) | Align `motorway.urban_limit == motorway.limit` across `car`, `truck`, and `bus` on every motorway-bearing non-EU ProMods territory (matching `BY/CY/GE/IE/MD/UA` and all 148 global files) to eliminate urban-motorway fine traps cleanly. | ✓ |
| Statutory urban-motorway caps on select countries (e.g. `SA`/`IL`) | Align most motorway-bearing ProMods territories, but keep an intermediate urban-motorway cap (e.g., `80–90 km/h`) where national law caps urban ring roads. | |
| Keep `car`/`truck` untouched and fix `bus` only | Leave `car` and `truck` `motorway.urban_limit` at `50`/`60`/`80` on all 22 ProMods territories. | |

**User's choice:** Uniform 3-class `motorway.urban_limit == motorway.limit` (matches Phase 12 `D-08`).

### Q2: Borderline no-motorway territories among the 22 non-EU ProMods territories

| Option | Description | Selected |
|--------|-------------|----------|
| Preserve no-motorway on `GL` & `PS` only (`20` motorway-bearing, `2` no-motorway) | Keep `GL` (Greenland, 0 motorways) and `PS` (no dedicated motorway network) at `motorway.urban_limit == local_road.urban_limit` (`50`); align all other 20 ProMods non-EU territories (incl. `LB`, `MN`, `UZ` where ProMods/TGS uses divided highway/motorway prefabs) to 3-class `motorway.urban_limit == motorway.limit`. | ✓ |
| Preserve no-motorway on `GL`, `PS`, and `MN` (`19` motorway-bearing, `3` no-motorway) | Also keep Mongolia (`MN`) at `motorway.urban_limit == 60`. | |
| Preserve `GL` only (`21` motorway-bearing, `1` no-motorway) | Keep only Greenland (`GL`) at `50` and align all other 21 territories. | |
| Strict structural rule (`motorway.limit > local_road.limit`) | Align only where `car.motorway.limit > car.local_road.limit` (excludes `GL` and `UZ`, includes `PS` and `MN`). | |

**User's choice:** Preserve no-motorway on `GL` & `PS` only (`20` motorway-bearing, `2` no-motorway).

### Q3: Handling `motorway.urban_limit` in the 148 non-ProMods global files

| Option | Description | Selected |
|--------|-------------|----------|
| Keep 148 global files' `car`/`truck` untouched & keep `bus.motorway.urban_limit == bus.motorway.limit` | Zero unintended churn to `car`/`truck` across the 148 non-ProMods files (which already enforce `motorway.urban_limit == motorway.limit`); whenever `bus.motorway.limit` changes, update `bus.motorway.urban_limit` to match it. | ✓ |
| Audit and lower `motorway.urban_limit` on no-motorway islands in the 148 global set | Identify verified no-motorway microstates among the 148 global territories and lower `motorway.urban_limit == local_road.urban_limit` across `car`, `truck`, and `bus`. | |

**User's choice:** Keep 148 global files' `car`/`truck` untouched & keep `bus.motorway.urban_limit == bus.motorway.limit`.

---

## Allowlist depth & 225/225 test pin structure

### Q1: Populating non-European `vehicle_class: "bus"` rationales in `data/laws/speed_audit_allowlist.json`

| Option | Description | Selected |
|--------|-------------|----------|
| Exhaustive read-only drift sync (mirrors Phase 12 `D-12`) | After auditing all 170 files from primary statutes, run read-only `ets2-realism audit osm-speeds` and add clean-room primary-statute entries for every verified intentional non-EU `bus` divergence so monthly `osm-speed-audit.yml` has `0` false-positive `bus` alerts (verified `0` taint via `audit taint`). | ✓ |
| Major/ProMods countries only | Add allowlist entries only for ProMods non-EU and top ~15 global countries. | |
| Only add entries on demand | Skip the read-only `westnordost` check during Phase 15 and only add entries if future monthly CI reports drift. | |

**User's choice:** Exhaustive read-only drift sync (mirrors Phase 12 `D-12`).

### Q2: Organizing the 225/225 pinned tuples in `tests/test_coach_speed_limits.py`

| Option | Description | Selected |
|--------|-------------|----------|
| Regional dict split in `test_coach_speed_limits.py` (`55` EU + `22` ProMods Non-EU + `148` Global = `225`) | Keep `PINNED_EUROPEAN_BUS_SUMMER` (`55`) intact, add `PINNED_PROMODS_NON_EU_BUS_SUMMER` (`22`) and `PINNED_GLOBAL_REST_BUS_SUMMER` (`148`) directly in `tests/test_coach_speed_limits.py` with programmatic disjointness & union `== 225` checks, plus 3-class `motorway.urban_limit` parity assertions for the `20` motorway-bearing ProMods non-EU countries (and `GL`/`PS` non-mutation). | ✓ |
| Single unified 225-entry dict in `test_coach_speed_limits.py` | Combine all 225 countries into one alphabetically sorted dict. | |
| External JSON fixture under `tests/` | Store the 170 non-EU pinned tuples in a companion JSON file loaded by the test. | |

**User's choice:** Regional dict split in `test_coach_speed_limits.py` (`55` EU + `22` ProMods Non-EU + `148` Global = `225`).

### Q3: Clean-room Coach `statutory_notes[]` provenance & assertions

| Option | Description | Selected |
|--------|-------------|----------|
| Add clean-room Coach `statutory_notes[]` on all 170 audited files + assert non-empty `statutory_notes` on all 225 | Record a concise primary-statute/limiter rationale in `statutory_notes[]` on every audited non-EU file (incl. explicit heavy-vehicle fallback notes on sparse islands) and assert non-empty `statutory_notes` + `0` taint violations across all 225 files. | ✓ |
| Add `statutory_notes[]` only on files whose `bus` limits changed (plus sparse fallbacks) | Keep unchanged files' diffs minimal and only add notes when values change or fallback applies. | |
| You decide | Follow Phase 12's exact `statutory_notes[]` pattern. | |

**User's choice:** Add clean-room Coach `statutory_notes[]` on all 170 audited files + assert non-empty `statutory_notes` on all 225.

---

## Docs & package metadata copy scope

### Q1: Updating `description.txt` renderers in `src/ets2_realism/package/metadata.py`

| Option | Description | Selected |
|--------|-------------|----------|
| Update `ProMods` & `Combo` `description.txt` only (keep `Core` untouched) | Update `render_promods_description_txt()` (all ProMods `EU+ME+MA+TGS` `motorway.urban_limit` alignment & non-EU statutory Coach limits) and `render_combo_description_txt()` (`225/225` global statutory Coach audit & regional non-EU limiter regimes), leaving `Core` `description.txt` unchanged so Core Workshop payload hashes stay untouched. | ✓ |
| Update all 3 `description.txt` renderers (`Core`, `ProMods`, `Combo`) | Mention the `225/225` global Coach audit across all three renderers. | |
| Keep `package/metadata.py` untouched | Update only `docs/USER_GUIDE.md` §7 and `README.md` in Phase 15. | |

**User's choice:** Update `ProMods` & `Combo` `description.txt` only (keep `Core` untouched).

### Q2: Structure of `docs/USER_GUIDE.md` §7 regional non-EU taxonomy

| Option | Description | Selected |
|--------|-------------|----------|
| Compact 6-region non-EU limiter table + zero-invented-winter-drop policy in `USER_GUIDE.md` §7 | Keep existing EU Policy Pillar table, add a compact 6-region non-EU summary table (ProMods ME/MA/TGS, GCC/IR, East/South/SE Asia, Americas/Caribbean, Sub-Saharan Africa, Oceania) plus a concise bullet explaining zero invented non-EU calendar winter drops & 20-country ProMods non-EU `motorway.urban_limit` parity (no 225-row lookup table; update `test_docs_sync.py` row cap if needed and assert new global tokens). | ✓ |
| Prose bullets only for non-EU regions (no second table) | Keep only the existing 5-row Core Statutory Rules table in `USER_GUIDE.md` §7 and explain non-EU regimes in bullets. | |
| You decide | Format `USER_GUIDE.md` §7 concisely while satisfying `COACH-08` and `tests/test_docs_sync.py`. | |

**User's choice:** Compact 6-region non-EU limiter table + zero-invented-winter-drop policy in `USER_GUIDE.md` §7.

---

## the agent's Discretion

- Regional wave/plan breakdown for auditing the `170` non-European territories during Phase 15 planning.
- Exact statutory note phrasing and primary-statute URL/citation formatting inside `data/laws/countries/*.json` and `data/laws/speed_audit_allowlist.json` (subject to strict `CC BY 4.0` / zero taint rules).
- Exact prose wording of the `ProMods`/`Combo` `description.txt` highlights, `docs/USER_GUIDE.md` §7 regional table, and `README.md` bullet.

## Deferred Ideas

None — discussion stayed within Phase 15 scope.
