<!-- generated-by: gsd-doc-writer -->

# Architecture

## System Overview

**ETS2 Country Realism** (`ets2-country-realism`, version `2.1.0`) is a clean-room Python 3.12+ data pipeline, mod compiler, offline validator, and local map-combo composer for **Euro Truck Simulator 2 (`1.62+`)**. Packaged as a standalone wheel with bundled clean-room assets in the Hatchling sibling package `_ets2_realism_data` and cross-platform ETS2/Steam discovery in `paths.py`, it ingests clean-room SCS baseline snapshots (`data/baselines/ets2_1.62_def/`), statutory national traffic laws (`data/laws/countries/`), and multi-tier live FX and fuel price feeds (`state/prices.lock.json`) to deterministically emit three families of conflict-free ETS2 packages from any working directory: Steam Workshop & local ZIP **Core Editions** (`Summer` and `Winter`), locally built **ProMods Companion Editions**, and offline **Local Map-Combo Patches** (`zz_ETS2_Realism_ComboPatch_{Summer|Winter}.scs`). The codebase follows a strictly layered, acyclic package architecture with dynamic AST-enforced isolation walls separating offline compilation/validation from online HTTP collectors, the top-of-DAG modular CLI (`cli/`), and quarantined license-audit tooling (`audit/`).

## Component Diagram & Layered Dependency DAG

The package is organized into **12** subpackages (`cli/` + 11 domain subpackages) plus the stdlib-only leaf module `src/ets2_realism/paths.py`. Every internal dependency flows strictly downward with zero cycles, and read-only clean-room assets resolve from the Hatchling sibling `_ets2_realism_data` package when installed from a wheel.

```mermaid
graph TD
    cli["Modular CLI Package (cli/ — __init__, _common, 9 *_cmd)"]
    cliAudit["Quarantined Audit CLI (cli/audit_cmd.py — SOLE audit/ importer)"]
    orch["Orchestrators (merge/, publish/)"]
    pkg["Packager (package/)"]
    val["Single-Pass Validator (validate/)"]
    fetch["Concurrent Collectors (fetch/)"]
    audit["Quarantined Audit (audit/)"]
    reg["Registry & Snapshots (registry/)"]
    norm["Offline Normalizer (normalize/)"]
    base["Baseline Extractor, Diff & Refresh (baseline/)"]
    core["Foundation (vfs/, sii/)"]
    paths["Stdlib Leaf (paths.py -> _ets2_realism_data)"]

    cli --> orch
    cli --> pkg
    cli --> val
    cli --> fetch
    cli --> cliAudit
    cliAudit --> audit
    orch --> pkg
    orch --> val
    orch --> reg
    pkg --> reg
    pkg --> norm
    pkg --> core
    val --> base
    val --> core
    fetch --> norm
    fetch --> base
    audit --> fetch
    audit --> reg
    audit --> core
    reg --> norm
    reg --> base
    norm --> base
    base --> core
    orch --> paths
    pkg --> paths
    reg --> paths
    base --> paths
    cli --> paths
```

### Enforced AST DAG, Quarantine & Supply-Chain Walls

`tests/test_cli_scaffold.py` enforces compile-time architecture and licensing invariants on every CI run:

- **`test_phase5_ast_dag_isolation_walls`:** Dynamically discovers every subpackage under `src/ets2_realism/` (`discovered_subpkgs`), parses every `.py` file via Python's `ast` module, and enforces 5 classes of import walls.
- **`test_paths_module_is_stdlib_only_leaf`:** Enforces zero third-party and zero relative/internal imports in `src/ets2_realism/paths.py` (`sys.stdlib_module_names | {"__future__"}` only).
- **`test_zero_gpl_dependencies_in_lockfile_and_metadata`:** Audits every locked package in `uv.lock` across all 3 distribution metadata headers (`License-Expression`, `License`, and `Classifier`) to reject GPL/LGPL/AGPL copyleft dependencies automatically.

| Subpackage / Module | Forbidden Third-Party Roots | Forbidden `ets2_realism.*` Imports | Architectural Purpose |
| :--- | :--- | :--- | :--- |
| `paths.py` | **All non-stdlib** | **All internal / relative** | Stdlib-only leaf for `_ets2_realism_data` asset resolution and cross-platform Steam/ETS2 discovery. |
| `vfs/`, `sii/` | *(none; leaf layers)* | `audit`, `cli` | Pure binary/text archive and span-preserving SII/SUI primitives. |
| `baseline/` | `httpx`, `openpyxl` | `normalize`, `registry`, `fetch`, `package`, `validate`, `merge`, `publish`, `audit`, `cli` | Clean-room extraction (`extractor.py`), 6-domain patch drift detection (`diff.py`), and atomic baseline refresh (`refresh.py`) via `vfs/` + `sii/`. |
| `fetch/` | *(none; online network boundary)* | `audit`, `cli` | Concurrent multi-tier FX & fuel HTTP ingestion; isolated from `audit/`. |
| `normalize/` | `httpx`, `openpyxl` | `fetch`, `registry`, `package`, `validate`, `merge`, `publish`, `audit`, `cli` | Pure deterministic FX, fuel bounds, lockfile, and totem formatting math. |
| `registry/` | `httpx`, `openpyxl` | `fetch`, `package`, `validate`, `merge`, `publish`, `audit`, `cli` | Offline canonical law loading, dynamic seasonal DST math, and `RealismSnapshot` v1. |
| `package/` | `httpx`, `openpyxl` | `fetch`, `merge`, `validate`, `publish`, `audit`, `cli` | Deterministic Workshop/ZIP synthesis without network or validator coupling. |
| `validate/` | `httpx`, `openpyxl` | `package`, `merge`, `normalize`, `fetch`, `publish`, `audit`, `cli` | Independent single-pass auditor — never shares synthesis code with `package/` or `merge/`. |
| `merge/` | `httpx`, `openpyxl` | `fetch`, `publish`, `audit`, `cli` | 100% offline ProMods companion builder and 5-stage local map-combo composer. |
| `publish/` | `httpx`, `openpyxl` | `fetch`, `merge`, `audit`, `cli` | Offline diff-gated release orchestration, canonical hashing, Core-vs-Extended anomaly gating, sanitized SteamCMD (`totp`/`config_vdf`/`cached_login`), selective ledger finalization, `publish/local_sync.py`, pure stdlib `publish/smoke_probe.py` (`urllib.request` + `ssl`, zero `httpx`, preserving `publish/ -/-> {httpx, fetch}`), `publish/promods_sync.py` (gitignored `state/promods_published.local.json`, CLI-injected `ProModsBuildCallback` preserving `publish/ -/-> merge/`, 4-edition `publish local-sync`), and `publish/workflow_summary.py`. |
| `audit/` | `openpyxl` | `package`, `merge`, `publish`, `validate`, `cli` | Quarantined read-only OSM speed-drift advisory, taint scanner, and `audit/workflow_summary.py`; zero `publish/` imports; cannot feed generators. |
| **Top-of-DAG `cli/` wall** | — | **`cli` (from every domain subpkg & `__init__.py`)** | No domain subpackage (including `audit/`) nor `ets2_realism/__init__.py` may ever import `ets2_realism.cli`. |
| **Universal & intra-`cli/` `audit/` quarantine** | — | **`audit` (everywhere except `cli/audit_cmd.py`)** | `src/ets2_realism/cli/audit_cmd.py` is the **sole** module outside `src/ets2_realism/audit/` permitted to import `ets2_realism.audit`. |

