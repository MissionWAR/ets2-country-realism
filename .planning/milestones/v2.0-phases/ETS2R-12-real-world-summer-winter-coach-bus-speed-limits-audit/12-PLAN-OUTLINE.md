# Phase 12 Plan Outline: Real-World Summer & Winter Coach (`bus`) Speed Limits Audit

**Phase:** `ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit` (padded: `12`)
**Plans:** 6 plans in 6 sequential waves (fine granularity; `<15` files/plan and `<10` files/task; strictly serialized across waves so `use_worktrees: false` on Windows never hits shared-tree `audit/`, `data/laws/`, or `.git/index.lock` races; zero new PyPI dependencies; `uv.lock`, `RealismSnapshot` schema v1, and `240`-file `_ets2_realism_data` wheel bundle untouched)
**TDD Mode:** Enabled (`12-03`, `12-04`, `12-05` use TDD/RED→GREEN; `12-01`, `12-02`, `12-06` are canonical statutory data plans with tracer-first verified slices)
**Security Enforcement:** OWASP ASVS Level 2 (block on `medium`+ severity; phase-unique `T-12-01`..`T-12-16` threat IDs + `T-12-SC` per plan)

## Plan Decomposition

| Plan ID | Objective | Wave | Depends On | Requirements |
|---------|-----------|------|------------|--------------|
| 12-01 | Audit and update the 5 headline & seasonal Vanilla+DLC country law files (`gb.json`, `ro.json`, `de.json`, `ee.json`, `fi.json`) to verified M3 Class III touring-coach statutes, fixing `RO` & `FI` `bus > car` inversions, enforcing `ee.json` Summer `motorway.urban_limit = 90`, and syncing `tests/test_registry_contracts.py` `GB` `60 mph` pin (6 files) | 1 | none | COACH-01 |
| 12-06 | Audit and update the 13 remaining modified Vanilla+DLC country law files (`be`, `cz`, `dk`, `es`, `gr`, `sk` in Task 1; `al` `https://qbz.gov.al/`, `lv`, `me`, `mk`, `nl`, `se`, `xk` in Task 2), resolving the remaining Vanilla `bus > car` inversions strictly inside `bus` and preserving `lt.json` year-round `80/90/100` (13 files: 6 + 7) | 2 | 12-01 | COACH-01 |
| 12-02 | Audit and update the 7 modified non-vanilla European ProMods territory law files (`BY`, `CY`, `GE`, `IE`, `MD`, `UA` + `AD` note refresh) with verified national Coach statutes (`CY` `100` motorway, `MD` `90` touring coach, `AD` *Llei 12/2021 Art. 8*) and 3-class `motorway.urban_limit == motorway.limit` alignment across `car`, `truck`, and `bus`, leaving 12 non-motorway microstates untouched (7 files) | 3 | 12-06 | COACH-02 |
| 12-03 | Extend quarantined `src/ets2_realism/audit/` (`models.py`, `overpass.py`, `osm_speeds.py`) with `(specificity, tag_rank)` `maxspeed:coach` tag precedence, Taginfo/Overpass `maxspeed:coach` probing, sanitized Markdown rendering, and offline `httpx.MockTransport` + rules-file unit tests while preserving the AST DAG quarantine wall (4 files) | 4 | 12-02 | COACH-04 |
| 12-04 | Create Wave 0 regression suite `tests/test_coach_speed_limits.py` (225-country global Coach invariants, 55 unique audited European statutory Summer/Winter pins covering 36 Vanilla + 20 ProMods EU with `XK` shared, `slow_road`/`uncommon`/`train`/`tram` preservation, taint scan) and sync 33 clean-room `vehicle_class: "bus"` statutory entries in `data/laws/speed_audit_allowlist.json` with offline 24-rule drift absorption & taint tests (4 files) | 5 | 12-01, 12-02, 12-03, 12-06 | COACH-03 |
| 12-05 | Update all 3 Workshop `description.txt` renderers (`package/metadata.py`), emit conditional 1-line Coach diff note (`publish/changelog.py`), add Coach policy docs (`docs/USER_GUIDE.md`, `README.md`) with copy/taint contract tests (`tests/test_package_icons_metadata.py`, `tests/test_publish_release.py`, `tests/test_docs_sync.py`), and run the full integrated Phase 12 offline verification gate (7 files) | 6 | 12-01, 12-02, 12-04, 12-06 | COACH-04 |

