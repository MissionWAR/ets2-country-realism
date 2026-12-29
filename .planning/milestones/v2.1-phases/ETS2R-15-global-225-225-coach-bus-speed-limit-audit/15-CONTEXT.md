# Phase 15: Global 225/225 Coach (`bus`) Speed-Limit Audit - Context

**Gathered:** 2026-12-26
**Status:** Ready for planning
**Scope:** Requirements `COACH-05`, `COACH-06`, `COACH-07`, `COACH-08`

<domain>
## Phase Boundary

Phase 15 completes clean-room, primary-statute-verified Summer and Winter M3 Class III belted touring-coach (`bus`) speed limits across all **`170`** remaining non-European territories in `data/laws/countries/*.json` (`ALL_225_ISO2S - AUDITED_EUROPEAN_ISO2S`, completing **`225/225`** total coverage alongside Phase 12's `55` audited European countries). Specifically, it delivers:
- **22 Active Non-European ProMods Territories (`COACH-05`):** Clean-room primary-statute Summer & Winter `bus` speed limits across `AM, AZ, GL` (EU-fringe) + `8` ProMods Middle East (`EG, IL, IQ, JO, LB, PS, SA, SY`) + `4` ProMods Maghreb (`DZ, LY, MA, TN`) + `7` ProMods The Great Steppe (`CN, KG, KZ, MN, TJ, TM, UZ`), enforcing uniform 3-class (`car`/`truck`/`bus`) `motorway.urban_limit == motorway.limit` parity on all `20` motorway-bearing territories and preserving `motorway.urban_limit == local_road.urban_limit` (`50`) on the `2` verified no-motorway territories (`GL`, `PS`).
- **148 Remaining Global Territories (`COACH-06`):** Clean-room primary-statute Summer & Winter `bus` speed limits across `7` GCC/IR/YE + `25` East/South/SE Asia + `34` North/Central America & Caribbean + `14` South America/Atlantic + `52` Sub-Saharan Africa/Western Sahara + `16` Oceania territories, respecting regional non-EU speed-limiter regimes, `mph <= 75` bounds across all `15` non-EU `mph` territories (`AG, BM, BS, DM, FK, GD, KN, KY, LC, LR, PR, TC, US, VC, VG`), zero `speed_unit` flips, and zero invented calendar-based winter coach speed drops outside Europe.
- **225/225 Regression Pins, Clean-Room Allowlist & Taint Gate (`COACH-07`):** Expanded `tests/test_coach_speed_limits.py` pinning all `225/225` Summer & Winter `bus` tuples (`55` European + `22` ProMods Non-EU + `148` Global Rest = `225`), enforcing `bus <= car`, `winter <= summer`, `bus.max_limit == bus.limit`, `mph <= 75`, 3-class `motorway.urban_limit` parity on the `20` ProMods non-EU motorway territories + `GL`/`PS` non-mutation, non-empty clean-room `statutory_notes[]` across all `225` files, exhaustive non-EU `vehicle_class: "bus"` sync in `data/laws/speed_audit_allowlist.json` (zero false-positive `bus` alerts on monthly `osm-speed-audit.yml`), and `ets2-realism audit taint` passing with `0` violations.
- **Synced Global Coach Policy Documentation & Package Metadata (`COACH-08`):** Updated `docs/USER_GUIDE.md` §7 (compact 6-region non-EU limiter summary table, zero-invented-winter-drop policy, 20-country ProMods non-EU parity), `README.md` (single `Coach (\`bus\`)` capability bullet expanded to `225/225`), and `ProMods` + `Combo` `description.txt` renderers in `src/ets2_realism/package/metadata.py` (leaving `Core` `description.txt` untouched for zero Core payload churn), passing `tests/test_docs_sync.py`.

Out of scope for Phase 15 (belongs in Phases 16–18 or explicitly excluded):
- Post-upload Steam Web API smoke probe (`PUB-V2X-01` — **Phase 16**).
- 4-Edition Local ProMods Workshop Auto-Sync (`PMSYNC-01..05` — **Phase 17**).
- Python `3.14` `sysmon` branch coverage, v2.0 advisory fixes, and `2.1.0` version bump (**Phase 18**).
- Copying `CC BY-SA` / `ODbL` OSM speed tables (`westnordost`) or Wikipedia speed tables into `data/laws/countries/` or `data/laws/speed_audit_allowlist.json` (`ETS2R-INV-LICENSE-TAINT`).
- Flipping `speed_unit` (`mph` <-> `kmh`) on any country file (would break `merge/policy.py` `imperial_units` parity), bumping `RealismSnapshot` past `schema_version: 1`, modifying `_ets2_realism_data` bundled file count (`240`), or adding any PyPI dependencies (`uv.lock` stays untouched).

</domain>

<decisions>
## Implementation Decisions

### 1. Non-EU Coach Policy & Speed-Limiter Regimes (`COACH-05`, `COACH-06`)
- **D-01 — Honor True National Statutory Ceilings Outside Europe (No Global `100 km/h` Cap):** EU Directive `2002/85/EC` (`100 km/h`) applies only to Europe; do NOT cap non-EU countries at `100 km/h` where national statutes permit higher touring-coach motorway speeds (e.g., `US` `70 mph` interstates, `IR` `110 km/h` daytime, `PK` NHMP `110 km/h`). When a federal or multi-tier country splits highway limits by province or select toll corridors, model the standard national/representative highway tier (e.g., `CA` `100 km/h` matching `ca.json` `car`, `KR` `100 km/h` standard expressway).
- **D-02 — Statutory Hardware Limiter Wins Globally:** Apply the same statutory-limiter-wins principle used for EU Directive `2002/85/EC` whenever a non-EU nation mandates a statutory physical speed limiter/governor on heavy touring coaches (e.g., `AU` ADR 65/00 `100 km/h`, `SG` LTA/SPF `60 km/h`, `HK` `70 km/h`, `KE`/`TZ`/`UG` EAC PSV `80 km/h`). For split/exempt regimes like India (`MoRTH S.O. 1522(E)` M3 `100 km/h` access-controlled expressway / `90 km/h` 4-lane highway vs `AIS-018` `80 km/h` governor), apply the statutory M3 coach highway ceiling unless the hardware governor explicitly caps M3 touring coaches lower.
- **D-03 — Sovereign-Code Parity for Overseas Departments & Strict Heavy-Vehicle Fallback for Sparse Codes:** Apply sovereign highway codes where legally binding (e.g., French *Code de la Route* in French DOMs `GP, MQ, GF, RE, YT`), apply autonomous local traffic ordinances in self-governing overseas territories (`BM, FK, KY, TC, VG, NC, PF, PM, AW, CW, SX, PR`), and fall back strictly to the national heavy-vehicle (`truck`) or uniform general island limit — never inventing an unverified `bus > truck` uplift — whenever a small-island or developing-nation statute has no separate touring-coach clause, documenting the fallback explicitly in `statutory_notes[]`.
- **D-04 — Freeze `car` and `truck` Limits Across All 170 Non-EU Files (Except `motorway.urban_limit` Parity):** Mirroring Phase 12 `D-07`, keep existing `car` and `truck` `limit` and non-motorway `urban_limit` values frozen across all `170` non-European files so Phase 15 introduces zero unintended `car`/`truck` regressions. Mutate `car`/`truck` **only** for the 3-class `motorway.urban_limit` parity fix in `D-05`. Also enforce `winter == summer` across all non-EU territories unless a primary national statute mandates a fixed calendar-based winter coach speed drop.

### 2. ProMods `motorway.urban_limit` Parity & Borderline Territories (`COACH-05`, `COACH-06`)
- **D-05 — Uniform 3-Class `motorway.urban_limit == motorway.limit` on All 20 Motorway-Bearing Non-EU ProMods Territories:** Mirroring Phase 12 `D-08` (`BY, CY, GE, IE, MD, UA`), align `motorway.urban_limit == motorway.limit` across all three classes (`car`, `truck`, `bus`) in both Summer and Winter on the **20** motorway-bearing non-EU ProMods territories (`AM, AZ, CN, DZ, EG, IL, IQ, JO, KG, KZ, LB, LY, MA, MN, SA, SY, TJ, TM, TN, UZ`) to eliminate ETS2 urban-motorway speed-camera fine traps while preserving `bus <= car`.
- **D-06 — Preserve No-Motorway `motorway.urban_limit == local_road.urban_limit` on `GL` & `PS` Only:** Within the 22 non-EU ProMods territories, treat **`GL`** (Greenland — zero motorways) and **`PS`** (Palestine — no dedicated national motorway network) as verified no-motorway territories, preserving `motorway.urban_limit == local_road.urban_limit` (`50`) across `car`, `truck`, and `bus`.
- **D-07 — Leave All 148 Non-ProMods Global Files' `car`/`truck` `motorway.urban_limit` Untouched:** All `148` non-ProMods global files already enforce `motorway.urban_limit == motorway.limit` across `car`, `truck`, and `bus`. Keep `car` and `truck` untouched on all `148` files, and whenever `bus.motorway.limit` changes during the audit, update `bus.motorway.urban_limit` in lockstep (`bus.motorway.urban_limit == bus.motorway.limit`).

### 3. Allowlist Depth, 225/225 Regression Pins & Provenance (`COACH-07`)
- **D-08 — Exhaustive Read-Only Drift Sync for `data/laws/speed_audit_allowlist.json`:** Mirroring Phase 12 `D-12`, after auditing all `170` non-European files strictly from primary statutes, run read-only `ets2-realism audit osm-speeds` and populate `data/laws/speed_audit_allowlist.json` with clean-room primary-statute `vehicle_class: "bus"` rationales for **every** verified intentional non-EU divergence so monthly `.github/workflows/osm-speed-audit.yml` reports `0` false-positive `bus` alerts. Zero OSM/`ODbL`/`CC BY-SA`/`westnordost`/Wikipedia strings allowed; `ets2-realism audit taint` must pass with `0` violations.
- **D-09 — Regional 3-Dict Pin Architecture in `tests/test_coach_speed_limits.py` (`55 + 22 + 148 = 225`):** Keep `PINNED_EUROPEAN_BUS_SUMMER` (`55`) intact from Phase 12, and add `PINNED_PROMODS_NON_EU_BUS_SUMMER` (`22`) and `PINNED_GLOBAL_REST_BUS_SUMMER` (`148`) directly in `tests/test_coach_speed_limits.py` with programmatic disjointness and completeness assertions (`len(55 | 22 | 148) == 225 == set(laws.keys())`). Add explicit assertions verifying 3-class `motorway.urban_limit == motorway.limit` parity on all `20` motorway-bearing non-EU ProMods territories, `motorway.urban_limit == local_road.urban_limit` preservation on `GL` and `PS`, `motorway.urban_limit == motorway.limit` across all `148` global files, `mph <= 75` across all `19` (`4` EU + `15` non-EU) `mph` territories, and `winter == summer` across non-EU territories (unless statutorily overridden).
- **D-10 — Clean-Room Coach `statutory_notes[]` Across All 170 Audited Files & 225/225 Provenance Assertion:** Record a concise primary-statute / speed-limiter (or explicit heavy-vehicle/general fallback) rationale inside `statutory_notes[]` on every one of the `170` audited non-European `data/laws/countries/<iso2>.json` files, and assert non-empty `statutory_notes` + `0` `ETS2R-INV-LICENSE-TAINT` violations across all `225/225` files in `tests/test_coach_speed_limits.py`.

### 4. Documentation & Package Metadata Copy (`COACH-08`)
- **D-11 — Update `ProMods` & `Combo` `description.txt` Only (Keep `Core` Untouched):** In `src/ets2_realism/package/metadata.py`, update `render_promods_description_txt()` (covering all ProMods `EU + ME + MA + TGS` `motorway.urban_limit` alignment and non-EU statutory Coach limits) and `render_combo_description_txt()` (covering the `225/225` global statutory Coach audit and regional non-EU speed-limiter regimes). Leave `render_description_txt()` (`Core`) untouched so Vanilla+DLC Core canonical SHA-256 hashes incur zero unnecessary Workshop payload churn.
- **D-12 — Compact 6-Region Taxonomy in `docs/USER_GUIDE.md` §7 + `225/225` Bullet in `README.md`:**
  - Expand `docs/USER_GUIDE.md` §7 (`## 7. Coach (\`bus\`) Speed-Limit Policy`) to cover all `225/225` territories (`55` European + `170` non-European), keeping the existing EU Core Statutory Rules table and adding a compact **6-region non-EU speed-limiter summary table** (ProMods ME/MA/TGS, GCC/Iran, East/South/SE Asia, Americas/Caribbean, Sub-Saharan Africa, Oceania) plus concise notes on zero invented non-EU calendar winter drops and 20-country ProMods non-EU `motorway.urban_limit` parity (no duplicated 225-row lookup table).
  - Update the single `Coach (\`bus\`)` capability bullet in `README.md` to reflect full `225/225` global coverage while retaining all existing Phase 12 tokens.
  - Update `tests/test_docs_sync.py` (adjusting the §7 table-row cap cleanly if needed, e.g., `<= 20` vs `<= 15`, and asserting the new global `225`, non-EU limiter, and zero-invented-winter-drop tokens) plus `ProMods`/`Combo` description assertions where tested, keeping `0` taint violations.

### the agent's Discretion
- Regional wave/plan grouping during Phase 15 planning and execution (e.g., 4–5 focused plans: Wave 1 ProMods non-EU `22` territories, Wave 2 GCC/Asia `32`, Wave 3 Americas/Caribbean `48`, Wave 4 Africa/Oceania `68`, Wave 5 Allowlist + `225/225` Pins + Docs/Metadata — or similar clean batches).
- Exact statutory note phrasing and primary-statute URL/citation formatting inside `data/laws/countries/*.json` `sources[]` / `statutory_notes[]` and `data/laws/speed_audit_allowlist.json` `statutory_rationale` (subject to strict `CC BY 4.0` / zero taint rules and deterministic `serialize_registry_json_bytes` formatting).
- Exact wording of the updated `ProMods` / `Combo` `description.txt` highlights, `docs/USER_GUIDE.md` §7 regional table prose, and `README.md` bullet.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing Phase 15:**

### Project & Milestone Specs
- `.planning/PROJECT.md` — Core value, v2.1 global Coach audit goal, clean-room `MIT` / `CC BY 4.0` provenance, and Out-of-Scope boundaries (`RealismSnapshot` v1 compatibility, zero `CC BY-SA` taint, zero new PyPI deps).
- `.planning/REQUIREMENTS.md` — Requirements `COACH-05`, `COACH-06`, `COACH-07`, `COACH-08` and explicit v2.1 Out-of-Scope constraints.
- `.planning/ROADMAP.md` — Phase 15 goal, 4 success criteria, and pre-plan statutory research directive.
- `.planning/STATE.md` — Locked v2.1 architectural decisions (`55 + 170 = 225` programmatic derivation).

### Prior Phase & v2.1 Research Blueprints
- `.planning/milestones/v2.0-phases/ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit/12-CONTEXT.md` — Phase 12 locked European Coach decisions (`D-01`–`D-15`) that Phase 15 mirrors and extends globally.
- `.planning/research/SUMMARY.md` — Executive summary and Phase 15 cross-research reconciliations (`55 + 170 = 225`, ProMods `motorway.urban_limit` scope).
- `.planning/research/FEATURES.md` — Section 3 & verified 10-region partition of all `170` unaudited non-European territories (`74` `bus == truck`, `15` non-EU `mph`, `22` ProMods `motorway.urban_limit` diffs, regional statutory patterns).
- `.planning/research/PITFALLS.md` — Pitfall 7 (`170` vs `169` off-by-one, `20` ProMods `motorway.urban_limit` traps, `74` `bus == truck` placeholders, `imperial_units` parity, and `ETS2R-INV-LICENSE-TAINT`).

### Existing Source, Data & Test Files
- `data/laws/countries/*.json` — All `225` per-country statutory law JSON files (`55` Phase 12 audited European + `170` Phase 15 target non-European).
- `data/laws/speed_audit_allowlist.json` — Clean-room statutory allowlist (`schema_version: 1`, currently `33` EU `bus` entries + `11` `car` entries, `0` non-EU entries).
- `src/ets2_realism/registry/models.py` & `src/ets2_realism/registry/loader.py` — `CountryLawRecord` schema (`statutory_notes`, `sources`) and deterministic `serialize_registry_json_bytes()` formatter.
- `src/ets2_realism/audit/osm_speeds.py` & `src/ets2_realism/audit/taint.py` — Quarantined read-only `westnordost` drift auditor and `scan_repo_and_artifacts_for_taint()`.
- `src/ets2_realism/package/metadata.py` — `render_description_txt()`, `render_promods_description_txt()`, and `render_combo_description_txt()`.
- `docs/USER_GUIDE.md` §7 & `README.md` — Coach (`bus`) Speed-Limit Policy documentation targets.
- `tests/test_coach_speed_limits.py`, `tests/test_docs_sync.py`, `tests/test_license_taint_gate.py`, `tests/test_wheel_packaging.py`, `tests/test_registry_contracts.py`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/ets2_realism/registry/loader.py` — `load_law_registry()`, `validate_law_registry()`, and `serialize_registry_json_bytes()` enforce strict Pydantic schema validation and deterministic UTF-8 no-BOM LF sorted JSON (`indent=2, sort_keys=True, ensure_ascii=False`) across all `225` country JSON files.
- `src/ets2_realism/audit/taint.py` (`scan_repo_and_artifacts_for_taint()`) & `src/ets2_realism/validate/invariants.py` (`FORBIDDEN_LICENSE_TAINT_PATTERNS`) — Enforce zero `openstreetmap`, `osm`, `ODbL`, `CC BY-SA`, `westnordost`, `GlobalPetrolPrices`, `MyLPG`, or `IEA` leakage across `data/laws/`, docs, and built packages.
- `tests/test_coach_speed_limits.py` — Already provides `_collect_coach_invariant_violations()`, `AUDITED_EUROPEAN_ISO2S` (`55` unique European countries), `PINNED_EUROPEAN_BUS_SUMMER`, `PINNED_EUROPEAN_BUS_WINTER_OVERRIDES`, negative sensitivity checks, SII round-trip tests, and taint verification.
- `tests/conftest.py` (`session_law_registry`, `session_baselines`) — Fast session-scoped fixtures for offline invariant and synthesis verification.

### Established Patterns & Empirical Baseline (Verified on HEAD)
- **Exact Territory Partition (`55 + 170 = 225`):**
  - `55` Phase 12 audited European territories (`36` Vanilla+DLC + `20` ProMods EU overlapping on `XK`).
  - `22` non-EU ProMods territories (`AM, AZ, GL` EU-fringe + `EG, IL, IQ, JO, LB, PS, SA, SY` PM ME + `DZ, LY, MA, TN` PM MA + `CN, KG, KZ, MN, TJ, TM, UZ` PM TGS) — **every single non-EU file with `motorway.urban_limit != motorway.limit` is in this exact 22-country set**.
  - `148` remaining global territories (`7` GCC/IR/YE + `25` East/South/SE Asia + `34` North/Central America & Caribbean + `14` South America/Atlantic + `52` Sub-Saharan Africa/Western Sahara + `16` Oceania) — **all 148 already have `motorway.urban_limit == motorway.limit`** across `car`, `truck`, and `bus`.
- **Current 170-File Telemetry:** `74/170` currently copy `bus == truck`, `96/170` have `bus != truck`, `0/170` have `bus == car`, `0/170` have Summer/Winter diffs, `0/170` have `slow_road`, and `15/170` use `speed_unit: "mph"` (`AG, BM, BS, DM, FK, GD, KN, KY, LC, LR, PR, TC, US, VC, VG`).
- **Existing Doc Sync Guard (`tests/test_docs_sync.py:479`):** `test_docs_document_coach_bus_speed_limit_policy_and_stay_taint_free()` currently enforces `len(table_rows) <= 15` in `docs/USER_GUIDE.md` §7 and `len(coach_bullets) == 1` in `README.md`, plus mandatory Phase 12 tokens and zero taint. Updating §7 with a 6-region non-EU table fits right at ~15 rows (or cleanly `<= 20` if adjusted in `test_docs_sync.py`).
- **Zero Pipeline or Packaging Churn:** `data/laws/countries/*.json` feeds directly into `RealismSnapshot` v1 (`schema_version: 1`) and `package promods` / `compose-local` without code changes; keeping `render_description_txt()` (`Core`) untouched preserves zero Core Workshop SHA-256 delta, and `_ets2_realism_data` bundled file count remains `240` (`tests/test_wheel_packaging.py`).

### Integration Points
- `data/laws/countries/<iso2>.json` (`170` non-European files) — Audited Summer & Winter `bus` speed limits, `statutory_notes[]`, primary `sources[]`, and 3-class `motorway.urban_limit == motorway.limit` on the `20` motorway-bearing non-EU ProMods territories.
- `data/laws/speed_audit_allowlist.json` — Clean-room non-EU `vehicle_class: "bus"` entries sorted deterministically (`iso2`, `vehicle_class`, `lane_speed_class`, `field`).
- `tests/test_coach_speed_limits.py` — `PINNED_PROMODS_NON_EU_BUS_SUMMER` (`22`), `PINNED_GLOBAL_REST_BUS_SUMMER` (`148`), `225/225` completeness & `statutory_notes` provenance assertions, and ProMods non-EU 3-class `motorway.urban_limit` parity + `GL`/`PS` non-mutation tests.
- `src/ets2_realism/package/metadata.py` — Updated `render_promods_description_txt()` and `render_combo_description_txt()` (Core `render_description_txt()` untouched).
- `docs/USER_GUIDE.md` §7, `README.md`, and `tests/test_docs_sync.py` (+ any metadata copy tests in `tests/test_package_builder.py` / `tests/test_promods_*.py` / `tests/test_compose_local.py`).

</code_context>

<specifics>
## Specific Ideas

- Keep every modified `data/laws/countries/*.json` serialized deterministically via `serialize_registry_json_bytes()` (UTF-8 no-BOM LF, `indent=2, sort_keys=True, ensure_ascii=False`) and confirm `tests/test_wheel_packaging.py` stays green (`240` bundled files unchanged).
- Phrase every `statutory_notes[]` entry and `data/laws/speed_audit_allowlist.json` `statutory_rationale` strictly in terms of national road-traffic statutes, mandatory national speed-governor regulations, UNECE/GCC/SADC/EAC frameworks, or WHO road-safety tables — zero OSM/`ODbL`/`CC BY-SA`/`westnordost`/Wikipedia keywords.
- Verify whether any existing tests in `tests/test_registry_contracts.py`, `tests/test_global_registry_expansion.py`, `tests/test_promods_*.py`, or `tests/test_compose_local.py` assert pre-audit non-EU `bus` or ProMods `motorway.urban_limit` values, and update them cleanly in sync with the verified statutory limits.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within Phase 15 scope.

</deferred>

---

*Phase: 15-global-225-225-coach-bus-speed-limit-audit*
*Context gathered: 2026-12-26*
