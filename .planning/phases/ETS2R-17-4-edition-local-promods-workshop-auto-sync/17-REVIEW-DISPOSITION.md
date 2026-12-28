---
phase: 17
review: 17-REVIEW.md
titles: json
findings:
  - id: CR-01
    severity: critical
    disposition: fixed
    title: "Uncaught `ProtectedPayloadError`, `UnsupportedCompressionError`, and `zlib.error` from `build_promods_edition()` crash `publish local-sync` and break Core-vs-ProMods isolation"
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "`restamp_promods_manifest_version()` fails to reject backslashes (`\\`), risking SII string-literal escape corruption on disk"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "Post-upload exceptions in `run_local_promods_sync()` discard live `SteamCmdPublishReceipt`, mismatch `countries_patched` bounds, and leave final ledger write unguarded"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "`_scrub_sensitive_text()` stops at the first whitespace character, leaking spaced Windows/POSIX paths (including default ETS2 `mod/` paths and multi-word usernames)"
  - id: WR-04
    severity: warning
    disposition: fixed
    title: "`scripts/local_workshop_sync.ps1` forwards unnormalized mixed/uppercase enum values (`-SyncScope`, `-TargetEdition`, `-Layout`) to case-sensitive Python `argparse`"
  - id: WR-05
    severity: warning
    disposition: fixed
    title: "Explicit PowerShell `-$Switch:$false` overrides fail to take precedence over JSON booleans in `scripts/local_workshop_sync.ps1`"
  - id: IN-01
    severity: info
    disposition: fixed
    title: "`ProModsSyncConfig` vs `run_local_promods_sync()` default/naming divergence and 518-line monolithic function"
  - id: IN-02
    severity: info
    disposition: fixed
    title: "`assert_promods_state_isolated()` does not refuse the other 3 Core allowlisted Git files"
open: 0
total: 8
recorded: 2026-12-28T20:58:31.031Z
---

# Phase 17: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| CR-01 | critical | fixed | 17-REVIEW-FIX.md |
| WR-01 | warning | fixed | 17-REVIEW-FIX.md |
| WR-02 | warning | fixed | 17-REVIEW-FIX.md |
| WR-03 | warning | fixed | 17-REVIEW-FIX.md |
| WR-04 | warning | fixed | 17-REVIEW-FIX.md |
| WR-05 | warning | fixed | 17-REVIEW-FIX.md |
| IN-01 | info | fixed | 17-REVIEW-FIX.md |
| IN-02 | info | fixed | 17-REVIEW-FIX.md |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
This ledger is advisory and never blocks phase progression. Run `/gsd-code-review 17 --fix` to address open findings.
