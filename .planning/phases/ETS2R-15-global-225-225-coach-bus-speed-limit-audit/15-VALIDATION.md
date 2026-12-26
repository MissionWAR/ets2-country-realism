---
phase: "15"
slug: "global-225-225-coach-bus-speed-limit-audit"
status: draft
nyquist_compliant: false
wave_0_complete: true
created: "2026-12-26"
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
| 15-01-01 | 01 | 1 | COACH-05 | T-15-01 | Clean-room primary-statute `bus` limits + 3-class `motorway.urban_limit == motorway.limit` on 20 motorway-bearing non-EU ProMods territories and `mw.u == 50` preserved on `GL`/`PS`; zero taint | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_registry_contracts.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ⬜ pending |
| 15-02-01 | 02 | 2 | COACH-06 | T-15-01 | Clean-room primary-statute `bus` limits + `mw.u == mw.limit` lockstep across 32 GCC/IR/YE + East/South/SE Asia territories; `car`/`truck` untouched; zero taint | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_global_registry_expansion.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ⬜ pending |
| 15-03-01 | 03 | 2 | COACH-06 | T-15-01 | Clean-room primary-statute `bus` limits + `mph <= 75` + French DOM parity + D-03 fallbacks across 48 Americas & Caribbean territories; zero taint | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_global_registry_expansion.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ⬜ pending |
| 15-04-01 | 04 | 2 | COACH-06 | T-15-01 | Clean-room primary-statute `bus` limits + regional limiter regimes (AU ADR 65/00, EAC PSV 80) across 68 Africa & Oceania territories; zero taint | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_global_registry_expansion.py tests/test_license_taint_gate.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ⬜ pending |
| 15-05-01 | 05 | 3 | COACH-07 | T-15-01 / T-15-02 | 225/225 regression pins (`55 + 22 + 148 = 225`), 225/225 `statutory_notes[]` provenance, clean-room non-EU allowlist sync, `0` taint, `240` wheel files unchanged | unit / contract | `uv run --offline python -u -m pytest tests/test_coach_speed_limits.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_wheel_packaging.py -q --tb=short && uv run --offline ets2-realism audit taint --json` | ✅ | ⬜ pending |
| 15-05-02 | 05 | 3 | COACH-08 | T-15-01 / T-15-03 | `docs/USER_GUIDE.md` §7 6-region non-EU table, `README.md` single `225/225` Coach bullet, ProMods & Combo `description.txt` updated with Core untouched | unit / contract | `uv run --offline python -u -m pytest tests/test_docs_sync.py tests/test_package_icons_metadata.py tests/test_license_taint_gate.py -q --tb=short` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing infrastructure covers all phase requirements (`tests/test_coach_speed_limits.py`, `tests/test_audit_osm_speeds.py`, `tests/test_license_taint_gate.py`, `tests/test_docs_sync.py`, `tests/test_package_icons_metadata.py`, `tests/test_registry_contracts.py`, `tests/test_global_registry_expansion.py`, `tests/test_wheel_packaging.py` already exist and pass `64/64` baseline tests in `8.26s`).

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
