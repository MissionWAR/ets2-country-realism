# Phase 12: Real-World Summer & Winter Coach (`bus`) Speed Limits Audit - Pattern Map

**Mapped:** 2026-12-13
**Files analyzed:** 15 file groups (1 new test file + 14 modified source/data/doc/test targets covering 39 individual files)
**Analogs found:** 15 / 15

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `data/laws/countries/*.json` (25 modified files: 18 Vanilla+DLC `al,be,cz,de,dk,ee,es,fi,gb,gr,lv,me,mk,nl,ro,se,sk,xk` + 7 ProMods EU `ad,by,cy,ge,ie,md,ua`) | config | file-I/O | `data/laws/countries/fi.json`, `ee.json`, `ro.json`, `gb.json`, `ie.json`, `al.json` | exact |
| `data/laws/speed_audit_allowlist.json` (modified) | config | file-I/O | `data/laws/speed_audit_allowlist.json` (existing `car` entries) | exact |
| `src/ets2_realism/audit/models.py` (modified) | model | transform | `src/ets2_realism/audit/models.py` (`OverpassSpotCheck`) | exact |
| `src/ets2_realism/audit/overpass.py` (modified) | service | request-response | `src/ets2_realism/audit/overpass.py` (`bus_buckets` & `DEFAULT_TAGINFO_KEYS`) | exact |
| `src/ets2_realism/audit/osm_speeds.py` (modified) | service | transform | `src/ets2_realism/audit/osm_speeds.py` (`_extract_osm_country_speeds` & `render_osm_speed_drift_markdown`) | exact |
| `src/ets2_realism/package/metadata.py` (modified) | utility | transform | `src/ets2_realism/package/metadata.py` (`render_*_description_txt`) | exact |
| `src/ets2_realism/publish/changelog.py` (modified) | utility | transform | `src/ets2_realism/publish/changelog.py` (`_render_snapshot_diff_lines`) | exact |
| `docs/USER_GUIDE.md` (modified) | docs | file-I/O | `docs/USER_GUIDE.md` (existing policy sections & tables) | exact |
| `README.md` (modified) | docs | file-I/O | `README.md` (`Key Technical Capabilities` list) | exact |
| `tests/test_coach_speed_limits.py` (**NEW**) | test | file-I/O / transform | `tests/test_registry_contracts.py`, `tests/test_package_synthesize.py`, `tests/test_license_taint_gate.py` | exact |
| `tests/test_registry_contracts.py` (modified) | test | file-I/O | `tests/test_registry_contracts.py` (`GB` mph assertions) | exact |
| `tests/test_audit_osm_speeds.py` (modified) | test | request-response / transform | `tests/test_audit_osm_speeds.py` (Overpass/Taginfo + parser + allowlist tests) | exact |
| `tests/test_package_icons_metadata.py` (modified) | test | transform | `tests/test_package_icons_metadata.py` (`render_*_description_txt` tests) | exact |
| `tests/test_publish_release.py` (modified) | test | transform | `tests/test_publish_release.py` (`test_render_edition_changelog_initial_and_diff`) | exact |
| `tests/test_docs_sync.py` (modified) | test | file-I/O | `tests/test_docs_sync.py` (`test_docs_lead_with_standalone_distribution_and_bundled_data_contracts`) | exact |

*(Note: `12-CONTEXT.md` D-15 refers to `tests/test_package_metadata.py`; the actual git-tracked module in this repo is `tests/test_package_icons_metadata.py`.)*

---

## Pattern Assignments

### `data/laws/countries/*.json` (config, file-I/O)

**Analogs:**
- Seasonal Summer/Winter split + `motorway.urban_limit < limit` guard: `data/laws/countries/fi.json` (lines 20–54, 103–128) & `data/laws/countries/ee.json` (lines 20–72, 98–146)
- `slow_road` + boolean `uncommon` preservation (`BG`, `RO`, `TR`): `data/laws/countries/ro.json` (lines 19–55)
- Imperial `mph` territory (`GB`): `data/laws/countries/gb.json` (lines 15–48)
- ProMods EU 3-class `motorway.urban_limit == motorway.limit` alignment (`BY`, `CY`, `GE`, `IE`, `MD`, `UA`): `data/laws/countries/ie.json` (lines 23–96)
- Source URL & `statutory_notes` refresh (`AL`, `AD`): `data/laws/countries/al.json` (lines 14–22)

