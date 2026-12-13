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
| **Framework** | `pytest 9.2.0` + `pytest-cov` (`COVERAGE_CORE=sysmon`, `branch = false`, `--cov-fail-under=85`) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]` & `[tool.coverage.*]`) |
| **Quick run command** | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_audit_osm_speeds.py tests/test_package_icons_metadata.py tests/test_publish_release.py tests/test_docs_sync.py tests/test_license_taint_gate.py -q --tb=short` |
| **Full suite command** | `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` |
| **Static & taint gates** | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism audit taint --json` |
| **Estimated runtime** | ~30 seconds (quick) / ~90 seconds (full suite with coverage) |

---

## Sampling Rate

- **After every task commit:** Targeted `pytest` for modified modules + `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright`
- **After every plan wave:** Quick combined Phase 12 test command (~30s) + `uv run --offline ets2-realism audit taint --json`
- **Before `/gsd-verify-work`:** Full offline suite with `COVERAGE_CORE=sysmon --cov-fail-under=85`, `tests/test_wheel_packaging.py` (`240` bundled files), `ruff`, `basedpyright`, and `ets2-realism audit taint --json` must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 12-01-01 | 01 | 1 | COACH-01 | T-12-01 | Zero `CC BY-SA`/`ODbL`/OSM taint in Vanilla+DLC law JSONs; deterministic canonical JSON | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_package_synthesize.py -q` | ❌ W0 (`tests/test_coach_speed_limits.py`) / ✅ existing | ⬜ pending |
| 12-02-01 | 02 | 1 | COACH-02 | T-12-02 | Zero `CC BY-SA`/`ODbL`/OSM taint in ProMods EU law JSONs; `motorway.urban_limit == motorway.limit` across `car`/`truck`/`bus` | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_promods_builder.py -q` | ❌ W0 (`tests/test_coach_speed_limits.py`) / ✅ existing | ⬜ pending |
| 12-03-01 | 03 | 2 | COACH-03 | T-12-03 | Global 225-country Coach invariants + clean-room `speed_audit_allowlist.json` (`ETS2R-INV-LICENSE-TAINT`) | unit / integration | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_validate_invariants.py tests/test_wheel_packaging.py -q` | ❌ W0 (`tests/test_coach_speed_limits.py`) / ✅ existing | ⬜ pending |
| 12-04-01 | 04 | 2 | COACH-04 | T-12-04 | AST quarantine intact (`audit/` imported solely by `cli/audit_cmd.py`), Overpass `maxspeed:coach` sanitized via `_sanitize_markdown_inline()`, docs/metadata taint-free | unit / contract | `uv run --offline python -u -m pytest tests/test_audit_osm_speeds.py tests/test_cli_scaffold.py tests/test_package_icons_metadata.py tests/test_publish_release.py tests/test_docs_sync.py -q` | ✅ all exist | ⬜ pending |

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
