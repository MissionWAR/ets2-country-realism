# Architecture Research — v2.1 Integration Blueprint

**Domain:** ETS2 Country Realism v2.1 (4-Edition Local ProMods Sync, Steam Web API Smoke Probe, 225/225 Global Coach Audit, Python 3.14 `sysmon` Branch Coverage & v2.1.0 Release Polish)
**Researched:** 2026-12-26
**Confidence:** HIGH (all module paths, AST DAG walls, workflow steps, and test gates verified directly against repository HEAD `v2.0`)

---

## Codebase Reality Check (Path & Count Corrections)

Before integrating v2.1 features, note four exact codebase facts verified against repository source so downstream roadmaps and plans reference real paths:

1. **AST DAG Wall Enforcement Location:** The dynamic AST DAG isolation test is `tests/test_cli_scaffold.py::test_phase5_ast_dag_isolation_walls` (there is no `tests/test_architecture_dag.py`), complemented by per-module AST purity tests in `tests/test_publish_local_sync.py`, `tests/test_publish_steamcmd.py`, `tests/test_publish_gate.py`, and `tests/test_workflow_summary.py`.
2. **ProMods Package Location:** ProMods modules live inside `src/ets2_realism/merge/` (`promods_builder.py`, `promods_discovery.py`, `promods_fuel.py`) — there is no top-level `promods/` subpackage. Crucially, `publish/` is **AST-forbidden** from importing `merge/` (and vice versa).
3. **Allowlist & Documentation Paths:** The speed-audit allowlist lives at `data/laws/speed_audit_allowlist.json` (not `data/curated/`). Repository documentation consists of `README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`, and `docs/WORKSHOP_PUBLISHING.md` (all 6 guarded by `tests/test_docs_sync.py`), plus generated `universal/description.txt` rendered by `src/ets2_realism/package/metadata.py`. There are no `docs/WORKSHOP_DESCRIPTION_*.md` or `docs/DATA_SOURCES.md` files.
4. **Remaining Coach Territories Count (`170`, not `169`):** `tests/test_coach_speed_limits.py` pins `36` Vanilla+DLC countries and `20` European ProMods territories with `1` overlap (`XK`), yielding `55` unique audited European ISO-2 codes (`AUDITED_EUROPEAN_ISO2S`). Reaching `225/225` therefore audits **`170` remaining non-European territories** (`55 + 170 = 225`).

---

## Standard Architecture

