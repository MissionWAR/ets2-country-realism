# Feature Research — ETS2 Country Realism v2.0

**Domain:** Automated Steam Workshop Mod Publishing (SteamCMD + SCS Workshop Uploader), European Statutory Coach (`bus`) Traffic-Law Realism, and ETS2 Game-Patch Baseline Drift Detection & Refresh Tooling
**Researched:** 2026-12-13
**Overall Confidence:** **HIGH** (SCS Workshop Uploader rules and ETS2 `1.62.3.3s` `bus` baselines verified directly against local `scs-modding-wiki` docs, `data/baselines/ets2_1.62_def/`, and `src/ets2_realism/`; SteamCMD `workshop_build_item` VDF update semantics verified against official Steamworks documentation; European statutory Coach speed limits verified against primary EU directives and national road codes; minor **MEDIUM** caveats noted on live `ubuntu-latest` SteamCMD TOTP timing until `PUB-V2-02` spike executes and on 3 non-EU Balkan/Eastern ProMods micro-clauses)

---

## Executive Scope Summary (v2.0 New Pillars Only)

This research covers **only** the three new feature pillars introduced in **v2.0** (existing v1.0/v1.1 core pipeline, 225-territory global fuel/FX/law engine, Option 4b Zero-DDS totems, Offline SCS Workshop Validator, ProMods Companion Builder, `compose-local`, OSM drift audit, and Phase A Release PR are already shipped and omitted):

1. **Pillar 1 — Phase B Hands-Off SteamCMD Publishing & Hidden-Item Verification Spike (`PUB-V2-01` & `PUB-V2-02`):** Transitioning Friday `06:00 UTC` CI from manual Phase A GUI uploads to anomaly-gated, matrix-isolated SteamCMD publishing for live Summer and Winter Vanilla+DLC Workshop items, preceded by a mandatory multi-day hidden-item spike.
2. **Pillar 2 — Real-World Summer & Winter Coach (`bus`) Speed Limits (`COACH-V2`):** Clean-room statutory audit and update of `vehicle_speed_class: bus` speed limits across all **36** ETS2 `1.62` Vanilla+DLC countries and **20** European ProMods territories for the ETS2 Coaches DLC (currently **0 of 36** vanilla countries customize `bus` limits and **0** have winter `bus` reductions).
3. **Pillar 3 — ETS2 Game-Patch Drift Detector & Baseline Refresh CLI (`PATCH-V2`):** One-command `ets2-realism baseline diff` and `ets2-realism baseline refresh` workflow inspecting a local ETS2 Steam install (`version.scs`, `def.scs`, `locale.scs`, `dlc_*.scs`) to surface breaking/informational game-patch changes and safely refresh clean-room JSON baselines for ETS2 `1.63+` and future map DLCs.

---

## Feature Landscape

### Table Stakes (Users & Maintainers Expect These)

Features assumed to exist for each v2.0 pillar. Missing any of these leaves v2.0 incomplete, unsafe, or unmaintainable.

#### Pillar 1: Phase B Hands-Off SteamCMD Publishing (`PUB-V2-01` / `PUB-V2-02`)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Mandatory Offline SCS Validator pre-upload gate** | SteamCMD (`+workshop_build_item`) performs **zero** SCS validation; pushing an invalid package breaks subscribers immediately | LOW | Reuse existing `ets2-realism validate workshop` & `validate local` (`00001`–`00010`, `WARN 00001`/`00002`); abort publish on any error or warning |
| **Canonical Workshop VDF emitter targeting ETS2 AppID `227300`** | SteamCMD uploads require AppID `227300` (ETS2), **not** `421800` (SCS Workshop Uploader GUI), plus exact `publishedfileid` and `contentfolder` | LOW | Omit `title`, `description`, `previewfile`, and `visibility` on routine updates (verified via Steamworks docs: omitted keys preserve existing Steam Community metadata/tags/thumbnails) |
| **Isolated per-edition matrix jobs (`summer`, `winter`)** | Sequential uploads in one runner risk cross-edition staging leakage (notably `rsync` without `--delete`) and conflate per-edition failures | MEDIUM | Independent `publish-summer` and `publish-winter` jobs gated by `steps.release.outputs.summer_changed` and `winter_changed` with separate `SUMMER_WORKSHOP_ID` / `WINTER_WORKSHOP_ID` |
| **Durable headless SteamCMD authentication (zero token rot)** | Ephemeral `ubuntu-latest` runners trigger Steam Guard; static `config.vdf` tokens rot unpredictably (`game-ci/steam-deploy#56`) | HIGH | Generate fresh 30-second TOTP from `STEAM_SHARED_SECRET` **immediately after** `steamcmd` self-updates (avoiding 30s window expiry during bootstrap); dedicated unrestricted (`$5+` spent) Steam account owning `227300` |
| **Anomaly-gated auto-pause + Fallback Release PR** | Hands-off Friday CI must never auto-publish corrupted/outage-skewed fuel prices or advance `state/published.json` on failed uploads | MEDIUM | Evaluate `fetch_summary.json` Core-blocking anomalies + validator status before SteamCMD; on block/failure, skip upload, keep `master` ledger unchanged, and emit/update persistent fallback Release PR + alert summary |
| **Ledger advance strictly AFTER Workshop upload succeeds** | Advancing `state/published.json` before `workshop_build_item` succeeds causes permanent skipped updates on subsequent Fridays | LOW | Split Phase A staging from ledger commit: only push `state/published.json` / `CHANGELOG_*.md` update for editions whose SteamCMD upload returned exit `0` + verified `publishedfileid` |
| **Sanitized changenotes & secret-masked CI logs** | Prevents VDF quote/newline injection and stops Steam credentials/TOTP codes leaking into public GitHub Actions logs (`GHSA-mj96-mh85-r574`) | LOW | Typed Python VDF generator & changenote sanitizer in `src/ets2_realism/publish/`; never echo raw SteamCMD login args; enforce Steamworks changenote length cap |
| **Multi-day hidden-item verification spike (`PUB-V2-02`)** | Proving durable headless auth, ETS2 `1.62+` loading, and `421800` re-adoption against live Workshop IDs is unacceptable risk | MEDIUM | Separate hidden (`visibility "2"`) Workshop test item across `>= 2` consecutive calendar days verifying: (1) zero token rot across cold runners, (2) metadata preservation, (3) `0` `[unit]`/`[mods]` errors in `game.log.txt`, (4) SCS Workshop Uploader (`421800`) re-adoption after clearing `mod_items_data.sii` |

#### Pillar 2: Real-World Summer & Winter Coach (`bus`) Speed Limits (`COACH-V2`)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Consistent touring-coach modeling policy (M3 Class III)** | ETS2 Coaches DLC models long-distance seated touring coaches (all seats belted, ABS, no standing passengers, EU Directive `92/6/EEC` + `2002/85/EC` 100 km/h speed limiter) — not city standing buses | LOW | Document explicitly in `statutory_notes` and README: models Tempo-100 / T100 / Class-100 / belted touring coaches where national statute grants `100 km/h`, while enforcing EU `100 km/h` effective ceiling where raw code allows higher |
| **Statutory Summer `bus` limits across all 36 Vanilla+DLC countries** | Currently **0/36** vanilla countries customize `bus` limits vs ETS2 `1.62`, leaving glaring vanilla errors (`CZ` `130`, `XK` `120`, `RO` `90/110/110`, `BE` `75/90/90`, `DK` `80`, `SE` `90`, `NL` `80` expressway, `DE` `80` expressway, `FI` `80` expressway, `LV` `80` local) | MEDIUM | Clean-room statutory citations from primary road acts (`StVO`, `RVV 1990`, `Wegcode`, `Trafikförordningen`, `Tieliikennelaki`, `OUG 195/2002`, `Act 361/2000`, `KET 131`, etc.) — zero `CC BY-SA` OSM copying |
| **Statutory Winter `bus` speed reductions where real law lowers road ceilings below coach caps** | Winter edition promises accurate seasonal speed limits; currently **0/36** countries differ between Summer and Winter `bus` limits | LOW | Verified seasonal coach drops: **Finland** (`expressway: 100 -> 80` under `talvinopeusrajoitus`), **Estonia** (`expressway/motorway: 100 -> 90` if modeling summer 2+2 corridors), **Latvia** (`motorway: 100 -> 90` seasonal summer 100/110 stretches). **Key correction:** **Lithuania (`KET 131.3`) does NOT drop bus limits in winter** (`80/90/100` year-round because winter car ceilings `110/110` stay above bus caps) |
| **Statutory Summer & Winter `bus` limits across all 20 European ProMods territories** | ProMods Companion & `compose-local` share the same canonical `data/laws/countries/*.json` registry; ProMods Europe players drive coaches into `IE`, `UA`, `BY`, `MD`, `CY`, `MT`, `GE`, `AD`, `LI`, etc. | MEDIUM | Audit all 20 European non-vanilla territories (`IE`, `BY`, `UA`, `MD`, `CY`, `MT`, `GE`, `AD`, `AX`, `FO`, `GG`, `GI`, `IM`, `JE`, `LI`, `MC`, `SJ`, `SM`, `VA` + verify `XK` vanilla) |
| **Preservation of non-road blocks (`train`/`tram`) & country-specific lanes (`slow_road`)** | `bulgaria`, `romania`, and `turkey` include `slow_road` (`30 km/h`, `uncommon: true`) in `.speed_limit.bus`; 11+ countries include `train`/`tram` | LOW | Already handled by `synthesize_speed_limits_sii()`, must be regression-tested after updating all `bus` blocks in `data/laws/countries/*.json` |
| **Synchronized `speed_audit_allowlist.json` & OSM drift-audit compatibility** | Existing monthly `osm-speed-audit.yml` already checks `bus` (`maxspeed:bus`) against `data/laws/` (`summer`); unacknowledged intentional differences (e.g., Tempo-100 vs standard bus, `CZ`/`UK` limiter choices) would spam monthly issues | LOW | Add clean-room statutory rationales in `data/laws/speed_audit_allowlist.json` for every legitimate Tempo-100 / EU-limiter / seasonal divergence |

