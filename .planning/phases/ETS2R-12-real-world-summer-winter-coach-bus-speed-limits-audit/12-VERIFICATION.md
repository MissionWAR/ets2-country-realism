---
phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
verified: 2026-12-16T22:25:00Z
status: human_needed
score: 4/6 must-haves verified
behavior_unverified: 2
overrides_applied: 0
behavior_unverified_items:
  - truth: "Automated offline Coach regression tests, SII synthesis/rail preservation, registry validation, wheel bundling (240 files), and license-taint CLI execute green (COACH-03)"
    test: "Run: uv run --offline ets2-realism registry validate && uv run --offline ets2-realism audit taint --json && uv run --offline python -u -m pytest -q tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_promods_builder.py tests/test_validate_invariants.py tests/test_package_synthesize.py tests/test_license_taint_gate.py tests/test_wheel_packaging.py -m \"not live_network and not local_ets2 and not local_promods\""
    expected: "registry validate reports 225 countries with 0 issues; audit taint --json reports ok: true and violation_count: 0; all pytest tests pass including 225-country invariants, 5 negative mutation checks, 55 European statutory pins, 36 Vanilla Summer/Winter SII round-trips + 24 rail blocks, and 240 bundled wheel files."
    why_human: "Verifier subagent sandbox hit Windows exebox error (CreateProcessSecurityEnvironment: The environment is incorrect.) on all Python/uv subprocess invocations after initial git inspection; code, JSON data, and tests are directly verified on disk, but runtime execution could not be independently observed in this verifier process."
  - truth: "Quarantined (specificity, tag_rank) maxspeed:coach precedence, Taginfo/Overpass MockTransport, conditional bus_speed_changed changelog gate, AST DAG isolation, lint/typecheck, and full offline >=85% coverage gate execute green (COACH-04)"
    test: "Run: uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q tests/test_audit_osm_speeds.py tests/test_package_icons_metadata.py tests/test_publish_release.py tests/test_docs_sync.py tests/test_cli_scaffold.py -m \"not live_network and not local_ets2 and not local_promods\" && uv run --offline python -u -m pytest -m \"not live_network and not local_ets2 and not local_promods\" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail"
    expected: "ruff check, ruff format --check, and basedpyright exit 0 with 0 diagnostics; all audit/metadata/changelog/docs/AST-quarantine tests pass; full offline pytest coverage meets >=85% threshold (Note: Plan 12-05 SUMMARY recorded a quota-directed targeted run rather than the full --cov run)."
    why_human: "(specificity, tag_rank) ordering precedence in audit/osm_speeds.py and conditional bus_speed_changed diff insertion in publish/changelog.py are behavior-dependent invariants, and the verifier sandbox could not execute Python/uv subprocesses due to Windows exebox CreateProcessSecurityEnvironment."
human_verification:
  - test: "Run the consolidated Phase 12 offline verification suite (lint, format, typecheck, registry validate, audit taint, targeted Phase 12 tests, and full offline --cov-fail-under=85 gate) in a working shell outside the blocked verifier sandbox."
    expected: "Exit code 0 across ruff check, ruff format --check, basedpyright, ets2-realism registry validate, ets2-realism audit taint --json (ok: true, violation_count: 0), all Phase 12 pytest suites (test_coach_speed_limits.py, test_audit_osm_speeds.py, test_registry_contracts.py, test_package_icons_metadata.py, test_publish_release.py, test_docs_sync.py, test_license_taint_gate.py, test_cli_scaffold.py, test_wheel_packaging.py, test_promods_builder.py, test_validate_invariants.py, test_package_synthesize.py), and >=85% offline coverage."
    why_human: "Windows exebox sandbox returned CreateProcessSecurityEnvironment: The environment is incorrect. for all uv/Python commands in this verifier subagent session, preventing direct runtime execution of behavior-dependent invariants and test suites."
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
covered_digest: "v4:sha256:412825036159f0f738e64daccfd62d32cba05564d247962544bc06330e0d9574"
---

