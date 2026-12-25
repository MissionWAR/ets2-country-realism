---
last_mapped_commit: fc0737e7d6e48474331f16c17967ccfa76788d4d
last_mapped_at: 2026-12-13
---
# Codebase Concerns

**Analysis Date:** 2026-12-13

## Tech Debt

**Demoted Fuel Collectors Retained Inside Active Fetch Modules:**
- Issue: Four collectors demoted per D-07 (`fetch_it_mimit` in `src/ets2_realism/fetch/national.py`, plus `fetch_br_anp`, `fetch_ar_energia`, and `fetch_jp_meti` in `src/ets2_realism/fetch/global_tier1.py`) are no longer invoked by `run_price_fetch()`, yet ~600+ lines of standalone scraper code, `_FEED_PRECEDENCE` entries, and changelog source lists remain wired into the modules and batch helpers (`fetch_all_national_feeds()`, `fetch_all_global_tier1_feeds()`).
- Files: `src/ets2_realism/fetch/global_tier1.py`, `src/ets2_realism/fetch/national.py`, `src/ets2_realism/fetch/pipeline.py`, `src/ets2_realism/publish/changelog.py`
- Impact: Inflates `src/ets2_realism/fetch/global_tier1.py` to 1,509 lines (largest file in the repo) and `src/ets2_realism/fetch/national.py` to 953 lines, adds maintenance overhead for broken/cloud-blocked endpoints, and creates divergence between `run_price_fetch()` and `fetch_all_*_feeds()`.
- Fix approach: Move demoted standalone collectors into a clearly quarantined `fetch/experimental/` or deprecated module (or remove them once Tier 3 curation is permanent) and align `_FEED_PRECEDENCE` and `fetch_all_*_feeds()` with the active pipeline.

**Hardcoded ETS2 1.62 & 36-Country Assumptions Across Layers:**
- Issue: ETS2 `1.62` and the exact 36-country Vanilla+DLC set are hardcoded in multiple independent places rather than derived solely from the active baseline bundle (`manifest.json` + `countries.json`). Most critically, `src/ets2_realism/validate/invariants.py:171-186` hardcodes `expected_imperial = slug == "uk"` and `expected_leftside = slug == "uk"`, which will fail immediately if SCS releases an official Ireland, Cyprus, or Malta map DLC (`leftside_traffic: true`).
- Files: `src/ets2_realism/paths.py`, `src/ets2_realism/validate/_contents.py`, `src/ets2_realism/validate/invariants.py`, `src/ets2_realism/normalize/currencies.py`, `src/ets2_realism/merge/load_order.py`, `src/ets2_realism/package/metadata.py`, `src/ets2_realism/package/icons.py`, `src/ets2_realism/package/builder.py`, `src/ets2_realism/publish/release.py`, `src/ets2_realism/normalize/lockfile.py`
- Impact: Upgrading to ETS2 `1.63+` or adding a new official SCS map DLC requires coordinated manual edits across ~10 modules (including `EXPECTED_CORE_COUNTRY_SLUGS`, `VANILLA_SLUG_TO_ISO2`, `DEFAULT_BASELINE_REL`, `target_game_version="1.62"`, hardcoded `"36 COUNTRIES"` icon text, and `description.txt` copy).
- Fix approach: Derive core country sets, `leftside_traffic`/`imperial_units` expectations, baseline game version strings, and description counts dynamically from the loaded `BaselineManifest` and `CountriesBaseline` rather than module-level constants.

**Module Import-Time Filesystem I/O and Global Registry Binding:**
- Issue: `src/ets2_realism/normalize/currencies.py:19-20,191-192` executes `resolve_bundled_path()` and synchronously reads and Pydantic-validates both `data/mappings/currencies.json` (47 KB) and `data/curated/tier3_fuel_baselines.json` (47 KB) at module import time, binding module-level globals (`ALL_REFERENCE_FX_RATES`, `ALL_CURRENCY_SANITY_BANDS`, etc.) to whichever repo checkout/CWD was active during import. `src/ets2_realism/audit/osm_speeds.py:51` similarly resolves `DEFAULT_ALLOWLIST_PATH` at import time.
- Files: `src/ets2_realism/normalize/currencies.py`, `src/ets2_realism/audit/osm_speeds.py`
- Impact: Adds import-time filesystem traversal and Pydantic parsing overhead to every CLI command that transitively imports `normalize` (even `ets2-realism --version`), makes CWD-sensitive behavior harder to reason about, and forces tests to monkeypatch module globals rather than pass registries cleanly.
- Fix approach: Replace eager import-time loading with lazy cached accessor functions (calling `resolve_bundled_path()` on first use) and pass registry objects explicitly into normalization and pipeline functions.

