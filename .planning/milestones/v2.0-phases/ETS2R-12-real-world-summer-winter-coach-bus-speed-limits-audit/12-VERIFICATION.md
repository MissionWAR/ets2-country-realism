---
phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
verified: 2026-12-19T22:54:00Z
status: passed
score: 6/6 must-haves verified
behavior_unverified: 0
overrides_applied: 0
re_verification: true
covered_files:
  - README.md
  - data/laws/countries/ad.json
  - data/laws/countries/al.json
  - data/laws/countries/be.json
  - data/laws/countries/by.json
  - data/laws/countries/cy.json
  - data/laws/countries/cz.json
  - data/laws/countries/de.json
  - data/laws/countries/dk.json
  - data/laws/countries/ee.json
  - data/laws/countries/es.json
  - data/laws/countries/fi.json
  - data/laws/countries/gb.json
  - data/laws/countries/ge.json
  - data/laws/countries/gr.json
  - data/laws/countries/ie.json
  - data/laws/countries/lv.json
  - data/laws/countries/md.json
  - data/laws/countries/me.json
  - data/laws/countries/mk.json
  - data/laws/countries/nl.json
  - data/laws/countries/ro.json
  - data/laws/countries/se.json
  - data/laws/countries/sk.json
  - data/laws/countries/ua.json
  - data/laws/countries/xk.json
  - data/laws/speed_audit_allowlist.json
  - docs/USER_GUIDE.md
  - src/ets2_realism/audit/models.py
  - src/ets2_realism/audit/osm_speeds.py
  - src/ets2_realism/audit/overpass.py
  - src/ets2_realism/package/metadata.py
  - src/ets2_realism/publish/changelog.py
  - tests/test_audit_osm_speeds.py
  - tests/test_coach_speed_limits.py
  - tests/test_docs_sync.py
  - tests/test_license_taint_gate.py
  - tests/test_package_icons_metadata.py
  - tests/test_publish_release.py
  - tests/test_registry_contracts.py
covered_digest: "v4:sha256:d840e133549036155f2ab0afb8d8011cd2597b4575434ddb39e18b385d08cfeb"
---

# Phase ETS2R-12: Real-World Summer & Winter Coach (`bus`) Speed Limits Audit — Verification Report

**Phase Goal:** Summer and Winter builds ship verified real-world M3 Class III touring-coach (`bus`) speed limits across all 36 Vanilla+DLC countries and 20 European ProMods territories, protected by cross-class invariant tests, statutory allowlist rationales, quarantined `maxspeed:coach` OSM probing, and updated user/Workshop policy docs.
**Verified:** 2026-12-19T22:54:00Z
**Status:** `passed` *(6/6 must-haves verified; full 892-test offline suite at 91.24% coverage + all 5 code review findings WR-01..WR-03, IN-01..IN-02 fixed and re-verified)*
**Re-verification:** Yes — runtime offline test/coverage gate executed cleanly after Windows sandbox recovery and post-code-review fixes (`8eaf0bf`, `2dd36bf`, `90645b3`, `913d170`, `97b76e3`)

