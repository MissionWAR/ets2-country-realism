---
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
plan: 02
subsystem: publish
tags: [anomaly-gate, core-36, validator, pydantic, ast-dag, fail-closed, tdd]

# Dependency graph
requires:
  - phase: 05-phase-a-publishing-ledger
    provides: Offline `ValidationReport` models, `PhaseAReleaseSummary`, `load_fetch_summary_json()`, and `PricesLockfile` loader
  - phase: 10-ci-hardening-and-workflow-hygiene
    provides: Plain-JSON `fetch_summary.json` loading pattern preserving the offline AST DAG wall (`publish/` never imports `fetch/`)
provides:
  - AST-DAG-clean Core-vs-Extended anomaly gate domain engine (`src/ets2_realism/publish/gate.py`) with seeded Core exclusion, Offline SCS Validator error/warning blocking, fail-closed JSON validation, and `0`/`2`/`1` POSIX exit-code constants
  - Offline Wave 0 + `PUB-03` unit and integration test suite (`tests/test_publish_gate.py`) calibrated against real committed `state/prices.lock.json`
affects:
  - 13-05 (CLI `publish gate` subcommand and `publish/__init__.py` barrel re-exports)
  - 14 (Phase B automated Friday publishing anomaly gating workflow)

# Actuals (#2632, #3968)
actuals:
  tokens: 14319
  tasks: 3
  commits: 6
commits: 6
plan_head_before: 813e87897fd0d5789202c7c52352c24a868d0694
plan_head_after: 58de0bb542c35a69aa75eefd619cb0678cc2cb9e

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "AST-DAG-clean JSON consumption of fetch_summary.json via load_fetch_summary_json() with zero ets2_realism.fetch imports"
    - "Seeded Core lockfile exclusion (SEEDED_LOCKFILE_SOURCES) separating permanently seeded AL/BA/ME/RS/RU/TR/XK entries from live runtime Core-36 fallbacks"
    - "Strict integer Core-36 fallback boundary (core_runtime_fallback_count > max_core_fallbacks) with bool-for-int, negative-int, and UTF-8 BOM fail-closed rejection"

key-files:
  created:
    - src/ets2_realism/publish/gate.py
    - tests/test_publish_gate.py
  modified: []

key-decisions:
  - "Excluded permanently seeded/Tier-3 Core entries in SEEDED_LOCKFILE_SOURCES (AL, BA, ME, RS, RU, TR, XK) from runtime fallback counts so committed state/prices.lock.json passes cleanly without false blocks (D-07)"
  - "Normalized strictly 2-character ASCII alphabetic alert scopes via normalize_iso2_alias() (EL->GR, UK->GB) so Eurostat/UK aliases are caught in Core-36 without colliding with 3-letter currencies or provider names (D-07)"
  - "Enforced fail-closed UTF-8 no-BOM reading across all 4 JSON input paths (fetch_summary, ValidationReport, prices.lock.json, release_summary) and strict bool/non-negative-int validation so malformed inputs raise exceptions for CLI exit code 1 (D-08)"

patterns-established:
  - "Defense-in-depth Core price-breaker blocking: price_jump_rejected and price_bounds_rejected on VANILLA_36_ISO2S always emit blocking GateFindings regardless of alert severity string"
  - "Validator consistency guard: block on empty validation_reports, not report.ok, error_count > 0, warning_count > 0, or non-empty issues so synthetic inconsistent reports cannot bypass the gate"

requirements-completed: [PUB-03]

coverage:
  - id: D1
    description: "AST-DAG-clean Core-vs-Extended anomaly gate passes real committed state/prices.lock.json (7 permanently seeded Core entries excluded) with clean fetch_summary.json and ValidationReport JSON while maintaining zero fetch/ imports"
    requirement: "PUB-03"
    verification:
      - kind: integration
        ref: "tests/test_publish_gate.py#test_tracer_gate_allows_committed_prices_lock_clean_fetch_and_clean_validation"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_publish_gate_has_no_print_logging_or_fetch_imports_and_sorted_all"
        status: pass
      - kind: unit
        ref: "tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false
  - id: D2
    description: "Exact Core-vs-Extended blocking and allow boundary matrix: 6 vs 7 runtime Core fallbacks, fetch ok=False, EU Tier 1 zero-feed outage, EC WOB recovery vs unrecovered outage, Core price-spike/bounds/EL/UK aliases, Core FX errors, and benign Extended/Tier 3 informational warnings"
    requirement: "PUB-03"
    verification:
      - kind: unit
        ref: "tests/test_publish_gate.py#test_gate_core_fallback_exact_boundary_six_allows_seven_blocks"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_gate_core_fallback_counts_non_seeded_lockfile_entries_and_deduplicates"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_gate_blocks_on_fetch_ok_false_and_zero_eu_tier1_feeds"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_gate_ec_wob_fallback_recovered_allows_both_failed_blocks"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_gate_blocks_on_core_price_jump_bounds_pipeline_and_core_fx_errors"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_gate_blocks_on_core_iso2_aliases_el_and_uk"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_gate_allows_benign_tier3_extended_fx_tier2_and_recovered_national_notices"
        status: pass
    human_judgment: false
  - id: D3
    description: "Offline SCS Validator blocking (empty reports, 00001-00010, WARN 00001/00002, ETS2R-INV-LICENSE-TAINT, inconsistent reports, release_summary validation_ok=False), fail-closed BOM/corrupt/bool-for-int/negative-int rejection, and deterministic text/JSON serialization"
    requirement: "PUB-03"
    verification:
      - kind: unit
        ref: "tests/test_publish_gate.py#test_gate_blocks_on_missing_validation_reports_and_scs_errors_warnings_taint"
        status: pass
      - kind: integration
        ref: "tests/test_publish_gate.py#test_gate_blocks_when_optional_release_summary_has_validation_ok_false"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_gate_fails_closed_on_missing_corrupt_bom_and_bool_for_int_inputs"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_gate_render_text_and_serialize_json_are_deterministic"
        status: pass
    human_judgment: false

