# ETS2 Country Realism

## What This Is

A clean-room, open-source (**public GitHub repo**, `MIT` code / `CC BY 4.0` curated data) ETS2 `1.62+` country-realism data pipeline, mod compiler, and local map-combo composer written in Python `3.12+` (`uv`), maintained by **MissionWAR** (`ets2-country-realism` `1.1.0` / package `ets2_realism` / CLI `ets2-realism`). Installable standalone via `uv tool install` or `pip install` on Windows, Linux, and macOS (with bundled clean-room registries in `_ets2_realism_data` and cross-platform Steam/ETS2 path auto-discovery), it collects verified real-world global fuel prices, FX rates, seasonal speed limits, DST timezones, mandatory daytime running light laws, and axle mass limits into one canonical snapshot — producing:

1. **Steam Workshop Vanilla + DLC Core Editions:** **Summer** and **Winter** (built automatically via CI from ETS2 `1.62.3.3s` clean baselines).
2. **Steam Workshop ProMods Companion Editions:** **Summer (ProMods Edition)** and **Winter (ProMods Edition)** covering **ProMods Europe + ProMods Middle East + ProMods Maghreb + ProMods The Great Steppe** (compiled locally from the user's installed ProMods `def` packages so zero proprietary ProMods assets or copied `.scs` files are ever redistributed in the public repo).
3. **Local Map Combo Auto-Composer (`ets2-realism compose-local`):** A CLI tool consuming CI's global `realism-snapshot-{summer|winter}.json` (`225` territories) across any user's `mod/` load order (*RusMap*, *Trans-Siberian Truckway*, *UMCF*, *Beyond Map*, *Project Japan Relocated*, *Java Road Revolution*, *Southeast Asia*, *Roads of Chunghwa*, *EAA Rescaled*, Africa mods, etc.) to output a conflict-free `zz_ETS2_Realism_ComboPatch_{Summer|Winter}.scs`.

## Core Value

One public, open-source, reproducible pipeline generating bug-free **Summer** and **Winter** ETS2 country realism mods and multi-currency gas-station totems — preserving map-mod geometry, zones, and regions cleanly across Vanilla, ProMods, and arbitrary global Map Combos.

## Current State (v1.1 Shipped — 2026-12-07)

- **Shipped Version:** `v1.1` (`1.1.0`, `tag: v1.1`, `20/20` v1.1 requirements satisfied across Phases 6–10, `27/27` plans, `84/84` must-haves, `5/5` phases verified & code-reviewed, `5/5` Nyquist validation docs compliant, `0` open ASVS L2 threats, `0` license-taint violations).
- **Codebase:** `90` source Python modules (`28,097` LOC) + `56` test modules (`30,372` LOC) passing strict `ruff`, `basedpyright`, `843+` offline `pytest` tests (`90.54%` Python 3.12 `sysmon` line coverage vs `85%` CI floor), Offline SCS Workshop Validator, dynamic AST DAG isolation walls, 3-header `uv.lock` GPL-free gate, and `ETS2R-INV-LICENSE-TAINT`.
- **Distribution & UX:** Offline-buildable Hatchling wheel (`ets2_country_realism-1.1.0-py3-none-any.whl`) bundling `240` clean-room data/asset files in non-shadowing sibling `_ets2_realism_data`, stdlib-only leaf `paths.py` with cross-platform Windows/Linux/macOS Steam & ETS2 auto-discovery, and dynamic `default_anchor_year()` + `--anchor-year` CLI support.
- **Live Pipeline & CI Hardening:** All 6 PR `#1` broken feeds fixed (`nl_cbs_80416ned`, `no_ssb_09654`, open `CC BY 4.0` `fuel_prices_eu` D2 `.csv.gz`, BFS DAM `ch_bfs_lik`, `sa_aramco`, `ar_energia`) plus `fionnhughes_ec_wob` long/wide-format fallback support; dual-regime FX `excluded_providers` (`SYP`/`KPW`) & updated `IRR`/`VES` bands; 6-stage bounded concurrent `fetch/pipeline.py` (`_HostLimitedTransport(max_per_host=2)`, `--max-workers`, `< 90s` live dry-run SLA); 30 opt-in `@pytest.mark.live_network` canaries; 100% 40-char SHA-pinned GitHub Actions across all 3 workflows with zero inline Python heredocs (`publish format-summary` & `audit format-summary`).
- **Archive:** [MILESTONES.md](MILESTONES.md), [v1.1-ROADMAP.md](milestones/v1.1-ROADMAP.md), [v1.1-REQUIREMENTS.md](milestones/v1.1-REQUIREMENTS.md), [v1.1-MILESTONE-AUDIT.md](milestones/v1.1-MILESTONE-AUDIT.md).

<details>
<summary>Previous State: v1.0 Shipped — 2026-11-26</summary>

- **Shipped Version:** `v1.0` (`tag: v1.0`, `24/24` V1 requirements satisfied, `5/5` phases verified & code-reviewed, `5/5` Nyquist validation docs compliant).
- **Codebase:** `73` source modules (`26,090` LOC) + `45` test modules (`21,978` LOC) passing strict `ruff`, `basedpyright`, `pytest`, Offline SCS Workshop Validator, and `ETS2R-INV-LICENSE-TAINT` gates.
- **Data Coverage:** `225` countries/territories (`151` currencies, `119` map-mod aliases), `36` SCS `1.62.3.3s` Vanilla+DLC baselines, `460` Zero-DDS fuel sign boards across all `43` active locales.
- **Archive:** [v1.0-ROADMAP.md](milestones/v1.0-ROADMAP.md), [v1.0-REQUIREMENTS.md](milestones/v1.0-REQUIREMENTS.md), [v1.0-MILESTONE-AUDIT.md](v1.0-MILESTONE-AUDIT.md).

</details>

## Current Milestone: v2.0 Automated Workshop Publishing, Coach Realism & Patch Future-Proofing

**Goal:** Deliver hands-off, anomaly-gated Friday SteamCMD Workshop auto-publishing for live Summer & Winter editions, real-world Summer/Winter Coach (`bus`) speed limits, and one-command ETS2 game-patch drift detection & baseline refresh tooling.

**Target features:**
- **Phase B Hands-Off SteamCMD Publishing (`PUB-V2-01`):** Automated Friday GitHub Actions SteamCMD Workshop publishing for live Summer and Winter Vanilla+DLC Workshop items — isolated per-edition jobs, sanitized logging, automatic publish when validation & anomaly checks pass, and automatic pause + fallback Release PR / alert issue whenever anomalies, feed outages, or validator warnings trigger.
- **Hidden-Item Verification Spike (`PUB-V2-02`):** Pre-production verification against a separate hidden/unlisted Steam Workshop test item proving durable headless SteamCMD authentication (zero token rot across runs), clean ETS2 `1.62+` loading (`game.log.txt`), and zero breakage of SCS Workshop Uploader re-adoption before touching live Workshop IDs.
- **Real-World Coach (`bus`) Speed Limits:** Statutory audit and update of Summer & Winter `bus` speed limits across all 36 Vanilla+DLC countries and European ProMods territories (including winter coach speed reductions in FI/LT/EE and Coach/Tempo-100 accuracy), backed by the existing OSM drift audit and test suite.
- **ETS2 Game-Patch Drift Detector & Baseline Refresh:** One-command CLI workflow (`baseline diff` / `baseline refresh`) against a local ETS2 Steam install that detects added/removed countries, new `gas_*` fuel boards, changed locales, changed `mass_limit_per_axle_count[]`, `regions[]`, or `speed_limits.sii` vehicle classes, and updates clean-room `data/baselines/` safely for ETS2 `1.63+` and future map DLCs.

## Requirements

### Validated

- ✓ **v1.0 Core Pipeline (24/24):** HashFS v1/v2 + ZIP/dir VFS, ETS2 `1.62.3.3s` baselines, comment-preserving SII engine, `225`-territory registry, Dual Summer/Winter Core & Option 4b Zero-DDS 43-locale totems, Offline SCS Workshop Validator, 3-tier global FX/fuel pipeline, ProMods Companion Builder, `compose-local` map combo composer, Phase A CI release workflow, and AST-quarantined OSM speed audit — v1.0
- ✓ **PERF-01 / PERF-02 / PERF-03:** 64 KiB `read_stream_bounded()` across all 6 bounded read sites, `VfsStack` prefix/lazy indexing + `ZipArchive` duplicate diagnostics (`"00003"`), batched `SiiDocument.apply_edits()` (`<= 2` lex scans/file), single-pass SII hygiene diagnostics, and consolidated `sii/format.py` — v1.1
- ✓ **PKG-01 / PKG-02 / PKG-03 / PKG-04:** Sibling `_ets2_realism_data` wheel bundle (`1.1.0`), stdlib-only leaf `paths.py`, cross-platform Windows/Linux/macOS Steam & ETS2 auto-discovery (0 hardcoded `D:\` defaults), dynamic `default_anchor_year()`, `--anchor-year` CLI flags, and external-CWD wheel smoke suite — v1.1
- ✓ **FEED-01 / FEED-02 / FEED-03 / FEED-04 / FEED-05:** All 6 PR `#1` broken feeds fixed (+ `fionnhughes_ec_wob` long/wide CSV fallback), dual-regime FX `excluded_providers` (`SYP`/`KPW`) + `IRR`/`VES` bands, 5 defunct Tier 2 retirements + live `ubuntu-latest` triage/demotion, 6-stage bounded-concurrency `fetch/pipeline.py` (`_HostLimitedTransport(max_per_host=2)`, `--max-workers`), and 30 opt-in `@pytest.mark.live_network` canaries (`< 90s` SLA) — v1.1
- ✓ **ARCH-01 / ARCH-02 / ARCH-03 / ARCH-04:** Decomposed `validate/{workshop,_manifest,_contents}.py` (3× fewer SII scans), 5-stage `merge/compose.py`, modular 12-file `src/ets2_realism/cli/` package (`cli/audit_cmd.py` sole `audit/` importer), dynamic AST DAG walls + 3-header `uv.lock` GPL-free gate, SHA-256 guarded session fixtures, and Python 3.12 `sysmon` coverage (`90.54%`) — v1.1
- ✓ **CI-01 / CI-02 / CI-03 / CI-04:** Quarantined `publish format-summary` & `audit format-summary` CLI helpers removing all 6 inline YAML Python heredocs, 40-char immutable SHA-pinned Actions across all 3 workflows, CI `--cov-fail-under=85` + external-CWD offline wheel smoke gate, and synchronized v1.1 docs & `"ETS2R"` config — v1.1
- ✓ **PATCH-01 / PATCH-02 / PATCH-03 (`PATCH-V2`):** Clean-room ETS2 game-patch drift detector (`baseline diff`) and automated baseline refresh (`baseline refresh`) for future ETS2 `1.63+` patches and map DLCs — Phase 11
- ✓ **COACH-01 / COACH-02 / COACH-03 / COACH-04 (`COACH-V2`):** Statutory Summer & Winter Coach (`bus`) speed limits audit across all 36 Vanilla+DLC countries and European ProMods territories backed by OSM drift audit and tests — Phase 12
- ✓ **PUB-01..PUB-05 (`PUB-V2-02`):** Phase B publishing primitives (`publish/{vdf,gate,steamcmd,ledger}.py`), dual-mode headless Steam auth (`totp`/`config_vdf`), deterministic `dir`/`zip` staging, Core-vs-Extended anomaly gate, dormant `.github/workflows/workshop-spike.yml`, and local-first `docs/WORKSHOP_PUBLISHING.md` — Phase 13
- ✓ **PUB-06 / PUB-07 (`PUB-V2-01`):** Secret-isolated 4-job opt-in Friday `06:00 UTC` Phase A→B workflow (`.github/workflows/phase-a-release.yml` gated on `vars.ENABLE_CLOUD_PHASE_B`), Core-vs-Validator override separation (`publish/gate.py`), Phase A handoff ledger + sanitized `workshop-publish-alert` issue (`publish/{ledger,workflow_summary}.py`), zero-cloud-secret `cached_login` + 1-command `ets2-realism publish local-sync` + Windows Task Scheduler launchers (`scripts/local_workshop_sync.{ps1,cmd}`), job-scoped workflow security tests, and synced docs — Phase 14
- ✓ **v2.0 Tech Debt & Release Hygiene (`D-01`–`D-14`):** Stdlib-only `publish/_io.py` consolidation across `publish/{vdf,ledger,steamcmd,local_sync,gate,workflow_summary}.py`, all 9 Phase 13–14 `info` code-review findings closed (`0` open across 26 findings), hardened `totp.py` float-coerced 64-bit counter guard (`WR-01`), mode-aware `classify_auth_failure()`, bounded `workshop-spike.yml` `curl` retries, stabilized non-interactive temp-file Windows `pwsh` tests, v2.0 `README.md`/`docs/ARCHITECTURE.md`/`CONTRIBUTING.md` sync + `docs/WORKSHOP_PUBLISHING.md` `USER_DOCS` guard, gitignored `.planning/state.json`, reconciled `13-VERIFICATION.md`/`13&14-REVIEW-DISPOSITION.md`/`STATE.md`, and `0`-byte `pyproject.toml`/`uv.lock` delta — Phase 14.1

### Active

- *(All v2.0 milestone requirements and tech debt satisfied across Phases 11–14.1; all sign-offs complete — ready for `/gsd-complete-milestone v2.0`)*

### Out of Scope

- Weakening TLS `verify=True` or installing non-public state root CAs (`ru_rosstat`) — security boundary violation; reclassified cleanly to Tier 3
- Scraping `GlobalPetrolPrices.com` (`CC BY-NC-ND`), `MyLPG.eu`, paid `IEA`, or bundling `CC BY-SA` OSM data — license contamination / TOS violation (`ETS2R-INV-LICENSE-TAINT`)
- Bumping `RealismSnapshot` past `schema_version: 1` or expanding Core beyond 36 Vanilla+DLC countries — preserves wire compatibility for offline `compose-local`
- Python 3.12 `--cov-branch` under `sysmon` — CPython 3.12 `coverage.py` falls back to slow `ctrace` for branch coverage; revisit on Python 3.14+
- Live Currency Exchange Rates addon (`def/economy_data.sii` `currency_ratio[]`) — conflicts with global economy mods (e.g., Realistic Economy) and existing Workshop FX mods already serve that niche
- Auto-Seasonal 3rd Workshop edition & Spring/Autumn editions — real-world traffic laws only have two regimes (Summer/Winter), and swapping Summer/Winter twice a year is trivial
- Standalone Windows GUI / `.exe` launcher for `compose-local` / ProMods — deferred to v3.0+ to avoid PyInstaller/SmartScreen packaging overhead in v2.0

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Sibling `_ets2_realism_data` Hatchling wheel data package | Avoids Hatchling 1.4+ editable-install (`uv sync`) shadowing while bundling 240 clean-room data/asset files for standalone wheels | ✓ Good |
| Stdlib-only leaf `src/ets2_realism/paths.py` | Zero internal/third-party imports keeps AST DAG clean; uniform `explicit > env > auto-discovery > canonical` precedence across Windows/Linux/macOS | ✓ Good |
| 64 KiB `read_stream_bounded()` across all 6 bounded read sites | Eliminates Windows 128 MiB per-file `VirtualAlloc` churn (~160× faster small-file reads) while keeping exact DoS byte limits | ✓ Good |
| Two-stage `ThreadPoolExecutor` + `_HostLimitedTransport(max_per_host=2)` | Keeps sync `httpx.Client` architecture simple & deterministic while meeting `< 90s` live dry-run SLA without hammering upstream hosts | ✓ Good |
| Clean Tier 3 reclassification + `D-07` triage demotion (strict TLS `verify=True`) | Eliminates permanent PR `#1` weekly alert noise from broken/Azure-blocked portals without ever weakening TLS verification | ✓ Good |
| Modular `src/ets2_realism/cli/` with `cli/audit_cmd.py` as sole `audit/` importer | Replaces 1,996-line `cli.py` monolith while preserving `ets2_realism.cli:main`, monkeypatch seams, and `CC BY-SA` AST quarantine | ✓ Good |
| Python 3.12 `COVERAGE_CORE=sysmon` (`branch = false`) + SHA-256 guarded session fixtures | Delivers near-native CI coverage speed (`90.54% >= 85%`) and ~2× faster heavy test suites with zero cross-test mutation bleed | ✓ Good |
| Quarantined `publish`/`audit format-summary` CLIs + 40-char SHA Action pins | Removes 253 lines of untestable inline YAML Python heredocs and hardens all 3 workflows against upstream tag mutation | ✓ Good |
| Opt-in `vars.ENABLE_CLOUD_PHASE_B` 4-job Phase A→B workflow + local `cached_login` `publish local-sync` | Protects maintainer's primary Steam account (`76561198446171414`) with zero cloud Steam secrets while delivering a complete opt-in 4-job cloud pipeline and 1-command Windows/Task Scheduler local sync | ✓ Good |
| Core-vs-Validator anomaly gate partition (`allow_core_anomalies`) | Allows operators to override Core fetch/price outages via `force_publish_override` without ever bypassing Offline SCS Workshop Validator errors/warnings or `ETS2R-INV-LICENSE-TAINT` | ✓ Good |
| `TYPE_CHECKING`-guarded `publish/workflow_summary.py` + allowlisted receipt alerts | Keeps `publish/gate.py` ↔ `publish/workflow_summary.py` cycle-free and prevents raw SteamCMD logs or secrets from entering public PRs or `workshop-publish-alert` issues | ✓ Good |
| Stdlib-only internal leaf `src/ets2_realism/publish/_io.py` + non-interactive `_run_pwsh_redirected()` | Deduplicates atomic writes, junction checks, and single-read BOM-checked JSON across `publish/` while preserving `ledger.os.replace` monkeypatching and eliminating Windows `pwsh` pipe-EOF hangs | ✓ Good |
| Structural `docs/ARCHITECTURE.md` inventory (`12 subpackages + paths.py`) + 6-doc `USER_DOCS` guard | Eliminates hardcoded module-count drift and extends UTF-8 no-BOM LF, link/anchor, and clean-room taint gates to `docs/WORKSHOP_PUBLISHING.md` | ✓ Good |

## Locked Architecture & Scope Decisions

- **Clean Open-Source Rewrite:** Built from scratch in Python `3.12+` (`uv`, `src/ets2_realism/`, `MIT` / `CC BY 4.0`). Zero GPL dependency contamination (enforced by automated 3-header `uv.lock` gate) and zero `3nK` decryption/copying.
- **Target Game Version:** **ETS2 `1.62.3.3s`**+ using bundled clean-room JSON baselines from `def.scs` (36 countries incl. 5-axle 60t `iceland.sui`) and `locale.scs` (43 active locales, 12 supported `@@tz_*@@` keys).
- **Workshop Distribution & ProMods IP Boundary (Option C):** Public CI generates Vanilla+DLC Core (`Summer` & `Winter`) plus global `realism-snapshot-{summer|winter}.json` with zero ProMods `.scs`/def files in Git; ProMods Editions (`EU + ME + MA + TGS`) compile locally from user-installed ProMods archives.
- **Map Combo Protection (`FieldOwnershipPolicy`):** Strict separation between realism overlays (`fuel_price`, `lights_mandatory`, `driving_tired_offence`, `speed_limits` `car`/`truck`/`bus`) and map-owned identity/geometry (`country_id`, `pos`, `regions[]`/`region_areas[]`, `train`/`tram`, `leftside_traffic`, `imperial_units`, `country_code` default), `max_of_map_and_real` axle weights, `patch_if_single_tz` seasonal DST shifting, explicit `AEM!`/`3nK`/encrypted-ZIP diagnostics + `--unpacked-defs`, and opt-in `--patch-hardcoded-totems`.
- **Option 4b Zero-DDS Fuel Totems:** Namespaced `@@fp_*_ets2r@@` `def/sign/board/*.sii` rewrites + synchronized `locale/<lang>/local_module.ets2r_fuel.sii` across all 43 active ETS2 `1.62` locales (zero `.dds`/`.tobj`), plus `local_module.{pm_fuel,pm_me_fuel,pm_tgs_fuel}.sii` in ProMods Edition.
- **Legally Clean 3-Tier Global Data Pipeline (`CC BY 4.0` Compatible):** Multi-provider FX (`Frankfurter v2`, `ECB`, `fawazahmed0`, `CBR`) with dual-regime `excluded_providers`, Tier 1 open EU & Global government APIs, Tier 2 guarded national portals with per-country circuit breakers & `prices.lock.json`, Tier 3 curated baselines (`225` total territories), and an AST-quarantined monthly CI OSM (`CC BY-SA`) speed-limit drift audit that never writes into `CC BY 4.0` outputs.
- **Phase A Semi-Auto Publishing:** Friday `06:00 UTC` CI build, Offline SCS Validator (`00001`–`00010` + `WARN 00001`/`00002`, `276x162` `.jpg`, `mp_mod_optional: true`), canonical SHA-256 diff gate (`state/published.json`), rolling `snapshots-latest` release, and persistent Release PR for 1-click GUI Workshop upload with zero Steam secrets in CI.

## Context

- **Codebase state (`v1.1`):** `90` Python source files (`28,097` LOC), `56` test files (`30,372` LOC), `843+` offline tests (`90.54%` `sysmon` line coverage), `30` opt-in `@pytest.mark.live_network` canaries.
- **Tech stack:** Python `3.12+`, `uv`, `hatchling`, `httpx`, `openpyxl`, `tzdata`, `pytest`, `coverage` (`sysmon`), `ruff`, `basedpyright` (strict).
- **Research synthesis:** Full technical forensics, license checks, and 503-mod census documented in [SUMMARY.md](research/SUMMARY.md).

## Constraints

- **Zero Engine / Validator Errors:** Generated packages must pass every SCS Workshop Uploader rule (`00001`–`00010`, `WARN 00001`/`00002`, UTF-8 no-BOM LF, POSIX `/`, `<=12`-char unit segments) and load in ETS2 `1.62` `game.log.txt` with zero `[unit]` / `[mods]` errors.
- **No Map Clobbering:** Never strip `regions[]`, `region_areas[]`, `secondary_time_zone*`, `train`/`tram` speed units, higher map axle limits, or `leftside_traffic`.
- **Convoy Compatibility:** Always set `mp_mod_optional: true` in `manifest.sii`.
- **Clean Provenance & Supply Chain:** Public GitHub repo stays strictly free of ProMods `.scs`/def dumps, `CC BY-NC-ND` scrapers, `CC BY-SA` redistributed blobs, GPL archive extractors (`uv.lock` gate), inline YAML Python heredocs, and unpinned GitHub Actions.

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-12-26 after Phase 14.1 completion*