#### Pillar 3: ETS2 Game-Patch Drift Detector & Baseline Refresh CLI (`PATCH-V2`)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Read-only `ets2-realism baseline diff` command** | Maintainer needs a fast, zero-mutation report immediately after Steam downloads ETS2 `1.63+` or a new map DLC to see exactly what changed | MEDIUM | Reuses `extract_baseline()` + cross-platform `resolve_game_dir()`, compares in-memory `BaselineBundle` against on-disk `data/baselines/ets2_*_def/` |
| **Structured drift classification (`BREAKING` / `ACTION_REQUIRED` / `INFO`)** | Raw JSON diffs across 12,942 boards / 36 countries are unreadable noise; maintainer needs immediate signal on what breaks compilation vs harmless vanilla fuel changes | MEDIUM | Separates breaking structural drift (new/removed countries, new `dlc_*.scs` country defs, new `lane_speed_class` or `vehicle_speed_class`, unmapped new `gas_*` boards, removed locales/`tz_*` keys, new `extra_attributes`) from informational vanilla fuel/speed edits |
| **Complete 6-domain ETS2 archive drift coverage** | Every baseline artifact consumed by `package/` and `registry/` must be covered: `version.scs`, `def.scs` (`countries`, `speed_limits`, `fuel_boards`), `locale.scs` (`active_locales`, `tz_keys`, `fp_keys`), and `dlc_*.scs` (`dlc_country_audit`) | MEDIUM | Specifically surfaces `mass_limit_per_axle_count[]`, `regions[]`/`region_areas[]`, `secondary_time_zone*`, `extra_attributes`, `vehicle_classes`, `lane_speed_class` sets, `gas_*` classifications & `excluded_fuel_keyword_boards` |
| **Safe atomic `ets2-realism baseline refresh` command** | Replaces manual multi-step `baseline extract` + hand-verifying checksums + hunting downstream registry gaps | MEDIUM | Extracts to temp dir -> runs `verify_baseline_bundle()` (zero `.sii`/`.sui`, UTF-8 no-BOM LF, valid SHA-256) -> atomically swaps target baseline dir -> prints actionable checklist of downstream updates (`baseline_game_version`, unmapped boards, missing law files) |
| **Dual human-readable Markdown/CLI table + `--json` output + scriptable exit codes** | Needed for both interactive terminal triage and automated/documented patch-day checklists | LOW | Exit `0` (clean / no drift), `2` (drift detected on `--fail-on-drift` or diff mode), `1` (missing game dir / extraction error) |

---

### Differentiators (Competitive Advantage)

Features that elevate ETS2 Country Realism v2.0 well above manual Workshop mod workflows and competing speed/fuel mods.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Core-vs-Extended Anomaly Policy Engine (`publish gate`)** | Prevents Friday Core Workshop publishing from being needlessly blocked by remote Tier 3 staleness (`>180d` on non-European territories) or extended global FX warnings, while **strictly blocking** on Core 36 EU Tier 1 feed outages, Core `±25%` price-spike trips, or validator warnings | MEDIUM | Configurable severity policy in typed Python (`src/ets2_realism/publish/gate.py`), unit-tested against synthetic `fetch_summary.json` failure modes |
| **Auto-Recovery / Idempotent Partial-Publish Ledger** | If `publish-summer` succeeds and `publish-winter` fails mid-run (transient Steam CDN outage), ledger records Summer's new SHA-256/version while keeping Winter pending for fallback PR / retry without duplicate Summer uploads | MEDIUM | Per-edition publish receipts merged cleanly by a final `finalize-release` CI job |
| **One-click `workflow_dispatch` Safe Modes (`dry_run`, `target_edition`, `hidden_spike`)** | Allows maintainer to test full CI plumbing (VDF rendering, anomaly gate, artifact upload) or force-republish a single edition without risking live Workshop IDs | LOW | Explicit `target_env` (`spike` vs `prod`) protected by separate GitHub Environments (`steam-workshop-spike` vs `steam-workshop-prod`) |
| **Coach Tempo-100 & Seasonal Policy Matrix Documentation** | Players using ETS2 Coaches DLC immediately understand *why* DE/AT/PL/NL/BE/DK/SE/FR/FI/CZ/UK behave as they do (Tempo-100 vs standard bus, EU 100 km/h limiter, UK `<=12m` vs `>12m`, Finland winter drop) — eliminating "bug report" churn on Steam Workshop comments | LOW | Auto-generated or curated statutory table embedded in docs & Workshop description links |
| **Downstream Readiness Cross-Check in `baseline diff` (`--check-registry`)** | Not only diffs `old_baseline` vs `new_baseline`, but immediately cross-checks the newly extracted ETS2 patch against `data/mappings/ets2_countries.json`, `data/laws/countries/`, `totems.py` board mappings, and `paths.py` `DEFAULT_BASELINE_REL` — flagging every unmapped new `gas_*` board or new DLC country on patch day | MEDIUM | Turns a 2-hour ETS2 major-update triage into a 10-second deterministic checklist |
| **Optional `--verify-build` Post-Refresh Smoke Gate** | `baseline refresh --verify-build` compiles Summer & Winter Core editions in a temp dir against the refreshed baseline and runs the full Offline SCS Workshop Validator (`00001`–`00010`) before concluding | LOW | Guarantees an ETS2 `1.63+` refresh never breaks mod compilation or validator compliance |

---

### Anti-Features (Commonly Requested, Often Problematic)

Features that look tempting for v2.0 but introduce legal taint, reliability hazards, or unnecessary scope creep.

| Anti-Feature | Why Requested | Why Problematic | Alternative |
|--------------|---------------|-----------------|-------------|
| **Static `config.vdf` session token as primary CI auth** | Simpler initial setup (`base64 config.vdf` secret) | Steam session tokens in `config.vdf` expire/rot unpredictably (`game-ci/steam-deploy#56`), silently breaking Friday CI until manual local re-login | Use fresh 30s TOTP from `STEAM_SHARED_SECRET` generated **after** `steamcmd` self-update (and prove multi-day durability in `PUB-V2-02`) |
| **Sequential Summer + Winter uploads in a single SteamCMD job** | Fewer YAML lines in workflow | Shared staging directory / `rsync` without `--delete` (`m00nl1ght-dev/steam-workshop-deploy` historical bug) risks leaking Summer files into Winter Workshop item | Strictly isolated per-edition matrix jobs (`publish-summer`, `publish-winter`) with separate workspaces and `publishedfileid`s |
| **Setting `title`, `description`, `previewfile`, `visibility` on every weekly VDF update** | "Keep everything in Git as single source of truth" | Overwrites Steam Workshop BBCode formatting, Steam Community tags/categories, Workshop visibility, or re-uploads thumbnails needlessly every Friday | Omit `title`, `description`, `previewfile`, and `visibility` in routine update VDFs; only include `appid`, `publishedfileid`, `contentfolder`, and `changenote` |
| **Auto-updating `data/laws/` directly from `westnordost/osm-legal-default-speeds`** | Fast way to populate all 56 European countries' `bus` limits | **`CC BY-SA 2.0` ShareAlike license contamination** (`ETS2R-INV-LICENSE-TAINT`) breaks MIT / `CC BY 4.0` licensing; OSM `maxspeed:bus` also conflates standing city buses (`80`) with Tempo-100 coaches (`100`) | Author all `bus` updates from official national statutes & EU directives; keep OSM strictly in AST-quarantined monthly CI drift audit |
| **Auto-mutating `data/laws/` or `totems.py` during `baseline refresh`** | "Fully automatic ETS2 1.63+ zero-touch patch upgrade" | Blindly adopting SCS's vanilla fuel prices, guessed speed limits, or unknown `gas_*` sign board country/grade heuristics reintroduces vanilla bugs (`CZ 130` bus, wrong `lights_mandatory`, misclassified fuel signs) | `baseline refresh` updates **only** clean-room `data/baselines/` JSONs and outputs a crisp actionable checklist for human-reviewed law/totem updates |
| **Running `baseline diff` against SCS archives in GitHub Actions CI** | "Automatically detect ETS2 patches in CI" | Redistributing or downloading copyrighted ETS2 `def.scs`/`locale.scs` game files into public CI runners violates Steam/SCS EULA and requires Steam credentials | Run `baseline diff` / `baseline refresh` locally against the maintainer's legal Steam ETS2 install (`resolve_game_dir()`) |
| **Checking in raw `.sii`/`.sui` game files during `baseline refresh`** | Easier visual `git diff` | Violates clean-room copyright boundary and trips `verify_baseline_bundle()` raw-SCS prohibition | Commit only structured clean-room JSON schemas (`countries.json`, `speed_limits.json`, `fuel_boards.json`, `locales.json`, `manifest.json`); keep optional `--raw-cache-dir` strictly outside `data/` and gitignored |