**Duplicated Cross-Cutting Utilities & Private-Import Ignores:**
- Issue: Several shared helpers are copy-pasted across modules, and internal package boundaries rely on `# pyright: ignore[reportPrivateUsage]` (14 occurrences across 5 modules):
  - Permissive third-party SII decoding (`UTF-8` with `cp1252` fallback and LF normalization) is duplicated 4 times: `src/ets2_realism/merge/load_order.py:190`, `src/ets2_realism/merge/scanner.py:88`, `src/ets2_realism/merge/policy.py:80`, and `src/ets2_realism/merge/hardcoded_totems.py:102`.
  - `_sanitize_markdown_inline` is duplicated in `src/ets2_realism/publish/changelog.py:62` and `src/ets2_realism/audit/osm_speeds.py:112`, and `_format_github_output_line` is duplicated in `src/ets2_realism/publish/workflow_summary.py:149` and `src/ets2_realism/audit/workflow_summary.py:22` (partly due to the `audit/` vs `publish/` isolation wall).
  - `fetch_bytes_with_retry()` and `_post_bytes_with_retry()` duplicate ~100 lines of redirect/retry/error-redaction control flow in `src/ets2_realism/fetch/http.py:274-476`.
  - `_is_dir_junction()` is duplicated in `src/ets2_realism/vfs/dir_archive.py:24`, `src/ets2_realism/validate/workshop.py:85`, and `src/ets2_realism/publish/ledger.py:60`.
  - `FORBIDDEN_LICENSE_TAINT_PATTERNS` is duplicated in `src/ets2_realism/audit/taint.py:15-27` and `src/ets2_realism/validate/invariants.py:46-58` (intentional due to AST quarantine walls, but creates drift risk if one list is updated without the other).
- Files: `src/ets2_realism/merge/load_order.py`, `src/ets2_realism/merge/scanner.py`, `src/ets2_realism/merge/policy.py`, `src/ets2_realism/merge/hardcoded_totems.py`, `src/ets2_realism/fetch/http.py`, `src/ets2_realism/publish/changelog.py`, `src/ets2_realism/publish/workflow_summary.py`, `src/ets2_realism/audit/osm_speeds.py`, `src/ets2_realism/audit/workflow_summary.py`, `src/ets2_realism/audit/taint.py`, `src/ets2_realism/validate/invariants.py`, `src/ets2_realism/validate/_contents.py`, `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/sii/document.py`
- Impact: Bug fixes (such as escape/encoding edge cases or retry semantics) must be applied in multiple files; private-symbol re-exports obscure intended internal APIs.
- Fix approach: Consolidate `decode_third_party_sii()` into `src/ets2_realism/sii/hygiene.py`, unify GET/POST retry loops inside `src/ets2_realism/fetch/http.py`, move `_is_dir_junction()` into `src/ets2_realism/paths.py` (stdlib-only leaf), promote internal cross-module validator/hygiene helpers to non-underscored module-internal APIs, and add a unit test asserting exact equality between the two `FORBIDDEN_LICENSE_TAINT_PATTERNS` tuples.

**Oversized Monolithic Source Files:**
- Issue: Five modules exceed 950 lines (`src/ets2_realism/fetch/global_tier1.py` at 1,509 lines, `src/ets2_realism/validate/invariants.py` at 1,210 lines, `src/ets2_realism/merge/load_order.py` at 1,172 lines, `src/ets2_realism/fetch/pipeline.py` at 1,025 lines, `src/ets2_realism/fetch/national.py` at 953 lines), plus `src/ets2_realism/merge/compose.py` (867), `src/ets2_realism/vfs/hashfs.py` (835), and `src/ets2_realism/fetch/tier2_portals.py` (832).
- Files: `src/ets2_realism/fetch/global_tier1.py`, `src/ets2_realism/validate/invariants.py`, `src/ets2_realism/merge/load_order.py`, `src/ets2_realism/fetch/pipeline.py`, `src/ets2_realism/fetch/national.py`
- Impact: High cognitive load when debugging a single country collector or invariant rule, large blast radius per edit, and longer review cycles.
- Fix approach: Split per-country collectors into per-region or per-source submodules under `fetch/`, separate `validate/invariants.py` into core vs. totem/locale vs. promods/combo invariant modules, and split `merge/load_order.py` into parsers (`game.log`, `profile.sii`, `modlist`), Workshop `versions.sii` resolver, and `BaselineVirtualArchive`/stack builder.

**Inconsistent Atomic File Write Discipline:**
- Issue: While `write_prices_lockfile()`, `_write_report_json()`, `_stage_validate_and_emit_combo_scs()`, `build_promods_edition()`, and `cli/_common.py::_write_bytes_atomic()` use temp-file + `os.replace()`, other writers still perform direct in-place `Path.write_bytes()` or non-atomic `shutil.rmtree()` + write sequences.
- Files: `src/ets2_realism/publish/ledger.py`, `src/ets2_realism/publish/release.py`, `src/ets2_realism/registry/snapshot.py`, `src/ets2_realism/baseline/extractor.py`, `src/ets2_realism/package/builder.py`
- Impact: An interrupted release or baseline write can leave truncated `state/published.json`, `CHANGELOG_*.md`, `realism-snapshot-*.json`, or half-written `dist/workshop/` trees on disk.
- Fix approach: Route all JSON, Markdown, and ZIP writes through a single shared atomic write helper (moved to a leaf utility or `paths.py`) and stage Core Workshop trees via temp dir + swap as `promods_builder.py` already does.

