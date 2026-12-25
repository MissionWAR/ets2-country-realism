---
status: complete
phase: ETS2R-14-live-friday-phase-b-auto-publish-cutover-fallback-hardening
source: [14-01-SUMMARY.md, 14-02-SUMMARY.md, 14-03-SUMMARY.md, 14-04-SUMMARY.md, 14-05-SUMMARY.md]
started: 2026-12-25T01:54:38Z
updated: 2026-12-25T02:17:24.971Z
---

## Current Test

[testing complete]

## Tests

### 1. 4-Job Opt-In Friday 06:00 UTC Workflow Topology & Secret Isolation
expected: .github/workflows/phase-a-release.yml implements the secret-isolated 4-job opt-in Friday 06:00 UTC Phase A->B pipeline (build-and-validate -> publish-workshop-summer -> publish-workshop-winter -> finalize-release) with top-level read-only permissions, concurrency guard, and step-scoped Steam secrets. [Coverage note: surfaced as human checkpoint because 14-04-SUMMARY.md D1 used verification[].kind="contract" instead of the schema enum; underlying tests in tests/test_publish_workflow.py passed.]
result: pass

### 2. Finalize-Release Reconciliation, Gate Guard, Fallback PR & Alert Issue
expected: finalize-release gathers 0/1/2 per-edition receipts via pattern: workshop-receipt-* and merge-multiple: true, publishes rolling snapshots-latest when gate passes, guards publish finalize-ledger --write-state on GATE_ALLOWED == 'true' first before branching between Cloud Phase B receipts and --phase-a-handoff, upserts the persistent release/phase-a-weekly PR via --body-file, and upserts/auto-closes the deduplicated workshop-publish-alert issue via native gh CLI. [Coverage note: surfaced because 14-04-SUMMARY.md D2 used verification[].kind="contract"; underlying test in tests/test_publish_workflow.py passed.]
result: pass

### 3. Safe Dispatch Normalization, Action Pins & Dormant Workshop Spike
expected: Safe schedule vs workflow_dispatch normalization (dry_run default true, target_edition all|summer|winter, force_publish_override default false) with zero ${{ }} in run:, 40-char SHA Action pins, UTF-8 no-BOM LF with trailing LF, zero inline Python, zero third-party SteamCMD/PR/issue Actions or Docker, zero license taint, and dormant .github/workflows/workshop-spike.yml untouched. [Coverage note: surfaced because 14-04-SUMMARY.md D3 used verification[].kind="contract"; underlying tests in tests/test_publish_workflow.py passed.]
result: pass

### 4. CLI Reference Live Parser Parity & Link Hygiene
expected: docs/CLI_REFERENCE.md matches live build_parser() 100% across all 7 publish subcommands (including all 19 publish local-sync flags) and every Phase 14 flag/env var with UTF-8 no-BOM LF hygiene, zero stale tokens, and valid relative links. [Coverage note: surfaced because 14-05-SUMMARY.md D1 used verification[].kind="contract"; underlying tests in tests/test_docs_sync.py passed.]
result: pass

### 5. Workshop Publishing Runbook Local-First & Task Scheduler Guide
expected: docs/WORKSHOP_PUBLISHING.md preserves local-first ordering and mandatory mod_items_data.sii backup warning while documenting 1-command publish local-sync + cached_login, scripts/local_workshop_sync.{ps1,cmd}, gitignored scripts/local_workshop_sync.local.json, same-user Windows Task Scheduler (never SYSTEM, Start in = SteamCMD dir, -NoPause), opt-in Cloud Phase B (vars.ENABLE_CLOUD_PHASE_B, workshop-summer/winter, workshop-publish-alert), and primary account 76561198446171414 protection. [Coverage note: surfaced because 14-05-SUMMARY.md D2 used verification[].kind="contract"; underlying test in tests/test_publish_workflow.py passed.]
result: pass

### 6. Architecture Guide Synchronization & Zero-Taint Hygiene
expected: docs/ARCHITECTURE.md documents the 4-job opt-in Phase A->B pipeline, publish/local_sync.py, cached_login, workshop-publish-alert lifecycle, and dormant workshop-spike.yml with zero stale tokens or license taint. [Coverage note: surfaced because 14-05-SUMMARY.md D3 used verification[].kind="contract"; underlying tests in tests/test_docs_sync.py passed.]
result: pass

