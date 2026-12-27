# Phase 17: 4-Edition Local ProMods Workshop Auto-Sync - Context

**Gathered:** 2026-12-27
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 17 delivers zero-cloud-secret 4-edition local Workshop automation enabling the maintainer to rebuild, offline-validate under `profile="promods"`, diff-gate against a private gitignored local ledger, and sequentially upload **ProMods Summer (`3846827813`)** and **ProMods Winter (`3846828948`)** alongside **Core Summer/Winter** from one `ets2-realism publish local-sync` command or Windows Task Scheduler run without leaking ProMods metadata into public Git history. Specifically, it delivers:
- **Profile-Aware VDF Staging (`PMSYNC-01`):** `publish/vdf.py::prepare_steamcmd_upload()` gains `profile: PackageProfile = "core"` so ProMods uploads pass Offline SCS Workshop Validation under `profile="promods"` (`0` errors, `0` warnings) before emitting strict 4-key update VDFs strictly outside `contentfolder`, with `--profile {core,promods}` exposed on `publish steamcmd-prep` and recorded on `PreparedSteamCmdUpload`.
- **Gitignored Local ProMods Ledger (`PMSYNC-02`):** New `src/ets2_realism/publish/promods_sync.py` tracks ProMods Summer & Winter canonical SHA-256 hashes, snapshot hashes, discovered logical packs, and weekly ISO-week `package_version` exclusively in gitignored `state/promods_published.local.json` (added to `.gitignore` and strictly excluded from `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`), keeping tracked `state/published.json` (`schema_version: 1`) strictly Vanilla+DLC Core-only.
- **4-Edition Sequential Orchestration & AST DAG Isolation (`PMSYNC-03`):** `ets2-realism publish local-sync` supports `--sync-scope {core,promods,all}` + `--include-promods` / `--promods-only` via a CLI-injected `ProModsBuildCallback` wired from `cli/publish_cmd.py` (preserving `publish/ -/-> merge/` AST DAG wall), enforcing pairwise-distinct 4-ID validation, `require_all_packs=True` safety default (`--allow-partial-packs` escape hatch), single-build weekly ISO-week manifest restamping + canonical hash diff-gating, and independent bidirectional Core-vs-ProMods failure isolation.
- **Fail-Closed Snapshot Resolution & ProMods Changenotes (`PMSYNC-04`):** 3-tier snapshot resolution (`--snapshots-dir` → Phase A bundle `dist/snapshots/` → standalone `--promods-only` fallback via `gh release download snapshots-latest`, all verified fail-closed via `SHA256SUMS.txt` / `verify_snapshot_file()`), plus concise plain-text ProMods changenote synthesis (logical packs discovered, patched country count, weekly changes when available, `<= 8,000` UTF-8 bytes, zero local path/filename/username leakage).
- **Windows Launchers & Runbook Sync (`PMSYNC-05`):** PowerShell 5.1-compatible `scripts/local_workshop_sync.ps1` (`scripts/local_workshop_sync.cmd` forwarding `%*`) and gitignored `scripts/local_workshop_sync.local.json` supporting ProMods sync and strict smoke-probe settings (`-SyncScope`, `-IncludeProMods`, `-ProModsOnly`, `-ProModsSummerItemId`, `-ProModsWinterItemId`, `-ModDir`, `-SnapshotsDir`, `-ProModsState`, `-AllowPartialPacks`, `-StrictSmokeProbe`, `-NoSmokeProbe`, plus env vars & JSON keys) while hardening `$forbiddenKeys` secret-rejection guards, documented in `docs/WORKSHOP_PUBLISHING.md` and `docs/CLI_REFERENCE.md`.

Out of scope for Phase 17 (belongs in Phase 18 or explicitly excluded):
- Python `3.14` `sysmon` branch coverage, `compat-py312` CI job, closure of the 3 minor v2.0 advisories (`_io.py` `is_junction()`, `vdf.py` glob-italic regex, `phase-a-release.yml` `curl` retries), and `2.1.0` version bump (**Phase 18**).
- Cloud GitHub Actions auto-publishing for ProMods editions (violates Option C IP boundary & ProMods EULA).
- Writing ProMods state, pack lists, or item IDs into tracked `state/published.json` or public `CHANGELOG_{SUMMER,WINTER}.md`.
- Adding any new PyPI dependencies (`uv.lock` stays untouched) or weakening `wall_specs["publish"]` in `tests/test_cli_scaffold.py`.