# Phase ETS2R-12: Real-World Summer & Winter Coach (`bus`) Speed Limits Audit — Verification Report

**Phase Goal:** Summer and Winter builds ship verified real-world M3 Class III touring-coach (`bus`) speed limits across all 36 Vanilla+DLC countries and 20 European ProMods territories, protected by cross-class invariant tests, statutory allowlist rationales, quarantined `maxspeed:coach` OSM probing, and updated user/Workshop policy docs.
**Verified:** 2026-12-16T22:25:00Z
**Status:** `human_needed` *(zero code/data gaps found; 2 behavior-dependent / runtime-gate truths require command execution outside the blocked Windows verifier sandbox)*
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | **COACH-01 (36 Vanilla+DLC law files):** All 36 Vanilla+DLC country law files reflect verified Summer & Winter M3 Class III touring-coach (`bus`) limits (`GB` `30/50/60/60 mph` + `tests/test_registry_contracts.py` pin; `RO` `50/80/90/100` + `slow_road 30` & `uncommon`; `DE` `50/80/100/100` with `car==0` untouched; `EE` Summer `50/90/100/100 u=90` → Winter `50/90/90/90`; `FI` Summer `50/80/100/100 u=80` → Winter `50/80/80/100 u=80`; `LV` `50/90/90/90` year-round; `LT` untouched year-round `80/90/100`; `ES/CZ/GR/SK` inversions fixed strictly inside `bus`; `AL` `https://qbz.gov.al/`; `BE/DK/ME/MK/NL/SE/XK` updated) with clean-room `CC BY 4.0` citations and zero `car`/`truck` edits. | ✓ VERIFIED | Directly read all 18 modified Vanilla+DLC files (`de`, `ee`, `fi`, `gb`, `ro`, `al`, `be`, `cz`, `dk`, `es`, `gr`, `lv`, `me`, `mk`, `nl`, `se`, `sk`, `xk`), untouched `lt.json`, and `tests/test_registry_contracts.py` lines 357–361. Confirmed exact integer limits, `max_limit == limit`, `uncommon`/`slow_road` on `ro.json`, `truck.local_road.max_limit == 80` on `se.json`, `https://qbz.gov.al/` on `al.json`, and zero taint strings. |
| 2 | **COACH-02 (20 European ProMods territories):** All 20 European ProMods territory law files reflect verified Summer & Winter `bus` limits (`CY` `80 -> 100` motorway + `https://www.gov.cy/`, `MD` `50/90/90/90` + seasonal headlights, `AD` `Llei 12/2021 Art. 8` + `https://www.consellgeneral.ad/` + `motorway.urban_limit: 40`), with 3-class `motorway.urban_limit == motorway.limit` lockstep alignment across `car`/`truck`/`bus` in all 6 motorway territories (`BY`, `CY`, `GE`, `IE`, `MD`, `UA`), `xk.json` updated, and all 12 other non-motorway microstates untouched. | ✓ VERIFIED | Directly read all 7 modified ProMods EU files (`ad`, `by`, `cy`, `ge`, `ie`, `md`, `ua`) and `xk.json`. Verified exact 3-class `motorway.urban_limit` triples (`BY` 120/90/100, `CY` 100/80/100, `GE` 110/80/80, `IE` 120/90/100, `MD` 110/90/90, `UA` 130/90/90), `md.json` seasonal `lights_mandatory` (`false`/`true`), `ad.json` untouched `40/70/70/70` (`motorway.urban_limit: 40`), and `git diff --stat a767c10..HEAD` confirming zero edits to `ax, fo, gg, gi, im, je, li, mc, mt, sj, sm, va`. |
| 3 | **COACH-03 (Clean-room `speed_audit_allowlist.json`):** Preserves all 11 existing `car` entries and adds 33 clean-room primary-statute `vehicle_class: "bus"` entries (44 total), deterministically sorted by `(iso2, vehicle_class, lane_speed_class, field)` with `verified_date: "2026-12-13"` and zero license-taint markers. | ✓ VERIFIED | Directly read all 357 lines of `data/laws/speed_audit_allowlist.json`. Counted exact 11 `car` (`2026-11-25`) + 33 `bus` (`2026-12-13`) = 44 entries, strictly sorted by `(iso2, vehicle_class, lane_speed_class, field)`, `schema_version: 1`, citing strictly primary EU/national statutes with zero OSM/ODbL/`CC BY-SA`/`westnordost`/wiki terms. |
| 4 | **COACH-04 (Package metadata & Policy docs):** All 3 `description.txt` renderers (`Core`, `ProMods`, `Combo`) in `package/metadata.py`, `docs/USER_GUIDE.md` §7 (concise, no 56-row table), and `README.md` linked capability bullet document the M3 Class III Tempo-100 / EU `2002/85/EC` / UK `60 mph` / Finland & Estonia seasonal policy cleanly, with zero volatile tokens, zero taint strings, and untouched `pyproject.toml`/`uv.lock`. | ✓ VERIFIED | Directly read `src/ets2_realism/package/metadata.py` (lines 27–38, 184, 241, 296), `docs/USER_GUIDE.md` (lines 425–444: 5-row summary table, 7 `| ` lines <= 15, pointing to `data/laws/countries/`), `README.md` (line 26 linking `docs/USER_GUIDE.md#7-coach-bus-speed-limit-policy`), and confirmed `git diff a767c10..HEAD -- pyproject.toml uv.lock` is empty. |
| 5 | **COACH-03 (Behavior-dependent runtime tests & CLI gates):** `tests/test_coach_speed_limits.py` (225-country invariants + 5 synthetic mutation checks + 55 European pins + 36 Vanilla SII round-trips & 24 rail blocks + taint), `tests/test_license_taint_gate.py`, `tests/test_registry_contracts.py`, `tests/test_promods_builder.py`, `tests/test_validate_invariants.py`, `tests/test_wheel_packaging.py` (240 bundled files), `ets2-realism registry validate`, and `ets2-realism audit taint --json` pass offline. | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED | All test code and data files exist, are substantive, function-based, strictly typed, and wired (directly read `tests/test_coach_speed_limits.py` 546 lines, `tests/test_license_taint_gate.py`, `tests/test_registry_contracts.py`). Runtime execution could not be observed in this verifier process due to Windows `exebox` sandbox failure (`CreateProcessSecurityEnvironment: The environment is incorrect.`). Routed to Human Verification. |
| 6 | **COACH-04 (Behavior-dependent quarantined `maxspeed:coach` ordering, conditional changelog gate, AST quarantine & lint/type/coverage gates):** `audit/{models,overpass,osm_speeds}.py` `(specificity, tag_rank)` precedence, Taginfo/Overpass probing, Markdown sanitization, `publish/changelog.py` `bus_speed_changed` conditional callout, AST DAG quarantine, `ruff`/`basedpyright`, and full offline `--cov-fail-under=85` execute green. | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED | Directly read `src/ets2_realism/audit/{models,overpass,osm_speeds}.py`, `src/ets2_realism/publish/changelog.py`, `tests/test_audit_osm_speeds.py`, `tests/test_package_icons_metadata.py`, `tests/test_publish_release.py`, and `tests/test_docs_sync.py`. Precedence logic `(specificity, tag_rank)`, sanitization (`max_len=32/40`), `bus_speed_changed` diff gate, and AST import boundaries are present and sound by code review, but runtime tests, lint/typecheck, and full `--cov` gate could not be executed in this verifier process due to Windows `exebox` sandbox failure. Routed to Human Verification. |

