---
last_mapped_commit: 343157db8c595a0eb34e0e7069bcd7a68e3d090a
last_mapped_at: 2026-12-25
---
# Codebase Structure

**Analysis Date:** 2026-12-25

## Directory Layout

```text
Ets2 Mod V2/
├── .github/
│   └── workflows/               # SHA-pinned, zero-inline-Python GitHub Actions (ci, phase-a-release, workshop-spike, osm-speed-audit)
├── assets/
│   └── icons/                   # Checked-in clean-room 276x162 RGB JPEG Workshop & ProMods icons (wheel-bundled)
├── data/                        # Clean-room static registries & extracted baselines (CC BY 4.0; wheel-bundled)
│   ├── baselines/
│   │   └── ets2_1.62_def/       # Extracted ETS2 1.62.3.3 JSON baselines (5 JSON files)
│   ├── curated/                 # Tier 3 curated retail fuel baselines (tier3_fuel_baselines.json, 187 entries)
│   ├── laws/                    # Statutory traffic laws (225 countries/<iso2>.json + speed_audit_allowlist.json w/ 33 bus entries)
│   │   └── countries/           # One JSON file per ISO-2 territory (225 files; 55 audited European Coach files)
│   └── mappings/                # Canonical ETS2 countries (225), ISO-4217 currencies (151), map aliases (119)
├── dist/                        # Git-ignored local/CI build artifacts (workshop trees, local ZIPs, snapshots, receipts)
├── docs/                        # Maintainer & user documentation (ARCHITECTURE, CLI_REFERENCE, USER_GUIDE, WORKSHOP_PUBLISHING)
├── scripts/                     # Standalone maintainer scripts (generate_icons.py, local_workshop_sync.{ps1,cmd})
├── src/
│   └── ets2_realism/            # Main Python 3.12+ package (MIT; 97 .py modules across 12 subpackages + paths.py)
│       ├── __init__.py          # Package version (__version__ from importlib.metadata)
│       ├── py.typed             # PEP 561 inline typing marker
│       ├── paths.py             # Stdlib-only leaf: bundled resource resolution & Steam/ETS2 discovery
│       ├── audit/               # Quarantined read-only OSM/coach speed-drift advisory, taint scanner & workflow summary
│       ├── baseline/            # Clean-room ETS2 1.62+ baseline extractor, 6-domain diff & atomic refresh engine
│       ├── cli/                 # Modular top-of-DAG CLI (__init__, __main__, _common, 9 *_cmd.py)
│       ├── fetch/               # Hardened HTTPS transport & 3-tier concurrent FX/fuel collectors
│       ├── merge/               # Offline ProMods companion builder & 5-stage local map-combo auto-composer
│       ├── normalize/           # Pure offline FX cross-validation, fuel bounds, lockfile & totem classification/formatting
│       ├── package/             # Core Workshop/ZIP packager, Zero-DDS totem compiler, metadata & icons
│       ├── publish/             # Phase A/B release orchestrator, anomaly gate, VDF/TOTP/SteamCMD, selective ledger & local sync
│       ├── registry/            # 225-territory law loader, dynamic zoneinfo DST resolver & v1 snapshot contract
│       ├── sii/                 # Span-preserving SII/SUI lexer, SiiDocument, format.py, typed models & hygiene
│       ├── validate/            # Independent single-pass Offline SCS Workshop Validator & 13 baseline-driven ETS2R-INV-* rules
│       └── vfs/                 # Read-only HashFS v1/v2, ZIP, directory readers, CityHash64 & lazy VfsStack
├── state/                       # Versioned pipeline state (prices.lock.json wheel-bundled; published.json)
├── tests/                       # Pytest suite (test_*.py modules + conftest.py + _fixtures.py)
├── CHANGELOG_SUMMER.md          # Rolling Summer Core Edition changelog
├── CHANGELOG_WINTER.md          # Rolling Winter Core Edition changelog
├── CONTRIBUTING.md              # Clean-room contributor & licensing guidelines
├── LICENSE                      # Dual-license terms (MIT code / CC BY 4.0 data)
├── README.md                    # Project overview, Coach policy link, standalone quickstart & CI overview
├── pyproject.toml               # Hatchling build, _ets2_realism_data wheel includes, ruff, basedpyright, pytest, coverage
└── uv.lock                      # Locked dependency graph (zero new deps in v2.0; audited for zero GPL/LGPL/AGPL packages)
```

