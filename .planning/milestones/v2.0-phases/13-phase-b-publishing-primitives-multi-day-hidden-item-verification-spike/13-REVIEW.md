---
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
reviewed: 2026-12-20T18:10:00Z
depth: deep
files_reviewed: 17
files_reviewed_list:
  - src/ets2_realism/publish/totp.py
  - src/ets2_realism/publish/vdf.py
  - src/ets2_realism/publish/gate.py
  - src/ets2_realism/publish/steamcmd.py
  - src/ets2_realism/publish/release.py
  - src/ets2_realism/publish/ledger.py
  - src/ets2_realism/publish/workflow_summary.py
  - src/ets2_realism/publish/__init__.py
  - src/ets2_realism/cli/publish_cmd.py
  - .github/workflows/workshop-spike.yml
  - docs/WORKSHOP_PUBLISHING.md
  - docs/CLI_REFERENCE.md
  - tests/test_publish_steamcmd.py
  - tests/test_publish_gate.py
  - tests/test_publish_release.py
  - tests/test_publish_workflow.py
  - tests/test_workflow_summary.py
findings:
  critical: 0
  warning: 6
  info: 4
  total: 10
  necessity: 0
status: issues_found
---

# Phase 13: Code Review Report

**Reviewed:** 2026-12-20T18:10:00Z
**Depth:** deep
**Files Reviewed:** 17
**Status:** issues_found

## Summary

Deep adversarial review of all 17 Phase 13 source, CLI, GitHub Actions workflow, documentation, and test files against locked decisions `D-01`–`D-12`, AST DAG boundaries, cross-module call chains (`publish/` → `validate/`, `normalize/`, `cli/`, and `fetch/` schema parity), CI/CD security patterns, and necessity criteria.

Overall implementation quality and security discipline are strong: zero new PyPI dependencies, strict AST DAG isolation (`publish/` never imports `fetch/`, `merge/`, `audit/`, `httpx`, or `openpyxl`), clean 2-job secret isolation in `.github/workflows/workshop-spike.yml` (40-char SHA-pinned actions, dormant cron, zero `${{ }}` inside `run:`, zero inline Python, `persist-credentials: false`, zero Git writes), RFC 6238-verified Steam Guard TOTP with boundary wait, strict 4-key VDF generation outside `contentfolder`, symlink/junction rejection during staging, and thorough offline test suites.

No **Critical (BLOCKER)** defects were found. However, cross-file analysis surfaced **6 Warnings** that should be fixed before Phase 14 cutover:
1. `publish steamcmd-prep` silently skips all 1.62 baseline realism and totem invariants whenever `--baseline-dir` is omitted (contradicting CLI help, `docs/CLI_REFERENCE.md`, and `.github/workflows/workshop-spike.yml`).
2. `scrub_steamcmd_output()` matches `STEAM_USERNAME` case-sensitively, allowing SteamCMD's lowercase-normalized account name in `Logging in user '...'` / `for user '...'` diagnostics to leak into uploaded receipts and step summaries.
3. Combining `publish steamcmd-run --json` with `GITHUB_ACTIONS=true` writes `::add-mask::<code>` onto the same `stdout` stream as JSON, corrupting JSON output and risking unmasked TOTP capture if stdout is redirected.
4. `SteamCmdPublishReceipt` does not validate internal consistency of `ok=True` against its proof fields at deserialization, allowing inconsistent JSON receipts to advance `state/published.json` in `finalize_published_ledger()`.
5. `--bootstrap-timeout` and `--upload-timeout` are not validated for finiteness or positivity (passing `NaN` or `<= 0` corrupts/disables subprocess timeouts).
6. Ephemeral `0600` credential files are added to `shred_targets` *after* `_write_secret_file_0600()` returns, skipping zero-byte shredding if a partial write or `chmod` fails.

Additionally, **4 Info** items note minor code-quality and reliability improvements. Necessity review found zero provably unnecessary guards (`necessity: 0`).

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: `publish steamcmd-prep` silently skips all 1.62 baseline realism and totem invariants when `--baseline-dir` is omitted