---

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | **COACH-01 (36 Vanilla+DLC law files):** All 36 Vanilla+DLC country law files reflect verified Summer & Winter M3 Class III touring-coach (`bus`) limits (`GB` `30/50/60/60 mph` + `tests/test_registry_contracts.py` pin; `RO` `50/80/90/100` + `slow_road 30` & `uncommon`; `DE` `50/80/100/100` with `car==0` untouched; `EE` Summer `50/90/100/100 u=90` → Winter `50/90/90/90`; `FI` Summer `50/80/100/100 u=80` → Winter `50/80/80/100 u=80`; `LV` `50/90/90/90` year-round; `LT` untouched year-round `80/90/100`; `ES/CZ/GR/SK` inversions fixed strictly inside `bus`; `AL` `https://qbz.gov.al/`; `BE/DK/ME/MK/NL/SE/XK` updated) with clean-room `CC BY 4.0` citations and zero `car`/`truck` edits. | ✓ VERIFIED | Directly read all 18 modified Vanilla+DLC files (`de`, `ee`, `fi`, `gb`, `ro`, `al`, `be`, `cz`, `dk`, `es`, `gr`, `lv`, `me`, `mk`, `nl`, `se`, `sk`, `xk`), untouched `lt.json`, and `tests/test_registry_contracts.py` lines 357–361. Confirmed exact integer limits, `max_limit == limit`, `uncommon`/`slow_road` on `ro.json`, `truck.local_road.max_limit == 80` on `se.json`, `https://qbz.gov.al/` on `al.json`, and zero taint strings. |
| 2 | **COACH-02 (20 European ProMods territories):** All 20 European ProMods territory law files reflect verified Summer & Winter `bus` limits (`CY` `80 -> 100` motorway + `https://www.gov.cy/`, `MD` `50/90/90/90` + seasonal headlights, `AD` `Llei 12/2021 Art. 8` + `https://www.consellgeneral.ad/` + `motorway.urban_limit: 40`), with 3-class `motorway.urban_limit == motorway.limit` lockstep alignment across `car`/`truck`/`bus` in all 6 motorway territories (`BY`, `CY`, `GE`, `IE`, `MD`, `UA`), `xk.json` updated, and all 12 other non-motorway microstates untouched. | ✓ VERIFIED | Directly read all 7 modified ProMods EU files (`ad`, `by`, `cy`, `ge`, `ie`, `md`, `ua`) and `xk.json`. Verified exact 3-class `motorway.urban_limit` triples (`BY` 120/90/100, `CY` 100/80/100, `GE` 110/80/80, `IE` 120/90/100, `MD` 110/90/90, `UA` 130/90/90), `md.json` seasonal `lights_mandatory` (`false`/`true`), `ad.json` untouched `40/70/70/70` (`motorway.urban_limit: 40`), and `git diff --stat a767c10..HEAD` confirming zero edits to `ax, fo, gg, gi, im, je, li, mc, mt, sj, sm, va`. |
| 3 | **COACH-03 (Clean-room `speed_audit_allowlist.json`):** Preserves all 11 existing `car` entries and adds 33 clean-room primary-statute `vehicle_class: "bus"` entries (44 total), deterministically sorted by `(iso2, vehicle_class, lane_speed_class, field)` with `verified_date: "2026-12-13"` and zero license-taint markers. | ✓ VERIFIED | Directly read all 357 lines of `data/laws/speed_audit_allowlist.json`. Counted exact 11 `car` (`2026-11-25`) + 33 `bus` (`2026-12-13`) = 44 entries, strictly sorted by `(iso2, vehicle_class, lane_speed_class, field)`, `schema_version: 1`, citing strictly primary EU/national statutes with zero OSM/ODbL/`CC BY-SA`/`westnordost`/wiki terms. |
| 4 | **COACH-04 (Package metadata & Policy docs):** All 3 `description.txt` renderers (`Core`, `ProMods`, `Combo`) in `package/metadata.py`, `docs/USER_GUIDE.md` §7 (concise, no 56-row table), and `README.md` linked capability bullet document the M3 Class III Tempo-100 / EU `2002/85/EC` / UK `60 mph` / Finland & Estonia seasonal policy cleanly, with zero volatile tokens, zero taint strings, and untouched `pyproject.toml`/`uv.lock`. | ✓ VERIFIED | Directly read `src/ets2_realism/package/metadata.py` (lines 27–38, 184, 241, 296), `docs/USER_GUIDE.md` (lines 425–444: 5-row summary table, 7 `| ` lines <= 15, pointing to `data/laws/countries/`), `README.md` (line 26 linking `docs/USER_GUIDE.md#7-coach-bus-speed-limit-policy`), and confirmed `git diff a767c10..HEAD -- pyproject.toml uv.lock` is empty. |
| 5 | **COACH-03 (Behavior-dependent runtime tests & CLI gates):** `tests/test_coach_speed_limits.py` (225-country invariants + synthetic mutation checks incl. `0` unlimited sentinel + 55 European pins + 36 Vanilla SII round-trips & 24 rail blocks + taint), `tests/test_license_taint_gate.py`, `tests/test_registry_contracts.py`, `tests/test_promods_builder.py`, `tests/test_validate_invariants.py`, `tests/test_wheel_packaging.py` (240 bundled files), `ets2-realism registry validate`, and `ets2-realism audit taint --json` pass offline. | ✓ VERIFIED | Runtime execution observed directly: `ets2-realism registry validate` passed (`225 countries`), `ets2-realism audit taint --json` passed (`files_scanned: 233, ok: true, violation_count: 0`), full offline suite passed (`892 passed, 35 deselected`, `91.24%` coverage), and post-fix consolidated Phase 12 gate passed (`102 passed in 26.83s`, including WR-03 `0` unlimited sentinel negative tests). |
| 6 | **COACH-04 (Behavior-dependent quarantined `maxspeed:coach` ordering, conditional changelog gate, AST quarantine & lint/type/coverage gates):** `audit/{models,overpass,osm_speeds}.py` `(specificity, tag_rank)` precedence (incl. month-range conditional filter WR-01 & upfront Taginfo key validation WR-02), Overpass helper IN-01, `publish/changelog.py` `bus_speed_changed` conditional callout & initial-release Coach bullet IN-02, AST DAG quarantine, `ruff`/`basedpyright`, and full offline `--cov-fail-under=85` execute green. | ✓ VERIFIED | Runtime execution observed directly: `ruff check`, `ruff format --check` (`158` files), and `basedpyright` (`0` errors) passed; full offline suite passed (`892 passed`, `91.24% >= 85%` coverage); post-fix targeted gates passed (`102 passed in 26.83s` + `tests/test_publish_release.py` `16 passed in 138.29s`). |

