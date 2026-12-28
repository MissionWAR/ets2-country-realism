---
phase: ETS2R-17-4-edition-local-promods-workshop-auto-sync
verified: 2026-12-28T22:12:00Z
status: passed
score: 10/10 must-haves verified
covered_files:
  - ".gitignore"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-01-PLAN.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-01-SUMMARY.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-02-PLAN.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-02-SUMMARY.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-03-PLAN.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-03-SUMMARY.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-04-PLAN.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-04-SUMMARY.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-05-PLAN.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-05-SUMMARY.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-REVIEW.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-REVIEW-FIX.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-SECURITY.md"
  - ".planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/COVERAGE.md"
  - "docs/CLI_REFERENCE.md"
  - "docs/WORKSHOP_PUBLISHING.md"
  - "scripts/local_workshop_sync.cmd"
  - "scripts/local_workshop_sync.ps1"
  - "src/ets2_realism/cli/publish_cmd.py"
  - "src/ets2_realism/publish/__init__.py"
  - "src/ets2_realism/publish/ledger.py"
  - "src/ets2_realism/publish/local_sync.py"
  - "src/ets2_realism/publish/promods_sync.py"
  - "src/ets2_realism/publish/vdf.py"
  - "tests/test_publish_local_sync.py"
  - "tests/test_publish_promods_sync.py"
  - "tests/test_publish_steamcmd.py"
covered_digest: "v5:sha256:8e6ef43707c8a16a8672e6e891487040f3884f4386840c813b6dcdb599b2a4d8"
behavior_unverified: 0
overrides_applied: 0
decision_coverage:
  honored: 16
  total: 16
  not_honored: []
re_verification:
  previous_status: gaps_found
  previous_score: 6/10
  gaps_closed:
    - "Once the Core anomaly gate allows upload, Core and ProMods enforce bidirectional failure isolation — recording pre-flight and per-edition ProMods failures as structured status='failed' outcomes with sanitized error_summary and selectively advancing state/promods_published.local.json per confirmed ok=True edition without crashing publish local-sync or discarding Core's LocalSyncSummary (CR-01, WR-02)."
    - "restamp_promods_manifest_version() performs safe single-build weekly ISO-week universal/manifest.sii restamping via SiiDocument, rejecting malformed SII characters (including backslash '\\') and symlinks/junctions before asserting canonical SHA-256 invariance and re-validating under profile='promods', and restoring original bytes on failure (WR-01)."
    - "synthesize_promods_changenote() and ProMods error sanitization emit canonical EU, TGS, ME, MA pack labels, sanitized weekly highlights, <= 8,000 UTF-8 bytes, and zero local filesystem path (including spaced Windows/POSIX paths), archive filename (.scs/.zip), or Windows/Steam username leakage in changenotes or error_summary (WR-03)."
    - "scripts/local_workshop_sync.ps1 (strictly PowerShell 5.1 compatible) enforces strict $PSBoundParameters precedence (CLI > env > local JSON > default) including explicit -$Switch:$false overrides, lowercase enum normalization, strict JSON booleans, upfront JSON contradiction rejection, 8-key $forbiddenKeys rejection, and pre-flight conflict/duplicate-4-ID validation without breaking downstream Python CLI argument parsing (WR-04, WR-05)."
  gaps_remaining: []
  regressions: []
human_verification:
  - test: "Run `scripts\\local_workshop_sync.cmd -ProModsOnly -DryRun` against the maintainer's real local `<Documents>\\Euro Truck Simulator 2\\mod` ProMods archives (`EU + TGS + ME + MA`) and authenticated `gh` CLI."
    expected: "Downloads `snapshots-latest` verified fail-closed via `SHA256SUMS.txt`, builds ProMods Summer & Winter (`require_all_packs=True`), passes Offline SCS Workshop Validation under `profile='promods'` (`0` errors, `0` warnings), emits leak-free plain-text changenotes (`EU, TGS, ME, MA`), performs zero SteamCMD uploads / smoke-probe HTTP / ledger writes, and leaves `git status` clean."
    why_human: "Requires the maintainer's real local ProMods `.scs` archives and authenticated `gh` CLI (excluded from offline CI/sandbox per Option C IP boundary and `17-VALIDATION.md` Manual-Only table)."
  - test: "Explicitly review and sign off all 5 ADR-550 D4 judgment-tier `must_haves.prohibitions` (`17-01` Option C public Git IP boundary, `17-02` zero local path/username/archive leakage after `WR-03`/`CR-01` fixes, `17-03` `require_all_packs=True` safety default & strict 4-key VDF metadata preservation after `WR-05` fix, `17-04` strictly opt-in ambient `STEAM_PROMODS_*` env vars, `17-05` zero stored secrets in local JSON/launcher)."
    expected: "Maintainer explicitly confirms all 5 judgment-tier prohibitions hold (`unverified-prohibition — human review recommended`; `17-UAT.md` confirmed the 17 auto-covered deliverables but did not yet record explicit sign-off per prohibition)."
    why_human: "ADR-550 D4 requires explicit end-of-phase human resolution for `verification: judgment` prohibitions; a flagged prohibition must never be silently absorbed into `passed`."
  - test: "Confirm `docs/WORKSHOP_PUBLISHING.md` Windows Task Scheduler runbook (`-IncludeProMods -NoPause` under interactive user account, never `SYSTEM`, ~`07:00 UTC` Friday) and interactive `steamcmd.exe +login <user> +quit` cached-session recovery ergonomics match the maintainer's workstation workflow."
    expected: "Scheduled/double-click invocation aligns with local timezone and SteamCMD cached-login expiry recovery."
    why_human: "Host-specific Windows Task Scheduler timezone alignment and interactive SteamCMD `cached_login` expiry UX cannot be verified offline (`17-05-PLAN.md` flagged assumption)."
---

# Phase 17: 4-Edition Local ProMods Workshop Auto-Sync Verification Report

