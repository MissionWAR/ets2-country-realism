# Requirements: ETS2 Country Realism

**Defined:** 2026-12-26
**Milestone:** v2.1 — Local ProMods Sync, Global 225-Country Coach Realism & Python 3.14 Branch Coverage
**Core Value:** One public, open-source, reproducible pipeline generating bug-free **Summer** and **Winter** ETS2 country realism mods and multi-currency gas-station totems — preserving map-mod geometry, zones, and regions cleanly across Vanilla, ProMods, and arbitrary global Map Combos.

## v2.1 Requirements

Requirements for milestone v2.1. Each maps to exactly one roadmap phase (continuing sequential phase numbering at Phase 15).

### Global 225/225 Coach (`bus`) Speed-Limit Audit (`COACH`)

- [x] **COACH-05**: All 22 active non-European ProMods territories (`AM, AZ, GL` EU-fringe + 8 ProMods ME + 4 ProMods MA + 7 ProMods TGS) carry clean-room primary-statute Summer & Winter M3 Class III touring-coach (`bus`) speed limits, enforcing 3-class (`car`/`truck`/`bus`) `motorway.urban_limit` parity on motorway-bearing territories and preserving `motorway.urban_limit == local_road.urban_limit` on verified no-motorway territories (`GL`, verified microstates)
- [x] **COACH-06**: All 148 remaining non-European global territories (`7` GCC/IR/YE + `25` East/South/SE Asia + `34` North/Central America & Caribbean + `14` South America/Atlantic + `52` Sub-Saharan Africa/Western Sahara + `16` Oceania) carry clean-room primary-statute Summer & Winter M3 Class III touring-coach (`bus`) speed limits respecting regional non-EU speed-limiter regimes, `mph <= 75` bounds on all `15` non-EU `mph` territories, and zero unverified calendar-based winter drops
- [x] **COACH-07**: `tests/test_coach_speed_limits.py` pins all `225/225` Summer & Winter `bus` tuples (`55` European + `170` Global = `225`, `bus <= car`, `winter <= summer`, `max_limit == limit`, `mph` bounds, 3-class `motorway.urban_limit` parity), `data/laws/speed_audit_allowlist.json` documents clean-room statutory rationales for intentional non-EU `bus` divergences, and `ets2-realism audit taint` passes with `0` violations
- [x] **COACH-08**: Project and Workshop documentation (`docs/USER_GUIDE.md` §7, `README.md`, and package metadata where applicable) documents the `225/225` global Coach statutory audit, regional non-EU speed-limiter regimes, and zero-invented-winter-drop policy, passing `tests/test_docs_sync.py`

### Post-Upload Steam Web API Smoke Probe (`PROBE`)

- [x] **PROBE-01**: Pure stdlib leaf `src/ets2_realism/publish/smoke_probe.py` (`urllib.request` + `ssl.create_default_context()`, no-redirect handler, strict `https://api.steampowered.com/` allowlist, bounded response read, injectable transport/sleeper, zero new PyPI deps, preserving `publish/ -/-> {httpx, fetch}` AST DAG wall) queries `ISteamRemoteStorage/GetPublishedFileDetails/v1/` without API keys to capture pre-upload `time_updated` and poll post-upload with bounded backoff until `post_time_updated > pre_time_updated` (handling `result == 9` hidden items, HTTP `429`/5xx, timeouts, and clock-skew fallback cleanly)
- [x] **PROBE-02**: `publish/steamcmd.py` captures pre-upload `time_updated` before `steamcmd +quit` and 30s TOTP minting, runs post-upload polling only after a confirmed 5-part SteamCMD receipt (skipping on `--dry-run` / `skipped_unchanged`), attaches optional `smoke_probe: SmokeProbeResult | None = None` to `SteamCmdPublishReceipt` (`schema_version: 1` backward-compatible), warns by default without rolling back confirmed uploads, and hard-fails edition/exit code `1` only when `--strict-smoke-probe` is set
- [x] **PROBE-03**: Sanitized smoke-probe telemetry renders in `publish/workflow_summary.py` and `publish/local_sync.py` text/JSON/Markdown summaries; operators can run standalone `ets2-realism publish smoke-probe`, pass `--smoke-probe`/`--no-smoke-probe` and `--strict-smoke-probe` to `publish local-sync` and `publish steamcmd-run`, and opt-in Cloud Phase B (`phase-a-release.yml` / `workshop-spike.yml`) forwards `--smoke-probe` cleanly

