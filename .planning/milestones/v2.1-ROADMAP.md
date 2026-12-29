# Roadmap: ETS2 Country Realism

## Milestones

- ✅ **v1.0 — Phase A Semi-Auto Workshop & Local Map Combo Release** (Phases 1–5, 21/21 plans, 24/24 requirements) — Shipped 2026-11-26 ([Archive](milestones/v1.0-ROADMAP.md) | [Requirements](milestones/v1.0-REQUIREMENTS.md) | [Audit](v1.0-MILESTONE-AUDIT.md))
- ✅ **v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening** (Phases 6–10, 27/27 plans, 20/20 requirements) — Shipped 2026-12-07 ([Archive](milestones/v1.1-ROADMAP.md) | [Requirements](milestones/v1.1-REQUIREMENTS.md) | [Audit](v1.1-MILESTONE-AUDIT.md))
- ✅ **v2.0 — Automated Workshop Publishing, Coach Realism & Patch Future-Proofing** (Phases 11–14.1, 27/27 plans, 15/15 requirements) — Shipped 2026-12-26 ([Archive](milestones/v2.0-ROADMAP.md) | [Requirements](milestones/v2.0-REQUIREMENTS.md) | [Audit](milestones/v2.0-MILESTONE-AUDIT.md))
- 🚧 **v2.1 — Local ProMods Sync, Global 225-Country Coach Realism & Python 3.14 Branch Coverage** (Phases 15–18, 16 requirements) — In Progress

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

<details>
<summary>✅ v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening (Phases 6–10) — SHIPPED 2026-12-07</summary>

- [x] **Phase 6: VFS/SII Performance Foundation & Shared Formatters** (3/3 plans) — completed 2026-12-01
- [x] **Phase 7: Standalone Wheel Packaging, Platform Discovery & Dynamic `anchor_year`** (4/4 plans) — completed 2026-12-02
- [x] **Phase 8: Live-Feed & FX Reliability, Bounded Concurrency & Live Canaries** (6/6 plans) — completed 2026-12-02
- [x] **Phase 9: Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture** (8/8 plans) — completed 2026-12-06
- [x] **Phase 10: CI Supply-Chain Hardening, Workflow CLI Summary Helpers & Release Docs** (6/6 plans) — completed 2026-12-07

Full phase details archived in [milestones/v1.1-ROADMAP.md](milestones/v1.1-ROADMAP.md).

</details>

<details>
<summary>✅ v2.0 — Automated Workshop Publishing, Coach Realism & Patch Future-Proofing (Phases 11–14.1) — SHIPPED 2026-12-26</summary>

- [x] **Phase 11: ETS2 Game-Patch Drift Detector & Baseline Refresh CLI** (5/5 plans) — completed 2026-12-13
- [x] **Phase 12: Real-World Summer & Winter Coach (`bus`) Speed Limits Audit** (6/6 plans) — completed 2026-12-20
- [x] **Phase 13: Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike** (6/6 plans) — completed 2026-12-20
- [x] **Phase 14: Live Friday Phase B Auto-Publish Cutover & Fallback Hardening** (5/5 plans) — completed 2026-12-25
- [x] **Phase 14.1: Address v2.0 tech debt: Phase 13-14 info review items, README/ARCHITECTURE sync & release hygiene** *(INSERTED)* (5/5 plans) — completed 2026-12-25

Full phase details archived in [milestones/v2.0-ROADMAP.md](milestones/v2.0-ROADMAP.md).

</details>

### 🚧 v2.1 — Local ProMods Sync, Global 225-Country Coach Realism & Python 3.14 Branch Coverage

