# Architecture Research: ETS2 Country Realism v2.0 Integration

**Domain:** ETS2 `1.62+` clean-room data pipeline, mod compiler, SteamCMD Workshop CD, and game-patch drift tooling (`ets2_realism`)
**Researched:** 2026-12-13
**Confidence:** HIGH (grounded in direct inspection of `src/ets2_realism/`, `tests/`, `.github/workflows/`, `pyproject.toml`, SCS Modding Wiki Workshop Uploader docs, and Valve Steamworks `workshop_build_item` VDF specifications)

---

## Standard Architecture

### System Overview (v2.0 Target Architecture)

v2.0 preserves the existing 12-subpackage AST-enforced DAG, `paths.py` stdlib-only leaf, `audit/` quarantine (`cli/audit_cmd.py` sole importer), zero-heredoc SHA-pinned GitHub Actions rules, and sibling `_ets2_realism_data` Hatchling wheel packaging. Every v2.0 capability slots into an existing architectural tier with zero new top-level subpackages and zero DAG wall relaxations.

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│                 Top-of-DAG CLI & GitHub Actions Layer                        │
│  `src/ets2_realism/cli/` (`baseline_cmd.py`, `publish_cmd.py`, `audit_cmd`)  │
│  `.github/workflows/ci.yml`                (read-only, zero Steam secrets)   │
│  `.github/workflows/osm-speed-audit.yml`   (read-only + issues:write)        │
│  `.github/workflows/workshop-spike.yml`    [NEW] PUB-V2-02 hidden-item spike │
│  `.github/workflows/phase-a-release.yml`   [MOD] Phase A->B multi-job graph  │
├────────────────────────┬──────────────────────┬──────────────────────────────┤
│   Baseline Refresh     │  Quarantined Audit   │  Phase A + Phase B Publish   │
│   Orchestration        │  `cli/audit_cmd.py`  │  `publish/release.py`        │
│   `cli/baseline_cmd`   │  (SOLE audit import) │  `publish/gate.py`     [NEW] │
│   (cross-layer checks) │  `audit/osm_speeds`  │  `publish/steamcmd.py` [NEW] │
│                        │  (+ coach tag audit) │  `publish/ledger.py`   [MOD] │
│                        │                      │  `publish/workflow_summary`  │
└───────────┬────────────┴──────────┬───────────┴──────────────┬───────────────┘
            │                       │                          │
            ▼                       ▼                          ▼
┌─────────────────────┐  ┌──────────────────────┐  ┌───────────────────────────┐
│ Core Packager &     │  │ Offline SCS Validator│  │ Merge & Combo Composer    │
│ Zero-DDS Totems     │  │ `validate/`          │  │ `merge/policy.py`         │
│ `package/`          │  │ (already validates   │  │ (already patches `bus`    │
│ (`synthesize.py`    │  │  `universal/` AND    │  │  across ProMods & Combo)  │
│  already emits bus) │  │  `universal.zip`!)   │  │                           │
└───────────┬─────────┘  └──────────┬───────────┘  └───────────┬───────────────┘
            │                       │                          │
            ▼                       │                          ▼
┌───────────────────────────────────┴──────────────────────────────────────────┐
│                  Registry, Snapshots & Normalizer                            │
│  `registry/` (`data/laws/countries/*.json` Coach `bus` updates, schema v1)   │
│  `normalize/` (`totem_catalog.py` board classifier, `currencies.py`)         │
└───────────────────────────────────┬──────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                 Clean-Room Foundation & Baseline Layer                       │
│  `baseline/extractor.py`  (ETS2 1.62+ archive extraction)                    │
│  `baseline/diff.py`       [NEW] Pure baseline bundle loader + diff engine    │
│  `baseline/refresh.py`    [NEW] Atomic clean-room baseline writer + checks   │
│  `vfs/`  (HashFS v1/v2, ZIP, Dir, VfsStack)   `sii/` (CST SiiDocument)       │
│  `paths.py` (Stdlib-only leaf: `_ets2_realism_data` + Steam auto-discovery)  │
└───────────────────────────────────┬──────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                  Versioned Data, State & External Targets                    │
│  Clean-room data (synced into `_ets2_realism_data` wheel):                   │
│    `data/baselines/ets2_1.62_def/*.json`, `data/laws/countries/*.json`,      │
│    `data/laws/speed_audit_allowlist.json`, `data/mappings/*.json`            │
│  CI ledger state (NOT in wheel): `state/published.json`, `state/prices.lock` │
│  External Steam UGC: AppID `227300` (Hidden Sandbox ID -> Live Summer/Winter)│
└──────────────────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities (New vs. Modified in v2.0)