## Data Flow

### 1. Weekly Price Collection & Core Release Pipeline

1. **Concurrent Online Collection (`ets2-realism fetch`):** `fetch/pipeline.py` runs a 6-stage pipeline using a bounded two-stage `ThreadPoolExecutor` (`--max-workers` `1..16`, default `8`; `1` bypasses thread pools and runs inline) over a single shared `httpx.Client` wrapped in `_HostLimitedTransport(max_per_host=2)` to query four FX providers (`fetch/fx.py`) and three fuel tiers (`ec_bulletin.py`, `national.py`, `global_tier1.py`, `tier2_portals.py` with 5 active portals, plus `data/curated/tier3_fuel_baselines.json`).
2. **Offline Normalization (`normalize/`):** `normalize/fx.py` cross-validates FX rates against per-currency sanity envelopes (including `excluded_providers` dual-regime handling for `SYP`/`KPW` and updated `IRR`/`VES` bands) and divergence limits; `normalize/fuel.py` applies EUR/L bounds (`0.01`–`5.00`), 3-decimal `ROUND_HALF_UP` rounding, the `±25%` week-over-week circuit breaker, and secondary grade spreads; `normalize/lockfile.py` evaluates 5-tier staleness and atomically updates `state/prices.lock.json`.
3. **Seasonal Snapshot & Packaging (`publish/release.py` -> `registry/`, `package/`):** For both `summer` and `winter`, `build_realism_snapshot()` resolves all 225 territories into a frozen `RealismSnapshot` (`schema_version=1`) using dynamic `default_anchor_year()`, and `build_core_edition()` synthesizes the 36 Vanilla+DLC country files, speed limits, 460 Zero-DDS fuel sign boards, and 43 locale modules into unpacked Workshop trees (`dist/workshop/{summer|winter}/`) and byte-deterministic local ZIPs (`dist/local/`).
4. **Independent Validation, Anomaly Gating, Post-Upload Smoke Probing, Opt-In Phase B Publishing & Workflow Summaries (`validate/`, `publish/{gate,steamcmd,smoke_probe,ledger,local_sync,promods_sync,workflow_summary}.py`):** `validate_workshop_package()` and `validate_local_zip()` audit every artifact in a single lex pass against SCS Workshop rules and `ETS2R-INV-*` invariants. `evaluate_publish_anomaly_gate()` evaluates Core-36 feed/price anomalies (overridable via `--allow-core-anomalies`) separately from unconditionally blocking Offline SCS Validator and license-taint findings. `compute_workshop_canonical_sha256()` hashes normalized payloads against `state/published.json`, while `.github/workflows/phase-a-release.yml` orchestrates a secret-isolated 4-job opt-in Phase A→B pipeline (`build-and-validate` → `publish-workshop-summer` → `publish-workshop-winter` → `finalize-release`) invoking `ets2-realism publish format-summary` (`publish/workflow_summary.py`) with zero inline Python and warn-only read-only post-upload verification via pure stdlib `publish/smoke_probe.py`. For zero-cloud-secret local Friday uploads, `publish/local_sync.py` (`ets2-realism publish local-sync`) downloads or reads `phase-a-release-bundle`, validates/gates locally, uploads Core editions sequentially via passwordless native `cached_login`, selectively updates `state/published.json`, and optionally orchestrates 4-edition ProMods Companion uploads via `publish/promods_sync.py` (using a CLI-injected `ProModsBuildCallback` and gitignored `state/promods_published.local.json`).

### 2. Offline ProMods Companion & Local Map-Combo Composition

1. **Pre-VFS Context & Load-Order Mounting (`merge/compose.py`, `merge/load_order.py`, `merge/promods_discovery.py`):** `_prepare_compose_context()` validates flags (`--snapshot` vs `--anchor-year` mutual exclusion, tracked-repo output guards), resolves bundled clean-room inputs via `paths.py`, reads active mods from `game.log.txt`, plaintext `profile.sii` (rejecting encrypted `ScsC` profiles), or an explicit modlist, automatically excludes prior managed packages via `# ets2-realism:managed-package`, and mounts `BaselineVirtualArchive` + mod archives into a priority-ordered `VfsStack`.
2. **Active Country Graph Scan & Protected Abort Check (`merge/scanner.py`, `merge/compose.py`):** Walks all winning `def/country*.sii` `@include` graphs while honoring empty `SiiNunit {}` suppression stubs and detecting active ProMods fuel modules (`local_module.{pm_fuel,pm_me_fuel,pm_tgs_fuel}.sii`). `_build_protected_abort_report()` short-circuits cleanly under `--strict-protected` if any protected archive remains unsubstituted.
3. **Alias Resolution & Surgical Patching (`merge/aliases.py`, `merge/policy.py`, `merge/compose.py`):** `_patch_scanned_countries()` resolves map-mod country slugs via `data/mappings/country_aliases.json` (`119` aliases) and optional user overrides against a verified `RealismSnapshot` v1, applying `FieldOwnershipPolicy` via span-preserving batched `SiiDocument.apply_edits()` mutations that preserve map identity, geometry, rail classes, and non-managed attributes.
4. **Totem Compilation, Staging & Validation (`merge/compose.py`, `package/totems.py`, `merge/promods_fuel.py`, `merge/hardcoded_totems.py`):** `_compile_combo_totems()` emits Zero-DDS boards/locales, dynamic ProMods fuel localization modules across all 43 active locales, and optional `--patch-hardcoded-totems`. `_stage_validate_and_emit_combo_scs()` stages the payload, self-validates it via `validate_local_zip()`, and atomically writes the deterministic `.zip`/`.scs` archive.

### 3. Quarantined Internal Audit Pipeline

