# Project Research Summary

**Project:** ETS2 Country Realism v2.0 (*Automated Workshop Publishing, Coach Realism & Patch Future-Proofing*)
**Domain:** Automated SteamCMD Workshop CI/CD (`AppID 227300`), European Statutory Coach (`bus`) Traffic-Law Realism, and Clean-Room ETS2 Game-Patch Drift Detection & Refresh Tooling
**Researched:** 2026-12-13
**Confidence:** HIGH

## Executive Summary

ETS2 Country Realism v2.0 evolves an already-validated clean-room Python 3.12 data pipeline (`v1.1`, `90.54%` coverage, zero-DDS totems, Offline SCS Workshop Validator, 225-territory global fuel/FX registry, and Phase A Release PR workflow) into a hands-off, patch-resilient Workshop release platform. Across all four research tracks, the central engineering conclusion is decisive: **add zero new PyPI runtime or dev dependencies for v2.0**. Every new capability — SteamCMD VDF generation, 5-character Steam Guard TOTP minting, sanitized subprocess execution, Core-vs-Extended anomaly gating, domain-semantic ETS2 baseline diffing, and atomic baseline refresh — belongs inside first-party, strictly typed Python 3.12 stdlib + Pydantic v2 modules under existing `publish/` and `baseline/` subpackages, preserving the 12-subpackage AST-enforced DAG, the 3-header `uv.lock` GPL-free gate, and the `240`-file `_ets2_realism_data` clean-room wheel contract.

