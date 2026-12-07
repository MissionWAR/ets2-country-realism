# Roadmap: ETS2 Country Realism

## Milestones

- ✅ **v1.0 — Phase A Semi-Auto Workshop & Local Map Combo Release** (Phases 1–5, 21/21 plans, 24/24 requirements) — Shipped 2026-11-26 ([Archive](milestones/v1.0-ROADMAP.md) | [Requirements](milestones/v1.0-REQUIREMENTS.md) | [Audit](v1.0-MILESTONE-AUDIT.md))
- 🚧 **v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening** (Phases 6–10, 20 requirements) — In Progress

## Phases

<details>
<summary>✅ v1.0 — Phase A Semi-Auto Workshop & Local Map Combo Release (Phases 1–5) — SHIPPED 2026-11-26</summary>

- [x] **Phase 1: VFS, 1.62 Baseline Extraction & Structural SII Engine** (4/4 plans) — completed 2026-11-16
- [x] **Phase 2: Realism Registry, Seasonal Core Builds & Offline Validator (Phase A)** (5/5 plans) — completed 2026-11-20
- [x] **Phase 3: Open European Fuel/FX Pipeline & Zero-DDS Totem Engine** (4/4 plans) — completed 2026-11-22
- [x] **Phase 4: ProMods Companion Builder & Local Map Combo Composer** (4/4 plans) — completed 2026-11-25
- [x] **Phase 5: Global Tier 1/2/3 Coverage & Internal OSM Audit** (4/4 plans) — completed 2026-11-26

Full phase details archived in [milestones/v1.0-ROADMAP.md](milestones/v1.0-ROADMAP.md).

</details>

### 🚧 v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening

- [x] **Phase 6: VFS/SII Performance Foundation & Shared Formatters** (3/3 plans) — completed 2026-12-01. Chunked 64 KiB bounded I/O across 6 call sites, `VfsStack` prefix/lazy indexing, `ZipArchive` duplicate diagnostics, batched `speed_limits.py` edits, single-pass SII hygiene diagnostics, and consolidated `sii/format.py`.
- [x] **Phase 7: Standalone Wheel Packaging, Platform Discovery & Dynamic `anchor_year`** (4/4 plans) — completed 2026-12-02. Hatchling `_ets2_realism_data` wheel bundling (`576.0 KiB`, 240 clean-room files), stdlib leaf `paths.py`, unified version `1.1.0`, cross-platform Steam/ETS2 discovery, dynamic `default_anchor_year()`, `--anchor-year` CLI flags with `--snapshot` exclusion, and isolated `-S` 6-command wheel smoke suite.
- [x] **Phase 8: Live-Feed & FX Reliability, Bounded Concurrency & Live Canaries** (6/6 plans) — completed 2026-12-02. All 6 PR `#1` feed fixes (`nl_cbs_80416ned`, `no_ssb_09654`, open `CC BY 4.0` `fuel_prices_eu` D2 `.csv.gz`, BFS DAM `ch_bfs_lik` `.xlsx`, `sa_aramco` 3-pass card parser, `ar_energia`), dual-regime FX `excluded_providers` (`SYP`/`KPW`) + `IRR`/`VES` bands, 5 defunct Tier 2 retirements + curated `RU`/Tier 3 refresh, live `ubuntu-latest` triage (`46903937109`) + clean D-07 demotion of `ar_energia`/`it_mimit`/`br_anp`/`jp_meti`, 6-stage concurrent `fetch/pipeline.py` with `_HostLimitedTransport(max_per_host=2)` & `--max-workers`, and 30 opt-in `@pytest.mark.live_network` canaries (`< 90s` SLA).
- [x] **Phase 9: Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture** - Split `validate/workshop.py` (single-pass SII parse), decompose `merge/compose.py` (5 stages), modularize `cli/` (`cli/audit_cmd.py` sole `audit/` importer), modernize AST/GPL-free contract tests, and add shared session fixtures + Python 3.12 `sysmon` coverage config. (completed 2026-12-06)
- [x] **Phase 10: CI Supply-Chain Hardening, Workflow CLI Summary Helpers & Release Docs** - Quarantined `publish`/`audit` workflow summary subcommands replacing all 6 inline Python heredocs, 40-char SHA-pinned GitHub Actions, CI `--cov-fail-under=85` + external-CWD wheel smoke test, and synchronized v1.1 docs & config. (completed 2026-12-07)

