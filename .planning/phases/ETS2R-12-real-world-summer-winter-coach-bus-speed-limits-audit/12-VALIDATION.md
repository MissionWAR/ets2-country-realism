---
phase: "12"
slug: "real-world-summer-winter-coach-bus-speed-limits-audit"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-13"
---

# Phase 12 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.2.0` + `pytest-cov` (`core = "sysmon"` in `pyproject.toml`, `branch = false`, `--cov-fail-under=85`) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]` & `[tool.coverage.*]`) |
| **Quick run command** | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_audit_osm_speeds.py tests/test_package_icons_metadata.py tests/test_publish_release.py tests/test_docs_sync.py tests/test_license_taint_gate.py -q --tb=short` |
| **Full suite command** | `uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` |
| **Static & taint gates** | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism audit taint --json` |
| **Estimated runtime** | ~25 seconds (quick) / ~90 seconds (full suite with coverage) |

---

## Sampling Rate

- **After every task commit:** Targeted `pytest` (`<30s`) for modified modules + `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright`
- **After every plan wave:** Quick combined Phase 12 test command (`~25s`) + `uv run --offline ets2-realism audit taint --json`
- **Before `/gsd-verify-work`:** Full offline suite (`--cov=ets2_realism --cov-fail-under=85`, using `core = "sysmon"` configured in `pyproject.toml`), `tests/test_wheel_packaging.py` (`240` bundled files), `ruff`, `basedpyright`, and `ets2-realism audit taint --json` must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 12-01-01 | 01 | 1 | COACH-01 | T-12-01, T-12-02 | Clean-room headline policy (`GB` `60 mph`, `RO` `50/80/90/100` + `slow_road`/`uncommon`, `DE` exp `100`), canonical JSON, synced `GB` contract pin, zero taint | unit / contract | `uv run --offline ruff check tests/test_registry_contracts.py && uv run --offline basedpyright tests/test_registry_contracts.py && uv run --offline python -u -m pytest -q tests/test_registry_contracts.py tests/test_package_synthesize.py tests/test_validate_invariants.py tests/test_license_taint_gate.py -m "not local_ets2" && uv run --offline ets2-realism audit taint --json` | ✅ existing | ⬜ pending |
| 12-01-02 | 01 | 1 | COACH-01 | T-12-01, T-12-02 | Seasonal `EE` (`100 -> 90` with Summer `mw.urban_limit == 90`) and `FI` (`100 -> 80` exp, `mw.urban_limit == 80`) canonical JSON, zero `bus > car` inversions, 240-file wheel intact | unit / contract | `uv run --offline ets2-realism registry validate && uv run --offline python -u -m pytest -q tests/test_registry_contracts.py tests/test_package_synthesize.py tests/test_validate_invariants.py tests/test_license_taint_gate.py tests/test_wheel_packaging.py -m "not local_ets2" && uv run --offline ets2-realism audit taint --json` | ✅ existing | ⬜ pending |
| 12-02-01 | 02 | 1 | COACH-02 | T-12-04, T-12-05 | ProMods tracer slice (`IE`, `CY` `100` motorway) with 3-class `motorway.urban_limit == motorway.limit` parity, canonical JSON, zero taint | unit / contract | `uv run --offline python -u -m pytest -q tests/test_promods_builder.py tests/test_validate_invariants.py tests/test_license_taint_gate.py -m "not local_ets2 and not local_promods" && uv run --offline ets2-realism audit taint --json` | ✅ existing | ⬜ pending |
| 12-02-02 | 02 | 1 | COACH-02 | T-12-04, T-12-05 | ProMods expansion (`BY`, `GE`, `MD`, `UA` 3-class `motorway.urban_limit` parity + `AD` *Llei 12/2021 Art. 8* note refresh), 12 non-motorway microstates untouched, zero taint | unit / contract | `uv run --offline python -u -m pytest -q tests/test_promods_builder.py tests/test_validate_invariants.py tests/test_license_taint_gate.py -m "not local_ets2 and not local_promods" && uv run --offline ets2-realism audit taint --json` | ✅ existing | ⬜ pending |
| 12-03-01 | 03 | 1 | COACH-04 | T-12-07, T-12-09 | `(specificity, tag_rank)` `maxspeed:coach` tag precedence and `kmh`/`mph` unit precision in quarantined `audit/osm_speeds.py` via offline `rules_file` tests | unit (TDD) | `uv run --offline ruff check src/ets2_realism/audit/osm_speeds.py tests/test_audit_osm_speeds.py && uv run --offline basedpyright src/ets2_realism/audit/osm_speeds.py tests/test_audit_osm_speeds.py && uv run --offline python -u -m pytest -q tests/test_audit_osm_speeds.py -m "not live_network and not local_ets2"` | ✅ existing | ⬜ pending |
| 12-03-02 | 03 | 1 | COACH-04 | T-12-06, T-12-07, T-12-08 | Backward-compatible `top_maxspeed_coach_by_highway`, 4-key `DEFAULT_TAGINFO_KEYS`, Overpass `coach_buckets`, `_sanitize_markdown_inline()` escaping, AST DAG quarantine intact | unit (TDD) | `uv run --offline ruff check src/ets2_realism/audit/models.py src/ets2_realism/audit/overpass.py src/ets2_realism/audit/osm_speeds.py tests/test_audit_osm_speeds.py && uv run --offline basedpyright src/ets2_realism/audit/models.py src/ets2_realism/audit/overpass.py src/ets2_realism/audit/osm_speeds.py tests/test_audit_osm_speeds.py && uv run --offline python -u -m pytest -q tests/test_audit_osm_speeds.py tests/test_cli_scaffold.py tests/test_license_taint_gate.py -m "not live_network and not local_ets2" && uv run --offline ets2-realism audit taint --json` | ✅ existing | ⬜ pending |
| 12-06-01 | 06 | 1 | COACH-01 | T-12-03, T-12-16 | Expansion slice 1 (`BE`, `CZ`, `DK`, `ES`, `GR`, `SK`): Tempo-100 / EU `2002/85/EC` statutes, `ES`/`CZ`/`GR`/`SK` `bus > car` inversions clamped inside `bus`, canonical JSON, zero taint | unit / contract | `uv run --offline python -u -m pytest -q tests/test_package_synthesize.py tests/test_validate_invariants.py tests/test_license_taint_gate.py -m "not local_ets2" && uv run --offline ets2-realism audit taint --json` | ✅ existing | ⬜ pending |
| 12-06-02 | 06 | 1 | COACH-01 | T-12-03, T-12-16 | Expansion slice 2 (`AL` `qbz.gov.al`, `LV` year-round `90`, `ME`, `MK`, `NL`, `SE`, `XK` + `LT` untouched), canonical JSON, 240-file wheel intact, zero taint | unit / contract | `uv run --offline ets2-realism registry validate && uv run --offline python -u -m pytest -q tests/test_package_synthesize.py tests/test_validate_invariants.py tests/test_license_taint_gate.py tests/test_wheel_packaging.py -m "not local_ets2" && uv run --offline ets2-realism audit taint --json` | ✅ existing | ⬜ pending |
| 12-04-01 | 04 | 2 | COACH-03 | T-12-12 | Wave 0 regression suite (`tests/test_coach_speed_limits.py`): 225-country global Coach invariants + negative self-checks, 55 unique EU Summer/Winter pins, 6-country ProMods parity, 13-microstate non-mutation, `slow_road`/`train`/`tram` SII synthesis, zero taint | unit / integration (TDD) | `uv run --offline ruff check tests/test_coach_speed_limits.py && uv run --offline basedpyright tests/test_coach_speed_limits.py && uv run --offline python -u -m pytest -q tests/test_coach_speed_limits.py tests/test_validate_invariants.py -m "not live_network and not local_ets2 and not local_promods"` | ❌ W0 (`tests/test_coach_speed_limits.py`) | ⬜ pending |
| 12-04-02 | 04 | 2 | COACH-03 | T-12-10, T-12-11 | Clean-room `speed_audit_allowlist.json` sync (11 `car` + 33 `bus` = 44 entries), 24-rule offline drift absorption, zero `ETS2R-INV-LICENSE-TAINT`, 240-file wheel intact | unit / integration (TDD) | `uv run --offline ruff check tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py && uv run --offline basedpyright tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py && uv run --offline python -u -m pytest -q tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_validate_invariants.py tests/test_wheel_packaging.py -m "not live_network and not local_ets2 and not local_promods" && uv run --offline ets2-realism audit taint --json` | ✅ existing (+ W0 from 12-04-01) | ⬜ pending |
| 12-05-01 | 05 | 3 | COACH-04 | T-12-13, T-12-15 | Core/ProMods/Combo `description.txt` renderers document M3 Class III Tempo-100 / EU `2002/85/EC` / UK `60 mph` / `FI`+`EE` seasonal policy with deterministic no-BOM LF output, zero volatile tokens, zero taint | unit / contract (TDD) | `uv run --offline ruff check src/ets2_realism/package/metadata.py tests/test_package_icons_metadata.py && uv run --offline basedpyright src/ets2_realism/package/metadata.py tests/test_package_icons_metadata.py && uv run --offline python -u -m pytest -q tests/test_package_icons_metadata.py tests/test_license_taint_gate.py -m "not live_network and not local_ets2 and not local_promods"` | ✅ existing | ⬜ pending |
| 12-05-02 | 05 | 3 | COACH-04 | T-12-13, T-12-15 | Conditional 1-line Coach policy blockquote in `publish/changelog.py` emitted iff `bus` speed limits changed, omitted on fuel/car/truck/identical diffs, zero taint | unit / contract (TDD) | `uv run --offline ruff check src/ets2_realism/publish/changelog.py tests/test_publish_release.py && uv run --offline basedpyright src/ets2_realism/publish/changelog.py tests/test_publish_release.py && uv run --offline python -u -m pytest -q tests/test_publish_release.py tests/test_license_taint_gate.py -m "not live_network and not local_ets2 and not local_promods"` | ✅ existing | ⬜ pending |
| 12-05-03 | 05 | 3 | COACH-04 | T-12-13, T-12-14, T-12-15 | `docs/USER_GUIDE.md` Section 7 (`<= 15` table rows), `README.md` linked Coach bullet, doc/taint/packaging/quarantine fast gate (`<30s`); full ~90s coverage suite runs in `12-05` `<verification>` phase gate | unit / contract (TDD) | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism audit taint --json && uv run --offline python -u -m pytest -q tests/test_docs_sync.py tests/test_package_icons_metadata.py tests/test_publish_release.py tests/test_wheel_packaging.py tests/test_cli_scaffold.py tests/test_coach_speed_limits.py -m "not live_network and not local_ets2 and not local_promods"` | ✅ existing (+ W0 from 12-04-01) | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_coach_speed_limits.py` — NEW dedicated regression test suite covering all 225-country global Coach structural invariants (`bus.limit <= car.limit`, `bus.urban_limit <= car.urban_limit`, `winter <= summer`, `bus.max_limit == bus.limit`, `mph <= 75`, `slow_road`/`uncommon` & `train`/`tram` preservation), all 55 unique audited European countries (`36` Vanilla+DLC + `19` non-vanilla ProMods EU, with `XK` shared = `20` ProMods EU) pinned Summer/Winter assertions, 6-country ProMods `motorway.urban_limit` cross-class parity (`BY`, `CY`, `GE`, `IE`, `MD`, `UA`), and zero `ETS2R-INV-LICENSE-TAINT` violations.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live read-only advisory check against upstream `westnordost/osm-legal-default-speeds` confirming `0` unacknowledged `bus` drift rows | COACH-03 / COACH-04 | Outbound DNS is sandboxed during offline CI/pytest execution | On a network-enabled shell, run `uv run --offline ets2-realism audit osm-speeds --iso2 AL,AT,BA,BE,BG,CH,CZ,DE,DK,EE,ES,FI,FR,GB,GR,HR,HU,IS,IT,LT,LU,LV,ME,MK,NL,NO,PL,PT,RO,RS,SE,SI,SK,TR,XK,AD,AX,BY,CY,FO,GE,GG,GI,IE,IM,JE,LI,MC,MD,MT,SJ,SM,UA,VA` (or `ets2-realism audit osm-speeds` with `--allowlist data/laws/speed_audit_allowlist.json`) and confirm zero unacknowledged `bus` drift findings. |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
