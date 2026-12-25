---
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
updated: 2026-12-25T19:55:00Z
source: 13-REVIEW.md
counts:
  total: 10
  open: 0
  fixed: 10
  skipped: 0
  deferred: 0
---

# Phase 13: Code Review Finding Dispositions

Recorded from `13-REVIEW.md`, reconciled with `13-REVIEW-FIX.md` (`6/6` in-scope warnings fixed in Phase 13) and Phase 14.1 (`4/4` info items `IN-01`–`IN-04` fixed; `0` open findings remaining).

| ID | Severity | Disposition | Source |
|----|----------|-------------|--------|
| WR-01 | warning | fixed | `13-REVIEW-FIX.md` (`2fdfe7a`) — resolved bundled `DEFAULT_BASELINE_REL` in `prepare_steamcmd_upload()` |
| WR-02 | warning | fixed | `13-REVIEW-FIX.md` (`2732e6c`) — case-insensitive username + user-status line scrubbing in `scrub_steamcmd_output()` |
| WR-03 | warning | fixed | `13-REVIEW-FIX.md` (`de356e9`) — reject `--json` with `GITHUB_ACTIONS=true` in `totp` mode |
| WR-04 | warning | fixed | `13-REVIEW-FIX.md` (`95165f6`) — `@model_validator` enforcing `ok=True` proof invariants on `SteamCmdPublishReceipt` |
| WR-05 | warning | fixed | `13-REVIEW-FIX.md` (`8dd24c8`) — finite positive timeout validation in `run_steamcmd_publish()` |
| WR-06 | warning | fixed | `13-REVIEW-FIX.md` (`21c8a96`) — register ephemeral `0600` secret files in `shred_targets` before writing |
| IN-01 | info | fixed | `14.1-01` (`03aa378`) — removed unused `edition` parameter from `format_plain_text_changenote()` and added boundary-safe `*italic*` stripping in `publish/vdf.py` |
| IN-02 | info | fixed | `14.1-01` (`4e44ff6`, `03aa378`), `14.1-03` (`963aeed`), `14.1-04` (`a7bda96`) — extracted stdlib-only `publish/_io.py` and consolidated `write_bytes_atomic` / `is_dir_junction` across `vdf`, `ledger`, `local_sync`, and `steamcmd` |
| IN-03 | info | fixed | `14.1-01` (`03aa378`), `14.1-04` (`a7bda96`) — guarded 64-bit TOTP counter overflow in `publish/totp.py` and constrained `SteamCmdPublishReceipt.payload_sha256` (`^[0-9a-f]{64}$`) & `package_version` (`min_length=1`) with upfront fail-fast pre-validation in `publish/steamcmd.py` |
| IN-04 | info | fixed | `14.1-01` (`4e44ff6`), `14.1-04` (`214b685`) — eliminated redundant `fetch_summary.json` double read in `publish/gate.py` via single-read BOM-checked `load_fetch_summary_json()` and bounded SteamCMD `curl` retries (`--retry 3 --retry-delay 5 --max-time 60`) in `.github/workflows/workshop-spike.yml` |