## Phase Details

### Phase 6: VFS/SII Performance Foundation & Shared Formatters
**Goal**: Archive reading, VFS stack indexing, duplicate-entry validation, and SII lane rewriting operate at near-native speed across Windows and Linux using shared SII formatting and single-pass hygiene diagnostics.
**Depends on**: Nothing (first phase of v1.1; builds on shipped v1.0)
**Requirements**: PERF-01, PERF-02, PERF-03
**Research**: Skip (standard patterns; 160× Windows `read(MAX+1)` benchmark and all 5 call sites empirically verified in `v1.1-SUMMARY.md`)
**Success Criteria** (what must be TRUE):
  1. Reading files through `vfs/dir_archive.py`, `audit/taint.py`, `merge/load_order.py`, `registry/snapshot.py`, and `fetch/_parsing.py` streams in 64 KiB chunks via a shared `read_stream_bounded()` helper while enforcing exact existing DoS byte caps, eliminating Windows 128 MiB per-file buffer allocations and cutting `validate_workshop_package()` wall time from ~19.5s to ~1–2s.
  2. `VfsStack` supports optional `index_prefixes` filtering and lazy `get_meta()` caching while preserving existing ergonomics (`not hasattr(stack, "_seeded_prefixes")`), and `ZipArchive` emits structured `ArchiveDiagnostic("duplicate_entry")` on duplicate normalized paths mapped to SCS validator error `"00003"`.
  3. `sii/speed_limits.py` batches all lane edits through `SiiDocument.apply_edits()` in at most 2 lex scans per file while preserving comments, regions, and safe multi-insert anchor ordering.
  4. `SiiDocument.input_diagnostics` and shared `_validate_scan_hygiene()` surface raw BOM/CRLF hygiene issues in a single parse pass, and all SII serialization/escaping helpers are consolidated into `src/ets2_realism/sii/format.py` with backwards-compatible `format_sii_string` re-exports intact.
**Plans**: 3 plans (Complete — 2026-12-01)
- [x] `06-01-PLAN.md` (Wave 1, `PERF-01`) — Shared `64 KiB` `read_stream_bounded()` in `vfs/types.py` wired across all 6 bounded read sites (`vfs/{zip_archive,dir_archive}.py`, `audit/taint.py`, `merge/load_order.py`, `registry/snapshot.py`, `fetch/_parsing.py`).
- [x] `06-03-PLAN.md` (Wave 1, `PERF-03`) — Consolidated `sii/format.py`, `_extract_input_hygiene()` / `_validate_scan_hygiene()` + `SiiDocument.{input_diagnostics,all_diagnostics}` + 5 `str | bytes | SiiDocument` parser overloads, and batched `SiiDocument.apply_edits()` in `sii/speed_limits.py` (`<= 2` scans/file).
- [x] `06-02-PLAN.md` (Wave 2, `PERF-02`, depends on `06-01`) — `VfsStack` `index_prefixes` + lazy `_IndexSlot`/`_resolved_cache`, `merge/` adoption, and `ZipArchive` `"duplicate_entry"` mapped to SCS `"00003"` in `validate/workshop.py`.