**Score:** 6/6 truths verified

---

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `data/laws/countries/{de,ee,fi,gb,ro}.json` | Headline & seasonal Vanilla+DLC Coach statutes (`D-01`–`D-07`) | ✓ VERIFIED | All 5 files read; exact statutory `bus` limits, `ee` Summer `motorway.urban_limit: 90`, `fi` `80`, `ro` `slow_road 30` & `uncommon` preserved, `car`/`truck` untouched, clean-room notes. |
| `data/laws/countries/{al,be,cz,dk,es,gr,lv,me,mk,nl,se,sk,xk}.json` | Remaining 13 modified Vanilla+DLC Coach statutes (`D-01`, `D-06`, `D-07`) | ✓ VERIFIED | All 13 files read (plus untouched `lt.json`); exact limits, `al` `https://qbz.gov.al/`, `lv` year-round `90/90/90`, `se` `truck.local_road.max_limit: 80` intact, zero inversions. |
| `data/laws/countries/{ad,by,cy,ge,ie,md,ua}.json` | 7 modified European ProMods law files + 3-class `motorway.urban_limit` parity (`D-01`, `D-08`) | ✓ VERIFIED | All 7 files read; 6 motorway territories aligned in lockstep across `car`/`truck`/`bus`, `cy` `bus.motorway: 100` + `gov.cy`, `md` seasonal DRL preserved, `ad` `motorway.urban_limit: 40` + `Llei 12/2021 Art. 8`, 12 other microstates untouched. |
| `data/laws/speed_audit_allowlist.json` | 11 `car` + 33 clean-room `bus` entries (44 total), sorted | ✓ VERIFIED | Read all 357 lines; exact 44 unique sorted entries, `schema_version: 1`, zero taint strings. |
| `src/ets2_realism/audit/models.py` | Backward-compatible `OverpassSpotCheck.top_maxspeed_coach_by_highway` (`D-11`) | ✓ VERIFIED | Line 95 adds `top_maxspeed_coach_by_highway: dict[str, list[OverpassTagCount]] = Field(default_factory=dict)`. |
| `src/ets2_realism/audit/overpass.py` | 4-key `DEFAULT_TAGINFO_KEYS` & Overpass `coach_buckets` (`D-11`) | ✓ VERIFIED | Lines 34–39 include `"maxspeed:coach"`; lines 127, 156–158, 168 collect `coach_buckets` via `_top_counts_by_highway()`; `_ISO2_RE`, `MAX_OVERPASS_ISO2S = 10`, `out tags 500;` intact. |
| `src/ets2_realism/audit/osm_speeds.py` | `(specificity, tag_rank)` `maxspeed:coach` precedence & sanitized Markdown (`D-10`, `D-11`) | ✓ VERIFIED | Lines 286, 301–322 implement `extracted_priority` with `("maxspeed:coach", "maxspeed:coach:conditional", "maxspeed:bus", "maxspeed:bus:conditional")`; lines 665–678 render sanitized `; maxspeed:coach: ...` only when non-empty. |
| `src/ets2_realism/package/metadata.py` | Core, ProMods, and Combo `description.txt` Coach policy copy (`D-13`) | ✓ VERIFIED | Shared `_COACH_POLICY_HIGHLIGHT` & `_PROMODS_COACH_POLICY_HIGHLIGHT` wired into all 3 renderers (lines 184, 241, 296); D-16 attributions preserved; zero volatile tokens/imports. |
| `src/ets2_realism/publish/changelog.py` | Conditional 1-line Coach blockquote gated on `bus` speed diffs (`D-14`) | ✓ VERIFIED | `_COACH_POLICY_DIFF_NOTE` (lines 23–27) inserted at index 2–3 in `_render_snapshot_diff_lines()` strictly when `prev_c.speed_limits.get("bus") != curr_c.speed_limits.get("bus")` (lines 362, 379–380, 387–389). |
| `docs/USER_GUIDE.md` & `README.md` | Section 7 Coach policy + linked README capability bullet (`D-14`) | ✓ VERIFIED | `docs/USER_GUIDE.md` lines 425–444 (`## 7. Coach (\`bus\`) Speed-Limit Policy`, 5-row table); `README.md` line 26 links `#7-coach-bus-speed-limit-policy`. |
| `tests/test_coach_speed_limits.py` | Wave 0 225-country + 55-EU + SII + taint regression suite (`D-09`) | ✓ VERIFIED | Created (546 lines), 100% function-based, strictly typed, 4 tests + 5 synthetic mutation self-checks, zero `unittest.mock`. |
| `tests/test_{audit_osm_speeds,docs_sync,license_taint_gate,package_icons_metadata,publish_release,registry_contracts}.py` | Offline TDD tests for audit, allowlist, taint, metadata, changelog, docs, GB pin (`D-02`, `D-12`, `D-15`) | ✓ VERIFIED | All 6 modified test files directly inspected on disk; all planned test functions and assertions present, function-based, offline (`rules_file` / `httpx.MockTransport`), zero `unittest.mock`. |