**Canonical schema & seasonal `bus` block pattern** (`data/laws/countries/ee.json`, lines 20–49):
```json
  "statutory_notes": [
    "Liiklusseadus §15 & Transpordiamet seasonal rule: Summer cars 90/110/110 (urban motorway 90) drop to Winter 90/90/90 km/h (Nov-Mar).",
    "Year-round mandatory daytime headlights/DRL; preserves 44t 6-axle limit."
  ],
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
```

**`slow_road` + `uncommon` preservation pattern** (`data/laws/countries/ro.json`, lines 26–55):
```json
      "bus": [
        {
          "lane_speed_class": "local_road",
          "limit": 90,
          "max_limit": 90,
          "uncommon": false,
          "urban_limit": 50
        },
        {
          "lane_speed_class": "expressway",
          "limit": 110,
          "max_limit": 110,
          "uncommon": false,
          "urban_limit": 50
        },
        {
          "lane_speed_class": "motorway",
          "limit": 110,
          "max_limit": 110,
          "uncommon": false,
          "urban_limit": 110
        },
        {
          "lane_speed_class": "slow_road",
          "limit": 30,
          "max_limit": 30,
          "uncommon": true,
          "urban_limit": 30
        }
      ],
```

**Key constraints to preserve:**
- Always round-trip through `CountryLawRecord` and `serialize_registry_json_bytes()` (`src/ets2_realism/registry/loader.py:30-35`) so every file matches byte-for-byte UTF-8 no-BOM LF sorted JSON (`tests/test_registry_contracts.py:189-191`).
- Keep `bus.max_limit == bus.limit` on every `bus` lane (non-null parity validated against baseline by `validate_law_registry()` at `src/ets2_realism/registry/loader.py:212-217`).
- On `ee.json` Summer `bus.motorway`, keep `urban_limit: 90` (matching `car.motorway.urban_limit: 90`, NOT `100`).
- On `by.json`, `cy.json`, `ge.json`, `ie.json`, `md.json`, `ua.json`, update `motorway.urban_limit == motorway.limit` across **all 3 classes (`car`, `truck`, `bus`)** in both `summer` and `winter`.
- Replace `https://en.wikibooks.org/wiki/Driving_in_Albania` in `al.json` with an authoritative primary government URL (`https://qbz.gov.al/`), and ensure zero forbidden taint markers in any `sources[]` or `statutory_notes[]`.

---

### `data/laws/speed_audit_allowlist.json` (config, file-I/O)

**Analog:** `data/laws/speed_audit_allowlist.json` (lines 1–93)

**Entry & canonical sort pattern** (`data/laws/speed_audit_allowlist.json`, lines 1–35 & 91–93):
```json
{
  "entries": [
    {
      "field": "limit",
      "iso2": "DE",
      "lane_speed_class": "expressway",
      "statutory_rationale": "German StVO dual-carriageway roads with separated lanes have no general statutory car speed ceiling (advisory 130 km/h), encoded as ETS2 limit 0.",
      "vehicle_class": "car",
      "verified_date": "2026-11-25"
    },
    ...
  ],
  "schema_version": 1
}
```

**Validation & serialization contract** (`src/ets2_realism/audit/models.py:15-54` & `src/ets2_realism/audit/osm_speeds.py:137-143`):
- `SpeedAuditAllowlist` uses `ConfigDict(strict=True, frozen=True, extra="forbid")` with unique `(iso2, vehicle_class, lane_speed_class, field)` keys.
- Sort `entries` deterministically by `(iso2, vehicle_class, lane_speed_class, field)` and write via `serialize_registry_json_bytes(allowlist)` (UTF-8 no-BOM LF, `indent=2, sort_keys=True, ensure_ascii=False` + `"\n"`).
- **Clean-room rule:** Zero `OpenStreetMap`, `ODbL`, `CC BY-SA`, `westnordost`, or `osm-legal-default-speeds` terms in `statutory_rationale` — cite strictly EU Directive `2002/85/EC`, national road-traffic statutes, Tempo-100 rules, UK `>12m` coach rules, and seasonal winter traffic acts.