### 7. Cross-Cutting Publish Subcommand, AST Purity & Barrel Contracts
expected: Cross-cutting contract tests enforce all 7 publish subcommands, full publish/ AST no-print/logging purity, Phase 14 runbook tokens, and RUF022 publish/__init__.py barrel exports. [Coverage note: surfaced because 14-05-SUMMARY.md D4 used verification[].kind="contract"; underlying tests in tests/test_publish_gate.py and tests/test_workflow_summary.py passed.]
result: pass

### 8. publish/gate.py overrides Core fetch/price anomalies into overridden_anomaly_reasons when allow_core_anomalies=True while preserving Phase 13 default behavior when allow_core_anomalies=False
expected: publish/gate.py overrides Core fetch/price anomalies into overridden_anomaly_reasons when allow_core_anomalies=True while preserving Phase 13 default behavior when allow_core_anomalies=False
result: pass
source: automated
coverage_id: 14-01:D1

### 9. publish/gate.py never bypasses Offline SCS Workshop Validator errors/warnings (00001-00010, WARN 00001/00002), ETS2R-INV-LICENSE-TAINT, missing validation reports, or release_summary validation_ok=False even when allow_core_anomalies=True
expected: publish/gate.py never bypasses Offline SCS Workshop Validator errors/warnings (00001-00010, WARN 00001/00002), ETS2R-INV-LICENSE-TAINT, missing validation reports, or release_summary validation_ok=False even when allow_core_anomalies=True
result: pass
source: automated
coverage_id: 14-01:D2

### 10. publish/steamcmd.py supports passwordless cached_login mode rejecting secret fields without echoing, preserving native HOME/XDG_DATA_HOME cache, propagating working_dir as cwd, shredding 0600 runscripts, and emitting steamcmd.exe +login refresh guidance on expired cache without leaking literal usernames
expected: publish/steamcmd.py supports passwordless cached_login mode rejecting secret fields without echoing, preserving native HOME/XDG_DATA_HOME cache, propagating working_dir as cwd, shredding 0600 runscripts, and emitting steamcmd.exe +login refresh guidance on expired cache without leaking literal usernames
result: pass
source: automated
coverage_id: 14-01:D3

### 11. publish/steamcmd.py preserves backward compatibility with Phase 13 SubprocessRunner fakes without cwd when working_dir=None and keeps AST DAG isolation and uv.lock untouched
expected: publish/steamcmd.py preserves backward compatibility with Phase 13 SubprocessRunner fakes without cwd when working_dir=None and keeps AST DAG isolation and uv.lock untouched
result: pass
source: automated
coverage_id: 14-01:D4

### 12. finalize_published_ledger(..., promote_candidates_without_receipts=True) promotes changed candidate editions and symlink-safe CHANGELOG_{EDITION}.md files atomically when receipts is empty, handles mixed snapshot-only and idempotent retention cleanly, and raises ValueError if combined with non-empty receipts
expected: finalize_published_ledger(..., promote_candidates_without_receipts=True) promotes changed candidate editions and symlink-safe CHANGELOG_{EDITION}.md files atomically when receipts is empty, handles mixed snapshot-only and idempotent retention cleanly, and raises ValueError if combined with non-empty receipts
result: pass
source: automated
coverage_id: 14-02:D1

### 13. finalize_published_ledger(..., promote_candidates_without_receipts=False) preserves selective Phase B advancement strictly for receipt.ok == True editions while retaining failed editions atomically for idempotent retry
expected: finalize_published_ledger(..., promote_candidates_without_receipts=False) preserves selective Phase B advancement strictly for receipt.ok == True editions while retaining failed editions atomically for idempotent retry
result: pass
source: automated
coverage_id: 14-02:D2

### 14. render_publish_alert_issue_markdown() renders a sanitized, length-bounded (<= 58,000 chars, LF-only) workshop-publish-alert issue body covering gate findings, overridden anomalies, 0/1/2 receipts, ledger status, job outcomes, and sanitized run URL with zero raw SteamCMD logs or secrets
expected: render_publish_alert_issue_markdown() renders a sanitized, length-bounded (<= 58,000 chars, LF-only) workshop-publish-alert issue body covering gate findings, overridden anomalies, 0/1/2 receipts, ledger status, job outcomes, and sanitized run URL with zero raw SteamCMD logs or secrets
result: pass
source: automated
coverage_id: 14-02:D3

