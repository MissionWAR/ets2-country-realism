---
phase: 07-standalone-wheel-packaging-platform-discovery-dynamic-anchor-year
plan: "04"
subsystem: standalone-wheel-packaging-verification
tags: [packaging, wheel, hatchling, pkg-01, pkg-02, isolation, cli-smoke, clean-sweep, strict-typing]
dependency_graph:
  requires:
    - "07-01 (Hatchling _ets2_realism_data wheel config, version 1.1.0, stdlib leaf src/ets2_realism/paths.py)"
    - "07-02 (Domain adoption of paths.py and cross-platform discovery re-exports)"
    - "07-03 (Dynamic default_anchor_year(), bundled CLI defaults, and D:\\ETS2Data purge)"
  provides:
    - "End-to-end offline Hatchling wheel build, 240-file clean-room _ets2_realism_data ZIP audit, editable-install non-shadowing parity check, and isolated sys.executable -S external-CWD 6-command CLI subprocess smoke matrix in tests/test_wheel_packaging.py (D-06)"
    - "Verified live offline uv build --wheel --no-build-isolation --offline artifact (ets2_country_realism-1.1.0-py3-none-any.whl, 589,875 bytes / 576.0 KiB, 321 files total, 240 _ets2_realism_data payloads)"
    - "Verified Phase 7 repository-wide clean-sweep audit (75 src/*.py and 48 tests/*.py modules) and full offline quality/test gate (736 passed, 4 deselected, 1 warning)"
  affects:
    - "Phase 10 CI-03 (ci.yml offline wheel build and external-CWD smoke workflow wiring)"
tech-stack:
  added: []
  patterns:
    - "Module-scoped offline Hatchling build_wheel() fixture building into isolated temp dir for deterministic clean-room ZIP inspection and unpacking"
    - "Subprocess isolation via [sys.executable, '-S', '-c', ...] with PYTHONDONTWRITEBYTECODE='1', stripped PYTHONPATH, and deduplicated [isolated_site, purelib, platlib] sys.path prepending to block .venv editable .pth leakage across Windows and Linux"
    - "Pre/post file snapshot assertion on isolated_site proving read-only site-packages invariant across all 6 CLI workflows"
key-files:
  created:
    - tests/test_wheel_packaging.py
  modified: []
decisions:
  - "Included clean-room synthetic def/country/uk.sui (with scotland/wales regions[]) alongside ireland.sui, ireland/speed_limits.sii, and locale/en_gb/local_module.pm_fuel.sii in tests/test_wheel_packaging.py so package promods passes full ProMods Workshop validation (ETS2R-INV-REGIONS) inside the isolated wheel subprocess."
  - "Captured both file size and mtime_ns across isolated_site before and after running all 6 CLI workflows under PYTHONDONTWRITEBYTECODE=1 to strictly enforce the read-only site-packages boundary (T-07-14)."
metrics:
  duration: "32m"
  completed: "2026-12-01"
status: complete
actuals:
  tokens: 4505
  tasks: 2
  commits: 1
plan_head_before: 8b4c1b21ee9b56aeb4f5334b658091ee45261fe6
plan_head_after: c84fa3287904db92660057ac0fbe5afe4a171708
---

# Phase 7 Plan 04: Offline Standalone Wheel Packaging & Isolated External-CWD CLI Verification Summary

Implemented `tests/test_wheel_packaging.py` proving Phase 7 end-to-end (`PKG-01`, `PKG-02`; `D-01`, `D-03`, `D-04`, `D-06`, `D-07`, `D-08`, `D-09`) via an offline `hatchling.build.build_wheel` build, `< 1 MiB` clean-room 240-file `_ets2_realism_data` ZIP audit, editable-install non-shadowing parity check, and isolated `sys.executable -S` external-CWD 6-command CLI smoke matrix with read-only `site-packages` enforcement; verified live offline `uv build --wheel --no-build-isolation --offline`, passed the repository-wide shell-invariant clean-sweep audit across all `75` `src/` and `48` `tests/` Python modules, and confirmed the full repository `ruff`, `basedpyright --strict` (Windows + Linux targets), and `736`-test offline `pytest` gates pass cleanly.

## Tasks Completed

| Task | Name | Commit | Key Files |
|------|------|--------|-----------|
| 1 (`tracer`) | Implement `tests/test_wheel_packaging.py` covering offline Hatchling wheel build, 240-file clean-room ZIP audit, editable parity, and isolated `-S` external-CWD 6-command CLI matrix | `c84fa32` | `tests/test_wheel_packaging.py` |
| 2 (`auto`) | Run live offline `uv build --wheel` smoke check, Phase 7 clean-sweep repository audit, and full offline verification suite | *(verification-only; zero source/test edits needed)* | `tests/test_wheel_packaging.py` |

## Verification Results

