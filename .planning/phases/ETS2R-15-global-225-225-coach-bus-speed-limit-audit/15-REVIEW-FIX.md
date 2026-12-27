---
phase: 15
fixed_at: 2026-12-27T00:12:00Z
review_path: .planning/phases/ETS2R-15-global-225-225-coach-bus-speed-limit-audit/15-REVIEW.md
iteration: 1
findings_in_scope: 6
fixed: 6
skipped: 0
status: all_fixed
---

# Phase 15: Code Review Fix Report

**Fixed at:** 2026-12-27T00:12:00Z
**Source review:** `.planning/phases/ETS2R-15-global-225-225-coach-bus-speed-limit-audit/15-REVIEW.md`
**Iteration:** 1

**Summary:**
- Findings in scope: 6
- Fixed: 6
- Skipped: 0

## Verification Environment

- **Execution location:** Main checkout (`D:/CODE/Ets2 Mod V2`, branch `gsd/phase-15-global-225-225-coach-bus-speed-limit-audit`; `workflow.use_worktrees` is `false`).
- **Per-finding verification:** Tier 1 (re-read modified sections) + Tier 2 (JSON/Python syntax check, `ruff check`, `ruff format --check`, `ets2-realism registry validate`, `ets2-realism audit taint --json`, targeted `pytest`).
- **Post-fix regression verification:**
  - `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_docs_sync.py tests/test_package_icons_metadata.py tests/test_registry_contracts.py tests/test_global_registry_expansion.py tests/test_wheel_packaging.py -q --tb=short` → **`124 passed in 40.26s`** (down from 125 due to consolidating the redundant subset test in `WR-04`).
  - `uv run --offline ruff check` → **`All checks passed!`**
  - `uv run --offline ruff format --check` → **`168 files already formatted`**
  - `uv run --offline basedpyright` → **`0 errors, 0 warnings, 0 notes`**
  - `uv run --offline ets2-realism audit taint --json` → **`ok: true`**, `233` files scanned, **`0` violations**

## Fixed Issues

### WR-01: Puerto Rico `bus < truck` inversion contradicts cited `Ley 22-2000 Art. 5.02(f)` parity

**Files modified:** `data/laws/countries/pr.json`
**Commit:** `27f9d29`
**Status:** fixed
**Applied fix:** Preserved `D-04` (`car` and `truck` limits untouched) and added an explicit clean-room scope note in `statutory_notes[]` clarifying that existing `truck` limits (`40 mph local_road`, `50 mph expressway`, `55 mph motorway`) remain intentionally frozen at pre-Phase-15 baseline values under Phase 15 `D-04` scope so the resulting `bus < truck` difference is not mistaken for a statutory rule under `Ley 22-2000 Art. 5.02(f)`. Serialized canonically via `CountryLawRecord.model_copy()` and `serialize_registry_json_bytes()` (UTF-8 no-BOM LF, `sort_keys=True`, `indent=2`, `ensure_ascii=False`) with zero taint and passing `ets2-realism registry validate`.

### WR-02: `_collect_coach_invariant_violations()` misses unlimited `bus == 0` on unlimited-car lanes (`DE`, `IM`)

**Files modified:** `tests/test_coach_speed_limits.py`
**Commit:** `d72dbd9`
**Status:** fixed
**Applied fix:** Updated `_collect_coach_invariant_violations()` to reject `bus_lane.limit == 0` and `bus_lane.urban_limit == 0` unconditionally before checking `car_lane.limit > 0` / `car_lane.urban_limit > 0`, and added a negative sensitivity test mutating `DE` `bus.motorway.limit` to `0` (where `DE` `car.motorway.limit == 0`) verifying `_collect_coach_invariant_violations()` flags `bus.limit=0`.

### WR-03: Hardcoded exact allowlist totals and per-date bucket counts couple unit tests to upstream drift snapshots

**Files modified:** `tests/test_audit_osm_speeds.py`
**Commit:** `0c67f4b`
**Status:** fixed
**Applied fix:** Replaced brittle point-in-time allowlist totals (`== 11`, `== 119`, `== 130`) and exact per-date counts (`33` / `86`) in `test_committed_speed_audit_allowlist_schema_hygiene_and_zero_taint()` with resilient lower-bound and structural invariants (`len(car_entries) >= 11`, `len(bus_entries) >= 119`, `len(allowlist.entries) == len(car_entries) + len(bus_entries)`, `verified_date >= "2026-12-13"`, and every `entry.iso2` exists in the 225-country registry).

### IN-01: Legacy subheading in `docs/USER_GUIDE.md` §7 omits Non-EU ProMods and Global Audit scope

**Files modified:** `docs/USER_GUIDE.md`
**Commit:** `81b2f6f`
**Status:** fixed
**Applied fix:** Renamed `### Key Vanilla + DLC and European ProMods Fixes` at line 450 to `### Key Vanilla + DLC, ProMods, and Global Audit Fixes`; verified `tests/test_docs_sync.py` passes cleanly (`19 passed`).

### IN-02: `build_realism_snapshot()` round-trip test omits `max_limit` and the `148` Global Rest territories

**Files modified:** `tests/test_coach_speed_limits.py`
**Commit:** `ed723f7`
**Status:** fixed
**Applied fix:** Included `lane.max_limit` in the `build_realism_snapshot()` tuple assertion in `test_promods_non_eu_pinned_coach_limits_and_motorway_urban_limit_parity()`, and extended `test_global_225_coach_speed_limits_three_dict_completeness_and_provenance()` to build Summer and Winter `RealismSnapshot` instances (`prices_lock=prices_lock`) and verify all `225` countries (`55` EU + `22` ProMods non-EU + `148` Global Rest, including `PINNED_EUROPEAN_BUS_WINTER_OVERRIDES`) round-trip `(lane_speed_class, limit, urban_limit, max_limit)`.

### WR-04: Already-defended-elsewhere — redundant 55-country taint test strictly subsumed by 225-country test

**Files modified:** `tests/test_license_taint_gate.py`
**Commit:** `939c7d2`
**Status:** fixed: requires human verification
**Applied fix:** Consolidated `test_coach_allowlist_and_audited_european_laws_pass_license_taint_gate()` into `test_all_225_country_laws_and_global_allowlist_pass_license_taint_gate()`, preserving the explicit assertion that all `55` `AUDITED_EUROPEAN_ISO2S` are present among the `225` scanned country JSON files, and removed the redundant subset test.

---

_Fixed: 2026-12-27T00:12:00Z_
_Fixer: the agent (gsd-code-fixer)_
_Iteration: 1_
