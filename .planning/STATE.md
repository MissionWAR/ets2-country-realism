---
gsd_state_version: "1.0"
milestone: v1.1
milestone_name: Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening
current_phase: 10
status: completed
stopped_at: Phase 10 complete — all phases complete
last_updated: "2026-12-07T18:08:00.711Z"
last_activity: 2026-12-07
last_activity_desc: Phase 10 complete
state_head: 6990430d5e68fcb2e283b93c609dded13dfa3216
progress:
  total_phases: 5
  completed_phases: 5
  total_plans: 27
  completed_plans: 27
  percent: 100
---

# Project State

## Project Reference

See: [.planning/PROJECT.md](PROJECT.md), [.planning/REQUIREMENTS.md](REQUIREMENTS.md), [.planning/ROADMAP.md](ROADMAP.md), and [.planning/MILESTONES.md](MILESTONES.md) (updated 2026-11-27)

**Core value:** One public, open-source (`MIT` / `CC BY 4.0`), reproducible pipeline generating bug-free **Summer** and **Winter** ETS2 `1.62+` country realism mods and Zero-DDS multi-currency gas-station totems — preserving map-mod geometry, zones, and regions cleanly across Vanilla+DLC, ProMods (`EU + ME + MA + TGS`), and arbitrary global map combos via `ets2-realism compose-local`.
**Current focus:** Phase 10 — CI Supply-Chain Hardening, Workflow CLI Summary Helpers & Release Docs

## Current Position

Milestone: v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening (All Phases Complete — Ready for Closeout; `v1.0` shipped & tagged `2026-11-26`)
Phase: 10
Plan: 6 of 6 complete (27/27 v1.1 plans complete)
Status: All phases complete
Last activity: 2026-12-07 - Completed quick task 261207-sv9: Fix fionnhughes_ec_wob long-format CSV and sync planning bookkeeping

Progress (v1.1): [██████████] 100%

## Performance Metrics

### v1.1 Active Milestone
- Total plans completed: 27
- Average duration: ~21 min
- Total execution time: ~9.4 hours

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 6. VFS/SII Performance Foundation & Shared Formatters | 3/3 | ~55m | ~18m |
| 7. Standalone Wheel Packaging, Platform Discovery & Dynamic `anchor_year` | 4/4 | ~108m | ~27m |
| 8. Live-Feed & FX Reliability, Bounded Concurrency & Live Canaries | 6/6 | ~160m | ~27m |
| 9. Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture | 8/8 | ~170m | ~21m |
| 10. CI Supply-Chain Hardening, Workflow CLI Summary Helpers & Release Docs | 6/6 | ~72m | ~12m |

### v1.0 Shipped Baseline (Archived)
- Total plans completed: 21 (`24/24` requirements, `~10.3h` total, `~29 min` avg/plan across Phases 1–5; archived in `.planning/milestones/v1.0-ROADMAP.md`)

**Per-Plan Metrics:**

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 09 P01 | 73min | 3 tasks | 4 files |
| Phase 09 P02 | 7min | 2 tasks | 1 files |
| Phase 09 P03 | 7min | 2 tasks | 6 files |
| Phase 09 P04 | 10min | 2 tasks | 9 files |
| Phase 09 P05 | 19min | 3 tasks | 4 files |
| Phase 09 P06 | 12min | 3 tasks | 4 files |
| Phase 09 P07 | 20min | 2 tasks | 8 files |
| Phase 09 P08 | 22min | 3 tasks | 1 files |
| Phase 10 P01 | 20 min | 2 tasks | 5 files |
| Phase 10 P02 | 14 min | 2 tasks | 4 files |
| Phase 10 P03 | 5 min | 2 tasks | 2 files |
| Phase 10 P04 | 11 min | 3 tasks | 3 files |
| Phase 10 P05 | 7 min | 2 tasks | 3 files |
| Phase 10 P06 | 15 min | 3 tasks | 3 files |

## Accumulated Context

### Key Shipped Decisions (v1.0)