---

### `src/ets2_realism/audit/models.py` (model, transform)

**Analog:** `src/ets2_realism/audit/models.py` (`OverpassSpotCheck`, lines 84–96)

**Imports & DTO pattern** (lines 3–8, 84–96):
```python
from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
```
```python
class OverpassSpotCheck(BaseModel):
    """Opt-in Overpass highway maxspeed tag spot-check summary for one ISO-2 country (D-13)."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    iso2: str = Field(pattern=r"^[A-Z]{2}$")
    ok: bool
    ways_sampled: int = Field(default=0, ge=0)
    top_maxspeed_by_highway: dict[str, list[OverpassTagCount]] = Field(default_factory=dict)
    top_maxspeed_hgv_by_highway: dict[str, list[OverpassTagCount]] = Field(default_factory=dict)
    top_maxspeed_bus_by_highway: dict[str, list[OverpassTagCount]] = Field(default_factory=dict)
    error: str | None = None
```

**Extension target:** Add backward-compatible field directly after `top_maxspeed_bus_by_highway`:
```python
    top_maxspeed_coach_by_highway: dict[str, list[OverpassTagCount]] = Field(default_factory=dict)
```

---

### `src/ets2_realism/audit/overpass.py` (service, request-response)

**Analog:** `src/ets2_realism/audit/overpass.py` (lines 28–38, 119–168)

**Taginfo key constant pattern** (lines 32–35):
```python
DEFAULT_TAGINFO_URL: Final[str] = "https://taginfo.openstreetmap.org/api/4/key/values"
TAGINFO_ALLOWED_HOSTS: Final[frozenset[str]] = frozenset({"taginfo.openstreetmap.org"})
DEFAULT_TAGINFO_KEYS: Final[tuple[str, ...]] = ("maxspeed", "maxspeed:hgv", "maxspeed:bus")
```
Update `DEFAULT_TAGINFO_KEYS` to `("maxspeed", "maxspeed:hgv", "maxspeed:bus", "maxspeed:coach")`.

**Overpass bucket aggregation & error-handling pattern** (lines 119–167):
```python
            car_buckets: dict[str, Counter[str]] = {}
            hgv_buckets: dict[str, Counter[str]] = {}
            bus_buckets: dict[str, Counter[str]] = {}
            ways_sampled = 0
            ...
                bus_obj = tags.get("maxspeed:bus")
                if isinstance(bus_obj, str) and bus_obj.strip():
                    bus_buckets.setdefault(highway, Counter())[bus_obj.strip()] += 1

            results.append(
                OverpassSpotCheck(
                    iso2=iso2,
                    ok=True,
                    ways_sampled=ways_sampled,
                    top_maxspeed_by_highway=_top_counts_by_highway(car_buckets),
                    top_maxspeed_hgv_by_highway=_top_counts_by_highway(hgv_buckets),
                    top_maxspeed_bus_by_highway=_top_counts_by_highway(bus_buckets),
                )
            )
        except (HttpFetchError, httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            results.append(
                OverpassSpotCheck(
                    iso2=iso2,
                    ok=False,
                    error=redact_url_secrets(str(exc)),
                )
            )
```
Copy `bus_buckets` / `bus_obj` verbatim for `coach_buckets` / `coach_obj = tags.get("maxspeed:coach")` and pass `top_maxspeed_coach_by_highway=_top_counts_by_highway(coach_buckets)` into `OverpassSpotCheck(...)`. Keep `_ISO2_RE`, `MAX_OVERPASS_ISO2S = 10`, and `out tags 500;` intact.

---

### `src/ets2_realism/audit/osm_speeds.py` (service, transform)

**Analog:** `src/ets2_realism/audit/osm_speeds.py` (lines 112–126, 279–318, 644–660)

