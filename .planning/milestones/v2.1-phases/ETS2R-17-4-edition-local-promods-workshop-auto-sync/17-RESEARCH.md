# Phase 17: 4-Edition Local ProMods Workshop Auto-Sync - Research

**Researched:** 2026-12-27
**Domain:** Local 4-edition SteamCMD Workshop automation, AST-DAG-isolated CLI dependency injection, offline SCS validation (`profile="promods"`), gitignored local ledger diff-gating, and PowerShell 5.1 Windows Task Scheduler launchers
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### 1. Sync Scope CLI Flags, `steamcmd-prep` Profile & Summary Schema (`PMSYNC-01`, `PMSYNC-03`)
- **D-01:** Expose both `--sync-scope {core,promods,all}` (default `core`) and convenience aliases `--include-promods` (`all`) and `--promods-only` (`promods`) on `ets2-realism publish local-sync`, resolved through a dedicated post-parse helper rejecting contradictory combinations (`--include-promods` + `--promods-only`, `--sync-scope core` + `--include-promods`/`--promods-only`, `--sync-scope all` + `--promods-only`, `--sync-scope promods` + `--include-promods`) with exit code `1`.
- **D-02:** Keep ProMods sync strictly opt-in via explicit scope selection (`--sync-scope all|promods`, `--include-promods`, or `--promods-only`): ambient `STEAM_PROMODS_SUMMER_ITEM_ID` / `STEAM_PROMODS_WINTER_ITEM_ID` environment variables alone never trigger ProMods builds during Core-only runs.
- **D-03:** Add `profile: PackageProfile = "core"` to `publish/vdf.py::prepare_steamcmd_upload()` (forwarding `profile` to `validate_workshop_package()` so ProMods stages under `profile="promods"` with `0` errors and `0` warnings before emitting strict 4-key update VDFs outside `contentfolder`), expose `--profile {core,promods}` (default `core`) on `ets2-realism publish steamcmd-prep`, and record `profile: PackageProfile = "core"` on `PreparedSteamCmdUpload`.
- **D-04:** Keep `LocalSyncSummary.editions` strictly Core-keyed (`dict[Season, LocalSyncEditionOutcome]`), add `sync_scope: LocalSyncScope = "core"`, `promods_editions: dict[Season, LocalSyncProModsEditionOutcome] = Field(default_factory=dict)` (recording `edition`, `status`, `publishedfileid`, `payload_sha256`, `package_version`, `snapshot_sha256`, `packs_discovered`, `countries_patched`, `pm_fuel_modules_emitted`, `receipt`, `error_summary`), and `promods_finalization: LocalProModsFinalizationResult | None = None`; write ProMods receipts to `<receipts_dir>/promods-{edition}-receipt.json` and render a dedicated `ProMods Editions:` section in `render_local_sync_summary_text()` omitted cleanly on `sync_scope="core"` runs. — **Reversibility:** costly — `LocalSyncSummary` JSON schema is consumed by local automation, CLI `--json` callers, and tests across `test_publish_local_sync.py`.