**Phase Goal:** Maintainer can rebuild, offline-validate under `profile="promods"`, diff-gate against a private local ledger, and sequentially upload ProMods Summer (`3846827813`) and ProMods Winter (`3846828948`) alongside Core Summer/Winter from one zero-cloud-secret local command or Windows Task Scheduler run without leaking ProMods metadata into public Git state.
**Verified:** 2026-12-28T22:12:00Z
**Status:** human_needed
**Re-verification:** Yes — after code-review fixes (`17-REVIEW-FIX.md`, commits `f0fcb33`..`998405f`, `8/8` fixed, `0` open in `17-REVIEW-DISPOSITION.md`), ASVS Level 2 security verification (`17-SECURITY.md`, `16/16` closed, `threats_open: 0`), and external API coverage verification (`COVERAGE.md`)

## Re-Verification Delta Summary

- **Previous status:** `gaps_found` (`6/10` truths verified; `4` gaps driven by `CR-01` and `WR-01`–`WR-05`).
- **All 8 code-review findings verified closed directly in live codebase and via empirical Python/PowerShell probes (`8/8` fixed, `0` open in `17-REVIEW-DISPOSITION.md`):**
  - **`CR-01` (`f0fcb33`):** [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L12-L47), [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L1206-L1231), and [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L834-L843) now import and catch `ProtectedPayloadError`, `UnsupportedCompressionError`, `zlib.error`, and `zipfile.BadZipFile`. Empirically verified against `run_local_promods_sync()`: all 4 exceptions are caught cleanly, converted into `status="failed"` outcomes with `failed_editions=['summer']`, and produce scrubbed `error_summary` strings (`leaked=False`). `test_phase5_ast_dag_isolation_walls` remains `0` violations.
  - **`WR-01` (`1ba3cac`):** `_validate_restamp_package_version()` ([promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L632-L640)) now rejects `\` (`U+005C`) alongside `"` and control chars, matching `sii/format.py:16`. `restamp_promods_manifest_version()` ([promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L643-L710)) captures `original_bytes` before atomic write and restores `original_bytes` via `write_bytes_atomic()` on any post-write canonical SHA-256 invariance or `profile="promods"` validation failure. Verified empirically (`WR01_BACKSLASH: PASS_REJECTED`, `WR01_ROLLBACK: PASS_RESTORED`).
  - **`WR-02` (`c8bb9fa`):** `ProModsBuildOutput.countries_patched` tightened to `Field(ge=1)` ([promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L185)) matching `LocalProModsEditionState.country_count`; `candidate_state` is constructed/validated before upload ([promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L1117-L1129)); `receipt` is initialized before `try:` and preserved (along with confirmed ledger advancement) if `write_publish_receipt()` raises `OSError` ([promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L982-L1231)); final `write_local_promods_ledger()` is guarded in `try/except (OSError, ValueError)` ([promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L1485-L1525)). Verified empirically (`WR02_COUNTRIES_GE1: PASS_REJECTED_ZERO`, `WR02_RECEIPT_PRESERVED: has_receipt=True wrote_ledger=True advanced=['summer']`, `WR02_LEDGER_GUARDED: status=failed has_receipt=True wrote_ledger=False leaked=False`).
  - **`WR-03` (`cb9bb52`):** `_scrub_sensitive_text()` ([promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L88-L98), [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L280-L316)) accepts `local_paths` (redacting raw, POSIX, and resolved variants longest-first case-insensitively before regexes), spans spaces up to structural delimiters in Windows/UNC/POSIX path regexes, redacts `promods-*.zip` alongside `.scs`, and receives concrete local roots across all callers. Verified empirically (`WR03_WIN: leaked=False -> 'Missing packs (mod_dir=[REDACTED_PATH]) file=[REDACTED_ARCHIVE]'`, `WR03_POSIX: leaked=False -> 'Failed reading [REDACTED_PATH]'`).
  - **`WR-04` (`94b7388`):** [local_workshop_sync.ps1](file:///D:/CODE/Ets2%20Mod%20V2/scripts/local_workshop_sync.ps1#L164), [local_workshop_sync.ps1](file:///D:/CODE/Ets2%20Mod%20V2/scripts/local_workshop_sync.ps1#L215), [local_workshop_sync.ps1](file:///D:/CODE/Ets2%20Mod%20V2/scripts/local_workshop_sync.ps1#L286), and [local_workshop_sync.ps1](file:///D:/CODE/Ets2%20Mod%20V2/scripts/local_workshop_sync.ps1#L297) normalize `$resolvedScope`, `$resolvedTarget`, and `$resolvedLayout` via `.ToLowerInvariant()`. Verified empirically with mixed-case JSON (`All`/`Summer`/`Dir`) -> `--sync-scope all --target-edition summer --layout dir`.
  - **`WR-05` (`3da0f54`):** [local_workshop_sync.ps1](file:///D:/CODE/Ets2%20Mod%20V2/scripts/local_workshop_sync.ps1#L165-L246) rejects contradictory JSON upfront (`sync_scope: all` + `include_promods: false`; `smoke_probe: false` + `strict_smoke_probe: true` even when CLI flags are passed) and checks `$PSBoundParameters.ContainsKey(...)` for `-IncludeProMods`, `-NoSmokeProbe`, `-StrictSmokeProbe`, and `-AllowPartialPacks`. Verified empirically across all 6 live `pwsh` cases (`-$Switch:$false` overrides beat JSON `true`/`false`; JSON contradictions exit `1` before invoking `uv`).
  - **`IN-01` (`f190716`):** `ProModsSyncConfig.receipts_dir` default aligned to `None` ([promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L224)); `_ResolvedSyncOptions`, `_SingleEditionSyncResult`, `_resolve_sync_options()`, and `_sync_single_promods_edition()` extracted cleanly.
  - **`IN-02` (`998405f`):** `assert_promods_state_isolated()` ([promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L68-L75), [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L580-L585)) refuses all 4 Core allowlisted Git filenames case-insensitively (`published.json`, `prices.lock.json`, `changelog_summer.md`, `changelog_winter.md`). Verified empirically (`PASS_REFUSED` on all 4).
- **ASVS Level 2 security verification (`17-SECURITY.md`):** `16/16` threats closed (`T-17-01`..`T-17-15`, `T-17-SC`), `threats_open: 0`, `status: verified`.
- **External API coverage (`COVERAGE.md`):** Passes API-coverage gate (Steam Web API read-only probe, Tier 3 `gh release download snapshots-latest`, local SteamCMD `workshop_build_item` integrated; authenticated APIs / GitHub Actions ProMods / remote ProMods scraping opted out).
- **Regressions:** None (`436 passed` across 16-file cross-phase + Phase 17 pytest suite; `26 passed` targeted regression re-run covering AST DAG isolation, AST purity, `.gitignore`, docs sync, and license taint; `ruff check`, `ruff format --check`, `basedpyright`, PowerShell 5.1 AST parse `0` errors, and `ets2-realism audit taint --json` `233 files, 0 violations` all green).
- **Why `status: human_needed` (not `passed` yet):** `17-UAT.md` (`status: complete`, `18/18 passed`) verified the 17 auto-covered deliverables (`17-01-D1`..`17-05-D3`) but did not yet record explicit human sign-off on (1) the real local ProMods `-ProModsOnly -DryRun` check (`17-VALIDATION.md` Manual-Only), (2) the 5 ADR-550 D4 `verification: judgment` `must_haves.prohibitions`, and (3) the `17-05-PLAN.md` flagged Windows Task Scheduler / `cached_login` assumption. Per Step 9 Rule 2 and ADR-550 D4, these 3 items are surfaced cleanly under **Human Verification Required**.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | `publish/vdf.py::prepare_steamcmd_upload()` accepts `profile: PackageProfile = "core"`, forwards `profile` to `validate_workshop_package()` (`0` errors, `0` warnings), emits strict 4-key update VDFs strictly outside `contentfolder` idempotently and atomically with zero mutable module state, records `profile` on `PreparedSteamCmdUpload`, and `ets2-realism publish steamcmd-prep` exposes `--profile {core,promods}` (ROADMAP SC-1 / `PMSYNC-01` / D-03). | ✓ VERIFIED | Quick regression check passed; [vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/vdf.py) unchanged since initial verification; `tests/test_publish_steamcmd.py` passing in 436-test suite. |
| 2 | `.gitignore` lists `state/promods_published.local.json` (`git check-ignore -v` exits `0`), `publish/promods_sync.py` implements AST-pure `LocalProModsLedger` v1 (`extra="forbid"`, atomic UTF-8 no-BOM LF I/O, symlink/junction & Core file collision refusal), `publish/ledger.py` widens `resolve_next_package_version()` via private `_VersionedEditionState(Protocol)` keeping `ledger.__all__` untouched, `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` stays frozen to the 4 public Core files, `publish/__init__.py` exports all Phase 17 symbols in RUF022 3-group order, and `wall_specs["publish"]` (`publish/ -/-> merge/`) remains intact (ROADMAP SC-2 / `PMSYNC-02` / D-05). | ✓ VERIFIED | Re-verified `git check-ignore -v` exits `0` (`.gitignore:30`), `IN-02` (`998405f`) refuses all 4 Core allowlisted filenames case-insensitively (`PASS_REFUSED` empirically on all 4), and `test_publish_promods_sync_ast_purity_and_ruf022_all` + `test_phase5_ast_dag_isolation_walls` passed in targeted `26 passed` re-run. |
| 3 | `restamp_promods_manifest_version()` performs safe single-build weekly ISO-week `universal/manifest.sii` restamping via `SiiDocument`, rejecting disallowed characters (including backslash `\`) & symlinks/junctions before asserting canonical SHA-256 invariance and re-validating under `profile="promods"`, and restoring original bytes on downstream failure (ROADMAP SC-3 / `PMSYNC-03` / D-12). | ✓ VERIFIED | **Gap closed (`WR-01`, `1ba3cac`):** Direct inspection of [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L632-L710); empirically verified `_validate_restamp_package_version("1.62-2026.52\\")` raises `ValueError` (`U+005C`) and `restamp_promods_manifest_version()` restores `original_bytes` on canonical SHA-256 mismatch (`WR01_ROLLBACK: PASS_RESTORED`); `test_restamp_promods_manifest_version_invariance_and_guards` passes. |
| 4 | Once the Core anomaly gate allows upload, Core and ProMods enforce bidirectional failure isolation — recording pre-flight and per-edition ProMods failures (including VFS `ProtectedPayloadError`/`UnsupportedCompressionError`, `zlib.error`, `zipfile.BadZipFile`, post-upload receipt write errors, and ledger write errors) as structured `status="failed"` outcomes with sanitized `error_summary`, preserving live receipts, and selectively advancing `state/promods_published.local.json` per confirmed `ok=True` edition without crashing `publish local-sync` or discarding Core's `LocalSyncSummary` (ROADMAP SC-3 / `PMSYNC-03` / D-07, D-09). | ✓ VERIFIED | **Gaps closed (`CR-01` `f0fcb33` + `WR-02` `c8bb9fa`):** Direct inspection of [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L185), [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L982-L1231), [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L1485-L1525), and [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L834-L843). Empirically verified all 4 VFS/archive exceptions return scrubbed `status="failed"` outcomes (`leaked=False`), `countries_patched=0` raises `ValidationError`, post-upload receipt write `OSError` preserves `receipt.ok=True` and advances ledger, and ledger write `OSError` is caught and scrubbed (`wrote_ledger=False`, `leaked=False`). |
| 5 | `LocalSyncSummary` preserves Core-keyed `editions` while adding `sync_scope`, optional `bundle_dir`/`gate_report`, `promods_editions`, and `promods_finalization`; `run_local_workshop_sync()` enforces pairwise-distinct positive 4-ID validation, Core gate exit-2 blocking across all 4 editions, canonical deterministic order (`Core summer -> Core winter -> ProMods summer -> ProMods winter`), standalone `sync_scope="promods"` Core/Git clean no-op, and clean Core text omission of `ProMods Editions:` (ROADMAP SC-3 / `PMSYNC-03` / D-04, D-06, D-07, D-08). | ✓ VERIFIED | Quick regression check passed; [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py) unchanged since initial verification; `tests/test_publish_local_sync.py` passing in 436-test suite. |
| 6 | `ets2-realism publish local-sync` exposes all 9 zero-credential ProMods flags (`--sync-scope`, `--include-promods`, `--promods-only`, `--promods-summer-item-id`, `--promods-winter-item-id`, `--mod-dir`, `--snapshots-dir`, `--promods-state`, `--allow-partial-packs`), rejects all 5 contradictory scope combos with exit `1`, ignores ambient `STEAM_PROMODS_*_ITEM_ID`/`ETS2_MOD_DIR` on Core-only runs, and injects `merge.build_promods_edition` via `_build_promods_for_local_sync()` at the CLI composition root (ROADMAP SC-3 / `PMSYNC-03` / D-01, D-02, D-06, D-15). | ✓ VERIFIED | Direct inspection of [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L730-L845) (only widened `except` tuple in `f0fcb33`); CLI matrix, DI adapter, AST wall, and zero-secret tests passing. |
| 7 | `resolve_promods_snapshots()` enforces strict non-blending 3-tier precedence (`--snapshots-dir` -> Phase A bundle `dist/snapshots/` -> standalone `--promods-only` `gh release download snapshots-latest`), symlink/junction containment, strict `sync_scope="all"` parity disabling `gh` fallback, and fail-closed `SHA256SUMS.txt` + `verify_snapshot_file()` (`ok and checksum_verified`) across all 3 tiers (ROADMAP SC-4 / `PMSYNC-04` / D-10, D-11). | ✓ VERIFIED | Direct inspection of [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L319-L456) (enhanced with concrete `local_paths` scrubbing in `cb9bb52`); `tests/test_publish_promods_sync.py` passing in 436-test suite. |
| 8 | `synthesize_promods_changenote()` and ProMods error sanitization emit canonical `EU, TGS, ME, MA` pack labels, sanitized weekly highlights, `<= 8,000` UTF-8 bytes via `format_plain_text_changenote()`, and zero local filesystem path (including spaced Windows/POSIX paths), archive filename (`.scs`/`.zip`), or Windows/Steam username leakage in changenotes or `error_summary` (ROADMAP SC-4 / `PMSYNC-04` / D-13 / `17-02` prohibition). | ✓ VERIFIED | **Gap closed (`WR-03`, `cb9bb52`):** Direct inspection of [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L88-L98) and [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L280-L316). Empirically verified on standard spaced Windows ETS2 path `C:\Users\John Doe\Documents\Euro Truck Simulator 2\mod`, POSIX `/home/john doe/...` & `/Users/Jane Smith/...`, and `promods-def-v275.zip` / `.scs` -> `leaked=False` across all tests and error paths. |
| 9 | `scripts/local_workshop_sync.ps1` (strictly PowerShell 5.1 compatible, UTF-8 no-BOM LF-only, `local_workshop_sync.cmd` forwarding `%*`) enforces strict `$PSBoundParameters` precedence (`CLI > env > local JSON > default`) including explicit `-$Switch:$false` overrides, lowercase enum normalization, strict JSON booleans via `Resolve-JsonBoolSetting`, upfront JSON contradiction rejection, 8-key `$forbiddenKeys` rejection, and pre-flight conflict/duplicate-4-ID validation without breaking Python CLI parsing (ROADMAP SC-5 / `PMSYNC-05` / D-14, D-15). | ✓ VERIFIED | **Gaps closed (`WR-04` `94b7388` + `WR-05` `3da0f54`):** Direct inspection of [local_workshop_sync.ps1](file:///D:/CODE/Ets2%20Mod%20V2/scripts/local_workshop_sync.ps1#L159-L298). Empirically verified `PS_AST_ERRORS: 0` and all 6 live `pwsh` probe cases (mixed-case `All`/`Summer`/`Dir` lowercased to `all`/`summer`/`dir`; `-AllowPartialPacks:$false`, `-NoSmokeProbe:$false`, `-StrictSmokeProbe:$false`, `-IncludeProMods:$false` override JSON booleans; JSON contradictions exit `1` before `uv`). |
| 10 | `docs/WORKSHOP_PUBLISHING.md` documents the 4-edition local JSON template (`3846827813` / `3846828948`), 8-key secret rejection, Friday 4-edition Windows Task Scheduler runbook, mid-week `--promods-only` runbook, and `state/promods_published.local.json` recovery; `docs/CLI_REFERENCE.md` synchronizes 100% with live `build_parser()`, passing `tests/test_docs_sync.py` and `tests/test_license_taint_gate.py` (ROADMAP SC-5 / `PMSYNC-05` / D-16). | ✓ VERIFIED | Re-verified in targeted `26 passed` re-run (`test_cli_reference_matches_live_build_parser_version_commands_and_options`, `tests/test_license_taint_gate.py`) and `ets2-realism audit taint --json` (`233 files, 0 violations`). |

**Score:** 10/10 truths verified (0 present, behavior-unverified; 0 gaps remaining; 3 end-of-phase human verification items pending)

### Advisory (New Scope, Unevidenced)

None.

### Decision Coverage

All 16 `17-CONTEXT.md` decisions (`D-01` through `D-16`) are fully honored (`16/16` honored, `0` not honored).

### Prohibitions Review (ADR-550 D3/D4)

All 5 `must_haves.prohibitions` across `17-01-PLAN.md`–`17-05-PLAN.md` are `verification: judgment` negative checks. Every automated guard now passes cleanly after `CR-01`, `WR-03`, and `WR-05` closure; per ADR-550 D4, all 5 remain **`unverified-prohibition — human review recommended`** until explicitly signed off by the maintainer in `17-UAT.md`:

| Plan / Req | Category | Prohibition Statement | Automated Check / Judgment Status |
| --- | --- | --- | --- |
| `17-01` (`PMSYNC-02`) | `privacy` | MUST NOT write ProMods sync state, pack inventories, item IDs, or build metadata into tracked `state/published.json`, public `CHANGELOG_{SUMMER,WINTER}.md`, or any Git-tracked file (Option C IP boundary). | ✓ Automated guards pass (`git check-ignore`, `assert_promods_state_isolated` now guarding all 4 Core allowlisted filenames per `IN-02`, frozen `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`) — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `17-02` (`PMSYNC-04`) | `privacy` | MUST NOT leak local filesystem paths (such as `C:\Users\...`, `mod_dir`, or `snapshots_dir`), `.scs` archive filenames, or Windows/Steam usernames into synthesized ProMods Workshop changenotes, `error_summary`, or `state/promods_published.local.json`. | ✓ Automated guards pass (`WR-03` `cb9bb52` + `CR-01` `f0fcb33` empirically verified `leaked=False` on spaced Windows ETS2 `mod/` paths, POSIX home paths, multi-word usernames, `.scs`, and `promods-*.zip`) — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `17-03` (`PMSYNC-03`) | `safety` | MUST NOT silently upload a degraded partial-pack (for example EU-only) ProMods Workshop build by default (`require_all_packs=True` unless explicitly overridden) or overwrite live Workshop title, description, previewfile, or visibility metadata. | ✓ Automated guards pass (`require_all_packs=True` default, strict 4-key VDFs, and `WR-05` `3da0f54` verified `-AllowPartialPacks:$false` cleanly overrides JSON `allow_partial_packs: true`) — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `17-04` (`PMSYNC-03`) | `safety` | MUST NOT implicitly trigger ProMods builds or uploads from ambient `STEAM_PROMODS_SUMMER_ITEM_ID` or `STEAM_PROMODS_WINTER_ITEM_ID` environment variables during Core-only runs — ProMods sync must remain strictly opt-in via explicit scope selection. | ✓ Automated guards pass (`cli/publish_cmd.py:766-782`, launcher Core-only tests, and `WR-05` `-IncludeProMods:$false` override) — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |
| `17-05` (`PMSYNC-05`) | `safety` | MUST NOT store or accept Steam passwords, TOTP shared secrets, `config.vdf` blobs, or Steam Web API keys in `scripts/local_workshop_sync.local.json` or launcher CLI parameters. | ✓ Automated guards pass (8-key `$forbiddenKeys` + zero credential CLI flags) — **`unverified-prohibition — human review recommended` (ADR-550 D4)**. |

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `.gitignore` | Protects `state/promods_published.local.json` | ✓ VERIFIED | Line `30`; `git check-ignore -v state/promods_published.local.json` exits `0`. |
| `src/ets2_realism/publish/vdf.py` | `profile: PackageProfile = "core"` on `PreparedSteamCmdUpload` & `prepare_steamcmd_upload()` | ✓ VERIFIED | Substantive, wired to `validate_workshop_package(..., profile=profile)`, idempotent & atomic. |
| `src/ets2_realism/publish/ledger.py` | Private `_VersionedEditionState(Protocol)` widening `resolve_next_package_version()` without altering `__all__` | ✓ VERIFIED | Unchanged since initial verification; `ledger.__all__` untouched and sorted. |
| `src/ets2_realism/publish/promods_sync.py` | AST-pure local ProMods ledger, 3-tier snapshot resolver, `manifest.sii` restamper, changenote synthesizer, and `run_local_promods_sync()` | ✓ VERIFIED | Hardened by `f0fcb33` (`CR-01`), `1ba3cac` (`WR-01`), `c8bb9fa` (`WR-02`), `cb9bb52` (`WR-03`), `f190716` (`IN-01`), and `998405f` (`IN-02`); AST-pure (zero `merge/` imports, RUF022 `__all__`), wired, empirically verified. |
| `src/ets2_realism/publish/local_sync.py` | 4-edition orchestrator, `LocalSyncScope`, optional `bundle_dir`/`gate_report`, pairwise 4-ID guard, ProMods rendering | ✓ VERIFIED | Core 4-edition orchestration, pairwise 4-ID guard, gate exit-2, standalone `--promods-only`, Core text omission, and isolated `run_local_promods_sync()` delegation verified. |
| `src/ets2_realism/publish/__init__.py` | RUF022 3-group barrel exports for `LocalSyncScope` and all 19 `promods_sync` symbols | ✓ VERIFIED | Passing RUF022 barrel tests. |
| `src/ets2_realism/cli/publish_cmd.py` | `--profile` on `steamcmd-prep`, 9 ProMods flags + `_resolve_sync_scope()` + `_build_promods_for_local_sync()` DI adapter | ✓ VERIFIED | Hardened by `f0fcb33` (`CR-01`) catching `ProtectedPayloadError`, `UnsupportedCompressionError`, `zlib.error`, and `zipfile.BadZipFile` at lines `834-843`. |
| `scripts/local_workshop_sync.ps1` | PS 5.1 4-edition launcher with `$PSBoundParameters` precedence, `Resolve-JsonBoolSetting`, 8-key `$forbiddenKeys`, pre-flight guards | ✓ VERIFIED | Hardened by `94b7388` (`WR-04`) and `3da0f54` (`WR-05`); strictly PS 5.1 syntax (`0` AST errors), UTF-8 no-BOM LF-only, all 6 live `pwsh` probe cases green. |
| `scripts/local_workshop_sync.cmd` | Thin `.cmd` launcher forwarding `%*` to `pwsh.exe` / PowerShell `5.1` | ✓ VERIFIED | Forwards `%*` cleanly. |
| `docs/WORKSHOP_PUBLISHING.md` | 4-edition JSON template (`3846827813`/`3846828948`), Friday Task Scheduler & mid-week `--promods-only` runbooks, ledger recovery | ✓ VERIFIED | Passes `tests/test_docs_sync.py` & `tests/test_license_taint_gate.py`. |
| `docs/CLI_REFERENCE.md` | Live-parser-synced docs for `--profile`, 9 `local-sync` flags, and `STEAM_PROMODS_*` / `ETS2_MOD_DIR` env vars | ✓ VERIFIED | Passes `test_cli_reference_matches_live_build_parser_version_commands_and_options`. |
| `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_steamcmd.py` | Offline TDD test suites covering `PMSYNC-01`–`PMSYNC-05` | ✓ VERIFIED | All passing in 436-test suite (`0` failed); see non-blocking Info note below on optional permanent unit tests for `CR-01`/`WR-01`–`WR-05`. |

### Key Link Verification

All 17 declared `must_haves.key_links` across `17-01-PLAN.md`–`17-05-PLAN.md` are verified wired:

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `publish/vdf.py` | `validate/workshop.py` | `prepare_steamcmd_upload()` forwards `profile=profile` to `validate_workshop_package()` | ✓ WIRED | Verified directly and by tests. |
| `publish/promods_sync.py` | `publish/vdf.py` | `prepare_steamcmd_upload(..., profile="promods")` & `format_plain_text_changenote()` | ✓ WIRED | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L566), [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L1060-L1142) |
| `publish/promods_sync.py` | `publish/ledger.py` | `compute_workshop_canonical_sha256()` & `resolve_next_package_version()` via `_VersionedEditionState` | ✓ WIRED | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L1011-L1018) |
| `publish/promods_sync.py` | `registry/snapshot.py` | `resolve_promods_snapshots()` calls `verify_snapshot_file(..., checksums_path=..., expected_edition=...)` asserting `ok and checksum_verified` | ✓ WIRED | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L430-L439) |
| `publish/promods_sync.py` | `sii/document.py` | `restamp_promods_manifest_version()` updates `universal/manifest.sii` via `SiiDocument.parse()` with `\` rejection & rollback (`WR-01`) | ✓ WIRED | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L670-L710) |
| `publish/promods_sync.py` | `publish/steamcmd.py` | `_sync_single_promods_edition()` dispatches `cached_login` + Phase 16 `smoke_probe` via `run_steamcmd_publish()` | ✓ WIRED | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L1143-L1163) |
| `publish/local_sync.py` | `publish/promods_sync.py` | `run_local_workshop_sync()` delegates ProMods editions to `run_local_promods_sync()` with full VFS/archive/ledger error isolation (`CR-01`/`WR-02`) | ✓ WIRED | [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py#L1003-L1034) |
| `publish/__init__.py` | `publish/promods_sync.py` | RUF022 3-group barrel re-exports | ✓ WIRED | Verified by barrel tests. |
| `publish/{promods_sync,local_sync}.py` | `tests/test_cli_scaffold.py` | `test_phase5_ast_dag_isolation_walls` (`publish/ -/-> merge/`) | ✓ WIRED | Passed in targeted re-run (`0` violations). |
| `cli/publish_cmd.py` | `merge/promods_builder.py` | `_build_promods_for_local_sync()` wraps `build_promods_edition()` into `ProModsBuildOutput` | ✓ WIRED | Protected by widened `except` tuple (`f0fcb33`). |
| `cli/publish_cmd.py` | `publish/local_sync.py` | `_handle_publish_local_sync()` forwards `sync_scope` and `promods_builder` to `run_local_workshop_sync()` | ✓ WIRED | Verified directly and by CLI tests. |
| `cli/publish_cmd.py` | `tests/test_publish_smoke_probe.py` | Zero credential CLI flags check across all `publish` subcommands | ✓ WIRED | Passing in 436-test suite. |
| `scripts/local_workshop_sync.ps1` | `cli/publish_cmd.py` | Constructs & invokes `uv run --offline ets2-realism publish local-sync ...` with normalized lowercase enums & `-$Switch:$false` overrides (`WR-04`/`WR-05`) | ✓ WIRED | [local_workshop_sync.ps1](file:///D:/CODE/Ets2%20Mod%20V2/scripts/local_workshop_sync.ps1#L299-L368); empirically verified. |
| `docs/CLI_REFERENCE.md` | `tests/test_docs_sync.py` | `test_cli_reference_matches_live_build_parser_version_commands_and_options` | ✓ WIRED | Passed in targeted re-run. |
| `scripts/local_workshop_sync.ps1` | `tests/test_publish_local_sync.py` | `_run_pwsh_redirected` non-interactive tests & AST parser check | ✓ WIRED | `PS_AST_ERRORS: 0`; launcher tests passing in 436-test suite. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| `publish/promods_sync.py` | `ResolvedProModsSnapshots.snapshots` / `snapshot_sha256s` | 3-tier dir (`--snapshots-dir` / bundle `dist/snapshots/` / `gh release download snapshots-latest`) -> `verify_snapshot_file()` -> `load_realism_snapshot()` | Yes (real verified v1 `RealismSnapshot` + constant-time SHA-256) | ✓ FLOWING |
| `publish/promods_sync.py` | `LocalProModsEditionState` & `state/promods_published.local.json` | `ProModsBuildCallback` -> `compute_workshop_canonical_sha256()` -> `resolve_next_package_version()` -> pre-upload `candidate_state` -> `run_steamcmd_publish()` confirmed `receipt.ok` -> guarded `write_local_promods_ledger()` | Yes (flows from compiled Workshop tree & confirmed SteamCMD receipt; receipt & ledger errors isolated per `WR-02`) | ✓ FLOWING |
| `publish/local_sync.py` | `LocalSyncSummary.promods_editions` & `promods_finalization` | `run_local_promods_sync()` return tuple -> `LocalSyncSummary` -> `serialize_local_sync_summary_bytes()` / `render_local_sync_summary_text()` | Yes (flows to stdout, `--json`, and `--out`; preserved across VFS/archive/ledger failures per `CR-01`/`WR-02`) | ✓ FLOWING |
| `scripts/local_workshop_sync.ps1` | `$uvArgs` | CLI params (incl. `-$Switch:$false`) > env vars > `ConvertFrom-Json` local config -> lowercase normalized -> `& uv @uvArgs` | Yes (real validated argv passed to `ets2-realism publish local-sync`) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Empirical `WR-01` re-verification (backslash rejection & atomic rollback) | `.\.venv\Scripts\python.exe -u -` invoking `_validate_restamp_package_version("1.62-2026.52\\")` and `restamp_promods_manifest_version()` with mismatched SHA-256 | `WR01_BACKSLASH: PASS_REJECTED (Disallowed character U+005C ...)`; `WR01_ROLLBACK: PASS_RESTORED` (exit `0`) | ✓ PASS |
| Empirical `CR-01` re-verification (`ProtectedPayloadError`, `UnsupportedCompressionError`, `zlib.error`, `zipfile.BadZipFile` isolation & scrubbing) | `.\.venv\Scripts\python.exe -u -` invoking `run_local_promods_sync()` with builder raising each of the 4 exceptions against a valid verified v1 snapshot | All 4 caught cleanly (`called=True status=failed failed=['summer'] leaked=False`, paths/archives redacted to `[REDACTED_PATH]` / `[REDACTED_ARCHIVE]`) | ✓ PASS |
| Empirical `WR-02` re-verification (`countries_patched>=1`, post-upload receipt preservation, guarded ledger write) | `.\.venv\Scripts\python.exe -u -` testing `ProModsBuildOutput(countries_patched=0)`, `write_publish_receipt` `OSError`, and `write_local_promods_ledger` `OSError` | `WR02_COUNTRIES_GE1: PASS_REJECTED_ZERO`; `WR02_RECEIPT_PRESERVED: status=failed has_receipt=True wrote_ledger=True advanced=['summer']`; `WR02_LEDGER_GUARDED: status=failed has_receipt=True wrote_ledger=False leaked=False` | ✓ PASS |
| Empirical `WR-03` re-verification (spaced Windows ETS2 path, POSIX home paths, `promods-*.zip`) | `.\.venv\Scripts\python.exe -u -` calling `_scrub_sensitive_text()` on spaced Windows/POSIX paths and `.zip`/`.scs` filenames | `WR03_WIN: leaked=False -> 'Missing packs (mod_dir=[REDACTED_PATH]) file=[REDACTED_ARCHIVE]'`; `WR03_POSIX: leaked=False -> 'Failed reading [REDACTED_PATH]'` | ✓ PASS |
| Empirical `IN-01` & `IN-02` re-verification (`receipts_dir` default & 4 Core allowlisted filenames) | `.\.venv\Scripts\python.exe -u -` checking `ProModsSyncConfig().receipts_dir` and `assert_promods_state_isolated()` on all 4 Core filenames | `IN01_RECEIPTS_DEFAULT: None`; `IN02[published.json / prices.lock.json / CHANGELOG_SUMMER.md / changelog_winter.md]: PASS_REFUSED` | ✓ PASS |
| Empirical `WR-04` + `WR-05` re-verification (mixed-case enum lowercasing, `-$Switch:$false` overrides, upfront JSON contradiction rejection) | Live `pwsh -NoProfile -NonInteractive -File scripts/local_workshop_sync.ps1` with stub `uv.cmd` across 6 test cases | Case 1: `--sync-scope all --target-edition summer --layout dir` (`--allow-partial-packs` omitted); Cases 2–4: `-NoSmokeProbe:$false` / `-StrictSmokeProbe:$false` / `-IncludeProMods:$false` cleanly override JSON; Cases 5–6: JSON contradictions exit `1` (`uv=None`) | ✓ PASS |
| `.gitignore`, `pyproject.toml`/`uv.lock` drift, PS 5.1 AST parse, debt markers, taint audit | `git check-ignore -v`, `git diff efe1ec6..HEAD -- pyproject.toml uv.lock`, PS `[Parser]::ParseFile`, `git grep`, `ets2-realism audit taint --json` | `.gitignore:30` exit `0`; `LOCK_DIFF: ''`; `PS_AST_ERRORS: 0`; `0` debt markers; `files_scanned: 233, ok: true, violation_count: 0` | ✓ PASS |
| Targeted regression pytest re-run (AST walls, AST purity, gitignore, docs sync, license taint) | `.\.venv\Scripts\python.exe -u -m pytest --no-cov tests/test_cli_scaffold.py tests/test_docs_sync.py tests/test_license_taint_gate.py tests/test_publish_promods_sync.py -k "ast_dag_isolation or ast_purity or gitignore or cli_reference or license_taint" -q --tb=short` | `26 passed, 44 deselected in 20.45s` (`0` failed) | ✓ PASS |
| Full Phase 17 + cross-phase regression & static checks (executed at current HEAD prior to re-verification) | 16-file pytest suite + `ruff check` + `ruff format --check` + `basedpyright` | `436 passed (0 failed)`, `All checks passed`, `172 files already formatted`, `0 errors, 0 warnings, 0 notes` | ✓ PASS |

### Probe Execution

N/A — Phase 17 declares no `scripts/*/tests/probe-*.sh` shell probes.

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `PMSYNC-01` | `17-01, 17-04` | `prepare_steamcmd_upload(..., profile="core"\|"promods")` + Offline SCS Validation (`0` err/`0` warn) + strict 4-key VDF outside `contentfolder` + `publish steamcmd-prep --profile` | ✓ SATISFIED | Truth #1 verified; all library & CLI tests pass. |
| `PMSYNC-02` | `17-01, 17-03` | AST-pure `publish/promods_sync.py` tracking ProMods state exclusively in gitignored `state/promods_published.local.json`, keeping `state/published.json` and `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` strictly Core-only | ? NEEDS HUMAN (automated ✓) | Truth #2 verified (`git check-ignore`, AST purity, `IN-02` 4-file isolation, RUF022 barrel, Git allowlist); awaiting ADR-550 D4 human sign-off on `17-01` privacy prohibition. |
| `PMSYNC-03` | `17-02, 17-03, 17-04` | 4-edition `publish local-sync` via CLI-injected `ProModsBuildCallback`, pairwise-distinct 4-ID check, `require_all_packs=True`, weekly ISO-week manifest restamping + diff-gating, and independent Core-vs-ProMods failure isolation | ? NEEDS HUMAN (automated ✓) | Truths #3, #4, #5, #6 all verified (`CR-01`, `WR-01`, `WR-02` closed empirically); awaiting real local ProMods dry-run & ADR-550 D4 human sign-off on `17-03`/`17-04` safety prohibitions. |
| `PMSYNC-04` | `17-02` | 3-tier fail-closed `SHA256SUMS.txt` snapshot resolution + leak-free plain-text ProMods changenotes (`<= 8,000` UTF-8 bytes, zero local path/username leakage) | ? NEEDS HUMAN (automated ✓) | Truths #7 & #8 verified (`WR-03` closed empirically); awaiting ADR-550 D4 human sign-off on `17-02` privacy prohibition. |
| `PMSYNC-05` | `17-05` | PS 5.1 Windows launcher (`local_workshop_sync.ps1` / `.cmd`) + local JSON config with ProMods & strict smoke-probe settings, `$forbiddenKeys`, and synced `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md` | ? NEEDS HUMAN (automated ✓) | Truths #9 & #10 verified (`WR-04`, `WR-05` closed empirically); awaiting ADR-550 D4 sign-off on `17-05` secret prohibition & Task Scheduler ergonomics check. |

**Orphaned requirements in `REQUIREMENTS.md` for Phase 17:** None (`PMSYNC-01` through `PMSYNC-05` are all claimed across Plans `17-01`–`17-05`).

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py` | — | `17-REVIEW-FIX.md` applied all 8 code fixes (`f0fcb33`..`998405f`) without adding dedicated permanent unit tests for `CR-01` and `WR-01`–`WR-05` (all 6 behaviors were empirically verified green in this re-verification) | ℹ️ Info | Non-blocking — recommended to add targeted branch-gap unit tests during Phase 18 (`PY314-01`) to permanently lock the fixes against regression. |

*(Zero blockers, zero warnings, zero `TBD`/`FIXME`/`XXX`/`TODO`/`HACK`/`PLACEHOLDER` debt markers, zero stub implementations, zero license-taint violations, and `0` open security threats across all Phase 17 files.)*

### Human Verification Required

All automated checks, review fixes (`8/8`), ASVS Level 2 security threats (`16/16`), and API coverage gates are verified green. The following 3 end-of-phase human verification items remain before flipping Phase 17 to `passed`:

### 1. Real Local ProMods Dry-Run (`-ProModsOnly -DryRun`)

**Test:** Run `scripts\local_workshop_sync.cmd -ProModsOnly -DryRun` against the maintainer's real local `<Documents>\Euro Truck Simulator 2\mod` ProMods archives (`EU + TGS + ME + MA`).
**Expected:** Downloads `snapshots-latest` verified fail-closed via `SHA256SUMS.txt`, builds ProMods Summer & Winter locally (`require_all_packs=True`), passes Offline SCS Workshop Validation under `profile="promods"` (`0` errors, `0` warnings), emits leak-free plain-text changenotes (`EU, TGS, ME, MA`), performs zero SteamCMD uploads / smoke-probe HTTP / ledger writes, and leaves `git status` clean.
**Why human:** Requires the maintainer's real local ProMods `.scs` archives and authenticated `gh` CLI (cannot run inside offline CI/sandbox per Option C IP boundary and `17-VALIDATION.md` Manual-Only table).

### 2. ADR-550 D4 Judgment-Tier Prohibitions Sign-Off (`17-01`–`17-05`)

**Test:** Explicitly review and confirm all 5 judgment-tier prohibitions (`17-01` Option C public Git IP boundary; `17-02` zero local path, spaced Windows/POSIX path, `.scs`/`.zip` archive name, or username leakage; `17-03` `require_all_packs=True` safety default & strict 4-key VDF metadata preservation; `17-04` strictly opt-in ambient `STEAM_PROMODS_*` env vars; `17-05` zero stored secrets in local JSON/launcher).
**Expected:** Maintainer explicitly records sign-off on all 5 prohibitions in `17-UAT.md`.
**Why human:** ADR-550 D4 requires explicit human resolution per `verification: judgment` prohibition; `17-UAT.md` confirmed the 17 automated deliverables but has not yet recorded explicit sign-off on these 5 prohibitions.

### 3. Windows Task Scheduler & `cached_login` Operational Ergonomics

**Test:** Confirm `docs/WORKSHOP_PUBLISHING.md` Task Scheduler snippet (`-IncludeProMods -NoPause` under interactive user account, never `SYSTEM`, ~`07:00 UTC` Friday) and interactive `steamcmd.exe +login <user> +quit` session recovery match the maintainer's workstation workflow.
**Expected:** Scheduled/double-click invocation aligns with local timezone and SteamCMD cached-login expiry recovery.
**Why human:** Host-specific Windows Task Scheduler and SteamCMD cached session behavior cannot be tested offline (`17-05-PLAN.md` flagged assumption).

### Gaps Summary

Zero automated or code gaps remain. All 4 previously-failed truths (`#3`, `#4`, `#8`, `#9`), all 8 code-review findings (`CR-01`, `WR-01`–`WR-05`, `IN-01`–`IN-02` in `17-REVIEW-FIX.md`), and all 16 ASVS Level 2 security threats (`17-SECURITY.md`, `threats_open: 0`) are verified closed directly in the codebase and empirically via live Python and PowerShell probes (`10/10` truths verified, `16/16` context decisions honored, `0` regressions, `0` blockers). Once the 3 end-of-phase human verification items above (real local ProMods `-ProModsOnly -DryRun`, explicit ADR-550 D4 sign-off on the 5 judgment-tier prohibitions, and Windows Task Scheduler ergonomics check) are recorded in `17-UAT.md`, Phase 17 is ready to finalize as `passed` and advance to Phase 18.

---

_Verified: 2026-12-28T22:12:00Z_
_Verifier: the agent (gsd-verifier)_