- **Public Identity:** Distribution `ets2-country-realism`, package `ets2_realism`, CLI `ets2-realism`, author `MissionWAR`, `MIT` code / `CC BY 4.0` curated data.
- **Target Game Baseline:** ETS2 `1.62.3.3s` (`36` countries, `43` active locales, `12` `@@tz_*@@` keys, `460` fuel sign boards).
- **Option C Distribution & ProMods IP Boundary:** Public CI builds Vanilla+DLC Core (`Summer` & `Winter`) + `225`-territory `realism-snapshot-{summer|winter}.json` with zero ProMods files in Git; ProMods Editions (`EU + ME + MA + TGS`) build locally from user-installed ProMods archives.
- **Map Combo Protection (`FieldOwnershipPolicy`):** Preserves map identity/geometry, `max_of_map_and_real` axles, `patch_if_single_tz` seasonal DST, explicit `AEM!`/`3nK` diagnostics + `--unpacked-defs`, opt-in `--patch-hardcoded-totems`.
- **Option 4b Zero-DDS Totems:** Namespaced `@@fp_*_ets2r@@` boards + synchronized `locale/<lang>/local_module.ets2r_fuel.sii` across all `43` active locales (zero `.dds`/`.tobj`).
- **3-Tier Global Pipeline & Quarantine:** Multi-provider FX + Tier 1 EU/Global + Tier 2 guarded portals + Tier 3 curated baselines (`225` territories); OSM (`CC BY-SA`) speed audit strictly AST-quarantined under `src/ets2_realism/audit/` and enforced by `ETS2R-INV-LICENSE-TAINT`.

### Key v1.1 Architectural & Research Decisions

- **Sibling Wheel Data Package (`_ets2_realism_data`):** Bundle clean-room static registries, baselines, icons, and read-only `state/prices.lock.json` via Hatchling `force-include` into `_ets2_realism_data` (not inside `ets2_realism/`) to avoid Hatchling 1.4+ editable-install (`uv sync`) shadowing.
- **Stdlib-Only Leaf `src/ets2_realism/paths.py`:** Zero internal or third-party imports (AST DAG clean); resolves bundled read-only data via `explicit > repo checkout > wheel resources`, keeps all write paths strictly CWD-relative, and provides cross-platform Steam/ETS2 discovery (`winreg`, `SHGetKnownFolderPath`, bounded UNC-rejecting `libraryfolders.vdf`, Linux XDG/Flatpak/Snap/Proton, macOS Application Support).
- **64 KiB `read_stream_bounded()`:** Shared chunked reader across all 5 unchunked `read(MAX+1)` call sites (`vfs/dir_archive.py`, `audit/taint.py`, `merge/load_order.py`, `registry/snapshot.py`, `fetch/_parsing.py`) eliminates Windows 128 MiB per-file `VirtualAlloc` churn (~160× faster small-file reads).
- **Bounded Sync Concurrency (`ThreadPoolExecutor` + `_HostLimitedTransport`):** Single shared hardened `httpx.Client` wrapped in `_HostLimitedTransport(max_per_host=2)` across two-stage `ThreadPoolExecutor` (`--max-workers` `1..16`), per-request `timeout` (`float | httpx.Timeout`, Tier 2 `10s`/1-retry caps), and strictly deterministic canonical merge/alert ordering.
- **PR `#1` Live-Feed & FX Strategy:** Fix 6 live feeds (`nl_cbs_80416ned`, `no_ssb_09654`, `fuel_prices_eu`, `ch_bfs_lik`, `sa_aramco`, `ar_energia`), add `excluded_providers` for dual-regime FX (`SYP`/`KPW`) + updated `IRR`/`VES` bands, cleanly reclassify 5 broken Tier 2 portals (`ru_rosstat`, `ae_moei`, `il_moe`, `ng_nbs`, `za_dmre_cef`) to Tier 3 without ever weakening TLS `verify=True`, and triage `ar_energia`/`it_mimit`/`br_anp`/`jp_meti` on live `ubuntu-latest`.
- **Python 3.12 `sysmon` Line Coverage:** Configure `[tool.coverage.*]` with `core = "sysmon"` and `branch = false` (enforcing `--cov-fail-under=85 --no-cov-on-fail` in `ci.yml`) because Python 3.12 branch coverage falls back to slow `ctrace`; pair with shared session-scoped fixtures + teardown SHA-256 anti-mutation guards in `tests/conftest.py`.
- **CI Supply-Chain Hardening:** Pin `actions/checkout`, `astral-sh/setup-uv`, and `actions/upload-artifact` to verified 40-char commit SHAs across all 3 workflows, and replace all 6 inline Python heredocs with AST-quarantined `publish/workflow_summary.py` and `audit/workflow_summary.py` CLI subcommands.

