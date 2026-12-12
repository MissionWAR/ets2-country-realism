---
last_mapped_commit: fc0737e7d6e48474331f16c17967ccfa76788d4d
last_mapped_at: 2026-12-13
---
# Technology Stack

**Analysis Date:** 2026-12-13

## Languages

**Primary:**
- Python `>=3.12` (locked local environment `3.12.13`) - Entire CLI, VFS/HashFS reader, SII/SUI parser & generator, online FX/fuel collector, validator, publisher, and test suite (`src/ets2_realism/`, `scripts/`, `tests/`)

**Secondary:**
- SCS Unit Definition DSL (`.sii` / `.sui`) - Parsed, synthesized, and hygienically serialized for Euro Truck Simulator 2 `1.62.3.3s+` country, speed-limit, sign-board, localization, and manifest files (`src/ets2_realism/sii/`, `src/ets2_realism/package/`)
- Valve Data Format (`.vdf`) - Read-only bounded parser for Steam `libraryfolders.vdf` discovery (`src/ets2_realism/paths.py`)
- JSON - Canonical clean-room registries (`data/laws/countries/*.json`, `data/mappings/*.json`, `data/curated/tier3_fuel_baselines.json`), extracted ETS2 `1.62` baselines (`data/baselines/ets2_1.62_def/*.json`), and weekly state ledgers (`state/prices.lock.json`, `state/published.json`)
- YAML / Bash - SHA-pinned GitHub Actions CI, weekly release, and monthly OSM audit workflows (`.github/workflows/ci.yml`, `.github/workflows/phase-a-release.yml`, `.github/workflows/osm-speed-audit.yml`)

## Runtime

**Environment:**
- CPython `3.12+` (CI pins `python-version: "3.12"` via `astral-sh/setup-uv`; local `.venv` runs Python `3.12.13`)

**Package Manager:**
- `uv` (`0.11.31` locally; `astral-sh/setup-uv@v5` in CI)
- Lockfile: `uv.lock` present and strictly enforced (`uv sync --locked`, offline-capable via `--offline`)

## Frameworks

**Core:**
- Python stdlib `argparse` - Modular subcommand CLI (`ets2-realism` entrypoint in `src/ets2_realism/cli/__init__.py` dispatching across `vfs`, `baseline`, `registry`, `package`, `validate`, `publish`, `fetch`, `compose-local`, and `audit`)
- Pydantic `2.14.3` (`>=2.14,<3`, backed by `pydantic-core==2.50.4`) - Strict frozen domain models (`ConfigDict(frozen=True, extra="forbid")`), JSON schema validation, and deterministic serialization across all domain layers (`src/ets2_realism/*/models.py`, `src/ets2_realism/registry/`, `src/ets2_realism/normalize/`, `src/ets2_realism/sii/`)
- Clean-room pure-Python VFS & SII Engine - Zero-C-extension HashFS v1/v2 reader (`src/ets2_realism/vfs/hashfs.py`), pure-Python CityHash64 1.0.3 (`src/ets2_realism/vfs/cityhash.py`), ZIP/Directory VFS stack (`src/ets2_realism/vfs/zip_archive.py`, `src/ets2_realism/vfs/dir_archive.py`, `src/ets2_realism/vfs/stack.py`), and custom SII/SUI lexer/formatter (`src/ets2_realism/sii/`)

**Testing:**
- `pytest` `9.2.0` (`>=9.2,<9.3`) - Test runner configured in `pyproject.toml` with `--strict-markers` and default `-m "not live_network"`
- `pytest-cov` `7.1.0` (`>=6,<8`) + `coverage` `7.17.3` - Line coverage enforcement (`>=85%` gate in CI) using Python 3.12 PEP 669 `core = "sysmon"` (`branch = false`)

**Build/Dev:**
- `hatchling` `1.33.0` (`>=1.27,<2`) - PEP 517 build backend (`pyproject.toml`) producing pure-Python `py3-none-any` wheels with force-included `_ets2_realism_data` assets
- `ruff` `0.17.5` (`>=0.16`) - Linter (`E`, `F`, `I`, `UP`, `B`, `SIM`, `RUF`, `line-length = 100`, `target-version = "py312"`) and code formatter
- `basedpyright` `1.40.2` (`>=1.40,<2`, bundled with `nodejs-wheel-binaries==24.19.0`) - Strict static type checker (`typeCheckingMode = "strict"`) across `src/` and `tests/`
- `types-openpyxl` `3.1.5.20261017` (`>=3.1`) - Type stubs for `openpyxl`

## Key Dependencies

