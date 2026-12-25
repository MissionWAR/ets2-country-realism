# Roadmap: ETS2 Country Realism

## Milestones

- ✅ **v1.0 — Phase A Semi-Auto Workshop & Local Map Combo Release** (Phases 1–5, 21/21 plans, 24/24 requirements) — Shipped 2026-11-26 ([Archive](milestones/v1.0-ROADMAP.md) | [Requirements](milestones/v1.0-REQUIREMENTS.md) | [Audit](v1.0-MILESTONE-AUDIT.md))
- ✅ **v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening** (Phases 6–10, 27/27 plans, 20/20 requirements) — Shipped 2026-12-07 ([Archive](milestones/v1.1-ROADMAP.md) | [Requirements](milestones/v1.1-REQUIREMENTS.md) | [Audit](v1.1-MILESTONE-AUDIT.md))
- 🚧 **v2.0 — Automated Workshop Publishing, Coach Realism & Patch Future-Proofing** (Phases 11–14, 15 requirements) — In Progress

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

### 🚧 v2.0 — Automated Workshop Publishing, Coach Realism & Patch Future-Proofing

- [x] **Phase 11: ETS2 Game-Patch Drift Detector & Baseline Refresh CLI** - Read-only 6-domain `baseline diff` + `--check-registry` checklist, guarded atomic `baseline refresh` (`--dry-run`, `--verify-build`), stripped-root HashFS v2 `dlc_*.scs` probing, and baseline-driven `leftside_traffic`/`imperial_units` validation for ETS2 `1.63+` & future map DLCs. (completed 2026-12-13)
- [x] **Phase 12: Real-World Summer & Winter Coach (`bus`) Speed Limits Audit** - Statutory M3 Class III touring-coach Summer/Winter `bus` speed limits across all 36 Vanilla+DLC countries and 20 European ProMods territories, cross-class Coach regression tests + allowlist rationales, quarantined `maxspeed:coach` OSM probing, and Coach policy documentation. (completed 2026-12-20)
- [x] **Phase 13: Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike** - Zero-dependency Python SteamCMD VDF/TOTP/runner primitives, Core-vs-Extended anomaly gate, selective per-edition ledger finalizer, and mandatory `>= 2–3` day hidden-item (`visibility: 2`) empirical spike proving auth durability, metadata preservation, ETS2 `1.62+` clean mount, and `SCS Workshop Uploader` (`421800`) re-adoption. (completed 2026-12-20)
- [x] **Phase 14: Live Friday Phase B Auto-Publish Cutover & Fallback Hardening** - 4-job sequential isolated Phase A→B Friday `06:00 UTC` pipeline in `phase-a-release.yml`, automatic fallback Release PR + deduplicated `workshop-publish-alert` issue on failure, safe `workflow_dispatch` controls, and job-scoped workflow security contract tests. (completed 2026-12-25)
- [x] **Phase 14.1: Address v2.0 tech debt: Phase 13-14 info review items, README/ARCHITECTURE sync & release hygiene** *(INSERTED)* (completed 2026-12-25)

Phases execute in numeric order: 11 → 12 → 13 → 14 → 14.1

## Phase Details

### Phase 11: ETS2 Game-Patch Drift Detector & Baseline Refresh CLI

