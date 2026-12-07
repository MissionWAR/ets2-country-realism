---
phase: 07-standalone-wheel-packaging-platform-discovery-dynamic-anchor-year
plan: "03"
subsystem: dynamic-anchor-year-and-cli-bundled-paths
tags: [pkg-01, pkg-03, pkg-04, anchor-year, paths, cli, promods, compose-local, strict-typing]
dependency_graph:
  requires:
    - "07-01 (Stdlib-only leaf src/ets2_realism/paths.py, version 1.1.0, Hatchling _ets2_realism_data wheel bundling)"
  provides:
    - "MIN_ANCHOR_YEAR = 1970, MAX_ANCHOR_YEAR = 2100, default_anchor_year(ref_date=None), validated resolve_season_anchor_date() rejecting bools and out-of-range years, and atomic removal of DEFAULT_ANCHOR_YEAR = 2026 across registry/, builders, merge/, and cli.py (D-09)"
    - "Dynamic anchor_year: int | None = None propagated end-to-end across registry/snapshot.py, package/builder.py (single-resolved ref_date eliminating UTC midnight rollover skew), publish/release.py, merge/promods_builder.py, merge/compose.py, and cli.py (D-09)"
    - "--anchor-year CLI flag on ets2-realism package promods and ets2-realism compose-local with strict fail-fast mutual exclusion against --snapshot (ValueError / CLI exit code 1) in both library and CLI layers (D-10)"
    - "Bundled read-only asset resolution via paths.resolve_bundled_path() across registry/snapshot.py, package/builder.py, publish/release.py, merge/promods_builder.py, merge/compose.py, and cli.py while preserving strictly CWD-relative write targets (--out-dir, --lock-path, --state, --changelogs-dir), registry snapshot --prices-lock=None Vanilla-only semantics, validate/workshop.py baseline_dir=None Python API semantics, and wheel-safe arbitrary .git CWD protection without parents[3] (D-03)"
    - "Zero hardcoded D:\\ETS2Data paths in tests/test_compose_local.py (derived from resolve_mod_dir().parent with clean pytest.skip) plus actionable ETS2_MOD_DIR / --mod-dir warning via format_missing_dir_hint() in merge/compose.py (D-07, D-08)"
  affects:
    - "07-04 (Standalone wheel build and isolated external-CWD 6-command CLI smoke matrix)"
    - "Phase 9 ARCH-02 (cli.py modular split into src/ets2_realism/cli/)"
tech-stack:
  added: []
  patterns:
    - "Two-phase atomic symbol retirement within Wave 2: retain transitional DEFAULT_ANCHOR_YEAR through Tasks 1-2, then delete atomically alongside cli.py in Task 3 to prevent transient ImportError"
    - "Strict read-only bundled (default=None -> resolve_bundled_path) vs CWD-relative write (Path(...)) boundary enforced across every CLI subcommand and verified via build_parser() contract tests"
    - "Single-resolved ref_date in package/builder.py prevents UTC midnight rollover skew between package_version and snapshot.anchor_date"
key-files:
  created: []
  modified:
    - src/ets2_realism/registry/timezone.py
    - src/ets2_realism/registry/__init__.py
    - src/ets2_realism/registry/snapshot.py
    - src/ets2_realism/package/builder.py
    - src/ets2_realism/publish/release.py
    - src/ets2_realism/merge/promods_builder.py
    - src/ets2_realism/merge/compose.py
    - src/ets2_realism/cli.py
    - tests/test_registry_timezone.py
    - tests/test_registry_snapshot.py
    - tests/test_promods_builder.py
    - tests/test_compose_local.py
decisions:
  - "Removed DEFAULT_ANCHOR_YEAR = 2026 atomically across registry/{timezone,__init__,snapshot}.py, package/builder.py, merge/{promods_builder,compose}.py, and cli.py after migrating all callers to validated anchor_year: int | None = None (1970..2100, bool rejected) and pinning explicit anchor_year=2026 in literal 2026 snapshot tests."
  - "Enforced fail-fast --snapshot + --anchor-year mutual exclusion (ValueError / CLI exit 1) at the entry of load_or_build_snapshot(), build_promods_editions(), build_promods_edition(), and compose_local() so both library and CLI callers fail immediately without reading registry/icon files."
  - "Kept src/ets2_realism/validate/workshop.py untouched so validate_workshop_package/validate_local_zip baseline_dir=None Python API semantics remain intact while CLI _handle_validate_workshop and _handle_validate_local resolve omitted --baseline-dir via resolve_bundled_path(DEFAULT_BASELINE_REL); kept registry snapshot --prices-lock=None strictly Vanilla-only (36 countries)."
  - "Resolved concrete Path arguments in merge/compose.py and cli.py (_handle_fetch, _handle_audit_osm_speeds) via resolve_bundled_path() so Plan 07-03 passes basedpyright --strict completely independently of parallel Plan 07-02 merge order."