# Metrics
duration: 9 min
completed: 2026-12-20
status: complete
---

# Phase 13 Plan 02: Core-vs-Extended Anomaly Gate Domain Engine Summary

**AST-DAG-clean Core-vs-Extended anomaly gate (`publish/gate.py`) calibrating live Core-36 runtime fallbacks (`> 6` blocks, excluding 7 seeded lockfile entries), EC WOB outage recovery, Core price/FX breakers, Offline SCS Validator blocking, and fail-closed UTF-8 no-BOM JSON validation**

## Performance

- **Duration:** 9 min
- **Started:** 2026-12-20T11:03:05Z
- **Completed:** 2026-12-20T11:12:07Z
- **Tasks:** 3
- **Files created:** 2 (`src/ets2_realism/publish/gate.py`, `tests/test_publish_gate.py`)

## Accomplishments

- Implemented `src/ets2_realism/publish/gate.py` with strict frozen Pydantic models (`GateFinding`, `AnomalyGateReport`), POSIX exit-code constants (`GATE_EXIT_ALLOW=0`, `GATE_EXIT_BLOCKED=2`, `GATE_EXIT_ERROR=1`), `RUF022`-sorted `__all__`, zero `print()`/`logging` calls, zero `ets2_realism.fetch` imports, and zero PyPI dependency changes (`pyproject.toml` and `uv.lock` untouched).
- Calibrated Core-36 fallback evaluation against committed `state/prices.lock.json` via `SEEDED_LOCKFILE_SOURCES` (excluding the 7 permanently seeded Core entries `AL`, `BA`, `ME`, `RS`, `RU`, `TR`, `XK`) while enforcing exact integer `core_runtime_fallback_count > max_core_fallbacks` (`6` allows, `7` blocks), EC WOB primary+fallback recovery detection (`fionnhughes_ec_wob`), Core `±25%` `price_jump_rejected`/`price_bounds_rejected` (including `EL`->`GR` and `UK`->`GB` aliases), pipeline `total_tier1_outage`, and 17-currency `CORE_CURRENCY_CODES` FX errors — while recording non-Core `stale_tier3_curated`, `EXTENDED_GLOBAL_CURRENCIES` FX notices, `tier2_portal_outage`, `global_tier1_outage`, and non-Core fallbacks strictly as `informational_warnings`.
- Hardened Offline SCS Validator blocking (empty reports, `00001`–`00010`, `WARN 00001`/`00002`, `ETS2R-INV-LICENSE-TAINT`, inconsistent synthetic reports, and optional `PhaseAReleaseSummary` `validation_ok=False`), fail-closed UTF-8 no-BOM / corrupt JSON / `bool`-for-`int` / negative-int / malformed `alerts` & `provider_statuses` validation, and deterministic JSON/text rendering verified by 13 new offline tests in `tests/test_publish_gate.py` plus `tests/test_cli_scaffold.py` (`31 passed`), full-repo `ruff check`, `ruff format --check`, `basedpyright` (`0 errors, 0 warnings`), and `ets2-realism audit taint --json` (`0` violations).

## TDD Gate Compliance

All 3 tasks executed under strict `TDD_MODE=true` with machine-verified JUnit XML RED evidence (`gsd-tools check tdd-red-evidence` -> `RED_EVIDENCE_OK`) preceding each GREEN implementation commit:

