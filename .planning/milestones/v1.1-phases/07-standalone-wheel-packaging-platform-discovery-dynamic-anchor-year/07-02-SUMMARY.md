---
phase: 07-standalone-wheel-packaging-platform-discovery-dynamic-anchor-year
plan: "02"
subsystem: domain-paths-and-platform-discovery-migration
tags: [packaging, pkg-01, pkg-03, paths, discovery, re-exports, wheel-safety, strict-typing]
dependency_graph:
  requires:
    - "07-01 (Stdlib-only leaf src/ets2_realism/paths.py and Hatchling _ets2_realism_data wheel config)"
  provides:
    - "Wheel-safe DEFAULT_CURRENCIES_JSON_PATH and DEFAULT_TIER3_BASELINES_JSON_PATH in src/ets2_realism/normalize/currencies.py resolved via resolve_bundled_path() with zero parents[3] usage"
    - "Complete removal of DEFAULT_ETS2_GAME_DIR, _DEFAULT_WINDOWS_DATA_MOD_DIR, and hardcoded D:\\ workstation defaults across baseline/{extractor,__init__}.py, merge/promods_discovery.py, and merge/load_order.py with identical re-exports of resolve_game_dir, resolve_mod_dir, and resolve_workshop_dir from ets2_realism.paths"
    - "Wheel-safe find_repo_root() raw-cache guard in baseline/extractor.py and actionable ETS2_GAME_DIR / ETS2_MOD_DIR missing-directory hints via format_missing_dir_hint()"
    - "Bundled read-only default resolution via resolve_bundled_path() across merge/{load_order,aliases}.py, fetch/pipeline.py (preserving strictly CWD-relative lock_path), and audit/osm_speeds.py (preserving allowlist_path=None Python API opt-out)"
  affects:
    - "07-04 (Standalone wheel build and isolated external-CWD 6-command smoke matrix)"
tech-stack:
  added: []
  patterns:
    - "Direct re-export of resolve_game_dir, resolve_mod_dir, and resolve_workshop_dir from ets2_realism.paths with RUF022-sorted __all__ preserving merge/__init__.py and baseline/__init__.py public seams without overlapping Plan 07-03"
    - "Strict read-only vs write boundary: read-only defaults (baseline_dir, bundled_aliases_path, laws_dir, mappings_path, DEFAULT_ALLOWLIST_PATH) resolve via resolve_bundled_path(), while write targets (fetch lock_path=Path('state/prices.lock.json')) remain strictly CWD-relative"
    - "Preserved audit/osm_speeds.py Trap #4 API semantics: DEFAULT_ALLOWLIST_PATH is resolved at import time as an absolute Final[Path], while run_osm_speed_audit(..., allowlist_path=None) continues opting out of allowlist loading"
key-files:
  created: []
  modified:
    - src/ets2_realism/normalize/currencies.py
    - src/ets2_realism/baseline/extractor.py
    - src/ets2_realism/baseline/__init__.py
    - src/ets2_realism/merge/promods_discovery.py
    - src/ets2_realism/merge/load_order.py
    - src/ets2_realism/merge/aliases.py
    - src/ets2_realism/fetch/pipeline.py
    - src/ets2_realism/audit/osm_speeds.py
    - tests/test_baseline_extractor.py
    - tests/test_promods_discovery.py
    - tests/test_merge_load_order.py
    - tests/test_fetch_pipeline.py
    - tests/test_audit_osm_speeds.py
decisions:
  - "Migrated normalize/currencies.py, baseline/{extractor,__init__}.py, merge/{promods_discovery,load_order,aliases}.py, fetch/pipeline.py, and audit/osm_speeds.py to ets2_realism.paths while leaving merge/__init__.py and audit/__init__.py untouched (both already re-export the delegated symbols cleanly)."
  - "Replaced baseline/extractor.py parents[3] raw-cache guard with find_repo_root() so active repo data/ writes stay blocked while external wheel runs (find_repo_root() is None) never compute a bogus .venv/Lib/data path (T-07-06)."
  - "Kept fetch/pipeline.py lock_path=Path('state/prices.lock.json') strictly CWD-relative (T-07-07) and audit/osm_speeds.py run_osm_speed_audit(allowlist_path=DEFAULT_ALLOWLIST_PATH) so explicit allowlist_path=None still opts out of allowlist loading (Trap #4)."
metrics:
  duration: "10m"
  completed: "2026-12-01"
status: complete
actuals:
  tokens: 7056
  tasks: 3
  commits: 1
plan_head_before: 65b59ac6877e52e8cce30a6646af07c2fc47a6fb
plan_head_after: e3715deceb9f81458054a6eaa9a4f7a4dbd67b5b
---

# Phase 7 Plan 02: Domain Adoption of `paths.py` & Cross-Platform Discovery Re-Exports Summary

