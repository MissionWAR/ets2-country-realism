# Phase 15: Global 225/225 Coach (`bus`) Speed-Limit Audit - Pattern Map

**Mapped:** 2026-12-26
**Files analyzed:** 12 file targets (`170` non-European JSON files across 3 groups + `1` allowlist + `1` Python renderer + `2` docs + `5` test suites)
**Analogs found:** 12 / 12

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `data/laws/countries/<iso2>.json` (20 motorway-bearing ProMods Non-EU: `AM, AZ, CN, DZ, EG, IL, IQ, JO, KG, KZ, LB, LY, MA, MN, SA, SY, TJ, TM, TN, UZ`) | config (statutory registry) | file-I/O (batch) | `data/laws/countries/ua.json` (before-state: `kz.json`) | exact |
| `data/laws/countries/{gl,ps}.json` (2 no-motorway ProMods Non-EU: `GL`, `PS`) | config (statutory registry) | file-I/O (batch) | `data/laws/countries/fo.json` (before-state: `gl.json`) | exact |
| `data/laws/countries/<iso2>.json` (148 remaining global territories: 133 `kmh` incl. 5 French DOMs + 15 `mph`) | config (statutory registry) | file-I/O (batch) | `data/laws/countries/fr.json` (`kmh`/DOM), `data/laws/countries/gb.json` (`mph`), `data/laws/countries/in.json` | exact |
| `data/laws/speed_audit_allowlist.json` | config (curated allowlist) | file-I/O | `data/laws/speed_audit_allowlist.json` (Phase 12 EU `bus` entries) | exact |
| `src/ets2_realism/package/metadata.py` | utility (metadata renderer) | transform | `src/ets2_realism/package/metadata.py` (existing ProMods/Combo renderers) | exact |
| `docs/USER_GUIDE.md` (§7) | config (documentation) | file-I/O | `docs/USER_GUIDE.md` lines 416-444 (existing Phase 12 §7) | exact |
| `README.md` (Coach capability bullet) | config (documentation) | file-I/O | `README.md` line 27 (existing Phase 12 bullet) | exact |
| `tests/test_coach_speed_limits.py` | test | batch | `tests/test_coach_speed_limits.py` (Phase 12 55-country pins & invariants) | exact |
| `tests/test_audit_osm_speeds.py` | test | file-I/O | `tests/test_audit_osm_speeds.py` lines 224-285 | exact |
| `tests/test_license_taint_gate.py` | test | file-I/O | `tests/test_license_taint_gate.py` lines 267-292 | exact |
| `tests/test_docs_sync.py` | test | file-I/O | `tests/test_docs_sync.py` lines 456-515 | exact |
| `tests/test_package_icons_metadata.py` | test | transform | `tests/test_package_icons_metadata.py` lines 58-78, 290-324 | exact |

## Pattern Assignments

### `data/laws/countries/<iso2>.json` — 20 Motorway-Bearing ProMods Non-EU Territories (config, file-I/O)

**Analog:** `data/laws/countries/ua.json` (Phase 12 `D-08` ProMods EU 3-class `motorway.urban_limit == motorway.limit` parity model)
**Target before-state reference:** `data/laws/countries/kz.json` (currently has `motorway.urban_limit: 60` across `car`/`truck`/`bus`)

**Canonical JSON header & `statutory_notes[]` pattern** (`data/laws/countries/ua.json` lines 1-20):
```json
{
  "currency": "UAH",
  "driving_tired_offence": true,
  "ets2_slug": "ukraine",
  "iana_timezone": "Europe/Kyiv",
  "iso2": "UA",
  "iso3": "ukr",
  "mass_limit_per_axle_count": [
    18000,
    25000,
    36000,
    40000
  ],
  "sources": [
    "https://zakon.rada.gov.ua/"
  ],
  "speed_unit": "kmh",
  "statutory_notes": [
    "Ukraine Traffic Rules (PDR Ukraine p. 12.6(g)): year-round DRL outside built-up areas since Oct 2023; 50 km/h urban, 90/110/130 km/h cars, 70/90/90 km/h trucks, 50/90/90/90 km/h touring coaches; motorway urban_limit aligned to motorway limit (130/90/90 km/h across car/truck/bus)."
  ],
```