**Critical:**
- `pydantic` `2.14.3` (`>=2.14,<3`) - Enforces schema invariants on 225 country law records, ETS2 baseline artifacts, price lockfiles, v1 realism snapshots, validation reports, and audit models
- `httpx` `0.28.1` (`>=0.28,<0.29`, with `httpcore==1.0.9`, `h11==0.16.0`, `certifi==2026.11.20`, `anyio==4.16.0`, `idna==3.20`) - Synchronous HTTPS transport in `src/ets2_realism/fetch/http.py` wrapped with host allowlists, per-host concurrency semaphores, byte caps, and retries
- `openpyxl` `3.1.5` (`>=3.1,<4`, with `et-xmlfile==2.0.0`) - Read-only OOXML `.xlsx` parser for EC Weekly Oil Bulletin (`src/ets2_realism/fetch/ec_bulletin.py`), Swiss BFS/LIK (`src/ets2_realism/fetch/tier2_portals.py`), and Japan METI (`src/ets2_realism/fetch/global_tier1.py`) guarded against ZIP bombs
- `pillow` `13.0.0` (`>=12,<14`) - Generates clean-room `276x162` RGB JPEG Workshop icons (`src/ets2_realism/package/icons.py`, `scripts/generate_icons.py`) and verifies JPEG dimensions/format in the offline SCS Workshop validator (`src/ets2_realism/validate/_manifest.py`)
- `tzdata` `2026.6` (`>=2025.2`) - Bundles IANA timezone database for cross-platform (especially Windows) stdlib `zoneinfo.ZoneInfo` seasonal Summer/Winter DST offset resolution (`src/ets2_realism/registry/timezone.py`, `src/ets2_realism/registry/models.py`)

**Infrastructure (Stdlib & Supply-Chain Policy):**
- `zoneinfo`, `importlib.resources`, `tomllib`, `zlib`, `zipfile`, `gzip`, `struct`, `csv`, `xml.etree.ElementTree`, `concurrent.futures.ThreadPoolExecutor`, `ctypes`/`winreg` (Windows-only Steam/Documents discovery in `src/ets2_realism/paths.py`)
- **Zero-GPL Lockfile Gate:** Every package in `uv.lock` is audited against GPL / strong-copyleft licenses by `tests/test_cli_scaffold.py::test_zero_gpl_dependencies_in_lockfile_and_metadata`. Source code is MIT-licensed and curated data under `data/` is CC BY 4.0 (`LICENSE`).
- **Stdlib-Only Leaf Constraint:** `src/ets2_realism/paths.py` is enforced by AST test as stdlib-only so bundled resource resolution and Steam/ETS2 discovery introduce zero third-party or cyclic dependencies.

## Configuration

**Environment:**
- No `.env` files exist in the repository; all configuration flows through CLI flags, OS environment variables, and bundled JSON registries.
- Key path-discovery environment variables (`src/ets2_realism/paths.py`): `ETS2_GAME_DIR`, `ETS2_MOD_DIR`, `ETS2_WORKSHOP_DIR` (plus OS conventions `PROGRAMFILES(X86)`, `PROGRAMFILES`, `XDG_DATA_HOME`).
- Optional upstream fuel-feed credential environment variables (`src/ets2_realism/fetch/national.py`, `src/ets2_realism/fetch/global_tier1.py`): `TANKERKOENIG_API_KEY`, `EIA_API_KEY`, `OPINET_API_KEY`, `CNE_API_TOKEN` (all support silent keyless fallback).
- Test coverage runtime flag: `COVERAGE_CORE=sysmon` (also set in `[tool.coverage.run]` in `pyproject.toml`).

**Build:**
- `pyproject.toml` - Single source of truth for Hatchling wheel/sdist packaging (`force-include` mapping `data/laws`, `data/mappings`, `data/curated`, `data/baselines/ets2_1.62_def`, `assets/icons`, and `state/prices.lock.json` into `_ets2_realism_data`), Ruff, BasedPyright, Pytest, and Coverage settings
- `uv.lock` - Fully pinned cross-platform dependency lockfile
- `src/ets2_realism/py.typed` - PEP 561 typed package marker
- `.gitattributes` - Enforces LF line endings (`eol=lf`) globally and binary handling for `.scs`, `.dds`, `.jpg`, `.png`
- `.gitignore` - Excludes `.venv/`, build outputs (`dist/`, `build/`, `out/`), caches, and local `.agents/`

## Platform Requirements

**Development:**
- Python `>=3.12` and `uv` on Windows, Linux, or macOS
- Offline-first developer quality gates (`ruff check`, `ruff format --check`, `basedpyright`, `pytest` with `sysmon` >=85% coverage, `ets2-realism audit taint`, offline wheel build via `uv build --wheel --no-build-isolation --offline`)
- Optional local ETS2 `1.62.3.3s` installation and/or ProMods archives for `@pytest.mark.local_ets2` and `@pytest.mark.local_promods` test markers; live network access only for opt-in `-m live_network` canaries

**Production:**
- **Standalone CLI Distribution:** Pure-Python wheel (`ets2_country_realism-1.1.0-py3-none-any.whl`) installable via `uv tool install` or `pip install`, runnable from any working directory with embedded `_ets2_realism_data` and cross-platform Steam/ETS2 discovery (Windows Registry + `SHGetKnownFolderPath`, macOS `Application Support`, Linux native/Flatpak/Snap + Proton `compatdata/227300`)
- **CI / Automated Weekly Pipeline:** GitHub Actions `ubuntu-latest` runners with Python `3.12` and `uv`
- **Target Game & Distribution Platforms:** Euro Truck Simulator 2 `1.62.3.3s+` (Steam AppID `227300`), Steam Workshop (manual maintainer uploads via SCS Workshop Uploader, Steam AppID `421800`), and GitHub Releases (`snapshots-latest` rolling public tag)

---

*Stack analysis: 2026-12-13*