**Score:** 4/6 truths verified (2 present, behavior-unverified)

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
| Lint, format, strict typecheck, registry validate, taint scan | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism registry validate && uv run --offline ets2-realism audit taint --json` | Blocked by Windows sandbox (`exebox: creating sandbox: CreateProcessSecurityEnvironment: The environment is incorrect.`) | ? SKIP |
| Offline Phase 12 pytest suites & `--cov-fail-under=85` gate | `uv run --offline python -u -m pytest -q tests/test_coach_speed_limits.py ...` | Blocked by Windows sandbox (`exebox: creating sandbox: CreateProcessSecurityEnvironment: The environment is incorrect.`) | ? SKIP |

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
| `COACH-03` | `12-04-PLAN.md` | Automated cross-class Coach invariant tests (`bus <= car`, `winter <= summer`, `limit`/`max_limit`, `mph` bounds, `slow_road`/`uncommon`/`train`/`tram`, zero taint) + clean-room `speed_audit_allowlist.json` | ? NEEDS HUMAN | `data/laws/speed_audit_allowlist.json` (44 entries, 33 `bus`, zero taint) and `tests/test_coach_speed_limits.py` (546 lines) + `test_audit_osm_speeds.py` + `test_license_taint_gate.py` directly verified on disk; runtime execution blocked by Windows sandbox `CreateProcessSecurityEnvironment`. |
| `COACH-04` | `12-03-PLAN.md`, `12-05-PLAN.md` | Quarantined `audit/osm_speeds.py` `maxspeed:coach` probing + updated Workshop `description.txt`, conditional changelog callout, and user policy docs | ? NEEDS HUMAN | `audit/{models,overpass,osm_speeds}.py`, `package/metadata.py`, `publish/changelog.py`, `docs/USER_GUIDE.md`, `README.md`, and all corresponding test files directly verified on disk; runtime test/lint/typecheck/coverage execution blocked by Windows sandbox `CreateProcessSecurityEnvironment`. |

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

### Human Verification Required

### 1. Run Consolidated Offline Verification & Coverage Gate

**Test:** Execute the following offline verification command from the repository root (`D:\CODE\Ets2 Mod V2`) in a working shell outside the blocked Windows verifier sandbox:

```powershell
uv run --offline ruff check && `
uv run --offline ruff format --check && `
uv run --offline basedpyright && `
uv run --offline ets2-realism registry validate && `
uv run --offline ets2-realism audit taint --json && `
uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail
```