## Directory Purposes

**`src/ets2_realism/`:**
- Purpose: Core MIT-licensed Python 3.12+ application package (`ets2-country-realism`).
- Contains: `paths.py`, `__init__.py`, `py.typed`, and 12 strictly layered subpackages totaling 97 Python modules.
- Key files: `src/ets2_realism/__init__.py`, `src/ets2_realism/paths.py`, `src/ets2_realism/py.typed`.

**`src/ets2_realism/cli/`:**
- Purpose: Top-of-DAG command-line interface parsing 9 subcommand groups and translating domain results/exceptions/gates to stdout/stderr and exit codes (`0`/`1`/`2`).
- Contains: `__init__.py`, `__main__.py`, `_common.py`, and 9 domain registrars (`vfs_cmd.py`, `baseline_cmd.py`, `registry_cmd.py`, `package_cmd.py`, `validate_cmd.py`, `publish_cmd.py`, `fetch_cmd.py`, `compose_cmd.py`, `audit_cmd.py`).
- Key files: `src/ets2_realism/cli/__init__.py`, `src/ets2_realism/cli/_common.py`, `src/ets2_realism/cli/baseline_cmd.py` (5-point readiness checklist & transactional `--verify-build`), `src/ets2_realism/cli/publish_cmd.py` (7 `publish` subcommands), `src/ets2_realism/cli/audit_cmd.py` (sole importer of `ets2_realism.audit`).

**`src/ets2_realism/vfs/`:**
- Purpose: Clean-room read-only virtual filesystem supporting ETS2 HashFS v1/v2, ZIP/SCS, directories, and protected archive detection.
- Contains: `__init__.py`, `cityhash.py`, `dir_archive.py`, `hashfs.py`, `stack.py`, `types.py`, `zip_archive.py` (7 modules).
- Key files: `src/ets2_realism/vfs/stack.py`, `src/ets2_realism/vfs/hashfs.py`, `src/ets2_realism/vfs/types.py`.

**`src/ets2_realism/sii/`:**
- Purpose: Span-preserving structural SII/SUI parsing, surgical batched edits, canonical formatting, typed domain wrappers, and SCS hygiene checks.
- Contains: `__init__.py`, `lexer.py`, `document.py`, `format.py`, `hygiene.py`, `country.py`, `speed_limits.py`, `sign_board.py`, `localization.py` (9 modules).
- Key files: `src/ets2_realism/sii/document.py`, `src/ets2_realism/sii/lexer.py`, `src/ets2_realism/sii/format.py`, `src/ets2_realism/sii/hygiene.py`.

**`src/ets2_realism/baseline/`:**
- Purpose: Clean-room extraction of ETS2 1.62+ JSON baselines (including stripped-root HashFS v2 `dlc_*.scs` probing), 6-domain semantic drift diffing, and guarded sibling-staged atomic baseline refresh.
- Contains: `__init__.py`, `extractor.py`, `models.py`, `diff.py`, `refresh.py` (5 modules).
- Key files: `src/ets2_realism/baseline/extractor.py`, `src/ets2_realism/baseline/diff.py`, `src/ets2_realism/baseline/refresh.py`, `src/ets2_realism/baseline/models.py`.

**`src/ets2_realism/normalize/`:**
- Purpose: Pure offline FX cross-validation, fuel EUR/L bounds and circuit breakers, lockfile staleness evaluation, currency registry loading, and fuel totem board classification/formatting.
- Contains: `__init__.py`, `currencies.py`, `fuel.py`, `fx.py`, `lockfile.py`, `models.py`, `totem_catalog.py`, `totem_format.py` (8 modules).
- Key files: `src/ets2_realism/normalize/fuel.py`, `src/ets2_realism/normalize/fx.py`, `src/ets2_realism/normalize/lockfile.py`, `src/ets2_realism/normalize/totem_catalog.py`, `src/ets2_realism/normalize/totem_format.py`.

**`src/ets2_realism/registry/`:**
- Purpose: Canonical 225-territory law registry loading, dynamic `zoneinfo` seasonal DST timezone computation, and frozen `RealismSnapshot` v1 compilation/verification.
- Contains: `__init__.py`, `loader.py`, `models.py`, `snapshot.py`, `timezone.py` (5 modules).
- Key files: `src/ets2_realism/registry/snapshot.py`, `src/ets2_realism/registry/timezone.py`, `src/ets2_realism/registry/loader.py`.

