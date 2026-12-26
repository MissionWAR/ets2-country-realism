# Project Research Summary

**Project:** ETS2 Country Realism — Milestone v2.1 (Local ProMods Sync, Global 225-Country Coach Realism & Python 3.14 Branch Coverage)
**Domain:** Clean-room ETS2 1.62+ mod compiler, local SteamCMD Workshop automation, Steam Web API verification, statutory traffic-law registry, and Python 3.14 CI/coverage tooling
**Researched:** 2026-12-26
**Confidence:** HIGH

## Executive Summary

ETS2 Country Realism v2.1 is an incremental capability milestone built entirely on top of the locked v2.0 architecture with **zero new PyPI dependencies** and **zero third-party changes to `uv.lock`**. All four v2.1 goals — 4-edition Local ProMods Workshop Auto-Sync (`3846827813` / `3846828948`), read-only post-upload Steam Web API smoke probing (`PUB-V2X-01`), full `225/225` global statutory Coach (`bus`) speed-limit realism, and Python 3.14 `sysmon` branch coverage (`>= 85%`) plus v2.0 advisory cleanup — compose cleanly within the repository's existing layered DAG, strict offline validation gates, and zero-cloud-secret publishing model.

The recommended approach preserves every architectural invariant that made v2.0 reliable. Rather than weakening the AST DAG isolation walls enforced by `tests/test_cli_scaffold.py`, v2.1 implements `publish/smoke_probe.py` as a pure Python stdlib (`urllib.request` + `ssl`) leaf inside `publish/`, and wires `merge.build_promods_edition` into `publish/promods_sync.py` via a typed `ProModsBuildCallback` injected from top-of-DAG `cli/publish_cmd.py`. Public `state/published.json` remains strictly Vanilla-only `schema_version: 1`, while ProMods sync state lives in a separate gitignored `state/promods_published.local.json` excluded from `--git-commit`. On the data side, direct inspection of `data/laws/countries/` confirmed that Phase 12 audited `55` unique European territories (`36` Vanilla+DLC + `20` ProMods EU with `XK` overlapping), leaving **exactly `170` remaining non-European territories** (`55 + 170 = 225`) to audit cleanly against primary national statutes (`CC BY 4.0`).

The primary risks for v2.1 are (1) accidental leakage of local ProMods state/metadata into Git or public `state/published.json`, (2) silently publishing degraded EU-only ProMods builds or hitting hardcoded `profile="core"` validation failures in `publish/vdf.py`, (3) false failures from Steam Web API CDN lag, `result: 9` on hidden items, or clock skew, (4) `CC BY-SA`/`ODbL` license taint or off-by-one country counts during the 170-country Coach audit, and (5) combined line+branch coverage dipping below the `85%` CI floor when enabling `--cov-branch` on Python 3.14. All five risks have concrete, testable mitigations built directly into the recommended 4-phase sequence (Phases 15–18).

---

## Key Findings

### Recommended Stack

v2.1 requires **zero new PyPI runtime or dev dependencies**; all 32 locked packages in `uv.lock` — including every C-extension (`coverage 7.17.3`, `pydantic-core 2.50.4`, `pillow 13.0.0`) — already ship pre-built `cp314` wheels across Linux, Windows, and macOS, keeping `uv.lock` 100% GPL-free. See [STACK.md](STACK.md) for full details.

