# Requirements: ETS2 Country Realism

**Defined:** 2026-11-27
**Milestone:** v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening
**Core Value:** One public, open-source (`MIT` / `CC BY 4.0`), reproducible pipeline generating bug-free **Summer** and **Winter** ETS2 `1.62+` country realism mods and Zero-DDS multi-currency gas-station totems — preserving map-mod geometry, zones, and regions cleanly across Vanilla+DLC, ProMods (`EU + ME + MA + TGS`), and arbitrary global map combos via `ets2-realism compose-local`.

## v1.1 Requirements

Requirements for the **v1.1** milestone. Every requirement maps to exactly one phase in `ROADMAP.md` (Phases 6–10).

### VFS & SII Performance & Shared Engine

- [x] **PERF-01**: Replace unchunked `read(MAX + 1)` calls with a shared 64 KiB `read_stream_bounded()` helper across all 5 affected call sites (`vfs/dir_archive.py`, `audit/taint.py`, `merge/load_order.py`, `registry/snapshot.py`, `fetch/_parsing.py`), preserving exact DoS byte limits while eliminating Windows `128 MiB` per-file buffer allocation overhead.
- [x] **PERF-02**: Add optional `index_prefixes` filtering and lazy `get_meta()` caching directly to `VfsStack` (preserving `not hasattr(stack, "_seeded_prefixes")` ergonomics), and emit structured `ArchiveDiagnostic("duplicate_entry")` on duplicate normalized paths in `ZipArchive` mapped to SCS error `"00003"` in `validate/workshop.py`.
- [x] **PERF-03**: Batch `speed_limits.py` lane edits via `SiiDocument.apply_edits()` (≤2 lex scans per file with safe multi-insert anchor ordering), expose `SiiDocument.input_diagnostics` + `_validate_scan_hygiene()` for raw BOM/CRLF visibility and single-pass SII parsing, and consolidate duplicated SII formatters into `src/ets2_realism/sii/format.py`.

### Standalone Packaging, Platform Discovery & Ergonomics

