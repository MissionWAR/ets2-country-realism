# Phase 7: Standalone Wheel Packaging, Platform Discovery & Dynamic `anchor_year` - Pattern Map

**Mapped:** 2026-12-01
**Phase Scope:** `PKG-01`, `PKG-02`, `PKG-03`, `PKG-04` (Locked decisions `D-01`..`D-10` in `07-CONTEXT.md`)
**Files analyzed:** 32 planned new/modified files (1 net-new source module `src/ets2_realism/paths.py`, 18 modified config/source files, 2 net-new test modules `tests/test_paths_discovery.py` and `tests/test_wheel_packaging.py`, and 11 modified test/lock files — all 33 existing source/test analogs verified git-tracked via `git ls-files`)
**Analogs found:** 32 / 32 (every target file has an exact or role-match git-tracked analog in the live v1.1 codebase)

---

## 1. Recommended Plan & Wave Structure (Zero File Conflicts)

Phase 7 cleanly decomposes into **4 focused plans across 3 execution waves** with **zero concurrent file edits** and **100% green `ruff`, `basedpyright --strict`, and `pytest` after every single plan**:

```text
Wave 1 (Foundation — establishes wheel metadata, version 1.1.0, and stdlib leaf paths.py):
└── Plan 07-01 (PKG-01 / PKG-02 / PKG-03 core):
      pyproject.toml, uv.lock, src/ets2_realism/__init__.py,
      src/ets2_realism/paths.py (NEW),
      tests/test_paths_discovery.py (NEW), tests/test_cli_scaffold.py

Wave 2 (Parallel — 100% disjoint source & test file ownership, both depend only on 07-01):
├── Plan 07-02 (PKG-01 & PKG-03 domain adoption — no anchor_year):
│     normalize/currencies.py, baseline/{extractor,__init__}.py,
│     merge/{promods_discovery,load_order,aliases}.py,
│     fetch/pipeline.py, audit/osm_speeds.py,
│     tests/{test_baseline_extractor,test_promods_discovery,test_merge_load_order}.py
└── Plan 07-03 (PKG-04 dynamic anchor_year + PKG-01 snapshot/package/merge/publish/CLI adoption):
      registry/{timezone,__init__,snapshot}.py, package/builder.py, publish/release.py,
      merge/{promods_builder,compose}.py, cli.py,
      tests/{test_registry_timezone,test_registry_snapshot,test_promods_builder,test_compose_local}.py

Wave 3 (End-to-End Integration Proof — depends on 07-02 and 07-03):
└── Plan 07-04 (PKG-02 / D-06 standalone wheel build & isolated external-CWD smoke matrix):
      tests/test_wheel_packaging.py (NEW) + live `uv build --wheel --no-build-isolation --offline` check
```

### Shared-File Ownership & Dependency Matrix (Why Wave 2 Splits Cleanly Without Conflicts)

| File Group | `07-01` | `07-02` | `07-03` | `07-04` | Why Disjoint & Green Independently |
|---|---|---|---|---|---|
| `pyproject.toml`, `uv.lock`, `__init__.py`, `paths.py`, `test_paths_discovery.py`, `test_cli_scaffold.py` | **Owner** | — | — | — | Establishes `paths.py`, `1.1.0`, and `hatchling` dev dep first; `uv lock --offline && uv sync --offline` updates `.venv` dist-info to `1.1.0`. |
| `normalize/currencies.py`, `baseline/{extractor,__init__}.py`, `merge/{promods_discovery,load_order,aliases}.py`, `fetch/pipeline.py`, `audit/osm_speeds.py`, `tests/{test_baseline_extractor,test_promods_discovery,test_merge_load_order}.py` | — | **Owner** | — | — | None of these files import `DEFAULT_ANCHOR_YEAR` or touch `anchor_year`; `merge/__init__.py` needs zero edits because it already re-exports `resolve_mod_dir` & `resolve_workshop_dir` from `promods_discovery` & `load_order`. |
| `registry/{timezone,__init__,snapshot}.py`, `package/builder.py`, `publish/release.py`, `merge/{promods_builder,compose}.py`, `cli.py`, `tests/{test_registry_timezone,test_registry_snapshot,test_promods_builder,test_compose_local}.py` | — | — | **Owner** | — | Atomic removal of `DEFAULT_ANCHOR_YEAR` together with all 6 importing files (preventing transient `ImportError`); `compose.py` resolves `aliases_path`/`baseline_dir` to concrete `Path` before calling `CountryResolver.from_paths`/`build_combo_vfs_stack`, so `07-03` passes `basedpyright --strict` even before `07-02` merges. |
| `tests/test_wheel_packaging.py` | — | — | — | **Owner** | Runs after every `parents[3]` and CWD read default is removed across both `07-02` and `07-03`. |

> **Critical Ordering Guard (`DEFAULT_ANCHOR_YEAR`):** NEVER split `registry/timezone.py` (`DEFAULT_ANCHOR_YEAR` removal) into a separate plan from `registry/snapshot.py`, `package/builder.py`, `merge/{promods_builder,compose}.py`, and `cli.py` — `ets2_realism.registry.__init__` eagerly imports `snapshot.py`, so removing `DEFAULT_ANCHOR_YEAR` before updating its 6 callers immediately causes `ImportError` across the test suite. Keeping all `DEFAULT_ANCHOR_YEAR` callers inside `07-03` guarantees every wave is 100% green.

> **Deferred Scope Boundaries (Do Not Pull Into Phase 7):**
> - Full `tests/test_cli_scaffold.py` modernization (dynamic layout discovery & automated `uv.lock` GPL-free gate) stays in **Phase 9 (`ARCH-03`)**.
> - Splitting `src/ets2_realism/cli.py` into `src/ets2_realism/cli/` stays in **Phase 9 (`ARCH-02`)**.
> - Wiring `uv build --wheel --no-build-isolation --offline` + external-CWD smoke into `.github/workflows/ci.yml` stays in **Phase 10 (`CI-03`)**.
> - Syncing `README.md`, `CONTRIBUTING.md`, and `docs/*.md` stays in **Phase 10 (`CI-04`)**.

---

## 2. Live Codebase Audit Findings (Verified Against Disk)

### 2.1 Bundled Clean-Room Asset Footprint (`PKG-01`, `D-01`)

Verified live across all 6 bundled paths: **240 files**, **2,009,763 bytes (`1,962.7 KiB`)** uncompressed, **zero `.sii`/`.sui`/`.scs` files**:

| Repo Path | File Count | Exact Bytes (`KiB`) | File Extensions / Contents | Bundled Target Path (`_ets2_realism_data/...`) |
|---|---:|---:|---|---|
| `data/laws` | 226 | 873,378 (`852.9 KiB`) | `.json` only (`225` `countries/*.json` + `speed_audit_allowlist.json`) | `_ets2_realism_data/data/laws` |
| `data/mappings` | 3 | 92,329 (`90.2 KiB`) | `.json` only (`country_aliases.json`, `currencies.json`, `ets2_countries.json`) | `_ets2_realism_data/data/mappings` |
| `data/curated` | 1 | 46,037 (`45.0 KiB`) | `.json` only (`tier3_fuel_baselines.json`) | `_ets2_realism_data/data/curated` |
| `data/baselines/ets2_1.62_def` | 5 | 708,961 (`692.3 KiB`) | `.json` only (`countries.json`, `fuel_boards.json`, `locales.json`, `manifest.json`, `speed_limits.json`) | `_ets2_realism_data/data/baselines/ets2_1.62_def` |
| `assets/icons` | 4 | 78,713 (`76.9 KiB`) | `.jpg` only (`summer.jpg`, `winter.jpg`, `promods_summer.jpg`, `promods_winter.jpg`) | `_ets2_realism_data/assets/icons` |
| `state/prices.lock.json` | 1 | 210,345 (`205.4 KiB`) | `.json` only (read-only fallback) | `_ets2_realism_data/state/prices.lock.json` |
| **Total Bundled** | **240** | **2,009,763 (`1,962.7 KiB`)** | **0 `.sii` / 0 `.sui` / 0 `.scs`** | **Sibling namespace pkg `_ets2_realism_data`** |

> **Explicitly Excluded:** `state/published.json` (44 bytes) is a CI release-ledger write target and MUST NOT be force-included in the wheel or sdist.

### 2.2 `uv.lock`, `.venv`, and Local `uv` Cache Status (`PKG-02`, `D-04`)

Live check against `uv.lock` (28 packages), `.venv`, and `uv cache dir`:
- **Currently in `uv.lock` & `.venv`:** `packaging==26.3`, `pluggy==1.7.0`, `ets2-country-realism==0.1.0`.
- **NOT yet in `uv.lock` or `.venv`:** `hatchling`, `pathspec`, `trove-classifiers`, `editables`.
- **Present in local `uv` wheel cache (`wheels-v6/`):** `hatchling` (2 hits), `pathspec` (2 hits), `trove-classifiers` (1 hit), `editables` (2 hits), `pluggy` (3 hits), `packaging` (3 hits).
- **Actionable implication for Plan `07-01`:** After editing `pyproject.toml` (`version = "1.1.0"` + `"hatchling>=1.27,<2"` in `[dependency-groups] dev`), run `uv lock --offline && uv sync --offline` (falling back to online only if a platform marker misses the local cache). **Must run `uv sync`** so `.venv`'s `ets2_country_realism-0.1.0.dist-info` updates to `1.1.0` before `pytest` runs (`importlib.metadata.version("ets2-country-realism")` reads `.dist-info`, NOT `pyproject.toml`!).