---

## File Ownership, Decision Mapping & Threat-ID Allocation

### Waves 1–4 (Sequential Single-Plan Waves — Zero Shared-Tree Contention on `use_worktrees: false`)

#### `12-01` (`type: execute`, Wave 1, `depends_on: []`, Reqs: `COACH-01`)
- **Files Owned (6):**
  - `data/laws/countries/gb.json`, `ro.json`, `de.json`, `ee.json`, `fi.json` (serialized canonically via `serialize_registry_json_bytes()`)
  - `tests/test_registry_contracts.py` (sync `GB` `bus` motorway pin from `(70, 70)` to `(60, 60)`)
- **Locked Decisions:** `D-01`, `D-02` (`GB` `30/50/60/60 mph`), `D-03` (`RO` `50/80/90/100` preserving `slow_road: 30` and `uncommon`), `D-04` (`DE` expressway `100`), `D-05` (`EE` Summer `50/90/100/100` with `motorway.urban_limit = 90` → Winter `50/90/90/90`), `D-06` (`FI` seasonal expressway `100 -> 80`), `D-07` (`RO` and `FI` inversions strictly inside `bus`)
- **Threat-ID Range:** `T-12-01` – `T-12-02`, `T-12-SC`
  - `T-12-01` (Repudiation / Compliance, `high`): `CC BY-SA` / `ODbL` / OSM taint in headline Vanilla+DLC `data/laws/countries/{de,ee,fi,gb,ro}.json`
  - `T-12-02` (Tampering, `medium`): Registry invariant violation (`bus > car`, `ee.json` `urban_limit > 90`, or dropped `max_limit`/`slow_road`/`uncommon`)
- **Tracer Slice:** Task 1 (`gb.json`, `ro.json`, `de.json`, `tests/test_registry_contracts.py` — 4 files) → Task 2 (`ee.json`, `fi.json` — 2 files).

#### `12-06` (`type: execute`, Wave 2, `depends_on: [12-01]`, Reqs: `COACH-01`)
- **Files Owned (13):**
  - Task 1 (6 files): `data/laws/countries/be.json`, `cz.json`, `dk.json`, `es.json`, `gr.json`, `sk.json`
  - Task 2 (7 files): `data/laws/countries/al.json`, `lv.json`, `me.json`, `mk.json`, `nl.json`, `se.json`, `xk.json` (serialized canonically via `serialize_registry_json_bytes()`; `18` unchanged Vanilla+DLC countries including `lt.json` left untouched; does not run `tests/test_registry_contracts.py` in Wave 1 to avoid any race with `12-01`)
- **Locked Decisions:** `D-01` (verified primary statutes for `AL` *Kodi Rrugor Art. 140(3)(f)* replacing `wikibooks.org` with `https://qbz.gov.al/`, `ME` *ZOBS CG Art. 37–38*, `MK` *ZBSRP Art. 40*, `XK` *Law 08/L-186 Art. 54(2)*, plus Tempo-100 `BE`/`DK`/`NL`/`SE` and EU `2002/85/EC` `CZ`), `D-06` (`LV` `50/90/90/90` year-round and verified `LT KET 131.3` non-drop), `D-07` (`ES`, `CZ`, `GR`, `SK`, `LV` inversions strictly inside `bus`)
- **Threat-ID Range:** `T-12-03`, `T-12-16`, `T-12-SC`
  - `T-12-03` (Tampering, `low`): Non-authoritative wiki citation (`wikibooks.org` in `al.json`) or non-canonical JSON formatting across the 13 expansion files
  - `T-12-16` (Repudiation / Compliance, `high`): `CC BY-SA` / `ODbL` / OSM taint or `bus > car` inversion across the 13 expansion Vanilla+DLC files
- **Tracer Slice:** Task 1 (`be`, `cz`, `dk`, `es`, `gr`, `sk` — 6 files) → Task 2 (`al`, `lv`, `me`, `mk`, `nl`, `se`, `xk` — 7 files).

#### `12-02` (`type: execute`, Wave 3, `depends_on: [12-06]`, Reqs: `COACH-02`)
- **Files Owned (7):**
  - `data/laws/countries/ad.json`, `by.json`, `cy.json`, `ge.json`, `ie.json`, `md.json`, `ua.json` (serialized canonically via `serialize_registry_json_bytes()`; `12` other non-motorway microstates/islands verified untouched; shared `xk.json` strictly owned by `12-06`; omits `tests/test_registry_contracts.py` in Wave 1 to avoid any race with `12-01`)
