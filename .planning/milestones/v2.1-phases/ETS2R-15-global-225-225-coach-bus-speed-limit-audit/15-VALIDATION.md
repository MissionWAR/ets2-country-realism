---
phase: "15"
slug: "global-225-225-coach-bus-speed-limit-audit"
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-26"
validated: "2026-12-29"
---

# Phase 15 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.2.0` (`pytest-cov` with `COVERAGE_CORE=sysmon`, `ruff`, `basedpyright`) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_docs_sync.py tests/test_package_icons_metadata.py tests/test_registry_contracts.py tests/test_global_registry_expansion.py -q --tb=short` |
| **Full suite command** | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short && uv run --offline ets2-realism audit taint --json` |
| **Estimated runtime** | ~9 seconds (quick), ~45 seconds (full offline suite) |

---

## Sampling Rate

- **After every task commit:** Run `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_global_registry_expansion.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json`
- **After every plan wave:** Run `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_docs_sync.py tests/test_package_icons_metadata.py tests/test_registry_contracts.py tests/test_global_registry_expansion.py -q --tb=short`
- **Before `/gsd-verify-work`:** Full suite must be green (`ruff check`, `ruff format --check`, `basedpyright`, full offline `pytest`, `ets2-realism audit taint --json`, `tests/test_wheel_packaging.py`)
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 15-01-01 | 01 | 1 | COACH-05 | T-15-01 / T-15-02 | Vertical tracer: 11 ProMods EU-fringe + ME territories audited (`EG 100->90`, 9 motorway 3-class `mw.u` parity, `GL`/`PS` `50` preserved) + initial pins in `test_coach_speed_limits.py`; zero taint | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ✅ green |
| 15-01-02 | 01 | 1 | COACH-05 | T-15-01 / T-15-02 | 11 ProMods MA + TGS territories audited (`KZ 90/100/110`, `MN 70/70/70`, `TN 80/90/100`, `UZ 90/90/90`, 20/20 3-class `mw.u` parity) + complete 22/22 ProMods Non-EU pins; zero taint | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_global_registry_expansion.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ✅ green |
| 15-02-01 | 02 | 2 | COACH-06 | T-15-03 / T-15-04 | 7 GCC/IR/YE + India MoRTH S.O. 1522(E) (`IN 60/90/100`, `mw.u=100` lockstep) audited; `car`/`truck` frozen; zero taint | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_global_registry_expansion.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ✅ green |
| 15-02-02 | 02 | 2 | COACH-06 | T-15-03 / T-15-04 | Remaining 24 East/South/SE Asia territories audited (`SG 60`, `HK 70`, `MY 90`, `PK 110`, D-03 fallbacks); zero taint | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_global_registry_expansion.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ✅ green |
| 15-03-01 | 03 | 2 | COACH-06 | T-15-05 / T-15-06 | 34 North/Central America & Caribbean territories audited (`GP`/`MQ 80/90/100`, `PR 35/45/55 mph`, `DM 30 mph`, `VC 25 mph`, 13 `mph <= 75`, zero `speed_unit` flips); zero taint | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_global_registry_expansion.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ✅ green |
| 15-03-02 | 03 | 2 | COACH-06 | T-15-05 / T-15-06 | 14 South America/Atlantic territories audited (`AR 90/90/100`, `GF 80/90/100`, `FK` `mph <= 75`, `car`/`truck` frozen); zero taint | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_global_registry_expansion.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ✅ green |
| 15-04-01 | 04 | 2 | COACH-06 | T-15-07 / T-15-08 | 52 Sub-Saharan Africa/Western Sahara territories audited (`RE 80/90/100`, `YT 80/90/90`, EAC PSV `KE/TZ/UG 80`, `RW 60`, `LR` `mph <= 75`); zero taint | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_global_registry_expansion.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ✅ green |
| 15-04-02 | 04 | 2 | COACH-06 | T-15-07 / T-15-08 | 16 Oceania territories audited (`AU` ADR 65/00 `100`, `NZ 90`, `NC`/`PF`, Pacific D-03 fallbacks); zero taint | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_global_registry_expansion.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ✅ green |
| 15-05-01 | 05 | 3 | COACH-07 | T-15-09 | Clean-room non-EU `bus` allowlist sync in `data/laws/speed_audit_allowlist.json` + `tests/test_audit_osm_speeds.py` & 225-file `tests/test_license_taint_gate.py` updates; `0` taint | unit / contract | `uv run --offline python -u -m pytest tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ✅ green |
| 15-05-02 | 05 | 3 | COACH-07 | T-15-10 | Complete 3-dict `225/225` pins (`55 + 22 + 148`), 148 `mw.u == mw.limit`, 19 `mph <= 75`, non-EU `winter == summer`, 225/225 `statutory_notes[]` provenance, `240` bundled wheel files unchanged | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_registry_contracts.py tests/test_global_registry_expansion.py tests/test_wheel_packaging.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ✅ green |
| 15-06-01 | 06 | 4 | COACH-08 | T-15-11 / T-15-12 | ProMods & Combo `description.txt` updated in `package/metadata.py` with Core `render_description_txt()` byte-untouched (D-11); `tests/test_package_icons_metadata.py` extended | unit / contract | `uv run --offline python -u -m pytest tests/test_package_icons_metadata.py tests/test_package_builder.py tests/test_promods_builder.py tests/test_compose_local.py -q --tb=short` | ✅ | ✅ green |
| 15-06-02 | 06 | 4 | COACH-08 | T-15-12 | `docs/USER_GUIDE.md` §7 6-region non-EU summary table (`<= 20` table rows), `README.md` single `225/225` Coach bullet, `tests/test_docs_sync.py` updated; `0` taint | unit / contract | `uv run --offline python -u -m pytest tests/test_docs_sync.py tests/test_package_icons_metadata.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing infrastructure covers all phase requirements (`tests/test_coach_speed_limits.py`, `tests/test_audit_osm_speeds.py`, `tests/test_license_taint_gate.py`, `tests/test_docs_sync.py`, `tests/test_package_icons_metadata.py`, `tests/test_registry_contracts.py`, `tests/test_global_registry_expansion.py`, `tests/test_wheel_packaging.py` already exist and pass `64/64` baseline tests in `8.26s`).

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 15s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated (12/12 tasks green; 155 passed, 0 failed; 0 gaps; 0 taint violations)

## Validation Audit 2026-12-29

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
