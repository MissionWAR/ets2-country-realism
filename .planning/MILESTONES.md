# Milestones — ETS2 Country Realism

## Shipped

### v2.1 — Local ProMods Sync, Global 225-Country Coach Realism & Python 3.14 Branch Coverage (Shipped 2026-12-30)

- **Tag:** `v2.1`
- **Delivered:** Global `225/225` clean-room primary-statute Summer & Winter M3 Class III touring-coach (`bus`) speed-limit audit, zero-dependency unauthenticated Steam Web API post-upload smoke probe (`publish/smoke_probe.py`), zero-cloud-secret 4-edition local ProMods Workshop auto-sync (`publish/promods_sync.py` + PS 5.1 Windows launcher), Python `3.14` `sysmon` combined line+branch coverage CI alongside `compat-py312`, closure of all 3 minor v2.0 advisories, and atomic `2.1.0` version & doc synchronization.
- **Scope:** Phases 15–18 (`4` phases, `21/21` plans, `45` tasks, `16/16` v2.1 requirements, `42/42` must-haves)
- **Git Range:** `e882a42..7f13d76` (`177` commits since v2.0 merge `0efa804`, `314` files changed, `+35,775 / -1,968` lines, `2026-12-26` → `2026-12-29`)
- **Codebase Size:** `100` source Python files (`42,542` LOC) + `64` test files (`61,397` LOC) — `0` new third-party PyPI dependencies (`uv.lock` self-version `1.1.0 -> 2.1.0` only)
- **Audit Status:** Passed ([v2.1-MILESTONE-AUDIT.md](milestones/v2.1-MILESTONE-AUDIT.md)) — `16/16` requirements satisfied & `WIRED`, `4/4` phases verified & code-reviewed (`28/28` findings fixed, `0` open), `4/4` Nyquist validation docs compliant, `56/56` ASVS L2 threats closed (`0` open), `0` license-taint violations across `233` files, `1,205` offline tests passing at `89.91%` Python `3.14.6` `sysmon` combined line+branch coverage (`>= 85%` CI floor, `0` `CoverageWarning`) and `100%` passing un-instrumented on Python `3.12.13`, `38` cross-phase exports + `10/10` CLI/workflow surfaces wired, `4/4` E2E flows complete.
- **Closeout Note (`verified_closeout`):** All `4/4` phases passed canonical verification (`15`–`18-VERIFICATION.md`, `15`–`18-UAT.md`), `audit-open` all clear (`0` open items, `0` carried forward). Note: Phase 18 includes one maintainer-approved override (`IN-01`, commit `e2f50b6`, accepted in `18-UAT.md`) inlining 1-line private `_is_dir_junction` wrappers directly to `path.is_junction()`.
- **Archive:**
  - [v2.1-ROADMAP.md](milestones/v2.1-ROADMAP.md)
  - [v2.1-REQUIREMENTS.md](milestones/v2.1-REQUIREMENTS.md)
  - [v2.1-MILESTONE-AUDIT.md](milestones/v2.1-MILESTONE-AUDIT.md)
  - [v2.1-phases/](milestones/v2.1-phases/)