**Goal**: Maintainer can inspect ETS2 `1.63+` and map-DLC archive drift across all 6 domains, check downstream registry/totem readiness, and atomically refresh clean-room JSON baselines with hardened repo/site-packages guards and baseline-driven country validation.
**Depends on**: Nothing (first phase of v2.0; builds on shipped v1.1 with zero Steam credential dependencies)
**Requirements**: PATCH-01, PATCH-02, PATCH-03, PATCH-04
**Research**: Skip (internal Python architecture grounded in existing `baseline/`, `vfs/`, `normalize/totem_catalog.py`, `validate/invariants.py`, and `tests/test_wheel_packaging.py`)
**Success Criteria** (what must be TRUE):
  1. Maintainer can run read-only `ets2-realism baseline diff` against an auto-discovered (`resolve_game_dir()`) or explicit ETS2 Steam install to inspect all 6 archive domains (`version.scs`, `def.scs` countries/speed limits/fuel boards, `locale.scs` locales/`tz_*`/`fp_*`, and `dlc_*.scs` audits) with `BREAKING`/`ACTION_REQUIRED`/`INFO` severity, `--json` output, and `--fail-on-drift` exit code `2`.
  2. Maintainer can run `ets2-realism baseline diff --check-registry` to cross-check an extracted ETS2 install against `data/mappings/ets2_countries.json`, `data/laws/countries/`, `totems.py` board mappings, and `paths.py`, surfacing unmapped new `gas_*` boards, new DLC countries, and `baseline_game_version` drift in one deterministic checklist.
  3. Maintainer can run atomic `ets2-realism baseline refresh` (supporting `--dry-run` preview and `--verify-build` temp Summer/Winter compile + Offline SCS Workshop Validator smoke check) to update clean-room JSON baselines with `verify_baseline_bundle()` SHA-256 verification while guards block writes into installed `_ets2_realism_data` site-packages or `--raw-cache-dir` anywhere inside `repo_root`.
  4. `validate/invariants.py` checks `leftside_traffic` and `imperial_units` against extracted baseline metadata (replacing hardcoded `slug == "uk"`), `baseline/extractor.py` probes stripped-root HashFS v2 `dlc_*.scs` payloads (`def/country/`, `def/sign/board/`, `locale/`), and synthetic ETS2 `1.63` + Ireland DLC regression tests pass offline.

**Plans**: 5/5 plans complete
- [x] 11-01-PLAN.md
- [x] 11-02-PLAN.md
- [x] 11-03-PLAN.md
- [x] 11-04-PLAN.md
- [x] 11-05-PLAN.md

### Phase 12: Real-World Summer & Winter Coach (`bus`) Speed Limits Audit