### Phase 7: Standalone Wheel Packaging, Platform Discovery & Dynamic `anchor_year`
**Goal**: Users can install `ets2-country-realism` `1.1.0` from a standalone wheel (`pip install` / `uv tool install`) and run every CLI workflow from any working directory on Windows, Linux, or macOS without hardcoded workstation paths or a hardcoded `2026` anchor year.
**Depends on**: Phase 6
**Requirements**: PKG-01, PKG-02, PKG-03, PKG-04
**Research**: Skip (standard patterns; Hatchling `_ets2_realism_data` non-shadowing layout and cross-platform Steam/ETS2 discovery verified in `v1.1-SUMMARY.md`)
**Success Criteria** (what must be TRUE):
  1. Building the wheel offline (`uv build --wheel --no-build-isolation --offline`) bundles clean-room `data/{laws,mappings,curated,baselines/ets2_1.62_def}`, `assets/icons`, and read-only fallback `state/prices.lock.json` inside sibling package `_ets2_realism_data` without shadowing editable `uv sync` installs, and installing the `.whl` allows running `ets2-realism` (`compose-local`, `package promods`, `validate`, `registry`) from an arbitrary external non-repo directory while keeping all write outputs strictly CWD-relative.
  2. Package version `1.1.0` is single-sourced in `pyproject.toml` and `ets2_realism.__version__` (via `importlib.metadata`), and `src/ets2_realism/paths.py` is a stdlib-only leaf module resolving bundled read-only data via `explicit > repo checkout > wheel resources`.
  3. ETS2 game, Steam Workshop, and Documents/`mod/` paths auto-discover cleanly on Windows (`winreg`, `SHGetKnownFolderPath`, bounded UNC-rejecting `libraryfolders.vdf`), Linux (`$XDG_DATA_HOME`, native/Flatpak/Snap Steam, Proton), and macOS (`~/Library/Application Support`) with zero hardcoded `D:\` defaults and uniform `explicit > ETS2_*_DIR env > auto-discovery > canonical default` precedence.
  4. No module hardcodes `DEFAULT_ANCHOR_YEAR = 2026`; seasonal timezone offsets default dynamically via `default_anchor_year(ref_date)`, and both `ets2-realism package promods` and `ets2-realism compose-local` accept an explicit `--anchor-year` CLI flag.
**Plans**: 4 plans (Complete — 2026-12-02)
- [x] `07-01-PLAN.md` (Wave 1, `PKG-01`, `PKG-02`, `PKG-03`) — Hatchling `_ets2_realism_data` wheel bundling & unmapped `sdist`, single-sourced version `1.1.0` + offline `uv.lock`/`hatchling` sync, stdlib-only leaf `src/ets2_realism/paths.py` (bundled resource resolution + cross-platform Steam/ETS2 discovery + bounded UNC-rejecting VDF parser), mocked cross-platform tests (`tests/test_paths_discovery.py`), and targeted `tests/test_cli_scaffold.py` lockstep updates.
- [x] `07-02-PLAN.md` (Wave 2, `PKG-01`, `PKG-03`, depends on `07-01`) — Migrate non-`anchor_year` consumers (`normalize/currencies.py`, `baseline/{extractor,__init__}.py`, `merge/{promods_discovery,load_order,aliases}.py`, `fetch/pipeline.py`, `audit/osm_speeds.py`) to `paths.py`, purge `DEFAULT_ETS2_GAME_DIR` and hardcoded `D:\` defaults, and add external-CWD / discovery tests.
- [x] `07-03-PLAN.md` (Wave 2, `PKG-01`, `PKG-03`, `PKG-04`, depends on `07-01`) — Add `default_anchor_year()` (`1970..2100` bounds), propagate `anchor_year: int | None = None` & bundled read-only path defaults across `registry/`, `package/builder.py`, `publish/release.py`, `merge/{promods_builder,compose}.py`, and `cli.py`, expose `--anchor-year` on `package promods` & `compose-local` with strict `--snapshot` mutual exclusion, atomically remove `DEFAULT_ANCHOR_YEAR`, and purge `D:\ETS2Data` from `tests/test_compose_local.py`.
- [x] `07-04-PLAN.md` (Wave 3, `PKG-01`, `PKG-02`, depends on `07-01`, `07-02`, `07-03`) — Standalone offline Hatchling wheel packaging & isolated external-CWD 6-command CLI smoke test suite (`tests/test_wheel_packaging.py`) plus live `uv build --wheel --no-build-isolation --offline` and workspace clean-sweep audit.

### Phase 8: Live-Feed & FX Reliability, Bounded Concurrency & Live Canaries
**Goal**: Weekly live fuel and FX collection runs reliably, deterministically, and well inside CI budgets with zero PR `#1` alert noise, strict TLS hygiene, bounded concurrent HTTP fetching, and opt-in live-network canary verification.
**Depends on**: Phase 7
**Requirements**: FEED-01, FEED-02, FEED-03, FEED-04, FEED-05
**Research**: **Needs pre-plan check** — download and inspect one live copy of BFS DAM `su-d-05.02.91` `.xlsx` (sheet names and date/column layout) before implementing `fetch_ch_bfs_lik()`, plus perform live `ubuntu-latest` triage for `ar_energia`, `it_mimit`, `br_anp`, and `jp_meti`.
**Success Criteria** (what must be TRUE):
  1. All 6 deterministically broken PR `#1` live feeds (`nl_cbs_80416ned`, `no_ssb_09654`, `fuel_prices_eu`, `ch_bfs_lik`, `sa_aramco`, `ar_energia`) fetch and parse current prices against their updated upstream APIs/formats while retaining `CC BY 4.0` / BFS `OPEN-BY` attributions and strict TLS `verify=True`.
  2. `data/mappings/currencies.json` and `normalize/fx.py` apply updated `IRR`/`VES` sanity envelopes and optional per-currency `excluded_providers` (`SYP` excluding `fawazahmed0`; `KPW` excluding `frankfurter_v2`) without weakening the 10% cross-validation gate on convertible currencies.
  3. The 5 persistently CA/WAF/HTML-broken Tier 2 portals (`ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, `za_dmre_cef`) are cleanly reclassified to refreshed `data/curated/tier3_fuel_baselines.json`, and live `ubuntu-latest` triage resolves `ar_energia`, `it_mimit`, `br_anp`, and `jp_meti` (demoting any persistently Azure-IP-blocked feed cleanly so weekly runs emit zero permanent alert noise).
  4. `fetch/pipeline.py` executes as 6 typed internal stages using bounded two-stage `ThreadPoolExecutor` concurrency over one shared hardened `httpx.Client` wrapped in `_HostLimitedTransport(max_per_host=2)` with `--max-workers` (`1..16`) and per-request `timeout` overrides (including Tier 2 `10s`/1-retry caps), producing deterministic canonical output and alert ordering across all worker counts.
  5. Default `pytest` stays 100% offline via `-m "not live_network"` in `pyproject.toml`, while opt-in `pytest -m live_network tests/test_live_canaries.py` verifies live Core FX, active Tier 1/Tier 2 feeds, a concurrent dry-run fetch completing in `< 90s`, and `westnordost` OSM speed rules.
**Plans**: 6 plans (Complete — 2026-12-02)
- [x] `08-01-PLAN.md` (Wave 1, `FEED-04` Part A) — `_SemaphoreReleasingStream`, `_HostLimitedTransport(max_per_host=2)`, pool-sized `create_http_client()`, per-request `timeout: float | httpx.Timeout | None` on GET/POST helpers, `validate_max_workers()`/`run_bounded_tasks()`, Tier 2 timeout/retry constants, bounded `max_workers` in `fetch/fx.py`, and net-new `tests/test_fetch_http.py`.
- [x] `08-02-PLAN.md` (Wave 1, `FEED-02`) — `CurrencyMetadataEntry` `excluded_providers`/`regime_note` + `CURRENCY_EXCLUDED_PROVIDERS`, canonical 151-entry `data/mappings/currencies.json` (`IRR`/`VES`/`SYP`/`KPW`), pre-sanity exclusion + intentional single-source promotion (`fallback_used=False`, 0 warnings) preserving the 10% cross-validation gate in `normalize/fx.py`, and lockstep tests.
- [x] `08-03-PLAN.md` (Wave 2, `FEED-01` EU/Global + `FEED-03` `D-07` tuning + `FEED-04`, depends on `08-01`) — `fuel_prices_eu` migration to official open `CC BY 4.0` D2 daily CSV.GZ (`fp-d2-national-daily.csv.gz`, bounded 16 MiB gzip stream, `"does not grant a licence"` filter) + public `EU27_ISO2S`, `nl_cbs_80416ned` `$filter` 30d/90d lookback + `now_date`, `no_ssb_09654` PxWebApi v2 URL, `ar_energia` `precios-en-surtidor` + allowlisted `http->https` + `40s` timeout, `it_mimit` `45s` timeout + headers, `br_anp`/`jp_meti` headers, and collector `max_workers`.
- [x] `08-04-PLAN.md` (Wave 3, `FEED-01` Tier 2 + `FEED-03` retirements/Tier 3 + `FEED-04`, depends on `08-01`, `08-02`, `08-03`) — Live-verified `ch_bfs_lik` BFS DAM `su-d-05.02.91` `.xlsx` parser (`OPEN-BY` + OOXML safety), `sa_aramco` heading/card parser, complete removal of 5 defunct Tier 2 portals (`ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, `za_dmre_cef`) across `fetch/`, `normalize/lockfile.py`, `publish/changelog.py`, and tests, curated `RU` (`187` entries) + refreshed `tier3_fuel_baselines.json`, `tier3_baselines`-first `seed_initial_lockfile()`, `RETIRED_LIVE_SOURCES` migration, and `EU27_ISO2S` `fuel_prices_eu` primary/fallback semantics.
- [x] `08-05-PLAN.md` (Wave 4, `FEED-04` Part B, depends on `08-04`) — 6-stage typed `fetch/pipeline.py` decomposition with two-stage bounded `ThreadPoolExecutor` (`max_workers=1..16`, inline bypass at `1`, canonical slot gathering without `as_completed()`, Tier 2 `min(timeout, 10.0)`/1-retry cap, sequential `de_tankerkoenig`), `--max-workers` on `ets2-realism fetch`, and offline barrier-parallelism & reversed-delay determinism tests.
- [x] `08-06-PLAN.md` (Wave 5, `FEED-05` + `FEED-03` live triage, depends on `08-05`, checkpoint) — `pyproject.toml` `live_network` marker + `-m "not live_network"` default deselection, net-new `tests/test_live_canaries.py` (Core FX, active Tier 1/Tier 2, D2 CSV.GZ, secret non-leakage, `westnordost` OSM rules, `< 90s` concurrent dry-run), and live `ubuntu-latest` triage checkpoint (`46903937109`) + clean demotion of `ar_energia`, `it_mimit`, `br_anp`, `jp_meti`.