### 4-Edition Local ProMods Auto-Sync (`PMSYNC`)

- [ ] **PMSYNC-01**: `publish/vdf.py::prepare_steamcmd_upload()` accepts `profile: PackageProfile = "core"` so ProMods uploads pass Offline SCS Workshop Validation under `profile="promods"` (`0` errors, `0` warnings) before staging strict 4-key update VDFs outside `contentfolder`
- [ ] **PMSYNC-02**: New `src/ets2_realism/publish/promods_sync.py` tracks ProMods Summer & Winter canonical SHA-256 hashes and ISO-week `package_version` in gitignored `state/promods_published.local.json` (added to `.gitignore` and excluded from `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`), keeping public `state/published.json` (`schema_version: 1`) strictly Vanilla+DLC Core-only
- [ ] **PMSYNC-03**: `ets2-realism publish local-sync` supports 4-edition sequential sync (`Core Summer/Winter` + `ProMods Summer 3846827813` & `ProMods Winter 3846828948`) via a CLI-injected `ProModsBuildCallback` wired from `cli/publish_cmd.py` (preserving `publish/ -/-> merge/` AST DAG wall), enforcing pairwise-distinct 4-ID validation, `require_all_packs=True` safety default (`--allow-partial-packs` escape hatch), weekly ISO-week manifest restamping + canonical hash diff-gating, and independent Core-vs-ProMods failure isolation
- [ ] **PMSYNC-04**: ProMods local sync resolves snapshots via `--snapshots-dir` → Phase A bundle `dist/snapshots/` → `--promods-only` fallback downloading rolling `snapshots-latest` via `gh release download` (all verified via `SHA256SUMS.txt` / `verify_snapshot_file()`), and synthesizes concise plain-text ProMods changenotes (packs discovered, patched country count, weekly changes, `<= 8,000` UTF-8 bytes, zero local path/username leakage)
- [ ] **PMSYNC-05**: Windows Task Scheduler / double-click launchers (`scripts/local_workshop_sync.ps1` [PS 5.1 compatible], `scripts/local_workshop_sync.cmd`) and gitignored `scripts/local_workshop_sync.local.json` support ProMods sync & strict smoke-probe settings (`-IncludeProMods` / `-SyncScope`, `-ProModsSummerItemId`, `-ProModsWinterItemId`, `-ModDir`, `-AllowPartialPacks`, `-StrictSmokeProbe`, plus env vars & JSON keys) while preserving `$forbiddenKeys` secret-rejection guards, documented in `docs/WORKSHOP_PUBLISHING.md` and `docs/CLI_REFERENCE.md`

### Python 3.14 `sysmon` Branch Coverage & v2.1.0 Release Polish (`PY314`)