- **Key Highlights:**
  - **Global `225/225` Coach (`bus`) Speed-Limit Audit (Phase 15):** Audited all `170` remaining non-European territories (`22` ProMods ME/MA/TGS/EU-fringe + `148` Global Rest = `225/225`) with regional national ceilings (`KZ/IR/PK 110`, `US 70 mph`, `IN MoRTH`, French DOM parity, `AU ADR 65/00`, EAC/SADC regimes), 20-country ProMods non-EU 3-class `motorway.urban_limit` parity (`GL`/`PS` preserved at `50`), 3-dict `225/225` regression pins in `tests/test_coach_speed_limits.py`, `130`-entry clean-room `speed_audit_allowlist.json` (`0` unacknowledged live `bus` alerts), and synced ProMods/Combo `description.txt` + `docs/USER_GUIDE.md` §7 / `README.md` with Core untouched.
  - **Post-Upload Steam Web API Smoke Probe (Phase 16):** Pure stdlib + Pydantic leaf `publish/smoke_probe.py` (`urllib.request` + `ssl`, `_NoRedirectHandler`, `<= 256 KiB` bounded reads, zero `STEAM_WEB_API_KEY`, preserving `publish/ -/-> {httpx, fetch}`), pre-TOTP capture & post-shred bounded polling in `publish/steamcmd.py`, backward-compatible `SteamCmdPublishReceipt.smoke_probe` (`schema_version: 1`), warn-by-default vs `--strict-smoke-probe`, standalone `ets2-realism publish smoke-probe` CLI + tri-state flags, sanitized telemetry in `workflow_summary.py`/`local_sync.py`, and warn-only `--smoke-probe` in `phase-a-release.yml` & `workshop-spike.yml`.
  - **4-Edition Local ProMods Workshop Auto-Sync (Phase 17):** Profile-aware `prepare_steamcmd_upload(..., profile="promods")` + `--profile` CLI, gitignored `state/promods_published.local.json` (`LocalProModsLedger` v1) strictly isolated from Vanilla-only `state/published.json`, AST-pure `publish/promods_sync.py` with CLI-injected `ProModsBuildCallback` preserving `publish/ -/-> merge/`, 3-tier fail-closed `SHA256SUMS.txt` snapshot resolution, surgical weekly `SiiDocument` `manifest.sii` restamping, leak-free `<= 8,000`-byte ProMods changenotes, sequential 4-edition `publish local-sync` with Core-vs-ProMods isolation, and PS 5.1 `scripts/local_workshop_sync.ps1` with 8-key `$forbiddenKeys` & synced `docs/WORKSHOP_PUBLISHING.md`/`docs/CLI_REFERENCE.md`.
  - **Python `3.14` `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish (Phase 18):** Upgraded all 4 GitHub Actions workflows uniformly to Python `3.14` with `COVERAGE_CORE=sysmon`, `[tool.coverage.run] branch = true` (omitting hardcoded `core`), `--cov-branch --cov-fail-under=85` (`89.91%` empirical coverage across `1,205` offline tests) + parallel un-instrumented `compat-py312` job (`requires-python >= 3.12` / `py312` lint & typing locked), closed all 3 minor v2.0 advisories (`path.is_junction()`, glob-safe `_MD_ITALIC_ASTERISK_RE`, SteamCMD `curl` retries) and Phase 17 review edge cases, bumped `2.1.0` atomically across `pyproject.toml`/`__init__.py`/`uv.lock`, synced all 6 `USER_DOCS`, and verified standalone `ets2_country_realism-2.1.0-py3-none-any.whl` on both Python `3.14.6` and `3.12.13`.

---

### v2.0 — Automated Workshop Publishing, Coach Realism & Patch Future-Proofing (Shipped 2026-12-26)

- **Tag:** `v2.0`
- **Delivered:** ETS2 `1.63+` 6-domain patch drift detection & atomic baseline refresh, verified Summer/Winter M3 Class III touring-coach (`bus`) speed limits across Vanilla+DLC & European ProMods, zero-dependency SteamCMD Phase B Workshop publishing primitives, opt-in 4-job cloud Phase A→B Friday workflow + 1-command zero-cloud-secret local sync, and complete v2.0 tech-debt & doc/release hygiene closure.
- **Scope:** Phases 11–14.1 (`5` phases, `27/27` plans, `61` tasks, `15/15` v2.0 requirements, `42/42` must-haves)
- **Git Range:** `3896b69..b2a88ac` (`269` commits, `221` files changed, `+59,254 / -6,544` lines, `2026-12-13` → `2026-12-26`)
- **Codebase Size:** `98` source Python files (`39,187` LOC) + `61` test files (`50,548` LOC) — `0` new PyPI dependencies (`pyproject.toml` & `uv.lock` untouched since `v1.1`)
- **Audit Status:** Passed ([v2.0-MILESTONE-AUDIT.md](milestones/v2.0-MILESTONE-AUDIT.md)) — `15/15` requirements satisfied, `5/5` phases verified & code-reviewed, `5/5` Nyquist validation docs compliant, `0` open ASVS L2 threats, `0` license-taint violations, `1,053` offline tests passing at `91.56%` Python 3.12 `sysmon` coverage, `197/197` barrel exports + `3/3` `publish/_io.py` helpers wired, `4/4` offline E2E flows passing.
- **Closeout Note (`override_closeout`):** Phases `11`, `12`, `13`, and `14` each passed verification (`11`–`14-VERIFICATION.md`), and their per-phase file-digest checks were marked `stale` only because subsequent v2.0 phases (including Phase 14.1 tech-debt consolidation) modified shared files (`publish/`, `cli/`, `docs/`, `tests/`). Explicitly accepted at closeout following fresh `HEAD` audit (`b2a88ac`). Known verification overrides: `0` newly acknowledged, `0` carried forward from a prior close (`audit-open` all clear).
- **Archive:**
  - [v2.0-ROADMAP.md](milestones/v2.0-ROADMAP.md)
  - [v2.0-REQUIREMENTS.md](milestones/v2.0-REQUIREMENTS.md)
  - [v2.0-MILESTONE-AUDIT.md](milestones/v2.0-MILESTONE-AUDIT.md)
  - [v2.0-phases/](milestones/v2.0-phases/)
- **Key Highlights:**
  - **ETS2 Patch Drift Detector & Atomic Baseline Refresh (Phase 11):** Pure bottom-of-DAG `baseline/{extractor,diff,refresh}.py` + `ets2-realism baseline diff` (`--check-registry`, `--json`, `--fail-on-drift` exit `2`) and guarded sibling-staged atomic `baseline refresh` (`--dry-run`, `--verify-build`, blocking site-packages and `repo_root` raw-cache writes), stripped-root HashFS v2 `dlc_*.scs` probing, baseline-driven `leftside_traffic`/`imperial_units` validation, and synthetic ETS2 `1.63` + Ireland DLC regression tests.
  - **Summer & Winter Coach (`bus`) Speed Limits Audit (Phase 12):** Verified M3 Class III belted touring-coach Summer & Winter statutory speed limits across all `36` Vanilla+DLC countries (EU `2002/85/EC` 100 km/h limiter, Tempo-100, `FI`/`EE`/`LV` seasonal drops, `LT KET 131.3` non-drop, `fi.json` urban motorway inversion fix) and `20` European ProMods territories with 3-class `motorway.urban_limit` parity, protected by `tests/test_coach_speed_limits.py`, `speed_audit_allowlist.json` (`33` clean-room `bus` rationales), quarantined `maxspeed:coach` OSM probing, and synced Workshop/user policy docs.
  - **Zero-Dependency Phase B Publishing Primitives & Sandbox Spike Workflow (Phase 13):** Implemented `publish/{totp,vdf,gate,steamcmd,ledger}.py` (`uv.lock` frozen), strict 4-key Steamworks update VDFs outside `contentfolder`, dual-mode headless auth (`totp`/`config_vdf`) with `0600` shredded `+runscript` and 5-part receipt proof, Core-vs-Extended anomaly gate, selective per-edition ledger finalizer, 4 new `publish` CLI subcommands, dormant `.github/workflows/workshop-spike.yml` (`workshop-sandbox`), and local-first `docs/WORKSHOP_PUBLISHING.md`.
  - **Opt-In 4-Job Cloud Phase B Pipeline & Zero-Cloud-Secret Local Sync (Phase 14):** Refactored `.github/workflows/phase-a-release.yml` into a secret-isolated 4-job opt-in Friday `06:00 UTC` Phase A→B pipeline (`vars.ENABLE_CLOUD_PHASE_B`) with Core-vs-Validator anomaly override separation, persistent fallback Release PR + deduplicated `workshop-publish-alert` issue, job-scoped workflow security contract tests, password-free native `cached_login` + 1-command `ets2-realism publish local-sync`, and Windows Task Scheduler launchers (`scripts/local_workshop_sync.{ps1,cmd}`).
  - **v2.0 Tech Debt Closure & Release Hygiene (Phase 14.1):** Extracted stdlib-only internal leaf `publish/_io.py`, closed all 9 open Phase 13–14 `info` code-review findings (`0` open across 26 findings) plus `WR-01` float-coerced 64-bit TOTP counter guard, added mode-aware `classify_auth_failure()` and bounded `workshop-spike.yml` `curl` retries, stabilized Windows `pwsh` tests via non-interactive temp-file redirection, synchronized `README.md`/`docs/ARCHITECTURE.md`/`CONTRIBUTING.md` + enrolled `docs/WORKSHOP_PUBLISHING.md` in `tests/test_docs_sync.py`, gitignored derived `.planning/state.json`, and reconciled `13-VERIFICATION.md` (`D-12`).

---

### v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening (Shipped 2026-12-07)

- **Tag:** `v1.1`
- **Scope:** Phases 6–10 (`27/27` plans, `20/20` v1.1 requirements, `84/84` must-haves, plus quick fix `261207-sv9`)
- **Git Range:** `100964f..b567525` (`132` commits, `392` files changed, `2026-11-26` → `2026-12-07`)
- **Codebase Size:** `90` source Python files (`28,097` LOC) + `56` test files (`30,372` LOC)
- **Audit Status:** Verified ([v1.1-MILESTONE-AUDIT.md](milestones/v1.1-MILESTONE-AUDIT.md)) — `20/20` requirements satisfied, `5/5` phases verified & code-reviewed, `5/5` Nyquist validation docs compliant (Phase 9 reconciled in `9539c60`/`a173111`), `0` open ASVS L2 threats, `0` license-taint violations, `843+` offline tests at `90.54%` Python 3.12 `sysmon` coverage.
- **Closeout Note (`override_closeout`):** Phases 9 and 10 both passed verification (`09-VERIFICATION.md`, `10-VERIFICATION.md`), and their file-digest checks were only marked stale by subsequent cross-phase edits to `src/ets2_realism/cli/` and `tests/test_cli_scaffold.py` — explicitly accepted at closeout with zero open audit items (`0` newly acknowledged, `0` carried forward).
- **Archive:**
  - [v1.1-ROADMAP.md](milestones/v1.1-ROADMAP.md)
  - [v1.1-REQUIREMENTS.md](milestones/v1.1-REQUIREMENTS.md)
  - [v1.1-MILESTONE-AUDIT.md](milestones/v1.1-MILESTONE-AUDIT.md)
  - [v1.1-phases/](milestones/v1.1-phases/)
  - [v1.1-quick/](milestones/v1.1-quick/)
- **Key Highlights:**
  - **VFS & SII Performance (Phase 6):** Shared 64 KiB `read_stream_bounded()` across all 6 bounded read sites (eliminating Windows 128 MiB per-file allocation churn), `VfsStack` prefix/lazy indexing, `ZipArchive` duplicate diagnostics mapped to SCS `"00003"`, batched `SiiDocument.apply_edits()` (`<= 2` lex scans/file), single-pass SII hygiene diagnostics, and consolidated `sii/format.py`.
  - **Standalone Wheel & Cross-Platform Discovery (Phase 7):** Offline-buildable Hatchling wheel (`1.1.0`) bundling `240` clean-room data/asset files in non-shadowing sibling `_ets2_realism_data`, stdlib-only leaf `paths.py` with Windows/Linux/macOS Steam & ETS2 auto-discovery (zero `D:\` defaults), dynamic `default_anchor_year()` + `--anchor-year` CLI support, and external-CWD wheel smoke suite.
  - **Live-Feed Reliability, Concurrency & Canaries (Phase 8 + `261207-sv9`):** Fixed all 6 PR `#1` feeds (`nl_cbs_80416ned`, `no_ssb_09654`, open `CC BY 4.0` `fuel_prices_eu` D2 `.csv.gz`, BFS DAM `ch_bfs_lik`, `sa_aramco`, `ar_energia`) plus `fionnhughes_ec_wob` long/wide CSV fallback; dual-regime FX `excluded_providers` (`SYP`/`KPW`) + `IRR`/`VES` envelopes; 5 defunct Tier 2 retirements + live `ubuntu-latest` triage/demotion; 6-stage bounded concurrent `fetch/pipeline.py` (`_HostLimitedTransport(max_per_host=2)`, `--max-workers`, `< 90s` SLA); and 30 opt-in `@pytest.mark.live_network` canaries.
  - **Modular Architecture & Fast Coverage (Phase 9):** Split `validate/workshop.py` into `_manifest.py`/`_contents.py`/`workshop.py` (3× fewer SII scans), decomposed `merge/compose.py` into 5 typed stages, replaced monolithic `cli.py` with 12-module `src/ets2_realism/cli/` (`cli/audit_cmd.py` sole `audit/` importer), added dynamic AST DAG walls + 3-header `uv.lock` GPL-free gate, and introduced SHA-256 guarded session fixtures + Python 3.12 `sysmon` coverage (`90.54%`).
  - **CI Supply-Chain Hardening & Docs (Phase 10):** Replaced all 6 inline YAML Python heredocs (`-253` lines) with quarantined `publish format-summary` and `audit format-summary` CLIs, pinned 100% of third-party GitHub Actions to 40-char immutable commit SHAs across all 3 workflows, enforced CI `--cov-fail-under=85` + external-CWD wheel smoke test, and synchronized all 5 project docs & `"ETS2R"` config.

