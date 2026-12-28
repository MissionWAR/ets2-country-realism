---
phase: ETS2R-17-4-edition-local-promods-workshop-auto-sync
verified: 2026-12-28T14:49:00Z
status: gaps_found
score: 6/10 must-haves verified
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
covered_digest: "v5:sha256:74d68138fa2e1dadb0bead0e921094557c1500ad4a86b1d07da782193b267ed7"
behavior_unverified: 0
overrides_applied: 0
decision_coverage:
  honored: 11
  total: 16
  not_honored:
    - "D-07"
    - "D-09"
    - "D-12"
    - "D-13"
    - "D-14"
gaps:
  - truth: "Once the Core anomaly gate allows upload, Core and ProMods enforce bidirectional failure isolation — recording pre-flight and per-edition ProMods failures as structured status='failed' outcomes with sanitized error_summary and selectively advancing state/promods_published.local.json per confirmed ok=True edition without crashing publish local-sync or discarding Core's LocalSyncSummary (SC-3 / D-07, D-09)."
    status: failed
    reason: "CR-01 (BLOCKER) and WR-02: publish/promods_sync.py:1254 and cli/publish_cmd.py:831 fail to catch ProtectedPayloadError, UnsupportedCompressionError, zlib.error, and zipfile.BadZipFile raised by merge.build_promods_edition()/open_archive(), crashing publish local-sync with an unscrubbed traceback after Core finalized and dropping LocalSyncSummary. Additionally (WR-02), ProModsBuildOutput.countries_patched permits 0 while LocalProModsEditionState.country_count requires >=1 (deferring ValidationError until post-upload), receipt is uninitialized before the per-edition try block (dropping confirmed live receipts on post-upload errors), and write_local_promods_ledger() at line 1277 runs unguarded outside try/except."
    artifacts:
      - path: "src/ets2_realism/publish/promods_sync.py"
        issue: "Lines 173, 1044-1284: omits ProtectedPayloadError/UnsupportedCompressionError/zlib.error/zipfile.BadZipFile in per-edition except, allows countries_patched=0 vs country_count>=1, drops live receipt on post-upload exception, and leaves write_local_promods_ledger() unguarded."
      - path: "src/ets2_realism/cli/publish_cmd.py"
        issue: "Line 831: omits ProtectedPayloadError and UnsupportedCompressionError from _handle_publish_local_sync() exception handler."
    missing:
      - "Import ProtectedPayloadError and UnsupportedCompressionError from ets2_realism.vfs.types plus stdlib zlib and zipfile in publish/promods_sync.py and widen the per-edition except block (and cli/publish_cmd.py:831) to catch them."
      - "Tighten ProModsBuildOutput.countries_patched to Field(ge=1), initialize receipt: SteamCmdPublishReceipt | None = None before the per-edition try block preserving confirmed receipts on post-upload errors, and guard write_local_promods_ledger() in try/except (OSError, ValueError) so LocalSyncSummary always emits."
      - "Add offline regression tests proving ProtectedPayloadError/UnsupportedCompressionError/zlib.error, post-upload receipt persistence, and ledger write failure preserve Core-vs-ProMods isolation and scrubbed outcomes."
  - truth: "restamp_promods_manifest_version() performs safe single-build weekly ISO-week universal/manifest.sii restamping via SiiDocument, rejecting malformed SII characters and symlinks/junctions before asserting canonical SHA-256 invariance and re-validating under profile='promods' (SC-3 / D-12)."
    status: failed
    reason: "WR-01: _validate_restamp_package_version() at publish/promods_sync.py:625-633 rejects '\"' and control characters but accepts backslash ('\\') (empirically verified: '1.62-2026.52\\\\' accepted), contradicting sii/format.py:16 and writing corrupt SII string syntax via write_bytes_atomic() at line 671 before invariance/validation checks run."
    artifacts:
      - path: "src/ets2_realism/publish/promods_sync.py"
        issue: "Lines 625-672: _validate_restamp_package_version() does not reject backslash ('\\'), and restamp_promods_manifest_version() mutates universal/manifest.sii on disk without rejecting '\\' or restoring original bytes on downstream failure."
    missing:
      - "Reject ch == '\\\\' in _validate_restamp_package_version() (matching sii/format.py:16) and restore original universal/manifest.sii bytes if post-write invariance or profile='promods' validation fails."
      - "Add a regression test verifying backslash-bearing package_version values raise ValueError without mutating universal/manifest.sii."
  - truth: "synthesize_promods_changenote() and ProMods error sanitization emit canonical EU, TGS, ME, MA pack labels, sanitized weekly highlights, <= 8,000 UTF-8 bytes, and zero local filesystem path, archive filename (.scs/.zip), or Windows/Steam username leakage in changenotes or error_summary (SC-4 / D-13 / PMSYNC-04 prohibition)."
    status: failed
    reason: "WR-03: _scrub_sensitive_text() at publish/promods_sync.py:81-89, 281-301 stops Windows/POSIX path redaction at the first space and omits .zip ProMods archive filenames. Empirically verified on standard Windows ETS2 path 'mod_dir=C:\\Users\\John Doe\\Documents\\Euro Truck Simulator 2\\mod) file=promods-def-v275.zip' -> leaked 'Doe\\Documents\\Euro Truck Simulator 2\\mod' and 'promods-def-v275.zip'."
    artifacts:
      - path: "src/ets2_realism/publish/promods_sync.py"
        issue: "Lines 81-89, 281-301: _WINDOWS_DRIVE_PATH_RE and _POSIX_HOME_PATH_RE terminate at whitespace; _SCS_FILENAME_RE ignores promods-*.zip; known concrete local paths (mod_dir, snapshots_dir, promods_state_path, run_root) are not literally redacted before regex scrubbing."
    missing:
      - "Pass known concrete local roots (mod_dir, snapshots_dir, promods_state_path, run_root) into _scrub_sensitive_text() for exact case-insensitive literal replacement before regex scrubbing."
      - "Extend Windows/POSIX path scrubbing to handle spaces inside ETS2 mod paths up to structural delimiters and redact promods-*.zip archive filenames alongside .scs filenames."
      - "Add regression tests verifying standard spaced Windows/macOS ETS2 mod paths, multi-word usernames, and promods-*.zip filenames are completely redacted in both changenotes and error_summary."
  - truth: "scripts/local_workshop_sync.ps1 (strictly PowerShell 5.1 compatible) enforces strict $PSBoundParameters precedence (CLI > env > local JSON > default), strict JSON booleans, 8-key $forbiddenKeys rejection, and pre-flight conflict/duplicate-4-ID validation without breaking downstream Python CLI argument parsing (SC-5 / D-14, D-15)."
    status: failed
    reason: "WR-04 and WR-05: Empirically verified against scripts/local_workshop_sync.ps1 with JSON {'sync_scope': 'All', 'allow_partial_packs': true, 'target_edition': 'Summer', 'layout': 'Dir'} and CLI -AllowPartialPacks:$false -> emitted '--sync-scope All --allow-partial-packs --target-edition Summer --layout Dir'. Mixed-case enums pass case-insensitive PS validation and crash case-sensitive Python argparse (exit 2), while explicit CLI -AllowPartialPacks:$false (and -NoSmokeProbe:$false / -StrictSmokeProbe:$false) fail to override JSON booleans. Contradictory JSON 'sync_scope: all' + 'include_promods: false' and 'smoke_probe: false' + 'strict_smoke_probe: true' (when CLI flag passed) are also not rejected upfront."
    artifacts:
      - path: "scripts/local_workshop_sync.ps1"
        issue: "Lines 183-226, 267-285: omits .ToLowerInvariant() normalization on $resolvedScope/$resolvedTarget/$resolvedLayout, omits $PSBoundParameters.ContainsKey(...) checks for -AllowPartialPacks/-NoSmokeProbe/-StrictSmokeProbe, and fails to reject contradictory JSON bool combinations upfront."
    missing:
      - "Normalize $resolvedScope, $resolvedTarget, and $resolvedLayout via .ToLowerInvariant() before building $uvArgs (or reject non-lowercase JSON values via -cnotin and normalize CLI inputs)."
      - "Check $PSBoundParameters.ContainsKey('AllowPartialPacks'), ContainsKey('NoSmokeProbe'), and ContainsKey('StrictSmokeProbe') so explicit -$Switch:$false CLI overrides beat JSON true values, and validate contradictory JSON ('sync_scope: all' + 'include_promods: false'; 'smoke_probe: false' + 'strict_smoke_probe: true') upfront."
      - "Add _run_pwsh_redirected regression tests covering mixed-case enum normalization, explicit -$Switch:$false CLI overrides, and upfront JSON contradiction rejection."