</domain>

<decisions>
## Implementation Decisions

### 1. Sync Scope CLI Flags, `steamcmd-prep` Profile & Summary Schema (`PMSYNC-01`, `PMSYNC-03`)
- **D-01:** Expose both `--sync-scope {core,promods,all}` (default `core`) and convenience aliases `--include-promods` (`all`) and `--promods-only` (`promods`) on `ets2-realism publish local-sync`, resolved through a dedicated post-parse helper rejecting contradictory combinations (`--include-promods` + `--promods-only`, `--sync-scope core` + `--include-promods`/`--promods-only`, `--sync-scope all` + `--promods-only`, `--sync-scope promods` + `--include-promods`) with exit code `1`.
- **D-02:** Keep ProMods sync strictly opt-in via explicit scope selection (`--sync-scope all|promods`, `--include-promods`, or `--promods-only`): ambient `STEAM_PROMODS_SUMMER_ITEM_ID` / `STEAM_PROMODS_WINTER_ITEM_ID` environment variables alone never trigger ProMods builds during Core-only runs.
- **D-03:** Add `profile: PackageProfile = "core"` to `publish/vdf.py::prepare_steamcmd_upload()` (forwarding `profile` to `validate_workshop_package()` so ProMods stages under `profile="promods"` with `0` errors and `0` warnings before emitting strict 4-key update VDFs outside `contentfolder`), expose `--profile {core,promods}` (default `core`) on `ets2-realism publish steamcmd-prep`, and record `profile: PackageProfile = "core"` on `PreparedSteamCmdUpload`.
- **D-04:** Keep `LocalSyncSummary.editions` strictly Core-keyed (`dict[Season, LocalSyncEditionOutcome]`), add `sync_scope: LocalSyncScope = "core"`, `promods_editions: dict[Season, LocalSyncProModsEditionOutcome] = Field(default_factory=dict)` (recording `edition`, `status`, `publishedfileid`, `payload_sha256`, `package_version`, `snapshot_sha256`, `packs_discovered`, `countries_patched`, `pm_fuel_modules_emitted`, `receipt`, `error_summary`), and `promods_finalization: LocalProModsFinalizationResult | None = None`; write ProMods receipts to `<receipts_dir>/promods-{edition}-receipt.json` and render a dedicated `ProMods Editions:` section in `render_local_sync_summary_text()` omitted cleanly on `sync_scope="core"` runs. — **Reversibility:** costly — `LocalSyncSummary` JSON schema is consumed by local automation, CLI `--json` callers, and tests across `test_publish_local_sync.py`.