1. **Speed-Limit Drift Advisory (`ets2-realism audit osm-speeds`):** `audit/osm_speeds.py` compares `data/laws/countries/` against `westnordost/osm-legal-default-speeds` (plus opt-in Overpass/Taginfo spot checks for up to 10 ISO-2 codes), filters documented statutory exceptions through `data/laws/speed_audit_allowlist.json`, and emits read-only Markdown/JSON reports with zero Git mutations. **Quarantined ODbL / CC BY-SA OSM audit data is strictly advisory and is never an input to mod builds.**
2. **Audit Workflow Summary Formatting (`ets2-realism audit format-summary`):** `audit/workflow_summary.py` (completely isolated from `publish/`) renders sanitized GitHub Actions step summaries (`--top-n >= 0`, default `30`), `GITHUB_OUTPUT` drift counters with newline-injection guards, and `58,000`-character line-boundary-truncated rolling issue bodies (`truncate_markdown_for_github_issue()`).
3. **Clean-Room Taint Audit (`ets2-realism audit taint`):** `audit/taint.py` scans `data/laws/`, `data/mappings/`, `data/curated/`, `state/prices.lock.json`, changelogs, snapshots, and `.scs`/`.zip`/Workshop packages for forbidden license/source markers.

## Core Subsystems

### Standalone Wheel Packaging, Leaf `paths.py` & Modular `cli/` (`paths.py`, `_ets2_realism_data`, `cli/`)

- **Hatchling Sibling Data Package (`_ets2_realism_data`):** `pyproject.toml` maps read-only clean-room assets (`data/laws`, `data/mappings`, `data/curated`, `data/baselines/ets2_1.62_def`, `assets/icons`, `state/prices.lock.json`) into the top-level sibling `_ets2_realism_data` package via `[tool.hatch.build.targets.wheel.force-include]`. Keeping bundled data in a sibling package instead of inside `src/ets2_realism/` prevents Hatchling editable-install shadowing while allowing standalone wheel installs (`uv tool install`, `pip install`, local `.whl`) to execute from any working directory.
- **Stdlib-Only Leaf (`src/ets2_realism/paths.py`):** Imports exclusively from Python's standard library (zero internal or third-party imports) so every layer can call it without risking circular dependencies:
  - `resolve_bundled_path(rel_posix, explicit=...)` enforces strict precedence: **`explicit CLI flag > active repo checkout > _ets2_realism_data wheel resources`** (with containment checks and `atexit`-cleaned materialization for zipped loaders), while write targets (`--out-dir`, `--out`, `--lock-path`, `--state`) stay strictly CWD-relative.
  - `resolve_game_dir()`, `resolve_workshop_dir()`, and `resolve_mod_dir()` enforce **`explicit > ETS2_{GAME,WORKSHOP,MOD}_DIR env > cross-platform auto-discovery > canonical platform default`**, supporting Windows `winreg` Steam lookup + `SHGetKnownFolderPath(FOLDERID_Documents)` (via `ctypes`) + bounded `1 MiB` pure-Python `libraryfolders.vdf` parsing that rejects UNC network paths (`\\server\share`, preventing SMB/NTLMv2 leaks) and prioritizes AppID `227300`, Linux `$XDG_DATA_HOME` / native / Flatpak / Snap / Proton compatdata, and macOS `~/Library/Application Support`.
- **Modular CLI Package (`src/ets2_realism/cli/`):** Replaces the legacy monolithic entrypoint with 12 focused modules: `__init__.py` (`build_parser`, `main`, single-sourced `2.1.0` version), `__main__.py` (`python -m ets2_realism.cli`), `_common.py` (shared flag helpers, `_write_bytes_atomic()`, and `_emit_text_output()` supporting stdout, atomic overwrite, and inode-preserving UTF-8 LF append), and 9 domain registrars (`vfs_cmd.py`, `baseline_cmd.py`, `registry_cmd.py`, `package_cmd.py`, `validate_cmd.py`, `publish_cmd.py`, `fetch_cmd.py`, `compose_cmd.py`, and quarantined `audit_cmd.py`).

### Clean-Room VFS & Structural SII/SUI Engine (`vfs/`, `sii/`)

- **Bounded Stream Reads (`vfs/types.py`, 6 call sites):** `read_stream_bounded()` reads streams in `64 KiB` chunks capped at a strict byte ceiling (`MAX_ENTRY_DECOMPRESSED_BYTES = 128 MiB`, `MAX_ZIP_ENTRY_BYTES = 128 MiB`, `MAX_V2_TABLE_BYTES = 64 MiB`, `MAX_SNAPSHOT_BYTES = 64 MiB`), eliminating Windows `128 MiB` single-buffer `read(max_bytes + 1)` virtual-memory allocation overhead across VFS archives, snapshots, and validators.
- **Archive Readers & Lazy Overlay (`src/ets2_realism/vfs/`):** Read-only implementations for **HashFS v1 & v2** (`HashFsV1Archive`, `HashFsV2Archive` with `SCS#` magic and pure-Python CityHash64 in `cityhash.py`), **ZIP / `.scs`** (`ZipArchive`, recording `ArchiveDiagnostic("duplicate_entry")` on duplicate central-directory names, which the validator maps directly to SCS error `"00003"`), and **unpacked directories** (`DirectoryArchive`). `VfsStack` (`vfs/stack.py`) supports optional `index_prefixes` filtering with lazy `_IndexSlot` / `_resolved_cache` resolution, normalizes `base/` mount prefixes (`classify_mount_path`), scopes `dlc_<id>/` overlays, rejects NUL bytes and `..` traversal (`normalize_vfs_path`), and detects empty `SiiNunit {}` suppression stubs (`is_empty_sii_stub`).
- **Safe Protection Detection (Zero Cracking/Decryption):** `open_archive()` detects `AEM!` headers, unknown/corrupt magic bytes, and unsupported HashFS versions, returning a `ProtectedArchiveStub` with structured `ArchiveDiagnostic` entries. `detect_3nk()` flags `3nK\x01` obfuscated payloads, and `ZipArchive` detects password-encrypted ZIP members (`flag_bits & 0x41`) from the central directory without attempting decryption, raising `ProtectedPayloadError` on payload read.
- **Structural SII/SUI Engine & Consolidated Formatting (`src/ets2_realism/sii/`):** `lexer.py` and `document.py` (`SiiDocument`) index exact byte/character spans with `SiiDocument.apply_edits()` supporting batched surgical edits (`<= 2` lex scans per file in `sii/speed_limits.py`) while preserving surrounding comments, formatting, `regions[]`/`region_areas[]`, and unknown attributes verbatim. `SiiDocument` exposes `input_diagnostics` and `all_diagnostics` alongside `_validate_scan_hygiene()` for single-pass hygiene auditing. `src/ets2_realism/sii/format.py` consolidates canonical SII scalar/string formatting shared by `country.py`, `speed_limits.py`, `sign_board.py`, and `localization.py`. `hygiene.py` enforces strict UTF-8 without BOM, LF line endings (`normalize_sii_bytes`, `serialize_sii_text`), SCS `[a-z0-9_]{1,12}` unit-name segment limits, and POSIX `/` path separators.

### Canonical Realism Registry & Seasonal Snapshot Contract (`registry/`, `baseline/`)