| Component | Status | Responsibility | AST DAG Layer & Permitted Imports |
|-----------|--------|----------------|-----------------------------------|
| `src/ets2_realism/publish/gate.py` | **NEW** | Evaluates `FetchRunReport` + `PhaseAReleaseSummary` + `ValidationReport` against frozen `PublishGatePolicy`; emits `PublishGateDecision` (`publish_allowed`, per-edition flags, structured pause reasons). | `publish/` (offline; imports `normalize/`, `registry/`, `validate/`, stdlib, `pydantic`; **forbids** `httpx`, `openpyxl`, `fetch`, `merge`, `audit`, `cli`). |
| `src/ets2_realism/publish/steamcmd.py` | **NEW** | Stages clean SteamCMD `contentfolder` (`versions.sii` + `universal.zip` or `universal/`), validates staged root via `validate_workshop_package()`, writes metadata-preserving VDF (`appid 227300`, `publishedfileid`, `contentfolder`, `changenote`), invokes `steamcmd` via stdlib `subprocess.run` with memory-buffered secret scrubbing, and writes frozen `SteamCmdPublishReceipt`. | `publish/` (stdlib `subprocess`/`re`/`tempfile` only; **zero** `httpx`, `openpyxl`, `fetch`, `merge`, `audit`, `cli`). |
| `src/ets2_realism/publish/ledger.py` | **MOD** | Adds selective per-edition ledger advancement (`merge_published_ledger_receipts()`) so `state/published.json` only advances editions whose Workshop upload succeeded (preventing split-brain state on partial failure). | `publish/` (unchanged walls). |
| `src/ets2_realism/publish/workflow_summary.py` | **MOD** | Extends `publish format-summary` modes (`gate-output`, `steamcmd-summary`, `fallback-pr-body`, `alert-issue-body`) so Phase B workflows maintain zero inline Python heredocs. | `publish/` (unchanged walls). |
| `src/ets2_realism/cli/publish_cmd.py` | **MOD** | Adds `publish gate`, `publish steamcmd-prep`, `publish steamcmd-run`, `publish finalize-ledger`, and new `format-summary` modes. | `cli/` (top-of-DAG; never imports `audit/`). |
| `src/ets2_realism/baseline/diff.py` | **NEW** | Loads an on-disk clean-room `BaselineBundle` (`load_baseline_bundle()`), diffs two `BaselineBundle` instances across all 7 ETS2 drift surfaces (`BaselineDiffReport`), and renders deterministic Markdown/JSON diff summaries. | `baseline/` (foundation; imports ONLY `baseline/`, `paths.py`, `sii/`, `vfs/`, stdlib, `pydantic`). |
| `src/ets2_realism/baseline/refresh.py` | **NEW** | Performs guarded atomic baseline refresh (`refresh_baseline_bundle()`): blocks writing into `_ets2_realism_data` site-packages, writes 5 deterministic UTF-8 LF JSON files atomically, verifies via `verify_baseline_bundle()`, and enforces zero raw `.sii`/`.sui` leakage. | `baseline/` (foundation; zero upward imports). |
| `src/ets2_realism/cli/baseline_cmd.py` | **MOD** | Adds `baseline diff` and `baseline refresh` subcommands; performs top-of-DAG cross-layer impact checks (`normalize.totem_catalog.classify_all_fuel_boards()`, `registry.loader.validate_law_registry()`, `paths.DEFAULT_BASELINE_REL` version check). | `cli/` (top-of-DAG; allowed to import `baseline/`, `normalize/`, `registry/`, `paths.py`; never `audit/`). |
| `data/laws/countries/*.json` & `data/laws/speed_audit_allowlist.json` | **MOD** | Statutory Summer & Winter Coach (`bus`) speed-limit updates across all 36 Vanilla+DLC countries and European ProMods territories (incl. FI/LT/EE winter coach rules & Tempo-100), citing clean-room statutory sources only. | Clean-room CC BY 4.0 data (auto-bundled in `_ets2_realism_data`). |
| `src/ets2_realism/audit/osm_speeds.py` | **MOD** | Extends read-only OSM `bus` tag extraction to inspect `maxspeed:coach` alongside `maxspeed:bus` / `maxspeed:bus:conditional` (advisory-only; never feeds build outputs). | `audit/` (quarantined; imported solely by `cli/audit_cmd.py`). |
| `src/ets2_realism/package/metadata.py` & `publish/changelog.py` | **MOD** | Updates seasonal `description.txt` and initial changelog highlight prose to reflect verified Coach (`bus`) seasonal limits. | `package/` & `publish/` (unchanged walls). |
| `.github/workflows/workshop-spike.yml` | **NEW** | Isolated `PUB-V2-02` verification workflow targeting hidden/unlisted Steam Workshop test item in GitHub Environment `workshop-sandbox` (40-char SHA-pinned, zero inline Python). | CI layer (isolated from production live Workshop IDs). |
| `.github/workflows/phase-a-release.yml` | **MOD** | Evolves from single-job Phase A to 4-job Phase A->B pipeline (`build-and-validate` -> isolated `publish-workshop-summer` & `publish-workshop-winter` -> `finalize-release` with automatic fallback Release PR + alert issue). | CI layer (job-level secret isolation; `build-and-validate` & `finalize-release` receive zero Steam secrets). |

---

## Recommended Project Structure

Only **new** (`[NEW]`) and **modified** (`[MOD]`) files are highlighted below against the existing repository layout:

```text
.github/
└── workflows/
    ├── ci.yml                                  # Unchanged (read-only quality + wheel smoke gate)
    ├── osm-speed-audit.yml                     # Unchanged (read-only + issues:write)
    ├── workshop-spike.yml                      # [NEW] PUB-V2-02 multi-day hidden-item spike
    └── phase-a-release.yml                     # [MOD] Phase A->B multi-job auto-publish + fallback PR
src/ets2_realism/
├── paths.py                                    # Unchanged (remains 100% stdlib-only leaf)
├── baseline/
│   ├── __init__.py                             # [MOD] Export diff/refresh public symbols
│   ├── extractor.py                            # Unchanged (reused by diff & refresh)
│   ├── models.py                               # Unchanged (BaselineBundle already captures all 7 surfaces)
│   ├── diff.py                                 # [NEW] load_baseline_bundle, diff_baseline_bundles, BaselineDiffReport
│   └── refresh.py                              # [NEW] refresh_baseline_bundle (atomic + site-packages guard)
├── package/
│   └── metadata.py                             # [MOD] Coach (bus) seasonal summary copy in description.txt
├── publish/
│   ├── __init__.py                             # [MOD] Export gate & steamcmd public symbols
│   ├── release.py                              # [MOD] Optional --no-write-state handoff to finalize-ledger
│   ├── ledger.py                               # [MOD] Selective per-edition ledger merge from receipts
│   ├── changelog.py                            # [MOD] Coach (bus) highlights & compact Steam changenote helper
│   ├── gate.py                                 # [NEW] PublishGatePolicy, evaluate_publish_gate, PublishGateDecision
│   ├── steamcmd.py                             # [NEW] Stage content, render VDF, sanitized steamcmd runner, receipt
│   └── workflow_summary.py                     # [MOD] Phase B gate/steamcmd/fallback-PR/alert-issue formatters
├── audit/
│   └── osm_speeds.py                           # [MOD] Add `maxspeed:coach` candidate tag for bus drift checks
└── cli/
    ├── baseline_cmd.py                         # [MOD] `baseline diff` and `baseline refresh` + downstream checks
    └── publish_cmd.py                          # [MOD] `publish gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`
data/laws/
├── countries/<iso2>.json                       # [MOD] Verified Summer & Winter Coach (`bus`) speed limits (36+EU PM)
└── speed_audit_allowlist.json                  # [MOD] Clean-room statutory `bus` allowlist entries (Tempo-100/seasonal)
tests/
├── test_baseline_diff_refresh.py               # [NEW] Offline synthetic diff/refresh + site-packages guard tests
├── test_coach_speed_limits.py                  # [NEW] Statutory Summer/Winter `bus` regression & seasonal parity tests
├── test_publish_gate.py                        # [NEW] Anomaly-gate unit tests (outages, jumps, warnings, clean pass)
├── test_publish_steamcmd.py                    # [NEW] VDF generation, staging validation, log redaction, receipt parsing
└── test_publish_workflow.py                    # [MOD] Extend zero-heredoc/SHA-pin/job-secret-isolation assertions
```