**`src/ets2_realism/fetch/`:**
- Purpose: Online concurrent FX and 3-tier fuel collection over hardened HTTPS transport (`_HostLimitedTransport`, SSRF host allowlists, secret redaction, XXE-safe XML).
- Contains: `__init__.py`, `pipeline.py`, `http.py`, `fx.py`, `ec_bulletin.py`, `national.py`, `global_tier1.py`, `tier2_portals.py`, `_html.py`, `_parsing.py`, `models.py` (11 modules).
- Key files: `src/ets2_realism/fetch/pipeline.py`, `src/ets2_realism/fetch/http.py`, `src/ets2_realism/fetch/tier2_portals.py`.

**`src/ets2_realism/package/`:**
- Purpose: Deterministic synthesis of Summer/Winter Core Workshop trees, local ZIPs, Option 4b Zero-DDS fuel sign boards (460 boards), 43 locale modules, manifests, descriptions (including Coach policy callouts), and icons.
- Contains: `__init__.py`, `builder.py`, `synthesize.py`, `totems.py`, `metadata.py`, `icons.py` (6 modules).
- Key files: `src/ets2_realism/package/builder.py`, `src/ets2_realism/package/totems.py`, `src/ets2_realism/package/synthesize.py`, `src/ets2_realism/package/metadata.py`.

**`src/ets2_realism/validate/`:**
- Purpose: Package-independent single-pass Offline SCS Workshop Validator enforcing SCS Uploader error/warning codes (`00001`–`00010`, `WARN 00001`/`00002`) and 13 baseline-driven clean-room realism invariants.
- Contains: `__init__.py`, `workshop.py`, `_manifest.py`, `_contents.py`, `invariants.py`, `models.py` (6 modules).
- Key files: `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/validate/_contents.py`, `src/ets2_realism/validate/invariants.py`.

**`src/ets2_realism/merge/`:**
- Purpose: 100% offline ProMods companion builder and 5-stage local map-combo patch composer with schema-enforced field ownership.
- Contains: `__init__.py`, `compose.py`, `policy.py`, `scanner.py`, `load_order.py`, `aliases.py`, `promods_builder.py`, `promods_discovery.py`, `promods_fuel.py`, `hardcoded_totems.py` (10 modules).
- Key files: `src/ets2_realism/merge/compose.py`, `src/ets2_realism/merge/policy.py`, `src/ets2_realism/merge/promods_builder.py`.

**`src/ets2_realism/publish/`:**
- Purpose: Phase A diff-gated release orchestration, Core-vs-Extended anomaly gating, strict 4-key update VDF & `dir`/`zip` staging, zero-dependency 5-char Steam Guard TOTP, sanitized SteamCMD runner (`totp`/`config_vdf`/`cached_login`), selective per-edition ledger finalization, 1-command local SteamCMD bundle sync, changelog generation, and GitHub Actions summary/alert-issue formatting.
- Contains: `__init__.py`, `release.py`, `gate.py`, `vdf.py`, `totp.py`, `steamcmd.py`, `ledger.py`, `local_sync.py`, `changelog.py`, `workflow_summary.py` (10 modules).
- Key files: `src/ets2_realism/publish/release.py`, `src/ets2_realism/publish/gate.py`, `src/ets2_realism/publish/vdf.py`, `src/ets2_realism/publish/totp.py`, `src/ets2_realism/publish/steamcmd.py`, `src/ets2_realism/publish/ledger.py`, `src/ets2_realism/publish/local_sync.py`, `src/ets2_realism/publish/workflow_summary.py`.

**`src/ets2_realism/audit/`:**
- Purpose: Quarantined read-only OSM speed-limit drift advisory (including `maxspeed:coach` Taginfo/Overpass probing), clean-room license-taint scanning, and isolated audit workflow summary rendering.
- Contains: `__init__.py`, `osm_speeds.py`, `overpass.py`, `taint.py`, `workflow_summary.py`, `models.py` (6 modules).
- Key files: `src/ets2_realism/audit/osm_speeds.py`, `src/ets2_realism/audit/overpass.py`, `src/ets2_realism/audit/taint.py`, `src/ets2_realism/audit/workflow_summary.py`.

