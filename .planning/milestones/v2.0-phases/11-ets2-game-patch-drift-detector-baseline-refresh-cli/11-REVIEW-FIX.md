---
phase: 11
fixed_at: 2026-12-13T16:59:19Z
review_path: .planning/phases/11-ets2-game-patch-drift-detector-baseline-refresh-cli/11-REVIEW.md
iteration: 1
scope: all
findings_in_scope: 8
fixed: 8
skipped: 0
status: all_fixed
verification_environment: main checkout (workflow.use_worktrees=false)
---

# Phase 11: Code Review Fix Report

**Fixed at:** 2026-12-13T16:59:19Z
**Source review:** `.planning/phases/11-ets2-game-patch-drift-detector-baseline-refresh-cli/11-REVIEW.md`
**Iteration:** 1
**Scope:** `all` (`WR-01`–`WR-05`, `IN-01`–`IN-03`)
**Verification environment:** Main checkout (`D:/CODE/Ets2 Mod V2`, branch `gsd/phase-11-ets2-game-patch-drift-detector-baseline-refresh-cli`, `workflow.use_worktrees=false`)

**Summary:**
- Findings in scope: 8
- Fixed: 8
- Skipped: 0

## Fixed Findings

### WR-01: `load_baseline_bundle()` silently skips SHA-256 verification when `manifest.file_sha256s` omits a payload key

**Status:** fixed
**Files modified:** `src/ets2_realism/baseline/diff.py`, `tests/test_baseline_diff_refresh.py`
**Commit:** `7b945be`
**Applied fix:** Removed the `if recorded is not None:` bypass in `load_baseline_bundle()` so every required filename in `_PAYLOAD_FILENAMES` must exist in `manifest.file_sha256s` and match its computed SHA-256 digest (`if recorded != actual: raise ValueError(...)`). Added offline regression tests covering both a missing payload key and an empty `file_sha256s` map.

### WR-02: `_sanitize_host_paths()` iterates an unordered `set` and omits `resolved_mappings.parent`, risking non-deterministic host-path leaks

**Status:** fixed
**Files modified:** `src/ets2_realism/cli/baseline_cmd.py`, `tests/test_baseline_diff_refresh.py`
**Commit:** `2c5264f`
**Applied fix:** Collected all `(variant, placeholder)` pairs including `str(path_obj)`, `path_obj.as_posix()`, `str(resolved)`, and `resolved.as_posix()` in `_sanitize_host_paths()` and applied replacements in deterministic longest-first sorted order (`(-len(item[0]), item[0], item[1])`). Added `(resolved_mappings.parent, "data/mappings")` to both `path_replacements` sites in `_run_registry_readiness_check()`. Added an offline CLI regression test verifying relative paths, POSIX resolved paths, and `resolved_mappings.parent` sanitization across JSON and Markdown outputs.

### WR-03: `diff_baseline_bundles()` classifies `slow_road` numeric speed-limit drift as `INFO`, causing `--fail-on-drift` to miss drift that breaks Core build validation

**Status:** fixed
**Files modified:** `src/ets2_realism/baseline/diff.py`, `tests/test_baseline_diff_refresh.py`
**Commit:** `ac43074`
**Applied fix:** Updated `_diff_lane_pair()` to classify numeric `slow_road` changes (`limit`, `urban_limit`, and non-null `max_limit` value edits) on road vehicle classes (`car`, `truck`, `bus`) as `ACTION_REQUIRED` with code `speed_limit_slow_road_changed`, while preserving `BREAKING` for `max_limit` nullability flips and `uncommon` changes and `INFO` for non-`slow_road` road lanes and rail classes. Added `test_diff_baseline_bundles_slow_road_numeric_drift_is_action_required()` covering all combinations.

### WR-04: `probe_dlc_archives()` drops 3-part `def/country/<slug>.sii` country fragments, misclassifying them as benign `INFO` in live diff mode