**Core technologies:**
- **CPython `3.14` (Primary CI & Dev) + `3.12` (Floor Compat CI):** Python 3.14 implements PEP 669 `BRANCH_LEFT`/`BRANCH_RIGHT` hooks for fast `sysmon` branch coverage; keeping `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, `basedpyright.pythonVersion = "3.12"`, and a lightweight un-instrumented `compat-py312` CI job preserves standalone Python 3.12 user installs without `ctrace` slowdown.
- **`coverage 7.17.3` + `pytest-cov 7.1.0` (already locked):** Natively defaults to `sysmon` on CPython `>= 3.14` (`SYSMON_DEFAULT`). Enable `branch = true` in `pyproject.toml`, omit hardcoded `core = "sysmon"` from `pyproject.toml` (preventing `no-sysmon` warnings on local Python 3.12 runs), and pin `COVERAGE_CORE: sysmon` in the Python 3.14 CI `quality` job.
- **Python stdlib `urllib.request` + `ssl` + `pathlib.Path.is_junction()`:** Drives the read-only Steam Web API `GetPublishedFileDetails/v1/` probe inside `publish/smoke_probe.py` with zero third-party deps and removes the dead `getattr(..., "is_junction", None)` fallback branch in `publish/_io.py`.
- **`astral-sh/setup-uv` (`v5.4.2`, SHA-pinned) + native Valve SteamCMD (`cached_login`):** Provisions Python `3.14` and `3.12` on demand with `UV_PYTHON` binding and executes sequential 4-edition local Workshop uploads without cloud secrets.

### Expected Features

Four tightly scoped capability tracks deliver v2.1 without expanding public repo IP boundaries. See [FEATURES.md](FEATURES.md) for the complete 10-region inventory and prioritization matrix.

**Must have (table stakes):**
- **4-Edition Sequential Local ProMods Sync:** Opt-in ProMods inclusion on `publish local-sync` + `scripts/local_workshop_sync.{ps1,cmd}` syncing Core Summer/Winter + ProMods Summer (`3846827813`) & Winter (`3846828948`) sequentially via `cached_login`, profile-aware `prepare_steamcmd_upload(..., profile="promods")`, `require_all_packs=True` safety default, pairwise-distinct 4-ID check, and gitignored `state/promods_published.local.json`.
- **Read-Only Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`):** Unauthenticated `POST` to `ISteamRemoteStorage/GetPublishedFileDetails/v1/` capturing pre-upload `time_updated` before TOTP/upload and polling post-upload with bounded backoff; warn-by-default receipt/summary reporting plus opt-in `--strict-smoke-probe` hard fail.
- **Full `225/225` Global Coach (`bus`) Statutory Audit:** Clean-room primary-statute verification of all **`170` remaining non-European territories** (`55 + 170 = 225`), fixing `motorway.urban_limit` 3-class parity on motorway-bearing ProMods ME/MA/TGS/EU-fringe territories while preserving no-motorway territories (`GL`, etc.), `225/225` pins in `tests/test_coach_speed_limits.py`, and zero-taint `data/laws/speed_audit_allowlist.json` entries.
- **Python 3.14 `sysmon` Branch Coverage (`>= 85%`) + v2.0 Advisories + `2.1.0` Polish:** Primary CI on Python 3.14 (`--cov-branch`), lightweight `compat-py312` job, closure of all 3 minor v2.0 advisories (`_io.py` `is_junction()`, `vdf.py` glob-italic regex, `phase-a-release.yml` `curl` retry flags), and `2.1.0` version + docs sync.

**Should have (differentiators):**
- **ProMods Changenote Synthesis & `snapshots-latest` Fallback:** Concise plain-text ProMods release notes (packs discovered, patched country count, weekly changes, `<= 8,000` UTF-8 bytes) and standalone `--sync-scope promods` snapshot download from the rolling `snapshots-latest` GitHub Release verified via `SHA256SUMS.txt`.
- **Per-Edition Isolation & `steamcmd-run` / Cloud Phase B Reuse:** Independent ledger finalization across all 4 editions (Core failure/ProMods failure isolation) and optional `--smoke-probe` exposure on `publish steamcmd-run`, standalone `publish smoke-probe`, and Cloud Phase B (`phase-a-release.yml`).
- **Regional Non-EU Limiter Policy Documentation & Targeted Branch Hardening:** Explicit regional Coach policy summary in `docs/USER_GUIDE.md` §7 (non-EU speed-limiter regimes and zero invented calendar winter drops outside Europe) and targeted tests keeping combined Python 3.14 branch coverage comfortably `>= 87%`.

**Defer (v2.2+ / v3.0+):**
- ETS2 `1.63+` / future map DLC baseline refresh (triggered only by SCS game release).
- Standalone Windows GUI / `.exe` launcher (deferred to v3.0+).
- Split per-pack ProMods Workshop items (retain unified all-in-one ProMods Companion per season).
- *Explicit Anti-Features (never build):* Cloud Actions ProMods publishing, writing ProMods state into tracked `state/published.json`, authenticated Steam Web API keys, OSM/Wikipedia `CC BY-SA` copying into `data/laws/`, or running `--cov-branch` on Python 3.12 CI.