**Hardcoded `master` Branch in Release Workflow:**
- Issue: `.github/workflows/phase-a-release.yml:134,166,190,194` hardcodes `refs/heads/master` and `--base master`, whereas `.github/workflows/ci.yml:5-7` supports both `master` and `main`.
- Files: `.github/workflows/phase-a-release.yml`
- Impact: Renaming the default branch to `main` would silently disable `snapshots-latest` publishing and Release PR creation.
- Fix approach: Reference `${{ github.event.repository.default_branch }}` (or standardize explicitly on one branch across workflows).

## Known Bugs

**Rolling `snapshots-latest` Release Publishes Before Release PR Approval/Merge:**
- Symptoms: Public `snapshots-latest` GitHub Release assets (`realism-snapshot-{summer,winter}.json`, `SHA256SUMS.txt`) can diverge from `state/published.json` and `state/prices.lock.json` on `master`.
- Files: `.github/workflows/phase-a-release.yml`
- Trigger: `.github/workflows/phase-a-release.yml:133-164` runs `gh release upload snapshots-latest ... --clobber` BEFORE lines `165-195` open/update the `release/phase-a-weekly` PR. If a maintainer rejects, modifies, or delays merging the Release PR, downstream `compose-local` users downloading `snapshots-latest` already receive unmerged snapshot data.
- Workaround: Re-run `phase-a-release.yml` with `force_run=true` after fixing any issue, or trigger `snapshots-latest` publishing from a `push` workflow when `state/published.json` merges to `master`.

**`compose-local` Hardcodes `target_game_version="1.62"` for Steam Workshop Resolution:**
- Symptoms: Steam Workshop mods whose `versions.sii` specifies only version-gated packages for ETS2 `1.63+` (without a universal fallback entry) fail to resolve and are silently reported in `missing_load_order_entries`.
- Files: `src/ets2_realism/merge/load_order.py`, `src/ets2_realism/merge/compose.py`, `src/ets2_realism/cli/compose_cmd.py`
- Trigger: `compose_local()` (`src/ets2_realism/merge/compose.py:776-785`) calls `build_combo_vfs_stack()` without exposing or forwarding `target_game_version`, leaving `resolve_workshop_package_path()` (`src/ets2_realism/merge/load_order.py:629,989`) fixed at `"1.62"`.
- Workaround: Pass `--unpacked-defs` or an explicit archive path in `--modlist` until `--game-version` is wired through `compose-local`.

**Weekly Tier 3 FX Jitter Generates Excessive Changelog Noise & Forced Snapshot Churn:**
- Symptoms: `CHANGELOG_SUMMER.md` and `CHANGELOG_WINTER.md` are 56.8 KB each with ~160+ verbose 9-grade diff lines per release (e.g., `KW`: `0.1168 -> 0.1169`), and `snapshots_changed` evaluates to `true` nearly every week even when zero fuel prices or statutory laws changed.
- Files: `src/ets2_realism/fetch/pipeline.py`, `src/ets2_realism/publish/changelog.py`, `CHANGELOG_SUMMER.md`, `CHANGELOG_WINTER.md`
- Trigger: Every weekly run recomputes 183 Tier 3 / ProMods curated EUR/L baselines into local currencies at 4 decimal places (`pipeline.py:293-295,786-807`), and `changelog.py` emits a full 9-grade diff line for every territory with any `0.0001` change.
- Workaround: None currently; fix by rolling up sub-threshold FX-only local-price drift in `changelog.py` (e.g., grouping Tier 3 FX-only updates under a single summary line while itemizing actual EUR/L or live-feed changes).

**Active Live Feed Failures & Staleness Observed in Committed `state/prices.lock.json`:**
- Symptoms: The committed `state/prices.lock.json` (`updated_at: 2026-12-12T22:39:06Z`) contains 6 active alerts: `es_miteco` HTTP 503 (`feed_outage`), `md_anre` request timeout (`tier2_portal_outage` -> `price_lockfile_retained`), `no_ssb_09654` 72 days old (`stale_tier2_monthly`, limit 45d), `fuel_prices_eu` supplemental LPG jump dropped for `GR` (40.2%), and `NL` requiring a manual `--allow-jump` override (110.6% jump).
- Files: `state/prices.lock.json`, `src/ets2_realism/fetch/national.py`, `src/ets2_realism/fetch/tier2_portals.py`, `src/ets2_realism/fetch/pipeline.py`
- Trigger: Routine weekly execution against upstream government endpoints (`es_miteco` 50 MiB endpoint returning 503, `md_anre` exceeding 10s Tier 2 timeout, Norway SSB publication lag exceeding 45 days).
- Workaround: Existing circuit breakers retain prior lockfile entries safely, and `--allow-jump` allows manual overrides after verification.

## Security Considerations