### Structure Rationale

- **Zero new top-level subpackages:** Placing `gate.py` and `steamcmd.py` inside `publish/` and `diff.py` and `refresh.py` inside `baseline/` avoids altering `discovered_subpkgs` or weakening any AST DAG wall in `tests/test_cli_scaffold.py` (`test_phase5_ast_dag_isolation_walls`).
- **Wheel data sync stays automatic (`240` bundled files):** Coach (`bus`) edits modify existing `data/laws/countries/<iso2>.json` and `data/laws/speed_audit_allowlist.json` in place. Baseline refreshes on ETS2 `1.62.x` update the 5 JSON files inside `data/baselines/ets2_1.62_def/` in place. Hatchling's `[tool.hatch.build.targets.wheel.force-include]` automatically ships updated files into `_ets2_realism_data/` without touching `pyproject.toml` or breaking `tests/test_wheel_packaging.py` (`EXPECTED_BUNDLED_FILE_COUNT == 240`).
- **Zero `state/published.json` in wheel:** `state/published.json` and Phase B receipts remain CI/repo-only artifacts (already enforced by `test_wheel_zip_clean_room_inventory_and_size` in `tests/test_wheel_packaging.py:192`).

---

## Architectural Patterns

### Pattern 1: Job-Isolated Phase A -> Phase B CI Graph with GitHub Environments

**What:** Split the weekly release workflow into 4 strictly scoped jobs connected by immutable artifacts and single-line `GITHUB_OUTPUT` flags, confining SteamCMD secrets exclusively to dedicated per-edition GitHub Environments (`workshop-summer`, `workshop-winter`).

**When to use:** Weekly Friday `06:00 UTC` cron and manual `workflow_dispatch` runs on `master`.

**Trade-offs:**
- *Pros:* `build-and-validate` and `finalize-release` have zero access to Steam credentials (preserving least-privilege blast-radius containment); Summer and Winter uploads execute in isolated jobs so a transient failure on one edition never blocks or corrupts the other; GitHub Environments natively support branch deployment protection (`master` only) and optional manual approval gates during initial rollout.
- *Cons:* Requires passing built packages between jobs via `actions/upload-artifact` / `actions/download-artifact` and defensively re-validating downloaded artifacts inside each publish job before invoking SteamCMD.

**Job Graph & Permissions:**

```text
Job 1: build-and-validate (permissions: contents: write [snapshots-latest only], ZERO Steam secrets)
  │  outputs: any_changed, snapshots_changed, summer_changed, winter_changed,
  │           publish_allowed, summer_publish, winter_publish, pause_reason
  │  artifacts: workshop-summer, workshop-winter, release-metadata, phase-a-release-bundle
  ├─────────────────────────────────────────┐
  ▼ (if publish_allowed && summer_publish)  ▼ (if publish_allowed && winter_publish)
Job 2a: publish-workshop-summer            Job 2b: publish-workshop-winter
  environment: workshop-summer               environment: workshop-winter
  permissions: contents: read                permissions: contents: read
  secrets: STEAM_USERNAME,                   secrets: STEAM_USERNAME,
           STEAM_AUTH_* (config/TOTP),                STEAM_AUTH_* (config/TOTP),
           WORKSHOP_ITEM_ID_SUMMER                    WORKSHOP_ITEM_ID_WINTER
  steps:                                     steps:
    1. download workshop-summer                1. download workshop-winter
    2. ets2-realism validate workshop          2. ets2-realism validate workshop
    3. ets2-realism publish steamcmd-prep      3. ets2-realism publish steamcmd-prep
    4. ets2-realism publish steamcmd-run       4. ets2-realism publish steamcmd-run
    5. upload steamcmd-receipt-summer          5. upload steamcmd-receipt-winter
  └───────────────────┬─────────────────────┘
                      ▼ (needs: [build, summer, winter], if: always() && build == success)
Job 3: finalize-release (permissions: contents: write, pull-requests: write, issues: write; ZERO Steam secrets)
  - Downloads release-metadata + any steamcmd-receipt-{summer,winter} artifacts
  - Runs `ets2-realism publish finalize-ledger` (advances state/published.json ONLY for verified published editions)
  - Branch A (all changed editions published cleanly): commits ledger/lock/changelogs via bot PR or direct fast-forward + closes any open alert issue
  - Branch B (gate paused OR any edition failed): opens/updates persistent `release/phase-a-weekly` fallback Release PR + opens/updates rolling `workshop-publish-alert` GitHub Issue
```

> **Test-Contract Note (`tests/test_publish_workflow.py`):** The existing `test_phase_a_workflow_zero_steam_secrets()` asserts that `phase-a-release.yml` contains zero Steam tokens. During `PUB-V2-02`, keep `phase-a-release.yml` 100% untouched and run the spike in a separate `.github/workflows/workshop-spike.yml`. At `PUB-V2-01` cutover, replace `test_phase_a_workflow_zero_steam_secrets()` with a **job-scoped secret-isolation test** verifying that `build-and-validate`, `finalize-release`, `ci.yml`, and `osm-speed-audit.yml` contain zero Steam secrets while `publish-workshop-summer` and `publish-workshop-winter` bind secrets exclusively via step-level `env:` under `environment: workshop-{summer|winter}`, keeping universal 40-char SHA pinning and zero inline Python across every workflow.

---

### Pattern 2: SCS-Conformant SteamCMD Staging & Metadata-Preserving VDF

**What:** Stage an isolated, validator-verified SteamCMD `contentfolder` containing strictly SCS-legal Workshop entries (`versions.sii` + `universal.zip` or `universal/`), and emit a minimal VDF **outside** `contentfolder` that omits `title`, `description`, `previewfile`, and `visibility`.