- [x] **Phase 15: Global 225/225 Coach (`bus`) Speed-Limit Audit** - Clean-room primary-statute Summer & Winter M3 Class III touring-coach (`bus`) speed limits across all 170 remaining non-European territories (`22` ProMods ME/MA/TGS/EU-fringe + `148` global), 3-class `motorway.urban_limit` parity, `225/225` regression pins, allowlist rationales, and synced Coach policy docs. (completed 2026-12-27)
- [x] **Phase 16: Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`)** - Pure stdlib `publish/smoke_probe.py` verifying post-upload `time_updated` via unauthenticated `ISteamRemoteStorage/GetPublishedFileDetails/v1/` with pre-TOTP capture, bounded retries, warn-by-default receipt/summary telemetry, `--strict-smoke-probe` hard-fail option, and standalone + CLI/workflow wiring. (completed 2026-12-27)
- [x] **Phase 17: 4-Edition Local ProMods Workshop Auto-Sync** - Zero-cloud-secret sequential 4-edition `publish local-sync` (`Core Summer/Winter` + `ProMods Summer 3846827813` & `ProMods Winter 3846828948`) with `profile="promods"` validation, gitignored `state/promods_published.local.json`, DI-injected `ProModsBuildCallback`, `SHA256SUMS.txt`-verified snapshot resolution, changenote synthesis, and PS 5.1-compatible Windows launchers. (completed 2026-12-29)
- [x] **Phase 18: Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish** - Primary CI upgraded to Python `3.14` with fast `sysmon` `--cov-branch --cov-fail-under=85` (`>= 87%` target), lightweight un-instrumented `compat-py312` job, closure of all 3 minor v2.0 advisory items (`is_junction()`, glob-italic regex, `curl` retries), and atomic `2.1.0` version + doc synchronization. (completed 2026-12-29)

Phases execute in numeric order: 15 → 16 → 17 → 18

## Phase Details

### Phase 15: Global 225/225 Coach (`bus`) Speed-Limit Audit

**Goal**: Summer and Winter builds and global `RealismSnapshot` artifacts ship clean-room, primary-statute-verified M3 Class III touring-coach (`bus`) speed limits across all `225/225` registry territories (`55` European + `170` non-European), eliminating urban-motorway fine traps in non-European ProMods packs and documenting regional non-EU limiter policies with zero `CC BY-SA`/`ODbL` taint.
**Depends on**: Nothing (first phase of v2.1; pure data/tests/docs scope feeding Phase 17 ProMods builds)
**Requirements**: COACH-05, COACH-06, COACH-07, COACH-08
**Research**: **Needs pre-plan statutory research** — audit all `170` non-European territories (`ALL_225_ISO2S - AUDITED_EUROPEAN_ISO2S`) across regional waves (22 active non-EU ProMods territories + 148 GCC/Asia/Americas/Africa/Oceania territories) using primary national highway codes, UNECE/GCC/SADC/EAC frameworks, and WHO road-safety tables with zero `CC BY-SA`/`ODbL` contamination.
**Success Criteria** (what must be TRUE):
  1. All `22` active non-European ProMods territories (`AM, AZ, GL` EU-fringe + `8` ProMods ME + `4` ProMods MA + `7` ProMods TGS) carry clean-room primary-statute Summer and Winter M3 Class III touring-coach (`bus`) speed limits, enforcing 3-class (`car`/`truck`/`bus`) `motorway.urban_limit` parity on motorway-bearing territories and preserving `motorway.urban_limit == local_road.urban_limit` on verified no-motorway territories (`GL`, verified microstates).
  2. All `148` remaining non-European global territories (`7` GCC/IR/YE + `25` East/South/SE Asia + `34` North/Central America & Caribbean + `14` South America/Atlantic + `52` Sub-Saharan Africa/Western Sahara + `16` Oceania) carry clean-room primary-statute Summer and Winter `bus` limits respecting regional non-EU speed-limiter regimes, `mph <= 75` bounds across all `15` non-EU `mph` territories, and zero unverified calendar-based winter drops.
  3. Offline regression tests in `tests/test_coach_speed_limits.py` pin all `225/225` Summer and Winter `bus` tuples (`55` European + `170` Global = `225`, enforcing `bus <= car`, `winter <= summer`, `max_limit == limit`, `mph` bounds, and 3-class `motorway.urban_limit` parity), `data/laws/speed_audit_allowlist.json` documents clean-room statutory rationales for intentional non-EU `bus` divergences, and `ets2-realism audit taint` passes with `0` violations.
  4. Project and Workshop documentation (`docs/USER_GUIDE.md` §7, `README.md`, and package metadata where applicable) clearly explains the `225/225` global Coach statutory audit, regional non-EU speed-limiter regimes, and zero-invented-winter-drop policy, passing `tests/test_docs_sync.py`.

**Plans**: 6/6 plans complete

Plans:
**Wave 1**
- [x] 15-01-PLAN.md — ProMods Non-EU 22-territory Coach audit (`COACH-05`), 20-country 3-class `motorway.urban_limit` parity, `GL`/`PS` preservation & Wave 1 vertical tracer pins

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 15-02-PLAN.md — GCC/IR/YE (7) & East/South/SE Asia (25) Coach audit (`COACH-06` Part 1, incl. India *MoRTH S.O. 1522(E)*)
- [x] 15-03-PLAN.md — Americas & Caribbean 48-territory Coach audit (`COACH-06` Part 2, incl. `AR`, `PR`, French DOM `GP`/`MQ`/`GF`, `DM`/`VC` D-03 fallbacks & 14 `mph <= 75`)
- [x] 15-04-PLAN.md — Sub-Saharan Africa/Western Sahara (52) & Oceania (16) Coach audit (`COACH-06` Part 3, incl. `RE`/`YT`, AU ADR 65/00, EAC PSV governors & `LR` `mph`)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 15-05-PLAN.md — Clean-room non-EU `speed_audit_allowlist.json` sync, 225/225 3-dict pins & provenance (`COACH-07`), 225-file taint gate & 240-file wheel check

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 15-06-PLAN.md — ProMods & Combo `description.txt` updates (Core untouched), `docs/USER_GUIDE.md` §7 6-region non-EU table & `README.md` `225/225` Coach bullet (`COACH-08`)

### Phase 16: Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`)