- **Locked Decisions:** `D-01` (verified primary statutes for `CY` `100` coach motorway per Cyprus *gov.cy*, `MD` *RCR HG 357/2009 pct. 47(2)* `90` touring coach, `AD` *Llei 12/2021 Art. 8* note refresh), `D-08` (align `motorway.urban_limit == motorway.limit` across `car`, `truck`, and `bus` in both Summer and Winter for `BY`, `CY`, `GE`, `IE`, `MD`, `UA`; leave 13 non-motorway microstates/islands untouched on `motorway.urban_limit`)
- **Edge-Probe Categories (`COACH-02`):**
  - `adjacency`: exact `motorway.urban_limit == motorway.limit` across all 3 classes in all 6 motorway territories vs strict non-mutation of 13 non-motorway microstates; shared `XK` ownership boundary (`12-01`) yielding `55` unique European files (`36` Vanilla + `20` ProMods EU)
  - `empty`: microstates/islands lacking motorways retaining urban default `motorway.urban_limit`; identical Summer/Winter blocks where no seasonal Coach statute exists
  - `ordering`: deterministic lane order and canonical sorted JSON via `serialize_registry_json_bytes()`
- **Threat-ID Range:** `T-12-04` – `T-12-05`, `T-12-SC`
  - `T-12-04` (Repudiation / Compliance, `high`): `CC BY-SA` / `ODbL` / OSM taint in ProMods EU `data/laws/countries/*.json`
  - `T-12-05` (Tampering, `medium`): Cross-class `motorway.urban_limit` mismatch causing false urban-motorway fines or new `bus > car` inversion, or accidental edits to non-motorway microstates
- **Tracer Slice:** Update `ie.json` and `cy.json` first and verify end-to-end `validate_law_registry()` + `pytest tests/test_promods_builder.py` before expanding to `by.json`, `ge.json`, `md.json`, `ua.json`, and `ad.json`.

#### `12-03` (`type: tdd`, Wave 4, `depends_on: [12-02]`, Reqs: `COACH-04`)
- **Files Owned (4):**
  - `src/ets2_realism/audit/models.py` (add backward-compatible `top_maxspeed_coach_by_highway: dict[str, list[OverpassTagCount]] = Field(default_factory=dict)` to `OverpassSpotCheck`)
  - `src/ets2_realism/audit/overpass.py` (add `"maxspeed:coach"` to `DEFAULT_TAGINFO_KEYS`; collect `coach_buckets` from `tags.get("maxspeed:coach")`)
  - `src/ets2_realism/audit/osm_speeds.py` (update `tag_candidates["bus"]` to `("maxspeed:coach", "maxspeed:coach:conditional", "maxspeed:bus", "maxspeed:bus:conditional")`; track `(specificity, tag_rank)` priority tuple; render sanitized `top_maxspeed_coach_by_highway` in `render_osm_speed_drift_markdown()` when non-empty)
  - `tests/test_audit_osm_speeds.py` (sync Taginfo keys assertion at line 478 + add offline `(specificity, tag_rank)` precedence, Overpass `maxspeed:coach`, and `_sanitize_markdown_inline()` escaping tests using `httpx.MockTransport` — zero `unittest.mock`)
- **Locked Decisions:** `D-10`, `D-11`, offline `maxspeed:coach` testing portion of `D-12`
- **Edge-Probe Categories (`COACH-04` — audit engine):**
  - `boundary`: `(specificity, tag_rank)` tie-breaking boundary (equal-specificity later `maxspeed:coach` beats earlier `maxspeed:bus`, while lower-specificity general `specificity=0` `maxspeed:bus` beats filtered `specificity=1` `maxspeed:coach`); `MAX_OVERPASS_ISO2S = 10` cap; `_sanitize_markdown_inline` `max_len=32/40` boundary truncation; empty `top_maxspeed_coach_by_highway` preserving byte-identical Markdown
  - `precision`: integer unit-conversion rounding contract in `_parse_osm_speed_value()` (`mph` ↔ `kmh`) and deterministic modal count tie-breaking in `_top_counts_by_highway()`
