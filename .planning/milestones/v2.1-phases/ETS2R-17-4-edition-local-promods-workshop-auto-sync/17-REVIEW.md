---
phase: 17-4-edition-local-promods-workshop-auto-sync
reviewed: 2026-12-28T01:46:28Z
depth: deep
files_reviewed: 13
files_reviewed_list:
  - .gitignore
  - src/ets2_realism/publish/vdf.py
  - src/ets2_realism/publish/ledger.py
  - src/ets2_realism/publish/promods_sync.py
  - src/ets2_realism/publish/local_sync.py
  - src/ets2_realism/publish/__init__.py
  - src/ets2_realism/cli/publish_cmd.py
  - scripts/local_workshop_sync.ps1
  - docs/WORKSHOP_PUBLISHING.md
  - docs/CLI_REFERENCE.md
  - tests/test_publish_promods_sync.py
  - tests/test_publish_local_sync.py
  - tests/test_publish_steamcmd.py
findings:
  critical: 1
  warning: 5
  info: 2
  total: 8
  necessity: 0
status: issues_found
---

# Phase 17: Code Review Report

**Reviewed:** 2026-12-28T01:46:28Z
**Depth:** deep
**Files Reviewed:** 13
**Status:** issues_found

## Summary

Deep adversarial cross-file review of Phase 17 (`4-Edition Local ProMods Workshop Auto-Sync`, diff `efe1ec6..HEAD`) across the Python publishing/CLI layer, PowerShell 5.1 Windows launcher, `.gitignore`, docs, and offline test suites, tracing call chains across `cli/publish_cmd.py` -> `publish/local_sync.py` -> `publish/promods_sync.py` -> `publish/vdf.py` / `publish/ledger.py` / `merge/promods_builder.py` / `merge/promods_discovery.py` / `vfs/hashfs.py` / `vfs/zip_archive.py` / `registry/snapshot.py` / `sii/format.py`.

**Strengths verified:**
- AST DAG isolation (`publish/ -/-> merge/`) is strictly preserved via the CLI-injected `ProModsBuildCallback` composition root in `cli/publish_cmd.py`.
- Option C ProMods IP boundaries are well enforced: `state/promods_published.local.json` is gitignored (`git check-ignore -v` exits `0`), `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` remains frozen to the 4 public Core files, `synthesize_promods_changenote()` allowlists logical pack labels (`EU`, `TGS`, `ME`, `MA`) and fuel module tokens, and `prepare_steamcmd_upload(..., profile="promods")` enforces Offline SCS Validation (`0` errors, `0` warnings) before emitting strict 4-key VDFs outside `contentfolder`.
- 3-tier snapshot resolution (`--snapshots-dir` -> bundle `dist/snapshots/` -> standalone `--promods-only` `gh release download snapshots-latest`) enforces non-blending tier boundaries and fail-closed `SHA256SUMS.txt` verification via `verify_snapshot_file()`.
- Necessity review (`necessity-review.md`): `0` provable necessity findings — all defensive guards sit on public API or trust boundaries or act as deliberate defense-in-depth.

**Key concerns requiring remediation:**
1. **BLOCKER (`CR-01`):** Cross-module exception propagation gap — `ProtectedPayloadError`, `UnsupportedCompressionError` (both `RuntimeError` subclasses), and `zlib.error` raised by `merge.build_promods_edition()` / `vfs` are uncaught in both `publish/promods_sync.py:1254` and `cli/publish_cmd.py:831`, crashing `publish local-sync` with an unhandled traceback, discarding Core's already-executed `LocalSyncSummary` on `--sync-scope all`, and leaking raw local paths / `.scs` filenames to stderr.
2. **Warnings (`WR-01`..`WR-05`):** SII backslash validation gap in `restamp_promods_manifest_version()`, post-upload receipt loss and uncaught final ledger write in `run_local_promods_sync()`, local path/username redaction truncation at spaces in `_scrub_sensitive_text()` on real Windows ETS2 `mod/` paths, and two PowerShell 5.1 launcher bugs (case-insensitive `[ValidateSet]`/`-notin` leaking uppercase enums to case-sensitive Python `argparse`, and explicit `-Switch:$false` failing to override JSON booleans).

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Uncaught `ProtectedPayloadError`, `UnsupportedCompressionError`, and `zlib.error` from `build_promods_edition()` crash `publish local-sync` and break Core-vs-ProMods isolation