### Phase 9: Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture
**Goal**: Monolithic v1.0 core modules are decomposed into cohesive units with preserved public/test seams, dynamic AST & GPL-free lockfile isolation gates, and fast session-fixture + `sysmon` coverage infrastructure.
**Depends on**: Phase 8
**Requirements**: ARCH-01, ARCH-02, ARCH-03, ARCH-04
**Research**: Skip (standard patterns; refactor seams, monkeypatch targets, and Python 3.12 `coverage.py` `sysmon` behavior empirically verified in `v1.1-SUMMARY.md`)
**Success Criteria** (what must be TRUE):
  1. `validate/workshop.py` is split into `_manifest.py`, single-pass `_contents.py` (using Phase 6's `SiiDocument.input_diagnostics` and `_validate_scan_hygiene()` to cut SII scans by 3×), and facade `workshop.py`, and `merge/compose.py` is decomposed into 5 typed internal stages while keeping all public exports and test monkeypatch seams intact.
  2. `src/ets2_realism/cli.py` is replaced by the modular `src/ets2_realism/cli/` package (`__init__.py`, `_common.py`, per-domain `*_cmd.py`) where `cli/audit_cmd.py` is the sole repository importer of `ets2_realism.audit`, preserving `ets2_realism.cli:main`, `build_parser`, and test monkeypatch seams.
  3. `tests/test_cli_scaffold.py` removes brittle exact-subpackage and exact-version-pin coupling while dynamically enforcing AST DAG isolation walls (stdlib-only leaf `paths.py`, `audit/` quarantine, offline domain walls) and an automated `uv.lock` GPL-free dependency gate.
  4. Shared session-scoped read-only fixtures in `tests/conftest.py` (guarded by teardown SHA-256 anti-mutation checks) accelerate heavy package/validator/taint test modules without state bleed, and `[tool.coverage.*]` configures `core = "sysmon"` and `branch = false` for fast Python 3.12 line coverage.
**Plans**: 8/8 plans complete
**Wave 1**
- [x] 09-01-PLAN.md — Split `validate/workshop.py` into `_manifest.py`, single-pass `_contents.py`, and facade `workshop.py` with unified `_parse_and_record_sii_hygiene()` and scan-count spy tests (`ARCH-01`).
- [x] 09-02-PLAN.md — Decompose `merge/compose.py` into 5 typed internal stages + 3 frozen dataclasses in-place while preserving public exports and AST walls (`ARCH-01`).
- [x] 09-03-PLAN.md — Create Wave 0 shared fixture infrastructure (`tests/__init__.py`, `tests/_fixtures.py`, `tests/conftest.py` with 4 SHA-256 anti-mutation-guarded session fixtures, `tests/test_session_fixtures.py`), `[tool.coverage.*]` `sysmon` config, and `.gitignore` `.coverage*` entries (`ARCH-04`).

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 09-04-PLAN.md — Replace `src/ets2_realism/cli.py` with modular `src/ets2_realism/cli/` tracer (`__init__.py` w/ 3 monkeypatch seams, `__main__.py`, `_common.py`, quarantined `audit_cmd.py`, `vfs_cmd.py`, `baseline_cmd.py`, temporary `_legacy.py`) + 2-line scaffold lockstep (`ARCH-02`).
- [x] 09-05-PLAN.md — Migrate heavy test batch 1 (`test_validate_workshop.py`, `test_validate_invariants.py`, `test_license_taint_gate.py`, `test_package_builder.py`) to shared session fixtures (`ARCH-04`).
- [x] 09-06-PLAN.md — Migrate heavy test batch 2 (`test_publish_ledger.py`, `test_publish_release.py`, `test_promods_builder.py`, `test_compose_local.py`) to shared session fixtures and targeted `no_totems=True` (`ARCH-04`).

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 09-07-PLAN.md — Complete `src/ets2_realism/cli/` migration (`registry_cmd.py`, `fetch_cmd.py`, `validate_cmd.py`, `package_cmd.py`, `publish_cmd.py`, `compose_cmd.py`), remove `_legacy.py`, and verify wheel packaging + `python -m ets2_realism.cli` (`ARCH-02`).

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 09-08-PLAN.md — Modernize `tests/test_cli_scaffold.py` with dynamic AST DAG walls and 3-header GPL-free `uv.lock` gate, and record measured Python 3.12 `sysmon` coverage baseline (`ARCH-03`, `ARCH-04`).

### Phase 10: CI Supply-Chain Hardening, Workflow CLI Summary Helpers & Release Docs
**Goal**: All three GitHub Actions workflows are supply-chain hardened with verified 40-char Action SHAs, zero inline Python heredocs, enforced line-coverage and external-CWD wheel smoke gates, and fully synchronized v1.1 documentation and project metadata.
**Depends on**: Phase 9
**Requirements**: CI-01, CI-02, CI-03, CI-04
**Research**: Skip (standard patterns; verified 40-char Action commit SHAs and workflow summary contracts documented in `v1.1-SUMMARY.md`)
**Success Criteria** (what must be TRUE):
  1. `ets2-realism publish format-summary` (`publish/workflow_summary.py`) and `ets2-realism audit format-summary` (`audit/workflow_summary.py`) are unit-tested, strictly AST-quarantined from each other, and replace all 6 duplicated inline Python heredocs in `.github/workflows/phase-a-release.yml` and `.github/workflows/osm-speed-audit.yml`.
  2. Every third-party `uses:` reference across `.github/workflows/{ci,phase-a-release,osm-speed-audit}.yml` is pinned to a verified immutable 40-char commit SHA, and workflow contract tests enforce both universal SHA pinning and zero inline Python heredocs.
  3. `.github/workflows/ci.yml` enforces `COVERAGE_CORE=sysmon` `--cov=ets2_realism --cov-fail-under=85 --no-cov-on-fail` and runs an offline wheel build (`uv build --wheel --no-build-isolation --offline`) plus standalone external-CWD CLI smoke test.
  4. `README.md`, `CONTRIBUTING.md`, `docs/{USER_GUIDE,CLI_REFERENCE,ARCHITECTURE}.md`, and `.planning/config.json` (`"project_code": "ETS2R"`) accurately reflect standalone `uv tool install`/`pip install`, `--max-workers`, `--anchor-year`, the new workflow summary subcommands, and the v1.1 modular architecture.
**Plans**: 6/6 plans complete
**Wave 1**
- [x] 10-01-PLAN.md — Implement shared `_emit_text_output()` in `cli/_common.py`, quarantined `publish/workflow_summary.py` (`ets2-realism publish format-summary`), `publish/__init__.py` re-exports, and publish unit/CLI tests in `tests/test_workflow_summary.py` (`CI-01`).

**Wave 2** *(blocked on `10-01`)*
- [x] 10-02-PLAN.md — Implement quarantined `audit/workflow_summary.py` (`ets2-realism audit format-summary` in sole-importer `cli/audit_cmd.py`), `audit/__init__.py` re-exports, and complete audit unit/CLI test matrix in `tests/test_workflow_summary.py` (`CI-01`).

**Wave 3** *(blocked on `10-02`)*
- [x] 10-03-PLAN.md — Harden `.github/workflows/ci.yml` (verified 40-char Action SHAs, `persist-credentials: false`, `COVERAGE_CORE=sysmon` `--cov-fail-under=85 --no-cov-on-fail`, explicit `ets2-realism audit taint`, offline wheel build + isolated `/tmp` 5-command pure-CLI smoke test) and update `tests/test_cli_scaffold.py::test_ci_workflow_configuration()` in lockstep (`CI-02`, `CI-03`).

**Wave 4** *(blocked on `10-01`, `10-02`, `10-03`)*
- [x] 10-04-PLAN.md — Harden `.github/workflows/phase-a-release.yml` and `.github/workflows/osm-speed-audit.yml` (40-char Action SHAs, `persist-credentials: false` on read-only audit checkout, replace all 6 inline Python heredocs with `publish`/`audit format-summary`) and modernize `tests/test_publish_workflow.py` with universal SHA-pinning & zero-inline-Python contract gates (`CI-01`, `CI-02`, `CI-03`).
- [x] 10-05-PLAN.md — Update `.planning/config.json` (`"project_code": "ETS2R"`) and refresh `README.md` and `CONTRIBUTING.md` for v1.1 standalone distribution, 5 active Tier 2 portals, `sysmon` coverage, `live_network` canaries, GPL-free `uv.lock` gate, and offline wheel smoke commands (`CI-04`).
- [x] 10-06-PLAN.md — Synchronize `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, and `docs/ARCHITECTURE.md` with v1.1 standalone install, cross-platform discovery, `--max-workers`, `--anchor-year`, `format-summary` subcommands, modular architecture, and zero stale `0.1.0`/`cli.py`/`D:\` references (`CI-04`).

## Progress

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 1. VFS, 1.62 Baseline Extraction & Structural SII Engine | v1.0 | 4/4 | Complete | 2026-11-16 |
| 2. Realism Registry, Seasonal Core Builds & Offline Validator | v1.0 | 5/5 | Complete | 2026-11-20 |
| 3. Open European Fuel/FX Pipeline & Zero-DDS Totem Engine | v1.0 | 4/4 | Complete | 2026-11-22 |
| 4. ProMods Companion Builder & Local Map Combo Composer | v1.0 | 4/4 | Complete | 2026-11-25 |
| 5. Global Tier 1/2/3 Coverage & Internal OSM Audit | v1.0 | 4/4 | Complete | 2026-11-26 |
| 6. VFS/SII Performance Foundation & Shared Formatters | v1.1 | 3/3 | Complete | 2026-12-01 |
| 7. Standalone Wheel Packaging, Platform Discovery & Dynamic `anchor_year` | v1.1 | 4/4 | Complete | 2026-12-02 |
| 8. Live-Feed & FX Reliability, Bounded Concurrency & Live Canaries | v1.1 | 6/6 | Complete | 2026-12-02 |
| 9. Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture | v1.1 | 8/8 | Complete    | 2026-12-06 |
| 10. CI Supply-Chain Hardening, Workflow CLI Summary Helpers & Release Docs | v1.1 | 6/6 | Complete    | 2026-12-07 |

## Future Milestone Scope (Deferred Candidates)

### v2.0 Full-Auto Publishing (Deferred until Phase A proven across live weekly cycles)
- **PUB-V2-01**: Full-auto GitHub Actions `steamcmd +workshop_build_item` publishing using inline post-self-update 30-second TOTP (`STEAM_SHARED_SECRET`), dedicated unrestricted (`$5+`) Steam publisher account owning `227300`, `steam-workshop-prod` Environment approval, isolated matrix jobs (`summer`, `winter`), and sanitized logging (`GHSA-mj96-mh85-r574`).
- **PUB-V2-02**: Multi-day hidden-item (`visibility: 2`) Workshop verification spike proving zero `config.vdf` token rot (`#56`), Workshop metadata preservation, clean ETS2 `1.62+` `game.log.txt` loading, and SCS Workshop Uploader (`421800`) re-adoption after clearing `mod_items_data.sii`.