**3-class `motorway.urban_limit == motorway.limit` parity pattern** (`data/laws/countries/ua.json` lines 21-93 — mirror identically into both `"summer"` and `"winter"` since non-EU has zero statutory calendar winter drops per D-04/D-05):
```json
  "summer": {
    "lights_mandatory": true,
    "speed_limits": {
      "bus": [
        {
          "lane_speed_class": "local_road",
          "limit": 90,
          "max_limit": 90,
          "uncommon": null,
          "urban_limit": 50
        },
        {
          "lane_speed_class": "expressway",
          "limit": 90,
          "max_limit": 90,
          "uncommon": null,
          "urban_limit": 50
        },
        {
          "lane_speed_class": "motorway",
          "limit": 90,
          "max_limit": 90,
          "uncommon": null,
          "urban_limit": 90
        }
      ],
      "car": [
        { "lane_speed_class": "local_road", "limit": 90, "max_limit": null, "uncommon": null, "urban_limit": 50 },
        { "lane_speed_class": "expressway", "limit": 110, "max_limit": null, "uncommon": null, "urban_limit": 50 },
        { "lane_speed_class": "motorway", "limit": 130, "max_limit": null, "uncommon": null, "urban_limit": 130 }
      ],
      "truck": [
        { "lane_speed_class": "local_road", "limit": 70, "max_limit": 70, "uncommon": null, "urban_limit": 50 },
        { "lane_speed_class": "expressway", "limit": 90, "max_limit": 90, "uncommon": null, "urban_limit": 50 },
        { "lane_speed_class": "motorway", "limit": 90, "max_limit": 90, "uncommon": null, "urban_limit": 90 }
      ]
    }
  },
```

**Validation / Serialization pattern:** Mutate via `CountryLawRecord.model_copy()` and write back strictly with `serialize_registry_json_bytes(record)` (`src/ets2_realism/registry/loader.py` lines 31-35) — keys sorted alphabetically, 2-space indent, UTF-8 no-BOM LF, `bus.max_limit == bus.limit`, `car.max_limit is None`, `car`/`truck` non-motorway lanes frozen (D-04).

---

### `data/laws/countries/{gl,ps}.json` — 2 No-Motorway ProMods Non-EU Territories (config, file-I/O)