### Architecture Approach

v2.1 extends `publish/` with two cleanly isolated modules (`publish/smoke_probe.py` and `publish/promods_sync.py`) while keeping every AST DAG isolation wall in `tests/test_cli_scaffold.py::test_phase5_ast_dag_isolation_walls` 100% intact. See [ARCHITECTURE.md](ARCHITECTURE.md) for data-flow diagrams and component specs.

**Major components:**
1. **`src/ets2_realism/publish/smoke_probe.py` [NEW]:** Pure stdlib leaf (`urllib.request`, `ssl`, `json`, `pydantic` only) verifying `time_updated` pre-TOTP and post-upload via `ISteamRemoteStorage/GetPublishedFileDetails/v1/` with strict host/scheme validation, no-redirect handler, bounded read (`<= 256 KiB`), and injectable transport callable.
2. **`src/ets2_realism/publish/promods_sync.py` [NEW]:** Encapsulates gitignored `state/promods_published.local.json` (`LocalProModsLedger` v1), 3-tier snapshot resolution (`--snapshots-dir` → bundle `dist/snapshots/` → `gh release download snapshots-latest`, all `SHA256SUMS.txt`-verified), single-build + manifest restamp canonical hashing, ProMods changenote synthesis, and SteamCMD dispatch via an injected `ProModsBuildCallback` protocol.
3. **`publish/{vdf,steamcmd,local_sync,workflow_summary,_io}.py` & `cli/publish_cmd.py` [EXT]:** Expose `profile: PackageProfile = "core"` in `prepare_steamcmd_upload()`, attach optional `smoke_probe: SmokeProbeResult | None = None` to `SteamCmdPublishReceipt` (preserving `schema_version: 1`), wire `merge.build_promods_edition` from `cli/publish_cmd.py` into `local_sync.py`, and render sanitized probe telemetry in Markdown/text summaries.
4. **`data/laws/countries/*.json`, `data/laws/speed_audit_allowlist.json` & `.github/workflows/*.yml` [EXT]:** 170 audited non-European Coach law files propagating automatically into `RealismSnapshot` v1 (zero Core payload churn), plus Python 3.14 `quality` + Python 3.12 `compat-py312` CI workflows.

#### Explicit Cross-Research Reconciliations

Minor divergences across the 4 research files are resolved explicitly here so roadmap and phase planning follow a single canonical design:

1. **Steam Web API Smoke Probe Implementation (`publish/smoke_probe.py` stdlib vs `fetch/steam_api.py` `httpx` + DI):**
   - *Divergence:* `STACK.md` proposed placing an `httpx` client in `fetch/steam_api.py` and injecting a callback into `publish/`, whereas `FEATURES.md`, `ARCHITECTURE.md`, and `PITFALLS.md` (3-to-1 consensus) specified a pure stdlib `urllib.request` leaf in `publish/smoke_probe.py`.
   - *Canonical Decision:* **Implement `src/ets2_realism/publish/smoke_probe.py` with Python stdlib `urllib.request` + `ssl.create_default_context()` + no-redirect handler + strict `https://api.steampowered.com/` allowlist + bounded read (`<= 256 KiB`) + injectable transport.** This honors the `publish/ -/-> {httpx, fetch}` AST wall natively without forcing every `publish/steamcmd.py` caller to wire a `fetch/` adapter, keeps pre-TOTP/post-upload hooks self-contained inside `run_steamcmd_publish()`, and adds zero dependencies for a single 15-line unauthenticated `POST`.
