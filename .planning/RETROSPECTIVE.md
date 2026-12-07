# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening

**Shipped:** 2026-12-07
**Phases:** 5 (Phases 6–10) | **Plans:** 27 | **Quick Fixes:** 1 (`261207-sv9`)

### What Was Built
- **Phase 6 (VFS/SII Performance & Formatters):** Shared 64 KiB `read_stream_bounded()` across all 6 bounded read sites, `VfsStack` prefix/lazy indexing, `ZipArchive` duplicate diagnostics mapped to SCS `"00003"`, batched `SiiDocument.apply_edits()` (`<= 2` lex scans/file), single-pass SII hygiene diagnostics, and consolidated `sii/format.py`.
- **Phase 7 (Standalone Wheel & Cross-Platform Discovery):** Offline-buildable Hatchling wheel (`1.1.0`) bundling 240 clean-room data/asset files in non-shadowing sibling `_ets2_realism_data`, stdlib-only leaf `paths.py` with Windows/Linux/macOS Steam & ETS2 auto-discovery (zero `D:\` defaults), dynamic `default_anchor_year()` + `--anchor-year` CLI support, and external-CWD isolated wheel smoke suite.
- **Phase 8 + `261207-sv9` (Live-Feed Reliability, Concurrency & Canaries):** Fixed all 6 PR `#1` broken feeds (`nl_cbs_80416ned`, `no_ssb_09654`, open `CC BY 4.0` `fuel_prices_eu` D2 `.csv.gz`, BFS DAM `ch_bfs_lik`, `sa_aramco`, `ar_energia`) plus `fionnhughes_ec_wob` long/wide CSV fallback; added dual-regime FX `excluded_providers` (`SYP`/`KPW`) + `IRR`/`VES` bands; retired 5 defunct Tier 2 portals and cleanly demoted 4 Azure-blocked feeds after live `ubuntu-latest` triage; decomposed `fetch/pipeline.py` into 6 stages with `_HostLimitedTransport(max_per_host=2)` & `--max-workers` (`< 90s` SLA); and added 30 opt-in `@pytest.mark.live_network` canaries.
- **Phase 9 (Modular Architecture, Fast Fixtures & Coverage):** Split `validate/workshop.py` into `_manifest.py`/`_contents.py`/`workshop.py` (3× fewer SII scans), decomposed `merge/compose.py` into 5 typed stages, replaced monolithic `cli.py` with 12-module `src/ets2_realism/cli/` (`cli/audit_cmd.py` sole `audit/` importer), modernized AST DAG walls + 3-header `uv.lock` GPL-free gate, and added SHA-256 guarded session fixtures + Python 3.12 `sysmon` coverage (`90.54%`).
- **Phase 10 (CI Supply-Chain Hardening & Docs):** Replaced all 6 inline YAML Python heredocs (`-253` lines) with quarantined `publish format-summary` and `audit format-summary` CLI subcommands, pinned 100% of third-party GitHub Actions to 40-char immutable SHAs across all 3 workflows, enforced CI `--cov-fail-under=85` + external-CWD wheel smoke gate, and synchronized all 5 docs + `"ETS2R"` config.

### What Worked
- **Empirical pre-milestone verification (`v1.1-SUMMARY.md`):** Benchmarking Windows `read(MAX+1)` churn, testing Hatchling `_ets2_realism_data` editable-install behavior, and verifying live `ubuntu-latest` feed responses up front eliminated guesswork and prevented major rework.
- **Wave-ordered execution with strict AST DAG & security gates:** Deep code reviews + ASVS L2 threat verification caught subtle edge cases (`WR-01`..`WR-06` in Phase 9, `CR-01`/`WR-01`..`WR-03` in Phase 10) before milestone audit.
- **Session fixtures + `COVERAGE_CORE=sysmon`:** Cut heavy validator/packager test runtime roughly in half while achieving `90.54%` coverage well above the `85%` CI floor with zero teardown mutation leaks.

### What Was Inefficient
- **Deferred Nyquist reconciliation & planning bookkeeping drift:** Leaving `09-VALIDATION.md` unreconciled until milestone audit and letting `REQUIREMENTS.md` / `STATE.md` prose lag behind frontmatter created avoidable closeout cleanup (`9539c60`/`a173111` and quick fix `261207-sv9`).
- **Cross-phase edits invalidating earlier verification digests:** Phase 10 naturally modified `cli/` and `tests/test_cli_scaffold.py` touched in Phase 9, flagging earlier phase digests as stale even when all tests and the milestone audit passed on `HEAD`.
- **Upstream conditional fallback drift:** `fionnhughes_ec_wob` changed CSV schema in the wild while unused during primary-success runs; discovered only during live triage and fixed in `261207-sv9`.

### Patterns Established
- **Sibling wheel data package (`_ets2_realism_data`) + stdlib leaf `paths.py`:** Safe pattern for bundling read-only data in Hatchling wheels without shadowing editable installs or introducing circular imports.
- **Quarantined CLI summary helpers (`publish/workflow_summary.py`, `audit/workflow_summary.py`):** Keeps GitHub Actions YAML free of inline Python scripts while preserving strict `CC BY-SA` AST quarantine boundaries.
- **Anti-mutation SHA-256 teardown guards on session fixtures:** Enables fast read-only session fixture reuse across heavy test modules without risking silent cross-test state contamination.
- **Universal 40-char SHA Action pinning & 3-header `uv.lock` GPL-free gate:** Automated contract tests prevent supply-chain or license regressions.

### Key Lessons
1. Run `/gsd-validate-phase` immediately after phase verification rather than deferring Nyquist reconciliation to milestone audit.
2. Always include conditional fallback parsers (like `fionnhughes_ec_wob`) in schema-shape regression tests so upstream format shifts are caught and handled cleanly.
3. Keep phase branches aligned with the desired PR workflow from the start (e.g., open one milestone PR from a release branch when phases are tightly coupled, rather than mixing local `master` merges with unmerged later phases).

### Cost Observations
- Execution cadence averaged `~21 min/plan` across 27 plans (`~9.4h` total), down from `~29 min/plan` in v1.0 (`28%` faster per plan).
- Shared session fixtures (`ARCH-04`) and `sysmon` coverage substantially reduced local edit-test loop latency across Phases 9–10.

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Plans | Phases | Key Change |
|-----------|-------|--------|------------|
| v1.0 | 21 | 5 (1–5) | Established clean-room VFS/SII engine, 3-tier global pipeline, ProMods/combo composer, and Phase A CI |
| v1.1 | 27 | 5 (6–10) | Added deep code reviews, ASVS L2 security audits, SHA-256 session fixtures, `sysmon` coverage gate, and SHA-pinned CI |

### Cumulative Quality

| Milestone | Offline Tests | Coverage | Source / Test LOC |
|-----------|---------------|----------|-------------------|
| v1.0 | ~640 | Baseline (unmeasured in CI) | 26,090 / 21,978 |
| v1.1 | 843+ (+30 live canaries) | 90.54% (`sysmon`, `>= 85%` CI floor) | 28,097 / 30,372 |

### Top Lessons (Verified Across Milestones)

1. Strict AST quarantine walls + automated contract tests (`test_cli_scaffold.py`, `test_publish_workflow.py`, `test_docs_sync.py`) catch architectural, license, and documentation drift far cheaper than manual review.
2. Empirical verification against live targets (ETS2 `1.62` archives in v1.0, live `ubuntu-latest` feeds & wheel installs in v1.1) prevents whole classes of post-release failures.