**Rule extraction & specificity pattern** (lines 279–318):
```python
def _extract_osm_country_speeds(
    rules: Sequence[object],
    *,
    target_unit: Literal["kmh", "mph"],
) -> dict[tuple[RoadBucket, VehicleSpeedClass], tuple[int, str]]:
    """Extract normalized OSM speed limits per (road_bucket, vehicle_class) from rule objects."""
    extracted: dict[tuple[RoadBucket, VehicleSpeedClass], tuple[int, str]] = {}
    extracted_specificity: dict[tuple[RoadBucket, VehicleSpeedClass], int] = {}

    for rule_obj in rules:
        if not isinstance(rule_obj, dict):
            continue
        rule = cast(dict[str, object], rule_obj)
        bucket = _classify_rule_bucket(rule)
        if bucket is None:
            continue

        specificity = _rule_specificity(rule)
        tags = _extract_rule_tags(rule)
        tag_candidates: dict[VehicleSpeedClass, tuple[str, ...]] = {
            "car": ("maxspeed",),
            "truck": ("maxspeed:hgv", "maxspeed:hgv:conditional", "maxspeed:goods"),
            "bus": ("maxspeed:bus", "maxspeed:bus:conditional"),
        }

        for vehicle_cls in _VEHICLE_ORDER:
            key = (bucket, vehicle_cls)
            prev_spec = extracted_specificity.get(key)
            if prev_spec is not None and specificity >= prev_spec:
                continue
            for tag_key in tag_candidates[vehicle_cls]:
                if tag_key not in tags:
                    continue
                parsed = _parse_osm_speed_value(tags[tag_key], target_unit=target_unit)
                if parsed is not None:
                    extracted[key] = parsed
                    extracted_specificity[key] = specificity
                    break

    return extracted
```
**Key refactor seam:** Replace `extracted_specificity: dict[..., int]` with `extracted_priority: dict[tuple[RoadBucket, VehicleSpeedClass], tuple[int, int]]` storing `(specificity, tag_rank)` so `maxspeed:coach` (`tag_rank=0`) beats `maxspeed:bus` (`tag_rank=2`) even when an earlier rule of equal specificity only carries `maxspeed:bus`, while general rules (`specificity=0`) still beat filtered sub-rules (`specificity=1`).

**Overpass Markdown rendering & sanitization pattern** (lines 644–660):
```python
    if report.overpass_spot_checks:
        lines.extend(["", "## Overpass Highway Spot-Checks", ""])
        for spot in report.overpass_spot_checks:
            if not spot.ok:
                err = _sanitize_markdown_inline(spot.error or "unknown error", max_len=180)
                lines.append(f"- **`{spot.iso2}` (failed):** {err}")
                continue
            summary_parts: list[str] = []
            for hw, counts in sorted(spot.top_maxspeed_by_highway.items()):
                vals = ", ".join(
                    f"`{_sanitize_markdown_inline(c.value, max_len=40)}` ({c.count})"
                    for c in counts
                )
                summary_parts.append(f"{_sanitize_markdown_inline(hw, max_len=32)}: {vals}")
            joined = "; ".join(summary_parts) if summary_parts else "no maxspeed tags sampled"
            lines.append(f"- **`{spot.iso2}` ({spot.ways_sampled} ways):** {joined}")
```
When `spot.top_maxspeed_coach_by_highway` is non-empty, sanitize every highway (`max_len=32`) and tag value (`max_len=40`) through `_sanitize_markdown_inline()` and append a concise coach modal summary (leaving the output byte-identical when `top_maxspeed_coach_by_highway` is empty).

---

### `src/ets2_realism/package/metadata.py` (utility, transform)

**Analog:** `src/ets2_realism/package/metadata.py` (lines 138–291)

**Renderer pattern** (lines 138–187 `Core`, 190–239 `ProMods`, 242–291 `Combo`):
```python
def render_description_txt(edition: Season) -> bytes:
    """Render deterministic UTF-8 no-BOM LF ``description.txt`` without volatile timestamps."""
    is_summer = edition == "summer"
    ...
    body = (
        f"{title}\n"
        "==================================================\n\n"
        ...
        "Key Realism Highlights:\n"
        "- Dynamic IANA/tzdata timezones honoring ETS2's 12 supported @@tz_*@@ locale keys.\n"
        "- Verified statutory speed limits across car, truck (>3.5t), and bus classes\n"
        "  (UK mph, Iceland 80 km/h truck, Austria 100 km/h expressway, Turkey 130 motorway).\n"
        ...
        "Open-Source Attribution & Licensing:\n"
        ...
    )
    return serialize_sii_text(body)
```

