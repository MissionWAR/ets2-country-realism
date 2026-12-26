# Feature Research — v2.1 New Capabilities

**Domain:** ETS2 Country Realism v2.1 — 4-Edition Local ProMods Workshop Auto-Sync, Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`), Full 225/225 Global Coach (`bus`) Speed-Limit Audit (`COACH-V2X-01` expanded), and Python 3.14 `sysmon` Branch Coverage & v2.1.0 Release Polish (`COV-V2X-01`)
**Researched:** 2026-12-26
**Confidence:** HIGH (all codebase contracts, exact 225-country registry counts, AST DAG walls, Steam Web API schema, and Python 3.14 `coverage.py` `sysmon` branch support verified directly)

> **Scope Boundary:** Existing v1.0–v2.0 features (Vanilla+DLC Core Summer/Winter build & local-sync, standalone `ets2-realism build-promods`, 55 unique European countries' Phase 12 Coach speed limits, `publish/` SteamCMD primitives with 5-part receipt, and v2.0 docs/workflows) are already shipped and are **not** re-researched here. This document covers **only** the four new v2.1 capability areas.

---

## Feature Landscape

### Table Stakes (Users & Maintainers Expect These)

Non-negotiable capabilities required for v2.1 to feel complete, safe, and cohesive with the v2.0 architecture.

| Area | Feature | Why Expected | Complexity | Notes |
| --- | --- | --- | --- | --- |
| **1. Local ProMods Sync** | **4-Edition Sequential Sync (`core` + `promods`, Summer & Winter)** | Maintainer publishes 4 Workshop items (`Core Summer`, `Core Winter`, `ProMods Summer = 3846827813`, `ProMods Winter = 3846828948`) every Friday; syncing only 2 forces manual `build-promods` + manual Workshop Uploader runs for the other 2 | MEDIUM | Extend `ets2-realism publish local-sync` with opt-in ProMods inclusion (e.g. `--include-promods` / `--promods-only` or `--edition-scope core\|promods\|all`, plus `--promods-summer-item-id` / `--promods-winter-item-id` & `--mod-dir` / `--require-all-packs`). Sequential execution prevents concurrent SteamCMD session collisions. |
| **1. Local ProMods Sync** | **Local ProMods Rebuild from Frozen Phase A Snapshots** | Zero ProMods `.scs`/def files can ever enter GitHub Actions or the public repo (Option C IP boundary); ProMods editions must compile locally from user-installed ProMods archives (`EU + TGS + ME + MA`) paired with the exact Friday `realism-snapshot-{summer\|winter}.json` (verified via `SHA256SUMS.txt`) from the downloaded Phase A bundle or `snapshots-latest` | MEDIUM | Reuses `merge/promods_builder.py:build_promods_edition()` with `snapshot_path` + `checksums_path` from the Phase A bundle (`dist/snapshots/`), writing into an ephemeral temp staging dir (never tracked repo dirs). |
| **1. Local ProMods Sync** | **Profile-Aware Offline SCS Validation (`profile="promods"`)** | `publish/vdf.py:prepare_steamcmd_upload()` currently hardcodes `validate_workshop_package(..., profile="core")` (line 456), which will falsely reject ProMods packages (e.g. >36 countries, `pm_fuel` locale modules) | LOW | Add `profile: PackageProfile = "core"` parameter to `prepare_steamcmd_upload()` so ProMods staging runs `validate_workshop_package(..., profile="promods")` with zero errors and zero warnings before writing the strict 4-key update VDF. |
| **1. Local ProMods Sync** | **Gitignored Local ProMods Ledger (`state/promods_published.local.json`)** | Public `state/published.json` MUST remain Vanilla-only (`schema_version: 1`, 36-country Core editions only) so CI diffs and public repo history never leak local ProMods pack inventories, hashes, or country counts | LOW | Reuse `PublishedLedger` (`schema_version: 1`) schema in a separate gitignored file `state/promods_published.local.json` (add to `.gitignore`; explicitly **excluded** from `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` so `--git-commit` never stages it). Compute canonical SHA-256 via `compute_workshop_canonical_sha256()` (stripping `package_version`) to skip unchanged ProMods uploads idempotently. |
| **1. Local ProMods Sync** | **Launcher & Config Support (`scripts/local_workshop_sync.{ps1,cmd}`)** | Maintainer runs weekly Friday sync via Task Scheduler or double-click `.cmd` with zero secrets in `scripts/local_workshop_sync.local.json` | LOW | Extend `local_workshop_sync.ps1` with `-IncludeProMods`, `-ProModsSummerItemId`, `-ProModsWinterItemId`, `-ModDir`, `-RequireAllPacks`, env vars (`STEAM_PROMODS_SUMMER_ITEM_ID`, `STEAM_PROMODS_WINTER_ITEM_ID`, `ETS2_MOD_DIR`), and matching JSON keys in `local_workshop_sync.local.json` while preserving the strict forbidden-secret-key rejection guard. |
| **2. Steam Web API Probe** | **Read-Only `GetPublishedFileDetails` Smoke Probe (`PUB-V2X-01`)** | SteamCMD can occasionally return `Success.` while Valve's Workshop backend delays or drops item propagation; verifying live `time_updated` advanced confirms subscribers actually see the new build | MEDIUM | Unauthenticated HTTPS `POST` (`application/x-www-form-urlencoded`: `itemcount=1&publishedfileids[0]=<id>`) to `https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/`. Zero API keys or Steam secrets required. |
| **2. Steam Web API Probe** | **Pre-Upload Baseline Capture + Bounded Post-Upload Polling** | Comparing `post.time_updated > pre.time_updated` requires knowing the item's `time_updated` *before* `workshop_build_item` executes, plus bounded retry/backoff because Steam's public API edge cache often lags 3–15 seconds behind Workshop commit | MEDIUM | Capture baseline `time_updated` right before `run_steamcmd_publish()` (non-fatal if initial query fails — fall back to `post.time_updated >= upload_started_epoch - skew_tolerance`); post-upload poll with bounded attempts (e.g. `3`–`4` attempts with short backoff, per-request timeout `<= 10s`, total cap `<= 30s`). |
| **2. Steam Web API Probe** | **Warn-by-Default Receipt/Summary + `--strict-smoke-probe` Opt-In Hard Fail** | Transient Valve Web API 502/503 outages or CDN caching delays must NOT roll back a confirmed 5-part SteamCMD upload receipt or cause duplicate re-uploads by default; strict operators can still opt in to hard failure | LOW | Attach a structured `SmokeProbeResult` (`status: "confirmed" \| "stale_timestamp" \| "api_error" \| "skipped"`, `pre_time_updated`, `post_time_updated`, `attempts`, `http_status`, `detail`) to `LocalSyncEditionOutcome` / `SteamCmdPublishReceipt` (optional nullable field preserving `schema_version: 1` backward compatibility), render clearly in text/JSON/step-summary, and fail edition/exit non-zero **only** when `--strict-smoke-probe` is explicitly set. |
| **3. Global Coach Audit** | **Exact 170 Remaining Non-European Countries Statutory Coach (`bus`) Audit** | Phase 12 audited **55** unique European countries (`36` Vanilla+DLC + `20` ProMods EU overlapping on `XK`); the remaining **170** territories (`55 + 170 = 225`) in `data/laws/countries/` are used directly by ProMods ME/MA/TGS and `compose-local` map combos and currently contain unverified v1.0 baseline `bus` values | HIGH | Audit all **170** remaining `data/laws/countries/*.json` files against clean-room primary national traffic statutes (`CC BY 4.0` — zero OSM `CC BY-SA` copying), applying regional statutory M3 Class III touring-coach policy (noting EU `2002/85/EC` 100 km/h limiter does **not** apply outside Europe). |
| **3. Global Coach Audit** | **3-Class `motorway.urban_limit` Parity Across Remaining 22 ProMods Territories** | Direct inspection proves **exactly 22** of the 170 remaining territories (`AM, AZ, GL` + 8 PM ME + 4 PM MA + 7 PM TGS) currently set `motorway.urban_limit == local_road.urban_limit` (50/60/80 km/h), while all 148 other territories already have `motorway.urban_limit == motorway.limit` | MEDIUM | Apply the exact Phase 12 rule: enforce 3-class (`car`, `truck`, `bus`) `motorway.urban_limit` parity on motorway-bearing countries (`AM, AZ, CN, DZ, EG, IL, IQ, JO, KG, KZ, LB, LY, MA, SA, SY, TJ, TM, TN, UZ` — verifying urban-motorway exceptions like `IL`/`SA` statutorily) while preserving microstate/no-motorway `motorway.urban_limit == local_road.urban_limit` on `GL` (Greenland) and any verified no-motorway territories (e.g. `PS`, `MN`). |
| **3. Global Coach Audit** | **Full 225/225 Regression Pins + Clean-Room `speed_audit_allowlist.json` Rationales** | Prevents future drift or accidental `bus == truck` regressions across all 225 territories and keeps the monthly quarantined OSM drift audit signal clean | MEDIUM | Extend `tests/test_coach_speed_limits.py` to pin all **225/225** Summer & Winter `bus` tuples (split cleanly into audited European 55 + audited Global 170, verifying `len(ALL) == 225`), verify `0` `ETS2R-INV-LICENSE-TAINT` violations, and document statutory divergences in `data/laws/speed_audit_allowlist.json`. |
| **4. Py3.14 Coverage & Polish** | **Python 3.14 Primary CI + Fast `sysmon` Branch Coverage (`>= 85%`)** | Python 3.14 + `coverage.py` 7.9.1+ enables fast `PEP 669` `sysmon` branch coverage (previously impossible on 3.12 without slow `ctrace`), catching untested error/fallback branches across `publish/` and `merge/` | MEDIUM | Upgrade primary CI `quality` job in `.github/workflows/ci.yml` to Python `3.14`, enable `--cov-branch` with `COVERAGE_CORE=sysmon` and `--cov-fail-under=85`, and raise/maintain combined line+branch coverage comfortably above `85%`. |
| **4. Py3.14 Coverage & Polish** | **Python 3.12 Compatibility CI Job (`requires-python = ">=3.12"`)** | Standalone wheel users on LTS Linux/macOS/Windows still run Python 3.12; upgrading primary CI to 3.14 without a 3.12 test job risks silently introducing 3.13/3.14-only stdlib syntax or APIs | LOW | Add a lightweight `compat-py312` job in `.github/workflows/ci.yml` running offline `pytest` (no `--cov-branch` so it stays fast without `ctrace` fallback) + wheel smoke test on Python `3.12`, while keeping `requires-python = ">=3.12"`, `ruff.target-version = "py312"`, and `basedpyright.pythonVersion = "3.12"`. |
| **4. Py3.14 Coverage & Polish** | **Closure of 3 Minor v2.0 Advisories + `2.1.0` Version Bump** | Closes all remaining non-blocking items from `v2.0-MILESTONE-AUDIT.md` and aligns package metadata (`pyproject.toml` is still `1.1.0`) with the `v2.1` release | LOW | (1) Simplify `publish/_io.py:is_dir_junction()` (and optionally `validate/workshop.py:_is_dir_junction()`) to direct `path.is_junction()`; (2) fix `_MD_ITALIC_ASTERISK_RE` in `publish/vdf.py` so parenthesized/comma-adjacent globs like `(*.sii) and (*.sui)` keep `*`; (3) add `--retry 3 --retry-delay 5 --max-time 60` to both `curl` lines in `.github/workflows/phase-a-release.yml:346,499`; (4) bump `pyproject.toml`, `src/ets2_realism/__init__.py` fallback, `uv.lock`, and synced docs to `2.1.0`. |

---

### Differentiators (High Value, Aligned with Core Value)

Capabilities that go beyond bare minimums and materially improve operator confidence, determinism, and safety.

| Area | Feature | Value Proposition | Complexity | Notes |
| --- | --- | --- | --- | --- |
| **1. Local ProMods Sync** | **Automatic ProMods Changenote Synthesis from Core Changelog + ProMods Pack Manifest** | ProMods Workshop subscribers see accurate, concise plain-text release notes (build date, ISO-week version, discovered ProMods packs e.g. `EU + TGS + ME + MA`, patched country count, and summary of weekly fuel/speed changes) capped cleanly at `<= 8,000` UTF-8 bytes | LOW | Reuses `format_plain_text_changenote()` in `publish/vdf.py`; avoids stale generic one-liners while never leaking local filesystem paths or usernames. |
| **1. Local ProMods Sync** | **Fallback Snapshot Acquisition from Rolling `snapshots-latest` GitHub Release** | Allows `--promods-only` local sync (e.g. immediately after a new ProMods 2.86 release mid-week when no new Friday Phase A artifact exists or retention expired) using `gh release download snapshots-latest` + `SHA256SUMS.txt` verification | LOW | Reuses `registry/snapshot.py:verify_snapshot_file()` with constant-time `hmac.compare_digest`; still defaults to the Phase A bundle's `dist/snapshots/` when running full 4-edition Friday sync so Core and ProMods are 100% snapshot-identical. |
| **1. Local ProMods Sync** | **Per-Edition Independent Isolation Across All 4 Editions** | A failed ProMods build/upload (e.g. missing local ProMods archive or expired ProMods item ID) never blocks or rolls back already-succeeded Core Summer/Winter uploads or Core ledger finalization, and vice versa | MEDIUM | Mirrors Phase 14's per-edition selective ledger finalization: Core updates `state/published.json`, ProMods updates `state/promods_published.local.json`; each edition reports its own status (`uploaded`, `skipped_unchanged`, `dry_run_prepared`, `failed`, `skipped_not_targeted`). |
| **2. Steam Web API Probe** | **Injectable Transport Seam + Zero-New-Dependency Probe Module** | Keeps `uv.lock` frozen with zero new PyPI deps and preserves `publish/`'s AST DAG wall (`httpx` forbidden in `publish/`) via stdlib `urllib.request` + strict `https://api.steampowered.com/` allowlist + injectable `http_post` callable for 100% deterministic offline unit tests | LOW | Also validates `response.publishedfiledetails[0].result == 1` and matching `publishedfileid` string, guarding against malformed JSON, redirected hosts, oversized bodies (`read_stream_bounded` / bounded read), and `visibility != 0` warnings. |
| **2. Steam Web API Probe** | **Cloud Phase B & `steamcmd-run` CLI Reuse** | Exposing `--smoke-probe` / `--strict-smoke-probe` directly on `ets2-realism publish steamcmd-run` as well as `publish local-sync` means both local operators and opt-in Cloud Phase B (`phase-a-release.yml`) / `workshop-spike.yml` get identical post-upload verification | LOW | Default off or opt-in on raw `steamcmd-run` (to keep existing low-level unit/CLI contracts backward-compatible) and enabled by default (warn-only) on `publish local-sync`. |
| **3. Global Coach Audit** | **Explicit Regional Statutory Policy Taxonomy (EU vs Non-EU Limiter Regimes)** | Documenting clearly in `docs/USER_GUIDE.md` & `speed_audit_allowlist.json` that non-European jurisdictions do NOT follow EU Directive `2002/85/EC` (e.g., US `70 mph`, Australia `100 km/h` ADR 65 speed limiter, Japan `100 km/h` expressway, GCC `100 km/h` vs `80 km/h`, CIS/TGS `90 km/h`) prevents contributor confusion and false bug reports | LOW | Directly strengthens clean-room provenance and maps cleanly onto the 10-region inventory below. |
| **4. Py3.14 Coverage & Polish** | **Targeted Branch-Coverage Gap Hardening (`publish/`, `merge/`, `cli/`)** | Switching from line-only (`91.56%`) to combined line+branch coverage typically drops reported percentages by 4–8 percentage points; adding targeted tests for untested `if/else` error branches keeps CI comfortably above `85%` (target `>= 88%`) while catching real edge-case bugs | MEDIUM | Especially impactful for the new ProMods local-sync and Steam Web API smoke-probe code paths plus existing `publish/local_sync.py` / `publish/vdf.py` edge cases. |

---

### Anti-Features (Commonly Requested, Explicitly DO NOT Build)

Features that create license contamination, IP/security leaks, schema breakage, or operational fragility.

| Anti-Feature | Why Requested | Why Problematic | Better Alternative |
| --- | --- | --- | --- |
| **Cloud GitHub Actions Auto-Publishing for ProMods Editions** | "Why not publish all 4 editions in `phase-a-release.yml`?" | Violates Option C IP boundary & ProMods EULA: building ProMods Companion requires proprietary ProMods `.scs` archives, which must NEVER be uploaded to GitHub Actions, git repos, or public artifacts. Also violates zero-cloud-secret protection for primary Steam account `76561198446171414`. | Keep ProMods builds and uploads strictly local via `publish local-sync` + native SteamCMD `cached_login`. |
| **Storing ProMods Hashes/Editions in Public `state/published.json`** | "Keep one single ledger file for all 4 editions." | Breaks locked `state/published.json` `schema_version: 1` (`editions: dict[Season, PublishedEditionState]` with `extra="forbid"`), breaks Phase A CI diff-gating, and leaks private local ProMods pack versions/filenames into public Git history. | Use a separate gitignored `state/promods_published.local.json` with identical `PublishedLedger` v1 schema, excluded from `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`. |
| **Using `ISteamRemoteStorage/GetPublishedFileDetails` to Mutate/Write or Requiring a Steam Web API Key** | "Use an authenticated Steamworks Web API key for richer Workshop queries." | Introduces a secret (`STEAM_WEB_API_KEY`) into local/CI environments for zero benefit: `GetPublishedFileDetails/v1` is public and unauthenticated for public Workshop items (`visibility == 0`). | Keep the smoke probe 100% read-only and unauthenticated; degrade gracefully with a warning on hidden/friends-only items where public `GetPublishedFileDetails` omits `time_updated`. |
| **Hard-Failing Local Sync by Default When Steam Web API Lags or Returns 5xx** | "Fail the build immediately if `time_updated` didn't change on the first check." | Steam's public Web API frequently caches `publishedfiledetails` for 5–60s or returns transient 502/503s even after `workshop_build_item` succeeded. Hard-failing by default would leave the local ledger un-advanced after a live upload, causing redundant uploads next run. | Warn by default (preserving 5-part SteamCMD receipt as source of truth for ledger advancement) and offer opt-in `--strict-smoke-probe` for operators who want hard exit-code failure. |
| **Copying OSM `maxspeed:coach` / `westnordost/osm-legal-default-speeds` Values into `data/laws/countries/`** | "Automate the 170-country Coach audit directly from OSM data." | **Severe license-taint violation (`ETS2R-INV-LICENSE-TAINT`)**: OSM data is `ODbL` / `CC BY-SA` and cannot feed `CC BY 4.0` curated law files or mod builds. | Audit strictly from primary national statutes, road-traffic acts, transport ministry gazettes, and clean-room legal references; keep `audit/osm_speeds.py` quarantined as a read-only drift advisor only. |
| **Inventing Unverified Calendar-Based Winter Coach Speed Drops Outside Europe** | "Give Canada, Japan, Mongolia, and Kazakhstan winter drops like Finland/Estonia." | Factually inaccurate: unlike Finland/Estonia, non-European snow-belt jurisdictions (`CA`, `JP`, `KZ`, `MN`, `CN`, `US`, `KG`) do **not** have statutory calendar-based national winter speed-limit drops for coaches — they use dynamic Variable Speed Limits (VSL), mandatory winter tires/chains, or ad-hoc weather orders. | Keep `winter == summer` for non-European territories unless a primary national statute mandates a fixed calendar winter speed reduction, and document this policy explicitly. |
| **Enabling `--cov-branch` Under `COVERAGE_CORE=sysmon` on Python 3.12 CI** | "Run identical branch coverage on both 3.14 and 3.12 jobs." | CPython 3.12 lacks PEP 669 branch-arc hooks; `coverage.py` emits fallback warnings and drops to slow `ctrace` on 3.12. | Run `--cov-branch` with `COVERAGE_CORE=sysmon` on the primary **Python 3.14** CI job; run the **Python 3.12** compatibility job without `--cov` (fast functional + wheel smoke verification). |
| **Adding `httpx` or `merge/` Imports Directly Inside `src/ets2_realism/publish/`** | "Just import `build_promods_edition` and `httpx` in `publish/local_sync.py`." | Breaks `tests/test_cli_scaffold.py:test_phase5_ast_dag_isolation_walls` (which enforces `publish/` cannot import `fetch`, `merge`, `audit`, `cli`, `httpx`, or `openpyxl`). | Inject a `ProModsBuilder` protocol/callback from `cli/publish_cmd.py` (top of DAG) into `publish/local_sync.py`, and use stdlib `urllib.request` (with injectable transport) for the read-only Steam Web API smoke probe. |

---

## Exact Scope & Regional Breakdown of the Remaining Unaudited Countries (`data/laws/countries/`)

### Critical Count Reconciliation (`55 + 170 = 225`, Not `56 + 169`)

Direct programmatic inspection of `data/laws/countries/*.json` (`225` files), `data/mappings/ets2_countries.json`, and `tests/test_coach_speed_limits.py` establishes the **exact** baseline count:

- **Total territories in registry:** **`225`**
- **Vanilla+DLC Core (`vanilla_1_62 == true`):** **`36`** (`AL, AT, BA, BE, BG, CH, CZ, DE, DK, EE, ES, FI, FR, GB, GR, HR, HU, IS, IT, LT, LU, LV, ME, MK, NL, NO, PL, PT, RO, RS, RU, SE, SI, SK, TR, XK`)
- **ProMods Europe audited in Phase 12 (`PROMODS_EU_20_ISO2S`):** **`20`** (`AD, AX, BY, CY, FO, GE, GG, GI, IE, IM, JE, LI, MC, MD, MT, SJ, SM, UA, VA, XK`)
- **Overlap:** **`XK` (Kosovo)** belongs to **both** sets (`36 + 20 - 1 = 55` unique European countries pinned in `tests/test_coach_speed_limits.py:AUDITED_EUROPEAN_ISO2S`).
- **Exact remaining unaudited territories for v2.1:** **`170`** (`225 - 55 = 170`).
  - *Note:* Three territories present in `merge/promods_fuel.py:PM_EU_PREFIX_TO_ISO2` — **`AM` (Armenia), `AZ` (Azerbaijan), and `GL` (Greenland)** — were **not** in Phase 12's 55-country set and are included inside these **170** remaining territories.

### Current Baseline Telemetry Across the 170 Unaudited Territories

Verified directly against all 170 JSON files in `data/laws/countries/`:

- **Lane schema:** `170/170` use canonical 3-lane structure (`local_road`, `expressway`, `motorway`; zero `slow_road` entries outside `BG`/`RO`/`TR`).
- **`bus.max_limit` invariant:** `170/170` already satisfy `bus.max_limit == bus.limit` and `bus <= car`.
- **`bus` vs `truck` split:** **`74/170`** currently have `bus == truck` (identical across all 3 lanes — prime candidates for statutory verification where coaches legally travel faster than heavy trucks); **`96/170`** already have `bus != truck` (still requiring clean-room statutory verification and accuracy fixes).
- **Speed units:** **`155`** `kmh` + **`15`** `mph` (`AG, BM, BS, DM, FK, GD, KN, KY, LC, LR, PR, TC, US, VC, VG` — plus 4 European mph `GB, GG, IM, JE` = 19 total mph territories).
- **Seasonal winter rules:** **`0/170`** currently differ between `summer` and `winter`. Research confirms statutory calendar-based winter speed drops for coaches are a Nordic/Baltic phenomenon (`FI`, `EE`); non-European snow-belt nations (`CA`, `JP`, `KZ`, `MN`, `CN`, `US`, `KG`) rely on dynamic variable speed limits (VSL), mandatory winter tires/chains, or ad-hoc weather orders rather than calendar drops.
- **`motorway.urban_limit` parity (100% localized discovery):**
  - **Exactly `22/170`** countries currently lack `motorway.urban_limit` parity (`motorway.urban_limit == local_road.urban_limit` instead of `motorway.limit`).
  - **Every single one of those 22 countries is in Groups 1–4 (ProMods EU-Fringe, ME, MA, TGS)!**
  - All **`148/170`** territories in Groups 5–10 **already** have `motorway.urban_limit == motorway.limit` across `car`, `truck`, and `bus`.

### Verified 10-Region Partition of All 170 Unaudited Territories (`sum = 170`)

| # | Region / Map-Ecosystem Group | Count | `bus == trk` | `bus != trk` | `mph` | Missing `mw.urban` Parity | Exact ISO-2 Codes | Key Statutory & Regulatory Patterns to Verify |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| **1** | **ProMods EU-Fringe (Caucasus & Arctic)** | **3** | 0 | 3 | 0 | **3** | `AM, AZ, GL` | `AM`/`AZ`: CIS-derived Traffic Codes (typically 90 km/h interurban/motorway coaches, urban 60 km/h); evaluate 3-class `motorway.urban_limit` parity. `GL`: Danish/Greenlandic traffic rules, **no motorways** → preserve `motorway.urban_limit == 50` (microstate/no-motorway rule). |
| **2** | **ProMods Middle East (`PM ME`)** | **8** | 0 | 8 | 0 | **8** | `EG, IL, IQ, JO, LB, PS, SA, SY` | High-priority ProMods Companion territories. `IL` (100 km/h motorway, 90 expressway, 80 rural, 50 urban; verify urban motorway 80/90 vs 100); `SA` (Saudi Traffic Law: 100 km/h highway coaches, 80 urban ring/motorways vs 60 local); `EG`/`JO`/`IQ`/`LB`/`SY` (80–100 km/h coach ceilings); `PS` (no full motorway network → verify whether microstate non-mutation applies). |
| **3** | **ProMods Maghreb (`PM MA`)** | **4** | 0 | 4 | 0 | **4** | `DZ, LY, MA, TN` | High-priority ProMods Companion territories. French-influenced Code de la Route: `MA` (Code de la Route Law 52-05: 100 km/h motorway/autoroute for heavy coaches, 80/90 rural), `DZ` (100 km/h autoroute, 80 rural), `TN` (90–100 km/h autoroute), `LY` (100 km/h motorway). All 4 need 3-class `motorway.urban_limit` parity audit. |
| **4** | **ProMods The Great Steppe (`PM TGS`)** | **7** | 0 | 7 | 0 | **7** | `CN, KG, KZ, MN, TJ, TM, UZ` | High-priority ProMods Companion + TGS/Asia combo territories. CIS PDD pattern (`KZ, KG, TJ, TM, UZ` — 90 km/h belted intercity coaches on motorways/rural vs 70/80 for non-intercity; `UZ` 2022–2024 urban 60 km/h reform); `CN` (Road Traffic Safety Law Implementation Regs Art. 78: large passenger buses **100 km/h** expressway/motorway, 80 rural, 50 urban); `MN` (verify whether national motorway network warrants parity or non-motorway preservation). |
| **5** | **Remaining Middle East & Iran (GCC + IR/YE)** | **7** | 3 | 4 | 0 | 0 | `AE, BH, IR, KW, OM, QA, YE` | GCC heavy-vehicle speed limiters (80 km/h trucks, 80–100 km/h coaches: `AE` 100 km/h buses on Abu Dhabi/Dubai highways with 100 km/h limiter; `QA`/`KW`/`BH` 80–100 km/h; `OM` 100 km/h); `IR` (Iranian Traffic Regs: **110 km/h** daytime motorway coaches — verify vs 100/110 statutory rule, no EU limiter). |
| **6** | **East, South & Southeast Asia** | **25** | 13 | 12 | 0 | 0 | `AF, BD, BN, BT, HK, ID, IN, JP, KH, KP, KR, LA, LK, MM, MO, MV, MY, NP, PH, PK, SG, TH, TL, TW, VN` | Major `compose-local` maps (Project Japan, JRR, SEA, RoC, Beyond). `JP` (Road Traffic Act: large passenger bus **100 km/h** national expressway vs 90 km/h heavy truck since 2024!); `KR` (100–110 km/h expressway buses, 110 on high-speed expressways / 100 standard); `TW` (100 km/h freeway large bus); `MY` (90 km/h heavy vehicle / express bus limiter); `ID` (80 km/h toll/bus); `SG` (60 km/h / 70 km/h bus speed limiter — verify LTA statutory cap); `HK` (70 km/h franchised/coach cap); `IN` (MoRTH 2018 notification: **100 km/h** expressway, 90 four-lane highway, 70/80 rural); `PK` (NHMP **110 km/h** motorway LTV/PSV coach vs 100 truck); `VN` (Circular 38/2024 / 31/2019: 80–90 km/h >30-seat coaches on dual/expressway, 100 motorway); `TH` (2021 Ministerial Reg: 90–100 km/h); `PH`/`LK`/`BD`/`BN`/`KH`/`LA`/`MM`. |
| **7** | **North America, Central America & Caribbean** | **34** | 23 | 11 | **13** | 0 | `AG, AW, BB, BM, BS, BZ, CA, CR, CU, CW, DM, DO, GD, GP, GT, HN, HT, JM, KN, KY, LC, MQ, MX, NI, PA, PM, PR, SV, SX, TC, TT, US, VC, VG` | `US` (federal FMCSA has no national speed limiter; state interstates typically **65–70 mph** for motorcoaches — matches car 70 mph on most interstates, `mph` `<= 75` invariant); `CA` (provincial 100–110 km/h, Ontario/Quebec **105 km/h** heavy truck limiter doesn't cap coaches below 100 km/h; verify 100 km/h baseline); `MX` (SCT Reglamento de Tránsito: **95 km/h** autobuses on federal highways/autopistas vs 80 trucks); French overseas territories (`GP, MQ, PM` follow French Code de la Route — **100 km/h** belted coach on dual/motorway where present, 80 rural); 13 `mph` territories (strict `<= 75 mph` guard, e.g., `BM` 22 mph / 35 km/h universal island limit, `PR` 55–65 mph). |
| **8** | **South America & South Atlantic** | **14** | 6 | 8 | **1** | 0 | `AR, BO, BR, CL, CO, EC, FK, GF, GY, PE, PY, SR, UY, VE` | Major `compose-local` maps (EAA, SemEuropa). `BR` (CTB Art. 61: **90 km/h** heavy vehicles including ônibus on rodovias — matches `bus == truck == 90`); `AR` (Ley 24.449 Art. 51: **90 km/h** ómnibus on rutas/autopistas vs 80 trucks); `CL` (Ley 18.290: **100 km/h** interurban buses on rural/motorways vs 90 trucks); `CO` (Ley 2251/2022: **80 km/h** public passenger transport on national highways); `PE` (RNT: **90 km/h** interprovincial buses); `EC` (LOTTTSV: **90 km/h** perimetral/carretera buses vs 70 trucks); `UY` (90 km/h); `GF` (French overseas department, Code de la Route); `FK` (`mph`, 40 mph open / 25 urban). |
| **9** | **Sub-Saharan Africa & Western Sahara** | **52** | 15 | 37 | **1** | 0 | `AO, BF, BI, BJ, BW, CD, CF, CG, CI, CM, CV, DJ, EH, ER, ET, GA, GH, GM, GN, GQ, GW, KE, KM, LR, LS, MG, ML, MR, MU, MW, MZ, NA, NE, NG, RE, RW, SC, SD, SL, SN, SO, SS, ST, SZ, TD, TG, TZ, UG, YT, ZA, ZM, ZW` | `ZA` (National Road Traffic Act Reg 293: **100 km/h** buses/minibuses >9t vs 80 km/h heavy goods vehicles); `NA`/`BW`/`SZ`/`MZ` (100 km/h SADC-aligned coach ceiling vs 80 trucks); `KE`/`TZ`/`UG` (East African Community **80 km/h** mandatory PSV speed governor for buses); `NG` (FRSC: **90 km/h** commercial buses on expressways); `RE`/`YT` (French overseas departments — Code de la Route); `LR` (only African `mph` territory); Francophone West/Central Africa (`SN, CI, CM, BF, BJ, ML, NE, TG, TD, GA, CG, CD, GN, MR, CF, DJ, MG, KM`) generally 80–90 km/h coach ceilings. |
| **10** | **Oceania** | **16** | 14 | 2 | 0 | 0 | `AU, FJ, FM, KI, MH, NC, NR, NZ, PF, PG, PW, SB, TO, TV, VU, WS` | `AU` (ADR 65/00 mandatory **100 km/h** road-speed limiter on heavy omnibuses >14.5t GVM → `bus == truck == 100` on rural/motorway); `NZ` (Land Transport Rule: Setting of Speed Limits — **90 km/h** heavy motor vehicles including buses >3.5t → `bus == truck == 90`); `NC`/`PF` (French overseas collectivities, 80–90 km/h); Pacific Island microstates (`FJ, FM, KI, MH, NR, PG, PW, SB, TO, TV, VU, WS`) low island limits (35–65 km/h), no motorways. |
| **Total** | **All Remaining Unaudited Territories** | **170** | **74** | **96** | **15** | **22** | **170 unique ISO-2 codes** (`55 + 170 = 225`) | **Zero license taint (`CC BY 4.0` primary statutes only); zero calendar winter drops unless statutorily verified.** |

---

## Observable User & Operator Behavior (End-to-End)

### 1. 4-Edition Local ProMods Auto-Sync (`publish local-sync` + `scripts/local_workshop_sync.{ps1,cmd}`)

- **Edition targeting:** Existing `--target-edition all|summer|winter` continues to control season(s); add an orthogonal scope flag (e.g. `--include-promods` / `--promods-only`, or `--pack-scope core|promods|all`, defaulting to `core` for 100% backward compatibility with existing v2.0 scripts/tests, while `local_workshop_sync.local.json` can set `"include_promods": true` + `"promods_summer_item_id": "3846827813"` + `"promods_winter_item_id": "3846828948"`).
- **Snapshot provenance:**
  - When syncing `core` + `promods` together (Friday default): extracts `dist/snapshots/realism-snapshot-{summer|winter}.json` + `SHA256SUMS.txt` directly from the same downloaded `phase-a-release-bundle`, guaranteeing bit-exact price/speed parity across all 4 Workshop items.
  - When syncing `--promods-only` without `--bundle-dir`: downloads `realism-snapshot-{summer|winter}.json` + `SHA256SUMS.txt` from the rolling `snapshots-latest` GitHub Release via `gh release download snapshots-latest` (verified with `verify_snapshot_file()`).
- **Local ProMods pipeline per targeted season:**
  1. Discover local ProMods archives via `discover_promods_packs()` (auto-discovered via `paths.resolve_mod_dir()` or explicit `--mod-dir`, optional `--require-all-packs`).
  2. Compile standalone ProMods Workshop tree into `<ephemeral_root>/promods-build/` via injected `build_promods_edition(edition, ..., snapshot_path=..., checksums_path=...)` — automatically runs Offline SCS Validator (`profile="promods"`) and fails closed on any error/warning.
  3. Compute `compute_workshop_canonical_sha256()` (manifest `package_version` normalized to `__CANONICAL__`) and diff-gate against gitignored `state/promods_published.local.json`. If unchanged and not `--force`, mark `skipped_unchanged` with zero SteamCMD call.
  4. Resolve next ISO-week `package_version` against `state/promods_published.local.json` (if unchanged vs previous run, keep version; if changed, re-stamp or compute version cleanly before `prepare_steamcmd_upload(..., profile="promods")`).
  5. Execute sequential `run_steamcmd_publish(..., auth_mode="cached_login")` + post-upload Steam Web API smoke probe.
  6. Advance `state/promods_published.local.json` **only** for confirmed `ok == true` ProMods editions (never touching public `state/published.json`, never staging `state/promods_published.local.json` under `--git-commit`).
- **Exit codes preserved:** `0` = all targeted editions succeeded/skipped cleanly; `2` = blocked by Core anomaly/validator gate (runs before any uploads); `1` = runtime/config/upload/strict-probe failure.

### 2. Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`)

- **Request contract:** `POST https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/` with `Content-Type: application/x-www-form-urlencoded` body `itemcount=1&publishedfileids[0]=<publishedfileid>`, bounded timeout (e.g. `10s`), `User-Agent` header, strict HTTPS URL check, and bounded response read (e.g. `<= 1 MiB`).
- **Pre/Post lifecycle:**
  1. **Pre-upload:** Best-effort query right before `run_steamcmd_publish()` records `pre_time_updated` (int Unix epoch) and `upload_started_at = int(time.time())`. If pre-query fails (e.g. network hiccup), record `pre_time_updated = None` and proceed with upload.
  2. **Post-upload (only when SteamCMD receipt `ok == True`):** Poll up to `max_attempts` (default `3`, e.g. sleep `3s`, `6s` between retries) until `detail.result == 1` and (`post_time_updated > pre_time_updated` when baseline captured, or `post_time_updated >= upload_started_at - 120` when baseline unavailable).
- **Verdict semantics:**
  - `confirmed`: `time_updated` strictly advanced (prints exact `pre -> post` delta in seconds).
  - `stale_timestamp`: API responded `200`/`result == 1` across all retries, but `time_updated` did not advance (warns by default; fails edition/CLI exit `1` **only** with `--strict-smoke-probe`).
  - `api_error`: HTTP non-200, timeout, JSON parse error, or `detail.result != 1` (e.g. private/hidden item) — warns by default; fails **only** with `--strict-smoke-probe`.
  - `skipped`: `--dry-run`, `--no-smoke-probe`, or upload itself failed (`receipt.ok == False`).
- **Reporting:** Recorded on `SteamCmdPublishReceipt` (optional `smoke_probe: WorkshopSmokeProbeResult | None = None`) and `LocalSyncEditionOutcome`, surfaced in `render_local_sync_summary_text()`, `render_publish_receipt_step_summary_markdown()`, and JSON output — never leaking credentials or raw un-sanitized response HTML.

### 3. Full 225/225 Global Coach (`bus`) Speed-Limit Audit

- Every one of the **225** files in `data/laws/countries/*.json` contains statutorily verified Summer & Winter `bus` speed limits (`limit`, `urban_limit`, `max_limit == limit`), respecting `mph <= 75` across all 19 `mph` territories and `bus <= car` across all 225 territories.
- All motorway-bearing ProMods ME/MA/TGS/EU-fringe countries carry 3-class `motorway.urban_limit` parity (eliminating false 50/60 km/h urban motorway fines in ProMods Companion & `compose-local`), while no-motorway territories (`GL`, verified microstates) preserve `motorway.urban_limit == local_road.urban_limit`.
- `data/laws/speed_audit_allowlist.json` documents clean-room primary statutory rationales for every intentional non-European `bus` divergence from OSM defaults (zero OSM/Wikipedia `CC BY-SA` copying; `ets2-realism audit taint` passes `0` violations).
- `tests/test_coach_speed_limits.py` pins all `225/225` countries (55 European + 170 Global), verifies 3-class `motorway.urban_limit` parity on motorway ProMods territories, and asserts zero seasonal regressions.

### 4. Python 3.14 `sysmon` Branch Coverage & v2.1.0 Release Polish

- Primary CI job (`quality` in `.github/workflows/ci.yml`) runs on **Python `3.14`** with `COVERAGE_CORE=sysmon`, `pytest ... --cov=ets2_realism --cov-branch --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail`, `ruff`, `basedpyright`, `audit taint`, and external-CWD standalone wheel smoke test.
- Lightweight `compat-py312` CI job runs on **Python `3.12`** (offline `pytest` without `--cov` + wheel smoke test), proving `requires-python = ">=3.12"` compatibility remains unbroken while `ruff` (`target-version = "py312"`) and `basedpyright` (`pythonVersion = "3.12"`) continue gating against 3.13/3.14-only syntax.
- All 3 minor v2.0 advisory items closed with regression tests:
  1. `src/ets2_realism/publish/_io.py:is_dir_junction()` calls `path.is_junction()` directly (and `validate/workshop.py:_is_dir_junction()` can be cleaned up consistently).
  2. `src/ets2_realism/publish/vdf.py:_MD_ITALIC_ASTERISK_RE` preserves `*` in parenthesized/comma-adjacent extension globs like `(*.sii) and (*.sui)` while still stripping real Markdown `*italics*`.
  3. `.github/workflows/phase-a-release.yml` lines `346` & `499` mirror `workshop-spike.yml`'s `curl -fsSL --retry 3 --retry-delay 5 --max-time 60`.
- `pyproject.toml`, `src/ets2_realism/__init__.py` fallback, `uv.lock`, and synced docs (`README.md`, `docs/ARCHITECTURE.md`, `docs/CLI_REFERENCE.md`, `docs/WORKSHOP_PUBLISHING.md`, `docs/USER_GUIDE.md`) updated cleanly to **`2.1.0`** with `tests/test_docs_sync.py` passing.

---

## Feature Dependencies

```
[v2.0 publish/local_sync.py + scripts/local_workshop_sync.ps1]
    ├── requires ──> [publish/vdf.py: profile="core"|"promods" parameter]
    ├── requires ──> [CLI-injected ProModsBuilder protocol (preserves publish/ != merge/ AST wall)]
    ├── requires ──> [Gitignored state/promods_published.local.json (keeps public state/published.json v1 Vanilla-only)]
    └── enhanced by ─> [Steam Web API Smoke Probe (stdlib urllib.request; preserves publish/ != httpx AST wall)]
                           └── enhances ──> [publish/steamcmd.py receipt + publish/workflow_summary.py]

[Phase 12 55-Country Coach Audit (tests/test_coach_speed_limits.py)]
    └── extended by ─> [Full 170-Country Global Coach Audit (Groups 1-4 ProMods first, then Groups 5-10 Global)]
                           ├── updates ──> [data/laws/countries/*.json (170 files)]
                           ├── updates ──> [data/laws/speed_audit_allowlist.json]
                           └── updates ──> [tests/test_coach_speed_limits.py (225/225 pins)]

[All v2.1 New Features (Local ProMods Sync + Smoke Probe + 3 Advisories)]
    └── verified by ─> [Python 3.14 sysmon --cov-branch (>= 85%) + Python 3.12 Compat CI Job + 2.1.0 Bump]
```

### Critical Dependency & Architectural Wall Notes

1. **AST DAG Wall (`publish/` vs `merge/`):** `tests/test_cli_scaffold.py:test_phase5_ast_dag_isolation_walls` strictly forbids `ets2_realism.publish` from importing `ets2_realism.merge`. Therefore, `publish/local_sync.py` MUST NOT import `build_promods_edition` directly; instead, define a lightweight typed callback/Protocol in `publish/local_sync.py` and pass `merge.promods_builder.build_promods_edition` from `cli/publish_cmd.py` (which sits at the top of the DAG).
2. **AST DAG Wall (`publish/` vs `httpx`):** The same AST test forbids `httpx` inside `publish/`. Implementing `publish/smoke_probe.py` with stdlib `urllib.request` + `ssl.create_default_context()` (with an injectable `urlopen` / HTTP transport callable for offline tests) keeps `uv.lock` frozen, preserves the AST wall untouched, and adds zero third-party dependencies.
3. **`prepare_steamcmd_upload()` Profile Parameter:** `publish/vdf.py:456` currently hardcodes `profile="core"`. Adding `profile: PackageProfile = "core"` is a tiny prerequisite before ProMods upload staging can pass Offline SCS Validation.
4. **ProMods Version Resolution vs Canonical Hash:** `build_promods_edition()` stamps `package_version` into `universal/manifest.sii` during build. Because `compute_workshop_canonical_sha256()` normalizes `package_version` to `__CANONICAL__`, local-sync can build once with a provisional version (or resolve version after canonical hashing and re-stamp `universal/manifest.sii` cleanly if changed) so unchanged ProMods builds never bump ISO-week versions.
5. **Phase Ordering for Coverage & Version Bump:** Run the **Python 3.14 `sysmon` branch coverage upgrade + 3 advisories + `2.1.0` version bump** as the final phase (or upgrade tooling early and enforce the final `>= 85%` branch gate + `2.1.0` bump last) so all new v2.1 ProMods sync and smoke-probe branches are covered under `--cov-branch` before tagging `v2.1`.

---

## MVP Definition (v2.1 Scope)

### Must Ship in v2.1

- [x] **4-Edition Local ProMods Auto-Sync:** `publish local-sync` + `scripts/local_workshop_sync.{ps1,cmd}` syncing Core Summer/Winter + ProMods Summer (`3846827813`) & Winter (`3846828948`) sequentially via `cached_login`, profile-aware `prepare_steamcmd_upload(..., profile="promods")`, and gitignored `state/promods_published.local.json`.
- [x] **Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`):** Unauthenticated read-only `ISteamRemoteStorage/GetPublishedFileDetails/v1` pre/post `time_updated` verification with bounded retries, warn-by-default receipt/summary reporting, and `--strict-smoke-probe`.
- [x] **Full 225/225 Global Coach (`bus`) Audit:** Statutory verification of all **170** remaining non-European countries (Groups 1–4 ProMods 22 territories with `motorway.urban_limit` parity + Groups 5–10 148 global territories), `225/225` regression pins, and clean-room `speed_audit_allowlist.json` entries.
- [x] **Python 3.14 `sysmon` Branch Coverage + 3 Advisories + `2.1.0` Polish:** Primary CI on Python 3.14 (`--cov-branch`, `>= 85%`), lightweight Python 3.12 compatibility CI job, `_io.py` / `vdf.py` / `phase-a-release.yml` advisory fixes, and `2.1.0` version + docs sync.

### Defer to Future Milestones (v2.2+ / v3.0+)

- **ETS2 `1.63+` Baseline Adoption:** Triggered only when SCS releases ETS2 `1.63+` or new map DLCs (`baseline diff` / `baseline refresh`).
- **Standalone Windows GUI / `.exe` Launcher:** Deferred to v3.0+ to avoid PyInstaller/SmartScreen signing overhead.
- **Additional ProMods Addon Split Items:** Keep single all-in-one ProMods Companion per season (Summer & Winter) covering EU + ME + MA + TGS.

---

## Feature Prioritization Matrix

| Feature | User / Operator Value | Implementation Cost | Priority |
| --- | --- | --- | --- |
| 4-Edition Local ProMods Sync (`local-sync` + `promods_published.local.json` + `.ps1` launcher) | HIGH | MEDIUM | **P1** |
| `prepare_steamcmd_upload(..., profile="promods")` + CLI-injected ProMods builder seam | HIGH | LOW | **P1** |
| Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`, warn-by-default + `--strict-smoke-probe`) | HIGH | MEDIUM | **P1** |
| Global Coach Audit — Wave A: 22 ProMods Territories (EU-Fringe + ME + MA + TGS) + `motorway.urban_limit` parity | HIGH | MEDIUM | **P1** |
| Global Coach Audit — Wave B: 148 Remaining Global Territories (GCC, Asia, Americas, Africa, Oceania) + 225/225 pins | HIGH | HIGH | **P1** |
| Python 3.14 `sysmon` `--cov-branch` CI (`>= 85%`) + Python 3.12 Compat CI Job | MEDIUM | MEDIUM | **P1** |
| 3 Minor v2.0 Advisories (`_io.py`, `vdf.py` glob-italic regex, `phase-a-release.yml` `curl` retries) + `2.1.0` Bump | MEDIUM | LOW | **P1** |
| `--promods-only` fallback download from rolling `snapshots-latest` GitHub Release | MEDIUM | LOW | **P2** |
| Opt-in `--smoke-probe` forwarding in Cloud Phase B (`phase-a-release.yml` / `workshop-spike.yml`) | LOW | LOW | **P2** |

---

## Ecosystem / Approach Comparison

| Capability | Typical ETS2 Mod Pipelines / Manual Workflows | Our v2.1 Approach |
| --- | --- | --- |
| **Multi-Edition Workshop Publishing (Core + ProMods)** | Manual `SCS Workshop Uploader` (`421800`) GUI clicks × 4 items every week; error-prone changenote copy-paste; risk of uploading stale ProMods builds or accidentally leaking ProMods files into Git | 1-command zero-cloud-secret `publish local-sync` / Task Scheduler syncing all 4 items sequentially via native `cached_login`, diff-gated by separate public Core + gitignored local ProMods ledgers |
| **Post-Upload Verification** | Trust `steamcmd` exit code `0` blindly or manually refresh 4 Steam Workshop web pages in a browser | Automated read-only `ISteamRemoteStorage/GetPublishedFileDetails/v1` pre/post `time_updated` smoke probe with bounded retries, receipt logging, warn-by-default resilience, and `--strict-smoke-probe` |
| **Global Coach (`bus`) Speed Realism** | Copy `truck` limits blindly (`bus == truck`), apply EU 100 km/h limits worldwide, or scrape OSM `CC BY-SA` tables | Clean-room `CC BY 4.0` primary statutory audit across all **225/225** territories respecting regional non-EU speed-limiter regimes, `mph` `<= 75` bounds, 3-class `motorway.urban_limit` parity, and `225/225` regression pins |
| **Test Coverage & Python Runtime** | Line-only coverage or slow `ctrace` branch coverage on older Python; dropping older Python compatibility silently | Fast `PEP 669` `sysmon` branch coverage (`--cov-branch`, `>= 85%`) on primary Python 3.14 CI paired with a dedicated Python 3.12 compatibility + wheel smoke job |

---

## Sources

- **Codebase Ground Truth (HIGH confidence):**
  - `.planning/PROJECT.md`, `.planning/milestones/v2.0-MILESTONE-AUDIT.md`
  - `src/ets2_realism/publish/local_sync.py`, `src/ets2_realism/publish/vdf.py`, `src/ets2_realism/publish/steamcmd.py`, `src/ets2_realism/publish/ledger.py`, `src/ets2_realism/publish/_io.py`, `src/ets2_realism/publish/workflow_summary.py`
  - `src/ets2_realism/merge/promods_builder.py`, `src/ets2_realism/merge/promods_discovery.py`, `src/ets2_realism/merge/promods_fuel.py`
  - `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/validate/models.py`
  - `scripts/local_workshop_sync.ps1`, `scripts/local_workshop_sync.cmd`, `.gitignore`, `pyproject.toml`, `src/ets2_realism/__init__.py`
  - `.github/workflows/ci.yml`, `.github/workflows/phase-a-release.yml`, `.github/workflows/workshop-spike.yml`
  - `tests/test_coach_speed_limits.py`, `tests/test_cli_scaffold.py`, `tests/test_docs_sync.py`
  - `data/laws/countries/*.json` (all 225 files inspected programmatically), `data/mappings/ets2_countries.json`, `data/laws/speed_audit_allowlist.json`
- **External API & Tooling Documentation (HIGH confidence):**
  - Steam Web API `ISteamRemoteStorage/GetPublishedFileDetails/v1/` (`POST` form-urlencoded `itemcount` + `publishedfileids[0]`, unauthenticated public Workshop query, `response.publishedfiledetails[0].result == 1`, `time_updated` Unix epoch uint32)
  - `coverage.py` 7.9.1+ / Python 3.14 PEP 669 `sys.monitoring` (`sysmon`) native branch coverage support (eliminates Python 3.12 `ctrace` fallback)
  - Statutory non-European winter speed-limit policy verification confirming calendar-based winter coach drops are Nordic/Baltic (`FI`/`EE`) while `CA`, `JP`, `KZ`, `MN` rely on dynamic VSL, mandatory winter equipment, or ad-hoc weather orders

---
*Feature research for: ETS2 Country Realism v2.1*
*Researched: 2026-12-26*
