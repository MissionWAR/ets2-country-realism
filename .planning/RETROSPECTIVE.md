# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v2.1 — Local ProMods Sync, Global 225-Country Coach Realism & Python 3.14 Branch Coverage

**Shipped:** 2026-12-30
**Phases:** 4 (Phases 15–18) | **Plans:** 21 | **Tasks:** 45

### What Was Built
- **Phase 15 (Global 225/225 Coach `bus` Speed-Limit Audit):** Audited all `170` remaining non-European registry territories (`22` ProMods ME/MA/TGS/EU-fringe + `148` Global Rest = `225/225` total) from clean-room primary statutes with regional national ceilings (`KZ/IR/PK 110`, `US 70 mph`, `IN MoRTH`, French DOM parity, `AU ADR 65/00`, EAC/SADC regimes), aligned 3-class `motorway.urban_limit` parity on `20` motorway-bearing ProMods non-EU territories (`GL`/`PS` preserved at `50`), locked `225/225` 3-dict regression pins in `tests/test_coach_speed_limits.py` + `130`-entry `speed_audit_allowlist.json` (`0` unacknowledged `bus` alerts, `0` taint violations), and synced ProMods/Combo `description.txt`, `docs/USER_GUIDE.md` §7, and `README.md` with Core untouched.
- **Phase 16 (Post-Upload Steam Web API Smoke Probe `PUB-V2X-01`):** Built pure stdlib + Pydantic leaf `src/ets2_realism/publish/smoke_probe.py` (`urllib.request` + `ssl`, `_NoRedirectHandler`, `<= 256 KiB` bounded reads, zero `STEAM_WEB_API_KEY`, preserving `publish/ -/-> {httpx, fetch}`), wired pre-TOTP baseline capture and post-shred bounded polling into `publish/steamcmd.py` and `publish/local_sync.py` with backward-compatible `SteamCmdPublishReceipt.smoke_probe` (`schema_version: 1`), added standalone `ets2-realism publish smoke-probe` CLI + tri-state `--smoke-probe`/`--no-smoke-probe`/`--strict-smoke-probe` flags, sanitized telemetry in `workflow_summary.py`, and forwarded warn-only `--smoke-probe` in `phase-a-release.yml` & `workshop-spike.yml`.
- **Phase 17 (4-Edition Local ProMods Workshop Auto-Sync):** Added profile-aware `prepare_steamcmd_upload(..., profile="promods")` + `--profile` CLI, isolated ProMods sync state in gitignored `state/promods_published.local.json` (`LocalProModsLedger` v1) strictly outside frozen 4-file `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`, built AST-pure `publish/promods_sync.py` with CLI-injected `ProModsBuildCallback` preserving `publish/ -/-> merge/`, 3-tier fail-closed `SHA256SUMS.txt` snapshot resolution, surgical weekly `SiiDocument` `manifest.sii` restamping, leak-free `<= 8,000`-byte ProMods changenotes, sequential 4-edition `publish local-sync` with Core-vs-ProMods isolation, and PS 5.1 `scripts/local_workshop_sync.ps1` with 8-key `$forbiddenKeys` & synced `docs/WORKSHOP_PUBLISHING.md`/`docs/CLI_REFERENCE.md`.
- **Phase 18 (Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish):** Upgraded all 4 GitHub Actions workflows uniformly to Python `3.14` with `COVERAGE_CORE=sysmon`, `[tool.coverage.run] branch = true` (omitting hardcoded `core`), `--cov-branch --cov-fail-under=85` (`89.91%` empirical combined line+branch coverage across `1,205` offline tests, `0` `CoverageWarning`), added parallel lightweight un-instrumented `compat-py312` job (`requires-python = ">=3.12"`, `ruff`/`basedpyright` `py312` locked), closed all 3 minor v2.0 advisories (`path.is_junction()`, ReDoS-safe glob-preserving `_MD_ITALIC_ASTERISK_RE`, bounded SteamCMD `curl` retries) + Phase 17 review edge cases, bumped `2.1.0` atomically across `pyproject.toml`/`__init__.py`/`uv.lock` (self-version-only), synced all 6 `USER_DOCS`, and verified standalone `2.1.0` wheels on both Python `3.14.6` and `3.12.13`.