2. **Exact Remaining Unaudited Territories Count (`55 + 170 = 225`, NOT `56 + 169`) & ProMods `motorway.urban_limit` Scope:**
   - *Divergence:* `STACK.md` echoed the initial `169` shorthand, whereas `FEATURES.md`, `ARCHITECTURE.md`, and `PITFALLS.md` verified directly against `data/laws/countries/*.json` and `tests/test_coach_speed_limits.py` that Phase 12 audited `36` Vanilla+DLC + `20` ProMods EU overlapping on `XK` (Kosovo) = **`55` unique European countries**, leaving **`170` remaining territories** (`55 + 170 = 225`), including `AM`, `AZ`, and `GL`. Similarly, `FEATURES.md` counted `22` ProMods territories with `motorway.urban_limit == local_road.urban_limit` (including `GL`/`UZ`) while `PITFALLS.md` counted `20` active motorway-bearing ones (`motorway.limit > local_road.limit`).
   - *Canonical Decision:* **Audit all `170` territories computed programmatically as `ALL_225_ISO2S - AUDITED_EUROPEAN_ISO2S` (`assert len == 170`).** Group all `22–23` active non-EU ProMods territories (`AM, AZ, GL` + PM ME + PM MA + PM TGS) into Wave 1, applying 3-class `motorway.urban_limit` parity on every motorway-bearing territory and preserving `motorway.urban_limit == local_road.urban_limit` on verified no-motorway territories (`GL`, and any verified no-motorway jurisdiction such as `PS`/`MN`).
3. **`pyproject.toml` Coverage `core` Setting:**
   - *Divergence:* `ARCHITECTURE.md` retained `core = "sysmon"` in `pyproject.toml`, while `STACK.md` and `PITFALLS.md` noted that `core = "sysmon"` + `branch = true` triggers `CoverageWarning: no-sysmon` on local Python 3.12 runs.
   - *Canonical Decision:* **Set `branch = true` and omit hardcoded `core = "sysmon"` in `pyproject.toml`** (`coverage 7.17.3` auto-selects `sysmon` on Python 3.14+ via `SYSMON_DEFAULT`), while explicitly pinning `COVERAGE_CORE: sysmon` in the Python 3.14 CI `quality` job and running `compat-py312` without `--cov`.
4. **Optimal Phase Ordering Across Phases 15–18:**
   - *Divergence:* `PITFALLS.md` mapped pitfalls in feature-list order (15 ProMods → 16 Smoke Probe → 17 Global Coach → 18 Py3.14 Polish), whereas `ARCHITECTURE.md` derived a strict dependency order (15 Global Coach → 16 Smoke Probe → 17 ProMods Sync → 18 Py3.14 Polish).
   - *Canonical Decision:* **Adopt `ARCHITECTURE.md`'s dependency-optimal ordering (15 → 16 → 17 → 18)** so Phase 16's smoke-probe hooks exist before Phase 17 wires 4-edition ProMods sync, Phase 15's audited ME/MA/TGS Coach data feeds Phase 17's ProMods builds, and Phase 18's Python 3.14 branch coverage gate validates the entire v2.1 codebase.

### Critical Pitfalls

Top 5 highest-impact failure modes and their prevention strategies (see [PITFALLS.md](PITFALLS.md) for all 9 pitfalls and full checklists):