**`data/`:**
- Purpose: CC BY 4.0 clean-room static registries, mappings, curated Tier 3 baselines, and extracted ETS2 1.62 JSON baselines; bundled into `_ets2_realism_data` in wheels.
- Contains: `baselines/ets2_1.62_def/*.json` (5 files), `curated/tier3_fuel_baselines.json` (187 entries), `laws/countries/<iso2>.json` (225 files, including audited M3 Class III touring-coach Summer/Winter limits across 36 Vanilla+DLC + 20 European ProMods = 55 unique EU files), `laws/speed_audit_allowlist.json` (including 33 clean-room `bus` rationales), `mappings/ets2_countries.json` (225 countries), `mappings/currencies.json` (151 currencies), `mappings/country_aliases.json` (119 aliases).
- Key files: `data/baselines/ets2_1.62_def/manifest.json`, `data/laws/speed_audit_allowlist.json`, `data/mappings/ets2_countries.json`, `data/mappings/country_aliases.json`, `data/curated/tier3_fuel_baselines.json`.

**`state/`:**
- Purpose: Version-controlled mutable pipeline state updated by weekly fetch and release/local-sync runs.
- Contains: `prices.lock.json` (read-only wheel-bundled price lockfile) and `published.json` (canonical SHA-256 and ISO-week release ledger).
- Key files: `state/prices.lock.json`, `state/published.json`.

**`assets/icons/`:**
- Purpose: Checked-in clean-room `276x162` RGB JPEG Workshop and ProMods icons (wheel-bundled into `_ets2_realism_data/assets/icons`).
- Contains: `summer.jpg`, `winter.jpg`, `promods_summer.jpg`, `promods_winter.jpg`.
- Key files: `assets/icons/summer.jpg`, `assets/icons/winter.jpg`.

**`tests/`:**
- Purpose: Offline-first Pytest test suite verifying AST isolation walls, VFS/SII primitives, baseline diff/refresh, 55-country Coach speed invariants, registry contracts, fetch/normalize logic, packaging, validation, merge/compose, Phase A/B publishing (`gate`, `vdf`, `totp`, `steamcmd`, `ledger`, `local_sync`, workflow contracts), wheel packaging, doc sync, and opt-in live/local markers.
- Contains: `test_*.py` modules, `conftest.py` (SHA-256-guarded session fixtures), and `_fixtures.py`.
- Key files: `tests/conftest.py`, `tests/_fixtures.py`, `tests/test_cli_scaffold.py`, `tests/test_baseline_diff_refresh.py`, `tests/test_coach_speed_limits.py`, `tests/test_publish_gate.py`, `tests/test_publish_steamcmd.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_ledger.py`, `tests/test_publish_workflow.py`, `tests/test_license_taint_gate.py`, `tests/test_wheel_packaging.py`, `tests/test_docs_sync.py`.

**`docs/` & `scripts/`:**
- Purpose: User/maintainer documentation (`docs/`) and standalone maintainer/local-sync scripts (`scripts/`).
- Contains: `docs/ARCHITECTURE.md`, `docs/CLI_REFERENCE.md`, `docs/USER_GUIDE.md` (including Section 7 Coach `bus` Speed-Limit Policy), `docs/WORKSHOP_PUBLISHING.md` (local-first `cached_login` + Task Scheduler + opt-in Cloud Phase B + dormant `workshop-sandbox` runbook), `scripts/generate_icons.py`, `scripts/local_workshop_sync.ps1`, `scripts/local_workshop_sync.cmd` (plus gitignored `scripts/local_workshop_sync.local.json`).
- Key files: `docs/CLI_REFERENCE.md`, `docs/WORKSHOP_PUBLISHING.md`, `scripts/local_workshop_sync.ps1`, `scripts/generate_icons.py`.

**`.github/workflows/`:**
- Purpose: Automated CI, 4-job opt-in Phase A→B weekly release, dormant hidden-item Workshop spike, and monthly OSM drift audit pipelines.
- Contains: `ci.yml`, `phase-a-release.yml`, `workshop-spike.yml`, `osm-speed-audit.yml`.
- Key files: `.github/workflows/ci.yml`, `.github/workflows/phase-a-release.yml`, `.github/workflows/workshop-spike.yml`, `.github/workflows/osm-speed-audit.yml`.