### What Worked
- **AST DAG preservation via CLI dependency injection (`ProModsBuildCallback`) and stdlib leaves (`publish/smoke_probe.py`):** Enabled complex cross-layer capabilities (ProMods rebuilding from `local-sync`, unauthenticated Steam Web API probing) with `0` new third-party dependencies and `0` AST isolation wall relaxations.
- **Unit-tests-first branch-gap closure on Python `3.14` `sysmon`:** Measuring empirical branch coverage first (`89.28%` baseline) and closing `73` missing branches purely via `6` offline unit tests pushed combined line+branch coverage to `89.91%` (`+4.91pp` above the `85%` CI floor) with zero `# pragma: no cover` crutches and zero `src/` edits.
- **Immediate post-phase security + deep code review + UAT + Nyquist discipline:** Every phase closed `100%` of ASVS L2 threats (`56/56`) and code-review findings (`28/28`) cleanly before moving on, yielding a clean `verified_closeout` (`4/4` phases passed, `16/16` requirements, `4/4` E2E flows, `4/4` Nyquist compliant) with zero inserted debt-closure phase needed.
- **Windows PowerShell 5.1 batched non-interactive test harness (`_run_pwsh_redirected()`):** Running multi-subcase scriptblocks via redirected temp files kept PS 5.1 launcher tests deterministic, fast, and flake-free.

### What Was Inefficient
- **Cross-phase file-digest staleness & deferred Nyquist refresh prior to initial audit:** Editing shared modules (`publish/`, `cli/`, `docs/`) across Phases 16–18 invalidated earlier phase verification digests (`#4682`), and Phase 15/17 Nyquist validation docs plus Phase 17's 3 end-of-phase human checks were finalized only during audit remediation rather than immediately after Phase 17.
- **Long Phase 18 branch-coverage iteration (`94 min` on `18-04`):** Iterating full-suite branch coverage runs on Windows took noticeable wall time before isolating targeted module runs.

### Patterns Established
- **Top-of-DAG CLI DI adapter (`_build_promods_for_local_sync`):** Keeps `publish/` strictly decoupled from `merge/` while enforcing validated frozen outputs (`ProModsBuildOutput(validation_ok=True)`).
- **Private gitignored local ledgers (`state/promods_published.local.json`) paired with frozen Git allowlists (`LOCAL_SYNC_ALLOWLISTED_GIT_FILES`):** Guarantees private local machine state and ProMods pack inventories can never leak into tracked public Git history.
- **Dual-Python CI split (`quality` on Python `3.14` `sysmon` `--cov-branch` + un-instrumented `compat-py312`):** Unlocks native PEP 669 branch coverage without sacrificing minimum-supported Python `3.12` compatibility or emitting `no-sysmon` warnings.
- **Dynamic `tomllib` version assertions + `USER_DOCS` legacy-version bans:** Eliminates hardcoded version drift across test suites and docs on future releases.

### Key Lessons
1. Complete end-of-phase human UAT items and Nyquist validation reconciliation before advancing to the next phase so milestone audits pass on the very first run.
2. When targeting branch coverage gaps under `sysmon`, run targeted module tests during the red/green loop and reserve the full `1,205`-test `--cov-branch` sweep for final verification.
3. Keep `pyproject.toml` free of hardcoded `core = "sysmon"` when supporting Python `3.12` alongside `3.14` — inject `COVERAGE_CORE=sysmon` in CI / dev commands so `3.12` stays warning-free.

### Cost Observations
- Execution cadence averaged `~21 min/plan` across 21 plans (`~7.3h` across Phases 15–18, including 170-territory statutory research and full-suite Python 3.14 branch-coverage closure).
- Zero third-party dependency additions maintained across both `v2.0` and `v2.1` (`uv.lock` self-version bump `1.1.0 -> 2.1.0` only).

---

## Milestone: v2.0 — Automated Workshop Publishing, Coach Realism & Patch Future-Proofing