### 2. Local ProMods Ledger, AST DAG DI & Failure Isolation (`PMSYNC-02`, `PMSYNC-03`)
- **D-05:** Implement `src/ets2_realism/publish/promods_sync.py` with a dedicated gitignored local ledger `state/promods_published.local.json` (`LocalProModsLedger`, `schema_version: Literal[1] = 1`, recording `anchor_date`, `baseline_game_version`, `country_count`, `vanilla_country_count`, `promods_country_count`, `file_count`, `package_version`, `payload_sha256`, `snapshot_sha256`, `packs_discovered`, `pm_fuel_modules_emitted`); add `state/promods_published.local.json` to `.gitignore`, enforce a guard refusing `promods_state_path.resolve() == state_path.resolve()` or filename `published.json`, and keep tracked `state/published.json` and `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` strictly Vanilla+DLC Core-only. — **Reversibility:** one-way — public `state/published.json` (`schema_version: 1`) and public Git history must never absorb local ProMods metadata or pack inventories.
- **D-06:** Inject `merge.build_promods_edition` into `publish/local_sync.py` / `publish/promods_sync.py` strictly through a typed `ProModsBuildCallback` protocol wired from `cli/publish_cmd.py` (keeping `wall_specs["publish"]` `publish/ -/-> merge/` untouched), default Workshop ProMods sync to `require_all_packs=True` with an explicit `--allow-partial-packs` escape hatch, and enforce pairwise-distinct positive integer validation across all configured non-None Workshop item IDs (`summer`, `winter`, `promods_summer`, `promods_winter`).
- **D-07:** Enforce bidirectional Core-vs-ProMods failure isolation once the Core anomaly gate allows upload (on `sync_scope="all"`, a blocked Core anomaly gate returns exit `2` before any of the 4 editions uploads): Core finalizes `state/published.json`, `state/prices.lock.json`, `CHANGELOG_{SUMMER,WINTER}.md`, `--git-commit`, and `--git-push` based strictly on `core_ok` even if a ProMods edition fails (overall `summary.ok = False`, `exit_code = 1`), and conversely a Core SteamCMD upload failure after gate-allow does not abort ProMods execution.
- **D-08:** In standalone `--promods-only` (`sync_scope="promods"`) mode without a Core Phase A bundle, make `LocalSyncSummary.bundle_dir: Path | None = None` and `LocalSyncSummary.gate_report: AnomalyGateReport | None = None` (always populated on `core` and `all` runs), mark Core `editions` as `skipped_not_targeted`, and keep Core `state/published.json`, `state/prices.lock.json`, `CHANGELOG_{SUMMER,WINTER}.md`, and Git untouched (treating `--git-commit` / `--git-push` as a clean no-op so shared launcher configs keep working in `--promods-only` mode).
- **D-09:** Record both pre-flight ProMods failures (e.g., missing packs under `require_all_packs=True`, missing/corrupt snapshots) and per-edition build/validation/upload/strict-probe failures as structured `status="failed"` outcomes with `error_summary` in `promods_editions` (so Core's summary and finalization are never lost on `--sync-scope all`), and advance `state/promods_published.local.json` selectively per confirmed `ok=True` ProMods edition (Summer advances even if Winter fails).

### 3. Snapshot Resolution, Weekly Restamping & ProMods Changenotes (`PMSYNC-04`)
- **D-10:** Resolve ProMods snapshots strictly in precedence order `--snapshots-dir` → Phase A bundle `dist/snapshots/` (with symlink/junction containment checks via `_assert_safe_bundle_path()`) → `gh release download snapshots-latest`, enforcing **fail-closed `SHA256SUMS.txt` verification via `verify_snapshot_file()` across all 3 tiers** (rejecting missing or mismatched `SHA256SUMS.txt`).
- **D-11:** Enforce strict Core-ProMods snapshot parity on `--sync-scope all` (if the Phase A bundle lacks `dist/snapshots/` and `--snapshots-dir` was not explicitly supplied, fail ProMods cleanly rather than silently downloading `snapshots-latest`); reserve `gh release download snapshots-latest` strictly for standalone `--promods-only` when neither `--snapshots-dir` nor `--bundle-dir` is supplied.
- **D-12:** Perform fast single-build ProMods weekly ISO-week `package_version` restamping: derive `build_date` from `release_summary.build_date` whenever a Phase A bundle is present (keeping Core & ProMods ISO weeks identical even if synced the next day) and from UTC `date.fromtimestamp(clock())` in standalone `--promods-only`; build once into an ephemeral temp root via `ProModsBuildCallback`, compute `compute_workshop_canonical_sha256()`, diff-gate against `state/promods_published.local.json`, resolve next version via `resolve_next_package_version()`, and when `final_version != initial_version`, surgically restamp `universal/manifest.sii` via `SiiDocument`, assert canonical SHA-256 invariance, and re-validate under `profile="promods"` before staging.
- **D-13:** Synthesize concise plain-text ProMods changenotes in `publish/promods_sync.py` combining a structured ProMods header (edition, `package_version`, `build_date`, canonical logical pack labels e.g. `EU, TGS, ME, MA` — never `.scs` filenames or filesystem paths, patched country breakdown, ProMods fuel modules, short snapshot SHA-256) plus sanitized weekly change highlights extracted from bundle `CHANGELOG_{EDITION}.md` when available, formatted via `format_plain_text_changenote()` (`<= 8,000` UTF-8 bytes, zero local paths or usernames, never touching public `CHANGELOG_{SUMMER,WINTER}.md`).

### 4. Windows Launcher (`local_workshop_sync.ps1`) & Documentation (`PMSYNC-05`)
- **D-14:** Extend `scripts/local_workshop_sync.ps1` (strictly PowerShell 5.1 compatible, `scripts/local_workshop_sync.cmd` forwarding `%*`) using `$PSBoundParameters` precedence (`CLI > env > scripts/local_workshop_sync.local.json > default`) supporting `-SyncScope` (`core|promods|all`), `-IncludeProMods`, `-ProModsOnly`, `-ProModsSummerItemId`, `-ProModsWinterItemId`, `-ModDir`, `-SnapshotsDir`, `-ProModsState`, `-AllowPartialPacks`, `-StrictSmokeProbe`, `-NoSmokeProbe`, and matching JSON keys (`sync_scope`, `include_promods`, `promods_summer_item_id`, `promods_winter_item_id`, `mod_dir`, `snapshots_dir`, `promods_state`, `allow_partial_packs`, `smoke_probe`, `strict_smoke_probe`), rejecting contradictory combos before spawning `uv`.
- **D-15:** Standardize ProMods environment variables on `STEAM_PROMODS_SUMMER_ITEM_ID`, `STEAM_PROMODS_WINTER_ITEM_ID`, and existing `ETS2_MOD_DIR` across both `cli/publish_cmd.py` and `scripts/local_workshop_sync.ps1`, expand `$forbiddenKeys` in `local_workshop_sync.ps1` to reject `steam_web_api_key` and `web_api_key` alongside the 6 existing Steam credential keys, and enforce defense-in-depth pairwise-distinct 4-ID validation across all non-empty configured item IDs in both `local_workshop_sync.ps1` (pre-flight) and `publish/local_sync.py`.
- **D-16:** Update `docs/WORKSHOP_PUBLISHING.md` with a complete 4-edition `scripts/local_workshop_sync.local.json` template (documenting public ProMods IDs `3846827813` / `3846828948` alongside placeholder Core IDs), Friday 4-edition Windows Task Scheduler runbook, mid-week `--promods-only` ProMods-update runbook, and gitignored `state/promods_published.local.json` recovery instructions, and synchronize `docs/CLI_REFERENCE.md` to live `build_parser()` (keeping `tests/test_docs_sync.py` green).

### the agent's Discretion
- Exact internal helper names, `ProModsBuildResult` lightweight DTO shape inside `publish/promods_sync.py` (decoupled from `merge/promods_builder.py:ProModsBuildReport`), and logical pack label formatting (`promods_eu_def` → `EU`, etc.) inside `synthesize_promods_changenote()`.
- Exact `render_local_sync_summary_text()` layout for the `ProMods Editions:` and `ProMods Ledger:` lines (subject to clean omission on `sync_scope="core"` runs and zero secret/path leakage).
- Plan decomposition and wave ordering (e.g., Wave 1: `vdf.py` `profile` + `.gitignore` + `promods_sync.py` core ledger/snapshot/changenote/sync engine → Wave 2: `local_sync.py` 4-edition orchestration + `publish/__init__.py` exports → Wave 3: `cli/publish_cmd.py` DI wiring & flags → Wave 4: `scripts/local_workshop_sync.ps1` + PowerShell tests + `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md` sync).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing Phase 17:**

### Project & Milestone Specs
- `.planning/PROJECT.md` — Core value, v2.1 4-edition local ProMods sync goal, Option C ProMods IP boundary, zero-new-PyPI-deps and AST DAG constraints.
- `.planning/REQUIREMENTS.md` — Requirements `PMSYNC-01` through `PMSYNC-05` and explicit v2.1 Out-of-Scope boundaries.
- `.planning/ROADMAP.md` — Phase 17 goal, 5 success criteria, and "Research: Skip" directive.
- `.planning/STATE.md` — Locked v2.1 architectural decisions (`ProModsBuildCallback` DI, `state/promods_published.local.json`, Phase 15 & 16 completion context).

### Prior Phase & v2.1 Research Blueprints
- `.planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-CONTEXT.md` — Phase 16 smoke-probe CLI/receipt contracts inherited by ProMods uploads.
- `.planning/research/SUMMARY.md` — Cross-research reconciliation locking `ProModsBuildCallback` DI and `state/promods_published.local.json`.
- `.planning/research/ARCHITECTURE.md` — Pattern 1 (4-edition local sync data flow, `LocalProModsLedger` schema, fast single-build restamp, AST DAG matrix).
- `.planning/research/FEATURES.md` — Section 1 (4-edition observable operator behavior and anti-features).
- `.planning/research/PITFALLS.md` — Pitfalls 1–5 (AST wall, hardcoded `profile="core"`, repo contamination, partial-pack overwrites, `package_version` anchor freeze, `SHA256SUMS.txt` gap).

### Existing Source, Script, Doc & Test Files
- `src/ets2_realism/publish/vdf.py` — `prepare_steamcmd_upload()`, `PreparedSteamCmdUpload`, `format_plain_text_changenote()`, `WorkshopUpdateVdfSpec`.
- `src/ets2_realism/publish/local_sync.py` — `run_local_workshop_sync()`, `LocalSyncSummary`, `_ResolvedBundlePaths`, `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`, `_assert_safe_bundle_path()`, `render_local_sync_summary_text()`.
- `src/ets2_realism/publish/ledger.py` — `compute_workshop_canonical_sha256()`, `resolve_next_package_version()`, `PublishedEditionState`, `PublishedLedger`, `finalize_published_ledger()`.
- `src/ets2_realism/publish/steamcmd.py` — `run_steamcmd_publish()`, `SteamCmdPublishReceipt`, `write_publish_receipt()`.
- `src/ets2_realism/publish/__init__.py` — RUF022-sorted public exports for `publish/`.
- `src/ets2_realism/cli/publish_cmd.py` — `_handle_publish_local_sync()`, `_handle_publish_steamcmd_prep()`, `register_publish_parser()`.
- `src/ets2_realism/merge/promods_builder.py` — `build_promods_edition()`, `ProModsBuildReport`, `assert_out_dir_not_tracked()`.
- `src/ets2_realism/registry/snapshot.py` — `verify_snapshot_file()`, `load_realism_snapshot()`.
- `src/ets2_realism/validate/models.py` & `src/ets2_realism/validate/workshop.py` — `PackageProfile`, `validate_workshop_package(..., profile="promods")`.
- `scripts/local_workshop_sync.ps1` & `scripts/local_workshop_sync.cmd` — Windows launchers and `$forbiddenKeys` guard.
- `.gitignore` — Add `state/promods_published.local.json`.
- `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md` — Publishing runbook and live-parser-synced CLI reference.
- `tests/test_cli_scaffold.py` (`test_phase5_ast_dag_isolation_walls`), `tests/test_publish_local_sync.py`, `tests/test_publish_steamcmd.py`, `tests/test_docs_sync.py`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/ets2_realism/publish/ledger.py::compute_workshop_canonical_sha256()` & `resolve_next_package_version()` — Already strip `universal/manifest.sii` `package_version` to `"__CANONICAL__"` via `SiiDocument` and compute ISO-week versions (`1.62-YYYY.WW[.N]`). Note: `resolve_next_package_version()` accepts `PublishedEditionState | None`, so either adapt via a tiny `Protocol` (matching `payload_sha256` & `package_version`) or convert `LocalProModsEditionState` cleanly without coupling `ledger.py` to ProMods.
- `src/ets2_realism/sii/document.py::SiiDocument` — Already imported in `publish/ledger.py` (permitted by `wall_specs["publish"]`); ideal for surgical `package_version` restamping in `universal/manifest.sii` without rebuilding multi-GB ProMods archives twice.
- `src/ets2_realism/publish/_io.py` — Stdlib-only `write_bytes_atomic()`, `read_utf8_no_bom()`, and `is_dir_junction()` shared across `publish/`.
- `src/ets2_realism/registry/snapshot.py::verify_snapshot_file()` — Constant-time `hmac.compare_digest` `SHA256SUMS.txt` verification + `RealismSnapshot` v1 validation (`registry/` is already permitted inside `publish/`).
- `src/ets2_realism/publish/vdf.py::format_plain_text_changenote()` — Strips Markdown, rejects disallowed control chars, and enforces the `<= 8,000` UTF-8 byte Steam limit cleanly.

### Established Patterns
- **CLI Dependency Injection Across AST Walls:** Matches `cli/baseline_cmd.py::_run_verify_build_smoke` injected into `baseline/refresh.py`. `publish/promods_sync.py` defines a small frozen `ProModsBuildOutput` DTO + `ProModsBuildCallback` protocol; `cli/publish_cmd.py` wraps `merge.build_promods_edition()` into that callback, keeping `publish/` 100% free of `merge/` imports.
- **Symlink/Junction Containment on Bundle Paths:** `publish/local_sync.py::_assert_safe_bundle_path()` already guards bundle files/dirs against symlinks, Windows directory junctions, and path traversal; extend `_ResolvedBundlePaths` with `snapshots_dir: Path | None` using the exact same guard so existing Core-only test fixtures (which lack valid `dist/snapshots/`) stay 100% green when `sync_scope="core"`.
- **Non-Interactive Windows `pwsh` Testing:** `tests/test_publish_local_sync.py` already uses `_run_pwsh_redirected()` (from Phase 14.1) to test `scripts/local_workshop_sync.ps1` reliably on Windows without pipe-EOF hangs; extend that exact test harness for ProMods/smoke-probe flags, `$forbiddenKeys`, duplicate IDs, and `$PSBoundParameters` precedence.

### Integration Points
- `src/ets2_realism/publish/vdf.py` — Add `profile: PackageProfile = "core"` to `prepare_steamcmd_upload()` and `PreparedSteamCmdUpload`.
- `src/ets2_realism/publish/promods_sync.py` [NEW] — `LocalProModsEditionState`, `LocalProModsLedger`, `LocalProModsFinalizationResult`, `LocalSyncProModsEditionOutcome`, `ProModsBuildOutput`, `ProModsBuildCallback`, `ProModsSyncConfig`, `load_local_promods_ledger()`, `write_local_promods_ledger()`, `resolve_promods_snapshots()`, `restamp_promods_manifest_version()`, `synthesize_promods_changenote()`, `run_local_promods_sync()`.
- `src/ets2_realism/publish/local_sync.py` — Add `LocalSyncScope`, optional `bundle_dir`/`gate_report`, `promods_editions`, `promods_finalization`, pairwise-distinct 4-ID guard, `snapshots_dir` on `_ResolvedBundlePaths`, bidirectional Core-vs-ProMods isolation, and `ProMods Editions:` text rendering.
- `src/ets2_realism/publish/__init__.py` — RUF022-sorted exports for all new `promods_sync` and `local_sync` public symbols.
- `src/ets2_realism/cli/publish_cmd.py` — Add `--profile` to `publish steamcmd-prep`, add `--sync-scope` / `--include-promods` / `--promods-only` / `--promods-summer-item-id` / `--promods-winter-item-id` / `--mod-dir` / `--snapshots-dir` / `--promods-state` / `--allow-partial-packs` to `publish local-sync`, wire `merge.build_promods_edition` DI adapter.
- `.gitignore` — Add `state/promods_published.local.json`.
- `scripts/local_workshop_sync.ps1` — PS 5.1 `$PSBoundParameters` precedence for ProMods & smoke-probe toggles, canonical env vars, expanded `$forbiddenKeys`, pre-flight pairwise-distinct 4-ID check.
- `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md` — 4-edition runbooks + live-parser CLI reference sync.

</code_context>

<specifics>
## Specific Ideas

- Never leak local paths (`C:\Users\...`), Windows/Steam usernames, or `.scs` archive filenames into synthesized ProMods changenotes or `state/promods_published.local.json`; record only canonical logical pack names (e.g., `promods_eu_def` / `EU`, `promods_tgs_defmap` / `TGS`, `promods_me_defmap` / `ME`, `promods_ma_defmap` / `MA`).
- Verify `git check-ignore -v state/promods_published.local.json` exits `0` and add explicit unit tests proving `--git-commit` NEVER stages `state/promods_published.local.json` or any ProMods file.
- Verify `tests/test_cli_scaffold.py::test_phase5_ast_dag_isolation_walls` passes with zero modifications to `wall_specs["publish"]`, and `tests/test_docs_sync.py` stays green after updating `docs/WORKSHOP_PUBLISHING.md` and `docs/CLI_REFERENCE.md`.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within Phase 17 scope. (Python `3.14` `sysmon` branch coverage, `compat-py312` CI job, v2.0 advisory fixes, and `2.1.0` version bump are already scheduled in Phase 18.)

</deferred>

---

*Phase: 17-4-edition-local-promods-workshop-auto-sync*
*Context gathered: 2026-12-27*