**Classification:** BLOCKER
**File:** `src/ets2_realism/publish/promods_sync.py:1254` (and `src/ets2_realism/cli/publish_cmd.py:831`)
**Issue:** Cross-file call-chain analysis from `cli/publish_cmd.py:725` (`_build_promods_for_local_sync`) -> `merge/promods_builder.py:284` (`open_archive(pack_spec.path)`) -> `vfs/hashfs.py:58,62,66,140,737` and `vfs/zip_archive.py:180,187` shows that opening a protected (`AEM!`/`3nK`/encrypted ZIP), unsupported-compression, or corrupt-zlib ProMods `.scs`/`.zip` archive raises `ProtectedPayloadError(RuntimeError)`, `UnsupportedCompressionError(RuntimeError)` (`vfs/types.py:28,32`), or `zlib.error`. While `cli/package_cmd.py:130-137` explicitly catches `(OSError, ValueError, ValidationError, ProtectedPayloadError, UnsupportedCompressionError)`, both `publish/promods_sync.py:1254` (`except (FileNotFoundError, OSError, ValueError, ValidationError) as exc:`) and `cli/publish_cmd.py:831` (`except (OSError, ValueError, ValidationError) as exc:`) omit `ProtectedPayloadError`, `UnsupportedCompressionError`, and `zlib.error`.

When triggered in `--sync-scope all` (or `--promods-only`), the unhandled exception:
1. Breaks D-07/D-09 bidirectional Core-vs-ProMods failure isolation by crashing out of `run_local_workshop_sync()` **after** Core editions have already uploaded, updated `state/published.json`, and committed/pushed Git — discarding the entire `LocalSyncSummary` (stdout, `--json`, and `--out`).
2. Prevents the unaffected ProMods edition from executing and prevents selective ledger persistence for an already-uploaded ProMods Summer edition if Winter encounters a VFS error.
3. Dumps an unscrubbed Python traceback containing local Windows paths and `.scs` archive filenames directly to stderr.

**Fix:** Import `ProtectedPayloadError` and `UnsupportedCompressionError` from `ets2_realism.vfs.types` (already permitted inside `publish/` by `wall_specs["publish"]`, alongside `normalize_vfs_path` in `publish/ledger.py` and `publish/vdf.py`) plus stdlib `zlib` and `zipfile`, and widen both exception handlers (removing the redundant `FileNotFoundError` subclass of `OSError`):

```python
# src/ets2_realism/publish/promods_sync.py
import zipfile
import zlib
from ets2_realism.vfs.types import ProtectedPayloadError, UnsupportedCompressionError

# At line 1254:
except (
    OSError,
    ValueError,
    ValidationError,
    ProtectedPayloadError,
    UnsupportedCompressionError,
    zlib.error,
    zipfile.BadZipFile,
) as exc:
```

```python
# src/ets2_realism/cli/publish_cmd.py (line 831)
from ets2_realism.vfs.types import ProtectedPayloadError, UnsupportedCompressionError

except (
    OSError,
    ValueError,
    ValidationError,
    ProtectedPayloadError,
    UnsupportedCompressionError,
) as exc:
    print(f"error: publish local-sync failed: {exc}", file=sys.stderr)
    return 1
```

## Warnings

### WR-01: `restamp_promods_manifest_version()` fails to reject backslashes (`\`), risking SII string-literal escape corruption on disk