**Constraints to preserve across all 3 renderers:**
- Return `serialize_sii_text(body)` (UTF-8 no-BOM LF).
- Preserve all 12 D-16 attribution lines verified in `tests/test_package_icons_metadata.py:189-204,269-283`.
- Embed **zero** volatile ISO dates (`YYYY-MM-DD`) or ISO-week version tokens (`1.62-YYYY.WW`) (checked by regex at `tests/test_package_icons_metadata.py:207-208,284-285`).
- Zero forbidden license-taint markers (`ETS2R-INV-LICENSE-TAINT`).
- Concisely state the M3 Class III touring-coach Tempo-100 policy (`100 km/h` EU limiter, `60 mph` UK `>12m` motorway, and seasonal Summer/Winter Coach drops in Finland & Estonia) in all three functions (`render_description_txt`, `render_promods_description_txt`, `render_combo_description_txt`).

---

### `src/ets2_realism/publish/changelog.py` (utility, transform)

**Analog:** `src/ets2_realism/publish/changelog.py` (`_render_snapshot_diff_lines`, lines 345–385)

**Diff rendering pattern** (lines 345–385):
```python
def _render_snapshot_diff_lines(
    previous_snapshot: RealismSnapshot,
    current_snapshot: RealismSnapshot,
) -> list[str]:
    prev_keys = set(previous_snapshot.countries)
    curr_keys = set(current_snapshot.countries)
    added = sorted(curr_keys - prev_keys)
    removed = sorted(prev_keys - curr_keys)
    common = sorted(prev_keys & curr_keys)

    lines: list[str] = ["## Changes Since Previous Snapshot", ""]
    has_any = False
    ...
    for iso2 in common:
        prev_c = previous_snapshot.countries[iso2]
        curr_c = current_snapshot.countries[iso2]
        field_diffs = _diff_country(prev_c, curr_c)
        if field_diffs:
            has_any = True
            joined = "; ".join(field_diffs)
            lines.append(f"- **`{iso2}` (`{curr_c.ets2_slug}`)**: {joined}")

    if not has_any:
        lines.append(
            "- No country law field changes (packaging metadata, description, or icon update)."
        )

    lines.append("")
    return lines
```

**Extension target:** Track `bus_speed_changed = False`; inside `for iso2 in common:`, set `bus_speed_changed = True` when `prev_c.speed_limits.get("bus") != curr_c.speed_limits.get("bus")`. Only when `bus_speed_changed` is `True`, insert the single clean-room 1-line Coach policy blockquote immediately after `"## Changes Since Previous Snapshot", ""` (leaving fuel-only or non-bus weekly diffs byte-identical).

---

### `docs/USER_GUIDE.md` & `README.md` (docs, file-I/O)

**Analogs:**
- `docs/USER_GUIDE.md` (lines 8–26 & 200–212 — section numbering, Markdown tables, `---` dividers, blockquote callouts)
- `README.md` (lines 22–29 — `### Key Technical Capabilities` bold-prefixed bullet list)