## Key File Locations

**Entry Points:**
- `src/ets2_realism/cli/__init__.py`: Root CLI parser (`build_parser()`) and `main()` console script target (`ets2-realism`).
- `src/ets2_realism/cli/__main__.py`: Module entrypoint (`python -m ets2_realism.cli`).
- `scripts/local_workshop_sync.cmd` & `scripts/local_workshop_sync.ps1`: Zero-cloud-secret Windows local SteamCMD Workshop sync launchers (double-click or Task Scheduler `-NoPause`).
- `scripts/generate_icons.py`: Standalone maintainer script for regenerating `assets/icons/*.jpg`.

**Configuration:**
- `pyproject.toml`: Package metadata (`ets2-country-realism` `1.1.0`), Hatchling wheel `_ets2_realism_data` force-includes, Ruff, strict Basedpyright, Pytest markers, and `sysmon` line coverage config.
- `uv.lock`: Reproducible locked dependency graph (audited for zero copyleft packages).
- `.gitignore` / `.gitattributes`: Ignored generated directories (`dist/`, `build/`, `out/`, `.agents/`, `.venv/`, `scripts/local_workshop_sync.local.json`) and line-ending rules.

**Core Logic:**
- `src/ets2_realism/paths.py`: Stdlib-only leaf for bundled resource resolution and cross-platform Steam/ETS2 discovery.
- `src/ets2_realism/vfs/stack.py`: Priority-ordered multi-layer `VfsStack` overlay engine.
- `src/ets2_realism/sii/document.py`: Span-preserving `SiiDocument` with batched `apply_edits()`.
- `src/ets2_realism/baseline/diff.py` & `src/ets2_realism/baseline/refresh.py`: 6-domain ETS2 patch drift detector and guarded sibling-staged atomic baseline refresher.
- `src/ets2_realism/registry/snapshot.py`: Frozen `RealismSnapshot` v1 builder and `SHA256SUMS.txt` verifier.
- `src/ets2_realism/fetch/pipeline.py`: 6-stage concurrent FX and 3-tier fuel collector.
- `src/ets2_realism/package/builder.py` & `src/ets2_realism/package/totems.py`: Core edition packager and Option 4b Zero-DDS totem compiler.
- `src/ets2_realism/validate/workshop.py` & `src/ets2_realism/validate/invariants.py`: Independent single-pass Offline SCS Workshop Validator and baseline-driven realism invariants.
- `src/ets2_realism/merge/compose.py` & `src/ets2_realism/merge/policy.py`: 5-stage local map-combo auto-composer and `FieldOwnershipPolicy`.
- `src/ets2_realism/publish/{release,gate,vdf,totp,steamcmd,ledger,local_sync,workflow_summary}.py`: Phase A/B release orchestrator, Core-vs-Extended anomaly gate, strict 4-key VDF + TOTP + sanitized SteamCMD runner, selective ledger finalizer, local sync orchestrator, and workflow summary/alert renderers.

**Testing:**
- `tests/conftest.py` & `tests/_fixtures.py`: Session-scoped SHA-256-guarded read-only Core edition and baseline fixtures.
- `tests/test_cli_scaffold.py`: AST DAG isolation walls (including `baseline/`), `paths.py` stdlib-only check, CLI order/seams, and zero-GPL lockfile audit.
- `tests/test_baseline_diff_refresh.py`: Synthetic ETS2 `1.63.0.0` + Ireland DLC + stripped-root HashFS v2 diff, 5-point readiness checklist, and transactional `--verify-build` refresh tests.
- `tests/test_coach_speed_limits.py`: 225-country Coach invariants, 55-country European statutory pin assertions, SII synthesis, and taint tests.
- `tests/test_publish_gate.py`, `tests/test_publish_steamcmd.py`, `tests/test_publish_ledger.py`, `tests/test_publish_local_sync.py`: Offline unit/integration tests for anomaly gating, 4-key VDF, 5-char TOTP, `totp`/`config_vdf`/`cached_login` SteamCMD runner, selective ledger finalization, local sync, and Windows launcher contracts.
- `tests/test_publish_workflow.py`: Universal 40-char SHA pinning, zero inline Python, zero `${{ }}` `run:` interpolation, and job-scoped secret isolation across all 4 workflows.
- `tests/test_license_taint_gate.py`: Clean-room taint enforcement across data, snapshots, changelogs, and built packages.
- `tests/test_wheel_packaging.py`: Standalone wheel `_ets2_realism_data` packaging and external-CWD execution tests.
- `tests/test_docs_sync.py`: Automated `docs/CLI_REFERENCE.md` parity against live `build_parser()`.
- `tests/test_live_canaries.py`: Opt-in `@pytest.mark.live_network` upstream endpoint canaries (deselected by default).

