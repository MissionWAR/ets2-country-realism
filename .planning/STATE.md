# Project State

## Project Reference

See: [.planning/PROJECT.md](PROJECT.md), [.planning/REQUIREMENTS.md](REQUIREMENTS.md), [.planning/ROADMAP.md](ROADMAP.md), and [.planning/MILESTONES.md](MILESTONES.md) (updated 2026-11-27)

**Core value:** One public, open-source (`MIT` / `CC BY 4.0`), reproducible pipeline generating bug-free **Summer** and **Winter** ETS2 `1.62+` country realism mods and Zero-DDS multi-currency gas-station totems — preserving map-mod geometry, zones, and regions cleanly across Vanilla+DLC, ProMods (`EU + ME + MA + TGS`), and arbitrary global map combos via `ets2-realism compose-local`.
**Current focus:** Milestone `v1.1` — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening (Phase 7 of 10; Phases 7–10 remaining).

## Current Position

Milestone: v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening (In Progress; `v1.0` shipped & tagged `2026-11-26`)
Phase: 7 of 10 (Standalone Wheel Packaging, Platform Discovery & Dynamic `anchor_year` — Planned & Verified)
Plan: 0 of 4 in current phase (`3/20` v1.1 requirements complete: `PERF-01`, `PERF-02`, `PERF-03`)
Status: Phase 7 Planned (`07-01`..`07-04`, `07-PATTERNS.md`, `07-VALIDATION.md` verified with 0 blockers/warnings; ready for `/gsd-execute-phase 7`)
Last activity: 2026-12-01 — Planned and verified Phase 7 (`07-PATTERNS.md`, `07-01-PLAN.md`..`07-04-PLAN.md`, `07-VALIDATION.md`)

Progress (v1.1): [██░░░░░░░░] 15%

## Performance Metrics

### v1.1 Active Milestone
- Total plans completed: 3
- Average duration: ~18 min
- Total execution time: ~0.9 hours

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 6. VFS/SII Performance Foundation & Shared Formatters | 3/3 | ~55m | ~18m |
| 7. Standalone Wheel Packaging, Platform Discovery & Dynamic `anchor_year` | 0/4 | - | - |
| 8. Live-Feed & FX Reliability, Bounded Concurrency & Live Canaries | 0/TBD | - | - |
| 9. Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture | 0/TBD | - | - |
| 10. CI Supply-Chain Hardening, Workflow CLI Summary Helpers & Release Docs | 0/TBD | - | - |

### v1.0 Shipped Baseline (Archived)
- Total plans completed: 21 (`24/24` requirements, `~10.3h` total, `~29 min` avg/plan across Phases 1–5; archived in `.planning/milestones/v1.0-ROADMAP.md`)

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

- **Phase 8 Pre-Plan Check:** Download and inspect one live copy of BFS DAM `su-d-05.02.91` `.xlsx` (sheet names and column layout) before writing `fetch_ch_bfs_lik()`, and run live `ubuntu-latest` triage for `ar_energia`, `it_mimit`, `br_anp`, and `jp_meti`.
- **Deferred v2.0 Backlog:** `PUB-V2-01` & `PUB-V2-02` (full-auto GitHub Actions `steamcmd` Steam Workshop publishing after Phase A semi-auto publishing is proven across consecutive live weekly cycles).

## Session Continuity

Last session: 2026-12-01
Stopped at: Phase 7 planned and verified (`07-01`..`07-04`, `07-PATTERNS.md`, `07-VALIDATION.md`; 0 blockers, 0 warnings)
Resume file: .planning/phases/07-standalone-wheel-packaging-platform-discovery-dynamic-anchor-year/07-01-PLAN.md
Next action: Run `/gsd-execute-phase 7`