**When to use:** Both `PUB-V2-02` hidden-item spike and `PUB-V2-01` live Friday publishing.

**Why this exact layout matters for ETS2 `1.62+` & SCS Workshop Uploader:**
1. **`appid` is `"227300"` (ETS2 Game AppID), NOT `421800`** (SCS Workshop Uploader is a separate Steam Tool AppID used only for its GUI).
2. **`versions.sii` + `universal.zip` vs `universal/`:**
   - `build_core_edition()` already emits `dist/workshop/<edition>/versions.sii` (`package_name: "universal"`) and `dist/workshop/<edition>/universal/` (with Workshop `manifest.sii` omitting `display_name` and `compatible_versions[]`).
   - `validate_workshop_package()` (`src/ets2_realism/validate/workshop.py:258-351`) **already supports validating both** `versions.sii` + `universal/` directory AND `versions.sii` + `universal.zip` (while rejecting side-by-side presence or extraneous root files like `.vdf` with SCS code `00003`).
   - Staging `versions.sii` + `universal.zip` (built deterministically from `dist/workshop/<edition>/universal/` using `package.builder.write_deterministic_zip` — **never** `dist/local/*.zip`, which includes `display_name`!) reduces the Steam UGC upload from 579 files to 2 files and mirrors the exact on-disk layout uploaded by SCS Workshop Uploader. The `PUB-V2-02` spike must empirically verify both ETS2 `1.62+` mounting (`game.log.txt`) and SCS Workshop Uploader GUI re-adoption with `universal.zip` (with `--layout dir` retained as an immediate fallback switch).
3. **Metadata Preservation:** Per Steamworks `workshop_build_item` behavior, omitting `"title"`, `"description"`, `"previewfile"`, and `"visibility"` preserves the Workshop page's existing live title, BBCode description, thumbnail, categories/tags, and visibility — updating only `contentfolder` and `changenote`.
4. **Hard Guard Against Item Minting:** `publish/steamcmd.py` must reject `publishedfileid == "0"`, empty strings, or non-digit strings (`^[1-9][0-9]{5,15}$`) so CI can never accidentally create duplicate Steam Workshop items.

**Staging Layout & VDF Example:**

```text
dist/steamcmd/summer/
├── workshop_item.vdf             # OUTSIDE content/ (never uploaded to Steam UGC!)
├── receipt.json                  # Emitted by `publish steamcmd-run`
└── content/                      # Pointed to by VDF `contentfolder` (validated by `validate workshop`!)
    ├── versions.sii
    └── universal.zip             # Zipped from dist/workshop/summer/universal/ (workshop=True manifest!)
```

```vdf
"workshopitem"
{
	"appid"		"227300"
	"publishedfileid"		"3600000000"
	"contentfolder"		"/home/runner/work/.../dist/steamcmd/summer/content"
	"changenote"		"v1.62-2026.51: Weekly European & Global fuel price update (36 Core countries, 460 Zero-DDS totems)."
}
```

---

### Pattern 3: Anomaly-Gated Auto-Publish + Split-Brain-Safe Selective Ledger

**What:** Evaluate deterministic anomaly thresholds in `src/ets2_realism/publish/gate.py` before any SteamCMD job starts, and only advance `state/published.json` for editions that actually report `status == "published"` in their `SteamCmdPublishReceipt`.

**When to use:** Every automated weekly run (`schedule` or `workflow_dispatch`).

**Anomaly Gate Inputs (all already emitted by Phase A!):**
- `dist/fetch_summary.json` (`FetchRunReport`): `ok`, `eu_tier1_feeds_failed`, `countries_updated`, `countries_fallback`, `alerts: list[LockAlert]` (`severity`, `code`, `scope`, `detail`)
- `dist/release_summary.json` (`PhaseAReleaseSummary`): `any_changed`, `summer_changed`, `winter_changed`, `editions[season].validation_ok`
- Explicit validator reports (`ValidationReport.ok`, `error_count == 0`, `warning_count == 0`)

**Gate Policy Triggers (pause auto-publish -> fallback Release PR + alert issue):**
1. Any validator error or warning (`validation_ok == False` or `warning_count > 0`).
2. `fetch_summary.ok == False`.
3. Any `LockAlert` with `severity == "error"` anywhere in `fetch_summary.json`.
4. Any `LockAlert` affecting a **Core 36 Vanilla+DLC country** (`scope in VANILLA_36_ISO2S` or `scope in CORE_REFERENCE_FX_RATES`) with a circuit-breaker/outage code (e.g., `fuel_wow_jump_rejected`, `fx_divergence_exceeded`, `feed_outage`).
5. Core feed degradation exceeding threshold (e.g., `eu_tier1_feeds_failed > max_eu_tier1_failures` or Core fallback count above `max_core_fallbacks`).
6. Non-critical extended global FX warnings or Tier 3 >180d staleness (`stale_tier3_curated`) do **not** block Core 36 European Workshop publishing (they remain logged in the Step Summary and Changelog).

**Why Selective Ledger Finalization Matters:**
In Phase A, `publish release --write-state` wrote `state/published.json` immediately before manual upload. In Phase B, if Summer succeeds on SteamCMD (`receipt.status == "published"`) and Winter fails (`receipt.status == "auth_expired"` or `"rate_limited"`), advancing both editions in `state/published.json` would permanently skip Winter next Friday (canonical SHA-256 would match!), while advancing neither would re-publish Summer redundantly. Running `publish release` **without** `--write-state` in Job 1, then running `publish finalize-ledger --receipt-summer ... --receipt-winter ...` in Job 3 guarantees atomic, per-edition consistency between Steam Workshop and `state/published.json`.

---

### Pattern 4: Bottom-of-DAG Baseline Diff + Top-of-DAG Cross-Impact Checks