### System Overview (v2.1 Additions Highlighted with `[NEW]` / `[EXT]`)

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│                 Top-of-DAG CLI & Local Launchers (cli/, scripts/)            │
│  ┌───────────────────────────────────────┐  ┌─────────────────────────────┐  │
│  │ scripts/local_workshop_sync.{ps1,cmd} │  │ cli/publish_cmd.py [EXT]    │  │
│  │ [EXT] Core + ProMods IDs & Smoke Opts │─▶│ Wires merge.build_promods_  │  │
│  └───────────────────────────────────────┘  │ edition DI callback into    │  │
│                                             │ publish/ (preserves wall!)  │  │
│  ┌───────────────────────────────────────┐  └──────┬───────────────┬──────┘  │
│  │ cli/audit_cmd.py (SOLE audit/ caller) │         │               │         │
│  └──────────────────┬────────────────────┘         │               │         │
├─────────────────────┼──────────────────────────────┼───────────────┼─────────┤
│                     │    Orchestration Layer       │               │         │
│                     │  ┌───────────────────────────▼──────┐  ┌─────▼───────┐ │
│                     │  │          publish/ [EXT]          │  │  merge/     │ │
│                     │  │  ┌────────────────────────────┐  │  │ (NO publish │ │
│                     │  │  │ local_sync.py [EXT]        │  │  │  import!)   │ │
│                     │  │  │  ├─ Core sync (published)  │  │  │  promods_   │ │
│                     │  │  │  └─▶ promods_sync.py [NEW] │  │  │  builder.py │ │
│                     │  │  │       (DI callback only)   │  │  │  compose.py │ │
│                     │  │  ├────────────────────────────┤  │  │  policy.py  │ │
│                     │  │  │ vdf.py [EXT: profile arg]  │  │  └──────┬──────┘ │
│                     │  │  │ steamcmd.py [EXT: hooks]   │  │         │        │
│                     │  │  │   └─▶ smoke_probe.py [NEW] │  │         │        │
│                     │  │  │       (stdlib urllib leaf) │  │         │        │
│                     │  │  │ ledger.py | workflow_sum.  │  │         │        │
│                     │  │  │ _io.py [EXT: is_junction]  │  │         │        │
│                     │  │  └──────────────┬─────────────┘  │         │        │
├─────────────────────┼────────────────────┼────────────────┼─────────┼────────┤
│  Quarantined Audit  │    Offline Validation, Packaging & Registry   │        │
│  ┌──────────────────▼──┐  ┌──────────────▼─────────┐  ┌─────────────▼──────┐ │
│  │ audit/ (NO build    │  │ validate/ (profile=    │  │ registry/          │ │
│  │ consumers)          │  │ "core"|"promods"|"combo│  │  225 laws -> v1    │ │
│  │  osm_speeds.py      │  │  workshop.py / invar.  │  │  RealismSnapshot   │ │
│  │  taint.py           │  └────────────────────────┘  └──────────┬─────────┘ │
├────────────────────────┴─────────────────────────────────────────┼───────────┤
│                         Clean-Room Data & Local State            │           │
│  ┌─────────────────────────────┐  ┌──────────────────────────────▼─────────┐ │
│  │ Tracked Public State        │  │ Gitignored Local State & Config        │ │
│  │ • state/published.json      │  │ • state/promods_published.local.json   │ │
│  │   (Vanilla-only, v1)        │  │   [NEW] (ProMods SHA-256 diff ledger)  │ │
│  │ • data/laws/countries/*.json│  │ • scripts/local_workshop_sync.local.   │ │
│  │   [EXT: 170 non-EU bus]     │  │   json (local IDs, mod_dir, no secrets)│ │
│  │ • data/laws/speed_audit_    │  └────────────────────────────────────────┘ │
│  │   allowlist.json [EXT]      │                                             │
│  └─────────────────────────────┘                                             │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | v2.1 Status & Implementation |
|-----------|----------------|------------------------------|
| `publish/smoke_probe.py` | Read-only `ISteamRemoteStorage/GetPublishedFileDetails/v1/` HTTPS probe (`time_updated` pre-capture & post-upload bounded-retry verification) | **NEW** — Pure leaf inside `publish/` (stdlib `urllib.request` + `ssl` + `pydantic` only; zero `httpx`, `fetch`, `merge`, `audit`, `cli`, `logging`, or `print()`). |
| `publish/promods_sync.py` | Local ProMods Edition diff-gating, gitignored `state/promods_published.local.json` ledger, 3-tier snapshot resolution, two-pass canonical hashing, ProMods changenote synthesis, and SteamCMD dispatch via DI callback | **NEW** — Keeps `publish/local_sync.py` (already 900 LOC) clean and strictly preserves the `publish/ -/-> merge/` AST DAG wall. |
| `publish/vdf.py` | Strict 4-key VDF generation, staging, Offline SCS Validation, and plain-text changenote conversion | **MODIFIED** — Add `profile: PackageProfile = "core"` to `prepare_steamcmd_upload()` (critical: current code hardcodes `profile="core"`, which would fail ProMods validation!) + fix `_MD_ITALIC_ASTERISK_RE` (`IN-01`). |
| `publish/steamcmd.py` | Sanitized SteamCMD runner (`totp`/`config_vdf`/`cached_login`) and `SteamCmdPublishReceipt` | **MODIFIED** — Add optional `smoke_probe: SmokeProbeResult \| None = None` field to `SteamCmdPublishReceipt` (v1-compatible) and pre/post smoke-probe hooks inside `run_steamcmd_publish()` (offline default `smoke_probe=False`). |
| `publish/local_sync.py` | Unified Core + optional ProMods local Workshop sync orchestrator | **MODIFIED** — Extend `_ResolvedBundlePaths` with `snapshots_dir`, accept optional `promods_config` + `promods_builder` callback + `smoke_probe`/`strict_smoke_probe` params, expose `promods_editions` on `LocalSyncSummary`, keep `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` and `state/published.json` Vanilla-only. |
| `publish/_io.py` | Stdlib-only internal file/junction leaf for `publish/` | **MODIFIED** — Simplify `is_dir_junction()` to `return path.is_junction()` (`WR-02`, Python `>=3.12`), eliminating an untestable False branch under `--cov-branch`. |
| `publish/workflow_summary.py` | Sanitized step-summary, PR-body, and alert-issue Markdown renderers | **MODIFIED** — Render optional `receipt.smoke_probe` status/warning summary in `receipt-summary`, `pr-body`, and `alert-issue`. |
| `cli/publish_cmd.py` | Top-of-DAG CLI wiring for `publish` subcommands | **MODIFIED** — Wire `merge.build_promods_edition` DI adapter into `local-sync`, add ProMods & smoke-probe flags to `local-sync` and `steamcmd-run`, and add standalone `publish smoke-probe` diagnostic subcommand. |
| `scripts/local_workshop_sync.ps1` | Windows Task Scheduler / interactive launcher | **MODIFIED** — Support optional ProMods item IDs (`promods_summer_item_id`, `promods_winter_item_id`), `promods_mod_dir`, `include_promods`/`sync_scope`, `require_all_promods_packs`, and `smoke_probe`/`strict_smoke_probe` (PowerShell 5.1 compatible, zero secrets). |
| `data/laws/countries/*.json` + `data/laws/speed_audit_allowlist.json` | Canonical statutory traffic laws for all 225 territories (`CC BY 4.0`) | **MODIFIED** — Audit `170` remaining non-European territories' Summer & Winter Coach (`bus`) limits + `motorway.urban_limit` parity + clean-room statutory allowlist rationales. |
| `.github/workflows/{ci,phase-a-release,osm-speed-audit,workshop-spike}.yml` | CI quality, Phase A→B release, OSM audit, and sandbox spike workflows | **MODIFIED** — Primary Python `3.14` + `COVERAGE_CORE=sysmon --cov-branch` (`>= 85%`) + lightweight `compat-py312` job in `ci.yml`; mirror `curl --retry 3 --retry-delay 5 --max-time 60` in `phase-a-release.yml` (`IN-02`); opt-in `--smoke-probe` on Cloud Phase B uploads. |

---

## AST DAG Wall Verification Matrix

Every new and modified module was checked against `tests/test_cli_scaffold.py::test_phase5_ast_dag_isolation_walls` and all per-module AST tests:

| Module | Allowed Internal Imports | Forbidden Roots / Subpackages | Verification Result |
|--------|--------------------------|-------------------------------|---------------------|
| `publish/_io.py` | *(none — pure stdlib leaf)* | All internal + all third-party | **PASS** — `path.is_junction()` is stdlib `pathlib` (3.12+). |
| `publish/smoke_probe.py` **[NEW]** | *(none — leaf inside `publish/`)* | `httpx`, `openpyxl`, `logging`, `print()`, `fetch`, `merge`, `audit`, `cli`, sibling `publish.*` | **PASS** — Uses Python stdlib `urllib.request`, `urllib.parse`, `ssl`, `json`, `time`, and `pydantic`. Zero `httpx` breach! |
| `publish/vdf.py` | `package.builder`, `paths`, `publish._io`, `registry.models`, `validate.models`, `validate.workshop`, `vfs.types` | `httpx`, `openpyxl`, `logging`, `print()`, `fetch`, `merge`, `audit`, `cli` | **PASS** — `PackageProfile` lives in `validate.models` (already permitted). |
| `publish/steamcmd.py` | `publish._io`, `publish.smoke_probe`, `publish.totp`, `publish.vdf`, `registry.models` | `httpx`, `openpyxl`, `logging`, `print()`, `fetch`, `merge`, `audit`, `cli`, `publish.{ledger,release,gate,workflow_summary}` | **PASS** — `smoke_probe` is a pure leaf, so zero cyclic imports with `ledger`/`release`/`gate`/`workflow_summary`. |
| `publish/promods_sync.py` **[NEW]** | `paths`, `publish.{_io,ledger,smoke_probe,steamcmd,vdf}`, `registry.{models,snapshot}`, `sii.document`, `validate.{models,workshop}` | `httpx`, `openpyxl`, `logging`, `print()`, `fetch`, **`merge`**, `audit`, `cli` | **PASS** — **Never imports `merge/`!** Calls ProMods builder strictly through injected `ProModsBuildCallback` protocol. |
| `publish/local_sync.py` | `normalize.lockfile`, `paths`, `publish.{_io,gate,ledger,promods_sync,smoke_probe,steamcmd,vdf,workflow_summary}`, `registry.models`, `validate.{models,workshop}` | `httpx`, `openpyxl`, `logging`, `print()`, `fetch`, **`merge`**, `audit`, `cli` | **PASS** — Zero relaxation of `wall_specs["publish"]` or `test_local_sync_domain_ast_purity_and_serialization`! |
| `cli/publish_cmd.py` | `cli._common`, `merge` (`build_promods_edition`), `publish`, `registry` | `audit` (intra-`cli/` quarantine restricts `audit` strictly to `cli/audit_cmd.py`) | **PASS** — Top-of-DAG CLI already imports `merge` in `cli/package_cmd.py` and `cli/compose_cmd.py`. |

> **Opinionated Decision — Dependency Injection vs Relaxing the `publish/ -> merge/` AST Wall:**
> **Keep `wall_specs["publish"] = frozenset({"fetch", "merge", "audit"})` 100% intact** and inject `merge.build_promods_edition` from `cli/publish_cmd.py` via a typed `ProModsBuildCallback` protocol in `publish/promods_sync.py`. Relaxing the wall would couple publishing orchestration to VFS archive scanning and force `tests/test_publish_local_sync.py` to construct ProMods archives for orchestration tests. With DI, `publish/` remains strictly independent of VFS/ProMods archive parsing, matches the existing `cli/baseline_cmd.py::_run_verify_build_smoke` and `SubprocessRunner` DI conventions, and keeps unit tests fast and deterministic.

---

## Recommended Project Structure (New vs Modified Files)

```text
src/ets2_realism/
├── __init__.py                         # [MOD] Fallback __version__ = "2.1.0"
├── publish/
│   ├── __init__.py                     # [MOD] Re-export new smoke_probe & promods_sync symbols (RUF022 order)
│   ├── _io.py                          # [MOD] Advisory WR-02: return path.is_junction()
│   ├── smoke_probe.py                  # [NEW] Stdlib HTTPS ISteamRemoteStorage/GetPublishedFileDetails probe
│   ├── promods_sync.py                 # [NEW] Local ProMods ledger, snapshot resolution, 2-pass hash & sync
│   ├── vdf.py                          # [MOD] profile: PackageProfile = "core" + Advisory IN-01 glob regex fix
│   ├── steamcmd.py                     # [MOD] Optional smoke_probe receipt field + pre/post probe hooks
│   ├── local_sync.py                   # [MOD] Integrate ProMods sync & smoke probe; keep Core state/git isolated
│   └── workflow_summary.py             # [MOD] Render smoke_probe status/warnings in receipt/PR/alert summaries
├── package/
│   └── metadata.py                     # [MOD] Update Coach description highlight for global 225/225 coverage
└── cli/
    └── publish_cmd.py                  # [MOD] Wire merge.build_promods_edition callback, new flags, `smoke-probe`

data/laws/
├── countries/*.json                    # [MOD] 170 remaining non-EU territories Coach (bus) + motorway.urban_limit
└── speed_audit_allowlist.json          # [MOD] Clean-room statutory rationales for audited non-EU bus limits

scripts/
└── local_workshop_sync.ps1             # [MOD] Optional ProMods & smoke-probe params/config (PS 5.1 safe)

.github/workflows/
├── ci.yml                              # [MOD] Python 3.14 primary (sysmon --cov-branch >=85%) + compat-py312 job
├── phase-a-release.yml                 # [MOD] Python 3.14 + Advisory IN-02 curl retry flags + --smoke-probe
├── osm-speed-audit.yml                 # [MOD] Python 3.14 alignment
└── workshop-spike.yml                  # [MOD] Python 3.14 alignment

.gitignore                              # [MOD] Add state/promods_published.local.json
pyproject.toml                          # [MOD] version = "2.1.0", [tool.coverage.run] branch = true
uv.lock                                 # [MOD] Refresh self-package version to 2.1.0 (0 new PyPI deps)

docs/ & root docs/
├── README.md, CONTRIBUTING.md          # [MOD] 2.1.0, global 225/225 Coach, Python 3.14 branch coverage, 4-ed sync
├── docs/USER_GUIDE.md                  # [MOD] §7 global Coach policy + 2.1.0 wheel version
├── docs/CLI_REFERENCE.md               # [MOD] Synced with build_parser() (`smoke-probe`, new flags, 2.1.0)
├── docs/ARCHITECTURE.md                # [MOD] Document smoke_probe.py, promods_sync.py, 3.14 branch coverage
└── docs/WORKSHOP_PUBLISHING.md         # [MOD] 4-edition local sync, local ledger, smoke probe runbook

tests/
├── test_publish_smoke_probe.py         # [NEW] Offline transport, retry, TOTP-order, strict/warn & CLI tests
├── test_publish_promods_sync.py        # [NEW] Local ledger, DI callback, snapshot fallback, git isolation tests
├── test_publish_local_sync.py          # [MOD] 4-edition orchestration, ps1 ProMods/smoke-probe tests
├── test_publish_steamcmd.py            # [MOD] Advisory IN-01 glob regex tests, receipt smoke_probe invariants
├── test_coach_speed_limits.py          # [MOD] Pin all 225/225 territories + global motorway.urban_limit parity
├── test_license_taint_gate.py          # [MOD] Verify all 225 law files & expanded allowlist pass zero-taint
├── test_publish_workflow.py            # [MOD] Verify 3.14 + compat-py312 CI jobs & phase-a-release curl retries
├── test_docs_sync.py                   # [MOD] Update `branch = true`, 2.1.0, and new doc tokens
├── test_wheel_packaging.py             # [MOD] EXPECTED_VERSION = "2.1.0"
└── test_paths_discovery.py             # [MOD] Version assertions = "2.1.0"
```

---

## Architectural Patterns & Detailed Designs

### Pattern 1: 4-Edition Local ProMods Sync & Gitignored Local Ledger Isolation

**What:** Extend `ets2-realism publish local-sync` so a single local Friday command syncs **Core Summer + Core Winter** (using public `state/published.json`) AND optionally **ProMods Summer (`3846827813`) + ProMods Winter (`3846828948`)** (using gitignored `state/promods_published.local.json`), while keeping the public repo 100% free of ProMods metadata, hashes, or item IDs.

**Key Invariants:**
1. **Strict Ledger Separation:**
   - Public `state/published.json` stays `schema_version: 1`, Vanilla+DLC 36-country Core only, tracked in Git.
   - Local `state/promods_published.local.json` is listed in `.gitignore` and validated by a containment guard refusing `promods_state_path.resolve() == state_path.resolve()` or `promods_state_path.name == "published.json"`.
   - `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` (`("state/published.json", "state/prices.lock.json", "CHANGELOG_SUMMER.md", "CHANGELOG_WINTER.md")`) is **NEVER modified** — `--git-commit` / `--git-push` can never stage or commit `state/promods_published.local.json` or ProMods artifacts.
2. **Local ProMods Ledger Schema (`state/promods_published.local.json`):**
   ```python
   class LocalProModsEditionState(BaseModel):
       model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

       anchor_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
       baseline_game_version: str = Field(min_length=1)
       country_count: int = Field(ge=1)
       vanilla_country_count: int = Field(ge=1)
       promods_country_count: int = Field(ge=0)
       file_count: int = Field(ge=1)
       package_version: str = Field(min_length=1)
       payload_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
       snapshot_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
       packs_discovered: list[str] = Field(default_factory=list)
       pm_fuel_modules_emitted: list[str] = Field(default_factory=list)

   class LocalProModsLedger(BaseModel):
       model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

       schema_version: Literal[1] = 1
       editions: dict[Season, LocalProModsEditionState] = Field(default_factory=dict)
   ```
   Because `LocalProModsEditionState` exposes `payload_sha256` and `package_version`, it works cleanly with `resolve_next_package_version()` (accepting a `Protocol` or converting via helper) and reuses `compute_workshop_canonical_sha256()` (which strips `package_version` to `"__CANONICAL__"` via `SiiDocument`)!
3. **ProMods Snapshot Input Resolution (Verified Against `phase-a-release.yml`):**
   `.github/workflows/phase-a-release.yml` (lines 239–253) **already uploads `dist/snapshots/`** (`realism-snapshot-summer.json`, `realism-snapshot-winter.json`, `SHA256SUMS.txt`) inside `phase-a-release-bundle`.
   Resolution precedence for ProMods builds:
   1. Explicit `--snapshots-dir <dir>` (operator override; verified against `<dir>/SHA256SUMS.txt` when present or required)
   2. `bundle_paths.snapshots_dir` (`dist/snapshots/` or `<bundle>/snapshots/` inside the downloaded/local `phase-a-release-bundle`, checked for symlinks/junctions via `_assert_safe_bundle_path()` and verified via `verify_snapshot_file()`)
   3. Fallback `gh release download snapshots-latest --pattern 'realism-snapshot-*.json' --pattern 'SHA256SUMS.txt' --dir <ephemeral_root>/snapshots --clobber` (used when running `--sync-scope promods` standalone without a Core Phase A bundle, always verified via `verify_snapshot_file(..., checksums_path=SHA256SUMS.txt)`).
4. **Fast Two-Pass Version Stamping Without Re-Mounting ProMods Archives Twice:**
   ProMods archives are multi-gigabyte `.scs` files. Instead of calling `build_promods_edition()` twice per edition:
   - Pass 1: Call injected `promods_builder(edition, out_dir=ephemeral_root / "promods", snapshot_path=..., checksums_path=..., package_version=initial_version, ...)` -> yields validated `workshop_dir` (`profile="promods"`).
   - Compute `canonical_sha256 = compute_workshop_canonical_sha256(workshop_dir)` and call `resolve_next_package_version(prev_pm_state, canonical_sha256, build_date, game_version_prefix=...)`.
   - If `not force and not changed`: record `skipped_unchanged` and skip upload!
   - If `final_version != initial_version`: surgically restamp `package_version` in `workshop_dir / "universal/manifest.sii"` via `SiiDocument.parse()` + `update_attribute_value()` + `write_bytes_atomic()`, assert `compute_workshop_canonical_sha256(workshop_dir) == canonical_sha256`, and re-validate via `validate_workshop_package(workshop_dir, baseline_dir=..., profile="promods")`! (Saves full ProMods `.scs` re-scan while guaranteeing bit-identical canonical hash and passing Offline SCS Validation.)
5. **Staging & Validation Fix in `publish/vdf.py`:**
   `prepare_steamcmd_upload()` currently hardcodes `validate_workshop_package(..., profile="core")` at line 461. Adding `profile: PackageProfile = "core"` lets ProMods call `prepare_steamcmd_upload(..., profile="promods")` so `ETS2R-INV-COUNTRY-COUNT` and ProMods invariants validate cleanly instead of failing on `> 36` countries!
6. **Sync Scope & CLI Ergonomics:**
   - `--sync-scope {core,promods,all}` (default `"core"` when ProMods flags/IDs are omitted for 100% backwards compatibility with existing `local-sync` scripts and tests; or `"all"` when `--include-promods` / `--sync-scope all` is passed).
   - Dedicated ProMods flags on `publish local-sync`: `--include-promods` / `--sync-scope`, `--promods-summer-item-id` (`STEAM_PROMODS_SUMMER_ITEM_ID`), `--promods-winter-item-id` (`STEAM_PROMODS_WINTER_ITEM_ID`), `--promods-mod-dir`, `--promods-state` (default `state/promods_published.local.json`), `--snapshots-dir`, `--require-all-promods-packs`.
   - Anomaly Gate behavior: Core anomaly gate (`evaluate_publish_anomaly_gate()`) still gates the entire 4-edition run when running Core + ProMods (`sync_scope == "all"`); if Core gate blocks (exit `2`), neither Core nor ProMods uploads execute (preventing publishing stale/corrupt fuel prices to ProMods!). Under standalone `--sync-scope promods --snapshots-dir ...` (no Core bundle), ProMods relies on `verify_snapshot_file()` + `validate_workshop_package(..., profile="promods")`.
   - Changenote for ProMods: synthesized cleanly in `publish/promods_sync.py` from `RealismSnapshot` metadata + discovered packs (`EU + TGS + ME + MA`), `countries_patched`, `pm_fuel_modules_emitted`, and optional Core changelog highlights (capped at `<= 8,000` UTF-8 bytes by `format_plain_text_changenote()`), never touching public `CHANGELOG_{SUMMER,WINTER}.md`.

---

### Pattern 2: Read-Only Steam Web API Smoke Probe (`PUB-V2X-01`)

**What:** Verify after `workshop_build_item` that Steam's public Workshop backend actually committed the update by comparing `time_updated` from `ISteamRemoteStorage/GetPublishedFileDetails/v1/` before vs after upload.

**Why a Pure Stdlib Leaf (`src/ets2_realism/publish/smoke_probe.py`):**
- `publish/` is AST-forbidden from importing `httpx` and `fetch`.
- `GetPublishedFileDetails/v1/` is a single unauthenticated `POST` (`application/x-www-form-urlencoded`, body `itemcount=1&publishedfileids[0]=<id>`), trivially served by stdlib `urllib.request.Request` + `ssl.create_default_context()` with a no-redirect handler and bounded 64 KiB chunked response read (`MAX_SMOKE_PROBE_RESPONSE_BYTES = 1 MiB`)!
- Zero new PyPI dependencies; zero AST DAG modifications; injectable `transport: SteamWebApiPostTransport` callable (`(url, form_data, timeout) -> tuple[int, bytes]`) makes offline unit tests deterministic and instantaneous.

**Exact Hook Timing (Critical for 30s TOTP Safety!):**

```text
run_steamcmd_publish(..., smoke_probe=True, strict_smoke_probe=False)
  │
  ├─ 1. Validate inputs + pre-run VDF publishedfileid check
  ├─ 2. [HOOK A: PRE-UPLOAD CAPTURE]  <-- BEFORE +quit & BEFORE 30s TOTP mint!
  │     POST GetPublishedFileDetails/v1/ (1 attempt, timeout=10s)
  │     -> captures pre_time_updated (int | None) + upload_started_epoch = int(clock())
  │     -> on network/hidden-item error: records pre_probe_note, NEVER aborts upload
  ├─ 3. steamcmd +quit bootstrap
  ├─ 4. mint_steam_totp() (if auth_mode == "totp")  <-- untouched 30s window!
  ├─ 5. steamcmd +runscript (workshop_build_item)
  ├─ 6. finally: shred runscript & config.vdf
  ├─ 7. Evaluate 5-part SteamCMD receipt proof (steamcmd_ok)
  ├─ 8. [HOOK B: POST-UPLOAD VERIFY]  <-- ONLY if steamcmd_ok == True
  │     Poll GetPublishedFileDetails/v1/ (max_attempts=4, backoff=[2, 5, 10]s)
  │     Verify: response.result == 1 AND response.publishedfileid == expected
  │     AND (post_time_updated > pre_time_updated if pre_time_updated is not None
  │          else post_time_updated >= upload_started_epoch - 60)
  └─ 9. Attach SmokeProbeResult to SteamCmdPublishReceipt:
        - verified == True  -> status="verified", receipt.ok stays True
        - verified == False & strict == False -> status="warn_*" (warn-by-default!),
            receipt.ok stays True so ledger advances; warning emitted in summary
        - verified == False & strict == True  -> status="failed_*",
            receipt.ok = False, error_summary = "Strict smoke probe failed: ..."
            (blocks ledger advance & returns exit_code=1!)
```

**Data Model (`SmokeProbeResult`):**
```python
SmokeProbeStatus = Literal[
    "verified",
    "warn_not_advanced",
    "warn_not_found_or_private",
    "warn_http_error",
    "failed_not_advanced",
    "failed_not_found_or_private",
    "failed_http_error",
]

class SmokeProbeResult(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    publishedfileid: int = Field(gt=0)
    status: SmokeProbeStatus
    verified: bool
    strict: bool = False
    attempts: int = Field(ge=0)
    pre_time_updated: int | None = Field(default=None, ge=0)
    post_time_updated: int | None = Field(default=None, ge=0)
    api_result_code: int | None = None
    detail: str | None = None
```

**Offline-Safe Defaulting Across Layers:**
- `run_steamcmd_publish()` & `run_local_workshop_sync()`: default `smoke_probe: bool = False` so all 1,053 existing offline unit tests stay 100% network-free without changes.
- CLI `ets2-realism publish local-sync`: `--smoke-probe` / `--no-smoke-probe` (`BooleanOptionalAction`, default `True` on real uploads, automatically skipped on `--dry-run`) + `--strict-smoke-probe`.
- CLI `ets2-realism publish steamcmd-run`: opt-in `--smoke-probe` (default `False`, preserving hidden `visibility: 2` `workshop-spike.yml` runs) + `--strict-smoke-probe`. In `.github/workflows/phase-a-release.yml`, Cloud Phase B `publish-workshop-{summer,winter}` steps pass `--smoke-probe` (warn-by-default) for public Core editions.
- Standalone CLI `ets2-realism publish smoke-probe --publishedfileid <id> [--min-time-updated <ts>] [--json]`.
- `publish/workflow_summary.py`: include compact `smoke_probe=<status> (pre=.. -> post=..)` on receipt bullets and `render_publish_receipt_step_summary_markdown()` (sanitized via `_sanitize_markdown_inline`, zero raw HTTP body dumps!).

---

### Pattern 3: Full 225/225 Global Coach (`bus`) Audit Integration

**What:** Audit Summer & Winter statutory M3 Class III touring-coach (`bus`) speed limits and `motorway.urban_limit` parity across all **`170` remaining non-European territories** (`225 - 55 = 170`), organized in logical regional waves:
1. **ProMods Non-EU Packs (Highest In-Game Priority):**
   - **ProMods Middle East:** `IL`, `JO`, `LB`, `SY`, `IQ`, `EG`, `SA`, `PS` (+ overlap check with `CY`/`TR` already audited)
   - **ProMods Maghreb:** `MA`, `DZ`, `TN`, `LY`, `EH`, `MR`
   - **ProMods The Great Steppe:** `KZ`, `UZ`, `TM`, `KG`, `TJ`, `AF`, `AZ`, `AM`, `IR`, `CN`, `MN`
2. **Global Map-Combo Regions (`compose-local`):**
   - East / South / Southeast Asia (`JP`, `KR`, `TW`, `HK`, `MO`, `ID`, `MY`, `TH`, `VN`, `PH`, `SG`, `IN`, `PK`, `BD`, `LK`, `NP`, etc.)
   - Americas (`US`, `CA`, `MX`, `BR`, `AR`, `CL`, `CO`, `PE`, `UY`, `PY`, `EC`, `BO`, `VE`, Central America & Caribbean, including `mph` territories!)
   - Sub-Saharan Africa (`ZA`, `NG`, `KE`, `ET`, `GH`, `TZ`, `MA`/`NA`/`BW`, etc.)
   - Oceania & Atlantic/Pacific territories (`AU`, `NZ`, `FJ`, `PG`, `GL`, etc.)

**Propagation Across Pipeline Layers (Zero Schema Breaks):**
- `data/laws/countries/<iso2>.json`: Update `summer.speed_limits.bus`, `winter.speed_limits.bus`, `motorway.urban_limit` across `car`/`truck`/`bus` where statutory urban motorway parity applies (note: `ma.json` and `kz.json` currently have `motorway.urban_limit: 60` while `motorway.limit` is 90–140, matching the exact pre-audit pattern fixed in Phase 12 for European ProMods!), `statutory_notes`, and clean-room `sources` (primary national highway codes only — zero OSM/Wikipedia-copy/CC BY-SA taint!).
- `data/laws/speed_audit_allowlist.json`: Add clean-room `bus` statutory rationales for any intentional divergence from OSM `maxspeed:coach` defaults (strictly checked by `audit/taint.py` & `ETS2R-INV-LICENSE-TAINT`).
- `registry/snapshot.py`: Automatically compiles all 225 countries into `RealismSnapshot` (`schema_version: 1` unchanged).
- `package/` (Core Vanilla+DLC): **Zero Core payload change** (`36` Vanilla+DLC countries already audited in Phase 12); `publish/release.py` & `publish/ledger.py` automatically advance `snapshot_sha256` via `snapshot_only_advanced_editions` without needlessly bumping Core `package_version`!
- `merge/promods_builder.py` & `merge/compose.py`: Automatically consume updated `RealismSnapshot` v1 through `merge/policy.py::apply_speed_limits_policy()` (enforcing `imperial_units` parity and preserving `train`/`tram` rail blocks).
- `tests/test_coach_speed_limits.py`: Keep `VANILLA_36_ISO2S` (36), `PROMODS_EU_20_ISO2S` (20), and `AUDITED_EUROPEAN_ISO2S` (55) untouched for backwards compatibility; add regional ISO-2 constants + `PINNED_GLOBAL_BUS_SUMMER` / `PINNED_GLOBAL_BUS_WINTER_OVERRIDES` covering all **225/225** territories, plus global `motorway.urban_limit` parity and `mph <= 75` assertions!
- `tests/test_license_taint_gate.py`: Extend `test_coach_allowlist_and_audited_european_laws_pass_license_taint_gate` (or add a 225-country companion check) confirming zero taint across all 225 files and allowlist.
- `package/metadata.py`, `docs/USER_GUIDE.md` §7, `README.md`: Update Coach policy summary copy from "55 European territories" to "all 225 registry territories" while preserving `tests/test_docs_sync.py` assertions (`len(table_rows) <= 15` in `USER_GUIDE.md` §7, single concise Coach bullet in `README.md`).

---

### Pattern 4: Three v2.0 Advisories, Python 3.14 `sysmon` Branch Coverage & `2.1.0` Release Polish

1. **Advisory 1 (`WR-02` — `src/ets2_realism/publish/_io.py:17-20`):**
   - Replace `is_junction = getattr(path, "is_junction", None); return bool(is_junction()) if callable(is_junction) else False` with `return path.is_junction()`.
   - Bonus: eliminates a permanently dead `else False` branch under Python 3.14 `--cov-branch` while staying 100% compatible with `monkeypatch.setattr(Path, "is_junction", ...)` in `tests/test_publish_ledger.py` and `tests/test_publish_steamcmd.py`. (Optional consistency cleanup: `validate/workshop.py:86-87` and `vfs/dir_archive.py:25-26` have the same `getattr` guard and can be simplified simultaneously for cleaner branch coverage.)
2. **Advisory 2 (`IN-01` — `src/ets2_realism/publish/vdf.py:40-42`):**
   - Update `_MD_ITALIC_ASTERISK_RE` so opening `*` refuses extension globs (`*.sii`, `(*.sii)`, `*.sii, *.sui`):
     ```python
     _MD_ITALIC_ASTERISK_RE: Final[re.Pattern[str]] = re.compile(
         r"(?<![\w/\\*])\*(?=\S)(?!\.[A-Za-z0-9_])([^*\n]+?)(?<=\S)\*(?![\w/*\\])"
     )
     ```
   - Preserves `(*.sii) and (*.sui)` and `*.sii, *.sui` verbatim while still stripping `*emphasis*`, `(*italic*)`, and `*v2.1*`. Add parametrized regression tests in `tests/test_publish_steamcmd.py`.
3. **Advisory 3 (`IN-02` — `.github/workflows/phase-a-release.yml:346,499`):**
   - Add `--retry 3 --retry-delay 5 --max-time 60` to both `curl -fsSL` SteamCMD tarball downloads in `publish-workshop-summer` and `publish-workshop-winter` (matching `workshop-spike.yml:142`) and assert both in `tests/test_publish_workflow.py`.
4. **Python 3.14 `sysmon` Branch Coverage (`COV-V2X-01`) & Python 3.12 Compat CI Job:**
   - **Verified lockfile readiness:** `uv.lock` already pins `coverage == 7.17.3` (native CPython 3.14 PEP 669 `BRANCH_LEFT`/`BRANCH_RIGHT` `sysmon` support) and already contains `86` `cp314` binary wheels.
   - **`pyproject.toml`:**
     - Bump `version = "2.1.0"` (and `src/ets2_realism/__init__.py` fallback `"2.1.0"`).
     - Keep `requires-python = ">=3.12"`, `[tool.ruff] target-version = "py312"`, and `[tool.basedpyright] pythonVersion = "3.12"` strictly unchanged so Python 3.12 runtime compatibility is enforced statically.
     - Flip `[tool.coverage.run]` from `branch = false` to `branch = true` (retaining `core = "sysmon"`).
   - **`.github/workflows/ci.yml` 2-Job Topology:**
     - **`quality` (Python 3.14):** `python-version: "3.14"`, `ruff check`, `ruff format --check`, `basedpyright`, `COVERAGE_CORE=sysmon uv run pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail`, `audit taint`, offline wheel build + `/tmp` external-CWD wheel smoke on `--python 3.14`.
     - **`compat-py312` (Python 3.12):** `runs-on: ubuntu-latest`, `timeout-minutes: 10`, `persist-credentials: false`, `python-version: "3.12"`, `uv sync --locked`, un-instrumented `uv run pytest -q -m "not live_network and not local_ets2 and not local_promods"` (no `--cov`, avoiding Python 3.12 `sysmon` branch fallback while proving full 3.12 compatibility).
   - **Other workflows (`phase-a-release.yml`, `osm-speed-audit.yml`, `workshop-spike.yml`):** Upgrade `python-version: "3.14"` for uniform CI caching and runtime parity.
   - **Version & Coverage Doc/Test Sync:** Update `tests/test_wheel_packaging.py` (`EXPECTED_VERSION = "2.1.0"`), `tests/test_paths_discovery.py`, `tests/test_docs_sync.py` (`"branch = true"`, `"Python 3.14"`), `tests/test_publish_workflow.py`, `README.md`, `CONTRIBUTING.md`, `docs/ARCHITECTURE.md`, `docs/CLI_REFERENCE.md`, `docs/USER_GUIDE.md`, and `docs/WORKSHOP_PUBLISHING.md`.

---

## Data Flow

### 4-Edition Local Workshop Sync Flow (`ets2-realism publish local-sync --include-promods`)

```text
[Operator / Task Scheduler]
    │  scripts/local_workshop_sync.ps1
    │  (reads gitignored scripts/local_workshop_sync.local.json — zero secrets)
    ▼
[cli/publish_cmd.py::_handle_publish_local_sync]
    │  Injects ProModsBuildCallback -> merge.build_promods_edition()
    ▼
[publish/local_sync.py::run_local_workshop_sync]
    ├─ 1. Acquire Phase A bundle (explicit --bundle-dir OR `gh run download`)
    ├─ 2. Resolve bundle paths (workshop/{summer,winter}, snapshots/, changelogs/, prices.lock.json)
    ├─ 3. Offline-validate Core Summer/Winter + evaluate publish anomaly gate (exit 2 blocks ALL 4 editions)
    ├─ 4. For each targeted Core edition (summer, winter):
    │     ├─ Canonical SHA-256 diff vs public `state/published.json` (skip if unchanged & not --force)
    │     ├─ prepare_steamcmd_upload(..., profile="core") -> strict 4-key VDF outside contentfolder
    │     └─ run_steamcmd_publish(auth_mode="cached_login", smoke_probe=True):
    │           ├─ [PRE]  publish/smoke_probe.py -> GetPublishedFileDetails (capture pre_time_updated)
    │           ├─ [RUN]  steamcmd +quit -> steamcmd +runscript -> shred -> 5-part receipt proof
    │           └─ [POST] publish/smoke_probe.py -> poll time_updated > pre_time_updated (bounded retries)
    ├─ 5. Finalize public `state/published.json`, `state/prices.lock.json`, `CHANGELOG_{SUMMER,WINTER}.md`
    │     (opt-in `--git-commit`/`--git-push` strictly filtered by LOCAL_SYNC_ALLOWLISTED_GIT_FILES)
    └─ 6. If ProMods enabled -> [publish/promods_sync.py::run_local_promods_sync]
          ├─ Resolve snapshots (--snapshots-dir > bundle dist/snapshots/ > `gh release download snapshots-latest`)
          ├─ Verify snapshots via verify_snapshot_file(..., checksums_path=SHA256SUMS.txt)
          ├─ For each targeted ProMods edition (summer=3846827813, winter=3846828948):
          │   ├─ Call injected ProModsBuildCallback -> ephemeral workshop/promods-{edition}/
          │   ├─ Canonical SHA-256 diff vs gitignored `state/promods_published.local.json`
          │   ├─ Restamp manifest.sii package_version if bumped + verify SHA-256 + validate(profile="promods")
          │   ├─ prepare_steamcmd_upload(..., profile="promods") -> strict 4-key VDF
          │   └─ run_steamcmd_publish(auth_mode="cached_login", smoke_probe=True) [PRE -> RUN -> POST]
          └─ Selectively update gitignored `state/promods_published.local.json` (NEVER touched by git!)
```

---

## Anti-Patterns to Avoid

1. **Punching a Hole in `wall_specs["publish"]` to Import `merge/`:** Never add `merge` to `publish/` imports. Inject `merge.build_promods_edition` from `cli/publish_cmd.py` via a small `ProModsBuildCallback` protocol so `publish/` stays decoupled from VFS archive scanning.
2. **Using `httpx` in `publish/smoke_probe.py`:** `publish/` is AST-barred from importing `httpx` (`online_third_party`). Use Python stdlib `urllib.request` + `ssl.create_default_context()` with an injectable transport callable.
3. **Writing ProMods State into `state/published.json`:** Public `state/published.json` is `schema_version: 1` Vanilla-only and committed to GitHub. Putting ProMods hashes, pack lists, or item IDs into `state/published.json` breaks schema v1 compatibility and leaks local ProMods configuration into public PRs.
4. **Running Pre-Upload Smoke Probe After TOTP Minting:** In `auth_mode="totp"`, a slow HTTP request to `api.steampowered.com` after `mint_steam_totp()` could exhaust the 30-second TOTP validity window. Always capture pre-upload `time_updated` **before** `steamcmd +quit` and **before** `mint_steam_totp()`.
5. **Hardcoding `profile="core"` in `publish/vdf.py`:** Staging a ProMods package through `prepare_steamcmd_upload()` without adding `profile: PackageProfile = "core"` will fail Offline SCS Validation on `ETS2R-INV-COUNTRY-COUNT` (`> 36` countries).
6. **Hard-Failing on Hidden-Item (`visibility: 2`) Smoke Probes by Default:** Unauthenticated `GetPublishedFileDetails/v1/` cannot read private/hidden items (`result: 9`). Keep smoke probe **warn-by-default** and require explicit `--strict-smoke-probe` to fail uploads.
7. **Flipping `branch = true` Without Testing Combined Branch Coverage Floor:** Branch coverage percentages are strictly lower than line-only coverage (`91.56%` line coverage typically lands ~3–6 pp lower with branch arcs included). Run Python 3.14 `--cov-branch` last after all v2.1 code lands and close any module gaps to stay comfortably `>= 85%`.

---

## Suggested Phase Build Order (Dependency-Ordered)

| Order | Phase | Scope | Dependency Rationale |
|-------|-------|-------|----------------------|
| **1** | **Phase 15: Global 225/225 Coach (`bus`) Audit** | Audit `170` remaining non-EU territories (Wave 1: ProMods ME/MA/TGS; Wave 2: Asia/Americas/Africa/Oceania), `motorway.urban_limit` parity, `data/laws/speed_audit_allowlist.json` rationales, `tests/test_coach_speed_limits.py` (225/225 pin), taint check, `metadata.py` & `USER_GUIDE.md` §7 / `README.md`. | Pure data + test + doc scope with zero `publish/` or CI code coupling. Landing first ensures snapshots built and tested in Phase 17 already carry verified ME/MA/TGS Coach limits. |
| **2** | **Phase 16: Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`)** | New stdlib leaf `publish/smoke_probe.py`, `SteamCmdPublishReceipt.smoke_probe` field, pre/post hooks in `publish/steamcmd.py`, `publish/local_sync.py` & `publish/workflow_summary.py` wiring, `publish smoke-probe` CLI + flags on `steamcmd-run`/`local-sync`, opt-in `--smoke-probe` in `phase-a-release.yml`. | Must precede Phase 17 so 4-edition ProMods local sync inherits pre/post `time_updated` smoke verification cleanly through `run_steamcmd_publish()` with zero rework. |
| **3** | **Phase 17: 4-Edition Local ProMods Sync** | `publish/vdf.py` `profile` param, new `publish/promods_sync.py` (gitignored `state/promods_published.local.json`, 3-tier snapshot resolution, restamp-and-verify, DI `ProModsBuildCallback`), `publish/local_sync.py` integration, `cli/publish_cmd.py` `merge.build_promods_edition` wiring, `scripts/local_workshop_sync.ps1`, `.gitignore`, `WORKSHOP_PUBLISHING.md` & `CLI_REFERENCE.md`. | Depends on Phase 16 (smoke probe hooks) and leverages Phase 15 (audited ME/MA/TGS snapshots). Preserves all AST DAG walls intact. |
| **4** | **Phase 18: Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish** | Close 3 v2.0 advisories (`_io.py` `is_junction()`, `vdf.py` glob-italic regex, `phase-a-release.yml` `curl` retries), flip `[tool.coverage.run] branch = true`, upgrade CI to Python 3.14 (`--cov-branch >= 85%`) + `compat-py312` job, align remaining workflows to 3.14, bump `pyproject.toml`/`__init__.py`/`uv.lock` to `2.1.0`, and sync all docs/tests. | Runs **last** so Python 3.14 `sysmon` branch coverage measures the entire v2.1 surface (`smoke_probe.py` + `promods_sync.py` + updated `local_sync.py`) and catches any branch-coverage shortfalls before tagging `v2.1.0`. |

---

## Sources

- `tests/test_cli_scaffold.py` (`test_phase5_ast_dag_isolation_walls`, `test_paths_module_is_stdlib_only_leaf`)
- `src/ets2_realism/publish/{local_sync,steamcmd,vdf,ledger,release,workflow_summary,_io}.py`
- `src/ets2_realism/merge/{promods_builder,promods_discovery}.py`
- `src/ets2_realism/cli/{publish_cmd,package_cmd,compose_cmd,__init__}.py`
- `src/ets2_realism/validate/workshop.py`
- `.github/workflows/{ci,phase-a-release,osm-speed-audit,workshop-spike}.yml`
- `scripts/local_workshop_sync.{ps1,cmd}`, `pyproject.toml`, `uv.lock`, `.gitignore`
- `tests/{test_coach_speed_limits,test_docs_sync,test_license_taint_gate,test_publish_local_sync,test_publish_steamcmd,test_publish_gate,test_publish_workflow}.py`
- `.planning/PROJECT.md`, `.planning/milestones/v2.0-MILESTONE-AUDIT.md`

---
*Architecture research for: ETS2 Country Realism v2.1*
*Researched: 2026-12-26*