- [x] **PKG-01**: Bundle clean-room static registries (`data/laws`, `data/mappings`, `data/curated`, `data/baselines/ets2_1.62_def`, `assets/icons`, and read-only fallback `state/prices.lock.json`) into a Hatchling sibling data package `_ets2_realism_data` without shadowing editable installs (`uv sync`), backed by a stdlib-only leaf `src/ets2_realism/paths.py` resolving `explicit > repo checkout > wheel resources` while keeping all write targets strictly CWD-relative.
- [x] **PKG-02**: Single-source package version `1.1.0` in `pyproject.toml` and `src/ets2_realism/__init__.py` (via `importlib.metadata`), add `hatchling>=1.27,<2` to dev dependencies for offline wheel builds (`uv build --wheel --no-build-isolation --offline`), and verify standalone built-wheel installation and CLI execution (`compose-local`, `package promods`, `validate`, `registry`) from an arbitrary external non-repo working directory.
- [x] **PKG-03**: Replace hardcoded `D:\` workstation path defaults with cross-platform Windows/Linux/macOS Steam (`winreg`, bounded UNC-rejecting `libraryfolders.vdf`, Flatpak/Snap/Proton) and ETS2 Documents/`mod/` auto-discovery in `paths.py` (re-exported by existing modules), preserving `explicit > ETS2_*_DIR env > auto-discovery > canonical default` precedence.
- [x] **PKG-04**: Remove hardcoded `DEFAULT_ANCHOR_YEAR = 2026` across `registry/timezone.py`, `registry/snapshot.py`, `package/builder.py`, `merge/{promods_builder,compose}.py`, and `cli.py` via `default_anchor_year(ref_date)`, and expose `--anchor-year` on `package promods` and `compose-local`.

### Live-Feed Reliability, Bounded Concurrency & Canaries

- [x] **FEED-01**: Fix all 6 deterministically broken live feeds surfaced by PR `#1`: `nl_cbs_80416ned` (`$filter=Perioden ge ...` with 90d fallback), `no_ssb_09654` (`valueCodes[PetroleumProd]=*&valueCodes[ContentsCode]=Priser`), `fuel_prices_eu` (migrated to official open `CC BY 4.0` D2 daily `fp-d2-national-daily.csv.gz` after `/live/api.php` returned HTTP 403, covering live 4-grade `IT` & `IS` with `"does not grant a licence"` filter), `ch_bfs_lik` (BFS DAM `su-d-05.02.91` `.xlsx` `OPEN-BY`), `sa_aramco` (heading card parser for Gasoline 91/95/98 & Diesel), and `ar_energia` (`precios-en-surtidor` slug + allowlisted `http://`→`https://` upgrade + 40s timeout).
- [x] **FEED-02**: Update live-verified extended FX sanity envelopes in `data/mappings/currencies.json` (`IRR`, `VES`) and add optional per-currency `excluded_providers` support in `normalize/fx.py` (`SYP` excluding legacy-scale `fawazahmed0` post-2026-01-01 100:1 redenomination; `KPW` excluding state-peg `frankfurter_v2`) without weakening the 10% cross-validation gate on convertible currencies.
- [x] **FEED-03**: Cleanly reclassify the 5 persistently non-public-CA/WAF/HTML-broken Tier 2 portals (`ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, `za_dmre_cef`) to Tier 3 without ever weakening TLS `verify=True`, refresh `data/curated/tier3_fuel_baselines.json`, and triage `ar_energia`, `it_mimit`, `br_anp`, and `jp_meti` against live `ubuntu-latest` (demoting any persistently Azure-IP-blocked feed cleanly for zero permanent weekly alert noise).
- [x] **FEED-04**: Decompose `fetch/pipeline.py` into 6 typed internal stages and implement bounded concurrent HTTP fetching via two-stage `ThreadPoolExecutor` sharing one hardened sync `httpx.Client` wrapped in `_HostLimitedTransport(max_per_host=2)`, configurable `--max-workers`, per-request `timeout` overrides (`float | httpx.Timeout`, with Tier 2 `10s`/1-retry caps), and strictly deterministic canonical output/alert ordering.
- [x] **FEED-05**: Register opt-in `@pytest.mark.live_network` (deselected by default via `pyproject.toml` `addopts`) and implement `tests/test_live_canaries.py` verifying live Core FX, active EU/Global Tier 1 & Tier 2 feeds, concurrent dry-run fetch (`< 90s`), and `westnordost` OSM speed rules.

### Modular Architecture & Fast Test Coverage

- [x] **ARCH-01**: Split `validate/workshop.py` into `_manifest.py`, `_contents.py` (single-pass SII validation leveraging `SiiDocument.input_diagnostics` and `_validate_scan_hygiene()`), and facade `workshop.py`, and decompose `merge/compose.py` into 5 typed internal stages while preserving all public exports and test monkeypatch seams.
- [x] **ARCH-02**: Split `src/ets2_realism/cli.py` into modular `src/ets2_realism/cli/` package (`__init__.py`, `_common.py`, per-domain `*_cmd.py`) with `cli/audit_cmd.py` as the sole repo importer of `ets2_realism.audit`, preserving `ets2_realism.cli:main`, `build_parser`, and test monkeypatch seams.
- [x] **ARCH-03**: Modernize `tests/test_cli_scaffold.py` to remove brittle exact-subpackage and exact-version-pin coupling while keeping dynamic AST DAG isolation walls (`paths.py` stdlib-only leaf, `audit/` quarantine, offline domain walls) and adding an automated `uv.lock` GPL-free dependency gate.
- [x] **ARCH-04**: Introduce shared session-scoped read-only fixtures in `tests/conftest.py` (with teardown SHA-256 anti-mutation guards) across the heavy package/validator/taint test modules, and configure `[tool.coverage.*]` (`core = "sysmon"`, `branch = false`) for near-native Python 3.12 coverage speed.

### CI Supply-Chain Hardening & Workflow Polish

- [x] **CI-01**: Add two strictly AST-quarantined CLI summary subcommands — `ets2-realism publish format-summary` (`publish/workflow_summary.py`) and `ets2-realism audit format-summary` (`audit/workflow_summary.py`) — with dedicated unit tests, removing all 6 duplicated inline Python heredocs from `.github/workflows/phase-a-release.yml` and `.github/workflows/osm-speed-audit.yml`.
- [x] **CI-02**: Pin all third-party GitHub Actions (`actions/checkout`, `astral-sh/setup-uv`, `actions/upload-artifact`) to verified immutable 40-char commit SHAs across all 3 workflows, and enforce universal `uses: <owner>/<repo>@[0-9a-f]{40}` and zero-inline-heredoc assertions in workflow contract tests.
- [x] **CI-03**: Enforce `COVERAGE_CORE=sysmon` `--cov=ets2_realism --cov-fail-under=85 --no-cov-on-fail` and an external-CWD standalone wheel smoke test (`uv build --wheel --no-build-isolation --offline`) in `.github/workflows/ci.yml`.
- [x] **CI-04**: Sync documentation (`README.md`, `CONTRIBUTING.md`, `docs/{USER_GUIDE,CLI_REFERENCE,ARCHITECTURE}.md`) and `.planning/config.json` (`"project_code": "ETS2R"`) to reflect standalone `uv tool install`/`pip install`, `--max-workers`, `--anchor-year`, new summary subcommands, and v1.1 architecture.

## Future Requirements (v2.0+)

Deferred until Phase A semi-auto Workshop publishing is proven across consecutive live weekly cycles:

### Automated Steam Workshop Publishing (v2.0)

- **PUB-V2-01**: Full-auto GitHub Actions `steamcmd +workshop_build_item` publishing using inline post-self-update 30-second TOTP (`STEAM_SHARED_SECRET`), dedicated unrestricted (`$5+`) Steam publisher account owning `227300`, `steam-workshop-prod` Environment approval, isolated matrix jobs (`summer`, `winter`), and sanitized logging (`GHSA-mj96-mh85-r574`).
- **PUB-V2-02**: Multi-day hidden-item (`visibility: 2`) Workshop verification spike proving zero `config.vdf` token rot (`#56`), Workshop metadata preservation, clean ETS2 `1.62+` `game.log.txt` loading, and SCS Workshop Uploader (`421800`) re-adoption after clearing `mod_items_data.sii`.

## Out of Scope

Explicitly excluded from v1.1 (consistent with v1.0 invariants and v2.0 boundaries):

| Feature | Reason |
|---------|--------|
| Phase B SteamCMD Workshop publishing (`PUB-V2-01`, `PUB-V2-02`) | Deferred to v2.0 until Phase A manual Workshop uploads run cleanly across live weekly cycles |
| Weakening TLS `verify=True` or installing non-public state root CAs (`ru_rosstat`) | Security boundary violation; reclassified cleanly to Tier 3 |
| Scraping `GlobalPetrolPrices.com` (`CC BY-NC-ND`), `MyLPG.eu`, paid `IEA`, or bundling `CC BY-SA` OSM data | License contamination / TOS violation (`ETS2R-INV-LICENSE-TAINT`) |
| Bumping `RealismSnapshot` past `schema_version: 1` or expanding Core beyond 36 Vanilla+DLC countries | Preserves wire compatibility for offline `compose-local` and Workshop Core scope |
| Python 3.12 `--cov-branch` under `sysmon` | CPython 3.12 `coverage.py` falls back to slow `ctrace` for branch coverage; revisit on Python 3.14+ |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| PERF-01 | Phase 6 | Complete |
| PERF-02 | Phase 6 | Complete |
| PERF-03 | Phase 6 | Complete |
| PKG-01 | Phase 7 | Complete |
| PKG-02 | Phase 7 | Complete |
| PKG-03 | Phase 7 | Complete |
| PKG-04 | Phase 7 | Complete |
| FEED-01 | Phase 8 | Complete |
| FEED-02 | Phase 8 | Complete |
| FEED-03 | Phase 8 | Complete |
| FEED-04 | Phase 8 | Complete |
| FEED-05 | Phase 8 | Complete |
| ARCH-01 | Phase 9 | Complete |
| ARCH-02 | Phase 9 | Complete |
| ARCH-03 | Phase 9 | Complete |
| ARCH-04 | Phase 9 | Complete |
| CI-01 | Phase 10 | Complete |
| CI-02 | Phase 10 | Complete |
| CI-03 | Phase 10 | Complete |
| CI-04 | Phase 10 | Complete |

**Coverage:**
- v1.1 requirements: 20 total
- Mapped to phases: 20
- Unmapped: 0 ✓

---
*Requirements defined: 2026-11-27*
*Last updated: 2026-12-02 after Phase 8 completion (`FEED-01`..`FEED-05` complete; `12/20` v1.1 requirements complete)*
