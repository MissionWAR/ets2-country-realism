---
phase: 17-4-edition-local-promods-workshop-auto-sync
fixed_at: 2026-12-28T20:57:00Z
review_path: .planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-REVIEW.md
iteration: 1
findings_in_scope: 8
fixed: 8
skipped: 0
status: all_fixed
---

# Phase 17: Code Review Fix Report

**Fixed at:** 2026-12-28T20:57:00Z
**Source review:** `.planning/phases/ETS2R-17-4-edition-local-promods-workshop-auto-sync/17-REVIEW.md`
**Iteration:** 1

**Summary:**
- Findings in scope: 8
- Fixed: 8
- Skipped: 0

**Verification Environment:**
- Execution location: **main checkout** (`workflow.use_worktrees: false` in `.planning/config.json`, branch `gsd/phase-17-4-edition-local-promods-workshop-auto-sync`)
- Per-fix checks: Tier 1 re-read + Tier 2 syntax/type/lint verification (`ast.parse`, `ruff check`, `ruff format --check`, `basedpyright` strict for Python files; `[System.Management.Automation.Language.Parser]::ParseFile` for PowerShell scripts)
- Post-fix verification run: `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`, `tests/test_cli_scaffold.py` (70/70 passed after updating `IN-02` normalized filename casing)

## Fixed Issues

### CR-01: Uncaught `ProtectedPayloadError`, `UnsupportedCompressionError`, and `zlib.error` from `build_promods_edition()` crash `publish local-sync` and break Core-vs-ProMods isolation

**Files modified:** `src/ets2_realism/publish/promods_sync.py`, `src/ets2_realism/cli/publish_cmd.py`
**Commit:** `f0fcb33`
**Applied fix:** Imported `ProtectedPayloadError` and `UnsupportedCompressionError` from `ets2_realism.vfs.types` plus stdlib `zipfile` and `zlib`, and widened the per-edition exception handler in `run_local_promods_sync()` and `_handle_publish_local_sync()` (removing the redundant `FileNotFoundError` subclass of `OSError`) so VFS/archive errors degrade cleanly into scrubbed per-edition failures while preserving Core-vs-ProMods isolation and `LocalSyncSummary` emission.

### WR-01: `restamp_promods_manifest_version()` fails to reject backslashes (`\`), risking SII string-literal escape corruption on disk

**Files modified:** `src/ets2_realism/publish/promods_sync.py`
**Commit:** `1ba3cac`
**Applied fix:** Updated `_validate_restamp_package_version()` to reject `\` alongside `"` and control characters, and captured `original_bytes` before atomic write in `restamp_promods_manifest_version()` so `universal/manifest.sii` is restored on any post-write canonical SHA-256 invariance or `profile="promods"` validation failure.

### WR-02: Post-upload exceptions in `run_local_promods_sync()` discard live `SteamCmdPublishReceipt`, mismatch `countries_patched` bounds, and leave final ledger write unguarded

**Files modified:** `src/ets2_realism/publish/promods_sync.py`
**Commit:** `c8bb9fa`
**Applied fix:** Tightened `ProModsBuildOutput.countries_patched` to `Field(ge=1)` (matching `LocalProModsEditionState.country_count`), constructed and validated `candidate_state` before invoking `run_steamcmd_publish()`, initialized `receipt = None` before the per-edition `try:` block so post-upload errors preserve the live `SteamCmdPublishReceipt` and confirmed ledger advancement, and guarded the final `write_local_promods_ledger()` call in `try/except (OSError, ValueError)` so ledger write errors produce structured failed outcomes instead of aborting `--sync-scope all`.

### WR-03: `_scrub_sensitive_text()` stops at the first whitespace character, leaking spaced Windows/POSIX paths (including default ETS2 `mod/` paths and multi-word usernames)

**Files modified:** `src/ets2_realism/publish/promods_sync.py`
**Commit:** `cb9bb52`
**Applied fix:** Extended `_scrub_sensitive_text()` with a `local_paths` parameter for case-insensitive exact literal scrubbing (including resolved and POSIX forms, longest-first) before regex redaction, updated Windows/UNC/POSIX path regexes to span spaces up to delimiters (`\r\n"'<>|;,)\]:`), added `promods-*.zip` archive filename matching alongside `.scs`, and wired concrete local roots (`eff_mod_dir`, `eff_snapshots_dir`, `eff_bundle_snapshots_dir`, `eff_promods_state_path`, `run_root`, and snapshot resolution dirs) into callers.

### WR-04: `scripts/local_workshop_sync.ps1` forwards unnormalized mixed/uppercase enum values (`-SyncScope`, `-TargetEdition`, `-Layout`) to case-sensitive Python `argparse`

**Files modified:** `scripts/local_workshop_sync.ps1`
**Commit:** `94b7388`
**Applied fix:** Normalized `$resolvedScope`, `$resolvedTarget`, and `$resolvedLayout` via `.ToLowerInvariant()` before building `uv` arguments so mixed/uppercase CLI or JSON enum values never trigger exit code `2` in case-sensitive Python `argparse`.

### WR-05: Explicit PowerShell `-$Switch:$false` overrides fail to take precedence over JSON booleans in `scripts/local_workshop_sync.ps1`

**Files modified:** `scripts/local_workshop_sync.ps1`
**Commit:** `3da0f54`
**Applied fix:** Validated JSON config contradictions upfront (including rejecting `"sync_scope": "all"` paired with `"include_promods": false` and `"smoke_probe": false` paired with `"strict_smoke_probe": true` regardless of CLI flags), and checked `$PSBoundParameters.ContainsKey(...)` for `-AllowPartialPacks`, `-NoSmokeProbe`, `-StrictSmokeProbe`, and `-IncludeProMods` so explicit `-Switch:$false` CLI arguments override JSON booleans cleanly.

### IN-01: `ProModsSyncConfig` vs `run_local_promods_sync()` default/naming divergence and 518-line monolithic function

**Files modified:** `src/ets2_realism/publish/promods_sync.py`
**Commit:** `f190716`
**Applied fix:** Aligned `ProModsSyncConfig.receipts_dir` default to `Path | None = None` (matching `run_local_promods_sync()`), and extracted `_ResolvedSyncOptions`, `_SingleEditionSyncResult`, `_resolve_sync_options()`, and `_sync_single_promods_edition()` helpers to eliminate boilerplate and flatten nesting inside `run_local_promods_sync()`.

### IN-02: `assert_promods_state_isolated()` does not refuse the other 3 Core allowlisted Git files

**Files modified:** `src/ets2_realism/publish/promods_sync.py`
**Commit:** `998405f`
**Applied fix:** Expanded `_FORBIDDEN_LEDGER_FILENAME` to `_FORBIDDEN_LEDGER_FILENAMES` covering `{"published.json", "prices.lock.json", "changelog_summer.md", "changelog_winter.md"}` matched case-insensitively on `promods_state_path.name.lower()`, preserving normalized lowercase filename reporting in error messages.

---

_Fixed: 2026-12-28T20:57:00Z_
_Fixer: the agent (gsd-code-fixer)_
_Iteration: 1_