**Classification:** WARNING
**File:** `src/ets2_realism/publish/promods_sync.py:625-672`
**Issue:** `_validate_restamp_package_version()` (lines 625-633) rejects `"` and control characters (`< 0x20` or `0x7F`), but does **not** reject backslash (`\`), unlike the repository's canonical SII string formatter in `src/ets2_realism/sii/format.py:16` (`if "\\" in value or "\x00" in value: raise ValueError(...)`). Line 671 then writes `f'"{clean_version}"'` directly into `universal/manifest.sii` via `write_bytes_atomic()` **before** running canonical SHA-256 invariance and `validate_workshop_package()` checks (lines 674-685). Because `restamp_promods_manifest_version()` is a public exported API (`publish/__init__.py`), a `package_version` containing `\` (e.g., ending with `\` to escape the closing quote) writes broken SII syntax to `universal/manifest.sii` on disk and leaves the target file mutated even when downstream validation fails.
**Fix:** Reject `ch == "\\"` in `_validate_restamp_package_version()` (and optionally restore the original `manifest.sii` bytes on invariance/validation failure):

```python
def _validate_restamp_package_version(package_version: str) -> str:
    if not package_version or not package_version.strip():
        raise ValueError("package_version must not be empty or whitespace-only")
    for ch in package_version:
        code = ord(ch)
        if ch in {'"', "\\"} or code < 0x20 or code == 0x7F:
            raise ValueError(
                f"Disallowed character U+{code:04X} in package_version for manifest.sii restamp"
            )
    return package_version
```

### WR-02: Post-upload exceptions in `run_local_promods_sync()` discard live `SteamCmdPublishReceipt`, mismatch `countries_patched` bounds, and leave final ledger write unguarded

**Classification:** WARNING
**File:** `src/ets2_realism/publish/promods_sync.py:118, 173, 1179-1284` (and `src/ets2_realism/publish/local_sync.py:1003`)
**Issue:** Three coupled reliability issues affect post-upload state handling in `run_local_promods_sync()`:
1. **Schema bound mismatch:** `ProModsBuildOutput.countries_patched` allows `0` (`Field(ge=0)` at line 173), whereas `LocalProModsEditionState.country_count` requires `>= 1` (`Field(ge=1)` at line 118). Constructing `LocalProModsEditionState` only **after** `run_steamcmd_publish()` succeeds (line 1204) defers any `ValidationError` until after a live Steam Workshop upload has already committed.
2. **Dropped live receipt on post-upload error:** `receipt` is not initialized before the per-edition `try:` block (line 1044). If `write_publish_receipt()` (line 1197, e.g., unwritable `--receipts-dir`) or `LocalProModsEditionState(...)` (line 1204) raises `OSError` or `ValidationError` after `run_steamcmd_publish()` succeeded, the `except` handler at line 1254 constructs `LocalSyncProModsEditionOutcome(..., status="failed")` with `receipt=None`, discarding the live upload receipt and leaving `state/promods_published.local.json` unadvanced.
3. **Unguarded ledger write breaks `--sync-scope all` summary emission:** `write_local_promods_ledger()` at line 1277 runs outside any `try/except`, and `local_sync.py:1003` calls `run_local_promods_sync()` unguarded. If writing `state/promods_published.local.json` raises `OSError` (permission/disk error or path race) on `--sync-scope all`, the exception aborts `run_local_workshop_sync()` after Core already finalized and loses the entire `LocalSyncSummary` JSON/text report.

**Fix:**
- Tighten `ProModsBuildOutput.countries_patched: int = Field(ge=1)` (matching `LocalProModsEditionState.country_count`).
- Initialize `receipt: SteamCmdPublishReceipt | None = None` before the per-edition `try:` block and preserve `receipt=receipt` in the `except` outcome (and write receipts inside a dedicated guard or advance `new_editions` whenever `receipt.ok` is confirmed).
- Wrap `write_local_promods_ledger()` at line 1277 in `try/except (OSError, ValueError)` so write failures mark affected ProMods outcomes as failed with a scrubbed `error_summary` and still return a complete `LocalSyncSummary`.

### WR-03: `_scrub_sensitive_text()` stops at the first whitespace character, leaking spaced Windows/POSIX paths (including default ETS2 `mod/` paths and multi-word usernames)

**Classification:** WARNING
**File:** `src/ets2_realism/publish/promods_sync.py:81-89, 281-301`
**Issue:** `_WINDOWS_DRIVE_PATH_RE` (`r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/][^\s\"'<>|;,)\]]+"`) and `_POSIX_HOME_PATH_RE` (`r"(?:/Users/|/home/)[^\s\"'<>|;,)\]]+"`) both terminate at the first space. Only `_WINDOWS_SCS_PATH_RE` spans spaces, and only when the path ends with `.scs`. However, the standard ETS2 mod path on Windows (`C:\Users\<User>\Documents\Euro Truck Simulator 2\mod`) and macOS (`~/Library/Application Support/Euro Truck Simulator 2/mod`) contains spaces and does **not** end in `.scs`. When `merge/promods_discovery.py:308` raises:
```text
Missing required ProMods packs under --require-all-packs (mod_dir=C:\Users\John Doe\Documents\Euro Truck Simulator 2\mod): ...
```
`_scrub_sensitive_text()` transforms it to:
```text
Missing required ProMods packs under --require-all-packs (mod_dir=[REDACTED_PATH] Doe\Documents\Euro Truck Simulator 2\mod): ...
```
leaking both the trailing portion of a spaced Windows username (`Doe`) and the local directory hierarchy into `LocalSyncProModsEditionOutcome.error_summary` (and into changenotes if a non-`.scs` spaced path appears in highlights). In addition, `_SCS_FILENAME_RE` does not match `.zip` ProMods archives even though `merge/promods_discovery.py:16-39` explicitly discovers `promods-*.zip` files.

**Fix:** Pass known concrete local roots (`eff_mod_dir`, `eff_snapshots_dir`, `eff_promods_state_path`, `run_root`) into `_scrub_sensitive_text()` for exact case-insensitive literal replacement **before** regex scrubbing, extend path regexes to match spaced path segments up to delimiters (`\r\n"'<>|;,)\]:`), and match `promods-[^\s"'<>|/\\,;()\[\]]+\.zip\b` alongside `.scs` filenames.

### WR-04: `scripts/local_workshop_sync.ps1` forwards unnormalized mixed/uppercase enum values (`-SyncScope`, `-TargetEdition`, `-Layout`) to case-sensitive Python `argparse`

**Classification:** WARNING
**File:** `scripts/local_workshop_sync.ps1:25-26, 37-40, 183-196, 267-285`
**Issue:** In PowerShell 5.1 and 7.x, both `[ValidateSet('core', 'promods', 'all')]` and the `-notin` operator are **case-insensitive** and preserve the original casing of the input string. Passing `-SyncScope ALL` on the command line or configuring `"sync_scope": "All"`, `"target_edition": "Summer"`, or `"layout": "Dir"` in `scripts/local_workshop_sync.local.json` passes PowerShell validation cleanly, then invokes `ets2-realism publish local-sync --sync-scope ALL ...`, where Python `argparse` (`choices=("core", "promods", "all")`, case-sensitive) aborts with exit code `2` (`invalid choice: 'ALL'`).
**Fix:** Normalize `$resolvedScope`, `$resolvedTarget`, and `$resolvedLayout` via `.ToLowerInvariant()` (or reject non-lowercase JSON values with `-cnotin` and normalize CLI parameters):

```powershell
$resolvedScope = $resolvedScope.ToLowerInvariant()
$resolvedTarget = $resolvedTarget.ToLowerInvariant()
$resolvedLayout = $resolvedLayout.ToLowerInvariant()
```

### WR-05: Explicit PowerShell `-$Switch:$false` overrides fail to take precedence over JSON booleans in `scripts/local_workshop_sync.ps1`

**Classification:** WARNING
**File:** `scripts/local_workshop_sync.ps1:154-156, 207-226`
**Issue:** `scripts/local_workshop_sync.ps1` documents strict `CLI > env > local JSON > default` precedence (`D-14`). However:
1. Line 226 evaluates `$resolvedAllowPartialPacks = ([bool]$AllowPartialPacks) -or ($cfgAllowPartialPacks -eq $true)` without checking `$PSBoundParameters.ContainsKey('AllowPartialPacks')`. If `local_workshop_sync.local.json` has `"allow_partial_packs": true`, passing `-AllowPartialPacks:$false` on the CLI still resolves to `$true`, leaving the unsafe partial-pack escape hatch enabled despite an explicit CLI opt-out.
2. Lines 207-224 test `if ($NoSmokeProbe)` / `elseif ($StrictSmokeProbe)` instead of `$PSBoundParameters.ContainsKey(...)`, so `-NoSmokeProbe:$false` cannot override `"smoke_probe": false` and `-StrictSmokeProbe:$false` cannot override `"strict_smoke_probe": true`.
3. Lines 186-195 reject contradictory JSON `"sync_scope": "core"` + `"include_promods": true` and `"sync_scope": "promods"` + `"include_promods": true`, but silently accept `"sync_scope": "all"` + `"include_promods": false`. Similarly, contradictory JSON `"smoke_probe": false` + `"strict_smoke_probe": true` is only checked inside the `else` branch (line 215), so passing `-NoSmokeProbe` masks invalid JSON.

**Fix:** Check `$PSBoundParameters.ContainsKey(...)` for boolean switches, validate JSON contradictions upfront, and reject `"sync_scope": "all"` paired with `"include_promods": false`:

```powershell
if ($PSBoundParameters.ContainsKey('AllowPartialPacks')) {
    $resolvedAllowPartialPacks = [bool]$AllowPartialPacks
}
else {
    $resolvedAllowPartialPacks = ($cfgAllowPartialPacks -eq $true)
}
```

## Info

### IN-01: `ProModsSyncConfig` vs `run_local_promods_sync()` default/naming divergence and 518-line monolithic function

**Classification:** INFO
**File:** `src/ets2_realism/publish/promods_sync.py:207-232, 774-1292`
**Issue:** `ProModsSyncConfig.receipts_dir` defaults to `Path("out/publish_receipts")` (line 214), whereas invoking `run_local_promods_sync()` with keyword arguments defaults `receipts_dir` to `None` (line 840), causing receipt files to be written under one calling convention and omitted under the other. Parameter names also diverge (`allow_gh_snapshots_fallback` vs `allow_gh_snapshot_fallback`, `changelogs_dir` vs `bundle_changelogs_dir`, `target_editions` vs `targeted_editions`, `build_date: date | None` vs `release_summary_build_date: str | None`). In addition, `run_local_promods_sync()` spans 518 lines (lines 774-1292) with ~130 lines of dual-parameter resolution boilerplate and 5-6 levels of nesting.
**Fix:** Align `ProModsSyncConfig.receipts_dir: Path | None = None` and extract `_resolve_sync_options()` and `_sync_single_promods_edition()` helpers to keep `run_local_promods_sync()` concise and uniform.

### IN-02: `assert_promods_state_isolated()` does not refuse the other 3 Core allowlisted Git files

**Classification:** INFO
**File:** `src/ets2_realism/publish/promods_sync.py:546-570`
**Issue:** `assert_promods_state_isolated()` protects `published.json` and `core_state_path.resolve()`, but `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` (`local_sync.py:72-77`) also allows `state/prices.lock.json`, `CHANGELOG_SUMMER.md`, and `CHANGELOG_WINTER.md` to be staged by `--git-commit`. Passing `--promods-state state/prices.lock.json` would overwrite `state/prices.lock.json` with ProMods ledger JSON.
**Fix:** Expand `_FORBIDDEN_LEDGER_FILENAME` to a frozenset covering `{"published.json", "prices.lock.json", "changelog_summer.md", "changelog_winter.md"}` (matched case-insensitively on `promods_state_path.name.lower()`).

---

_Reviewed: 2026-12-28T01:46:28Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_