| Task | RED Commit | RED Evidence (`gsd-tools check tdd-red-evidence`) | GREEN Commit | Verification |
|------|------------|---------------------------------------------------|--------------|--------------|
| Task 1 (Tracer) | `e57a3da` | `RED_EVIDENCE_OK` (`1 failed`, `ModuleNotFoundError` inside `test_tracer_gate_allows_committed_prices_lock_clean_fetch_and_clean_validation`) | `fa25264` | `2 passed` (tracer + `test_phase5_ast_dag_isolation_walls`), `ruff`, `basedpyright`; Tracer feedback gate passed (`⚡ Tracer verified end-to-end — expanding`) |
| Task 2 (Core-vs-Extended boundary & scope matrix) | `c415e77` | `RED_EVIDENCE_OK` (`7 failed`, assertion failures across 6 vs 7 fallback boundary, `ok=False`, EC WOB, Core spikes/FX, aliases, benign notices) | `98b542f` | `8 passed` + `ruff` + `basedpyright` |
| Task 3 (Validator blocking, fail-closed JSON & hygiene) | `4e90fb2` | `RED_EVIDENCE_OK` (`4 failed, 1 passed`, assertion failures on missing/failing validator, `release_summary`, BOM/bool-for-int guards, and text rendering) | `58de0bb` | `31 passed` (`test_publish_gate.py` + `test_cli_scaffold.py`), full-repo `ruff check` / `ruff format --check` / `basedpyright` (`0 errors, 0 warnings`), `audit taint` (`0` hits), `git diff pyproject.toml uv.lock` clean |

## Task Commits

Each TDD phase was committed atomically:

1. **Task 1 (RED):** `e57a3da` — `test(13-02): add failing tracer test for Core-vs-Extended anomaly gate`
2. **Task 1 (GREEN):** `fa25264` — `feat(13-02): implement DAG-clean Core-vs-Extended anomaly gate tracer`
3. **Task 2 (RED):** `c415e77` — `test(13-02): add Core-vs-Extended anomaly gate boundary and scope tests`
4. **Task 2 (GREEN):** `98b542f` — `feat(13-02): complete Core-vs-Extended anomaly classification and fallback boundary logic`
5. **Task 3 (RED):** `4e90fb2` — `test(13-02): add validator blocking, fail-closed JSON, and hygiene tests`
6. **Task 3 (GREEN):** `58de0bb` — `feat(13-02): harden validator blocking and fail-closed JSON validation`

## Files Created/Modified

- `src/ets2_realism/publish/gate.py` — DAG-clean Core-vs-Extended anomaly gate domain engine (`GateFinding`, `AnomalyGateReport`, `load_validation_report_json`, `load_release_summary_json`, `evaluate_publish_anomaly_gate`, `evaluate_publish_anomaly_gate_from_paths`, `serialize_gate_report_bytes`, `render_gate_report_text`, and exit-code constants).
- `tests/test_publish_gate.py` — 13 offline unit and integration tests covering committed `state/prices.lock.json` calibration, exact `6` vs `7` fallback boundary, EC WOB recovery/outage, Core price/FX breakers, `EL`/`UK` alias normalization, benign Extended/Tier 3 info warnings, Offline SCS Validator & release-summary blocking, fail-closed BOM/corrupt/`bool`-for-`int` rejection, deterministic text/JSON rendering, and AST DAG / `RUF022` hygiene.

## Decisions Made

- Excluded `SEEDED_LOCKFILE_SOURCES` Core entries (`AL`, `BA`, `ME`, `RS`, `RU`, `TR`, `XK`) from live runtime fallback counts while still surfacing them transparently in `AnomalyGateReport.core_seeded_fallback_iso2s` (per D-07).
- Applied `normalize_iso2_alias()` strictly to 2-character ASCII alphabetic alert scopes so `EL`->`GR` and `UK`->`GB` map cleanly into `VANILLA_36_ISO2S` without colliding with 3-letter ISO-4217 currency codes or provider identifiers.
- Checked UTF-8 BOM explicitly on `fetch_summary_path` before delegating to `load_fetch_summary_json()` so all 4 JSON input paths enforce uniform fail-closed no-BOM parsing without modifying `publish/workflow_summary.py` outside Plan 13-02 scope.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `src/ets2_realism/publish/gate.py` exposes the complete, strictly typed, AST-DAG-clean anomaly gate API ready for Plan 13-05 (`cli/publish_cmd.py` `publish gate` subcommand and `publish/__init__.py` barrel re-exports) and Phase 14 workflows.
- `PUB-03` domain engine and offline test coverage are complete with zero blockers.

---
*Phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike*
*Completed: 2026-12-20*

## Self-Check: PASSED

- Created files verified on disk: `src/ets2_realism/publish/gate.py`, `tests/test_publish_gate.py`, `13-02-SUMMARY.md`.
- Task commits verified as ancestors of `HEAD`: `e57a3da`, `fa25264`, `c415e77`, `98b542f`, `4e90fb2`, `58de0bb`.
- Zero stub patterns (`TODO`/`FIXME`/`NotImplementedError`/`placeholder`) found in created source files.