metrics:
  duration: "27m"
  completed: "2026-12-01"
status: complete
actuals:
  tokens: 20414
  tasks: 3
  commits: 1
plan_head_before: e3715deceb9f81458054a6eaa9a4f7a4dbd67b5b
plan_head_after: 5be5e9312bebedb9f18c98b7310538d4cef8f3b9
---

# Phase 7 Plan 03: Dynamic `anchor_year`, Bundled Read-Only Paths Across Builders/CLI & `D:\ETS2Data` Purge Summary

Atomically removed `DEFAULT_ANCHOR_YEAR = 2026` (`PKG-04`, `D-09`), introduced validated `default_anchor_year()` (`MIN_ANCHOR_YEAR = 1970`, `MAX_ANCHOR_YEAR = 2100`, rejecting `bool` and out-of-range years) and `anchor_year: int | None = None` across all 6 importing modules and `cli.py`, wired `--anchor-year` with strict fail-fast `--snapshot` mutual exclusion on `package promods` and `compose-local` (`D-10`), migrated every read-only data default across `registry/snapshot.py`, `package/builder.py`, `publish/release.py`, `merge/{promods_builder,compose}.py`, and `cli.py` to `paths.resolve_bundled_path()` while preserving strictly CWD-relative write boundaries and arbitrary `.git` CWD protection without `parents[3]` (`PKG-01`, `D-03`), and purged hardcoded `D:\ETS2Data` from `tests/test_compose_local.py` with actionable `ETS2_MOD_DIR` hints (`PKG-03`, `D-07`, `D-08`).

## Tasks Completed

| Task | Name | Commit | Key Files |
|------|------|--------|-----------|
| 1 (`tracer`, TDD) | Add validated `default_anchor_year()` in `registry/{timezone,__init__}.py` and migrate `registry/snapshot.py` to dynamic `anchor_year` & `paths.py` | `5be5e93` | `src/ets2_realism/registry/{timezone,__init__,snapshot}.py`, `tests/test_registry_{timezone,snapshot}.py` |
| 2 (`auto`, TDD) | Migrate `package/builder.py`, `publish/release.py`, `merge/promods_builder.py`, and `merge/compose.py` to `paths.py` & dynamic `anchor_year`, and purge `D:\ETS2Data` from `tests/test_compose_local.py` | `5be5e93` | `src/ets2_realism/package/builder.py`, `src/ets2_realism/publish/release.py`, `src/ets2_realism/merge/{promods_builder,compose}.py`, `tests/test_{promods_builder,compose_local}.py` |
| 3 (`auto`, TDD) | Migrate `src/ets2_realism/cli.py` read-only flags to `paths.py`, wire `--anchor-year` with strict `--snapshot` mutual exclusion, and atomically remove `DEFAULT_ANCHOR_YEAR` from `registry/` and `cli.py` | `5be5e93` | `src/ets2_realism/cli.py`, `src/ets2_realism/registry/{timezone,__init__}.py`, `tests/test_{registry_timezone,promods_builder,compose_local}.py` |

*(Per Wave 2 parallel coordination rules with Plan `07-02`, git staging and atomic commits are deferred to the orchestrator.)*

## Verification Results

- **`uv run --offline ruff check` (all 12 `07-03` files):** `All checks passed!`
- **`uv run --offline ruff format --check` (all 12 `07-03` files):** `12 files already formatted`
- **`uv run --offline basedpyright` (all 12 `07-03` files, Windows Python `3.12` strict):** `0 errors, 0 warnings, 0 notes`
- **`uv run --offline basedpyright --pythonplatform Linux` (all 12 `07-03` files):** `0 errors, 0 warnings, 0 notes`
- **Task 1 TDD gate (`tests/test_registry_timezone.py`, `tests/test_registry_snapshot.py`):** `29 passed` (after confirming RED `ImportError` first)
- **Task 2 TDD gates:**
  - `tests/test_promods_builder.py` + `tests/test_compose_local.py` (`-m "not local_ets2 and not local_promods"`): `18 passed, 2 deselected` (after confirming RED failures first)
  - `tests/test_package_builder.py` + `tests/test_publish_release.py`: `20 passed`
