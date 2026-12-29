<!-- generated-by: gsd-doc-writer -->

# CLI Reference (`ets2-realism`)

Complete reference for the `ets2-realism` command-line interface (`ets2_realism.cli:main`, version `2.1.0`, single-sourced from `pyproject.toml`), covering all top-level commands, subcommands, flags, defaults, exit codes, and environment variables.

## Table of Contents

- [Global Invocation & Exit Codes](#global-invocation--exit-codes)
- [Command Overview](#command-overview)
- [`vfs`](#vfs)
  - [`vfs inspect`](#vfs-inspect)
- [`baseline`](#baseline)
  - [`baseline extract`](#baseline-extract)
  - [`baseline diff`](#baseline-diff)
  - [`baseline refresh`](#baseline-refresh)
- [`registry`](#registry)
  - [`registry validate`](#registry-validate)
  - [`registry snapshot`](#registry-snapshot)
  - [`registry snapshot-verify`](#registry-snapshot-verify)
- [`package`](#package)
  - [`package icons`](#package-icons)
  - [`package promods-icons`](#package-promods-icons)
  - [`package build`](#package-build)
  - [`package promods`](#package-promods)
- [`validate`](#validate)
  - [`validate workshop`](#validate-workshop)
  - [`validate local`](#validate-local)
- [`publish`](#publish)
  - [`publish release`](#publish-release)
  - [`publish format-summary`](#publish-format-summary)
  - [`publish gate`](#publish-gate)
  - [`publish steamcmd-prep`](#publish-steamcmd-prep)
  - [`publish steamcmd-run`](#publish-steamcmd-run)
  - [`publish finalize-ledger`](#publish-finalize-ledger)
  - [`publish local-sync`](#publish-local-sync)
  - [`publish smoke-probe`](#publish-smoke-probe)
- [`fetch`](#fetch)
- [`compose-local`](#compose-local)
- [`audit`](#audit)
  - [`audit osm-speeds`](#audit-osm-speeds)
  - [`audit taint`](#audit-taint)
  - [`audit format-summary`](#audit-format-summary)
- [Environment Variables](#environment-variables)

---

## Global Invocation & Exit Codes

### Standalone Installation (Recommended — Runnable from Any Working Directory)

Install `ets2-realism` (Python `>= 3.12`) as a standalone CLI runnable from any directory via [`uv`](https://docs.astral.sh/uv/), `pip`, or a local `.whl`:

```bash
# Recommended: isolated standalone install via uv
uv tool install git+https://github.com/MissionWAR/ets2-country-realism.git

# Alternative: install with pip or from a prebuilt local wheel (.whl)
pip install git+https://github.com/MissionWAR/ets2-country-realism.git
pip install ets2_country_realism-2.1.0-py3-none-any.whl
```

For source checkouts / contributors, run `uv sync --locked` once and invoke commands with `uv run --offline ets2-realism ...` (note: `--offline` restricts `uv` package resolution, not HTTPS requests made by Python in `fetch` or `audit osm-speeds`).

### Bundled Clean-Room Defaults vs. CWD-Relative Write Outputs

- **Read-only clean-room inputs** (`--laws-dir`, `--mappings`, `--baseline-dir`, `--icons-dir`, `--prices-lock`, `--allowlist`, `--aliases`) default to `None` and resolve via `src/ets2_realism/paths.py` in strict precedence order: **`explicit CLI flag > active source checkout > bundled _ets2_realism_data wheel resources`**.
- **Write targets & state files** (`--out-dir`, `--out`, `fetch --lock-path`, `publish release --state`, `--changelogs-dir`, `--report-json`, `--out-md`, `--out-json`) remain strictly relative to your current working directory (or the explicit path you pass).

### Offline vs. Online Invocation

- **Offline commands** (`vfs`, `baseline`, `registry`, `package`, `validate`, `publish`, `compose-local`, `audit taint`, `audit format-summary`, `fetch --seed-offline`, `audit osm-speeds --rules-file`): zero network requests required.

  ```bash
  ets2-realism <COMMAND> [SUBCOMMAND] [OPTIONS]
  # From a source checkout:
  uv run --offline ets2-realism <COMMAND> [SUBCOMMAND] [OPTIONS]
  ```

- **Online commands** (`fetch` for live FX/fuel feeds and `audit osm-speeds` when fetching remote rules/Overpass/Taginfo):

  ```bash
  ets2-realism fetch --lock-path state/prices.lock.json --max-workers 8
  ets2-realism audit osm-speeds --out-md dist/audit/osm_speed_drift_report.md
  ```

### Global Options

| Option | Description |
| --- | --- |
| `--version` | Print `ets2-realism 2.1.0` and exit `0`. |
| `-h`, `--help` | Show root or subcommand help and exit `0`. |

Invoking `ets2-realism` (or any command group without a subcommand) prints usage help and exits `0`.

### Exit Codes

| Code | Meaning |
| --- | --- |
| `0` | Command succeeded (or help/version printed, or clean no-op in `publish release`). |
| `1` | Runtime error, validation failure, out-of-range flag value, checksum mismatch, circuit-breaker error, taint violation, or unacknowledged drift (when `--fail-on-drift` is set). |
| `2` | CLI argument syntax error (missing required option, invalid choice, or conflicting mutually exclusive flags from `argparse`), actionable game-patch drift / `--check-registry` readiness issues in `baseline diff --fail-on-drift`, or anomaly/validator policy block in `publish gate` / `publish local-sync`. |

---

## Command Overview

| Command | Subcommands | Purpose | Network |
| --- | --- | --- | --- |
| `vfs` | `inspect` | Inspect `.scs`/`.zip` archives and unpacked VFS directories | Offline |
| `baseline` | `extract`, `diff`, `refresh` | Extract, diff, verify, and atomically refresh clean-room ETS2 1.62+ baseline JSONs | Offline |
| `registry` | `validate`, `snapshot`, `snapshot-verify` | Validate law registries and export/verify v1 realism snapshots | Offline |
| `package` | `icons`, `promods-icons`, `build`, `promods` | Generate 276×162 icons and build Core or ProMods editions | Offline |
| `validate` | `workshop`, `local` | Run Offline SCS Workshop Validator and 1.62 realism invariants | Offline |
| `publish` | `release`, `format-summary`, `gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`, `local-sync`, `smoke-probe` | Build, validate, anomaly-gate, stage, publish via SteamCMD, locally sync bundles, run read-only Steam Web API smoke probes, finalize selective ledgers, and render workflow summaries | Offline (`steamcmd-run` / `local-sync` invoke local `steamcmd` and optional `gh`; `smoke-probe` and optional `--smoke-probe` perform read-only unauthenticated HTTPS lookups against `api.steampowered.com`) |
| `fetch` | *(direct)* | Collect multi-provider FX rates and Tier 1/Tier 2 fuel prices concurrently | Online (offline with `--seed-offline`) |
| `compose-local` | *(direct)* | Compose an offline `zz_ETS2_Realism_ComboPatch_{Summer\|Winter}.scs` | Offline |
| `audit` | `osm-speeds`, `taint`, `format-summary` | Run quarantined OSM speed-limit drift audits, taint scans, and audit workflow summaries | Online (`osm-speeds`) / Offline (`taint`, `format-summary`) |

---

## `vfs`

Inspect ETS2 VFS archives (HashFS v1/v2 `.scs`, `.zip`, or unpacked directories) layered in priority order.

### `vfs inspect`

Inspect one or more `.scs`/`.zip` archives or unpacked directories ordered from lowest to highest priority.

```bash
ets2-realism vfs inspect PATH [PATH ...] [OPTIONS]
```

| Argument / Option | Type | Default | Description |
| --- | --- | --- | --- |
| `paths` | `Path` (1+ positional) | *(required)* | Archive or directory path(s) ordered from lowest to highest VFS priority. |
| `--prefix` | `str` (repeatable) | `None` (seeds `locale`, `def`, `base`) | Seeded HashFS traversal prefix and output filter prefix. Repeat to pass multiple prefixes. |
| `--limit` | `int` | `20` | Maximum number of sample entry paths to display. |
| `--json` | flag | `False` | Print structured inspection output (`layers`, `entry_count`, `sample_paths`, `diagnostics`) as JSON. |

**Exit behavior:** Returns `0` on success; returns `1` if any input path does not exist or an archive cannot be opened.

**Examples:**

```bash
# Inspect vanilla def.scs and locale.scs filtered to def/country/
ets2-realism vfs inspect \
  "<ETS2_GAME_DIR>/def.scs" \
  "<ETS2_GAME_DIR>/locale.scs" \
  --prefix def/country --limit 30

# Emit JSON diagnostics for a local mod archive
ets2-realism vfs inspect dist/local/ETS2_Country_Realism_Core_Summer.zip --json
```

---

## `baseline`

Extract and verify clean-room JSON baselines (`countries.json`, `speed_limits.json`, `fuel_boards.json`, `locales.json`, `manifest.json`) from a local ETS2 installation.

### `baseline extract`

Extract clean-room ETS2 baseline JSON files from local game archives, or verify existing baseline JSONs with `--check`.

```bash
ets2-realism baseline extract [OPTIONS]
```

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--game-dir` | `Path` | `None` | ETS2 install directory. Precedence via `paths.py`: `--game-dir` > `ETS2_GAME_DIR` > cross-platform Steam auto-discovery (`winreg` + `libraryfolders.vdf` bounded to `1 MiB` and rejecting UNC paths, Linux `$XDG_DATA_HOME`/native/Flatpak/Snap, macOS `~/Library/Application Support/Steam`) > platform canonical Steam path. |
| `--out-dir` | `Path` | `data/baselines/ets2_1.62_def` | CWD-relative target directory for extracted clean-room baseline JSON files. |
| `--raw-cache-dir` | `Path` | `None` | Optional external directory outside the repository checkout to dump raw `.sii`/`.sui` files for local testing. Must not lie inside any `ets2-country-realism` checkout and must not equal or overlap `--out-dir`; ignored when `--check` is set. |
| `--check` | flag | `False` | Verify existing baseline JSON files in `--out-dir` match fresh extraction with zero byte diff (does not overwrite files). |

**Exit behavior:** Returns `0` on successful extraction or zero-diff `--check`; returns `1` if `--raw-cache-dir` overlaps `--out-dir`, extraction fails (including protected or unsupported archives), or `--check` detects any mismatch.

**Examples:**

```bash
# Extract baseline JSONs from an explicit ETS2 installation
ets2-realism baseline extract \
  --game-dir "<ETS2_GAME_DIR>" \
  --out-dir data/baselines/ets2_1.62_def

# Verify checked-in baseline JSONs match auto-discovered local ETS2 archives byte-for-byte
ets2-realism baseline extract --check
```

### `baseline diff`

Detect 6-domain ETS2 game-patch drift (`version`, `countries`, `speed_limits`, `fuel_boards`, `locales`, and `dlc_archives` including stripped-root HashFS v2 `dlc_*.scs` probing) between a committed baseline directory and either a local ETS2 installation or an offline candidate baseline directory.

```bash
ets2-realism baseline diff [OPTIONS]
```

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--game-dir` | `Path` | `None` | Local ETS2 install directory to compare against `--baseline-dir` (resolved via `resolve_game_dir()` when both `--game-dir` and `--candidate-baseline-dir` are omitted). **Mutually exclusive with `--candidate-baseline-dir` (returns exit `1` if both are passed).** |
| `--candidate-baseline-dir` | `Path` | `None` | Offline candidate baseline JSON directory to compare against `--baseline-dir` without requiring Steam archives (`dlc_probe_mode: "manifest_fallback"`). **Mutually exclusive with `--game-dir`.** |
| `--baseline-dir` | `Path` | `None` *(bundled `data/baselines/ets2_1.62_def`)* | Reference baseline JSON directory (resolved via `explicit > repo checkout > _ets2_realism_data`). |
| `--check-registry` | flag | `False` | Opt-in deterministic 5-point downstream readiness checklist across `data/mappings/ets2_countries.json`, `data/laws/countries/` (`validate_law_registry()`), exhaustive per-board `normalize/totem_catalog.py` classification, `paths.py` (`DEFAULT_BASELINE_REL` + 5-file `major.minor` migration checklist), and `validate.EXPECTED_CORE_COUNTRY_SLUGS`. |
| `--json` | flag | `False` | Print `BaselineDiffReport` (plus optional `readiness` object) as deterministic sorted JSON to stdout. |
| `--markdown` | `Path` | `None` | Atomically write a deterministic UTF-8 no-BOM LF Markdown drift report (with zero timestamps or host paths) to `PATH`. |
| `--fail-on-drift` | flag | `False` | Return exit code `2` iff at least one `BREAKING` or `ACTION_REQUIRED` drift finding is present, or `--check-registry` reports any readiness issue. Clean runs and `INFO`-only drift return exit `0`. |

**Exit behavior:** Returns `0` on clean or `INFO`-only drift (or whenever `--fail-on-drift` is omitted); returns `2` when `--fail-on-drift` is set and actionable drift (`BREAKING` / `ACTION_REQUIRED`) or enabled `--check-registry` issues exist; returns `1` when both `--game-dir` and `--candidate-baseline-dir` are passed or on any I/O, schema, `ProtectedPayloadError`, or `UnsupportedCompressionError` failure.

**Examples:**

```bash
# Diff auto-discovered local ETS2 install against bundled baseline with 5-point readiness checklist
ets2-realism baseline diff --check-registry --markdown dist/ets2_drift.md --fail-on-drift

# Offline bundle-vs-bundle comparison without local Steam archives
ets2-realism baseline diff \
  --baseline-dir data/baselines/ets2_1.62_def \
  --candidate-baseline-dir /tmp/ets2_1.63_baseline \
  --check-registry \
  --json
```

### `baseline refresh`

Atomically refresh clean-room ETS2 baseline JSON files via sibling temp staging, pre-commit `verify_baseline_bundle()`, optional transactional `--verify-build` smoke testing, Windows-safe per-file `os.replace()` (`manifest.json` last), post-commit verification, and an automatic 5-point downstream readiness checklist. Refuses to write into installed `_ets2_realism_data`, `site-packages`, `dist-packages`, or the `ets2_realism` package tree, and omits raw `.sii`/`.sui` caching entirely.

```bash
ets2-realism baseline refresh [OPTIONS]
```

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--game-dir` | `Path` | `None` | ETS2 install directory (overrides `ETS2_GAME_DIR` and cross-platform Steam auto-discovery via `resolve_game_dir()`). |
| `--out-dir` | `Path` | `None` *(`<repo-root>/data/baselines/ets2_1.62_def`)* | Target clean-room baseline directory. When omitted, resolves strictly via `find_repo_root() / DEFAULT_BASELINE_REL` and fails fast outside an `ets2-country-realism` checkout. Refuses `_ets2_realism_data` / `site-packages` / installed package paths. |
| `--dry-run` | flag | `False` | Extract, diff, run optional `--verify-build` in system temp, and emit the automatic 5-point readiness + 5-file migration checklist without modifying `--out-dir` on disk. |
| `--verify-build` | flag | `False` | Transactional pre-commit gate: compiles both Summer and Winter Core editions (`build_core_edition()`) and validates both Workshop and local ZIP outputs (`validate_workshop_package()` + `validate_local_zip()`) against the staged candidate baseline before swapping files into `--out-dir`. Any build or validator failure aborts with exit `1` leaving `--out-dir` byte-identical. |
| `--json` | flag | `False` | Print `BaselineRefreshResult`, `major_minor_changed`, `migration_checklist`, and `readiness` as deterministic sorted JSON to stdout. |

**Exit behavior:** Returns `0` on `updated`, `bootstrapped`, `noop`, or `dry_run` (including non-blocking `BREAKING` drift updates, while prominently surfacing all findings and the 5-point readiness / 5-file `major.minor` migration checklist); returns `1` on unsafe `--out-dir` targets, omitted `--out-dir` outside a checkout, archive/extraction errors (`ProtectedPayloadError` / `UnsupportedCompressionError`), pre/post-commit verification mismatches, or `--verify-build` failures.

**Examples:**

```bash
# Dry-run preflight with transactional Summer+Winter build and Offline SCS Validator smoke check
ets2-realism baseline refresh --dry-run --verify-build

# Atomically refresh checked-in clean-room baseline JSONs in place with pre-commit verification
ets2-realism baseline refresh --game-dir "<ETS2_GAME_DIR>" --verify-build --json
```

---

## `registry`

Validate canonical per-country realism law records and export or verify deterministic `schema_version=1` realism snapshots.

### `registry validate`

Validate country law JSON files under `data/laws/countries/<iso2>.json` and `ets2_countries.json` mappings against the ETS2 baseline.

```bash
ets2-realism registry validate [OPTIONS]
```

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--laws-dir` | `Path` | `None` *(bundled `data/laws`)* | Directory containing `countries/<iso2>.json` law records (resolved via `explicit > repo checkout > _ets2_realism_data`). |
| `--mappings` | `Path` | `None` *(bundled `data/mappings/ets2_countries.json`)* | Path to the `ets2_countries.json` mapping file. |
| `--baseline-dir` | `Path` | `None` *(bundled `data/baselines/ets2_1.62_def`)* | Directory containing clean-room ETS2 baseline JSON files. |
| `--json` | flag | `False` | Print validation report (`country_count`, `issue_count`, `issues`, `ok`) as JSON. |

**Exit behavior:** Returns `0` when all checks pass (`issue_count == 0`); returns `1` on schema, mapping, or baseline validation errors.

**Examples:**

```bash
ets2-realism registry validate
ets2-realism registry validate --json
```

### `registry snapshot`

Export a deterministic `schema_version=1` realism snapshot JSON file for a single seasonal edition.

```bash
ets2-realism registry snapshot --season {summer,winter} --out PATH [OPTIONS]
```

| Option | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `--season` | `summer` \| `winter` | *(required)* | Seasonal edition to resolve for DST offsets. |
| `--out` | `Path` | *(required)* | CWD-relative output JSON file path for the generated realism snapshot. |
| `--date` | `str` (`YYYY-MM-DD`) | `None` | Optional strict ISO `YYYY-MM-DD` override date for timezone/DST resolution. |
| `--anchor-year` | `int` | `None` *(current UTC year)* | Anchor year (`1970..2100`, via `default_anchor_year()`) used when `--date` is omitted. |
| `--laws-dir` | `Path` | `None` *(bundled `data/laws`)* | Directory containing `countries/<iso2>.json` law records. |
| `--mappings` | `Path` | `None` *(bundled `data/mappings/ets2_countries.json`)* | Path to `ets2_countries.json`. |
| `--baseline-dir` | `Path` | `None` *(bundled `data/baselines/ets2_1.62_def`)* | Directory containing clean-room ETS2 baseline JSON files. |
| `--prices-lock` | `Path` | `None` | Optional explicit path to `state/prices.lock.json` to inject locked live fuel prices into the snapshot (omitted = baseline fuel prices only). |

**Exit behavior:** Returns `0` on success; returns `1` on invalid `--date`, out-of-range `--anchor-year`, or export/validation error.

**Examples:**

```bash
ets2-realism registry snapshot \
  --season summer \
  --prices-lock state/prices.lock.json \
  --out dist/snapshots/realism-snapshot-summer.json
```

### `registry snapshot-verify`

Verify a `schema_version=1` realism snapshot file offline (schema validation, SII hygiene, optional edition check, and `SHA256SUMS.txt` checksum verification).

```bash
ets2-realism registry snapshot-verify SNAPSHOT_PATH [OPTIONS]
```

| Argument / Option | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `snapshot_path` | `Path` (positional) | *(required)* | Path to the `realism-snapshot-{summer,winter}.json` file to verify. |
| `--checksums` | `Path` | `None` | Optional path to `SHA256SUMS.txt`. When omitted, auto-checks a sibling `SHA256SUMS.txt` next to `snapshot_path` if present. |
| `--expected-edition` | `summer` \| `winter` | `None` | Optional expected seasonal edition; fails verification if snapshot edition does not match. |
| `--json` | flag | `False` | Print `SnapshotVerificationResult` as JSON. |

**Exit behavior:** Returns `0` when `result.ok` is true; returns `1` on any schema, hygiene, edition, or checksum failure.

**Examples:**

```bash
ets2-realism registry snapshot-verify \
  dist/snapshots/realism-snapshot-summer.json \
  --checksums dist/snapshots/SHA256SUMS.txt \
  --expected-edition summer
```

---

## `package`

Generate clean-room `276×162` RGB JPEG Workshop icons and compile Vanilla+DLC Core or ProMods Companion packages (both unpacked Steam Workshop roots and deterministic local `.zip` archives).

### `package icons`

Generate clean-room `276×162` RGB JPEG icons for **both** Core (`summer.jpg`, `winter.jpg`) and ProMods (`promods_summer.jpg`, `promods_winter.jpg`) editions.

```bash
ets2-realism package icons [OPTIONS]
```

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--out-dir` | `Path` | `assets/icons` | CWD-relative output directory for Core and ProMods JPEG icons. |

**Exit behavior:** Returns `0` on success; returns `1` on I/O or rendering error.

### `package promods-icons`

Generate clean-room `276×162` RGB JPEG icons for ProMods editions only (`promods_summer.jpg`, `promods_winter.jpg`).

```bash
ets2-realism package promods-icons [OPTIONS]
```

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--out-dir` | `Path` | `assets/icons` | CWD-relative output directory for `promods_summer.jpg` and `promods_winter.jpg`. |

**Exit behavior:** Returns `0` on success; returns `1` on I/O or rendering error.

### `package build`

Build unpacked Steam Workshop roots (`<out-dir>/workshop/{summer,winter}/`) and deterministic local `.zip` Core mods (`<out-dir>/local/ETS2_Country_Realism_Core_{Summer,Winter}.zip`).

```bash
ets2-realism package build [OPTIONS]
```

| Option | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `--edition` | `summer` \| `winter` \| `all` | `all` | Seasonal Core edition(s) to compile. |
| `--out-dir` | `Path` | `dist` | CWD-relative root output directory for `workshop/` and `local/` targets. |
| `--laws-dir` | `Path` | `None` *(bundled `data/laws`)* | Directory containing `countries/<iso2>.json` law records. |
| `--mappings` | `Path` | `None` *(bundled `data/mappings/ets2_countries.json`)* | Path to `ets2_countries.json`. |
| `--baseline-dir` | `Path` | `None` *(bundled `data/baselines/ets2_1.62_def`)* | Directory containing clean-room ETS2 baseline JSON files. |
| `--icons-dir` | `Path` | `None` *(bundled `assets/icons`)* | Directory containing `summer.jpg` and `winter.jpg`. |
| `--prices-lock` | `Path` | `None` *(bundled `state/prices.lock.json`)* | Path to canonical `prices.lock.json` lockfile. |
| `--package-version` | `str` | `None` | Optional explicit `package_version` override (defaults to ISO week of anchor date). |
| `--author` | `str` | `"MissionWAR"` | Mod author string written to `manifest.sii`. |
| `--date` | `str` (`YYYY-MM-DD`) | `None` | Optional strict ISO `YYYY-MM-DD` override date for timezone resolution. |
| `--anchor-year` | `int` | `None` *(current UTC year)* | Anchor year (`1970..2100`, via `default_anchor_year()`) when `--date` is omitted. |

**Exit behavior:** Returns `0` on success; returns `1` on invalid `--date`, out-of-range `--anchor-year`, missing icons/inputs, or build failure.

**Examples:**

```bash
# Build both Summer and Winter Core editions into dist/ from any working directory
ets2-realism package build --out-dir dist

# Build Summer Core only with an explicit package version
ets2-realism package build --edition summer --package-version 1.62-2026.15 --out-dir dist
```

### `package promods`

Build and offline-validate standalone all-in-one ProMods Editions from locally installed ProMods archives (`EU`, `ME`, `MA`, `TGS`). Outputs `<out-dir>/workshop/promods-{summer,winter}/` and `<out-dir>/local/ETS2_Country_Realism_ProMods_{Summer,Winter}.zip`.

```bash
ets2-realism package promods [OPTIONS]
```

| Option | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `--edition` | `summer` \| `winter` \| `all` | `all` | Seasonal ProMods edition(s) to compile. Must be a single season (`summer` or `winter`) when `--snapshot` is passed. |
| `--mod-dir` | `Path` | `None` | ETS2 `mod/` directory containing ProMods def/defmap and assets archives. Resolved via `paths.py`: explicit > `ETS2_MOD_DIR` > cross-platform auto-discovery. |
| `--game-dir` | `Path` | `None` | Optional ETS2 install directory containing vanilla `def.scs` (defaults to bundled clean-room `1.62` baseline). |
| `--out-dir` | `Path` | `dist` | CWD-relative root output directory for `workshop/promods-*` and `local/` outputs. |
| `--snapshot` | `Path` | `None` | Optional offline v1 `realism-snapshot-{summer,winter}.json` path. **Strictly mutually exclusive with `--anchor-year`.** |
| `--checksums` | `Path` | `None` | Optional `SHA256SUMS.txt` manifest path to verify `--snapshot`. |
| `--require-all-packs` | flag | `False` | Fail fast unless EU, ME, MA, and TGS def/defmap plus EU/ME/TGS assets are all present. |
| `--promods-eu` | `Path` | `None` | Explicit ProMods Europe `def` archive path. |
| `--promods-eu-assets` | `Path` | `None` | Explicit ProMods Europe `assets` archive path. |
| `--promods-me` | `Path` | `None` | Explicit ProMods Middle-East `defmap` archive path. |
| `--promods-me-assets` | `Path` | `None` | Explicit ProMods Middle-East `assets` archive path. |
| `--promods-ma` | `Path` | `None` | Explicit ProMods Maghreb `defmap` archive path. |
| `--promods-ma-assets` | `Path` | `None` | Explicit ProMods Maghreb `assets` archive path. |
| `--promods-tgs` | `Path` | `None` | Explicit ProMods The Great Steppe `defmap` archive path. |
| `--promods-tgs-assets` | `Path` | `None` | Explicit ProMods The Great Steppe `assets` archive path. |
| `--laws-dir` | `Path` | `None` *(bundled `data/laws`)* | Directory containing `countries/<iso2>.json` law records (used when `--snapshot` is omitted). |
| `--mappings` | `Path` | `None` *(bundled `data/mappings/ets2_countries.json`)* | Path to `ets2_countries.json` (used when `--snapshot` is omitted). |
| `--aliases` | `Path` | `None` *(bundled `data/mappings/country_aliases.json`)* | Path to `country_aliases.json` mapping file. |
| `--baseline-dir` | `Path` | `None` *(bundled `data/baselines/ets2_1.62_def`)* | Directory containing clean-room ETS2 baseline JSON files. |
| `--icons-dir` | `Path` | `None` *(bundled `assets/icons`)* | Directory containing `promods_summer.jpg` and `promods_winter.jpg`. |
| `--prices-lock` | `Path` | `None` *(bundled `state/prices.lock.json`)* | Path to canonical `prices.lock.json` (used only when `--snapshot` is omitted). |
| `--package-version` | `str` | `None` | Optional explicit `package_version` override. |
| `--author` | `str` | `"MissionWAR"` | Mod author string written to `manifest.sii`. |
| `--anchor-year` | `int` | `None` *(current UTC year)* | Anchor year (`1970..2100`, via `default_anchor_year()`) for seasonal DST resolution when `--snapshot` is omitted. **Strictly mutually exclusive with `--snapshot`** (fails fast because prebuilt snapshots already embed `anchor_date` and DST offsets). |
| `--json` | flag | `False` | Print `ProModsBuildReport` mapping (`summer`/`winter`) as JSON. |

**Exit behavior:** Returns `0` on success; returns `1` on missing required packs, combining `--snapshot` with `--anchor-year`, out-of-range `--anchor-year`, protected/unsupported archive errors, snapshot verification failures, or build/validation errors.

**Examples:**

```bash
# Auto-discover ProMods packs from ETS2 mod/ directory and build Summer & Winter
ets2-realism package promods \
  --mod-dir "<ETS2_MOD_DIR>" \
  --out-dir dist/promods

# Build Summer ProMods Edition from a verified release snapshot, requiring all 4 regions
ets2-realism package promods \
  --edition summer \
  --mod-dir "<ETS2_MOD_DIR>" \
  --snapshot dist/snapshots/realism-snapshot-summer.json \
  --checksums dist/snapshots/SHA256SUMS.txt \
  --require-all-packs \
  --out-dir dist/promods \
  --json
```

---

## `validate`

Run the independent Offline SCS Workshop Validator (SCS error codes `00001`–`00010`, warnings `WARN 00001`/`00002`, JPEG icon dimensions, `mp_mod_optional: true`, Zero-DDS, locale parity, and `ETS2R-INV-*` invariants).

### `validate workshop`

Validate an unpacked Steam Workshop directory root (`versions.sii` + `universal/`).

```bash
ets2-realism validate workshop TARGET [OPTIONS]
```

| Argument / Option | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `target` | `Path` (positional) | *(required)* | Path to the staged Workshop root directory. |
| `--baseline-dir` | `Path` | `None` *(bundled `data/baselines/ets2_1.62_def`)* | Directory containing clean-room ETS2 baseline JSON files. |
| `--profile` | `core` \| `promods` \| `combo` | `core` | Validation profile matching the package type. |
| `--json` | flag | `False` | Print `ValidationReport` as JSON. |

**Exit behavior:** Returns `0` when `report.ok` is true (zero errors/warnings); returns `1` on any validation issue or read error.

### `validate local`

Validate a standalone local playtest `.zip` (or `.scs`) package archive.

```bash
ets2-realism validate local TARGET [OPTIONS]
```

| Argument / Option | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `target` | `Path` (positional) | *(required)* | Path to the standalone local `.zip`/`.scs` archive. |
| `--baseline-dir` | `Path` | `None` *(bundled `data/baselines/ets2_1.62_def`)* | Directory containing clean-room ETS2 baseline JSON files. |
| `--profile` | `core` \| `promods` \| `combo` | `core` | Validation profile matching the package type. |
| `--json` | flag | `False` | Print `ValidationReport` as JSON. |

**Exit behavior:** Returns `0` when `report.ok` is true; returns `1` on any validation issue or read error.

**Examples:**

```bash
ets2-realism validate workshop dist/workshop/summer
ets2-realism validate local dist/local/ETS2_Country_Realism_Core_Summer.zip
ets2-realism validate local dist/promods/local/ETS2_Country_Realism_ProMods_Summer.zip --profile promods --json
ets2-realism validate local dist/local/zz_ETS2_Realism_ComboPatch_Summer.scs --profile combo
```

---

## `publish`

Run diff-gated Phase A seasonal Core release orchestration, snapshot publishing, changelog generation, sanitized GitHub Actions workflow summary & alert-issue rendering, Core-vs-Extended anomaly gating, strict 4-key SteamCMD staging/execution, selective per-edition ledger finalization, and 1-command local SteamCMD bundle syncing. For step-by-step local Friday upload procedures, Windows Task Scheduler setup, opt-in Cloud Phase B cutover, and optional `workshop-sandbox` hidden-item spike setup, see [WORKSHOP_PUBLISHING.md](WORKSHOP_PUBLISHING.md).

### `publish release`

Build both Summer and Winter Core editions, offline-validate them, compare canonical content hashes against `state/published.json`, emit `dist/snapshots/realism-snapshot-{summer,winter}.json` + `SHA256SUMS.txt` + `dist/release_summary.json`, and generate `CHANGELOG_SUMMER.md` / `CHANGELOG_WINTER.md`.

```bash
ets2-realism publish release [OPTIONS]
```

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--state` | `Path` | `state/published.json` | CWD-relative path to the v1 published release ledger. |
| `--prices-lock` | `Path` | `None` *(bundled `state/prices.lock.json`)* | Path to canonical `prices.lock.json`. |
| `--out-dir` | `Path` | `dist` | CWD-relative output directory for `workshop/`, `local/`, `snapshots/`, and `release_summary.json`. |
| `--changelogs-dir` | `Path` | `.` | CWD-relative output directory for `CHANGELOG_SUMMER.md` and `CHANGELOG_WINTER.md`. |
| `--laws-dir` | `Path` | `None` *(bundled `data/laws`)* | Directory containing `countries/<iso2>.json` law records. |
| `--mappings` | `Path` | `None` *(bundled `data/mappings/ets2_countries.json`)* | Path to `ets2_countries.json`. |
| `--baseline-dir` | `Path` | `None` *(bundled `data/baselines/ets2_1.62_def`)* | Directory containing clean-room ETS2 baseline JSON files. |
| `--icons-dir` | `Path` | `None` *(bundled `assets/icons`)* | Directory containing `summer.jpg` and `winter.jpg`. |
| `--build-date` | `str` (`YYYY-MM-DD`) | `None` (current UTC date) | Optional strict ISO `YYYY-MM-DD` date used for ISO-week `package_version` resolution. |
| `--author` | `str` | `"MissionWAR"` | Mod author string written to `manifest.sii`. |
| `--anchor-year` | `int` | `None` *(build date year / current UTC year)* | Anchor year (`1970..2100`, via `default_anchor_year()`) for seasonal DST resolution. |
| `--write-state` | flag | `False` | Update `--state` ledger file when one or more editions changed. |
| `--force` | flag | `False` | Emit validated changelogs and artifacts even when canonical hashes are unchanged. |
| `--previous-snapshots-dir` | `Path` | `None` | Optional directory containing previous `realism-snapshot-{summer,winter}.json` files for structured changelog diffing. |
| `--json` | flag | `False` | Print `PhaseAReleaseSummary` as JSON. |

**Exit behavior:** Returns `0` on success (including clean no-op when hashes match); returns `1` on invalid `--build-date`, out-of-range `--anchor-year`, missing `--previous-snapshots-dir`, validation error, or pipeline failure.

**Examples:**

```bash
# Dry check against state/published.json without updating the ledger
ets2-realism publish release --out-dir dist --json

# Full release run matching .github/workflows/phase-a-release.yml
ets2-realism publish release \
  --state state/published.json \
  --prices-lock state/prices.lock.json \
  --out-dir dist \
  --changelogs-dir . \
  --previous-snapshots-dir /tmp/prev-snapshots \
  --write-state
```

### `publish format-summary`

Format sanitized GitHub Actions step summary Markdown, release PR handoff/Phase B body Markdown, single-line `GITHUB_OUTPUT` key-value lines, sanitized SteamCMD publish receipt step summaries, or deduplicated `workshop-publish-alert` issue bodies (implemented in quarantined `src/ets2_realism/publish/workflow_summary.py`, replacing inline workflow Python heredocs).

```bash
ets2-realism publish format-summary --mode {step-summary,pr-body,github-output,receipt-summary,alert-issue} [OPTIONS]
```

| Option | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `--mode` | `step-summary` \| `pr-body` \| `github-output` \| `receipt-summary` \| `alert-issue` | *(required)* | Output format to render. `step-summary` reads `--fetch-summary`; `pr-body` reads `--fetch-summary` plus optional Phase B context flags; `github-output` reads `--release-summary`; `receipt-summary` reads one `--receipt`; `alert-issue` renders a sanitized `workshop-publish-alert` body from gate, receipt, finalization, and job-result inputs. |
| `--fetch-summary` | `Path` | `dist/fetch_summary.json` | CWD-relative path to `fetch_summary.json` (accepts both `eu_tier1_feeds_*` and legacy `tier1_feeds_*` counter keys). |
| `--release-summary` | `Path` | `dist/release_summary.json` | CWD-relative path to `PhaseAReleaseSummary` JSON (`github-output` mode). |
| `--receipt` | `Path` (repeatable) | `None` *(single default `dist/receipts/workshop-spike-receipt.json` in `receipt-summary`)* | Repeatable path to `SteamCmdPublishReceipt` JSON for `receipt-summary` (at most one), `pr-body`, or `alert-issue` modes. |
| `--gate-report` | `Path` | `None` | Optional path to `AnomalyGateReport` JSON for `pr-body` or `alert-issue` modes. |
| `--finalization-report` | `Path` | `None` | Optional path to `LedgerFinalizationResult` JSON for `pr-body` or `alert-issue` modes. |
| `--cloud-phase-b` | flag | `False` | Indicate Cloud Phase B publishing was enabled for `pr-body` or `alert-issue` modes. |
| `--summer-job-result` | `str` | `None` | Optional `publish-workshop-summer` job status string for `pr-body` or `alert-issue` modes (prevents pre-receipt job failure from being reported as Cloud Phase B success). |
| `--winter-job-result` | `str` | `None` | Optional `publish-workshop-winter` job status string for `pr-body` or `alert-issue` modes (prevents pre-receipt job failure from being reported as Cloud Phase B success). |
| `--run-url` | `str` | `None` | Optional GitHub Actions workflow run URL for `pr-body` or `alert-issue` modes. |
| `--max-chars` | `int` (`> 0`) | `58000` | Maximum character count for `pr-body` and `alert-issue` line-boundary truncation (safely below GitHub's 65,536-character PR/issue body cap). |
| `--out` | `Path` | `None` *(stdout)* | Optional output file path. Writes atomically (UTF-8 no-BOM LF) unless `--append` is set. |
| `--append` | flag | `False` | Append UTF-8 LF output in place preserving the target file inode (for runner-managed `$GITHUB_STEP_SUMMARY` / `$GITHUB_OUTPUT`). **Requires `--out`.** |

**Behavior & Safety Guarantees:**

- **Missing-file semantics:** In `pr-body` mode, a missing `--fetch-summary` file degrades gracefully, emitting the Maintainer Handoff Checklist (and any optional Phase B status sections) without the `Circuit-Breaker & Staleness Alerts` section. In `step-summary`, `github-output`, and `receipt-summary` modes, missing, unreadable, non-object, or schema-invalid JSON inputs fail fast with exit `1`.
- **Sanitization, allowlisted receipts & rollups:** Inline alert text, gate findings, job results, and allowlisted receipt metadata are sanitized via `_sanitize_markdown_inline()` (neutralizing HTML tags, backticks, pipes, and Markdown link/image brackets). Both `alert-issue` and Phase B `pr-body` modes exclude raw SteamCMD `diagnostics` logs completely, and both `pr-body` and `alert-issue` truncate cleanly on line boundaries at `--max-chars` (`58,000` default). More than 5 `extended_fx_alerts` warnings roll up into one summary bullet, and `stale_tier3_curated` warnings roll up into one territory count bullet.
- **`GITHUB_OUTPUT` injection guard:** Emits exact single-line pairs (`any_changed`, `snapshots_changed`, `summer_changed`, `winter_changed`, `changed_editions`, `force_run`) and rejects any embedded `\r` or `\n` in keys or values (exit `1`).

**Exit behavior:** Returns `0` on success; returns `1` if `--append` is passed without `--out`, if `--mode receipt-summary` receives more than one `--receipt`, if required inputs are missing/corrupt/schema-invalid, or if output validation/writing fails.

**Examples:**

```bash
# Append Phase A fetch summary to GitHub Actions step summary
ets2-realism publish format-summary \
  --mode step-summary \
  --fetch-summary dist/fetch_summary.json \
  --out "$GITHUB_STEP_SUMMARY" \
  --append

# Append release outputs to GITHUB_OUTPUT
ets2-realism publish format-summary \
  --mode github-output \
  --release-summary dist/release_summary.json \
  --out "$GITHUB_OUTPUT" \
  --append

# Append sanitized SteamCMD publish receipt summary to GitHub Actions step summary
ets2-realism publish format-summary \
  --mode receipt-summary \
  --receipt dist/receipts/workshop-spike-receipt.json \
  --out "$GITHUB_STEP_SUMMARY" \
  --append

# Render a sanitized workshop-publish-alert issue body capped at 58,000 chars
ets2-realism publish format-summary \
  --mode alert-issue \
  --gate-report dist/gate_report.json \
  --finalization-report dist/finalization_report.json \
  --receipt dist/receipts/summer-receipt.json \
  --cloud-phase-b \
  --summer-job-result success \
  --winter-job-result failure \
  --run-url "https://github.com/MissionWAR/ets2-country-realism/actions/runs/12345" \
  --out /tmp/publish_alert.md

# Print weekly PR body with optional Phase B reconciliation context
ets2-realism publish format-summary \
  --mode pr-body \
  --fetch-summary dist/fetch_summary.json \
  --gate-report dist/gate_report.json \
  --finalization-report dist/finalization_report.json \
  --cloud-phase-b
```

### `publish gate`

Evaluate `dist/fetch_summary.json`, one or more Offline SCS `ValidationReport` JSONs, optional `state/prices.lock.json`, and optional `dist/release_summary.json` against the Core-vs-Extended publishing anomaly policy (blocking on Core 36 feed outages, Core `±25%` price-spike trips, Core FX error alerts, `> --max-core-fallbacks` live Core fallbacks excluding permanently seeded Tier 3 entries, or any Offline SCS Validator error/warning).

```bash
ets2-realism publish gate [OPTIONS]
```

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--fetch-summary` | `Path` | `dist/fetch_summary.json` | CWD-relative path to UTF-8 no-BOM `fetch_summary.json`. |
| `--validation-report` | `Path` (repeatable) | `None` | Path to an Offline SCS `ValidationReport` JSON file. Repeat for multiple reports; omitting all reports blocks publishing (`exit 2`). |
| `--prices-lock` | `Path` | `None` | Optional path to `state/prices.lock.json` for Core-36 live fallback calibration (excluding permanently seeded Core lockfile sources). |
| `--release-summary` | `Path` | `None` | Optional path to `dist/release_summary.json` to cross-check `validation_ok` for each edition. |
| `--max-core-fallbacks` | `int` | `6` | Maximum allowed live Core-36 runtime fallbacks before blocking (`> 6` of `36` blocks). |
| `--allow-core-anomalies` | flag | `False` | Override Core fetch/price anomaly gate blocks **ONLY** (recording them in `overridden_anomaly_reasons`). **Never** bypasses Offline SCS Workshop Validator errors/warnings (`00001`–`00010`, `WARN 00001`/`00002`), `ETS2R-INV-LICENSE-TAINT`, missing validation reports, or `release_summary` `validation_ok=False`. |
| `--out` | `Path` | `None` *(stdout)* | Optional atomic output file path for text or `--json` report (UTF-8 no-BOM LF). |
| `--json` | flag | `False` | Emit `AnomalyGateReport` as deterministic sorted JSON. |

**Exit behavior:** Returns `0` when publishing is allowed (`report.allow is True`); returns `2` when anomaly or validator policy checks block publishing (`report.allow is False`); returns `1` on missing, BOM-prefixed, corrupt, or schema-invalid JSON or I/O errors.

**Examples:**

```bash
# Evaluate fetch summary + both seasonal validation reports against committed prices.lock.json
ets2-realism publish gate \
  --fetch-summary dist/fetch_summary.json \
  --validation-report dist/validation-summer.json \
  --validation-report dist/validation-winter.json \
  --prices-lock state/prices.lock.json \
  --json \
  --out dist/gate_report.json
```

### `publish steamcmd-prep`

Stage a Workshop payload into `--staging-dir` (`dir` or `zip` layout), re-run Offline SCS Workshop Validation against the staged `contentfolder` under the selected `--profile` (`core` or `promods`, enforcing `0` errors and `0` warnings), convert `--changelog` into a sanitized `<= 8,000`-byte plain-text changenote, and write a strict 4-key Steamworks update `workshop.vdf` (`appid "227300"`, positive `publishedfileid`, `contentfolder`, `changenote`; omitting `title`/`description`/`previewfile`/`visibility`) strictly outside `--staging-dir`.

```bash
ets2-realism publish steamcmd-prep --edition {summer,winter} --publishedfileid ID --source-dir PATH --staging-dir PATH --vdf-out PATH --changelog PATH [OPTIONS]
```

| Option | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `--edition` | `summer` \| `winter` | *(required)* | Seasonal edition to stage (`summer` or `winter`). |
| `--profile` | `core` \| `promods` | `core` | Offline SCS Workshop Validator profile enforced on `--staging-dir` and recorded on `PreparedSteamCmdUpload` (`core` for Vanilla+DLC Core editions; `promods` for ProMods Companion editions). |
| `--publishedfileid` | `int` (`> 0`) | *(required)* | Target Steam Workshop `PublishedFileID` (strictly rejects `<= 0`). |
| `--source-dir` | `Path` | *(required)* | Source Workshop directory containing `versions.sii` and `universal/`. |
| `--staging-dir` | `Path` | *(required)* | Clean target staging directory that becomes VDF `contentfolder`. |
| `--vdf-out` | `Path` | *(required)* | Output path for strict 4-key `workshop.vdf` (must resolve strictly outside `--staging-dir` to avoid SCS `00003`). |
| `--changelog` | `Path` | *(required)* | UTF-8 no-BOM Markdown changelog file converted to `<= 8,000` UTF-8 bytes of plain text. |
| `--layout` | `dir` \| `zip` | `dir` | Staged Workshop layout: `dir` (`versions.sii` + `universal/`) or `zip` (`versions.sii` + deterministic `universal.zip`). |
| `--baseline-dir` | `Path` | `None` *(bundled `data/baselines/ets2_1.62_def`)* | Directory containing clean-room ETS2 baseline JSON files for Offline SCS Validation. |
| `--out` | `Path` | `None` *(stdout)* | Optional atomic output file path for prep summary or `--json` payload. |
| `--json` | flag | `False` | Emit `PreparedSteamCmdUpload` as deterministic sorted JSON. |

**Exit behavior:** Returns `0` on clean staging, validation, and VDF creation; returns `1` on `publishedfileid <= 0`, VDF path inside `--staging-dir`, symlinks/junctions, BOM/missing `--changelog`, Offline SCS Validation failure (including ProMods trees staged under `--profile core`), or I/O errors.

**Examples:**

```bash
# Stage unpacked Core universal/ layout and write workshop.vdf outside contentfolder
ets2-realism publish steamcmd-prep \
  --edition summer \
  --profile core \
  --publishedfileid 3123456789 \
  --source-dir dist/workshop/summer \
  --staging-dir dist/staging/summer \
  --vdf-out dist/vdf/summer.vdf \
  --changelog CHANGELOG_SUMMER.md \
  --layout dir \
  --json

# Stage a locally compiled ProMods Companion edition under profile=promods
ets2-realism publish steamcmd-prep \
  --edition summer \
  --profile promods \
  --publishedfileid 3846827813 \
  --source-dir dist/promods/summer/workshop \
  --staging-dir dist/staging/promods-summer \
  --vdf-out dist/vdf/promods-summer.vdf \
  --changelog dist/promods/summer-changenote.txt \
  --layout dir \
  --json
```

### `publish steamcmd-run`

Execute a sanitized two-phase SteamCMD Workshop upload (`steamcmd +quit` bootstrap followed by post-bootstrap 5-char TOTP, isolated temp-`HOME` `config_vdf`, or passwordless local `cached_login` `+runscript` upload), unconditionally shredding ephemeral `0600` secret/runscript files in `finally:`, scrubbing secrets from captured output, and persisting a sanitized `SteamCmdPublishReceipt` JSON to `--receipt-out` on both success and failure.

**Security contract:** This subcommand intentionally defines **zero credential CLI flags**; all Steam credentials MUST be supplied via environment variables (`STEAM_USERNAME`, plus `STEAM_PASSWORD` + `STEAM_SHARED_SECRET` for `totp`, `STEAM_CONFIG_VDF` for `config_vdf`, or `STEAM_USERNAME` **only** for `cached_login`). When `GITHUB_ACTIONS=true`, freshly minted TOTP codes are immediately masked via flushed `::add-mask::<code>` lines on stdout before launching SteamCMD.

```bash
ets2-realism publish steamcmd-run --steamcmd PATH --vdf PATH --edition {summer,winter} --publishedfileid ID --receipt-out PATH [OPTIONS]
```

| Option | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `--steamcmd` | `Path` | *(required)* | Path to native `steamcmd` executable (e.g., `steamcmd.sh` or `steamcmd.exe`). |
| `--vdf` | `Path` | *(required)* | Path to strict 4-key `workshop.vdf` generated by `publish steamcmd-prep`. |
| `--edition` | `summer` \| `winter` | *(required)* | Seasonal Core edition being uploaded. |
| `--publishedfileid` | `int` (`> 0`) | *(required)* | Expected target Steam Workshop `PublishedFileID` (verified pre-run, in stdout, and post-run). |
| `--auth-mode` | `totp` \| `config_vdf` \| `cached_login` | `totp` | Auth mode: `totp` (requires `STEAM_USERNAME`, `STEAM_PASSWORD`, `STEAM_SHARED_SECRET`), `config_vdf` (requires `STEAM_USERNAME`, `STEAM_CONFIG_VDF`), or `cached_login` (local passwordless native SteamCMD cache: reads `STEAM_USERNAME` only, preserves native `HOME`/`XDG_DATA_HOME`, runs with `cwd=<steamcmd-dir>`, and emits `steamcmd.exe +login <user>` refresh guidance on expired cache). |
| `--layout` | `dir` \| `zip` | `dir` | Staged Workshop payload layout recorded on the receipt. |
| `--receipt-out` | `Path` | *(required)* | Output path for canonical sanitized `SteamCmdPublishReceipt` JSON (written on both pass and fail). |
| `--temp-root` | `Path` | `None` (`$RUNNER_TEMP` or OS tempdir) | Optional base directory for ephemeral `0600` runscript and isolated `0700` temp `HOME` files. |
| `--release-summary` | `Path` | `None` | Optional `PhaseAReleaseSummary` JSON to auto-populate `--payload-sha256` and `--package-version` for `--edition` when omitted. |
| `--payload-sha256` | `str` | `None` | Optional 64-hex canonical Workshop payload SHA-256 recorded on the receipt. |
| `--package-version` | `str` | `None` | Optional `package_version` recorded on the receipt. |
| `--bootstrap-timeout` | `float` | `180.0` | Timeout in seconds for `steamcmd +quit` self-update bootstrap. |
| `--upload-timeout` | `float` | `300.0` | Timeout in seconds for `steamcmd +runscript` upload. |
| `--smoke-probe` | flag | `False` *(disabled)* | Opt-in read-only unauthenticated Steam Web API post-upload smoke probe (`api.steampowered.com`) confirming live `time_updated` advanced after a confirmed upload (warn-only by default; zero API keys). |
| `--no-smoke-probe` | flag | `True` *(default disabled)* | Explicitly disable the post-upload Steam Web API smoke probe (zero outbound HTTPS requests; incompatible with `--strict-smoke-probe`). |
| `--strict-smoke-probe` | flag | `False` | Hard-fail the publish receipt (`ok=False`, exit `1`) if the post-upload smoke probe is not verified. Implicitly enables `--smoke-probe`; incompatible with `--no-smoke-probe`. |
| `--json` | flag | `False` | Print sanitized `SteamCmdPublishReceipt` JSON to stdout. |

**Exit behavior:** Returns `0` strictly when `receipt.ok is True` (`bootstrap_exit_code == 0`, `exit_code == 0`, explicit `Success.`, non-command-echo `publishedfileid` confirmation, post-run VDF parity, and verified smoke probe when `--strict-smoke-probe` is active); returns `1` on missing required `STEAM_*` environment variables, invalid inputs (including combining `--no-smoke-probe` with `--strict-smoke-probe`), or any failed upload / strict smoke-probe failure (while still persisting `--receipt-out` when SteamCMD was invoked).

**Examples:**

```bash
# Run SteamCMD upload in TOTP mode binding SHA-256 and version from release_summary.json
ets2-realism publish steamcmd-run \
  --steamcmd "$RUNNER_TEMP/steamcmd/steamcmd.sh" \
  --vdf dist/vdf/summer.vdf \
  --edition summer \
  --publishedfileid 3123456789 \
  --auth-mode totp \
  --layout dir \
  --release-summary dist/release_summary.json \
  --receipt-out dist/receipts/summer-receipt.json
```

### `publish finalize-ledger`

Selectively advance `state/published.json` (and optionally promote candidate `CHANGELOG_{SUMMER,WINTER}.md` files) strictly for editions whose `--receipt` JSON has confirmed `ok == True` with matching `payload_sha256`/`package_version` (enabling idempotent partial-publish recovery when one seasonal edition fails), or promote verified Phase A candidate editions directly when `--phase-a-handoff` is enabled without receipts.

```bash
ets2-realism publish finalize-ledger [OPTIONS]
```

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--state` | `Path` | `state/published.json` | CWD-relative path to the v1 published release ledger. |
| `--release-summary` | `Path` | `dist/release_summary.json` | CWD-relative path to `PhaseAReleaseSummary` JSON (carrying per-edition `candidate_state`). |
| `--receipt` | `Path` (repeatable) | `None` | Repeatable path to per-edition `SteamCmdPublishReceipt` JSON files (omitting all receipts runs a safe no-op check unless `--phase-a-handoff` is set). |
| `--write-state` | flag | `False` | Atomically update `--state` when `ledger_changed is True`. |
| `--phase-a-handoff` | flag | `False` | Promote candidate Phase A changed editions and symlink-safe changelogs directly without SteamCMD receipts (opt-in-off Cloud Phase B mode). **Mutually exclusive with `--receipt` (fails fast with exit `1` if any `--receipt` is supplied).** |
| `--changelogs-in-dir` | `Path` | `None` | Optional source directory containing candidate `CHANGELOG_{SUMMER,WINTER}.md` files. **Must be paired with `--changelogs-out-dir`.** |
| `--changelogs-out-dir` | `Path` | `None` | Optional destination directory for selectively promoted `CHANGELOG_{EDITION}.md` files. **Must be paired with `--changelogs-in-dir`.** |
| `--out` | `Path` | `None` *(stdout)* | Optional atomic output file path for text summary or `--json` payload. |
| `--json` | flag | `False` | Emit `LedgerFinalizationResult` as deterministic sorted JSON. |

**Exit behavior:** Returns `0` on successful selective finalization or clean no-op; returns `1` on duplicate edition receipts, combining `--phase-a-handoff` with `--receipt`, stale/mismatched `payload_sha256` or `package_version`, missing `candidate_state`, half-specified changelog directory flags, missing/symlinked source changelogs, or I/O/schema errors (leaving `--state` untouched).

**Examples:**

```bash
# Advance ledger and promote changelogs strictly for confirmed ok=True editions
ets2-realism publish finalize-ledger \
  --state state/published.json \
  --release-summary dist/release_summary.json \
  --receipt dist/receipts/summer.json \
  --receipt dist/receipts/winter.json \
  --write-state \
  --changelogs-in-dir dist/changelogs \
  --changelogs-out-dir . \
  --json

# Promote verified Phase A candidates when Cloud Phase B is disabled
ets2-realism publish finalize-ledger \
  --state state/published.json \
  --release-summary dist/release_summary.json \
  --phase-a-handoff \
  --write-state \
  --changelogs-in-dir dist/changelogs \
  --changelogs-out-dir . \
  --json
```

### `publish local-sync`

Zero-cloud-secret 1-command local SteamCMD Workshop updater (`src/ets2_realism/publish/local_sync.py` + `src/ets2_realism/publish/promods_sync.py`): defaults to Core-only (`--sync-scope core`), downloading the latest green `phase-a-release-bundle` via `gh` CLI (or reading a local `--bundle-dir`), running fresh local Offline SCS Workshop validation and the Core-vs-Extended anomaly gate, skipping already-synced editions idempotently against local `state/published.json` (unless `--force` is passed), uploading targeted changed editions sequentially (`summer` then `winter`) using passwordless native `cached_login`, selectively updating `state/published.json`, `state/prices.lock.json`, and `CHANGELOG_{EDITION}.md`, and optionally staging/commits/pushes strictly allowlisted Core release files only when `--git-commit` / `--git-push` are explicitly passed.

When explicitly opted in via `--sync-scope all` / `--include-promods` (4-edition sync) or `--sync-scope promods` / `--promods-only` (standalone ProMods sync), compiles ProMods Summer (`3846827813`) and/or Winter (`3846828948`) locally from installed ProMods `.scs` archives using fail-closed `SHA256SUMS.txt`-verified snapshots (`--snapshots-dir` -> bundle `dist/snapshots/` -> `gh release download snapshots-latest` in standalone `--promods-only`), validates under `profile="promods"`, restamps ISO-week `package_version` surgically when changed, uploads via `cached_login` with the Phase 16 smoke probe, and selectively advances gitignored `state/promods_published.local.json` (never touching public `state/published.json`, `CHANGELOG_*.md`, or Git with ProMods data).

```bash
ets2-realism publish local-sync [OPTIONS]
```

| Option | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `--bundle-dir` | `Path` | `None` | Optional local directory containing an extracted `phase-a-release-bundle` (supports both Phase 14 `dist/` and legacy root layouts). Downloads the latest green workflow artifact via `gh` CLI when omitted on `core` / `all` runs; optional in `--promods-only` mode. |
| `--branch` | `str` | `master` | Git branch filter passed to `gh run list --branch` when downloading the latest green workflow artifact (prevents non-`master` feature-branch `dry_run` artifacts from being downloaded). |
| `--steamcmd` | `Path` | `None` | Path to native local `steamcmd` executable (e.g., `C:\steamcmd\steamcmd.exe`). Required unless `--dry-run` is set or no editions need upload. |
| `--steam-username` | `str` | `None` | Steam account username for passwordless `cached_login` (falls back to `STEAM_USERNAME` env var). Zero passwords, TOTP secrets, `config.vdf` blobs, or Steam Web API keys are ever read or stored. |
| `--summer-item-id` | `int` (`> 0`) | `None` | Live Core Summer Workshop `PublishedFileID` (falls back to `STEAM_SUMMER_ITEM_ID` env var). |
| `--winter-item-id` | `int` (`> 0`) | `None` | Live Core Winter Workshop `PublishedFileID` (falls back to `STEAM_WINTER_ITEM_ID` env var). |
| `--sync-scope` | `core` \| `promods` \| `all` | `core` | Edition sync scope: `core` (default Vanilla+DLC Core only), `promods` (standalone ProMods editions only; Core ledger/Git untouched), or `all` (4-edition Core + ProMods sync). Contradictory combinations with `--include-promods` or `--promods-only` fail fast with exit `1`. |
| `--include-promods` | flag | `False` | Convenience alias for `--sync-scope all` (enables 4-edition Core + ProMods sync). Incompatible with `--promods-only` or `--sync-scope core` / `--sync-scope promods`. |
| `--promods-only` | flag | `False` | Convenience alias for `--sync-scope promods` (syncs ProMods editions only; treats `--git-commit` / `--git-push` as a clean no-op). Incompatible with `--include-promods` or `--sync-scope core` / `--sync-scope all`. |
| `--promods-summer-item-id` | `int` (`> 0`) | `None` | ProMods Companion Summer Workshop `PublishedFileID` (e.g., `3846827813`; falls back to `STEAM_PROMODS_SUMMER_ITEM_ID` strictly when ProMods sync is enabled; must be pairwise distinct from all other configured item IDs). |
| `--promods-winter-item-id` | `int` (`> 0`) | `None` | ProMods Companion Winter Workshop `PublishedFileID` (e.g., `3846828948`; falls back to `STEAM_PROMODS_WINTER_ITEM_ID` strictly when ProMods sync is enabled; must be pairwise distinct from all other configured item IDs). |
| `--mod-dir` | `Path` | `None` | Directory containing local ProMods `.scs` archives (falls back to `ETS2_MOD_DIR` env var and `paths.py` auto-discovery strictly when ProMods sync is enabled). |
| `--snapshots-dir` | `Path` | `None` | Optional directory containing `realism-snapshot-{summer,winter}.json` and `SHA256SUMS.txt` for ProMods builds (Tier 1 precedence, overriding Phase A bundle `dist/snapshots/` and `snapshots-latest`). |
| `--promods-state` | `Path` | `state/promods_published.local.json` | Gitignored local v1 ProMods release ledger path updated selectively for confirmed `ok == True` ProMods editions (strictly refuses `state/published.json` or any `published.json` filename). |
| `--allow-partial-packs` | flag | `False` | Escape hatch allowing ProMods builds when fewer than all 4 ProMods packs (`EU`, `TGS`, `ME`, `MA`) are installed locally (default enforces `require_all_packs=True` to prevent accidental partial-pack Workshop overwrites). |
| `--target-edition` | `all` \| `summer` \| `winter` | `all` | Seasonal edition(s) to sync (`all` processes `summer` then `winter` sequentially, continuing to `winter` even if `summer` fails). |
| `--layout` | `dir` \| `zip` | `dir` | Staged Workshop payload layout: `dir` (`versions.sii` + `universal/`, matching `SCS Workshop Uploader` `421800`) or `zip` (`versions.sii` + deterministic `universal.zip`). |
| `--state` | `Path` | `state/published.json` | Local v1 published Core release ledger path updated selectively for confirmed `ok == True` Core editions. |
| `--prices-lock` | `Path` | `state/prices.lock.json` | Local destination path atomically updated from bundle `prices.lock.json` (skipped in `--dry-run` and `--promods-only`). |
| `--changelogs-out-dir` | `Path` | `.` | Destination directory for selectively promoted Core `CHANGELOG_SUMMER.md` / `CHANGELOG_WINTER.md`. |
| `--receipts-dir` | `Path` | `None` | Optional directory to write sanitized `{summer,winter}-receipt.json` and `promods-{summer,winter}-receipt.json` files. |
| `--baseline-dir` | `Path` | `None` *(bundled `data/baselines/ets2_1.62_def`)* | Directory containing clean-room ETS2 baseline JSON files for fresh local Offline SCS Validation. |
| `--allow-core-anomalies` | flag | `False` | Override Core fetch/price anomaly gate blocks **ONLY** (never bypasses Offline SCS Workshop Validator errors/warnings or `ETS2R-INV-LICENSE-TAINT`). |
| `--force` | flag | `False` | Upload targeted editions even when local `state/published.json` / `state/promods_published.local.json` canonical SHA-256 already matches. |
| `--dry-run` | flag | `False` | Run fresh local Offline SCS Validation, anomaly gate, and (when item IDs are supplied) `steamcmd-prep` staging preview without invoking SteamCMD upload, writing local state/changelogs, or running git commands. |
| `--git-commit` | flag | `False` | Opt-in: stage strictly allowlisted Core release files (`state/published.json`, `state/prices.lock.json`, `CHANGELOG_SUMMER.md`, `CHANGELOG_WINTER.md`) and create a local git commit (never stages `state/promods_published.local.json`; clean no-op on `--promods-only`). |
| `--git-push` | flag | `False` | Opt-in: run plain `git push` (never `--force`) after `--git-commit`. **Requires `--git-commit`.** Clean no-op on `--promods-only`. |
| `--smoke-probe` | flag | `True` *(enabled warn-only)* | Run read-only unauthenticated Steam Web API post-upload smoke probe confirming live `time_updated` advanced after confirmed uploads (warn-only by default; zero HTTP requests on `--dry-run`, blocked gate, or skipped editions). |
| `--no-smoke-probe` | flag | `False` | Disable the post-upload Steam Web API smoke probe (zero Steam Web API HTTPS requests; incompatible with `--strict-smoke-probe`). |
| `--strict-smoke-probe` | flag | `False` | Hard-fail each edition (exit `1` and block advancing its ledger entry) if its post-upload smoke probe is not verified. Implicitly enables `--smoke-probe`; incompatible with `--no-smoke-probe`. |
| `--out` | `Path` | `None` *(stdout)* | Optional atomic output file path for text summary or `--json` payload. |
| `--json` | flag | `False` | Emit `LocalSyncSummary` as deterministic sorted JSON. |

**Exit behavior:** Returns `0` when all targeted editions succeed, skip idempotently, or pass `--dry-run`; returns `2` when paused by `publish gate` (blocks **all** 4 editions on `--sync-scope all`, zero uploads and zero state mutations); returns `1` on `gh` auth/download failures, missing credentials/IDs, duplicate Workshop item IDs, invalid flag combinations (`--git-push` without `--git-commit`, contradictory `--sync-scope`/`--include-promods`/`--promods-only` flags, or `--no-smoke-probe` with `--strict-smoke-probe`), missing/corrupt `SHA256SUMS.txt` snapshots, SteamCMD auth/upload failure, strict smoke-probe failure, or git failure. Once the Core anomaly gate allows upload on `--sync-scope all`, Core and ProMods finalize independently (Core advances `state/published.json` and opt-in Git strictly on `core_ok`, while each ProMods edition advances `state/promods_published.local.json` selectively).

**Examples:**

```bash
# Dry-run preview against the latest green Friday GitHub Actions bundle (Core only)
ets2-realism publish local-sync --dry-run

# 4-edition Friday sync (Core + ProMods Summer/Winter) from a downloaded bundle
ets2-realism publish local-sync \
  --bundle-dir release-bundle \
  --steamcmd "C:\steamcmd\steamcmd.exe" \
  --steam-username "<steam_account>" \
  --summer-item-id 3123456789 \
  --winter-item-id 3123456790 \
  --include-promods \
  --promods-summer-item-id 3846827813 \
  --promods-winter-item-id 3846828948 \
  --receipts-dir dist/receipts \
  --json

# Mid-week ProMods-only sync using rolling snapshots-latest (Core ledger & Git untouched)
ets2-realism publish local-sync \
  --promods-only \
  --steamcmd "C:\steamcmd\steamcmd.exe" \
  --steam-username "<steam_account>" \
  --promods-summer-item-id 3846827813 \
  --promods-winter-item-id 3846828948 \
  --json
```

### `publish smoke-probe`

Run a read-only, zero-credential Steam Web API Workshop lookup (`POST https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/` using Python stdlib `urllib.request` with TLS verification, strict endpoint allowlist, no-redirect enforcement, and a `<= 256 KiB` bounded response cap) to verify live Workshop visibility and optionally poll with bounded exponential backoff until `post_time_updated > pre_time_updated`.

**Security contract:** This subcommand requires **zero Steam credentials or Web API keys** and defines zero secret CLI flags; only sanitized allowlisted fields (`publishedfileid`, `status`, `verified`, `pre_time_updated`, `post_time_updated`, `attempts`, `http_status`, `steam_result`, and bounded sanitized `detail`) are emitted.

```bash
ets2-realism publish smoke-probe --publishedfileid ID [OPTIONS]
```

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--publishedfileid` | `int` (`> 0`) | *(required)* | Target Steam Workshop `PublishedFileID` to query. |
| `--pre-time-updated` | `int` (`>= 0`) | `None` | Optional pre-upload Unix epoch `time_updated` baseline. When omitted, performs a one-shot lookup (`result == 1` and `time_updated > 0`); when supplied, polls with bounded backoff until `post_time_updated > pre_time_updated`. |
| `--max-attempts` | `int` (`> 0`) | `5` | Maximum Steam Web API probe attempts when polling with `--pre-time-updated` (default backoff schedule: `3s`, `6s`, `12s`, `24s` = `45s` total sleep budget). |
| `--timeout` | `float` (`> 0.0`) | `10.0` | Per-request HTTPS socket timeout in seconds (must be finite and positive). |
| `--out` | `Path` | `None` *(stdout)* | Optional atomic output file path for probe text summary or `--json` payload (UTF-8 no-BOM LF). |
| `--json` | flag | `False` | Emit `SmokeProbeResult` as deterministic sorted JSON. |

**Exit behavior:** Returns `0` when verified (`result == 1` and `time_updated > 0` in one-shot mode, or `post_time_updated > pre_time_updated` when `--pre-time-updated` is supplied); returns `1` on stale timestamp (`stale_timestamp`), hidden/private/not-found item (`result == 9` -> `inaccessible_or_private`), API/network/redirect/oversized-response errors (`api_error`), or invalid CLI arguments (`--publishedfileid <= 0`, `--max-attempts <= 0`, non-positive/non-finite `--timeout`, or `--pre-time-updated < 0`).

**Examples:**

```bash
# One-shot read-only visibility check writing canonical sorted JSON
ets2-realism publish smoke-probe \
  --publishedfileid 3123456789 \
  --json \
  --out dist/receipts/summer-smoke-probe.json

# Bounded post-upload polling confirming live time_updated advanced past a baseline
ets2-realism publish smoke-probe \
  --publishedfileid 3123456789 \
  --pre-time-updated 1770000000 \
  --max-attempts 5 \
  --timeout 10.0
```

---

## `fetch`

Fetch live multi-provider FX rates and open fuel price data (Tier 1 EU Core, Global Tier 1, and 5 active Tier 2 guarded national portals) concurrently into `state/prices.lock.json`, applying cross-provider FX validation and week-over-week jump circuit breakers.

```bash
ets2-realism fetch [OPTIONS]
```

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--lock-path` | `Path` | `state/prices.lock.json` | CWD-relative path to the `prices.lock.json` state file to read/update. |
| `--baseline-dir` | `Path` | `None` *(bundled `data/baselines/ets2_1.62_def`)* | Directory containing clean-room ETS2 baseline JSON files. |
| `--allow-jump` | `str` (repeatable) | `None` | Explicitly allow a `>25%` week-over-week price jump for an ISO-2 country code (case-insensitive, normalized to uppercase). Repeat for multiple countries. |
| `--fx-only` | flag | `False` | Fetch and cross-validate multi-provider FX rates only (skip fuel collectors). |
| `--seed-offline` | flag | `False` | Deterministically seed `--lock-path` offline from the 1.62 baseline (zero network requests). |
| `--no-global` | flag | `False` | Skip non-EU Global Tier 1 fuel collectors (EU Core only). |
| `--no-tier2` | flag | `False` | Skip Tier 2 guarded national portal scrapers. |
| `--timeout` | `float` | `20.0` | Per-request HTTP timeout in seconds (must be finite and `> 0.0`). |
| `--max-workers` | `int` (`1..16`) | `8` | Maximum concurrent HTTP fetch workers for the two-stage `ThreadPoolExecutor` sharing a single `httpx.Client` wrapped in `_HostLimitedTransport(max_per_host=2)`. Setting `1` runs inline on the main thread with zero thread-pool overhead. |
| `--dry-run` | flag | `False` | Run collection and validation without modifying `--lock-path` on disk. |
| `--json` | flag | `False` | Print `FetchRunReport` as JSON. |

**Exit behavior:** Returns `0` when `report.ok` is true; returns `1` on invalid `--timeout`, out-of-range `--max-workers` (outside `1..16`), unhandled I/O/validation errors (with URL query secrets redacted), or fetch/circuit-breaker failures.

**Examples:**

```bash
# Standard online weekly collection (EU Core + Global Tier 1 + 5 active Tier 2 portals)
ets2-realism fetch --lock-path state/prices.lock.json --max-workers 8

# Dry-run FX and EU Core only with sequential single-threaded fetching and JSON output
ets2-realism fetch --no-global --no-tier2 --max-workers 1 --dry-run --json

# Allow verified >25% weekly price jumps for specific countries
ets2-realism fetch --allow-jump DE --allow-jump FR

# Seed lockfile deterministically offline from clean-room 1.62 baseline
ets2-realism fetch --seed-offline --lock-path state/prices.lock.json
```

---

## `compose-local`

Compose and offline-validate `zz_ETS2_Realism_ComboPatch_{Summer|Winter}.scs` for an arbitrary local multi-map combo load order (*ProMods*, *RusMap*, *TST*, *UMCF*, *Beyond*, *EAA*, *SEA*, *RoC*, *Project Japan*, *JRR*, etc.) using `FieldOwnershipPolicy` to preserve map identity/geometry while harmonizing country laws, speed limits, timezones, and fuel prices.

```bash
ets2-realism compose-local --season {summer,winter} (--game-log PATH | --profile PATH | --modlist PATH) [OPTIONS]
```

### Season & Input

| Option | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `--season` | `summer` \| `winter` | *(required)* | Seasonal realism edition to compose. |

### Load Order Discovery

Exactly **one** of `--game-log`, `--profile`, or `--modlist` is required (mutually exclusive).

| Option | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `--game-log` | `Path` | `None` | Path to ETS2 `game.log.txt` for active mount order discovery. |
| `--profile` | `Path` | `None` | Path to plaintext ETS2 `profile.sii` (`ScsC`-encrypted profiles are refused). |
| `--modlist` | `Path` | `None` | Path to a line-delimited mod list text file. |
| `--modlist-order` | `top-to-bottom` \| `bottom-to-top` | `top-to-bottom` | Priority ordering of `--modlist` lines (`top-to-bottom` matches ETS2 Mod Manager UI order). |

### Paths & Data Sources

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--mod-dir` | `Path` | `None` | ETS2 local `mod/` directory containing `.scs`/`.zip`/unpacked mods. Resolved via `paths.py`: explicit > `ETS2_MOD_DIR` > cross-platform auto-discovery. |
| `--workshop-dir` | `Path` | `None` | Optional Steam Workshop `227300` directory (`steamapps/workshop/content/227300`). Resolved via `paths.py`: explicit > `ETS2_WORKSHOP_DIR` > game sibling > Steam `libraryfolders.vdf` discovery. |
| `--game-dir` | `Path` | `None` | Optional ETS2 install directory containing `def.scs` (defaults to bundled clean-room `1.62` baseline). |
| `--out-dir` | `Path` | `dist/local` | CWD-relative output directory for `zz_ETS2_Realism_ComboPatch_{Summer\|Winter}.scs`. Refuses tracked git repo subdirectories when writing (non-`--dry-run`). |
| `--laws-dir` | `Path` | `None` *(bundled `data/laws`)* | Directory containing `countries/<iso2>.json` law records (used when `--snapshot` is omitted). |
| `--mappings` | `Path` | `None` *(bundled `data/mappings/ets2_countries.json`)* | Path to `ets2_countries.json` (used when `--snapshot` is omitted). |
| `--baseline-dir` | `Path` | `None` *(bundled `data/baselines/ets2_1.62_def`)* | Directory containing clean-room ETS2 baseline JSON files. |
| `--prices-lock` | `Path` | `None` *(bundled `state/prices.lock.json`)* | Path to canonical `prices.lock.json` (used only when `--snapshot` is omitted). |

### Snapshot, Aliases & Package Metadata

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--snapshot` | `Path` | `None` | Optional offline v1 `realism-snapshot-{summer,winter}.json` path. **Strictly mutually exclusive with `--anchor-year`.** |
| `--checksums` | `Path` | `None` | Optional `SHA256SUMS.txt` manifest path to verify `--snapshot`. |
| `--aliases` | `Path` | `None` | Optional user `country_aliases.json` override merged atop bundled `_ets2_realism_data` `country_aliases.json`. |
| `--package-version` | `str` | `None` | Optional explicit `package_version` override. |
| `--author` | `str` | `"MissionWAR"` | Mod author string written to `manifest.sii`. |
| `--anchor-year` | `int` | `None` *(current UTC year)* | Anchor year (`1970..2100`, via `default_anchor_year()`) for seasonal DST resolution when `--snapshot` is omitted. **Strictly mutually exclusive with `--snapshot`** (fails fast because prebuilt snapshots already embed `anchor_date` and DST offsets). |

### Protected Archives, Totems & Exclusion

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--unpacked-defs` | `Path` (repeatable) | `None` | Unpacked def directory: stem-matched child directories substitute protected archives in-place; raw `def/`/`locale/` directories mount as high-priority overrides. |
| `--strict-protected` | flag | `False` | Exit non-zero without writing `.scs` if any protected (`AEM!`/`3nK`/encrypted ZIP) archive remains unsubstituted. |
| `--patch-hardcoded-totems` | flag | `False` | Opt-in surgical rewriting of verified JRR/7RM hardcoded numeric gas boards. |
| `--no-totems` | flag | `False` | Emit `def/country/` realism patches only (skip all sign boards and fuel locales). |
| `--no-self-exclude` | flag | `False` | Disable automatic exclusion of previously emitted managed packages in the load order. |

### Output & Reporting

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--dry-run` | flag | `False` | Compute and audit the full combo merge without writing a `.scs` archive. |
| `--report-json` | `Path` | `None` | Optional file path to write the deterministic sorted JSON `ComposeReport`. |
| `--json` | flag | `False` | Print `ComposeReport` as deterministic JSON to stdout. |

**Exit behavior:** Returns `0` when `report.ok` is true; returns `1` on errors, combining `--snapshot` with `--anchor-year`, out-of-range `--anchor-year`, `--strict-protected` violations, encrypted `profile.sii`, or offline validation failures.

**Examples:**

```bash
# Compose Summer ComboPatch from game.log.txt directly into your ETS2 mod/ folder
ets2-realism compose-local \
  --season summer \
  --game-log "<ETS2_USER_DIR>/game.log.txt" \
  --mod-dir "<ETS2_MOD_DIR>" \
  --out-dir "<ETS2_MOD_DIR>"

# Dry-run audit using a verified snapshot, custom modlist, unpacked protected defs, and JSON report
ets2-realism compose-local \
  --season winter \
  --modlist my_combo_order.txt \
  --modlist-order top-to-bottom \
  --mod-dir "<ETS2_MOD_DIR>" \
  --workshop-dir "<ETS2_WORKSHOP_DIR>" \
  --snapshot dist/snapshots/realism-snapshot-winter.json \
  --checksums dist/snapshots/SHA256SUMS.txt \
  --unpacked-defs "<UNPACKED_DEFS_DIR>" \
  --patch-hardcoded-totems \
  --strict-protected \
  --dry-run \
  --report-json dist/combo_report.json
```

---

## `audit`

Quarantined internal auditing commands (`src/ets2_realism/cli/audit_cmd.py`, the sole repository importer of `ets2_realism.audit`) for read-only statutory speed-limit drift verification against OpenStreetMap reference rules, clean-room license-taint scanning, and OSM audit workflow summary formatting. Quarantined ODbL / CC BY-SA audit outputs are **never** inputs to mod builds.

### `audit osm-speeds`

Compare `data/laws/` statutory speed limits against `westnordost/osm-legal-default-speeds` (read-only; never writes to `data/laws/`).

```bash
ets2-realism audit osm-speeds [OPTIONS]
```

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--iso2` | `str` | `None` (all countries) | Comma-separated ISO-2 country codes to audit (e.g., `DE,FR,PL`). |
| `--overpass` | flag | `False` | Opt-in Overpass API tags-only spot-checks (requires `<= 10` selected ISO-2 codes via `--iso2`). |
| `--taginfo` | flag | `False` | Opt-in Taginfo API v4 global `maxspeed` value distributions. |
| `--rules-url` | `str` | `https://westnordost.github.io/osm-legal-default-speeds/legal_default_speeds.json` | HTTPS URL to westnordost `legal_default_speeds.json`. |
| `--rules-file` | `Path` | `None` | Optional local path to `legal_default_speeds.json` for offline execution. |
| `--allowlist` | `Path` | `None` *(bundled `data/laws/speed_audit_allowlist.json`)* | Clean-room statutory deviation allowlist JSON file. |
| `--laws-dir` | `Path` | `None` *(bundled `data/laws`)* | Directory containing `countries/<iso2>.json` law records. |
| `--mappings` | `Path` | `None` *(bundled `data/mappings/ets2_countries.json`)* | Path to `ets2_countries.json`. |
| `--out-md` | `Path` | `None` | Optional output path for sanitized Markdown drift report (written atomically). |
| `--out-json` | `Path` | `None` | Optional output path for deterministic sorted JSON drift report (written atomically). |
| `--timeout` | `float` | `20.0` | HTTP timeout in seconds (must be finite and `> 0.0`). |
| `--fail-on-drift` | flag | `False` | Exit `1` if any unacknowledged speed-limit drift is detected. |
| `--json` | flag | `False` | Print `OsmSpeedAuditReport` as deterministic sorted JSON to stdout. |

**Exit behavior:** Returns `0` on completion (even if unacknowledged drift exists, unless `--fail-on-drift` is passed); returns `1` on invalid `--timeout`, HTTP/parse/validation error, or unacknowledged drift when `--fail-on-drift` is set.

**Examples:**

```bash
# Run full monthly drift audit and save Markdown + JSON reports
ets2-realism audit osm-speeds \
  --out-md dist/audit/osm_speed_drift_report.md \
  --out-json dist/audit/osm_speed_drift_report.json

# Targeted spot-check with Overpass tags-only queries and CI failure gate
ets2-realism audit osm-speeds --iso2 DE,FR,NL --overpass --fail-on-drift

# Offline audit against a local legal_default_speeds.json snapshot
ets2-realism audit osm-speeds --rules-file /tmp/legal_default_speeds.json --json
```

### `audit taint`

Scan `data/`, `state/`, realism snapshots, and built mod packages for forbidden license/source taint markers.

```bash
ets2-realism audit taint [OPTIONS]
```

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `--repo-root` | `Path` | `.` | Repository root directory to scan. |
| `--snapshot` | `Path` (repeatable) | `None` | Repeatable `realism-snapshot-*.json` path to include in the taint scan. |
| `--package` | `Path` (repeatable) | `None` | Repeatable unpacked Workshop directory or `.zip`/`.scs` package path to scan. |
| `--json` | flag | `False` | Print `TaintScanReport` as deterministic sorted JSON. |

**Exit behavior:** Returns `0` when zero violations are detected (`report.ok`); returns `1` on any taint violation or unreadable archive/file.

**Examples:**

```bash
# Scan repository data/ and state/
ets2-realism audit taint --json

# Scan repository plus built snapshots and packages
ets2-realism audit taint \
  --snapshot dist/snapshots/realism-snapshot-summer.json \
  --package dist/workshop/summer \
  --package dist/local/ETS2_Country_Realism_Core_Summer.zip
```

### `audit format-summary`

Format sanitized GitHub Actions step summary Markdown, line-boundary-truncated rolling issue body Markdown, or single-line `GITHUB_OUTPUT` lines from quarantined OSM speed-audit outputs (implemented in `src/ets2_realism/audit/workflow_summary.py`, completely isolated from `publish/`).

```bash
ets2-realism audit format-summary --mode {step-summary,issue-body,github-output} [OPTIONS]
```

| Option | Type / Choices | Default | Description |
| --- | --- | --- | --- |
| `--mode` | `step-summary` \| `issue-body` \| `github-output` | *(required)* | Workflow summary output format to render. `step-summary` and `github-output` read `--report-json`; `issue-body` reads `--report-md`. |
| `--report-json` | `Path` | `dist/audit/osm_speed_drift_report.json` | CWD-relative path to `OsmSpeedAuditReport` JSON. |
| `--report-md` | `Path` | `dist/audit/osm_speed_drift_report.md` | CWD-relative path to the OSM audit Markdown report. |
| `--max-chars` | `int` (`> 0`) | `58000` | Maximum character count for `issue-body` line-boundary truncation (safely below GitHub's 65,536-character issue body cap). |
| `--artifact-name` | `str` | `"osm-speed-drift-report"` | Workflow artifact name referenced in the truncation footer when `issue-body` exceeds `--max-chars`. |
| `--top-n` | `int` (`>= 0`) | `30` | Maximum number of sanitized unacknowledged drift items listed in `step-summary` (`0` omits the itemized list cleanly). |
| `--out` | `Path` | `None` *(stdout)* | Optional output file path. Writes atomically (UTF-8 no-BOM LF) unless `--append` is set. |
| `--append` | flag | `False` | Append UTF-8 LF output in place preserving the target file inode (for runner-managed `$GITHUB_STEP_SUMMARY` / `$GITHUB_OUTPUT`). **Requires `--out`.** |

**Behavior & Safety Guarantees:**

- **Fail-fast validation:** Missing or schema-invalid `--report-json` / `--report-md`, `--append` without `--out`, `--max-chars <= 0`, or `--top-n < 0` all exit `1` with a clear error message on stderr.
- **Line-boundary truncation & sanitization:** `issue-body` delegates to `truncate_markdown_for_github_issue()` (`58,000`-char default line-boundary cap with artifact footer). `step-summary` sanitizes inline Markdown fields, and `github-output` emits `unacknowledged_drift_count` and `acknowledged_difference_count` guarded against embedded `\r`/`\n` injection.

**Exit behavior:** Returns `0` on success; returns `1` on invalid bounds, `--append` without `--out`, missing/corrupt inputs, or I/O errors.

**Examples:**

```bash
# Append drift counters to GITHUB_OUTPUT
ets2-realism audit format-summary \
  --mode github-output \
  --report-json dist/audit/osm_speed_drift_report.json \
  --out "$GITHUB_OUTPUT" \
  --append

# Append top 30 unacknowledged drift findings to GitHub Actions step summary
ets2-realism audit format-summary \
  --mode step-summary \
  --report-json dist/audit/osm_speed_drift_report.json \
  --top-n 30 \
  --out "$GITHUB_STEP_SUMMARY" \
  --append

# Render a 58,000-char line-boundary-truncated rolling issue body
ets2-realism audit format-summary \
  --mode issue-body \
  --report-md dist/audit/osm_speed_drift_report.md \
  --max-chars 58000 \
  --artifact-name osm-speed-drift-report \
  --out /tmp/osm_issue_body.md
```

---

## Environment Variables

All environment variables below are **optional**. Missing API keys trigger graceful skip/fallback behavior (zero hard failures), and path variables act as fallbacks when the corresponding CLI flag is omitted.

### Fuel Feed API Keys (`ets2-realism fetch`)

These secrets are also wired into `.github/workflows/phase-a-release.yml` for automated weekly runs.

| Variable | Feed / Country | When Unset | Source Module |
| --- | --- | --- | --- |
| `TANKERKOENIG_API_KEY` | Germany (`DE`) Tankerkönig 5-city station median | Skipped silently; falls back to EC Weekly Oil Bulletin (`de_tankerkoenig`). | `src/ets2_realism/fetch/national.py` |
| `EIA_API_KEY` | United States (`US`) EIA Open Data API v2 weekly retail prices | Skipped silently; retains lockfile / Tier 3 baseline (`us_eia_v2`). | `src/ets2_realism/fetch/global_tier1.py` |
| `OPINET_API_KEY` | South Korea (`KR`) KNOC Opinet daily national averages | Skipped silently; retains lockfile / Tier 3 baseline (`kr_opinet`). | `src/ets2_realism/fetch/global_tier1.py` |
| `CNE_API_TOKEN` | Chile (`CL`) CNE Bencina en Línea v4/v3 station medians | Skipped silently; retains lockfile / Tier 3 baseline (`cl_cne`). | `src/ets2_realism/fetch/global_tier1.py` |

### Local ETS2 Path Overrides (`baseline`, `package promods`, `compose-local`, `publish local-sync`)

All three variables follow the canonical `src/ets2_realism/paths.py` precedence: **`explicit CLI flag > ETS2_*_DIR env var > cross-platform auto-discovery > canonical platform default`**.

| Variable | Overridden By | Auto-Discovery & Fallback When Unset | Source Module |
| --- | --- | --- | --- |
| `ETS2_GAME_DIR` | `--game-dir` | Discovers Steam roots (Windows `winreg` + `Program Files`; Linux `$XDG_DATA_HOME`, `~/.local/share/Steam`, `~/.steam/{steam,root}`, Flatpak, Snap; macOS `~/Library/Application Support/Steam`) and parses `libraryfolders.vdf` (bounded `1 MiB`, UNC-rejecting, AppID `227300` priority) for `steamapps/common/Euro Truck Simulator 2` containing `def.scs`, falling back to canonical Steam root. | `src/ets2_realism/paths.py` (`resolve_game_dir`) |
| `ETS2_MOD_DIR` | `--mod-dir` | Windows: `SHGetKnownFolderPath(FOLDERID_Documents)` -> `<Documents>\Euro Truck Simulator 2\mod`. Linux: `$XDG_DATA_HOME/Euro Truck Simulator 2/mod` (or `~/.local/share/...`), then Proton `compatdata/227300/.../Documents/Euro Truck Simulator 2/mod` across discovered Steam libraries. macOS: `~/Library/Application Support/Euro Truck Simulator 2/mod`. Also consumed by `publish local-sync` and `scripts/local_workshop_sync.ps1` strictly when ProMods sync is enabled (`--include-promods` / `--promods-only`). | `src/ets2_realism/paths.py` (`resolve_mod_dir`), `src/ets2_realism/cli/publish_cmd.py` |
| `ETS2_WORKSHOP_DIR` | `--workshop-dir` | Checks sibling `../../workshop/content/227300` next to `--game-dir`, then probes Steam libraries discovered via `libraryfolders.vdf` (AppID `227300` priority), falling back to canonical Steam root `steamapps/workshop/content/227300`. | `src/ets2_realism/paths.py` (`resolve_workshop_dir`) |

### Steam Workshop Publishing Credentials & Local Sync (`ets2-realism publish steamcmd-run`, `publish local-sync`)

`ets2-realism publish steamcmd-run` intentionally accepts **zero credential CLI argv flags** — all Steam credentials are read strictly from environment variables so secrets never appear in process argument lists (`ps`/`/proc`), shell histories, or CLI logs. In `cached_login` mode (`publish steamcmd-run --auth-mode cached_login` and `publish local-sync`), only `STEAM_USERNAME` is needed because authentication reuses the local PC's native SteamCMD cache with zero passwords, TOTP shared secrets, `config.vdf` blobs, or Steam Web API keys.

| Variable | Command / Auth Mode | When Unset | Source Module |
| --- | --- | --- | --- |
| `STEAM_USERNAME` | `steamcmd-run` (`totp`, `config_vdf`, `cached_login`), `local-sync` | Fails fast with exit `1` before invoking SteamCMD (or falls back to `--steam-username` / `scripts/local_workshop_sync.local.json` in `local-sync`). | `src/ets2_realism/cli/publish_cmd.py` |
| `STEAM_PASSWORD` | `steamcmd-run` (`totp`) | Fails fast with exit `1` before invoking SteamCMD (unused in `config_vdf` and `cached_login` modes). | `src/ets2_realism/cli/publish_cmd.py` |
| `STEAM_SHARED_SECRET` | `steamcmd-run` (`totp`) | Fails fast with exit `1` before invoking SteamCMD (base64 Steam Guard TOTP shared secret; minted post-bootstrap). | `src/ets2_realism/cli/publish_cmd.py` |
| `STEAM_CONFIG_VDF` | `steamcmd-run` (`config_vdf`) | Fails fast with exit `1` before invoking SteamCMD (base64 cached `config.vdf` written to isolated `0700` temp `HOME` and shredded in `finally:`). | `src/ets2_realism/cli/publish_cmd.py` |
| `STEAM_SUMMER_ITEM_ID` | `local-sync`, `scripts/local_workshop_sync.ps1` | Falls back to `--summer-item-id` or `summer_item_id` in gitignored `scripts/local_workshop_sync.local.json`. | `src/ets2_realism/cli/publish_cmd.py` |
| `STEAM_WINTER_ITEM_ID` | `local-sync`, `scripts/local_workshop_sync.ps1` | Falls back to `--winter-item-id` or `winter_item_id` in gitignored `scripts/local_workshop_sync.local.json`. | `src/ets2_realism/cli/publish_cmd.py` |
| `STEAM_PROMODS_SUMMER_ITEM_ID` | `local-sync` (`--sync-scope all\|promods`), `scripts/local_workshop_sync.ps1` | Strictly opt-in (ignored on Core-only runs); falls back to `--promods-summer-item-id` or `promods_summer_item_id` in gitignored `scripts/local_workshop_sync.local.json`. | `src/ets2_realism/cli/publish_cmd.py`, `scripts/local_workshop_sync.ps1` |
| `STEAM_PROMODS_WINTER_ITEM_ID` | `local-sync` (`--sync-scope all\|promods`), `scripts/local_workshop_sync.ps1` | Strictly opt-in (ignored on Core-only runs); falls back to `--promods-winter-item-id` or `promods_winter_item_id` in gitignored `scripts/local_workshop_sync.local.json`. | `src/ets2_realism/cli/publish_cmd.py`, `scripts/local_workshop_sync.ps1` |
| `ETS2R_STEAMCMD` | `scripts/local_workshop_sync.ps1` | Falls back to `-SteamCmd` parameter or `steamcmd` key in gitignored `scripts/local_workshop_sync.local.json`. | `scripts/local_workshop_sync.ps1` |
