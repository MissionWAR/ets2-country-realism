# Phase 12: Real-World Summer & Winter Coach (`bus`) Speed Limits Audit - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-13
**Phase:** 12-real-world-summer-winter-coach-bus-speed-limits-audit
**Areas discussed:** Edge-case Tempo-100 & statutory policies (GB, RO, DE, EE), Winter Coach drops & urban motorway alignment (FI, LV, LT, ProMods), Quarantined OSM maxspeed:coach probing & allowlist coverage, Workshop descriptions, changelogs & Coach policy docs

---

## Edge-case Tempo-100 & statutory policies (GB, RO, DE, EE)

### Q1: United Kingdom (`GB` / `uk`, `mph`) motorway Coach limit

| Option | Description | Selected |
|--------|-------------|----------|
| 60 mph motorway | Models >12m full-size European touring coaches (RTRA 1984 Sch. 6 / Highway Code Rule 124) and aligns with mandatory 100 km/h (~62 mph) UK/EU coach limiter. | ✓ |
| 70 mph motorway | Models <=12m coaches under UK Highway Code Rule 124 and preserves ETS2 1.62 vanilla (30/50/60/70 mph). | |
| You decide | Capture as agent's discretion. | |

**User's choice:** `60 mph motorway` (`30 / 50 / 60 / 60 mph`).
**Notes:** Aligns UK with the M3 Class III full-size touring-coach persona and EU/UK `100 km/h` limiter.

### Q2: Romania (`RO`) motorway Coach limit

| Option | Description | Selected |
|--------|-------------|----------|
| 100 km/h motorway (50/80/90/100) | Applies EU Directive 2002/85/EC 100 km/h touring-coach limiter consistently across all EU member states (matching CZ 130 -> 100 and GB 60 mph). | ✓ |
| 110 km/h motorway (50/80/90/110) | Follows literal OUG 195/2002 Art. 50(1)(b) statutory text for Cat D on motorways without clamping to the EU 100 km/h limiter. | |
| You decide | Follow the single most consistent EU-wide limiter rule. | |

**User's choice:** `100 km/h motorway (50/80/90/100)` (+ `slow_road: 30`).
**Notes:** Keeps EU `2002/85/EC` `100 km/h` limiter uniform across all EU member states.

### Q3: Germany (`DE`) expressway Coach limit

| Option | Description | Selected |
|--------|-------------|----------|
| 100 km/h expressway (50/80/100/100) | Matches `de.json`'s dual-carriageway Kraftfahrstraße semantics (where `car=0`) and Tempo-100 StVO §18 Abs. 5 Nr. 3 (matching AT, CH, NL, PL). | ✓ |
| 80 km/h expressway (50/80/80/100) | Conservative undivided-expressway cap; keeps ETS2 1.62 vanilla. | |
| You decide | Align with `de.json`'s existing car expressway convention. | |

**User's choice:** `100 km/h expressway (50/80/100/100)`.
**Notes:** Consistent with `de.json` dual-carriageway `car=0` expressway semantics and neighboring Tempo-100 countries.

### Q4: Estonia (`EE`) Summer vs Winter Coach limit

| Option | Description | Selected |
|--------|-------------|----------|
| Seasonal 100 -> 90 (Summer 50/90/100/100, Winter 50/90/90/90) | Mirrors `ee.json`'s existing seasonal 2+2 corridor modeling for cars (110 -> 90) and caps Summer touring coaches at the EU 100 km/h limiter, dropping to 90 in Winter. | ✓ |
| Year-round 90 km/h (50/90/90/90 Summer & Winter) | Follows strict Liiklusseadus §15 base statutory cap without signed 2+2 seasonal uplift. | |
| You decide | Match `ee.json`'s existing seasonal car convention. | |

**User's choice:** `Seasonal 100 -> 90` (Summer `50/90/100/100`, Winter `50/90/90/90`).
**Notes:** Mirrors `ee.json` seasonal car corridor uplift/drop.

---

## Winter Coach drops & urban motorway alignment (FI, LV, LT, ProMods)

### Q1: Latvia (`LV` / `lv.json`) where `car.motorway` is currently `90` year-round

| Option | Description | Selected |
|--------|-------------|----------|
| LV bus = 50/90/90/90 year-round (keep car 90/90/90) | Fixes solo-coach rural 80 -> 90 per CSN §101, eliminates `bus 100 > car 90` inversion without touching car, and keeps seasonal Winter coach drops strictly aligned with countries that have seasonal car drops (FI & EE; LT confirmed no-drop). | ✓ |
| LV seasonal Summer 100 -> Winter 90 for BOTH car & bus | Upgrades `lv.json` Summer `car.motorway` and `bus.motorway` symmetrically. | |
| Keep LV bus 50/90/90/100 Summer -> 50/90/90/90 Winter and exempt LV from `bus <= car` | Leaves car at 90/90/90 while allowing Summer `bus > car`. | |

**User's choice:** `LV bus = 50/90/90/90 year-round (keep car 90/90/90)`.
**Notes:** Eliminates live `bus 100 > car 90` inversion cleanly without mutating `car`.