**Shipped:** 2026-12-26
**Phases:** 5 (Phases 11–14.1) | **Plans:** 27 | **Tasks:** 61

### What Was Built
- **Phase 11 (ETS2 Patch Drift Detector & Atomic Baseline Refresh):** Pure bottom-of-DAG `baseline/{extractor,diff,refresh}.py` + `ets2-realism baseline diff` (`--check-registry`, `--json`, `--fail-on-drift` exit `2`) and guarded sibling-staged atomic `baseline refresh` (`--dry-run`, `--verify-build`, blocking site-packages and `repo_root` raw-cache writes), stripped-root HashFS v2 `dlc_*.scs` probing, baseline-driven `leftside_traffic`/`imperial_units` validation, and synthetic ETS2 `1.63` + Ireland DLC regression tests.
- **Phase 12 (Summer & Winter Coach `bus` Speed Limits Audit):** Statutory M3 Class III belted touring-coach Summer & Winter speed limits audited across all `36` Vanilla+DLC countries (EU `2002/85/EC` 100 km/h limiter, Tempo-100, `FI`/`EE`/`LV` winter drops, `LT KET 131.3` non-drop, `fi.json` urban motorway inversion fix) and `20` European ProMods territories with 3-class `motorway.urban_limit` parity, protected by `tests/test_coach_speed_limits.py`, `speed_audit_allowlist.json` (`33` clean-room `bus` rationales), quarantined `maxspeed:coach` OSM probing, and synced Workshop/user policy docs.
- **Phase 13 (Phase B Publishing Primitives & Sandbox Spike Workflow):** Zero-dependency `publish/{totp,vdf,gate,steamcmd,ledger}.py` (`uv.lock` untouched), strict 4-key Steamworks update VDFs outside `contentfolder`, dual-mode headless auth (`totp`/`config_vdf`) with `0600` shredded `+runscript` and 5-part receipt proof, Core-vs-Extended anomaly gate, selective per-edition ledger finalizer, 4 new `publish` CLI subcommands, dormant `.github/workflows/workshop-spike.yml` (`workshop-sandbox`), and local-first `docs/WORKSHOP_PUBLISHING.md`.
- **Phase 14 (Opt-In 4-Job Cloud Phase B Pipeline & Zero-Cloud-Secret Local Sync):** Refactored `.github/workflows/phase-a-release.yml` into a secret-isolated 4-job opt-in Friday `06:00 UTC` Phase A→B pipeline (`vars.ENABLE_CLOUD_PHASE_B`) with Core-vs-Validator override separation, persistent fallback Release PR + deduplicated `workshop-publish-alert` issue, job-scoped workflow security contract tests, password-free native `cached_login` + 1-command `ets2-realism publish local-sync`, and Windows Task Scheduler launchers (`scripts/local_workshop_sync.{ps1,cmd}`).
- **Phase 14.1 (v2.0 Tech Debt Closure & Release Hygiene):** Extracted stdlib-only internal leaf `publish/_io.py`, closed all 9 open Phase 13–14 `info` code-review findings (`0` open across 26 findings) plus `WR-01` float-coerced 64-bit TOTP counter guard, added mode-aware `classify_auth_failure()` and bounded `workshop-spike.yml` `curl` retries, stabilized Windows `pwsh` launcher tests via non-interactive temp-file redirection, synchronized `README.md`/`docs/ARCHITECTURE.md`/`CONTRIBUTING.md` + enrolled `docs/WORKSHOP_PUBLISHING.md` in `tests/test_docs_sync.py`, gitignored derived `.planning/state.json`, and reconciled `13-VERIFICATION.md` (`D-12`).

