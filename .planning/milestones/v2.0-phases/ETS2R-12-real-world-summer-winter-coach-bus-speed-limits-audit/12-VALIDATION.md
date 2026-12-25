---
phase: "12"
slug: "real-world-summer-winter-coach-bus-speed-limits-audit"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-13"
audited: "2026-12-19"
---

# Phase 12 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.2.0` + `pytest-cov` (`core = "sysmon"` in `pyproject.toml`, `branch = false`, `--cov-fail-under=85`) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]` & `[tool.coverage.*]`) |
| **Quick run command** | `uv run --offline python -u -m pytest -q tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_registry_contracts.py tests/test_package_icons_metadata.py tests/test_docs_sync.py tests/test_license_taint_gate.py -m "not live_network and not local_ets2 and not local_promods"` |
| **Full suite command** | `uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` |
| **Static & taint gates** | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism audit taint --json` |
| **Observed runtime** | `17.58s` (quick targeted 6-suite offline check, 81 tests) / `26.83s` (8-suite consolidated gate, 102 tests) / `426.07s` (full 892-test offline suite with `--cov=ets2_realism` at `91.24%` coverage) |

---

## Sampling Rate

- **After every task commit:** Targeted `pytest` (`<30s`) for modified modules + `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright`
- **After every plan wave:** Quick combined Phase 12 test command (`~18s`) + `uv run --offline ets2-realism audit taint --json`
- **Before `/gsd-verify-work`:** Full offline suite (`--cov=ets2_realism --cov-fail-under=85`, using `core = "sysmon"` configured in `pyproject.toml`), `tests/test_wheel_packaging.py` (`240` bundled files), `ruff`, `basedpyright`, and `ets2-realism audit taint --json` must be green
- **Max feedback latency:** 30 seconds (measured `17.58s`)

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 12-01-01 | 01 | 1 | COACH-01 | T-12-01, T-12-02 | Clean-room headline policy (`GB` `60 mph`, `RO` `50/80/90/100` + `slow_road`/`uncommon`, `DE` exp `100`), canonical JSON, synced `GB` contract pin, zero taint | unit / contract | `uv run --offline ruff check tests/test_registry_contracts.py && uv run --offline basedpyright tests/test_registry_contracts.py && uv run --offline python -u -m pytest -q tests/test_registry_contracts.py tests/test_package_synthesize.py tests/test_validate_invariants.py tests/test_license_taint_gate.py -m "not local_ets2" && uv run --offline ets2-realism audit taint --json` | ✅ (`tests/test_registry_contracts.py`, `tests/test_package_synthesize.py`, `tests/test_validate_invariants.py`, `tests/test_license_taint_gate.py`) | ✅ green |
| 12-01-02 | 01 | 1 | COACH-01 | T-12-01, T-12-02 | Seasonal `EE` (`100 -> 90` with Summer `mw.urban_limit == 90`) and `FI` (`100 -> 80` exp, `mw.urban_limit == 80`) canonical JSON, zero `bus > car` inversions, 240-file wheel intact | unit / contract | `uv run --offline ets2-realism registry validate && uv run --offline python -u -m pytest -q tests/test_registry_contracts.py tests/test_package_synthesize.py tests/test_validate_invariants.py tests/test_license_taint_gate.py tests/test_wheel_packaging.py -m "not local_ets2" && uv run --offline ets2-realism audit taint --json` | ✅ (`tests/test_registry_contracts.py`, `tests/test_package_synthesize.py`, `tests/test_validate_invariants.py`, `tests/test_license_taint_gate.py`, `tests/test_wheel_packaging.py`) | ✅ green |
| 12-06-01 | 06 | 2 | COACH-01 | T-12-03, T-12-16 | Expansion slice 1 (`BE`, `CZ`, `DK`, `ES`, `GR`, `SK`): Tempo-100 / EU `2002/85/EC` statutes, `ES`/`CZ`/`GR`/`SK` `bus > car` inversions clamped inside `bus`, canonical JSON, zero taint | unit / contract | `uv run --offline python -u -m pytest -q tests/test_package_synthesize.py tests/test_validate_invariants.py tests/test_license_taint_gate.py -m "not local_ets2" && uv run --offline ets2-realism audit taint --json` | ✅ (`tests/test_package_synthesize.py`, `tests/test_validate_invariants.py`, `tests/test_license_taint_gate.py`) | ✅ green |
| 12-06-02 | 06 | 2 | COACH-01 | T-12-03, T-12-16 | Expansion slice 2 (`AL` `qbz.gov.al`, `LV` year-round `90`, `ME`, `MK`, `NL`, `SE`, `XK` + `LT` untouched), canonical JSON, 240-file wheel intact, zero taint | unit / contract | `uv run --offline ets2-realism registry validate && uv run --offline python -u -m pytest -q tests/test_package_synthesize.py tests/test_validate_invariants.py tests/test_license_taint_gate.py tests/test_wheel_packaging.py -m "not local_ets2" && uv run --offline ets2-realism audit taint --json` | ✅ (`tests/test_package_synthesize.py`, `tests/test_validate_invariants.py`, `tests/test_license_taint_gate.py`, `tests/test_wheel_packaging.py`) | ✅ green |
| 12-02-01 | 02 | 3 | COACH-02 | T-12-04, T-12-05 | ProMods tracer slice (`IE`, `CY` `100` motorway) with 3-class `motorway.urban_limit == motorway.limit` parity, canonical JSON, zero taint | unit / contract | `uv run --offline python -u -m pytest -q tests/test_promods_builder.py tests/test_validate_invariants.py tests/test_license_taint_gate.py -m "not local_ets2 and not local_promods" && uv run --offline ets2-realism audit taint --json` | ✅ (`tests/test_promods_builder.py`, `tests/test_validate_invariants.py`, `tests/test_license_taint_gate.py`) | ✅ green |
| 12-02-02 | 02 | 3 | COACH-02 | T-12-04, T-12-05 | ProMods expansion (`BY`, `GE`, `MD`, `UA` 3-class `motorway.urban_limit` parity + `AD` *Llei 12/2021 Art. 8* note refresh), 12 non-motorway microstates untouched, zero taint | unit / contract | `uv run --offline python -u -m pytest -q tests/test_promods_builder.py tests/test_validate_invariants.py tests/test_license_taint_gate.py -m "not local_ets2 and not local_promods" && uv run --offline ets2-realism audit taint --json` | ✅ (`tests/test_promods_builder.py`, `tests/test_validate_invariants.py`, `tests/test_license_taint_gate.py`) | ✅ green |
| 12-03-01 | 03 | 4 | COACH-04 | T-12-07, T-12-09 | `(specificity, tag_rank)` `maxspeed:coach` tag precedence, month-range conditional skip (`WR-01`), and `kmh`/`mph` unit precision in quarantined `audit/osm_speeds.py` via offline `rules_file` tests | unit (TDD) | `uv run --offline ruff check src/ets2_realism/audit/osm_speeds.py tests/test_audit_osm_speeds.py && uv run --offline basedpyright src/ets2_realism/audit/osm_speeds.py tests/test_audit_osm_speeds.py && uv run --offline python -u -m pytest -q tests/test_audit_osm_speeds.py -m "not live_network and not local_ets2"` | ✅ (`tests/test_audit_osm_speeds.py`) | ✅ green |
| 12-03-02 | 03 | 4 | COACH-04 | T-12-06, T-12-07, T-12-08 | Backward-compatible `top_maxspeed_coach_by_highway`, 4-key `DEFAULT_TAGINFO_KEYS` + upfront blank-key validation (`WR-02`), Overpass `coach_buckets`, `_format_overpass_highway_counts()` (`IN-01`) + `_sanitize_markdown_inline()` escaping, AST DAG quarantine intact | unit (TDD) | `uv run --offline ruff check src/ets2_realism/audit/models.py src/ets2_realism/audit/overpass.py src/ets2_realism/audit/osm_speeds.py tests/test_audit_osm_speeds.py && uv run --offline basedpyright src/ets2_realism/audit/models.py src/ets2_realism/audit/overpass.py src/ets2_realism/audit/osm_speeds.py tests/test_audit_osm_speeds.py && uv run --offline python -u -m pytest -q tests/test_audit_osm_speeds.py tests/test_cli_scaffold.py tests/test_license_taint_gate.py -m "not live_network and not local_ets2" && uv run --offline ets2-realism audit taint --json` | ✅ (`tests/test_audit_osm_speeds.py`, `tests/test_cli_scaffold.py`, `tests/test_license_taint_gate.py`) | ✅ green |
| 12-04-01 | 04 | 5 | COACH-03 | T-12-12 | Wave 0 regression suite (`tests/test_coach_speed_limits.py`): 225-country global Coach invariants + negative self-checks (incl. `WR-03` `0 == unlimited` sentinel inversions), 55 unique EU Summer/Winter pins, 6-country ProMods parity, 13-microstate non-mutation, `slow_road`/`train`/`tram` SII synthesis, zero taint | unit / integration (TDD) | `uv run --offline ruff check tests/test_coach_speed_limits.py && uv run --offline basedpyright tests/test_coach_speed_limits.py && uv run --offline python -u -m pytest -q tests/test_coach_speed_limits.py tests/test_validate_invariants.py -m "not live_network and not local_ets2 and not local_promods"` | ✅ (`tests/test_coach_speed_limits.py`, `tests/test_validate_invariants.py`) | ✅ green |
| 12-04-02 | 04 | 5 | COACH-03 | T-12-10, T-12-11 | Clean-room `speed_audit_allowlist.json` sync (11 `car` + 33 `bus` = 44 entries), 24-rule offline drift absorption, zero `ETS2R-INV-LICENSE-TAINT`, 240-file wheel intact | unit / integration (TDD) | `uv run --offline ruff check tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py && uv run --offline basedpyright tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py && uv run --offline python -u -m pytest -q tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_validate_invariants.py tests/test_wheel_packaging.py -m "not live_network and not local_ets2 and not local_promods" && uv run --offline ets2-realism audit taint --json` | ✅ (`tests/test_coach_speed_limits.py`, `tests/test_audit_osm_speeds.py`, `tests/test_license_taint_gate.py`, `tests/test_validate_invariants.py`, `tests/test_wheel_packaging.py`) | ✅ green |
| 12-05-01 | 05 | 6 | COACH-04 | T-12-13, T-12-15 | Core/ProMods/Combo `description.txt` renderers document M3 Class III Tempo-100 / EU `2002/85/EC` / UK `60 mph` / `FI`+`EE` seasonal policy with deterministic no-BOM LF output, zero volatile tokens, zero taint | unit / contract (TDD) | `uv run --offline ruff check src/ets2_realism/package/metadata.py tests/test_package_icons_metadata.py && uv run --offline basedpyright src/ets2_realism/package/metadata.py tests/test_package_icons_metadata.py && uv run --offline python -u -m pytest -q tests/test_package_icons_metadata.py tests/test_license_taint_gate.py -m "not live_network and not local_ets2 and not local_promods"` | ✅ (`tests/test_package_icons_metadata.py`, `tests/test_license_taint_gate.py`) | ✅ green |
| 12-05-02 | 05 | 6 | COACH-04 | T-12-13, T-12-15 | Conditional 1-line Coach policy blockquote in `publish/changelog.py` emitted iff `bus` speed limits changed, omitted on fuel/car/truck/identical diffs, plus initial-release Coach policy bullet (`IN-02`), zero taint | unit / contract (TDD) | `uv run --offline ruff check src/ets2_realism/publish/changelog.py tests/test_publish_release.py && uv run --offline basedpyright src/ets2_realism/publish/changelog.py tests/test_publish_release.py && uv run --offline python -u -m pytest -q tests/test_publish_release.py tests/test_license_taint_gate.py -m "not live_network and not local_ets2 and not local_promods"` | ✅ (`tests/test_publish_release.py`, `tests/test_license_taint_gate.py`) | ✅ green |
| 12-05-03 | 05 | 6 | COACH-04 | T-12-13, T-12-14, T-12-15 | `docs/USER_GUIDE.md` Section 7 (`<= 15` table rows), `README.md` linked Coach bullet, doc/taint/packaging/quarantine fast gate (`<30s`); full offline coverage suite (`892 passed`, `91.24% >= 85%`) green | unit / contract (TDD) | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism audit taint --json && uv run --offline python -u -m pytest -q tests/test_docs_sync.py tests/test_package_icons_metadata.py tests/test_publish_release.py tests/test_wheel_packaging.py tests/test_cli_scaffold.py tests/test_coach_speed_limits.py -m "not live_network and not local_ets2 and not local_promods"` | ✅ (`tests/test_docs_sync.py`, `tests/test_package_icons_metadata.py`, `tests/test_publish_release.py`, `tests/test_wheel_packaging.py`, `tests/test_cli_scaffold.py`, `tests/test_coach_speed_limits.py`) | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/test_coach_speed_limits.py` — dedicated 598-line regression test suite covering all 225-country global Coach structural invariants (`bus.limit <= car.limit`, `bus.urban_limit <= car.urban_limit`, `winter <= summer`, `bus.max_limit == bus.limit`, `mph <= 75`, `slow_road`/`uncommon` & `train`/`tram` preservation) plus 9 synthetic negative mutation checks (including 4 `WR-03` `0 == unlimited` sentinel inversions on `bus` and `winter` lanes), all 55 unique audited European countries (`36` Vanilla+DLC + `19` non-vanilla ProMods EU, with `XK` shared = `20` ProMods EU) pinned Summer/Winter assertions, 6-country ProMods `motorway.urban_limit` cross-class parity (`BY`, `CY`, `GE`, `IE`, `MD`, `UA`), 13-microstate non-mutation, all 36 Vanilla SII round-trips + 24 rail blocks, and zero `ETS2R-INV-LICENSE-TAINT` violations.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live read-only advisory check against upstream `westnordost/osm-legal-default-speeds` confirming `0` unacknowledged `bus` drift rows | COACH-03 / COACH-04 | Outbound DNS is sandboxed during offline CI/pytest execution | On a network-enabled shell, run `uv run --offline ets2-realism audit osm-speeds --iso2 AL,AT,BA,BE,BG,CH,CZ,DE,DK,EE,ES,FI,FR,GB,GR,HR,HU,IS,IT,LT,LU,LV,ME,MK,NL,NO,PL,PT,RO,RS,SE,SI,SK,TR,XK,AD,AX,BY,CY,FO,GE,GG,GI,IE,IM,JE,LI,MC,MD,MT,SJ,SM,UA,VA` (or `ets2-realism audit osm-speeds` with `--allowlist data/laws/speed_audit_allowlist.json`) and confirm zero unacknowledged `bus` drift findings. |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved (2026-12-19)

---

## Validation Audit

**Audited:** 2026-12-19 (post-review-fix, after all 5 findings in `12-REVIEW-FIX.md`: `WR-01`–`WR-03`, `IN-01`–`IN-02`)
**Outcome:** All 4 Phase 12 requirements (`COACH-01`, `COACH-02`, `COACH-03`, `COACH-04`) and all 13 Per-Task Verification Map rows (`12-01-01`..`12-05-03`) are **COVERED** with green automated behavioral tests. **0 remaining Nyquist gaps.**

### Verified Post-Review-Fix Execution Evidence

| Check | Command | Result |
|-------|---------|--------|
| Live targeted offline Nyquist check (6 Phase 12 suites) | `uv run --offline python -u -m pytest -q tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_registry_contracts.py tests/test_package_icons_metadata.py tests/test_docs_sync.py tests/test_license_taint_gate.py -m "not live_network and not local_ets2 and not local_promods"` | **81 passed in 17.58s** (`< 30s` feedback latency confirmed) |
| Full offline suite + coverage gate (`12-VERIFICATION.md`) | `uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` | **892 passed, 35 deselected in 426.07s** (**91.24% total coverage**, `>= 85%`) |
| Post-fix consolidated 8-suite & publish re-verification (`12-VERIFICATION.md`, `12-REVIEW-FIX.md`) | `pytest -q tests/test_{coach_speed_limits,audit_osm_speeds,registry_contracts,package_icons_metadata,docs_sync,license_taint_gate,cli_scaffold,wheel_packaging}.py` + `pytest -q tests/test_publish_release.py` | **102 passed in 26.83s** + **16 passed in 138.29s** (`240` bundled wheel files intact) |
| Static lint, format, strict type-check, registry validate & license taint (`12-VERIFICATION.md`) | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism registry validate && uv run --offline ets2-realism audit taint --json` | **PASSED** (`All checks passed!`, `158 files already formatted`, `0 errors, 0 warnings, 0 notes`, `225 countries`, `files_scanned: 233`, `ok: true`, `violation_count: 0`) |