### Q2: 5 Vanilla-36 `bus > car` inversions (`ES` expressway + `CZ`/`FI`/`GR`/`SK` urban motorway)

| Option | Description | Selected |
|--------|-------------|----------|
| Fix all 5 strictly inside bus | Clamp `ES` `bus.expressway` 100 -> 90 (matching RGC Art. 48 conventional road 90, keeping motorway 100) and clamp `CZ`/`FI`/`GR`/`SK` `bus.motorway.urban_limit <= car.motorway.urban_limit` (80/80/80/90). Zero car edits needed. | ✓ |
| Fix urban motorways in CZ/FI/GR/SK, but raise ES `car.expressway` 90 -> 120 | Treats ETS2 Spain expressway as autovía. | |
| Fix only `fi.json` urban motorway (100 -> 80) and leave ES/CZ/GR/SK vanilla | Leaves 4 inversions requiring allowlist exemptions. | |

**User's choice:** `Fix all 5 strictly inside bus`.
**Notes:** Zero `car` edits while achieving 100% `bus <= car` compliance.

### Q3: ProMods EU `motorway.urban_limit` alignment (`IE`, `UA`, `BY`, `GE`, `CY`, `MD`)

| Option | Description | Selected |
|--------|-------------|----------|
| Align `motorway.urban_limit == motorway.limit` across car, truck, and bus in all 6 motorway-having ProMods EU territories (`IE`, `UA`, `BY`, `GE`, `CY`, `MD`) | Prevents false urban-motorway speed-camera fines for every vehicle class, preserves strict `bus <= car` parity, and leaves non-motorway microstates/islands untouched. | ✓ |
| Align ONLY in the 4 `COACH-02` countries (`IE`, `UA`, `BY`, `GE`) | Leaves `CY` and `MD` at 50 km/h urban motorway. | |
| Keep car/truck untouched at 50/60 and leave `bus.motorway.urban_limit` at 50/60 | Avoids touching car/truck but leaves false 50/60 urban motorway caps. | |

**User's choice:** `Align motorway.urban_limit == motorway.limit across car, truck, and bus in all 6 motorway-having ProMods EU territories (IE, UA, BY, GE, CY, MD)`.
**Notes:** Prevents new `bus > car` urban-motorway inversions in ProMods EU files.

### Q4: Scope of automated cross-class invariants in `tests/test_coach_speed_limits.py`

| Option | Description | Selected |
|--------|-------------|----------|
| Global invariants across all 225 countries + pinned statutory assertions for the 56 audited European countries | Prevents regressions anywhere in `data/laws/` while explicitly pinning the 36 Vanilla + 20 ProMods EU Summer/Winter Coach tables. | ✓ |
| Scoped strictly to the 56 audited European countries | Keeps Phase 12 tests tightly bound to Europe until v2.x. | |
| You decide | Use cleanest coverage boundary. | |

**User's choice:** `Global invariants across all 225 countries + pinned statutory assertions for the 56 audited European countries`.
**Notes:** Verified 0 pre-existing `bus > car` violations in the other 169 non-European countries.

---

## Quarantined OSM `maxspeed:coach` probing & allowlist coverage

### Q1: Tag precedence in `audit/osm_speeds.py` for `vehicle_class == "bus"`

| Option | Description | Selected |
|--------|-------------|----------|
| Prefer `maxspeed:coach` over `maxspeed:bus` | Check `("maxspeed:coach", "maxspeed:coach:conditional", "maxspeed:bus", "maxspeed:bus:conditional")`. | ✓ |
| Prefer `maxspeed:bus` over `maxspeed:coach` | Use `maxspeed:coach` only when `maxspeed:bus` is absent. | |
| You decide | Minimize false monthly audit noise. | |

**User's choice:** `Prefer maxspeed:coach over maxspeed:bus`.
**Notes:** Directly aligns advisory OSM checks with our M3 Class III touring-coach persona.

### Q2: Taginfo & Overpass spot-check extension in `audit/overpass.py`

| Option | Description | Selected |
|--------|-------------|----------|
| Extend both Taginfo and Overpass spot-checks for `maxspeed:coach` | Add `"maxspeed:coach"` to `DEFAULT_TAGINFO_KEYS` and add backward-compatible `top_maxspeed_coach_by_highway` (default empty dict) to `OverpassSpotCheck`. | ✓ |
| Extend Taginfo only | Avoids adding a new field to `OverpassSpotCheck`. | |
| Keep `maxspeed:coach` strictly inside `osm_speeds.py` | Minimal change. | |

**User's choice:** `Extend both Taginfo and Overpass spot-checks for maxspeed:coach`.
**Notes:** Keeps all three OSM audit probes consistent.

### Q3: `data/laws/speed_audit_allowlist.json` `vehicle_class: "bus"` sync

| Option | Description | Selected |
|--------|-------------|----------|
| Exhaustive clean-room sync across all 56 audited European countries | Verify read-only against `westnordost` and add clean-room primary-statute allowlist entries for every verified intentional bus divergence so monthly `osm-speed-audit.yml` produces zero false-positive bus alerts. | ✓ |
| Minimal allowlist (only GB/RO/DE/EE plus CZ/FI) | Let monthly `osm-speed-audit.yml` surface other differences later. | |
| You decide | Keep monthly CI noise-free with strict CC BY 4.0 rationales. | |