**Untrusted Remote XML / OOXML Parsing Without `defusedxml`:**
- Risk: Online fuel and FX collectors parse untrusted remote XML (`ecb_xml`, `cbr_xml`) and `.xlsx` ZIP/XML workbooks (`ec_weekly_oil_bulletin`, `ch_bfs_lik`, `jp_meti`) using stdlib `xml.etree.ElementTree` and `openpyxl`. Regex-only `<!(?:DOCTYPE|ENTITY)\b` screening could theoretically miss exotic XML parser quirks or deeply nested/malformed OOXML structures inside `openpyxl`.
- Files: `src/ets2_realism/fetch/http.py`, `src/ets2_realism/fetch/_parsing.py`, `src/ets2_realism/fetch/ec_bulletin.py`, `src/ets2_realism/fetch/tier2_portals.py`, `src/ets2_realism/fetch/global_tier1.py`
- Current mitigation: Strict HTTPS host allowlists, 30 MiB response cap (`2 MiB` XML cap, `20 MiB` XLSX cap), `validate_ooxml_zip_safety()` enforcing 256-entry / 64 MiB uncompressed streaming caps and UTF-8/UTF-16 `DOCTYPE`/`ENTITY` rejection, plus 5,000-row workbook caps.
- Recommendations: Consider adding `defusedxml` (PSF-2.0 license, clean-room compatible) for `parse_xml_safe()` and monitor `openpyxl` advisories closely.

**Partial API Secret Redaction Coverage:**
- Risk: `redact_url_secrets()` (`src/ets2_realism/fetch/http.py:36-39,54-56`) masks only 5 query-parameter names (`apikey`, `api_key`, `token`, `key`, `code`). If a future collector sends credentials in a differently named query parameter or header (or an exception echoes a raw token outside `key=...`), raw secrets could leak into `FetchRunReport.alerts` or `dist/fetch_summary.json`. Only `src/ets2_realism/fetch/global_tier1.py:144-148` defines `_scrub_secret(msg, secret)`; `src/ets2_realism/fetch/national.py` (which uses `TANKERKOENIG_API_KEY`) does not apply literal-secret scrubbing.
- Files: `src/ets2_realism/fetch/http.py`, `src/ets2_realism/fetch/national.py`, `src/ets2_realism/fetch/global_tier1.py`, `src/ets2_realism/fetch/pipeline.py`
- Current mitigation: `redact_url_secrets()` covers the current query parameter names (`apikey`, `api_key`, `code`) and `tests/test_live_canaries.py:209-213` asserts non-leakage on live runs.
- Recommendations: Promote `_scrub_secret()` into `src/ets2_realism/fetch/http.py` and apply it universally to all keyed collectors (including `fetch_de_tankerkoenig` and `fetch_cl_cne` Bearer auth errors).

**GitHub Actions Push Credentials Persisted During Untrusted Network Fetch:**
- Risk: `.github/workflows/phase-a-release.yml:30-31` checks out the repo with `contents: write` and default `persist-credentials: true`, keeping the Git push credential in `.git/config` while running external HTTP collectors and `openpyxl` parsing.
- Files: `.github/workflows/phase-a-release.yml`
- Current mitigation: Workflow pins all third-party Actions to 40-char commit SHAs, disallows inline Python, and restricts HTTP targets via host allowlists.
- Recommendations: Set `persist-credentials: false` on `actions/checkout` in `.github/workflows/phase-a-release.yml` and pass an explicit `http.extraheader` auth header solely to the final `git push` command.

**Untrusted Local Mod Archive & Filesystem Discovery Handling:**
- Risk: `DirectoryArchive` (`src/ets2_realism/vfs/dir_archive.py`), `load_order.py`, and `paths.py` read user-controlled directories, Steam `libraryfolders.vdf`, Windows Registry keys, and arbitrary third-party `.scs`/`.zip` archives. Path resolution checks (`resolve().is_relative_to(...)`) followed by `open()` have a minor TOCTOU window on local filesystems.
- Files: `src/ets2_realism/vfs/dir_archive.py`, `src/ets2_realism/merge/load_order.py`, `src/ets2_realism/paths.py`
- Current mitigation: Strong defense-in-depth — UNC/SMB path rejection (`_is_safe_local_vdf_path` prevents NTLMv2 leaks), symlink and NTFS directory junction rejection, `128 MiB` bounded stream reads (`read_stream_bounded`), and zero decryption of `AEM!`/`3nK`/encrypted ZIP archives.
- Recommendations: Keep all tools strictly local/unprivileged; avoid ever exposing `VfsStack` or `compose_local` as a networked or elevated service without OS-level sandboxing.

## Performance Bottlenecks

**Double Full Edition Build in `run_phase_a_release()`:**
- Problem: Whenever canonical content changes, `run_phase_a_release()` invokes `build_core_edition()` twice per edition (writing 579 Workshop files and compressing the local ZIP twice), then validates both the unpacked tree and the local ZIP from disk.
- Files: `src/ets2_realism/publish/release.py`, `src/ets2_realism/package/builder.py`
- Cause: `src/ets2_realism/publish/release.py:207-246` builds to disk with `initial_version` solely to run `compute_workshop_canonical_sha256(built.workshop_dir)`, then rebuilds the entire edition a second time when `final_version != built.package_version`.
- Improvement path: Compute `canonical_sha256` directly over the in-memory `workshop_files: dict[str, bytes]` map before writing anything to disk, then stamp `manifest.sii` with `final_version` and write once. This halves disk I/O in production releases and substantially accelerates `tests/test_publish_release.py`.

