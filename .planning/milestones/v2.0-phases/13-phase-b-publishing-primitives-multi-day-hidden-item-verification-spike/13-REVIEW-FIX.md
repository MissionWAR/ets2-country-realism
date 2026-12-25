---
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
fixed_at: 2026-12-20T20:03:00Z
review_path: .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-REVIEW.md
iteration: 1
findings_in_scope: 6
fixed: 6
skipped: 0
status: all_fixed
---

# Phase 13: Code Review Fix Report

**Fixed at:** 2026-12-20T20:03:00Z
**Source review:** `.planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-REVIEW.md`
**Iteration:** 1

**Summary:**
- Findings in scope: 6 (`WR-01`–`WR-06`, scope `critical_warning`; 4 `IN-*` items remain out of scope in `13-REVIEW.md`)
- Fixed: 6
- Skipped: 0

## Verification

- **Execution environment:** Main checkout (`workflow.use_worktrees: false` in `.planning/config.json`) on branch `gsd/phase-13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike`.
- **Static analysis & formatting:**
  - `uv run --offline ruff check` — `All checks passed!`
  - `uv run --offline ruff format --check` — `165 files already formatted`
  - `uv run --offline basedpyright` — `0 errors, 0 warnings, 0 notes`
- **Offline test suites:**
  - `uv run --offline python -u -m pytest tests/test_publish_steamcmd.py tests/test_publish_gate.py tests/test_publish_workflow.py tests/test_publish_ledger.py tests/test_workflow_summary.py tests/test_cli_scaffold.py tests/test_docs_sync.py -q --tb=short -m "not live_network and not local_ets2 and not local_promods"` — `170 passed in 85.74s`

## Fixed Issues

### WR-01: `publish steamcmd-prep` silently skips all 1.62 baseline realism and totem invariants when `--baseline-dir` is omitted

**Files modified:** `src/ets2_realism/publish/vdf.py`, `tests/test_publish_steamcmd.py`
**Commit:** `2fdfe7a`
**Status:** fixed
**Applied fix:** Imported `DEFAULT_BASELINE_REL` and `resolve_bundled_path` from `ets2_realism.paths` inside `src/ets2_realism/publish/vdf.py` and resolved `resolved_baseline_dir = resolve_bundled_path(DEFAULT_BASELINE_REL, explicit=baseline_dir)` inside `prepare_steamcmd_upload()` before calling `validate_workshop_package(..., baseline_dir=resolved_baseline_dir, profile="core")`. Added regression test `test_wr01_steamcmd_prep_resolves_bundled_162_baseline_when_baseline_dir_omitted` verifying that mutating `country_id` in `universal/def/country/germany.sui` passes `validate_workshop_package(..., baseline_dir=None)` yet is rejected with `ETS2R-INV-IDENTITY` (and zero VDF written) by both `prepare_steamcmd_upload(..., baseline_dir=None)` (`dir` and `zip` layouts) and CLI `publish steamcmd-prep` when `--baseline-dir` is omitted.

### WR-02: Case-sensitive username scrubbing in `scrub_steamcmd_output()` can leak lowercase-normalized Steam account names into receipts and CI step summaries

**Files modified:** `src/ets2_realism/publish/steamcmd.py`, `tests/test_publish_steamcmd.py`
**Commit:** `2732e6c`
**Status:** fixed
**Applied fix:** Added `_USER_STATUS_NAME_RE` (`(?i)(\b(?:Logging in|for)\s+user\s+['"])[^'"\n]+(['"])`) and optional `case_insensitive_secrets: Iterable[str] = ()` parameter to `scrub_steamcmd_output()` (applied after longest-first exact secret replacement so longer secrets containing the username are never partially redacted), and passed `case_insensitive_secrets=(credentials.username,)` at every `scrub_steamcmd_output()` call site inside `run_steamcmd_publish()`. Added regression test `test_wr02_scrub_steamcmd_output_redacts_case_insensitive_usernames_and_user_status_lines` proving lowercased/uppercased variants of mixed-case `STEAM_USERNAME="Ets2PubBot"` are scrubbed across direct output, `receipt.diagnostics`, serialized receipt JSON, and `render_publish_receipt_step_summary_markdown()`.