**What:** Split ETS2 game-patch drift detection into two clean layers matching the AST DAG:
1. **Pure `baseline/` layer (`baseline/diff.py`, `baseline/refresh.py`):** Depends ONLY on `baseline/`, `vfs/`, `sii/`, `paths.py`, `pydantic`, stdlib. Extracts fresh `BaselineBundle` from local ETS2 install (`resolve_game_dir()`), loads committed `BaselineBundle` from `data/baselines/ets2_1.62_def/`, and computes a frozen `BaselineDiffReport` covering all 7 ETS2 drift surfaces.
2. **Top-of-DAG CLI orchestration (`cli/baseline_cmd.py`):** Runs `baseline/diff.py` + `baseline/refresh.py`, then invokes downstream read-only compatibility probes (`normalize.totem_catalog.classify_all_fuel_boards()` and `registry.loader.validate_law_registry()`) to flag any unclassifiable new `gas_*` fuel boards, unmapped new DLC countries, new `slow_road` lanes, or axle ceiling regressions in a single command!

**When to use:** Whenever SCS releases an ETS2 patch (`1.62.4+`, `1.63+`) or map DLC (Benelux rework, Ireland, Iceland, etc.).

**Example (strictly DAG-compliant boundary):**

```python
# src/ets2_realism/baseline/diff.py  (ZERO imports from normalize/registry/validate/cli)
class BaselineDiffReport(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    old_game_version: str
    new_game_version: str
    major_minor_changed: bool
    has_drift: bool
    added_countries: list[str]
    removed_countries: list[str]
    country_changes: dict[str, CountryDriftEntry]        # axle, regions, secondary_tz, identity
    speed_limit_changes: dict[str, SpeedLimitDriftEntry] # vehicle_classes, lanes, defaults
    added_fuel_boards: list[str]
    removed_fuel_boards: list[str]
    fuel_board_changes: dict[str, FuelBoardDriftEntry]   # classification, fp_key, slot
    added_locales: list[str]
    removed_locales: list[str]
    added_tz_keys: list[str]
    removed_tz_keys: list[str]
    added_fp_keys: list[str]
    removed_fp_keys: list[str]
    dlc_audit_changes: dict[str, tuple[int | None, int | None]]
```

```python
# src/ets2_realism/cli/baseline_cmd.py  (Top of DAG: allowed to call normalize + registry)
# 1. Pure diff in baseline/
report = diff_baseline_bundles(old_bundle, new_bundle)
# 2. Optional downstream readiness probes (--check-downstream, default True)
unclassified_boards = _probe_totem_classifier(new_bundle.fuel_boards)
registry_issues = _probe_registry_compat(new_bundle, laws_dir=..., mappings_path=...)
```

**Trade-offs:**
- *Pros:* Preserves `baseline/` as a pure foundation layer with zero circular imports; makes `baseline diff` 100% offline-testable using synthetic `BaselineBundle` fixtures; catches ETS2 `1.63+` breaking changes (like a new `gas_ie_diesel` board or a 37th Vanilla country) before a single file is committed.
- *Cons:* Downstream impact checks live in `cli/baseline_cmd.py` rather than inside `baseline/` (acceptable because `cli/` is the intended cross-layer orchestrator and is tested via `tests/test_baseline_diff_refresh.py`).

---

### Pattern 5: Clean-Room Statutory Coach (`bus`) Propagation & Advisory Audit

**What:** Update `summer.speed_limits.bus` and `winter.speed_limits.bus` directly in `data/laws/countries/<iso2>.json` using exclusively official statutory sources, add clean-room `bus` allowlist entries to `data/laws/speed_audit_allowlist.json`, and enhance read-only `audit/osm_speeds.py` to also inspect `maxspeed:coach`.

**When to use:** `COACH-V2` statutory audit across all 36 Vanilla+DLC countries and European ProMods territories.

**Why zero pipeline rewrites are needed:**
- `registry/models.py` already enforces `RoadVehicleClass = Literal["car", "truck", "bus"]` in both `summer` and `winter` (`SeasonalRuleSet`).
- `registry/snapshot.py` already freezes `speed_limits["bus"]` into `RealismSnapshot` (`schema_version=1`, zero wire bump).
- `package/synthesize.py:202-215` already synthesizes `bus` blocks verbatim into `def/country/<slug>/speed_limits.sii`.
- `merge/policy.py:19` already patches `_ROAD_VEHICLE_CLASSES = ("car", "truck", "bus")` across ProMods Companion and `compose-local`.
- `validate/invariants.py:34` already validates `bus` block existence, lane ordering, and hygiene.
- `publish/changelog.py:19,280-318` already renders `bus` diffs automatically in `CHANGELOG_{SUMMER,WINTER}.md`!

---

## Data Flow

### Flow 1: Phase A -> Phase B Weekly Workshop Auto-Publish

```text
[Friday 06:00 UTC / workflow_dispatch]
        │
        ▼ (Job 1: build-and-validate — ZERO Steam secrets)
  ruff + basedpyright + pytest
        │
        ▼
  ets2-realism fetch --lock-path state/prices.lock.json --json > dist/fetch_summary.json
        │
        ▼
  ets2-realism publish release --out-dir dist (NO --write-state yet)
        │  emits dist/workshop/{summer,winter}/, dist/local/*.zip, dist/snapshots/*,
        │        dist/release_summary.json, CHANGELOG_{SUMMER,WINTER}.md
        ▼
  ets2-realism validate workshop + validate local + registry snapshot-verify
        │
        ▼
  ets2-realism publish gate --fetch-summary dist/fetch_summary.json \
      --release-summary dist/release_summary.json --out dist/publish_gate.json
        │
        ├─▶ (if changed || snapshots_changed) Update rolling `snapshots-latest` GitHub Release
        │
        ├─▶ [publish_allowed == true]
        │     ├──▶ (Job 2a: workshop-summer, if summer_changed)
        │     │      download workshop-summer -> validate workshop
        │     │      -> publish steamcmd-prep (versions.sii + universal.zip + VDF outside content/)
        │     │      -> publish steamcmd-run (scrubbed stdout/stderr -> receipt-summer.json)
        │     │
        │     └──▶ (Job 2b: workshop-winter, if winter_changed)
        │            download workshop-winter -> validate workshop
        │            -> publish steamcmd-prep (versions.sii + universal.zip + VDF outside content/)
        │            -> publish steamcmd-run (scrubbed stdout/stderr -> receipt-winter.json)
        │
        ▼ (Job 3: finalize-release — ZERO Steam secrets, runs if build succeeded)
  ets2-realism publish finalize-ledger --state state/published.json \
      --release-summary dist/release_summary.json \
      --receipt-summer ... --receipt-winter ...
        │
        ├─▶ [All changed editions published cleanly]
        │     Push state/published.json + prices.lock.json + changelogs (auto-release commit/PR)
        │     Close any open `workshop-publish-alert` issue
        │
        └─▶ [Gate paused OR any SteamCMD failure]
              Create/update persistent `release/phase-a-weekly` fallback Release PR
              (rendered via `publish format-summary --mode fallback-pr-body`)
              Create/update rolling `workshop-publish-alert` GitHub Issue
              (rendered via `publish format-summary --mode alert-issue-body`)
```

