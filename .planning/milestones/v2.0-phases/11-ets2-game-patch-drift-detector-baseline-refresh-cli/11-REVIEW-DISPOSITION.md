---
phase: 11
updated: 2026-12-13T17:00:00Z
source_review: 11-REVIEW.md
source_fix: 11-REVIEW-FIX.md
counts:
  total: 8
  open: 0
  fixed: 8
  skipped: 0
  deferred: 0
  carried: 0
  unparsed: 0
findings:
  - id: WR-01
    severity: warning
    disposition: fixed
    commit: 7b945be
    title: "`load_baseline_bundle()` silently skips SHA-256 verification when `manifest.file_sha256s` omits a payload key"
  - id: WR-02
    severity: warning
    disposition: fixed
    commit: 2c5264f
    title: "`_sanitize_host_paths()` iterates an unordered `set` and omits `resolved_mappings.parent`, risking non-deterministic host-path leaks"
  - id: WR-03
    severity: warning
    disposition: fixed
    commit: ac43074
    title: "`diff_baseline_bundles()` classifies `slow_road` numeric speed-limit drift as `INFO`, causing `--fail-on-drift` to miss drift that breaks Core build validation"
  - id: WR-04
    severity: warning
    disposition: fixed
    commit: f27f501
    title: "`probe_dlc_archives()` drops 3-part `def/country/<slug>.sii` country fragments, misclassifying them as benign `INFO` in live diff mode"
  - id: WR-05
    severity: warning
    disposition: fixed
    commit: 367a119
    title: "`extract_baseline()` `raw_cache_dir` containment guard can be bypassed from a standalone wheel install or across checkouts"
  - id: IN-01
    severity: info
    disposition: fixed
    commit: 0b0843a
    title: "`assert_safe_baseline_out_dir()` `isinstance(data_root, Path)` check does not fire for namespace package `_ets2_realism_data`"
  - id: IN-02
    severity: info
    disposition: fixed
    commit: 0acbc25
    title: "`docs/CLI_REFERENCE.md` still describes `baseline extract --raw-cache-dir` as a gitignored directory"
  - id: IN-03
    severity: info
    disposition: fixed
    commit: d1b06a3
    title: "`baseline refresh` extracts all ETS2 archives before rejecting a regular-file `--out-dir` target"
---

# Phase 11: Code Review Finding Disposition

| ID | Severity | Disposition | Source |
|----|----------|-------------|--------|
| WR-01 | warning | fixed | 11-REVIEW-FIX.md (`7b945be`) |
| WR-02 | warning | fixed | 11-REVIEW-FIX.md (`2c5264f`) |
| WR-03 | warning | fixed | 11-REVIEW-FIX.md (`ac43074`) |
| WR-04 | warning | fixed | 11-REVIEW-FIX.md (`f27f501`) |
| WR-05 | warning | fixed | 11-REVIEW-FIX.md (`367a119`) |
| IN-01 | info | fixed | 11-REVIEW-FIX.md (`0b0843a`) |
| IN-02 | info | fixed | 11-REVIEW-FIX.md (`0acbc25`) |
| IN-03 | info | fixed | 11-REVIEW-FIX.md (`d1b06a3`) |