### WR-03: `publish steamcmd-run --json` under `GITHUB_ACTIONS=true` mixes `::add-mask::<code>` into stdout, corrupting JSON and risking unmasked TOTP capture

**Files modified:** `src/ets2_realism/cli/publish_cmd.py`, `tests/test_publish_steamcmd.py`
**Commit:** `de356e9`
**Status:** fixed
**Applied fix:** Added a fail-fast guard at the top of `_handle_publish_steamcmd_run()` rejecting `--json` combined with `GITHUB_ACTIONS=true` in `totp` mode with a clear `ValueError` directing callers to read machine-readable JSON from `--receipt-out` so stdout preserves `::add-mask::`, while leaving `config_vdf` mode unaffected. Added regression test `test_wr03_cli_publish_steamcmd_run_rejects_json_with_github_actions_in_totp_mode` confirming exit code `1`, empty stdout, zero subprocess invocations, no receipt written in `totp` mode, and clean JSON output in `config_vdf` mode.

### WR-04: `SteamCmdPublishReceipt` does not validate internal consistency of `ok=True` at deserialization, weakening the `finalize-ledger` trust boundary

**Files modified:** `src/ets2_realism/publish/steamcmd.py`, `tests/test_publish_steamcmd.py`
**Commit:** `95165f6`
**Status:** fixed
**Applied fix:** Added `@model_validator(mode="after")` (`_validate_ok_invariants`) to `SteamCmdPublishReceipt` enforcing that `ok=True` requires `bootstrap_exit_code == 0`, `exit_code == 0`, `success_confirmed is True`, `publishedfileid_confirmed is True`, `vdf_publishedfileid_matched is True`, and `auth_failure_reason is None`. Added parametrized regression test `test_wr04_receipt_rejects_inconsistent_ok_true_on_model_load_and_finalize_ledger` covering all 6 broken invariant cases across direct Pydantic validation, `load_publish_receipt()`, and CLI `publish finalize-ledger --write-state` (confirming exit code `1` and byte-identical `state/published.json`).

### WR-05: `bootstrap_timeout_seconds` and `upload_timeout_seconds` are not validated for finiteness or positivity

**Files modified:** `src/ets2_realism/publish/steamcmd.py`, `tests/test_publish_steamcmd.py`
**Commit:** `8dd24c8`
**Status:** fixed
**Applied fix:** Added `_validate_positive_timeout()` in `src/ets2_realism/publish/steamcmd.py` enforcing non-`bool`, `math.isfinite(value)`, and `value > 0.0`, invoked for both `bootstrap_timeout_seconds` and `upload_timeout_seconds` at the start of `run_steamcmd_publish()` before creating temporary directories, writing credentials, or spawning subprocesses. Added parametrized regression test `test_wr05_run_steamcmd_publish_rejects_non_finite_non_positive_or_bool_timeouts` covering `0.0`, `-1.0`, `-0.001`, `nan`, `inf`, `-inf`, `True`, and `False` across domain API and CLI (`--bootstrap-timeout nan`, `--upload-timeout 0`), confirming zero temp dirs, zero receipts, and zero subprocess calls.

### WR-06: Ephemeral `0600` secret files are registered in `shred_targets` after writing, skipping shredding on mid-write errors

**Files modified:** `src/ets2_realism/publish/steamcmd.py`, `tests/test_publish_steamcmd.py`
**Commit:** `21c8a96`
**Status:** fixed
**Applied fix:** Moved `shred_targets.extend([xdg_cfg_path, legacy_cfg_path])` immediately before `_write_secret_file_0600(xdg_cfg_path, ...)` and `shred_targets.append(runscript_path)` immediately before `_write_secret_file_0600(runscript_path, ...)` inside `run_steamcmd_publish()`, relying on `secure_shred_file()`'s clean no-op on non-existent files. Added regression test `test_wr06_secret_files_registered_for_shredding_before_write_on_chmod_failure` verifying via `os.chmod` fault injection and `Path.unlink` spying that both `config.vdf` copies and `upload.runscript` are overwritten with all-zero bytes prior to unlink even when `chmod(0o600)` raises `OSError`.

---

_Fixed: 2026-12-20T20:03:00Z_
_Fixer: the agent (gsd-code-fixer)_
_Iteration: 1_