### Flow 2: Coach (`bus`) Speed-Limit Propagation

```text
data/laws/countries/<iso2>.json  (summer.speed_limits.bus & winter.speed_limits.bus)
        │
        ├──▶ [Wheel build] Hatchling force-include -> _ets2_realism_data/data/laws/
        ├──▶ [Core]        registry/snapshot.py -> package/synthesize.py -> dist/workshop/{summer,winter}/
        ├──▶ [ProMods]     registry/snapshot.py -> merge/promods_builder.py -> merge/policy.py
        ├──▶ [Map Combos]  snapshots-latest -> merge/compose.py -> merge/policy.py
        └──▶ [Audit ONLY]  cli/audit_cmd.py -> audit/osm_speeds.py (read-only vs OSM + allowlist)
```

### Flow 3: ETS2 Game-Patch Drift Detection & Baseline Refresh

```text
Local Steam ETS2 Install (version.scs, def.scs, locale.scs, dlc_*.scs)
        │  resolved via paths.resolve_game_dir() (explicit > ETS2_GAME_DIR > VDF auto-discovery)
        ▼
  baseline.extract_baseline(game_dir)  ──▶ fresh BaselineBundle (in-memory)
                                                │
  baseline.load_baseline_bundle(baseline_dir) ──┼──▶ baseline.diff_baseline_bundles()
                                                │          │
                                                │          ▼
                                                │    BaselineDiffReport (JSON + Markdown)
                                                │          │
                                                │          ▼ (CLI top-of-DAG probes)
                                                │    classify_all_fuel_boards() + validate_law_registry()
                                                │          │
                                                ▼          ▼
  [baseline diff]     Print drift + downstream impact report; exit 0 (no drift) or exit 2/1 (--fail-on-drift)
  [baseline refresh]  Guard against _ets2_realism_data site-packages mutation
                      -> atomic write 5 JSON files -> verify_baseline_bundle()
                      -> print Patch Impact Checklist (if major.minor or country_count changed)
```

---

## Scaling & Operational Resilience Considerations

| Dimension | Current State (v1.1) | v2.0 Operational Requirement | Architectural Mechanism |
|-----------|----------------------|------------------------------|-------------------------|
| **SteamCMD Headless Auth Durability** | None (Phase A manual GUI upload) | Must survive weeks of Friday runs without silent token rot on ephemeral `ubuntu-latest` runners | `PUB-V2-02` multi-day spike evaluates durable auth (`config.vdf` refresh token vs Steam Guard TOTP shared secret) across separate runner IPs before live cutover; `steamcmd.py` explicitly classifies `auth_expired` vs transient `rate_limited` and opens an actionable alert issue + fallback PR immediately. |
| **Partial Edition Failure** | Single Phase A PR | Summer may succeed while Winter hits Steam CDN timeout | Isolated `publish-workshop-summer` & `publish-workshop-winter` jobs + per-edition `SteamCmdPublishReceipt` + selective `publish finalize-ledger`. |
| **ETS2 Major Patch (`1.63+`) & New Map DLCs** | Hardcoded `DEFAULT_BASELINE_REL = "data/baselines/ets2_1.62_def"` + 36 countries | Smooth detection & refresh when SCS adds countries (e.g. Ireland/UK/Benelux/Iceland updates), new `gas_*` boards, or new locales | `baseline diff` detects all 7 drift dimensions immediately; `baseline refresh` updates cleanly for `1.62.x` in place and outputs an exact 5-file Patch Impact Checklist (`paths.py`, `pyproject.toml`, `data/mappings/ets2_countries.json`, `normalize/currencies.py`, `validate/_contents.py`, `tests/test_wheel_packaging.py`) when `major.minor` or country count changes. |
| **CI Test & Coverage Speed** | `90.54%` `sysmon` coverage (`>= 85%` floor) | New `publish/gate.py`, `publish/steamcmd.py`, `baseline/diff.py`, `baseline/refresh.py` must keep offline suite fast & `>= 85%` covered | All new modules use dependency injection (callable subprocess runner / synthetic `BaselineBundle` fixtures) so 100% of Phase B & baseline logic is unit-tested offline without network or local ETS2 archives. |

---

## Anti-Patterns

### Anti-Pattern 1: Putting SteamCMD Secrets in `build-and-validate` or `finalize-release`

**What people do:** Add `STEAM_USERNAME` / `STEAM_CONFIG_VDF` / `STEAM_TOTP_SECRET` at workflow level or inside the existing `release-phase-a` job.
**Why it's wrong:** Exposes Steam account credentials during `uv sync`, `pytest`, live third-party HTTP `fetch` scraping, and `git push` steps; violates least-privilege secret scoping and expands supply-chain blast radius.
**Do this instead:** Isolate Steam secrets inside dedicated GitHub Environments (`workshop-sandbox`, `workshop-summer`, `workshop-winter`) attached **only** to the minimal `publish-workshop-*` jobs (`permissions: { contents: read }`) that run strictly offline validation + SteamCMD upload.

### Anti-Pattern 2: Including `title`, `description`, `previewfile`, or `visibility` in Production VDFs (or Allowing `publishedfileid: 0`)

**What people do:** Emit a full SteamCMD VDF template containing all fields on every weekly update.
**Why it's wrong:** SteamCMD overwrites the live Workshop page's curated Steam BBCode description, title, preview thumbnail, and visibility on every push, and a blank/zero `publishedfileid` silently mints a brand-new duplicate Workshop item.
**Do this instead:** Omit `title`, `description`, `previewfile`, and `visibility` from update VDFs; strictly validate `publishedfileid` matches `^[1-9][0-9]{5,15}$`; place the `.vdf` file **outside** `contentfolder`.