**Style & test-guard constraints** (`tests/test_docs_sync.py:207-447`):
- UTF-8 no-BOM, LF-only line endings (`test_user_docs_enforce_utf8_no_bom_and_lf_hygiene`).
- Zero stale tokens (`0.1.0`, `cli.py`, `D:\`, `ETS2Data`, retired Tier 2 portals).
- Do NOT break any existing heading anchors or relative Markdown links (`test_user_docs_relative_markdown_links_and_anchors_resolve_on_disk`).
- Preserve standalone install ordering (`uv tool install` and `pip install` strictly before `From Source / Contributors`) and `_ets2_realism_data` / `read-only` / `never ... input to mod builds` tokens.
- Keep zero license-taint markers (`CC BY-SA`, `ODbL`, `OpenStreetMap`, `westnordost`) inside the new Coach policy copy.

---

### `tests/test_coach_speed_limits.py` (**NEW** — test, file-I/O / transform)

**Analogs:**
- Primary (registry loading, pinned assertions, serialization checks): `tests/test_registry_contracts.py` (lines 1–26, 186–192, 277–409)
- Secondary (session fixtures & SII synthesis `slow_road`/`train`/`tram` preservation): `tests/conftest.py` (lines 45–68) & `tests/test_package_synthesize.py` (lines 111–138, 260–272)
- Tertiary (clean-room license taint check): `tests/test_license_taint_gate.py` (lines 51–61)

**Imports & fixture pattern** (from `tests/conftest.py:45-68` & `tests/test_registry_contracts.py:1-25`):
```python
"""Cross-class Coach (bus) speed-limit invariants and 55-country European statutory pins."""

from __future__ import annotations

from ets2_realism.audit.taint import scan_repo_and_artifacts_for_taint
from ets2_realism.package.synthesize import synthesize_speed_limits_sii
from ets2_realism.registry import LawRegistryBundle
from ets2_realism.registry.models import LaneSpeedOverride
from ets2_realism.registry.snapshot import build_realism_snapshot
from ets2_realism.sii.speed_limits import parse_speed_limits
from tests._fixtures import REPO_ROOT, SessionBaselines
```

**Pinned country assertion pattern** (`tests/test_registry_contracts.py`, lines 281–304):
```python
    fi = bundle.laws_by_iso2["FI"]
    assert [(lane.limit, lane.urban_limit) for lane in fi.summer.speed_limits["car"]] == [
        (80, 50),
        (100, 50),
        (120, 80),
    ]
    assert [(lane.limit, lane.urban_limit) for lane in fi.winter.speed_limits["car"]] == [
        (80, 50),
        (80, 50),
        (100, 80),
    ]
```

**`synthesize_speed_limits_sii()` `slow_road` & `train`/`tram` preservation pattern** (`tests/test_package_synthesize.py`, lines 111–138):
```python
        bl_speed = speeds_by_slug[bl_country.slug]
        sii_bytes = synthesize_speed_limits_sii(bl_speed, resolved)
        parsed_speeds = parse_speed_limits(sii_bytes)
        assert parsed_speeds.vehicle_classes == bl_speed.vehicle_classes

        for bl_block, parsed_block in zip(bl_speed.blocks, parsed_speeds.blocks, strict=True):
            assert parsed_block.unit_name == bl_block.unit_name
            assert parsed_block.vehicle_speed_class == bl_block.vehicle_speed_class
            if bl_block.vehicle_speed_class not in ("car", "truck", "bus"):
                assert parsed_block.lanes == bl_block.lanes
```

**Important count invariant:** Define `VANILLA_36_ISO2S` (36), `PROMODS_EU_EXTRA_19_ISO2S` (19), and `PROMODS_EU_20_ISO2S = PROMODS_EU_EXTRA_19_ISO2S | {"XK"}` (20), so `AUDITED_EUROPEAN_ISO2S = VANILLA_36_ISO2S | PROMODS_EU_20_ISO2S` has exact length **55** unique ISO-2 files (avoiding duplicate `"XK"` off-by-one errors).

---

### `tests/test_registry_contracts.py` (modified — test, file-I/O)

**Analog:** `tests/test_registry_contracts.py` (lines 344–362)

**Exact line to sync** (lines 357–361):
```python
    assert [(lane.limit, lane.urban_limit) for lane in gb.summer.speed_limits["bus"]] == [
        (50, 30),
        (60, 30),
        (70, 70),
    ]
```
Update `(70, 70)` -> `(60, 60)` per D-02.

---

### `tests/test_audit_osm_speeds.py` (modified — test, request-response / transform)

**Analog:** `tests/test_audit_osm_speeds.py` (lines 222–245, 383–483, 572–645)

**Exact line to sync** (line 478):
```python
        dists = fetch_taginfo_maxspeed_distributions(client, sleep_fn=lambda _s: None)
        assert [d.key for d in dists] == ["maxspeed", "maxspeed:hgv", "maxspeed:bus"]
```
Update expected keys list to `["maxspeed", "maxspeed:hgv", "maxspeed:bus", "maxspeed:coach"]` per D-11.

**Offline `httpx.MockTransport` & rules-file test patterns to extend:**
- Lines 394–403 & 464–470: Add `"maxspeed:coach": "100"` to a mock Overpass way and assert `by_iso2["DE"].top_maxspeed_coach_by_highway["motorway"][0]`, plus render via `render_osm_speed_drift_markdown()` verifying `_sanitize_markdown_inline()` neutralizes malicious `maxspeed:coach` values.
- Lines 572–634: Add offline `run_osm_speed_audit(rules_file=...)` cases verifying:
  1. `maxspeed:coach` beats `maxspeed:bus` inside a single rule.
  2. A later equal-specificity rule with `maxspeed:coach` beats an earlier rule with `maxspeed:bus` (`(specificity, tag_rank)` precedence).
  3. A filtered sub-rule (`specificity=1`) with `maxspeed:coach` does NOT override a general rule (`specificity=0`) with `maxspeed:bus`.
  4. Fallback to `maxspeed:bus` when `maxspeed:coach` is absent.
- Lines 236–245: Extend committed allowlist assertions to confirm `vehicle_class == "bus"` entries exist for key Tempo-100 / EU-limiter / UK `>12m` / seasonal entries and remain 100% taint-free.

---

### `tests/test_package_icons_metadata.py` (modified — test, transform)

**Analog:** `tests/test_package_icons_metadata.py` (lines 169–209, 262–285)

**Existing Core & ProMods description assertion pattern** (lines 169–209):
```python
@pytest.mark.parametrize("edition", ["summer", "winter"])
def test_render_description_txt_hygiene_attribution_and_no_volatile_tokens(
    edition: Season,
) -> None:
    raw = render_description_txt(edition)
    assert 0 < len(raw) < MAX_SCS_FILE_BYTES
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw
    assert raw == render_description_txt(edition)

    text = raw.decode("utf-8")
    ...
    assert re.search(r"\b20\d{2}-\d{2}-\d{2}\b", text) is None
    assert re.search(r"1\.62-\d{4}\.\d{2}", text) is None
```
Import `render_combo_description_txt` alongside `render_description_txt` and `render_promods_description_txt`, assert Coach Tempo-100 / EU `100 km/h` / UK `60 mph` / seasonal `FI`/`EE` policy phrases and zero license taint (`check_license_taint_bytes`) across all 3 renderers (including a new parametrized test for `render_combo_description_txt`).

---

### `tests/test_publish_release.py` (modified — test, transform)

**Analog:** `tests/test_publish_release.py` (`test_render_edition_changelog_initial_and_diff`, lines 66–119)

**Snapshot diff changelog test pattern** (lines 70–118):
```python
    snap_summer = build_realism_snapshot(
        session_law_registry,
        session_baselines.countries,
        session_baselines.locales,
        "summer",
    )
    snap_winter = build_realism_snapshot(
        session_law_registry,
        session_baselines.countries,
        session_baselines.locales,
        "winter",
    )
    ...
    diff_bytes = render_edition_changelog(
        "winter",
        "1.62-2026.48",
        "c" * 64,
        "d" * 64,
        snap_winter,
        previous_snapshot=snap_summer,
    )
    diff_text = diff_bytes.decode("utf-8")
```
Clone a snapshot via `model_copy(deep=True)` (or mutate one country's `fuel.eur_per_liter` vs `speed_limits["bus"]`) to assert:
1. When `bus` speed limits change (e.g., `snap_summer` vs `snap_winter` where `FI`/`EE` `bus` drops, or a mutated `bus` lane), the 1-line Coach policy callout appears in `## Changes Since Previous Snapshot` and passes `check_license_taint_bytes`.
2. When ONLY fuel prices (or `car`/`lights_mandatory`) change and `bus` is unchanged, the 1-line Coach policy callout is **omitted**.

---

### `tests/test_docs_sync.py` (modified — test, file-I/O)

**Analog:** `tests/test_docs_sync.py` (`test_docs_lead_with_standalone_distribution_and_bundled_data_contracts`, lines 335–364)

**Doc contract assertion pattern** (lines 335–360):
```python
def test_docs_lead_with_standalone_distribution_and_bundled_data_contracts() -> None:
    """Verify standalone install precedes source setup and _ets2_realism_data is documented."""
    readme = (REPO_ROOT / "README.md").read_text("utf-8")
    user_guide = (REPO_ROOT / "docs" / "USER_GUIDE.md").read_text("utf-8")
    ...
    for required in ("paths.py", "libraryfolders.vdf", "--anchor-year", "--snapshot"):
        assert required in user_guide, f"docs/USER_GUIDE.md missing {required!r}"
```
Add a new function-based test asserting that `docs/USER_GUIDE.md` contains the dedicated Coach (`bus`) speed-limit policy section (key tokens: `M3 Class III`, `2002/85/EC`, `Tempo-100`, `60 mph`, `Finland`, `Estonia`, `Lithuania`) and `README.md` contains a concise Coach touring-coach realism bullet, without violating any existing hygiene, link, or taint checks.

---

## Shared Patterns

### Canonical Registry JSON Serialization
**Source:** `src/ets2_realism/registry/loader.py` (lines 30–35)
**Apply to:** All 25 modified `data/laws/countries/*.json` files and `data/laws/speed_audit_allowlist.json`
```python
def serialize_registry_json_bytes(model: BaseModel) -> bytes:
    """Serialize any registry model to canonical UTF-8 no-BOM LF sorted JSON bytes."""
    payload: object = model.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")
```

### Clean-Room `CC BY 4.0` License-Taint Gate (`ETS2R-INV-LICENSE-TAINT`)
**Source:** `src/ets2_realism/audit/taint.py` (lines 15–27) — mirrored identically in `src/ets2_realism/validate/invariants.py`
**Apply to:** All `data/laws/countries/*.json`, `data/laws/speed_audit_allowlist.json`, `package/metadata.py`, `publish/changelog.py`, and user-facing Coach prose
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

### AST DAG Quarantine Wall
**Source:** `tests/test_cli_scaffold.py` (lines 702–800)
**Apply to:** `src/ets2_realism/audit/{models,overpass,osm_speeds}.py`, `src/ets2_realism/package/metadata.py`, `src/ets2_realism/publish/changelog.py`
- `ets2_realism.audit` may ONLY be imported by `src/ets2_realism/cli/audit_cmd.py` (and tests).
- `audit/` may NEVER import `package`, `merge`, `publish`, `validate`, or `openpyxl`.
- `package/` and `publish/` may NEVER import `audit`, `fetch`, or `httpx`.

### Markdown Inline Sanitization (Untrusted Tag/Error Escaping)
**Source:** `src/ets2_realism/audit/osm_speeds.py` (lines 112–126)
**Apply to:** `render_osm_speed_drift_markdown()` rendering of `top_maxspeed_coach_by_highway`
```python
def _sanitize_markdown_inline(text: str, *, max_len: int = 240) -> str:
    """Collapse whitespace/newlines and neutralize Markdown links, HTML, backticks, and pipes."""
    collapsed = " ".join(text.split())
    escaped = (
        collapsed.replace("\\", "\\\\")
        .replace("`", "'")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("|", "\\|")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )
    if len(escaped) > max_len:
        return escaped[:max_len].rstrip("\\")
    return escaped
```

### Strict Offline Pytest & Typing Conventions
**Source:** `tests/conftest.py` (lines 1–68) & `tests/test_audit_osm_speeds.py` (lines 1–38, 141–160)
**Apply to:** `tests/test_coach_speed_limits.py` and all 5 modified test files
- Start every module with `from __future__ import annotations`.
- 100% function-based tests (zero test classes), strict `basedpyright` annotations on every function/fixture parameter and return type (`-> None`).
- Use `httpx.MockTransport` via `create_http_client(transport=httpx.MockTransport(...))` and `monkeypatch` — zero `unittest.mock`.
- Reuse `session_law_registry` and `session_baselines` fixtures from `tests/conftest.py` for fast read-only checks.

---

## No Analog Found

None — all 15 file groups have exact git-tracked analogs in the repository.

## Metadata

**Analog search scope:** `data/laws/`, `src/ets2_realism/{audit,package,publish,registry}/`, `docs/`, `README.md`, `tests/`
**Files scanned:** 27 git-tracked files verified via `git ls-files` and read directly
**Pattern extraction date:** 2026-12-13