- [ ] **PY314-01**: Primary CI `quality` job in `.github/workflows/ci.yml` upgrades to Python `3.14` with `COVERAGE_CORE=sysmon`, `[tool.coverage.run] branch = true` (omitting hardcoded `core = "sysmon"` in `pyproject.toml`), `--cov-branch --cov-fail-under=85`, and Python `3.14` external-CWD wheel smoke test, backed by targeted branch-gap tests keeping combined line+branch coverage comfortably above the floor (`>= 87%` target)
- [ ] **PY314-02**: Lightweight `compat-py312` job in `.github/workflows/ci.yml` runs offline `pytest` (un-instrumented, no `--cov`) and external-CWD wheel smoke test on Python `3.12`, while `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, and `basedpyright.pythonVersion = "3.12"` stay locked to prevent 3.13/3.14-only regressions
- [ ] **PY314-03**: All 3 minor v2.0 advisory items are closed with regression tests: `publish/_io.py:is_dir_junction()` & `validate/workshop.py:_is_dir_junction()` call `path.is_junction()` directly; `publish/vdf.py:_MD_ITALIC_ASTERISK_RE` preserves `*` in extension globs like `(*.sii) and (*.sui)`; and `.github/workflows/phase-a-release.yml` adds `--retry 3 --retry-delay 5 --max-time 60` to both SteamCMD `curl` downloads
- [ ] **PY314-04**: Package version bumps atomically to `2.1.0` across `pyproject.toml`, `src/ets2_realism/__init__.py`, `uv.lock` (self-version sync only, zero third-party/GPL changes), hardcoded `"1.1.0"` test assertions refactored to read `pyproject.toml` dynamically, and all `tests/test_docs_sync.py`-guarded docs synchronized to v2.1

## Future Requirements (v2.2+ / v3.0+)

Deferred to future releases. Tracked but not in current v2.1 roadmap.

### Patch Adoption & UX

- **PATCH-V2X-01**: Run `ets2-realism baseline diff` / `baseline refresh` when ETS2 `1.63+` or new map DLCs (e.g., Ireland / Coaches DLC) ship
- **UX-V3-01**: Optional standalone Windows GUI / `.exe` launcher for `compose-local` / ProMods if requested by community users

## Out of Scope

Explicitly excluded from v2.1. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| ETS2 `1.63+` baseline refresh | No new ETS2 game patch has released yet; deferred until SCS ships `1.63+` |
| Cloud GitHub Actions auto-publishing for ProMods editions | Violates Option C IP boundary & ProMods EULA (zero ProMods `.scs`/def files in Git/CI) and zero-cloud-secret account protection |
| Storing ProMods sync state inside tracked `state/published.json` | Breaks locked Vanilla-only `schema_version: 1` ledger and leaks local ProMods pack inventories into public Git history |
| Authenticated Steam Web API keys (`STEAM_WEB_API_KEY`) for smoke probing | `ISteamRemoteStorage/GetPublishedFileDetails/v1/` is public and unauthenticated for public Workshop items; avoids unnecessary secrets |
| Hard-failing local sync by default on Steam Web API CDN lag or 5xx | Must not roll back confirmed 5-part SteamCMD receipts on transient Valve Web API lag; opt-in `--strict-smoke-probe` covers strict mode |
| Copying OSM (`ODbL` / `CC BY-SA`) or Wikipedia speed tables into `data/laws/` | Violates `MIT` / `CC BY 4.0` clean-room provenance (`ETS2R-INV-LICENSE-TAINT`) |
| Inventing unverified calendar-based winter coach speed drops outside Europe | Non-European snow-belt nations rely on dynamic VSL / winter equipment rather than fixed statutory calendar drops |
| Running `--cov-branch` on the Python 3.12 compatibility CI job | CPython 3.12 lacks PEP 669 branch-arc hooks and falls back to slow `ctrace` with `no-sysmon` warnings |
| Adding new PyPI runtime/dev dependencies or relaxing `publish/` AST DAG walls | `uv.lock` already ships `cp314` wheels and stdlib `urllib.request` + CLI DI preserve every isolation wall cleanly |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| COACH-05 | Phase 15 | Complete |
| COACH-06 | Phase 15 | Complete |
| COACH-07 | Phase 15 | Complete |
| COACH-08 | Phase 15 | Complete |
| PROBE-01 | Phase 16 | Complete |
| PROBE-02 | Phase 16 | Complete |
| PROBE-03 | Phase 16 | Complete |
| PMSYNC-01 | Phase 17 | Gaps Found |
| PMSYNC-02 | Phase 17 | Gaps Found |
| PMSYNC-03 | Phase 17 | Gaps Found |
| PMSYNC-04 | Phase 17 | Gaps Found |
| PMSYNC-05 | Phase 17 | Gaps Found |
| PY314-01 | Phase 18 | Pending |
| PY314-02 | Phase 18 | Pending |
| PY314-03 | Phase 18 | Pending |
| PY314-04 | Phase 18 | Pending |

**Coverage:**
- v2.1 requirements: 16 total
- Mapped to phases: 16
- Unmapped: 0

---
*Requirements defined: 2026-12-26*
*Last updated: 2026-12-26 after v2.1 roadmap creation*