### Anti-Pattern 3: Shell-Piped SteamCMD Invocations or Inline YAML Python

**What people do:** Run `steamcmd +login "$USER" "$PASS" ...` directly in bash or parse `fetch_summary.json` / SteamCMD logs via `python - <<'PY'` inside `.github/workflows/*.yml`.
**Why it's wrong:** Breaks `tests/test_publish_workflow.py` (`test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene`), risks leaking credentials/tokens on shell error or echo, and leaves gate/log-parsing logic untestable offline.
**Do this instead:** Route every workflow logic step through tested `ets2-realism publish ...` subcommands (`gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`, `format-summary`) with in-memory secret scrubbing before printing any SteamCMD output.

### Anti-Pattern 4: Importing `normalize/` or `registry/` Inside `src/ets2_realism/baseline/`

**What people do:** Put fuel-board classification checks or `ets2_countries.json` validation directly inside `baseline/diff.py`.
**Why it's wrong:** Creates a circular import (`normalize/` and `registry/` already import `baseline/`) and violates the layered DAG enforced by `tests/test_cli_scaffold.py`.
**Do this instead:** Keep `baseline/diff.py` and `baseline/refresh.py` strictly on `BaselineBundle` + `vfs/` + `sii/` + `paths.py`, and run cross-layer downstream readiness checks inside `src/ets2_realism/cli/baseline_cmd.py`.

### Anti-Pattern 5: Citing OSM / `osm-legal-default-speeds` in Coach (`bus`) Law Files

**What people do:** Copy OSM `maxspeed:bus` / `maxspeed:coach` values or cite `openstreetmap.org` / `westnordost` in `data/laws/countries/<iso2>.json` or `speed_audit_allowlist.json`.
**Why it's wrong:** Violates clean-room CC BY 4.0 licensing and triggers hard CI failure in `ETS2R-INV-LICENSE-TAINT` (`validate/invariants.py` and `audit/taint.py`).
**Do this instead:** Source every `bus` speed limit from official government/statutory publications (national road traffic codes, EU *Going Abroad*), and use `ets2-realism audit osm-speeds` purely as a read-only drift detector.

### Anti-Pattern 6: Allowing `baseline refresh` to Write into `_ets2_realism_data`

**What people do:** Resolve `--out-dir` via `resolve_bundled_path(DEFAULT_BASELINE_REL)` and write refreshed JSONs there unconditionally.
**Why it's wrong:** When invoked from a standalone wheel install (`uv tool install`), `resolve_bundled_path()` points inside `site-packages/_ets2_realism_data/` (read-only package installation, violating `test_isolated_wheel_external_cwd_cli_smoke_matrix`).
**Do this instead:** `baseline refresh` must resolve default `--out-dir` strictly via `find_repo_root() / DEFAULT_BASELINE_REL` (or require explicit `--out-dir` outside `site-packages` when not inside a checkout), and refuse to write into any path inside `_ets2_realism_data`.

---

## Integration Points

### External Services & Local Tools

| External System | Integration Pattern | Architectural Gotchas & Guards |
|-----------------|---------------------|--------------------------------|
| **SteamCMD (`+workshop_build_item`)** | Invoked via `publish/steamcmd.py` (`subprocess.run` on pinned Linux `steamcmd` binary/container in GitHub Actions) | Always target `appid: "227300"` (ETS2); buffer stdout/stderr and scrub secrets + Steam tokens before printing; never place `.vdf` inside `contentfolder`; enforce timeout (e.g., 300s). |
| **SCS Workshop Uploader (`AppID 421800`)** | Local maintainer fallback GUI for Phase A PRs and post-spike re-adoption | Requires exact `versions.sii` + `universal/` (or `universal.zip`) with `workshop=True` `manifest.sii` (no `display_name`, no `compatible_versions[]`). Preserved by omitting VDF metadata fields and verified in `PUB-V2-02`. |
| **GitHub Environments & Releases** | `workshop-sandbox`, `workshop-summer`, `workshop-winter` environments + rolling `snapshots-latest` release + persistent `release/phase-a-weekly` PR + rolling `workshop-publish-alert` issue | All actions pinned to 40-char commit SHAs; zero `${{` inside `run:` blocks; pass all secrets/inputs via step-level `env:`; never add `pull_request` / `pull_request_target` triggers to release workflows. |
| **Local Steam ETS2 Install** | Read-only HashFS v1/v2 extraction via `paths.resolve_game_dir()` + `vfs/` (`open_archive`) | Cross-platform Windows/Linux/macOS (`libraryfolders.vdf` UNC-safe parser); never copies raw `.sii`/`.sui` into `data/baselines/` (verified by `verify_baseline_bundle()`). |

### Internal Module & Test Contracts

| Boundary | Contract / Invariant | Impact in v2.0 |
|----------|----------------------|----------------|
| `tests/test_cli_scaffold.py` (`test_phase5_ast_dag_isolation_walls`) | Enforces forbidden imports across `validate`, `merge`, `package`, `publish`, `normalize`, `registry`, `audit`, `cli`, and stdlib-only `paths.py` | **Preserved 100%.** `publish/gate.py` and `publish/steamcmd.py` stay free of `httpx`/`openpyxl`/`fetch`/`merge`/`audit`/`cli`; `baseline/diff.py` and `baseline/refresh.py` stay free of upward imports; `paths.py` stays untouched. |
| `tests/test_publish_workflow.py` | Enforces 40-char SHA pins, zero inline Python, zero `${{` in `run:`, UTF-8 LF hygiene, and secret isolation across all `.github/workflows/*.y*ml` | **Extended.** Add assertions for `workshop-spike.yml` and Phase B job-level secret isolation; keep zero-heredoc and SHA-pin gates universal. |
| `tests/test_wheel_packaging.py` | Enforces `< 1 MiB` wheel, `240` `_ets2_realism_data` files, zero `.sii`/`.sui`/`.scs`, zero `state/published.json`, read-only `site-packages` under external CWD | **Preserved 100%.** In-place edits to `data/laws/` and `data/baselines/ets2_1.62_def/` stay at `240` files automatically. Only bumps if a future ETS2 `1.63+` DLC adds new country JSON files. |
| `RealismSnapshot` (`schema_version: 1`) | Wire-compatible frozen contract consumed by offline `compose-local` and ProMods Companion Builder | **Preserved 100%.** Coach (`bus`) updates alter values only, zero schema bump. |
| `state/published.json` (`schema_version: 1`) | Per-edition canonical SHA-256 ledger (`PublishedLedger`) | **Preserved / Additive.** Optional additive audit metadata (e.g. `last_workshop_publish_at` / `workshop_item_id`) should either stay out of `PublishedEditionState` (`extra="forbid"`) or be tracked strictly in CI receipts/changelogs to keep `schema_version: 1` backward compatible. |