- **Task 3 TDD gate (`tests/test_registry_timezone.py`, `tests/test_registry_snapshot.py`, `tests/test_cli_scaffold.py`, `tests/test_validate_workshop.py`, plus all 5 new `promods_builder`/`compose_local` tests):** `93 passed, 1 warning` (after confirming 3 RED failures first)
- **Local `@pytest.mark.local_promods` hygiene check (`ETS2_MOD_DIR=<nonexistent>` on `test_local_combo_dry_run_audit`):** `1 skipped` cleanly with `Local ETS2 profile/mod directory not present (set ETS2_MOD_DIR)`
- **External-CWD CLI smoke (`$env:TEMP`):** `ets2-realism --version` -> `ets2-realism 1.1.0`; `ets2-realism registry validate --json` -> `{"country_count": 225, "issue_count": 0, "issues": [], "ok": true}`
- **Vanilla-only invariant check:** `ets2-realism registry snapshot --season summer --out <tmp>` -> `rc=0`, `36 countries`, `2026-07-15`
- **Clean-sweep & stub scan:** `0` `DEFAULT_ANCHOR_YEAR` in `src/` (only negative `not hasattr(...)` assertions in `tests/test_registry_timezone.py`), `0` `ETS2Data` in `tests/test_compose_local.py`, `0` `parents[3]` in `src/ets2_realism/merge/promods_builder.py`, `0` stubs (`TODO`/`FIXME`/`coming soon`), `src/ets2_realism/validate/workshop.py` untouched.

## Threat Mitigations Verified

| Threat ID | Mitigation Verified |
|-----------|---------------------|
| **T-07-09** | `resolve_season_anchor_date()` rejects `bool` (`True`/`False`) and years outside `1970..2100` (`1969`, `2101`) with `ValueError`, verified in `tests/test_registry_timezone.py`. |
| **T-07-10** | Fail-fast mutual exclusion (`snapshot_path is not None and anchor_year is not None` -> `ValueError` / CLI exit `1`) enforced in `load_or_build_snapshot()`, `build_promods_editions()`, `build_promods_edition()`, `compose_local()`, `package promods`, and `compose-local`, verified in `tests/test_registry_snapshot.py`, `tests/test_promods_builder.py`, and `tests/test_compose_local.py`. |
| **T-07-11** | `_candidate_repo_roots()` uses `find_repo_root(Path(__file__).resolve().parent)` (returning `None` for wheel installs) while retaining `_is_repo_root(cwd)` for arbitrary `.git` CWDs, verified in `tests/test_promods_builder.py`. |
| **T-07-12** | All read-only CLI flags default to `None` and resolve via `resolve_bundled_path()`; all write flags (`--out-dir`, `--lock-path`, `--state`, `--changelogs-dir`) remain strictly CWD-relative, verified across every subcommand in `tests/test_compose_local.py::test_cli_compose_local_anchor_year_snapshot_exclusion_and_parser_defaults`. |
| **T-07-SC** | Zero dependency changes (`pyproject.toml` and `uv.lock` untouched). |

## Deviations from Plan

None — plan executed exactly as written. (Note: `tests/test_compose_local.py` imports `resolve_mod_dir` directly from `ets2_realism.paths` so it stayed 100% insulated from concurrent Plan `07-02` edits to `merge/promods_discovery.py`; after Wave 2 merges, `merge/promods_discovery.resolve_mod_dir` re-exports the exact same function.)

## Self-Check: PASSED

- All `12` owned source/test files verified on disk and clean under `ruff check`, `ruff format --check`, and `basedpyright --strict` (Windows + Linux targets).
- Zero `DEFAULT_ANCHOR_YEAR` definitions/imports remain in `src/` or `tests/`; zero `D:\ETS2Data` paths remain in `tests/test_compose_local.py`; zero `parents[3]` remains in `src/ets2_realism/merge/promods_builder.py`.
- `src/ets2_realism/validate/workshop.py` verified untouched via `git diff`.