- **Wheel Packaging Test Suite (`uv run --offline python -u -m pytest tests/test_wheel_packaging.py -x -v`):** `3 passed in 9.37s`
  - `test_wheel_zip_clean_room_inventory_and_size`: PASSED (`< 1 MiB`, exact `240` `_ets2_realism_data/` files: `225` country law JSONs, `speed_audit_allowlist.json`, `3` mapping JSONs, `tier3_fuel_baselines.json`, `5` baseline JSONs, `4` JPEG icons, `state/prices.lock.json`; `0` `.sii`/`.sui`/`.scs`; `0` `ets2_realism/_bundled_data`; `0` `state/published.json`).
  - `test_editable_install_is_not_shadowed`: PASSED (`ets2_realism.__file__` resolves inside `REPO_ROOT / "src" / "ets2_realism"`).
  - `test_isolated_wheel_external_cwd_cli_smoke_matrix`: PASSED (`sys.executable -S` with deduplicated `[isolated_site, purelib, platlib]`, `PYTHONDONTWRITEBYTECODE="1"`, stripped `PYTHONPATH`, `ets2_realism.__file__` inside `isolated_site`, `find_repo_root() is None`, zero mutations inside `isolated_site`, and all 6 CLI workflows passing: `--version` -> `ets2-realism 1.1.0`, `registry validate --json` -> `ok: true, country_count: 225`, `package build --edition summer`, `validate local`, `package promods --edition summer`, and `compose-local --season summer --dry-run --json` -> `ok: true`).
- **Live Offline Wheel Build (`uv build --wheel --no-build-isolation --offline --out-dir <temp_dir>`):**
  - Built `ets2_country_realism-1.1.0-py3-none-any.whl` offline with zero network access.
  - Compressed size: **`589,875` bytes (`576.0 KiB`)** (`< 1 MiB` budget).
  - Archive inventory: **`321` total files**, **`240` `_ets2_realism_data/` files**.
  - Temp output directory removed after verification (`git status --short` clean).
- **Phase 7 Clean-Sweep Repository Audit (`75` `src/**/*.py` + `48` `tests/**/*.py`):** `CLEAN_SWEEP_OK`
  - `src/`: `0` occurrences of `DEFAULT_ANCHOR_YEAR`, `DEFAULT_ETS2_GAME_DIR`, `parents[3]`, `D:\`, `D:/`, `ETS2Data`, or `SteamLibrary`.
  - `tests/`: `0` AST `Name`/`Attribute`/`Import`/`ImportFrom` references to `DEFAULT_ANCHOR_YEAR` or `DEFAULT_ETS2_GAME_DIR`; `0` `D:\`/`D:/`/`ETS2Data`/`SteamLibrary` occurrences outside the two intentional Windows synthetic fixture modules (`tests/test_merge_load_order.py`, `tests/test_paths_discovery.py`).
- **`uv run --offline ruff check`:** `All checks passed!`
- **`uv run --offline ruff format --check`:** `129 files already formatted`
- **`uv run --offline basedpyright` (strict mode, Python `3.12`, Windows):** `0 errors, 0 warnings, 0 notes`
- **`uv run --offline basedpyright --pythonplatform Linux`:** `0 errors, 0 warnings, 0 notes`
- **Full Offline Pytest Suite (`uv run --offline python -u -m pytest -q --tb=short -m "not local_ets2 and not local_promods"`):** `736 passed, 4 deselected, 1 warning` (the 1 expected `zipfile` duplicate-entry `UserWarning` from `tests/test_validate_workshop.py::test_hi03_pkg_zip_mount_errors_root_links_and_duplicate_noncanonical_zip_entries`).
- **Stub Scan (`tests/test_wheel_packaging.py`):** `0` hits for `TODO`, `FIXME`, `coming soon`, or `placeholder`.

## Threat Mitigations Verified

| Threat ID | Mitigation Verified |
|-----------|---------------------|
| **T-07-13** | `tests/test_wheel_packaging.py::test_wheel_zip_clean_room_inventory_and_size` verifies `< 1 MiB` compressed wheel (`576.0 KiB`), exact `240` allowlisted `_ets2_realism_data/` files, `0` `.sii`/`.sui`/`.scs`, `0` `ets2_realism/_bundled_data`, and `0` `state/published.json`. |
| **T-07-14** | `tests/test_wheel_packaging.py::test_isolated_wheel_external_cwd_cli_smoke_matrix` runs `[sys.executable, "-S", "-c", ...]` with `PYTHONDONTWRITEBYTECODE="1"`, stripped `PYTHONPATH`, and deduplicated `[isolated_site, purelib, platlib]`, verifying `ets2_realism.__file__` is inside `isolated_site`, `find_repo_root() is None`, and pre/post `(size, mtime_ns)` file snapshots of `isolated_site` are identical across all 6 CLI workflows. |
| **T-07-SC** | Live `uv build --wheel --no-build-isolation --offline --out-dir <temp_dir>` succeeded completely offline using locked dev dependency `hatchling==1.33.0`. |

## Deviations from Plan

None — plan executed exactly as written. (Note: during initial Task 1 execution, `package promods` Workshop validation enforced `ETS2R-INV-REGIONS` requiring `uk.sui` `regions[]` to include `scotland` and `wales`; adding the clean-room synthetic `def/country/uk.sui` entry matching `tests/test_promods_builder.py` resolved this inline before commit `c84fa32`.)

## Self-Check: PASSED

- Created file `tests/test_wheel_packaging.py` verified on disk and clean under `ruff check`, `ruff format --check`, and `basedpyright --strict` (Windows + Linux targets).
- Task 1 commit `c84fa32` verified as ancestor of `HEAD` with zero accidental deletions and clean working tree.
- Live offline `uv build --wheel --no-build-isolation --offline`, Phase 7 clean-sweep audit, and full `736`-test offline `pytest` suite all passed.
