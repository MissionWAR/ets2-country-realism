---
phase: 07-standalone-wheel-packaging-platform-discovery-dynamic-anchor-year
plan: "01"
subsystem: wheel-packaging-and-platform-discovery
tags: [packaging, hatchling, pkg-01, pkg-02, pkg-03, paths, stdlib-leaf, vdf, cross-platform, strict-typing]
dependency_graph:
  requires:
    - "06-03 (Completed Phase 6 VFS/SII performance foundation and shared formatters)"
  provides:
    - "Hatchling sibling namespace package _ets2_realism_data wheel force-include (6 clean-room data/icon/lock paths, excluding state/published.json) and unmapped sdist include list in pyproject.toml"
    - "Single-sourced version 1.1.0 across pyproject.toml, uv.lock, .venv dist-info, src/ets2_realism/__init__.py (importlib.metadata), and ets2-realism --version, plus dev dependency hatchling>=1.27,<2 locked offline"
    - "Stdlib-only leaf module src/ets2_realism/paths.py (AST-enforced zero relative and zero non-stdlib imports) providing bundled asset resolution (explicit > repo checkout CWD-then-__file__ > _ets2_realism_data with ExitStack/atexit) and cross-platform Steam/ETS2 discovery (bounded 1 MiB chunked VDF parser, Windows winreg/SHGetKnownFolderPath with CoTaskMemFree, macOS Application Support, Linux XDG/Flatpak/Snap/Proton, and actionable missing-dir hints)"
    - "27 offline cross-platform and security unit tests in tests/test_paths_discovery.py and Phase 7 lockstep + AST stdlib-leaf tests in tests/test_cli_scaffold.py"
  affects:
    - "07-02 (Domain adoption of paths.py bundled resolvers and cross-platform discovery re-exports)"
    - "07-03 (Dynamic anchor_year propagation and snapshot/package/merge/publish/CLI paths.py adoption)"
    - "07-04 (Offline wheel build and isolated external-CWD 6-command smoke matrix)"
tech-stack:
  added:
    - "hatchling>=1.27,<2 (dev dependency group only, locked offline in uv.lock as 1.33.0 with pathspec, tomlkit, trove-classifiers; runtime dependencies unchanged at 5 packages)"
  patterns:
    - "Sibling data-only namespace package _ets2_realism_data via [tool.hatch.build.targets.wheel.force-include] avoids Hatchling 1.4+ editable-install shadowing while keeping [tool.hatch.build.targets.sdist] unmapped"
    - "Strict sys.platform == 'win32' platform narrowing around winreg and ctypes.WinDLL/WINFUNCTYPE passes basedpyright --strict on both Windows and Linux targets with zero ignores"
    - "64 KiB chunked VDF reader capped at MAX_VDF_BYTES (1 MiB) with single-pass unescaping and UNC/NUL rejection (T-07-01, T-07-02)"
key-files:
  created:
    - src/ets2_realism/paths.py
    - tests/test_paths_discovery.py
  modified:
    - pyproject.toml
    - uv.lock
    - src/ets2_realism/__init__.py
    - tests/test_cli_scaffold.py
decisions:
  - "Mapped the 6 clean-room data/icon/lock paths into sibling namespace package _ets2_realism_data in pyproject.toml (never under ets2_realism/ and never including state/published.json) and synced hatchling>=1.27,<2 + 1.1.0 dist-info offline via uv lock --offline && uv sync --offline."
  - "Implemented src/ets2_realism/paths.py as a strict stdlib-only leaf (verified via AST test in tests/test_cli_scaffold.py) probing Path.cwd().resolve() before Path(__file__).resolve().parent for repo checkouts and falling back to importlib.resources.files('_ets2_realism_data') with process-scoped ExitStack/atexit cleanup."
  - "Isolated Windows Steam discovery unit tests from host PROGRAMFILES(X86)/PROGRAMFILES env vars while proving live Windows VDF discovery auto-locates ETS2 without hardcoded drive letters."
metrics:
  duration: "40m"
  completed: "2026-12-01"
status: complete
actuals:
  tokens: 15200
  tasks: 3
  commits: 3
plan_head_before: eeb40c7579f14846d5d8be1be20521fe925bf129
plan_head_after: f3d8d38637cafb9cfcb1cf7295fbd2ea0e5beeee
---

# Phase 7 Plan 01: Standalone Wheel Config, Version 1.1.0 & Stdlib Leaf `paths.py` Summary

Configured Hatchling `_ets2_realism_data` wheel bundling and unmapped `sdist` in `pyproject.toml`, single-sourced version `1.1.0` across `pyproject.toml`, `uv.lock`, `.venv` dist-info, and `src/ets2_realism/__init__.py` (with `hatchling>=1.27,<2` locked offline as a dev dependency), implemented the AST-verified stdlib-only leaf `src/ets2_realism/paths.py` (bundled read-only asset resolution + bounded UNC-rejecting `libraryfolders.vdf` parser + Windows/Linux/macOS/Proton Steam & ETS2 discovery), added `27` offline unit tests in `tests/test_paths_discovery.py`, and applied minimal targeted Phase 7 lockstep updates in `tests/test_cli_scaffold.py`.

## Tasks Completed