---

# Phase 17: 4-Edition Local ProMods Workshop Auto-Sync Verification Report

**Phase Goal:** Maintainer can rebuild, offline-validate under `profile="promods"`, diff-gate against a private local ledger, and sequentially upload ProMods Summer (`3846827813`) and ProMods Winter (`3846828948`) alongside Core Summer/Winter from one zero-cloud-secret local command or Windows Task Scheduler run without leaking ProMods metadata into public Git state.
**Verified:** 2026-12-28T14:49:00Z
**Status:** gaps_found
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | `publish/vdf.py::prepare_steamcmd_upload()` accepts `profile: PackageProfile = "core"`, forwards `profile` to `validate_workshop_package()` (`0` errors, `0` warnings), emits strict 4-key update VDFs strictly outside `contentfolder` idempotently and atomically with zero mutable module state, records `profile` on `PreparedSteamCmdUpload`, and `ets2-realism publish steamcmd-prep` exposes `--profile {core,promods}` (ROADMAP SC-1 / `PMSYNC-01` / D-03). | ✓ VERIFIED | Direct code inspection of [vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/vdf.py#L124-L138), [vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/vdf.py#L430-L495), and [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L380-L405); verified by passing `tests/test_publish_steamcmd.py` profile tests (`42 passed` targeted run). |
| 2 | `.gitignore` lists `state/promods_published.local.json` (`git check-ignore -v` exits `0`), `publish/promods_sync.py` implements AST-pure `LocalProModsLedger` v1 (`extra="forbid"`, atomic UTF-8 no-BOM LF I/O, symlink/junction & `published.json`/Core collision refusal), `publish/ledger.py` widens `resolve_next_package_version()` via private `_VersionedEditionState(Protocol)` keeping `ledger.__all__` untouched, `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` stays frozen to the 4 public Core files, `publish/__init__.py` exports all Phase 17 symbols in RUF022 3-group order, and `wall_specs["publish"]` (`publish/ -/-> merge/`) remains intact (ROADMAP SC-2 / `PMSYNC-02` / D-05). | ✓ VERIFIED | Direct inspection of [.gitignore](file:///D:/CODE/Ets2%20Mod%20V2/.gitignore#L29-L30) (`git check-ignore -v` exits `0`), [ledger.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/ledger.py#L143-L162), [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L111-L147), [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py#L72-L77), and [\_\_init\_\_.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/__init__.py#L57-L77); verified by passing AST purity, RUF022 barrel, and Git allowlist exclusion tests (`42 passed` + `16 passed`). |
| 3 | `restamp_promods_manifest_version()` performs safe single-build weekly ISO-week `universal/manifest.sii` restamping via `SiiDocument`, rejecting disallowed characters & symlinks/junctions before asserting canonical SHA-256 invariance and re-validating under `profile="promods"` (ROADMAP SC-3 / `PMSYNC-03` / D-12). | ✗ FAILED | **Gap (`WR-01`):** `_validate_restamp_package_version()` in [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L625-L633) does not reject backslash (`\`), unlike [format.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/sii/format.py#L14-L17). Empirically verified: `_validate_restamp_package_version("1.62-2026.52\\")` returned `'1.62-2026.52\\'` without error, allowing `write_bytes_atomic()` at line `671` to mutate `universal/manifest.sii` on disk with broken SII quote-escape syntax before invariance/validation checks run. |
| 4 | Once the Core anomaly gate allows upload, Core and ProMods enforce bidirectional failure isolation — recording pre-flight and per-edition ProMods failures as structured `status="failed"` outcomes with sanitized `error_summary` and selectively advancing `state/promods_published.local.json` per confirmed `ok=True` edition without crashing `publish local-sync` or discarding Core's `LocalSyncSummary` (ROADMAP SC-3 / `PMSYNC-03` / D-07, D-09). | ✗ FAILED | **BLOCKER Gap (`CR-01`) + (`WR-02`):** `run_local_promods_sync()` ([promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L1254)) and `_handle_publish_local_sync()` ([publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L831)) omit `ProtectedPayloadError`, `UnsupportedCompressionError` (`vfs/types.py:28,32`, `RuntimeError` subclasses), `zlib.error`, and `zipfile.BadZipFile` raised by `merge.build_promods_edition()` (`promods_builder.py:284`). Empirically verified: all three propagate uncaught out of `run_local_promods_sync()`, crashing `publish local-sync` with an unscrubbed traceback leaking local paths/`.scs` names and dropping Core's `LocalSyncSummary` on `--sync-scope all`. Compounded by `WR-02`: `ProModsBuildOutput.countries_patched` (`ge=0`, line `173`) mismatches `LocalProModsEditionState.country_count` (`ge=1`, line `118`) (empirically verified `ValidationError`), `receipt` is uninitialized before line `1044` (dropping confirmed live receipts on post-upload errors), and `write_local_promods_ledger()` at line `1277` runs unguarded outside `try/except`. |
| 5 | `LocalSyncSummary` preserves Core-keyed `editions` while adding `sync_scope`, optional `bundle_dir`/`gate_report`, `promods_editions`, and `promods_finalization`; `run_local_workshop_sync()` enforces pairwise-distinct positive 4-ID validation, Core gate exit-2 blocking across all 4 editions, canonical deterministic order (`Core summer -> Core winter -> ProMods summer -> ProMods winter`), standalone `sync_scope="promods"` Core/Git clean no-op, and clean Core text omission of `ProMods Editions:` (ROADMAP SC-3 / `PMSYNC-03` / D-04, D-06, D-07, D-08). | ✓ VERIFIED | Direct inspection of [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py#L109-L135), [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py#L195-L210), [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py#L567-L780), and [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py#L1086-L1190); verified by `16 passed` in `tests/test_publish_local_sync.py`. |
| 6 | `ets2-realism publish local-sync` exposes all 9 zero-credential ProMods flags (`--sync-scope`, `--include-promods`, `--promods-only`, `--promods-summer-item-id`, `--promods-winter-item-id`, `--mod-dir`, `--snapshots-dir`, `--promods-state`, `--allow-partial-packs`), rejects all 5 contradictory scope combos with exit `1`, ignores ambient `STEAM_PROMODS_*_ITEM_ID`/`ETS2_MOD_DIR` on Core-only runs, and injects `merge.build_promods_edition` via `_build_promods_for_local_sync()` at the CLI composition root (ROADMAP SC-3 / `PMSYNC-03` / D-01, D-02, D-06, D-15). | ✓ VERIFIED | Direct inspection of [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L648-L715), [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L760-L830), and [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L1340-L1430); verified by CLI matrix, DI adapter, AST wall, and `test_cli_publish_smoke_probe_steamcmd_summary_github_guard_and_zero_secret_flags` passing tests. |
| 7 | `resolve_promods_snapshots()` enforces strict non-blending 3-tier precedence (`--snapshots-dir` -> Phase A bundle `dist/snapshots/` -> standalone `--promods-only` `gh release download snapshots-latest`), symlink/junction containment, strict `sync_scope="all"` parity disabling `gh` fallback, and fail-closed `SHA256SUMS.txt` + `verify_snapshot_file()` (`ok and checksum_verified`) across all 3 tiers (ROADMAP SC-4 / `PMSYNC-04` / D-10, D-11). | ✓ VERIFIED | Direct inspection of [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L304-L439) and [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py#L322-L336); verified by `test_resolve_promods_snapshots_three_tier_precedence_and_fail_closed` and `test_resolve_promods_snapshots_strict_all_parity_and_symlink_guards` (`42 passed` run). |
| 8 | `synthesize_promods_changenote()` and ProMods error sanitization emit canonical `EU, TGS, ME, MA` pack labels, sanitized weekly highlights, `<= 8,000` UTF-8 bytes via `format_plain_text_changenote()`, and zero local filesystem path, archive filename (`.scs`/`.zip`), or Windows/Steam username leakage in changenotes or `error_summary` (ROADMAP SC-4 / `PMSYNC-04` / D-13 / `17-02` prohibition). | ✗ FAILED | **Gap (`WR-03`):** `_scrub_sensitive_text()` ([promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L81-L89), [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L281-L301)) truncates Windows/POSIX path regexes at the first space and ignores `promods-*.zip` archive names. Empirically verified on the standard Windows ETS2 mod path: `mod_dir=C:\Users\John Doe\Documents\Euro Truck Simulator 2\mod) file=promods-def-v275.zip` scrubbed to `mod_dir=[REDACTED_PATH] Doe\Documents\Euro Truck Simulator 2\mod) file=promods-def-v275.zip` — leaking spaced username tail, local path hierarchy, and `.zip` archive filename. |
| 9 | `scripts/local_workshop_sync.ps1` (strictly PowerShell 5.1 compatible, UTF-8 no-BOM LF-only, `local_workshop_sync.cmd` forwarding `%*`) enforces strict `$PSBoundParameters` precedence (`CLI > env > local JSON > default`), strict JSON booleans via `Resolve-JsonBoolSetting`, 8-key `$forbiddenKeys` rejection (adding `steam_web_api_key` and `web_api_key`), and pre-flight conflict/duplicate-4-ID validation without breaking Python CLI parsing (ROADMAP SC-5 / `PMSYNC-05` / D-14, D-15). | ✗ FAILED | **Gaps (`WR-04` + `WR-05`):** Empirically verified against [local_workshop_sync.ps1](file:///D:/CODE/Ets2%20Mod%20V2/scripts/local_workshop_sync.ps1#L183-L285) with JSON `{"sync_scope": "All", "allow_partial_packs": true, "target_edition": "Summer", "layout": "Dir"}` and CLI `-AllowPartialPacks:$false`: emitted `uv_args=... --sync-scope All --allow-partial-packs --target-edition Summer --layout Dir`. Mixed-case enums pass case-insensitive PS validation and crash case-sensitive Python `argparse` (`exit 2`); explicit CLI `-AllowPartialPacks:$false` (and `-NoSmokeProbe:$false` / `-StrictSmokeProbe:$false`) fails to override JSON `true` because `$PSBoundParameters.ContainsKey(...)` is not checked; contradictory JSON `"sync_scope": "all"` + `"include_promods": false` and masked `"smoke_probe": false` + `"strict_smoke_probe": true` are accepted silently. |
| 10 | `docs/WORKSHOP_PUBLISHING.md` documents the 4-edition local JSON template (`3846827813` / `3846828948`), 8-key secret rejection, Friday 4-edition Windows Task Scheduler runbook, mid-week `--promods-only` runbook, and `state/promods_published.local.json` recovery; `docs/CLI_REFERENCE.md` synchronizes 100% with live `build_parser()`, passing `tests/test_docs_sync.py` and `tests/test_license_taint_gate.py` (ROADMAP SC-5 / `PMSYNC-05` / D-16). | ✓ VERIFIED | Direct inspection of [WORKSHOP_PUBLISHING.md](file:///D:/CODE/Ets2%20Mod%20V2/docs/WORKSHOP_PUBLISHING.md#L1-L160) and [CLI_REFERENCE.md](file:///D:/CODE/Ets2%20Mod%20V2/docs/CLI_REFERENCE.md#L670-L920), [CLI_REFERENCE.md](file:///D:/CODE/Ets2%20Mod%20V2/docs/CLI_REFERENCE.md#L1210-L1244); verified by passing `tests/test_docs_sync.py`, `tests/test_license_taint_gate.py`, and `ets2-realism audit taint --json` (`233 files, 0 violations`). |

**Score:** 6/10 truths verified (0 present, behavior-unverified; 4 failed truths driven by `CR-01` and `WR-01`–`WR-05`)

### Decision Coverage

`11/16` `17-CONTEXT.md` decisions (`D-01`–`D-06`, `D-08`, `D-10`, `D-11`, `D-15`, `D-16`) are fully honored. Five decisions have verified defects preventing full sign-off:
- **`D-07` & `D-09`** — Broken by `CR-01` (uncaught `ProtectedPayloadError`/`UnsupportedCompressionError`/`zlib.error` crashing `publish local-sync` after Core finalized and dropping `LocalSyncSummary`) and `WR-02` (post-upload receipt loss, `countries_patched`/`country_count` bound mismatch, unguarded final ledger write).
- **`D-12`** — Partial gap (`WR-01`): `restamp_promods_manifest_version()` fails to reject `\` in `package_version` before mutating `universal/manifest.sii`.
- **`D-13`** — Partial gap (`WR-03`): `_scrub_sensitive_text()` leaks spaced Windows/POSIX paths (including default ETS2 `Documents\Euro Truck Simulator 2\mod` paths and spaced usernames) and `promods-*.zip` archive names.
- **`D-14`** — Partial gap (`WR-04`, `WR-05`): `scripts/local_workshop_sync.ps1` forwards unnormalized uppercase/mixed-case enums to case-sensitive Python `argparse` and fails to honor explicit CLI `-$Switch:$false` overrides over JSON booleans.

### Prohibitions Review (ADR-550 D3/D4)

All 5 `must_haves.prohibitions` across `17-01-PLAN.md`–`17-05-PLAN.md` are `verification: judgment` negative checks. One prohibition (`17-02` `PMSYNC-04`) currently has an active automated failure (`WR-03` + `CR-01` stderr path leak); all 5 require explicit end-of-phase human sign-off in UAT per ADR-550 D4 once gaps are closed:

| Plan / Req | Category | Prohibition Statement | Automated Check / Judgment Status |
| --- | --- | --- | --- |
| `17-01` (`PMSYNC-02`) | `privacy` | MUST NOT write ProMods sync state, pack inventories, item IDs, or build metadata into tracked `state/published.json`, public `CHANGELOG_{SUMMER,WINTER}.md`, or any Git-tracked file (Option C IP boundary). | ✓ Automated guards pass (`git check-ignore`, `assert_promods_state_isolated`, frozen `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`) — **pending human UAT sign-off (ADR-550 D4)**. |
| `17-02` (`PMSYNC-04`) | `privacy` | MUST NOT leak local filesystem paths (such as `C:\Users\...`, `mod_dir`, or `snapshots_dir`), `.scs` archive filenames, or Windows/Steam usernames into synthesized ProMods Workshop changenotes, `error_summary`, or `state/promods_published.local.json`. | ✗ **FAILED (`WR-03` + `CR-01`)** — `_scrub_sensitive_text()` leaks spaced Windows ETS2 `mod/` paths, spaced username tails, and `promods-*.zip` filenames; uncaught `ProtectedPayloadError` dumps unscrubbed paths/`.scs` names to stderr. Fix required before human sign-off. |
| `17-03` (`PMSYNC-03`) | `safety` | MUST NOT silently upload a degraded partial-pack (for example EU-only) ProMods Workshop build by default (`require_all_packs=True` unless explicitly overridden) or overwrite live Workshop title, description, previewfile, or visibility metadata. | ✓ Automated guards pass (`require_all_packs=True` default, strict 4-key VDFs); note `WR-05` prevents CLI `-AllowPartialPacks:$false` from overriding JSON `allow_partial_packs: true` — **fix `WR-05` and confirm in human UAT sign-off (ADR-550 D4)**. |
| `17-04` (`PMSYNC-03`) | `safety` | MUST NOT implicitly trigger ProMods builds or uploads from ambient `STEAM_PROMODS_SUMMER_ITEM_ID` or `STEAM_PROMODS_WINTER_ITEM_ID` environment variables during Core-only runs — ProMods sync must remain strictly opt-in via explicit scope selection. | ✓ Automated guards pass (`cli/publish_cmd.py:766-782` + launcher Core-only tests) — **pending human UAT sign-off (ADR-550 D4)**. |
| `17-05` (`PMSYNC-05`) | `safety` | MUST NOT store or accept Steam passwords, TOTP shared secrets, `config.vdf` blobs, or Steam Web API keys in `scripts/local_workshop_sync.local.json` or launcher CLI parameters. | ✓ Automated guards pass (8-key `$forbiddenKeys` + zero credential CLI flags) — **pending human UAT sign-off (ADR-550 D4)**. |

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `.gitignore` | Protects `state/promods_published.local.json` | ✓ VERIFIED | Line `30`; `git check-ignore -v state/promods_published.local.json` exits `0`. |
| `src/ets2_realism/publish/vdf.py` | `profile: PackageProfile = "core"` on `PreparedSteamCmdUpload` & `prepare_steamcmd_upload()` | ✓ VERIFIED | Substantive, wired to `validate_workshop_package(..., profile=profile)`, idempotent & atomic. |
| `src/ets2_realism/publish/ledger.py` | Private `_VersionedEditionState(Protocol)` widening `resolve_next_package_version()` without altering `__all__` | ✓ VERIFIED | Lines `143-162`; `ledger.__all__` untouched and sorted. |
| `src/ets2_realism/publish/promods_sync.py` | AST-pure local ProMods ledger, 3-tier snapshot resolver, `manifest.sii` restamper, changenote synthesizer, and `run_local_promods_sync()` | ✗ GAPS (`CR-01`, `WR-01`, `WR-02`, `WR-03`) | Exists, AST-pure (zero `merge/` imports, RUF022 `__all__`), wired — but carries `CR-01` BLOCKER + `WR-01`/`WR-02`/`WR-03` gaps verified empirically. |
| `src/ets2_realism/publish/local_sync.py` | 4-edition orchestrator, `LocalSyncScope`, optional `bundle_dir`/`gate_report`, pairwise 4-ID guard, ProMods rendering | ⚠️ PARTIAL (`WR-02` caller exposure) | Core 4-edition orchestration, pairwise 4-ID guard, gate exit-2, standalone `--promods-only`, and Core text omission verified; line `1003` calls `run_local_promods_sync()` unguarded against `CR-01`/`WR-02` exceptions. |
| `src/ets2_realism/publish/__init__.py` | RUF022 3-group barrel exports for `LocalSyncScope` and all 19 `promods_sync` symbols | ✓ VERIFIED | Verified directly and via `test_publish_barrel_exports_phase17_symbols_in_ruf022_order`. |
| `src/ets2_realism/cli/publish_cmd.py` | `--profile` on `steamcmd-prep`, 9 ProMods flags + `_resolve_sync_scope()` + `_build_promods_for_local_sync()` DI adapter | ⚠️ PARTIAL (`CR-01` line `831`) | Flags, conflict matrix, opt-in env handling, zero credential flags, and DI adapter verified; line `831` omits `ProtectedPayloadError`/`UnsupportedCompressionError`. |
| `scripts/local_workshop_sync.ps1` | PS 5.1 4-edition launcher with `$PSBoundParameters` precedence, `Resolve-JsonBoolSetting`, 8-key `$forbiddenKeys`, pre-flight guards | ✗ GAPS (`WR-04`, `WR-05`) | Strictly PS 5.1 syntax (`0` AST errors), UTF-8 no-BOM LF-only, 8-key `$forbiddenKeys` verified — but carries `WR-04` (unnormalized enum casing) and `WR-05` (`-$Switch:$false` CLI override & upfront JSON contradiction gaps). |
| `scripts/local_workshop_sync.cmd` | Thin `.cmd` launcher forwarding `%*` to `pwsh.exe` / PowerShell `5.1` | ✓ VERIFIED | Forwards `%*` cleanly. |
| `docs/WORKSHOP_PUBLISHING.md` | 4-edition JSON template (`3846827813`/`3846828948`), Friday Task Scheduler & mid-week `--promods-only` runbooks, ledger recovery | ✓ VERIFIED | Verified directly and via `tests/test_docs_sync.py` & `tests/test_license_taint_gate.py`. |
| `docs/CLI_REFERENCE.md` | Live-parser-synced docs for `--profile`, 9 `local-sync` flags, and `STEAM_PROMODS_*` / `ETS2_MOD_DIR` env vars | ✓ VERIFIED | Verified directly and via `test_cli_reference_matches_live_build_parser_version_commands_and_options`. |
| `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_steamcmd.py` | Offline TDD test suites covering `PMSYNC-01`–`PMSYNC-05` | ✓ VERIFIED (needs gap-closure regressions) | Existing tests pass (`42 passed` + `16 passed` = `58` active Phase 17 tests), but lack regression tests for `CR-01` and `WR-01`–`WR-05`. |

### Key Link Verification

All 17 declared `must_haves.key_links` across `17-01-PLAN.md` through `17-05-PLAN.md` passed `gsd-tools query verify.key-links` (`EXIT=0`, `17/17` verified) and were confirmed by direct code inspection:

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `publish/vdf.py` | `validate/workshop.py` | `prepare_steamcmd_upload()` forwards `profile=profile` to `validate_workshop_package()` | ✓ WIRED | [vdf.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/vdf.py#L463-L467) |
| `publish/promods_sync.py` | `publish/vdf.py` | `prepare_steamcmd_upload(..., profile="promods")` & `format_plain_text_changenote()` | ✓ WIRED | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L543), [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L1120-L1176) |
| `publish/promods_sync.py` | `publish/ledger.py` | `compute_workshop_canonical_sha256()` & `resolve_next_package_version()` via `_VersionedEditionState` | ✓ WIRED | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L1078-L1085) |
| `publish/promods_sync.py` | `registry/snapshot.py` | `resolve_promods_snapshots()` calls `verify_snapshot_file(..., checksums_path=..., expected_edition=...)` asserting `ok and checksum_verified` | ✓ WIRED | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L417-L426) |
| `publish/promods_sync.py` | `sii/document.py` | `restamp_promods_manifest_version()` updates `universal/manifest.sii` via `SiiDocument.parse()` | ✓ WIRED (gap `WR-01` on `\` guard) | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L663-L671) |
| `publish/promods_sync.py` | `publish/steamcmd.py` | `run_local_promods_sync()` dispatches `cached_login` + Phase 16 `smoke_probe` via `run_steamcmd_publish()` | ✓ WIRED | [promods_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/promods_sync.py#L1178-L1196) |
| `publish/local_sync.py` | `publish/promods_sync.py` | `run_local_workshop_sync()` delegates ProMods editions to `run_local_promods_sync()` | ✓ WIRED (gap `CR-01`/`WR-02` exception propagation) | [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py#L682-L711), [local_sync.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/local_sync.py#L1003-L1034) |
| `publish/__init__.py` | `publish/promods_sync.py` | RUF022 3-group barrel re-exports | ✓ WIRED | [\_\_init\_\_.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/__init__.py#L57-L77) |
| `publish/{promods_sync,local_sync}.py` | `tests/test_cli_scaffold.py` | `test_phase5_ast_dag_isolation_walls` (`publish/ -/-> merge/`) | ✓ WIRED | Passes with `0` violations. |
| `cli/publish_cmd.py` | `merge/promods_builder.py` | `_build_promods_for_local_sync()` wraps `build_promods_edition()` into `ProModsBuildOutput` | ✓ WIRED (gap `CR-01` VFS exception handling) | [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L682-L705) |
| `cli/publish_cmd.py` | `publish/local_sync.py` | `_handle_publish_local_sync()` forwards `sync_scope` and `promods_builder` to `run_local_workshop_sync()` | ✓ WIRED | [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L787-L824) |
| `cli/publish_cmd.py` | `tests/test_publish_smoke_probe.py` | Zero credential CLI flags check across all `publish` subcommands | ✓ WIRED | Passes cleanly. |
| `scripts/local_workshop_sync.ps1` | `cli/publish_cmd.py` | Constructs & invokes `uv run --offline ets2-realism publish local-sync ...` | ⚠️ PARTIAL (`WR-04` unnormalized uppercase enums) | [local_workshop_sync.ps1](file:///D:/CODE/Ets2%20Mod%20V2/scripts/local_workshop_sync.ps1#L287-L347) |
| `docs/CLI_REFERENCE.md` | `tests/test_docs_sync.py` | `test_cli_reference_matches_live_build_parser_version_commands_and_options` | ✓ WIRED | Passes cleanly. |
| `scripts/local_workshop_sync.ps1` | `tests/test_publish_local_sync.py` | `_run_pwsh_redirected` non-interactive tests & AST parser check | ✓ WIRED | Passes cleanly (`test_windows_local_sync_ps1_tests_use_redirected_noninteractive_helper` green). |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| `publish/promods_sync.py` | `ResolvedProModsSnapshots.snapshots` / `snapshot_sha256s` | 3-tier dir (`--snapshots-dir` / bundle `dist/snapshots/` / `gh release download snapshots-latest`) -> `verify_snapshot_file()` -> `load_realism_snapshot()` | Yes (real verified v1 `RealismSnapshot` + constant-time SHA-256) | ✓ FLOWING |
| `publish/promods_sync.py` | `LocalProModsEditionState` & `state/promods_published.local.json` | `ProModsBuildCallback` -> `compute_workshop_canonical_sha256()` -> `resolve_next_package_version()` -> `run_steamcmd_publish()` confirmed `receipt.ok` -> `write_local_promods_ledger()` | Yes (flows from compiled Workshop tree & confirmed SteamCMD receipt; guarded by `WR-02` post-upload error gap) | ✓ FLOWING |
| `publish/local_sync.py` | `LocalSyncSummary.promods_editions` & `promods_finalization` | `run_local_promods_sync()` return tuple -> `LocalSyncSummary` -> `serialize_local_sync_summary_bytes()` / `render_local_sync_summary_text()` | Yes (flows to stdout, `--json`, and `--out`; disrupted on VFS errors by `CR-01`) | ✓ FLOWING |
| `scripts/local_workshop_sync.ps1` | `$uvArgs` | CLI params > env vars > `ConvertFrom-Json` local config -> `& uv @uvArgs` | Yes (real argv passed to `ets2-realism publish local-sync`; `WR-04`/`WR-05` affect enum casing and `-$Switch:$false` overrides) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| `.gitignore` enforcement for local ProMods ledger | `git check-ignore -v state/promods_published.local.json` | `.gitignore:30:state/promods_published.local.json	state/promods_published.local.json` (exit `0`) | ✓ PASS |
| Zero dependency drift (`pyproject.toml`, `uv.lock`) | `git diff --name-only efe1ec6..HEAD -- pyproject.toml uv.lock` | Empty output (exit `0`) | ✓ PASS |
| Debt-marker scan across all 13 Phase 17 modified/created files | `git grep -n -E '\b(TBD\|FIXME\|XXX\|TODO\|HACK\|PLACEHOLDER)\b' -- ...` | `0` matches (`DEBT_EXIT=1`) | ✓ PASS |
| Lint, format, strict type check & license taint audit | `ruff check`, `ruff format --check`, `basedpyright`, `ets2-realism audit taint --json` | `All checks passed!`, `172 files already formatted`, `0 errors, 0 warnings, 0 notes`, `files_scanned: 233, ok: true, violation_count: 0` (exit `0`) | ✓ PASS |
| Phase 17 targeted pytest suite (promods, steamcmd profile, docs sync, taint, AST walls, zero-secret CLI) | `.\.venv\Scripts\python.exe -u -m pytest --no-cov tests/test_publish_promods_sync.py tests/test_docs_sync.py tests/test_license_taint_gate.py tests/test_cli_scaffold.py tests/test_publish_steamcmd.py tests/test_publish_smoke_probe.py -k "promods or profile or ast_dag_isolation or zero_secret or cli_reference or license_taint" -q --tb=short` | `42 passed, 175 deselected in 292.48s` (`0` failed) | ✓ PASS |
| Phase 17 `local_sync` orchestration, barrel & `pwsh` launcher suite | `.\.venv\Scripts\python.exe -u -m pytest --no-cov tests/test_publish_local_sync.py -k "promods or barrel or windows_local_sync or four_edition or pairwise_distinct" -q --tb=short` | `16 passed, 23 deselected in 302.62s` (`0` failed) | ✓ PASS |
| Empirical `CR-01` probe (`ProtectedPayloadError`, `UnsupportedCompressionError`, `zlib.error` in `run_local_promods_sync`) | `.\.venv\Scripts\python.exe -u verify_probes.py` (invoking `run_local_promods_sync()` with builder raising each VFS error) | All 3 propagated uncaught (`CR01[ProtectedPayloadError]: UNCAUGHT_PROPAGATED ...`, `CR01[UnsupportedCompressionError]: UNCAUGHT_PROPAGATED ...`, `CR01[zlib.error]: UNCAUGHT_PROPAGATED ...`) | ✗ FAIL (`CR-01` BLOCKER) |
| Empirical `WR-01` probe (backslash in `_validate_restamp_package_version`) | `_validate_restamp_package_version("1.62-2026.52\\")` | `WR01: ACCEPTED_BACKSLASH '1.62-2026.52\\'` (not rejected) | ✗ FAIL (`WR-01`) |
| Empirical `WR-02` probe (`ProModsBuildOutput.countries_patched=0` vs `LocalProModsEditionState.country_count>=1`) | Construct `ProModsBuildOutput(countries_patched=0)` -> `LocalProModsEditionState(country_count=0)` | `WR02: MISMATCH_RAISED ValidationError` | ✗ FAIL (`WR-02`) |
| Empirical `WR-03` probe (spaced Windows ETS2 `mod/` path & `.zip` archive in `_scrub_sensitive_text`) | `_scrub_sensitive_text(r"Missing packs (mod_dir=C:\Users\John Doe\Documents\Euro Truck Simulator 2\mod) file=promods-def-v275.zip", steam_username="John Doe")` | `Missing packs (mod_dir=[REDACTED_PATH] Doe\Documents\Euro Truck Simulator 2\mod) file=promods-def-v275.zip` (leaked username tail, path, and `.zip` archive) | ✗ FAIL (`WR-03`) |
| Empirical `WR-04` + `WR-05` probe (mixed-case JSON enums & `-AllowPartialPacks:$false` on `scripts/local_workshop_sync.ps1`) | `pwsh -File scripts/local_workshop_sync.ps1 -ConfigPath cfg.json -AllowPartialPacks:$false -NoPause` with stub `uv.cmd` | `rc=0 uv_args=run --offline ets2-realism publish local-sync --sync-scope All --allow-partial-packs --target-edition Summer --layout Dir` | ✗ FAIL (`WR-04`, `WR-05`) |

### Probe Execution

N/A — Phase 17 declares no `scripts/*/tests/probe-*.sh` shell probes.

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `PMSYNC-01` | `17-01, 17-04` | `prepare_steamcmd_upload(..., profile="core"\|"promods")` + Offline SCS Validation (`0` err/`0` warn) + strict 4-key VDF outside `contentfolder` + `publish steamcmd-prep --profile` | ✓ SATISFIED | Truth #1 verified; all `PMSYNC-01` library & CLI tests pass. |
| `PMSYNC-02` | `17-01, 17-03` | AST-pure `publish/promods_sync.py` tracking ProMods state exclusively in gitignored `state/promods_published.local.json`, keeping `state/published.json` and `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` strictly Core-only | ✓ SATISFIED (pending ADR-550 D4 human sign-off) | Truth #2 verified (`git check-ignore`, AST purity, RUF022 barrel, Git allowlist exclusion). |
| `PMSYNC-03` | `17-02, 17-03, 17-04` | 4-edition `publish local-sync` via CLI-injected `ProModsBuildCallback`, pairwise-distinct 4-ID check, `require_all_packs=True`, weekly ISO-week manifest restamping + diff-gating, and independent Core-vs-ProMods failure isolation | ✗ BLOCKED (`CR-01`, `WR-01`, `WR-02`) | Truths #5 & #6 verified, but Truths #3 (`WR-01`) and #4 (`CR-01` BLOCKER + `WR-02`) failed empirically. |
| `PMSYNC-04` | `17-02` | 3-tier fail-closed `SHA256SUMS.txt` snapshot resolution + leak-free plain-text ProMods changenotes (`<= 8,000` UTF-8 bytes, zero local path/username leakage) | ✗ BLOCKED (`WR-03`) | Truth #7 (3-tier snapshots & parity) verified, but Truth #8 (`WR-03`) failed empirically on spaced Windows ETS2 `mod/` paths and `promods-*.zip` archive names. |
| `PMSYNC-05` | `17-05` | PS 5.1 Windows launcher (`local_workshop_sync.ps1` / `.cmd`) + local JSON config with ProMods & strict smoke-probe settings, `$forbiddenKeys`, and synced `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md` | ✗ BLOCKED (`WR-04`, `WR-05`) | Truth #10 (docs sync & taint) verified, but Truth #9 failed empirically on unnormalized mixed-case enums (`WR-04`) and CLI `-$Switch:$false` override failure (`WR-05`). |

**Orphaned requirements in `REQUIREMENTS.md` for Phase 17:** None (`PMSYNC-01` through `PMSYNC-05` are all claimed across Plans `17-01`–`17-05`).

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| `src/ets2_realism/publish/promods_sync.py` & `src/ets2_realism/cli/publish_cmd.py` | `1254`, `831` | Uncaught `ProtectedPayloadError`, `UnsupportedCompressionError`, `zlib.error`, `zipfile.BadZipFile` (`CR-01`) | 🛑 Blocker | Breaks Core-vs-ProMods failure isolation on `--sync-scope all`, drops `LocalSyncSummary` after Core finalized, skips unaffected ProMods edition, and leaks unscrubbed local paths/`.scs` names to stderr. |
| `src/ets2_realism/publish/promods_sync.py` | `625-672` | `_validate_restamp_package_version()` permits backslash `\` before `write_bytes_atomic()` (`WR-01`) | ⚠️ Warning | Risks SII quote-escape corruption on disk contradicting `sii/format.py:16`. |
| `src/ets2_realism/publish/promods_sync.py` & `src/ets2_realism/publish/local_sync.py` | `118, 173, 1044-1284`, `1003` | Post-upload receipt loss, `countries_patched`/`country_count` bound mismatch, unguarded `write_local_promods_ledger()` (`WR-02`) | ⚠️ Warning | Can drop confirmed live Workshop upload receipts or abort `run_local_workshop_sync()` after Core finalized. |
| `src/ets2_realism/publish/promods_sync.py` | `81-89, 281-301` | Whitespace-stopping path scrubber & missing `.zip` archive scrubbing (`WR-03`) | ⚠️ Warning | Leaks spaced Windows usernames, `Documents\Euro Truck Simulator 2\mod` paths, and `promods-*.zip` archive names in `error_summary` / changenotes (violates `PMSYNC-04` prohibition). |
| `scripts/local_workshop_sync.ps1` | `183-196, 267-285` | Case-insensitive PS enum validation forwarding unnormalized strings to case-sensitive Python `argparse` (`WR-04`) | ⚠️ Warning | `-SyncScope ALL` or JSON `"sync_scope": "All"` / `"target_edition": "Summer"` / `"layout": "Dir"` fails downstream in Python `argparse` with exit `2`. |
| `scripts/local_workshop_sync.ps1` | `154-156, 207-226` | Missing `$PSBoundParameters.ContainsKey(...)` for `-AllowPartialPacks`/`-NoSmokeProbe`/`-StrictSmokeProbe` and incomplete upfront JSON contradiction checks (`WR-05`) | ⚠️ Warning | Explicit CLI `-AllowPartialPacks:$false` cannot disable JSON `"allow_partial_packs": true`; contradictory JSON flags can slip through. |
| `src/ets2_realism/publish/promods_sync.py` | `207-232, 774-1292` | `ProModsSyncConfig.receipts_dir` default divergence & 518-line `run_local_promods_sync()` (`IN-01`) | ℹ️ Info | Non-blocking maintainability / API consistency note. |
| `src/ets2_realism/publish/promods_sync.py` | `546-570` | `assert_promods_state_isolated()` guards `published.json` only, not `prices.lock.json` / `CHANGELOG_*.md` (`IN-02`) | ℹ️ Info | Non-blocking defense-in-depth suggestion. |

*(Zero `TBD`, `FIXME`, `XXX`, `TODO`, `HACK`, `PLACEHOLDER`, or stub implementations found across all 13 Phase 17 files.)*

### Human Verification Required (After Gap Closure)

Once `CR-01` and `WR-01`–`WR-05` are fixed and re-verified offline, the following items require end-of-phase human verification in `17-UAT.md`:

1. **Real Local ProMods Dry-Run (`-ProModsOnly -DryRun`):**
   - **Test:** Run `scripts\local_workshop_sync.cmd -ProModsOnly -DryRun` against the maintainer's real `<Documents>\Euro Truck Simulator 2\mod` ProMods archives (`EU + TGS + ME + MA`).
   - **Expected:** Downloads `snapshots-latest` verified via `SHA256SUMS.txt`, compiles ProMods Summer & Winter locally (`require_all_packs=True`), passes Offline SCS Workshop Validation under `profile="promods"` (`0` errors, `0` warnings), emits leak-free changenotes (`EU, TGS, ME, MA`), performs zero SteamCMD uploads / smoke-probe HTTP / ledger writes, and leaves `git status` clean.
   - **Why human:** Requires the maintainer's real local ProMods `.scs` archives and authenticated `gh` CLI (cannot be executed inside offline CI/sandbox per Option C IP boundary).
2. **ADR-550 D4 Judgment-Tier Prohibitions Sign-Off (`17-01`–`17-05`):**
   - **Test:** Review all 5 judgment-tier prohibitions (Option C public Git IP boundary, zero local path/username/archive leakage after `WR-03` fix, `require_all_packs=True` safety default & strict 4-key VDF metadata preservation, strictly opt-in ambient `STEAM_PROMODS_*` env vars, and zero stored secrets in local JSON/launcher).
   - **Expected:** Maintainer explicitly confirms all 5 prohibitions hold.
   - **Why human:** ADR-550 D4 requires explicit end-of-phase human sign-off for `verification: judgment` prohibitions.
3. **Windows Task Scheduler & `cached_login` Operational Ergonomics (Optional / Host Check):**
   - **Test:** Confirm `docs/WORKSHOP_PUBLISHING.md` Task Scheduler snippet (`-IncludeProMods -NoPause` under interactive user account, never `SYSTEM`) and interactive `steamcmd.exe +login <user> +quit` session match the maintainer's workstation workflow.
   - **Expected:** Scheduled/double-click invocation aligns with local timezone (~`07:00 UTC` Friday) and cached login behavior.
   - **Why human:** Host-specific Windows Task Scheduler and SteamCMD cached session behavior cannot be tested offline (`17-05-PLAN.md` flagged assumption).

### Gaps Summary

Phase 17 delivered a strong, AST-clean 4-edition architecture across all 5 plans (`42` + `16` = `58` active targeted Phase 17 offline tests passing, `ruff check` / `ruff format --check` / `basedpyright` / `ets2-realism audit taint --json` all `0` errors / `0` violations, `git check-ignore -v state/promods_published.local.json` exit `0`, zero `pyproject.toml`/`uv.lock` drift, and `17/17` key links present). However, adversarial verification and direct empirical probes confirmed **1 critical BLOCKER (`CR-01`)** and **5 actionable Warnings (`WR-01`–`WR-05`)** from `17-REVIEW.md` that cause **4 of 10 observable truths** (`SC-3a`, `SC-3b`, `SC-4b`, `SC-5a`) and **3 of 5 requirements** (`PMSYNC-03`, `PMSYNC-04`, `PMSYNC-05`) to fail:

1. **`CR-01` (BLOCKER) + `WR-02`:** Uncaught `ProtectedPayloadError`, `UnsupportedCompressionError`, `zlib.error`, and `zipfile.BadZipFile` from `merge.build_promods_edition()` crash `publish local-sync`, breaking Core-vs-ProMods failure isolation, discarding `LocalSyncSummary` after Core finalized, and dumping unscrubbed paths/`.scs` names to stderr; compounded by post-upload receipt loss, `countries_patched`/`country_count` bound mismatch, and unguarded final ledger writes.
2. **`WR-01`:** `restamp_promods_manifest_version()` permits backslashes (`\`) in `package_version`, mutating `universal/manifest.sii` with broken SII syntax before invariance/validation checks run.
3. **`WR-03`:** `_scrub_sensitive_text()` terminates path redaction at the first whitespace and ignores `promods-*.zip`, leaking spaced Windows usernames, `Documents\Euro Truck Simulator 2\mod` paths, and `.zip` archive names (violating the `PMSYNC-04` privacy prohibition).
4. **`WR-04` + `WR-05`:** `scripts/local_workshop_sync.ps1` forwards unnormalized uppercase/mixed-case enums (`All`/`Summer`/`Dir`) to case-sensitive Python `argparse` and fails to honor explicit CLI `-AllowPartialPacks:$false` / `-NoSmokeProbe:$false` / `-StrictSmokeProbe:$false` overrides over JSON booleans.

Close `CR-01` and `WR-01`–`WR-05` (with regression tests), re-verify Phase 17, then run end-of-phase human UAT sign-off before advancing to Phase 18.

---

_Verified: 2026-12-28T14:49:00Z_
_Verifier: the agent (gsd-verifier)_
