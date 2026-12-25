---
last_mapped_commit: 343157db8c595a0eb34e0e7069bcd7a68e3d090a
last_mapped_at: 2026-12-25
---
<!-- refreshed: 2026-12-25 -->
# Architecture

**Analysis Date:** 2026-12-25

## System Overview

```text
┌──────────────────────────────────────────────────────────────────────────┐
│                     Top-of-DAG CLI & Automation Layer                     │
│  `src/ets2_realism/cli/__init__.py` (`ets2-realism` / `python -m ...`)   │
│  `scripts/local_workshop_sync.{ps1,cmd}` (Windows local sync launchers)  │
│  `.github/workflows/{ci,phase-a-release,workshop-spike,osm-speed-audit}` │
├────────────────────┬──────────────────────┬──────────────────────────────┤
│   8 Domain CLIs    │  Quarantined Audit   │     Offline / Online         │
│  `cli/*_cmd.py`    │  `cli/audit_cmd.py`  │     Orchestrators            │
│  (except audit)    │  (SOLE audit import) │ `publish/`, `merge/`,        │
│                    │                      │ `fetch/`                     │
└─────────┬──────────┴──────────┬───────────┴──────────────┬───────────────┘
          │                     │                          │
          ▼                     ▼                          ▼
┌───────────────────┐  ┌────────────────────┐  ┌───────────────────────────┐
│  Core Packager &  │  │ Quarantined Audit  │  │ Single-Pass Independent   │
│  Zero-DDS Totems  │  │ `audit/` (advisory │  │ Offline SCS Validator     │
│  `package/`       │  │ OSM + coach +taint)│  │ `validate/`               │
└─────────┬─────────┘  └────────┬───────────┘  └────────────┬──────────────┘
          │                     │                           │
          ▼                     ▼                           │
┌───────────────────────────────────────────┐               │
│     Registry, Snapshots & Normalizer      │               │
│  `registry/` (225 laws, DST, v1 snapshot) │               │
│  `normalize/` (FX, fuel bounds, lockfile) │               │
└─────────────────────┬─────────────────────┘               │
                      │                                     │
                      ▼                                     ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                  Clean-Room Foundation & Baseline Layer                   │
│  `baseline/` (ETS2 1.62+ extraction, 6-domain `diff`, atomic `refresh`)  │
│  `vfs/` (HashFS v1/v2, ZIP, Directory, lazy `VfsStack`)                  │
│  `sii/` (Span-preserving `SiiDocument`, lexer, `format.py`, hygiene)     │
│  `paths.py` (Stdlib-only leaf: `_ets2_realism_data` + Steam discovery)   │
└──────────────────────────────────────────────────────────────────────────┘
                      │
                      ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                      Stores, Inputs & Artifacts                           │
│  Read-only clean-room assets: `data/`, `assets/icons/`,                  │
│    `_ets2_realism_data/` (wheel sibling)                                 │
│  Versioned state: `state/prices.lock.json`, `state/published.json`       │
│  Generated outputs: `dist/workshop/`, `dist/local/`, `dist/snapshots/`,  │
│    `dist/receipts/`, ProMods companions & `zz_ETS2_Realism_ComboPatch_*` │
└──────────────────────────────────────────────────────────────────────────┘
```

## Component Responsibilities

| Component | Responsibility | File |
| :--- | :--- | :--- |
| Stdlib Asset & Steam Leaf | Resolves bundled clean-room assets (`explicit > repo > _ets2_realism_data`) and cross-platform Steam/ETS2 directories with UNC-safe `libraryfolders.vdf` parsing. | `src/ets2_realism/paths.py` |
| Virtual Filesystem (VFS) | Read-only HashFS v1/v2 (`SCS#` + CityHash64), ZIP/SCS, directory, and protected-archive readers; lazy prefix-filtered `VfsStack` overlay and 64 KiB `read_stream_bounded()`. | `src/ets2_realism/vfs/stack.py` |
| Structural SII/SUI Engine | Span-preserving lexer/document model (`SiiDocument`) with batched `apply_edits()`, consolidated canonical formatting (`format.py`), and UTF-8 no-BOM LF hygiene enforcement. | `src/ets2_realism/sii/document.py` |
| Baseline Extractor, Diff & Refresh | Extracts clean-room ETS2 1.62+ JSON baselines (including stripped-root HashFS v2 `dlc_*.scs` probing), runs 6-domain semantic drift diffing (`diff.py`), and executes Windows-safe sibling-staged atomic baseline refreshes (`refresh.py`). | `src/ets2_realism/baseline/extractor.py`, `src/ets2_realism/baseline/diff.py`, `src/ets2_realism/baseline/refresh.py` |
| Offline Normalizer | Deterministic FX cross-validation, EUR/L bounds and `±25%` week-over-week circuit breakers, 5-tier lockfile staleness, currency registry, and totem board classification/formatting. | `src/ets2_realism/normalize/fuel.py`, `src/ets2_realism/normalize/totem_catalog.py` |
| Registry & Snapshots | Loads and validates 225 statutory country law files (including verified M3 Class III touring-coach `bus` Summer/Winter limits across 36 Core + 20 European ProMods territories), computes dynamic `zoneinfo` seasonal DST offsets (`default_anchor_year()`), and builds/verifies frozen `RealismSnapshot` v1 files. | `src/ets2_realism/registry/snapshot.py`, `src/ets2_realism/registry/models.py` |
| Concurrent Collectors | Runs 6-stage bounded `ThreadPoolExecutor` FX and 3-tier fuel ingestion over a shared `_HostLimitedTransport(max_per_host=2)` HTTP client with SSRF host allowlists. | `src/ets2_realism/fetch/pipeline.py` |
| Core Packager & Totems | Synthesizes seasonal Core Workshop trees and byte-deterministic local ZIPs, including 460 Zero-DDS fuel sign boards and 43 synchronized locale modules. | `src/ets2_realism/package/builder.py` |
| Offline SCS Validator | Single-pass independent auditor enforcing SCS Workshop Uploader codes (`00001`–`00010`, `WARN 00001`/`00002`) and 13 baseline-driven `ETS2R-INV-*` clean-room realism invariants (`leftside_traffic`, `imperial_units`, Zero-DDS, taint). | `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/validate/invariants.py` |
| Merge & Combo Composer | Builds offline ProMods companion mods and runs the 5-stage `compose_local()` map-combo auto-composer under `FieldOwnershipPolicy` with self-exclusion and tracked-repo guards. | `src/ets2_realism/merge/compose.py` |
| Phase A/B Release & Workshop Publisher | Orchestrates Phase A Summer+Winter builds (`release.py`), Core-vs-Extended anomaly gating (`gate.py`), strict 4-key update VDF staging (`vdf.py`), zero-dependency 5-char Steam Guard TOTP (`totp.py`), sanitized SteamCMD execution (`steamcmd.py` supporting `totp`/`config_vdf`/`cached_login`), selective per-edition ledger finalization (`ledger.py`), 1-command local bundle sync (`local_sync.py`), and workflow summary/alert-issue rendering (`workflow_summary.py`). | `src/ets2_realism/publish/release.py`, `src/ets2_realism/publish/gate.py`, `src/ets2_realism/publish/vdf.py`, `src/ets2_realism/publish/steamcmd.py`, `src/ets2_realism/publish/ledger.py`, `src/ets2_realism/publish/local_sync.py` |
| Quarantined Audit | Read-only OSM speed-limit drift advisory with `maxspeed:coach` probing (`osm_speeds.py`, `overpass.py`), clean-room license taint scanner (`taint.py`), and isolated audit workflow summary renderer (`workflow_summary.py`). | `src/ets2_realism/audit/osm_speeds.py`, `src/ets2_realism/audit/overpass.py` |
| Modular CLI | Top-of-DAG `argparse` entrypoint (`build_parser()`, `main()`) delegating to 9 domain `*_cmd.py` registrars, including 5-point baseline readiness checks (`cli/baseline_cmd.py`), 7 `publish` subcommands (`cli/publish_cmd.py`), and shared atomic output helpers (`_common.py`). | `src/ets2_realism/cli/__init__.py` |

## Pattern Overview

**Overall:** Strictly Layered Acyclic Pipeline (AST-Enforced DAG) with Quarantine Isolation & Secret-Scoped Publishing

**Key Characteristics:**
- **Compile-time AST DAG enforcement:** Every subpackage dependency boundary across all 7 offline domain walls (`baseline`, `normalize`, `registry`, `package`, `validate`, `merge`, `publish`), top-of-DAG `cli/`, and `audit/` quarantine is verified via `ast.parse()` in `tests/test_cli_scaffold.py` (`test_phase5_ast_dag_isolation_walls` and `test_paths_module_is_stdlib_only_leaf`).
- **Offline/online separation:** All baseline diff/refresh, compilation, validation, merging, and Phase A/B publishing modules (`baseline/`, `normalize/`, `registry/`, `package/`, `validate/`, `merge/`, `publish/`) forbid importing `httpx`, `openpyxl`, or `ets2_realism.fetch`.
- **Independent validation wall:** `validate/` is forbidden from importing `package/`, `merge/`, `normalize/`, `fetch/`, `publish/`, or `audit/` so validation never shares synthesis code with the generator under test; `ETS2R-INV-LEFTSIDE` and `ETS2R-INV-IDENTITY` derive expected `leftside_traffic` and `imperial_units` directly from extracted `BaselineCountry` metadata.
- **Strict `audit/` quarantine:** ODbL / CC BY-SA advisory speed-audit tooling (including `maxspeed:coach` Taginfo/Overpass probing) lives exclusively in `audit/`, cannot import build/publish/validate packages, and is imported only by `src/ets2_realism/cli/audit_cmd.py`.
- **Frozen Pydantic v2 data contracts:** Inter-layer payloads (`BaselineDiffReport`, `BaselineRefreshResult`, `RealismSnapshot`, `PricesLockfile`, `ValidationReport`, `ComposeReport`, `PhaseAReleaseSummary`, `AnomalyGateReport`, `PreparedSteamCmdUpload`, `SteamCmdPublishReceipt`, `LedgerFinalizationResult`, `LocalSyncSummary`, `FetchRunReport`, `OsmSpeedAuditReport`) use `ConfigDict(strict=True, frozen=True, extra="forbid")`.
- **Zero-secret-in-argv & job-scoped publishing isolation:** `publish/steamcmd.py` and `cli/publish_cmd.py` expose zero credential CLI flags, run SteamCMD with shredded `0600` runscripts, scrub secrets/TOTP codes, and isolate cloud credentials inside opt-in GitHub Environments (`workshop-summer`, `workshop-winter`, dormant `workshop-sandbox`) while supporting zero-cloud-secret local uploads via `cached_login` (`publish/local_sync.py`).
- **Deterministic artifact emission:** ZIP/SCS builders fix timestamps (`1980-01-01 00:00:00`), UNIX permissions (`0o100644`), deflate level (`6`), and sorted entry order (`src/ets2_realism/package/builder.py`); all text/JSON/SII/VDF outputs normalize to UTF-8 without BOM and LF line endings.

## Layers

**Stdlib Leaf Layer (`paths.py`):**
- Purpose: Provide bundled asset resolution (`explicit > repo checkout > _ets2_realism_data` wheel resources) and cross-platform Steam/ETS2 directory discovery without creating circular imports.
- Location: `src/ets2_realism/paths.py`
- Contains: `resolve_bundled_path()`, `find_repo_root()`, `resolve_game_dir()`, `resolve_mod_dir()`, `resolve_workshop_dir()`, bounded VDF parser (`_read_vdf_bounded()`), and `DEFAULT_*_REL` path constants.
- Depends on: Python standard library only (enforced by `test_paths_module_is_stdlib_only_leaf`).
- Used by: `baseline/`, `normalize/`, `registry/`, `fetch/`, `package/`, `merge/`, `publish/`, `audit/`, `cli/`.

**Foundation Primitives Layer (`vfs/`, `sii/`):**
- Purpose: Provide pure, zero-internal-dependency binary/text archive access and surgical span-preserving SII/SUI parsing and serialization.
- Location: `src/ets2_realism/vfs/`, `src/ets2_realism/sii/`
- Contains: `HashFsV1Archive`, `HashFsV2Archive`, `CityHash64`, `ZipArchive`, `DirectoryArchive`, `ProtectedArchiveStub`, `VfsStack`, `read_stream_bounded()`, `SiiDocument`, `scan_sii_structure()`, `sii/format.py`, typed `country.py` / `speed_limits.py` / `sign_board.py` / `localization.py` wrappers, and `hygiene.py`.
- Depends on: Python standard library only (no `ets2_realism.*` imports).
- Used by: `baseline/`, `registry/`, `fetch/`, `package/`, `validate/`, `merge/`, `publish/`, `audit/`, `cli/`.

**Baseline Extraction, Drift & Refresh Layer (`baseline/`):**
- Purpose: Extract clean-room JSON snapshots of ETS2 1.62+ vanilla/DLC country, speed-limit, fuel-board, and locale metadata from local game archives, probe stripped-root HashFS v2 `dlc_*.scs` archives, run 6-domain semantic drift diffing, and perform guarded sibling-staged atomic baseline refreshes.
- Location: `src/ets2_realism/baseline/`
- Contains: `extractor.py` (`extract_baseline`, `probe_dlc_archives`, `assert_safe_baseline_out_dir`, `write_baseline_bundle`, `verify_baseline_bundle`), `models.py` (`BaselineBundle`, `BaselineManifest`, `CountriesBaseline`, `SpeedLimitsBaseline`, `FuelBoardsBaseline`, `LocalesBaseline`), `diff.py` (`load_baseline_bundle`, `diff_baseline_bundles`, `render_baseline_diff_markdown`, `BaselineDiffReport`), `refresh.py` (`resolve_refresh_out_dir`, `refresh_baseline_bundle`, `BaselineRefreshResult`).
- Depends on: `paths.py`, `vfs/`, `sii/` (AST wall forbids `httpx`, `openpyxl`, `normalize`, `registry`, `fetch`, `package`, `validate`, `merge`, `publish`, `audit`, `cli`).
- Used by: `normalize/`, `registry/`, `fetch/`, `package/`, `validate/`, `merge/`, `publish/`, `cli/`.

**Normalization & Pricing Domain Layer (`normalize/`):**
- Purpose: Execute pure offline math for FX rate cross-validation, fuel EUR/L bounds and week-over-week circuit breakers, secondary grade spreads, 5-tier lockfile staleness, currency registries, and totem board classification/formatting.
- Location: `src/ets2_realism/normalize/`
- Contains: `currencies.py`, `fx.py`, `fuel.py`, `lockfile.py`, `models.py`, `totem_catalog.py`, `totem_format.py`.
- Depends on: `baseline/`, `paths.py` (forbidden: `httpx`, `openpyxl`, `fetch`, `registry`, `package`, `validate`, `merge`, `publish`, `audit`, `cli`).
- Used by: `registry/`, `fetch/`, `package/`, `merge/`, `publish/`, `cli/`.

**Registry & Snapshot Layer (`registry/`):**
- Purpose: Load and validate all 225 per-country statutory law JSON files (including verified Summer/Winter M3 Class III touring-coach `bus` speed limits across 36 Core + 20 European ProMods territories), resolve dynamic seasonal DST timezones via `zoneinfo` + `tzdata`, and compile/verify the locked `schema_version=1` `RealismSnapshot` contract.
- Location: `src/ets2_realism/registry/`
- Contains: `loader.py`, `models.py`, `timezone.py`, `snapshot.py`.
- Depends on: `baseline/`, `normalize/`, `paths.py`, `vfs/` (forbidden: `httpx`, `openpyxl`, `fetch`, `package`, `validate`, `merge`, `publish`, `audit`, `cli`).
- Used by: `package/`, `merge/`, `publish/`, `audit/`, `cli/`.

**Online Collection Layer (`fetch/`):**
- Purpose: Fetch live FX quotes (4 providers) and multi-tier European/Global fuel prices (Tier 1 open government APIs, 5 active Tier 2 portals, Tier 3 curated baselines) using hardened HTTPS transport and bounded concurrency.
- Location: `src/ets2_realism/fetch/`
- Contains: `http.py`, `fx.py`, `ec_bulletin.py`, `national.py`, `global_tier1.py`, `tier2_portals.py`, `_html.py`, `_parsing.py`, `models.py`, `pipeline.py`.
- Depends on: `baseline/`, `normalize/`, `paths.py`, `vfs/`, plus third-party `httpx` and `openpyxl` (forbidden: `audit`, `cli`).
- Used by: `audit/` (reuses `fetch/http.py` hardened client helpers), `cli/`.

**Packaging & Synthesis Layer (`package/`):**
- Purpose: Synthesize Core Summer/Winter Workshop directory trees, byte-deterministic local ZIPs, Option 4b Zero-DDS fuel sign boards (460 boards), 43 synchronized locale modules, manifests, descriptions (including Coach policy callouts), and `276x162` RGB JPEG icons.
- Location: `src/ets2_realism/package/`
- Contains: `builder.py`, `synthesize.py`, `totems.py`, `metadata.py`, `icons.py`.
- Depends on: `baseline/`, `normalize/`, `paths.py`, `registry/`, `sii/`, `vfs/`, plus `pillow` (forbidden: `httpx`, `openpyxl`, `fetch`, `merge`, `validate`, `publish`, `audit`, `cli`).
- Used by: `merge/`, `publish/`, `cli/`, `scripts/generate_icons.py`.

**Independent Validation Layer (`validate/`):**
- Purpose: Independently audit unpacked Workshop roots and local `.zip`/`.scs` archives in a single SII lex pass against SCS Workshop Uploader rules and 13 baseline-driven clean-room realism invariants.
- Location: `src/ets2_realism/validate/`
- Contains: `workshop.py`, `_manifest.py`, `_contents.py`, `invariants.py`, `models.py`.
- Depends on: `baseline/`, `sii/`, `vfs/`, plus `pillow` (forbidden: `httpx`, `openpyxl`, `package`, `merge`, `normalize`, `fetch`, `publish`, `audit`, `cli`).
- Used by: `merge/`, `publish/`, `cli/`.

**Orchestration Layer (`merge/`, `publish/`):**
- Purpose: Coordinate end-to-end offline workflows across packaging, validation, anomaly gating, sanitized SteamCMD publishing, local bundle syncing, and state/load-order management.
- Location: `src/ets2_realism/merge/`, `src/ets2_realism/publish/`
- Contains:
  - `merge/`: `compose.py` (5-stage local map-combo auto-composer), `promods_builder.py`, `promods_discovery.py`, `promods_fuel.py`, `load_order.py`, `scanner.py`, `aliases.py`, `policy.py`, `hardcoded_totems.py`.
  - `publish/`: `release.py` (Phase A diff-gated release orchestrator populating `candidate_state`), `gate.py` (Core-vs-Extended anomaly gate separating overridable Core anomalies from hard Validator/taint blockers), `vdf.py` (strict 4-key update VDF, `<= 8,000`-byte plain-text changenotes, `dir`/`zip` staging), `totp.py` (zero-dependency 5-char HMAC-SHA1 Steam Guard TOTP), `steamcmd.py` (sanitized `totp`/`config_vdf`/`cached_login` runner, shredded `0600` runscripts, 5-part receipt proof), `ledger.py` (canonical SHA-256 ledger, ISO-week versioning, selective `finalize_published_ledger()`), `local_sync.py` (zero-cloud-secret 1-command local sync orchestrator), `changelog.py`, `workflow_summary.py` (step summaries, PR bodies, `GITHUB_OUTPUT`, receipt summaries, `58,000`-char `alert-issue` bodies).
- Depends on: `baseline/`, `normalize/`, `package/`, `paths.py`, `registry/`, `sii/`, `validate/`, `vfs/` (`merge/` and `publish/` cannot import each other, `fetch/`, `audit/`, `cli/`, `httpx`, or `openpyxl`).
- Used by: `cli/`.

**Quarantined Audit Layer (`audit/`):**
- Purpose: Run read-only OSM speed-limit drift advisory comparisons (with `(specificity, tag_rank)` `maxspeed:coach` precedence and Taginfo/Overpass probing) and repository/artifact license-taint checks without ever feeding build or release pipelines.
- Location: `src/ets2_realism/audit/`
- Contains: `osm_speeds.py`, `overpass.py`, `taint.py`, `workflow_summary.py`, `models.py`.
- Depends on: `fetch/` (HTTP helpers), `paths.py`, `registry/`, `vfs/` (forbidden: `openpyxl`, `package`, `merge`, `publish`, `validate`, `cli`).
- Used by: `src/ets2_realism/cli/audit_cmd.py` exclusively.

**Top-of-DAG CLI Layer (`cli/`):**
- Purpose: Parse command-line arguments across 9 subcommand groups, coordinate cross-layer workflows that belong above bottom-of-DAG modules (such as 5-point `baseline diff --check-registry` readiness and transactional `baseline refresh --verify-build`), serialize human/JSON outputs, emit atomic/append text outputs, and map exceptions/gates to POSIX exit codes (`0`/`1`/`2`).
- Location: `src/ets2_realism/cli/`
- Contains: `__init__.py`, `__main__.py`, `_common.py`, `vfs_cmd.py`, `baseline_cmd.py`, `registry_cmd.py`, `package_cmd.py`, `validate_cmd.py`, `publish_cmd.py`, `fetch_cmd.py`, `compose_cmd.py`, `audit_cmd.py`.
- Depends on: All domain layers (`cli/audit_cmd.py` is the sole file permitted to import `audit/`).
- Used by: External console entrypoint `ets2-realism`, `python -m ets2_realism.cli`, and `scripts/local_workshop_sync.{ps1,cmd}`.

## Data Flow

### Primary Request Path (Weekly Phase A→B Release & Local Workshop Sync)

1. CLI parses `ets2-realism fetch` (`src/ets2_realism/cli/__init__.py:51`) and dispatches to `_handle_fetch()` (`src/ets2_realism/cli/fetch_cmd.py:27`).
2. `run_price_fetch()` (`src/ets2_realism/fetch/pipeline.py:914`) opens a single shared `httpx.Client` wrapped in `_HostLimitedTransport(max_per_host=2)` (`src/ets2_realism/fetch/http.py:135`) and runs two bounded `ThreadPoolExecutor` stages (`run_bounded_tasks()`, `src/ets2_realism/fetch/http.py:86`) across 4 FX providers, Tier 1 EU/Global APIs, 5 active Tier 2 portals, and Tier 3 curated baselines (`data/curated/tier3_fuel_baselines.json`), then `write_prices_lockfile()` (`src/ets2_realism/normalize/lockfile.py:112`) atomically writes `prices.lock.json`.
3. CLI parses `ets2-realism publish release` and dispatches `_handle_publish_release()` (`src/ets2_realism/cli/publish_cmd.py:72`) into `run_phase_a_release()` (`src/ets2_realism/publish/release.py:131`), which builds both `"summer"` and `"winter"` snapshots (`build_realism_snapshot()`, `src/ets2_realism/registry/snapshot.py:114`) and Core Workshop/ZIP packages (`build_core_edition()`, `src/ets2_realism/package/builder.py:148`), runs independent validation (`validate_workshop_package()` / `validate_local_zip()`, `src/ets2_realism/validate/workshop.py:422,507`), computes canonical hashes (`compute_workshop_canonical_sha256()`, `src/ets2_realism/publish/ledger.py:97`), populates `candidate_state`, and emits `dist/release_summary.json` + verified snapshots + candidate changelogs.
4. `ets2-realism publish gate` (`src/ets2_realism/cli/publish_cmd.py:258`) invokes `evaluate_publish_anomaly_gate_from_paths()` (`src/ets2_realism/publish/gate.py`), returning exit `0` (allow), `2` (blocked), or `1` (error), partitioning overridable Core fetch/price anomalies (`--allow-core-anomalies`) from unconditionally blocking Offline SCS Validator and license-taint findings.
5. **Opt-in Cloud Phase B path (`.github/workflows/phase-a-release.yml` when `vars.ENABLE_CLOUD_PHASE_B == 'true'`):** `publish-workshop-summer` and `publish-workshop-winter` run sequentially in isolated GitHub Environments (`workshop-summer`, `workshop-winter`), calling `publish steamcmd-prep` (`prepare_steamcmd_upload()`, `src/ets2_realism/publish/vdf.py`) and `publish steamcmd-run` (`run_steamcmd_publish()`, `src/ets2_realism/publish/steamcmd.py`) to upload via native `steamcmd_linux.tar.gz` and emit sanitized `workshop-receipt-{summer,winter}` artifacts; secret-free `finalize-release` reconciles `0`–`2` receipts via `publish finalize-ledger` (`finalize_published_ledger()`, `src/ets2_realism/publish/ledger.py:239`), updates `snapshots-latest`, upserts `release/phase-a-weekly` (`publish format-summary --mode pr-body`), and upserts/auto-closes `workshop-publish-alert` (`publish format-summary --mode alert-issue`).
6. **Zero-cloud-secret Local Friday Sync path (`ets2-realism publish local-sync` / `scripts/local_workshop_sync.{ps1,cmd}`):** `_handle_publish_local_sync()` (`src/ets2_realism/cli/publish_cmd.py:495`) invokes `run_local_workshop_sync()` (`src/ets2_realism/publish/local_sync.py:406`), which downloads the latest green `phase-a-release-bundle` via `gh` (or reads `--bundle-dir`), runs fresh local Offline SCS validation and `evaluate_publish_anomaly_gate()`, skips unchanged editions against local `state/published.json`, stages strict 4-key VDFs, uploads changed editions sequentially (`summer` then `winter`) using passwordless `cached_login` (`working_dir=steamcmd.parent`), selectively finalizes local `state/published.json` + `state/prices.lock.json` + `CHANGELOG_{EDITION}.md`, and optionally runs allowlisted `git commit`/`git push`.

### ETS2 Game-Patch Drift Detection & Atomic Baseline Refresh Path (`baseline diff` / `baseline refresh`)

1. CLI parses `ets2-realism baseline diff` and dispatches `_handle_baseline_diff()` (`src/ets2_realism/cli/baseline_cmd.py:553`), loading the reference bundle via `load_baseline_bundle()` (`src/ets2_realism/baseline/diff.py:217`) and extracting either a live ETS2 install (`extract_baseline()` + `probe_dlc_archives()`, `src/ets2_realism/baseline/extractor.py`) or an offline `--candidate-baseline-dir`.
2. `diff_baseline_bundles()` (`src/ets2_realism/baseline/diff.py`) classifies drift across 6 domains (`version`, `countries`, `speed_limits`, `fuel_boards`, `locales`, `dlc_archives`) into `BREAKING`, `ACTION_REQUIRED`, and `INFO` severities.
3. When `--check-registry` is enabled, `_run_registry_readiness_check()` (`src/ets2_realism/cli/baseline_cmd.py:130`) executes the 5-point downstream readiness audit across `ets2_countries.json`, `validate_law_registry()`, exhaustive per-board `classify_fuel_board()`, `DEFAULT_BASELINE_REL` + 5-file `major.minor` migration checklist, and `validate.EXPECTED_CORE_COUNTRY_SLUGS`. `--fail-on-drift` returns exit code `2` iff actionable drift or readiness issues exist.
4. `ets2-realism baseline refresh` dispatches `_handle_baseline_refresh()` (`src/ets2_realism/cli/baseline_cmd.py:640`) into `refresh_baseline_bundle()` (`src/ets2_realism/baseline/refresh.py:86`), which validates safe target paths via `assert_safe_baseline_out_dir()` (blocking `_ets2_realism_data` / `site-packages`), writes into a sibling temp directory (`.ets2r-baseline-stage-*`), runs `verify_baseline_bundle()` and optional transactional `_run_verify_build_smoke()` (compiling & validating Summer + Winter Core packages before commit), swaps payload files atomically via `os.replace()` with `manifest.json` last, and re-verifies post-commit.

### Local Map-Combo Composition Path (`compose-local`)

1. CLI parses `ets2-realism compose-local` and dispatches `_handle_compose_local()` (`src/ets2_realism/cli/compose_cmd.py:28`) into `compose_local()` (`src/ets2_realism/merge/compose.py:717`).
2. Stage 1 `_prepare_compose_context()` (`src/ets2_realism/merge/compose.py:263`) validates `--snapshot` vs `--anchor-year` mutual exclusion, refuses tracked-repo output paths (`assert_out_dir_not_tracked()`, `src/ets2_realism/merge/promods_builder.py:114`), parses active load order (`game.log.txt`, plaintext `profile.sii`, or `--modlist`), resolves bundled clean-room baselines/aliases via `paths.py`, and loads/verifies the `RealismSnapshot` (`load_or_build_snapshot()`, `src/ets2_realism/registry/snapshot.py:429`).
3. `build_combo_vfs_stack()` (`src/ets2_realism/merge/load_order.py`) excludes prior managed packages marked with `# ets2-realism:managed-package`, detects protected archives, and mounts `BaselineVirtualArchive` + mod archives into a priority-ordered `VfsStack`.
4. Stage 2 `_build_protected_abort_report()` (`src/ets2_realism/merge/compose.py:387`) aborts cleanly with structured diagnostics if `--strict-protected` encounters unsubstituted protected archives; otherwise `scan_active_countries()` (`src/ets2_realism/merge/scanner.py`) walks active `def/country*.sii` `@include` trees and detects active ProMods fuel modules.
5. Stage 3 `_patch_scanned_countries()` (`src/ets2_realism/merge/compose.py:448`) resolves map country slugs via `CountryResolver` (`data/mappings/country_aliases.json`, 119 aliases) and applies `FieldOwnershipPolicy` (`src/ets2_realism/merge/policy.py`) using batched span-preserving `SiiDocument.apply_edits()`.
6. Stage 4 `_compile_combo_totems()` (`src/ets2_realism/merge/compose.py:604`) compiles Vanilla Zero-DDS boards/locales, dynamic ProMods fuel locales (`merge/promods_fuel.py`), and opt-in `--patch-hardcoded-totems` (`merge/hardcoded_totems.py`).
7. Stage 5 `_stage_validate_and_emit_combo_scs()` (`src/ets2_realism/merge/compose.py:676`) stages payloads, self-validates via `validate_local_zip(..., profile="combo")`, and atomically writes `zz_ETS2_Realism_ComboPatch_{Summer|Winter}.scs`.

### Quarantined Audit Path (`audit osm-speeds` & `audit taint`)

1. CLI dispatches through `src/ets2_realism/cli/audit_cmd.py:43` (`_handle_audit_osm_speeds`) or `src/ets2_realism/cli/audit_cmd.py:109` (`_handle_audit_taint`), the sole entry module allowed to import `ets2_realism.audit`.
2. `run_osm_speed_audit()` (`src/ets2_realism/audit/osm_speeds.py:468`) compares `data/laws/countries/*.json` against `westnordost/osm-legal-default-speeds` (resolving `(specificity, tag_rank)` precedence including `maxspeed:coach`, plus opt-in Overpass/Taginfo checks across `maxspeed`, `maxspeed:hgv`, `maxspeed:bus`, `maxspeed:coach`), filters documented statutory exceptions through `data/laws/speed_audit_allowlist.json` (including 33 clean-room `bus` rationales), and returns a read-only `OsmSpeedAuditReport`.
3. `scan_repo_and_artifacts_for_taint()` (`src/ets2_realism/audit/taint.py:150`) scans committed clean-room data, snapshots, changelogs, and built packages against `FORBIDDEN_LICENSE_TAINT_PATTERNS` to verify zero copyleft/restricted-source contamination.

**State Management:**
- Pipeline state is persisted explicitly as deterministic, version-controlled JSON files (`state/prices.lock.json` and `state/published.json`) written atomically via temp-file + `os.replace()`.
- `finalize_published_ledger()` decouples build compilation from ledger advancement so `state/published.json` and `CHANGELOG_{SUMMER|WINTER}.md` advance selectively per confirmed edition (preserving failed editions for idempotent retry).
- Domain functions operate purely on immutable Pydantic models (`frozen=True`) and explicit input/output paths rather than shared mutable runtime state.

## Key Abstractions

**Bundled Resource & Discovery Leaf (`resolve_bundled_path`, `resolve_*_dir`):**
- Purpose: Decouple read-only clean-room asset loading from current working directory so wheel installs run anywhere while local checkouts still pick up live edits.
- Examples: `src/ets2_realism/paths.py`
- Pattern: Explicit precedence chain (`explicit CLI > repo checkout > importlib.resources('_ets2_realism_data')`) with `atexit`-managed materialization and UNC-rejecting VDF parsing.

**Overlay Virtual Filesystem (`VfsStack`, `VfsArchive`, `open_archive`, `read_stream_bounded`):**
- Purpose: Uniform read-only abstraction over ETS2 HashFS v1/v2 `.scs` archives, ZIP `.scs` mods, unpacked folders, virtual baselines, and protected archive stubs.
- Examples: `src/ets2_realism/vfs/stack.py`, `src/ets2_realism/vfs/hashfs.py`, `src/ets2_realism/vfs/zip_archive.py`, `src/ets2_realism/vfs/dir_archive.py`, `src/ets2_realism/vfs/types.py`
- Pattern: Protocol-based archive polymorphism with lazy `_IndexSlot` resolution, `base/` / `dlc_<id>/` scope classification, and 64 KiB chunked bounded reads.

**Span-Preserving SII Document (`SiiDocument`, `SiiUnitBlock`, `SiiAttributeSpan`):**
- Purpose: Parse, audit, and surgically patch ETS2 `.sii`/`.sui` definitions without destroying comments, formatting, custom road lanes, rail classes, or unknown fields.
- Examples: `src/ets2_realism/sii/document.py`, `src/ets2_realism/sii/lexer.py`, `src/ets2_realism/sii/format.py`, `src/ets2_realism/sii/hygiene.py`
- Pattern: Offset-indexed structural CST with batched `apply_edits()` and single-pass diagnostics (`all_diagnostics`).

**6-Domain Baseline Drift & Transactional Refresh Engine (`diff_baseline_bundles`, `refresh_baseline_bundle`):**
- Purpose: Detect ETS2 `1.63+` / map-DLC changes across all 6 archive domains and refresh checked-in baselines safely without breaking bottom-of-DAG isolation.
- Examples: `src/ets2_realism/baseline/diff.py`, `src/ets2_realism/baseline/refresh.py`, `src/ets2_realism/cli/baseline_cmd.py`
- Pattern: Pure semantic diff + injected `verify_build_fn` callback (keeping `package/` and `validate/` imports strictly in top-of-DAG `cli/baseline_cmd.py`) + Windows-safe sibling staging with `manifest.json` swapped last.

**Frozen Seasonal Contract (`RealismSnapshot` v1):**
- Purpose: Decouple law/price/timezone resolution from downstream Core packaging, ProMods companion builds, and offline local map-combo patching.
- Examples: `src/ets2_realism/registry/snapshot.py`, `src/ets2_realism/registry/timezone.py`
- Pattern: Versioned immutable Pydantic schema (`schema_version=1`) with `SHA256SUMS.txt` constant-time (`hmac.compare_digest`) verification.

**Schema-Enforced Merge Policy (`FieldOwnershipPolicy`):**
- Purpose: Guarantee that map-combo patching never mutates map identity, coordinates, regions, rail speed blocks, or multi-timezone definitions while safely merging axle ceilings and speed limits.
- Examples: `src/ets2_realism/merge/policy.py`, `src/ets2_realism/merge/compose.py`
- Pattern: Explicit field-ownership policy object (`always`, `max_of_map_and_real`, `patch_if_single_tz`, `imperial_units` parity guard).

**Phase B Publishing & Anomaly Gate Primitives (`evaluate_publish_anomaly_gate`, `prepare_steamcmd_upload`, `run_steamcmd_publish`, `finalize_published_ledger`, `run_local_workshop_sync`):**
- Purpose: Provide zero-new-dependency, offline-testable, secret-scrubbing Steam Workshop upload primitives usable both in opt-in Cloud Phase B jobs and zero-cloud-secret local Friday syncs.
- Examples: `src/ets2_realism/publish/gate.py`, `src/ets2_realism/publish/vdf.py`, `src/ets2_realism/publish/totp.py`, `src/ets2_realism/publish/steamcmd.py`, `src/ets2_realism/publish/ledger.py`, `src/ets2_realism/publish/local_sync.py`
- Pattern: Injectable `SubprocessRunner` / `SubprocessRunnerWithCwd`, strict 4-key KeyValues VDF outside `contentfolder`, two-phase `+quit`-before-TOTP execution, 5-part receipt verification, and selective per-edition ledger promotion.

**Host-Throttled Concurrent HTTP Transport (`_HostLimitedTransport`, `run_bounded_tasks`):**
- Purpose: Speed up weekly multi-provider fetches while respecting upstream rate limits, strict HTTPS-only SSRF host allowlists, and deterministic submission-order aggregation.
- Examples: `src/ets2_realism/fetch/http.py`, `src/ets2_realism/fetch/pipeline.py`
- Pattern: Custom `httpx.BaseTransport` wrapping per-host `threading.BoundedSemaphore` with `_SemaphoreReleasingStream` plus bounded `ThreadPoolExecutor`.

## Entry Points

**Console Script (`ets2-realism`):**
- Location: `pyproject.toml` (`[project.scripts]` -> `ets2_realism.cli:main`), implemented in `src/ets2_realism/cli/__init__.py:51`
- Triggers: Direct CLI invocation by users, local scripts, and GitHub Actions workflows.
- Responsibilities: Builds the 9-subcommand `argparse` tree (`vfs`, `baseline`, `registry`, `package`, `validate`, `publish`, `fetch`, `compose-local`, `audit`), dispatches to `args.handler`, and returns POSIX exit code `0`, `1`, or `2`.

**Module Invocation (`python -m ets2_realism.cli`):**
- Location: `src/ets2_realism/cli/__main__.py`
- Triggers: `python -m ets2_realism.cli ...`
- Responsibilities: Delegates directly to `ets2_realism.cli.main()` via `raise SystemExit(main())`.

**Local Windows Workshop Sync Launchers (`scripts/local_workshop_sync.{ps1,cmd}`):**
- Location: `scripts/local_workshop_sync.ps1`, `scripts/local_workshop_sync.cmd`
- Triggers: Double-click (`local_workshop_sync.cmd`), interactive PowerShell, or Windows Task Scheduler (`-NoPause`).
- Responsibilities: Resolves settings with precedence `CLI params > env vars > gitignored scripts/local_workshop_sync.local.json` (rejecting any password/TOTP/`config_vdf` keys) and delegates to `uv run --offline ets2-realism publish local-sync`.

**Icon Regeneration Script:**
- Location: `scripts/generate_icons.py`
- Triggers: Manual maintainer invocation (`uv run python scripts/generate_icons.py`).
- Responsibilities: Regenerates checked-in `276x162` RGB JPEG Workshop and ProMods icons under `assets/icons/`.

**GitHub Actions Workflows:**
- Location: `.github/workflows/ci.yml`, `.github/workflows/phase-a-release.yml`, `.github/workflows/workshop-spike.yml`, `.github/workflows/osm-speed-audit.yml`
- Triggers: Push/PR (`ci.yml`), weekly Friday 06:00 UTC cron or manual dispatch (`phase-a-release.yml`), manual dispatch only (`workshop-spike.yml`, daily cron commented out), monthly first-Monday 07:00 UTC cron or manual dispatch (`osm-speed-audit.yml`).
- Responsibilities: Run strict lint/type/coverage/taint/wheel-smoke CI gates, 4-job opt-in Phase A→B weekly release & `snapshots-latest` publishing, isolated `workshop-sandbox` hidden-item testing, and monthly read-only OSM speed-drift issue tracking using pure CLI commands (zero inline Python).

## Architectural Constraints

- **Threading:** Mostly single-threaded synchronous execution. Bounded `ThreadPoolExecutor` (`1..16` workers, default `8`; `max_workers=1` runs inline on the main thread) is used exclusively in `src/ets2_realism/fetch/http.py:86` (`run_bounded_tasks`) and `src/ets2_realism/fetch/pipeline.py`, synchronized via per-host `threading.BoundedSemaphore` (`_HostLimitedTransport`) and `threading.Lock` (`_SemaphoreReleasingStream`, `paths._RESOURCE_LOCK`).
- **Global state:** Strictly limited to read-only caches and resource lifecycle hooks:
  - `src/ets2_realism/paths.py:43-46`: `_RESOURCE_EXIT_STACK`, `_RESOURCE_LOCK`, `_MATERIALIZED_RESOURCES` (protected by lock and closed via `atexit`), plus `@functools.lru_cache(maxsize=32)` on `_is_ets2_realism_repo()`.
  - `src/ets2_realism/normalize/currencies.py:176,183`: `@functools.lru_cache(maxsize=8)` on `load_currency_registry()` and `load_tier3_fuel_baselines()`.
  - `src/ets2_realism/cli/__init__.py:76`: Re-exports `resolve_bundled_path`, `run_price_fetch`, and `validate_law_registry` as intentional monkeypatch seams tested by `tests/test_cli_scaffold.py:173`.
- **Circular imports:** Zero circular imports. All 12 subpackages + `paths.py` form a strict DAG verified on every test run by `tests/test_cli_scaffold.py:659` (`test_phase5_ast_dag_isolation_walls`) and `tests/test_cli_scaffold.py:813` (`test_paths_module_is_stdlib_only_leaf`). Inside `publish/`, `publish/ledger.py` accepts `Mapping[Season, PublishedEditionState | None]` to stay strictly below `publish/release.py`, and `publish/workflow_summary.py` guards `AnomalyGateReport` / `LedgerFinalizationResult` under `TYPE_CHECKING` to prevent cycles with `publish/gate.py`.
- **License & clean-room boundary:** Code (`src/`, `scripts/`, `tests/`) is MIT; curated registries (`data/laws/`, `data/mappings/`, `data/curated/`) are CC BY 4.0. Zero GPL/LGPL/AGPL dependencies are permitted in `uv.lock` (`tests/test_cli_scaffold.py`), and `audit/taint.py` + `validate/invariants.py` maintain independent synchronized copies of `FORBIDDEN_LICENSE_TAINT_PATTERNS` (because `validate/` cannot import `audit/`).
- **Zero-inline-Python, SHA-pinned & secret-scoped CI:** All 4 workflow files under `.github/workflows/` must pin third-party actions to 40-char commit SHAs, forbid `${{ }}` shell interpolation in `run:` blocks, forbid inline Python (`heredoc`, `python -c`, `python -`), and keep Steam secrets strictly out of `build-and-validate` and `finalize-release` (`tests/test_publish_workflow.py`).

## Anti-Patterns

### Crossing AST Isolation or Audit Quarantine Walls

**What happens:** Importing `ets2_realism.audit` from any file outside `src/ets2_realism/audit/` and `src/ets2_realism/cli/audit_cmd.py`, importing `ets2_realism.cli` from any domain subpackage, importing `package`/`validate`/`normalize`/`registry` inside `baseline/`, or importing `httpx`/`openpyxl`/`fetch` inside offline layers (`baseline/`, `normalize/`, `registry/`, `package/`, `validate/`, `merge/`, `publish/`).
**Why it's wrong:** Breaks clean-room license quarantine, breaks offline determinism, couples the validator or baseline extractor to higher-layer code, and fails `test_phase5_ast_dag_isolation_walls` in `tests/test_cli_scaffold.py:659`.
**Do this instead:** Keep shared constants/helpers in the lowest permitted layer (`paths.py`, `vfs/`, `sii/`, `baseline/`, `normalize/`), inject cross-layer callbacks from top-of-DAG `cli/` (like `_run_verify_build_smoke` in `src/ets2_realism/cli/baseline_cmd.py:390`), or keep independent synchronized constants when walls intentionally prohibit sharing (e.g., `FORBIDDEN_LICENSE_TAINT_PATTERNS` in `src/ets2_realism/audit/taint.py:15` and `src/ets2_realism/validate/invariants.py:46`).

### Hardcoding CWD-Relative Paths or Writing Baselines into Installed Package Trees

**What happens:** Reading `Path("data/laws")` directly instead of resolving through `paths.py`, or allowing `baseline refresh` / `baseline extract --raw-cache-dir` to target `_ets2_realism_data`, `site-packages`, or tracked checkout paths.
**Why it's wrong:** Breaks standalone wheel execution outside the repository root, corrupts installed wheel resources, or risks committing proprietary raw `.sii`/`.sui` game files.
**Do this instead:** Resolve read-only clean-room inputs via `resolve_bundled_path(DEFAULT_*_REL, explicit=...)` (`src/ets2_realism/paths.py:125`), guard baseline write targets with `assert_safe_baseline_out_dir()` (`src/ets2_realism/baseline/extractor.py`) and `resolve_refresh_out_dir()` (`src/ets2_realism/baseline/refresh.py:70`), and keep user write targets (`--out`, `--out-dir`, `--state`) CWD-relative.

### Passing Steam Credentials via CLI Arguments or Placing `workshop.vdf` Inside `contentfolder`

**What happens:** Accepting passwords/TOTP secrets/`config.vdf` on CLI argv or JSON config files, writing `workshop.vdf` inside the staged `contentfolder`, or including `title`/`description`/`previewfile`/`visibility` in update VDFs.
**Why it's wrong:** Leaks credentials into process listings/logs/disk, triggers SCS Workshop error `00003` (uploading `workshop.vdf` inside the mod payload), or overwrites live Steam Community artwork and visibility.
**Do this instead:** Read credentials strictly from environment variables inside `_read_steamcmd_credentials_from_env()` (`src/ets2_realism/cli/publish_cmd.py:287`), prefer passwordless `cached_login` for local uploads (`publish/local_sync.py`), enforce `assert_vdf_outside_contentfolder()` (`src/ets2_realism/publish/vdf.py:76`), and emit strict 4-key update VDFs via `WorkshopUpdateVdfSpec`.

### Regex/String-Replace Mutation of `.sii`/`.sui` Files

**What happens:** Mutating country or speed-limit definitions via regex substitution or regenerating whole `.sui` files from scratch during map-combo composition.
**Why it's wrong:** Corrupts map-mod-owned attributes (`pos`, `regions[]`, `region_areas[]`, custom vehicle lanes, `train`/`tram` rail blocks, `secondary_time_zone*`, comments) and introduces BOM/CRLF or SCS unit-name hygiene regressions.
**Do this instead:** Parse with `SiiDocument.parse()` (`src/ets2_realism/sii/document.py:45`), batch edits via `SiiDocument.apply_edits()`, format values via `src/ets2_realism/sii/format.py`, and route map-combo mutations through `FieldOwnershipPolicy` (`src/ets2_realism/merge/policy.py`).

### Unbounded Stream Reads or Writing Local Mod Outputs into Tracked Repo Directories

**What happens:** Calling unbounded `.read()` on archive/HTTP/snapshot streams or writing ProMods/combo `.scs` packages into tracked repository folders.
**Why it's wrong:** Triggers large virtual-memory spikes (especially on Windows) or risks accidentally committing third-party map-mod derivatives to the clean-room repository.
**Do this instead:** Use `read_stream_bounded()` (`src/ets2_realism/vfs/types.py`) for binary/text streams, `_write_bytes_atomic()` (`src/ets2_realism/cli/_common.py:46`) for file outputs, and guard ProMods/combo output paths with `assert_out_dir_not_tracked()` (`src/ets2_realism/merge/promods_builder.py:114`).

## Error Handling

**Strategy:** Fail-fast typed exceptions for I/O, security, and parse boundary violations; structured frozen Pydantic reports (`ok: bool`, `allow: bool`, `exit_code`, `errors`, `warnings`, `issues`, `diagnostics`) for multi-item domain pipelines; uniform `stderr` + POSIX exit code (`0` success, `1` operational/schema/runtime error, `2` actionable drift or anomaly-gate policy block) translation at the CLI boundary.

**Patterns:**
- **Domain exception hierarchy:**
  - `ProtectedPayloadError(RuntimeError)` and `UnsupportedCompressionError(RuntimeError)` (`src/ets2_realism/vfs/types.py:28-32`)
  - `SiiEncodingError(ValueError)` (`src/ets2_realism/sii/hygiene.py:37`)
  - `HttpFetchError(RuntimeError)` (`src/ets2_realism/fetch/http.py:50`)
  - `Tier2EncodingError(ValueError)` (`src/ets2_realism/fetch/_html.py:37`), `Tier2RateLimitedError(RuntimeError)` & `Tier2SelectorDriftError(ValueError)` (`src/ets2_realism/fetch/tier2_portals.py:114-118`)
  - `EncryptedProfileError(ValueError)` (`src/ets2_realism/merge/load_order.py:110`)
- **CLI exception & policy exit boundary:** Every handler in `src/ets2_realism/cli/*_cmd.py` catches expected operational exceptions (`OSError`, `ValueError`, `ValidationError`, `HttpFetchError`, `ProtectedPayloadError`, `UnsupportedCompressionError`, `EncryptedProfileError`), runs `redact_url_secrets()` on network error messages, prints `error: ...` to `sys.stderr`, and returns `1`. Policy gates (`baseline diff --fail-on-drift`, `publish gate`, `publish local-sync`) return `2` for actionable drift or anomaly-gate blocks while returning `1` for runtime/schema/auth failures.
- **Per-provider & per-edition fault isolation:** `fetch/pipeline.py` isolates Tier 1/Tier 2 feed failures per country/provider; `publish/local_sync.py` and `.github/workflows/phase-a-release.yml` continue to `winter` even if `summer` fails, and `finalize_published_ledger()` retains failed editions at their prior ledger state for idempotent retry.
- **Atomic writes & secret shredding:** `_write_bytes_atomic()` (`src/ets2_realism/cli/_common.py:46`) and `baseline/refresh.py` use temp files + `os.replace()` with `BaseException` cleanup; `publish/steamcmd.py::secure_shred_file()` zero-overwrites and deletes ephemeral `0600` runscripts and `config.vdf` files unconditionally in `finally:`.

## Cross-Cutting Concerns

**Logging:** The codebase intentionally uses **zero** `logging` module imports. Observability is achieved via structured Pydantic report models (`BaselineDiffReport`, `BaselineRefreshResult`, `ValidationReport`, `ComposeReport`, `FetchRunReport`, `PhaseAReleaseSummary`, `AnomalyGateReport`, `SteamCmdPublishReceipt`, `LedgerFinalizationResult`, `LocalSyncSummary`, `OsmSpeedAuditReport`, `TaintScanReport`) returned from domain functions, plus deterministic stdout/JSON and `sys.stderr` error emission solely inside `src/ets2_realism/cli/*_cmd.py` and GitHub Actions summary formatters (`publish/workflow_summary.py`, `audit/workflow_summary.py`).

**Validation:** Enforced at four layers:
1. Schema validation on all inputs/outputs via strict frozen Pydantic v2 models (`ConfigDict(strict=True, frozen=True, extra="forbid")`).
2. Path, stream, XML, and KeyValues safety guards (`normalize_vfs_path()`, `ensure_contained()`, `read_stream_bounded()`, UNC path rejection in `paths.py`, XXE `<!DOCTYPE`/`<!ENTITY` rejection in `fetch/http.py`, dedicated KeyValues tokenizer `parse_vdf_publishedfileid()` in `publish/vdf.py`).
3. Independent post-build package verification via `validate_workshop_package()` and `validate_local_zip()` (`src/ets2_realism/validate/workshop.py`).
4. Core-vs-Extended anomaly policy gating via `evaluate_publish_anomaly_gate()` (`src/ets2_realism/publish/gate.py`) before any SteamCMD upload or ledger promotion.

**Authentication:**
- Optional external fuel API keys (`TANKERKOENIG_API_KEY`, `EIA_API_KEY`, `CNE_API_TOKEN`, `OPINET_API_KEY`) are read from environment variables inside `src/ets2_realism/fetch/national.py` and `src/ets2_realism/fetch/global_tier1.py`, never logged or serialized, and stripped from all error strings via `redact_url_secrets()` (`src/ets2_realism/fetch/http.py:54`). All outbound requests enforce HTTPS on port 443 against explicit per-provider host allowlists (`validate_https_url()`, `src/ets2_realism/fetch/http.py:59`).
- Steam Workshop publishing supports three auth modes in `src/ets2_realism/publish/steamcmd.py`: passwordless local `cached_login` (reads `STEAM_USERNAME` only, preserves native SteamCMD cache with `cwd=<steamcmd-dir>`), `totp` (`STEAM_USERNAME`, `STEAM_PASSWORD`, `STEAM_SHARED_SECRET` with post-bootstrap 5-char TOTP minting and `::add-mask::` masking in GitHub Actions), and `config_vdf` (`STEAM_USERNAME`, `STEAM_CONFIG_VDF` decoded into an isolated `0700` temp `HOME` and shredded in `finally:`). Cloud Phase B stays opt-in (`vars.ENABLE_CLOUD_PHASE_B == 'true'`) and isolates secrets strictly to `workshop-summer` / `workshop-winter` (and dormant `workshop-sandbox`).

---

*Architecture analysis: 2026-12-25*