**Classification:** WARNING
**File:** `src/ets2_realism/publish/vdf.py:450-477` (also `src/ets2_realism/cli/publish_cmd.py:255-264`, `.github/workflows/workshop-spike.yml:155-165`, `docs/CLI_REFERENCE.md:677`)
**Issue:** `publish steamcmd-prep` registers `--baseline-dir` via `add_baseline_dir_arg()` with `default=None` and help text `"Directory containing clean-room ETS2 baseline JSON files (default: bundled)."` (and `docs/CLI_REFERENCE.md:677` documents `None (bundled data/baselines/ets2_1.62_def)`). However, unlike `validate workshop` (`src/ets2_realism/cli/validate_cmd.py:52-58`) and `run_phase_a_release()` (`src/ets2_realism/publish/release.py:140`), neither `_handle_publish_steamcmd_prep()` nor `prepare_steamcmd_upload()` calls `resolve_bundled_path(DEFAULT_BASELINE_REL, explicit=baseline_dir)`. Passing `baseline_dir=None` directly to `validate_workshop_package()` causes `_load_optional_baselines(None)` (`src/ets2_realism/validate/workshop.py:65-66`) to return `(None, None, None, None)`, which skips **both** `validate_core_realism_invariants()` and `validate_totem_invariants()` in `src/ets2_realism/validate/_contents.py:615-635` and relaxes localized description checks. In `.github/workflows/workshop-spike.yml:155-165`, `steamcmd-prep` omits `--baseline-dir`, so `--layout zip` re-packing into `universal.zip` is never checked against 1.62 baseline or totem invariants.
**Fix:** Resolve the bundled baseline inside `prepare_steamcmd_upload()` before calling `validate_workshop_package()`:
```python
from ets2_realism.paths import DEFAULT_BASELINE_REL, resolve_bundled_path

resolved_baseline_dir = resolve_bundled_path(DEFAULT_BASELINE_REL, explicit=baseline_dir)
report = validate_workshop_package(
    resolved_contentfolder,
    baseline_dir=resolved_baseline_dir,
    profile="core",
)
```
Add a regression test verifying that `publish steamcmd-prep` without `--baseline-dir` rejects a payload violating a baseline-only 1.62 invariant (such as altered Kaliningrad/totem data).

### WR-02: Case-sensitive username scrubbing in `scrub_steamcmd_output()` can leak lowercase-normalized Steam account names into receipts and CI step summaries

**Classification:** WARNING
**File:** `src/ets2_realism/publish/steamcmd.py:261-285` (and lines `67`, `77`, `485`)
**Issue:** `scrub_steamcmd_output()` performs only exact case-sensitive string replacement (`scrubbed.replace(secret, REDACTED_TOKEN)` at line `274`). Steam account names are case-insensitive, and SteamCMD routinely normalizes usernames to lowercase in log lines such as `Logging in user 'mypublisherbot' to Steam Public...OK` and `Cached credentials not found for user 'mypublisherbot'`. Both `^\s*Logging in user\b` (line `67`) and `\bCached credentials not found\b` (line `77`) are allowlisted by `_ALLOWLISTED_DIAGNOSTIC_RE`. If `STEAM_USERNAME` is configured with any uppercase characters (e.g., `MyPublisherBot`), the lowercase username is not scrubbed, survives allowlist extraction, and is persisted in `dist/receipts/workshop-spike-receipt.json`, uploaded as a CI artifact, and rendered into `$GITHUB_STEP_SUMMARY`, violating D-03's account-name scrubbing guarantee.
**Fix:** Unconditionally scrub quoted usernames in SteamCMD user-status messages and optionally scrub username tokens case-insensitively in `scrub_steamcmd_output()`:
```python
_USER_STATUS_NAME_RE: Final[re.Pattern[str]] = re.compile(
    r"(?i)(\b(?:Logging in|for)\s+user\s+['\"])[^'\"\n]+(['\"])"
)
# Inside scrub_steamcmd_output():
scrubbed = _USER_STATUS_NAME_RE.sub(rf"\1{REDACTED_TOKEN}\2", scrubbed)
```
Add a test with mixed-case `STEAM_USERNAME="Ets2PubBot"` and SteamCMD output `Logging in user 'ets2pubbot' to Steam Public...OK` proving `'ets2pubbot'` never appears in `diagnostics` or serialized receipt JSON.

### WR-03: `publish steamcmd-run --json` under `GITHUB_ACTIONS=true` mixes `::add-mask::<code>` into stdout, corrupting JSON and risking unmasked TOTP capture

