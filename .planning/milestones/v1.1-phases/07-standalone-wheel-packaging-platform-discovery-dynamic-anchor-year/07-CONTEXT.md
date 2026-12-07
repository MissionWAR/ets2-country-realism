# Phase 7: Standalone Wheel Packaging, Platform Discovery & Dynamic `anchor_year` - Context

**Gathered:** 2026-12-01
**Status:** Ready for planning
**Scope:** Requirements `PKG-01`, `PKG-02`, `PKG-03`, `PKG-04`

<domain>
## Phase Boundary

Phase 7 makes `ets2-country-realism` `1.1.0` installable and runnable from a standalone non-editable wheel (`pip install` / `uv tool install`) from any working directory on Windows, Linux, or macOS without hardcoded workstation paths or a hardcoded `2026` anchor year. Specifically, it delivers:
- **Standalone Wheel Bundling & Stdlib Leaf `paths.py` (`PKG-01`):** Bundle clean-room static registries (`data/laws`, `data/mappings`, `data/curated`, `data/baselines/ets2_1.62_def`), `assets/icons`, and read-only fallback `state/prices.lock.json` via Hatchling `force-include` into sibling data-only namespace package `_ets2_realism_data` (avoiding Hatchling 1.4+ editable-install shadowing), backed by stdlib-only leaf `src/ets2_realism/paths.py` resolving read-only assets via `explicit > repo checkout > wheel resources` while keeping all write destinations strictly CWD-relative.
- **Single-Sourced Version `1.1.0`, Offline Wheel Builds & External-CWD Smoke Tests (`PKG-02`):** Single-source version `1.1.0` in `pyproject.toml` and `src/ets2_realism/__init__.py` (via `importlib.metadata`), add `hatchling>=1.27,<2` to `[dependency-groups] dev` (and `uv.lock`) for offline `uv build --wheel --no-build-isolation --offline`, and verify standalone built-wheel installation and external-CWD CLI execution in `tests/test_wheel_packaging.py`.
- **Cross-Platform Steam & ETS2 Path Discovery (`PKG-03`):** Purge all hardcoded `D:\` workstation defaults across `src/` and `tests/` and consolidate Windows (`winreg`, `SHGetKnownFolderPath`, bounded 1 MiB UNC-rejecting `libraryfolders.vdf`), Linux (`$XDG_DATA_HOME`, native/Flatpak/Snap Steam, Proton `compatdata/227300`), and macOS (`~/Library/Application Support`) discovery inside `src/ets2_realism/paths.py` (re-exported by existing modules) with uniform `explicit > ETS2_*_DIR env > auto-discovery > canonical default` precedence.
- **Dynamic `default_anchor_year()` & CLI `--anchor-year` (`PKG-04`):** Remove `DEFAULT_ANCHOR_YEAR = 2026` completely, replace with `default_anchor_year(ref_date: date | None = None) -> int` and validated `anchor_year: int | None = None` across all snapshot/builder/compose/CLI layers, and expose `--anchor-year` on `package promods` and `compose-local`.

Out of scope for Phase 7 (explicitly deferred to later v1.1 phases):
- Live-feed & FX fixes, Tier 3 reclassifications, `fetch/pipeline.py` 6-stage decomposition, `_HostLimitedTransport` bounded concurrency, and `tests/test_live_canaries.py` (**Phase 8**, `FEED-01`..`FEED-05`).
- Splitting `validate/workshop.py`, decomposing `merge/compose.py`, splitting `cli.py` into `cli/`, full `tests/test_cli_scaffold.py` modernization + automated `uv.lock` GPL-free gate, `tests/conftest.py` session fixtures, and `[tool.coverage.*]` `sysmon` config (**Phase 9**, `ARCH-01`..`ARCH-04`).
- GitHub Actions 40-char SHA pinning, `publish`/`audit` workflow summary CLI subcommands, CI wheel-smoke / `--cov-fail-under=85` workflow wiring, and v1.1 docs/config sync (**Phase 10**, `CI-01`..`CI-04`).

</domain>

<decisions>
## Implementation Decisions

### 1. Hatchling `_ets2_realism_data` Bundling & `paths.py` Resolution (`PKG-01`)
- **D-01 — Sibling Data Package `_ets2_realism_data` & Unmapped `sdist`:** Configure `[tool.hatch.build.targets.wheel.force-include]` in `pyproject.toml` to map `data/laws`, `data/mappings`, `data/curated`, `data/baselines/ets2_1.62_def`, `assets/icons`, and `state/prices.lock.json` under `_ets2_realism_data/...` (never under `ets2_realism/` to prevent Hatchling 1.4+ editable-install namespace shadowing). Configure `[tool.hatch.build.targets.sdist]` `include` with original top-level paths (`src/ets2_realism/**`, `data/...`, `assets/icons/**`, `state/prices.lock.json`, `pyproject.toml`, `README.md`, `LICENSE`) so building a wheel from an sdist applies `force-include` cleanly without duplicating files.
- **D-02 — Stdlib-Only Leaf `src/ets2_realism/paths.py` & Repo-vs-Wheel Probe Order:** Create `src/ets2_realism/paths.py` importing **only** Python stdlib modules (zero `ets2_realism.*` and zero third-party imports). Resolve read-only bundled assets via `resolve_bundled_path(rel_posix, *, explicit=None)` in exact precedence:
  1. Explicit caller/CLI path (`explicit is not None`) — return `Path(explicit)` verbatim; never silently fall back if missing.
  2. Active `ets2-country-realism` checkout (`find_repo_root()`) — probe **`Path.cwd().resolve()` first, then `Path(__file__).resolve().parent`**, qualifying a directory only if `(d / "pyproject.toml").is_file()` declares `[project].name == "ets2-country-realism"` (cached) AND `(d / "data" / "mappings" / "currencies.json").is_file()`. Editable installs always see live repo `data/` regardless of CWD; non-editable wheels use `_ets2_realism_data` outside a checkout and pick up live repo `data/` if explicitly invoked inside a checkout.
  3. Bundled wheel resources via `importlib.resources.files("_ets2_realism_data").joinpath(*parts)` — return direct `Path` for unpacked wheels; materialize non-`Path` `Traversable` once via a process-scoped `contextlib.ExitStack` registered with `atexit.register`.
  4. Raise a clear `FileNotFoundError` naming `rel_posix` if unavailable.
- **D-03 — Read-Only `prices.lock.json` Fallback vs Strictly CWD-Relative Write Boundaries:**
  - Read-only `state/prices.lock.json` resolves through `resolve_bundled_path(DEFAULT_PRICES_LOCK_REL)` when omitted (`None`) on `package build`, `package promods`, `compose-local`, `publish release`, and `load_or_build_snapshot()`.
  - **`ets2-realism registry snapshot --prices-lock`** keeps `default=None` with its existing semantics: omitting `--prices-lock` continues to mean *"no live prices lock (36-country Vanilla-only baseline snapshot)"* (`effective_vanilla_only = (prices_lock is None)`).
  - **`ets2-realism fetch --lock-path`** remains strictly CWD-relative (`default=Path("state/prices.lock.json")`), never reading from or writing to `site-packages`.
  - All other **write** defaults (`--out-dir` on `baseline extract`, `package icons`, `package promods-icons`, `package build`, `package promods`, `compose-local`, `publish release`; `--state` on `publish release`; `--changelogs-dir`) remain strictly CWD-relative.
  - All read-only data CLI flags (`--laws-dir`, `--mappings`, `--aliases`, `--baseline-dir`, `--icons-dir`, `--allowlist`, plus read-only `--prices-lock` on the 4 commands above) change to `default=None` in `cli.py` and resolve via `resolve_bundled_path(...)` in handlers or library functions.
  - **Preserve `validate_workshop_package(..., baseline_dir=None)` / `validate_local_zip(..., baseline_dir=None)` Python API semantics:** In `validate/workshop.py`, `baseline_dir=None` continues to skip optional baseline cross-checks for unit tests; only the CLI handlers (`_handle_validate_workshop`, `_handle_validate_local`) resolve CLI `--baseline-dir=None` via `resolve_bundled_path(DEFAULT_BASELINE_REL)`.
  - Replace all `Path(__file__).resolve().parents[3]` usages (`normalize/currencies.py`, `baseline/extractor.py` raw-cache guard, `merge/promods_builder.py` `_candidate_repo_roots()` guard) with `paths.py` (`resolve_bundled_path` / `find_repo_root` / guarded `_is_repo_root`).

### 2. Version Single-Sourcing & Standalone Wheel Verification (`PKG-02`)
- **D-04 — Single-Sourced Version `1.1.0` & Offline Build Tooling:** Bump `pyproject.toml` `[project].version = "1.1.0"`. Update `src/ets2_realism/__init__.py` to load `__version__` via `importlib.metadata.version("ets2-country-realism")` with `except PackageNotFoundError: __version__ = "1.1.0"`. Add `"hatchling>=1.27,<2"` to `[dependency-groups] dev` and refresh `uv.lock` (using offline/locked resolution as needed) so `uv build --wheel --no-build-isolation --offline` works completely offline.
- **D-05 — Minimal Targeted Lockstep in `tests/test_cli_scaffold.py` (Defer Full `ARCH-03` to Phase 9):** Update `tests/test_cli_scaffold.py` cleanly for Phase 7 without pulling forward Phase 9's broader `ARCH-03` refactor:
  - Replace hardcoded `"0.1.0"` assertions with dynamic consistency checks (`ets2_realism.__version__ == pyproject["project"]["version"] == "1.1.0"` and `importlib.metadata.version("ets2-country-realism") == ets2_realism.__version__`).
  - Add `"paths.py"` to `allowed_phase5_entries` and add an AST test verifying `src/ets2_realism/paths.py` imports **only** Python stdlib modules (`sys.stdlib_module_names`, zero `ets2_realism.*` and zero third-party packages).
  - Add `"hatchling>=1.27,<2"` / `"hatchling"` to the dev dependency and `uv.lock` assertions.
- **D-06 — Full Offline Wheel Smoke Matrix (`tests/test_wheel_packaging.py`):** Build a real wheel offline in-process via `hatchling.build.build_wheel` into `tmp_path / "dist"` and assert:
  - Wheel ZIP integrity: `< 1 MiB` compressed; contains all expected `_ets2_realism_data` clean-room payloads (`currencies.json`, `tier3_fuel_baselines.json`, all 225 `data/laws/countries/*.json`, `speed_audit_allowlist.json`, all 5 `data/baselines/ets2_1.62_def/*.json`, all 4 `assets/icons/*.jpg`, and `state/prices.lock.json`); contains **zero** `.sii`/`.sui`/`.scs` entries and **zero** `ets2_realism/_bundled_data` shadowing paths.
  - Editable-install parity check confirming `ets2_realism.__file__` resolves to `src/ets2_realism/` (unshadowed).
  - Isolated external-CWD subprocess test (unpacking wheel into `tmp_path / "isolated_site"`, running from `tmp_path / "workdir"` with `REPO_ROOT / "src"` excluded from `sys.path`/`PYTHONPATH`, asserting `ets2_realism.__file__` is inside `isolated_site`) exercising:
    1. `ets2-realism --version` (`1.1.0`)
    2. `ets2-realism registry validate --json`
    3. `ets2-realism package build --edition summer --out-dir <tmp>/out`
    4. `ets2-realism validate local <tmp>/out/local/ETS2_Country_Realism_Core_Summer.zip`
    5. `ets2-realism package promods --edition summer --promods-eu <synthetic_eu_def> --out-dir <tmp>/pm_out`
    6. `ets2-realism compose-local --season summer --modlist <synthetic_modlist> --mod-dir <tmp>/empty_mod --dry-run --json`

### 3. Cross-Platform Steam & ETS2 Discovery (`PKG-03`)
- **D-07 — Centralized Cross-Platform Discovery & Complete `D:\` Removal:** Implement `resolve_game_dir(explicit=None)`, `resolve_workshop_dir(explicit=None, *, game_dir=None)`, `resolve_mod_dir(explicit=None)`, and bounded pure-Python `libraryfolders.vdf` parsing (`MAX_VDF_BYTES = 1 MiB`, UTF-8 `errors="replace"`, nested & legacy flat VDF syntax, AppID `227300` prioritized first, UNC `\\`/`//` & NUL-byte rejection per T-04-08) in `src/ets2_realism/paths.py`:
  - Re-export `resolve_game_dir` from `baseline/extractor.py` & `baseline/__init__.py`, `resolve_mod_dir` from `merge/promods_discovery.py` & `merge/__init__.py`, and `resolve_workshop_dir` from `merge/load_order.py` & `merge/__init__.py`.
  - **Remove `DEFAULT_ETS2_GAME_DIR` completely** from `baseline/extractor.py` and `baseline/__init__.py`, and remove `_DEFAULT_WINDOWS_DATA_MOD_DIR` (`D:\ETS2Data\...`) and hardcoded `D:\SteamLibrary\...` paths from `merge/promods_discovery.py` and `merge/load_order.py`.
  - Keep `resolve_mod_dir()` strictly OS-standard + Proton (Windows `SHGetKnownFolderPath(FOLDERID_Documents)` via `ctypes` with `CoTaskMemFree` cleanup falling back to `Path.home() / "Documents"`; macOS `~/Library/Application Support`; Linux `$XDG_DATA_HOME` / `~/.local/share` -> Proton `compatdata/227300/pfx/drive_c/users/steamuser/Documents/Euro Truck Simulator 2/mod`) — do **not** parse Steam user `localconfig.vdf` for `-homedir`.
  - Guard all Windows-only imports/calls (`winreg`, `ctypes.windll`) strictly inside `if sys.platform == "win32":` so `basedpyright --strict` stays green on both Windows and Linux CI.
  - Surface an actionable hint mentioning `ETS2_MOD_DIR` / `--mod-dir` (and `ETS2_GAME_DIR` / `--game-dir`) when a discovered default directory does not exist (helping `-homedir` users like `D:\ETS2Data`).
- **D-08 — Zero Hardcoded `D:\` Paths in `tests/` (`@pytest.mark.local_promods` Hygiene):** Replace `_LOCAL_ETS2_DATA_DIR = Path(r"D:\ETS2Data\Euro Truck Simulator 2")` in `tests/test_compose_local.py` with `resolve_mod_dir().parent` (respecting `ETS2_MOD_DIR`), skipping cleanly via `pytest.skip(...)` when local `game.log.txt` or ProMods archives are absent. Update `tests/test_baseline_extractor.py` from `DEFAULT_ETS2_GAME_DIR` to test `resolve_game_dir()` precedence and add comprehensive mocked cross-platform tests in `tests/test_paths_discovery.py` (Windows `winreg` + `SHGetKnownFolderPath`, Linux XDG/Flatpak/Snap/Proton, macOS, nested + legacy `libraryfolders.vdf`, UNC/NUL rejection, 1 MiB VDF cap).

### 4. Dynamic `default_anchor_year()` & `--anchor-year` Semantics (`PKG-04`)
- **D-09 — Remove `DEFAULT_ANCHOR_YEAR` & Enforce Validated `1970..2100` Bounds:**
  - Remove `DEFAULT_ANCHOR_YEAR = 2026` completely from `registry/timezone.py` and `registry/__init__.py`.
  - Add `MIN_ANCHOR_YEAR: Final[int] = 1970`, `MAX_ANCHOR_YEAR: Final[int] = 2100`, `default_anchor_year(ref_date: date | None = None) -> int` (returning `ref_date.year` if given else `datetime.now(UTC).date().year`), and validate `MIN_ANCHOR_YEAR <= resolved_year <= MAX_ANCHOR_YEAR` (raising `ValueError` outside bounds) inside `resolve_season_anchor_date()`.
  - Propagate `anchor_year: int | None = None` across `registry/timezone.py`, `registry/snapshot.py` (`build_realism_snapshot`, `load_or_build_snapshot`), `package/builder.py` (`build_core_edition`, `build_core_editions`), `merge/promods_builder.py` (`build_promods_edition`, `build_promods_editions`), `merge/compose.py` (`compose_local`), and `cli.py` (`registry snapshot`, `package build`, `package promods`, `compose-local`).
  - Keep existing `--date` overriding `--anchor-year` precedence on `registry snapshot` and `package build`.
  - Pin explicit `anchor_year=2026` in existing `tests/test_registry_snapshot.py` assertions that check literal `"2026-07-15"` / `"2026-01-15"` dates (preventing 2027-01-01 rollover breakage), and add tests for dynamic omitted `anchor_year` + out-of-range rejection.
- **D-10 — Strict Mutual Exclusion Between `--snapshot` and `--anchor-year`:** Add optional `--anchor-year` (`type=int, default=None`) to `ets2-realism package promods` and `ets2-realism compose-local`. If a user passes **both** `--snapshot` and `--anchor-year` (CLI or library call where both `snapshot_path is not None` and `anchor_year is not None`), fail fast with a clear `ValueError` / CLI exit code `1` explaining that `--anchor-year` cannot be combined with `--snapshot` because a snapshot already bakes its seasonal `anchor_date` and DST offsets.

### Agent's Discretion
- Exact helper function names for internal platform/VDF helpers in `src/ets2_realism/paths.py` (`_discover_steam_roots`, `_parse_library_folders_vdf`, `_windows_documents_dir`, etc.) and clean test monkeypatch hooks for cross-platform unit tests.
- Exact wording of CLI `--help` descriptions for `default=None` flags (documenting bundled default resolution and `ETS2_*_DIR` overrides) and actionable missing-directory hints.
- Exact organization of `tests/test_paths_discovery.py` and `tests/test_wheel_packaging.py` test cases and parametrized matrices.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or executing Phase 7:**

### Project & Milestone Specs
- `.planning/PROJECT.md` — Core value, v1.1 standalone distribution goals, zero-GPL and clean-room invariants.
- `.planning/REQUIREMENTS.md` — Requirements `PKG-01`, `PKG-02`, `PKG-03`, `PKG-04` and Out-of-Scope boundaries.
- `.planning/ROADMAP.md` — Phase 7 goal, 4 success criteria, research skip note, and handoff boundaries to Phases 8–10.
- `.planning/STATE.md` — Locked v1.0 and v1.1 architectural decisions.

### v1.1 Research Blueprints
- `.planning/research/v1.1-SUMMARY.md` — Section `2.1` (Standalone Wheel Packaging, Platform Discovery & Dynamic `anchor_year`) and Section `4` (Cross-Cutting Pitfalls & Constraints).
- `.planning/research/v1.1-PACKAGING-CONCURRENCY.md` — Sections `1.1`–`1.7` (240-file asset footprint audit, Hatchling `_ets2_realism_data` vs editable shadowing trap, `pyproject.toml` config, `paths.py` API sketch, `parents[3]` & CWD coupling table, version single-sourcing, offline wheel smoke strategy) and Sections `2.1`–`2.2` (cross-platform Steam/ETS2 discovery precedence matrix, bounded UNC-rejecting `libraryfolders.vdf` parser, `default_anchor_year()` propagation & 2027 rollover audit).

### Existing Source & Test Files
- `pyproject.toml`, `uv.lock`, `src/ets2_realism/__init__.py`
- `src/ets2_realism/normalize/currencies.py` (import-time `parents[3]` data loading)
- `src/ets2_realism/baseline/extractor.py`, `src/ets2_realism/baseline/__init__.py` (`DEFAULT_ETS2_GAME_DIR`, `resolve_game_dir`, `parents[3]` raw-cache guard)
- `src/ets2_realism/merge/promods_discovery.py`, `src/ets2_realism/merge/load_order.py`, `src/ets2_realism/merge/__init__.py` (`resolve_mod_dir`, `resolve_workshop_dir`, `baseline_dir` defaults)
- `src/ets2_realism/merge/promods_builder.py`, `src/ets2_realism/merge/compose.py`, `src/ets2_realism/merge/aliases.py` (`_candidate_repo_roots()`, read-only path defaults, `anchor_year`)
- `src/ets2_realism/registry/timezone.py`, `src/ets2_realism/registry/snapshot.py`, `src/ets2_realism/registry/__init__.py` (`DEFAULT_ANCHOR_YEAR`, `resolve_season_anchor_date`, `load_or_build_snapshot`)
- `src/ets2_realism/package/builder.py`, `src/ets2_realism/publish/release.py`, `src/ets2_realism/audit/osm_speeds.py`, `src/ets2_realism/fetch/pipeline.py`, `src/ets2_realism/validate/workshop.py`
- `src/ets2_realism/cli.py` (all CLI path defaults, `package promods` & `compose-local` `--anchor-year`, `validate` CLI `--baseline-dir` resolution)
- `tests/test_cli_scaffold.py`, `tests/test_baseline_extractor.py`, `tests/test_merge_load_order.py`, `tests/test_promods_discovery.py`, `tests/test_compose_local.py`, `tests/test_promods_builder.py`, `tests/test_registry_timezone.py`, `tests/test_registry_snapshot.py`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/ets2_realism/publish/release.py:136-143` — Already implements `anchor_year: int | None = None` defaulting to `effective_build_date.year`, matching the target pattern for all other callers.
- `src/ets2_realism/merge/load_order.py:417-420` — Existing UNC (`\\`, `//`) and NUL-byte rejection pattern for security boundary T-04-08, mirrored in `paths.py`'s `libraryfolders.vdf` parser.
- `src/ets2_realism/merge/promods_builder.py:82-115` — Existing `assert_out_dir_not_tracked()` guard; only `_candidate_repo_roots()` needs `package_root` gated by `_is_repo_root(package_root)` so `.venv/Lib/` is not treated as a tracked repo root in wheel installs.
- `tests/test_cli_scaffold.py:225-336` — Existing AST import scanner (`_scan_forbidden_imports`) reusable for enforcing `paths.py` as a stdlib-only leaf module.

### Established Patterns
- Frozen Pydantic v2 models (`ConfigDict(strict=True, frozen=True, extra="forbid")`), strict `basedpyright` (`typeCheckingMode = "strict"`, `pythonVersion = "3.12"`), `ruff` (`E`, `F`, `I`, `UP`, `B`, `SIM`, `RUF`), 100% offline `pytest`.
- Re-exporting moved/consolidated helpers from their original subpackage modules (`baseline/extractor.py`, `merge/promods_discovery.py`, `merge/load_order.py`, and their `__init__.py`) to preserve backwards compatibility with existing imports and monkeypatch seams.

### Integration Points
- Phase 9 (`ARCH-02`) will split `cli.py` into `src/ets2_realism/cli/`; finalizing all `default=None` bundled-path resolution and `--anchor-year` CLI flags in Phase 7 ensures `cli/` splits cleanly once without churn.
- Phase 10 (`CI-03`) will wire the offline `uv build --wheel --no-build-isolation --offline` + external-CWD smoke step into `.github/workflows/ci.yml` directly on top of Phase 7's packaging contract.

</code_context>

<deferred>
## Deferred Ideas

- Full `tests/test_cli_scaffold.py` modernization (dynamic layout discovery, removing exact-subpackage coupling, automated `uv.lock` GPL-free dependency gate) — kept in **Phase 9 (`ARCH-03`)**.
- Wiring the standalone wheel build & external-CWD smoke test into `.github/workflows/ci.yml` — kept in **Phase 10 (`CI-03`)**.
- Updating `README.md`, `CONTRIBUTING.md`, and `docs/*.md` for `uv tool install`/`pip install` and `--anchor-year` — kept in **Phase 10 (`CI-04`)**.
- Auto-discovering custom Steam `-homedir` launch flags from Steam `userdata/*/config/localconfig.vdf` — intentionally excluded to avoid reading user Steam account config files (`ETS2_MOD_DIR` / `--mod-dir` + actionable missing-dir hints handle custom `-homedir` cleanly).

</deferred>

---
*Phase: 07-standalone-wheel-packaging-platform-discovery-dynamic-anchor-year*
*Context gathered: 2026-12-01*