- **Clean-Room Baselines (`data/baselines/ets2_1.62_def/`, `baseline/extractor.py`, `baseline/diff.py`, `baseline/refresh.py`):** Extracted from ETS2 `1.62.3.3` archives into deterministic JSON (`manifest.json`, `countries.json`, `speed_limits.json`, `fuel_boards.json`, `locales.json`): **36** Vanilla+DLC countries, **36** speed-limit files, **461** extracted fuel boards (`373` active `fp_*` + `88` placeholder/blank), **43** active locales, **12** `tz_*` keys, and **99** `fp_*` keys across `12,942` scanned sign boards. `baseline/diff.py` performs 6-domain ETS2 game-patch drift detection and `baseline/refresh.py` performs atomic clean-room baseline refreshes.
- **Global Statutory Registry (`data/laws/`, `data/mappings/`):** Strictly typed Pydantic v2 models (`registry/models.py`) validating **225** per-territory statutory law files (`data/laws/countries/<iso2>.json`), **225** canonical country mappings (`ets2_countries.json`, of which **36** have `vanilla_1_62: true`), **151** ISO-4217 currencies (`currencies.json`), and **119** map-mod slug aliases (`country_aliases.json`, supporting optional `iana_timezone_override`).
- **Dynamic Seasonal DST Timezone Resolver (`registry/timezone.py`):** Replaces hardcoded `2026` anchors with `default_anchor_year(ref_date=None)` (defaulting to the current UTC year, validated within `1970..2100`). Computes UTC offsets and DST state dynamically via Python stdlib `zoneinfo` + `tzdata` at 12:00 local noon on **July 15** (`SUMMER_ANCHOR_MONTH_DAY`) or **January 15** (`WINTER_ANCHOR_MONTH_DAY`). Emits ETS2 `@@tz_*@@` tokens strictly when present in ETS2's **12** supported localization keys (`tz_bst`, `tz_cdt`, `tz_cest`, `tz_eest`, `tz_eet`, `tz_gmt`, `tz_mdt`, `tz_msk`, `tz_mst`, `tz_pdt`, `tz_trt`, `tz_west`), falling back to human abbreviations (`IANA_NUMERIC_ABBR_OVERRIDES`) or `UTC±H[:MM]`.
- **Frozen `RealismSnapshot` v1 Contract (`registry/snapshot.py`):** Locked `schema_version=1` JSON contract encapsulating resolved seasonal timezones, speed limits, axle limits, daytime lights, fatigue offense flags, `imperial_units`, and fuel prices. `load_or_build_snapshot()` strictly enforces mutual exclusion between `--snapshot` and `--anchor-year` (prebuilt snapshots already embed their `anchor_date` and DST offsets). `verify_snapshot_file()` validates UTF-8 no-BOM LF hygiene, schema, optional edition match, and `SHA256SUMS.txt` via a single bounded read (`MAX_SNAPSHOT_BYTES = 64 MiB`, `MAX_CHECKSUMS_BYTES = 1 MiB`) and constant-time `hmac.compare_digest`.

### Option 4b Zero-DDS Fuel Totem Engine (`package/totems.py`, `normalize/totem_*.py`, `merge/promods_fuel.py`)

- **Zero-DDS Architecture:** Rather than baking `.dds`/`.tobj` sign textures, `compile_totem_payloads()` rewrites all **460** identifiable single-text empty-model `1.62` `def/sign/board/*.sii` boards (out of `461` extracted baseline fuel boards; `gas_empty` is intentionally skipped) to preserve all 24 rendering attributes while binding `text` to namespaced tokens matching `^fp_[a-z]{2}_[a-z0-9_]+_ets2r$`.
- **43-Locale Synchronization:** Synthesizes identical `locale/<lang>/local_module.ets2r_fuel.sii` files (`FUEL_LOCALE_UNIT_NAME = ".ets2r_fuel"`, segment `ets2r_fuel` = 10 chars `<= 12`-char SCS segment limit) across all **43** active ETS2 `1.62` locales (`fr_ca` included, deprecated `fr_qc` explicitly rejected). Display values enforce uniform dot decimal separators (rejecting `,`) and respect font superscript capabilities (`gas_segment_7_standard.font` and `gas_sign_digit.font` omit `<sup>`).
- **ProMods Fuel Modules (`merge/promods_fuel.py`):** Dynamically updates `locale/<lang>/local_module.{pm_fuel,pm_me_fuel,pm_tgs_fuel}.sii` across all **43** active locales from `RealismSnapshot` prices. Uses module-scoped prefix maps (`PM_EU_PREFIX_TO_ISO2`, `PM_ME_PREFIX_TO_ISO2`, `PM_TGS_PREFIX_TO_ISO2`) to guard collisions (e.g., `mn` maps to Montenegro `ME` in `pm_fuel` vs. Mongolia `MN` in `pm_tgs_fuel`), applies the Canary Islands IGIC tax multiplier (`cni: 0.92`), and computes 5 ProMods-only derived grades (`natural95_plus`, `diesel_colour`, `adblue`, `biogas`, `electric`).

### Merge Engine & 5-Stage `compose.py` (`merge/`)

- **5-Stage Internal Decomposition (`merge/compose.py`):** `compose_local()` orchestrates five strictly typed internal stages for maintainability and clean testability:
  1. `_prepare_compose_context()` — validates load-order inputs, `--snapshot` vs `--anchor-year` mutual exclusion, tracked-repo output guard, bundled baselines/aliases, and `RealismSnapshot`.
  2. `_build_protected_abort_report()` — produces structured fail-fast diagnostics when `--strict-protected` encounters unsubstituted protected archives.
  3. `_patch_scanned_countries()` — resolves country aliases and applies `FieldOwnershipPolicy` across all active country and `speed_limits.sii` definitions.
  4. `_compile_combo_totems()` — compiles Vanilla Zero-DDS sign boards, ProMods fuel localization modules, and opt-in `--patch-hardcoded-totems`.
  5. `_stage_validate_and_emit_combo_scs()` — stages entries, executes `validate_local_zip(..., profile="combo")`, and atomically writes `zz_ETS2_Realism_ComboPatch_{Summer|Winter}.scs`.
- **Schema-Enforced Field Ownership (`merge/policy.py`):** `FieldOwnershipPolicy` defines an immutable boundary between realism-owned and map-owned fields:
  - **Realism-owned (default `"always"`):** `fuel_price`, `lights_mandatory`, `driving_tired_offence`, and road-vehicle `speed_limits.sii` (`car`, `truck`, `bus` canonical lanes only; custom lanes and `train`/`tram` rail blocks are preserved verbatim).
  - **Axle mass limits (`"max_of_map_and_real"`):** `merge_axle_mass_limits()` takes the element-wise maximum with tail carry-forward and monotonic non-decreasing clamping so heavy-haul map mods are never downgraded or truncated.
  - **Timezones (`"patch_if_single_tz"`):** `should_patch_timezone()` patches `time_zone` / `time_zone_name` strictly on single-timezone country definitions; definitions carrying `secondary_time_zone*` fields are left untouched (`skipped_multi_tz`).
  - **Map-owned (never mutated):** `country_id`, `name`, `name_localized`, `country_code`, `iso_country_code`, `pos`, `regions[]`, `region_areas[]`, `trailer_standalone`, `leftside_traffic`, and `imperial_units`.
  - **`imperial_units` Parity Guard:** `apply_speed_limits_policy()` compares the map definition's `imperial_units` flag against `snapshot_country.imperial_units`; any mismatch skips patching `speed_limits.sii` (`skipped_imperial_mismatch`) with a warning rather than injecting km/h limits into an mph country (or vice versa).