**Pure-Python CityHash64 and Full Entry-Table Loading on Large HashFS Archives:**
- Problem: Opening and walking large ETS2/ProMods HashFS v1/v2 `.scs` archives is CPU-bound in pure Python.
- Files: `src/ets2_realism/vfs/cityhash.py`, `src/ets2_realism/vfs/hashfs.py`, `src/ets2_realism/merge/load_order.py`
- Cause: `cityhash64()` (`src/ets2_realism/vfs/cityhash.py`) performs 64-bit bitwise mixing in Python loops, and `HashFsV1Archive`/`HashFsV2Archive` re-hashes every path during BFS traversal while holding all archive records in memory (`dict[int, _HashFsRecord]`).
- Improvement path: `_ComboScopedArchive` (`src/ets2_realism/merge/load_order.py:837-884`) already narrows `compose-local` walks to `def/` and `locale/`; extend scoped prefix walks to `promods_builder.py`, and memoize `hash_vfs_path()` for repeated seed/directory lookups if multi-hundred-mod combos show measurable latency.

**Large In-Memory Payloads in Fuel Collectors (`es_miteco` & OOXML Double-Buffering):**
- Problem: `fetch_es_miteco()` buffers up to 50 MiB of JSON (~12,000 Spanish stations) in RAM and parses it into Python dicts (`src/ets2_realism/fetch/national.py:76,650-733`), and OOXML collectors (`ec_bulletin.py`, `tier2_portals.py`, `global_tier1.py`) decompress every ZIP member in `validate_ooxml_zip_safety()` and then pass the full bytes to `openpyxl.load_workbook(io.BytesIO(raw_xlsx))`.
- Files: `src/ets2_realism/fetch/national.py`, `src/ets2_realism/fetch/_parsing.py`, `src/ets2_realism/fetch/ec_bulletin.py`, `src/ets2_realism/fetch/tier2_portals.py`
- Cause: Upstream Spain MITECO publishes all retail stations in one monolithic JSON document; `validate_ooxml_zip_safety()` streams each member into memory to scan for XML declarations prior to `openpyxl` parsing.
- Improvement path: Keep `read_only=True, data_only=True` on all `openpyxl` loads (already used in `ec_bulletin.py`), and consider streaming/filtering `es_miteco` or tightening worker concurrency if running in memory-constrained containers.

**HTTP Retry Backoff Lacks `Retry-After` Support and Jitter:**
- Problem: Concurrent collectors hitting HTTP `429` or `503` retry with fixed deterministic delays (`0.5s`, `1.0s`) without honoring `Retry-After` headers or adding random jitter. Also `fetch_de_tankerkoenig()` fetches 5 German cities sequentially inside one worker slot.
- Files: `src/ets2_realism/fetch/http.py`, `src/ets2_realism/fetch/national.py`
- Cause: `fetch_bytes_with_retry()` and `_post_bytes_with_retry()` (`src/ets2_realism/fetch/http.py:332-335,442-445`) compute `backoff_seconds * (2**attempt)` without inspecting `response.headers.get("retry-after")`.
- Improvement path: Parse numeric `Retry-After` (capped at a safe ceiling, e.g., `10s`) and add bounded jitter (seeded/bypassable via `sleep_fn` in tests).

## Fragile Areas

**15+ Government Web Scrapers & Portal Heuristics:**
- Files: `src/ets2_realism/fetch/ec_bulletin.py`, `src/ets2_realism/fetch/national.py`, `src/ets2_realism/fetch/global_tier1.py`, `src/ets2_realism/fetch/tier2_portals.py`, `src/ets2_realism/fetch/_html.py`
- Why fragile: Relies on HTML link-text scoring (`discover_ec_wob_xlsx_url`, `discover_uk_desnz_csv_url`), multi-language header matching, HTML table scraping (`md_anre`, `mk_erc`, `sa_aramco`), and cloud-IP-sensitive government portals. Four collectors (`it_mimit`, `br_anp`, `ar_energia`, `jp_meti`) have already been demoted from the weekly pipeline due to upstream blocking/instability.
- Safe modification: Always add fixture-backed regression tests in `tests/test_fetch_*.py` and validate against live endpoints via `pytest -m live_network tests/test_live_canaries.py` before re-enabling or changing selectors.
- Test coverage: Mocked unit tests are thorough, but live canary tests (`tests/test_live_canaries.py`) are not scheduled in CI, so upstream markup drift is only noticed on Friday release runs.