1. **AST DAG Wall Breaches & Hardcoded `profile="core"` in `publish/vdf.py`:** Importing `merge` or `httpx` in `publish/` fails `test_phase5_ast_dag_isolation_walls`, and calling `prepare_steamcmd_upload()` without adding `profile: PackageProfile = "core"` rejects all ProMods packages on `ETS2R-INV-COUNTRY-COUNT`. *Avoid:* Inject `ProModsBuildCallback` from `cli/publish_cmd.py`, use stdlib `urllib.request` in `publish/smoke_probe.py`, and add `profile="promods"` forwarding to `prepare_steamcmd_upload()`.
2. **Public Repo Contamination, Partial-Pack Overwrites & `package_version` Freeze:** Writing ProMods state into tracked `state/published.json` breaks `schema_version: 1` and leaks local config; running `require_all_packs=False` risks overwriting `3846827813`/`3846828948` with a degraded EU-only build; omitting weekly ISO-week restamping freezes ProMods `package_version` on anchor dates (`2026.29`/`2026.03`). *Avoid:* Gitignore `state/promods_published.local.json`, keep `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` frozen to the 4 public Core files, default Workshop ProMods sync to `require_all_packs=True`, enforce pairwise-distinct 4-ID validation, and apply canonical-hash + `resolve_next_package_version()` manifest restamping.
3. **Steam Web API Smoke Probe False Negatives & TOTP Window Expiry:** Steam CDN edge caches lag 5–60s+, private/hidden items (`visibility: 2`) return HTTP 200 with inner `result: 9` and no `time_updated`, local clock skew breaks wall-clock checks, and running pre-probe after `mint_steam_totp()` risks exhausting the 30s TOTP window. *Avoid:* Capture `pre_time_updated` **before** `steamcmd +quit` and TOTP minting, poll post-upload with bounded backoff checking strictly `post_time_updated > pre_time_updated`, classify `result == 9` explicitly, keep warn-by-default (never rolling back a verified 5-part SteamCMD receipt unless `--strict-smoke-probe` is set), and skip on `--dry-run`/`skipped_unchanged`.
4. **Global Coach Audit Off-by-One (`170`, Not `169`), 20+ ProMods Urban-Motorway Bugs & License Taint:** Stopping at `169` drops a territory, leaving 74 `bus == truck` placeholders unverified degrades accuracy, leaving ProMods ME/MA/TGS `motorway.urban_limit` at `50–60` km/h causes instant urban motorway fines, and copying Wikipedia/OSM (`CC BY-SA`/`ODbL`) trips `ETS2R-INV-LICENSE-TAINT`. *Avoid:* Derive the `170` set programmatically (`ALL_225_ISO2S - AUDITED_EUROPEAN_ISO2S`), audit in 4–5 regional waves starting with active ProMods packs, cite only primary national statutes, update `data/laws/speed_audit_allowlist.json`, and run `ets2-realism audit taint` on every batch.
5. **Python 3.14 `--cov-branch` Floor Drop, 3.12 `no-sysmon` Slowdown & Hardcoded `1.1.0`/`branch = false` Assertions:** Enabling `--cov-branch` typically drops reported coverage 4–8 percentage points from the current `91.56%` line score (threatening `--cov-fail-under=85`); running `--cov-branch` on Python 3.12 triggers `no-sysmon` and 5–10× `ctrace` slowdown; and 6+ test/doc/workflow files hardcode `"1.1.0"`, `branch = false`, or `--python 3.12`. *Avoid:* Measure Python 3.14 branch coverage and close gaps to `>= 87%`, run `compat-py312` without `--cov`, omit `core = "sysmon"` from `pyproject.toml`, refactor version tests to read `pyproject.toml` dynamically, and update all `1.1.0`/`branch = false` doc/test assertions atomically with `uv sync --locked`.

---

## Implications for Roadmap

Based on strict dependency analysis and architectural boundaries, v2.1 maps cleanly onto **4 sequential phases (Phases 15–18)**:

### Phase 15: Global 225/225 Coach (`bus`) Speed-Limit Audit
**Rationale:** Pure data, allowlist, test, and doc scope with zero `publish/` or CI code coupling. Landing it first ensures ProMods snapshots built and validated in Phase 17 already carry audited ME, MA, TGS, and EU-fringe Coach limits with fixed `motorway.urban_limit` parity.
**Delivers:** Statutorily verified Summer & Winter Coach (`bus`) speed limits across all `170` remaining non-European territories (`55 + 170 = 225`), 3-class `motorway.urban_limit` parity across motorway-bearing ProMods ME/MA/TGS/EU-fringe countries, clean-room `data/laws/speed_audit_allowlist.json` entries (`0` taint violations), `225/225` regression pins in `tests/test_coach_speed_limits.py`, and updated Coach policy summaries in `package/metadata.py`, `docs/USER_GUIDE.md` §7, and `README.md`.
**Addresses:** Global Coach Audit Wave A (22–23 ProMods non-EU territories) & Wave B (147–148 GCC, Asia, Americas, Africa, Oceania territories, including `15` `mph` territories `<= 75 mph` and zero invented non-EU calendar winter drops).
**Avoids:** `169` vs `170` off-by-one bug, 20+ ProMods urban-motorway fine traps, 74 unverified `bus == truck` placeholders, `speed_unit` parity breaks, and `CC BY-SA`/`ODbL` license taint (`ETS2R-INV-LICENSE-TAINT`).

