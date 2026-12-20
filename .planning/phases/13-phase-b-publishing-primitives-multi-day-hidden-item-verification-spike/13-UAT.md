---
status: testing
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
source: [13-VERIFICATION.md]
started: 2026-12-20T18:15:00Z
updated: 2026-12-20T18:15:00Z
---

## Current Test

number: 1
name: Optional maintainer-gated multi-day (>= 2-3 consecutive days) hidden-item (`visibility: 2`) cloud spike via `.github/workflows/workshop-spike.yml` (`environment: workshop-sandbox`) — OR explicit D-12 decision to stay on the zero-secret local Friday upload workflow
expected: |
  If executing the cloud spike prior to Phase 14: Day-1 run confirms Valve Linux `steamcmd_linux.tar.gz` stdout format (`Committing update...Success.` + non-command-echo `publishedfileid` parity per Assumption A1); >= 2-3 consecutive daily runs succeed with zero auth token rot and zero secret leakage in logs/receipts (`dist/receipts/workshop-spike-receipt.json` has `ok: true`); and the hidden (`visibility: 2`) Steam Workshop item's title, description, preview artwork, and visibility remain untouched by the strict 4-key update VDF. Alternatively, per D-12, maintainer may explicitly elect to remain local-only without configuring cloud secrets.
awaiting: user response

## Tests

### 1. Optional maintainer-gated multi-day (>= 2-3 consecutive days) hidden-item (`visibility: 2`) cloud spike via `.github/workflows/workshop-spike.yml` (`environment: workshop-sandbox`) — OR explicit D-12 decision to stay on the zero-secret local Friday upload workflow
expected: If executing the cloud spike prior to Phase 14: Day-1 run confirms Valve Linux `steamcmd_linux.tar.gz` stdout format (`Committing update...Success.` + non-command-echo `publishedfileid` parity per Assumption A1); >= 2-3 consecutive daily runs succeed with zero auth token rot and zero secret leakage in logs/receipts (`dist/receipts/workshop-spike-receipt.json` has `ok: true`); and the hidden (`visibility: 2`) Steam Workshop item's title, description, preview artwork, and visibility remain untouched by the strict 4-key update VDF. Alternatively, per D-12, maintainer may explicitly elect to remain local-only without configuring cloud secrets.
result: [pending]

### 2. ETS2 1.62+ runtime loading check of the subscribed hidden (`visibility: 2`) test Workshop item (required prior to Phase 14 cutover if cloud publishing is pursued)
expected: Subscribing to the hidden test item in Steam, enabling it in ETS2 1.62+ Mod Manager, and loading into the truck cabin produces 0 `[unit]` errors and 0 `[mods]` errors in `game.log.txt`.
result: [pending]

### 3. SCS Workshop Uploader (`421800`) GUI re-adoption check after backing up `<Documents>\SCS Workshop Uploader\mod_items_data.sii` (required prior to Phase 14 cutover if cloud publishing is pursued)
expected: After backing up `mod_items_data.sii` to `mod_items_data.sii.bak` (protecting live Workshop mappings on account `76561198446171414`), temporarily clearing `mod_items_data.sii`, and launching SCS Workshop Uploader (`421800`), the GUI cleanly re-adopts the hidden test item without creating a duplicate item, and restoring `mod_items_data.sii.bak` restores all existing live item mappings.
result: [pending]

## Summary

total: 3
passed: 0
issues: 0
pending: 3
skipped: 0
blocked: 0

## Gaps
