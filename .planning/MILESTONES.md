# Milestones — ETS2 Country Realism

## Shipped

### v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening (Shipped 2026-12-07)

- **Tag:** `v1.1`
- **Scope:** Phases 6–10 (`27/27` plans, `20/20` v1.1 requirements, `84/84` must-haves, plus quick fix `261207-sv9`)
- **Git Range:** `100964f..b567525` (`132` commits, `392` files changed, `2026-11-26` → `2026-12-07`)
- **Codebase Size:** `90` source Python files (`28,097` LOC) + `56` test files (`30,372` LOC)
- **Audit Status:** Verified ([v1.1-MILESTONE-AUDIT.md](milestones/v1.1-MILESTONE-AUDIT.md)) — `20/20` requirements satisfied, `5/5` phases verified & code-reviewed, `5/5` Nyquist validation docs compliant (Phase 9 reconciled in `9539c60`/`a173111`), `0` open ASVS L2 threats, `0` license-taint violations, `843+` offline tests at `90.54%` Python 3.12 `sysmon` coverage.
- **Closeout Note (`override_closeout`):** Phases 9 and 10 both passed verification (`09-VERIFICATION.md`, `10-VERIFICATION.md`), and their file-digest checks were only marked stale by subsequent cross-phase edits to `src/ets2_realism/cli/` and `tests/test_cli_scaffold.py` — explicitly accepted at closeout with zero open audit items (`0` newly acknowledged, `0` carried forward).
- **Archive:**
  - [v1.1-ROADMAP.md](milestones/v1.1-ROADMAP.md)
  - [v1.1-REQUIREMENTS.md](milestones/v1.1-REQUIREMENTS.md)
  - [v1.1-MILESTONE-AUDIT.md](milestones/v1.1-MILESTONE-AUDIT.md)
  - [v1.1-phases/](milestones/v1.1-phases/)
  - [v1.1-quick/](milestones/v1.1-quick/)
- **Key Highlights:**
  - **VFS & SII Performance (Phase 6):** Shared 64 KiB `read_stream_bounded()` across all 6 bounded read sites (eliminating Windows 128 MiB per-file allocation churn), `VfsStack` prefix/lazy indexing, `ZipArchive` duplicate diagnostics mapped to SCS `"00003"`, batched `SiiDocument.apply_edits()` (`<= 2` lex scans/file), single-pass SII hygiene diagnostics, and consolidated `sii/format.py`.
  - **Standalone Wheel & Cross-Platform Discovery (Phase 7):** Offline-buildable Hatchling wheel (`1.1.0`) bundling `240` clean-room data/asset files in non-shadowing sibling `_ets2_realism_data`, stdlib-only leaf `paths.py` with Windows/Linux/macOS Steam & ETS2 auto-discovery (zero `D:\` defaults), dynamic `default_anchor_year()` + `--anchor-year` CLI support, and external-CWD wheel smoke suite.
  - **Live-Feed Reliability, Concurrency & Canaries (Phase 8 + `261207-sv9`):** Fixed all 6 PR `#1` feeds (`nl_cbs_80416ned`, `no_ssb_09654`, open `CC BY 4.0` `fuel_prices_eu` D2 `.csv.gz`, BFS DAM `ch_bfs_lik`, `sa_aramco`, `ar_energia`) plus `fionnhughes_ec_wob` long/wide CSV fallback; dual-regime FX `excluded_providers` (`SYP`/`KPW`) + `IRR`/`VES` envelopes; 5 defunct Tier 2 retirements + live `ubuntu-latest` triage/demotion; 6-stage bounded concurrent `fetch/pipeline.py` (`_HostLimitedTransport(max_per_host=2)`, `--max-workers`, `< 90s` SLA); and 30 opt-in `@pytest.mark.live_network` canaries.
  - **Modular Architecture & Fast Coverage (Phase 9):** Split `validate/workshop.py` into `_manifest.py`/`_contents.py`/`workshop.py` (3× fewer SII scans), decomposed `merge/compose.py` into 5 typed stages, replaced monolithic `cli.py` with 12-module `src/ets2_realism/cli/` (`cli/audit_cmd.py` sole `audit/` importer), added dynamic AST DAG walls + 3-header `uv.lock` GPL-free gate, and introduced SHA-256 guarded session fixtures + Python 3.12 `sysmon` coverage (`90.54%`).
  - **CI Supply-Chain Hardening & Docs (Phase 10):** Replaced all 6 inline YAML Python heredocs (`-253` lines) with quarantined `publish format-summary` and `audit format-summary` CLIs, pinned 100% of third-party GitHub Actions to 40-char immutable commit SHAs across all 3 workflows, enforced CI `--cov-fail-under=85` + external-CWD wheel smoke test, and synchronized all 5 project docs & `"ETS2R"` config.

---

### v1.0 — Phase A Semi-Auto Workshop & Local Map Combo Release (Shipped 2026-11-26)

- **Tag:** `v1.0`
- **Scope:** Phases 1–5 (`21/21` plans, `24/24` V1 requirements, `94/94` must-haves)
- **Git Range:** `0aabcf4..2ef876c` (`120` commits, `2026-11-15` → `2026-11-26`)
- **Codebase Size:** `73` source Python files (`26,090` LOC) + `45` test files (`21,978` LOC)
- **Audit Status:** Passed ([v1.0-MILESTONE-AUDIT.md](v1.0-MILESTONE-AUDIT.md)) — `5/5` phases verified, `5/5` code reviews passed/resolved, `5/5` Nyquist validation docs compliant, `0` license-taint violations
- **Archive:**
  - [v1.0-ROADMAP.md](milestones/v1.0-ROADMAP.md)
  - [v1.0-REQUIREMENTS.md](milestones/v1.0-REQUIREMENTS.md)
- **Key Highlights:**
  - Clean-room HashFS v1/v2 + ZIP + unpacked VFS reader and comment/region-preserving surgical SII/SUI engine for ETS2 `1.62.3.3s`+
  - Canonical `225`-territory country law registry (`151` currencies, `119` map aliases) with dynamic `zoneinfo`/`tzdata` DST calculation
  - Dual `Summer` & `Winter` Vanilla+DLC Core Workshop editions with Option 4b Zero-DDS 43-locale fuel totems across all `460` `1.62` boards
  - Independent Offline SCS Workshop Validator (`00001`–`00010`, `WARN 00001`/`00002`, Zero-DDS, locale parity, license taint)
  - Multi-tier global FX + fuel pipeline (Tier 1 EU/Global APIs + Tier 2 guarded portals + Tier 3 curated baselines) with Friday `06:00 UTC` Phase A GitHub Actions CI & rolling `snapshots-latest` releases
  - Local ProMods Companion Builder (`EU + ME + MA + TGS`, zero ProMods files in Git) and `ets2-realism compose-local` multi-map combo composer with `FieldOwnershipPolicy`
  - AST-quarantined monthly internal OSM speed-limit drift audit (`CC BY-SA` strictly isolated from `CC BY 4.0` outputs)

---

*Next milestone: Run `/gsd-new-milestone` when ready to plan v2.0 (Phase B full-auto SteamCMD Workshop publishing) or the next minor release.*