### Phase 16: Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`)
**Rationale:** Must precede Phase 17 so `publish/steamcmd.py` and `publish/local_sync.py` already expose pre-TOTP and post-upload `time_updated` smoke verification before 4-edition ProMods local sync is layered on top — zero rework.
**Delivers:** New pure stdlib leaf `src/ets2_realism/publish/smoke_probe.py`, backwards-compatible optional `smoke_probe: SmokeProbeResult | None = None` on `SteamCmdPublishReceipt` (`schema_version: 1`), pre-TOTP / post-upload hooks in `publish/steamcmd.py`, sanitized rendering in `publish/workflow_summary.py`, CLI flags (`--smoke-probe`/`--no-smoke-probe`, `--strict-smoke-probe`) on `publish local-sync` and `publish steamcmd-run`, standalone `publish smoke-probe` diagnostic command, opt-in `--smoke-probe` in `phase-a-release.yml`, and comprehensive offline unit tests.
**Uses:** Python stdlib `urllib.request`, `ssl.create_default_context()`, no-redirect handler, `pydantic` frozen models, and injectable transport/sleeper callables.
**Implements:** `publish/smoke_probe.py` leaf + `publish/steamcmd.py` pre/post hooks + `publish/workflow_summary.py` reporting.
**Avoids:** `publish/ -> httpx` AST wall breach, SSRF/redirect risks, TOTP 30-second window expiry, CDN lag false hard-failures, clock-skew bugs, and `result: 9` crashes on private/hidden items.

### Phase 17: 4-Edition Local ProMods Workshop Auto-Sync
**Rationale:** Depends on Phase 16 (inherits pre/post smoke probe cleanly through `run_steamcmd_publish()`) and leverages Phase 15 (audited ProMods ME/MA/TGS snapshots). Keeps public `state/published.json` and Git history 100% ProMods-free.
**Delivers:** `profile: PackageProfile = "core"` in `publish/vdf.py`, new `src/ets2_realism/publish/promods_sync.py` (gitignored `state/promods_published.local.json`, 3-tier snapshot resolution with `SHA256SUMS.txt` verification, single-build + manifest restamp canonical hashing, ProMods changenote synthesis, `require_all_packs=True` default, pairwise-distinct 4-ID guard), `cli/publish_cmd.py` DI wiring of `merge.build_promods_edition` into `publish/local_sync.py`, extended `scripts/local_workshop_sync.ps1` (PS 5.1 compatible, `$forbiddenKeys` preserved), `.gitignore` entry for `state/promods_published.local.json`, and updated `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md`.
**Uses:** Existing `merge/promods_builder.py`, `validate/workshop.py` (`profile="promods"`), `registry/snapshot.py` (`verify_snapshot_file`), and native SteamCMD `cached_login`.
**Implements:** `publish/promods_sync.py`, `ProModsBuildCallback` DI seam, and 4-edition `local_sync.py` orchestration.
**Avoids:** `publish/ -> merge/` AST wall breach, hardcoded `profile="core"` rejection, public repo/ledger contamination, silent EU-only partial-pack overwrites, `package_version` anchor-date freeze, and Core/ProMods cross-edition failure coupling.

### Phase 18: Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish
**Rationale:** Must run **last** so Python 3.14 `sysmon` `--cov-branch` measures the entire finished v2.1 surface (`smoke_probe.py`, `promods_sync.py`, updated `local_sync.py`, advisory fixes) and enforces `>= 85%` combined coverage (target `>= 87%`) before tagging `v2.1.0`.
**Delivers:** Closure of all 3 minor v2.0 advisories (`publish/_io.py` & `validate/workshop.py` direct `path.is_junction()`, `publish/vdf.py` `_MD_ITALIC_ASTERISK_RE` glob preservation + regression tests, `.github/workflows/phase-a-release.yml` `--retry 3 --retry-delay 5 --max-time 60` on both `curl` downloads), `[tool.coverage.run] branch = true` (omitting hardcoded `core = "sysmon"`), primary Python 3.14 `quality` CI job (`COVERAGE_CORE=sysmon --cov-branch --cov-fail-under=85`, `--python 3.14` wheel smoke) + lightweight un-instrumented `compat-py312` CI job, uniform Python 3.14 across remaining workflows, targeted branch-closing tests, dynamic `pyproject.toml` version checks in tests, and atomic `2.1.0` bump across `pyproject.toml`, `__init__.py`, `uv.lock`, and all `test_docs_sync.py`-guarded docs.
**Uses:** Locked `coverage 7.17.3` (`cp314`), `uv` Python `3.14` & `3.12` provisioning, `ruff` (`py312`), and `basedpyright` (`3.12`).
**Avoids:** Combined branch coverage dropping below `85%`, Python 3.12 `no-sysmon` / `ctrace` slowdown, accidental 3.14-only syntax regressions, stale `.venv` `dist-info` `1.1.0` metadata, and partial advisory fixes.