**Goal**: Maintainer and automated workflows receive read-only, zero-dependency post-upload Steam Workshop visibility confirmation proving live `time_updated` advanced after `workshop_build_item` without risking TOTP expiry, weakening AST DAG isolation walls, or rolling back confirmed uploads on transient CDN lag.
**Depends on**: Phase 15
**Requirements**: PROBE-01, PROBE-02, PROBE-03
**Research**: Skip (Steam Web API `ISteamRemoteStorage/GetPublishedFileDetails/v1/` contract, stdlib `urllib.request` leaf design, and pre-TOTP timing are fully specified in v2.1 research)
**Success Criteria** (what must be TRUE):
  1. Pure stdlib leaf `src/ets2_realism/publish/smoke_probe.py` (`urllib.request` + `ssl.create_default_context()`, no-redirect handler, strict `https://api.steampowered.com/` allowlist, bounded response read, injectable transport/sleeper, zero new PyPI deps) preserves `publish/ -/-> {httpx, fetch}` in `test_phase5_ast_dag_isolation_walls` and queries `ISteamRemoteStorage/GetPublishedFileDetails/v1/` without API keys to capture pre-upload `time_updated` and poll post-upload with bounded backoff until `post_time_updated > pre_time_updated` (handling `result == 9` hidden items, HTTP `429`/5xx, timeouts, and clock-skew fallback cleanly).
  2. `publish/steamcmd.py` captures pre-upload `time_updated` before `steamcmd +quit` and 30s TOTP minting, runs post-upload polling only after a confirmed 5-part SteamCMD receipt (skipping on `--dry-run` and `skipped_unchanged`), attaches backward-compatible optional `smoke_probe: SmokeProbeResult | None = None` to `SteamCmdPublishReceipt` (`schema_version: 1`), warns without rolling back confirmed uploads by default, and hard-fails the edition with exit code `1` only when `--strict-smoke-probe` is set.
  3. Operators can invoke standalone `ets2-realism publish smoke-probe`, pass `--smoke-probe` / `--no-smoke-probe` and `--strict-smoke-probe` to `publish local-sync` and `publish steamcmd-run`, and inspect sanitized smoke-probe telemetry in `publish/workflow_summary.py` and `publish/local_sync.py` text, JSON, and Markdown summaries.
  4. Opt-in Cloud Phase B workflows (`.github/workflows/phase-a-release.yml` and `.github/workflows/workshop-spike.yml`) forward `--smoke-probe` cleanly while continuing to pass all `tests/test_publish_workflow.py` security and contract gates.