**ProMods Archive Discovery, Fuel Prefix Maps & Hardcoded Totem Signatures:**
- Files: `src/ets2_realism/merge/promods_discovery.py`, `src/ets2_realism/merge/promods_fuel.py`, `src/ets2_realism/merge/hardcoded_totems.py`
- Why fragile: Depends on ProMods filename regexes (`promods-(?:eu-)?def...`), 67+ hardcoded `fp_<prefix>_<grade>` mappings including collision guards (`mn` -> `ME` in `pm_fuel` vs. `MN` in `pm_tgs_fuel`), hardcoded currency formatting regime sets, and 8 exact JRR board filenames (`JRR_NUMERIC_BOARD_SIGNATURES`). Any new ProMods pack, renamed archive, or community map board rename silently falls back or skips patching.
- Safe modification: Inspect new ProMods/map archives with `ets2-realism vfs list` before updating regexes or prefix maps; preserve collision tests in `tests/test_promods_fuel.py` and `tests/test_hardcoded_totems.py`.
- Test coverage: Covered by synthetic fixtures; real ProMods archive integration tests (`@pytest.mark.local_promods`) are skipped in CI.

**Incomplete `--game-dir` Mounting in Combo & ProMods Builders:**
- Files: `src/ets2_realism/merge/load_order.py`, `src/ets2_realism/merge/promods_builder.py`
- Why fragile: When `--game-dir` is passed, both `build_combo_vfs_stack()` (`load_order.py:1002-1009`) and `build_promods_edition()` (`promods_builder.py:268-274`) mount ONLY `game_dir / "def.scs"` and skip `dlc_*.scs` archives, even though `data/baselines/ets2_1.62_def/manifest.json` confirms country files exist in `dlc_it.scs` (9), `dlc_balt.scs` (4), `dlc_north.scs` (3), `dlc_iberia.scs` (2), and `dlc_fr.scs` (1).
- Safe modification: Verify whether `def.scs` alone contains all canonical country definitions for the target ETS2 version or mount `dlc_*.scs` country layers consistently with `baseline/extractor.py`.
- Test coverage: `tests/test_compose_local.py` and `tests/test_promods_builder.py` mostly test with `BaselineVirtualArchive` or synthetic `def.scs`; real `--game-dir` runs are skipped in CI.

**Volatile & Dual-Regime Currency Sanity Envelopes:**
- Files: `data/mappings/currencies.json`, `src/ets2_realism/normalize/currencies.py`, `src/ets2_realism/normalize/fx.py`
- Why fragile: Hyperinflationary and dual-regime currencies (`IRR`, `VES`, `SYP`, `KPW`, `ARS`, `LBP`) require hand-maintained `sanity_min`/`sanity_max` bands and `excluded_providers` overrides (e.g., `SYP` 100:1 redenomination excluding `fawazahmed0`, `KPW` excluding `frankfurter_v2`, `IRR` recently jumping 47x from official to commercial market band). Sudden devaluations or redenominations can reject live FX quotes or produce extreme local totem price swings.
- Safe modification: Update `data/mappings/currencies.json` alongside `verified_date` and `regime_note`, then run `tests/test_normalize_fx.py` and `tests/test_live_canaries.py`.
- Test coverage: Well-tested offline in `tests/test_normalize_fx.py`, but real-world currency regime shifts are only caught during weekly fetches or manual canary runs.

**Windows-Specific Discovery & Filesystem Code Untested in Linux-Only CI:**
- Files: `src/ets2_realism/paths.py`, `src/ets2_realism/vfs/dir_archive.py`, `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/publish/ledger.py`
- Why fragile: `winreg` Steam discovery (`_windows_steam_registry_roots`), `ctypes` `SHGetKnownFolderPath` (`_windows_documents_dir`), Windows drive-letter/UNC path filtering, and NTFS directory junction detection (`_is_dir_junction`) only execute natively on `win32`, while `.github/workflows/ci.yml` runs solely on `ubuntu-latest`.
- Safe modification: Test any path/VFS changes locally on Windows (`uv run pytest`) in addition to Linux CI, and preserve strict `sys.platform == "win32"` guards for `basedpyright`.
- Test coverage: Mocked unit tests exist in `tests/test_paths_discovery.py` and `tests/test_vfs_archives.py`, but real Windows OS calls and wheel smoke-tests never run in CI.

## Scaling Limits

**Curated Tier 3 Fuel Baseline Maintenance Cliff (84% of Territories Static):**
- Current capacity: `state/prices.lock.json` tracks 225 territories, of which only 36 come from live feeds (`ec_weekly_oil_bulletin: 25` + 11 single-country feeds), while 183 are static curated baselines (`148` `tier3_curated_baseline`, `35` `promods_curated_seed`) and 6 are `baseline_1.62_seeded` (`AL`, `BA`, `ME`, `RS`, `TR`, `XK`).
- Limit: All 187 entries in `data/curated/tier3_fuel_baselines.json` carry `verified_date` values of `2026-11-25` or `2026-12-02`. Once 180 days elapse (`TIER3_CURATED_STALE_DAYS` in `src/ets2_realism/normalize/lockfile.py:46`, around May–June 2027), all 187 territories will simultaneously cross into `stale_tier3_curated`.
- Scaling path: Stagger periodic manual refreshes by region or onboard additional open government/statistical feeds where clean-room licenses permit.