### Phase Ordering Rationale

- **Dependency chain:** Phase 15 (data) has zero code dependencies; Phase 16 (smoke probe) is a leaf consumed by `publish/steamcmd.py`; Phase 17 (ProMods sync) orchestrates `publish/steamcmd.py` + audited Phase 15 snapshots; Phase 18 (Python 3.14 branch coverage + `2.1.0` release polish) gates the complete v2.1 diff.
- **Architectural integrity:** Separating Phase 16 and Phase 17 keeps PR/plan diffs focused, preserves all 7 AST DAG isolation walls untouched, and ensures offline unit tests remain fast and deterministic at every phase boundary.
- **Risk front-loading & back-stop:** The highest-effort domain task (170-country clean-room Coach statutory audit, split into 4–5 regional plans) lands early without blocking `publish/` design, while Python 3.14 `--cov-branch` acts as a comprehensive quality back-stop right before release.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 15 (Global 225/225 Coach Audit):** Needs focused statutory research per regional wave (4–5 plans: ProMods non-EU 22–23 territories, Rest of Asia/GCC, Americas & Caribbean incl. 13 `mph` territories, Sub-Saharan Africa, Oceania) to verify primary national highway codes, urban-motorway exceptions (`IL`, `SA`), mandatory speed-limiter laws (`AU`, `JP`, `ZA`, `KE`/`TZ`/`UG`, `SG`), and non-motorway microstates with zero `CC BY-SA`/`ODbL` taint.

Phases with standard patterns (skip deep research-phase):
- **Phase 16 (Steam Web API Smoke Probe):** `ISteamRemoteStorage/GetPublishedFileDetails/v1/` contract, pre/post hook timing, stdlib `urllib.request` hardening, and receipt schema are fully verified.
- **Phase 17 (4-Edition Local ProMods Sync):** Codebase hooks (`merge/promods_builder.py`, `validate/workshop.py` `profile="promods"`, `publish/local_sync.py`, `phase-a-release-bundle` `dist/snapshots/`) are completely mapped.
- **Phase 18 (Python 3.14 `sysmon` Branch Coverage & v2.1.0 Polish):** `uv.lock` `cp314` wheels, `coverage 7.17.3` `SYSMON_DEFAULT`, exact advisory line numbers, and all hardcoded `1.1.0`/`branch = false` test locations are already verified; only empirical measurement of combined branch coverage % and wall-clock CI time is needed during execution.

---

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | **HIGH** | Directly verified `cp314` wheels in `uv.lock` (`coverage 7.17.3`, `pydantic-core 2.50.4`, `pillow 13.0.0`), `coverage/env.py` `SYSMON_DEFAULT`, `setup-uv@v5.4.2`, and `basedpyright`/`ruff` `3.12` target enforcement. |
| Features | **HIGH** | Exact `55 + 170 = 225` country counts, `74` `bus == truck` baselines, `15` non-EU `mph` territories, `22` ProMods `motorway.urban_limit` inversions, and Steam Web API `GetPublishedFileDetails` semantics verified directly. |
| Architecture | **HIGH** | Verified every file path, AST DAG wall in `tests/test_cli_scaffold.py`, `publish/vdf.py` hardcoded `profile="core"`, `phase-a-release.yml` `dist/snapshots/` bundle layout, and `tests/test_docs_sync.py` guards against repo HEAD. |
| Pitfalls | **HIGH** | Empirically reproduced `coverage 7.17.3` Python 3.12 `no-sysmon` warning and `publish/vdf.py` glob-italic asterisk bug; verified all 6+ hardcoded `1.1.0`/`branch = false` sites and Steam `result: 9` behavior. |

**Overall confidence:** **HIGH**

### Gaps to Address