### Requirement Coverage Summary

| Requirement | Status | Key Automated Behavioral Tests |
|-------------|--------|--------------------------------|
| `COACH-01` | COVERED | `tests/test_registry_contracts.py::test_committed_registry_statutory_speed_fixes_and_seasonal_drops` (`GB` `(60, 60)` mph, `RO` `slow_road`/`uncommon`, `DE` `car == 0`), `tests/test_coach_speed_limits.py::test_audited_55_european_countries_pinned_summer_and_winter_coach_limits` (36 Vanilla+DLC pins incl. `EE`/`FI` seasonal drops, `LT`/`LV` non-drops, `ES`/`CZ`/`GR`/`SK` clamps), `tests/test_package_synthesize.py`, `tests/test_validate_invariants.py`, `tests/test_wheel_packaging.py` |
| `COACH-02` | COVERED | `tests/test_coach_speed_limits.py::test_promods_eu_motorway_urban_limit_parity_and_microstate_non_mutation` (6 motorway territories `BY`/`CY`/`GE`/`IE`/`MD`/`UA` lockstep 3-class parity + 13 non-motorway microstates untouched), `tests/test_coach_speed_limits.py::test_audited_55_european_countries_pinned_summer_and_winter_coach_limits` (`20` ProMods EU incl. `CY` `100`, `MD` `90`, `AD` `70`, `XK` `100`), `tests/test_promods_builder.py`, `tests/test_validate_invariants.py` |
| `COACH-03` | COVERED | `tests/test_coach_speed_limits.py::test_global_225_country_coach_structural_invariants` (225-country invariants + 9 synthetic negative mutation checks incl. 4 `WR-03` `0 == unlimited` sentinel inversions), `tests/test_coach_speed_limits.py::test_coach_slow_road_uncommon_train_tram_preservation_and_zero_taint` (BG/RO/TR `slow_road`, 36 SII round-trips, 24 rail blocks, zero taint), `tests/test_audit_osm_speeds.py::test_committed_speed_audit_allowlist_schema_hygiene_and_zero_taint` (11 `car` + 33 `bus` = 44 sorted entries), `tests/test_audit_osm_speeds.py::test_committed_bus_allowlist_absorbs_tempo100_eu_limiter_uk_and_seasonal_drifts` (24-rule drift absorption), `tests/test_license_taint_gate.py::test_coach_allowlist_and_audited_european_laws_pass_license_taint_gate` |
| `COACH-04` | COVERED | `tests/test_audit_osm_speeds.py::test_maxspeed_coach_tag_precedence_specificity_and_unit_precision`, `tests/test_audit_osm_speeds.py::test_seasonal_month_range_conditionals_skipped_and_fall_back_to_maxspeed_bus` (`WR-01`), `tests/test_audit_osm_speeds.py::test_overpass_and_taginfo_spot_checks_security_and_modal_counts`, `tests/test_audit_osm_speeds.py::test_overpass_maxspeed_coach_modal_tiebreak_and_markdown_sanitization` (`IN-01`), `tests/test_audit_osm_speeds.py::test_taginfo_rejects_empty_or_whitespace_keys_before_http` (`WR-02`), `tests/test_cli_scaffold.py` (AST DAG quarantine), `tests/test_package_icons_metadata.py` (Core/ProMods/Combo `description.txt` Coach policy + zero taint), `tests/test_publish_release.py::test_changelog_emits_coach_policy_callout_only_when_bus_speed_limits_change`, `tests/test_publish_release.py::test_render_edition_changelog_initial_and_diff` (`IN-02` initial-release Coach bullet + zero taint), `tests/test_docs_sync.py::test_docs_document_coach_bus_speed_limit_policy_and_stay_taint_free` (`docs/USER_GUIDE.md` §7 + `README.md` linked bullet) |