**Overpass API Spot-Check Hard Ceiling:**
- Current capacity: `MAX_OVERPASS_ISO2S = 10` countries per run (`src/ets2_realism/audit/overpass.py:28`) with sequential `1.5s` throttling and `25s` Overpass query timeout against a single public instance (`overpass-api.de`).
- Limit: Cannot audit all 225 territories via Overpass in a single workflow run (and `.github/workflows/osm-speed-audit.yml` has a 15-minute job timeout).
- Scaling path: Keep Overpass strictly as a targeted `<=10`-country manual spot-check while relying on `westnordost/osm-legal-default-speeds` JSON for full 225-country monthly drift scans.

**In-Memory Payload Buffering & ZIP Re-Read Hashing:**
- Current capacity: Core/ProMods/Combo builders store all generated files in `dict[str, bytes]` (~579 files, ~1–2 MB total text/JPEG) and `write_deterministic_zip()` (`src/ets2_realism/package/builder.py:115`) hashes by calling `zip_path.read_bytes()` in one allocation.
- Limit: Memory usage scales linearly with total mod payload size; fine for Zero-DDS text mods, but unsuitable if large binary assets (`.dds`/`.pmg`/`.bank`) were ever added.
- Scaling path: Hash ZIP output incrementally in chunks (e.g., `hashlib.file_digest(fh, "sha256")`) instead of `zip_path.read_bytes()`.

## Dependencies at Risk

**Optional External API Keys Silently Skip Without Alerting:**
- Risk: `de_tankerkoenig` (`TANKERKOENIG_API_KEY`), `us_eia_v2` (`EIA_API_KEY`), `cl_cne` (`CNE_API_TOKEN`), and `kr_opinet` (`OPINET_API_KEY`) silently return `ok=True, skipped=True` when env vars are unset (`src/ets2_realism/fetch/pipeline.py:552-561`). None of those 4 sources currently appear in committed `state/prices.lock.json`.
- Impact: Missing or cleared GitHub Actions repository secrets go unnoticed as `ok=True`, silently degrading DE/US/CL/KR from live Tier 1 feeds back to EC WOB / Tier 3 baselines.
- Migration plan: Emit an informational/warning status counter in `publish format-summary` listing skipped keyed feeds explicitly so maintainers see when secrets are unset.

**Narrow Version Pins on `httpx` and `pytest`:**
- Risk: `pyproject.toml:13,32` pins `"httpx>=0.28,<0.29"` and `"pytest>=9.2,<9.3"` tightly to single minor versions.
- Impact: Security or bugfix releases in `httpx 0.29+` or `pytest 9.3+` will be blocked from resolution until `pyproject.toml` is manually updated.
- Migration plan: Widen upper bounds to `<1` (for `httpx`) or `<10` (for `pytest`) once compatibility is verified, relying on `uv.lock` for deterministic reproducibility.

**Uncontracted Free Upstream APIs & `tzdata` Freshness:**
- Risk: Weekly automation relies on free community/public endpoints (`api.frankfurter.dev/v2`, `@fawazahmed0/currency-api`, `fuel-prices.eu`, `huggingface.co/datasets/FionnHughes/eu-weekly-oil-bulletin`, `westnordost.github.io`, `overpass-api.de`), and seasonal DST math relies on locked `tzdata>=2025.2` (`pyproject.toml:17`, `uv.lock`).
- Impact: Upstream endpoint deprecation/rate-limiting breaks live price updates until patched; stale `tzdata` in `uv.lock` can emit outdated UTC offsets when countries change DST laws.
- Migration plan: Periodically bump `tzdata` in `uv.lock` (e.g., quarterly) and retain multi-provider fallbacks (`ecb_xml`, `cbr_xml`, jsDelivr + Cloudflare Pages mirrors, `fionnhughes_ec_wob`).

## Missing Critical Features

**Manual-Only Steam Workshop Upload Handoff:**
- Problem: `.github/workflows/phase-a-release.yml` builds and validates `dist/workshop/{summer,winter}/`, uploads an artifact bundle, and opens a Release PR, but requires manual download and SCS Workshop Uploader (AppID `421800`) execution before merging (`src/ets2_realism/publish/workflow_summary.py:25-34`).
- Blocks: Fully unattended weekly Core Edition updates on Steam Workshop.

**Six Core Vanilla ETS2 Countries Lack Live Fuel Feeds:**
- Problem: Six of the 36 Vanilla+DLC ETS2 countries (`AL`, `BA`, `ME`, `RS`, `TR`, `XK`) still carry `source: "baseline_1.62_seeded"` in `state/prices.lock.json`.
- Blocks: Real-world weekly fuel price updates for Western Balkans and Turkey in the Core Editions.

**No `--game-version` Override in `compose-local` CLI:**
- Problem: `ets2-realism compose-local` (`src/ets2_realism/cli/compose_cmd.py`, `src/ets2_realism/merge/compose.py`) does not expose `target_game_version` to `build_combo_vfs_stack()` / `resolve_workshop_package_path()`.
- Blocks: Seamless Workshop `versions.sii` package selection when ETS2 advances to `1.63+`.