For Phase B Workshop publishing (`PUB-V2-01` / `PUB-V2-02`), research rules out all third-party SteamCMD GitHub Actions (`buildalon/setup-steamcmd` suffered CVSS 8.7 `GHSA-c5qx-p38x-qf5w` token leakage to public logs; `m00nl1ght-dev/steam-workshop-deploy` leaked `.git/` via `GHSA-x6gv-2rvh-qmp6` and omitted `rsync --delete`) as well as Dockerized SteamCMD (Ubuntu 26.04 32-bit seccomp regressions documented in `game-ci/steam-deploy` PR #98). Instead, v2.0 should install Valve's official `steamcmd_linux.tar.gz` natively on `ubuntu-latest` (`lib32gcc-s1`), pass Offline-SCS-Validated artifacts between jobs via 40-char SHA-pinned `actions/download-artifact@v4`, confine credentials to dedicated GitHub Environments, emit strictly 4-key update VDFs (`appid`, `publishedfileid`, `contentfolder`, `changenote`) to preserve live Steam Community metadata, and serialize isolated per-edition publish jobs (`publish-workshop-summer` -> `publish-workshop-winter`) with per-edition selective ledger commits.

The highest operational risks in v2.0 are: (1) headless SteamCMD authentication durability on ephemeral `ubuntu-latest` runners (`config.vdf` token rot per `game-ci/steam-deploy#56` vs 30-second TOTP self-update timing races and parallel login replay collisions), (2) partial-publish `state/published.json` ledger skew or public-log secret leakage, (3) `CC BY-SA` OSM license contamination or inconsistent Tempo-100/seasonal policies during the 56-territory Coach (`bus`) audit, and (4) latent `v1.1` `1.62` hardcodings (notably `expected_leftside = slug == "uk"` in `validate/invariants.py`, which will break on a future Ireland DLC, and an overly narrow `--raw-cache-dir` guard in `baseline/extractor.py`). Sequencing offline `PATCH-V2` and `COACH-V2` ahead of a mandatory multi-day hidden-item SteamCMD verification spike (`PUB-V2-02`) before cutting over live Friday auto-publishing (`PUB-V2-01`) eliminates every high-severity risk before live Workshop subscribers are touched.

## Key Findings

### Recommended Stack

v2.0 adds **zero** packages to `pyproject.toml` or `uv.lock` and introduces no third-party SteamCMD Actions or Docker containers. See [STACK.md](STACK.md) for full version matrices and rejected alternatives.

**Core technologies:**
- **Valve SteamCMD Linux Native Tarball (`steamcmd_linux.tar.gz` + `lib32gcc-s1`):** Headless `+workshop_build_item` uploads to ETS2 `AppID 227300` in `$RUNNER_TEMP/steamcmd` — avoids `multiverse` EULA prompts, Ubuntu 26.04 Docker seccomp failures, and third-party Action supply-chain CVEs (`GHSA-c5qx-p38x-qf5w`, `GHSA-x6gv-2rvh-qmp6`).
- **Python 3.12 Stdlib + Existing Pydantic v2 (`>=2.14,<3`):** Implements strictly typed VDF serialization (`publish/vdf.py`), Steam's 5-char alphanumeric HMAC-SHA1 TOTP (`publish/totp.py`), memory-buffered log-scrubbing SteamCMD runner (`publish/steamcmd.py`), anomaly gate (`publish/gate.py`), and domain-semantic `BaselineDiffReport` / atomic refresh (`baseline/diff.py`, `baseline/refresh.py`) — replaces unmaintained `vdf`, incompatible `pyotp`, and unnecessary `deepdiff`.
- **Dual-Mode Headless Steam Auth (Post-Bootstrap Inline 30s TOTP primary; `config.vdf` secondary):** Reconciling [STACK.md](STACK.md) and [PITFALLS.md](PITFALLS.md): support both auth modes cleanly (~20 LOC for stdlib TOTP), **preferring post-bootstrap inline 30s TOTP** (`STEAM_SHARED_SECRET` + dedicated unrestricted `$5+` Steam publisher account owning `227300`, minted *after* `steamcmd +quit` self-update) to eliminate `config.vdf` token rot (`game-ci/steam-deploy#56`), while retaining `STEAM_CONFIG_VDF` support if the maintainer lacks an extracted `shared_secret` and proves multi-day durability in `PUB-V2-02`.
- **GitHub Environments + `actions/download-artifact@v4` (40-char SHA-pinned) + `gh` CLI:** Isolates Steam credentials exclusively inside `workshop-sandbox`, `workshop-summer`, and `workshop-winter` environments (`master`-protected), pairs with already-pinned `actions/upload-artifact@v4`, and reuses `gh pr` / `gh issue` / `gh release` for fallback Release PRs and deduplicated alert issues.

### Expected Features

v2.0 delivers three distinct pillars (`PUB-V2-01`/`PUB-V2-02`, `COACH-V2`, `PATCH-V2`) while strictly preserving existing `RealismSnapshot` (`schema_version=1`) and `state/published.json` wire compatibility. See [FEATURES.md](FEATURES.md) for the complete 36-country Vanilla + 20-territory ProMods statutory Coach table and 6-domain drift taxonomy.

**Must have (table stakes):**
- **Multi-day hidden-item SteamCMD verification spike (`PUB-V2-02`):** Mandatory empirical proof over `>= 2–3` consecutive calendar days on fresh `ubuntu-latest` runners validating durable auth, 4-key VDF metadata preservation (`appid 227300`, `publishedfileid`, `contentfolder`, `changenote`), clean ETS2 `1.62+` `game.log.txt` loading (`0` `[unit]`/`[mods]` errors), and `SCS Workshop Uploader` (`421800`) GUI re-adoption after clearing `mod_items_data.sii`.
- **Anomaly-gated Phase B Friday auto-publish (`PUB-V2-01`):** Mandatory Offline SCS Workshop Validator (`00001`–`00010` + `WARN 00001`/`00002`) pre-upload gate inside the publish job, Core-vs-Extended anomaly policy (`publish/gate.py`), isolated sequential `summer` -> `winter` publish jobs, post-upload selective ledger commit, sanitized logs, and automatic Fallback Release PR + alert issue on pause/failure.
- **Statutory Summer & Winter Coach (`bus`) speed-limit audit (`COACH-V2`):** Consistent M3 Class III belted touring-coach policy (Tempo-100 + EU Directive `2002/85/EC` 100 km/h limiter) across all **36 Vanilla+DLC countries** (14–15 concrete fixes vs ETS2 `1.62`, including `CZ 130->100`, `XK 120->100`, `RO 90/110/110->80/90/100`, `BE 75->70/100`, `DE/NL/FI` expressways, `DK/SE` motorways, plus `fi.json` urban motorway inversion fix) and **20 European ProMods territories** (plus `motorway.urban_limit` cleanup), with verified Winter drops (`FI` expressway `100->80`, `EE`/`LV` seasonal regimes, and verified **no drop** in `LT KET 131.3`) and synchronized `speed_audit_allowlist.json` clean-room rationales.
- **ETS2 patch drift detector & atomic baseline refresh (`PATCH-V2`):** Read-only `ets2-realism baseline diff` across all 6–7 ETS2 archive surfaces (`version.scs`, `def.scs` countries/speed limits/fuel boards, `locale.scs` locales/`tz_*`/`fp_*`, and `dlc_*.scs` seeded-prefix audit) with `BREAKING`/`ACTION_REQUIRED`/`INFO` severity, `--json`, `--fail-on-drift`, and atomic `ets2-realism baseline refresh` (`--dry-run`, `verify_baseline_bundle()`, site-packages mutation guard).

**Should have (competitive differentiators):**
- **Downstream readiness cross-check (`baseline diff --check-registry`) & `--verify-build`:** Turns ETS2 `1.63+` patch day into a 10-second deterministic checklist flagging unmapped new `gas_*` boards, new DLC countries, `baseline_game_version`, and wheel packaging drift — plus optional temp Summer/Winter compile + Offline SCS Validator smoke check after refresh.
- **Idempotent partial-publish ledger recovery:** If Summer succeeds and Winter hits a transient Steam CDN timeout, `state/published.json` advances only Summer while opening a fallback PR for Winter so re-runs never spam Summer subscribers.
- **Safe `workflow_dispatch` modes (`dry_run`, `target_edition`, `force_publish_override`):** Enables controlled testing and manual override after verified real-world fuel shocks (`>25%`).
- **Coach Tempo-100 & seasonal policy documentation + `maxspeed:coach` OSM advisory probe:** Cuts Workshop comment noise and improves monthly drift auditing without violating `CC BY-SA` taint walls.

**Defer (v2.x / v3.0+):**
- Post-upload Steam Web API `ISteamRemoteStorage/GetPublishedFileDetails` timestamp confirmation probe (`v2.x`).
- Non-European ProMods Coach (`bus`) statutory audit (`ME`/`MA`/`TGS`) (`v2.x`).
- Live Currency Exchange `economy_data.sii` addon, Spring/Autumn editions, and standalone Windows `.exe` GUI (`v3.0+`, explicitly out of scope).

### Architecture Approach

v2.0 slots cleanly into the existing 12-subpackage AST-enforced DAG with **zero new top-level subpackages** and **zero AST DAG wall relaxations** (`tests/test_cli_scaffold.py`). Pure baseline diff/refresh logic stays at the bottom of the DAG (`baseline/`), cross-layer compatibility probes (`totem_catalog`, `registry`) run at the top (`cli/baseline_cmd.py`), quarantined OSM auditing remains strictly behind `cli/audit_cmd.py`, and all workflow logic routes through unit-tested `ets2-realism publish ...` CLI subcommands (zero inline YAML Python heredocs, zero `${{ }}` in `run:`). See [ARCHITECTURE.md](ARCHITECTURE.md) for data-flow diagrams and module boundaries.

**Major components:**
1. **`src/ets2_realism/baseline/{diff.py,refresh.py}` + `cli/baseline_cmd.py`:** Pure `BaselineBundle` loader, 7-surface semantic diff engine (`BaselineDiffReport`), repo-root/site-packages-guarded atomic JSON writer, and top-of-DAG downstream impact probes (`totems.py` + `registry` + `paths.py` checks).
2. **`data/laws/countries/*.json` + `speed_audit_allowlist.json` + `audit/osm_speeds.py`:** Clean-room statutory Summer & Winter `bus` speed limits that flow untouched through existing `registry/snapshot.py`, `package/synthesize.py`, `merge/policy.py`, `validate/invariants.py`, and `publish/changelog.py` (zero pipeline rewrites required; `_ets2_realism_data` stays at `240` files automatically).
3. **`src/ets2_realism/publish/{gate.py,steamcmd.py,totp.py,vdf.py}` + modified `ledger.py` / `workflow_summary.py` / `cli/publish_cmd.py`:** Offline-testable Core-vs-Extended anomaly gate, SCS-validated `contentfolder` stager (`versions.sii` + `universal.zip` or `universal/` with VDF placed strictly *outside* `contentfolder`), memory-scrubbing SteamCMD subprocess runner, per-edition `SteamCmdPublishReceipt`, and selective ledger finalizer.
4. **`.github/workflows/workshop-spike.yml` (NEW) & `.github/workflows/phase-a-release.yml` (MOD):** Isolated hidden-item spike workflow first, followed by a 4-job Phase A->B production graph: `build-and-validate` (zero Steam secrets) -> `publish-workshop-summer` (`environment: workshop-summer`) -> `publish-workshop-winter` (`environment: workshop-winter`, chained sequentially after Summer with `if: always()`) -> `finalize-release` (zero Steam secrets; commits verified ledger updates or opens/updates fallback Release PR + rolling `workshop-publish-alert` issue).

### Critical Pitfalls

See [PITFALLS.md](PITFALLS.md) for all 12 cataloged pitfalls, ASVS L2 security controls, and recovery playbooks. Top 5 critical risks:

1. **Headless SteamCMD auth rot, TOTP self-update timing races, and parallel login collisions (`P1`):** Never compute TOTP before `steamcmd` self-updates (burns the 30s window) and never run concurrent `summer` + `winter` logins on the same Steam account (single-use TOTP replay / rate-limit lockouts). *Avoidance:* Run `steamcmd +quit` bootstrap first, wait across `<5s` 30-second boundaries, mint inline immediately before `+login`, serialize `publish-workshop-summer` -> `publish-workshop-winter`, use zero blind auth retries, and prove durability across `>= 2–3` days in `PUB-V2-02`.
2. **Public-log secret exfiltration & SteamCMD exit-code traps (`P5`):** Public repo logs cannot leak `STEAM_PASSWORD`, `STEAM_SHARED_SECRET`, TOTP codes, `config.vdf`, or raw `~/Steam/logs/*` (`GHSA-mj96-mh85-r574`). *Avoidance:* Never use `set -x` or dump `~/Steam/logs/*`; write `0600` temp `+runscript` in `$RUNNER_TEMP` deleted in `finally:`; scrub all captured stdout/stderr in Python before emitting allowlisted diagnostics; require BOTH `exit_code == 0` AND explicit `Success.` + `publishedfileid` confirmation; restrict triggers strictly to `schedule` + `workflow_dispatch` with protected GitHub Environments.
3. **Workshop layout mismatch, metadata overwrite, and partial-publish ledger skew (`P2`, `P3`, `P4`):** Placing `.vdf` inside `contentfolder`, passing `title`/`description`/`previewfile`/`visibility` or `publishedfileid "0"`, or committing `state/published.json` before both uploads succeed corrupts live Workshop items or causes silent drift. *Avoidance:* Enforce a strict 4-key VDF outside `contentfolder`, re-run `validate workshop` inside each publish job, verify `421800` re-adoption in `PUB-V2-02`, and update `state/published.json` strictly per edition from `SteamCmdPublishReceipt`s in `finalize-release`.
4. **Anomaly-gate miscalibration & `CC BY-SA` / `speed_limits.sii` regressions (`P6`, `P7`, `P8`, `P9`):** Gating on raw `len(alerts) > 0` permanently pauses Friday publishing due to benign Tier 3 / extended-FX warnings; meanwhile Coach (`bus`) edits can silently break `limit`/`max_limit` parity, `BG`/`RO`/`TR` `slow_road`/`uncommon` flags, UK/Crown Dependency `mph` units, `fi.json`'s existing `bus 100 > car 80` urban motorway inversion, or `ETS2R-INV-LICENSE-TAINT`. *Avoidance:* Scope blocking anomalies strictly to Core 36 countries/currencies + validator errors/warnings; author `bus` limits strictly from primary national statutes (`CC BY 4.0`); add cross-class (`bus <= car`, `winter <= summer`, `mph <= 75`) regression tests; sync `speed_audit_allowlist.json`.
5. **Clean-room IP leakage & hardcoded `1.62`/`uk` patch time bombs (`P10`, `P11`, `P12`):** `baseline/extractor.py` currently only blocks `--raw-cache-dir` inside `repo/data/` (not all of `repo_root`), `validate/invariants.py` hardcodes `expected_leftside = slug == "uk"` (guaranteed to fail on a future Ireland DLC), and `dlc_*.scs` auditing misses stripped-root HashFS v2 `def/sign/board/` or `def/country/*.sui` payloads. *Avoidance:* Block `--raw-cache-dir` anywhere inside `find_repo_root()` and block `baseline refresh` inside `_ets2_realism_data`; compare `leftside_traffic`/`imperial_units` against the extracted baseline; expand seeded-prefix probing across `dlc_*.scs`.

## Implications for Roadmap

Based on dependency analysis and risk-reduction sequencing across all four research files, v2.0 maps cleanly into **4 sequential phases** (matching the 4 milestone requirements `PATCH-V2`, `COACH-V2`, `PUB-V2-02`, `PUB-V2-01`):

### Phase 1: ETS2 Game-Patch Drift Detector & Baseline Refresh CLI (`PATCH-V2`)
**Rationale:** Zero external Steam credentials or CI secret changes required; fixes two latent `v1.1` safety hazards (`invariants.py` `uk`-only leftside hardcode and `extractor.py` narrow `--raw-cache-dir` guard) and establishes deterministic baseline inspection tooling before touching law data or ETS2 `1.63+` patches.
**Delivers:** `src/ets2_realism/baseline/diff.py`, `src/ets2_realism/baseline/refresh.py`, expanded `dlc_*.scs` seeded-prefix audit, hardened repo-root `--raw-cache-dir` & site-packages guards, `ets2-realism baseline diff` (with `--check-registry`, `--json`, `--fail-on-drift`) and atomic `ets2-realism baseline refresh` (`--dry-run`, `--verify-build`), baseline-driven `leftside_traffic`/`imperial_units` validation in `validate/invariants.py`, and `tests/test_baseline_diff_refresh.py` (including synthetic `1.63` + Ireland DLC + stripped-root HashFS v2 fixtures).
**Addresses:** All `PATCH-V2` table stakes and differentiators (`baseline diff`, 6–7 domain drift taxonomy, `--check-registry`, atomic `baseline refresh`, `--verify-build`).
**Avoids:** Pitfalls 10, 11, 12 (raw `.sii`/`.sui` leakage, Ireland DLC time bomb, wheel bundle drift, HashFS v2 stripped-root / DLC discovery misses) and Anti-Pattern 4 & 6 (DAG violations and site-packages mutation).

### Phase 2: Real-World Summer & Winter Coach (`bus`) Speed Limits Audit (`COACH-V2`)
**Rationale:** Purely offline/data + clean-room statutory research with zero CI credential dependencies; ensures that when Phase 4 begins hands-off Friday publishing, both live Workshop editions already ship Coaches DLC-ready Summer & Winter `bus` speed limits.
**Delivers:** Locked `COACH-POLICY` (M3 Class III belted touring coach + EU `2002/85/EC` 100 km/h limiter + explicit `GB`/`RO`/`EE`/`DE` decisions), clean-room statutory Summer & Winter `bus` updates across all 36 Vanilla+DLC + 20 European ProMods territories in `data/laws/countries/*.json`, fix for `fi.json` urban motorway inversion and ProMods `motorway.urban_limit` consistency, synchronized `data/laws/speed_audit_allowlist.json` (`vehicle_class: "bus"`), read-only `maxspeed:coach` support in quarantined `audit/osm_speeds.py`, updated `package/metadata.py` / `publish/changelog.py` copy, and `tests/test_coach_speed_limits.py` (enforcing `bus <= car`, `winter <= summer`, `mph` range bounds, `slow_road`/`uncommon` preservation, and zero license taint).
**Addresses:** All `COACH-V2` table stakes and differentiators (36 Vanilla + 20 ProMods EU audit, verified seasonal drops `FI`/`EE`/`LV` & non-drop `LT`, Tempo-100 documentation, OSM allowlist parity).
**Avoids:** Pitfalls 7, 8, 9 (inconsistent bus vs coach policy, `fi.json` inversion, `limit`/`max_limit`/`uncommon`/UK `mph` regressions, `CC BY-SA` license taint, monthly OSM audit spam).

### Phase 3: Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike (`PUB-V2-02`)
**Rationale:** Hard risk gate required before live Workshop IDs (`PUB-V2-01`) are ever wired into CI. Builds and unit-tests 100% of the zero-dependency Python publishing primitives offline first, then proves real-world SteamCMD auth durability, ETS2 `1.62+` runtime loading, and SCS Workshop Uploader (`421800`) re-adoption against an isolated hidden (`visibility: 2`) test item over `>= 2–3` consecutive days without touching `.github/workflows/phase-a-release.yml`.
**Delivers:** `src/ets2_realism/publish/{vdf.py,totp.py,steamcmd.py,gate.py}`, selective per-edition `publish/ledger.py`, Phase B `publish/workflow_summary.py` formatters, `cli/publish_cmd.py` subcommands (`gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`), `.github/workflows/workshop-spike.yml` (`environment: workshop-sandbox`, native `steamcmd_linux.tar.gz`, 40-char SHA pins, zero inline Python), `tests/test_publish_gate.py`, `tests/test_publish_steamcmd.py`, and recorded multi-day empirical spike evidence (`game.log.txt` clean mount + `421800` re-adoption + metadata preservation).
**Uses:** Native `steamcmd_linux.tar.gz` + `lib32gcc-s1`, stdlib 5-char TOTP + `config.vdf` support, GitHub Environments, `actions/download-artifact@v4`.
**Avoids:** Pitfalls 1, 2, 3, 5 (token rot, TOTP timing races, Workshop layout/re-adoption breakage, VDF metadata overwrite, public-log secret leakage, third-party Action CVEs).

### Phase 4: Live Friday Phase B Auto-Publish Cutover & Fallback Hardening (`PUB-V2-01`)
**Rationale:** Strictly gated on Phase 3's empirical multi-day spike passing; wires the already-proven CLI primitives into production Friday `06:00 UTC` automation with full blast-radius containment and automatic fallback recovery.
**Delivers:** Upgraded 4-job `.github/workflows/phase-a-release.yml` (`build-and-validate` [zero Steam secrets] -> sequential isolated `publish-workshop-summer` [`environment: workshop-summer`] -> `publish-workshop-winter` [`environment: workshop-winter`] -> `finalize-release` [zero Steam secrets, selective ledger commit, persistent `release/phase-a-weekly` fallback PR + rolling `workshop-publish-alert` issue]), safe `workflow_dispatch` controls (`dry_run`, `target_edition`, `force_publish_override`), upgraded job-scoped secret-isolation tests in `tests/test_publish_workflow.py`, live Workshop cutover verification, and retirement of temporary spike cron.
**Addresses:** All `PUB-V2-01` table stakes and differentiators (hands-off Friday publishing, Core-vs-Extended anomaly gating, partial-publish ledger recovery, fallback PR + alert issue).
**Avoids:** Pitfalls 1, 4, 5, 6 (concurrent same-account login collisions, partial-publish ledger skew, staging cross-contamination, false Tier 3 pauses vs silent bad publishes, workflow trigger/secret exposure).

### Phase Ordering Rationale

- **Dependencies:** `PUB-V2-01` strictly depends on `PUB-V2-02` empirical proof; `PATCH-V2` and `COACH-V2` are 100% independent of Steam credentials and immediately verifiable via offline `pytest` + Offline SCS Validator.
- **Architectural grouping:** Putting `PATCH-V2` (bottom-of-DAG `baseline/` + `invariants.py`) and `COACH-V2` (clean-room `data/laws/` + quarantined `audit/`) first keeps the codebase green and ensures the first automated Phase B Friday publish ships v2.0 Coach realism. Splitting `PUB-V2-02` (Python primitives + isolated `workshop-spike.yml`) from `PUB-V2-01` (`phase-a-release.yml` cutover) keeps production CI untouched until SteamCMD auth, `universal.zip` vs `universal/` layout, and `421800` re-adoption are empirically verified.
- **Pitfall mitigation:** Each phase directly owns and closes its mapped pitfalls (`P10–P12` -> Phase 1; `P7–P9` -> Phase 2; `P1–P3, P5` -> Phase 3; `P1, P4–P6` -> Phase 4).

### Research Flags

Phases likely needing targeted verification/research during planning:
- **Phase 2 (`COACH-V2`):** Needs explicit policy lock on 4 edge-case countries (`GB` `60` >12m vs `70` <=12m mph; `RO` `100` EU limiter vs `110` literal statute; `DE` `100` vs `80` expressway; `EE` `90` base vs `100->90` summer/winter 2+2 corridors) and primary-statute verification for 4 `MEDIUM`-confidence Balkan/Eastern clauses (`AL` Art. 140, `ME` ZOBS Art. 37 A1 motorway, `MK` heavy >3.5t vs light bus, `MD` RCR Art. 47).
- **Phase 3 (`PUB-V2-02`):** Requires empirical live testing (cannot be resolved purely by docs): confirming the maintainer's Steam publisher account setup (dedicated unrestricted `$5+` account + TOTP `STEAM_SHARED_SECRET` vs `STEAM_CONFIG_VDF`), proving `universal.zip` vs `universal/` mounting in ETS2 `1.62+` `game.log.txt`, confirming `SCS Workshop Uploader` (`421800`) re-adoption after clearing `mod_items_data.sii`, and confirming exact SteamCMD stdout success/error signatures on `ubuntu-latest`.
- **Phase 4 (`PUB-V2-01`):** Needs confirmation of `master` branch protection rules in the GitHub repository (whether `finalize-release` can fast-forward commit `state/published.json` directly via `GITHUB_TOKEN` or must open an auto-merged bot PR) and pinning the exact 40-char commit SHA for `actions/download-artifact@v4`.

Phases with well-documented, established patterns (skip deep external research):
- **Phase 1 (`PATCH-V2`):** Pure internal Python architecture grounded directly in existing `baseline/models.py`, `baseline/extractor.py`, `vfs/`, `normalize/totem_catalog.py`, `validate/invariants.py`, and `tests/test_wheel_packaging.py` — no external APIs or uncertain semantics.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | **HIGH** | Zero new PyPI dependencies; native `steamcmd_linux.tar.gz`, `GHSA-c5qx-p38x-qf5w` / `GHSA-x6gv-2rvh-qmp6`, `game-ci/steam-deploy` PR #98, Steamworks VDF spec, and `actions/download-artifact@v4` all verified against primary sources and codebase tests. |
| Features | **HIGH** | All 36 Vanilla + 20 ProMods EU countries verified against local `data/baselines/ets2_1.62_def/`, SCS Modding Wiki, and national statutes; minor `MEDIUM` caveats on 4 non-EU statutory clauses (`AL`, `ME`, `MK`, `MD`) and live `ubuntu-latest` SteamCMD TOTP/token behavior until `PUB-V2-02` runs. |
| Architecture | **HIGH** | Grounded in direct inspection of every `src/ets2_realism/` subpackage, `tests/test_cli_scaffold.py` AST DAG walls, `tests/test_publish_workflow.py`, and `tests/test_wheel_packaging.py`. |
| Pitfalls | **HIGH** | Grounded in direct codebase forensics (uncovering live `fi.json` and `invariants.py` bugs), SCS Modding Wiki error codes, Valve Steamworks docs, and real CI security advisories (`GHSA-mj96-mh85-r574`, `game-ci/steam-deploy#56`). |

**Overall confidence:** **HIGH**

### Gaps to Address

- **Steam Publisher Account & Auth Mode Selection:** Confirm during Phase 3 planning whether the maintainer will provision a dedicated unrestricted (`$5+`) Steam account with an extracted `STEAM_SHARED_SECRET` (recommended zero-rot TOTP path) or test `STEAM_CONFIG_VDF` endurance across `>= 3` days in `PUB-V2-02`.
- **`universal.zip` vs `universal/` Workshop Payload Layout:** Both pass `validate_workshop_package()`; verify in `PUB-V2-02` that `universal.zip` (built from `workshop=True` `universal/`, 2 files vs 579) mounts cleanly in ETS2 `1.62+` AND re-adopts cleanly in `SCS Workshop Uploader` (`421800`), keeping `--layout dir` as an instant fallback.
- **4 Coach Policy Decisions & 4 `MEDIUM`-Confidence Statutes:** Lock `GB` (`60` vs `70 mph`), `RO` (`100` vs `110`), `DE` expressway (`100` vs `80`), and `EE` seasonal (`100->90` vs `90` year-round), and verify primary statute text for `AL`, `ME`, `MK`, and `MD` during Phase 2 planning.
- **Repository Branch Protection & `download-artifact@v4` SHA Pin:** Confirm `master` branch-protection behavior for `finalize-release` ledger commits and resolve the exact 40-char commit SHA of `actions/download-artifact@v4` during Phase 3/4 planning.
- **ETS2 `1.63+` Baseline Directory Versioning Convention:** Decide in Phase 1 whether `baseline refresh` updates `data/baselines/ets2_1.62_def/` in place for `1.62.x` while emitting an explicit 5-file migration checklist (`paths.py`, `pyproject.toml`, `ets2_countries.json`, `validate/_contents.py`, `test_wheel_packaging.py`) on `major.minor` bumps, or introduces a version-agnostic canonical directory alias.

## Sources

### Primary (HIGH confidence)
- **Codebase Forensics (2026-12-13):** `pyproject.toml`, `.github/workflows/{ci,phase-a-release,osm-speed-audit}.yml`, `src/ets2_realism/{paths.py,baseline/,publish/,package/,validate/,merge/,registry/,audit/,cli/}`, `data/baselines/ets2_1.62_def/`, `data/laws/countries/{de,fi,gb}.json`, `data/laws/speed_audit_allowlist.json`, `tests/{test_cli_scaffold,test_publish_workflow,test_registry_contracts,test_wheel_packaging}.py`.
- **Official SCS Modding Wiki (local mirror `.agents/skills/scs-modding-wiki`):** `workshop_mod_structure.md`, `versions.sii.md`, `difference_between_workshop_mod_and_the_standard_mod.md`, `validation_errors_and_solutions_for_them.md`, `faq.md`.
- **Valve Steamworks & SteamCMD Documentation:** https://partner.steamgames.com/doc/features/workshop/implementation (`workshop_build_item` 4-key update omission semantics, AppID `227300`), https://developer.valvesoftware.com/wiki/SteamCMD, `ValveSoftware/steam-for-linux#6976`.
- **GitHub Security Advisories & Actions Docs:** `GHSA-c5qx-p38x-qf5w` / `GHSA-mj96-mh85-r574` (CVSS 8.7 `config.vdf` log leak), `GHSA-x6gv-2rvh-qmp6` (`.git/` Workshop leak), `game-ci/steam-deploy` PR #98 (Ubuntu 26.04 Docker seccomp failure) & `#56` (`config.vdf` token rot), `actions/download-artifact@v4`.
- **Primary EU & National Road Traffic Statutes (Clean-Room `CC BY 4.0`):** EU Directive `92/6/EEC` & `2002/85/EC`, EC *Going Abroad*, DE `StVO §18`, AT `StVO §58`, BE `KB 1 Dec 1975 Art. 11.2`, CZ `Act 361/2000 §18(3)/(5)`, DK `Tempo 100-busser Bekendtgørelse`, FI `Tieliikennelaki 729/2018`, FR `Code de la route R413-10`, GB `RTRA 1984 Sch. 6` / `Highway Code Rule 124`, IE `S.I. 546/2008`, LT `KET Art. 131.3`, NL `RVV 1990 Art. 22`, PL `PoRD Art. 20 ust. 4`, RO `OUG 195/2002 Art. 50(1)(b)`, SE `Trafikförordningen 4 kap. 20 §`, CH `VRV Art. 5`, IS `Umferðarlög 77/2019`, XK `Law 05/L-088`, UA `ПДР 12.6(г)`, BY `ПДД 89.2`, RU `ПДД 10.3`.

### Secondary (MEDIUM confidence)
- **Non-EU / Seasonal Coach Edge Clauses (verify primary text in Phase 2):** `AL` (*Kodi Rrugor Art. 140*), `EE` (*Liiklusseadus §15* + *Transpordiamet* 2+2 seasonal corridors), `LV` (*CSN Cabinet Reg. 279 §§101–102*), `ME` (*ZOBS CG Art. 37* A1 motorway), `MK` (heavy `>3.5t` vs light bus motorway cap), `CY` (`gov.cy` motorway coach rule), `MD` (*RCR HG 357/2009 Art. 47*), `AD` (*Codi de la circulació*).
- **Headless SteamCMD Runner Behavior:** Community reports (`game-ci/steam-deploy#56`, `duty_guvnor@743bf12`) on rotating Azure IP `config.vdf` expiration — to be empirically validated on `ubuntu-latest` in `PUB-V2-02`.

### Tertiary (LOW confidence)
- None — all architectural, security, and stack claims are backed by primary documentation, codebase inspection, or verified security advisories.

---
*Research completed: 2026-12-13*
*Ready for roadmap: yes*