### 2.3 Verified AST DAG & Import Wall Check (`tests/test_cli_scaffold.py:64-90,225-336`)

- `src/ets2_realism/paths.py` imports **ONLY Python stdlib modules** (`sys.stdlib_module_names`):
  `atexit`, `contextlib`, `ctypes` *(guarded)*, `functools`, `importlib.resources`, `os`, `pathlib`, `re`, `sys`, `tomllib`, `typing`, `winreg` *(guarded)*.
- **Zero** `ets2_realism.*` imports and **zero** third-party imports (`pydantic`, `httpx`, `openpyxl`, `pillow`).
- Therefore EVERY domain subpackage (`baseline`, `normalize`, `registry`, `fetch`, `package`, `validate`, `merge`, `publish`, `audit`, `cli`) can import `ets2_realism.paths` with zero AST DAG violations and zero circular imports!
- **`tests/test_cli_scaffold.py` lockstep (`D-05`):**
  1. Line `37`, `44`, `101`: replace hardcoded `"0.1.0"` with dynamic consistency check against `pyproject.toml` (`== "1.1.0"`) and `importlib.metadata.version("ets2-country-realism")`.
  2. Lines `70-85` (`allowed_phase5_entries`): add `"paths.py"`.
  3. Lines `117-124` (`dev_deps`): add `"hatchling>=1.27,<2"`.
  4. Lines `156-168` (`uv.lock` `expected`): add `"hatchling"`.
  5. Add a dedicated AST test verifying `src/ets2_realism/paths.py` imports exclusively from `sys.stdlib_module_names` (including `__future__`), with zero relative imports, zero `ets2_realism` imports, and zero third-party packages.

### 2.4 Exhaustive Audit of All 3 `parents[3]` Sites & All Hardcoded `D:\` Sites

