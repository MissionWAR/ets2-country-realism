# ETS2 Country Realism

## What This Is

A clean-room, open-source (**public GitHub repo**, `MIT` code / `CC BY 4.0` curated data) ETS2 `1.62+` country-realism data pipeline, mod compiler, local map-combo composer, game-patch drift detector, and anomaly-gated Workshop publishing suite written in Python `3.12+` (`uv`), maintained by **MissionWAR** (`ets2-country-realism` / package `ets2_realism` / CLI `ets2-realism`). Installable standalone via `uv tool install` or `pip install` on Windows, Linux, and macOS (with bundled clean-room registries in `_ets2_realism_data` and cross-platform Steam/ETS2 path auto-discovery), it collects verified real-world global fuel prices, FX rates, seasonal car/truck/coach (`bus`) speed limits, DST timezones, mandatory daytime running light laws, and axle mass limits into one canonical snapshot — producing:

1. **Steam Workshop Vanilla + DLC Core Editions:** **Summer** and **Winter** (built automatically via Friday `06:00 UTC` CI from ETS2 `1.62.3.3s`+ clean baselines, with opt-in 4-job secret-isolated cloud SteamCMD auto-publishing or 1-command zero-cloud-secret local `publish local-sync` / Windows Task Scheduler sync + unauthenticated Steam Web API post-upload smoke probe).
2. **Steam Workshop ProMods Companion Editions:** **Summer (ProMods Edition)** and **Winter (ProMods Edition)** covering **ProMods Europe + ProMods Middle East + ProMods Maghreb + ProMods The Great Steppe** (compiled locally from the user's installed ProMods `def` packages so zero proprietary ProMods assets or copied `.scs` files are ever redistributed in the public repo, with 4-edition local Workshop auto-sync via `publish local-sync` / `scripts/local_workshop_sync.{ps1,cmd}` and private gitignored `state/promods_published.local.json`).
3. **Local Map Combo Auto-Composer (`ets2-realism compose-local`):** A CLI tool consuming CI's global `realism-snapshot-{summer|winter}.json` (`225` territories) across any user's `mod/` load order (*RusMap*, *Trans-Siberian Truckway*, *UMCF*, *Beyond Map*, *Project Japan Relocated*, *Java Road Revolution*, *Southeast Asia*, *Roads of Chunghwa*, *EAA Rescaled*, Africa mods, etc.) to output a conflict-free `zz_ETS2_Realism_ComboPatch_{Summer|Winter}.scs`.
4. **Game-Patch Drift Detector & Atomic Baseline Refresh (`ets2-realism baseline diff` / `refresh`):** Read-only 6-domain archive drift inspection + 5-point registry readiness checklist and guarded atomic clean-room baseline refresh for ETS2 `1.63+` and future map DLCs.

## Core Value

One public, open-source, reproducible pipeline generating bug-free **Summer** and **Winter** ETS2 country realism mods and multi-currency gas-station totems — preserving map-mod geometry, zones, and regions cleanly across Vanilla, ProMods, and arbitrary global Map Combos.

## Current State (v2.1 Shipped — 2026-12-30)

- **Shipped Version:** `v2.1` (`2.1.0`, `tag: v2.1`, `16/16` v2.1 requirements satisfied across Phases 15–18, `21/21` plans, `45` tasks, `42/42` must-haves, `4/4` phases verified & code-reviewed, `4/4` Nyquist validation docs compliant, `56/56` ASVS L2 threats closed with `0` open, `28/28` code-review findings fixed, `0` license-taint violations across `233` files, `0` new third-party PyPI dependencies).
- **Codebase:** `100` source Python modules (`42,542` LOC) + `64` test modules (`61,397` LOC) passing strict `ruff`, `basedpyright`, `1,205` offline `pytest` tests (`89.91%` Python `3.14.6` `sysmon` combined line+branch coverage vs `85%` CI floor, `0` `CoverageWarning`, `100%` passing un-instrumented on Python `3.12.13`), dual-Python (`3.14` & `3.12`) isolated external-CWD standalone wheel smoke (`ets2_country_realism-2.1.0-py3-none-any.whl`), Offline SCS Workshop Validator, dynamic AST DAG isolation walls (`0` module/package cycles), 3-header `uv.lock` GPL-free gate, 40-char SHA-pinned GitHub Actions across all 4 workflows, and `ETS2R-INV-LICENSE-TAINT`.
- **Global `225/225` Coach (`bus`) Realism (Phase 15):** Clean-room primary-statute Summer & Winter M3 Class III touring-coach (`bus`) speed limits audited across all `170` remaining non-European territories (`22` active non-EU ProMods territories + `148` Global Rest = `225/225` total), 20-country ProMods non-EU 3-class `motorway.urban_limit` parity (`GL`/`PS` preserved at `50`), 3-dict `225/225` regression pins in `tests/test_coach_speed_limits.py`, `130`-entry clean-room `speed_audit_allowlist.json` (`0` unacknowledged live `bus` alerts), and synced ProMods/Combo metadata & docs (Core `render_description_txt()` untouched).
- **Post-Upload Steam Web API Smoke Probe (Phase 16):** Pure stdlib + Pydantic leaf `publish/smoke_probe.py` (`urllib.request` + `ssl`, `_NoRedirectHandler`, `<= 256 KiB` bounded reads, zero `STEAM_WEB_API_KEY`, preserving `publish/ -/-> {httpx, fetch}`), pre-TOTP capture & post-shred bounded polling in `publish/steamcmd.py`, backward-compatible `SteamCmdPublishReceipt.smoke_probe` (`schema_version: 1`), warn-by-default vs `--strict-smoke-probe`, standalone `publish smoke-probe` CLI + tri-state flags, sanitized telemetry in `workflow_summary.py`/`local_sync.py`, and warn-only workflow wiring in `phase-a-release.yml` & `workshop-spike.yml`.
- **4-Edition Local ProMods Workshop Auto-Sync (Phase 17):** Profile-aware `prepare_steamcmd_upload(..., profile="promods")` + `--profile` CLI, gitignored `state/promods_published.local.json` (`LocalProModsLedger` v1) strictly excluded from `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`, AST-pure `publish/promods_sync.py` with CLI-injected `ProModsBuildCallback` preserving `publish/ -/-> merge/`, 3-tier fail-closed `SHA256SUMS.txt` snapshot resolution, surgical weekly `manifest.sii` restamping, leak-free `<= 8,000`-byte ProMods changenotes, sequential 4-edition `publish local-sync` with bidirectional Core-vs-ProMods isolation, and PS 5.1 `scripts/local_workshop_sync.ps1` with 8-key `$forbiddenKeys` & synced docs.
- **Python `3.14` `sysmon` Branch Coverage & `2.1.0` Release Polish (Phase 18):** All 4 GitHub Actions workflows upgraded uniformly to Python `3.14` with `COVERAGE_CORE=sysmon`, `[tool.coverage.run] branch = true` (omitting hardcoded `core`), `--cov-branch --cov-fail-under=85`, plus parallel lightweight un-instrumented `compat-py312` job (`requires-python = ">=3.12"`, `ruff`/`basedpyright` `py312` locked); all 3 minor v2.0 advisories closed (`path.is_junction()`, glob/globstar-safe `_MD_ITALIC_ASTERISK_RE`, SteamCMD `curl` retries); atomic `2.1.0` bump (`pyproject.toml`, `__init__.py`, self-version-only `uv.lock`) and synced 6-doc `USER_DOCS`.
- **Archive:** [MILESTONES.md](MILESTONES.md), [v2.1-ROADMAP.md](milestones/v2.1-ROADMAP.md), [v2.1-REQUIREMENTS.md](milestones/v2.1-REQUIREMENTS.md), [v2.1-MILESTONE-AUDIT.md](milestones/v2.1-MILESTONE-AUDIT.md).

<details>
<summary>Previous State: v2.0 Shipped — 2026-12-26</summary>

- **Shipped Version:** `v2.0` (`tag: v2.0`, `15/15` v2.0 requirements satisfied across Phases 11–14.1, `27/27` plans, `61` tasks, `42/42` must-haves, `5/5` phases verified & code-reviewed, `5/5` Nyquist validation docs compliant, `0` open ASVS L2 threats, `0` license-taint violations, `0` new PyPI dependencies).
- **Codebase:** `98` source Python modules (`39,187` LOC) + `61` test modules (`50,548` LOC) passing strict `ruff`, `basedpyright`, `1,053` offline `pytest` tests (`35` opt-in live/local, `91.56%` Python 3.12 `sysmon` line coverage vs `85%` CI floor), Offline SCS Workshop Validator, dynamic AST DAG isolation walls (`0` module/package cycles), 3-header `uv.lock` GPL-free gate, `27/27` 40-char SHA-pinned GitHub Actions across all 4 workflows, and `ETS2R-INV-LICENSE-TAINT`.
- **Patch Future-Proofing (Phase 11):** Read-only 6-domain `ets2-realism baseline diff` (`--check-registry`, `--json`, `--fail-on-drift` exit `2`), guarded atomic `ets2-realism baseline refresh` (`--dry-run`, `--verify-build`, blocking writes to `_ets2_realism_data` site-packages or `--raw-cache-dir` inside `repo_root`), stripped-root HashFS v2 `dlc_*.scs` probing, and baseline-driven `leftside_traffic`/`imperial_units` validation.
- **Coach (`bus`) Realism (Phase 12):** Statutory M3 Class III belted touring-coach Summer & Winter speed limits audited across all `36` Vanilla+DLC countries and `20` European ProMods territories (including `FI`/`EE`/`LV` winter drops, `LT KET 131.3` non-drop, `fi.json` urban motorway inversion fix, and 3-class `motorway.urban_limit` parity), protected by `tests/test_coach_speed_limits.py`, `speed_audit_allowlist.json`, quarantined `maxspeed:coach` OSM probing, and synced Workshop/user docs.
- **Phase B Workshop Publishing & Local Sync (Phases 13–14.1):** Zero-dependency `publish/{totp,vdf,gate,steamcmd,ledger,local_sync,workflow_summary,_io}.py` primitives; Core-vs-Validator anomaly gate separating overridable Core fetch/price alerts from hard Validator/taint blockers; dual-mode headless auth (`totp`/`config_vdf`) plus zero-cloud-secret native `cached_login` + 1-command `ets2-realism publish local-sync` & Windows Task Scheduler launchers (`scripts/local_workshop_sync.{ps1,cmd}`); secret-isolated 4-job opt-in Friday `06:00 UTC` Phase A→B workflow (`.github/workflows/phase-a-release.yml` gated on `vars.ENABLE_CLOUD_PHASE_B`) with fallback Release PR + deduplicated `workshop-publish-alert` issue; dormant `.github/workflows/workshop-spike.yml` (`workshop-sandbox`); and full v2.0 tech-debt & doc/hygiene closure (`Phase 14.1`).
- **Archive:** [MILESTONES.md](MILESTONES.md), [v2.0-ROADMAP.md](milestones/v2.0-ROADMAP.md), [v2.0-REQUIREMENTS.md](milestones/v2.0-REQUIREMENTS.md), [v2.0-MILESTONE-AUDIT.md](milestones/v2.0-MILESTONE-AUDIT.md).

</details>

<details>
<summary>Previous State: v1.1 Shipped — 2026-12-07</summary>

- **Shipped Version:** `v1.1` (`1.1.0`, `tag: v1.1`, `20/20` v1.1 requirements satisfied across Phases 6–10, `27/27` plans, `84/84` must-haves, `5/5` phases verified & code-reviewed, `5/5` Nyquist validation docs compliant, `0` open ASVS L2 threats, `0` license-taint violations).
- **Codebase:** `90` source Python modules (`28,097` LOC) + `56` test modules (`30,372` LOC) passing strict `ruff`, `basedpyright`, `843+` offline `pytest` tests (`90.54%` Python 3.12 `sysmon` line coverage vs `85%` CI floor), Offline SCS Workshop Validator, dynamic AST DAG isolation walls, 3-header `uv.lock` GPL-free gate, and `ETS2R-INV-LICENSE-TAINT`.
- **Distribution & UX:** Offline-buildable Hatchling wheel (`ets2_country_realism-1.1.0-py3-none-any.whl`) bundling `240` clean-room data/asset files in non-shadowing sibling `_ets2_realism_data`, stdlib-only leaf `paths.py` with cross-platform Windows/Linux/macOS Steam & ETS2 auto-discovery, and dynamic `default_anchor_year()` + `--anchor-year` CLI support.
- **Live Pipeline & CI Hardening:** All 6 PR `#1` broken feeds fixed plus `fionnhughes_ec_wob` long/wide-format fallback support; dual-regime FX `excluded_providers` (`SYP`/`KPW`) & updated `IRR`/`VES` bands; 6-stage bounded concurrent `fetch/pipeline.py` (`_HostLimitedTransport(max_per_host=2)`, `--max-workers`, `< 90s` live dry-run SLA); 30 opt-in `@pytest.mark.live_network` canaries; 100% 40-char SHA-pinned GitHub Actions across all 3 workflows with zero inline Python heredocs.
- **Archive:** [MILESTONES.md](MILESTONES.md), [v1.1-ROADMAP.md](milestones/v1.1-ROADMAP.md), [v1.1-REQUIREMENTS.md](milestones/v1.1-REQUIREMENTS.md), [v1.1-MILESTONE-AUDIT.md](milestones/v1.1-MILESTONE-AUDIT.md).

</details>

<details>
<summary>Previous State: v1.0 Shipped — 2026-11-26</summary>

- **Shipped Version:** `v1.0` (`tag: v1.0`, `24/24` V1 requirements satisfied, `5/5` phases verified & code-reviewed, `5/5` Nyquist validation docs compliant).
- **Codebase:** `73` source modules (`26,090` LOC) + `45` test modules (`21,978` LOC) passing strict `ruff`, `basedpyright`, `pytest`, Offline SCS Workshop Validator, and `ETS2R-INV-LICENSE-TAINT` gates.
- **Data Coverage:** `225` countries/territories (`151` currencies, `119` map-mod aliases), `36` SCS `1.62.3.3s` Vanilla+DLC baselines, `460` Zero-DDS fuel sign boards across all `43` active locales.
- **Archive:** [v1.0-ROADMAP.md](milestones/v1.0-ROADMAP.md), [v1.0-REQUIREMENTS.md](milestones/v1.0-REQUIREMENTS.md), [v1.0-MILESTONE-AUDIT.md](milestones/v1.0-MILESTONE-AUDIT.md).

</details>

## Next Milestone Goals

Candidate items deferred to future milestones (`v2.2+` / `v3.0+`):
- **ETS2 `1.63+` Baseline Adoption (`PATCH-V2X-01`):** Refresh baselines via `ets2-realism baseline diff` / `refresh` when ETS2 `1.63+` or new map DLCs (e.g., Ireland / Coaches DLC) ship.
- **Optional Standalone Windows GUI / `.exe` Launcher (`UX-V3-01`):** Consider a lightweight GUI wrapper for `compose-local` / ProMods if requested by community users.

## Requirements

### Validated

- ✓ **v1.0 Core Pipeline (24/24):** HashFS v1/v2 + ZIP/dir VFS, ETS2 `1.62.3.3s` baselines, comment-preserving SII engine, `225`-territory registry, Dual Summer/Winter Core & Option 4b Zero-DDS 43-locale totems, Offline SCS Workshop Validator, 3-tier global FX/fuel pipeline, ProMods Companion Builder, `compose-local` map combo composer, Phase A CI release workflow, and AST-quarantined OSM speed audit — v1.0
- ✓ **PERF-01 / PERF-02 / PERF-03:** 64 KiB `read_stream_bounded()` across all 6 bounded read sites, `VfsStack` prefix/lazy indexing + `ZipArchive` duplicate diagnostics (`"00003"`), batched `SiiDocument.apply_edits()` (`<= 2` lex scans/file), single-pass SII hygiene diagnostics, and consolidated `sii/format.py` — v1.1
- ✓ **PKG-01 / PKG-02 / PKG-03 / PKG-04:** Sibling `_ets2_realism_data` wheel bundle (`1.1.0`), stdlib-only leaf `paths.py`, cross-platform Windows/Linux/macOS Steam & ETS2 auto-discovery (0 hardcoded `D:\` defaults), dynamic `default_anchor_year()`, `--anchor-year` CLI flags, and external-CWD wheel smoke suite — v1.1
- ✓ **FEED-01 / FEED-02 / FEED-03 / FEED-04 / FEED-05:** All 6 PR `#1` broken feeds fixed (+ `fionnhughes_ec_wob` long/wide CSV fallback), dual-regime FX `excluded_providers` (`SYP`/`KPW`) + `IRR`/`VES` bands, 5 defunct Tier 2 retirements + live `ubuntu-latest` triage/demotion, 6-stage bounded-concurrency `fetch/pipeline.py` (`_HostLimitedTransport(max_per_host=2)`, `--max-workers`), and 30 opt-in `@pytest.mark.live_network` canaries (`< 90s` SLA) — v1.1
- ✓ **ARCH-01 / ARCH-02 / ARCH-03 / ARCH-04:** Decomposed `validate/{workshop,_manifest,_contents}.py` (3× fewer SII scans), 5-stage `merge/compose.py`, modular 12-file `src/ets2_realism/cli/` package (`cli/audit_cmd.py` sole `audit/` importer), dynamic AST DAG walls + 3-header `uv.lock` GPL-free gate, SHA-256 guarded session fixtures, and Python 3.12 `sysmon` coverage (`90.54%`) — v1.1
- ✓ **CI-01 / CI-02 / CI-03 / CI-04:** Quarantined `publish format-summary` & `audit format-summary` CLI helpers removing all 6 inline YAML Python heredocs, 40-char immutable SHA-pinned Actions across all 3 workflows, CI `--cov-fail-under=85` + external-CWD offline wheel smoke gate, and synchronized v1.1 docs & `"ETS2R"` config — v1.1
- ✓ **PATCH-01 / PATCH-02 / PATCH-03 / PATCH-04:** Read-only 6-domain `ets2-realism baseline diff` + `--check-registry`, guarded atomic `baseline refresh` (`--dry-run`, `--verify-build`, site-packages & `repo_root` guards), stripped-root HashFS v2 `dlc_*.scs` probing, baseline-driven `leftside_traffic`/`imperial_units` validation, and synthetic ETS2 `1.63` + Ireland DLC regression tests — v2.0
- ✓ **COACH-01 / COACH-02 / COACH-03 / COACH-04:** Verified Summer & Winter M3 Class III touring-coach (`bus`) speed limits across all 36 Vanilla+DLC countries and 20 European ProMods territories (`motorway.urban_limit` parity), `tests/test_coach_speed_limits.py` + `speed_audit_allowlist.json` rationales, quarantined `maxspeed:coach` OSM probing, and synced Workshop/user policy docs — v2.0
- ✓ **PUB-01 / PUB-02 / PUB-03 / PUB-04 / PUB-05:** Zero-dependency `publish/{totp,vdf,gate,steamcmd,ledger}.py` primitives (`uv.lock` untouched), sanitized shredded-runscript SteamCMD runner with 5-part receipt proof, Core-vs-Extended anomaly gate, selective per-edition ledger finalizer, dormant 2-job `.github/workflows/workshop-spike.yml` (`workshop-sandbox`), and local-first `docs/WORKSHOP_PUBLISHING.md` — v2.0
- ✓ **PUB-06 / PUB-07:** Secret-isolated 4-job opt-in Friday `06:00 UTC` Phase A→B workflow (`.github/workflows/phase-a-release.yml` gated on `vars.ENABLE_CLOUD_PHASE_B`) with fallback Release PR + deduplicated `workshop-publish-alert` issue, Core-vs-Validator override separation (`publish/gate.py`), zero-cloud-secret `cached_login` + 1-command `ets2-realism publish local-sync` + Windows Task Scheduler launchers (`scripts/local_workshop_sync.{ps1,cmd}`), and job-scoped workflow security contract tests — v2.0
- ✓ **v2.0 Tech Debt & Release Hygiene (`Phase 14.1`, `D-01`–`D-14`):** Stdlib-only `publish/_io.py` consolidation across `publish/`, all 9 Phase 13–14 `info` code-review findings closed (`0` open across 26 findings), hardened `totp.py` float-coerced 64-bit counter guard (`WR-01`), mode-aware `classify_auth_failure()`, bounded `workshop-spike.yml` `curl` retries, stabilized non-interactive temp-file Windows `pwsh` tests, v2.0 `README.md`/`docs/ARCHITECTURE.md`/`CONTRIBUTING.md` sync + `docs/WORKSHOP_PUBLISHING.md` `USER_DOCS` guard, gitignored `.planning/state.json`, and reconciled audit dispositions — v2.0

- ✓ **COACH-05 / COACH-06 / COACH-07 / COACH-08:** Clean-room primary-statute Summer & Winter M3 Class III touring-coach (`bus`) speed limits audited across all `170` remaining non-European territories (`22` ProMods ME/MA/TGS/EU-fringe + `148` Global Rest = `225/225` total), 20-country ProMods non-EU 3-class `motorway.urban_limit` parity (`GL`/`PS` preserved at `50`), full 3-dict `225/225` regression pins + `130`-entry clean-room `speed_audit_allowlist.json` (`0` unacknowledged live `bus` alerts, `0` taint violations), synced ProMods/Combo `description.txt` (Core untouched), and `docs/USER_GUIDE.md` §7 + `README.md` `225/225` policy — v2.1
- ✓ **PROBE-01 / PROBE-02 / PROBE-03:** Pure stdlib leaf `publish/smoke_probe.py` (`urllib.request` + `ssl`, `_NoRedirectHandler`, `<= 256 KiB` bounded reads, zero new PyPI deps), unauthenticated `ISteamRemoteStorage/GetPublishedFileDetails/v1/` pre-TOTP capture & post-shred bounded polling, backward-compatible `SteamCmdPublishReceipt.smoke_probe` (`schema_version: 1`), warn-by-default vs `--strict-smoke-probe`, standalone `publish smoke-probe` CLI + tri-state flags, sanitized telemetry in `workflow_summary.py`/`local_sync.py`, and warn-only workflow wiring in `phase-a-release.yml` & `workshop-spike.yml` — v2.1
- ✓ **PMSYNC-01 / PMSYNC-02 / PMSYNC-03 / PMSYNC-04 / PMSYNC-05:** Profile-aware `prepare_steamcmd_upload(..., profile="promods")` + `--profile` CLI, gitignored `state/promods_published.local.json` (`LocalProModsLedger` v1) strictly excluded from frozen 4-file `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`, AST-pure `publish/promods_sync.py` with CLI-injected `ProModsBuildCallback` preserving `publish/ -/-> merge/`, 3-tier fail-closed `SHA256SUMS.txt` snapshot resolution, surgical `SiiDocument` weekly `manifest.sii` restamping with rollback, leak-free `<= 8,000`-byte ProMods changenotes & spaced-path/`.zip` scrubbing, sequential 4-edition `publish local-sync` with bidirectional Core-vs-ProMods isolation & `--promods-only` Core/Git no-op, PS 5.1 `scripts/local_workshop_sync.ps1` with 8-key `$forbiddenKeys` & `$PSBoundParameters` precedence, and synced `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md` — v2.1
- ✓ **PY314-01 / PY314-02 / PY314-03 / PY314-04:** Primary CI upgraded to Python `3.14` with `COVERAGE_CORE=sysmon`, `[tool.coverage.run] branch = true` (omitting hardcoded `core`), `--cov-branch --cov-fail-under=85` (`89.91%` empirical combined line+branch coverage across `1,205` offline tests, `0` `CoverageWarning`), uniform Python `3.14` rollout across all 4 workflows, lightweight parallel un-instrumented `compat-py312` job (`requires-python = ">=3.12"`, `ruff.target-version = "py312"`, `basedpyright.pythonVersion = "3.12"` locked), closure of all 3 minor v2.0 advisories + 5/5 Phase 18 review findings (`path.is_junction()` direct calls, ReDoS-safe glob/globstar-preserving `_MD_ITALIC_ASTERISK_RE`/`_MD_BOLD_ASTERISK_RE`, bounded SteamCMD `curl` retries, parameterized `--python "$UV_PYTHON"` wheel smoke), atomic `2.1.0` version bump (`pyproject.toml`, `__init__.py`, self-version-only `uv.lock`), dynamic `tomllib` version tests, synced 6-doc `USER_DOCS`, and dual Python `3.14`/`3.12` isolated external-CWD wheel smoke — v2.1

### Active

- *(none — run `/gsd-new-milestone` to define next milestone requirements)*

### Out of Scope

- Weakening TLS `verify=True` or installing non-public state root CAs (`ru_rosstat`) — security boundary violation; reclassified cleanly to Tier 3
- Scraping `GlobalPetrolPrices.com` (`CC BY-NC-ND`), `MyLPG.eu`, paid `IEA`, or bundling `CC BY-SA` OSM data — license contamination / TOS violation (`ETS2R-INV-LICENSE-TAINT`)
- Bumping `RealismSnapshot` past `schema_version: 1` or expanding Core beyond 36 Vanilla+DLC countries — preserves wire compatibility for offline `compose-local`
- Python 3.12 `--cov-branch` under `sysmon` — CPython 3.12 `coverage.py` falls back to slow `ctrace` for branch coverage; solved in v2.1 by upgrading primary CI to Python 3.14 `sysmon` while keeping `compat-py312` un-instrumented
- Live Currency Exchange Rates addon (`def/economy_data.sii` `currency_ratio[]`) — conflicts with global economy mods (e.g., Realistic Economy) and existing Workshop FX mods already serve that niche
- Auto-Seasonal 3rd Workshop edition & Spring/Autumn editions — real-world traffic laws only have two regimes (Summer/Winter), and swapping Summer/Winter twice a year is trivial
- Standalone Windows GUI / `.exe` launcher for `compose-local` / ProMods — deferred to v3.0+ to avoid PyInstaller/SmartScreen packaging overhead
- Third-party SteamCMD GitHub Actions or Dockerized SteamCMD — documented token/workspace leak CVEs and Ubuntu 26.04 32-bit Docker seccomp failures
- Auto-mutating `data/laws/` or `totems.py` during `baseline refresh` — blindly adopting SCS vanilla fuel/speed edits would reintroduce vanilla bugs; `baseline refresh` updates clean-room `data/baselines/` only
- Running `baseline diff` against SCS game archives in public GitHub Actions CI — redistributing copyrighted ETS2 archives violates SCS/Steam EULA

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Sibling `_ets2_realism_data` Hatchling wheel data package | Avoids Hatchling 1.4+ editable-install (`uv sync`) shadowing while bundling 240 clean-room data/asset files for standalone wheels | ✓ Good |
| Stdlib-only leaf `src/ets2_realism/paths.py` | Zero internal/third-party imports keeps AST DAG clean; uniform `explicit > env > auto-discovery > canonical` precedence across Windows/Linux/macOS | ✓ Good |
| 64 KiB `read_stream_bounded()` across all 6 bounded read sites | Eliminates Windows 128 MiB per-file `VirtualAlloc` churn (~160× faster small-file reads) while keeping exact DoS byte limits | ✓ Good |
| Two-stage `ThreadPoolExecutor` + `_HostLimitedTransport(max_per_host=2)` | Keeps sync `httpx.Client` architecture simple & deterministic while meeting `< 90s` live dry-run SLA without hammering upstream hosts | ✓ Good |
| Clean Tier 3 reclassification + `D-07` triage demotion (strict TLS `verify=True`) | Eliminates permanent PR `#1` weekly alert noise from broken/Azure-blocked portals without ever weakening TLS verification | ✓ Good |
| Modular `src/ets2_realism/cli/` with `cli/audit_cmd.py` as sole `audit/` importer | Replaces 1,996-line `cli.py` monolith while preserving `ets2_realism.cli:main`, monkeypatch seams, and `CC BY-SA` AST quarantine | ✓ Good |
| Python 3.12 `COVERAGE_CORE=sysmon` (`branch = false`) + SHA-256 guarded session fixtures | Delivers near-native CI coverage speed (`91.56% >= 85%`) and ~2× faster heavy test suites with zero cross-test mutation bleed | ✓ Good |
| Quarantined `publish`/`audit format-summary` CLIs + 40-char SHA Action pins | Removes untestable inline YAML Python heredocs and hardens all 4 workflows against upstream tag mutation | ✓ Good |
| Pure bottom-of-DAG `baseline/` diff & sibling-staged atomic `refresh` (`manifest.json`-last) | Keeps `baseline/` strictly above `paths`/`sii`/`vfs` only, prevents partial baseline corruption, and blocks accidental writes to site-packages or `repo_root` raw caches | ✓ Good |
| M3 Class III belted touring-coach Tempo-100 / EU `2002/85/EC` statutory policy + `motorway.urban_limit` parity | Grounds all 36 Vanilla+DLC and 20 EU ProMods `bus` limits in clean-room primary statutes (`CC BY 4.0`) while eliminating false urban motorway speed-camera fines | ✓ Good |
| Zero new PyPI dependencies for v2.0 (`uv.lock` frozen) + native Valve `steamcmd_linux.tar.gz` | Eliminates third-party SteamCMD Action/Docker supply-chain risks and keeps runtime dependency footprint minimal | ✓ Good |
| Opt-in `vars.ENABLE_CLOUD_PHASE_B` 4-job Phase A→B workflow + local `cached_login` `publish local-sync` | Protects maintainer's primary Steam account (`76561198446171414`) with zero cloud Steam secrets while delivering a complete opt-in 4-job cloud pipeline and 1-command Windows/Task Scheduler local sync | ✓ Good |
| Core-vs-Validator anomaly gate partition (`allow_core_anomalies`) | Allows operators to override Core fetch/price outages via `force_publish_override` without ever bypassing Offline SCS Workshop Validator errors/warnings or `ETS2R-INV-LICENSE-TAINT` | ✓ Good |
| `TYPE_CHECKING`-guarded `publish/workflow_summary.py` + allowlisted receipt alerts | Keeps `publish/gate.py` ↔ `publish/workflow_summary.py` cycle-free and prevents raw SteamCMD logs or secrets from entering public PRs or `workshop-publish-alert` issues | ✓ Good |
| Stdlib-only internal leaf `src/ets2_realism/publish/_io.py` + non-interactive `_run_pwsh_redirected()` | Deduplicates atomic writes, junction checks, and single-read BOM-checked JSON across `publish/` while preserving `ledger.os.replace` monkeypatching and eliminating Windows `pwsh` pipe-EOF hangs | ✓ Good |
| Structural `docs/ARCHITECTURE.md` inventory (`12 subpackages + paths.py`) + 6-doc `USER_DOCS` guard | Eliminates hardcoded module-count drift and extends UTF-8 no-BOM LF, link/anchor, and clean-room taint gates to `docs/WORKSHOP_PUBLISHING.md` | ✓ Good |
| Global 225/225 Coach (`bus`) 3-dict pin architecture (`55 + 22 + 148`) + Core `render_description_txt()` non-mutation | Covers all 170 non-European territories with regional national ceilings (`KZ/IR/PK 110`, `US 70 mph`, `AU ADR 65/00`, `IN MoRTH`, French DOM parity), zero artificial EU cap or invented non-EU winter drops, and zero Core Workshop SHA-256 churn | ✓ Good |
| Pure stdlib `publish/smoke_probe.py` + pre-TOTP capture & warn-by-default receipt telemetry | Verifies live Workshop `time_updated` with zero new PyPI deps or `STEAM_WEB_API_KEY`, preserves `publish/ -/-> {httpx, fetch}`, and never rolls back confirmed uploads on transient Steam CDN lag | ✓ Good |
| Top-of-DAG `ProModsBuildCallback` DI (`cli/publish_cmd.py` -> `publish/promods_sync.py`) + gitignored `state/promods_published.local.json` | Delivers 4-edition local ProMods auto-sync while preserving `publish/ -/-> merge/` AST DAG isolation, keeping `state/published.json` Vanilla-only, and preventing local paths or ProMods metadata from entering public Git history | ✓ Good |
| Python `3.14` `COVERAGE_CORE=sysmon` `--cov-branch` (`branch = true`, no hardcoded `core`) + parallel un-instrumented `compat-py312` job | Delivers fast native PEP 669 combined line+branch coverage (`89.91% >= 85%` floor, `0` warnings) across all 4 workflows while keeping `requires-python = ">=3.12"` / `py312` lint & typing strictly guarded with zero new PyPI dependencies | ✓ Good |

## Locked Architecture & Scope Decisions

- **Clean Open-Source Rewrite:** Built from scratch in Python `3.12+` (`uv`, `src/ets2_realism/`, `MIT` / `CC BY 4.0`). Zero GPL dependency contamination (enforced by automated 3-header `uv.lock` gate) and zero `3nK` decryption/copying.
- **Target Game Version:** **ETS2 `1.62.3.3s`**+ using bundled clean-room JSON baselines from `def.scs` (36 countries incl. 5-axle 60t `iceland.sui`) and `locale.scs` (43 active locales, 12 supported `@@tz_*@@` keys), future-proofed for ETS2 `1.63+` and new map DLCs via `baseline diff` / `baseline refresh`.
- **Workshop Distribution & ProMods IP Boundary (Option C):** Public CI generates Vanilla+DLC Core (`Summer` & `Winter`) plus global `realism-snapshot-{summer|winter}.json` with zero ProMods `.scs`/def files in Git; ProMods Editions (`EU + ME + MA + TGS`) compile locally from user-installed ProMods archives.
- **Map Combo Protection (`FieldOwnershipPolicy`):** Strict separation between realism overlays (`fuel_price`, `lights_mandatory`, `driving_tired_offence`, `speed_limits` `car`/`truck`/`bus`) and map-owned identity/geometry (`country_id`, `pos`, `regions[]`/`region_areas[]`, `train`/`tram`, `leftside_traffic`, `imperial_units`, `country_code` default), `max_of_map_and_real` axle weights, `patch_if_single_tz` seasonal DST shifting, explicit `AEM!`/`3nK`/encrypted-ZIP diagnostics + `--unpacked-defs`, and opt-in `--patch-hardcoded-totems`.
- **Option 4b Zero-DDS Fuel Totems:** Namespaced `@@fp_*_ets2r@@` `def/sign/board/*.sii` rewrites + synchronized `locale/<lang>/local_module.ets2r_fuel.sii` across all 43 active ETS2 `1.62` locales (zero `.dds`/`.tobj`), plus `local_module.{pm_fuel,pm_me_fuel,pm_tgs_fuel}.sii` in ProMods Edition.
- **Legally Clean 3-Tier Global Data Pipeline (`CC BY 4.0` Compatible):** Multi-provider FX (`Frankfurter v2`, `ECB`, `fawazahmed0`, `CBR`) with dual-regime `excluded_providers`, Tier 1 open EU & Global government APIs, Tier 2 guarded national portals with per-country circuit breakers & `prices.lock.json`, Tier 3 curated baselines (`225` total territories), and an AST-quarantined monthly CI OSM (`CC BY-SA`) speed-limit drift audit (including `maxspeed:coach`) that never writes into `CC BY 4.0` outputs.
- **Phase A→B Publishing & Local Sync:** Friday `06:00 UTC` CI build (`build-and-validate` with zero Steam secrets), Offline SCS Validator (`00001`–`00010` + `WARN 00001`/`00002`, `276x162` `.jpg`, `mp_mod_optional: true`), Core-vs-Validator anomaly gate, canonical SHA-256 diff gate (`state/published.json`), rolling `snapshots-latest` release, opt-in secret-isolated cloud Phase B (`vars.ENABLE_CLOUD_PHASE_B`), automatic fallback Release PR + deduplicated `workshop-publish-alert` issue, and zero-cloud-secret local `ets2-realism publish local-sync` + Windows Task Scheduler launchers (`scripts/local_workshop_sync.{ps1,cmd}`).

## Context

- **Codebase state (`v2.1`):** `100` Python source files (`42,542` LOC), `64` test files (`61,397` LOC), `1,205` offline tests (`89.91%` Python `3.14.6` `sysmon` combined line+branch coverage vs `85%` CI floor, `100%` passing un-instrumented on Python `3.12.13`), `35` opt-in `@pytest.mark.live_network` / `local_ets2` / `local_promods` tests, package version `2.1.0`, `0` new third-party PyPI dependencies since `v1.1`.
- **Tech stack:** Python `3.12+` (CI primary `3.14` + `compat-py312`), `uv`, `hatchling`, `httpx`, `openpyxl`, `tzdata`, `pytest`, `coverage` (`sysmon`, `branch = true`), `ruff`, `basedpyright` (strict).
- **Research synthesis:** Full technical forensics, license checks, and 503-mod census documented in [SUMMARY.md](research/SUMMARY.md).

## Constraints

- **Zero Engine / Validator Errors:** Generated packages must pass every SCS Workshop Uploader rule (`00001`–`00010`, `WARN 00001`/`00002`, UTF-8 no-BOM LF, POSIX `/`, `<=12`-char unit segments) and load in ETS2 `1.62+` `game.log.txt` with zero `[unit]` / `[mods]` errors.
- **No Map Clobbering:** Never strip `regions[]`, `region_areas[]`, `secondary_time_zone*`, `train`/`tram` speed units, higher map axle limits, or `leftside_traffic`.
- **Convoy Compatibility:** Always set `mp_mod_optional: true` in `manifest.sii`.
- **Clean Provenance & Supply Chain:** Public GitHub repo stays strictly free of ProMods `.scs`/def dumps, `CC BY-NC-ND` scrapers, `CC BY-SA` redistributed blobs, GPL archive extractors (`uv.lock` gate), inline YAML Python heredocs, unpinned GitHub Actions, and cloud Steam credentials when `ENABLE_CLOUD_PHASE_B` is unset.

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
*Last updated: 2026-12-30 after v2.1 milestone*
