---
phase: 17-4-edition-local-promods-workshop-auto-sync
recorded: 2026-12-28T01:48:00Z
review: 17-REVIEW.md
titles_encoding: json
titles:
  CR-01: "Uncaught `ProtectedPayloadError`, `UnsupportedCompressionError`, and `zlib.error` from `build_promods_edition()` crash `publish local-sync` and break Core-vs-ProMods isolation"
  WR-01: "`restamp_promods_manifest_version()` fails to reject backslashes (`\\`), risking SII string-literal escape corruption on disk"
  WR-02: "Post-upload exceptions in `run_local_promods_sync()` discard live `SteamCmdPublishReceipt`, mismatch `countries_patched` bounds, and leave final ledger write unguarded"
  WR-03: "`_scrub_sensitive_text()` stops at the first whitespace character, leaking spaced Windows/POSIX paths (including default ETS2 `mod/` paths and multi-word usernames)"
  WR-04: "`scripts/local_workshop_sync.ps1` forwards unnormalized mixed/uppercase enum values (`-SyncScope`, `-TargetEdition`, `-Layout`) to case-sensitive Python `argparse`"
  WR-05: "Explicit PowerShell `-$Switch:$false` overrides fail to take precedence over JSON booleans in `scripts/local_workshop_sync.ps1`"
  IN-01: "`ProModsSyncConfig` vs `run_local_promods_sync()` default/naming divergence and 518-line monolithic function"
  IN-02: "`assert_promods_state_isolated()` does not refuse the other 3 Core allowlisted Git files"
severity:
  CR-01: critical
  WR-01: warning
  WR-02: warning
  WR-03: warning
  WR-04: warning
  WR-05: warning
  IN-01: info
  IN-02: info
open: 8
total: 8
---

# Phase 17: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| CR-01 | critical | open | 17-REVIEW.md |
| WR-01 | warning | open | 17-REVIEW.md |
| WR-02 | warning | open | 17-REVIEW.md |
| WR-03 | warning | open | 17-REVIEW.md |
| WR-04 | warning | open | 17-REVIEW.md |
| WR-05 | warning | open | 17-REVIEW.md |
| IN-01 | info | open | 17-REVIEW.md |
| IN-02 | info | open | 17-REVIEW.md |

Dispositions: `open` (untriaged — default), `fixed` (reconciled from REVIEW-FIX.md), `skipped` (reconciled from REVIEW-FIX.md), `deferred` (set by hand, with reason in Source).
This ledger is advisory and never blocks phase progression. Run `/gsd-code-review 17 --fix` to address open findings.