- **Threat-ID Range:** `T-12-06` – `T-12-09`, `T-12-SC`
  - `T-12-06` (Tampering / Spoofing, `medium`): Markdown/HTML/link injection via untrusted Overpass `maxspeed:coach` tag values in `render_osm_speed_drift_markdown()` (mitigated via `_sanitize_markdown_inline()`)
  - `T-12-07` (Elevation of Privilege / Access Control, `high`): AST DAG quarantine violation — `audit/` imported outside `cli/audit_cmd.py` or importing pipeline tiers (`tests/test_cli_scaffold.py`)
  - `T-12-08` (Tampering / DoS, `medium`): Overpass QL injection or unbounded country fan-out (`_ISO2_RE`, `MAX_OVERPASS_ISO2S = 10`, `out tags 500;`)
  - `T-12-09` (Tampering / Integrity, `low`): Equal-specificity rule shadowing dropping `maxspeed:coach` behind `maxspeed:bus`
- **Tracer Slice:** RED→GREEN `(specificity, tag_rank)` `maxspeed:coach` precedence in `audit/osm_speeds.py` verified through `run_osm_speed_audit(rules_file=...)` before expanding to Overpass/Taginfo DTO, fetcher, and sanitized Markdown rendering.

---

### Wave 5 (Wave 0 Regression Suite & Clean-Room Allowlist Sync)

#### `12-04` (`type: tdd`, Wave 5, `depends_on: [12-01, 12-02, 12-03, 12-06]`, Reqs: `COACH-03`)
- **Files Owned (4):**
  - `tests/test_coach_speed_limits.py` (**NEW** — Wave 0 gap closure: 225-country global Coach structural invariants, 55 unique audited European Summer/Winter statutory pins [`VANILLA_36_ISO2S` + `PROMODS_EU_EXTRA_19_ISO2S`, `PROMODS_EU_20_ISO2S = extra_19 | {"XK"}`], 6-country ProMods 3-class `motorway.urban_limit` parity, `slow_road`/`uncommon` on `BG`/`RO`/`TR`, `train`/`tram` preservation via `synthesize_speed_limits_sii()`, and zero `ETS2R-INV-LICENSE-TAINT`)
  - `data/laws/speed_audit_allowlist.json` (append exhaustive clean-room `vehicle_class: "bus"` statutory entries sorted deterministically by `(iso2, vehicle_class, lane_speed_class, field)` via `serialize_registry_json_bytes()`; zero OSM/ODbL/`CC BY-SA` strings)
  - `tests/test_audit_osm_speeds.py` (extend committed allowlist assertions for `vehicle_class == "bus"` Tempo-100 / EU-limiter / UK `>12m` / seasonal entries + offline zero-unacknowledged-bus audit test; strictly sequential after Wave 1 `12-03`)
  - `tests/test_license_taint_gate.py` (assert zero taint across updated `data/laws/speed_audit_allowlist.json` and audited European law JSONs)
- **Locked Decisions:** `D-09`, `D-12` (clean-room allowlist sync + deterministic offline tests; no brittle live canaries in `tests/test_live_canaries.py`)
- **Edge-Probe Categories (`COACH-03`):**
  - `boundary`: exact threshold boundaries for `bus.limit <= car.limit` (`car > 0`), `bus.urban_limit <= car.urban_limit`, `winter <= summer`, `bus.max_limit == bus.limit`, `mph <= 75` (`GB`/`GG`/`IM`/`JE`), exact `55` unique European ISO-2 set (`36` Vanilla + `20` ProMods EU with `XK` overlap)
  - `precision`: exact integer `km/h` and `mph` statutory values with zero floating-point drift (e.g., `GB` exact `60 mph` vs `100 km/h` `~62.14 mph` limiter) and unique canonical `(iso2, vehicle_class, lane_speed_class, field)` allowlist keys
- **Threat-ID Range:** `T-12-10` – `T-12-12`, `T-12-SC`
  - `T-12-10` (Repudiation / Compliance, `high`): `CC BY-SA` / `ODbL` / `OpenStreetMap` / `westnordost` leakage in `data/laws/speed_audit_allowlist.json` `statutory_rationale`
  - `T-12-11` (Tampering, `medium`): Duplicate/malformed allowlist entries or `_ets2_realism_data` bundled file-count regression (`240` files verified by `tests/test_wheel_packaging.py`)
  - `T-12-12` (Tampering / Integrity, `medium`): Cross-class Coach invariant regression across 225 countries or loss of `train`/`tram`/`slow_road`/`uncommon` blocks during SII synthesis