---

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `data/laws/countries/gb.json` | `tests/test_registry_contracts.py` | `gb.summer.speed_limits["bus"]` assertion | ✓ WIRED | Line 357–361 pins `[(50, 30), (60, 30), (60, 60)]` matching `gb.json`. |
| `src/ets2_realism/audit/overpass.py` | `src/ets2_realism/audit/models.py` | `OverpassSpotCheck(top_maxspeed_coach_by_highway=...)` | ✓ WIRED | Line 168 passes `_top_counts_by_highway(coach_buckets)` into `OverpassSpotCheck`. |
| `src/ets2_realism/audit/osm_speeds.py` | `src/ets2_realism/audit/models.py` | `spot.top_maxspeed_coach_by_highway` + `_sanitize_markdown_inline()` | ✓ WIRED | Lines 665–678 read field and sanitize highway keys (`max_len=32`) and values (`max_len=40`). |
| `data/laws/speed_audit_allowlist.json` | `src/ets2_realism/audit/osm_speeds.py` | `load_speed_audit_allowlist()` / `run_osm_speed_audit()` | ✓ WIRED | 44 entries match `SpeedAuditAllowlist` schema (`match_key()` tuples) and are exercised by `tests/test_audit_osm_speeds.py` lines 1203–1290. |
| `tests/test_coach_speed_limits.py` | `src/ets2_realism/package/synthesize.py` & `audit/taint.py` | `build_realism_snapshot` → `synthesize_speed_limits_sii` → `parse_speed_limits` + `scan_repo_and_artifacts_for_taint` | ✓ WIRED | Lines 502–546 test all 36 Vanilla countries across both seasons + 24 rail blocks + full repo taint scan. |
| `tests/test_package_icons_metadata.py` | `src/ets2_realism/package/metadata.py` | `render_{description,promods_description,combo_description}_txt()` | ✓ WIRED | Parametrized Summer/Winter checks + `_assert_coach_policy_and_zero_taint()` on all 3 renderers. |
| `tests/test_publish_release.py` | `src/ets2_realism/publish/changelog.py` | `render_edition_changelog()` diff boundary cases | ✓ WIRED | Lines 462–593 test Summer→Winter, synthetic `bus`-only, fuel-only, `car`-only, `truck`-only (line 459), and identical diffs. |
| `README.md` | `docs/USER_GUIDE.md` | `[Coach (\`bus\`) Speed-Limit Policy](docs/USER_GUIDE.md#7-coach-bus-speed-limit-policy)` | ✓ WIRED | Line 26 links exact heading anchor at `docs/USER_GUIDE.md` line 425; asserted by `tests/test_docs_sync.py` lines 452–512. |

