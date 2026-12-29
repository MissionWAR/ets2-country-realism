---
status: complete
phase: ETS2R-17-4-edition-local-promods-workshop-auto-sync
source: [17-01-SUMMARY.md, 17-02-SUMMARY.md, 17-03-SUMMARY.md, 17-04-SUMMARY.md, 17-05-SUMMARY.md]
started: 2026-12-29T00:35:00Z
updated: 2026-12-29T20:26:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Profile-aware prepare_steamcmd_upload(..., profile='promods'|'core') and PreparedSteamCmdUpload.profile enforcing Offline SCS Validation (0 errors, 0 warnings), strict 4-key VDF outside contentfolder, idempotency, and concurrent directory isolation
expected: Profile-aware prepare_steamcmd_upload(..., profile='promods'|'core') and PreparedSteamCmdUpload.profile enforcing Offline SCS Validation (0 errors, 0 warnings), strict 4-key VDF outside contentfolder, idempotency, and concurrent directory isolation
result: pass
source: automated
coverage_id: 17-01-D1

### 2. Gitignored state/promods_published.local.json rule in .gitignore and LocalProModsLedger v1 atomic UTF-8 no-BOM LF persistence with BOM/CRLF/extra-key/directory/symlink/published.json isolation guards
expected: Gitignored state/promods_published.local.json rule in .gitignore and LocalProModsLedger v1 atomic UTF-8 no-BOM LF persistence with BOM/CRLF/extra-key/directory/symlink/published.json isolation guards
result: pass
source: automated
coverage_id: 17-01-D2

### 3. Structural _VersionedEditionState(Protocol) in publish/ledger.py widening resolve_next_package_version() for LocalProModsEditionState without altering publish/ledger.py:__all__
expected: Structural _VersionedEditionState(Protocol) in publish/ledger.py widening resolve_next_package_version() for LocalProModsEditionState without altering publish/ledger.py:__all__
result: pass
source: automated
coverage_id: 17-01-D3

### 4. AST-pure src/ets2_realism/publish/promods_sync.py with ProModsBuildOutput/ProModsBuildCallback DI and end-to-end vertical tracer run_local_promods_sync() preserving wall_specs['publish']
expected: AST-pure src/ets2_realism/publish/promods_sync.py with ProModsBuildOutput/ProModsBuildCallback DI and end-to-end vertical tracer run_local_promods_sync() preserving wall_specs['publish']
result: pass
source: automated
coverage_id: 17-01-D4

### 5. ResolvedProModsSnapshots model and 3-tier fail-closed resolve_promods_snapshots() enforcing --snapshots-dir -> bundle dist/snapshots/ -> standalone gh release download snapshots-latest precedence, non-blending boundaries, strict all parity, symlink/junction guards, and SHA256SUMS.txt verification across all 3 tiers
expected: ResolvedProModsSnapshots model and 3-tier fail-closed resolve_promods_snapshots() enforcing --snapshots-dir -> bundle dist/snapshots/ -> standalone gh release download snapshots-latest precedence, non-blending boundaries, strict all parity, symlink/junction guards, and SHA256SUMS.txt verification across all 3 tiers
result: pass
source: automated
coverage_id: 17-02-D1

### 6. Leak-free synthesize_promods_changenote() mapping logical packs into fixed deduplicated EU, TGS, ME, MA order, extracting sanitized weekly highlights from bundle CHANGELOG_{EDITION}.md (or clean header when absent), enforcing <=8,000 UTF-8 byte multi-byte truncation boundaries, and scrubbing local paths, .scs filenames, and Steam usernames
expected: Leak-free synthesize_promods_changenote() mapping logical packs into fixed deduplicated EU, TGS, ME, MA order, extracting sanitized weekly highlights from bundle CHANGELOG_{EDITION}.md (or clean header when absent), enforcing <=8,000 UTF-8 byte multi-byte truncation boundaries, and scrubbing local paths, .scs filenames, and Steam usernames
result: pass
source: automated
coverage_id: 17-02-D2

### 7. Surgical restamp_promods_manifest_version() updating universal/manifest.sii via SiiDocument with control-char/quote/symlink guards, canonical SHA-256 invariance assertion, and profile='promods' re-validation
expected: Surgical restamp_promods_manifest_version() updating universal/manifest.sii via SiiDocument with control-char/quote/symlink guards, canonical SHA-256 invariance assertion, and profile='promods' re-validation
result: pass
source: automated
coverage_id: 17-02-D3

