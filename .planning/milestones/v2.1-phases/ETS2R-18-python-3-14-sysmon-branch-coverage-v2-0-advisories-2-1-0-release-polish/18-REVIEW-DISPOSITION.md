---
phase: 18
review: 18-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "`_MD_ITALIC_ASTERISK_RE` corrupts hyphen-bounded wildcard globs in changenotes"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "Non-existent symbol `probe_workshop_item_updated` documented in `docs/ARCHITECTURE.md`"
  - id: IN-01
    severity: info
    disposition: fixed
    title: "Phantom requirement — private 1-line `_is_dir_junction` compatibility wrappers retained after Python <3.12 fallback removal"
  - id: IN-02
    severity: info
    disposition: fixed
    title: "`format_plain_text_changenote` unconditionally removes `**`, stripping recursive globstars (`**/*.sii`)"
  - id: IN-03
    severity: info
    disposition: fixed
    title: "Duplicated 27-line standalone wheel smoke bash block across `quality` and `compat-py312` in `ci.yml`"
open: 0
total: 5
recorded: 2026-12-29T15:33:04.627Z
---

# Phase 18: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | fixed | 18-REVIEW-FIX.md |
| WR-02 | warning | fixed | 18-REVIEW-FIX.md |
| IN-01 | info | fixed | 18-REVIEW-FIX.md |
| IN-02 | info | fixed | 18-REVIEW-FIX.md |
| IN-03 | info | fixed | 18-REVIEW-FIX.md |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
This ledger is advisory and never blocks phase progression. Run `/gsd-code-review 18 --fix` to address open findings.