**Analog:** `data/laws/countries/fo.json` (Phase 12 ProMods EU no-motorway analog preserving `motorway.urban_limit == local_road.urban_limit == 50`)
**Target before-state reference:** `data/laws/countries/gl.json` (lines 21-93 already hold `urban_limit: 50` on all 3 classes' `motorway` lanes)

**No-motorway preservation pattern** (`data/laws/countries/fo.json` lines 21-46):
```json
  "summer": {
    "lights_mandatory": true,
    "speed_limits": {
      "bus": [
        {
          "lane_speed_class": "local_road",
          "limit": 80,
          "max_limit": 80,
          "uncommon": null,
          "urban_limit": 50
        },
        {
          "lane_speed_class": "expressway",
          "limit": 80,
          "max_limit": 80,
          "uncommon": null,
          "urban_limit": 50
        },
        {
          "lane_speed_class": "motorway",
          "limit": 80,
          "max_limit": 80,
          "uncommon": null,
          "urban_limit": 50
        }
      ],
```

**Note (D-06):** Only append/update the clean-room `Coach (bus): ...` statutory note in `statutory_notes[]` on `gl.json` and `ps.json`; NEVER align `motorway.urban_limit` away from `50` on either file.

---

### `data/laws/countries/<iso2>.json` — 148 Remaining Global Territories (config, file-I/O)

**Analogs:**
- `data/laws/countries/fr.json` (exact sovereign parity analog for French DOMs `GP, MQ, GF, RE, YT` and `kmh` files where `motorway.urban_limit == motorway.limit`)
- `data/laws/countries/gb.json` (exact `mph` analog for the `15` non-EU `mph` territories `AG, BM, BS, DM, FK, GD, KN, KY, LC, LR, PR, TC, US, VC, VG` enforcing `mph <= 75` and zero `speed_unit` flips)
- `data/laws/countries/in.json` (existing non-EU target sample showing pre-audit `motorway.urban_limit == motorway.limit` across all 3 classes)

**French sovereign DOM parity pattern** (`data/laws/countries/fr.json` lines 16-47):
```json
  "speed_unit": "kmh",
  "statutory_notes": [
    "Code de la route R413-2 & R413-8 (dry weather default): cars 80/110/130, trucks >12t 80/80/90, buses 80/90/100 km/h.",
    "No general clear-daytime headlight mandate in France; preserves 44t domestic axle limit."
  ],
  "summer": {
    "lights_mandatory": false,
    "speed_limits": {
      "bus": [
        { "lane_speed_class": "local_road", "limit": 80, "max_limit": 80, "uncommon": null, "urban_limit": 50 },
        { "lane_speed_class": "expressway", "limit": 90, "max_limit": 90, "uncommon": null, "urban_limit": 50 },
        { "lane_speed_class": "motorway", "limit": 100, "max_limit": 100, "uncommon": null, "urban_limit": 100 }
      ],
```

**`mph` registry record pattern** (`data/laws/countries/gb.json` lines 17-48):
```json
  "speed_unit": "mph",
  "statutory_notes": [
    "Imperial mph units (imperial_units: true): RTRA 1984 Sch. 6 / Highway Code Rule 124 cars 60/70/70 mph, >7.5t HGV 50/60/60 mph, >12m touring coaches 50/60/60 mph (urban 30 mph, 100 km/h ~62 mph mandatory speed limiter).",
    "No general clear-daytime headlight mandate; preserves 44t 6-axle limit."
  ],
  "summer": {
    "lights_mandatory": false,
    "speed_limits": {
      "bus": [
        { "lane_speed_class": "local_road", "limit": 50, "max_limit": 50, "uncommon": null, "urban_limit": 30 },
        { "lane_speed_class": "expressway", "limit": 60, "max_limit": 60, "uncommon": null, "urban_limit": 30 },
        { "lane_speed_class": "motorway", "limit": 60, "max_limit": 60, "uncommon": null, "urban_limit": 60 }
      ],
```

**Lockstep rule (D-04, D-07):** Keep `car` and `truck` untouched across all `148` files; whenever mutating `bus.motorway.limit` (e.g., `IN 90->100`, `AR 90->100`, `DM 35->30`, `VC 30->25`, `YT 80->90`), update `bus.motorway.urban_limit = bus.motorway.limit` and `bus.motorway.max_limit = bus.motorway.limit` in both `"summer"` and `"winter"`.

---

### `data/laws/speed_audit_allowlist.json` (config, file-I/O)

**Analog:** `data/laws/speed_audit_allowlist.json` (Phase 12 European `bus` entries, lines 1-60 & 345-357) + Pydantic DTO `src/ets2_realism/audit/models.py` (lines 14-53)

**Entry schema & deterministic sort pattern** (`data/laws/speed_audit_allowlist.json` lines 1-24, 345-357):
```json
{
  "entries": [
    {
      "field": "limit",
      "iso2": "AL",
      "lane_speed_class": "expressway",
      "statutory_rationale": "Albanian Road Code (Kodi Rrugor, Law No. 8378/1998 Art. 140(3)(f)) sets a 90 km/h primary interurban expressway ceiling for touring coaches (aligned >= truck 80 km/h).",
      "vehicle_class": "bus",
      "verified_date": "2026-12-13"
    },
    ...
    {
      "field": "limit",
      "iso2": "XK",
      "lane_speed_class": "expressway",
      "statutory_rationale": "Kosovo Law on Road Traffic Rules (Law No. 08/L-186 Art. 54(2)) permits touring coaches up to 100 km/h on expressways (motoristradë) and motorways (autostradë).",
      "vehicle_class": "bus",
      "verified_date": "2026-12-13"
    }
  ],
  "schema_version": 1
}
```

**Sorting & Pydantic validation contract** (`src/ets2_realism/audit/models.py` lines 15-53):
```python
class SpeedAuditAllowlistEntry(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    iso2: str = Field(pattern=r"^[A-Z]{2}$")
    vehicle_class: VehicleSpeedClass
    lane_speed_class: LaneSpeedClass
    field: SpeedField
    statutory_rationale: str = Field(min_length=1)
    verified_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")

    def match_key(self) -> tuple[str, VehicleSpeedClass, LaneSpeedClass, SpeedField]:
        return (self.iso2, self.vehicle_class, self.lane_speed_class, self.field)
```
Entries MUST be sorted ascending by `entry.match_key()` (`(iso2, vehicle_class, lane_speed_class, field)`), serialized via `serialize_registry_json_bytes(allowlist)`, contain zero duplicate keys, preserve all `11` `car` + `33` EU `bus` entries untouched, and carry zero forbidden taint strings (`ETS2R-INV-LICENSE-TAINT`).

---

### `src/ets2_realism/package/metadata.py` (utility, transform)

**Analog:** `src/ets2_realism/package/metadata.py` (self-extension, lines 26-37, 208-307)

**Imports & module constants pattern** (lines 1-37):
```python
"""Workshop and local Core package metadata renderers (versions.sii, manifest.sii, description)."""

from __future__ import annotations

from typing import Final

from ets2_realism.registry.models import Season
from ets2_realism.sii.format import format_sii_string
from ets2_realism.sii.hygiene import serialize_sii_text, validate_sii_hygiene
...
_COACH_POLICY_HIGHLIGHT: Final[str] = (
    "- Touring-coach (bus) policy: models M3 Class III belted coaches with Tempo-100\n"
    "  recognition where statutory, mandatory EU Directive 2002/85/EC 100 km/h limiter,\n"
    "  UK >12m 60 mph motorway cap, and seasonal Winter reductions in Finland (100 -> 80\n"
    "  expressway) and Estonia (100 -> 90 expressway/motorway).\n"
)
_PROMODS_COACH_POLICY_HIGHLIGHT: Final[str] = (
    "- Touring-coach (bus) policy: models M3 Class III belted coaches with Tempo-100\n"
    "  recognition, EU Directive 2002/85/EC 100 km/h limiter, UK >12m 60 mph motorway,\n"
    "  seasonal Winter reductions in Finland and Estonia, and European ProMods\n"
    "  motorway.urban_limit alignment across car, truck, and bus.\n"
)
```

**Core non-mutation & ProMods/Combo wiring pattern** (lines 179-185, 241-247, 290-296):
- **DO NOT TOUCH** `_COACH_POLICY_HIGHLIGHT` or `render_description_txt()` (lines 26-31, 147-205) — keeps Vanilla+DLC Core canonical SHA-256 hashes unchanged (D-11).
- Update `_PROMODS_COACH_POLICY_HIGHLIGHT` (consumed at line 245 inside `render_promods_description_txt()`).
- Add `_COMBO_COACH_POLICY_HIGHLIGHT: Final[str]` and substitute it at line 294 inside `render_combo_description_txt()` (replacing `{_COACH_POLICY_HIGHLIGHT}`), retaining all required tokens in `_COACH_POLICY_REQUIRED_TOKENS` (`M3 Class III`, `Tempo-100`, `100 km/h`, `2002/85/EC`, `60 mph`, `Finland`, `Estonia`), zero volatile ISO dates (`YYYY-MM-DD`) or version strings (`1.62-YYYY.WW`), and passing `serialize_sii_text(body)`.

---

### `docs/USER_GUIDE.md` (§7) (config / documentation, file-I/O)

**Analog:** `docs/USER_GUIDE.md` lines 416-444 (existing Phase 12 §7 layout)

**Section heading, compact table & concise bullet pattern** (lines 416-444):
```markdown
## 7. Coach (`bus`) Speed-Limit Policy

ETS2 Country Realism models the `bus` vehicle class consistently as a modern **M3 Class III belted touring coach** (all seats fitted with seatbelts, zero standing passengers) across all **36 Vanilla + DLC** countries and **20 European ProMods** territories. Every per-country Summer and Winter limit lives in a single canonical source under `data/laws/countries/` (`55` unique European JSON files — intentionally not duplicated here as a 56-row lookup table).

### Core Statutory Rules

| Policy Pillar | Applied Rule | Scope & Statutory Basis |
| --- | --- | --- |
| **EU Speed Limiter** | `100 km/h` motorway ceiling | ... |
...

### Key Vanilla + DLC and European ProMods Fixes
- ...
```

**Extension pattern (D-12):** Update intro to cover all **`225/225`** territories (`55` European + `170` non-European, still pointing to `data/laws/countries/` without duplicating a 225-row table), preserve the existing 5-row EU Core Statutory Rules table (`7` Markdown table lines), add a compact **6-region non-EU speed-limiter summary table** (`8` Markdown table lines -> `15` total table lines, cleanly within `<= 20`), and add concise notes on zero invented non-EU calendar winter drops and 20-country ProMods non-EU 3-class `motorway.urban_limit` parity (plus `GL`/`PS` no-motorway preservation). Retain all existing Phase 12 required tokens and keep zero taint markers.

---

### `README.md` (config / documentation, file-I/O)

**Analog:** `README.md` line 27 (existing single Coach capability bullet under `### Key Technical Capabilities`)

**Single-bullet capability pattern** (`README.md` line 27):
```markdown
- **Verified Touring-Coach (`bus`) Speed-Limit Policy:** Models M3 Class III belted touring coaches across all **36** Vanilla + DLC countries and **20** European ProMods territories with Tempo-100 recognition where statutory, EU Directive `2002/85/EC` `100 km/h` speed-limiter enforcement, UK `>12m` `60 mph` motorway ceiling, and seasonal Summer/Winter reductions in Finland and Estonia — see [Coach (`bus`) Speed-Limit Policy](docs/USER_GUIDE.md#7-coach-bus-speed-limit-policy).
```

**Extension pattern (D-12):** Keep **exactly 1** bullet matching `"- "` and `"Coach (`bus`)"` under `### Key Technical Capabilities` (`tests/test_docs_sync.py:490-493`), expand coverage wording to **`225/225`** global territories (`55` European + `170` non-European with regional non-EU speed-limiter regimes and zero invented non-EU winter drops), and retain every existing Phase 12 token (`M3 Class III`, `Tempo-100`, `2002/85/EC`, `60 mph`, `Finland`, `Estonia`, `docs/USER_GUIDE.md#7-coach-bus-speed-limit-policy`).

---

### `tests/test_coach_speed_limits.py` (test, batch)

**Analog:** `tests/test_coach_speed_limits.py` (existing Phase 12 55-country pins, parity assertions, and invariants, lines 1-598)

**Imports & module constants pattern** (lines 1-91):
```python
from __future__ import annotations

from collections.abc import Mapping
from typing import Final

from ets2_realism.audit.taint import scan_repo_and_artifacts_for_taint
from ets2_realism.package.synthesize import synthesize_speed_limits_sii
from ets2_realism.registry.models import (
    CountryLawRecord,
    LaneSpeedOverride,
    LawRegistryBundle,
    RoadVehicleClass,
    Season,
)
from ets2_realism.registry.snapshot import build_realism_snapshot
from ets2_realism.sii.speed_limits import LaneSpeedRule, parse_speed_limits
from tests._fixtures import REPO_ROOT, SessionBaselines

PROMODS_EU_MOTORWAY_6_EXPECTED_MWU: Final[dict[str, tuple[int, int, int]]] = {
    "BY": (120, 90, 100),
    "CY": (100, 80, 100),
    ...
}
PROMODS_EU_MICROSTATE_13_ISO2S: Final[frozenset[str]] = frozenset({ ... })
```

**Pin dict & assertion structure** (lines 93-163, 417-513):
- Keep `PINNED_EUROPEAN_BUS_SUMMER` (`55`) and `PINNED_EUROPEAN_BUS_WINTER_OVERRIDES` (`{"EE", "FI"}`) intact.
- Add `PROMODS_NON_EU_22_ISO2S` (`22`), `PROMODS_NON_EU_MOTORWAY_20_EXPECTED_MWU: Final[dict[str, tuple[int, int, int]]]` (`20`), `PROMODS_NON_EU_NO_MOTORWAY_2_ISO2S: Final[frozenset[str]] = frozenset({"GL", "PS"})`, `PINNED_PROMODS_NON_EU_BUS_SUMMER: Final[dict[str, list[tuple[str, int, int]]]]` (`22`), and `PINNED_GLOBAL_REST_BUS_SUMMER: Final[dict[str, list[tuple[str, int, int]]]]` (`148`).
- Mirror `test_audited_55_european_countries_pinned_summer_and_winter_coach_limits` (lines 417-468) and `test_promods_eu_motorway_urban_limit_parity_and_microstate_non_mutation` (lines 471-513) with:
  - Disjointness & `225/225` completeness (`55 | 22 | 148 == set(laws.keys())`, `len == 225`, pairwise `.isdisjoint()`).
  - 20-country ProMods non-EU 3-class `mw.urban_limit == mw.limit == expected_mwu` parity + `GL`/`PS` `mw.urban_limit == local_road.urban_limit == 50` preservation.
  - 148-country global `mw.urban_limit == mw.limit` across all 3 classes + exact `19` `mph` territories (`4` EU + `15` non-EU) `<= 75` + non-EU `winter == summer`.
  - `225/225` non-empty `rec.statutory_notes` provenance check (with `"Coach (bus):"` note present on all `170` audited non-EU files) + `scan_repo_and_artifacts_for_taint(REPO_ROOT)` returning `ok is True` and `violation_count == 0`.

---

### `tests/test_audit_osm_speeds.py` (test, file-I/O)

**Analog:** `tests/test_audit_osm_speeds.py` lines 224-285 (`test_committed_speed_audit_allowlist_schema_hygiene_and_zero_taint`)

**Current hardcoded block to update** (lines 239-247):
```python
    car_entries = [entry for entry in allowlist.entries if entry.vehicle_class == "car"]
    bus_entries = [entry for entry in allowlist.entries if entry.vehicle_class == "bus"]
    assert len(car_entries) == 11
    assert len(bus_entries) == 33
    assert len(allowlist.entries) == 44
    assert all(entry.verified_date == "2026-12-13" for entry in bus_entries)
```

**Update pattern:** Keep `assert len(car_entries) == 11`, update `len(bus_entries)` and `len(allowlist.entries)` to the synced Phase 15 global totals (with `len(bus_entries) > 33`), relax `verified_date` check to `all(entry.verified_date >= "2026-12-13" for entry in bus_entries)` (since new non-EU entries carry `"2026-12-26"`), retain all 26 required EU `bus` key checks (lines 252-280), add representative non-EU `bus` key checks, and keep `raw == serialize_registry_json_bytes(allowlist)`, `ordered_keys == sorted(ordered_keys)`, and `scan_repo_and_artifacts_for_taint(REPO_ROOT).ok is True`.

---

### `tests/test_license_taint_gate.py` (test, file-I/O)

**Analog:** `tests/test_license_taint_gate.py` lines 267-292 (`test_coach_allowlist_and_audited_european_laws_pass_license_taint_gate`)

**Current taint-gate test pattern** (lines 267-292):
```python
def test_coach_allowlist_and_audited_european_laws_pass_license_taint_gate() -> None:
    """D-09/D-12: Bus allowlist entries and all 55 audited European law files have zero taint."""
    allowlist_path = LAWS_DIR / "speed_audit_allowlist.json"
    allowlist = load_speed_audit_allowlist(allowlist_path)
    bus_entries = [entry for entry in allowlist.entries if entry.vehicle_class == "bus"]
    assert len(bus_entries) >= 33

    collector = ValidationCollector()
    check_license_taint_bytes(
        allowlist_path.read_bytes(),
        "data/laws/speed_audit_allowlist.json",
        collector,
    )

    assert len(AUDITED_EUROPEAN_ISO2S) == 55
    for iso2 in sorted(AUDITED_EUROPEAN_ISO2S):
        law_file = LAWS_DIR / "countries" / f"{iso2.lower()}.json"
        assert law_file.is_file(), f"Missing audited European law file: {law_file}"
        check_license_taint_bytes(
            law_file.read_bytes(),
            f"data/laws/countries/{iso2.lower()}.json",
            collector,
        )

    report = collector.build_report("coach-clean-room", "workshop")
    assert report.ok is True, report.issues
    assert not any(issue.code == "ETS2R-INV-LICENSE-TAINT" for issue in report.issues)
```

**Update pattern:** Extend loop (or add a companion assertion) so all **`225/225`** country JSON files under `LAWS_DIR / "countries"` (`*.json`, `len == 225`) plus `speed_audit_allowlist.json` are explicitly scanned via `check_license_taint_bytes()` with `0` `ETS2R-INV-LICENSE-TAINT` issues.

---

### `tests/test_docs_sync.py` (test, file-I/O)

**Analog:** `tests/test_docs_sync.py` lines 456-515 (`test_docs_document_coach_bus_speed_limit_policy_and_stay_taint_free`)

**Doc-sync & taint guard pattern** (lines 469-515):
```python
    for token in (
        "M3 Class III",
        "2002/85/EC",
        "Tempo-100",
        "60 mph",
        "Finland",
        "Estonia",
        "Lithuania",
        "Latvia",
        "motorway.urban_limit",
        "data/laws/countries/",
    ):
        assert token in section_body, f"Missing Coach policy token {token!r} in USER_GUIDE.md §7"

    table_rows = [line for line in section_body.splitlines() if line.startswith("| ")]
    assert len(table_rows) <= 15, (
        f"USER_GUIDE.md §7 must not duplicate a 55/56-row lookup table ({len(table_rows)} rows)"
    )
    ...
    for label, payload in (
        ("docs/USER_GUIDE.md", user_guide_path.read_bytes()),
        ("README.md#coach-bullet", coach_bullet.encode("utf-8")),
    ):
        collector = ValidationCollector()
        check_license_taint_bytes(payload, label, collector)
        report = collector.build_report(label, "workshop")
        assert report.ok is True, f"License taint detected in {label}: {report.issues}"
        assert report.issues == []
```

**Update pattern (D-12):** Raise `assert len(table_rows) <= 20` (preventing knife-edge failure at `15` rows for EU + 6-region non-EU tables), add token assertions for `"225"`, non-EU speed-limiter regimes, and zero invented calendar winter drops outside Europe in both `docs/USER_GUIDE.md` §7 and `README.md` single Coach bullet, while keeping `len(coach_bullets) == 1` and `check_license_taint_bytes()` zero-violation checks.

---

### `tests/test_package_icons_metadata.py` (test, transform)

**Analog:** `tests/test_package_icons_metadata.py` lines 58-78, 206-230, 290-324

**Metadata hygiene, Coach policy & taint helper pattern** (lines 58-78):
```python
_COACH_POLICY_REQUIRED_TOKENS: tuple[str, ...] = (
    "M3 Class III",
    "Tempo-100",
    "100 km/h",
    "2002/85/EC",
    "60 mph",
    "Finland",
    "Estonia",
)

def _assert_coach_policy_and_zero_taint(raw: bytes, label: str) -> None:
    text = raw.decode("utf-8")
    for token in _COACH_POLICY_REQUIRED_TOKENS:
        assert token in text, f"Missing Coach policy token {token!r} in {label}"

    collector = ValidationCollector()
    check_license_taint_bytes(raw, label, collector)
    report = collector.build_report(label, "workshop")
    assert report.ok is True, f"License taint violations in {label}: {report.issues}"
    assert report.issues == []
```

**Update pattern (D-11):** Keep `test_render_description_txt_hygiene_attribution_and_no_volatile_tokens` (Core, lines 206-230) passing with zero Core copy changes (and optionally assert `"225/225"` is NOT injected into Core `render_description_txt()`), while extending ProMods (lines 290-303) and Combo (lines 306-324) tests to verify the new ProMods (`EU + ME + MA + TGS` / `motorway.urban_limit`) and Combo (`225/225` / non-EU limiter regimes) Coach highlights alongside `_assert_coach_policy_and_zero_taint()`.

---

## Shared Patterns

### Deterministic Registry & Allowlist Serialization
**Source:** `src/ets2_realism/registry/loader.py` lines 31-35
**Apply to:** All `170` modified `data/laws/countries/*.json` files and `data/laws/speed_audit_allowlist.json`
```python
def serialize_registry_json_bytes(model: BaseModel) -> bytes:
    """Serialize any registry model to canonical UTF-8 no-BOM LF sorted JSON bytes."""
    payload: object = model.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")
```
Enforced byte-for-byte by `validate_law_registry()` (`loader.py` lines 295-300) and `test_committed_speed_audit_allowlist_schema_hygiene_and_zero_taint()` (`tests/test_audit_osm_speeds.py` line 236).

### Clean-Room License-Taint Gate (`ETS2R-INV-LICENSE-TAINT`)
**Source:** `src/ets2_realism/audit/taint.py` lines 15-27, 152-225
**Apply to:** All `170` country JSON files (`statutory_notes[]`, `sources[]`), `data/laws/speed_audit_allowlist.json`, `src/ets2_realism/package/metadata.py`, `docs/USER_GUIDE.md` §7, and `README.md`
```python
FORBIDDEN_LICENSE_TAINT_PATTERNS: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("CC BY-SA", re.compile(r"cc[\s_-]*by[\s_-]*sa", re.IGNORECASE)),
    ("ODbL", re.compile(r"\bodbl\b", re.IGNORECASE)),
    ("OpenStreetMap", re.compile(r"openstreetmap", re.IGNORECASE)),
    (
        "osm-legal-default-speeds",
        re.compile(r"osm[\s_-]*legal[\s_-]*default[\s_-]*speeds", re.IGNORECASE),
    ),
    ("GlobalPetrolPrices", re.compile(r"globalpetrolprices", re.IGNORECASE)),
    ("CC BY-NC-ND", re.compile(r"cc[\s_-]*by[\s_-]*nc[\s_-]*nd", re.IGNORECASE)),
    ("MyLPG", re.compile(r"\bmylpg\b", re.IGNORECASE)),
    ("IEA", re.compile(r"(?:international\s+energy\s+agency|\biea\b)", re.IGNORECASE)),
)
```
Run `uv run --offline ets2-realism audit taint --json` at the end of every wave; must report `ok: true`, `violation_count: 0`.

### Strict Frozen Pydantic v2 Data Contracts
**Source:** `src/ets2_realism/registry/models.py` lines 23-90 and `src/ets2_realism/audit/models.py` lines 15-53
**Apply to:** All registry/allowlist batch mutation scripts and tests
- Every DTO uses `model_config = ConfigDict(strict=True, frozen=True, extra="forbid")`.
- Always mutate via `.model_copy(update={...})` (never raw dict hacks bypassing Pydantic validation), ensuring `car.max_limit is None`, `bus.max_limit == bus.limit`, canonical 3-lane order `("local_road", "expressway", "motorway")` on all `170` non-EU files, valid IANA timezones, and unique sorted allowlist keys.

### Core Non-Mutation & Wheel Bundling Guard
**Source:** `src/ets2_realism/package/metadata.py` lines 26-31, 147-205 & `tests/test_wheel_packaging.py`
**Apply to:** All Phase 15 waves
- Zero edits to the `55` Phase 12 European JSON files, `render_description_txt()` (`Core`), `pyproject.toml`, `uv.lock`, or `RealismSnapshot` (`schema_version: 1`).
- `_ets2_realism_data` bundled file count remains exactly `240`.

## No Analog Found

None — all `12` modified file targets have exact git-tracked analogs in the existing codebase (Phase 12 established the exact registry, allowlist, metadata, documentation, and test patterns that Phase 15 extends from `55` European territories to all `225/225` global territories).

## Metadata

**Analog search scope:** `data/laws/countries/`, `data/laws/`, `src/ets2_realism/registry/`, `src/ets2_realism/audit/`, `src/ets2_realism/package/`, `docs/`, `README.md`, `tests/`
**Files scanned:** 20 git-tracked source, data, doc, and test files (verified via `git ls-files`)
**Pattern extraction date:** 2026-12-26