### What Worked
- **Local-first security pragmatism (`D-12` / `cached_login`):** Pivoting to zero-cloud-secret local Friday uploads (`ets2-realism publish local-sync` + Task Scheduler) while keeping the full 4-job cloud Phase B pipeline opt-in behind `vars.ENABLE_CLOUD_PHASE_B` eliminated account-security risk on the maintainer's primary Steam account (`76561198446171414`) without sacrificing automation or code quality.
- **Inserted tech-debt closure phase (`Phase 14.1`) before milestone completion:** Addressing all 9 Phase 13–14 `info` review items, Windows `pwsh` test pipe-EOF flakes, and stale v1.1 docs in a focused 5-plan phase brought the final v2.0 audit to a crisp `passed` (`1,053` offline tests, `91.56%` coverage, `0` flakes).
- **Zero-dependency discipline (`0`-byte `pyproject.toml`/`uv.lock` delta):** Building HMAC-SHA1 Steam Guard TOTP, KeyValues VDF parsing/generation, and SteamCMD orchestration purely on Python stdlib + existing Pydantic v2 kept supply-chain exposure flat across 5 phases.
- **Consistent immediate Nyquist validation & ASVS L2 threat verification:** Running validation and security verification at the end of every phase prevented any late-stage audit surprises (`5/5` Nyquist compliant, `5/5` ASVS L2 `0` open).

### What Was Inefficient
- **Windows `pwsh` subprocess pipe-EOF hangs in tests:** Running `pwsh.exe` with `subprocess.run(..., capture_output=True)` occasionally stalled waiting on inherited stdout/stderr handles; fixed systematically in Phase 14.1 (`_run_pwsh_redirected()` using non-interactive `-NoLogo -NonInteractive` + temp-file redirection).
- **Hardcoded module counts in `docs/ARCHITECTURE.md`:** Numeric module counts drifted immediately after adding `publish/_io.py` and Phase 11–14 modules; replaced with a structural inventory (`12 subpackages + paths.py`) so future refactors don't cause brittle doc churn.
- **Duplicate low-level I/O helpers across `publish/` modules:** Atomic writes, Windows junction detection, and UTF-8 no-BOM JSON reading were initially duplicated across 5 `publish/` modules before being consolidated into internal leaf `publish/_io.py` in Phase 14.1.

### Patterns Established
- **Stdlib-only internal leaf modules (`publish/_io.py`, `paths.py`):** Shared low-level helpers with zero internal imports keep the AST DAG acyclic while avoiding monkeypatch friction (`ledger.os.replace` compatibility).
- **Core-vs-Validator anomaly gate partition (`allow_core_anomalies`):** Operators can explicitly override upstream fuel/FX fetch outages (`force_publish_override`) while Offline SCS Workshop Validator errors/warnings and `ETS2R-INV-LICENSE-TAINT` remain unconditionally non-bypassable.
- **Job-scoped GitHub Actions contract tests (`_extract_job_block()`):** Asserts per-job secret isolation, 40-char SHA Action pinning, zero inline YAML Python heredocs, and zero `${{ }}` shell interpolation across multi-job workflows.
- **Non-interactive redirected `pwsh` test helper (`_run_pwsh_redirected()`):** Eliminates Windows PowerShell pipe-inheritance hangs in `pytest`.

### Key Lessons
1. Extract shared low-level I/O primitives (atomic replace, BOM-checked UTF-8 reads, junction guards) into a stdlib-only `_io.py` leaf early whenever 2+ sibling modules need them.
2. Never put brittle hardcoded file/module counts into architecture docs; prefer structural inventories backed by automated doc-sync tests (`tests/test_docs_sync.py`).
3. On Windows, always test PowerShell launchers with `-NoLogo -NonInteractive` and file-backed stdout/stderr redirection rather than `capture_output=True` pipes.

### Cost Observations
- Execution cadence averaged `~15 min/plan` across 27 plans (`~6.8h` total across Phases 11–14.1), down from `~21 min/plan` in v1.1 (`28%` faster) and `~29 min/plan` in v1.0 (`48%` faster).
- Strict RED→GREEN TDD + shared `sysmon` coverage kept test runtime fast while raising total coverage from `90.54%` to `91.56%` across `1,053` offline tests.

---

## Milestone: v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening

**Shipped:** 2026-12-07
**Phases:** 5 (Phases 6–10) | **Plans:** 27 | **Quick Fixes:** 1 (`261207-sv9`)

