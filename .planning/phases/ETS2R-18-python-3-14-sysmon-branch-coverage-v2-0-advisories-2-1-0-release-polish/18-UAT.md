---
status: testing
phase: ETS2R-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish
source: [18-VERIFICATION.md]
started: 2026-12-29T15:00:00Z
updated: 2026-12-29T15:00:00Z
---

## Current Test

number: 1
name: Review and explicitly sign off all 10 ADR-550 D4 judgment-tier must_haves.prohibitions across 18-01-PLAN.md through 18-05-PLAN.md
expected: |
  Maintainer confirms all 10 judgment-tier prohibitions hold (unverified-prohibition — human review recommended; every underlying automated guard already passes).
awaiting: user response

## Tests

### 1. Review and explicitly sign off all 10 ADR-550 D4 judgment-tier must_haves.prohibitions across 18-01-PLAN.md through 18-05-PLAN.md (AST DAG isolation, ReDoS-safe regex & curl timeouts, ProMods scrubbing & Core isolation, zero unittest.mock/network in offline tests, no hardcoded core='sysmon' or .python-version, compat-py312 un-instrumented & py312 floor locked, zero blanket pragmas/exclude_also weakening, Python 3.12 test compat, zero uv.lock third-party/GPL mutations, zero taint or legacy 1.1.0 in USER_DOCS).
expected: Maintainer confirms all 10 judgment-tier prohibitions hold (unverified-prohibition — human review recommended; every underlying automated guard already passes).
result: [pending]

### 2. Observe the first live GitHub Actions push/PR run of .github/workflows/ci.yml on ubuntu-latest (quality on Python 3.14 with COVERAGE_CORE=sysmon --cov-branch --cov-fail-under=85 and parallel un-instrumented compat-py312 on Python 3.12).
expected: Both parallel jobs pass on ubuntu-latest with >= 85% combined line+branch coverage (zero CoverageWarning) and 5/5 isolated external-CWD 2.1.0 wheel smoke commands green on both Python 3.14 and Python 3.12.
result: [pending]

### 3. Triage the 2 open WARNING findings logged in 18-REVIEW.md / 18-REVIEW-DISPOSITION.md (WR-01: hyphen-bounded globs like promods-*-v285.scs in publish/vdf.py:_MD_ITALIC_ASTERISK_RE; WR-02: non-existent symbol name probe_workshop_item_updated in docs/ARCHITECTURE.md:216 instead of query_published_file_details / run_post_upload_smoke_probe).
expected: Decide whether to resolve WR-01 and WR-02 via /gsd-code-review 18 --fix before tagging v2.1.0 or explicitly defer them in 18-REVIEW-DISPOSITION.md.
result: [pending]

## Summary

total: 3
passed: 0
issues: 0
pending: 3
skipped: 0
blocked: 0

## Gaps