---

## Suggested Build Order (Dependency-Driven Roadmap)

Build order respects hard technical dependencies and risk-reduction sequencing (most importantly: **proving SteamCMD auth durability, ETS2 loading, and SCS Uploader re-adoption on a hidden Workshop item BEFORE ever touching live Workshop IDs**):

1. **Phase 1 — ETS2 Game-Patch Drift Detector & Clean-Room Baseline Refresh (`PATCH-V2`)**
   - *Builds:* `baseline/diff.py`, `baseline/refresh.py`, `cli/baseline_cmd.py` (`baseline diff` / `baseline refresh` + top-of-DAG downstream compatibility probes), and `tests/test_baseline_diff_refresh.py`.
   - *Why first:* Purely offline/local with zero external credential dependencies; immediately establishes clean baseline inspection tooling before editing country laws or preparing for ETS2 `1.63+` / `dlc_bus.scs` changes.

2. **Phase 2 — Real-World Summer & Winter Coach (`bus`) Speed Limits Audit (`COACH-V2`)**
   - *Builds:* Statutory audit & updates across `data/laws/countries/*.json` (36 Vanilla+DLC + European ProMods territories, incl. FI/LT/EE winter coach reductions & Tempo-100), `data/laws/speed_audit_allowlist.json`, read-only `audit/osm_speeds.py` (`maxspeed:coach`), `package/metadata.py` / `publish/changelog.py` copy updates, and `tests/test_coach_speed_limits.py`.
   - *Why second:* Zero workflow/secret risk; immediately verifiable with existing `ets2-realism audit osm-speeds`, `ets2-realism validate workshop`, `ETS2R-INV-LICENSE-TAINT`, and wheel smoke tests; ensures the payload published in Phase 4 already carries v2.0 Coach realism.

3. **Phase 3 — Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike (`PUB-V2-02`)**
   - *Builds:* `publish/gate.py`, `publish/steamcmd.py`, `publish/ledger.py` (selective finalization), `publish/workflow_summary.py` (Phase B modes), `cli/publish_cmd.py` (`gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`), `.github/workflows/workshop-spike.yml` (`environment: workshop-sandbox`), and `tests/test_publish_gate.py` + `tests/test_publish_steamcmd.py`.
   - *Exit gate (mandatory before Phase 4):* Multi-day scheduled spike runs against the hidden/unlisted Workshop item prove: (a) zero auth token rot across runner IPs, (b) zero `[unit]`/`[mods]` errors in real ETS2 `1.62+` `game.log.txt` for `universal.zip` (or `universal/`), and (c) clean SCS Workshop Uploader GUI re-adoption with metadata preserved.

4. **Phase 4 — Live Friday Phase B Auto-Publish Cutover & Fallback PR Hardening (`PUB-V2-01`)**
   - *Builds:* Upgrade `.github/workflows/phase-a-release.yml` to the 4-job Phase A->B graph (`build-and-validate` -> isolated `publish-workshop-summer` & `publish-workshop-winter` -> `finalize-release` with anomaly-gated pause + fallback Release PR + `workshop-publish-alert` issue), configure GitHub Environments `workshop-summer` & `workshop-winter`, update `tests/test_publish_workflow.py` for job-level secret isolation, and retire/archive temporary spike cron.
   - *Why last:* Strictly gated on Phase 3 empirical spike proof; reuses 100% of the already-tested CLI primitives from Phase 3.

---

## Sources

- **Codebase (HIGH confidence — direct file inspection):**
  - `src/ets2_realism/paths.py`, `src/ets2_realism/baseline/{extractor,models}.py`, `src/ets2_realism/cli/{__init__,baseline_cmd,publish_cmd,_common}.py`
  - `src/ets2_realism/publish/{release,ledger,changelog,workflow_summary}.py`, `src/ets2_realism/package/{builder,metadata,synthesize,totems}.py`
  - `src/ets2_realism/validate/{workshop,_manifest,_contents,invariants,models}.py`, `src/ets2_realism/merge/policy.py`, `src/ets2_realism/registry/models.py`, `src/ets2_realism/audit/osm_speeds.py`
  - `.github/workflows/{ci,phase-a-release,osm-speed-audit}.yml`, `pyproject.toml`, `state/published.json`, `data/baselines/ets2_1.62_def/manifest.json`
  - `tests/test_cli_scaffold.py` (AST DAG & stdlib leaf walls), `tests/test_publish_workflow.py` (SHA-pin & zero-inline-Python gates), `tests/test_wheel_packaging.py` (`_ets2_realism_data` 240-file clean-room wheel contract)
- **Official SCS Modding Wiki (HIGH confidence — bundled skill docs):**
  - `https://modding.scssoft.com/wiki/Documentation/Tools/SCS_Workshop_Uploader/Workshop_mod_structure`
  - `https://modding.scssoft.com/wiki/Documentation/Tools/SCS_Workshop_Uploader/versions.sii`
  - `https://modding.scssoft.com/wiki/Documentation/Tools/SCS_Workshop_Uploader/Difference_between_Workshop_mod_and_the_standard_mod`
- **Valve Steamworks / SteamCMD Documentation (MEDIUM-HIGH confidence — official schema cross-checked with CI patterns; empirical ETS2 + token durability to be verified in `PUB-V2-02`):**
  - Steamworks `workshop_build_item` VDF schema (`appid`, `publishedfileid`, `contentfolder`, `changenote`; metadata preservation when omitting `title`/`description`/`previewfile`/`visibility`)
  - Headless GitHub Actions SteamCMD authentication (`config.vdf` token expiry risks vs Steam Guard TOTP shared secret)

---
*Architecture research for: ETS2 Country Realism v2.0*
*Researched: 2026-12-13*