### What Was Built
- **Phase 6 (VFS/SII Performance & Formatters):** Shared 64 KiB `read_stream_bounded()` across all 6 bounded read sites, `VfsStack` prefix/lazy indexing, `ZipArchive` duplicate diagnostics mapped to SCS `"00003"`, batched `SiiDocument.apply_edits()` (`<= 2` lex scans/file), single-pass SII hygiene diagnostics, and consolidated `sii/format.py`.
- **Phase 7 (Standalone Wheel & Cross-Platform Discovery):** Offline-buildable Hatchling wheel (`1.1.0`) bundling 240 clean-room data/asset files in non-shadowing sibling `_ets2_realism_data`, stdlib-only leaf `paths.py` with Windows/Linux/macOS Steam & ETS2 auto-discovery (zero `D:\` defaults), dynamic `default_anchor_year()` + `--anchor-year` CLI support, and external-CWD isolated wheel smoke suite.
- **Phase 8 + `261207-sv9` (Live-Feed Reliability, Concurrency & Canaries):** Fixed all 6 PR `#1` broken feeds (`nl_cbs_80416ned`, `no_ssb_09654`, open `CC BY 4.0` `fuel_prices_eu` D2 `.csv.gz`, BFS DAM `ch_bfs_lik`, `sa_aramco`, `ar_energia`) plus `fionnhughes_ec_wob` long/wide CSV fallback; added dual-regime FX `excluded_providers` (`SYP`/`KPW`) + `IRR`/`VES` bands; retired 5 defunct Tier 2 portals and cleanly demoted 4 Azure-blocked feeds after live `ubuntu-latest` triage; decomposed `fetch/pipeline.py` into 6 stages with `_HostLimitedTransport(max_per_host=2)` & `--max-workers` (`< 90s` SLA); and added 30 opt-in `@pytest.mark.live_network` canaries.
- **Phase 9 (Modular Architecture, Fast Fixtures & Coverage):** Split `validate/workshop.py` into `_manifest.py`/`_contents.py`/`workshop.py` (3× fewer SII scans), decomposed `merge/compose.py` into 5 typed stages, replaced monolithic `cli.py` with 12-module `src/ets2_realism/cli/` (`cli/audit_cmd.py` sole `audit/` importer), modernized AST DAG walls + 3-header `uv.lock` GPL-free gate, and added SHA-256 guarded session fixtures + Python 3.12 `sysmon` coverage (`90.54%`).
- **Phase 10 (CI Supply-Chain Hardening & Docs):** Replaced all 6 inline YAML Python heredocs (`-253` lines) with quarantined `publish format-summary` and `audit format-summary` CLI subcommands, pinned 100% of third-party GitHub Actions to 40-char immutable SHAs across all 3 workflows, enforced CI `--cov-fail-under=85` + external-CWD wheel smoke gate, and synchronized all 5 docs + `"ETS2R"` config.

### What Worked
- **Empirical pre-milestone verification (`v1.1-SUMMARY.md`):** Benchmarking Windows `read(MAX+1)` churn, testing Hatchling `_ets2_realism_data` editable-install behavior, and verifying live `ubuntu-latest` feed responses up front eliminated guesswork and prevented major rework.
- **Wave-ordered execution with strict AST DAG & security gates:** Deep code reviews + ASVS L2 threat verification caught subtle edge cases (`WR-01`..`WR-06` in Phase 9, `CR-01`/`WR-01`..`WR-03` in Phase 10) before milestone audit.
- **Session fixtures + `COVERAGE_CORE=sysmon`:** Cut heavy validator/packager test runtime roughly in half while achieving `90.54%` coverage well above the `85%` CI floor with zero teardown mutation leaks.

### What Was Inefficient
- **Deferred Nyquist reconciliation & planning bookkeeping drift:** Leaving `09-VALIDATION.md` unreconciled until milestone audit and letting `REQUIREMENTS.md` / `STATE.md` prose lag behind frontmatter created avoidable closeout cleanup (`9539c60`/`a173111` and quick fix `261207-sv9`).
- **Cross-phase edits invalidating earlier verification digests:** Phase 10 naturally modified `cli/` and `tests/test_cli_scaffold.py` touched in Phase 9, flagging earlier phase digests as stale even when all tests and the milestone audit passed on `HEAD`.
- **Upstream conditional fallback drift:** `fionnhughes_ec_wob` changed CSV schema in the wild while unused during primary-success runs; discovered only during live triage and fixed in `261207-sv9`.

### Patterns Established
- **Sibling wheel data package (`_ets2_realism_data`) + stdlib leaf `paths.py`:** Safe pattern for bundling read-only data in Hatchling wheels without shadowing editable installs or introducing circular imports.
- **Quarantined CLI summary helpers (`publish/workflow_summary.py`, `audit/workflow_summary.py`):** Keeps GitHub Actions YAML free of inline Python scripts while preserving strict `CC BY-SA` AST quarantine boundaries.
- **Anti-mutation SHA-256 teardown guards on session fixtures:** Enables fast read-only session fixture reuse across heavy test modules without risking silent cross-test state contamination.
- **Universal 40-char SHA Action pinning & 3-header `uv.lock` GPL-free gate:** Automated contract tests prevent supply-chain or license regressions.

### Key Lessons
1. Run `/gsd-validate-phase` immediately after phase verification rather than deferring Nyquist reconciliation to milestone audit.
2. Always include conditional fallback parsers (like `fionnhughes_ec_wob`) in schema-shape regression tests so upstream format shifts are caught and handled cleanly.
3. Keep phase branches aligned with the desired PR workflow from the start (e.g., open one milestone PR from a release branch when phases are tightly coupled, rather than mixing local `master` merges with unmerged later phases).

### Cost Observations
- Execution cadence averaged `~21 min/plan` across 27 plans (`~9.4h` total), down from `~29 min/plan` in v1.0 (`28%` faster per plan).
- Shared session fixtures (`ARCH-04`) and `sysmon` coverage substantially reduced local edit-test loop latency across Phases 9–10.

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Plans | Phases | Key Change |
|-----------|-------|--------|------------|
| v1.0 | 21 | 5 (1–5) | Established clean-room VFS/SII engine, 3-tier global pipeline, ProMods/combo composer, and Phase A CI |
| v1.1 | 27 | 5 (6–10) | Added deep code reviews, ASVS L2 security audits, SHA-256 session fixtures, `sysmon` coverage gate, and SHA-pinned CI |
| v2.0 | 27 | 5 (11–14.1) | Added zero-dep SteamCMD Phase B + local sync, Coach audit, patch drift/refresh CLI, immediate Nyquist/security gates, and pre-ship debt-closure phase |
| v2.1 | 21 | 4 (15–18) | Added 225/225 Coach audit, zero-dep Steam Web API smoke probe, 4-edition local ProMods auto-sync via CLI DI, and Python 3.14 `sysmon` branch coverage + `compat-py312` (`verified_closeout`, no debt phase needed) |

### Cumulative Quality

| Milestone | Offline Tests | Coverage | Source / Test LOC |
|-----------|---------------|----------|-------------------|
| v1.0 | ~640 | Baseline (unmeasured in CI) | 26,090 / 21,978 |
| v1.1 | 843+ (+30 live canaries) | 90.54% (`sysmon`, `>= 85%` CI floor) | 28,097 / 30,372 |
| v2.0 | 1,053 (+35 live/local) | 91.56% (`sysmon`, `>= 85%` CI floor) | 39,187 / 50,548 |
| v2.1 | 1,205 (+35 live/local) | 89.91% (`3.14` `sysmon` line+branch, `>= 85%` CI floor) | 42,542 / 61,397 |

### Top Lessons (Verified Across Milestones)

1. Strict AST quarantine walls + automated contract tests (`test_cli_scaffold.py`, `test_publish_workflow.py`, `test_docs_sync.py`) catch architectural, license, and documentation drift far cheaper than manual review.
2. Empirical verification against live targets (ETS2 `1.62` archives in v1.0, live `ubuntu-latest` feeds & wheel installs in v1.1, local Windows `pwsh`/SteamCMD workflows in v2.0) prevents whole classes of post-release failures.
3. Closing accumulated non-blocking review/doc/test debt in a dedicated pre-ship polish phase (`Phase 14.1`) before milestone completion pays off immediately with zero-flake suites and clean audits.