---

## Pillar 1 Deep Dive: SCS Workshop Uploader vs SteamCMD Mechanics

### Exact File & Metadata Contract

| Aspect | SCS Workshop Uploader GUI (`AppID 421800`) | SteamCMD `+workshop_build_item` (`AppID 227300`) | Required Compatibility Behavior in v2.0 |
|--------|--------------------------------------------|--------------------------------------------------|-----------------------------------------|
| **Target AppID** | `421800` (Uploader tool itself targets `227300`) | `"appid" "227300"` (Euro Truck Simulator 2) | Hardcode `227300` in VDF generator; reject `421800` |
| **Root Directory (`contentfolder`)** | Contains `versions.sii` + package subdir(s) (`universal/`) | Exact same directory (`dist/workshop/{summer,winter}/`) | Zero layout differences — same validated tree feeds both GUI and SteamCMD |
| **`versions.sii`** | Required at Workshop root; maps `package_version_info` units to package folders (`package_name: "universal"`) | Uploaded verbatim as raw payload inside `contentfolder` | Single `package_version_info : .universal { package_name: "universal" }` (verified by Offline SCS Validator) |
| **`universal/manifest.sii`** | Must **omit** `compatible_versions[]` (inherited from `versions.sii`) and `display_name` (uses Workshop listing title); must set `mp_mod_optional: true` | Uploaded verbatim; SteamCMD does **not** check these rules | Enforced 100% by Offline SCS Validator prior to VDF generation |
| **Preview Image (`mod_icon.jpg` vs `previewfile`)** | `universal/mod_icon.jpg` (`276x162` `.jpg`, `<1 MB`) is Mod Manager icon; Workshop listing thumbnail is uploaded separately in GUI | `universal/mod_icon.jpg` stays in `contentfolder`; **omit** `"previewfile"` from update VDF to preserve Workshop listing thumbnail | Never pass `previewfile` on routine weekly updates (optional explicit `--preview-file` flag for one-off thumbnail updates) |
| **Listing Metadata (`title`, `description`, `visibility`, Steam tags)** | Managed in GUI form / Steam Community page | Official Steamworks spec: **omitting** `title`, `description`, `previewfile`, `visibility` preserves existing Steam Community values and tags | Routine update VDF contains **only** `appid`, `publishedfileid`, `contentfolder`, `changenote` |
| **Changelog (`changenote`)** | Entered in Uploader GUI changelog box | `"changenote"` key in VDF (displayed on Steam Workshop Change Notes tab) | Generate compact, VDF-escaped summary from `CHANGELOG_{SUMMER,WINTER}.md` (`<= 8,000` bytes, no unescaped `"` or `\`) |
| **Re-Adoption Semantics (`421800` <-> SteamCMD)** | Uploader tracks owned items locally in `<Documents>/Euro Truck Simulator 2/mod_items_data.sii` (or Uploader user data cache) synced from Steam Cloud/UGC | Updating an existing `publishedfileid` under the **same Steam owner account** mutates the Steam UGC item server-side without changing its ID or Workshop structure | `PUB-V2-02` spike MUST verify: SteamCMD updates `publishedfileid` -> clear local `mod_items_data.sii` -> launch SCS Workshop Uploader (`421800`) -> confirm item re-appears and accepts a GUI update cleanly |

### Minimal Verified Update VDF Structure

```vdf
"workshopitem"
{
	"appid"		"227300"
	"publishedfileid"		"<EDITION_WORKSHOP_ID>"
	"contentfolder"		"/abs/path/to/dist/workshop/summer"
	"changenote"		"v1.62-2026.50: Weekly European fuel prices & FX update (36 countries)."
}
```

### Anomaly-Gate Classification Policy (Auto-Publish vs Fallback PR)

| Signal Source | Blocking (`PAUSE` -> Fallback Release PR + Alert) | Non-Blocking (`PROCEED` -> Log in Step Summary & Changenote) |
|---------------|---------------------------------------------------|--------------------------------------------------------------|
| **Offline Quality Gates (`ruff`, `basedpyright`, `pytest`)** | Any non-zero exit | — |
| **Offline SCS Workshop Validator (`workshop` + `local`)** | Any `ERROR` (`00001`–`00010`) **or** any `WARNING` (`WARN 00001`/`00002`) | — |
| **Snapshot Verification (`snapshot-verify` + `SHA256SUMS`)** | Any checksum or schema failure | — |
| **FX Providers (`fetch_summary.json`)** | Any Core-36 currency FX failure (`EUR` cross-rate missing or `ERROR`-severity FX outage) | Extended non-Core global FX warnings (`extended_fx_alerts` outside the 36 Core currencies) |
| **Tier 1 EU Core Fuel Feeds** | Any EU Tier 1 feed failure (`eu_tier1_feeds_failed > 0`) or `ERROR`-severity alert affecting any Core-36 country | Single-country Tier 2 non-Core portal fallback |
| **Price Jump Circuit Breakers (`±25%` WoW)** | Any circuit-breaker trip on a Core-36 country (signals upstream unit/parse corruption, e.g., pence vs GBP) | Circuit-breaker trip exclusively on a non-Core global territory (logged for review) |
| **Tier 3 Staleness (`stale_tier3_curated >180d`)** | — (never blocks Core EU Friday release) | Logged as informational rollup in Step Summary |
| **Diff Gate (`summer_changed` / `winter_changed`)** | `false` -> clean `no-op` skip (not an error, no Fallback PR) | `true` -> triggers isolated edition publish job |

---

## Pillar 2 Deep Dive: European Statutory Coach (`bus`) Speed Limits Audit

### Modeling Standard for `vehicle_speed_class: bus` (ETS2 Coaches DLC)

- **Vehicle Class Modeled:** Modern long-distance **Class III touring coach** (EU category **M3**, GVM > 3.5 t, all passenger seats equipped with seatbelts, zero standing passengers, ABS, no trailer, compliant with **EU Directive `92/6/EEC` as amended by `2002/85/EC`** factory speed limiter capped at **`100 km/h`**).
- **Tempo-100 / Class-100 Policy:** Where national traffic law grants a higher `100 km/h` speed limit to certified/belted touring coaches (e.g., Germany *Tempo-100*, Austria, Switzerland, Netherlands *T100*, Belgium *autocar*, Denmark *Tempo-100*, Sweden belted *tung buss*, Finland *linja-auto 100*, Poland *Art. 20 ust. 4*, Hungary *KRESZ §26*, Norway Class III, France *R413-10*), v2.0 models the **touring coach (`100 km/h`)** rather than city standing-room buses (`70–80 km/h`), matching ETS2 Coaches DLC gameplay.
- **EU Speed-Limiter Ceiling Policy (`CZ`, `RO`, `UK`):**
  - **Czechia (`CZ`):** `Act No. 361/2000 Coll. §18(3)` textually lists `130 km/h` motorway / `110 km/h` expressway for `autobus`, **but** `§18(5)` prohibits exceeding vehicle technical speed limits, and EU Directive `2002/85/EC` caps all M2/M3 coaches at `100 km/h`. **Recommended v2.0 value: `50 / 90 / 100 / 100`** (down from vanilla's wildly unrealistic `50 / 90 / 110 / 130`), with `speed_audit_allowlist.json` rationale citing `§18(5)` + `2002/85/EC`.
  - **Romania (`RO`):** `OUG 195/2002 Art. 50(1)(b)` sets Category D buses to `50` urban / **`80`** rural / **`90`** expressway & E-roads / `110` motorway (technically capped at `100` by `2002/85/EC`). **Recommended v2.0 value: `50 / 80 / 90 / 100`** (fixing vanilla's wrong `90` rural, `110` expressway, and EU-exceeding `110` motorway; alternatively `110` on motorway if matching literal statute — both flagged clearly for Phase planning).
  - **United Kingdom (`GB` — mph):** *Road Traffic Regulation Act 1984 Sch. 6* / *Highway Code Rule 124* sets coaches **≤ 12 m** to `30 / 50 / 60 / 70 mph` and coaches **> 12 m** to `30 / 50 / 60 / 60 mph`, while UK/EU speed limiters cap coaches at `100 km/h` (`62 mph`). **Recommended v2.0 value: `30 / 50 / 60 / 60 mph`** for realistic modern 13–15 m touring coaches (or keep `70 mph` for ≤ 12 m literal statute — flagged as an explicit Phase decision with `allowlist` documentation).
- **Zero `CC BY-SA` Taint:** Every number below is sourced strictly from official national road-traffic statutes, government ministries, and EU directives — **never** copied from OSM/`westnordost`.

### Table A: All 36 ETS2 `1.62` Vanilla+DLC Countries (`urban / local_road / expressway / motorway`)

*(Units are `km/h` except `GB` in `mph`. Bold rows indicate concrete discrepancies vs ETS2 `1.62` vanilla or seasonal Winter changes.)*

| ISO2 | ETS2 Slug | ETS2 1.62 Vanilla `bus` | Recommended Summer `bus` | Recommended Winter `bus` | Delta vs 1.62? | Winter Drop? | Statutory Basis & Notes | Confidence |
|------|-----------|-------------------------|--------------------------|--------------------------|----------------|--------------|-------------------------|------------|
| **AL** | `albania` | `40 / 70 / 90 / 90` | **`40 / 80 / 90 / 100`** | `40 / 80 / 90 / 100` | **YES** (`loc +10`, `mw +10`) | No | *Kodi Rrugor Art. 140*: secondary interurban `80`, primary interurban `90`, motorway `100` coach cap (general `110`) | MEDIUM |
| AT | `austria` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | No | No | *StVO §58 / KFG*: touring coaches `80` rural, `100` *Schnellstraße* & *Autobahn* (`90` night 22:00–05:00 on select Alpine routes) | HIGH |
| BA | `bosnia` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | No | No | *ZOBS BiH*: coaches `80` rural, `100` expressway & motorway | HIGH |
| **BE** | `belgium` | `50 / 75 / 90 / 90` | **`50 / 70 / 90 / 100`** | `50 / 70 / 90 / 100` | **YES** (`loc -5`, `mw +10`) | No | *KB 1 Dec 1975 Art. 11.2*: `75` is a vanilla LU copy-paste bug! Flanders rural `70` (Wallonia `90`), divided 2x2 `90`, belted `autocar` w/ 100 limiter **`100`** on motorways | HIGH |
| BG | `bulgaria` | `50 / 80 / 90 / 100` *(+slow 30)* | `50 / 80 / 90 / 100` *(+slow 30)* | `50 / 80 / 90 / 100` *(+slow 30)* | No | No | *ЗДвП чл. 21(1)*: Cat D `50` urban, `80` rural, `90` expressway (*скоростен път*), `100` motorway; preserve `slow_road: 30` | HIGH |
| CH | `switzerland` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | No | No | *VRV Art. 5 Abs. 2 lit. a*: *Gesellschaftswagen* (non-articulated, no standing) `80` rural, `100` *Autostrasse* & *Autobahn* | HIGH |
| **CZ** | `czech` | `50 / 90 / 110 / 130` | **`50 / 90 / 100 / 100`** | `50 / 90 / 100 / 100` | **YES** (`exp -10`, `mw -30`) | No | *Act 361/2000 Sb. §18(3) & §18(5)* + *EU 2002/85/EC*: §18(5) enforces vehicle technical 100 km/h limiter cap (vanilla `130` is raw text ignoring §18(5)) | HIGH |
| **DE** | `germany` | `50 / 80 / 80 / 100` | **`50 / 80 / 100 / 100`** | `50 / 80 / 100 / 100` | **YES** (`exp +20`) | No | *StVO §18 Abs. 5 Nr. 3*: Tempo-100 touring coaches allowed `100` on *Autobahnen* AND structurally separated dual-carriageway *Kraftfahrstraßen* (matching `car=0` expressway semantics; keep `80` if modeling undivided expressways) | HIGH |
| **DK** | `denmark` | `50 / 80 / 80 / 80` | **`50 / 80 / 80 / 100`** | `50 / 80 / 80 / 100` | **YES** (`mw +20`) | No | *Færdselsloven* & *Tempo 100-busser Bekendtgørelse* (2016+): Tempo-100 certified coaches (incl. mutually recognized DE/NO coaches) **`100`** on motorways (`80` rural/expressway) | HIGH |
| **EE** | `estonia` | `50 / 90 / 90 / 90` | **`50 / 90 / 100 / 100`** *(or `90` base)* | **`50 / 90 / 90 / 90`** | **YES** (Summer `exp/mw +10`) | **YES** (`100 -> 90`) | *Liiklusseadus §15* + *Transpordiamet* seasonal limits: base statutory is `90`; Summer 2+2 corridors raise signed limits to `110/120` (coaches capped at `100` EU limiter), dropping to `90` in Winter (note: strict §15 base without signed 2+2 uplift is `90` year-round — flag in Phase planning) | MEDIUM |
| ES | `spain` | `50 / 90 / 100 / 100` | `50 / 90 / 100 / 100` | `50 / 90 / 100 / 100` | No | No | *RGC Art. 48*: seated belted coaches `50` urban, `90` conventional rural, `100` *autovía*/*autopista* (`80` if standing/unbelted) | HIGH |
| **FI** | `finland` | `50 / 80 / 80 / 100` | **`50 / 80 / 100 / 100`** | **`50 / 80 / 80 / 100`** | **YES** (Summer `exp +20`) | **YES** (`exp 100 -> 80`) | *Tieliikennelaki 729/2018* & *Ajoneuvoasetus*: Class-100 coach (*linja-auto 100*, belted, no standing) `100` on Summer expressways (*moottoriliikennetie*) & motorways; Winter *talvinopeusrajoitus* drops expressways to **`80`** while motorways drop `120 -> 100` (coach stays `100` on motorway) | HIGH |
| FR | `france` | `50 / 80 / 90 / 100` | `50 / 80 / 90 / 100` | `50 / 80 / 90 / 100` | No | No | *Code de la route Art. R413-10*: coaches >10t with ABS/seatbelts `50` urban, `80` rural, `90` dual-carriageway (*voie rapide*), `100` *autoroute* (`70` standing) | HIGH |
| **GB** | `uk` *(mph)* | `30 / 50 / 60 / 70` | **`30 / 50 / 60 / 60`** *(or `70` ≤12m)* | `30 / 50 / 60 / 60` *(or `70`)* | **DECISION** (`mw 70 vs 60`) | No | *RTRA 1984 Sch. 6* / *Highway Code Rule 124*: `<=12m` coaches `70 mph` motorway; **`>12m` touring coaches `60 mph` motorway** (+ UK/EU limiter `100 km/h` ≈ `62 mph`) | HIGH |
| GR | `greece` | `50 / 80 / 90 / 100` | `50 / 80 / 90 / 100` | `50 / 80 / 90 / 100` | No | No | *KOK Art. 20*: buses `50` urban, `80` rural, `90` expressway, `100` motorway | HIGH |
| HR | `croatia` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | No | No | *ZSPC Art. 54*: buses `50` urban, `80` rural, `100` expressway & motorway | HIGH |
| HU | `hungary` | `50 / 70 / 80 / 100` | `50 / 70 / 80 / 100` | `50 / 70 / 80 / 100` | No | No | *KRESZ 1/1975 §26*: `50` urban, `70` rural, `80` *autóút* (expressway), `100` *autópálya* (Tempo-100 certified coach) | HIGH |
| IS | `iceland` | `50 / 90 / 90 / 90` *(mwu=50)* | `50 / 90 / 90 / 90` *(mwu=50)* | `50 / 90 / 90 / 90` *(mwu=50)* | No | No | *Umferðarlög 77/2019 Art. 37–38*: unlike HGVs >3.5t (`80`), buses (*hópbifreiðar*) >3.5t are permitted **`90 km/h`** on paved roads (`80` gravel); no motorways | HIGH |
| IT | `italy` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | No | No | *Codice della Strada Art. 142*: buses >8t `50` urban, `80` secondary extra-urban, `100` primary extra-urban & *autostrada* | HIGH |
| LT | `lithuania` | `50 / 80 / 90 / 100` | `50 / 80 / 90 / 100` | `50 / 80 / 90 / 100` | No | **No** *(Correction!)* | *KET Art. 131.3*: **`80` asphalt / `90` expressway / `100` motorway year-round**. Unlike cars (`130->110` / `120->110` Nov–Mar), winter car ceilings stay *above* bus statutory limits (`100`/`90`) | HIGH |
| LU | `luxembourg` | `50 / 75 / 90 / 90` | `50 / 75 / 90 / 90` | `50 / 75 / 90 / 90` | No | No | *Code de la route Art. 139*: buses >3.5t `50` urban, `75` rural, `90` expressway & motorway | HIGH |
| **LV** | `latvia` | `50 / 80 / 80 / 100` | **`50 / 90 / 90 / 100`** | **`50 / 90 / 90 / 90`** | **YES** (`loc +10`, `exp +10`) | **YES** (`mw 100 -> 90`) | *CSN Cabinet Reg. 279 §§101–102*: solo buses (no trailer) are **`90`** outside built-up areas (not `80` — `80` applies with trailer), up to `100` on signed summer 100/110 highway corridors dropping back to `90` in Winter | MEDIUM |
| **ME** | `montenegro` | `50 / 80 / 80 / 80` | **`50 / 80 / 80 / 100`** *(or `80` strict)* | `50 / 80 / 80 / 100` *(or `80`)* | **YES** (`mw +20` on A1) | No | *ZOBS CG Art. 37*: `80` outside urban areas; verify heavy bus >3.5t vs light bus motorway cap on A1 motorway (`100` vs `80`) | MEDIUM |
| **MK** | `macedonia` | `50 / 80 / 80 / 100` | **`50 / 80 / 80 / 80`** *(heavy >3.5t)* | `50 / 80 / 80 / 80` | **YES** (`mw -20`) | No | *ZBS (MDT)*: `100 km/h` motorway applies only to light buses ≤3.5t; heavy buses >3.5t are statutorily capped at **`80 km/h`** | MEDIUM |
| **NL** | `netherlands` | `50 / 80 / 80 / 100` | **`50 / 80 / 100 / 100`** | `50 / 80 / 100 / 100` | **YES** (`exp +20`) | No | *RVV 1990 Art. 22*: certified **T100-bus** (all seats belted, no standing) is legally permitted **`100 km/h` on BOTH `autowegen` (expressways) and `autosnelwegen` (motorways)** | HIGH |
| NO | `norway` | `50 / 80 / 80 / 100` | `50 / 80 / 80 / 100` | `50 / 80 / 80 / 100` | No | No | *Trafikkreglene*: Class III touring coaches `80` rural/expressway, **`100`** on motorways signed ≥100 (`70` Class I city buses) | HIGH |
| PL | `poland` | `50 / 70 / 100 / 100` | `50 / 70 / 100 / 100` | `50 / 70 / 100 / 100` | No | No | *PoRD Art. 20 ust. 4*: Tempo-100 certified coaches (`Art. 66 ust. 5`) `50` urban, `70` single rural, **`100`** expressway & motorway (`80` uncertified) | HIGH |
| PT | `portugal` | `50 / 80 / 90 / 100` | `50 / 80 / 90 / 100` | `50 / 80 / 90 / 100` | No | No | *Código da Estrada Art. 27*: heavy passenger vehicles (*automóveis pesados de passageiros*) `50` urban, `80` rural, `90` *vias reservadas* (expressway), `100` *autoestrada* | HIGH |
| **RO** | `romania` | `50 / 90 / 110 / 110` *(+slow 30)* | **`50 / 80 / 90 / 100`** *(+slow 30)* | `50 / 80 / 90 / 100` *(+slow 30)* | **YES** (`loc -10`, `exp -20`, `mw -10`) | No | *OUG 195/2002 Art. 50(1)(b)* Cat D: **`80`** rural, **`90`** expressway/E-roads, `110` motorway (capped at `100` under EU `2002/85/EC` limiter); vanilla `90/110/110` is clearly erroneous | HIGH |
| RS | `serbia` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | No | No | *ZOBS Art. 45*: buses `50` urban, `80` rural, `100` expressway & motorway | HIGH |
| RU | `russia` | `60 / 90 / 90 / 90` *(mwu=60)* | `60 / 90 / 90 / 90` *(mwu=60)* | `60 / 90 / 90 / 90` *(mwu=60)* | No | No | *ПДД РФ п. 10.3*: belted seated touring coaches `60` urban, `90` rural/expressway/motorway (`70` standing/other buses) | HIGH |
| **SE** | `sweden` | `50 / 70 / 90 / 90` | **`50 / 70 / 100 / 100`** | `50 / 70 / 100 / 100` | **YES** (`exp +10`, `mw +10`) | No | *Trafikförordningen (1998:1276) 4 kap. 20 §*: heavy bus (*tung buss*) where all passengers >3 yrs have seatbelts is legally permitted **`100 km/h`** (`90` without belts) | HIGH |
| SI | `slovenia` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | `50 / 80 / 100 / 100` | No | No | *ZPrCP Art. 46*: non-articulated coaches `50` urban, `80` rural, `100` expressway (*hitra cesta*) & motorway (*avtocesta*) | HIGH |
| SK | `slovakia` | `50 / 90 / 100 / 100` | `50 / 90 / 100 / 100` | `50 / 90 / 100 / 100` | No | No | *Act No. 8/2009 Z.z. §16*: buses `50` urban, `90` outside built-up, `100` expressway (*rýchlostná cesta*) & motorway (*diaľnica*) | HIGH |
| TR | `turkey` | `50 / 80 / 90 / 100` *(+slow 30)* | `50 / 80 / 90 / 100` *(+slow 30)* | `50 / 80 / 90 / 100` *(+slow 30)* | No | No | *KTK / Yönetmelik Madde 100* (M2/M3 *Otobüs*): `50` urban, `80` two-way, `90` divided, `100` *otoyol*; preserve `slow_road: 30` | HIGH |
| **XK** | `kosovo` | `50 / 80 / 100 / 120` | **`50 / 80 / 80 / 100`** | `50 / 80 / 80 / 100` | **YES** (`exp -20`, `mw -20`) | No | *Law No. 05/L-088 on Road Traffic Rules*: buses capped at **`100`** motorway and **`80`** outside urban areas (vanilla `120` is a major bug) | HIGH |

**Vanilla-36 Summary:** **14 of 36** Vanilla+DLC countries have concrete discrepancies or explicit policy decisions vs ETS2 `1.62` (`AL`, `BE`, `CZ`, `DE`, `DK`, `EE`, `FI`, `GB`, `LV`, `ME`, `MK`, `NL`, `RO`, `SE`, `XK` — 15 counting `GB` length decision), and **3 countries** (`FI`, `EE`, `LV`) have seasonal Winter coach reductions (while **`LT` is confirmed NO winter coach reduction**).

### Table B: All 20 European ProMods Territories (`urban / local_road / expressway / motorway`)

*(Comparing current `data/laws/countries/*.json` against verified statutory Coach limits. Units `km/h` unless marked `mph`.)*

| ISO2 | ETS2 Slug | Current Law `bus` | Recommended Summer `bus` | Recommended Winter `bus` | Delta? | Statutory Basis & Notes | Confidence |
|------|-----------|-------------------|--------------------------|--------------------------|--------|-------------------------|------------|
| AD | `andorra` | `40 / 70 / 70 / 70` | `40 / 70 / 70 / 70` | `40 / 70 / 70 / 70` | No | *Codi de la circulació*: mountain network, max `70–90` general; heavy vehicles/coaches `70` outside urban (`40` urban) | MEDIUM |
| AX | `aland` | `50 / 80 / 80 / 80` | `50 / 80 / 80 / 80` | `50 / 80 / 80 / 80` | No | Åland regional road max is `90` (`70` typical), no motorways/expressways; heavy bus `80` matches | HIGH |
| BY | `belarus` | `60 / 90 / 100 / 100` | `60 / 90 / 100 / 100` | `60 / 90 / 100 / 100` | No | *ПДД РБ п. 89.2*: buses `60` urban, `90` other roads, **`100`** expressways & motorways | HIGH |
| **CY** | `cyprus` | `50 / 80 / 80 / 80` | **`50 / 80 / 80 / 100`** | `50 / 80 / 80 / 100` | **YES** (`mw +20`) | Cyprus Motorways (*gov.cy*): motorway max is `100 km/h` (min `65 km/h`); coaches meeting EU 100 limiter operate at `100` on motorways, `80` rural | MEDIUM |
| FO | `faroe` | `50 / 80 / 80 / 80` | `50 / 80 / 80 / 80` | `50 / 80 / 80 / 80` | No | Faroe Islands max national limit `80 km/h` (no motorways) | HIGH |
| **GE** | `georgia` | `60 / 80 / 80 / 80` | **`60 / 80 / 80 / 80`** *(note `mwu=80`)* | `60 / 80 / 80 / 80` | Minor (`mwu`) | *Law of Georgia on Road Traffic*: Cat D buses capped at `80` on motorways & highways (cars `110`), `60` urban | HIGH |
| GG | `guernsey` *(mph)* | `25 / 35 / 35 / 35` | `25 / 35 / 35 / 35` | `25 / 35 / 35 / 35` | No | Guernsey island-wide cap `35 mph` (`25 mph` urban) | HIGH |
| GI | `gibraltar` | `50 / 50 / 50 / 50` | `50 / 50 / 50 / 50` | `50 / 50 / 50 / 50` | No | Gibraltar territory-wide `50 km/h` urban limit | HIGH |
| **IE** | `ireland` | `50 / 80 / 100 / 100` *(mwu=50)* | **`50 / 80 / 100 / 100`** *(mwu=100)* | `50 / 80 / 100 / 100` *(mwu=100)* | Minor (`mwu`) | *S.I. No. 546/2008* (Irish Statute Book): seated coaches (no standing) **`80` ordinary roads, `100` dual carriageways & motorways** (`65` if standing); fix `motorway.urban_limit` `50 -> 100` | HIGH |
| IM | `iom` *(mph)* | `30 / 50 / 50 / 50` | `30 / 50 / 50 / 50` | `30 / 50 / 50 / 50` | No | Isle of Man: buses/coaches >3.05t unladen restricted to `50 mph` (`30 mph` urban; no motorways) | HIGH |
| JE | `jersey` *(mph)* | `30 / 40 / 40 / 40` | `30 / 40 / 40 / 40` | `30 / 40 / 40 / 40` | No | Jersey island-wide statutory cap `40 mph` (`30 mph` urban) | HIGH |
| LI | `liecht` | `50 / 80 / 80 / 80` | `50 / 80 / 80 / 80` | `50 / 80 / 80 / 80` | No | Follows Swiss *VRV* (`80` rural; no motorways/expressways in Liechtenstein) | HIGH |
| MC | `monaco` | `50 / 50 / 50 / 50` | `50 / 50 / 50 / 50` | `50 / 50 / 50 / 50` | No | Principality-wide urban `50 km/h` | HIGH |
| **MD** | `moldova` | `50 / 90 / 90 / 90` | **`50 / 80 / 90 / 90`** *(verify RCR Art. 47)* | `50 / 80 / 90 / 90` | **VERIFY** | *RCR (HG 357/2009) Art. 47*: confirm exact Cat D interurban `90` vs `80` clause during Phase implementation (`90` general outside towns) | MEDIUM |
| MT | `malta` | `50 / 60 / 60 / 60` | `50 / 60 / 60 / 60` | `50 / 60 / 60 / 60` | No | Malta heavy vehicles/buses capped at `60 km/h` outside urban (`50` urban; no motorways) | HIGH |
| SJ | `svalbard` | `50 / 80 / 80 / 80` | `50 / 80 / 80 / 80` | `50 / 80 / 80 / 80` | No | Norwegian rules; local roads max `80 km/h` | HIGH |
| SM | `sanmarino` | `50 / 70 / 70 / 70` | `50 / 70 / 70 / 70` | `50 / 70 / 70 / 70` | No | San Marino max road limit `70 km/h` (`50` urban) | HIGH |
| **UA** | `ukraine` | `50 / 90 / 90 / 90` *(mwu=50)* | **`50 / 90 / 90 / 90`** *(mwu=90)* | `50 / 90 / 90 / 90` *(mwu=90)* | Minor (`mwu`) | *ПДР України п. 12.6(г)*: buses (excl. minibuses) `50` urban, **`90`** on all non-urban roads incl. expressways/motorways; fix `motorway.urban_limit` `50 -> 90` | HIGH |
| VA | `vatican` | `30 / 30 / 30 / 30` | `30 / 30 / 30 / 30` | `30 / 30 / 30 / 30` | No | Vatican City `30 km/h` internal limit | HIGH |
| *(Note)* | *(20th = `XK`)* | — | — | — | — | `XK` (Kosovo) is in Table A (Vanilla `1.62` West Balkans DLC); ProMods Europe also patches several vanilla countries (e.g., `UK`, `IS`, `DE`, `PL`) which inherit Table A automatically | — |

*(Bonus structural finding across ProMods territories: several non-vanilla law files currently store `motorway.urban_limit = 50` or `60` — e.g., `IE`, `UA`, `BY`, `GE` — whereas ETS2 vanilla sets `motorway.urban_limit == motorway.limit` so urban motorway stretches don't abruptly drop buses to 50 km/h! Auditing `motorway.urban_limit` consistency during `COACH-V2` prevents frustrating ETS2 speed-camera false fines on urban motorway ramps.)*

---

## Pillar 3 Deep Dive: ETS2 Game-Patch Drift Detector & Baseline Refresh CLI (`PATCH-V2`)

### Exact Drift Signals & Severity Taxonomy

When ETS2 patches (e.g., `1.62.3.3` -> `1.63.x` + upcoming Benelux/UK/Ireland reworks, Coaches DLC, or future map DLCs), `ets2-realism baseline diff` compares the newly extracted in-memory `BaselineBundle` against the repo's checked-in baseline directory (`data/baselines/ets2_*_def/`) and optionally cross-checks against `data/mappings/` and `data/laws/`:

| Archive / Model | Drift Signal | Severity | Why It Matters to Pipeline |
|-----------------|--------------|----------|----------------------------|
| **`version.scs`** | `game_version` / `application` change | `INFO` / `ACTION_REQUIRED` | Triggers update of `data/mappings/ets2_countries.json` (`baseline_game_version`) and optional baseline directory naming / `DEFAULT_BASELINE_REL` |
| **`def.scs` (`countries.json`)** | Added or removed country `slug` | **`BREAKING`** | New vanilla country (e.g., future `ireland`) needs `vanilla_1_62`/core flag in `ets2_countries.json` and a verified law file in `data/laws/countries/<ISO2>.json` before `build_core_edition()` can succeed |
| **`def.scs` (`countries.json`)** | Changed `country_id`, `unit_name`, `iso_country_code`, `leftside_traffic`, `imperial_units` | **`BREAKING`** | Identity/physics contract shift; can break `compose-local` matching or speed-unit (`kmh`/`mph`) synthesis |
| **`def.scs` (`countries.json`)** | Changed `mass_limit_per_axle_count[]`, `regions[]`, `region_areas[]`, `secondary_time_zone*` | **`ACTION_REQUIRED`** | Must flow into refreshed baseline immediately so `synthesize_country_sui()` preserves new map regions/zones and `max_of_map_and_real` respects higher SCS axle weights (like `1.62` Iceland 5-axle `60t`) |
| **`def.scs` (`countries.json`)** | New or removed `extra_attributes` keys | **`ACTION_REQUIRED`** | Signals SCS added new `country_data` schema fields in `1.63+` (e.g., coach/bus or road-toll attributes); verifies `synthesize_country_sui()` round-trips them cleanly |
| **`def.scs` (`countries.json`)** | Changed vanilla `fuel_price`, `lights_mandatory`, `time_zone`, `pos` | `INFO` | Overridden by realism registry (except `pos` preserved automatically on refresh) |
| **`def.scs` (`speed_limits.json`)** | Added/removed `vehicle_speed_class` (beyond `car`/`truck`/`bus`/`train`/`tram`) | **`BREAKING`** | New engine vehicle class requires explicit handling in `synthesize_speed_limits_sii()` and `FieldOwnershipPolicy` |
| **`def.scs` (`speed_limits.json`)** | Added/removed `lane_speed_class` in `car`/`truck`/`bus` (e.g., new `slow_road` or highway tier) | **`BREAKING`** | `synthesize_speed_limits_sii()` replaces `car`/`truck`/`bus` lanes from `data/laws/`; a new vanilla lane class would be silently dropped unless added to the law schema |
| **`def.scs` (`speed_limits.json`)** | Vanilla `limit`/`urban_limit`/`max_limit`/`uncommon` edits | `INFO` | Highlights SCS speed-limit updates (e.g., if SCS updates `bus` limits alongside Coaches DLC) for human comparison |
| **`def.scs` (`fuel_boards.json`)** | Added/removed `gas_*` / `@@fp_*@@` boards or `classification` changes (`blank` -> `active_fp`) | **`ACTION_REQUIRED`** | Cross-check against `totems.py` board-to-country/grade mapping rules; flag any **unmapped** new fuel board immediately |
| **`def.scs` (`fuel_boards.json`)** | Newly added `excluded_fuel_keyword_boards` | `ACTION_REQUIRED` | Human check to confirm newly excluded board is truly a highway sign (`fi_oulu_95`) and not a multi-slot fuel totem needing parser support |
| **`locale.scs` (`locales.json`)** | Added/removed `active_locales` (currently `43`) | **`ACTION_REQUIRED`** | Totem compiler emits one `local_module.ets2r_fuel.sii` per active locale; automatic on refresh, flagged for validation |
| **`locale.scs` (`locales.json`)** | Added/removed `tz_keys` (currently `12`) | **`ACTION_REQUIRED`** | **High-value signal:** if SCS adds `tz_cet` or `tz_wet`, `registry/timezone.py` can upgrade plain `"CET"`/`"WET"` strings to localized `@@tz_*@@` tokens |
| **`locale.scs` (`locales.json`)** | Added/removed `fp_keys` (currently `99`) | **`ACTION_REQUIRED`** | Indicates SCS wired new fuel grade or country totem keys in `fuel_price_strings.sui` |
| **`dlc_*.scs` (`manifest.json`)** | Any DLC starts containing `def/country.*.sii`, `def/country/*.sui`, `speed_limits.sii`, or `def/sign/board/*` | **`BREAKING`** | Currently `0` DLCs ship country defs (only `traffic.<dlc>.sii`); if SCS changes this convention, `extract_baseline()` must mount DLC layers into `VfsStack` |
| **`dlc_*.scs` (`manifest.json`)** | Added/removed `dlc_*.scs` archives with `0` country overrides | `INFO` | Tracks newly installed DLCs cleanly without false alarms |

### Target CLI UX (`ets2-realism baseline diff` & `baseline refresh`)

- **`ets2-realism baseline diff [--game-dir PATH] [--baseline-dir PATH] [--check-registry] [--json] [--markdown PATH] [--fail-on-drift]`**
  - Auto-discovers ETS2 via `resolve_game_dir()` (zero hardcoded paths).
  - Read-only; prints categorized summary (`BREAKING`, `ACTION_REQUIRED`, `INFO`) with exact country slugs, board names, locale codes, and DLC deltas.
  - `--check-registry` cross-checks the extracted game install against `data/mappings/ets2_countries.json`, `data/laws/countries/`, and `totems.py` mapping coverage.
  - Exit codes: `0` = no drift (or informational-only unless `--fail-on-drift`), `2` = drift detected when `--fail-on-drift` is set, `1` = runtime/IO error.
- **`ets2-realism baseline refresh [--game-dir PATH] [--out-dir PATH] [--dry-run] [--verify-build] [--json]`**
  - Runs full `diff` first; if identical, exits cleanly (`0`) with no-op message.
  - With `--dry-run`: displays exact diff + files that would change without touching disk.
  - On apply: writes deterministic UTF-8 no-BOM LF JSONs to a sibling temporary directory -> runs `verify_baseline_bundle()` (enforcing zero `.sii`/`.sui`, exact SHA-256 manifest match) -> atomically replaces target files -> optionally runs `--verify-build` (temp Summer+Winter build + full Offline SCS Workshop Validator) -> prints copy-pasteable next-step checklist (e.g., `baseline_game_version` update, unmapped boards, new countries, `uv run pytest`).

---

## Feature Dependencies

```
[Existing v1.1 Phase A Pipeline (release.py, validate/, workflow_summary.py)]
    ├──required by──> [PUB-V2-02: Hidden-Item SteamCMD Spike]
    │                     └──required by──> [PUB-V2-01: Phase B Live Friday Auto-Publishing]
    │                                           └──enhanced by──> [Core-vs-Extended Anomaly Gate (publish/gate.py)]
    │                                           └──enhanced by──> [Per-Edition Partial-Publish Receipts]
    │
[Existing v1.1 Law Registry (data/laws/) & OSM Audit (audit/osm_speeds.py)]
    └──required by──> [COACH-V2: 36 Vanilla + 20 ProMods EU Summer/Winter Bus Audit]
                          └──requires──> [allowlist.json Statutory Rationale Sync]
                          └──enhances──> [PUB-V2-01 (Published Summer/Winter Core Editions)]

[Existing v1.1 Baseline Extractor (baseline/extractor.py, paths.py, totems.py)]
    └──required by──> [PATCH-V2: baseline diff (6-Domain Drift Engine + Registry Cross-Check)]
                          └──required by──> [PATCH-V2: Atomic baseline refresh + --verify-build]
```

### Dependency Notes

- **`PUB-V2-01` strictly requires `PUB-V2-02`:** Live Workshop IDs MUST NOT be wired into GitHub Actions until the multi-day hidden-item spike proves zero TOTP/auth token rot on `ubuntu-latest`, metadata preservation, clean ETS2 `1.62+` `game.log.txt` loading, and `421800` re-adoption.
- **`COACH-V2` and `PATCH-V2` are independent of SteamCMD credentials:** Both can be implemented and fully verified offline via `pytest` + Offline SCS Validator before or in parallel with Steam account / TOTP provisioning for `PUB-V2-02`.
- **Execution order recommendation:** Shipping **`COACH-V2`** and **`PATCH-V2`** early (or alongside `PUB-V2-02` spike prep) ensures the first live Phase B Friday auto-publish already delivers real-world Coach speed limits and is backed by patch-ready baseline tooling.

---

## MVP Definition (v2.0 Scope Boundaries)

### Ship in v2.0 (Core Milestone)

- [ ] **`COACH-V2`** — Verified Summer & Winter `bus` speed limits across all 36 Vanilla+DLC countries + 20 European ProMods territories, `motorway.urban_limit` cleanup, `speed_audit_allowlist.json` statutory rationales, and regression tests.
- [ ] **`PATCH-V2`** — `ets2-realism baseline diff` (6-domain drift taxonomy + `--check-registry` + `--json`) and atomic `ets2-realism baseline refresh` (`--dry-run`, `verify_baseline_bundle()`, `--verify-build` smoke validation).
- [ ] **`PUB-V2-02`** — Dedicated SteamCMD VDF builder + sanitized runner + multi-day hidden-item (`visibility "2"`) GitHub Actions spike proving durable TOTP auth, metadata preservation, clean ETS2 `1.62+` load, and `421800` GUI re-adoption.
- [ ] **`PUB-V2-01`** — Anomaly-gated Phase B Friday GitHub Actions workflow with isolated `summer` / `winter` matrix publish jobs, post-upload ledger commit, and automatic Fallback Release PR / alert issue on anomaly or upload failure.

### Add After v2.0 Validation (v2.x Polish)

- [ ] **Automated SteamCMD Workshop Smoke Probe** — Post-upload Steam Web API `ISteamRemoteStorage/GetPublishedFileDetails` read-only check verifying live `time_updated` advanced after `workshop_build_item`.
- [ ] **Non-European ProMods Coach Audit (`ME` / `MA` / `TGS`)** — Extend Coach (`bus`) statutory audit to Middle East, Maghreb, and Central Asia ProMods territories once European Coaches DLC launch feedback stabilizes.

### Deferred to v3.0+ (Explicitly Out of Scope for v2.0)

- Live Currency Exchange `economy_data.sii` addon (conflicts with global economy mods).
- Auto-Seasonal 3rd Workshop edition / Spring & Autumn editions (only Summer/Winter traffic regimes exist in European law).
- Standalone Windows GUI / `.exe` launcher for `compose-local` / ProMods (PyInstaller/SmartScreen overhead).

---

## Feature Prioritization Matrix

| Feature | User / Maintainer Value | Implementation Cost | Priority |
|---------|-------------------------|---------------------|----------|
| **36 Vanilla+DLC Summer/Winter Coach (`bus`) statutory audit** | HIGH (Coaches DLC readiness + fixes `CZ 130`, `XK 120`, `RO`, `BE`, `DK`, `SE`, `FI` winter) | MEDIUM | **P1** |
| **20 European ProMods Coach (`bus`) audit + `mwu` fix** | HIGH (ProMods Europe parity) | LOW | **P1** |
| **`baseline diff` 6-domain drift detector + `--check-registry`** | HIGH (10-second ETS2 `1.63+` patch triage) | MEDIUM | **P1** |
| **Atomic `baseline refresh` + `--dry-run` + `--verify-build`** | HIGH (safe one-command patch upgrade) | MEDIUM | **P1** |
| **Hidden-item SteamCMD verification spike (`PUB-V2-02`)** | HIGH (mandatory risk gate before live IDs) | HIGH | **P1** |
| **Anomaly-gated Phase B Friday matrix publishing (`PUB-V2-01`)** | HIGH (true hands-off weekly releases) | HIGH | **P1** |
| **Core-vs-Extended anomaly gate policy (`publish/gate.py`)** | MEDIUM (prevents false pauses from remote Tier 3 alerts) | LOW | **P1** |
| **Per-edition partial-publish receipts** | MEDIUM (clean recovery on single-edition CDN hiccup) | LOW | **P2** |
| **Post-upload `GetPublishedFileDetails` verification** | LOW (nice-to-have confirmation beyond SteamCMD exit code) | LOW | **P3** |

---

## Competitor Feature Analysis

| Feature | Workshop Mod `3668352310` (*Updated WINTER speed limits*) | Workshop Mod `3249064596` (*Real life fuel prices*) | ETS2 Country Realism v2.0 (Our Approach) |
|---------|-----------------------------------------------------------|------------------------------------------------------|------------------------------------------|
| **Workshop Publishing Automation** | Manual uploads; sporadic seasonal updates | Manual GUI uploads; drifts behind ETS2 patches (misses 86 boards in `1.62`) | **Hands-off Friday SteamCMD CI** gated by Offline SCS Validator (`00001`–`00010`) + Core anomaly policy + automatic Fallback Release PR |
| **Coach (`bus`) Speed Limits** | `3nK`-encrypted `speed_limits.sii` (breaks Workshop validation, opaque/unverifiable `bus` values) | Does not touch speed limits | **Plaintext clean-room `SiiNunit`** with verified statutory Summer & Winter Class III touring-coach limits across 36 Vanilla + 20 ProMods EU territories |
| **Winter Coach Speed Reductions** | Opaque encrypted blobs | None | Explicit statutory Winter drops (`FI`, `EE`, `LV`) + verified non-drop (`LT KET 131.3`) backed by unit tests & statutory citations |
| **ETS2 Major-Patch Resilience (`1.63+`)** | Breaks silently or clobbers new `regions[]`/`train`/`tram` | Reverts `1.62` `iceland.sui` 5-axle `60t` to stale `40t` and ships dead `fr_qc` locale | **One-command `baseline diff` / `baseline refresh`** catching new countries, axles, regions, `gas_*` boards, `tz_*` tokens, and `dlc_*.scs` overrides with `--verify-build` |
| **Licensing & Provenance** | Closed / `3nK`-obfuscated | Copied third-party `.sui` files | **100% clean-room MIT code / `CC BY 4.0` data**, zero `3nK`, zero `CC BY-SA` taint, AST-quarantined OSM drift audit |

---

## Sources

### Official SCS Software & Steamworks Documentation (HIGH Confidence)
- Local SCS Modding Wiki mirror (`.agents/skills/scs-modding-wiki/docs/tools/scs_workshop_uploader/`): `workshop_mod_structure.md`, `versions.sii.md`, `difference_between_workshop_mod_and_the_standard_mod.md`, `faq.md` (`https://modding.scssoft.com/wiki/Documentation/Tools/SCS_Workshop_Uploader`).
- Valve Steamworks Documentation — *Steam Workshop `workshop_build_item` VDF Specification* (omitted keys preserve existing listing metadata on update; AppID `227300` for ETS2; `publishedfileid` re-adoption).
- Prior verified local binary forensics (`.planning/research/SUMMARY.md`, `data/baselines/ets2_1.62_def/speed_limits.json`, `data/baselines/ets2_1.62_def/manifest.json`, `src/ets2_realism/baseline/extractor.py`, `src/ets2_realism/publish/release.py`, `src/ets2_realism/publish/workflow_summary.py`, `src/ets2_realism/package/synthesize.py`).
- SteamCMD CI/CD security & token-rot references: `game-ci/steam-deploy#56` (`config.vdf` token expiration vs dynamic 30s TOTP), `m00nl1ght-dev/steam-workshop-deploy` staging isolation analysis, `GHSA-mj96-mh85-r574`.

### Official European Union & National Road Traffic Statutes (HIGH / MEDIUM Confidence — Clean-Room)
- **European Union:** Council Directive `92/6/EEC` as amended by Directive `2002/85/EC` (M2/M3 bus/coach 100 km/h speed-limitation devices); European Commission *Going Abroad* (`transport.ec.europa.eu`).
- **Austria:** *StVO §58* / *KFG* (100 km/h *Schnellstraße* & *Autobahn*).
- **Belarus:** *ПДД Республики Беларусь п. 89.2* (`pdd.by` — 90/100/100).
- **Belgium:** *Koninklijk Besluit van 1 december 1975 (Wegcode / Code de la route), Art. 11.2* (`vlaanderen.be`, `wegcode.be` — 70 Flanders rural, 90 divided, 100 belted *autocar* motorway).
- **Bulgaria:** *Закон за движението по пътищата (ЗДвП) чл. 21(1)* (Cat D: 50/80/90/100).
- **Cyprus:** Republic of Cyprus Government road traffic rules (`gov.cy` — 50/80/100 motorway).
- **Czechia:** *Act No. 361/2000 Coll. (§18(3) & §18(5))* + EU Directive `2002/85/EC` (`busportal.cz`).
- **Denmark:** *Færdselsloven* & *Bekendtgørelse om betingelser for Tempo 100-busser på motorvej* (`retsinformation.dk` — Tempo-100 motorway 100 km/h + mutual recognition).
- **Estonia:** *Liiklusseadus §15* (`riigiteataja.ee`) & *Transpordiamet* (`transpordiamet.ee` — 90 base, seasonal summer/winter highway regimes).
- **Finland:** *Tieliikennelaki 729/2018* & *Ajoneuvoasetus* (`finlex.fi`, `traficom.fi` — Class-100 coach 100 km/h + *talvinopeusrajoitus* winter expressway drop to 80 km/h).
- **France:** *Code de la route Art. R413-10* (`developpement-durable.gouv.fr` — 80 rural, 90 dual-carriageway, 100 *autoroute* for coaches >10t with ABS/seatbelts).
- **Germany:** *Straßenverkehrs-Ordnung (StVO) §18 Abs. 5 Nr. 3* (`gesetze-im-internet.de` — Tempo-100 *Kraftomnibus* 100 km/h on *Autobahn* & separated *Kraftfahrstraße*).
- **Hungary:** *1/1975. (II. 5.) KPM-BM (KRESZ) §26* (50/70/80/100 Tempo-100).
- **Iceland:** *Umferðarlög nr. 77/2019 Art. 37–38* (`althingi.is` — 90 km/h paved for *hópbifreið* >3.5t, 80 gravel).
- **Ireland:** *S.I. No. 546/2008 — Road Traffic (Ordinary Speed Limits — Buses, Heavy Goods Vehicles, Etc.) Regulations* (`irishstatutebook.ie` — 80 ordinary, 100 dual carriageway & motorway for seated coaches).
- **Italy:** *Codice della Strada Art. 142* (buses >8t: 50/80/100/100).
- **Kosovo:** *Law No. 05/L-088 on Road Traffic Rules* (`transport-community.org` — 100 km/h motorway, 80 outside urban).
- **Latvia:** *Cabinet Regulation No. 279 (CSN) §§101–102* (90 rural solo bus, seasonal 100 summer corridors).
- **Lithuania:** *Kelių eismo taisyklės (KET) Art. 131.3* (`lrv.lt` — 80 asphalt / 90 expressway / 100 motorway year-round).
- **Netherlands:** *RVV 1990 Art. 22* (*T100-bus* — 100 km/h on *autowegen* and *autosnelwegen*).
- **North Macedonia:** *Law on Road Traffic Safety* (`mdt.gov.mk` — 80 km/h heavy buses >3.5t; 100 km/h only ≤3.5t).
- **Norway:** *Trafikkreglene* (`vegvesen.no` — Class III coach 100 km/h motorway).
- **Poland:** *Prawo o ruchu drogowym Art. 20 ust. 4 & Art. 66 ust. 5* (`lex.pl` — Tempo-100 coach 50/70/100/100).
- **Romania:** *OUG nr. 195/2002 Art. 50(1)(b)* (`politiaromana.ro` — Cat D: 50/80/90/110 + EU 100 limiter).
- **Russia:** *ПДД РФ п. 10.3* (`consultant.ru` — belted seated coaches 60/90/90/90).
- **Slovakia:** *Act No. 8/2009 Z.z. §16* (`slovensko.sk` — 50/90/100/100).
- **Spain:** *Reglamento General de Circulación (RGC) Art. 48* (50/90/100/100 belted coaches).
- **Sweden:** *Trafikförordningen (1998:1276) 4 kap. 20 §* (`riksdagen.se` — belted *tung buss* 100 km/h).
- **Switzerland:** *Verkehrsregelnverordnung (VRV) Art. 5 Abs. 2 Bst. a* (`admin.ch`, `ocn.ch` — *Gesellschaftswagen* 100 km/h *Autostrasse* & *Autobahn*).
- **Turkey:** *Karayolları Trafik Yönetmeliği Madde 100* (M2/M3 *Otobüs*: 50/80/90/100).
- **Ukraine:** *ПДР України п. 12.6(г)* (50/90/90/90).
- **United Kingdom:** *Road Traffic Regulation Act 1984 Sch. 6* / *The Highway Code Rule 124* (`gov.uk` — ≤12m 70 mph motorway, >12m 60 mph motorway, 60 dual carriageway, 50 single carriageway, 30 urban).

---
*Feature research for: ETS2 Country Realism v2.0 (Automated Workshop Publishing, Coach Realism & Patch Future-Proofing)*
*Researched: 2026-12-13*