**Plans**: 5/5 plans complete

Plans:
**Wave 1**
- [x] 16-01-PLAN.md — Pure stdlib `publish/smoke_probe.py` leaf (`urllib.request` + `ssl`, `_NoRedirectHandler`, `<= 256 KiB` bounded reader, `SmokeProbeResult` DTO, post-upload retry/backoff & clock-skew fallback, AST purity) (`PROBE-01`)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 16-02-PLAN.md — `SteamCmdPublishReceipt.smoke_probe` schema & `_validate_ok_invariants()`, RUF022 `publish/__init__.py` exports, pre-TOTP capture & post-shred polling in `publish/steamcmd.py`, warn vs strict ledger semantics (`PROBE-02`)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 16-03-PLAN.md — Sanitized allowlisted smoke-probe telemetry in `publish/workflow_summary.py` (`receipt-summary`, `pr-body`, `alert-issue`) and `publish/local_sync.py` orchestration, `LocalSyncSummary` & text renderer (`PROBE-02`, `PROBE-03`)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 16-04-PLAN.md — Standalone `publish smoke-probe` CLI, tri-state `--smoke-probe`/`--no-smoke-probe` & `--strict-smoke-probe` flags on `publish local-sync` / `publish steamcmd-run`, and `docs/CLI_REFERENCE.md` sync (`PROBE-03`)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 16-05-PLAN.md — Warn-only `--smoke-probe` forwarding in `.github/workflows/phase-a-release.yml` & `.github/workflows/workshop-spike.yml` with alert-isolation contract tests (`PROBE-03`)

### Phase 17: 4-Edition Local ProMods Workshop Auto-Sync

**Goal**: Maintainer can rebuild, offline-validate under `profile="promods"`, diff-gate against a private local ledger, and sequentially upload ProMods Summer (`3846827813`) and ProMods Winter (`3846828948`) alongside Core Summer/Winter from one zero-cloud-secret local command or Windows Task Scheduler run without leaking ProMods metadata into public Git state.
**Depends on**: Phase 15, Phase 16
**Requirements**: PMSYNC-01, PMSYNC-02, PMSYNC-03, PMSYNC-04, PMSYNC-05
**Research**: Skip (existing `merge/promods_builder.py`, `validate/workshop.py`, `publish/local_sync.py`, and Phase A `dist/snapshots/` contracts are fully mapped)
**Success Criteria** (what must be TRUE):
  1. `publish/vdf.py::prepare_steamcmd_upload()` accepts `profile: PackageProfile = "core"` so ProMods uploads pass Offline SCS Workshop Validation under `profile="promods"` (`0` errors, `0` warnings) before staging strict 4-key update VDFs strictly outside `contentfolder`.
  2. `src/ets2_realism/publish/promods_sync.py` records ProMods Summer and Winter canonical SHA-256 hashes and weekly ISO-week `package_version` exclusively in gitignored `state/promods_published.local.json` (listed in `.gitignore` and excluded from `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`), keeping tracked `state/published.json` (`schema_version: 1`) strictly Vanilla+DLC Core-only.
  3. `ets2-realism publish local-sync` executes sequential 4-edition sync (`Core Summer/Winter` + `ProMods Summer 3846827813` & `ProMods Winter 3846828948`) through a CLI-injected `ProModsBuildCallback` wired from `cli/publish_cmd.py` (preserving `publish/ -/-> merge/` AST DAG wall), enforcing pairwise-distinct 4-ID validation, `require_all_packs=True` safety default (`--allow-partial-packs` escape hatch), weekly ISO-week manifest restamping + canonical hash diff-gating, and independent Core-vs-ProMods failure isolation.
  4. ProMods local sync resolves snapshots via `--snapshots-dir` → Phase A bundle `dist/snapshots/` → `--promods-only` fallback downloading rolling `snapshots-latest` via `gh release download` (all verified via `SHA256SUMS.txt` / `verify_snapshot_file()`), and synthesizes concise plain-text ProMods changenotes (packs discovered, patched country count, weekly changes, `<= 8,000` UTF-8 bytes, zero local path or username leakage).
  5. Windows Task Scheduler / double-click launchers (`scripts/local_workshop_sync.ps1` [PS 5.1 compatible], `scripts/local_workshop_sync.cmd`) and gitignored `scripts/local_workshop_sync.local.json` support ProMods sync and strict smoke-probe settings (`-IncludeProMods` / `-SyncScope`, `-ProModsSummerItemId`, `-ProModsWinterItemId`, `-ModDir`, `-AllowPartialPacks`, `-StrictSmokeProbe`, plus env vars & JSON keys) while preserving `$forbiddenKeys` secret-rejection guards, documented in `docs/WORKSHOP_PUBLISHING.md` and `docs/CLI_REFERENCE.md`.