## Naming Conventions

**Files:**
- Python modules: `snake_case.py` (e.g., `local_sync.py`, `promods_builder.py`, `totem_format.py`).
- Private internal helper modules inside a subpackage: leading underscore `_snake_case.py` (e.g., `cli/_common.py`, `fetch/_html.py`, `fetch/_parsing.py`, `validate/_contents.py`, `validate/_manifest.py`, `tests/_fixtures.py`).
- CLI domain registrars: `<domain>_cmd.py` exporting `register_<domain>_parser()` (e.g., `cli/baseline_cmd.py`, `cli/publish_cmd.py`, `cli/audit_cmd.py`).
- Test modules: `test_<subsystem>_<topic>.py` or `test_<feature>.py` (e.g., `tests/test_baseline_diff_refresh.py`, `tests/test_coach_speed_limits.py`, `tests/test_publish_local_sync.py`).
- Statutory law files: lowercase ISO-2 code `data/laws/countries/<iso2>.json` (e.g., `data/laws/countries/de.json`, `data/laws/countries/gb.json`).
- Generated release archives & receipts:
  - Core local ZIPs: `ETS2_Country_Realism_Core_{Summer|Winter}.zip`
  - Combo patches: `zz_ETS2_Realism_ComboPatch_{Summer|Winter}.scs`
  - Snapshots: `realism-snapshot-{summer|winter}.json` + `SHA256SUMS.txt`
  - Sanitized SteamCMD receipts: `dist/receipts/{summer,winter}-receipt.json` or `dist/receipts/workshop-spike-receipt.json`

**Directories:**
- Python packages: short lowercase single-word nouns (`vfs/`, `sii/`, `baseline/`, `normalize/`, `registry/`, `fetch/`, `package/`, `validate/`, `merge/`, `publish/`, `audit/`, `cli/`).
- Bundled wheel sibling namespace: `_ets2_realism_data/` mirroring repo-relative paths (`data/laws`, `data/mappings`, `data/curated`, `data/baselines/ets2_1.62_def`, `assets/icons`, `state/prices.lock.json`).
- Workshop output trees: `dist/workshop/{summer|winter}/universal/...` with root `versions.sii`.

## Where to Add New Code

**New CLI Subcommand:**
- Domain registrar: Add a subcommand inside the matching `src/ets2_realism/cli/<domain>_cmd.py` (or create a new `<domain>_cmd.py` and register it in `src/ets2_realism/cli/__init__.py:build_parser()`).
- Shared flags/output helpers: Reuse `src/ets2_realism/cli/_common.py` (`add_registry_path_args`, `_emit_text_output`, `_write_bytes_atomic`).
- Documentation & tests: Update `docs/CLI_REFERENCE.md` (enforced by `tests/test_docs_sync.py`), update `tests/test_cli_scaffold.py` (subcommand order & seams), and add command-specific tests.
- Rule: Never import `ets2_realism.audit` outside `src/ets2_realism/cli/audit_cmd.py`.

**New ETS2 Baseline Drift Check or Refresh Behavior:**
- Core logic: Add pure archive extraction/probing to `src/ets2_realism/baseline/extractor.py`, 6-domain diff rules to `src/ets2_realism/baseline/diff.py`, and atomic staging logic to `src/ets2_realism/baseline/refresh.py`.
- Cross-layer readiness or build verification: Keep imports of `normalize`, `registry`, `package`, and `validate` strictly inside `src/ets2_realism/cli/baseline_cmd.py` (`_run_registry_readiness_check`, `_run_verify_build_smoke`) to respect the `baseline/` AST DAG wall.
- Tests: Add synthetic HashFS v2 offline tests in `tests/test_baseline_diff_refresh.py` or `tests/test_baseline_extractor.py`.