#### Every `parents[` / `__file__` Hit Across `src/ets2_realism/` (3 total)
| # | File & Line | Current Code | Phase 7 Replacement | Plan |
|---|---|---|---|---|
| 1 | `src/ets2_realism/normalize/currencies.py:13-17` | `_REPO_DATA_DIR: Final[Path] = Path(__file__).resolve().parents[3] / "data"` | `DEFAULT_CURRENCIES_JSON_PATH = resolve_bundled_path(DEFAULT_CURRENCIES_REL)` & `DEFAULT_TIER3_BASELINES_JSON_PATH = resolve_bundled_path(DEFAULT_TIER3_BASELINES_REL)` | `07-02` |
| 2 | `src/ets2_realism/baseline/extractor.py:217-219` | `repo_data_dir = (Path(__file__).resolve().parents[3] / "data").resolve()` | `repo_root = find_repo_root()`; `if repo_root is not None and cache_root.resolve().is_relative_to((repo_root / "data").resolve()): raise ValueError(...)` | `07-02` |
| 3 | `src/ets2_realism/merge/promods_builder.py:92-97` | `package_root = Path(__file__).resolve().parents[3]; roots.append(package_root)` | `pkg_repo = find_repo_root(Path(__file__).resolve().parent)`; `if pkg_repo is not None: roots.append(pkg_repo)` + keep `cwd` `_is_repo_root(cwd)` check! (See Trap #3 below.) | `07-03` |

#### Every Hardcoded `D:\` / `ETS2Data` / `SteamLibrary` / `DEFAULT_ETS2_GAME_DIR` Hit Across `src/` and `tests/`
| # | File & Line(s) | Current Code | Phase 7 Action | Plan |
|---|---|---|---|---|
| 1 | `src/ets2_realism/baseline/extractor.py:46,72` | `DEFAULT_ETS2_GAME_DIR = Path(r"D:\SteamLibrary\steamapps\common\Euro Truck Simulator 2")` | **Delete `DEFAULT_ETS2_GAME_DIR`**, re-export `resolve_game_dir` from `ets2_realism.paths` | `07-02` |
| 2 | `src/ets2_realism/baseline/__init__.py:6,28` | Imports & exports `"DEFAULT_ETS2_GAME_DIR"` | **Remove `"DEFAULT_ETS2_GAME_DIR"`**; keep `"resolve_game_dir"` | `07-02` |
| 3 | `src/ets2_realism/merge/promods_discovery.py:15,131-132` | `_DEFAULT_WINDOWS_DATA_MOD_DIR = Path(r"D:\ETS2Data\Euro Truck Simulator 2\mod")` | **Delete `_DEFAULT_WINDOWS_DATA_MOD_DIR`**, re-export `resolve_mod_dir` from `ets2_realism.paths` | `07-02` |
| 4 | `src/ets2_realism/merge/load_order.py:391` | `Path(r"D:\SteamLibrary\steamapps\workshop\content\227300")` | **Delete hardcoded `resolve_workshop_dir` body**, re-export `resolve_workshop_dir` from `ets2_realism.paths` | `07-02` |
| 5 | `tests/test_baseline_extractor.py:15,479` | `assert resolve_game_dir() == DEFAULT_ETS2_GAME_DIR` | Remove `DEFAULT_ETS2_GAME_DIR` import; assert `resolve_game_dir()` precedence & cross-platform fallback | `07-02` |
| 6 | `tests/test_compose_local.py:31,1050,1053,1059` | `_LOCAL_ETS2_DATA_DIR = Path(r"D:\ETS2Data\Euro Truck Simulator 2")` | Replace with `resolve_mod_dir().parent` inside `_find_local_combo_inputs()`; skip cleanly via `pytest.skip(...)` when absent (`D-08`) | `07-03` |
| — | `tests/test_merge_load_order.py:195-197` | Synthetic `game.log.txt` string fixture `D:\\ETS2\\mod\\unused_scan_mod.scs` | **KEEP** — unit-test fixture for Windows log-line parsing, NOT a workstation path default | *(unchanged)* |

---

## 3. File Classification

All 33 existing source/test files verified git-tracked via `git ls-files`.

| Plan | New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|---|
| `07-01` | `pyproject.toml` | config | build/packaging | `pyproject.toml` (self) | exact |
| `07-01` | `uv.lock` | lockfile | dependency lock | `uv.lock` (self) | exact |
| `07-01` | `src/ets2_realism/__init__.py` | package root | metadata lookup | `src/ets2_realism/__init__.py` (self) | exact |
| `07-01` | `src/ets2_realism/paths.py` **(NEW)** | stdlib leaf utility | resource/FS discovery | `src/ets2_realism/sii/format.py` & `src/ets2_realism/merge/load_order.py:370-424` | role-match |
| `07-01` | `tests/test_paths_discovery.py` **(NEW)** | unit test | mocked FS/platform | `tests/test_promods_discovery.py` & `tests/test_merge_load_order.py:434-443` | role-match |
| `07-01` | `tests/test_cli_scaffold.py` | contract test | AST + metadata | `tests/test_cli_scaffold.py` (self) | exact |
| `07-02` | `src/ets2_realism/normalize/currencies.py` | registry loader | read-only JSON I/O | `src/ets2_realism/normalize/currencies.py:13-17` | exact |
| `07-02` | `src/ets2_realism/baseline/extractor.py` | extractor service | FS discovery + guard | `src/ets2_realism/baseline/extractor.py:46-73,204-220` | exact |
| `07-02` | `src/ets2_realism/baseline/__init__.py` | barrel facade | re-export | `src/ets2_realism/baseline/__init__.py` (self) | exact |
| `07-02` | `src/ets2_realism/merge/promods_discovery.py` | discovery service | FS discovery | `src/ets2_realism/merge/promods_discovery.py:15,123-135,317-327` | exact |
| `07-02` | `src/ets2_realism/merge/load_order.py` | VFS loader | FS discovery + read | `src/ets2_realism/merge/load_order.py:302-404,1014-1052` | exact |
| `07-02` | `src/ets2_realism/merge/aliases.py` | resolver service | read-only JSON I/O | `src/ets2_realism/merge/aliases.py:69-83` | exact |
| `07-02` | `src/ets2_realism/fetch/pipeline.py` | fetch orchestrator | read baseline / write lock | `src/ets2_realism/fetch/pipeline.py:235-296` | exact |
| `07-02` | `src/ets2_realism/audit/osm_speeds.py` | audit service | read-only JSON I/O | `src/ets2_realism/audit/osm_speeds.py:45,130-136,447-476` | exact |
| `07-02` | `tests/test_baseline_extractor.py` | unit test | env/discovery | `tests/test_baseline_extractor.py:15,474-487` | exact |
| `07-02` | `tests/test_promods_discovery.py` | unit test | env/discovery | `tests/test_promods_discovery.py:24-37,107-130` | exact |
| `07-02` | `tests/test_merge_load_order.py` | unit test | env/discovery | `tests/test_merge_load_order.py:434-443` | exact |
| `07-03` | `src/ets2_realism/registry/timezone.py` | domain utility | pure date/TZ | `src/ets2_realism/registry/timezone.py:14-17,113-124` | exact |
| `07-03` | `src/ets2_realism/registry/__init__.py` | barrel facade | re-export | `src/ets2_realism/registry/__init__.py:41-91` | exact |
| `07-03` | `src/ets2_realism/registry/snapshot.py` | snapshot service | read-only JSON + TZ | `src/ets2_realism/registry/snapshot.py:108-126,423-469` | exact |
| `07-03` | `src/ets2_realism/package/builder.py` | package builder | read bundled / write out | `src/ets2_realism/package/builder.py:140-206,282-320` | exact |
| `07-03` | `src/ets2_realism/publish/release.py` | release pipeline | read bundled / write state | `src/ets2_realism/publish/release.py:123-155` | exact |
| `07-03` | `src/ets2_realism/merge/promods_builder.py` | ProMods builder | read bundled / write out | `src/ets2_realism/merge/promods_builder.py:82-115,132-215,425-485` | exact |
| `07-03` | `src/ets2_realism/merge/compose.py` | combo composer | read bundled / write out | `src/ets2_realism/merge/compose.py:203-290` | exact |
| `07-03` | `src/ets2_realism/cli.py` | CLI entrypoint | argparse -> handlers | `src/ets2_realism/cli.py` (self) | exact |
| `07-03` | `tests/test_registry_timezone.py` | unit test | TZ assertions | `tests/test_registry_timezone.py:14-23,95-109` | exact |
| `07-03` | `tests/test_registry_snapshot.py` | unit test | snapshot assertions | `tests/test_registry_snapshot.py:70-81,176-187,214-262,502-654` | exact |
| `07-03` | `tests/test_promods_builder.py` | integration test | ProMods build/CLI | `tests/test_promods_builder.py:426-444,550-630` | exact |
| `07-03` | `tests/test_compose_local.py` | integration test | compose + local_promods | `tests/test_compose_local.py:30-32,1049-1095` | exact |
| `07-04` | `tests/test_wheel_packaging.py` **(NEW)** | packaging test | wheel build + subprocess | `tests/test_cli_scaffold.py` & `tests/test_promods_builder.py:60-100` | role-match |

> **Explicitly Unmodified Files Verified:**
> - `src/ets2_realism/validate/workshop.py` (`validate_workshop_package(..., baseline_dir=None)` & `validate_local_zip(..., baseline_dir=None)`): MUST stay unchanged (`D-03`); only `cli.py`'s `_handle_validate_workshop` and `_handle_validate_local` resolve CLI `--baseline-dir=None` via `resolve_bundled_path(DEFAULT_BASELINE_REL)`.
> - `src/ets2_realism/merge/__init__.py`: Already imports & re-exports `resolve_mod_dir` (from `merge.promods_discovery`) and `resolve_workshop_dir` (from `merge.load_order`).
> - `src/ets2_realism/audit/__init__.py`: Already imports & re-exports `DEFAULT_ALLOWLIST_PATH` from `audit.osm_speeds`.
> - `src/ets2_realism/normalize/__init__.py`: Already imports & re-exports `DEFAULT_CURRENCIES_JSON_PATH` and `DEFAULT_TIER3_BASELINES_JSON_PATH` from `normalize.currencies`.

---

## 4. Pattern Assignments (File-by-File)

### Plan `07-01`: Packaging Config, Version `1.1.0`, Stdlib Leaf `paths.py` & Discovery Core (`PKG-01`, `PKG-02`, `PKG-03`)

#### `pyproject.toml`
**Analog:** `pyproject.toml:5-39` (self)

**Exact target changes (`D-01`, `D-04`):**
- Line `7`: `version = "1.1.0"` (was `"0.1.0"`).
- Lines `28-35` (`[dependency-groups]`): add `"hatchling>=1.27,<2",` in alphabetical order between `"basedpyright>=1.40,<2"` and `"pytest>=9.2,<9.3"`.
- Lines `37-39`: expand Hatchling wheel & sdist tables (note: `sdist` stays unmapped so wheel-from-sdist runs `force-include` cleanly without duplicating files):
```toml
[tool.hatch.build.targets.wheel]
packages = ["src/ets2_realism"]

[tool.hatch.build.targets.wheel.force-include]
"data/laws" = "_ets2_realism_data/data/laws"
"data/mappings" = "_ets2_realism_data/data/mappings"
"data/curated" = "_ets2_realism_data/data/curated"
"data/baselines/ets2_1.62_def" = "_ets2_realism_data/data/baselines/ets2_1.62_def"
"assets/icons" = "_ets2_realism_data/assets/icons"
"state/prices.lock.json" = "_ets2_realism_data/state/prices.lock.json"

[tool.hatch.build.targets.sdist]
include = [
    "src/ets2_realism/**",
    "data/laws/**",
    "data/mappings/**",
    "data/curated/**",
    "data/baselines/ets2_1.62_def/**",
    "assets/icons/**",
    "state/prices.lock.json",
    "pyproject.toml",
    "README.md",
    "LICENSE",
]
```
- Refresh `uv.lock` and `.venv` dist-info via `uv lock --offline && uv sync --offline`.

---

#### `src/ets2_realism/__init__.py`
**Analog:** `src/ets2_realism/__init__.py:1-5` (self)

**Exact target pattern (`D-04`):**
```python
"""Clean-room ETS2 1.62+ country realism generator and VFS/SII toolkit."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("ets2-country-realism")
except PackageNotFoundError:  # pragma: no cover - raw source tree without dist-info
    __version__ = "1.1.0"

__all__ = ["__version__"]
```

---

#### `src/ets2_realism/paths.py` **(NEW — Stdlib-Only Leaf)**
**Analogs:**
- Leaf style/typing/`Final`/`RUF022` `__all__`: `src/ets2_realism/sii/format.py:1-38` and `src/ets2_realism/vfs/types.py:1-75`
- Existing UNC/NUL guard (T-04-08): `src/ets2_realism/merge/load_order.py:417-423`
- Existing resolver signatures: `src/ets2_realism/baseline/extractor.py:65-72`, `src/ets2_realism/merge/promods_discovery.py:123-134`, `src/ets2_realism/merge/load_order.py:370-403`

**Module structure & exports (strict `RUF022`: UPPER_CASE constants first, then functions, each alphabetically sorted):**
```python
"""Stdlib-only leaf for bundled clean-room asset resolution and cross-platform ETS2 discovery."""

from __future__ import annotations

import atexit
import contextlib
import functools
import importlib.resources
import os
import re
import sys
import tomllib
from pathlib import Path
from typing import Final, cast
```
- **Constants (`Final`):**
  - `ETS2_STEAM_APP_ID: Final[str] = "227300"`
  - `MAX_VDF_BYTES: Final[int] = 1 * 1024 * 1024`
  - `DEFAULT_LAWS_REL: Final[str] = "data/laws"`
  - `DEFAULT_MAPPINGS_REL: Final[str] = "data/mappings/ets2_countries.json"`
  - `DEFAULT_ALIASES_REL: Final[str] = "data/mappings/country_aliases.json"`
  - `DEFAULT_CURRENCIES_REL: Final[str] = "data/mappings/currencies.json"`
  - `DEFAULT_TIER3_BASELINES_REL: Final[str] = "data/curated/tier3_fuel_baselines.json"`
  - `DEFAULT_BASELINE_REL: Final[str] = "data/baselines/ets2_1.62_def"`
  - `DEFAULT_ICONS_REL: Final[str] = "assets/icons"`
  - `DEFAULT_PRICES_LOCK_REL: Final[str] = "state/prices.lock.json"`
  - `DEFAULT_ALLOWLIST_REL: Final[str] = "data/laws/speed_audit_allowlist.json"`

- **Part A — Bundled Read-Only Resource Resolution (`D-02`):**
  - `_BUNDLED_DATA_PACKAGE: Final[str] = "_ets2_realism_data"`
  - `_PROJECT_NAME: Final[str] = "ets2-country-realism"`
  - `_RESOURCE_EXIT_STACK: Final[contextlib.ExitStack] = contextlib.ExitStack()` + `atexit.register(_RESOURCE_EXIT_STACK.close)`
  - `@functools.lru_cache(maxsize=32) def _is_ets2_realism_repo(directory: Path) -> bool:`
    - Check `(directory / "pyproject.toml").is_file()` AND `(directory / "data" / "mappings" / "currencies.json").is_file()`.
    - Parse via `tomllib.loads(pyproject.read_text("utf-8"))` inside `try/except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError): return False`.
    - Narrow `project: object = parsed.get("project")` -> `isinstance(project, dict) and cast(dict[str, object], project).get("name") == _PROJECT_NAME`.
  - `def find_repo_root(start: Path | None = None) -> Path | None:`
    - If `start is not None`: probe `(start.resolve(),)`.
    - Else: probe `(Path.cwd().resolve(), Path(__file__).resolve().parent)` (**CWD first, then `__file__` parent** per `D-02`!).
    - Walk `(probe, *probe.parents)` returning the first directory passing `_is_ets2_realism_repo(candidate)`.
  - `def resolve_bundled_path(rel_posix: str, *, explicit: Path | str | None = None) -> Path:`
    1. If `explicit is not None`: return `Path(explicit)` verbatim (NEVER silently fall back if missing!).
    2. Split `parts = tuple(p for p in rel_posix.split("/") if p)`; validate non-empty and reject `".."` / `"\x00"`.
    3. `repo_root = find_repo_root()`: if not `None`, `candidate = repo_root.joinpath(*parts)`; if `candidate.exists()`: return `candidate`.
    4. `importlib.resources.files(_BUNDLED_DATA_PACKAGE)` (catch `ModuleNotFoundError` -> raise clear `FileNotFoundError` naming `rel_posix`).
    5. `target = root.joinpath(*parts)`:
       - If `isinstance(target, Path)`: verify `target.exists()`, return `target`.
       - Else: verify `target.is_file() or target.is_dir()`, return `_RESOURCE_EXIT_STACK.enter_context(importlib.resources.as_file(target))`.

- **Part B — Bounded Pure-Python `libraryfolders.vdf` Parser (`D-07`, T-04-08):**
  - `_VDF_TOKEN_RE: Final[re.Pattern[str]] = re.compile(r'"((?:\\.|[^"\\])*)"|(\{)|(\})')`
  - Unescape helper: `_unescape_vdf_string(raw: str) -> str` handling `\\` -> `\` and `\"` -> `"` (single-pass regex `re.sub(r'\\(["\\])', r"\1", raw)` avoids double-unescaping `\\"`).
  - Security helper mirroring `merge/load_order.py:417-423`:
    ```python
    def _is_safe_local_vdf_path(raw_path: str) -> bool:
        stripped = raw_path.strip()
        if not stripped or "\x00" in stripped:
            return False
        if stripped.startswith(("\\\\", "//")):
            return False
        return not Path(stripped).drive.startswith("\\\\")
    ```
  - Bounded read (using chunked 64 KiB loop directly inside stdlib `paths.py` — cannot import `vfs.types` because `paths.py` is stdlib-only!):
    - Check `vdf_path.is_file()`; read at most `MAX_VDF_BYTES + 1` bytes in 65,536-byte chunks; if `len(data) > MAX_VDF_BYTES`, return `([], [])` (or skip oversized VDF safely without crashing discovery).
    - Decode UTF-8 with `errors="replace"`.
    - Track brace depth and current block key (`"apps"` sub-block vs numeric library slot block):
      - **Modern nested format:** `"0" { "path" "D:\\SteamLibrary" ... "apps" { "227300" "123456" } }` -> captures `(path, has_ets2_app_id)`.
      - **Legacy flat format:** `"1" "D:\\SteamLibrary"` inside top-level `"LibraryFolders"` block -> numeric key (`key.isdigit()`) with string value directly gives a library path!
    - Return deduplicated `list[Path]` with libraries containing AppID `"227300"` **strictly first**, preserving file order within each tier.

- **Part C — Cross-Platform Steam, Game, Workshop & `mod/` Discovery (`D-07`):**
  - **Strict `basedpyright --strict` Windows Guard Pattern:**
    NEVER use `os.name == "nt"` around `winreg` or `ctypes.WinDLL`; ALWAYS use `if sys.platform == "win32":`!
    ```python
    def _windows_steam_registry_roots() -> list[Path]:
        if sys.platform != "win32":
            return []
        import winreg

        roots: list[Path] = []
        queries = (
            (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath"),
        )
        for hive, subkey, value_name in queries:
            try:
                with winreg.OpenKey(hive, subkey) as key:
                    raw_val: object
                    raw_val, _ = winreg.QueryValueEx(key, value_name)
            except OSError:
                continue
            if isinstance(raw_val, str) and raw_val.strip() and _is_safe_local_vdf_path(raw_val):
                roots.append(Path(raw_val.strip()))
        return roots
    ```
    ```python
    def _windows_documents_dir() -> Path:
        fallback = Path.home() / "Documents"
        if sys.platform != "win32":
            return fallback
        import ctypes

        class _GUID(ctypes.Structure):
            _fields_ = (
                ("Data1", ctypes.c_uint32),
                ("Data2", ctypes.c_uint16),
                ("Data3", ctypes.c_uint16),
                ("Data4", ctypes.c_ubyte * 8),
            )

        # FOLDERID_Documents: {FDD39AD0-238F-46F9-893A-DB5A1C376252}
        folder_id = _GUID(
            0xFDD39AD0,
            0x238F,
            0x46F9,
            (ctypes.c_ubyte * 8)(0x89, 0x3A, 0xDB, 0x5A, 0x1C, 0x37, 0x62, 0x52),
        )
        path_ptr = ctypes.c_void_p()
        try:
            shell32 = ctypes.WinDLL("shell32")
            ole32 = ctypes.WinDLL("ole32")
            sh_get = ctypes.WINFUNCTYPE(
                ctypes.c_long,
                ctypes.POINTER(_GUID),
                ctypes.c_uint32,
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_void_p),
            )(("SHGetKnownFolderPath", shell32))
            co_free = ctypes.WINFUNCTYPE(None, ctypes.c_void_p)(("CoTaskMemFree", ole32))
            hr = sh_get(ctypes.byref(folder_id), 0, None, ctypes.byref(path_ptr))
            if hr != 0 or not path_ptr.value:
                return fallback
            resolved = ctypes.wstring_at(path_ptr.value).strip()
            return Path(resolved) if resolved else fallback
        except (OSError, AttributeError, ValueError):
            return fallback
        finally:
            if path_ptr.value:
                with contextlib.suppress(OSError, AttributeError):
                    ole32 = ctypes.WinDLL("ole32")
                    co_free = ctypes.WINFUNCTYPE(None, ctypes.c_void_p)(("CoTaskMemFree", ole32))
                    co_free(path_ptr)
    ```
    *(Cleaner variant: bind `co_free` before `sh_get` so `finally:` reuses `co_free` without opening `ole32` twice!)*
  - **`_discover_steam_roots()`:**
    - `sys.platform == "win32"`: `_windows_steam_registry_roots()` + `Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Steam"` + `Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Steam"`.
    - `sys.platform == "darwin"`: `[Path.home() / "Library" / "Application Support" / "Steam"]`.
    - Linux / POSIX: optional `Path(xdg) / "Steam"` if `XDG_DATA_HOME` non-empty, then `~/.local/share/Steam`, `~/.steam/steam`, `~/.steam/root`, `~/.var/app/com.valvesoftware.Steam/.local/share/Steam` (Flatpak), `~/snap/steam/common/.local/share/Steam` (Snap).
    - Deduplicate preserving order.
  - **`_discover_steam_libraries()`:**
    - For each discovered Steam root, inspect `<root>/steamapps/libraryfolders.vdf` and `<root>/config/libraryfolders.vdf`.
    - Collect `(ets2_priority_libs, other_vdf_libs, steam_roots)` and deduplicate preserving priority order (`AppID 227300` libraries first -> other VDF libraries -> Steam roots themselves).
  - **Public Resolvers (Exact Uniform Precedence: `explicit > ETS2_*_DIR env > auto-discovery > canonical default`):**
    1. `resolve_game_dir(game_dir: Path | str | None = None) -> Path`:
       - `game_dir is not None` -> `Path(game_dir)` (keep parameter name `game_dir` matching `baseline/extractor.py:65` for keyword-arg backwards compatibility!).
       - `ETS2_GAME_DIR` env non-empty -> `Path(env_dir)`.
       - Scan `_discover_steam_libraries()`: return first `lib / "steamapps" / "common" / "Euro Truck Simulator 2"` where `(candidate / "def.scs").is_file()` (or `candidate.is_dir()` secondary pass if `def.scs` absent).
       - Canonical platform fallback: `_canonical_steam_root() / "steamapps" / "common" / "Euro Truck Simulator 2"`.
    2. `resolve_workshop_dir(explicit: Path | str | None = None, *, game_dir: Path | None = None) -> Path`:
       - `explicit is not None` -> `Path(explicit)`.
       - `ETS2_WORKSHOP_DIR` env non-empty -> `Path(env_dir)`.
       - If `game_dir is not None`: `steamapps_candidate = game_dir.resolve().parent.parent / "workshop" / "content" / ETS2_STEAM_APP_ID`; if `steamapps_candidate.is_dir()`: return it.
       - Scan `_discover_steam_libraries()`: return first `lib / "steamapps" / "workshop" / "content" / ETS2_STEAM_APP_ID` that `.is_dir()`.
       - Canonical platform fallback: `_canonical_steam_root() / "steamapps" / "workshop" / "content" / ETS2_STEAM_APP_ID`.
    3. `resolve_mod_dir(explicit: Path | str | None = None) -> Path`:
       - `explicit is not None` -> `Path(explicit)`.
       - `ETS2_MOD_DIR` env non-empty -> `Path(env_dir)`.
       - `sys.platform == "win32"`: `_windows_documents_dir() / "Euro Truck Simulator 2" / "mod"`.
       - `sys.platform == "darwin"`: `Path.home() / "Library" / "Application Support" / "Euro Truck Simulator 2" / "mod"`.
       - Linux / POSIX:
         1. Native: `(Path(xdg) if (xdg := os.environ.get("XDG_DATA_HOME", "").strip()) else Path.home() / ".local" / "share") / "Euro Truck Simulator 2" / "mod"` — return immediately if `.is_dir()`.
         2. Proton fallback: scan `_discover_steam_libraries()` for `lib / "steamapps" / "compatdata" / ETS2_STEAM_APP_ID / "pfx" / "drive_c" / "users" / "steamuser" / "Documents" / "Euro Truck Simulator 2" / "mod"` — return first `.is_dir()`.
         3. Otherwise return native path (1) as canonical default.

---

#### `tests/test_cli_scaffold.py`
**Analog:** `tests/test_cli_scaffold.py:36-45,64-169,225-336` (self)

**Exact targeted edits (`D-05` — do NOT pull Phase 9 `ARCH-03` rewrite forward):**
1. Lines `36-45` (`test_package_version`, `test_cli_version`):
   - Load `pyproject_version` from `REPO_ROOT / "pyproject.toml"` (`== "1.1.0"`).
   - Assert `ets2_realism.__version__ == pyproject_version == "1.1.0"`.
   - Assert `importlib.metadata.version("ets2-country-realism") == ets2_realism.__version__`.
   - Assert `captured.out.strip() == f"ets2-realism {ets2_realism.__version__}"`.
2. Lines `70-85` (`allowed_phase5_entries`): add `"paths.py"`.
3. Line `101`: `assert project["version"] == "1.1.0"`.
4. Lines `117-124` (`dev_deps`): add `"hatchling>=1.27,<2"`.
5. Lines `156-168` (`uv.lock` `expected`): add `"hatchling"`.
6. After `test_phase5_ast_dag_isolation_walls` (line `336`): add `test_paths_module_is_stdlib_only_leaf()` parsing `src/ets2_realism/paths.py` via `ast.parse` and asserting:
   - Zero relative imports (`node.level == 0`).
   - Every imported top-level root is in `sys.stdlib_module_names | {"__future__"}` (zero `ets2_realism`, zero third-party packages).

---

### Plan `07-02`: Domain Adoption of `paths.py` & Cross-Platform Discovery Re-Exports (`PKG-01`, `PKG-03`)

#### `src/ets2_realism/normalize/currencies.py`
**Analog:** `src/ets2_realism/normalize/currencies.py:13-17,150-167` (self)

**Exact replacement:**
- Remove `_REPO_DATA_DIR: Final[Path] = Path(__file__).resolve().parents[3] / "data"`.
- Import `DEFAULT_CURRENCIES_REL, DEFAULT_TIER3_BASELINES_REL, resolve_bundled_path` from `ets2_realism.paths`.
- Set:
  ```python
  DEFAULT_CURRENCIES_JSON_PATH: Final[Path] = resolve_bundled_path(DEFAULT_CURRENCIES_REL)
  DEFAULT_TIER3_BASELINES_JSON_PATH: Final[Path] = resolve_bundled_path(
      DEFAULT_TIER3_BASELINES_REL
  )
  ```
- Keep `DEFAULT_CURRENCIES_JSON_PATH` and `DEFAULT_TIER3_BASELINES_JSON_PATH` as `Final[Path]` (`tests/test_global_registry_expansion.py:114,186` calls `.is_file()` and `.read_bytes()` directly on them!).

---

#### `src/ets2_realism/baseline/extractor.py` & `src/ets2_realism/baseline/__init__.py`
**Analog:** `src/ets2_realism/baseline/extractor.py:46-73,198-220` & `src/ets2_realism/baseline/__init__.py:5-45`

**Exact replacements (`D-03`, `D-07`):**
- Remove `DEFAULT_ETS2_GAME_DIR` completely from `baseline/extractor.py` and `baseline/__init__.py` (and remove unused `import os` in `extractor.py` if no longer used).
- Import & re-export `resolve_game_dir` and import `find_repo_root` from `ets2_realism.paths`.
- Line `205-206` missing-directory hint (`D-07`):
  ```python
  if not resolved_game_dir.is_dir():
      raise FileNotFoundError(
          f"ETS2 game directory does not exist: {resolved_game_dir} "
          "(set ETS2_GAME_DIR or pass --game-dir <path>)"
      )
  ```
- Lines `216-220` raw-cache guard (replace `parents[3]`):
  ```python
  if cache_root is not None:
      repo_root = find_repo_root()
      if repo_root is not None:
          repo_data_dir = (repo_root / "data").resolve()
          if cache_root.resolve().is_relative_to(repo_data_dir):
              raise ValueError(
                  f"raw_cache_dir must not be inside repo data directory: {cache_root}"
              )
  ```

---

#### `src/ets2_realism/merge/promods_discovery.py`
**Analog:** `src/ets2_realism/merge/promods_discovery.py:15,123-135,316-327`

**Exact replacements (`D-07`):**
- Delete `_DEFAULT_WINDOWS_DATA_MOD_DIR` (line `15`), unused `import os` (line `5`), and local `resolve_mod_dir()` body (lines `123-134`).
- Import & re-export `resolve_mod_dir` from `ets2_realism.paths` (already in `__all__` at line `344`, and `merge/__init__.py:71,168` re-exports it automatically!).
- Lines `318-326` actionable missing-dir hint (`D-07` — preserving existing `"require-all-packs"` and `"ProMods EU def"` substrings asserted in `tests/test_promods_discovery.py:111,128` and `tests/test_promods_builder.py:620`!):
  - Append hint mentioning `ETS2_MOD_DIR` alongside `--mod-dir` (e.g., `"set ETS2_MOD_DIR or pass --mod-dir / --promods-eu <path>"`, and when `mod_dir is not None and not mod_dir.is_dir()` include `"(directory does not exist; set ETS2_MOD_DIR or pass --mod-dir)"`).

---

#### `src/ets2_realism/merge/load_order.py`
**Analog:** `src/ets2_realism/merge/load_order.py:301-318,370-404,1014-1052`

**Exact replacements (`D-03`, `D-07`):**
- Import `DEFAULT_BASELINE_REL, resolve_bundled_path, resolve_workshop_dir` from `ets2_realism.paths`.
- Delete local `resolve_workshop_dir()` (lines `370-403`) — `resolve_workshop_dir` stays in `__all__` (line `1205`) and `merge/__init__.py:41,169` re-exports it automatically!
- `BaselineVirtualArchive.from_baseline_dir()` (line `304`):
  - Change `baseline_dir: Path = Path("data/baselines/ets2_1.62_def")` -> `baseline_dir: Path | None = None`.
  - Resolve `resolved_baseline_dir = resolve_bundled_path(DEFAULT_BASELINE_REL, explicit=baseline_dir)`.
- `build_combo_vfs_stack()` (line `1020`):
  - Change `baseline_dir: Path = Path("data/baselines/ets2_1.62_def")` -> `baseline_dir: Path | None = None`.
  - Pass `baseline_dir` into `BaselineVirtualArchive.from_baseline_dir(baseline_dir, snapshot=snapshot)` (line `1048`).

---

#### `src/ets2_realism/merge/aliases.py`
**Analog:** `src/ets2_realism/merge/aliases.py:69-83`

**Exact replacement (`D-03`):**
- Import `DEFAULT_ALIASES_REL, resolve_bundled_path` from `ets2_realism.paths`.
- In `CountryResolver.from_paths()` (line `74`):
  - Change `bundled_aliases_path: Path = Path("data/mappings/country_aliases.json")` -> `bundled_aliases_path: Path | None = None`.
  - Resolve `resolved_bundled = resolve_bundled_path(DEFAULT_ALIASES_REL, explicit=bundled_aliases_path)`.

---

#### `src/ets2_realism/fetch/pipeline.py`
**Analog:** `src/ets2_realism/fetch/pipeline.py:235-296`

**Exact replacement (`D-03`):**
- Import `DEFAULT_BASELINE_REL, resolve_bundled_path` from `ets2_realism.paths`.
- In `run_price_fetch()` (lines `237-238`):
  - **KEEP `lock_path: Path = Path("state/prices.lock.json")`** strictly CWD-relative (**WRITE target**, NEVER resolve from wheel!).
  - Change `baseline_dir: Path = Path("data/baselines/ets2_1.62_def")` -> `baseline_dir: Path | None = None`.
  - Resolve `resolved_baseline_dir = resolve_bundled_path(DEFAULT_BASELINE_REL, explicit=baseline_dir)` inside both `seed_offline` (line `256`) and normal online fetch (line `291`, after `if fx_only:` early return so `--fx-only` does not even need baseline resolution!).

---

#### `src/ets2_realism/audit/osm_speeds.py`
**Analog:** `src/ets2_realism/audit/osm_speeds.py:45,130-136,447-476`

**Exact replacement (`D-03` — preserving `allowlist_path=None` opt-out semantics!):**
- Import `DEFAULT_ALLOWLIST_REL, DEFAULT_LAWS_REL, DEFAULT_MAPPINGS_REL, resolve_bundled_path` from `ets2_realism.paths`.
- Line `45`:
  ```python
  DEFAULT_ALLOWLIST_PATH: Final[Path] = resolve_bundled_path(DEFAULT_ALLOWLIST_REL)
  ```
- Line `130`: `load_speed_audit_allowlist(path: Path | None = None) -> SpeedAuditAllowlist:` resolving `resolved = resolve_bundled_path(DEFAULT_ALLOWLIST_REL, explicit=path)`.
- Lines `449-451` (`run_osm_speed_audit`):
  - `laws_dir: Path | None = None` -> `resolved_laws = resolve_bundled_path(DEFAULT_LAWS_REL, explicit=laws_dir)`
  - `mappings_path: Path | None = None` -> `resolved_mappings = resolve_bundled_path(DEFAULT_MAPPINGS_REL, explicit=mappings_path)`
  - Keep `allowlist_path: Path | None = DEFAULT_ALLOWLIST_PATH` so passing `allowlist_path=None` in Python API still cleanly disables allowlist loading while omitting it uses the bundled absolute `DEFAULT_ALLOWLIST_PATH`! (And in `cli.py`, `--allowlist` has `default=None` resolved via `resolve_bundled_path(DEFAULT_ALLOWLIST_REL, explicit=allowlist_path)`.)

---

### Plan `07-03`: Dynamic `default_anchor_year()`, Bundled Defaults on Snapshot/Package/Merge/Publish/CLI & `--anchor-year` (`PKG-01`, `PKG-04`, `D-08`)

#### `src/ets2_realism/registry/timezone.py` & `src/ets2_realism/registry/__init__.py`
**Analog:** `src/ets2_realism/registry/timezone.py:1-17,113-124` & `src/ets2_realism/registry/__init__.py:41-91`

**Exact target pattern (`D-09`):**
```python
from datetime import UTC, date, datetime
...
MIN_ANCHOR_YEAR: Final[int] = 1970
MAX_ANCHOR_YEAR: Final[int] = 2100
SUMMER_ANCHOR_MONTH_DAY: Final[tuple[int, int]] = (7, 15)
WINTER_ANCHOR_MONTH_DAY: Final[tuple[int, int]] = (1, 15)


def default_anchor_year(ref_date: date | None = None) -> int:
    """Return the active anchor year from ``ref_date`` or the current UTC date."""
    return ref_date.year if ref_date is not None else datetime.now(UTC).date().year


def resolve_season_anchor_date(
    season: Season,
    *,
    anchor_year: int | None = None,
    override_date: date | None = None,
) -> date:
    """Return the seasonal peak anchor date (Jul 15 or Jan 15) or an explicit override date."""
    if override_date is not None:
        return override_date
    resolved_year = anchor_year if anchor_year is not None else default_anchor_year()
    if isinstance(resolved_year, bool) or not (MIN_ANCHOR_YEAR <= resolved_year <= MAX_ANCHOR_YEAR):
        raise ValueError(
            f"anchor_year must be between {MIN_ANCHOR_YEAR} and {MAX_ANCHOR_YEAR}, "
            f"got {resolved_year!r}"
        )
    month, day = SUMMER_ANCHOR_MONTH_DAY if season == "summer" else WINTER_ANCHOR_MONTH_DAY
    return date(resolved_year, month, day)
```
*(Note `isinstance(resolved_year, bool)` rejects Python `True`/`False` ints defensively!)*
- In `src/ets2_realism/registry/__init__.py`: remove `DEFAULT_ANCHOR_YEAR`; import & export `MAX_ANCHOR_YEAR`, `MIN_ANCHOR_YEAR`, and `default_anchor_year` in strict `RUF022` order in `__all__`.

---

#### `src/ets2_realism/registry/snapshot.py`
**Analog:** `src/ets2_realism/registry/snapshot.py:26-31,108-126,423-469`

**Exact replacements (`D-03`, `D-09`, `D-10`):**
- Remove `DEFAULT_ANCHOR_YEAR` import (line `27`).
- Import `DEFAULT_BASELINE_REL, DEFAULT_LAWS_REL, DEFAULT_MAPPINGS_REL, DEFAULT_PRICES_LOCK_REL, resolve_bundled_path` from `ets2_realism.paths`.
- `build_realism_snapshot()` (line `114`): change `anchor_year: int = DEFAULT_ANCHOR_YEAR` -> `anchor_year: int | None = None`.
- `load_or_build_snapshot()` (lines `423-469`):
  - Change all 4 read-only defaults to `Path | None = None` (`laws_dir`, `mappings_path`, `baseline_dir`, `prices_lock_path`) and `anchor_year: int | None = None`.
  - **Mutual exclusion guard (`D-10`):**
    ```python
    if snapshot_path is not None and anchor_year is not None:
        raise ValueError(
            "Cannot combine --snapshot with --anchor-year: a prebuilt snapshot already "
            "embeds its seasonal anchor_date and DST offsets."
        )
    ```
  - When `snapshot_path is None`: resolve all 4 read-only paths via `resolve_bundled_path(...)` (`DEFAULT_LAWS_REL`, `DEFAULT_MAPPINGS_REL`, `DEFAULT_BASELINE_REL`, `DEFAULT_PRICES_LOCK_REL`).

---

#### `src/ets2_realism/package/builder.py`
**Analog:** `src/ets2_realism/package/builder.py:38,140-206,282-320`

**Exact replacements (`D-03`, `D-09`):**
- Remove `DEFAULT_ANCHOR_YEAR` from `registry.timezone` import (line `38`).
- Import `DEFAULT_BASELINE_REL, DEFAULT_ICONS_REL, DEFAULT_LAWS_REL, DEFAULT_MAPPINGS_REL, DEFAULT_PRICES_LOCK_REL, resolve_bundled_path` from `ets2_realism.paths`.
- `build_core_edition()` (lines `144-153`) & `build_core_editions()` (lines `286-296`):
  - Change `laws_dir`, `mappings_path`, `baseline_dir`, `icons_dir`, `prices_lock_path` defaults to `Path | None = None`.
  - Change `anchor_year: int = DEFAULT_ANCHOR_YEAR` -> `anchor_year: int | None = None`.
  - Inside `build_core_edition()`:
    - Resolve `resolved_laws`, `resolved_mappings`, `resolved_baseline`, `resolved_icons`, and (when `prices_lock is None`) `resolved_lock_path = resolve_bundled_path(DEFAULT_PRICES_LOCK_REL, explicit=prices_lock_path)` (**do not** call `resolve_bundled_path` for `prices_lock_path` when `prices_lock` object is explicitly passed!).
    - Compute `ref_date = resolve_season_anchor_date(edition, anchor_year=anchor_year, override_date=override_date)` once, then pass `anchor_year=ref_date.year` (or `override_date=ref_date`) to `build_realism_snapshot(...)` so `resolved_version` and `snapshot.anchor_date` can never skew across a UTC midnight rollover!

---

#### `src/ets2_realism/publish/release.py`
**Analog:** `src/ets2_realism/publish/release.py:123-155` (already implements `anchor_year: int | None = None`!)

**Exact replacements (`D-03`):**
- Import `DEFAULT_BASELINE_REL, DEFAULT_ICONS_REL, DEFAULT_LAWS_REL, DEFAULT_MAPPINGS_REL, DEFAULT_PRICES_LOCK_REL, resolve_bundled_path` from `ets2_realism.paths`.
- **KEEP strictly CWD-relative write targets:** `state_path: Path = Path("state/published.json")`, `out_dir: Path = Path("dist")`, `changelogs_dir: Path = Path(".")`.
- Change read-only defaults to `Path | None = None`: `prices_lock_path`, `laws_dir`, `mappings_path`, `baseline_dir`, `icons_dir`.
- Resolve them via `resolve_bundled_path(...)` at function start (only resolve `prices_lock_path` when `prices_lock is None`), and pass the resolved `Path` values downstream to `load_law_registry`, `build_core_edition`, `validate_workshop_package`, and `validate_local_zip`.

---

#### `src/ets2_realism/merge/promods_builder.py`
**Analog:** `src/ets2_realism/merge/promods_builder.py:48,82-115,132-215,425-485`

**Exact replacements (`D-03`, `D-09`, `D-10`):**
- Remove `from ets2_realism.registry.timezone import DEFAULT_ANCHOR_YEAR` (line `48`).
- Import `DEFAULT_ALIASES_REL, DEFAULT_BASELINE_REL, DEFAULT_ICONS_REL, DEFAULT_LAWS_REL, DEFAULT_MAPPINGS_REL, DEFAULT_PRICES_LOCK_REL, find_repo_root, resolve_bundled_path` from `ets2_realism.paths`.
- `_candidate_repo_roots()` (lines `86-97`) — **Eliminate `parents[3]` while preserving arbitrary `.git` CWD protection** (`tests/test_promods_builder.py:426-443`!):
  ```python
  def _candidate_repo_roots(explicit_root: Path | None) -> list[Path]:
      roots: list[Path] = []
      if explicit_root is not None:
          roots.append(explicit_root.resolve())
          return roots

      package_repo = find_repo_root(Path(__file__).resolve().parent)
      if package_repo is not None:
          roots.append(package_repo)
      cwd = Path.cwd().resolve()
      if cwd != package_repo and _is_repo_root(cwd):
          roots.append(cwd)
      return roots
  ```
- `build_promods_edition()` (lines `149-158`) & `build_promods_editions()` (lines `438-447`):
  - Change `laws_dir`, `mappings_path`, `aliases_path`, `baseline_dir`, `icons_dir`, `prices_lock_path` to `Path | None = None`.
  - Change `anchor_year: int = DEFAULT_ANCHOR_YEAR` -> `anchor_year: int | None = None`.
  - **Fail-fast mutual exclusion (`D-10`)** at top of BOTH `build_promods_editions()` AND `build_promods_edition()`:
    ```python
    if snapshot_path is not None and anchor_year is not None:
        raise ValueError(
            "Cannot combine --snapshot with --anchor-year: a prebuilt snapshot already "
            "embeds its seasonal anchor_date and DST offsets."
        )
    ```
  - Resolve read-only paths via `resolve_bundled_path(...)` inside `build_promods_edition()`.

---

#### `src/ets2_realism/merge/compose.py`
**Analog:** `src/ets2_realism/merge/compose.py:67,203-290`

**Exact replacements (`D-03`, `D-07`, `D-09`, `D-10`):**
- Remove `from ets2_realism.registry.timezone import DEFAULT_ANCHOR_YEAR` (line `67`).
- Import `DEFAULT_ALIASES_REL, DEFAULT_BASELINE_REL, DEFAULT_LAWS_REL, DEFAULT_MAPPINGS_REL, DEFAULT_PRICES_LOCK_REL, resolve_bundled_path` from `ets2_realism.paths`.
- In `compose_local()` (lines `216-233`):
  - Change `aliases_path`, `laws_dir`, `mappings_path`, `baseline_dir`, `prices_lock_path` to `Path | None = None`.
  - Change `anchor_year: int = DEFAULT_ANCHOR_YEAR` -> `anchor_year: int | None = None`.
  - **Fail-fast mutual exclusion (`D-10`)** at top of `compose_local()`:
    ```python
    if snapshot_path is not None and anchor_year is not None:
        raise ValueError(
            "Cannot combine --snapshot with --anchor-year: a prebuilt snapshot already "
            "embeds its seasonal anchor_date and DST offsets."
        )
    ```
  - Resolve `resolved_aliases`, `resolved_baseline` (and pass `laws_dir`, `mappings_path`, `baseline_dir=resolved_baseline`, `prices_lock_path` to `load_or_build_snapshot`).
  - **Actionable missing-`mod_dir` hint (`D-07`):** When `effective_mod_dir` is used and does not exist while local mods in `entries` are missing (or when `mod_dir` was auto-discovered and missing), include a helpful warning mentioning `ETS2_MOD_DIR` / `--mod-dir`!

---

#### `src/ets2_realism/cli.py`
**Analog:** `src/ets2_realism/cli.py` (self — complete line-by-line flag inventory)

**Imports (`cli.py:20-62`):**
- Remove `DEFAULT_ANCHOR_YEAR` from `ets2_realism.registry` import (line `52`) and remove `DEFAULT_ALLOWLIST_PATH` from `ets2_realism.audit` import (line `21`) if no longer referenced in parser defaults.
- Import `DEFAULT_ALLOWLIST_REL, DEFAULT_BASELINE_REL, DEFAULT_LAWS_REL, DEFAULT_MAPPINGS_REL, resolve_bundled_path` from `ets2_realism.paths`.

**Exact CLI Flag & Handler Matrix (Every Path & `--anchor-year` Flag in `cli.py`):**

| Command | Flag | Lines | Action | Handler Resolution |
|---|---|---|---|---|
| `baseline extract` | `--out-dir` | `1007-1012` | **KEEP CWD-relative** `Path("data/baselines/ets2_1.62_def")` (`D-03`) | Unchanged |
| `registry validate` | `--laws-dir`, `--mappings`, `--baseline-dir` | `1039-1056` | Change to `default=None` | Inside `_handle_registry_validate` `try:` block: resolve via `resolve_bundled_path(DEFAULT_*_REL, explicit=...)` |
| `registry snapshot` | `--anchor-year` | `1080-1085` | Change to `default=None` (`default: current UTC year`) | `cast(int | None, args.anchor_year)` -> `build_realism_snapshot(..., anchor_year=anchor_year)` |
| `registry snapshot` | `--laws-dir`, `--mappings`, `--baseline-dir` | `1086-1103` | Change to `default=None` | Inside `_handle_registry_snapshot` `try:` block: resolve via `resolve_bundled_path(...)` |
| `registry snapshot` | `--prices-lock` | `1104-1109` | **KEEP `default=None` (Vanilla-only semantics!)** (`D-03`) | NEVER resolve bundled lockfile; `None` stays `loaded_prices_lock = None` |
| `package icons` / `promods-icons` | `--out-dir` | `1163-1180` | **KEEP CWD-relative** `Path("assets/icons")` (`D-03`) | Unchanged |
| `package promods` | `--out-dir` | `1205-1210` | **KEEP CWD-relative** `Path("dist")` (`D-03`) | Unchanged |
| `package promods` | `--laws-dir`, `--mappings`, `--aliases`, `--baseline-dir`, `--icons-dir`, `--prices-lock` | `1252-1287` | Change all 6 to `default=None` | `cast(Path | None, ...)` -> pass straight to `build_promods_editions(...)` |
| `package promods` | `--anchor-year` **(NEW)** | after `1299` | Add `type=int, default=None` (`D-10`) | `cast(int | None, args.anchor_year)` -> check mutual exclusion (`snapshot_path is not None and anchor_year is not None` -> `ValueError` caught -> exit `1`) & forward `anchor_year=anchor_year` |
| `package build` | `--out-dir` | `1317-1322` | **KEEP CWD-relative** `Path("dist")` (`D-03`) | Unchanged |
| `package build` | `--laws-dir`, `--mappings`, `--baseline-dir`, `--icons-dir`, `--prices-lock` | `1323-1352` | Change all 5 to `default=None` | `cast(Path | None, ...)` -> pass straight to `build_core_editions(...)` |
| `package build` | `--anchor-year` | `1371-1376` | Change to `default=None` (`default: current UTC year`) | `cast(int | None, args.anchor_year)` -> forward to `build_core_editions(...)` |
| `validate workshop` | `--baseline-dir` | `1398-1403` | Change to `default=None` (`D-03`) | Inside `_handle_validate_workshop` `try:` block: `resolve_bundled_path(DEFAULT_BASELINE_REL, explicit=...)` |
| `validate local` | `--baseline-dir` | `1426-1431` | Change to `default=None` (`D-03`) | Inside `_handle_validate_local` `try:` block: `resolve_bundled_path(DEFAULT_BASELINE_REL, explicit=...)` |
| `publish release` | `--state`, `--out-dir`, `--changelogs-dir` | `1459-1482` | **KEEP CWD-relative** (`D-03`) | Unchanged |
| `publish release` | `--prices-lock`, `--laws-dir`, `--mappings`, `--baseline-dir`, `--icons-dir` | `1465-1506` | Change all 5 to `default=None` | `cast(Path | None, ...)` -> pass straight to `run_phase_a_release(...)` |
| `fetch` | `--lock-path` | `1555-1560` | **KEEP CWD-relative** `Path("state/prices.lock.json")` (`D-03`) | Unchanged |
| `fetch` | `--baseline-dir` | `1561-1566` | Change to `default=None` | `cast(Path | None, ...)` -> pass to `run_price_fetch(...)` |
| `compose-local` | `--out-dir` | `1664-1672` | **KEEP CWD-relative** `Path("dist/local")` (`D-03`) | Unchanged |
| `compose-local` | `--aliases` | `1685-1690` | **KEEP `default=None`** (user override `user_aliases_path`!) | Keep passing as `user_aliases_path=user_aliases_path` (do NOT confuse with bundled `aliases_path`) |
| `compose-local` | `--laws-dir`, `--mappings`, `--baseline-dir`, `--prices-lock` | `1732-1755` | Change all 4 to `default=None` | `cast(Path | None, ...)` -> pass straight to `compose_local(...)` |
| `compose-local` | `--anchor-year` **(NEW)** | after `1767` | Add `type=int, default=None` (`D-10`) | `cast(int | None, args.anchor_year)` -> forward `anchor_year=anchor_year` (mutual exclusion raises `ValueError` -> exit `1`) |
| `audit osm-speeds` | `--allowlist`, `--laws-dir`, `--mappings` | `1820-1837` | Change all 3 to `default=None` | Inside `_handle_audit_osm_speeds` `try:` block: resolve `--allowlist` via `resolve_bundled_path(DEFAULT_ALLOWLIST_REL, explicit=...)`, pass `laws_dir`/`mappings_path` (`None` allowed) to `run_osm_speed_audit(...)` |

---

#### Test Lockstep Updates in `07-02` & `07-03`
- **`tests/test_baseline_extractor.py:15,474-487` (`07-02`):** Remove `DEFAULT_ETS2_GAME_DIR`; verify `explicit > ETS2_GAME_DIR > auto-discovery/platform fallback` (`resolve_game_dir().name == "Euro Truck Simulator 2"`).
- **`tests/test_registry_timezone.py:14-23,95-109` (`07-03`):** Remove `DEFAULT_ANCHOR_YEAR`; import `MIN_ANCHOR_YEAR`, `MAX_ANCHOR_YEAR`, `default_anchor_year`; test `default_anchor_year(date(2028, 3, 1)) == 2028`, `default_anchor_year() == datetime.now(UTC).date().year`, `resolve_season_anchor_date("summer")` dynamic year, explicit `anchor_year=2028`, `override_date` precedence, and `ValueError` on `1969`, `2101`, and `True`.
- **`tests/test_registry_snapshot.py:70-81,176-262,502-654` (`07-03`):**
  - Pin explicit `anchor_year=2026` (or CLI `--anchor-year 2026`) in tests asserting literal `"2026-07-15"` / `"2026-01-15"` strings (lines `70-78`, `219-237`, `485-504`, `554-603`, `638-648`) so tests NEVER break on 2027-01-01!
  - Add dedicated test asserting omitted `anchor_year` resolves dynamically to `f"{datetime.now(UTC).date().year}-07-15"`, and asserting `load_or_build_snapshot(..., snapshot_path=..., anchor_year=2026)` raises `ValueError`.
- **`tests/test_promods_builder.py` (`07-03`):** Add tests for `--anchor-year` forwarding on `ets2-realism package promods` AND mutual exclusion (`--snapshot` + `--anchor-year` fails fast with `ValueError` / CLI exit `1`), plus `_candidate_repo_roots()` ignoring non-repo package install roots.
- **`tests/test_compose_local.py:31,1049-1095` (`07-03`, `D-08`):**
  - Remove `_LOCAL_ETS2_DATA_DIR = Path(r"D:\ETS2Data\Euro Truck Simulator 2")`.
  - Import `resolve_mod_dir` from `ets2_realism.merge.promods_discovery`; inside `_find_local_combo_inputs()`, derive `mod_dir = resolve_mod_dir()` and `data_dir = mod_dir.parent` (checking `data_dir / "profiles"` and `data_dir / "game.log.txt"`). Inside `test_local_combo_dry_run_audit`, call `pytest.skip(...)` cleanly if absent.
  - Add unit + CLI tests for `compose-local --anchor-year 2028` AND mutual exclusion (`--snapshot` + `--anchor-year` raises `ValueError` / CLI exit `1`).

---

### Plan `07-04`: Full Offline Wheel Smoke Matrix (`tests/test_wheel_packaging.py`) (`PKG-02`, `D-06`)

**Analogs:** `tests/test_cli_scaffold.py` (subprocess/metadata verification) & `tests/test_promods_builder.py:42-90` (minimal synthetic ProMods EU def ZIP helper)

**Exact test contract (`D-06` — 100% offline, zero network):**
1. **In-process wheel build:** Call `hatchling.build.build_wheel(str(dist_dir))` with `monkeypatch.chdir(REPO_ROOT)` into `tmp_path / "dist"`.
2. **Wheel ZIP integrity assertions:**
   - Compressed `.whl` size `< 1 * 1024 * 1024` (1 MiB).
   - Every expected `_ets2_realism_data/...` payload exists:
     - `_ets2_realism_data/data/mappings/currencies.json`
     - `_ets2_realism_data/data/mappings/ets2_countries.json`
     - `_ets2_realism_data/data/mappings/country_aliases.json`
     - `_ets2_realism_data/data/curated/tier3_fuel_baselines.json`
     - All `225` `_ets2_realism_data/data/laws/countries/*.json` + `speed_audit_allowlist.json`
     - All `5` `_ets2_realism_data/data/baselines/ets2_1.62_def/*.json`
     - All `4` `_ets2_realism_data/assets/icons/*.jpg`
     - `_ets2_realism_data/state/prices.lock.json`
   - **Zero** `.sii`, `.sui`, or `.scs` entries anywhere in the wheel (`ETS2R-INV-LICENSE-TAINT`).
   - **Zero** `ets2_realism/_bundled_data` shadowing paths and **zero** `state/published.json` entries.
3. **Editable-install parity check:** Assert `Path(ets2_realism.__file__).resolve().is_relative_to((REPO_ROOT / "src" / "ets2_realism").resolve())`.
4. **Isolated external-CWD subprocess test:**
   - Unpack built `.whl` into `isolated_site = tmp_path / "isolated_site"`.
   - Build isolated `env` with `PYTHONPATH` containing ONLY `isolated_site` plus `.venv` third-party `site-packages` (and strip `REPO_ROOT / "src"` / editable `.pth` via `-S` or explicit `sys.path` sanitization in the `-c` runner — **Trap #5 below!**).
   - Run from `workdir = tmp_path / "workdir"` (completely outside `REPO_ROOT`), asserting `Path(ets2_realism.__file__).resolve().is_relative_to(isolated_site.resolve())` AND `find_repo_root() is None`, then running all 6 CLI workflows via `ets2_realism.cli.main(...)`:
     1. `["--version"]` -> `"ets2-realism 1.1.0"`
     2. `["registry", "validate", "--json"]` -> exit `0`, `"ok": true`, `"country_count": 225`
     3. `["package", "build", "--edition", "summer", "--out-dir", str(out_dir)]` -> exit `0`
     4. `["validate", "local", str(out_dir / "local" / "ETS2_Country_Realism_Core_Summer.zip")]` -> exit `0`
     5. `["package", "promods", "--edition", "summer", "--promods-eu", str(synthetic_eu_def), "--out-dir", str(pm_out)]` -> exit `0`
     6. `["compose-local", "--season", "summer", "--modlist", str(synthetic_modlist), "--mod-dir", str(empty_mod), "--dry-run", "--json"]` -> exit `0`, `"ok": true`
   - Also verify zero files were written inside `isolated_site` (read-only site-packages invariant!).

---

## 5. Shared Patterns & High-Risk Traps to Avoid

### Trap #1: `basedpyright --strict` Platform Narrowing (`winreg` & `ctypes.WinDLL`)
- **Rule:** ALWAYS guard Windows-only imports (`winreg`, `ctypes.WinDLL`, `ctypes.WINFUNCTYPE`) with `if sys.platform == "win32":` (or `if sys.platform != "win32": return ...`), NEVER `if os.name == "nt":`! Pyright only performs static platform narrowing on `sys.platform`, so `os.name == "nt"` will fail `basedpyright --strict` on Linux `ubuntu-latest` CI.
- **Typing:** Explicitly annotate `raw_val: object` when unpacking `winreg.QueryValueEx(...)` and use `ctypes.WINFUNCTYPE` + `ctypes.wstring_at` for `SHGetKnownFolderPath` / `CoTaskMemFree` to avoid `reportAny` / `reportUnknownMemberType` warnings.

### Trap #2: `.venv` Editable Metadata Stays `0.1.0` Until `uv sync`
- Updating `pyproject.toml` `version = "1.1.0"` alone does NOT update `.venv/Lib/site-packages/ets2_country_realism-0.1.0.dist-info/METADATA`. Because `src/ets2_realism/__init__.py` reads `importlib.metadata.version("ets2-country-realism")`, Plan `07-01` MUST run `uv lock --offline && uv sync --offline` right after editing `pyproject.toml`.

### Trap #3: `merge/promods_builder.py` `_candidate_repo_roots()` Arbitrary `.git` CWD Protection
- `tests/test_promods_builder.py:426-443` tests an arbitrary `alt_checkout/.git` CWD (with NO `pyproject.toml` and NO `data/mappings/currencies.json`). Therefore `_candidate_repo_roots()` MUST keep `_is_repo_root(cwd)` (`(cwd / ".git").exists() or (cwd / "pyproject.toml").is_file()`) for `cwd`, while using `find_repo_root(Path(__file__).resolve().parent)` for `package_repo` (replacing unconditional `parents[3]` so `.venv/Lib/` is never guarded!).

### Trap #4: Subtle API Semantics That Must Stay Intact
1. `validate_workshop_package(..., baseline_dir=None)` & `validate_local_zip(..., baseline_dir=None)` -> `None` skips baseline cross-checks in Python API; ONLY `cli.py` handlers resolve CLI `--baseline-dir=None` via `resolve_bundled_path(DEFAULT_BASELINE_REL)`.
2. `ets2-realism registry snapshot --prices-lock` -> `None` keeps Vanilla-only 36-country baseline semantics (`D-03`); NEVER auto-resolve bundled `state/prices.lock.json` here.
3. `ets2-realism compose-local --aliases` -> `None` is `user_aliases_path` (override merged *atop* bundled aliases), NOT `aliases_path`!
4. `ets2-realism fetch --lock-path`, `publish release --state`, `baseline extract --out-dir`, `package icons --out-dir`, `package promods-icons --out-dir` -> ALL are **WRITE** paths and MUST stay strictly CWD-relative (`D-03`).
5. `run_osm_speed_audit(..., allowlist_path=None)` -> Keep `DEFAULT_ALLOWLIST_PATH: Final[Path] = resolve_bundled_path(DEFAULT_ALLOWLIST_REL)` as Python default so explicit `allowlist_path=None` still disables allowlist loading in Python calls, while CLI `--allowlist` `default=None` resolves via `resolve_bundled_path(DEFAULT_ALLOWLIST_REL, explicit=...)`.

### Trap #5: Editable `.pth` Leakage in `tests/test_wheel_packaging.py` Subprocess Isolation
- Running `sys.executable` from `.venv` automatically processes `.venv/Lib/site-packages/_ets2_country_realism.pth` (the editable install hook pointing to `REPO_ROOT / "src"`), which would silently import `REPO_ROOT/src/ets2_realism` instead of `isolated_site/ets2_realism` unless `sys.path` is sanitized!
- **Proven isolation pattern:** Launch `[sys.executable, "-S", "-c", script]` (skipping `.venv` `.pth` processing completely), manually prepend `[str(isolated_site), str(venv_site_packages)]` to `sys.path` (where `venv_site_packages` provides third-party `pydantic`, `pillow`, `httpx`, `openpyxl`, `tzdata` WITHOUT executing `_ets2_country_realism.pth`!), and assert BOTH:
  - `Path(ets2_realism.__file__).resolve().is_relative_to(isolated_site.resolve())`
  - `not Path(ets2_realism.__file__).resolve().is_relative_to(repo_root.resolve())`
  - `ets2_realism.paths.find_repo_root() is None`

### Trap #6: 2027-01-01 Rollover Determinism in Snapshot Tests
- Every existing test in `tests/test_registry_snapshot.py` that asserts literal `"2026-07-15"` or `"2026-01-15"` (or does `.replace(b'"2026-07-15"', ...)`) MUST pass explicit `anchor_year=2026` (or `--anchor-year 2026` on CLI) so the test suite remains green in 2027+.

---

## 6. No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| *(None)* | — | — | All 32 target files have verified git-tracked exact or role-match analogs in the live codebase. |

---

## Metadata

**Analog search scope:** `pyproject.toml`, `uv.lock`, `src/ets2_realism/**`, `tests/**`, `data/**`, `assets/**`, `state/**`
**Files scanned:** Full `src/ets2_realism/` (`74` Python modules) + full `tests/` (`46` test modules) + `240` bundled data/asset/state files
**Tracked-source gate:** `33 / 33` existing analogs verified via `git ls-files`
**Pattern extraction date:** 2026-12-01