- **Empirical Python 3.14 combined line+branch coverage baseline:** Current Python 3.12 line coverage is `91.56%`; the exact combined line+branch percentage on Python 3.14 (and exact `ubuntu-latest` wall-clock runtime under `sysmon`) can only be observed once Python 3.14 is provisioned in Phase 18. *Handling:* Measure immediately at the start of Phase 18 and allocate a dedicated branch-hardening task to keep combined coverage `>= 87%`.
- **Primary statutory verification for sparse microstate/developing-nation Coach limits:** Among the `170` remaining territories, ~30–40 small island or developing nations publish sparse online road-traffic statutes for M3 Class III touring coaches. *Handling:* Cross-verify primary transport ministry codes, UNECE/GCC/SADC/EAC regional frameworks, and WHO *Global Status Report on Road Safety* tables during Phase 15 planning; record explicit clean-room statutory notes in each country JSON and `speed_audit_allowlist.json`.
- **Live Valve CDN propagation window for `PUB-V2X-01`:** Real-world Steam Workshop edge-cache lag varies between 3s and 60s+ after `workshop_build_item`. *Handling:* Default to bounded 4–5 attempt backoff (`~45–60s` max budget) with warn-by-default semantics, and verify behavior empirically on the next live local Friday sync after Phase 16/17 ships.
- **`tests/test_cli_scaffold.py` coverage-config assertions:** Verify whether `tests/test_cli_scaffold.py` currently asserts `cov_run["core"] == "sysmon"` alongside `cov_run["branch"] is False` when omitting hardcoded `core` from `pyproject.toml` in Phase 18.

---

## Sources

### Primary (HIGH confidence)
- **Repository Source & Tests (HEAD `v2.0`):** `uv.lock`, `pyproject.toml`, `.gitignore`, `src/ets2_realism/__init__.py`, `src/ets2_realism/publish/{local_sync,vdf,steamcmd,ledger,release,workflow_summary,_io}.py`, `src/ets2_realism/merge/{promods_builder,promods_discovery,promods_fuel}.py`, `src/ets2_realism/validate/{workshop,_contents,models}.py`, `src/ets2_realism/cli/publish_cmd.py`, `scripts/local_workshop_sync.{ps1,cmd}`, `.github/workflows/{ci,phase-a-release,osm-speed-audit,workshop-spike}.yml`, `tests/{test_cli_scaffold,test_coach_speed_limits,test_docs_sync,test_license_taint_gate,test_publish_local_sync,test_publish_steamcmd,test_publish_workflow,test_wheel_packaging,test_paths_discovery}.py`, and all 225 `data/laws/countries/*.json` files + `data/laws/speed_audit_allowlist.json`.
- **Installed `coverage 7.17.3` & PEP 669 / `coverage.py` Official Docs:** `.venv/Lib/site-packages/coverage/{core,env,sysmon}.py` (`SYSMON_DEFAULT`, `PYBEHAVIOR.branch_right_left`, empirical Python 3.12 `no-sysmon` reproduction) and `coverage.readthedocs.io`.
- **Python 3.12–3.14 Official Stdlib Docs:** `docs.python.org` (`pathlib.Path.is_junction()`, `urllib.request`, `ssl.create_default_context()`).
- **Steamworks Web API Reference:** `ISteamRemoteStorage/GetPublishedFileDetails/v1/` (`POST` `application/x-www-form-urlencoded`, unauthenticated public query, string `publishedfileid`, integer `result` `1`/`9` and `time_updated`, HTTP `429` rate limits).
- **Astral `uv` / `setup-uv` & `basedpyright` Docs:** `uv python list 3.14`, `astral-sh/setup-uv@v5.4.2` (`UV_PYTHON` binding), and `basedpyright` `pythonVersion = "3.12"` typeshed scoping.

### Secondary (MEDIUM confidence)
- **Regional Statutory Traffic-Law Frameworks (previewed for Phase 15 planning):** UNECE 1968 Vienna Convention notices, GCC Unified Traffic Law, Australian ADR 65/00, Japan Road Traffic Act (2024 truck/bus split), SADC/EAC bus speed-governor frameworks, and WHO *Global Status Report on Road Safety* (all to be corroborated with primary national statutes in Phase 15).

### Tertiary (LOW confidence)
- **Live Steam Workshop CDN propagation timing distribution:** Community/operational consensus of 5–60s lag behind `workshop_build_item`; mitigated via bounded backoff and warn-by-default design until validated empirically on live Friday sync.

---
*Research completed: 2026-12-26*
*Ready for roadmap: yes*