**Classification:** WARNING
**File:** `src/ets2_realism/cli/publish_cmd.py:296-302, 327-328`
**Issue:** When `GITHUB_ACTIONS=true` and `auth_mode == "totp"`, `_handle_publish_steamcmd_run()` writes `f"::add-mask::{code}\n"` to `sys.stdout` (line `299`). When `--json` is also passed, `serialize_receipt_bytes(receipt)` is written to the same `sys.stdout` (line `328`). This produces malformed output (`::add-mask::PV9M4\n{...}`) that breaks any JSON parser consuming stdout. More importantly, if a workflow redirects or captures `--json` output (e.g., `RESULT=$(ets2-realism publish steamcmd-run ... --json)` or `> out.json`), the GitHub Actions runner never sees the `::add-mask::` command on the live log stream, leaving the raw 5-character TOTP code unmasked inside the captured output.
**Fix:** Reject combining `--json` with `GITHUB_ACTIONS=true` in `totp` mode (since `--receipt-out` is already required and persists canonical JSON cleanly without capturing stdout):
```python
in_github_actions = os.environ.get("GITHUB_ACTIONS", "").strip().lower() == "true"
if in_github_actions and as_json and auth_mode == "totp":
    raise ValueError(
        "--json cannot be combined with GITHUB_ACTIONS=true in totp mode "
        "(read machine-readable JSON from --receipt-out so stdout preserves ::add-mask::)"
    )
```

### WR-04: `SteamCmdPublishReceipt` does not validate internal consistency of `ok=True` at deserialization, weakening the `finalize-ledger` trust boundary

**Classification:** WARNING
**File:** `src/ets2_realism/publish/steamcmd.py:155-177` (consumed at `src/ets2_realism/publish/ledger.py:253-305`)
**Issue:** `SteamCmdPublishReceipt` is deserialized from untrusted/on-disk JSON by `load_publish_receipt()` (`steamcmd.py:409-419`) and trusted by `finalize_published_ledger()` (`ledger.py:287`) to advance `state/published.json` and promote `CHANGELOG_{EDITION}.md` solely based on `receipt.ok`. Unlike `evaluate_publish_anomaly_gate()`, which rejects inconsistent `ValidationReport` JSONs (`gate.py:371-376`), `SteamCmdPublishReceipt` has no `@model_validator` checking that `ok=True` implies `bootstrap_exit_code == 0`, `exit_code == 0`, `success_confirmed is True`, `publishedfileid_confirmed is True`, `vdf_publishedfileid_matched is True`, and `auth_failure_reason is None`. A corrupted or hand-edited JSON receipt with `{"ok": true, "exit_code": 5, "success_confirmed": false, ...}` is accepted and advances the published ledger.
**Fix:** Add a `@model_validator(mode="after")` on `SteamCmdPublishReceipt`:
```python
@model_validator(mode="after")
def _validate_ok_invariants(self) -> SteamCmdPublishReceipt:
    if self.ok and (
        self.bootstrap_exit_code != 0
        or self.exit_code != 0
        or not self.success_confirmed
        or not self.publishedfileid_confirmed
        or not self.vdf_publishedfileid_matched
        or self.auth_failure_reason is not None
    ):
        raise ValueError(
            "SteamCmdPublishReceipt with ok=True requires zero exit codes, "
            "all proof flags True, and auth_failure_reason=None"
        )
    return self
```

### WR-05: `bootstrap_timeout_seconds` and `upload_timeout_seconds` are not validated for finiteness or positivity

**Classification:** WARNING
**File:** `src/ets2_realism/publish/steamcmd.py:465-485` (and `src/ets2_realism/cli/publish_cmd.py:283-284, 757-770`)
**Issue:** Neither `run_steamcmd_publish()` nor `_handle_publish_steamcmd_run()` validates `bootstrap_timeout_seconds` or `upload_timeout_seconds` (unlike `fetch --timeout` and `audit osm-speeds --timeout`, which enforce finite `> 0.0`). Passing `NaN` bypasses CPython's `subprocess.Popen.communicate()` deadline comparison (`remaining <= 0` evaluates `False` for `NaN`), potentially allowing an unbounded hang; passing `<= 0.0` or `bool` fails only after creating `work_dir` and staging `0600` credential files rather than failing fast upfront.
**Fix:** Validate both timeout parameters at the start of `run_steamcmd_publish()` before creating temporary directories or writing credentials:
```python
def _validate_positive_timeout(value: float, *, field_name: str) -> float:
    if isinstance(value, bool) or not math.isfinite(value) or value <= 0.0:
        raise ValueError(f"{field_name} must be finite and > 0.0, got {value!r}")
    return float(value)
```

### WR-06: Ephemeral `0600` secret files are registered in `shred_targets` after writing, skipping shredding on mid-write errors