**Plans**: 5/5 plans complete

Plans:
**Wave 1**
- [x] 17-01-PLAN.md — Vertical tracer (`profile="promods"` VDF staging in `vdf.py`, `.gitignore` local ledger rule, structural `ledger.py` `_VersionedEditionState` Protocol, AST-pure `promods_sync.py` ledger & tracer + `PMSYNC-01`/`PMSYNC-02` TDD suite)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 17-02-PLAN.md — 3-tier fail-closed `SHA256SUMS.txt` snapshot resolver (`resolve_promods_snapshots`), strict `all` parity, single-build `SiiDocument` weekly `manifest.sii` restamping (`restamp_promods_manifest_version`), leak-free ProMods changenote synthesis & `run_local_promods_sync()` engine (`PMSYNC-03`, `PMSYNC-04`)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 17-03-PLAN.md — 4-edition `publish/local_sync.py` orchestration (`LocalSyncScope`, optional `bundle_dir`/`gate_report`, pairwise-distinct 4-ID guard, Core gate exit-2 blocking all 4 editions, bidirectional Core-vs-ProMods failure isolation, `--promods-only` Core/Git no-op, `ProMods Editions:` renderer) & RUF022 `publish/__init__.py` exports (`PMSYNC-02`, `PMSYNC-03`)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 17-04-PLAN.md — CLI composition root (`cli/publish_cmd.py`: `--profile {core,promods}` on `steamcmd-prep`, 9 ProMods flags + `_resolve_sync_scope()` conflict validator + opt-in ambient env guard + `_build_promods_for_local_sync()` `merge` DI adapter preserving `publish/ -/-> merge/`) (`PMSYNC-01`, `PMSYNC-03`)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 17-05-PLAN.md — PowerShell 5.1 Windows launcher (`scripts/local_workshop_sync.ps1`: `$PSBoundParameters` precedence, `Resolve-JsonBoolSetting`, 8-key `$forbiddenKeys`, pre-flight conflict & duplicate 4-ID guards + `_run_pwsh_redirected` tests) & `docs/WORKSHOP_PUBLISHING.md` / `docs/CLI_REFERENCE.md` live-parser sync (`PMSYNC-05`)

### Phase 18: Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish

**Goal**: CI and developer tooling run fast Python `3.14` `sysmon` combined line+branch coverage across the entire v2.1 codebase while guarding Python `3.12` compatibility, closing the remaining 3 minor v2.0 advisories, and shipping an atomically synchronized `2.1.0` release with zero third-party dependency additions.
**Depends on**: Phase 17
**Requirements**: PY314-01, PY314-02, PY314-03, PY314-04
**Research**: Skip (`uv.lock` `cp314` wheels, `coverage 7.17.3` `SYSMON_DEFAULT`, exact advisory locations, and hardcoded `"1.1.0"` sites are verified; measure empirical Python 3.14 branch coverage at execution start)
**Success Criteria** (what must be TRUE):
  1. Primary CI `quality` job in `.github/workflows/ci.yml` upgrades to Python `3.14` with `COVERAGE_CORE=sysmon`, `[tool.coverage.run] branch = true` (omitting hardcoded `core = "sysmon"` in `pyproject.toml`), `--cov-branch --cov-fail-under=85`, and a Python `3.14` external-CWD wheel smoke test, backed by targeted branch-gap tests keeping combined line+branch coverage comfortably above the floor (`>= 87%` target).
  2. Lightweight `compat-py312` job in `.github/workflows/ci.yml` passes un-instrumented offline `pytest` (no `--cov`) and external-CWD wheel smoke testing on Python `3.12`, while `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, and `basedpyright.pythonVersion = "3.12"` stay locked to block 3.13/3.14-only regressions.
  3. All 3 minor v2.0 advisory items are closed with regression tests: `publish/_io.py:is_dir_junction()` and `validate/workshop.py:_is_dir_junction()` call `path.is_junction()` directly; `publish/vdf.py:_MD_ITALIC_ASTERISK_RE` preserves `*` in extension globs like `(*.sii) and (*.sui)`; and `.github/workflows/phase-a-release.yml` adds `--retry 3 --retry-delay 5 --max-time 60` to both SteamCMD `curl` downloads.
  4. Package version bumps atomically to `2.1.0` across `pyproject.toml`, `src/ets2_realism/__init__.py`, and `uv.lock` (self-version sync only, zero third-party/GPL changes), hardcoded `"1.1.0"` test assertions read `pyproject.toml` dynamically, and all `tests/test_docs_sync.py`-guarded docs synchronize cleanly to v2.1.

**Plans**: 5/5 plans complete

Plans:
**Wave 1** *(parallel — strictly disjoint file sets)*
- [x] 18-01-PLAN.md — v2.0 advisory closures (`_MD_ITALIC_ASTERISK_RE` glob fix + new `tests/test_publish_vdf.py`, 3 direct `path.is_junction()` helpers + AST guard, `phase-a-release.yml` SteamCMD `curl` retries) (`PY314-03`)
- [x] 18-02-PLAN.md — Phase 17 `17-REVIEW-FIX.md` hardened edge-case regression tests (`CR-01` & `WR-01`–`WR-05` in `test_publish_promods_sync.py` & `test_publish_local_sync.py`) (`PY314-01`)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 18-03-PLAN.md — Local Python `3.14` provisioning (no `.python-version`), `pyproject.toml` `branch = true` (no hardcoded `core`), uniform `3.14` rollout across all 4 workflows, parallel lightweight `compat-py312` job in `ci.yml` & job-scoped contract tests (`PY314-01`, `PY314-02`)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 18-04-PLAN.md — Empirical Python `3.14` `sysmon` `--cov-branch` baseline measurement, unit-tests-first branch-gap closure to `>= 87%` (`--cov-fail-under=85` green) & full Python `3.12` un-instrumented compat verification (`PY314-01`, `PY314-02`)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 18-05-PLAN.md — Atomic `2.1.0` version bump (`pyproject.toml`, `__init__.py`, `uv.lock` `--offline`), dynamic `tomllib` version tests, full v2.1 `USER_DOCS` sync + `test_docs_sync.py` hardening & dual Python `3.14`/`3.12` isolated external-CWD wheel smoke (`PY314-04`)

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
| 9. Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture | v1.1 | 8/8 | Complete | 2026-12-06 |
| 10. CI Supply-Chain Hardening, Workflow CLI Summary Helpers & Release Docs | v1.1 | 6/6 | Complete | 2026-12-07 |
| 11. ETS2 Game-Patch Drift Detector & Baseline Refresh CLI | v2.0 | 5/5 | Complete | 2026-12-13 |
| 12. Real-World Summer & Winter Coach (`bus`) Speed Limits Audit | v2.0 | 6/6 | Complete | 2026-12-20 |
| 13. Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike | v2.0 | 6/6 | Complete | 2026-12-20 |
| 14. Live Friday Phase B Auto-Publish Cutover & Fallback Hardening | v2.0 | 5/5 | Complete | 2026-12-25 |
| 14.1. Address v2.0 tech debt: Phase 13-14 info review items, README/ARCHITECTURE sync & release hygiene | v2.0 | 5/5 | Complete | 2026-12-25 |
| 15. Global 225/225 Coach (`bus`) Speed-Limit Audit | v2.1 | 6/6 | Complete    | 2026-12-27 |
| 16. Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`) | v2.1 | 5/5 | Complete | 2026-12-27 |
| 17. 4-Edition Local ProMods Workshop Auto-Sync | v2.1 | 5/5 | Complete    | 2026-12-29 |
| 18. Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish | v2.1 | 5/5 | Complete    | 2026-12-29 |