- **Tracer Slice:** Create `tests/test_coach_speed_limits.py` covering the global 225-country invariants and 55-country pins end-to-end against `session_law_registry` and `synthesize_speed_limits_sii()`, then sync `data/laws/speed_audit_allowlist.json` and extend allowlist/taint tests.

---

### Wave 6 (Workshop Metadata, Conditional Changelog, Policy Docs & Full Phase Gate)

#### `12-05` (`type: tdd`, Wave 6, `depends_on: [12-01, 12-02, 12-04, 12-06]`, Reqs: `COACH-04`)
- **Files Owned (7):**
  - `src/ets2_realism/package/metadata.py` (update `render_description_txt()`, `render_promods_description_txt()`, and `render_combo_description_txt()` with M3 Class III Tempo-100 / `100 km/h` EU limiter / UK `60 mph` / `FI`+`EE` seasonal Coach policy; zero volatile timestamps; preserve all 12 D-16 attribution lines)
  - `src/ets2_realism/publish/changelog.py` (emit concise 1-line clean-room Coach policy callout in `_render_snapshot_diff_lines()` **only when `bus` speed limits changed**)
  - `docs/USER_GUIDE.md` (add dedicated **Coach (`bus`) Speed-Limit Policy** section without duplicating a 56-row lookup table; preserve all anchors, UTF-8 no-BOM LF, and standalone install ordering)
  - `README.md` (add concise Coach touring-coach realism bullet in `Key Technical Capabilities`)
  - `tests/test_package_icons_metadata.py` (assert Coach policy phrases, zero volatile tokens, and `check_license_taint_bytes` across all 3 renderers, adding new parametrized coverage for `render_combo_description_txt()`)
  - `tests/test_publish_release.py` (assert 1-line Coach policy callout emitted when `bus` changed [real Summer→Winter `FI`/`EE` diff and mutated `bus` diff] and omitted on fuel-only / non-`bus` diffs)
  - `tests/test_docs_sync.py` (assert Coach Tempo-100 / EU `2002/85/EC` / UK `60 mph` / `FI`+`EE` seasonal / `LT` non-drop policy copy in `docs/USER_GUIDE.md` and bullet in `README.md` with zero taint)
- **Locked Decisions:** `D-13`, `D-14`, `D-15`
- **Edge-Probe Categories (`COACH-04` — changelog & copy boundary):**
  - `boundary`: `bus_speed_changed` exact predicate in `_render_snapshot_diff_lines()` — emits 1-line Coach callout iff `prev_c.speed_limits.get("bus") != curr_c.speed_limits.get("bus")` for any common country; emits 0 Coach callout lines on fuel-only, `car`-only, or identical-snapshot diffs
  - `precision`: deterministic UTF-8 no-BOM LF byte equality (`render_*_description_txt(edition) == render_*_description_txt(edition)`) and `0 < len(raw) < MAX_SCS_FILE_BYTES`
- **Threat-ID Range:** `T-12-13` – `T-12-15`, `T-12-SC`
  - `T-12-13` (Information Disclosure / Compliance, `medium`): Forbidden license-taint markers or volatile ISO dates/version tokens leaking into `description.txt`, `CHANGELOG_*.md`, `docs/USER_GUIDE.md`, or `README.md`
  - `T-12-14` (Tampering, `low`): Broken relative links/anchors, BOM/CRLF corruption, or stale tokens in user documentation (`tests/test_docs_sync.py`)
  - `T-12-15` (Access Control / DAG, `medium`): `package/` or `publish/` importing quarantined `audit/` or `fetch/` (`tests/test_cli_scaffold.py`)
- **Tracer Slice & Final Phase 12 Gate:** RED→GREEN all 3 `description.txt` renderers (`metadata.py` + `test_package_icons_metadata.py`), then conditional Coach changelog (`changelog.py` + `test_publish_release.py`), then `docs/USER_GUIDE.md` + `README.md` + `test_docs_sync.py`, culminating in the **full integrated Phase 12 offline gate**:
  - `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright`
  - `uv run --offline ets2-realism audit taint --json`
  - `uv run --offline python -u -m pytest tests/test_wheel_packaging.py tests/test_cli_scaffold.py tests/test_coach_speed_limits.py -q`
  - `uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` *(uses `core = "sysmon"` from `pyproject.toml`)*
  - Plus documented optional manual online advisory command (`ets2-realism audit osm-speeds --iso2 <55-EU-ISO2s>`) per `12-VALIDATION.md`.

