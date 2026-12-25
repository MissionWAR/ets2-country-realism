# API Surface

> Generated from `.planning/intel/api-map.json`. Do not edit by hand.

> **Warning:** api-map.json is stale (>24 hours old). Data below may be out of date.

## `CLI vfs inspect`

- **method:** CLI
- **path:** ets2-realism vfs inspect
- **params:** paths, --prefix, --limit, --json
- **file:** src/ets2_realism/cli/vfs_cmd.py
- **description:** Inspect ordered .scs/.zip/dir VFS layers

## `CLI baseline extract`

- **method:** CLI
- **path:** ets2-realism baseline extract
- **params:** --game-dir, --out-dir, --check
- **file:** src/ets2_realism/cli/baseline_cmd.py
- **description:** Extract 1.62 baseline JSONs or check diff

## `CLI registry validate`

- **method:** CLI
- **path:** ets2-realism registry validate
- **params:** --laws-dir, --mappings, --json
- **file:** src/ets2_realism/cli/registry_cmd.py
- **description:** Validate 225-country law registry

## `CLI registry snapshot`

- **method:** CLI
- **path:** ets2-realism registry snapshot
- **params:** --season, --date, --prices-lock, --out
- **file:** src/ets2_realism/cli/registry_cmd.py
- **description:** Export v1 realism-snapshot-{summer,winter}.json

## `CLI registry snapshot-verify`

- **method:** CLI
- **path:** ets2-realism registry snapshot-verify
- **params:** snapshot_path, --checksums, --expected-edition
- **file:** src/ets2_realism/cli/registry_cmd.py
- **description:** Verify v1 snapshot schema and SHA256SUMS.txt

## `CLI package icons`

- **method:** CLI
- **path:** ets2-realism package icons
- **params:** --out-dir
- **file:** src/ets2_realism/cli/package_cmd.py
- **description:** Generate 276x162 Core & ProMods icons

## `CLI package promods-icons`

- **method:** CLI
- **path:** ets2-realism package promods-icons
- **params:** --out-dir
- **file:** src/ets2_realism/cli/package_cmd.py
- **description:** Generate 276x162 promods_{summer,winter}.jpg

## `CLI package build`

- **method:** CLI
- **path:** ets2-realism package build
- **params:** --edition, --out-dir, --prices-lock
- **file:** src/ets2_realism/cli/package_cmd.py
- **description:** Build Core Workshop roots and local ZIPs

## `CLI package promods`

- **method:** CLI
- **path:** ets2-realism package promods
- **params:** --edition, --mod-dir, --out-dir, --snapshot
- **file:** src/ets2_realism/cli/package_cmd.py
- **description:** Compile offline ProMods Editions (EU+ME+MA+TGS)

## `CLI validate workshop`

- **method:** CLI
- **path:** ets2-realism validate workshop
- **params:** target, --profile, --json
- **file:** src/ets2_realism/cli/validate_cmd.py
- **description:** Offline SCS Validator on Workshop root

## `CLI validate local`

- **method:** CLI
- **path:** ets2-realism validate local
- **params:** target, --profile, --json
- **file:** src/ets2_realism/cli/validate_cmd.py
- **description:** Offline SCS Validator on local .zip/.scs

## `CLI publish release`

- **method:** CLI
- **path:** ets2-realism publish release
- **params:** --state, --prices-lock, --out-dir, --write-state
- **file:** src/ets2_realism/cli/publish_cmd.py
- **description:** SHA-256 diff-gated Phase A Core release

## `CLI publish format-summary`

- **method:** CLI
- **path:** ets2-realism publish format-summary
- **params:** --mode, --fetch-summary, --release-summary, --out
- **file:** src/ets2_realism/cli/publish_cmd.py
- **description:** Render Phase A summary, PR body, or GITHUB_OUTPUT

## `CLI fetch`

- **method:** CLI
- **path:** ets2-realism fetch
- **params:** --lock-path, --allow-jump, --max-workers, --dry-run
- **file:** src/ets2_realism/cli/fetch_cmd.py
- **description:** Fetch live FX & 3-tier fuel into prices.lock.json

## `CLI compose-local`

- **method:** CLI
- **path:** ets2-realism compose-local
- **params:** --season, --game-log, --profile, --modlist, --dry-run
- **file:** src/ets2_realism/cli/compose_cmd.py
- **description:** Compose zz_ETS2_Realism_ComboPatch_{Summer,Winter}.scs

## `CLI audit osm-speeds`

- **method:** CLI
- **path:** ets2-realism audit osm-speeds
- **params:** --iso2, --overpass, --out-md, --out-json
- **file:** src/ets2_realism/cli/audit_cmd.py
- **description:** Audit speed limits vs westnordost OSM defaults

## `CLI audit taint`

- **method:** CLI
- **path:** ets2-realism audit taint
- **params:** --repo-root, --snapshot, --package, --json
- **file:** src/ets2_realism/cli/audit_cmd.py
- **description:** Scan repo, snapshots, and packages for taint

## `CLI audit format-summary`

- **method:** CLI
- **path:** ets2-realism audit format-summary
- **params:** --mode, --report-json, --report-md, --out
- **file:** src/ets2_realism/cli/audit_cmd.py
- **description:** Render OSM audit summary, issue body, or outputs

## `HTTP GET FX Providers`