### 8. Production run_local_promods_sync() engine delivering single-build weekly restamping, bundle-vs-clock build_date resolution, require_all_packs=True default, per-run temp cleanup, dry-run preview, pre-flight/per-edition failure isolation, Phase 16 smoke-probe forwarding, selective local ledger advancement, and AST DAG purity
expected: Production run_local_promods_sync() engine delivering single-build weekly restamping, bundle-vs-clock build_date resolution, require_all_packs=True default, per-run temp cleanup, dry-run preview, pre-flight/per-edition failure isolation, Phase 16 smoke-probe forwarding, selective local ledger advancement, and AST DAG purity
result: pass
source: automated
coverage_id: 17-02-D4

### 9. Extended LocalSyncSummary (sync_scope, optional bundle_dir/gate_report, promods_editions, promods_finalization), _ResolvedBundlePaths.snapshots_dir symlink/junction guard, and canonical 4-edition sequential orchestration in run_local_workshop_sync()
expected: Extended LocalSyncSummary (sync_scope, optional bundle_dir/gate_report, promods_editions, promods_finalization), _ResolvedBundlePaths.snapshots_dir symlink/junction guard, and canonical 4-edition sequential orchestration in run_local_workshop_sync()
result: pass
source: automated
coverage_id: 17-03-D1

### 10. Core anomaly gate exit-2 blocking across all 4 editions, bidirectional Core-vs-ProMods failure isolation, and standalone sync_scope='promods' Core/Git no-op safety
expected: Core anomaly gate exit-2 blocking across all 4 editions, bidirectional Core-vs-ProMods failure isolation, and standalone sync_scope='promods' Core/Git no-op safety
result: pass
source: automated
coverage_id: 17-03-D2

### 11. Frozen 4-file LOCAL_SYNC_ALLOWLISTED_GIT_FILES excluding state/promods_published.local.json from --git-commit, RUF022 3-group publish/__init__.py barrel exports, and preserved publish/ -/-> merge/ AST DAG isolation
expected: Frozen 4-file LOCAL_SYNC_ALLOWLISTED_GIT_FILES excluding state/promods_published.local.json from --git-commit, RUF022 3-group publish/__init__.py barrel exports, and preserved publish/ -/-> merge/ AST DAG isolation
result: pass
source: automated
coverage_id: 17-03-D3

### 12. Exposed --profile {core,promods} (default core) on ets2-realism publish steamcmd-prep forwarding to prepare_steamcmd_upload() and emitting profile in JSON and text output
expected: Exposed --profile {core,promods} (default core) on ets2-realism publish steamcmd-prep forwarding to prepare_steamcmd_upload() and emitting profile in JSON and text output
result: pass
source: automated
coverage_id: 17-04-D1

### 13. Added _resolve_sync_scope() and all 9 zero-credential ProMods CLI flags with strictly opt-in STEAM_PROMODS_*_ITEM_ID and ETS2_MOD_DIR env fallbacks on ets2-realism publish local-sync
expected: Added _resolve_sync_scope() and all 9 zero-credential ProMods CLI flags with strictly opt-in STEAM_PROMODS_*_ITEM_ID and ETS2_MOD_DIR env fallbacks on ets2-realism publish local-sync
result: pass
source: automated
coverage_id: 17-04-D2

### 14. Wired _build_promods_for_local_sync() top-of-DAG CLI DI adapter wrapping merge.build_promods_edition() into ProModsBuildOutput while preserving wall_specs['publish'] AST DAG isolation
expected: Wired _build_promods_for_local_sync() top-of-DAG CLI DI adapter wrapping merge.build_promods_edition() into ProModsBuildOutput while preserving wall_specs['publish'] AST DAG isolation
result: pass
source: automated
coverage_id: 17-04-D3

