---
status: testing
phase: ETS2R-12-real-world-summer-winter-coach-bus-speed-limits-audit
source: [12-VERIFICATION.md]
started: 2026-12-16T22:14:00Z
updated: 2026-12-16T22:14:00Z
---

## Current Test

number: 1
name: Run the consolidated Phase 12 offline verification suite (lint, format, typecheck, registry validate, audit taint, targeted Phase 12 tests, and full offline --cov-fail-under=85 gate) in a working shell outside the blocked verifier sandbox.
expected: |
  Exit code 0 across ruff check, ruff format --check, basedpyright, ets2-realism registry validate, ets2-realism audit taint --json (ok: true, violation_count: 0), all Phase 12 pytest suites (test_coach_speed_limits.py, test_audit_osm_speeds.py, test_registry_contracts.py, test_package_icons_metadata.py, test_publish_release.py, test_docs_sync.py, test_license_taint_gate.py, test_cli_scaffold.py, test_wheel_packaging.py, test_promods_builder.py, test_validate_invariants.py, test_package_synthesize.py), and >=85% offline coverage.
awaiting: user response

## Tests

### 1. Run the consolidated Phase 12 offline verification suite (lint, format, typecheck, registry validate, audit taint, targeted Phase 12 tests, and full offline --cov-fail-under=85 gate) in a working shell outside the blocked verifier sandbox.
expected: Exit code 0 across ruff check, ruff format --check, basedpyright, ets2-realism registry validate, ets2-realism audit taint --json (ok: true, violation_count: 0), all Phase 12 pytest suites (test_coach_speed_limits.py, test_audit_osm_speeds.py, test_registry_contracts.py, test_package_icons_metadata.py, test_publish_release.py, test_docs_sync.py, test_license_taint_gate.py, test_cli_scaffold.py, test_wheel_packaging.py, test_promods_builder.py, test_validate_invariants.py, test_package_synthesize.py), and >=85% offline coverage.
result: [pending]

## Summary

total: 1
passed: 0
issues: 0
pending: 1
skipped: 0
blocked: 0

## Gaps

[none yet]
