# Requirements: ETS2 Country Realism

**Defined:** 2026-12-13
**Milestone:** v2.0 — Automated Workshop Publishing, Coach Realism & Patch Future-Proofing
**Core Value:** One public, open-source, reproducible pipeline generating bug-free **Summer** and **Winter** ETS2 country realism mods and multi-currency gas-station totems — preserving map-mod geometry, zones, and regions cleanly across Vanilla, ProMods, and arbitrary global Map Combos.

## v2.0 Requirements

Requirements for milestone v2.0. Each maps to exactly one roadmap phase (continuing sequential phase numbering at Phase 11).

### Patch Future-Proofing (`PATCH`)

- [x] **PATCH-01**: Maintainer can run read-only `ets2-realism baseline diff` against a local ETS2 Steam install (auto-discovered via `resolve_game_dir()`) to inspect all 6 archive domains (`version.scs`, `def.scs` countries/speed limits/fuel boards, `locale.scs` locales/`tz_*`/`fp_*`, and `dlc_*.scs` audits) with `BREAKING`/`ACTION_REQUIRED`/`INFO` severity, `--json` output, and `--fail-on-drift` exit code `2`
- [x] **PATCH-02**: Maintainer can run `ets2-realism baseline diff --check-registry` to cross-check an extracted ETS2 install against `data/mappings/ets2_countries.json`, `data/laws/countries/`, `totems.py` board mappings, and `paths.py`, flagging unmapped new `gas_*` boards, new DLC countries, and `baseline_game_version` drift in one deterministic checklist
- [x] **PATCH-03**: Maintainer can run atomic `ets2-realism baseline refresh` (supporting `--dry-run` and `--verify-build` temp Summer/Winter compile + Offline SCS Workshop Validator smoke check) to update clean-room JSON baselines with `verify_baseline_bundle()` SHA-256 verification and guards blocking writes into installed `_ets2_realism_data` site-packages or `--raw-cache-dir` inside `repo_root`
- [x] **PATCH-04**: Validator and baseline extractor handle ETS2 `1.63+` and future map DLCs cleanly by checking `leftside_traffic`/`imperial_units` against extracted baseline metadata (replacing hardcoded `slug == "uk"`), probing stripped-root HashFS v2 `dlc_*.scs` payloads (`def/country/`, `def/sign/board/`, `locale/`), and passing synthetic `1.63` + Ireland DLC regression tests

### Coach (`bus`) Realism (`COACH`)

- [x] **COACH-01**: Summer and Winter `bus` speed limits across all 36 Vanilla+DLC countries reflect verified real-world M3 Class III touring-coach statutes (EU Directive `2002/85/EC` 100 km/h limiter, Tempo-100 policies, verified seasonal Winter drops in `FI`/`EE`/`LV` and verified non-drop in `LT KET 131.3`, plus fixing `fi.json` urban motorway inversion) with clean-room primary statutory citations (`CC BY 4.0`, zero `CC BY-SA` taint)
- [x] **COACH-02**: Summer and Winter `bus` speed limits across all 20 European ProMods territories reflect verified national statutes with consistent `motorway.urban_limit` values (`IE`, `UA`, `BY`, `GE`) to prevent false urban speed-camera fines on urban motorway stretches
- [x] **COACH-03**: Automated regression tests enforce cross-class Coach speed-limit invariants (`bus <= car`, `winter <= summer`, `limit`/`max_limit` parity, `mph` bounds on `GB`/`GG`/`IM`/`JE`, preservation of `slow_road`/`uncommon` and `train`/`tram` blocks, and zero license taint), and `data/laws/speed_audit_allowlist.json` documents clean-room statutory rationales for intentional Tempo-100 / EU-limiter divergences
- [x] **COACH-04**: Quarantined monthly OSM speed audit (`audit/osm_speeds.py`, strictly behind `cli/audit_cmd.py`) supports read-only `maxspeed:coach` tag probing, and project docs / Workshop changelogs document the Coach Tempo-100 and seasonal speed-limit policy

### Phase B SteamCMD Workshop Publishing (`PUB`)