| Task | Name | Commit | Key Files |
|------|------|--------|-----------|
| 1 (`tracer`, TDD) | Configure Hatchling `_ets2_realism_data` bundling & `1.1.0` version single-sourcing, sync `uv.lock`/`.venv` offline, and implement bundled asset resolution in stdlib leaf `paths.py` | `6ee023e` | `pyproject.toml`, `uv.lock`, `src/ets2_realism/__init__.py`, `src/ets2_realism/paths.py`, `tests/test_paths_discovery.py` |
| 2 (`auto`, TDD) | Implement cross-platform Steam/ETS2 discovery and bounded UNC-rejecting `libraryfolders.vdf` parser in `paths.py` with mocked Windows/Linux/macOS/Proton tests | `f57fc9b` | `src/ets2_realism/paths.py`, `tests/test_paths_discovery.py` |
| 3 (`auto`, TDD) | Apply minimal targeted Phase 7 lockstep updates and AST stdlib-only leaf test in `tests/test_cli_scaffold.py` | `f3d8d38` | `tests/test_cli_scaffold.py` |

## Verification Results

- **`uv lock --offline && uv sync --offline`:** Resolved 32 packages offline; updated `ets2-country-realism` `0.1.0 -> 1.1.0` and added dev-only `hatchling==1.33.0`, `pathspec==1.1.1`, `tomlkit==0.15.2`, `trove-classifiers==2026.9.21.13`.
- **`uv run --offline ets2-realism --version`:** `ets2-realism 1.1.0`
- **`uv run --offline ruff check`:** `All checks passed!`
- **`uv run --offline ruff format --check`:** `128 files already formatted`
- **`uv run --offline basedpyright` (strict mode, Python `3.12`, Windows):** `0 errors, 0 warnings, 0 notes`
- **`uv run --offline basedpyright --pythonplatform Linux src/ets2_realism/paths.py tests/test_paths_discovery.py`:** `0 errors, 0 warnings, 0 notes`
- **Task 1 TDD gate (`tests/test_paths_discovery.py -x`):** `15 passed` (after confirming RED `ModuleNotFoundError` first)
- **Task 2 TDD gate (`tests/test_paths_discovery.py -x`):** `27 passed` (after confirming RED `ImportError` first)
- **Task 3 / Full offline Wave 1 suite (`pytest -q --tb=short -m "not local_ets2 and not local_promods"`):** `720 passed, 4 deselected, 1 warning` (after confirming 4 expected RED lockstep failures in `tests/test_cli_scaffold.py` first)
- **Stub & hardcoded-path scan (`src/ets2_realism/paths.py`, `src/ets2_realism/__init__.py`):** `0` hits for `TODO`, `FIXME`, `placeholder`, or `D:\`.

## Threat Mitigations Verified

| Threat ID | Mitigation Verified |
|-----------|---------------------|
| **T-07-01** | `_read_vdf_bounded()` reads in `<= 65536`-byte chunks and returns `None` when exceeding `MAX_VDF_BYTES` (`1 MiB`), verified with a binary open spy and oversized VDF test in `tests/test_paths_discovery.py`. |
| **T-07-02** | `_is_safe_local_vdf_path()` rejects empty strings, NUL bytes (`\x00`), UNC prefixes (`\\`, `//`), and UNC drives on both `libraryfolders.vdf` entries and `winreg` Steam registry queries. |
| **T-07-03** | `_windows_documents_dir()` binds `ole32.CoTaskMemFree` before calling `SHGetKnownFolderPath`, releases non-null `path_ptr` unconditionally in `finally:`, and falls back to `Path.home() / "Documents"` on errors/non-zero HRESULT. |
| **T-07-04** | `resolve_bundled_path()` returns `explicit` verbatim without silent fallback, rejects empty/`..`/`\`/leading-`/`/`\x00` paths with `ValueError`, and validates repo checkouts via both `[project].name == "ets2-country-realism"` and `data/mappings/currencies.json`. |
| **T-07-05** | `tests/test_cli_scaffold.py::test_paths_module_is_stdlib_only_leaf` proves `src/ets2_realism/paths.py` has zero relative imports and imports exclusively from `sys.stdlib_module_names | {"__future__"}`, alongside all 7 existing Phase 5 AST DAG walls. |
| **T-07-SC** | `hatchling>=1.27,<2` is exclusively in `[dependency-groups] dev` and locked offline in `uv.lock`; `[project].dependencies` remains strictly locked to the 5 verified runtime packages. |

## Deviations from Plan

None — plan executed exactly as written. (Minor test isolation note: in `test_windows_winreg_discovery_and_unc_filtering`, `PROGRAMFILES(X86)` and `PROGRAMFILES` were monkeypatched to `tmp_path` so the test stays deterministic on Windows hosts with a live Steam installation.)

## Self-Check: PASSED

- All created/modified files (`pyproject.toml`, `uv.lock`, `src/ets2_realism/__init__.py`, `src/ets2_realism/paths.py`, `tests/test_paths_discovery.py`, `tests/test_cli_scaffold.py`) verified on disk and clean under `ruff check`, `ruff format --check`, and `basedpyright --strict` (Windows + Linux target).
- All 3 task commits (`6ee023e`, `f57fc9b`, `f3d8d38`) verified as ancestors of `HEAD` with zero accidental deletions.
- Full offline suite passed (`720 passed, 4 deselected, 1 warning`).