**User's choice:** `Exhaustive clean-room sync across all 56 audited European countries`.
**Notes:** Zero OSM text or `CC BY-SA` strings in rationales.

### Q4: Test coverage for `maxspeed:coach` and allowlist parity

| Option | Description | Selected |
|--------|-------------|----------|
| Offline unit tests only (`test_audit_osm_speeds.py` + `test_license_taint_gate.py`) | Deterministic CI; monthly `osm-speed-audit.yml` handles live `westnordost` drift monitoring without brittle live canaries. | ✓ |
| Offline unit tests + opt-in `@live_network` canary | Immediately flags upstream `westnordost` tag edits in live canary runs. | |
| You decide | Follow existing v1.1 canary design. | |

**User's choice:** `Offline unit tests only (test_audit_osm_speeds.py + test_license_taint_gate.py)`.
**Notes:** Keeps live canaries focused on upstream endpoint health.

---

## Workshop descriptions, changelogs & Coach policy docs

### Q1: `description.txt` renderers in `src/ets2_realism/package/metadata.py`

| Option | Description | Selected |
|--------|-------------|----------|
| Update all 3 `description.txt` renderers (Core, ProMods, Combo) | Adds a concise M3 Class III Tempo-100 & seasonal Winter Coach note across Core, ProMods, and Combo Mod Manager descriptions. | ✓ |
| Update Core and ProMods `description.txt` only | Keeps Combo description focused strictly on `FieldOwnershipPolicy`. | |
| Update Core `description.txt` only | Minimal text change confined to Workshop Core listings. | |

**User's choice:** `Update all 3 description.txt renderers (Core, ProMods, Combo)`.
**Notes:** Consistent player-facing messaging across all three editions.

### Q2: Documentation depth in `docs/USER_GUIDE.md` and `README.md`

| Option | Description | Selected |
|--------|-------------|----------|
| Dedicated Coach Speed-Limit Policy section in `docs/USER_GUIDE.md` + concise bullet in `README.md` | Explains the M3 Class III persona, EU `2002/85/EC` 100 km/h limiter, Tempo-100, UK >12m 60 mph, seasonal FI/EE drops + LT non-drop, and key highlights without maintaining a hand-copied 56-row table. | ✓ |
| Full 56-country Summer/Winter Coach reference table in `docs/USER_GUIDE.md` + bullet in `README.md` | Complete country-by-country lookup table synced by tests. | |
| Brief paragraph in `docs/USER_GUIDE.md` only | Minimal docs footprint; leaves `README.md` unchanged. | |

**User's choice:** `Dedicated Coach Speed-Limit Policy section in docs/USER_GUIDE.md + concise bullet in README.md`.
**Notes:** Avoids hand-maintained table drift while thoroughly explaining the policy.

### Q3: Weekly release changelogs (`src/ets2_realism/publish/changelog.py`)

| Option | Description | Selected |
|--------|-------------|----------|
| Show a concise 1-line Coach policy note in the speed-limit diff section whenever `bus` limits change | Explains why `bus` limits shifted right next to the diff without cluttering fuel-only weekly changelogs. | ✓ |
| Always include a static Coach policy note in every weekly changelog | Visible even on fuel-only releases. | |
| Rely strictly on existing automatic per-country `bus` diff rows | No `changelog.py` code change. | |

**User's choice:** `Show a concise 1-line Coach policy note in the speed-limit diff section whenever bus limits change`.
**Notes:** Keeps weekly fuel-only changelogs clean while contextualizing Coach limit updates.

### Q4: Regression assertions for Coach policy docs & copy

| Option | Description | Selected |
|--------|-------------|----------|
| Yes — Add lightweight assertions in `test_docs_sync.py`, `test_package_metadata.py`, and `test_publish_release.py` | Confirms Coach policy copy stays present and clean-room taint-free. | ✓ |
| Keep existing doc tests as-is | Relies on `test_license_taint_gate.py` for taint checks only. | |
| You decide | Add only structural/key-phrase assertions. | |

**User's choice:** `Yes — Add lightweight assertions in test_docs_sync.py, test_package_metadata.py, and test_publish_release.py`.
**Notes:** Prevents silent doc/description regression while staying non-brittle.

---

## Agent's Discretion

- Exact statutory note wording and government URL formatting inside `data/laws/countries/*.json` and `data/laws/speed_audit_allowlist.json` (strictly `CC BY 4.0`, zero taint, sorted UTF-8 no-BOM LF JSON).
- Exact phrasing of the 1-line conditional Coach changelog note and `description.txt` / `docs/USER_GUIDE.md` / `README.md` copy.
- Internal test helper organization in `tests/test_coach_speed_limits.py`.

## Deferred Ideas

None — discussion stayed within Phase 12 scope (non-European ProMods `ME`/`MA`/`TGS` Coach audit remains tracked in `.planning/REQUIREMENTS.md` as `COACH-V2X-01`).