### 15. render_release_pr_body_markdown() stays byte-identical for 1-arg Phase A callers while supporting optional Phase B context (gate_report, finalization_result, receipts, cloud_phase_b_enabled, run_url), render_release_github_outputs() preserves its exact 6-key contract, and publish/workflow_summary.py introduces zero circular imports or print/logging calls
expected: render_release_pr_body_markdown() stays byte-identical for 1-arg Phase A callers while supporting optional Phase B context (gate_report, finalization_result, receipts, cloud_phase_b_enabled, run_url), render_release_github_outputs() preserves its exact 6-key contract, and publish/workflow_summary.py introduces zero circular imports or print/logging calls
result: pass
source: automated
coverage_id: 14-02:D4

### 16. src/ets2_realism/publish/local_sync.py orchestrates dual-layout --bundle-dir and gh run list/download acquisition, fresh local Offline SCS Workshop validation + anomaly gate (exit 2), idempotent local SHA-256 skip vs --force, sequential Summer->Winter cached_login uploads with working_dir=steamcmd.parent and independent continuation, selective local ledger/changelog promotion, dry_run safety, and opt-in allowlisted git commit/push (never --force) with zero print()/logging or forbidden DAG imports
expected: src/ets2_realism/publish/local_sync.py orchestrates dual-layout --bundle-dir and gh run list/download acquisition, fresh local Offline SCS Workshop validation + anomaly gate (exit 2), idempotent local SHA-256 skip vs --force, sequential Summer->Winter cached_login uploads with working_dir=steamcmd.parent and independent continuation, selective local ledger/changelog promotion, dry_run safety, and opt-in allowlisted git commit/push (never --force) with zero print()/logging or forbidden DAG imports
result: pass
source: automated
coverage_id: 14-03:D1

### 17. src/ets2_realism/publish/__init__.py exports all new Phase 14 symbols in strict RUF022 3-group isort order (ALL_CAPS -> CamelCase -> lowercase)
expected: src/ets2_realism/publish/__init__.py exports all new Phase 14 symbols in strict RUF022 3-group isort order (ALL_CAPS -> CamelCase -> lowercase)
result: pass
source: automated
coverage_id: 14-03:D2

### 18. src/ets2_realism/cli/publish_cmd.py wires publish local-sync, gate --allow-core-anomalies, steamcmd-run --auth-mode cached_login + --release-summary (zero secret CLI flags), finalize-ledger --phase-a-handoff, and format-summary --mode alert-issue / Phase B pr-body while keeping Phase 13 CLI contracts green
expected: src/ets2_realism/cli/publish_cmd.py wires publish local-sync, gate --allow-core-anomalies, steamcmd-run --auth-mode cached_login + --release-summary (zero secret CLI flags), finalize-ledger --phase-a-handoff, and format-summary --mode alert-issue / Phase B pr-body while keeping Phase 13 CLI contracts green
result: pass
source: automated
coverage_id: 14-03:D3

### 19. scripts/local_workshop_sync.ps1 (CLI > env > ConvertFrom-Json on gitignored scripts/local_workshop_sync.local.json, forbidden secret-key rejection, -NoPause, zero dot-sourcing/Invoke-Expression), thin scripts/local_workshop_sync.cmd wrapper, and .gitignore entry pass UTF-8 no-BOM LF, zero-taint, zero-workstation-path, and PowerShell AST syntax checks
expected: scripts/local_workshop_sync.ps1 (CLI > env > ConvertFrom-Json on gitignored scripts/local_workshop_sync.local.json, forbidden secret-key rejection, -NoPause, zero dot-sourcing/Invoke-Expression), thin scripts/local_workshop_sync.cmd wrapper, and .gitignore entry pass UTF-8 no-BOM LF, zero-taint, zero-workstation-path, and PowerShell AST syntax checks
result: pass
source: automated
coverage_id: 14-03:D4

### 20. Complete Phase 14 offline verification gate passes with zero regressions across lint, format, strict typing, full pytest coverage (>= 85%), zero license taint, PowerShell AST parse, and untouched pyproject.toml / uv.lock / workshop-spike.yml
expected: Complete Phase 14 offline verification gate passes with zero regressions across lint, format, strict typing, full pytest coverage (>= 85%), zero license taint, PowerShell AST parse, and untouched pyproject.toml / uv.lock / workshop-spike.yml
result: pass
source: automated
coverage_id: 14-05:D5

## Summary

total: 20
passed: 20
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

[none yet]