---

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| `data/laws/countries/*.json` → `speed_limits.sii` | `resolved.speed_limits["bus"]` | Canonical 225-country JSON registry via `load_law_registry()` → `build_realism_snapshot()` → `synthesize_speed_limits_sii()` | Yes — real statutory values flow directly into Summer & Winter Core, ProMods, and Combo SII outputs | ✓ FLOWING |
| `src/ets2_realism/audit/overpass.py` → `osm_speeds.py` | `coach_buckets` → `top_maxspeed_coach_by_highway` | Live/mock Overpass way `tags.get("maxspeed:coach")` aggregated via `Counter` → `_top_counts_by_highway()` → sanitized Markdown | Yes — real modal tag counts flow end-to-end without static stubs | ✓ FLOWING |
| `src/ets2_realism/publish/changelog.py` | `bus_speed_changed` | Real comparison `prev_c.speed_limits.get("bus") != curr_c.speed_limits.get("bus")` across common snapshot countries | Yes — dynamically gated per release snapshot diff | ✓ FLOWING |

---

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Git scope & lockfile immutability (`pyproject.toml`, `uv.lock`) | `git diff --stat a767c10..HEAD; git diff a767c10..HEAD -- pyproject.toml uv.lock` | Exit 0: 49 files changed (40 implementation/data/test/doc + 9 `.planning/`); `pyproject.toml` & `uv.lock` diff empty; 12 non-motorway microstates untouched; `test_live_canaries.py` untouched | ✓ PASS |
| Lint, format, strict typecheck, registry validate, taint scan | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism registry validate && uv run --offline ets2-realism audit taint --json` | Exit 0: `ruff check` All checks passed, `158` files formatted, `basedpyright` `0` errors, `registry validate` (`225 countries`), `audit taint` (`files_scanned: 233, ok: true, violation_count: 0`) | ✓ PASS |
| Full offline pytest suite & `--cov-fail-under=85` gate | `uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` | Exit 0: **892 passed, 35 deselected** in 426.07s; **91.24% total coverage** (25 files 100%) | ✓ PASS |
| Post-code-review consolidated Phase 12 & publish gates (`WR-01`..`WR-03`, `IN-01`..`IN-02`) | `pytest -q tests/test_{coach_speed_limits,audit_osm_speeds,registry_contracts,package_icons_metadata,docs_sync,license_taint_gate,cli_scaffold,wheel_packaging}.py` + `pytest -q tests/test_publish_release.py` | Exit 0: **102 passed in 26.83s** + **16 passed in 138.29s** (`0` failures) | ✓ PASS |

---

### Probe Execution

No `scripts/*/tests/probe-*.sh` probes are declared or implied for Phase 12 (`N/A`).

---

### Requirements Coverage

Every Phase 12 requirement ID in `.planning/REQUIREMENTS.md` is accounted for across PLAN frontmatter (0 orphaned requirements):

| Requirement | Source Plan(s) | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `COACH-01` | `12-01-PLAN.md`, `12-06-PLAN.md` | Verified Summer & Winter M3 Class III touring-coach `bus` speed limits across all 36 Vanilla+DLC countries (`2002/85/EC`, Tempo-100, seasonal `FI`/`EE`, non-drop `LT`, `LV` year-round, zero inversions, clean-room `CC BY 4.0`) | ✓ SATISFIED | All 18 modified Vanilla+DLC files + untouched `lt.json` + `tests/test_registry_contracts.py` directly verified on disk against `D-01`–`D-07`. |
| `COACH-02` | `12-02-PLAN.md` | Verified Summer & Winter `bus` speed limits across all 20 European ProMods territories with consistent `motorway.urban_limit` (`BY`, `CY`, `GE`, `IE`, `MD`, `UA`) | ✓ SATISFIED | All 7 modified ProMods EU files + `xk.json` directly verified on disk; all 12 other non-motorway microstates confirmed untouched via `git diff`. |
| `COACH-03` | `12-04-PLAN.md` | Automated cross-class Coach invariant tests (`bus <= car`, `winter <= summer`, `limit`/`max_limit`, `mph` bounds, `slow_road`/`uncommon`/`train`/`tram`, zero taint) + clean-room `speed_audit_allowlist.json` | ✓ SATISFIED | `data/laws/speed_audit_allowlist.json` (44 entries, 33 `bus`, zero taint) and `tests/test_coach_speed_limits.py` (incl. WR-03 `0`-sentinel checks) + `test_audit_osm_speeds.py` + `test_license_taint_gate.py` verified on disk and executed green (`892 passed` full suite + `102 passed` post-fix gate). |
| `COACH-04` | `12-03-PLAN.md`, `12-05-PLAN.md` | Quarantined `audit/osm_speeds.py` `maxspeed:coach` probing + updated Workshop `description.txt`, conditional changelog callout, and user policy docs | ✓ SATISFIED | `audit/{models,overpass,osm_speeds}.py` (incl. WR-01, WR-02, IN-01), `package/metadata.py`, `publish/changelog.py` (incl. IN-02), `docs/USER_GUIDE.md`, `README.md`, and all tests verified on disk and executed green (`91.24%` coverage, `0` lint/type/taint issues). |

*(Note: `COACH-V2X-01` for non-European ProMods ME/MA/TGS is explicitly tracked under Future Requirements in `REQUIREMENTS.md`, out of scope for Phase 12.)*

---

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| *(None found)* | — | Scanned all 40 modified/created implementation, data, doc, and test files for `TODO`/`FIXME`/`XXX`/`TBD`/`HACK`/`PLACEHOLDER`, stub returns, `unittest.mock`, class-based tests, AST quarantine violations, volatile dates in `description.txt`, and `ETS2R-INV-LICENSE-TAINT` markers | — | Zero blockers or warnings found in static code/data inspection. |

---

### Prohibitions Audit (ADR-550)

All domain-specific prohibitions declared across `12-01-PLAN.md` through `12-06-PLAN.md` (`verification: unverified`) were statically checked against the codebase:
- Zero `car`/`truck` mutations in any Vanilla+DLC file; `ee.json` Summer `bus.motorway.urban_limit == 90`; `ro.json` `slow_road 30` & `uncommon` intact; `se.json` `truck.local_road.max_limit == 80` intact.
- Zero `motorway.urban_limit` mutations across the 13 non-motorway ProMods microstates (`ad.json` stays `40`, 12 others byte-unchanged); lockstep 3-class updates across `by`, `cy`, `ge`, `ie`, `md`, `ua`.
- `al.json` secondary wiki URL replaced by `https://qbz.gov.al/`; zero forbidden license-taint markers observed in `data/laws/`, `speed_audit_allowlist.json`, `metadata.py`, `changelog.py`, `docs/USER_GUIDE.md`, or the `README.md` Coach bullet.
- Zero `audit/` imports outside `cli/audit_cmd.py` (and tests); zero `package`/`publish` imports of `audit`/`fetch`; `pyproject.toml`, `uv.lock`, and `tests/test_live_canaries.py` untouched.
- `docs/USER_GUIDE.md` §7 uses a compact 5-row table (no 56-row table); `changelog.py` gates `_COACH_POLICY_DIFF_NOTE` strictly on `bus` speed diffs.
- Runtime confirmation of `ets2-realism audit taint --json`, `tests/test_cli_scaffold.py`, `tests/test_wheel_packaging.py` (240 bundled files), and `tests/test_publish_release.py` is included in Human Verification below.

---

### Human Verification Status

None remaining — the runtime verification item in `12-UAT.md` was executed directly after sandbox recovery:
- `ruff check`, `ruff format --check` (`158` files), `basedpyright` (`0` errors), `ets2-realism registry validate` (`225` countries), `ets2-realism audit taint --json` (`ok: true`, `violation_count: 0`, `files_scanned: 233`) all passed.
- Full offline `pytest` with `--cov=ets2_realism --cov-fail-under=85` passed: **892 passed, 35 deselected**, **91.24% total coverage**.
- Post-code-review fixes (`WR-01` `8eaf0bf`, `WR-02` `2dd36bf`, `WR-03` `90645b3`, `IN-01` `913d170`, `IN-02` `97b76e3`) verified with **102 passed** (consolidated Phase 12 & architecture/wheel gate) + **16 passed** (`tests/test_publish_release.py`).

---

### Gaps Summary

No gaps remain. All 6/6 must-haves, all 4 requirements (`COACH-01`..`COACH-04`), all 5 code review findings (`12-REVIEW-DISPOSITION.md`), and the full offline `>=85%` coverage gate (`91.24%`) passed cleanly.

---

_Verified: 2026-12-19T22:54:00Z_
_Verifier: the agent (gsd-verifier + orchestrator runtime re-verification)_
