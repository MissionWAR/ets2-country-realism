---
phase: "17"
slug: "4-edition-local-promods-workshop-auto-sync"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 2
created: "2026-12-28"
---

# Phase 17 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| `publish/vdf.py` -> `validate/workshop.py` -> staged `contentfolder` + `workshop.vdf` | Staged Workshop directory crosses into SteamCMD upload; invalid ProMods files or VDF inside `contentfolder` would corrupt live Workshop uploads or leak metadata. | Staged Workshop tree, profile (`core` / `promods`), strict 4-key VDF outside `contentfolder`. |
| `publish/promods_sync.py` -> local filesystem (`state/promods_published.local.json`) | Private local ProMods ledger must remain strictly isolated from public Git-tracked `state/published.json` and resist symlink/junction redirection. | Frozen `LocalProModsLedger` (`schema_version: 1`, `extra="forbid"`) written via `write_bytes_atomic()`. |
| Local `--snapshots-dir` / bundle `dist/snapshots/` / GitHub Release `snapshots-latest` -> `resolve_promods_snapshots()` | Snapshot JSON and `SHA256SUMS.txt` files cross from external storage or GitHub Releases into ProMods compilation. | Snapshot JSON payloads and `SHA256SUMS.txt` verified via `verify_snapshot_file(..., checksums_path=...)`. |
| `synthesize_promods_changenote()` & `error_summary` -> Steam Workshop public changenote / receipt JSON | Local filesystem paths, `.scs`/`.zip` archive filenames, or Steam usernames must never cross into public Workshop changenotes or logs. | Allowlisted pack labels (`EU, TGS, ME, MA`), fuel module names, short SHA-256, and scrubbed highlights/errors. |
| `restamp_promods_manifest_version()` -> `universal/manifest.sii` | Untrusted version string or symlinked manifest could inject SII syntax or overwrite arbitrary host files. | `package_version` string written via `SiiDocument` + `write_bytes_atomic()` and re-validated under `profile="promods"`. |
| `publish/local_sync.py` -> Git working tree & 4 Workshop item targets | Opt-in local Git sync crosses into public Git history (strictly 4 allowlisted Core files); duplicate 4-IDs could cross-overwrite editions. | Pairwise-distinct positive int item IDs; allowlisted `git add --` paths. |
| `cli/publish_cmd.py` <-> `merge/promods_builder.py` (DI boundary) | Top-of-DAG CLI composition root bridges `publish/` and `merge/` with zero credential argv flags and strictly opt-in ProMods env vars. | Non-secret CLI flags, `STEAM_PROMODS_*_ITEM_ID`, `ETS2_MOD_DIR`, and `ProModsBuildOutput` DTOs. |
| Local gitignored `scripts/local_workshop_sync.local.json` -> `scripts/local_workshop_sync.ps1` | Untrusted local JSON config enters PowerShell 5.1 launcher before constructing `uv` / `ets2-realism` argv. | JSON keys parsed via `ConvertFrom-Json`, strict bool validation, 8-key `$forbiddenKeys`, pre-flight conflict/4-ID checks. |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-17-01 | Tampering | `publish/vdf.py::prepare_steamcmd_upload` | high | mitigate | Enforces `profile in {"core", "promods", "combo"}`, forwards `profile` to `validate_workshop_package()` requiring `0` errors/`0` warnings, enforces `assert_vdf_outside_contentfolder()`, and emits strict 4-key update VDF omitting `title`/`description`/`previewfile`/`visibility` (`vdf.py:34, 83-90, 93-121, 210-226, 446-484`). | closed |
| T-17-02 | Information Disclosure | `.gitignore` & `publish/promods_sync.py::assert_promods_state_isolated` | high | mitigate | `state/promods_published.local.json` listed in `.gitignore:30` (`git check-ignore -v` exits `0`); `assert_promods_state_isolated()` refuses symlinks/junctions on file and parent, `core_state_path.resolve()`, and (per `IN-02` hardening) all 4 Core allowlisted filenames case-insensitively (`published.json`, `prices.lock.json`, `changelog_summer.md`, `changelog_winter.md`) (`promods_sync.py:68-75, 569-594, 610, 628, 1342-1345`; `local_sync.py:652`). | closed |
| T-17-03 | Tampering | `publish/promods_sync.py::load_local_promods_ledger` & `write_local_promods_ledger` | medium | mitigate | Rejects symlinks/NTFS junctions on `promods_state_path` and parent, rejects UTF-8 BOM, CRLF (`\r`), and unknown JSON fields (`extra="forbid"`), and writes atomically via `write_bytes_atomic()` (`promods_sync.py:114, 132, 551-559, 585-597, 608-613`). | closed |
| T-17-04 | Tampering | `publish/promods_sync.py::resolve_promods_snapshots` | high | mitigate | All 3 tiers (`explicit_dir`, `bundle`, `gh_release`) require regular non-symlink/non-junction `SHA256SUMS.txt` inside `resolved_dir`, pass `checksums_path` explicitly to `verify_snapshot_file()`, and assert `ok and checksum_verified and sha256 is not None` (`promods_sync.py:344-351, 388-430`). | closed |
| T-17-05 | Information Disclosure | `publish/promods_sync.py::synthesize_promods_changenote` & error scrubber | medium | mitigate | (`WR-03` & `CR-01` verified closed) `_scrub_sensitive_text()` scrubs concrete `local_paths` (raw, POSIX, resolved longest-first case-insensitively) before space-spanning Windows/UNC/POSIX path regexes, scrubs both `.scs` and `promods-*.zip` via `_SCS_FILENAME_RE`, scrubs `steam_username`, and catches `ProtectedPayloadError`/`UnsupportedCompressionError`/`zlib.error`/`zipfile.BadZipFile` in `_sync_single_promods_edition()` and `cli/publish_cmd.py:834-843` (`promods_sync.py:88-98, 280-316, 388-395, 440-449, 525-566, 1185-1228, 1378-1384, 1437-1444, 1495-1500`). | closed |
| T-17-06 | Tampering | `publish/promods_sync.py::restamp_promods_manifest_version` | medium | mitigate | (`WR-01` verified closed) `_validate_restamp_package_version()` rejects empty/whitespace, `"`, `\` (aligned with `sii/format.py:16`), and control chars; `restamp_promods_manifest_version()` rejects symlinks/junctions/escapes, captures `original_bytes` before atomic `SiiDocument` write, and atomically restores `original_bytes` on canonical SHA-256 invariance or `profile="promods"` validation failure (`promods_sync.py:632-710`). | closed |
| T-17-07 | Integrity / Tampering | `publish/promods_sync.py::run_local_promods_sync` | medium | mitigate | (`CR-01` & `WR-02` verified closed) Enforces strict Core-ProMods snapshot parity (`allow_gh_snapshot_fallback=False` on `all`), defaults `require_all_packs=True`, isolates builds/downloads in `ExitStack` temp dirs, aligns `ProModsBuildOutput.countries_patched` (`ge=1`) with `LocalProModsEditionState.country_count` (`ge=1`), validates `candidate_state` before upload, preserves confirmed live receipts on post-upload errors, catches VFS/zlib/zip exceptions cleanly, and guards final `write_local_promods_ledger()` in `try/except (OSError, ValueError)` (`promods_sync.py:185, 224, 924, 980-982, 1117-1171, 1206-1231, 1399-1420, 1485-1525`; `local_sync.py:1022, 1035, 1082`; `publish_cmd.py:834-843`). | closed |
| T-17-08 | Tampering / Integrity | `publish/local_sync.py::run_local_workshop_sync` | high | mitigate | Validates positive non-bool integer IDs and `_assert_pairwise_distinct_item_ids()` across all 4 configured editions upfront; Core `publish gate` block returns `exit_code=2` immediately before any of the 4 editions builds or uploads (`local_sync.py:179-207, 619-646, 765-824`). | closed |
| T-17-09 | Information Disclosure | `publish/local_sync.py::LOCAL_SYNC_ALLOWLISTED_GIT_FILES` & `_run_opt_in_git_sync` | high | mitigate | `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` frozen to the 4 public Core files; `sync_scope="promods"` returns early with `git_committed=False, git_pushed=False`; `assert_promods_state_isolated()` enforced upfront (`local_sync.py:72-77, 418-492, 648, 663-736`; `promods_sync.py:914-917`). | closed |
| T-17-10 | Tampering / Information Disclosure | `publish/local_sync.py::_resolve_bundle_paths` | medium | mitigate | Guards optional bundle `snapshots_dir` with `_is_symlink_or_junction()` and `_assert_safe_bundle_path(..., label="Snapshots directory")` enforcing ancestor symlink/junction rejection and `is_relative_to(resolved_bundle_root)` (`local_sync.py:210-226, 322-336`). | closed |
| T-17-11 | Information Disclosure | `cli/publish_cmd.py::register_publish_parser` | high | mitigate | Defines zero credential/API-key CLI argv flags across all `publish` subcommands, reading only non-secret item IDs, `STEAM_USERNAME`, and (strictly when opted in) `STEAM_PROMODS_*_ITEM_ID` / `ETS2_MOD_DIR` from env (`publish_cmd.py:348-376, 753-785, 838-1590`). | closed |
| T-17-12 | Tampering / Integrity | `cli/publish_cmd.py::_resolve_sync_scope` & `_handle_publish_local_sync` | medium | mitigate | Fails fast with exit `1` on all contradictory scope/smoke-probe flag combinations and malformed non-positive integer env vars, and ignores ambient `STEAM_PROMODS_*_ITEM_ID` / `ETS2_MOD_DIR` on Core-only runs (`publish_cmd.py:176-185, 422-434, 648-671, 751-785, 823, 831`). | closed |
| T-17-13 | Elevation of Privilege / Information Disclosure | `scripts/local_workshop_sync.ps1` JSON config loader | high | mitigate | Parses `local_workshop_sync.local.json` strictly via `ConvertFrom-Json` (zero `Invoke-Expression`/dot-sourcing), validates top-level `PSCustomObject`, enforces strict `Resolve-JsonBoolSetting`, and rejects all 8 `$forbiddenKeys` case-insensitively before invoking `uv` (`local_workshop_sync.ps1:81-98, 115-142`). | closed |
| T-17-14 | Tampering / Integrity | `scripts/local_workshop_sync.ps1` pre-flight validator | medium | mitigate | (`WR-04` & `WR-05` verified closed) Validates JSON contradictions upfront before CLI overrides, checks `$PSBoundParameters.ContainsKey(...)` for `-IncludeProMods`, `-NoSmokeProbe`, `-StrictSmokeProbe`, and `-AllowPartialPacks` so explicit `-$Switch:$false` overrides JSON booleans cleanly, normalizes `$resolvedScope`/`$resolvedTarget`/`$resolvedLayout` via `.ToLowerInvariant()`, enforces pairwise-distinct positive 4-ID validation pre-flight, and omits ProMods argv on Core-only runs (`local_workshop_sync.ps1:160-368`). | closed |
| T-17-15 | Information Disclosure | `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md` | low | mitigate | Uses sanitized placeholders (`C:\steamcmd\steamcmd.exe`, `C:\path\to\ets2-country-realism`, `<your_windows_user>`), UTF-8 no-BOM LF hygiene, zero workstation paths, live parser parity (`test_docs_sync.py`), and zero license taint (`audit taint`: `233 files, 0 violations`). | closed |
| T-17-SC | Tampering | Supply chain (`pyproject.toml`, `uv.lock`) | high | mitigate | Zero package installs in Phase 17 (`git diff --name-only efe1ec6..HEAD -- pyproject.toml uv.lock` is empty; pure stdlib + locked `pydantic`). | closed |

*Status: open · closed · open — below medium threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

No accepted risks.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-28 | 16 | 12 | 4 | gsd-security-auditor (ASVS L2) |
| 2026-12-29 | 16 | 16 | 0 | gsd-security-auditor (ASVS L2) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log (if any)
- [x] `threats_open: 0` confirmed (16/16 threats closed at ASVS Level 2)
- [x] `status: verified` set in frontmatter

**Approval:** approved (`threats_open: 0`, all 16 threats verified closed at ASVS Level 2 after `17-REVIEW-FIX.md`)
