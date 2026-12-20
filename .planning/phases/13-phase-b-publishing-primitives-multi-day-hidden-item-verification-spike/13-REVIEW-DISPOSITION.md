---
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
updated: 2026-12-20T20:04:00Z
source: 13-REVIEW.md
counts:
  total: 10
  open: 4
  fixed: 6
  skipped: 0
  deferred: 0
---

# Phase 13: Code Review Finding Dispositions

Recorded from `13-REVIEW.md` and reconciled with `13-REVIEW-FIX.md` (`status: all_fixed`, `6/6` in-scope warnings fixed; `4` out-of-scope info items remain open).

| ID | Severity | Disposition | Source |
|----|----------|-------------|--------|
| WR-01 | warning | fixed | `13-REVIEW-FIX.md` (`2fdfe7a`) — resolved bundled `DEFAULT_BASELINE_REL` in `prepare_steamcmd_upload()` |
| WR-02 | warning | fixed | `13-REVIEW-FIX.md` (`2732e6c`) — case-insensitive username + user-status line scrubbing in `scrub_steamcmd_output()` |
| WR-03 | warning | fixed | `13-REVIEW-FIX.md` (`de356e9`) — reject `--json` with `GITHUB_ACTIONS=true` in `totp` mode |
| WR-04 | warning | fixed | `13-REVIEW-FIX.md` (`95165f6`) — `@model_validator` enforcing `ok=True` proof invariants on `SteamCmdPublishReceipt` |
| WR-05 | warning | fixed | `13-REVIEW-FIX.md` (`8dd24c8`) — finite positive timeout validation in `run_steamcmd_publish()` |
| WR-06 | warning | fixed | `13-REVIEW-FIX.md` (`21c8a96`) — register ephemeral `0600` secret files in `shred_targets` before writing |
| IN-01 | info | open | `13-REVIEW.md` — Unused `edition` parameter in `format_plain_text_changenote()` and unstripped single-asterisk italics |
| IN-02 | info | open | `13-REVIEW.md` — Duplicated `_write_bytes_atomic()` and `_is_dir_junction()` helpers across `publish/` |
| IN-03 | info | open | `13-REVIEW.md` — Unconstrained `SteamCmdPublishReceipt.payload_sha256`/`package_version` fields and unbounded `totp.py` timestamp overflow |
| IN-04 | info | open | `13-REVIEW.md` — Minor CI download retry hardening in `workshop-spike.yml` and redundant file read in `publish/gate.py` |