**New Phase A/B Workshop Publishing Primitive or Workflow Formatter:**
- Implementation: Place anomaly rules in `src/ets2_realism/publish/gate.py`, VDF/staging rules in `src/ets2_realism/publish/vdf.py`, SteamCMD runner behavior in `src/ets2_realism/publish/steamcmd.py`, selective ledger logic in `src/ets2_realism/publish/ledger.py`, local bundle sync in `src/ets2_realism/publish/local_sync.py`, and GitHub Actions summary/PR/alert-issue renderers in `src/ets2_realism/publish/workflow_summary.py`.
- Re-exports & CLI: Export in strict Ruff `RUF022` order in `src/ets2_realism/publish/__init__.py` and wire flags in `src/ets2_realism/cli/publish_cmd.py`.
- Tests & docs: Add offline tests in `tests/test_publish_{gate,steamcmd,ledger,local_sync,workflow}.py` and update `docs/CLI_REFERENCE.md` + `docs/WORKSHOP_PUBLISHING.md`.
- Rule: Never accept Steam credentials as CLI argv flags, never import `fetch/`/`merge/`/`audit/`/`httpx`/`openpyxl` in `publish/`, and pin all GitHub Actions in `.github/workflows/` to 40-char commit SHAs.

**New Fuel or FX Data Collector:**
- Implementation: Place Tier 1 EU national fetchers in `src/ets2_realism/fetch/national.py`, global Tier 1 APIs in `src/ets2_realism/fetch/global_tier1.py`, guarded Tier 2 portals in `src/ets2_realism/fetch/tier2_portals.py`, and wire precedence into `src/ets2_realism/fetch/pipeline.py` (`_FEED_PRECEDENCE`).
- Transport: Use `create_http_client()` / `fetch_bytes()` / `validate_https_url()` from `src/ets2_realism/fetch/http.py` with explicit HTTPS host allowlists.
- Tests: Add mocked offline unit tests in `tests/test_fetch_*.py` and optional `@pytest.mark.live_network` probes in `tests/test_live_canaries.py`.

**New Normalization, FX, or Fuel Pricing Rule:**
- Implementation: Add pure offline logic to `src/ets2_realism/normalize/{fx,fuel,lockfile,currencies,totem_catalog,totem_format}.py` and update Pydantic schemas in `src/ets2_realism/normalize/models.py`.
- Tests: Add unit tests in `tests/test_normalize_fx.py`, `tests/test_normalize_fuel.py`, or `tests/test_totem_formatting.py`.
- Rule: Never import `httpx`, `openpyxl`, `fetch`, `registry`, `package`, `validate`, `merge`, `publish`, `audit`, or `cli`.

**New Country Law, Coach Speed Revision, Alias, Currency, or Curated Baseline:**
- Statutory law: Add or edit `data/laws/countries/<iso2>.json` and map in `data/mappings/ets2_countries.json` (CC BY 4.0 clean-room primary statutory sources only; zero OSM/ODbL/CC BY-SA text). Document intentional Tempo-100 / EU-limiter statutory differences in `data/laws/speed_audit_allowlist.json`.
- Map-mod slug alias: Add to `data/mappings/country_aliases.json`.
- Currency / Tier 3 baseline: Update `data/mappings/currencies.json` or `data/curated/tier3_fuel_baselines.json`.
- Verification: Run `tests/test_registry_schema.py`, `tests/test_coach_speed_limits.py`, `tests/test_global_registry_expansion.py`, `tests/test_country_aliases.py`, and `tests/test_license_taint_gate.py`.

**New Package Synthesis or Totem Compilation Feature:**
- Implementation: Add synthesis helpers to `src/ets2_realism/package/{synthesize,totems,metadata,icons,builder}.py`.
- Tests: Add unit tests in `tests/test_package_*.py` or `tests/test_totem_compiler.py`.

**New Validator Check or Realism Invariant:**
- Implementation: Add manifest/icon rules to `src/ets2_realism/validate/_manifest.py`, archive/SII hygiene checks to `src/ets2_realism/validate/_contents.py`, or baseline-driven `ETS2R-INV-*` invariants to `src/ets2_realism/validate/invariants.py`.
- Tests: Add regression tests in `tests/test_validate_workshop.py` and `tests/test_validate_invariants.py`.
- Rule: Keep `validate/` completely independent from `package/`, `merge/`, `normalize/`, `fetch/`, `publish/`, and `audit/`.