---

## Cross-Phase Learnings Applied

- `[from Phase 11 LEARNINGS]` Preserve AST DAG isolation walls permanently locked in `tests/test_cli_scaffold.py:test_phase5_ast_dag_isolation_walls` (`audit/` imported solely by `cli/audit_cmd.py`; `package/` and `publish/` never import `audit/` or `fetch/`).
- `[from Phase 11 LEARNINGS]` Run Windows `pwsh` pytest commands unbuffered (`uv run --offline python -u -m pytest ...`) with explicit command wakeup timeouts (`NotificationTimeoutSeconds`) to prevent stalled full-suite runs.
- `[from Phase 11 LEARNINGS]` Keep `pyproject.toml`, `uv.lock`, `data/baselines/ets2_1.62_def/`, and `_ets2_realism_data` wheel bundle (`240` files) completely unchanged.

---

## Multi-Source Coverage Audit

| SOURCE | ID | Feature / Requirement | Plan(s) | Status | Notes |
|--------|----|-----------------------|---------|--------|-------|
| GOAL | — | Verified Summer/Winter Coach (`bus`) speed limits across 36 Vanilla+DLC + 20 ProMods EU, cross-class invariants + allowlist, quarantined `maxspeed:coach`, updated docs/Workshop copy | 12-01..12-06 | COVERED | Full 6-plan, 3-wave delivery (`<15` files/plan, `<10` files/task) |
| REQ | COACH-01 | 36 Vanilla+DLC verified Summer/Winter `bus` statutes + zero `bus > car` inversions + clean-room citations | 12-01, 12-06, 12-04 | COVERED | 5 headline (`12-01`) + 13 expansion (`12-06`) + 18 verified unchanged |
| REQ | COACH-02 | 20 ProMods EU verified Summer/Winter `bus` statutes + consistent `motorway.urban_limit` (`BY`, `CY`, `GE`, `IE`, `MD`, `UA`) | 12-02, 12-04 | COVERED | 6 motorway files + `AD` note refresh + `XK` in `12-06` (`55` unique files) |
| REQ | COACH-03 | Automated cross-class Coach regression suite (`tests/test_coach_speed_limits.py`) + clean-room `speed_audit_allowlist.json` | 12-04 | COVERED | Global 225-country invariants + 55 EU pins + 33 clean-room `bus` allowlist entries |
| REQ | COACH-04 | Quarantined `maxspeed:coach` OSM/Taginfo/Overpass probing + `description.txt` / changelog / `docs/USER_GUIDE.md` / `README.md` | 12-03, 12-05 | COVERED | Split cleanly between `audit/` (`12-03`) and metadata/changelog/docs (`12-05`) |
| CONTEXT | D-01..D-07 | M3 Class III persona, `GB 60 mph`, `RO 50/80/90/100`, `DE exp 100`, `EE 100->90`, `LV 90` + `FI`/`EE`/`LT`, 5 Vanilla inversions | 12-01, 12-06, 12-02 | COVERED | All 7 decisions mapped to exact JSON files + primary statutes |
| CONTEXT | D-08..D-09 | ProMods 6-country 3-class `motorway.urban_limit` parity + global/pinned `tests/test_coach_speed_limits.py` | 12-02, 12-04 | COVERED | 13 non-motorway microstates untouched; `55` unique EU ISO-2s |
| CONTEXT | D-10..D-12 | `maxspeed:coach` precedence, Taginfo/Overpass extension, clean-room allowlist sync & offline unit tests | 12-03, 12-04 | COVERED | Zero brittle live canaries; zero license taint |
| CONTEXT | D-13..D-15 | All 3 `description.txt` renderers, `docs/USER_GUIDE.md` + `README.md` + conditional changelog note, doc/copy sync tests | 12-05 | COVERED | Uses actual committed `tests/test_package_icons_metadata.py` |
| RESEARCH | Traps 1–5 | `ee.json` Summer `mw.urban_limit=90`, `55` unique EU count, `test_package_icons_metadata.py` + `render_combo_description_txt`, `(specificity, tag_rank)` tie-break, `test_registry_contracts.py:360` & `test_audit_osm_speeds.py:478` pins | 12-01..12-06 | COVERED | Every research-discovered trap explicitly addressed |

## OUTLINE COMPLETE