**Expected:**
- `ruff check`, `ruff format --check`, and `basedpyright` exit `0` with zero diagnostics.
- `ets2-realism registry validate` passes across all `225` countries.
- `ets2-realism audit taint --json` reports `"ok": true` and `"violation_count": 0`.
- Full offline `pytest` passes with `0` failures (covering `test_coach_speed_limits.py`, `test_audit_osm_speeds.py`, `test_registry_contracts.py`, `test_package_icons_metadata.py`, `test_publish_release.py`, `test_docs_sync.py`, `test_license_taint_gate.py`, `test_cli_scaffold.py`, `test_wheel_packaging.py` [`240` bundled files], `test_promods_builder.py`, `test_validate_invariants.py`, `test_package_synthesize.py`) and achieves `>= 85%` coverage.

**Why human:** During this verification run, Windows `exebox` sandbox returned `CreateProcessSecurityEnvironment: The environment is incorrect.` on every `uv`/Python subprocess call after the initial `git` check. Direct line-by-line inspection of all 40 changed files found zero code/data gaps, stubs, or anti-patterns, and Plan `12-05-SUMMARY.md` noted that the final Task 3 run executed a quota-directed targeted subset rather than the full `--cov` suite; running the single command above provides independent runtime proof for both behavior-dependent truths (`COACH-03`, `COACH-04`) and closes the full coverage gate.

---

### Gaps Summary

No code, data, schema, wiring, documentation, or clean-room provenance gaps were found across any of the 40 modified/created Phase 12 files. The phase is marked `human_needed` solely because the verifier subagent could not execute Python/`uv` subprocesses under Windows `exebox` (`CreateProcessSecurityEnvironment`) to independently observe runtime execution of the offline test suites, CLI gates, and `--cov-fail-under=85` check.

---

_Verified: 2026-12-16T22:25:00Z_
_Verifier: the agent (gsd-verifier)_