### Pending Pre-Plan Checks & Backlog

- **Phase 8 Live Triage & Completion (2026-12-02):** Executed live `ubuntu-latest` run `46903937109` (all 4 FX providers 151/151 zero-alert, 5/5 active Tier 2 portals incl. BFS DAM `ch_bfs_lik` & `sa_aramco`, `nl_cbs_80416ned`, `no_ssb_09654`, `fuel_prices_eu` D2 `.csv.gz`), cleanly demoted persistently failing `{ar_energia, it_mimit, br_anp, jp_meti}` from default `run_price_fetch()` per `D-07` while keeping standalone helpers intact, verified `< 90s` concurrent dry-run SLA, and resolved all 8 `08-REVIEW.md` findings (`24082d3`). Follow-up resolved in quick fix `261207-sv9`: `fetch_fionnhughes_fallback()` now supports the upstream long-format CSV (`date, country, fuel_type, price_eur_per_litre`) as well as legacy tidy and wide-format EC WOB CSVs.
- **Deferred v2.0 Backlog:** `PUB-V2-01` & `PUB-V2-02` (full-auto GitHub Actions `steamcmd` Steam Workshop publishing after Phase A semi-auto publishing is proven across consecutive live weekly cycles).

### Quick Tasks Completed

| # | Description | Date | Commit | Directory |
|---|-------------|------|--------|-----------|
| 261207-sv9 | Fix fionnhughes_ec_wob long-format CSV and sync planning bookkeeping | 2026-12-07 | 6990430 | [261207-sv9-fix-fionnhughes-ec-wob-long-format-csv-a](./quick/261207-sv9-fix-fionnhughes-ec-wob-long-format-csv-a/) |

## Session Continuity

Last session: 2026-12-07T10:13:47.770Z
Stopped at: Phase 10 complete — all phases complete
Resume file: .planning/ROADMAP.md
Next action: Reconcile `09-VALIDATION.md` via `/gsd-validate-phase 9` (optional), merge Phase 10 branch to `master`, and run `/gsd-complete-milestone v1.1`

## Decisions

- [Phase 09]: Split validate/workshop.py into acyclic _manifest.py, _contents.py, and facade workshop.py with single-pass _parse_and_record_sii_hygiene() (577 Workshop / 576 local ZIP scans)
- [Phase 09]: Decomposed merge/compose.py into 5 private typed internal stages backed by 3 frozen stage dataclasses with zero new files in merge/ (D-03)
- [Phase 09]: Established Wave 0 session fixtures (tests/_fixtures.py, tests/conftest.py) with canonical + raw manifest.sii + local ZIP SHA-256 anti-mutation guards and Python 3.12 sysmon [tool.coverage.*] config (D-07, D-08)
- [Phase 09]: Replaced monolithic cli.py with modular cli/ package foundation (__init__.py, __main__.py, _common.py, quarantined audit_cmd.py as sole audit importer, vfs_cmd.py, baseline_cmd.py, temporary _legacy.py) preserving all 3 monkeypatch seams via function-local cli_pkg lookup (D-04)
- [Phase 09]: Migrated first 4 heavy test modules (test_validate_workshop, test_validate_invariants, test_license_taint_gate, test_package_builder) to guarded session fixtures, cutting combined 88-test runtime 46.3% (240.19s -> 129.09s) with zero teardown SHA-256 errors
- [Phase 09]: Migrated second 4/8 heavy test modules (test_publish_ledger, test_publish_release, test_promods_builder, test_compose_local) to guarded session/module fixtures and targeted no_totems=True optimization (46/46 offline tests passed, 0 teardown SHA-256 errors)
- [Phase 09]: Modernized tests/test_cli_scaffold.py with dynamic AST DAG walls (incl. top-of-DAG cli/ and intra-cli/ audit_cmd.py-only), 3-header uv.lock GPL-free gate, and verified 90% (90.31%) Python 3.12 sysmon line coverage baseline across 788 offline tests with 0 CoverageWarning