- **Self-Exclusion & Safety Guards (`merge/load_order.py`, `merge/promods_builder.py`):** Every generated `manifest.sii` embeds `MANAGED_MANIFEST_MARKER = "# ets2-realism:managed-package"` (`kind=core|promods|combo`), enabling `compose_local()` to automatically exclude prior ETS2 Country Realism outputs from input stacks. `assert_out_dir_not_tracked()` refuses to write ProMods or combo outputs directly into tracked repository directories. Protected third-party archives are reported cleanly with `--unpacked-defs` substitution and `--strict-protected` gating.

### 3-Tier Concurrent FX & Fuel Collection Pipeline (`fetch/`, `normalize/`)

- **6-Stage Concurrent Pipeline & Per-Host Throttling (`fetch/pipeline.py`, `fetch/http.py`):** `run_price_fetch()` executes 6 structured stages using a bounded two-stage `ThreadPoolExecutor` (`--max-workers` `1..16`, default `8`; `max_workers=1` runs inline on the main thread with zero thread-pool overhead) sharing a single `httpx.Client` wrapped in `_HostLimitedTransport(max_per_host=2)` and `_SemaphoreReleasingStream` (ensuring per-host concurrency permits release cleanly even on streamed responses or exceptions). Per-request `timeout` overrides enforce tight Tier 2 portal caps (`10s` timeout / 1 retry) without mutating shared client settings.
- **Multi-Provider FX Cross-Validation (`fetch/fx.py`, `normalize/fx.py`):** Fetches EUR-base rates from **Frankfurter v2** (`frankfurter_v2`), **ECB** (`ecb_xml`), **`@fawazahmed0/currency-api`** (`fawazahmed0` with jsDelivr + Cloudflare Pages mirrors), and **CBR** (`cbr_xml` for `RUB`) across **151** currencies. Supports dual-regime `excluded_providers` FX filtering (`SYP`, `KPW`) and updated `IRR`/`VES` sanity envelopes (`ALL_CURRENCY_SANITY_BANDS`), applies symmetric cross-provider divergence thresholds (`MAJOR_DIVERGENCE_WARN_PCT = 2.0%`, `VOLATILE_DIVERGENCE_WARN_PCT = 5.0%`, `DIVERGENCE_REJECT_PCT = 10.0%`), and rounds all EUR/L prices strictly to **3 decimal places using `ROUND_HALF_UP`** (`round_eur_per_liter`).
- **3-Tier Fuel Collection (`fetch/pipeline.py`):**
  - **Tier 1 — EU & Global Open Government APIs (`ec_bulletin.py`, `national.py`, `global_tier1.py`):** EC Weekly Oil Bulletin (with the open `CC BY 4.0` D2 `fuel_prices_eu` `fp-d2-national-daily.csv.gz` dataset and `fionnhughes_ec_wob` CSV mirror fallbacks), UK DESNZ, Norway SSB (`09654`), France `data.economie.gouv.fr` OpenDataSoft v2.1 (`fr_economie_ods`), Germany Tankerkönig (optional `TANKERKOENIG_API_KEY`), Spain MITECO, Netherlands CBS StatLine (`80416NED`); Global Tier 1: US EIA v2 (optional `EIA_API_KEY`), Colombia SICOM/CREG, Chile CNE (optional `CNE_API_TOKEN`), Malaysia OpenDOSM, South Korea KNOC Opinet (optional `OPINET_API_KEY`). Standalone/opt-in national helpers (`it_mimit`, `br_anp`, `ar_energia`, `jp_meti`) remain callable directly outside the default weekly pipeline.
  - **Tier 2 — 5 Active Fault-Isolated National Portals (`tier2_portals.py`):** Strictly **5 active** guarded national portals (`is_gasvaktin`, `ch_bfs_lik` via BFS DAM `OPEN-BY` `.xlsx`, `md_anre`, `mk_erc`, `sa_aramco`) with host allowlists, `10s`/1-retry caps, 20 MiB OOXML/ZIP safety limits, and per-country failure isolation.
  - **Tier 3 — Curated Baselines (`data/curated/tier3_fuel_baselines.json`):** Refreshed **187** clean-room curated retail diesel and `petrol_95` EUR/L reference entries (CC BY 4.0, including `RU` and the 5 retired Tier 2 territories) ensuring full 225-territory coverage.
- **Circuit Breakers, Lockfile Staleness & Opt-In Live Canaries (`normalize/fuel.py`, `normalize/lockfile.py`, `tests/test_live_canaries.py`):** Enforces hard bounds (`MIN_EUR_PER_LITER = 0.01`, `MAX_EUR_PER_LITER = 5.00`), a `±25%` week-over-week jump circuit breaker (`MAX_WOW_JUMP_RATIO = 0.25`, overridable per country via `--allow-jump`), verified secondary grade spreads (`SECONDARY_GRADE_SPREADS`), atomic `state/prices.lock.json` writes, and **5-tier staleness cadences** (`TIER1_STALE_DAYS = 14`, `FALLBACK_STALE_DAYS = 30`, `TIER2_MONTHLY_STALE_DAYS = 45`, `TIER2_QUARTERLY_STALE_DAYS = 105`, `TIER3_CURATED_STALE_DAYS = 180`). Live upstream health is checked via opt-in `@pytest.mark.live_network` canaries in `tests/test_live_canaries.py` (deselected by default via `pyproject.toml` `addopts` so PR CI stays 100% offline).

### Independent Single-Pass Offline SCS Workshop Validator (`validate/`)

Isolated by AST walls from `package/`, `merge/`, `normalize/`, `fetch/`, `publish/`, and `audit/`, the validator is split cleanly across 3 modules — `_manifest.py` (manifest/version/icon/description rules), `_contents.py` (single-pass archive/tree content & SII hygiene checks), and the public facade `workshop.py` (`validate_workshop_package`, `validate_local_zip`) — alongside `invariants.py` and `models.py`. Its unified `_parse_and_record_sii_hygiene()` helper parses each `.sii`/`.sui` file once per validation pass, cutting SII lex scans by 3× (**577** scans on Workshop trees / **576** scans on local ZIPs) across `core`, `promods`, and `combo` profiles:

- **SCS Workshop Uploader Parity Codes:**
  - Errors `00001` (invalid icon dimensions `!= 276x162`, icon/description filename or extension errors, or invalid `manifest.sii`/`versions.sii` unit counts), `00002` (missing/malformed `manifest.sii` or `versions.sii`), `00003` (unsafe archive paths, backslashes, traversal, duplicate ZIP entries from `ArchiveDiagnostic("duplicate_entry")`, or forbidden file extensions), `00004` (`3nK\x01` obfuscated SII/SUI, malformed JPEG, or SII syntax/hygiene errors), `00005` (invalid/empty `mod_package` field values or disallowed categories), `00006` (archive read permission error), `00007` (unsupported binary magic such as `SCS#`/`AEM!` or non-JPEG/non-RGB/progressive JPEG icons), `00008` (corrupt/unopenable archive), `00009` (oversized text/icon/description payload `> 1 MiB` or `> 4,000,000` pixels), `00010` (`compatible_versions[]` present in Steam Workshop `manifest.sii`).
  - Warnings `WARN 00001` (`display_name` present in Steam Workshop `manifest.sii`) and `WARN 00002` (unknown/unused `mod_package` attribute).
- **13 Realism & Clean-Room Invariants (`ETS2R-INV-*`):**
  - `ETS2R-INV-COUNTRY-COUNT` (exact 36 Vanilla+DLC country set on Core profile)
  - `ETS2R-INV-IDENTITY` (country identity, coordinates, `iso_country_code` quoting, `imperial_units` fidelity)
  - `ETS2R-INV-LEFTSIDE` (`leftside_traffic` strictly preserved; `true` only for `uk` in Core)
  - `ETS2R-INV-REGIONS` (verbatim `regions[]` / `region_areas[]` preservation)
  - `ETS2R-INV-SECONDARY-TZ` (verbatim `secondary_time_zone*` preservation)
  - `ETS2R-INV-AXLE` (zero axle truncations, downgrades, or non-monotonic lists vs. baseline)
  - `ETS2R-INV-ICELAND` (Iceland 5-element 60t axle ceiling `[18000, 29000, 38000, 46000, 60000]` and 80 km/h heavy truck limit)
  - `ETS2R-INV-SPEED-BLOCKS` (`car`/`truck`/`bus` presence + verbatim `train`/`tram` rail preservation)
  - `ETS2R-INV-TZ-TOKEN` (only valid `@@tz_*@@` keys from the 12 supported baseline keys; no numeric `±HH` abbreviations)
  - `ETS2R-INV-ZERO-DDS` (forbids `.dds` and `.tobj` assets anywhere in packages)
  - `ETS2R-INV-TOTEM-BOARDS` (exact 460 single-text fuel boards bound to `@@fp_*_ets2r@@` tokens)
  - `ETS2R-INV-LOCALE-SYNC` (identical key sets across all 43 active locales, `fr_qc` absent, no comma decimals, non-`<sup>` font guards)
  - `ETS2R-INV-LICENSE-TAINT` (zero forbidden license/source markers in any package text)

### Quarantined OSM Speed-Limit Drift Audit & Clean-Room IP/Licensing Boundaries (`audit/`)

- **Dual-Licensed Clean-Room Repository (`LICENSE`):** All source code, scripts, and tests (`src/`, `scripts/`, `tests/`) are licensed under the **MIT License**; curated statutory registries, mappings, and Tier 3 baselines (`data/laws/`, `data/mappings/`, `data/curated/`) are licensed under **CC BY 4.0**. Zero proprietary SCS or ProMods `.scs`/`.sii`/`.sui` assets are committed to the repository.
- **Strict Copyleft / Restricted-Source Isolation:** Both `audit/taint.py` and `validate/invariants.py` maintain independent synchronized copies of the 8 `FORBIDDEN_LICENSE_TAINT_PATTERNS` (`CC BY-SA`, `ODbL`, `OpenStreetMap`, `osm-legal-default-speeds`, `GlobalPetrolPrices`, `CC BY-NC-ND`, `MyLPG`, `IEA`) with word-boundary and multiline/underscore matching, enforced by `tests/test_license_taint_gate.py` across all committed data, snapshots, changelogs, and built packages (`MAX_TAINT_TEXT_BYTES = 64 MiB`).
- **Read-Only Advisory Audit (`audit/osm_speeds.py`, `audit/overpass.py`, `audit/workflow_summary.py`):** Compares `data/laws/countries/` against `westnordost/osm-legal-default-speeds` (and optional Overpass/Taginfo spot checks) strictly as a read-only maintainer signal. Because `audit/` is quarantined from every build/data subpackage (and `cli/audit_cmd.py` is its sole repository importer) and never writes to Git, external `CC BY-SA`/`ODbL` sources can never contaminate CC BY 4.0 data artifacts or feed mod builds; maintainers independently verify flagged drifts against official national statutes or document intentional statutory differences in `data/laws/speed_audit_allowlist.json`.

### Quarantined Workflow Summaries & Hardened CI/CD (`.github/workflows/`, `publish/`, `audit/`, `state/`)

- **Quarantined Workflow Summary Helpers (`publish/workflow_summary.py`, `audit/workflow_summary.py`):** Two completely independent renderer modules — with zero cross-imports between `publish/` and `audit/` — back `ets2-realism publish format-summary` and `ets2-realism audit format-summary`, sharing `cli/_common.py::_emit_text_output()` (stdout, atomic overwrite via `_write_bytes_atomic()`, or inode-preserving UTF-8 LF append for `$GITHUB_STEP_SUMMARY` / `$GITHUB_OUTPUT`). Both enforce inline Markdown sanitization, single-line `GITHUB_OUTPUT` newline-injection guards, >5 `extended_fx_alerts` & `stale_tier3_curated` rollups (`publish/workflow_summary.py`), and `58,000`-character line-boundary issue truncation (`audit/workflow_summary.py` via `truncate_markdown_for_github_issue()`).
- **Universal Supply-Chain & Zero-Inline-Python Enforcement:** Every third-party `uses:` step across all four workflows (`actions/checkout`, `astral-sh/setup-uv`, `actions/upload-artifact`, `actions/download-artifact`) is pinned to an immutable 40-character lowercase hex commit SHA with `# vX` readability comments. Read-only workflows (`.github/workflows/ci.yml`, `.github/workflows/osm-speed-audit.yml`, `.github/workflows/workshop-spike.yml`) and jobs 1–3 of `.github/workflows/phase-a-release.yml` (`build-and-validate`, `publish-workshop-summer`, `publish-workshop-winter`) set `persist-credentials: false` on `actions/checkout`, while secret-free `finalize-release` retains scoped write permissions (`contents: write`, `pull-requests: write`, `issues: write`) solely for `snapshots-latest`, `release/phase-a-weekly`, and `workshop-publish-alert`. `tests/test_publish_workflow.py` enforces 40-char SHA pinning, zero `${{` interpolation in `run:` blocks, job-scoped secret isolation, and **zero inline Python** (heredocs, `python -c`, and `python -`) universally across `.github/workflows/*.y*ml`.
- **`.github/workflows/ci.yml` (`CI`):** Runs two parallel read-only jobs on `push` (`master`, `main`) and `pull_request` with `contents: read` and `persist-credentials: false`:
  1. **`quality` (Python 3.14 Primary Gate):** Runs `uv sync --locked`, `uv run ruff check`, `uv run ruff format --check`, `uv run basedpyright` (strict mode, locked to `py312`/`3.12`), the **Python 3.14 `sysmon` Combined Line+Branch Coverage Gate** (`COVERAGE_CORE=sysmon` and `uv run pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail`, with `branch = true` and hardcoded `core` omitted in `pyproject.toml`), `uv run --offline ets2-realism audit taint`, and the single-job offline wheel build (`uv build --wheel --no-build-isolation --offline --out-dir dist-wheel`) + isolated `/tmp` external-CWD 5-command wheel smoke gate (`--python 3.14`: `--version`, `registry validate --json`, `package build --edition summer --out-dir out`, `validate local ...`, and `compose-local ... --dry-run --json`) proving standalone `_ets2_realism_data` wheel execution.
  2. **`compat-py312` (Python 3.12 Compatibility Gate):** Runs un-instrumented offline pytest (`-m "not live_network and not local_ets2 and not local_promods"`, zero `--cov` / `COVERAGE_CORE`) plus the offline wheel build and isolated `/tmp` external-CWD 5-command wheel smoke gate on `--python 3.12`, guarding the locked `requires-python = ">=3.12"` floor without triggering Python 3.12 `ctrace` slowdown.