**New Map-Combo or ProMods Merge Feature:**
- Implementation: Extend `src/ets2_realism/merge/policy.py` for field ownership rules, `src/ets2_realism/merge/scanner.py` for VFS scanning, `src/ets2_realism/merge/promods_*.py` for ProMods-specific logic, or one of the 5 stages in `src/ets2_realism/merge/compose.py`.
- Tests: Add unit tests in `tests/test_merge_*.py`, `tests/test_compose_local.py`, or `tests/test_promods_*.py`.

**New Quarantined Audit Tool:**
- Implementation: Place under `src/ets2_realism/audit/` and wire CLI commands strictly inside `src/ets2_realism/cli/audit_cmd.py`.
- Tests: Add tests in `tests/test_audit_osm_speeds.py`, `tests/test_license_taint_gate.py`, or `tests/test_workflow_summary.py`.

**Shared Utilities:**
- Bundled paths & Steam/ETS2 discovery: `src/ets2_realism/paths.py` (stdlib-only!).
- SII scalar/string formatting: `src/ets2_realism/sii/format.py`.
- Bounded stream reading & path normalization: `src/ets2_realism/vfs/types.py`.
- Atomic file writes & CLI flag registration: `src/ets2_realism/cli/_common.py`.

## Special Directories

**`_ets2_realism_data` (Wheel Sibling Package, configured in `pyproject.toml`):**
- Purpose: Bundles read-only clean-room assets (`data/laws`, `data/mappings`, `data/curated`, `data/baselines/ets2_1.62_def`, `assets/icons`, `state/prices.lock.json`) into built wheels without causing editable-install shadowing inside `src/ets2_realism/`.
- Generated: Yes (assembled at wheel build time via `[tool.hatch.build.targets.wheel.force-include]`).
- Committed: No (source directories `data/`, `assets/icons/`, `state/prices.lock.json` are committed instead).

**`dist/`:**
- Purpose: Local and CI build output directory holding unpacked Workshop trees (`dist/workshop/{summer|winter}/`), local Core ZIPs (`dist/local/`), verified snapshots + `SHA256SUMS.txt` (`dist/snapshots/`), sanitized SteamCMD receipts (`dist/receipts/`), and `release_summary.json` / `fetch_summary.json` / `gate_report.json`.
- Generated: Yes (by `package build`, `publish release`, `publish local-sync`, `fetch`, and CI runs).
- Committed: No (ignored via `.gitignore`).

**`data/` & `state/`:**
- Purpose: Authoritative clean-room inputs (`data/`) and versioned release/pricing state (`state/prices.lock.json`, `state/published.json`).
- Generated: Partially (`data/baselines/ets2_1.62_def/` generated/refreshed by `baseline extract` / `baseline refresh`; `state/*.json` updated by `fetch`, `publish release`, `publish finalize-ledger`, and `publish local-sync`; `data/laws/`, `data/mappings/`, `data/curated/` curated by maintainers).
- Committed: Yes.

**`scripts/local_workshop_sync.local.json`:**
- Purpose: Optional per-workstation local SteamCMD path, username, and Workshop item ID config for `scripts/local_workshop_sync.ps1` (explicitly forbids password, TOTP, and `config_vdf` keys).
- Generated: No (maintainer-created locally).
- Committed: No (explicitly ignored in `.gitignore`).

**`.agents/`:**
- Purpose: Local AI agent reference skills (such as `scs-modding-wiki/` documentation snapshot).
- Generated: No (local reference material).
- Committed: No (explicitly ignored in `.gitignore` and excluded in `pyproject.toml` Ruff config).

**`.planning/` & `.gsd/`:**
- Purpose: GSD project planning, codebase analysis, milestone archives, and execution metadata.
- Generated: Yes (managed by GSD workflows).
- Committed: `.planning/` tracked as planning docs; `.gsd/` contains local harness state with its own `.gitignore`.

**`.venv/`, `.pytest_cache/`, `.ruff_cache/`:**
- Purpose: Local Python 3.12 virtual environment managed by `uv` and tool caches.
- Generated: Yes (managed by `uv`, `pytest`, `ruff`).
- Committed: No (ignored via `.gitignore`).

---

*Structure analysis: 2026-12-25*