- **method:** GET
- **path:** Frankfurter v2 / ECB XML / fawazahmed0 CC0 / CBR XML
- **params:** base
- **file:** src/ets2_realism/fetch/fx.py
- **description:** 4-provider EUR FX cross-validation (151 currencies)

## `HTTP GET EC Oil Bulletin`

- **method:** GET
- **path:** https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en
- **params:** 
- **file:** src/ets2_realism/fetch/ec_bulletin.py
- **description:** EU-27 XLSX fuel + FionnHughes CSV & fuel-prices.eu

## `HTTP GET EU National APIs`

- **method:** GET
- **path:** UK DESNZ / NO SSB / FR / DE Tankerkoenig / ES MITECO / IT MIMIT / NL CBS
- **params:** TANKERKOENIG_API_KEY
- **file:** src/ets2_realism/fetch/national.py
- **description:** 7 European open-gov multi-grade fuel feeds

## `HTTP GET Global Tier 1`

- **method:** GET
- **path:** US EIA / BR ANP / AR / CO SICOM / CL CNE / MY OpenDOSM / JP METI / KR Opinet
- **params:** EIA_API_KEY, CNE_API_TOKEN, OPINET_API_KEY
- **file:** src/ets2_realism/fetch/global_tier1.py
- **description:** 8 Americas & APAC open-gov Tier 1 fuel feeds

## `HTTP GET Tier 2 Portals`

- **method:** GET
- **path:** IS Gasvaktin / CH BFS LIK / MD ANRE / MK ERC / SA Aramco
- **params:** 
- **file:** src/ets2_realism/fetch/tier2_portals.py
- **description:** 5 active guarded Tier 2 national fuel portals

## `HTTP GET Westnordost OSM`

- **method:** GET
- **path:** https://westnordost.github.io/osm-legal-default-speeds/legal_default_speeds.json
- **params:** 
- **file:** src/ets2_realism/audit/osm_speeds.py
- **description:** Internal audit-only speed ruleset comparator

## `HTTP POST Overpass/Taginfo`

- **method:** POST
- **path:** https://overpass-api.de/api/interpreter
- **params:** data
- **file:** src/ets2_realism/audit/overpass.py
- **description:** Opt-in Overpass (<=10 ISO-2s) + Taginfo v4

## `PY paths.resolve_bundled_path`

- **method:** PYTHON
- **path:** ets2_realism.paths:resolve_bundled_path
- **params:** rel_posix, explicit
- **file:** src/ets2_realism/paths.py
- **description:** Resolve assets: explicit > checkout > wheel

## `PY vfs.open_archive`

- **method:** PYTHON
- **path:** ets2_realism.vfs:open_archive
- **params:** path, seeded_prefixes
- **file:** src/ets2_realism/vfs/hashfs.py
- **description:** Open HashFS v1/v2, ZIP, Dir, or stub

## `PY sii.SiiDocument`

- **method:** PYTHON
- **path:** ets2_realism.sii:SiiDocument
- **params:** text, require_siinunit
- **file:** src/ets2_realism/sii/document.py
- **description:** Span-preserving surgical SII/SUI editor

## `PY registry.build_realism_snapshot`

- **method:** PYTHON
- **path:** ets2_realism.registry:build_realism_snapshot
- **params:** registry, season, prices_lock
- **file:** src/ets2_realism/registry/snapshot.py
- **description:** Build deterministic v1 seasonal snapshot

## `PY fetch.run_price_fetch`

- **method:** PYTHON
- **path:** ets2_realism.fetch:run_price_fetch
- **params:** lock_path, max_workers, write_lock
- **file:** src/ets2_realism/fetch/pipeline.py
- **description:** Run concurrent FX + 3-tier fuel lock update

## `PY package.build_core_editions`

- **method:** PYTHON
- **path:** ets2_realism.package:build_core_editions
- **params:** out_dir, editions, prices_lock_path
- **file:** src/ets2_realism/package/builder.py
- **description:** Compile Core Workshop roots & local ZIPs

## `PY validate.validate_workshop_package`

- **method:** PYTHON
- **path:** ets2_realism.validate:validate_workshop_package
- **params:** target, baseline_dir, profile
- **file:** src/ets2_realism/validate/workshop.py
- **description:** Single-pass Offline SCS Validator

## `PY publish.run_phase_a_release`

- **method:** PYTHON
- **path:** ets2_realism.publish:run_phase_a_release
- **params:** state_path, prices_lock_path, out_dir
- **file:** src/ets2_realism/publish/release.py
- **description:** Diff-gated Phase A build & changelogs

## `PY merge.build_promods_editions`

- **method:** PYTHON
- **path:** ets2_realism.merge:build_promods_editions
- **params:** out_dir, editions, mod_dir
- **file:** src/ets2_realism/merge/promods_builder.py
- **description:** Compile offline ProMods Editions + locales

## `PY merge.compose_local`

- **method:** PYTHON
- **path:** ets2_realism.merge:compose_local
- **params:** season, out_dir, game_log
- **file:** src/ets2_realism/merge/compose.py
- **description:** Compose conflict-free local map-combo patch

## `PY audit.run_osm_speed_audit`

- **method:** PYTHON
- **path:** ets2_realism.audit:run_osm_speed_audit
- **params:** laws_dir, allowlist_path, iso2_filter
- **file:** src/ets2_realism/audit/osm_speeds.py
- **description:** Audit data/laws/ vs westnordost defaults