- **`.github/workflows/phase-a-release.yml` (`Phase A Weekly Release` — 4-Job Opt-In Phase A→B Pipeline):** Scheduled every Friday at `06:00 UTC` (`0 6 * * 5`) plus manual `workflow_dispatch` (`dry_run` default `true`, `target_edition` `all|summer|winter`, `force_publish_override` default `false`), top-level `contents: read`, and `concurrency: { group: phase-a-release, cancel-in-progress: false }`:
  1. **`build-and-validate`:** Read-only (`persist-credentials: false`, zero Steam secrets), normalizes `schedule` vs `workflow_dispatch` inputs, runs fast un-instrumented offline quality gates, executes `ets2-realism fetch` into `dist/prices.lock.json`, runs read-only `ets2-realism publish release` (no `--write-state`), verifies `validate workshop`, `validate local`, `audit taint`, and `registry snapshot-verify`, evaluates `publish gate` (`--allow-core-anomalies` only on `force_publish_override`), and uploads `phase-a-release-bundle` strictly under `dist/`.
  2. **`publish-workshop-summer` & `publish-workshop-winter`:** Strictly opt-in behind repository variable `vars.ENABLE_CLOUD_PHASE_B == 'true'` (dormant by default), chained sequentially (`needs: [build-and-validate, publish-workshop-summer]` with `!cancelled()` so Summer failure never skips Winter), isolated in GitHub Environments `workshop-summer` and `workshop-winter` (`persist-credentials: false`, step-scoped `STEAM_*` secrets, `vars.STEAM_AUTH_MODE`, `vars.WORKSHOP_LAYOUT`), executing `steamcmd-prep` and (when `dry_run != 'true'`) Valve native `steamcmd_linux.tar.gz` + `steamcmd-run --release-summary`, uploading sanitized receipt-only `workshop-receipt-{summer,winter}` artifacts.
  3. **`finalize-release`:** Secret-free (`contents: write`, `pull-requests: write`, `issues: write`, skipped on `dry_run == 'true'`), gathers `0`, `1`, or `2` receipts (`pattern: workshop-receipt-*`, `merge-multiple: true`), updates the rolling `snapshots-latest` GitHub Release when `publish gate` passes, guards `publish finalize-ledger --write-state` strictly on `GATE_ALLOWED == 'true'` (selecting Cloud Phase B `--receipt` reconciliation vs opt-in-off `--phase-a-handoff`), upserts the persistent `release/phase-a-weekly` PR via native `gh pr --body-file` (`publish format-summary --mode pr-body`), and manages the deduplicated `workshop-publish-alert` issue lifecycle via native `gh issue` (`publish format-summary --mode alert-issue`, capped at `58,000` chars, auto-closing on the next clean run).
- **`.github/workflows/workshop-spike.yml` (`Workshop Hidden-Item Verification Spike`):** Retained dormant (`workflow_dispatch` only, daily cron commented out, read-only permissions, zero Git writes) for isolated `workshop-sandbox` verification against a separate `visibility: 2` hidden test item.
- **Canonical SHA-256 Diff Gating & Selective Ledger Finalization (`publish/ledger.py`, `publish/local_sync.py`, `state/published.json`):** `compute_workshop_canonical_sha256()` computes a length-prefixed SHA-256 over all sorted files in `dist/workshop/{summer|winter}/` after normalizing `package_version` in `universal/manifest.sii` to `"__CANONICAL__"`. `finalize_published_ledger()` advances `state/published.json` (`schema_version: 1`) and promotes `CHANGELOG_{SUMMER|WINTER}.md` strictly for editions with confirmed `ok == True` `SteamCmdPublishReceipt`s (retaining failed editions for idempotent retry) or verified Phase A candidates under `--phase-a-handoff`. Locally, `publish/local_sync.py` (`ets2-realism publish local-sync`) and clean-room Windows launchers (`scripts/local_workshop_sync.{ps1,cmd}` reading gitignored `scripts/local_workshop_sync.local.json`) run the same validation, anomaly gate, idempotent SHA-256 skip, passwordless `cached_login` SteamCMD upload (`working_dir=steamcmd.parent`), and selective ledger promotion with opt-in allowlisted `--git-commit`/`--git-push`.
- **`.github/workflows/osm-speed-audit.yml` (`Monthly OSM Speed-Limit Drift Audit`):** Scheduled on the first Monday of each month at `07:00 UTC` (`0 7 1-7 * 1`) plus manual `workflow_dispatch` (`iso2`, `overpass`). Runs with `contents: read`, `persist-credentials: false`, and `issues: write` (zero Git writes), formats outputs via `ets2-realism audit format-summary`, uploads `osm-speed-drift-report` artifacts, upserts a rolling GitHub Issue labeled `osm-audit` when unacknowledged drifts exist (truncated cleanly at `58,000` chars on a line boundary), and automatically closes the issue when an unfiltered run clears all drifts.

## Key Abstractions