### 15. Upgraded scripts/local_workshop_sync.ps1 (strictly PS 5.1 compatible, UTF-8 no-BOM LF-only) with 11 ProMods & smoke-probe parameters, Resolve-JsonBoolSetting, 8-key $forbiddenKeys guard, CLI > env > JSON > default precedence, pre-flight conflict/4-ID validation, and Core-only ProMods non-leakage
expected: Upgraded scripts/local_workshop_sync.ps1 (strictly PS 5.1 compatible, UTF-8 no-BOM LF-only) with 11 ProMods & smoke-probe parameters, Resolve-JsonBoolSetting, 8-key $forbiddenKeys guard, CLI > env > JSON > default precedence, pre-flight conflict/4-ID validation, and Core-only ProMods non-leakage
result: pass
source: automated
coverage_id: 17-05-D1

### 16. Updated docs/WORKSHOP_PUBLISHING.md with 4-edition scripts/local_workshop_sync.local.json template (3846827813 / 3846828948), 8-key secret rejection, Friday 4-edition Windows Task Scheduler runbook, mid-week --promods-only runbook, and gitignored state/promods_published.local.json recovery instructions
expected: Updated docs/WORKSHOP_PUBLISHING.md with 4-edition scripts/local_workshop_sync.local.json template (3846827813 / 3846828948), 8-key secret rejection, Friday 4-edition Windows Task Scheduler runbook, mid-week --promods-only runbook, and gitignored state/promods_published.local.json recovery instructions
result: pass
source: automated
coverage_id: 17-05-D2

### 17. Synchronized docs/CLI_REFERENCE.md 100% with live build_parser() documenting --profile on publish steamcmd-prep, all 9 new ProMods flags on publish local-sync, and STEAM_PROMODS_SUMMER_ITEM_ID / STEAM_PROMODS_WINTER_ITEM_ID + ETS2_MOD_DIR environment variables
expected: Synchronized docs/CLI_REFERENCE.md 100% with live build_parser() documenting --profile on publish steamcmd-prep, all 9 new ProMods flags on publish local-sync, and STEAM_PROMODS_SUMMER_ITEM_ID / STEAM_PROMODS_WINTER_ITEM_ID + ETS2_MOD_DIR environment variables
result: pass
source: automated
coverage_id: 17-05-D3

### 18. Confirm All 17 Auto-Covered Phase 17 Deliverables
expected: All 17 Phase 17 deliverables across Plans 17-01..17-05 are covered by passing automated tests; confirm they match expectations or report any issue to investigate.
result: pass

### 19. Run `scripts\local_workshop_sync.cmd -ProModsOnly -DryRun` against the maintainer's real local `<Documents>\Euro Truck Simulator 2\mod` ProMods archives (`EU + TGS + ME + MA`) and authenticated `gh` CLI.
expected: Downloads `snapshots-latest` verified fail-closed via `SHA256SUMS.txt`, builds ProMods Summer & Winter (`require_all_packs=True`), passes Offline SCS Workshop Validation under `profile='promods'` (`0` errors, `0` warnings), emits leak-free plain-text changenotes (`EU, TGS, ME, MA`), performs zero SteamCMD uploads / smoke-probe HTTP / ledger writes, and leaves `git status` clean.
result: [pending]

### 20. Explicitly review and sign off all 5 ADR-550 D4 judgment-tier `must_haves.prohibitions` (`17-01` Option C public Git IP boundary, `17-02` zero local path/username/archive leakage after `WR-03`/`CR-01` fixes, `17-03` `require_all_packs=True` safety default & strict 4-key VDF metadata preservation after `WR-05` fix, `17-04` strictly opt-in ambient `STEAM_PROMODS_*` env vars, `17-05` zero stored secrets in local JSON/launcher).
expected: Maintainer explicitly confirms all 5 judgment-tier prohibitions hold (`unverified-prohibition — human review recommended`; `17-UAT.md` confirmed the 17 auto-covered deliverables but did not yet record explicit sign-off per prohibition).
result: [pending]

### 21. Confirm `docs/WORKSHOP_PUBLISHING.md` Windows Task Scheduler runbook (`-IncludeProMods -NoPause` under interactive user account, never `SYSTEM`, ~`07:00 UTC` Friday) and interactive `steamcmd.exe +login <user> +quit` cached-session recovery ergonomics match the maintainer's workstation workflow.
expected: Scheduled/double-click invocation aligns with local timezone and SteamCMD cached-login expiry recovery.
result: [pending]

## Summary

total: 21
passed: 18
issues: 0
pending: 3
skipped: 0
blocked: 0

## Gaps

[none yet]