**No Windows CI Runner or Windows Wheel Smoke-Test:**
- Problem: `.github/workflows/ci.yml` executes lint, typecheck, pytest, and standalone wheel smoke tests exclusively on `ubuntu-latest`.
- Blocks: Automated regression detection for Windows-specific Steam discovery, `ctypes` Documents resolution, NTFS junction handling, and Windows CLI packaging.

## Test Coverage Gaps

**Branch Coverage Disabled in CI Gate:**
- What's not tested: Conditional branch coverage is disabled (`branch = false` in `pyproject.toml:91`; line-only 85% gate in `.github/workflows/ci.yml:44`), allowing partially exercised `if`/`elif`/fallback branches in complex orchestrators to pass undetected.
- Files: `pyproject.toml`, `.github/workflows/ci.yml`, `src/ets2_realism/fetch/pipeline.py`, `src/ets2_realism/validate/invariants.py`, `src/ets2_realism/merge/load_order.py`, `src/ets2_realism/merge/compose.py`
- Risk: Silent regressions on rare error-handling or fallback branches (e.g., partial FX outages, unusual SII edge cases, or combo protection states).
- Priority: Medium

**Opt-In Live Network Canaries Never Run on a CI Schedule:**
- What's not tested: All 30 live endpoint tests in `tests/test_live_canaries.py` (`pytestmark = pytest.mark.live_network`) are deselected by default (`pyproject.toml:82`) and not invoked by any scheduled GitHub Actions workflow. Demoted feeds and WAF-sensitive Tier 2 portals also `pytest.xfail` on upstream errors, and keyed feeds `pytest.skip` when secrets are unset.
- Files: `tests/test_live_canaries.py`, `pyproject.toml`, `.github/workflows/ci.yml`
- Risk: Upstream API schema changes, TLS/redirect changes, or selector drift go undetected until the Friday release job fails.
- Priority: High

**Real ETS2 & ProMods Archive Integration Tests Excluded from CI:**
- What's not tested: `@pytest.mark.local_ets2` (3 tests in `tests/test_baseline_contracts.py`, `tests/test_compose_local.py`) and `@pytest.mark.local_promods` (4 tests in `tests/test_promods_builder.py`, `tests/test_compose_local.py`) are excluded in `.github/workflows/ci.yml:44` because proprietary SCS/ProMods archives cannot be committed.
- Files: `tests/test_baseline_contracts.py`, `tests/test_promods_builder.py`, `tests/test_compose_local.py`, `.github/workflows/ci.yml`
- Risk: Subtle HashFS v2, ProMods layout, or ETS2 update incompatibilities only surface during manual local developer testing.
- Priority: Medium

**No Direct Unit Test Suites for Modular CLI Subcommand Registrars & `_manifest.py`:**
- What's not tested: `src/ets2_realism/cli/{audit,compose,fetch,package,publish,registry,validate,vfs}_cmd.py` and `src/ets2_realism/validate/_manifest.py` have no dedicated unit test modules and are only covered indirectly through `cli.main()` and `validate.workshop` integration tests.
- Files: `src/ets2_realism/cli/audit_cmd.py`, `src/ets2_realism/cli/compose_cmd.py`, `src/ets2_realism/cli/fetch_cmd.py`, `src/ets2_realism/cli/package_cmd.py`, `src/ets2_realism/cli/publish_cmd.py`, `src/ets2_realism/cli/registry_cmd.py`, `src/ets2_realism/cli/validate_cmd.py`, `src/ets2_realism/cli/vfs_cmd.py`, `src/ets2_realism/validate/_manifest.py`
- Risk: CLI argument validation edge cases, non-zero exit code formatting, and internal manifest helper error branches can regress without targeted unit coverage.
- Priority: Low

**Windows OS Integration Paths Untested in Automated CI:**
- What's not tested: Real `winreg` queries, `ctypes` `SHGetKnownFolderPath`, NTFS directory junctions, and Windows standalone wheel execution.
- Files: `src/ets2_realism/paths.py`, `src/ets2_realism/vfs/dir_archive.py`, `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/publish/ledger.py`, `.github/workflows/ci.yml`
- Risk: Windows-only regressions break the primary ETS2 player platform despite green Ubuntu CI.
- Priority: High

**Slow End-to-End Release Tests Without Session Reuse:**
- What's not tested / degraded: `tests/test_publish_release.py` (1,094 lines) repeatedly runs full `run_phase_a_release()` cycles (double-building and validating 579-file Workshop trees + ZIPs per test) rather than isolating diff-gating from full packaging, causing full `--cov` runs on Windows to take multiple minutes.
- Files: `tests/test_publish_release.py`, `tests/conftest.py`, `src/ets2_realism/publish/release.py`
- Risk: Slow local test feedback loop discourages developers from running the full coverage suite before pushing.
- Priority: Medium

---

*Concerns audit: 2026-12-13*