#### 2. Local ProMods Ledger, AST DAG DI & Failure Isolation (`PMSYNC-02`, `PMSYNC-03`)
- **D-05:** Implement `src/ets2_realism/publish/promods_sync.py` with a dedicated gitignored local ledger `state/promods_published.local.json` (`LocalProModsLedger`, `schema_version: Literal[1] = 1`, recording `anchor_date`, `baseline_game_version`, `country_count`, `vanilla_country_count`, `promods_country_count`, `file_count`, `package_version`, `payload_sha256`, `snapshot_sha256`, `packs_discovered`, `pm_fuel_modules_emitted`); add `state/promods_published.local.json` to `.gitignore`, enforce a guard refusing `promods_state_path.resolve() == state_path.resolve()` or filename `published.json`, and keep tracked `state/published.json` and `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` strictly Vanilla+DLC Core-only. — **Reversibility:** one-way — public `state/published.json` (`schema_version: 1`) and public Git history must never absorb local ProMods metadata or pack inventories.
- **D-06:** Inject `merge.build_promods_edition` into `publish/local_sync.py` / `publish/promods_sync.py` strictly through a typed `ProModsBuildCallback` protocol wired from `cli/publish_cmd.py` (keeping `wall_specs["publish"]` `publish/ -/-> merge/` untouched), default Workshop ProMods sync to `require_all_packs=True` with an explicit `--allow-partial-packs` escape hatch, and enforce pairwise-distinct positive integer validation across all configured non-None Workshop item IDs (`summer`, `winter`, `promods_summer`, `promods_winter`).
- **D-07:** Enforce bidirectional Core-vs-ProMods failure isolation once the Core anomaly gate allows upload (on `sync_scope="all"`, a blocked Core anomaly gate returns exit `2` before any of the 4 editions uploads): Core finalizes `state/published.json`, `state/prices.lock.json`, `CHANGELOG_{SUMMER,WINTER}.md`, `--git-commit`, and `--git-push` based strictly on `core_ok` even if a ProMods edition fails (overall `summary.ok = False`, `exit_code = 1`), and conversely a Core SteamCMD upload failure after gate-allow does not abort ProMods execution.
- **D-08:** In standalone `--promods-only` (`sync_scope="promods"`) mode without a Core Phase A bundle, make `LocalSyncSummary.bundle_dir: Path | None = None` and `LocalSyncSummary.gate_report: AnomalyGateReport | None = None` (always populated on `core` and `all` runs), mark Core `editions` as `skipped_not_targeted`, and keep Core `state/published.json`, `state/prices.lock.json`, `CHANGELOG_{SUMMER,WINTER}.md`, and Git untouched (treating `--git-commit` / `--git-push` as a clean no-op so shared launcher configs keep working in `--promods-only` mode).
- **D-09:** Record both pre-flight ProMods failures (e.g., missing packs under `require_all_packs=True`, missing/corrupt snapshots) and per-edition build/validation/upload/strict-probe failures as structured `status="failed"` outcomes with `error_summary` in `promods_editions` (so Core's summary and finalization are never lost on `--sync-scope all`), and advance `state/promods_published.local.json` selectively per confirmed `ok=True` ProMods edition (Summer advances even if Winter fails).

#### 3. Snapshot Resolution, Weekly Restamping & ProMods Changenotes (`PMSYNC-04`)
- **D-10:** Resolve ProMods snapshots strictly in precedence order `--snapshots-dir` → Phase A bundle `dist/snapshots/` (with symlink/junction containment checks via `_assert_safe_bundle_path()`) → `gh release download snapshots-latest`, enforcing **fail-closed `SHA256SUMS.txt` verification via `verify_snapshot_file()` across all 3 tiers** (rejecting missing or mismatched `SHA256SUMS.txt`).
- **D-11:** Enforce strict Core-ProMods snapshot parity on `--sync-scope all` (if the Phase A bundle lacks `dist/snapshots/` and `--snapshots-dir` was not explicitly supplied, fail ProMods cleanly rather than silently downloading `snapshots-latest`); reserve `gh release download snapshots-latest` strictly for standalone `--promods-only` when neither `--snapshots-dir` nor `--bundle-dir` is supplied.
- **D-12:** Perform fast single-build ProMods weekly ISO-week `package_version` restamping: derive `build_date` from `release_summary.build_date` whenever a Phase A bundle is present (keeping Core & ProMods ISO weeks identical even if synced the next day) and from UTC `date.fromtimestamp(clock())` in standalone `--promods-only`; build once into an ephemeral temp root via `ProModsBuildCallback`, compute `compute_workshop_canonical_sha256()`, diff-gate against `state/promods_published.local.json`, resolve next version via `resolve_next_package_version()`, and when `final_version != initial_version`, surgically restamp `universal/manifest.sii` via `SiiDocument`, assert canonical SHA-256 invariance, and re-validate under `profile="promods"` before staging.
- **D-13:** Synthesize concise plain-text ProMods changenotes in `publish/promods_sync.py` combining a structured ProMods header (edition, `package_version`, `build_date`, canonical logical pack labels e.g. `EU, TGS, ME, MA` — never `.scs` filenames or filesystem paths, patched country breakdown, ProMods fuel modules, short snapshot SHA-256) plus sanitized weekly change highlights extracted from bundle `CHANGELOG_{EDITION}.md` when available, formatted via `format_plain_text_changenote()` (`<= 8,000` UTF-8 bytes, zero local paths or usernames, never touching public `CHANGELOG_{SUMMER,WINTER}.md`).

#### 4. Windows Launcher (`local_workshop_sync.ps1`) & Documentation (`PMSYNC-05`)
- **D-14:** Extend `scripts/local_workshop_sync.ps1` (strictly PowerShell 5.1 compatible, `scripts/local_workshop_sync.cmd` forwarding `%*`) using `$PSBoundParameters` precedence (`CLI > env > scripts/local_workshop_sync.local.json > default`) supporting `-SyncScope` (`core|promods|all`), `-IncludeProMods`, `-ProModsOnly`, `-ProModsSummerItemId`, `-ProModsWinterItemId`, `-ModDir`, `-SnapshotsDir`, `-ProModsState`, `-AllowPartialPacks`, `-StrictSmokeProbe`, `-NoSmokeProbe`, and matching JSON keys (`sync_scope`, `include_promods`, `promods_summer_item_id`, `promods_winter_item_id`, `mod_dir`, `snapshots_dir`, `promods_state`, `allow_partial_packs`, `smoke_probe`, `strict_smoke_probe`), rejecting contradictory combos before spawning `uv`.
- **D-15:** Standardize ProMods environment variables on `STEAM_PROMODS_SUMMER_ITEM_ID`, `STEAM_PROMODS_WINTER_ITEM_ID`, and existing `ETS2_MOD_DIR` across both `cli/publish_cmd.py` and `scripts/local_workshop_sync.ps1`, expand `$forbiddenKeys` in `local_workshop_sync.ps1` to reject `steam_web_api_key` and `web_api_key` alongside the 6 existing Steam credential keys, and enforce defense-in-depth pairwise-distinct 4-ID validation across all non-empty configured item IDs in both `local_workshop_sync.ps1` (pre-flight) and `publish/local_sync.py`.
- **D-16:** Update `docs/WORKSHOP_PUBLISHING.md` with a complete 4-edition `scripts/local_workshop_sync.local.json` template (documenting public ProMods IDs `3846827813` / `3846828948` alongside placeholder Core IDs), Friday 4-edition Windows Task Scheduler runbook, mid-week `--promods-only` ProMods-update runbook, and gitignored `state/promods_published.local.json` recovery instructions, and synchronize `docs/CLI_REFERENCE.md` to live `build_parser()` (keeping `tests/test_docs_sync.py` green).

### the agent's Discretion
- Exact internal helper names, `ProModsBuildResult` lightweight DTO shape inside `publish/promods_sync.py` (decoupled from `merge/promods_builder.py:ProModsBuildReport`), and logical pack label formatting (`promods_eu_def` → `EU`, etc.) inside `synthesize_promods_changenote()`.
- Exact `render_local_sync_summary_text()` layout for the `ProMods Editions:` and `ProMods Ledger:` lines (subject to clean omission on `sync_scope="core"` runs and zero secret/path leakage).
- Plan decomposition and wave ordering (e.g., Wave 1: `vdf.py` `profile` + `.gitignore` + `promods_sync.py` core ledger/snapshot/changenote/sync engine → Wave 2: `local_sync.py` 4-edition orchestration + `publish/__init__.py` exports → Wave 3: `cli/publish_cmd.py` DI wiring & flags → Wave 4: `scripts/local_workshop_sync.ps1` + PowerShell tests + `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md` sync).

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within Phase 17 scope. (Python `3.14` `sysmon` branch coverage, `compat-py312` CI job, v2.0 advisory fixes, and `2.1.0` version bump are already scheduled in Phase 18.)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| PMSYNC-01 | `publish/vdf.py::prepare_steamcmd_upload()` accepts `profile: PackageProfile = "core"` so ProMods uploads pass Offline SCS Workshop Validation under `profile="promods"` (`0` errors, `0` warnings) before staging strict 4-key update VDFs outside `contentfolder` | Verified `publish/vdf.py:124-137` (`PreparedSteamCmdUpload`) and `publish/vdf.py:432-483` (`prepare_steamcmd_upload()` currently hardcoding `profile="core"` at line 461), `validate/models.py:12` (`PackageProfile = Literal["core", "promods", "combo"]`), and `cli/publish_cmd.py:400-445,968-1024` (`publish steamcmd-prep`). |
| PMSYNC-02 | New `src/ets2_realism/publish/promods_sync.py` tracks ProMods Summer & Winter canonical SHA-256 hashes and ISO-week `package_version` in gitignored `state/promods_published.local.json` (added to `.gitignore` and excluded from `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`), keeping public `state/published.json` (`schema_version: 1`) strictly Vanilla+DLC Core-only | Verified `.gitignore:1-30` (missing `state/promods_published.local.json`, confirmed via `git check-ignore` exit `1`), `publish/local_sync.py:60-65` (`LOCAL_SYNC_ALLOWLISTED_GIT_FILES`), `publish/ledger.py:40-61,142-167` (`PublishedLedger` `extra="forbid"`, `resolve_next_package_version`), and `publish/_io.py:32-52` (`write_bytes_atomic`). |
| PMSYNC-03 | `ets2-realism publish local-sync` supports 4-edition sequential sync (`Core Summer/Winter` + `ProMods Summer 3846827813` & `ProMods Winter 3846828948`) via a CLI-injected `ProModsBuildCallback` wired from `cli/publish_cmd.py` (preserving `publish/ -/-> merge/` AST DAG wall), enforcing pairwise-distinct 4-ID validation, `require_all_packs=True` safety default (`--allow-partial-packs` escape hatch), weekly ISO-week manifest restamping + canonical hash diff-gating, and independent Core-vs-ProMods failure isolation | Verified `tests/test_cli_scaffold.py:720-733` (`wall_specs["publish"] = frozenset({"fetch", "merge", "audit"})`), `merge/promods_builder.py:74-90,136-399` (`ProModsBuildReport`, `build_promods_edition`), `publish/local_sync.py:92-125,442-931` (`LocalSyncSummary`, `run_local_workshop_sync`, `render_local_sync_summary_text`), and `publish/steamcmd.py:567-695` (`run_steamcmd_publish` with Phase 16 `smoke_probe`/`strict_smoke_probe`). |
| PMSYNC-04 | ProMods local sync resolves snapshots via `--snapshots-dir` → Phase A bundle `dist/snapshots/` → `--promods-only` fallback downloading rolling `snapshots-latest` via `gh release download` (all verified via `SHA256SUMS.txt` / `verify_snapshot_file()`), and synthesizes concise plain-text ProMods changenotes (packs discovered, patched country count, weekly changes, `<= 8,000` UTF-8 bytes, zero local path/username leakage) | Verified `.github/workflows/phase-a-release.yml:241-254` (bundle `dist/snapshots/`) and `phase-a-release.yml:609-620` (`snapshots-latest` tag with `realism-snapshot-{summer,winter}.json` + `SHA256SUMS.txt`), `registry/snapshot.py:322-437` (`verify_snapshot_file`), `publish/local_sync.py:173-260` (`_assert_safe_bundle_path`, `_resolve_bundle_paths`), `merge/promods_discovery.py:51-60` (canonical layer names), and `publish/changelog.py:364-439` (Markdown heading structure). |
| PMSYNC-05 | Windows Task Scheduler / double-click launchers (`scripts/local_workshop_sync.ps1` [PS 5.1 compatible], `scripts/local_workshop_sync.cmd`) and gitignored `scripts/local_workshop_sync.local.json` support ProMods sync & strict smoke-probe settings (`-IncludeProMods` / `-SyncScope`, `-ProModsSummerItemId`, `-ProModsWinterItemId`, `-ModDir`, `-AllowPartialPacks`, `-StrictSmokeProbe`, plus env vars & JSON keys) while preserving `$forbiddenKeys` secret-rejection guards, documented in `docs/WORKSHOP_PUBLISHING.md` and `docs/CLI_REFERENCE.md` | Verified `scripts/local_workshop_sync.ps1:1-201` (`$PSBoundParameters`, `$forbiddenKeys`, PS 5.1 constructs), `scripts/local_workshop_sync.cmd:1-10` (already forwards `%*`), `tests/test_publish_local_sync.py:1705-1960` (`_run_pwsh_redirected` non-interactive test harness), and `tests/test_docs_sync.py:303-355,585-603` (live parser sync + license-taint checks). |
</phase_requirements>

## Summary

Phase 17 is a cleanly bounded local publishing orchestration extension built entirely on existing v2.0 + Phase 16 primitives, requiring **zero new PyPI dependencies** (`uv.lock` remains untouched) and **zero changes to AST DAG isolation walls** (`wall_specs["publish"]` stays `frozenset({"fetch", "merge", "audit"})`). Every building block is already verified in the live codebase: `validate_workshop_package(..., profile="promods")` (`src/ets2_realism/validate/workshop.py:454-460`) already enforces full ProMods invariants, `merge/promods_builder.py::build_promods_edition()` (`lines 136-399`) already compiles validated Workshop + local ZIP trees with `require_all_packs`, `registry/snapshot.py::verify_snapshot_file()` (`lines 422-437`) already performs single-read constant-time `SHA256SUMS.txt` verification, `publish/steamcmd.py::run_steamcmd_publish()` (`lines 567-695`) already inherits Phase 16 pre-TOTP and post-upload Steam Web API smoke probing, and `.github/workflows/phase-a-release.yml` (`lines 241-254, 609-620`) already publishes `dist/snapshots/` in `phase-a-release-bundle` and rolling `snapshots-latest`.

Two critical live-codebase discoveries shape how Phase 17 must be planned to avoid regressions:
1. **`publish/ledger.py` `__all__` ordering & `resolve_next_package_version()` typing:** `tests/test_publish_gate.py:2383` asserts `ledger_mod.__all__ == sorted(ledger_mod.__all__)` (strict lexicographical sort), whereas `tests/test_publish_local_sync.py:1070-1074` asserts `publish/__init__.py:__all__` is in strict 3-group RUF022 order (`UPPER_CASE`, `PascalCase`, `snake_case`). Meanwhile `resolve_next_package_version()` (`publish/ledger.py:142-148`) currently types `previous: PublishedEditionState | None` even though it only reads `previous.payload_sha256` and `previous.package_version`. Introducing a private `_VersionedEditionState(Protocol)` inside `publish/ledger.py` lets `LocalProModsEditionState` reuse `resolve_next_package_version()` directly under strict `basedpyright` with zero public export churn and zero coupling of `ledger.py` to ProMods.
2. **Existing Core test fixtures write 22-byte stub snapshots without `SHA256SUMS.txt`:** `tests/test_publish_local_sync.py:85-88` (`_stage_fake_bundle()`) creates placeholder `{"edition": "summer"}\n` files inside `dist/snapshots/` without `SHA256SUMS.txt`. Therefore `_resolve_bundle_paths()` must resolve `snapshots_dir: Path | None` lazily/optionally (checking symlinks/junctions on `snapshots_dir` only when present, and deferring fail-closed `SHA256SUMS.txt` + `verify_snapshot_file()` checks strictly to ProMods runs when `sync_scope in {"promods", "all"}`), keeping all existing Core-only tests 100% green.

**Primary recommendation:** Implement Phase 17 in 4 clean dependency-ordered waves: (1) `publish/vdf.py` `profile` + `.gitignore` + `publish/ledger.py` structural `Protocol` + new `publish/promods_sync.py` module, (2) 4-edition orchestration & bidirectional failure isolation in `publish/local_sync.py` + RUF022 exports in `publish/__init__.py`, (3) CLI flags, conflict resolution, and `merge.build_promods_edition` DI adapter in `cli/publish_cmd.py`, and (4) PS 5.1 launcher updates in `scripts/local_workshop_sync.ps1` + PowerShell tests + `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md` synchronization.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Profile-aware Workshop staging & strict 4-key VDF emission (`profile="core"\|"promods"`) | `publish/vdf.py` (Offline Publish Primitive) | `validate/workshop.py` (Offline SCS Validator) | `vdf.py` owns contentfolder staging, changenote formatting, and VDF containment; `validate/` owns profile-specific SCS/ProMods invariants (`PackageProfile`). |
| Local ProMods ledger persistence, 3-tier snapshot verification, single-build manifest restamp, ProMods changenote synthesis & ProMods SteamCMD dispatch | `publish/promods_sync.py` (Offline Publish Domain) | `registry/snapshot.py`, `sii/document.py`, `publish/steamcmd.py` | Isolates ProMods-only local ledger (`state/promods_published.local.json`) and ProMods sync logic from public Core `publish/ledger.py` while keeping `publish/local_sync.py` maintainable and `publish/ -/-> merge/` intact. |
| 4-edition orchestration, Core anomaly gate, pairwise-distinct 4-ID check, bidirectional Core/ProMods failure isolation, and allowlisted Git sync | `publish/local_sync.py` (Local Orchestration Layer) | `publish/promods_sync.py`, `publish/gate.py`, `publish/ledger.py` | `local_sync.py` owns bundle acquisition, Core gate enforcement (`exit 2` blocks all 4 editions on `all`), Core ledger/Git isolation, and unified `LocalSyncSummary`. |
| ProMods VFS archive discovery & compilation (`EU + TGS + ME + MA`) | `merge/promods_builder.py` (VFS / Merge Layer) | `cli/publish_cmd.py` (Top-of-DAG Composition Root) | `merge/` owns `.scs` mounting and country/totem compilation; `cli/publish_cmd.py` injects `merge.build_promods_edition` via `ProModsBuildCallback`, preserving `publish/ -/-> merge/` AST wall. |
| Operator CLI flags, scope/smoke-probe validation, env var fallbacks, and JSON/text output | `cli/publish_cmd.py` (CLI Composition Root) | `scripts/local_workshop_sync.{ps1,cmd}` (Windows Launcher Tier) | Top-of-DAG CLI owns argparse flags and env resolution; PowerShell 5.1 launcher owns local JSON config precedence, `$forbiddenKeys` rejection, pre-flight validation, and Task Scheduler ergonomics. |

## Standard Stack

Phase 17 adds **zero new PyPI packages** (`pyproject.toml` and `uv.lock` stay unchanged) `[VERIFIED: pyproject.toml:1-40]`. All capabilities use existing locked runtime and dev dependencies plus Python 3.12+ stdlib and local system CLIs.

### Core
| Library / Tool | Version | Purpose | Why Standard |
|----------------|---------|---------|--------------|
| Python (stdlib: `pathlib`, `subprocess`, `tempfile`, `hashlib`, `datetime`, `json`, `re`, `typing`) | `3.12.13` (floor `>=3.12`) `[VERIFIED: uv run --offline python --version]` | Ephemeral staging, subprocess execution (`gh`, `git`, `steamcmd`), `Protocol` DI, ISO-week math | Zero-dependency, cross-platform, strictly compatible with `ruff.target-version = "py312"` and `basedpyright.pythonVersion = "3.12"` `[VERIFIED: pyproject.toml:64,73]`. |
| `pydantic` | `>=2.14,<3` `[VERIFIED: pyproject.toml:15]` | Strict frozen models (`ConfigDict(strict=True, frozen=True, extra="forbid")`) for `LocalProModsLedger`, `LocalSyncProModsEditionOutcome`, `LocalProModsFinalizationResult`, `ProModsBuildOutput`, `ProModsSyncConfig` | Repository standard across all `publish/` models (`ledger.py`, `local_sync.py`, `steamcmd.py`, `smoke_probe.py`, `vdf.py`). |
| `SiiDocument` (`ets2_realism.sii.document`) | Internal | Span-preserving surgical `package_version` restamping in `universal/manifest.sii` | Already imported in `publish/ledger.py:18`; avoids re-scanning multi-GB ProMods `.scs` archives twice. |
| `validate_workshop_package` (`ets2_realism.validate.workshop`) | Internal | Offline SCS Workshop Validation under `profile="promods"` (`0` errors, `0` warnings) | Already supports `PackageProfile = Literal["core", "promods", "combo"]` `[VERIFIED: validate/models.py:12]`. |
| `verify_snapshot_file` (`ets2_realism.registry.snapshot`) | Internal | Single-read constant-time `SHA256SUMS.txt` + `RealismSnapshot` v1 schema verification | Eliminates TOCTOU double-read and enforces fail-closed checksum validation `[VERIFIED: registry/snapshot.py:322-437]`. |

### Supporting (Dev & Local Host Tooling)
| Tool | Version | Purpose | When to Use |
|------|---------|---------|-------------|
| `uv` | `0.11.31` `[VERIFIED: uv --version]` | Offline test/lint/typecheck runner (`uv run --offline ...`) and launcher target | All local runs and `scripts/local_workshop_sync.ps1`. |
| `pytest` + `ruff` + `basedpyright` | Locked in `pyproject.toml:28-35` | Unit/CLI/AST/launcher testing, lint/format, strict type checking | Every task commit and phase gate. |
| PowerShell (`pwsh` / Windows PowerShell `5.1`) | `pwsh 7.6.9` on host `[VERIFIED: pwsh --version]` | Windows Task Scheduler / double-click launcher (`scripts/local_workshop_sync.ps1`) | Must stay strictly PS 5.1 compatible (`powershell.exe` fallback in `local_workshop_sync.cmd:7`). |
| GitHub CLI (`gh`) & `git` | `git 2.50.0.windows.1` `[VERIFIED: git --version]` | Bundle download (`gh run list/download`), rolling `snapshots-latest` fallback (`gh release download`), opt-in Core-only git sync | All external subprocesses are injected via `SubprocessRunnerWithCwd` for 100% offline deterministic unit tests. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| CLI-injected `ProModsBuildCallback` protocol in `publish/promods_sync.py` | Direct `from ets2_realism.merge import build_promods_edition` in `publish/` | **Rejected (Locked D-06):** Violates `wall_specs["publish"] = frozenset({"fetch", "merge", "audit"})` in `tests/test_cli_scaffold.py:727` and couples `publish/` unit tests to VFS archive scanning. |
| Dedicated gitignored `state/promods_published.local.json` | Storing ProMods editions inside tracked `state/published.json` | **Rejected (Locked D-05):** Breaks `PublishedLedger` (`schema_version: 1`, `extra="forbid"`, `Season`-only keys) and leaks local ProMods pack inventories into public Git history. |
| Single build + `SiiDocument` surgical `manifest.sii` restamp | Calling `build_promods_edition()` twice per edition | **Rejected (Locked D-12):** Re-mounting and scanning multi-GB ProMods `.scs` archives twice per edition wastes 15–30s per edition while surgical restamp + canonical SHA-256 assertion + `validate_workshop_package(profile="promods")` provides identical safety in milliseconds. |

**Installation:** None — zero new packages (`uv.lock` untouched).

## Architecture Patterns

### System Architecture Diagram

```text
[Operator CLI / scripts/local_workshop_sync.ps1 (PS 5.1)]
  │  Resolves CLI > env > local_workshop_sync.local.json (rejects $forbiddenKeys + duplicate IDs)
  ▼
[cli/publish_cmd.py::_handle_publish_local_sync]  (Top-of-DAG Composition Root)
  │  1. _resolve_sync_scope(--sync-scope, --include-promods, --promods-only)
  │  2. _resolve_smoke_probe_flags(--smoke-probe/--no-smoke-probe, --strict-smoke-probe)
  │  3. Reads env fallbacks (STEAM_USERNAME, STEAM_{SUMMER,WINTER}_ITEM_ID,
  │     STEAM_PROMODS_{SUMMER,WINTER}_ITEM_ID, ETS2_MOD_DIR)
  │  4. Wraps merge.build_promods_edition -> ProModsBuildCallback (preserves publish/ -/-> merge/)
  ▼
[publish/local_sync.py::run_local_workshop_sync]
  │  Pre-flight: validate scope, smoke_probe invariants, git flags,
  │              pairwise-distinct positive 4-ID check, promods_state != published.json
  │
  ├── sync_scope in {"core", "all"} ──────────────────────────────────────────────┐
  │     1. Acquire Phase A bundle (--bundle-dir OR gh run download)               │
  │     2. _resolve_bundle_paths() -> workshop/, changelogs/, prices.lock,        │
  │        optional snapshots/ (all checked via _assert_safe_bundle_path)         │
  │     3. Offline validate Core (profile="core") + evaluate_publish_anomaly_gate │
  │          └─ gate blocked? -> RETURN exit_code=2 (blocks ALL 4 editions!)      │
  │     4. Sequential Core sync (summer -> winter):                               │
  │          diff vs state/published.json -> prepare_steamcmd_upload(profile="core")│
  │          -> run_steamcmd_publish(cached_login, smoke_probe) -> receipts       │
  │     5. Core finalization (STRICTLY on core_ok, independent of ProMods!):      │
  │          state/published.json, state/prices.lock.json, CHANGELOG_{S,W}.md,    │
  │          opt-in git add (LOCAL_SYNC_ALLOWLISTED_GIT_FILES only) / commit / push│
  │                                                                               │
  └── sync_scope in {"promods", "all"} ──► [publish/promods_sync.py::run_local_promods_sync]
        │  (Runs even if Core SteamCMD failed after gate-allow;                   │
        │   in --promods-only without bundle, skips Core/Git completely)          │
        ├─ 1. Snapshot resolution (fail-closed SHA256SUMS.txt + verify_snapshot_file):
        │       Tier 1: --snapshots-dir
        │       Tier 2: Phase A bundle dist/snapshots/ (strict parity on sync_scope="all")
        │       Tier 3: gh release download snapshots-latest (standalone --promods-only ONLY)
        ├─ 2. Load gitignored state/promods_published.local.json (LocalProModsLedger v1)
        ├─ 3. Sequential ProMods sync (summer 3846827813 -> winter 3846828948):
        │       a. Build ONCE into ephemeral_root via ProModsBuildCallback
        │          (require_all_packs=True default; --allow-partial-packs escape hatch)
        │       b. compute_workshop_canonical_sha256() -> diff vs LocalProModsLedger
        │       c. resolve_next_package_version() -> if version bumped:
        │            restamp_promods_manifest_version() (SiiDocument + SHA-256 assert
        │            + validate_workshop_package(..., profile="promods"))
        │       d. synthesize_promods_changenote() (canonical EU/TGS/ME/MA labels +
        │          sanitized weekly highlights, <= 8,000 UTF-8 bytes, zero paths/usernames)
        │       e. prepare_steamcmd_upload(..., profile="promods") -> strict 4-key VDF
        │       f. run_steamcmd_publish(cached_login, smoke_probe) -> promods-{ed}-receipt.json
        └─ 4. Selectively advance state/promods_published.local.json for ok=True editions
              (NEVER touches state/published.json, CHANGELOG_*.md, or Git!)
```

### Recommended Project Structure

```text
.gitignore                                       # [MOD] Add state/promods_published.local.json
src/ets2_realism/
├── publish/
│   ├── __init__.py                              # [MOD] Export new promods_sync & local_sync symbols (RUF022 order)
│   ├── ledger.py                                # [MOD] Private _VersionedEditionState Protocol on resolve_next_package_version()
│   ├── vdf.py                                   # [MOD] profile: PackageProfile = "core" on prepare_steamcmd_upload & PreparedSteamCmdUpload
│   ├── promods_sync.py                          # [NEW] LocalProModsLedger, ProModsBuildCallback, 3-tier snapshots, restamp, changenote, sync engine
│   └── local_sync.py                            # [MOD] LocalSyncScope, optional bundle_dir/gate_report, 4-ID guard, ProMods integration, text renderer
└── cli/
    └── publish_cmd.py                           # [MOD] --profile on steamcmd-prep, ProMods flags + _resolve_sync_scope + merge DI on local-sync
scripts/
├── local_workshop_sync.ps1                      # [MOD] PS 5.1 ProMods & smoke-probe params/JSON/env, expanded $forbiddenKeys, pre-flight checks
└── local_workshop_sync.cmd                      # [UNCHANGED] Already forwards %* to pwsh.exe / powershell.exe 5.1
docs/
├── WORKSHOP_PUBLISHING.md                       # [MOD] 4-edition JSON template, Task Scheduler runbook, --promods-only & local ledger recovery
└── CLI_REFERENCE.md                             # [MOD] Synced to live build_parser() (--profile + new local-sync flags)
tests/
├── test_publish_promods_sync.py                 # [NEW] Ledger, AST purity, 3-tier snapshots, restamp, changenote, sync & failure isolation tests
├── test_publish_local_sync.py                   # [MOD] 4-edition orchestration, CLI flags, barrel RUF022 check, PS1 ProMods/smoke-probe tests
└── test_publish_steamcmd.py                     # [MOD] prepare_steamcmd_upload(profile="promods"|"core") & CLI steamcmd-prep --profile tests
```

### Pattern 1: Exact Codebase Contracts & Line Ranges (Verified Direct Reads)

All discrete values below were read verbatim from source files this session:

1. **`PackageProfile` (`src/ets2_realism/validate/models.py:12`):** `[VERIFIED: src/ets2_realism/validate/models.py:10-12]`
   ```python
   ValidationSeverity = Literal["error", "warning"]
   ValidationMode = Literal["workshop", "local_zip"]
   PackageProfile = Literal["core", "promods", "combo"]
   ```
2. **`PreparedSteamCmdUpload` & `prepare_steamcmd_upload()` (`src/ets2_realism/publish/vdf.py:124-137, 432-483`):** `[VERIFIED: src/ets2_realism/publish/vdf.py:124-137]`
   - Current fields: `edition`, `layout`, `publishedfileid`, `contentfolder`, `vdf_path`, `changenote_bytes`, `changenote_truncated`, `staged_file_count`, `universal_zip_sha256`, `validation_ok`.
   - Add `profile: PackageProfile = "core"` to both `PreparedSteamCmdUpload` and `prepare_steamcmd_upload()` and replace hardcoded `profile="core"` at `src/ets2_realism/publish/vdf.py:461` with `profile=profile`.
3. **`LOCAL_SYNC_ALLOWLISTED_GIT_FILES` (`src/ets2_realism/publish/local_sync.py:60-65`):** `[VERIFIED: src/ets2_realism/publish/local_sync.py:60-65]`
   ```python
   LOCAL_SYNC_ALLOWLISTED_GIT_FILES: Final[tuple[str, ...]] = (
       "state/published.json",
       "state/prices.lock.json",
       "CHANGELOG_SUMMER.md",
       "CHANGELOG_WINTER.md",
   )
   ```
   - Must stay strictly unchanged; `state/promods_published.local.json` is never added here.
4. **AST DAG Wall for `publish/` (`tests/test_cli_scaffold.py:720-733`):** `[VERIFIED: tests/test_cli_scaffold.py:719-733]`
   ```python
   online_third_party = frozenset({"httpx", "openpyxl"})
   wall_specs: dict[str, frozenset[str]] = {
       ...
       "publish": frozenset({"fetch", "merge", "audit"}),
       ...
   }
   ```
   - Plus intra-`cli/` quarantine (`tests/test_cli_scaffold.py:792-814`): ONLY `cli/audit_cmd.py` may import `audit`; `cli/publish_cmd.py` IS legally permitted to import `ets2_realism.merge` (matching `cli/package_cmd.py:22` and `cli/compose_cmd.py`).
5. **`ProModsPackSpec.layer_name` values (`src/ets2_realism/merge/promods_discovery.py:51-60, 144`):** `[VERIFIED: src/ets2_realism/merge/promods_discovery.py:51-60, 144]`
   - Formula: `layer_name=f"promods_{pack}_{role}"` across `ProModsPackId = Literal["eu", "tgs", "me", "ma"]` and `ProModsPackRole = Literal["def", "defmap", "assets"]`:
     - `"promods_eu_assets"`, `"promods_eu_def"`
     - `"promods_tgs_assets"`, `"promods_tgs_defmap"`
     - `"promods_me_assets"`, `"promods_me_defmap"`
     - `"promods_ma_assets"`, `"promods_ma_defmap"`
   - Use an explicit canonical mapping `{"promods_eu_def": "EU", "promods_eu_assets": "EU", "promods_tgs_defmap": "TGS", "promods_tgs_assets": "TGS", "promods_me_defmap": "ME", "promods_me_assets": "ME", "promods_ma_defmap": "MA", "promods_ma_assets": "MA"}` (preserving order `EU, TGS, ME, MA` and deduplicating) in `synthesize_promods_changenote()` so `.scs` filenames or paths can never leak even if an unexpected pack string is passed.
6. **`ProModsBuildReport` fields (`src/ets2_realism/merge/promods_builder.py:74-90`):** `[VERIFIED: src/ets2_realism/merge/promods_builder.py:74-90]`
   ```python
   class ProModsBuildReport(BaseModel):
       model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

       edition: Season
       package_version: str
       packs_discovered: list[str]
       countries_patched: int
       vanilla_countries_emitted: int
       promods_countries_emitted: int
       pm_fuel_modules_emitted: list[str]
       workshop_dir: Path
       local_zip_path: Path
       workshop_file_count: int
       local_zip_sha256: str
       validation_ok: bool
   ```
   - `ProModsBuildOutput` in `publish/promods_sync.py` mirrors the Workshop-relevant subset (`edition`, `package_version`, `packs_discovered`, `countries_patched`, `vanilla_countries_emitted`, `promods_countries_emitted`, `pm_fuel_modules_emitted`, `workshop_dir`, `workshop_file_count`, `validation_ok`) without importing `merge/`.
7. **Rolling `snapshots-latest` Release Contract (`.github/workflows/phase-a-release.yml:609-620`):** `[VERIFIED: .github/workflows/phase-a-release.yml:609-620]`
   - Tag: `"snapshots-latest"`
   - Assets:
     - `realism-snapshot-summer.json`
     - `realism-snapshot-winter.json`
     - `SHA256SUMS.txt`
   - `gh release download` command for Tier 3 fallback (`sync_scope="promods"` with neither `--snapshots-dir` nor `--bundle-dir`):
     ```python
     [
         gh_executable,
         "release",
         "download",
         DEFAULT_SNAPSHOTS_RELEASE_TAG,  # "snapshots-latest"
         "--pattern",
         "realism-snapshot-*.json",
         "--pattern",
         "SHA256SUMS.txt",
         "--dir",
         str(download_dir),
         "--clobber",
     ]
     ```
8. **`verify_snapshot_file()` fail-closed contract (`src/ets2_realism/registry/snapshot.py:322-437`):** `[VERIFIED: src/ets2_realism/registry/snapshot.py:372-437]`
   - **Important nuance:** In `_verify_and_parse_snapshot()`, when `checksums_path=None` and sibling `SHA256SUMS.txt` is missing, `result.ok` is `True` with `result.checksum_verified == False`!
   - Therefore, to honor **D-10** ("enforcing fail-closed `SHA256SUMS.txt` verification via `verify_snapshot_file()` across all 3 tiers — rejecting missing or mismatched `SHA256SUMS.txt`"), `resolve_promods_snapshots()` MUST explicitly verify:
     1. `checksums_path = snapshots_dir / "SHA256SUMS.txt"` exists, is a regular non-symlink/non-junction file inside `snapshots_dir`, AND
     2. Pass `checksums_path=checksums_path` explicitly to `verify_snapshot_file(snap_path, checksums_path=checksums_path, expected_edition=edition)`, AND
     3. Assert BOTH `verification.ok` AND `verification.checksum_verified` AND `verification.sha256 is not None`!
9. **Existing `$forbiddenKeys` in `scripts/local_workshop_sync.ps1:80-87`:** `[VERIFIED: scripts/local_workshop_sync.ps1:80-87]`
   ```powershell
   $forbiddenKeys = @(
       'steam_password',
       'password',
       'shared_secret',
       'steam_shared_secret',
       'config_vdf',
       'steam_config_vdf'
   )
   ```
   - Expand per `D-15` to add `'steam_web_api_key'` and `'web_api_key'`.

### Pattern 2: Single-Build Weekly Restamping & Canonical Invariance (`D-12`)

**What:** Build each targeted ProMods edition **once** into `ephemeral_root / "promods" / edition`, compute `canonical_sha256`, compare against `LocalProModsLedger`, and surgically restamp `universal/manifest.sii` in-place via `SiiDocument` only when `final_version != initial_version`.

**Why:** Multi-GB ProMods `.scs` archives make a double full build slow; `compute_workshop_canonical_sha256()` already normalizes `universal/manifest.sii`'s `package_version` to `"__CANONICAL__"` using `SiiDocument` (`src/ets2_realism/publish/ledger.py:78-87`).

**Steps:**
1. Determine `effective_build_date`:
   - `date.fromisoformat(release_summary.build_date)` whenever a Phase A bundle is loaded (`sync_scope="all"` or `--promods-only --bundle-dir ...`).
   - `datetime.fromtimestamp(clock(), tz=UTC).date()` in standalone `--promods-only` without a bundle.
2. Derive `game_version_prefix` from `snapshot.baseline_game_version` (`".".join(parts[:2]) if len(parts) >= 2 else "1.62"`).
3. Compute `iso_year, iso_week, _ = effective_build_date.isocalendar()`; `default_week_version = f"{game_version_prefix}-{iso_year}.{iso_week:02d}"`.
4. `initial_version = prev_pm_state.package_version if prev_pm_state is not None else default_week_version`.
5. Invoke `promods_builder(edition, out_dir=ephemeral_root / "promods" / edition, mod_dir=mod_dir, snapshot_path=snap_path, checksums_path=checksums_path, require_all_packs=require_all_packs, baseline_dir=resolved_baseline_dir, package_version=initial_version)`.
6. Compute `canonical_sha256 = compute_workshop_canonical_sha256(build_out.workshop_dir)`.
7. Call `final_version, changed = resolve_next_package_version(prev_pm_state, canonical_sha256, effective_build_date, game_version_prefix=game_version_prefix)`.
8. If `not force and not changed`: record `LocalSyncProModsEditionOutcome(status="skipped_unchanged", ...)` and continue (zero restamp, zero staging, zero SteamCMD, zero smoke-probe HTTP).
9. If `final_version != build_out.package_version`: call `restamp_promods_manifest_version(build_out.workshop_dir, final_version, expected_canonical_sha256=canonical_sha256, baseline_dir=resolved_baseline_dir)`:
   - Rejects non-regular/symlinked `universal/manifest.sii` and control/quote chars in `final_version`.
   - Parses with `SiiDocument.parse(raw, require_siinunit=True)`, updates `mod_package.package_version` to `f'"{final_version}"'`, writes via `write_bytes_atomic()`.
   - Recomputes `compute_workshop_canonical_sha256(workshop_dir)` and asserts equality with `expected_canonical_sha256`.
   - Re-validates via `validate_workshop_package(workshop_dir, baseline_dir=baseline_dir, profile="promods")` and asserts `report.ok and report.error_count == 0 and report.warning_count == 0 and not report.issues`.

### Pattern 3: Bidirectional Core-vs-ProMods Failure Isolation (`D-07`, `D-08`, `D-09`)

**What:** Once the Core anomaly gate allows upload on `sync_scope="all"`, Core and ProMods execute and finalize independently:
- **Core gate blocked (`sync_scope="all"`):** Returns `exit_code=2` immediately BEFORE any of the 4 editions builds/stages/uploads. Both Core and ProMods outcomes record `"failed"` (for targeted editions) or `"skipped_not_targeted"`, with zero state/ledger/git writes.
- **Core upload fails after gate-allow (`sync_scope="all"`):** Core finalizes whichever Core edition succeeded (or neither if both failed) via existing `finalize_published_ledger()` + `git_push=(git_push and core_ok)`. ProMods STILL executes completely; confirmed ProMods editions advance `state/promods_published.local.json`. Final `summary.ok = False`, `summary.exit_code = 1`.
- **ProMods pre-flight or per-edition failure (`sync_scope="all"`):** Core already succeeded (`core_ok = True`), so Core finalizes `state/published.json`, `state/prices.lock.json`, `CHANGELOG_{SUMMER,WINTER}.md`, AND opt-in `--git-commit` + `--git-push` (`git_push and core_ok` is `True`!) while ProMods records structured `status="failed"` + sanitized `error_summary` in `promods_editions` and selectively advances `state/promods_published.local.json` only for any ProMods edition with `receipt.ok == True`. Final `summary.ok = False`, `summary.exit_code = 1`.
- **Standalone `--promods-only` (`sync_scope="promods"`):**
  - Core `editions` = `{"summer": skipped_not_targeted, "winter": skipped_not_targeted}`.
  - When `bundle_dir is None`: `summary.bundle_dir = None`, `summary.gate_report = None`, `summary.downloaded_run_id = None`.
  - When `bundle_dir is not None`: resolves `bundle_paths` to read `snapshots_dir`, `changelogs_dir`, and `release_summary.build_date` (no Core upload, no Core ledger/prices/changelog/Git write; `summary.bundle_dir = effective_bundle_dir`, `summary.gate_report = None`).
  - Core `state/published.json`, `state/prices.lock.json`, `CHANGELOG_{SUMMER,WINTER}.md`, and Git are strictly untouched (`git_committed=False`, `git_pushed=False`, even if `git_commit=True`/`git_push=True` were passed from a shared launcher config).

### Pattern 4: Safe ProMods Changenote Synthesis (`D-13`)

**What:** `synthesize_promods_changenote()` produces concise, leak-free plain text (`<= 8,000` UTF-8 bytes after `format_plain_text_changenote()`):
- **Structured Header:**
  ```text
  ETS2 Country Realism - ProMods Summer Edition 1.62-2026.52 (2026-12-25)
  Packs: EU, TGS, ME, MA
  Countries Patched: 78 (36 Vanilla+DLC + 42 ProMods)
  ProMods Fuel Modules: pm_fuel, pm_me_fuel, pm_tgs_fuel
  Snapshot SHA-256: 4351cc71a0a1
  ```
- **Weekly Highlights (when bundle `CHANGELOG_{EDITION}.md` is available):**
  - Extract concise bullet lines under `## Changes Since Previous Snapshot` (preferred) or `## {Season} Edition Highlights` from the bundle changelog (`publish/changelog.py:364-441`), stopping at the next `## ` heading (excluding the verbose 36-country fuel price table and attribution footer).
  - Cap extracted highlight lines (e.g., max 25 bullets / clean byte budget before `format_plain_text_changenote()`'s 8,000-byte safety cap).
  - Strip/scrub any accidental path patterns (`[A-Za-z]:\\[^\s]+`, `/Users/[^\s]+`, `/home/[^\s]+`, `\\Users\\[^\s]+`) and optional `steam_username` (case-insensitive) as defense-in-depth, and never embed `.scs` filenames or local `mod_dir` / `snapshots_dir` paths.
  - Run the final text through `format_plain_text_changenote()` so control characters, Markdown formatting, and `<= 8,000` UTF-8 byte bounds are guaranteed.

### Anti-Patterns to Avoid
- **Relaxing `wall_specs["publish"]` to import `merge/`:** Breaks `tests/test_cli_scaffold.py:727` and `tests/test_publish_local_sync.py:986`. Always use `ProModsBuildCallback` injected from `cli/publish_cmd.py`.
- **Using `print()` or `logging` in `publish/promods_sync.py` or `publish/local_sync.py`:** Forbidden by AST purity gates across `publish/`.
- **Appending `state/promods_published.local.json` to `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`:** Violates `D-05` / `PMSYNC-02` and leaks local ProMods metadata into public Git commits.
- **Letting ambient `STEAM_PROMODS_*_ITEM_ID` trigger ProMods on Core-only runs:** Violates `D-02`; ProMods MUST remain strictly opt-in via `--sync-scope all|promods`, `--include-promods`, or `--promods-only`.
- **Requiring `dist/snapshots/SHA256SUMS.txt` during Core-only `sync_scope="core"` runs:** Breaks all existing `tests/test_publish_local_sync.py` Core fixtures (`_stage_fake_bundle()`).
- **Using PowerShell 7-only syntax (`?:`, `??`, `-AsHashtable`) or naive `[bool]$prop.Value` in `scripts/local_workshop_sync.ps1`:** Breaks Windows PowerShell 5.1 fallback (`local_workshop_sync.cmd:7`) and misparses JSON `"false"` strings as `$true`.
- **Putting raw `mod_dir` paths, `.scs` filenames, or `steam_username` into `error_summary`, changenotes, or `state/promods_published.local.json`:** Violates `D-13` and leaks workstation identity.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Canonical Workshop payload hashing (ignoring `package_version`) | Custom file walker / manifest regex stripper | `publish/ledger.py::compute_workshop_canonical_sha256()` `[VERIFIED: src/ets2_realism/publish/ledger.py:90-139]` | Already enforces symlink/junction rejection, traversal containment, sorted length-prefixed SHA-256, and `SiiDocument` normalization. |
| Weekly ISO-week `package_version` bumping (`.2`, `.3` same-week revisions) | Custom `isocalendar()` version parser | `publish/ledger.py::resolve_next_package_version()` (widened via private `_VersionedEditionState` Protocol) `[VERIFIED: src/ets2_realism/publish/ledger.py:142-167]` | Handles initial release, unchanged no-op, same-week `.2`/`.3` increments, and cross-week resets identically for Core and ProMods. |
| Surgical `manifest.sii` editing | Regex string replace on `package_version` | `sii/document.py::SiiDocument.parse()` + `update_attribute_value()` `[VERIFIED: src/ets2_realism/publish/ledger.py:78-87]` | Preserves exact SII spans, UTF-8 no-BOM LF hygiene, and avoids corrupting comments or adjacent attributes. |
| Snapshot integrity & schema validation | Manual `json.loads` + `hashlib.sha256` | `registry/snapshot.py::verify_snapshot_file()` `[VERIFIED: src/ets2_realism/registry/snapshot.py:422-437]` | Single-read bounded IO (64 MiB cap), BOM/CRLF rejection, `RealismSnapshot` v1 validation, and constant-time `hmac.compare_digest` `SHA256SUMS.txt` check. |
| Plain-text Steam changenote conversion & 8,000-byte UTF-8 truncation | Custom Markdown stripper or UTF-8 byte slicer | `publish/vdf.py::format_plain_text_changenote()` `[VERIFIED: src/ets2_realism/publish/vdf.py:155-209]` | Handles multi-byte UTF-8 boundary safety, control-char stripping, and line-boundary truncation cleanly. |
| Atomic UTF-8 LF file writes & junction checks | Direct `Path.write_bytes()` | `publish/_io.py::write_bytes_atomic()`, `is_dir_junction()`, `read_utf8_no_bom()` `[VERIFIED: src/ets2_realism/publish/_io.py:17-52]` | Prevents half-written local ledgers on crash and catches Windows NTFS directory junctions. |
| Post-upload Steam Web API verification | Custom HTTP calls in `promods_sync.py` | Inherit directly via `publish/steamcmd.py::run_steamcmd_publish(..., smoke_probe=..., strict_smoke_probe=..., smoke_probe_transport=...)` `[VERIFIED: src/ets2_realism/publish/steamcmd.py:567-695]` | Automatically gives ProMods Summer (`3846827813`) and Winter (`3846828948`) pre-upload baseline capture, bounded backoff polling, strict-probe receipt gating, and zero-HTTP dry-run/skip bypasses. |

**Key insight:** Nearly 80% of Phase 17's cryptographic, validation, SII, and SteamCMD machinery already exists and is battle-tested in `publish/`, `registry/`, `sii/`, and `validate/`. Phase 17's value comes from cleanly composing those verified primitives across the `cli/publish_cmd.py` DI boundary while enforcing strict public/private ledger and failure isolation.

## Common Pitfalls

### Pitfall 1: `publish/ledger.py` Lexicographical `__all__` vs `publish/__init__.py` RUF022 3-Group `__all__`
**What goes wrong:** Adding a new symbol to `publish/ledger.py:__all__` or `publish/__init__.py:__all__` in the wrong sort order fails `tests/test_publish_gate.py:2383` (`assert exported == sorted(exported)`) or `tests/test_publish_local_sync.py:1070-1074` (3-group RUF022 order: `UPPER_CASE`, `PascalCase`, `snake_case`) or `ruff check` (`RUF022`).
**Why it happens:** `publish/ledger.py` uses plain `sorted()`, while `publish/__init__.py` uses RUF022 3-group sort.
**How to avoid:** Keep `_VersionedEditionState(Protocol)` private inside `publish/ledger.py` (leaving `ledger.py:__all__` untouched), and keep `publish/__init__.py:__all__` and `publish/promods_sync.py:__all__` strictly sorted in RUF022 3-group order. Verify with `uv run --offline ruff check` + `pytest tests/test_publish_gate.py tests/test_publish_local_sync.py`.
**Warning signs:** `RUF022` lint errors or `AssertionError` in `test_publish_barrel_exports_phase14_symbols_in_ruf022_order`.

### Pitfall 2: `verify_snapshot_file()` Returns `ok=True` with `checksum_verified=False` When `SHA256SUMS.txt` Is Missing
**What goes wrong:** Calling `verify_snapshot_file(snap_path, expected_edition=edition)` without explicitly passing `checksums_path` silently succeeds when `SHA256SUMS.txt` is absent (`src/ets2_realism/registry/snapshot.py:372-377`), violating `D-10`'s fail-closed `SHA256SUMS.txt` requirement.
**Why it happens:** `verify_snapshot_file()` treats sibling `SHA256SUMS.txt` as optional for ad-hoc manual CLI users (`ets2-realism registry snapshot-verify`).
**How to avoid:** In `resolve_promods_snapshots()`, explicitly locate `checksums_path = snapshots_dir / "SHA256SUMS.txt"`, assert it is a regular non-symlink/non-junction file, pass `checksums_path=checksums_path` explicitly to `verify_snapshot_file()`, and assert `verification.ok and verification.checksum_verified`.
**Warning signs:** Unit test with a valid snapshot JSON and missing `SHA256SUMS.txt` passes instead of failing closed.

### Pitfall 3: Breaking Existing Core-Only `test_publish_local_sync.py` Fixtures on `dist/snapshots/`
**What goes wrong:** Validating `dist/snapshots/SHA256SUMS.txt` unconditionally inside `_resolve_bundle_paths()` breaks 15+ existing Core-only tests in `tests/test_publish_local_sync.py` because `_stage_fake_bundle()` (`lines 85-88`) writes 22-byte placeholder snapshots without `SHA256SUMS.txt`.
**Why it happens:** Core-only runs never consume `dist/snapshots/`.
**How to avoid:** `_resolve_bundle_paths()` records `snapshots_dir: Path | None` (resolving `root / "snapshots"` or `resolved_bundle_root / "snapshots"` if present and checking `_assert_safe_bundle_path()` on the directory), and ONLY `resolve_promods_snapshots()` checks/verifies `SHA256SUMS.txt` and snapshot JSONs when `sync_scope in {"promods", "all"}`.
**Warning signs:** Existing `test_tracer_local_workshop_sync_*` tests suddenly fail on `SHA256SUMS.txt` missing.

### Pitfall 4: `merge/promods_builder.py::assert_out_dir_not_tracked()` Rejects Build Dirs Inside Tracked Repo Paths
**What goes wrong:** Passing a ProMods build `out_dir` inside the repository root (outside `dist/`, `out/`, `build/`, `raw/`, `vendor/`) raises `ValueError` in `assert_out_dir_not_tracked()` (`src/ets2_realism/merge/promods_builder.py:106-122`).
**Why it happens:** `promods_builder.py` enforces `D-08` IP protection refusing to write ProMods outputs into tracked repo directories.
**How to avoid:** Always pass `ephemeral_root / "promods" / edition` (under `temp_root` / OS `%TEMP%`, outside the repo) to `ProModsBuildCallback`, and clean `ephemeral_root` unconditionally in `finally:`.
**Warning signs:** Real CLI ProMods dry-run fails with `Refusing to write ProMods/Combo output inside tracked/unignored repository directory`.

### Pitfall 5: PowerShell 5.1 Compatibility & Boolean JSON Traps in `scripts/local_workshop_sync.ps1`
**What goes wrong:**
1. Using PowerShell 7+ operators (`?:`, `??`, `-AsHashtable`) causes syntax errors when `scripts/local_workshop_sync.cmd` falls back to Windows PowerShell 5.1 (`powershell.exe`).
2. Writing `if ($prop.Value)` or `[bool]$prop.Value` for JSON keys (`include_promods`, `allow_partial_packs`, `smoke_probe`, `strict_smoke_probe`) turns a mistyped JSON string `"false"` into `$true` in PowerShell!
3. Using `capture_output=True` in `subprocess.run` for `pwsh` tests on Windows causes pipe-EOF hangs.
**How to avoid:**
1. Use strictly PS 5.1 `if (...) { ... } else { ... }` blocks and a strict `Resolve-BoolSetting` helper verifying `$prop.Value -is [bool]` (throwing a clear error if a non-boolean like `"false"` or `123` is placed in JSON!).
2. Use `_run_pwsh_redirected()` (`tests/test_publish_local_sync.py:1788-1812`) for every PowerShell test — and check `test_windows_local_sync_ps1_tests_use_redirected_noninteractive_helper` (`lines 1906-1960`) so any new `pwsh` tests follow the exact same pattern.
3. Also verify `scripts/local_workshop_sync.ps1` parses cleanly under `powershell.exe` 5.1 (when available) as well as `pwsh`.
**Warning signs:** `ParseException` in Windows PowerShell 5.1 or `"smoke_probe": "false"` silently enabling smoke probe.

### Pitfall 6: `tests/test_publish_smoke_probe.py:1806` Forbidden CLI Credential Flag Guard & `test_docs_sync.py` Live Parser Guard
**What goes wrong:**
1. Adding any CLI flag overlapping `{"--api-key", "--steam-api-key", "--web-api-key", "--password", "--steam-password", "--shared-secret", "--steam-shared-secret", "--config-vdf", "--token", "--secret"}` fails `tests/test_publish_smoke_probe.py:1806-1826`.
2. Adding `--profile` to `publish steamcmd-prep` or new flags to `publish local-sync` without documenting every single `--long-flag` in backticks inside `docs/CLI_REFERENCE.md` fails `tests/test_docs_sync.py:303-355`.
3. Adding any forbidden license-taint word or Windows `D:\` workstation path to `docs/WORKSHOP_PUBLISHING.md` fails `tests/test_docs_sync.py:216-247, 585-603`.
**How to avoid:** Keep zero credential flags on all `publish` subcommands, update `docs/CLI_REFERENCE.md` in lockstep with `cli/publish_cmd.py`, use placeholder `C:\steamcmd\steamcmd.exe` / `C:\path\to\...` examples in `docs/WORKSHOP_PUBLISHING.md`, and run `pytest tests/test_docs_sync.py tests/test_publish_smoke_probe.py` after CLI/doc edits.

### Pitfall 7: `LocalSyncSummary.bundle_dir` and `gate_report` Becoming Optional (`D-08`) Under Strict `basedpyright`
**What goes wrong:** Changing `LocalSyncSummary.bundle_dir: Path` → `Path | None = None` and `gate_report: AnomalyGateReport` → `AnomalyGateReport | None = None` can cause `basedpyright` (`typeCheckingMode = "strict"`) errors in existing callers (`render_local_sync_summary_text()` at `local_sync.py:884` and tests asserting `res.gate_report.allow is True` without `assert res.gate_report is not None`).
**Why it happens:** `pyproject.toml:74` enforces strict `basedpyright` across BOTH `src` and `tests`!
**How to avoid:** Narrow `summary.gate_report is not None` in `render_local_sync_summary_text()` and update any existing `tests/test_publish_local_sync.py` accesses to `res.gate_report.allow` / `res.bundle_dir` to assert `is not None` first, verifying `uv run --offline basedpyright` returns `0 errors, 0 warnings, 0 notes`.

## Code Examples

Verified patterns directly aligned with repository conventions:

### 1. Structural Protocol in `publish/ledger.py` (Zero ProMods Coupling)
```python
# src/ets2_realism/publish/ledger.py
from typing import Final, Literal, Protocol


class _VersionedEditionState(Protocol):
    @property
    def payload_sha256(self) -> str: ...

    @property
    def package_version(self) -> str: ...


def resolve_next_package_version(
    previous: _VersionedEditionState | None,
    canonical_sha256: str,
    build_date: date,
    *,
    game_version_prefix: str = "1.62",
) -> tuple[str, bool]:
    ...
```

### 2. Decoupled `ProModsBuildOutput` DTO & `ProModsBuildCallback` Protocol in `publish/promods_sync.py`
```python
# src/ets2_realism/publish/promods_sync.py (ZERO merge/ imports!)
class ProModsBuildOutput(BaseModel):
    """Lightweight Workshop build result decoupled from ``merge.ProModsBuildReport``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    edition: Season
    package_version: str = Field(min_length=1)
    packs_discovered: list[str] = Field(default_factory=list)
    countries_patched: int = Field(ge=1)
    vanilla_countries_emitted: int = Field(ge=1)
    promods_countries_emitted: int = Field(ge=0)
    pm_fuel_modules_emitted: list[str] = Field(default_factory=list)
    workshop_dir: Path
    workshop_file_count: int = Field(ge=1)
    validation_ok: Literal[True] = True


class ProModsBuildCallback(Protocol):
    """CLI-injected ProMods build callable preserving ``publish/ -/-> merge/`` AST wall."""

    def __call__(
        self,
        edition: Season,
        out_dir: Path,
        *,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput: ...
```

### 3. CLI DI Adapter in `cli/publish_cmd.py` (Top-of-DAG Wiring)
```python
# src/ets2_realism/cli/publish_cmd.py
from ets2_realism.merge import build_promods_edition


def _build_promods_for_local_sync(
    edition: Season,
    out_dir: Path,
    *,
    mod_dir: Path | None = None,
    snapshot_path: Path | None = None,
    checksums_path: Path | None = None,
    require_all_packs: bool = True,
    baseline_dir: Path | None = None,
    package_version: str | None = None,
) -> ProModsBuildOutput:
    report = build_promods_edition(
        edition,
        out_dir,
        mod_dir=mod_dir,
        snapshot_path=snapshot_path,
        checksums_path=checksums_path,
        require_all_packs=require_all_packs,
        baseline_dir=baseline_dir,
        package_version=package_version,
    )
    if not report.validation_ok:
        raise ValueError(f"ProMods build for {edition!r} did not pass validation")
    return ProModsBuildOutput(
        edition=report.edition,
        package_version=report.package_version,
        packs_discovered=list(report.packs_discovered),
        countries_patched=report.countries_patched,
        vanilla_countries_emitted=report.vanilla_countries_emitted,
        promods_countries_emitted=report.promods_countries_emitted,
        pm_fuel_modules_emitted=list(report.pm_fuel_modules_emitted),
        workshop_dir=report.workshop_dir,
        workshop_file_count=report.workshop_file_count,
        validation_ok=True,
    )
```

### 4. Surgical `universal/manifest.sii` Restamp with Invariance & `profile="promods"` Re-Validation
```python
# src/ets2_realism/publish/promods_sync.py
def restamp_promods_manifest_version(
    workshop_dir: Path,
    package_version: str,
    *,
    expected_canonical_sha256: str,
    baseline_dir: Path,
) -> None:
    """Restamp ``package_version`` in ``universal/manifest.sii``, assert hash parity & revalidate."""
    if not package_version or any(ch in {'"', "\r", "\n", "\x00"} for ch in package_version):
        raise ValueError(f"Invalid package_version for manifest restamp: {package_version!r}")
    manifest_path = workshop_dir / "universal" / "manifest.sii"
    if manifest_path.is_symlink() or is_dir_junction(manifest_path) or not manifest_path.is_file():
        raise ValueError(f"Invalid or missing manifest.sii for restamp: {manifest_path}")
    doc = SiiDocument.parse(manifest_path.read_bytes(), require_siinunit=True)
    mod_unit = doc.get_unit(class_name="mod_package")
    if mod_unit is None:
        raise ValueError("Missing mod_package unit in universal/manifest.sii")
    version_attr = mod_unit.get_scalar("package_version")
    if version_attr is None:
        raise ValueError("Missing package_version attribute in universal/manifest.sii")
    doc.update_attribute_value(version_attr, f'"{package_version}"')
    write_bytes_atomic(manifest_path, doc.to_bytes())

    restamped_sha256 = compute_workshop_canonical_sha256(workshop_dir)
    if restamped_sha256 != expected_canonical_sha256:
        raise ValueError(
            f"Canonical SHA-256 drifted after restamping package_version "
            f"({expected_canonical_sha256} != {restamped_sha256})"
        )

    report = validate_workshop_package(
        workshop_dir,
        baseline_dir=baseline_dir,
        profile="promods",
    )
    if not report.ok or report.error_count > 0 or report.warning_count > 0 or report.issues:
        summary = "; ".join(
            f"[{i.severity.upper()} {i.code}] {i.path or '<root>'}: {i.detail}"
            for i in report.issues[:5]
        )
        raise ValueError(
            f"Restamped ProMods Workshop package failed Offline SCS Validation "
            f"({report.error_count} errors, {report.warning_count} warnings): {summary}"
        )
```

### 5. PowerShell 5.1 Safe Strict JSON Boolean Helper (`scripts/local_workshop_sync.ps1`)
```powershell
function Resolve-JsonBoolSetting {
    param(
        [object]$ConfigObject,
        [string]$ConfigKey,
        [string]$ConfigPath
    )

    if ($null -eq $ConfigObject) {
        return $null
    }
    $prop = $ConfigObject.PSObject.Properties[$ConfigKey]
    if ($null -eq $prop -or $null -eq $prop.Value) {
        return $null
    }
    if ($prop.Value -isnot [bool]) {
        throw "Invalid '$ConfigKey' value in '$ConfigPath' (expected JSON boolean true or false)."
    }
    return [bool]$prop.Value
}
```

## State of the Art

| Old Approach (v2.0 / Phase 14) | Current Approach (Phase 17 / v2.1) | When Changed | Impact |
|--------------------------------|------------------------------------|--------------|--------|
| 2-edition Core-only `publish local-sync` + manual ProMods `package promods` + manual `SCS Workshop Uploader` (`421800`) GUI | Unified 4-edition sequential `publish local-sync` (`Core Summer/Winter` + `ProMods Summer 3846827813` & `Winter 3846828948`) with `cached_login` + Phase 16 `smoke_probe` | Phase 17 | Eliminates weekly manual GUI uploads for ProMods while maintaining zero cloud secrets and zero ProMods data in Git. |
| Hardcoded `profile="core"` in `publish/vdf.py::prepare_steamcmd_upload()` | Profile-aware `profile: PackageProfile = "core"` forwarded to Offline SCS Validator | Phase 17 (`PMSYNC-01`) | Enables staging & 4-key VDF generation for both Core and ProMods Workshop trees with `0` errors / `0` warnings. |
| Anchor-date `package_version` (`1.62-2026.29` / `.03`) on ProMods builds | Single-build canonical SHA-256 diff-gate + weekly ISO-week surgical `manifest.sii` restamp against gitignored `state/promods_published.local.json` | Phase 17 (`PMSYNC-02`/`03`) | Idempotent Friday no-op skipping and monotonically advancing weekly ProMods `package_version` without double-scanning `.scs` archives. |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| — | *(Empty)* | — | — |

**If this table is empty:** All claims in this research were verified against live repository source files, tool execution, or locked decisions in `17-CONTEXT.md` — no user confirmation needed.

## Open Questions

None — all architectural, CLI, schema, snapshot-resolution, failure-isolation, launcher, and documentation decisions are locked in `17-CONTEXT.md` (`D-01` through `D-16`) or cleanly delegated to the agent's Discretion.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| `uv` | Offline test, lint, typecheck, launcher | ✓ | `0.11.31` `[VERIFIED: uv --version]` | — |
| Python (`.venv`) | Runtime & pytest | ✓ | `3.12.13` `[VERIFIED: uv run --offline python --version]` | — |
| `pwsh` | `scripts/local_workshop_sync.ps1` AST & execution tests | ✓ | `7.6.9` `[VERIFIED: pwsh --version]` | `powershell.exe` 5.1 |
| `git` | `git check-ignore` verification & commit | ✓ | `2.50.0.windows.1` `[VERIFIED: git --version]` | — |
| `gh` CLI | Live bundle / `snapshots-latest` download (runtime only) | ✓ (sandboxed config access in this shell; mocked in offline tests) | Installed on host | Offline unit tests inject `SubprocessRunnerWithCwd` — zero live `gh` calls required |
| Live SteamCMD / ProMods `.scs` archives | Operator Friday live runs only | — (not required for offline Phase 17 TDD/CI) | — | Synthetic ProMods ZIP fixtures (`tests/test_promods_builder.py`) + injected `ProModsBuildCallback` & `SubprocessRunnerWithCwd` |

**Missing dependencies with no fallback:** None.
**Missing dependencies with fallback:** None (all Phase 17 verification tests are 100% offline deterministic).

## Validation Architecture

`workflow.nyquist_validation` is `true` in `.planning/config.json` `[VERIFIED: .planning/config.json:21]`.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | `pytest >=9.2,<9.3` with `pytest-cov >=6,<8` `[VERIFIED: pyproject.toml:30-31]` |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options]`, `addopts = ["-ra", "--strict-markers", "-m", "not live_network"]`) `[VERIFIED: pyproject.toml:78-86]` |
| Static checks | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright` `[VERIFIED: .planning/config.json:41]` |
| Quick run command | `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py tests/test_publish_local_sync.py tests/test_publish_steamcmd.py tests/test_cli_scaffold.py tests/test_docs_sync.py -q --tb=short` |
| Full suite command | `uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| PMSYNC-01 | `prepare_steamcmd_upload(..., profile="promods")` validates synthetic ProMods tree (`0` err/`0` warn), emits strict 4-key VDF outside `contentfolder`, records `profile="promods"` on `PreparedSteamCmdUpload`; `profile="core"` still rejects ProMods; CLI `publish steamcmd-prep --profile {core,promods}` works | unit + CLI | `uv run --offline python -u -m pytest tests/test_publish_steamcmd.py -k "promods or profile" -q` | ✅ extend `tests/test_publish_steamcmd.py` |
| PMSYNC-02 | `LocalProModsLedger` (`schema_version: 1`, `extra="forbid"`) round-trip/BOM/CRLF/atomic write; guard refuses `promods_state == published.json` or filename `published.json`; `.gitignore` ignores `state/promods_published.local.json` (`git check-ignore`); `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` unchanged & `--git-commit` NEVER stages ProMods ledger | unit + git hygiene | `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py -k "ledger or gitignore or git_isolation" -q` | ❌ Wave 0 (`tests/test_publish_promods_sync.py`) |
| PMSYNC-03 | `publish/promods_sync.py` + `publish/local_sync.py` pass `test_phase5_ast_dag_isolation_walls` (`publish/ -/-> merge/`) and per-module AST purity; `--sync-scope`/`--include-promods`/`--promods-only` conflict matrix & opt-in ambient-env guard; pairwise-distinct 4-ID check; `require_all_packs=True` default & `--allow-partial-packs`; single-build restamp + canonical SHA-256 invariance + idempotent skip; bidirectional Core/ProMods failure isolation; standalone `--promods-only` skips Core/Git; ProMods receipts & `ProMods Editions:` text rendering; smoke probe forwarded to ProMods uploads | unit + CLI + AST | `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py tests/test_publish_local_sync.py tests/test_cli_scaffold.py -k "promods or scope or ast_dag or barrel" -q` | ❌ Wave 0 (`tests/test_publish_promods_sync.py`) + ✅ extend `tests/test_publish_local_sync.py` |
| PMSYNC-04 | 3-tier snapshot resolution (`--snapshots-dir` → bundle `dist/snapshots/` → standalone `--promods-only` `gh release download snapshots-latest`); fail-closed `SHA256SUMS.txt` & `verify_snapshot_file()` on all 3 tiers; strict Core-ProMods snapshot parity on `sync_scope="all"` (no silent `snapshots-latest` fallback); symlink/junction rejection; `synthesize_promods_changenote()` canonical pack labels, patched count, weekly highlights, `<= 8,000` UTF-8 bytes, zero path/username/`.scs` leakage | unit | `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py -k "snapshot or changenote" -q` | ❌ Wave 0 (`tests/test_publish_promods_sync.py`) |
| PMSYNC-05 | `scripts/local_workshop_sync.ps1` AST parses cleanly, stays PS 5.1 compatible, resolves `$PSBoundParameters` (`CLI > env > JSON > default`) for all ProMods & smoke-probe keys, rejects expanded `$forbiddenKeys` (`steam_web_api_key`, `web_api_key` + 6 existing), rejects contradictory scope/smoke-probe combos, invalid JSON bools, and duplicate 4-IDs pre-flight (all via `_run_pwsh_redirected`); `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md` pass `tests/test_docs_sync.py` | launcher (`pwsh`) + doc sync | `uv run --offline python -u -m pytest tests/test_publish_local_sync.py tests/test_docs_sync.py -k "windows_local_sync or cli_reference or docs" -q` | ✅ extend `tests/test_publish_local_sync.py` + ✅ `tests/test_docs_sync.py` |

### Sampling Rate
- **Per task commit:** Targeted pytest file(s) + `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright`
- **Per wave merge:** `uv run --offline python -u -m pytest tests/test_publish_promods_sync.py tests/test_publish_local_sync.py tests/test_publish_steamcmd.py tests/test_publish_gate.py tests/test_publish_smoke_probe.py tests/test_cli_scaffold.py tests/test_docs_sync.py -q --tb=short`
- **Phase gate:** Full offline suite (`uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short`) + `ruff check` + `ruff format --check` + `basedpyright` + `git check-ignore -v state/promods_published.local.json` green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_publish_promods_sync.py` — new dedicated offline test suite covering `PMSYNC-02`, `PMSYNC-03`, and `PMSYNC-04` (local ledger, AST purity, 3-tier fail-closed snapshot resolution, single-build manifest restamping, changenote synthesis & zero leakage, selective advancement, and Core-vs-ProMods isolation).
- [ ] Extend `tests/test_publish_steamcmd.py` — add `PMSYNC-01` tests for `prepare_steamcmd_upload(..., profile="promods"|"core")` and CLI `publish steamcmd-prep --profile`.
- [ ] Extend `tests/test_publish_local_sync.py` — add 4-edition orchestration, CLI scope/flag/DI tests, RUF022 barrel export assertions, and `_run_pwsh_redirected` PowerShell launcher tests for `PMSYNC-03` & `PMSYNC-05`.
- [ ] Verify existing tests (`tests/test_publish_local_sync.py` strict `basedpyright` narrowing for optional `bundle_dir`/`gate_report`, `tests/test_publish_smoke_probe.py` forbidden credential flags, `tests/test_docs_sync.py` live parser sync) stay 100% green.

## Security Domain

`security_enforcement` is `true` (`security_asvs_level: 2`, `security_block_on: "medium"`) in `.planning/config.json` `[VERIFIED: .planning/config.json:37-39]`.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|------------------|
| V2 Authentication | yes | Zero stored credentials: passwordless native SteamCMD `cached_login` only (`STEAM_USERNAME` alone); `scripts/local_workshop_sync.ps1` `$forbiddenKeys` rejects all 8 secret/API-key JSON keys; zero secret CLI flags on `publish` subcommands (verified by `test_publish_smoke_probe.py:1806`). |
| V3 Session Management | no | No custom sessions; native SteamCMD local cache and `gh` CLI host sessions only. |
| V4 Access Control | yes | Strict public-vs-private Git isolation: `state/promods_published.local.json` gitignored, guard refuses `promods_state == state_path` or `published.json`, `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` frozen to 4 public Core files, ephemeral ProMods build roots strictly under `%TEMP%` (`assert_out_dir_not_tracked()`). |
| V5 Input Validation | yes | Strict Pydantic v2 (`strict=True, frozen=True, extra="forbid"`), positive pairwise-distinct 4-ID validation, fail-closed `SHA256SUMS.txt` + `verify_snapshot_file()`, `_assert_safe_bundle_path()` symlink/junction/traversal guards, VDF-outside-`contentfolder` assertion, strict PS 5.1 JSON boolean/enum validation, and sanitized changenotes (`<= 8,000` UTF-8 bytes, zero paths/usernames). |
| V6 Cryptography | yes | Stdlib `hashlib.sha256` (canonical Workshop hashing & snapshot digests) and constant-time `hmac.compare_digest` inside `registry/snapshot.py::verify_snapshot_file()` — never hand-rolled. |

### Known Threat Patterns for Local SteamCMD / PowerShell / ProMods Sync

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Public Git leakage of local ProMods metadata / pack inventory / local paths | Information Disclosure | Gitignore `state/promods_published.local.json`, refuse `published.json` target, freeze `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`, scrub paths/usernames/`.scs` filenames from changenotes & `error_summary`. |
| Tampered or mismatched snapshot fed to ProMods build | Tampering | Fail-closed `SHA256SUMS.txt` + `verify_snapshot_file(..., checksums_path=..., expected_edition=...)` asserting `ok and checksum_verified` across all 3 tiers; strict Core-ProMods parity on `sync_scope="all"`. |
| Symlink / NTFS junction escape in bundle `dist/snapshots/` or `--snapshots-dir` | Tampering / Information Disclosure | Enforce `_assert_safe_bundle_path()` / `is_symlink()` + `is_dir_junction()` + `is_relative_to()` containment before reading snapshots, checksums, or `manifest.sii`. |
| Item-ID cross-overwrite or silent degraded EU-only ProMods upload | Tampering / Integrity | Pairwise-distinct positive integer validation across all 4 configured Workshop IDs (both `local_workshop_sync.ps1` and `local_sync.py`), `require_all_packs=True` default (`--allow-partial-packs` explicit opt-in), and strict 4-key VDFs (`title`/`description`/`previewfile`/`visibility` forbidden). |
| Local JSON config credential storage or PowerShell injection | Elevation of Privilege / Disclosure | Parse `local_workshop_sync.local.json` strictly via `ConvertFrom-Json` (never `Invoke-Expression` or dot-sourcing), reject all 8 `$forbiddenKeys` (`steam_password`, `password`, `shared_secret`, `steam_shared_secret`, `config_vdf`, `steam_config_vdf`, `steam_web_api_key`, `web_api_key`), and validate JSON types/enums strictly before invoking `uv`. |

## Sources

### Primary (HIGH confidence)
- `D:/CODE/Ets2 Mod V2/.planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-CONTEXT.md` — Locked Phase 17 decisions `D-01`–`D-16` and scope boundaries.
- `D:/CODE/Ets2 Mod V2/src/ets2_realism/publish/vdf.py` — `PreparedSteamCmdUpload` (`124-137`), `format_plain_text_changenote` (`155-209`), `prepare_steamcmd_upload` (`432-483`).
- `D:/CODE/Ets2 Mod V2/src/ets2_realism/publish/local_sync.py` — `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` (`60-65`), `LocalSyncSummary` (`100-125`), `_resolve_bundle_paths` (`188-260`), `run_local_workshop_sync` (`442-868`), `render_local_sync_summary_text` (`878-931`).
- `D:/CODE/Ets2 Mod V2/src/ets2_realism/publish/ledger.py` — `PublishedLedger` (`56-61`), `compute_workshop_canonical_sha256` (`90-139`), `resolve_next_package_version` (`142-167`), `finalize_published_ledger` (`199-367`).
- `D:/CODE/Ets2 Mod V2/src/ets2_realism/publish/steamcmd.py` & `smoke_probe.py` — Phase 16 `smoke_probe` / `strict_smoke_probe` integration in `run_steamcmd_publish` (`567-695`).
- `D:/CODE/Ets2 Mod V2/src/ets2_realism/publish/__init__.py` — RUF022-sorted barrel exports (`1-249`).
- `D:/CODE/Ets2 Mod V2/src/ets2_realism/cli/publish_cmd.py` — `_handle_publish_steamcmd_prep`, `_handle_publish_local_sync`, `register_publish_parser` (`1-1396`).
- `D:/CODE/Ets2 Mod V2/src/ets2_realism/merge/promods_builder.py` & `promods_discovery.py` — `ProModsBuildReport`, `build_promods_edition`, `assert_out_dir_not_tracked`, canonical `layer_name` values.
- `D:/CODE/Ets2 Mod V2/src/ets2_realism/registry/snapshot.py` — `verify_snapshot_file()` and `_verify_and_parse_snapshot()` (`322-437`).
- `D:/CODE/Ets2 Mod V2/src/ets2_realism/validate/models.py` & `workshop.py` — `PackageProfile` (`12`) and `validate_workshop_package(..., profile=...)`.
- `D:/CODE/Ets2 Mod V2/scripts/local_workshop_sync.ps1` & `.cmd` — PS 5.1 launcher and `$forbiddenKeys` guard.
- `D:/CODE/Ets2 Mod V2/.github/workflows/phase-a-release.yml` — `dist/snapshots/` bundle layout (`241-254`) and rolling `snapshots-latest` release contract (`609-620`).
- `D:/CODE/Ets2 Mod V2/tests/{test_cli_scaffold,test_docs_sync,test_publish_local_sync,test_publish_steamcmd,test_publish_gate,test_publish_smoke_probe}.py` — AST DAG walls, RUF022/`sorted()` checks, `_run_pwsh_redirected`, and doc sync guards.
- `D:/CODE/Ets2 Mod V2/.agents/skills/scs-modding-wiki/docs/tools/scs_workshop_uploader/validation_errors_and_solutions_for_them.md` — SCS Workshop Uploader validation rules (`versions.sii`, `00001`–`00008`).

### Secondary (MEDIUM confidence)
- `D:/CODE/Ets2 Mod V2/.planning/research/{SUMMARY,ARCHITECTURE,PITFALLS}.md` — v2.1 cross-research synthesis and pitfalls blueprint.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — zero new dependencies; live versions verified directly via CLI and `pyproject.toml`.
- Architecture: HIGH — every module signature, AST DAG wall, workflow artifact contract, and test harness verified directly against repo HEAD.
- Pitfalls: HIGH — subtle codebase invariants (`ledger.py` `sorted(__all__)`, `_stage_fake_bundle` stub snapshots, `verify_snapshot_file` optional sibling behavior, PS 5.1 boolean parsing, strict `basedpyright` optional narrowing) all confirmed directly from live source.

**Research date:** 2026-12-27
**Valid until:** 2027-01-26 (30 days — stable internal Python/PowerShell codebase)