| Abstraction | Location | Role |
| :--- | :--- | :--- |
| `resolve_bundled_path` & `resolve_*_dir` | `src/ets2_realism/paths.py` | Stdlib-only leaf resolving `explicit > repo checkout > _ets2_realism_data` assets and cross-platform Steam/ETS2 paths (UNC-rejecting `libraryfolders.vdf`). |
| `build_parser` & `_emit_text_output` | `src/ets2_realism/cli/__init__.py`, `_common.py`, `audit_cmd.py` | Modular top-of-DAG CLI package (9 domain `*_cmd.py` registrars; `cli/audit_cmd.py` is the sole importer of `audit/`). |
| `VfsStack`, `open_archive` & `read_stream_bounded` | `src/ets2_realism/vfs/stack.py`, `hashfs.py`, `types.py` | Priority-ordered lazy multi-layer overlay (`index_prefixes`) and 64 KiB chunked bounded stream reader across HashFS v1/v2, ZIP, directories, and `ProtectedArchiveStub`. |
| `SiiDocument` & `sii/format.py` | `src/ets2_realism/sii/document.py`, `format.py` | Span-preserving SII/SUI model supporting batched `apply_edits()`, single-pass diagnostics, consolidated formatting, and UTF-8 no-BOM LF hygiene. |
| `RealismSnapshot` & `default_anchor_year` | `src/ets2_realism/registry/snapshot.py`, `timezone.py` | Frozen `schema_version=1` seasonal realism contract with dynamic UTC anchor year (`1970..2100`), `--snapshot` mutual exclusion, `zoneinfo` DST resolution, and `SHA256SUMS.txt` verification. |
| `compile_totem_payloads` | `src/ets2_realism/package/totems.py` | Option 4b Zero-DDS compiler generating 460 `def/sign/board/*.sii` boards and 43 synchronized `local_module.ets2r_fuel.sii` files. |
| `FieldOwnershipPolicy` & 5-stage `compose_local` | `src/ets2_realism/merge/policy.py`, `compose.py`, `promods_builder.py` | Schema-enforced merge policy and 5-stage offline local map-combo composer / ProMods companion builder. |
| `run_price_fetch` & `_HostLimitedTransport` | `src/ets2_realism/fetch/pipeline.py`, `http.py` | 6-stage concurrent HTTP orchestrator (`ThreadPoolExecutor`, `max_per_host=2`, 5 active Tier 2 portals, dual-regime FX `excluded_providers`). |
| `validate_workshop_package` / `validate_local_zip` | `src/ets2_realism/validate/workshop.py`, `_manifest.py`, `_contents.py` | 3-module single-pass Offline SCS Workshop Validator enforcing `00001`–`00010`, `WARN 00001`/`00002`, and 13 `ETS2R-INV-*` invariants. |
| `run_phase_a_release`, `run_local_workshop_sync`, `run_local_promods_sync`, `query_published_file_details` / `run_post_upload_smoke_probe` & quarantined `workflow_summary.py` | `src/ets2_realism/publish/{release,gate,steamcmd,smoke_probe,ledger,local_sync,promods_sync,workflow_summary}.py`, `audit/workflow_summary.py` | Diff-gated release orchestrator, Core-vs-Validator anomaly gate, sanitized SteamCMD (`totp`/`config_vdf`/`cached_login`), pure stdlib Steam Web API post-upload smoke probe (`publish/smoke_probe.py`), selective ledger finalizer, zero-cloud-secret 4-edition local sync (`publish/local_sync.py` + `publish/promods_sync.py` via CLI-injected `ProModsBuildCallback`), and quarantined Phase A→B / alert-issue / OSM audit workflow summary renderers. |
| Shared SHA-256-Guarded Session Fixtures | `tests/conftest.py` | Session-scoped read-only built Core edition fixtures verified by directory SHA-256 before/after test sessions for fast, tamper-safe test execution. |

## Directory Structure Rationale

```text
.
├── src/ets2_realism/         # Main Python 3.12+ package (MIT; 12 subpackages + stdlib-only leaf paths.py)
│   ├── paths.py              # Stdlib-only leaf: _ets2_realism_data asset resolution & cross-platform ETS2 discovery
│   ├── cli/                  # Modular top-of-DAG CLI (`__init__`, `__main__`, `_common`, 9 `*_cmd.py`; `audit_cmd.py` sole `audit/` importer)
│   ├── vfs/                  # Read-only HashFS v1/v2, ZIP, directory readers, 64 KiB `read_stream_bounded` & lazy `VfsStack`
│   ├── sii/                  # Span-preserving SII/SUI lexer, batched `apply_edits`, consolidated `format.py` & hygiene checker
│   ├── baseline/             # Clean-room ETS2 1.62 JSON baseline extractor (`extractor.py`), 6-domain patch drift detector (`diff.py`) & atomic refresher (`refresh.py`)
│   ├── normalize/            # Pure offline FX cross-validation (`excluded_providers`), 3-decimal fuel math, lockfile & totem formatting
│   ├── registry/             # 225-territory law loader, dynamic `default_anchor_year` DST resolver & v1 snapshot engine
│   ├── fetch/                # 6-stage concurrent HTTP collectors (`_HostLimitedTransport`), Tier 1 EU/Global APIs & 5 active Tier 2 portals
│   ├── package/              # Core Workshop/ZIP packager, Zero-DDS totem compiler & icon renderer
│   ├── validate/             # Independent 3-module single-pass Offline SCS Workshop Validator (`_manifest`, `_contents`, `workshop`) & invariants
│   ├── merge/                # Offline ProMods companion builder & 5-stage local map-combo auto-composer (`compose.py`)
│   ├── publish/              # Canonical SHA-256 diff-gating, anomaly gate, sanitized SteamCMD (`cached_login`), stdlib `smoke_probe.py`, `local_sync.py`, `promods_sync.py`, selective ledger & `workflow_summary.py`
│   └── audit/                # Quarantined read-only OSM speed-drift advisory, taint scanner & `audit/workflow_summary.py`
├── data/                     # Clean-room static registries & baselines (CC BY 4.0; wheel-bundled into `_ets2_realism_data/`)
│   ├── baselines/            # Extracted ETS2 1.62 JSON baselines (`ets2_1.62_def/`)
│   ├── curated/              # Tier 3 curated retail fuel baselines (`tier3_fuel_baselines.json`, 187 entries)
│   ├── laws/                 # 225 `<iso2>.json` statutory law files + `speed_audit_allowlist.json`
│   └── mappings/             # `ets2_countries.json`, `currencies.json`, `country_aliases.json` (119 aliases)
├── state/                    # Versioned pipeline state (`prices.lock.json` bundled read-only, `published.json`)
├── assets/icons/             # Checked-in clean-room `276x162` RGB JPEG Workshop/ProMods icons (wheel-bundled)
├── scripts/                  # Standalone helper scripts (`generate_icons.py`, `local_workshop_sync.{ps1,cmd}`)
├── tests/                    # Pytest suite (`test_*.py` modules + shared `conftest.py` SHA-256-guarded fixtures + opt-in `test_live_canaries.py`)
└── .github/workflows/        # 40-char SHA-pinned, zero-inline-Python GitHub Actions (`ci.yml`, `phase-a-release.yml`, `workshop-spike.yml`, `osm-speed-audit.yml`)
```