**Classification:** WARNING
**File:** `src/ets2_realism/publish/steamcmd.py:541-543, 646-648`
**Issue:** In `run_steamcmd_publish()`, `xdg_cfg_path` and `legacy_cfg_path` are written by `_write_secret_file_0600()` on lines `541-542` *before* `shred_targets.extend([xdg_cfg_path, legacy_cfg_path])` on line `543`, and `runscript_path` is written on line `647` *before* `shred_targets.append(runscript_path)` on line `648`. If the second write, `os.chmod(path, 0o600)`, or an interrupt raises after credential bytes hit disk, the `finally:` block skips `secure_shred_file()` for those files and only unlinks them via `shutil.rmtree(work_dir)`.
**Fix:** Register each secret path in `shred_targets` *before* calling `_write_secret_file_0600()` (since `secure_shred_file()` already cleanly no-ops on non-existent files):
```python
shred_targets.extend([xdg_cfg_path, legacy_cfg_path])
_write_secret_file_0600(xdg_cfg_path, config_vdf_bytes)
_write_secret_file_0600(legacy_cfg_path, config_vdf_bytes)
```
And similarly `shred_targets.append(runscript_path)` immediately before `_write_secret_file_0600(runscript_path, ...)`.

## Info

### IN-01: Unused `edition` parameter in `format_plain_text_changenote()` and unstripped single-asterisk italics

**Classification:** INFO
**File:** `src/ets2_realism/publish/vdf.py:155-179`
**Issue:** `format_plain_text_changenote()` declares `edition: Season | None = None` and immediately discards it with `_ = edition` (line `161`). Additionally, while `**bold**` and `__bold__` are stripped, single-asterisk `*italic*` spans (mentioned in D-06) are left untouched if introduced in future changelogs.
**Fix:** Remove the unused `edition` parameter (or document its intended future use), and optionally add an inline `*italic*` stripping regex that preserves leading bullet lists.

### IN-02: Duplicated `_write_bytes_atomic()` and `_is_dir_junction()` helpers across `publish/`

**Classification:** INFO
**File:** `src/ets2_realism/publish/vdf.py:236-253, 344-346` (also `src/ets2_realism/publish/ledger.py:93-95, 194-211`, `src/ets2_realism/publish/steamcmd.py:372-389`)
**Issue:** `_write_bytes_atomic()` is copied verbatim across `vdf.py`, `ledger.py`, and `steamcmd.py` (in addition to `cli/_common.py`), and `_is_dir_junction()` is duplicated in `vdf.py` and `ledger.py` (in addition to `validate/workshop.py`), increasing maintenance drift risk.
**Fix:** Extract a small internal `src/ets2_realism/publish/_io.py` utility module shared by `vdf.py`, `ledger.py`, and `steamcmd.py` (keeping `os.replace` monkeypatch compatibility in `tests/test_publish_gate.py:2038`).

### IN-03: Unconstrained `SteamCmdPublishReceipt.payload_sha256`/`package_version` fields and unbounded `totp.py` timestamp overflow

**Classification:** INFO
**File:** `src/ets2_realism/publish/steamcmd.py:175-176`, `src/ets2_realism/publish/totp.py:61-64, 82`
**Issue:** Unlike `PreparedSteamCmdUpload.universal_zip_sha256` and `PublishedEditionState.payload_sha256`, `SteamCmdPublishReceipt.payload_sha256` has no `pattern=r"^[0-9a-f]{64}$"` constraint and `package_version` has no `min_length=1`, allowing malformed CLI `--payload-sha256` / `--package-version` arguments to pass silently until `finalize-ledger`. Separately, `_validate_timestamp()` in `totp.py` allows finite floats whose `counter = int(ts) // 30` exceeds `2**64 - 1`, raising `struct.error` instead of `ValueError`.
**Fix:** Constrain `payload_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")` and `package_version: str | None = Field(default=None, min_length=1)` on `SteamCmdPublishReceipt`, and check `int(ts) // STEAM_TOTP_PERIOD_SECONDS < (1 << 64)` in `_validate_timestamp()`.

### IN-04: Minor CI download retry hardening in `workshop-spike.yml` and redundant file read in `publish/gate.py`

**Classification:** INFO
**File:** `.github/workflows/workshop-spike.yml:138`, `src/ets2_realism/publish/gate.py:456-457`
**Issue:** `curl -fsSL` in `.github/workflows/workshop-spike.yml:138` omits `--retry` and `--max-time`, making multi-day spike runs slightly more susceptible to transient Valve CDN timeouts. In `src/ets2_realism/publish/gate.py:456-457`, `evaluate_publish_anomaly_gate_from_paths()` reads `fetch_summary_path` twice (once via `_read_utf8_no_bom()` to check BOM, then again inside `load_fetch_summary_json()`).
**Fix:** Add `--retry 3 --retry-delay 5 --max-time 60` to the `curl` invocation in `.github/workflows/workshop-spike.yml:138`, and either parse the already-read text in `gate.py` or perform the UTF-8 no-BOM check inside `load_fetch_summary_json()`.

---

_Reviewed: 2026-12-20T18:10:00Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_
