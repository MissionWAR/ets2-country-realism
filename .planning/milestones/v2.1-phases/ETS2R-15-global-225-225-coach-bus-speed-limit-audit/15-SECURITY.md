---
phase: "15"
slug: "global-225-225-coach-bus-speed-limit-audit"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 2
created: "2026-12-27"
---

# Phase 15 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| External statutory research → `data/laws/countries/*.json` | Untrusted external traffic-law references cross into canonical CC BY 4.0 registry files compiled into distributed snapshots and ETS2 packages (`15-01`–`15-04`) | Speed limits, `statutory_notes[]`, clean-room provenance metadata |
| `data/laws/countries/*.json` → `RealismSnapshot` / ProMods SII synthesis | Registry speed tuples directly generate ETS2 `speed_limits.sii` enforcing in-game speed-camera limits (`15-01`) | Summer/Winter `car`/`truck`/`bus` speed tuples & `motorway.urban_limit` |
| `data/laws/countries/*.json` (`speed_unit`) → `merge/policy.py` (`imperial_units`) | Imperial unit flags control ETS2 speed-limit unit interpretation during map-combo merging (`15-03`) | `speed_unit` (`kmh`/`mph`), `imperial_units` parity guard |
| Read-only `westnordost` OSM drift output → `data/laws/speed_audit_allowlist.json` | Quarantined ODbL/CC BY-SA advisory output is inspected by operator; clean-room primary-statute rationales cross the boundary with zero license taint (`15-05`) | Clean-room `statutory_rationale` strings (`130` entries) |
| `data/laws/` → `_ets2_realism_data` wheel bundle (`tests/test_wheel_packaging.py`) | Bundled data files ship inside standalone wheel distributions (`15-05`) | `240` bundled clean-room JSON data files |
| `src/ets2_realism/package/metadata.py` → Workshop `description.txt` (`Core`, `ProMods`, `Combo`) | Package metadata text is hashed into Workshop canonical manifests and published to Steam Workshop (`15-06`) | Deterministic UTF-8 no-BOM LF `description.txt` payloads |
| `docs/USER_GUIDE.md` & `README.md` → Public repository documentation | Public MIT / CC BY 4.0 documentation scanned by license-taint and doc-sync CI gates (`15-06`) | Public policy documentation and regional limiter tables |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-15-01 | Tampering | `data/laws/countries/*.json` (22 ProMods Non-EU `statutory_notes[]`, `sources[]`) | high | mitigate | `src/ets2_realism/audit/taint.py` (`audit taint`: `0` violations across `233` files), `validate/invariants.py` (`test_license_taint_gate.py:268-296`), `test_coach_speed_limits.py:826-830`, `SOURCE_CHANGES=[]` | closed |
| T-15-02 | Tampering | `data/laws/countries/{gl,ps}.json` & 20 motorway ProMods files (`car`/`truck` freeze & `motorway.urban_limit`) | medium | mitigate | Frozen Pydantic `CountryLawRecord` (`registry/models.py:24-99`), `validate_law_registry()` (`0` issues), `test_coach_speed_limits.py:124-198,800-883`, `CAR_TRUCK_UNEXPECTED=[]` | closed |
| T-15-03 | Tampering | `data/laws/countries/*.json` (32 GCC/Asia `statutory_notes[]`) | high | mitigate | `audit/taint.py` (`0` violations), `validate/invariants.py` via `test_license_taint_gate.py:268-296`, `test_coach_speed_limits.py:1032-1042` (`170/170` non-EU `Coach (bus):` notes) | closed |
| T-15-04 | Tampering | `data/laws/countries/*.json` (32 GCC/Asia schema, `car`/`truck` freeze, `IN` `mw.u` lockstep) | medium | mitigate | `registry/models.py:24-99`, `registry/loader.py:202-455` (`0` issues), `test_registry_contracts.py:141-190`, `test_coach_speed_limits.py:348,966-1097`, `CAR_TRUCK_UNEXPECTED=[]` | closed |
| T-15-05 | Tampering | `data/laws/countries/*.json` (48 Americas/Caribbean `statutory_notes[]`) | high | mitigate | `audit/taint.py` (`0` violations), `validate/invariants.py` via `test_license_taint_gate.py:268-296`, `test_coach_speed_limits.py:1032-1042` | closed |
| T-15-06 | Tampering | 14 Americas `mph` territories (`speed_unit` & `<= 75 mph` bound) + `DM`/`VC`/`AR` `mw.u` lockstep | medium | mitigate | Runtime merge guard `merge/policy.py:239-250`, exact 19-`mph` set (`test_global_registry_expansion.py:669-695`), `<= 75 mph` + negative `76`/`80` tests (`test_coach_speed_limits.py:491-505,650-660,1004-1030`), `UNIT_FLIPS=[]` | closed |
| T-15-07 | Tampering | `data/laws/countries/*.json` (68 Africa/Oceania `statutory_notes[]`) | high | mitigate | `audit/taint.py` (`0` violations), `validate/invariants.py` via `test_license_taint_gate.py:268-296`, `test_coach_speed_limits.py:1032-1042` | closed |
| T-15-08 | Tampering | `yt.json` `mw.u` lockstep, `lr.json` `speed_unit == "mph"`, and `car`/`truck` freeze across 68 files | medium | mitigate | `registry/models.py:24-99`, `registry/loader.py:202-455` (`0` issues), `test_global_registry_expansion.py:669-695`, `test_coach_speed_limits.py:280,364,399,433,966-1097`, `UNIT_FLIPS=[]` | closed |
| T-15-09 | Tampering | `data/laws/speed_audit_allowlist.json` (`statutory_rationale` strings) | high | mitigate | Strict `SpeedAuditAllowlist` (`audit/models.py:15-55`, `extra="forbid"`, unique sorted keys), `audit/osm_speeds.py:130-137`, `test_audit_osm_speeds.py:209-350`, `test_license_taint_gate.py:268-296` | closed |
| T-15-10 | Tampering | `tests/test_coach_speed_limits.py` (3-dict completeness) & `_ets2_realism_data` wheel count (`240`) | medium | mitigate | Pairwise-disjoint `55 + 22 + 148 == 225` partition + 225-country snapshot round-trip + `WR-02` `bus==0` guard (`test_coach_speed_limits.py:471-489,607-624,966-1097`), `test_wheel_packaging.py` (`240` bundled files) | closed |
| T-15-11 | Tampering | `src/ets2_realism/package/metadata.py` (`render_description_txt()` Core non-mutation & volatile timestamp guard) | medium | mitigate | `_COACH_POLICY_HIGHLIGHT` & `render_description_txt()` byte-identical vs `d5b38c1`; `test_package_icons_metadata.py:206-235,303-305,334-335` no-volatile-token & Core exclusion guards | closed |
| T-15-12 | Repudiation | `docs/USER_GUIDE.md` §7, `README.md`, `render_promods_description_txt()`, `render_combo_description_txt()` | high | mitigate | `check_license_taint_bytes()` in `test_package_icons_metadata.py:67-76,306,336` and `test_docs_sync.py:456-523`; `ets2-realism audit taint --json` (`0` violations across `233` files) | closed |
| T-15-SC | Tampering | Supply chain (`npm`/`pip`/`cargo` installs across Plans `15-01`–`15-06`) | high | mitigate | Zero package installs in Phase 15; `git diff d5b38c1..HEAD -- uv.lock pyproject.toml` empty (`0` bytes changed) | closed |

*Status: open · closed · open — below medium threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

No accepted risks. All 13 declared threats carry `mitigate` disposition and are verified `closed` at ASVS Level 2.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-27 | 13 | 13 | 0 | gsd-security-auditor (ASVS L2) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-27