**Status:** fixed
**Files modified:** `src/ets2_realism/baseline/extractor.py`, `tests/test_baseline_extractor.py`
**Commit:** `f27f501`
**Applied fix:** Extended the 3-part `def/country/<slug>.*` branch in `probe_dlc_archives()` to accept both `.sui` and `.sii` (`parts[2].endswith((".sui", ".sii"))`) while leaving 4-part `def/country/<slug>/traffic*.sii` classified as benign traffic. Added `test_probe_dlc_archives_detects_three_part_country_sii_fragments()` covering both `def/country/andorra.sii` and `base/def/country/monaco.sii` and asserting live `diff_baseline_bundles()` emits `BREAKING` (`dlc_pipeline_payload_detected`).

### WR-05: `extract_baseline()` `raw_cache_dir` containment guard can be bypassed from a standalone wheel install or across checkouts

**Status:** fixed
**Files modified:** `src/ets2_realism/baseline/extractor.py`, `tests/test_baseline_extractor.py`
**Commit:** `367a119`
**Applied fix:** Updated `extract_baseline()` to check both `find_repo_root()` and `find_repo_root(resolved_cache)` so any `raw_cache_dir` inside an `ets2-country-realism` checkout is rejected regardless of CWD, standalone wheel installation, or cross-checkout targeting. Updated `find_repo_root` monkeypatches in `tests/test_baseline_extractor.py` to accept `_start: pathlib.Path | None = None` and added standalone-wheel and cross-checkout containment regression tests.

### IN-01: `assert_safe_baseline_out_dir()` `isinstance(data_root, Path)` check does not fire for namespace package `_ets2_realism_data`

**Status:** fixed
**Files modified:** `src/ets2_realism/baseline/extractor.py`, `tests/test_baseline_extractor.py`
**Commit:** `0b0843a`
**Applied fix:** Updated `assert_safe_baseline_out_dir()` to inspect both direct `Path` results and `getattr(data_root, "_paths", ())` entries from namespace-package `MultiplexedPath` objects returned by `importlib.resources.files("_ets2_realism_data")`. Added a regression test using `importlib.resources.readers.MultiplexedPath` with multiple root directories containing no forbidden path segment names.

### IN-02: `docs/CLI_REFERENCE.md` still describes `baseline extract --raw-cache-dir` as a gitignored directory

**Status:** fixed
**Files modified:** `docs/CLI_REFERENCE.md`
**Commit:** `0acbc25`
**Applied fix:** Updated `docs/CLI_REFERENCE.md:168` to document `--raw-cache-dir` as an external directory outside the repository checkout that must not lie inside any `ets2-country-realism` checkout and must not equal or overlap `--out-dir`.

### IN-03: `baseline refresh` extracts all ETS2 archives before rejecting a regular-file `--out-dir` target

**Status:** fixed
**Files modified:** `src/ets2_realism/baseline/refresh.py`, `tests/test_baseline_diff_refresh.py`
**Commit:** `d1b06a3`
**Applied fix:** Moved the `if resolved.exists() and not resolved.is_dir(): raise ValueError(...)` check into `resolve_refresh_out_dir()` (removing the duplicate check from `refresh_baseline_bundle()`), ensuring `_handle_baseline_refresh()` rejects regular-file `--out-dir` targets before running `extract_baseline()` or `probe_dlc_archives()`. Added unit and CLI regression assertions confirming zero extraction/probing calls on a regular-file target.

## Verification

All gates ran in the main checkout (`D:/CODE/Ets2 Mod V2`, branch `gsd/phase-11-ets2-game-patch-drift-detector-baseline-refresh-cli`):

- `uv run --offline ruff check` — **PASSED** (`All checks passed!`)
- `uv run --offline ruff format --check` — **PASSED** (`157 files already formatted`)
- `uv run --offline basedpyright` — **PASSED** (`0 errors, 0 warnings, 0 notes`)
- `uv run --offline ets2-realism audit taint` — **PASSED** (`files_scanned=233, snapshots=0, packages=0, violations=0`)
- Baseline AST DAG isolation check across `src/ets2_realism/baseline/*.py` — **PASSED** (zero upward imports, zero `print()` / `logging` / `enum.Enum`)
- `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_validate_invariants.py tests/test_cli_scaffold.py tests/test_docs_sync.py tests/test_wheel_packaging.py -m "not live_network and not local_ets2 and not local_promods"` — **PASSED** (`97 passed, 3 deselected`)

---

_Fixed: 2026-12-13T16:59:19Z_
_Fixer: the agent (gsd-code-fixer)_
_Iteration: 1_