Migrated all non-`anchor_year` domain modules (`normalize/currencies.py`, `baseline/{extractor,__init__}.py`, `merge/{promods_discovery,load_order,aliases}.py`, `fetch/pipeline.py`, and `audit/osm_speeds.py`) to the stdlib-only leaf `src/ets2_realism/paths.py`, eliminating every `parents[3]` lookup and hardcoded `D:\` workstation default across these modules while preserving public re-export identity (`resolve_game_dir`, `resolve_mod_dir`, `resolve_workshop_dir`), actionable `ETS2_GAME_DIR`/`ETS2_MOD_DIR` hints, strictly CWD-relative write targets (`state/prices.lock.json`), `allowlist_path=None` opt-out semantics, and all `7` Phase 5 AST DAG isolation walls.

## Tasks Completed

| Task | Name | Commit | Key Files |
|------|------|--------|-----------|
| 1 (`tracer`, TDD) | Migrate `normalize/currencies.py` and `baseline/{extractor,__init__}.py` to `paths.py` and remove `DEFAULT_ETS2_GAME_DIR` | `e3715de` | `src/ets2_realism/normalize/currencies.py`, `src/ets2_realism/baseline/{extractor,__init__}.py`, `tests/test_baseline_extractor.py` |
| 2 (`auto`, TDD) | Migrate `merge/{promods_discovery,load_order,aliases}.py` to `paths.py` and remove hardcoded `D:\` defaults | `e3715de` | `src/ets2_realism/merge/{promods_discovery,load_order,aliases}.py`, `tests/test_promods_discovery.py`, `tests/test_merge_load_order.py` |
| 3 (`auto`, TDD) | Migrate `fetch/pipeline.py` and `audit/osm_speeds.py` read-only defaults to `paths.py` while preserving CWD-relative `lock_path` and `allowlist_path=None` opt-out | `e3715de` | `src/ets2_realism/fetch/pipeline.py`, `src/ets2_realism/audit/osm_speeds.py`, `tests/test_fetch_pipeline.py`, `tests/test_audit_osm_speeds.py` |

*(Per Wave 2 parallel coordination rules, git staging and atomic commits are deferred to the orchestrator after both `07-02` and `07-03` complete.)*

## Verification Results

- **Scoped `uv run --offline ruff check` (all 13 modified files):** `All checks passed!`
- **Scoped `uv run --offline ruff format --check` (all 13 modified files):** `13 files already formatted`
- **Scoped `uv run --offline basedpyright` (Windows, strict mode Python `3.12`, all 13 modified files):** `0 errors, 0 warnings, 0 notes`
- **Scoped `uv run --offline basedpyright --pythonplatform Linux` (all 13 modified files):** `0 errors, 0 warnings, 0 notes`
- **Task 1 TDD gate:** Confirmed `3` RED failures in `tests/test_baseline_extractor.py` -> GREEN (`40 passed` across `test_baseline_extractor.py` + `test_normalize_fx.py`)
- **Task 2 TDD gate:** Confirmed `4` RED failures in `tests/test_promods_discovery.py` + `tests/test_merge_load_order.py` -> GREEN (`31 passed` across `test_promods_discovery.py` + `test_merge_load_order.py` + `test_merge_aliases.py`)
- **Task 3 TDD gate:** Confirmed RED failures in external-CWD tests for both `test_fetch_pipeline.py` and `test_audit_osm_speeds.py` -> GREEN
- **Combined targeted `pytest` run (`test_baseline_extractor.py`, `test_promods_discovery.py`, `test_merge_load_order.py`, `test_merge_aliases.py`, `test_fetch_pipeline.py`, `test_audit_osm_speeds.py`, `test_normalize_fx.py`, `test_global_registry_expansion.py`, `test_license_taint_gate.py`, `test_cli_scaffold.py` with `-m "not local_ets2 and not local_promods"`):** `166 passed in 11.17s`
- **Clean-sweep & stub scan across all 8 modified source files:** `0` hits for `DEFAULT_ETS2_GAME_DIR`, `_DEFAULT_WINDOWS_DATA_MOD_DIR`, `parents[3]`, `D:\`, `TODO`, or `FIXME` (only pre-existing ETS2 sign-board `BoardClassification` domain literal `"placeholder"` in `baseline/extractor.py`). Synthetic Windows `game.log.txt` fixture at `tests/test_merge_load_order.py:195-197` preserved intact.

## Threat Mitigations Verified

| Threat ID | Mitigation Verified |
|-----------|---------------------|
| **T-07-06** | `baseline/extractor.py` uses `find_repo_root()` for its `raw_cache_dir` guard, blocking writes inside an active repo checkout's `data/` directory while allowing external paths (even `tmp_path/data/raw_cache`) when `find_repo_root()` returns `None` (`test_extract_baseline_raw_cache_allows_external_path_when_no_repo_root`). |
| **T-07-07** | `fetch/pipeline.py` keeps `lock_path: Path = Path("state/prices.lock.json")` strictly CWD-relative and resolves only `baseline_dir` via `resolve_bundled_path(DEFAULT_BASELINE_REL, explicit=baseline_dir)` (`test_run_price_fetch_external_cwd_reads_bundled_baseline_and_writes_cwd_lockfile`). |
| **T-07-08** | `audit/osm_speeds.py` imports only from stdlib-only leaf `ets2_realism.paths`; `tests/test_cli_scaffold.py` (`test_paths_module_is_stdlib_only_leaf` + `test_phase5_ast_dag_isolation_walls`) and `tests/test_license_taint_gate.py` pass with zero violations. |
| **T-07-SC** | Zero dependency changes (`pyproject.toml` and `uv.lock` untouched). |

## Deviations from Plan

None — plan executed exactly as written.

## Self-Check: PASSED

- All `13` modified source/test files verified on disk and clean under scoped `ruff check`, `ruff format --check`, and `basedpyright --strict` (Windows + Linux target).
- Zero `DEFAULT_ETS2_GAME_DIR`, `_DEFAULT_WINDOWS_DATA_MOD_DIR`, `parents[3]`, or hardcoded `D:\` workstation defaults remain in any `07-02` source file.
- All `166` offline tests across the `10` targeted suites passed with zero failures.