---

### v1.0 — Phase A Semi-Auto Workshop & Local Map Combo Release (Shipped 2026-11-26)

- **Tag:** `v1.0`
- **Scope:** Phases 1–5 (`21/21` plans, `24/24` V1 requirements, `94/94` must-haves)
- **Git Range:** `0aabcf4..2ef876c` (`120` commits, `2026-11-15` → `2026-11-26`)
- **Codebase Size:** `73` source Python files (`26,090` LOC) + `45` test files (`21,978` LOC)
- **Audit Status:** Passed ([v1.0-MILESTONE-AUDIT.md](v1.0-MILESTONE-AUDIT.md)) — `5/5` phases verified, `5/5` code reviews passed/resolved, `5/5` Nyquist validation docs compliant, `0` license-taint violations
- **Archive:**
  - [v1.0-ROADMAP.md](milestones/v1.0-ROADMAP.md)
  - [v1.0-REQUIREMENTS.md](milestones/v1.0-REQUIREMENTS.md)
- **Key Highlights:**
  - Clean-room HashFS v1/v2 + ZIP + unpacked VFS reader and comment/region-preserving surgical SII/SUI engine for ETS2 `1.62.3.3s`+
  - Canonical `225`-territory country law registry (`151` currencies, `119` map aliases) with dynamic `zoneinfo`/`tzdata` DST calculation
  - Dual `Summer` & `Winter` Vanilla+DLC Core Workshop editions with Option 4b Zero-DDS 43-locale fuel totems across all `460` `1.62` boards
  - Independent Offline SCS Workshop Validator (`00001`–`00010`, `WARN 00001`/`00002`, Zero-DDS, locale parity, license taint)
  - Multi-tier global FX + fuel pipeline (Tier 1 EU/Global APIs + Tier 2 guarded portals + Tier 3 curated baselines) with Friday `06:00 UTC` Phase A GitHub Actions CI & rolling `snapshots-latest` releases
  - Local ProMods Companion Builder (`EU + ME + MA + TGS`, zero ProMods files in Git) and `ets2-realism compose-local` multi-map combo composer with `FieldOwnershipPolicy`
  - AST-quarantined monthly internal OSM speed-limit drift audit (`CC BY-SA` strictly isolated from `CC BY 4.0` outputs)

---

*Next milestone: Run `/gsd-new-milestone` when ready to plan the next release (e.g., v2.2 / v3.0).*
