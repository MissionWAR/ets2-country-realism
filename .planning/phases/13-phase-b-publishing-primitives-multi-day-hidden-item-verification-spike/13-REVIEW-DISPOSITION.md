---
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
updated: 2026-12-20T18:15:00Z
source: 13-REVIEW.md
counts:
  total: 10
  open: 10
  fixed: 0
  skipped: 0
  deferred: 0
---

# Phase 13: Code Review Finding Dispositions

Recorded from `13-REVIEW.md` (`status: issues_found`, `0 critical`, `6 warning`, `4 info`).
Update any row to `deferred` with a rationale or run `/gsd-code-review 13 --fix` to apply fixes.

| ID | Severity | Disposition | Source |
|----|----------|-------------|--------|
| WR-01 | warning | open | `13-REVIEW.md` — `publish steamcmd-prep` silently skips all 1.62 baseline realism and totem invariants when `--baseline-dir` is omitted |
| WR-02 | warning | open | `13-REVIEW.md` — Case-sensitive username scrubbing in `scrub_steamcmd_output()` can leak lowercase-normalized Steam account names into receipts and CI step summaries |
| WR-03 | warning | open | `13-REVIEW.md` — `publish steamcmd-run --json` under `GITHUB_ACTIONS=true` mixes `::add-mask::<code>` into stdout, corrupting JSON and risking unmasked TOTP capture |
| WR-04 | warning | open | `13-REVIEW.md` — `SteamCmdPublishReceipt` does not validate internal consistency of `ok=True` at deserialization, weakening the `finalize-ledger` trust boundary |
| WR-05 | warning | open | `13-REVIEW.md` — `bootstrap_timeout_seconds` and `upload_timeout_seconds` are not validated for finiteness or positivity |
| WR-06 | warning | open | `13-REVIEW.md` — Ephemeral `0600` secret files are registered in `shred_targets` after writing, skipping shredding on mid-write errors |
| IN-01 | info | open | `13-REVIEW.md` — Unused `edition` parameter in `format_plain_text_changenote()` and unstripped single-asterisk italics |
| IN-02 | info | open | `13-REVIEW.md` — Duplicated `_write_bytes_atomic()` and `_is_dir_junction()` helpers across `publish/` |
| IN-03 | info | open | `13-REVIEW.md` — Unconstrained `SteamCmdPublishReceipt.payload_sha256`/`package_version` fields and unbounded `totp.py` timestamp overflow |
| IN-04 | info | open | `13-REVIEW.md` — Minor CI download retry hardening in `workshop-spike.yml` and redundant file read in `publish/gate.py` |