- [x] **PUB-01**: Offline-tested Python publishing primitives (`publish/{vdf,totp,steamcmd}.py`) generate strict 4-key Steamworks update VDFs (`appid "227300"`, non-zero `publishedfileid`, `contentfolder` pointing at Offline-SCS-Validated Workshop staging, sanitized `changenote` `<= 8,000` bytes; omitting `title`/`description`/`previewfile`/`visibility`) placed outside `contentfolder`, with dual-mode headless auth (post-bootstrap inline 30s 5-char Steam Guard TOTP primary + `config.vdf` fallback) and zero new PyPI dependencies (`uv.lock` untouched)
- [x] **PUB-02**: Sanitized SteamCMD runner (`publish/steamcmd.py`) executes Valve's native `steamcmd_linux.tar.gz` via `0600` `$RUNNER_TEMP` `+runscript` shredded in `finally:`, never dumps raw `~/Steam/logs/*` or credentials, scrubs all secrets and TOTP codes from stdout/stderr before emitting allowlisted diagnostics, and requires both `exit_code == 0` and explicit `Success.` + `publishedfileid` confirmation
- [x] **PUB-03**: Core-vs-Extended anomaly gate (`publish/gate.py`) evaluates `fetch_summary.json` and Offline SCS Validator results to block automated publishing on Core 36 feed outages, Core `±25%` price-spike trips, or any validator error/warning (`00001`–`00010`, `WARN 00001`/`00002`), while allowing benign non-Core Tier 3 staleness or extended-FX notices through without false pauses
- [x] **PUB-04**: Selective per-edition ledger finalizer (`publish/ledger.py`, `cli/publish_cmd.py`) decouples artifact compilation from `state/published.json` recording so each edition's SHA-256 and changelog only advance after confirmed SteamCMD upload success, enabling idempotent partial-publish recovery if one edition fails
- [x] **PUB-05**: Isolated hidden-item verification workflow (`.github/workflows/workshop-spike.yml` using GitHub Environment `workshop-sandbox`, native `steamcmd_linux.tar.gz`, 40-char SHA-pinned Actions, zero inline Python heredocs) passes a multi-day (`>= 2–3` consecutive days) empirical spike against a hidden (`visibility: 2`) test Workshop item proving durable headless auth (zero token rot), Workshop metadata preservation, clean ETS2 `1.62+` `game.log.txt` loading (`0` `[unit]`/`[mods]` errors), and `SCS Workshop Uploader` (`421800`) GUI re-adoption after clearing `mod_items_data.sii`
- [x] **PUB-06**: Production Friday `06:00 UTC` workflow (`.github/workflows/phase-a-release.yml`) runs a 4-job Phase A→B pipeline (`build-and-validate` [zero Steam secrets] → sequentially chained isolated `publish-workshop-summer` [`environment: workshop-summer`] → `publish-workshop-winter` [`environment: workshop-winter`] → `finalize-release` [zero Steam secrets]) with per-edition Offline SCS Validator re-verification, selective ledger commits, and automatic fallback to persistent Release PR + deduplicated `workshop-publish-alert` issue on any gate, auth, or upload failure
- [x] **PUB-07**: Production workflow supports safe `workflow_dispatch` controls (`dry_run`, `target_edition`, `force_publish_override`) and passes job-scoped contract tests in `tests/test_publish_workflow.py` enforcing 40-char SHA Action pins, zero inline YAML Python heredocs, zero `${{ }}` shell interpolation, strict `schedule`/`workflow_dispatch` triggers, and zero Steam secrets in build/finalize jobs

## Future Requirements (v2.x / v3.0+)

Deferred to future releases. Tracked but not in current v2.0 roadmap.

### Workshop Monitoring & Extended Audits

- **PUB-V2X-01**: Post-upload Steam Web API `ISteamRemoteStorage/GetPublishedFileDetails` read-only smoke probe verifying live `time_updated` advanced after `workshop_build_item`
- **COACH-V2X-01**: Non-European ProMods Coach (`bus`) statutory audit covering Middle East, Maghreb, and The Great Steppe territories
- **COV-V2X-01**: Re-evaluate Python 3.14+ `--cov-branch` under `sysmon` once runtime upgrades past 3.12

## Out of Scope

Explicitly excluded from v2.0. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Live Currency Exchange Rates addon (`def/economy_data.sii` `currency_ratio[]`) | Single global file conflicts with economy mods (e.g., Realistic Economy); dedicated Workshop FX mods already serve that niche |
| Auto-Seasonal 3rd Workshop edition & Spring/Autumn editions | Real-world traffic laws only have two regimes (Summer/Winter); swapping Summer/Winter twice a year is trivial |
| Standalone Windows GUI / `.exe` launcher for `compose-local` / ProMods | PyInstaller/SmartScreen packaging and maintenance overhead; deferred to v3.0+ if players request it |
| Third-party SteamCMD GitHub Actions or Dockerized SteamCMD | Documented CVEs (`GHSA-c5qx-p38x-qf5w` token log leak, `GHSA-x6gv-2rvh-qmp6` `.git/` Workshop leak) and Ubuntu 26.04 32-bit Docker seccomp failures |
| Direct ingestion of `CC BY-SA` OSM speed tables into `data/laws/` | Violates `MIT` / `CC BY 4.0` clean-room provenance (`ETS2R-INV-LICENSE-TAINT`) |
| Auto-mutating `data/laws/` or `totems.py` during `baseline refresh` | Blindly adopting SCS vanilla fuel/speed edits would reintroduce vanilla bugs; `baseline refresh` updates clean-room `data/baselines/` only |
| Running `baseline diff` against SCS game archives in GitHub Actions CI | Redistributing or downloading copyrighted ETS2 archives into public CI violates SCS/Steam EULA |

## Traceability

Which phases cover which requirements. Populated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| PATCH-01 | Phase 11 | Complete |
| PATCH-02 | Phase 11 | Complete |
| PATCH-03 | Phase 11 | Complete |
| PATCH-04 | Phase 11 | Complete |
| COACH-01 | Phase 12 | Complete |
| COACH-02 | Phase 12 | Complete |
| COACH-03 | Phase 12 | Complete |
| COACH-04 | Phase 12 | Complete |
| PUB-01 | Phase 13 | Complete |
| PUB-02 | Phase 13 | Complete |
| PUB-03 | Phase 13 | Complete |
| PUB-04 | Phase 13 | Complete |
| PUB-05 | Phase 13 | Complete |
| PUB-06 | Phase 14 | Complete |
| PUB-07 | Phase 14 | Complete |

**Coverage:**
- v2.0 requirements: 15 total
- Mapped to phases: 15
- Unmapped: 0 ✓

---
*Requirements defined: 2026-12-13*
*Last updated: 2026-12-13 after v2.0 roadmap creation (Phases 11–14 mapped)*
