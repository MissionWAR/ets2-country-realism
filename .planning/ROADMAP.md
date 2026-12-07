# Roadmap: ETS2 Country Realism

## Milestones

- ✅ **v1.0 — Phase A Semi-Auto Workshop & Local Map Combo Release** (Phases 1–5, 21/21 plans, 24/24 requirements) — Shipped 2026-11-26 ([Archive](milestones/v1.0-ROADMAP.md) | [Requirements](milestones/v1.0-REQUIREMENTS.md) | [Audit](v1.0-MILESTONE-AUDIT.md))
- ✅ **v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening** (Phases 6–10, 27/27 plans, 20/20 requirements) — Shipped 2026-12-07 ([Archive](milestones/v1.1-ROADMAP.md) | [Requirements](milestones/v1.1-REQUIREMENTS.md) | [Audit](milestones/v1.1-MILESTONE-AUDIT.md))

## Phases

<details>
<summary>✅ v1.0 — Phase A Semi-Auto Workshop & Local Map Combo Release (Phases 1–5) — SHIPPED 2026-11-26</summary>

- [x] **Phase 1: VFS, 1.62 Baseline Extraction & Structural SII Engine** (4/4 plans) — completed 2026-11-16
- [x] **Phase 2: Realism Registry, Seasonal Core Builds & Offline Validator (Phase A)** (5/5 plans) — completed 2026-11-20
- [x] **Phase 3: Open European Fuel/FX Pipeline & Zero-DDS Totem Engine** (4/4 plans) — completed 2026-11-22
- [x] **Phase 4: ProMods Companion Builder & Local Map Combo Composer** (4/4 plans) — completed 2026-11-25
- [x] **Phase 5: Global Tier 1/2/3 Coverage & Internal OSM Audit** (4/4 plans) — completed 2026-11-26

Full phase details archived in [milestones/v1.0-ROADMAP.md](milestones/v1.0-ROADMAP.md).

</details>

<details>
<summary>✅ v1.1 — Standalone Distribution, Live-Feed Reliability, Concurrency & Hardening (Phases 6–10) — SHIPPED 2026-12-07</summary>

- [x] **Phase 6: VFS/SII Performance Foundation & Shared Formatters** (3/3 plans) — completed 2026-12-01
- [x] **Phase 7: Standalone Wheel Packaging, Platform Discovery & Dynamic `anchor_year`** (4/4 plans) — completed 2026-12-02
- [x] **Phase 8: Live-Feed & FX Reliability, Bounded Concurrency & Live Canaries** (6/6 plans) — completed 2026-12-02
- [x] **Phase 9: Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture** (8/8 plans) — completed 2026-12-06
- [x] **Phase 10: CI Supply-Chain Hardening, Workflow CLI Summary Helpers & Release Docs** (6/6 plans) — completed 2026-12-07

Full phase details archived in [milestones/v1.1-ROADMAP.md](milestones/v1.1-ROADMAP.md).

</details>

## Future Milestone Scope (Deferred Candidates)

### v2.0 Full-Auto Publishing (Deferred until Phase A proven across live weekly cycles)
- **PUB-V2-01**: Full-auto GitHub Actions `steamcmd +workshop_build_item` publishing using inline post-self-update 30-second TOTP (`STEAM_SHARED_SECRET`), dedicated unrestricted (`$5+`) Steam publisher account owning `227300`, `steam-workshop-prod` Environment approval, isolated matrix jobs (`summer`, `winter`), and sanitized logging (`GHSA-mj96-mh85-r574`).
- **PUB-V2-02**: Multi-day hidden-item (`visibility: 2`) Workshop verification spike proving zero `config.vdf` token rot (`#56`), Workshop metadata preservation, clean ETS2 `1.62+` `game.log.txt` loading, and SCS Workshop Uploader (`421800`) re-adoption after clearing `mod_items_data.sii`.