**Goal**: Summer and Winter builds ship verified real-world M3 Class III touring-coach (`bus`) speed limits across all 36 Vanilla+DLC countries and 20 European ProMods territories, protected by cross-class invariant tests, statutory allowlist rationales, quarantined `maxspeed:coach` OSM probing, and updated user/Workshop policy docs.
**Depends on**: Phase 11
**Requirements**: COACH-01, COACH-02, COACH-03, COACH-04
**Research**: **Needs pre-plan check** — lock the 4 Coach policy decisions (`GB` `60` vs `70 mph`, `RO` `100` EU limiter vs `110`, `DE` expressway `100` vs `80`, `EE` `100->90` seasonal vs `90` base) and verify primary statute text for 4 Balkan/Eastern clauses (`AL`, `ME`, `MK`, `MD`).
**Success Criteria** (what must be TRUE):
  1. All 36 Vanilla+DLC country law files reflect verified Summer and Winter M3 Class III touring-coach (`bus`) speed limits (EU Directive `2002/85/EC` 100 km/h limiter, Tempo-100 policies, verified seasonal Winter drops in `FI`/`EE`/`LV` and verified non-drop in `LT KET 131.3`, plus fixing `fi.json`'s urban motorway `bus > car` inversion) backed by clean-room primary statutory citations (`CC BY 4.0`, zero `CC BY-SA` taint).
  2. All 20 European ProMods territory law files reflect verified Summer and Winter `bus` speed limits with consistent `motorway.urban_limit` values (`IE`, `UA`, `BY`, `GE`) to prevent false urban speed-camera fines on urban motorway stretches.
  3. Automated offline regression tests enforce `bus <= car`, `winter <= summer`, `limit`/`max_limit` parity, `mph` range bounds on `GB`/`GG`/`IM`/`JE`, preservation of `slow_road`/`uncommon` and `train`/`tram` speed blocks, and zero license taint (`ETS2R-INV-LICENSE-TAINT`), while `data/laws/speed_audit_allowlist.json` documents clean-room statutory rationales for intentional Tempo-100 / EU-limiter divergences.
  4. Quarantined `audit/osm_speeds.py` (strictly behind `cli/audit_cmd.py`) supports read-only `maxspeed:coach` tag probing without tainting `CC BY 4.0` outputs, and project docs / Workshop changelogs clearly document the Coach Tempo-100 and seasonal speed-limit policy.

**Plans**: 6/6 plans complete
**Wave 1**
- [x] 12-01-PLAN.md — Audit headline & seasonal Vanilla+DLC Coach law files (`gb`, `ro`, `de`, `ee`, `fi`) + `GB 60 mph` contract pin sync

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 12-06-PLAN.md — Audit remaining 13 Vanilla+DLC Coach law files (`be`, `cz`, `dk`, `es`, `gr`, `sk`, `al`, `lv`, `me`, `mk`, `nl`, `se`, `xk`)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 12-02-PLAN.md — Audit 7 European ProMods law files (`by`, `cy`, `ge`, `ie`, `md`, `ua`, `ad`) + 3-class `motorway.urban_limit` parity

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 12-03-PLAN.md — Extend quarantined `audit/` with `(specificity, tag_rank)` `maxspeed:coach` precedence, Taginfo/Overpass probing, and sanitized Markdown

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 12-04-PLAN.md — Add Wave 0 `tests/test_coach_speed_limits.py` (225-country invariants + 55 EU pins) and sync 33 clean-room `bus` entries in `speed_audit_allowlist.json`

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 12-05-PLAN.md — Update Core/ProMods/Combo `description.txt`, conditional Coach changelog callout, `docs/USER_GUIDE.md` + `README.md`, and run Phase 12 offline gate

### Phase 13: Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike

**Goal**: Zero-dependency Python SteamCMD publishing primitives, Core-vs-Extended anomaly gating, and selective per-edition ledger finalization are fully offline-tested and empirically proven end-to-end against a hidden Steam Workshop test item over multiple consecutive days before live Workshop IDs are ever touched.
**Depends on**: Phase 12
**Requirements**: PUB-01, PUB-02, PUB-03, PUB-04, PUB-05
**Research**: **Needs pre-plan check & empirical spike** — confirm Steam publisher account & auth mode (dedicated `$5+` unrestricted account + `STEAM_SHARED_SECRET` TOTP primary vs `STEAM_CONFIG_VDF`), resolve verified 40-char commit SHA for `actions/download-artifact@v4`, and empirically verify `universal.zip` vs `universal/` layout + `421800` re-adoption on `ubuntu-latest`.
**Success Criteria** (what must be TRUE):
  1. Offline-tested `publish/{vdf,totp,steamcmd}.py` generate strict 4-key Steamworks update VDFs (`appid "227300"`, non-zero `publishedfileid`, Offline-SCS-Validated `contentfolder`, sanitized `changenote <= 8,000` bytes; omitting `title`/`description`/`previewfile`/`visibility`) placed strictly outside `contentfolder`, support dual-mode headless auth (post-bootstrap inline 30s 5-char Steam Guard TOTP primary + `config.vdf` fallback), and add zero new PyPI dependencies (`uv.lock` untouched).
  2. Sanitized `publish/steamcmd.py` executes Valve's native `steamcmd_linux.tar.gz` via a `0600` `$RUNNER_TEMP` `+runscript` shredded in `finally:`, never dumps raw `~/Steam/logs/*` or credentials, scrubs all secrets and TOTP codes from stdout/stderr before emitting allowlisted diagnostics, and succeeds only when both `exit_code == 0` and explicit `Success.` + `publishedfileid` confirmation appear.
  3. Core-vs-Extended anomaly gate (`publish/gate.py`) evaluates `fetch_summary.json` and Offline SCS Validator results to block automated publishing on Core 36 feed outages, Core `±25%` price-spike trips, or any validator error/warning (`00001`–`00010`, `WARN 00001`/`00002`), while allowing benign non-Core Tier 3 staleness or extended-FX notices through without false pauses.
  4. Selective per-edition ledger finalizer (`publish/ledger.py`, `cli/publish_cmd.py`) decouples artifact compilation from `state/published.json` recording so each edition's SHA-256 and changelog only advance after confirmed SteamCMD upload success, enabling idempotent partial-publish recovery if one edition fails.
  5. Isolated `.github/workflows/workshop-spike.yml` (`environment: workshop-sandbox`, native `steamcmd_linux.tar.gz`, 40-char SHA-pinned Actions, zero inline Python heredocs) passes a `>= 2–3` consecutive-day empirical spike against a hidden (`visibility: 2`) test Workshop item proving zero auth token rot, Workshop metadata preservation, clean ETS2 `1.62+` `game.log.txt` loading (`0` `[unit]`/`[mods]` errors), and `SCS Workshop Uploader` (`421800`) GUI re-adoption after clearing `mod_items_data.sii`.

**Plans**: 6/6 plans complete
**Wave 1**
- [x] 13-01-PLAN.md — Implement zero-dependency Steam Guard 5-char TOTP (`publish/totp.py`) and strict 4-key update VDF, `<= 8,000`-byte plain-text changenote, and `--layout dir|zip` Workshop staging (`publish/vdf.py`)
- [x] 13-02-PLAN.md — Implement DAG-clean Core-vs-Extended anomaly gate (`publish/gate.py`) with seeded-source fallback exclusion, validator error/warning blocking, and `0`/`2`/`1` verdict mapping

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 13-03-PLAN.md — Implement dual-mode sanitized SteamCMD runner (`publish/steamcmd.py`) with post-bootstrap `+quit`-before-TOTP flow, isolated `0700` `HOME` `config_vdf`, `0600` shredded `+runscript`, secret scrubbing, and `Success.` + `publishedfileid` proof

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 13-04-PLAN.md — Decouple `EditionReleaseResult.candidate_state` (`publish/release.py`) and implement selective per-edition `finalize_published_ledger()` (`publish/ledger.py`) for idempotent partial-publish recovery

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 13-05-PLAN.md — Wire `publish/__init__.py` barrel, sanitized receipt step summary (`publish/workflow_summary.py`), 4 new `cli/publish_cmd.py` subcommands (`gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`), `format-summary --mode receipt-summary`, and `docs/CLI_REFERENCE.md` sync

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 13-06-PLAN.md — Author dormant 2-job secret-isolated `.github/workflows/workshop-spike.yml` (`workshop-sandbox`), local+spike runbook `docs/WORKSHOP_PUBLISHING.md`, and extend `tests/test_publish_workflow.py` contract guards

### Phase 14: Live Friday Phase B Auto-Publish Cutover & Fallback Hardening

**Goal**: Live Summer and Winter Steam Workshop editions publish hands-off every Friday `06:00 UTC` via an isolated 4-job Phase A→B workflow with per-edition validation, selective ledger commits, automatic fallback Release PR + alert issue on failure, safe `workflow_dispatch` controls, and job-scoped workflow security contract tests.
**Depends on**: Phase 13 (hard risk gate: requires multi-day hidden-item verification spike PASS)
**Requirements**: PUB-06, PUB-07
**Research**: **Needs pre-plan check** — confirm GitHub repository `master` branch protection rules for `finalize-release` direct `state/published.json` commits vs bot PR, and confirm live `workshop-summer`/`workshop-winter` GitHub Environments and live Summer/Winter Workshop IDs.
**Success Criteria** (what must be TRUE):
  1. Production Friday `06:00 UTC` `.github/workflows/phase-a-release.yml` runs a 4-job Phase A→B pipeline (`build-and-validate` [zero Steam secrets] → sequentially chained isolated `publish-workshop-summer` [`environment: workshop-summer`] → `publish-workshop-winter` [`environment: workshop-winter`] → `finalize-release` [zero Steam secrets]) with per-edition Offline SCS Validator re-verification and selective per-edition `state/published.json` commits.
  2. Any anomaly gate trip, SteamCMD authentication failure, or single-edition upload error leaves failed edition ledger state untouched and automatically opens or updates the persistent fallback Release PR plus a deduplicated `workshop-publish-alert` GitHub issue.
  3. Production workflow supports safe `workflow_dispatch` controls (`dry_run`, `target_edition`, `force_publish_override`), and the temporary spike cron is retired once live Workshop cutover is verified.
  4. Job-scoped contract tests in `tests/test_publish_workflow.py` enforce 40-char immutable SHA Action pins, zero inline YAML Python heredocs, zero `${{ }}` shell interpolation in `run:` steps, strict `schedule`/`workflow_dispatch` triggers, and zero Steam secret exposure in `build-and-validate` or `finalize-release`.

**Plans**: 5/5 plans complete
**Wave 1**
- [x] 14-01-PLAN.md — Separate overridable Core fetch/price anomalies from hard Validator/taint blockers (`publish/gate.py`) and add `cached_login` auth mode with native cache preservation (`publish/steamcmd.py`)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 14-02-PLAN.md — Add Phase A handoff mode to `finalize_published_ledger()` (`publish/ledger.py`) and cycle-free sanitized `alert-issue` / Phase B `pr-body` renderers (`publish/workflow_summary.py`)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 14-03-PLAN.md — Build AST-DAG-clean `publish/local_sync.py`, wire `publish/__init__.py` barrel + `cli/publish_cmd.py` (`local-sync` & Phase 14 flags), and add clean-room Windows launchers (`scripts/local_workshop_sync.{ps1,cmd}`, `.gitignore`)
- [x] 14-04-PLAN.md — Refactor `.github/workflows/phase-a-release.yml` into secret-isolated 4-job opt-in Phase A→B pipeline with fallback PR + deduplicated `workshop-publish-alert` issue and upgrade `tests/test_publish_workflow.py`

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 14-05-PLAN.md — Synchronize `docs/CLI_REFERENCE.md`, `docs/WORKSHOP_PUBLISHING.md`, and `docs/ARCHITECTURE.md`, align cross-cutting contract tests, and pass the full Phase 14 offline verification gate

### Phase 14.1: Address v2.0 tech debt: Phase 13-14 info review items, README/ARCHITECTURE sync & release hygiene (INSERTED)

**Goal:** Close all non-blocking v2.0 tech debt surfaced in `.planning/v2.0-MILESTONE-AUDIT.md` prior to `/gsd-complete-milestone v2.0`: fix all 9 open Phase 13–14 `info` code-review items (`13 IN-01..04`, `14 IN-01..05`), harden Windows `pwsh` subprocess tests, sync `README.md`/`docs/ARCHITECTURE.md`/`CONTRIBUTING.md`/`tests/test_docs_sync.py` to v2.0, and reconcile audit/release hygiene (`13-VERIFICATION.md`, `13/14-REVIEW-DISPOSITION.md`, `.gitignore`/`.planning/state.json`, `.planning/STATE.md`) with zero PyPI dependency changes.
**Requirements**: TBD (mapped to locked decisions `D-01`..`D-14` in `14.1-CONTEXT.md`; all 15 v2.0 requirements already satisfied)
**Depends on:** Phase 14
**Plans:** 5/5 plans complete
**Wave 1**
- [x] 14.1-01-PLAN.md — Extract internal `publish/_io.py`, wire single-read `gate.py`/`workflow_summary.py`, deduplicate `vdf.py`/`ledger.py`, clean changenote `*italic*`/signature & `totp.py` counter bound (`13 IN-01..04`, `14 IN-05` test rename)
- [x] 14.1-02-PLAN.md — Drop hardcoded module count in `docs/ARCHITECTURE.md` (`14 IN-05`), sync `README.md`/`docs/ARCHITECTURE.md`/`CONTRIBUTING.md` to v2.0, and enroll `docs/WORKSHOP_PUBLISHING.md` in `tests/test_docs_sync.py`

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 14.1-03-PLAN.md — Consolidate `publish/local_sync.py` onto `publish/_io.py` (`is_dir_junction`, `read_utf8_no_bom`, `write_bytes_atomic`), drop dead `gate_report.allow`, forward `gh` `cwd` (`14 IN-01/03`), and harden Windows `pwsh` tests with non-interactive temp-file stdio (`D-11`)
- [x] 14.1-04-PLAN.md — Wire `publish/steamcmd.py` onto `publish/_io.py`, enforce receipt schema + upfront validation, mode-aware `classify_auth_failure()`, remove dead `else:` (`13 IN-02/03`, `14 IN-02/04`), and bound `workshop-spike.yml` `curl` retries (`13 IN-04`)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 14.1-05-PLAN.md — Ignore/remove derived `.planning/state.json`, clean stale `.planning/STATE.md` metrics, reconcile `13-VERIFICATION.md` & `13/14-REVIEW-DISPOSITION.md` (`0` open), and pass the full Phase 14.1 offline gate

**Cross-cutting constraints:** <!-- gsd-generated -->
- D-14: Zero new PyPI dependencies are added; pyproject.toml and uv.lock remain strictly untouched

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
| 11. ETS2 Game-Patch Drift Detector & Baseline Refresh CLI | v2.0 | 5/5 | Complete    | 2026-12-13 |
| 12. Real-World Summer & Winter Coach (`bus`) Speed Limits Audit | v2.0 | 6/6 | Complete    | 2026-12-20 |
| 13. Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike | v2.0 | 6/6 | Complete    | 2026-12-20 |
| 14. Live Friday Phase B Auto-Publish Cutover & Fallback Hardening | v2.0 | 5/5 | Complete    | 2026-12-25 |
| 14.1. Address v2.0 tech debt: Phase 13-14 info review items, README/ARCHITECTURE sync & release hygiene | v2.0 | 5/5 | Complete    | 2026-12-25 |
