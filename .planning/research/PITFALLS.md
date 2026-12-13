# Pitfalls Research: ETS2 Country Realism v2.0

**Domain:** Euro Truck Simulator 2 (`AppID 227300`) — Automated SteamCMD Workshop Publishing, Real-World Coach (`bus`) Speed Limits, and Clean-Room ETS2 Patch Baseline Refresh
**Milestone:** v2.0 (*Automated Workshop Publishing, Coach Realism & Patch Future-Proofing*)
**Researched:** 2026-12-13
**Confidence:** **HIGH** (grounded in direct codebase inspection of `v1.1` modules/tests, local SCS Modding Wiki mirror, ETS2 `1.62.3.3s` baseline JSONs, `game-ci/steam-deploy#56`, `GHSA-mj96-mh85-r574`, Steamworks `workshop_build_item` documentation, and European statutory road-code verification; contributor-account CLI edge cases rated **MEDIUM** and explicitly avoided).

---

## Critical Pitfalls

### Pitfall 1: `config.vdf` Token Rot & 30-Second TOTP Timing Races in Headless GitHub Actions SteamCMD

**What goes wrong:**
Using a locally minted, base64-encoded `config/config.vdf` (`ConnectCache`) secret (`STEAM_CONFIG_VDF`) on ephemeral GitHub-hosted `ubuntu-latest` runners works once (or only locally) and then fails unpredictably on subsequent Friday runs with:
```text
Logging in user '***' to Steam Public...FAILED (Invalid Login Auth Code)
```
or `Cached credentials not found` / `FAILED (Rate Limit Exceeded)`. Conversely, switching to Steam Guard Mobile Authenticator TOTP (`STEAM_SHARED_SECRET`) fails if the TOTP code is computed in an earlier step *before* `steamcmd` finishes self-updating (burning past the 30-second TOTP window) or if a failed job automatically retries in a tight loop and trips Steam's 15–60 minute IP/account rate-limit lockout.

**Why it happens:**
1. Valve tightened SteamCMD machine-token validation (`game-ci/steam-deploy#56`, re-confirmed Aug 2026 in `duty_guvnor@743bf12`): Linux SteamCMD frequently writes no `ssfn*` sentry file, `ConnectCache` leases expire or invalidate when account state changes, and rotating Azure datacenter IPs on GitHub-hosted runners trigger fresh Steam Guard challenges.
2. `steamcmd` self-updates on first invocation inside a fresh runner/container (taking 15–45 seconds), expiring any TOTP token pre-computed in a prior GitHub Actions step (such as `CyberAndrii/steam-totp` run before `steamcmd` bootstraps).
3. Two parallel matrix jobs (`summer` and `winter`) logging in at the exact same second with the *same* 30-second TOTP code can collide on Steam's single-use TOTP replay guard!

**How to avoid:**
1. **Bootstrap `steamcmd` first (`steamcmd +quit`), THEN mint TOTP in the exact same step immediately before `+login`** using a small audited stdlib/Python HMAC-SHA1 Steam-alphabet TOTP helper (`STEAM_SHARED_SECRET` read from env, never echoed).
2. **Stagger or serialize authentication across editions** (or wait for the next 30-second TOTP boundary if <5s remain in the current window, and offset `winter` start or run `summer` -> `winter` sequentially in isolated per-edition jobs via `needs:` or separate staging containers) so two jobs never submit the identical 30-second TOTP code simultaneously.
3. **Zero blind retry loops on auth failures:** Never auto-retry `Invalid Login Auth Code`, `Access Denied`, or `Rate Limit Exceeded`; fail fast, pause auto-publish, and fall back to the persistent Release PR.
4. **Use a dedicated, unrestricted (`$5+` Steam spend) Steam publisher account owning ETS2 (`AppID 227300`)** — never a Limited account, Family-Shared license, or personal main Steam account.
5. **Prove durability in the `PUB-V2-02` hidden-item (`visibility: 2`) verification spike** across >=2–3 consecutive days on fresh `ubuntu-latest` runners before touching live Workshop IDs.

**Warning signs:**
- TOTP minted in a separate workflow step before `steamcmd` container/binary startup.
- Any reference to `STEAM_CONFIG_VDF` or `ssfn*` secrets in the Phase B workflow.
- Parallel `summer` and `winter` jobs hitting `+login` within the same 30-second clock slice.
- `max-attempts` / `retry` wrappers around `steamcmd +login`.

**Phase to address:**
Phase B Hidden-Item Verification Spike (`PUB-V2-02`) and Phase B Production Publishing Workflow (`PUB-V2-01`).

---

### Pitfall 2: Workshop Folder Layout Mismatch & Breaking SCS Workshop Uploader Re-Adoption

**What goes wrong:**
Uploading a raw `.scs` file (especially a ZIP renamed to `.scs`), pointing `contentfolder` at `universal/` instead of the Workshop root containing `versions.sii`, or letting stray files (`.vdf`, `CHANGELOG_*.md`, `README.md`, `.gitkeep`) land inside `contentfolder` either causes ETS2 `1.62+` to fail mounting the mod (`[mods] Unable to find manifest` / `[unit]` errors) or breaks `SCS Workshop Uploader` (`AppID 421800`) validation (`ERROR [00003]`) if a maintainer later needs to manually update or recover the item.

**Why it happens:**
1. `steamcmd +workshop_build_item` performs **zero SCS validation** — it happily uploads any directory tree to `steamapps/workshop/content/227300/<item_id>/`.
2. SCS Workshop mods require a strict two-level root layout (`versions.sii` at root + `universal/` directory OR `universal.zip`, with `manifest.sii`, `mod_icon.jpg`, and `description.txt` inside `universal/`). `src/ets2_realism/package/builder.py` already emits `dist/workshop/<edition>/versions.sii` + `dist/workshop/<edition>/universal/` (validated by `src/ets2_realism/validate/workshop.py`).
3. `SCS Workshop Uploader` (`421800`) caches local item state in `Documents\SCS Workshop Uploader\mod_items_data.sii`; after SteamCMD pushes an update from CI, local Uploader instances can show stale item metadata or `Error id: 2` until `mod_items_data.sii` is cleared.
4. Shipping a ZIP renamed to `.scs` (only valid for local `mod/`, forbidden on Workshop by SCS `00003` unless HashFS v2) or having both `universal/` and `universal.zip` side-by-side fails SCS validation.

**How to avoid:**
1. **Point `workshop.vdf` `contentfolder` strictly at the pre-validated `dist/workshop/<edition>/` root** (containing *only* `versions.sii` and `universal/` — never the repo root, never `dist/local/*.zip`, never `universal/` directly, and never place the `.vdf` file inside `contentfolder`).
2. **Run `ets2-realism validate workshop dist/workshop/<edition>` AND `ets2-realism audit taint` as a mandatory blocking gate in the publish job itself** (not only in the build job) right before calling `steamcmd`.
3. **Verify both runtime loading AND SCS Workshop Uploader re-adoption during the `PUB-V2-02` spike:** subscribe to the SteamCMD-uploaded hidden item in ETS2 `1.62+`, verify zero `[unit]`/`[mods]` warnings in `game.log.txt`, then clear `Documents\SCS Workshop Uploader\mod_items_data.sii` and confirm `AppID 421800` re-adopts the item cleanly.

**Warning signs:**
- Generated `workshop.vdf` written inside `dist/workshop/<edition>/` (becomes an extraneous root file violating SCS `00003`!).
- `contentfolder` pointing to `dist/workshop/summer/universal` (missing `versions.sii`) or `dist/local/`.
- Skipping `game.log.txt` verification or `421800` re-adoption during the spike.

**Phase to address:**
Phase B Hidden-Item Verification Spike (`PUB-V2-02`) and Phase B Production Publishing Workflow (`PUB-V2-01`).

---

### Pitfall 3: Accidentally Overwriting Live Workshop Title, Description, Preview Image, or Visibility via VDF

**What goes wrong:**
Including `"title"`, `"description"`, `"previewfile"`, or `"visibility"` in the CI-generated `workshop.vdf` overwrites carefully formatted Steam Community BBCode descriptions, localized titles, custom high-res Steam preview artwork, or resets live Public visibility to Hidden (`2`) on every Friday run. Conversely, using `"publishedfileid" "0"` in CI accidentally creates duplicate hidden Workshop items every week.

**Why it happens:**
SteamCMD's `workshop_build_item` treats any key present in the `"workshopitem"` VDF block as an authoritative overwrite on update, whereas omitting `"title"`, `"description"`, `"previewfile"`, and `"visibility"` preserves the remote Steam Community values and updates only `contentfolder` + `changenote`. Also, newly created items (`"publishedfileid" "0"`) stay hidden until the publisher manually accepts the Steam Workshop Legal Agreement and configures ETS2 category tags in Steam/Uploader.

**How to avoid:**
1. **Hard-restrict the production VDF generator to strictly 4 keys:** `"appid"` (`"227300"`), `"publishedfileid"` (validated non-zero integer from `vars`/`secrets`, strictly `> 0`), `"contentfolder"` (absolute path to isolated `dist/workshop/<edition>/`), and `"changenote"` (concise, sanitized, escaped UTF-8 summary <= 8,000 chars with no unescaped `"` or `\`).
2. **Add unit tests asserting the rendered VDF NEVER contains** `"title"`, `"description"`, `"previewfile"`, `"visibility"`, or `"publishedfileid" "0"` in update mode.
3. **Bootstrap live Summer and Winter items once manually** (accepting Steam Workshop Legal Agreement, setting tags/BBCode/artwork in Steam UI or SCS Workshop Uploader) and pass their immutable numeric IDs as repository configuration.

**Warning signs:**
- VDF template copied from Steamworks "Initial Upload" examples containing `"visibility" "0"` or `"title"`.
- Unescaped double quotes (`"`) or backslashes (`\`) in `CHANGELOG_*.md` injected raw into `"changenote"`, breaking SteamCMD VDF parsing (`Failed to parse build config file`).

**Phase to address:**
Phase B Hidden-Item Verification Spike (`PUB-V2-02`) and Phase B Production Publishing Workflow (`PUB-V2-01`).

---

### Pitfall 4: Partial Publish Failure & `state/published.json` Ledger Skew (and Staging Cross-Contamination)

**What goes wrong:**
In `v1.1` (`src/ets2_realism/publish/release.py:363-364`), `run_phase_a_release(..., write_state=True)` writes **both** `summer` and `winter` hashes into `state/published.json` *before* any Workshop upload happens. If Phase B copies this flow and **Summer uploads successfully** to Steam while **Winter fails** (Steam timeout, SteamPipe error, or auth blip):
- If `state/published.json` was already committed for both editions -> **Winter is permanently marked published in the ledger even though subscribers still have last week's Winter build** (silent drift until next week!).
- If `state/published.json` is *not* updated for Summer -> **re-running the workflow re-publishes Summer unnecessarily**, incrementing Summer's version suffix (`.2`) and spamming subscribers!
- Additionally, running Summer and Winter sequentially inside a single job using third-party actions like `m00nl1ght-dev/steam-workshop-deploy` (whose `rsync` omits `--delete`) cross-contaminates Summer files into Winter's upload directory.

**Why it happens:**
Phase A had a human merge gate (the maintainer merged the Release PR *only after* manually uploading both editions). Removing the human gate turns a 2-edition upload into a distributed transaction across two external Steam UGC mutations + one Git ledger commit.

**How to avoid:**
1. **Decouple build from ledger commit:** Build both editions in a `build-and-gate` job (`--write-state` disabled or written only as a *candidate* summary artifact, never committed pre-upload).
2. **Isolate per-edition publish jobs (`publish-summer`, `publish-winter`):** Each job runs on a fresh ephemeral runner, downloads *only* its own edition's validated `dist/workshop/<edition>/` artifact, uploads via SteamCMD, and outputs `published=true|false` + `edition_state` JSON.
3. **Merge ledger per-edition in a final `record-state` job (`if: always()`):** Read the actual `publish-summer` and `publish-winter` outcomes and update `state/published.json` **strictly for editions whose SteamCMD upload actually succeeded** (keeping `previous_state` intact for any failed edition!), then commit directly to `master` ONLY if all changed editions succeeded — OR open/update the fallback Release PR + alert issue if either edition failed, preserving the partial-success ledger cleanly so a manual re-run uploads *only* the failed edition.
4. **Never share a staging path or use `rsync` without `--delete`.** Invoke `steamcmd` directly against the edition's clean downloaded artifact directory.

**Warning signs:**
- `publish release --write-state` invoked and committed *before* SteamCMD upload succeeds.
- Single job uploading both `summer` and `winter` in a shell loop.
- `state/published.json` updated atomically for both editions without checking per-edition SteamCMD exit status AND stdout success marker (`Success.` / `PublishedFileId`).

**Phase to address:**
Phase B Production Publishing Workflow (`PUB-V2-01`).

---

### Pitfall 5: Secret Leakage in SteamCMD Logs, Exit-Code False Positives, and Workflow Trigger Exposure (ASVS L2)

**What goes wrong:**
1. **Log exfiltration (`GHSA-mj96-mh85-r574` class):** On failure, naive SteamCMD wrappers run `cat ~/Steam/logs/*`, `set -x`, or pass `+login "$USER" "$PASS" "$TOTP"` where shell trace, SteamCMD stdout, `stderr.txt`, `connection_log.txt`, or `content_log.txt` echo credentials, session tokens, or `config.vdf` paths into **public GitHub Actions logs** (this is a **public repo**!).
2. **SteamCMD exit-code traps:** SteamCMD can exit `0` or non-standard codes (`5`, `7`, `8`, `42`) depending on whether `+quit` ran after a failed `+workshop_build_item` — trusting `$?` alone can silently swallow a failed upload, OR dumping raw `stderr.txt` on failure leaks sensitive strings.
3. **Pull-request secret exposure:** Running any SteamCMD workflow on `pull_request_target` or unpinned third-party actions (`@v4` / floating Docker `:latest`) allows supply-chain exfiltration of `STEAM_PASSWORD` and `STEAM_SHARED_SECRET`.

**Why it happens:**
Standard SteamCMD debugging tutorials recommend `set -x` and dumping `~/Steam/logs/stderr.txt` + `content_log.txt` on error, and third-party actions like `m00nl1ght-dev/steam-workshop-deploy` historically did `chmod 777 config.vdf` and `cat "$steamdir"/logs/*` on a floating Docker base image.

**How to avoid (ASVS L2 Controls):**
1. **Pass credentials safely and mask dynamically:** Never enable `set -x` in publish steps; emit `::add-mask::` for the dynamically minted TOTP code as well as static secrets; pass SteamCMD commands via a `0600` temp `+runscript` file inside `$RUNNER_TEMP` (deleted in an `EXIT` trap via `shred`/`rm -f`) rather than exposing passwords in `ps`/argv or echoed shell strings.
2. **Sanitize all SteamCMD stdout/stderr through an audited Python wrapper:** Capture SteamCMD stdout/stderr to a private `0600` temp file, filter/redact any credential/token/account/session-ID patterns (`ConnectCache`, `password`, `STEAM_USERNAME`, `TOTP`, hex tokens >=32 chars), emit ONLY a structured allowlisted diagnostic summary (exit code, Steam `EResult` code, `Success.` verification, `PublishedFileId` match) to stdout/step summary, and **never** `cat` `~/Steam/config/*` or raw `~/Steam/logs/*` or upload Steam logs as workflow artifacts!
3. **Verify explicit success signature:** Require BOTH `exit_code == 0` AND SteamCMD's explicit `Success.` confirmation for the exact target `publishedfileid` before marking an edition published.
4. **Hard trigger & environment boundary:** Restrict Phase B workflow strictly to `schedule` + `workflow_dispatch` (NEVER `pull_request` / `pull_request_target`), scope Steam secrets strictly inside a protected GitHub Environment (`steam-workshop-prod` / `steam-workshop-spike`) with branch protection (`master` only), pin 100% of GitHub Actions by 40-char SHA and any SteamCMD Docker image by immutable `sha256:` digest (or install `steamcmd` via pinned distro package/hash), and retain zero inline YAML Python heredocs (all logic in unit-tested `src/ets2_realism/publish/` CLI subcommands).

**Warning signs:**
- `set -x`, `cat ~/Steam/logs/*`, or `actions/upload-artifact` including `$HOME/Steam` or `$RUNNER_TEMP`.
- Steam secrets stored as repo-wide secrets instead of scoped Environment secrets.
- Floating `@v3` / `steamcmd/steamcmd:latest` tags in Phase B workflow.
- Treating `steamcmd` exit code `0` as proof of upload without parsing `workshop_build_item` confirmation.

**Phase to address:**
Phase B Hidden-Item Verification Spike (`PUB-V2-02`) and Phase B Production Publishing Workflow (`PUB-V2-01`).

---

### Pitfall 6: Hands-Off Auto-Publish Pushing Anomalous Prices or Broken Builds (Wrong Anomaly Gate Thresholds)

**What goes wrong:**
Two opposite failure modes break hands-off weekly publishing:
- **Too permissive (Silent bad publish):** An upstream EU feed changes its column layout (e.g., EC Weekly Oil Bulletin returning EUR/1000L without dividing by 1000, or a broken FX feed returning 10× rates, or all EU Tier 1 feeds failing simultaneously) and hands-off Phase B pushes broken `fuel_price` / totem strings live to thousands of Workshop subscribers.
- **Too strict (Permanent false pause):** Gating Phase B on `len(fetch_summary.alerts) == 0` pauses auto-publishing **every single Friday forever**, because `dist/fetch_summary.json` routinely carries benign `warning` alerts for non-Core territories (e.g., `stale_tier3_curated` for 180d+ Tier 3 African/Asian countries, or `extended_fx_alerts` for non-Core currencies like `SYP`/`KPW`/`VES` — see `src/ets2_realism/publish/workflow_summary.py:86-146`).

**Why it happens:**
The v1.1 `FetchRunReport` (`src/ets2_realism/fetch/models.py:108-129`) spans **225 global territories** (`eu_tier1`, `global_tier1`, `tier2`, `tier3`, `151` currencies), whereas Steam Workshop Core Summer & Winter only ship the **36 Vanilla+DLC European countries** (`data/baselines/ets2_1.62_def/countries.json`). Conflating global Tier 2/3/extended-FX warnings with Core EU anomalies either blinds the gate or locks it permanently shut.

**How to avoid:**
1. **Build a dedicated, unit-tested `publish gate` evaluator (`src/ets2_realism/publish/gate.py`)** that explicitly classifies `FetchRunReport`, `ValidationReport`, and `PhaseAReleaseSummary` into **blocking Core anomalies** vs **non-blocking informational warnings**:
   - **MUST PAUSE auto-publish (and open fallback Release PR + alert issue):**
     - Any Offline SCS Validator error OR warning (`validation_report.errors` or `validation_report.warnings` non-empty).
     - Any `ETS2R-INV-LICENSE-TAINT` violation.
     - Any `LockAlert` with `severity == "error"` affecting any Core country or Core currency.
     - Any `fuel_price` WoW jump `>25%` / out-of-bounds circuit-breaker trigger on a Core country.
     - `eu_tier1_feeds_failed > 0` above threshold (e.g., EC Weekly Oil Bulletin failed *and* fallbacks failed, or >N Core countries fell back to stale lockfile).
     - `fetch_report.ok == False`.
   - **ALLOW auto-publish (logged in Step Summary / changelog only):**
     - `stale_tier3_curated` warnings on non-Core territories.
     - `extended_fx_alerts` warnings on non-Core currencies (outside the 36 Core currencies).
     - Single Tier 2 non-Core portal fallback.
2. **Always include a manual `workflow_dispatch` override (`dry_run` / `force_publish_override`):** Allows a maintainer to inspect a paused Release PR and either merge manually or trigger a verified publish once an upstream shock (e.g., real wartime/tax fuel spike >25%) is confirmed genuine.

**Warning signs:**
- Checking `alerts.length > 0` blindly in YAML instead of scoping anomalies to Core countries/currencies & alert severity/codes.
- Auto-publishing when `validate workshop` emits `WARN 00001`/`WARN 00002` or when `eu_tier1_feeds_succeeded == 0`.

**Phase to address:**
Phase B Production Publishing Workflow (`PUB-V2-01`).

---

### Pitfall 7: Confusing Standard Buses vs Certified Tempo-100 Coaches & Seasonal Winter Bus Rules (`COACH-V2`)

**What goes wrong:**
European traffic codes split buses into **multiple legal sub-categories** (city/standing-passenger buses, standard buses >3.5t, Tempo-100 / certified touring coaches, heavy coaches >10t or >12m), whereas ETS2 `speed_limits.sii` has only **one** `vehicle_speed_class: bus` block. Without an explicit, documented policy:
- Mixing "unqualified standard bus" (`80` km/h in DE/PL) in some countries and "certified touring coach" (`100` km/h in AT/DE/PL) in others creates inconsistent gameplay (especially with SCS's upcoming Coaches DLC / touring coach gameplay where ETS2 AI & player coaches represent long-distance coaches, not city buses with standing passengers!).
- **Real bug ALREADY lurking in `data/laws/countries/fi.json`:** In v1.1 `fi.json`, `car` motorway `urban_limit` is `80` km/h (summer & winter), while `bus` motorway `urban_limit` is **`100` km/h** — meaning a bus is allowed to drive **20 km/h faster than a passenger car** on Finnish urban motorways, AND Finland's winter `bus` motorway limit stays `100` even if winter reductions apply!
- Confusing **France's weight split** (`100` km/h motorway for coaches <=10t vs `90` km/h for >10t — standard full-size 12m–15m touring coaches are 18–26t GVW, i.e., **>10t**, though French Code de la route Art. R413-10 specifically grants ABS-equipped coaches `100` km/h on motorways even >10t! Always verify against primary Légifrance statute, NOT secondary summaries!).
- Confusing **UK coach length & limiter rules:** Highway Code allows `70 mph` on motorways for buses/coaches **<=12m** and `60 mph` for coaches **>12m** (while EU/UK electronic speed limiters cap modern coaches at `100 km/h` ≈ `62 mph`).
- Assuming **seasonal winter drops** for cars in FI/EE/LT automatically apply identically to buses: in **Estonia** buses are capped at `90` year-round (not `110` summer), in **Lithuania** buses stay `100`/`90`/`80` across seasons under KET 131 while cars drop `130 -> 110`, whereas in **Finland** `Tieliikennelaki 729/2018` caps class-100 coaches at `100` on motorways (where winter road signs drop `120 -> 100`) and `80` on winter-reduced main/express roads (`100 -> 80`).

**Why it happens:**
Secondary web tables (Wikipedia, travel blogs, tourist guides) routinely contradict each other on DE Tempo-100, FR Art. R413-10 ABS exceptions, PL Art. 20.4 certified-coach `100` km/h, and UK 12m length thresholds, and v1.0 left vanilla ETS2 `bus` blocks untouched while auditing `car` and `truck`.

**How to avoid:**
1. **Lock an explicit Coaching Policy Decision (`COACH-POLICY`) BEFORE editing any country JSON:** Define clearly that `vehicle_speed_class: bus` models **standard European touring coaches** (seated passengers, ABS/seatbelts, Tempo-100 certified where statutory — matching ETS2's intercity coach traffic & Coaches DLC), and document any country-specific statutory rationale in `statutory_notes[]`.
2. **Verify every country against primary statutory sources** (EU Going Abroad / official national road codes: StVO §18 DE, StVO AT, Légifrance R413-10 FR, Prawo o ruchu drogowym Art. 20 PL, Finlex 729/2018 FI, Liiklusseadus EE, KET 131 LT, gov.uk/speed-limits GB) — never from tourist blogs or OSM Wiki.
3. **Add cross-class sanity invariants in tests:** Assert that for every country and season:
   - `bus.urban_limit <= car.urban_limit` (unless `car` is `0`/unlimited — catches the `fi.json` `100 > 80` urban motorway inversion!).
   - `bus.limit <= car.limit` (when `car.limit > 0`).
   - `bus.limit <= bus.max_limit` (when `max_limit is not None`) and `bus.urban_limit <= bus.limit` (unless intentionally equal on motorways).
   - `winter.bus.limit <= summer.bus.limit` for every lane.

**Warning signs:**
- `bus` `urban_limit` higher than `car` `urban_limit` (e.g., `fi.json` motorway `100` vs `80`).
- Copy-pasting `car` winter drops onto `bus` without checking whether `bus` was already below the winter ceiling (e.g., EE `90` or LT `100`).
- Mixing Tempo-100 (`100`) in DE with uncertified (`80`) in PL without a consistent policy.

**Phase to address:**
Coach (`bus`) Speed Limits Audit (`COACH-V2`).

---

### Pitfall 8: Breaking ETS2 `speed_limits.sii` Semantics, `uncommon`/`max_limit` Invariants, UK `mph` Units, and Existing Test/Allowlist Contracts

**What goes wrong:**
Editing `bus` speed limits across 36 Vanilla+DLC + European ProMods territories triggers silent gameplay bugs or immediate CI failures across four tightly coupled subsystems:
1. **`limit` vs `max_limit` mismatch:** In ETS2 `speed_limits.sii`, `limit` is the unsigned default road speed while `max_limit` is the hard ceiling enforced even when highway signs post a higher car limit (e.g., 130 km/h signs). Updating `bus.limit` (say `80 -> 100`) while forgetting `bus.max_limit` (leaving `80`) silently clamps coaches to `80` everywhere! Conversely, changing `max_limit` from `int` to `None` (or vice versa) **fails `ETS2R-INV-SPEED-BLOCKS`** (`src/ets2_realism/validate/invariants.py:326-333`), which enforces exact nullability parity with the ETS2 baseline.
2. **`slow_road` & `uncommon` flags on BG / RO / TR:** Bulgaria, Romania, and Turkey have a 4th lane (`slow_road`, `30/30/30`, `uncommon: true`) and explicit `uncommon: false` on their first 3 lanes. Dropping `uncommon` or altering `slow_road` breaks both `validate/invariants.py:311-325` and `tests/test_registry_contracts.py:372-383`.
3. **Imperial `mph` vs metric `km/h` trap:** In ETS2, when `imperial_units: true` is set (`uk.sui` — and in ProMods territories `GG`, `IM`, `JE`), ETS2 interprets all integers in `speed_limits.sii` as **mph**, NOT km/h! Entering `100` (km/h) in `gb.json` sets UK coaches to **100 mph (161 km/h)**! Meanwhile Gibraltar (`GI`) uses `kmh` (`tests/test_registry_contracts.py:272-274`).
4. **Hardcoded test assertions & OSM allowlist drift:** `tests/test_registry_contracts.py:357-361` asserts exact `GB` `bus` speeds `[(50, 30), (60, 30), (70, 70)]`; and `src/ets2_realism/audit/osm_speeds.py:301` ALREADY compares `bus` against OSM `maxspeed:bus` — meaning every Tempo-100 / statutory coach update that diverges from OSM's uncertified `maxspeed:bus` will trigger new unacknowledged drift findings in monthly `osm-speed-audit.yml` unless documented cleanly in `data/laws/speed_audit_allowlist.json` (which currently has 11 `car`-only entries).

**Why it happens:**
The codebase enforces strict cross-layer invariants (`registry/models.py`, `validate/invariants.py`, `tests/test_registry_contracts.py`, `audit/osm_speeds.py`), and `speed_unit` is a per-country property (`kmh` vs `mph`) rather than per-field.

**How to avoid:**
1. **Update `limit` and `max_limit` together** on every `bus` lane (preserving `max_limit` non-nullability on all 36 Vanilla+DLC countries, and allowing `max_limit > limit` only where statutory signed-road ceilings exceed unsigned defaults, as in `RO`/`SE` trucks).
2. **Never modify `uncommon` or `slow_road`** on `BG`/`RO`/`TR` (or any country whose baseline defines them).
3. **Add a range guard per `speed_unit`:** Assert `mph` `bus` speeds `<= 75` mph and `kmh` `bus` speeds `<= 115` km/h in schema/contract tests so a km/h value can never sneak into `GB`/`GG`/`IM`/`JE`.
4. **Run the full offline suite + live `ets2-realism audit osm-speeds` after updating `bus` limits:** Add clean-room statutory allowlist entries (with `vehicle_class: "bus"` — already supported by `audit/models.py:10`!) to `data/laws/speed_audit_allowlist.json` for every verified statutory divergence (e.g., Tempo-100 vs uncertified OSM `maxspeed:bus`), keeping `speed_audit_allowlist.json` UTF-8 no-BOM LF sorted JSON with zero taint.

**Warning signs:**
- Editing `data/laws/countries/*.json` by hand without running `serialize_registry_json_bytes()` (breaks `test_registry_contracts.py:189-191` canonical formatting check!).
- `bus` `limit != max_limit` accidentally introduced when only updating `limit`.
- `osm-speed-audit.yml` flooding GitHub Issues with unacknowledged `bus` drift rows next month.

**Phase to address:**
Coach (`bus`) Speed Limits Audit (`COACH-V2`).

---

### Pitfall 9: `CC BY-SA` / `ODbL` License Contamination During the Coach Speed Audit (`ETS2R-INV-LICENSE-TAINT`)

**What goes wrong:**
While researching European coach speed limits across 36 Vanilla+DLC + ~30 European ProMods territories, a developer or script copies values directly from the OpenStreetMap Wiki (`Speed limits` table — **`CC BY-SA 2.0`**) or `westnordost/osm-legal-default-speeds` (**`CC BY-SA 2.0`**), or pastes an `openstreetmap.org` / `wiki.openstreetmap.org` URL into a country JSON's `sources[]` or `statutory_notes[]` or `speed_audit_allowlist.json`. Even a single reference string fails `ETS2R-INV-LICENSE-TAINT` (`src/ets2_realism/audit/taint.py:15-27` and `validate/invariants.py:46-58`), and copying OSM-compiled tables violates the project's **`CC BY 4.0`** open-data license boundary.

**Why it happens:**
OSM Wiki's country speed-limit summary table is the top search result for "Europe bus speed limits", making it dangerously tempting to cite or ingest directly instead of consulting official national statutes or the European Commission's *Going Abroad* (`CC BY 4.0` / EU Reuse Decision 2011/833/EU) portal.

**How to avoid:**
1. **Use `ets2-realism audit osm-speeds` strictly as a read-only drift detector**, never as a data source for `data/laws/`.
2. **Cite ONLY primary official statutes and EU/UN government sources** in `data/laws/countries/<iso2>.json` `sources[]` (e.g., `transport.ec.europa.eu/transport-themes/road-safety/going-abroad_en`, national legislation portals like `gesetze-im-internet.de`, `legifrance.gouv.fr`, `finlex.fi`, `gov.uk`, `isap.sejm.gov.pl`).
3. **Run `ets2-realism audit taint` and `pytest tests/test_license_taint_gate.py` on every edit** — and never import `ets2_realism.audit` from `registry/`, `package/`, or `baseline/` (enforced by the AST DAG isolation wall).

**Warning signs:**
- Any `openstreetmap.org`, `osm`, `ODbL`, `CC BY-SA`, or `westnordost` string in `data/laws/` or `data/laws/speed_audit_allowlist.json`.
- Missing primary statutory citations in updated `sources[]` or `statutory_notes[]`.

**Phase to address:**
Coach (`bus`) Speed Limits Audit (`COACH-V2`).

---

### Pitfall 10: Clean-Room IP Leakage & Non-Deterministic Baseline Refresh (`PATCH-V2`)

**What goes wrong:**
When building `baseline diff` and `baseline refresh` against a local ETS2 Steam install (`def.scs`, `locale.scs`, `version.scs`, `dlc_*.scs`):
1. **Raw SCS `.sii`/`.sui` leak into Git:** Look at `src/ets2_realism/baseline/extractor.py:217-224` — it ONLY blocks `--raw-cache-dir` inside `repo/data/`, **NOT anywhere else inside `repo_root`** (e.g., passing `--raw-cache-dir state/raw` or `--raw-cache-dir .cache_raw` inside the checkout would dump copyrighted SCS `.sii`/`.sui` files into the working tree where `git add .` could commit them!).
2. **`extra_attributes` verbatim blob creep:** `BaselineCountry.extra_attributes` (`dict[str, list[str]]`) stores raw unparsed attribute values; if a future ETS2 patch adds long string attributes, comments, or nested references, blindly serializing arbitrary raw SII text could drift past clean-room structured metadata.
3. **Non-deterministic diffs:** Introducing timestamps (`extracted_at`), absolute local file paths (`D:\SteamLibrary\...`), unsorted dict/set outputs, or CRLF line endings into refreshed baseline JSONs causes huge noisy git diffs on every run and breaks `verify_baseline_bundle()` byte-for-byte reproducibility.

**Why it happens:**
Local developer tooling often writes debug caches into repo-relative folders or stamps `datetime.now()` into manifests, forgetting that this is a **public open-source repository** with strict clean-room IP boundaries and byte-deterministic SHA-256 baseline verification.

**How to avoid:**
1. **Expand the repo-root guard in `extractor.py` and `baseline refresh`:** Reject `--raw-cache-dir` anywhere inside `find_repo_root()` unless it is explicitly inside a gitignored directory verified via `.gitignore` (better: forbid `--raw-cache-dir` anywhere inside `repo_root` completely, forcing an external/temp path like `$TEMP/ets2-raw`).
2. **Keep `baseline refresh` strictly structured JSON only:** Run `verify_baseline_bundle()` automatically at the end of `baseline refresh` (which rejects `.sii`/`.sui`, BOM, `\r`, and SHA-256 mismatches) AND run `test_baseline_contracts.py` + `audit taint`.
3. **Zero volatile fields in baseline JSONs:** Never store `extracted_at`, host OS, username, or local Steam path in `manifest.json`; sort all lists deterministically (`slug`, `board_name`, `active_locales`, `tz_keys`, `fp_keys`, `dlc_country_audit` keys, `extra_attributes` keys) and serialize via `json.dumps(..., indent=2, sort_keys=True, ensure_ascii=False) + "\n"`.

**Warning signs:**
- Any local path (`C:\`, `D:\`, `/home/`) or ISO timestamp appearing in `data/baselines/*/manifest.json`.
- `.sii` or `.sui` files appearing anywhere under `data/` or git status after running `baseline refresh`.

**Phase to address:**
ETS2 Game-Patch Drift Detector & Baseline Refresh (`PATCH-V2`).

---

### Pitfall 11: Hardcoded `1.62` / `36`-Country / `uk`-Only Assumptions Breaking on ETS2 `1.63+` & New Map DLCs (Ireland DLC Time Bomb!)

**What goes wrong:**
Running `baseline refresh` on ETS2 `1.63+` (or a future DLC such as **Isle of Ireland**, **Benelux rework**, **Heart of Russia**, or **Iceland** updates) silently breaks or fails tests across **at least 7 hardcoded `1.62` assumptions** already present in the `v1.1` codebase:
1. **Ireland / Left-Hand Traffic Time Bomb (`src/ets2_realism/validate/invariants.py:171-193`):**
   ```python
   expected_imperial = slug == "uk"
   expected_leftside = slug == "uk"
   ```
   SCS already ships `gas_ie_*` Irish fuel boards in `1.62` `def.scs`. The moment SCS adds `ireland.sui` (`leftside_traffic: true`, `imperial_units: false`) in a future DLC, `validate_core_realism_invariants()` will **hard-fail `ETS2R-INV-LEFTSIDE`** on valid vanilla Ireland!
2. **Hardcoded Baseline Directory Name (`data/baselines/ets2_1.62_def`) & Wheel Bundle Drift:**
   - `src/ets2_realism/paths.py:23`: `DEFAULT_BASELINE_REL = "data/baselines/ets2_1.62_def"`
   - `pyproject.toml:45,55`: `"data/baselines/ets2_1.62_def" = "_ets2_realism_data/data/baselines/ets2_1.62_def"` (wheel `force-include` + `sdist` `include`)
   - `src/ets2_realism/cli/baseline_cmd.py:104`: `default=Path("data/baselines/ets2_1.62_def")`
   - `tests/test_wheel_packaging.py:23`: `EXPECTED_BUNDLED_FILE_COUNT = 240`
   - `tests/_fixtures.py` and 10+ test modules hardcode `data/baselines/ets2_1.62_def`!
   If `baseline refresh` creates a new directory `data/baselines/ets2_1.63_def` without updating `paths.py` and `pyproject.toml`, **standalone wheels (`_ets2_realism_data`) silently keep shipping stale `1.62` baselines or fail `test_wheel_packaging.py`**!
3. **Hardcoded `vanilla_1_62: bool` & `EXPECTED_CORE_COUNTRY_SLUGS` (`36`):**
   - `src/ets2_realism/registry/models.py:117`: `vanilla_1_62: bool` field name & `loader.py:425-438` strict equality check against baseline slugs.
   - `src/ets2_realism/validate/_contents.py:84-120`: hardcoded 36-slug `EXPECTED_CORE_COUNTRY_SLUGS` fallback.
   - `tests/test_baseline_contracts.py:112` (`assert m.country_count == 36`) and `tests/test_registry_contracts.py:154` (`assert len(vanilla_entries) == 36`).
4. **Hardcoded `1.62` fallback in `publish/release.py:108` & `package/builder.py:94`:** OK when `manifest.json` has `game_version`, but `baseline refresh` must also surface required updates to `data/mappings/ets2_countries.json` (`baseline_game_version`, new `country_id`, `vanilla_*` flag) and `package/totems.py` (new `gas_*` board prefix mappings if a new DLC adds an unmapped fuel board!).

**Why it happens:**
In `v1.0`/`v1.1`, ETS2 `1.62.3.3s` was a fixed target, so version-specific constants (`ets2_1.62_def`, `36`, `uk`-only leftside) were baked directly into paths, schemas, invariants, and tests.

**How to avoid:**
1. **Keep one canonical active baseline directory OR explicit pointer — and check `_ets2_realism_data` sync:** Either keep the canonical directory version-agnostic (or explicitly synchronize `DEFAULT_BASELINE_REL`, `pyproject.toml`, and `manifest.json` while keeping `baseline refresh` validating all downstream sync invariants in its diff report!). Note: **Do NOT break `RealismSnapshot` `schema_version: 1` or existing `ets2_countries.json` wire compatibility** (`PROJECT.md` Out of Scope!).
2. **Fix `invariants.py` `leftside_traffic` / `imperial_units` check:** Validate `candidate.leftside_traffic == baseline.leftside_traffic` and `candidate.imperial_units == baseline.imperial_units` (comparing against the extracted baseline + an explicit left-hand-drive statutory allowlist `{uk, ireland, cyprus, malta}` rather than hardcoded `slug == "uk"`!).
3. **Make `baseline diff` emit an actionable "Post-Refresh Checklist" report:** Explicitly detect and report:
   - Added/removed countries (flagging required updates in `data/mappings/ets2_countries.json`, `data/laws/countries/<iso2>.json`, and `EXPECTED_CORE_COUNTRY_SLUGS`).
   - Added/removed `gas_*` fuel boards (flagging any new board prefix that `package/totems.py` cannot map to a known `fp_*` token!).
   - Changed locales (`active_locales`), `tz_keys`, or `fp_keys`.
   - Changed `mass_limit_per_axle_count[]`, `regions[]`/`region_areas[]`, `secondary_time_zone*`, `leftside_traffic`, or `speed_limits.sii` vehicle classes/lanes (e.g., if SCS adds a new class or `slow_road` lane!).
   - Wheel bundle (`pyproject.toml` / `_ets2_realism_data`) & `baseline_game_version` drift.

**Warning signs:**
- Refreshing `data/baselines/` without checking `pyproject.toml`, `paths.py`, `data/mappings/ets2_countries.json`, `package/totems.py`, and `tests/test_wheel_packaging.py`.
- `baseline diff` reporting "0 differences" because it only compared `manifest.json` counts instead of deep structural diffs of `regions[]`, `mass_limit_per_axle_count[]`, `fuel_boards`, and `speed_limits` blocks.

**Phase to address:**
ETS2 Game-Patch Drift Detector & Baseline Refresh (`PATCH-V2`).

---

### Pitfall 12: HashFS v2 Stripped-Root & `dlc_*.scs` Discovery Misses During Patch Drift Detection

**What goes wrong:**
In ETS2 `1.62.3.3s`, all 36 countries and all 457+ fuel boards live inside `def.scs`, and `dlc_*.scs` only hold `traffic.<dlc>.sii`. Accordingly, `src/ets2_realism/baseline/extractor.py:236-243` **only mounts `def.scs`** into `def_stack` (running `_audit_dlc_archives()` solely for a diagnostic count). If ETS2 `1.63+` or a future map DLC:
- Ships a new country (`def/country.<dlc>.sii` + `def/country/<slug>.sui`) or new fuel boards (`def/sign/board/gas_*.sii`) inside `dlc_<name>.scs` instead of `def.scs`, OR
- Ships a stripped-root HashFS v2 archive (like `locale.scs` which omits the `/` root directory entry and requires explicit seeded prefixes like `"locale"`, `"def"`, `"base/def"`), OR
- Uses a new board naming pattern not matching `_FUEL_BOARD_PREFIXES` (`gas_`, `es_95_`, `es_diesel_`, `pt_95_`, `pt_diesel_`) or `@@fp_` in `def/sign/board/`,
then `baseline diff` / `baseline refresh` will **silently miss the new DLC country or fuel boards**, causing the compiled Core mod to drop new DLC countries or leave new gas stations stuck on vanilla prices!

**Why it happens:**
HashFS v2 archives can omit root directory entries (requiring seeded traversal via `DEFAULT_SEEDED_PREFIXES` or `walk(["locale"])`), and `_audit_dlc_archives()` currently checks only `def/country*.sii` — not `def/sign/board/` or `locale/` inside `dlc_*.scs`.

**How to avoid:**
1. **Expand `_audit_dlc_archives()` in `baseline diff`:** Probe every `dlc_*.scs` with seeded prefixes (`def`, `base/def`, `def/country`, `base/def/country`, `def/sign/board`, `base/def/sign/board`, `locale`, `base/locale`) and **loudly surface a high-severity drift warning** whenever *any* `dlc_*.scs` contains `def/country/*.sui`, `speed_limits.sii`, `def/sign/board/*` fuel boards, or `locale/` entries (so the maintainer knows immediately if SCS shifted data from `def.scs` into a `dlc_*.scs` archive!).
2. **Test `baseline diff` against synthetic HashFS v2 stripped-root fixtures and synthetic `dlc_ireland.scs` archives** in offline `pytest` so DLC discovery never silently regresses.
3. **Never silently ignore unreadable/new HashFS compression or magic bytes** (`ProtectedPayloadError`, `UnsupportedCompressionError`) — fail loudly with exact archive filename and header bytes so a new SCS archive format in `1.63+` is caught immediately.

**Warning signs:**
- `dlc_country_audit` returning `0` across all DLCs because a new DLC uses an unseeded HashFS v2 prefix or puts boards under `base/def/sign/board/`.
- Catching broad `Exception` while scanning `dlc_*.scs` and skipping silently.

**Phase to address:**
ETS2 Game-Patch Drift Detector & Baseline Refresh (`PATCH-V2`).

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Using `STEAM_CONFIG_VDF` (`ConnectCache`) instead of live post-bootstrap TOTP | Faster initial setup (no TOTP generator code) | Silent weekly CI auth breakage (`Invalid Login Auth Code`) every few weeks on rotating GitHub runner IPs | **Never** on ephemeral GitHub-hosted runners |
| Using a third-party all-in-one Steam Workshop Action (`m00nl1ght-dev/steam-workshop-deploy` or floating `@v4`) | Fewer lines of YAML | Unpinned Docker base image, `rsync` missing `--delete` (Summer/Winter leak), `chmod 777 config.vdf`, raw log dumps (`GHSA-mj96-mh85-r574` risk) | **Never** — use a small audited Python wrapper inside `src/ets2_realism/publish/` + pinned official/distro `steamcmd` |
| Updating `state/published.json` before SteamCMD upload completes | Reuses Phase A `run_phase_a_release(--write-state)` untouched | Partial-failure ledger skew (Summer succeeds, Winter fails -> Winter stuck un-updated or Summer spammed on retry) | **Never** in Phase B auto-publish |
| Copying OSM Wiki bus speed tables into `data/laws/` | Saves 1–2 hours of statutory verification | **`CC BY-SA` license contamination** violating project `CC BY 4.0` license + breaks `ETS2R-INV-LICENSE-TAINT` | **Never** |
| Skipping `speed_audit_allowlist.json` updates after Coach audit | Less JSON bookkeeping | Monthly `osm-speed-audit.yml` spams false-positive GitHub Issues for every Tempo-100 country | **Never** — update allowlist in the same PR as `COACH-V2` |
| Overwriting `data/baselines/ets2_1.62_def/` in-place with `1.63` files while keeping the folder named `ets2_1.62_def` | Avoids touching `pyproject.toml` / 15 test paths | Confusing misleading path name (`1.62` containing `1.63` data), stale error messages & docs | Only temporarily if a clean version-agnostic alias (`ets2_def` or pointer) isn't introduced; better to design clean versioning in `PATCH-V2` |

---

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| **SteamCMD (`+workshop_build_item`)** | Running `steamcmd +login "$USER" "$PASS" "$TOTP"` where `TOTP` was generated in a prior step; relying solely on exit code `0`; putting `workshop.vdf` inside `contentfolder`. | Run `steamcmd +quit` first to finish self-update; mint TOTP inline immediately before `+login` (waiting if `<5s` remain in 30s window); write `0600` `+runscript` & `workshop.vdf` in `$RUNNER_TEMP` (outside `contentfolder`); require exit code `0` AND `Success.` stdout match. |
| **Steam Workshop VDF (`workshop.vdf`)** | Including `"title"`, `"description"`, `"previewfile"`, `"visibility"`, or unescaped quotes in `"changenote"`. | Emit **only** `"appid"`, `"publishedfileid"` (`>0`), `"contentfolder"`, and VDF-escaped `"changenote"` (`\` -> `\\`, `"` -> `\"`, strip control chars, cap length). |
| **SCS Workshop Uploader (`AppID 421800`)** | Assuming SteamCMD uploads stay seamlessly visible in Uploader without cache refresh, or uploading raw `.scs` ZIPs. | Upload strictly `versions.sii` + `universal/` (passing `ets2-realism validate workshop`); document clearing `Documents\SCS Workshop Uploader\mod_items_data.sii` to force Uploader re-adoption when needed. |
| **GitHub Actions (`phase-b` / `release-weekly`)** | Committing `state/published.json` via `git push` on a protected `master` without branch-rule/bot token compatibility, or running on `pull_request_target`. | Restrict triggers strictly to `schedule` + `workflow_dispatch`; use isolated GitHub Environment (`steam-workshop-prod`); verify whether `master` branch protection allows `github-actions[bot]` push or requires a clean auto-merge PR for the post-publish ledger update. |
| **OSM Speed Drift Audit (`westnordost`)** | Treating OSM `maxspeed:bus` as authoritative for Tempo-100 coaches (OSM often encodes uncertified `80` km/h rather than Tempo-100 `100` km/h). | Keep `audit/` AST-quarantined & read-only; add verified statutory entries (`vehicle_class: "bus"`) to `data/laws/speed_audit_allowlist.json` whenever Tempo-100 / seasonal rules intentionally differ. |
| **ETS2 HashFS v2 (`def.scs`, `locale.scs`, `dlc_*.scs`)** | Calling `list_paths()` without seeded prefixes on stripped-root archives (`locale.scs`, future `dlc_*.scs`). | Always pass explicit seeded prefixes (`("locale",)`, `("def", "base/def", "def/sign/board", "base/def/sign/board")`) and assert non-empty expected roots. |

---

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| **SteamCMD self-update eating the 30-second TOTP window** | Intermittent `FAILED (Invalid Login Auth Code)` on cold GitHub runners despite correct `STEAM_SHARED_SECRET`. | Always warm up / self-update `steamcmd` (`steamcmd +quit`) *before* computing the TOTP code, and wait for the next 30s tick if `<5s` remain in the current TOTP slice. | Happens on ~20–50% of cold `ubuntu-latest` runs if TOTP is pre-computed. |
| **Unbounded `dlc_*.scs` full-archive walk in `baseline diff`** | `baseline diff` takes 30–60+ seconds walking tens of thousands of textures/models across 96+ `.scs` archives (base + map + paintjob DLCs). | Only probe targeted seeded prefixes (`def`, `base/def`, `def/country`, `def/sign/board`, `locale`) in `dlc_*.scs` — never decompress non-def asset directories (`.dds`, `.pmg`, `.bank`). | Noticeable at 90+ installed ETS2 DLCs (typical full-DLC Steam install). |
| **Building/validating both editions twice across separate jobs** | Wasted CI minutes & subtle drift if `publish-summer` rebuilds with fresh timestamps/rates instead of uploading the exact validated artifact from `build-and-gate`. | Build, validate, and verify both editions **once** in `build-and-gate`, upload `dist/workshop/{summer,winter}` as artifacts with SHA-256 checksums, and verify artifact SHA-256 inside each isolated `publish-<edition>` job before calling SteamCMD. | Breaks determinism immediately if upstream feeds change between jobs. |

---

## Security Mistakes (ASVS L2 Controls)

| Mistake | Risk (ASVS L2) | Prevention |
|---------|----------------|------------|
| **Using personal main Steam account for CI publishing** | **CRITICAL (ASVS V2/V4):** Compromise of CI secrets exposes personal library, inventory, and all unrelated Workshop items. | Provision a dedicated unrestricted (`$5+`) Steam publisher account owning only ETS2 (`227300`), scoped strictly to this mod's Workshop items. |
| **Dumping raw SteamCMD logs / `stderr.txt` / `content_log.txt` / `config.vdf` on failure** | **HIGH (ASVS V7.1 / `GHSA-mj96-mh85-r574`):** Leaks session tokens, `ConnectCache`, account credentials, or TOTP codes into **public** GitHub Actions logs. | Never run `set -x` or `cat ~/Steam/logs/*`; capture output to `0600` temp file; redact sensitive patterns in an audited Python wrapper; emit only allowlisted status fields; clean temp files in `trap ... EXIT`. |
| **Passing `STEAM_PASSWORD` / TOTP via CLI args or unmasked env echoes** | **HIGH (ASVS V6/V7):** Process listing (`ps`) or shell error trace exposes plaintext password/TOTP. | Register `::add-mask::` for dynamic TOTP; write `+runscript` with `0600` permissions in `$RUNNER_TEMP`; never pass secrets into `workshop.vdf` or workflow outputs. |
| **Triggering Phase B workflow on `pull_request` / `pull_request_target` or using unpinned Actions/Docker images** | **CRITICAL (ASVS V10/V14):** Fork PR or compromised upstream tag steals Steam secrets from CI. | Allow ONLY `schedule` and `workflow_dispatch`; gate publish jobs behind protected GitHub Environment (`steam-workshop-prod`, `master` branch policy); pin 100% of Actions by 40-char commit SHA and Docker images by `sha256:` digest. |
| **Allowing `baseline refresh --raw-cache-dir` inside the Git checkout** | **MEDIUM-HIGH (IP / Clean-Room Boundary):** Accidentally stages copyrighted SCS `.sii`/`.sui` files into a public GitHub repo. | Reject any `raw_cache_dir` resolving inside `find_repo_root()` (not just `repo/data/`); run `verify_baseline_bundle()` (rejecting `.sii`/`.sui`) and `audit taint` before committing. |
| **Injecting raw `CHANGELOG_*.md` or upstream feed text into `workshop.vdf` `"changenote"` without VDF escaping** | **MEDIUM (ASVS V5 Injection):** Malformed quotes/braces in feed alert strings break VDF syntax or inject arbitrary VDF keys (e.g., `"visibility" "2"`!). | Strictly escape `\` and `"`, strip control chars/newlines (or normalize safely), enforce max length, and validate the rendered VDF structure with a parser round-trip test before invoking SteamCMD. |

---

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| **Publishing unchanged builds or partial-retry duplicates** | Subscribers get phantom weekly downloads, Mod Manager flags "updated", and Convoy friends get forced into version mismatch kicks. | Keep the canonical SHA-256 diff gate (`state/published.json`) strictly per-edition; skip SteamCMD whenever `changed == false`, and update ledger per-edition on partial failure. |
| **Inconsistent Coach (`bus`) speed limits across borders (or urban motorway > car limit)** | Players driving ETS2 Coaches / AI buses hit sudden unrealistic speed drops or police fines (e.g., Finnish bus urban motorway `100` vs car `80`, or DE Tempo-100 inconsistency). | Apply one documented touring-coach policy across all 36 Vanilla+DLC + European ProMods countries; enforce cross-class sanity invariants (`bus <= car` where car > 0) in unit tests. |
| **Uninformative `baseline diff` output on ETS2 `1.63+` patch day** | Maintainer sees a 400-line JSON diff without knowing whether a new country, new `gas_*` board prefix, or new `leftside_traffic` flag needs code changes. | Format `baseline diff` into concise, categorized human + `--json` sections (Countries added/removed/changed, Speed-limit classes/lanes changed, Fuel boards added/unmapped, Locales/TZ keys changed, DLC archive anomalies, Action items). |
| **Silent Phase B pause without actionable maintainer alert** | Auto-publish pauses on an upstream feed anomaly and goes unnoticed for weeks. | Whenever the anomaly gate pauses auto-publish, automatically create/update the persistent fallback Release PR **and** open/update a labeled GitHub Issue (`publish-paused`) summarizing the exact blocking anomalies and manual override steps. |

---

## "Looks Done But Isn't" Checklist

- [ ] **Phase B Verification Spike (`PUB-V2-02`):** Often stops after 1 successful upload — verify **>=2–3 consecutive daily runs** on fresh `ubuntu-latest` runners (proving zero token rot), **ETS2 `1.62+` `game.log.txt`** showing zero `[unit]`/`[mods]` errors on the subscribed item, **Steam Community page** confirming `title`/`description`/`preview`/`visibility`/`tags` were NOT overwritten, and **SCS Workshop Uploader (`421800`) re-adoption** after deleting `mod_items_data.sii`.
- [ ] **Phase B Production Auto-Publish (`PUB-V2-01`):** Often misses partial-failure handling — verify unit/workflow tests simulating **Summer=OK, Winter=FAIL** confirm `state/published.json` advances *only* Summer and opens fallback PR for Winter, and simulating a **benign Tier 3 stale warning** does NOT falsely block auto-publish while a **Core EU feed outage / `error` alert / validator warning** DOES pause auto-publish.
- [ ] **Phase B Log Sanitization (`PUB-V2-01`):** Often leaves `set -x` or raw stderr dumps — verify unit tests pass synthetic `STEAM_PASSWORD`, `STEAM_SHARED_SECRET`, TOTP code, and `ConnectCache` hex strings through the SteamCMD wrapper and assert **zero leaked bytes** in stdout, stderr, and Step Summary.
- [ ] **Coach (`bus`) Speed Limits (`COACH-V2`):** Often forgets `max_limit`, `urban_limit`, ProMods European territories, or `speed_audit_allowlist.json` — verify `fi.json` urban motorway inversion is fixed, `GB`/`GG`/`IM`/`JE` remain in `mph` (<=70 mph), `BG`/`RO`/`TR` preserve `slow_road` + `uncommon` flags, `validate/invariants.py` + `tests/test_registry_contracts.py` pass, `ets2-realism audit taint` returns `0` violations, and `ets2-realism audit osm-speeds` has `0` unexpected unacknowledged `bus` drifts across all audited European countries.
- [ ] **Baseline Drift Detector & Refresh (`PATCH-V2`):** Often refreshes JSONs but breaks wheel packaging or future DLC invariants — verify `baseline diff` detects synthetic added country / new `gas_*` board / changed `mass_limit_per_axle_count[]` / changed `regions[]` / new `speed_limits.sii` class / `dlc_*.scs` country; verify `baseline refresh` blocks `--raw-cache-dir` inside `repo_root`, passes `verify_baseline_bundle()` byte-for-byte, removes the `expected_leftside = slug == "uk"` Ireland time bomb in `validate/invariants.py`, and keeps `pytest tests/test_wheel_packaging.py` green.

---

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| **Steam Guard rate-limit lockout (`RateLimitExceeded`)** | LOW | Stop all workflow re-runs immediately; wait 60 minutes for Valve's cooldown to clear; use the fallback Release PR artifact for manual upload via SCS Workshop Uploader if urgent; fix TOTP timing before re-enabling schedule. |
| **Partial publish ledger skew (Summer published, Winter failed)** | LOW | Verify live Workshop timestamps/changelogs on Steam Community; inspect `state/published.json` — keep Summer's new hash and revert Winter's entry to last-published hash; re-run `workflow_dispatch` (SHA-256 diff gate will cleanly no-op Summer and upload only Winter). |
| **Accidentally overwritten Workshop title/description/visibility** | LOW | Restore title, BBCode description, preview image, and visibility (`Public`) in Steam Community web UI (content files remain intact); fix VDF generator to omit metadata keys and add regression test before next run. |
| **Broken/anomalous fuel prices auto-published live** | MEDIUM | Immediately revert the offending `state/prices.lock.json` commit on `master` (or pin corrected prices in `prices.lock.json`) and run `workflow_dispatch` to publish a corrective `.2` patch version to Workshop; tighten `publish gate` anomaly rules. |
| **Accidental secret exposure in public GitHub Actions log** | HIGH | Immediately revoke/rotate `STEAM_PASSWORD` and re-enroll Steam Guard Mobile Authenticator (`STEAM_SHARED_SECRET`) on the publisher account; delete the affected GitHub Actions workflow run logs via GitHub API; audit and patch the log-redaction wrapper. |
| **Raw SCS `.sii`/`.sui` file committed to Git during baseline refresh** | MEDIUM | Remove file from HEAD and rewrite/purge from Git history before pushing (or `git filter-repo` + force-push if already pushed to a feature branch); ensure `--raw-cache-dir` repo-root guard is enforced. |

---

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| **P1:** `config.vdf` token rot & 30s TOTP timing / parallel collision | **Phase: `PUB-V2-02` (Hidden-Item Spike)** → **`PUB-V2-01`** | >=2–3 consecutive daily `ubuntu-latest` runs authenticating cleanly via post-bootstrap inline TOTP with zero retries. |
| **P2:** Workshop root layout (`versions.sii` + `universal/`) & `421800` re-adoption | **Phase: `PUB-V2-02` (Hidden-Item Spike)** | ETS2 `1.62+` `game.log.txt` clean mount + `SCS Workshop Uploader` re-adoption test after deleting `mod_items_data.sii`. |
| **P3:** VDF metadata overwrite (`title`/`description`/`previewfile`/`visibility`) & `publishedfileid=0` | **Phase: `PUB-V2-02` (Spike)** → **`PUB-V2-01`** | Unit tests asserting strict 4-key VDF + VDF escaping + live inspection of hidden Steam Community page post-update. |
| **P4:** Partial publish ledger skew & staging cross-contamination | **Phase: `PUB-V2-01` (Phase B Production Publish)** | Isolated per-edition jobs + unit tests for `Summer=OK / Winter=FAIL` partial ledger update & clean artifact staging. |
| **P5:** Secret leakage in SteamCMD logs (`GHSA-mj96-mh85-r574`) & workflow hardening (ASVS L2) | **Phase: `PUB-V2-02` (Spike)** → **`PUB-V2-01`** | Redaction unit tests on synthetic secrets/tokens; workflow lint tests verifying SHA pins, no `pull_request*` triggers, Environment scoping, and zero inline heredocs. |
| **P6:** Anomaly-gated auto-publish false pauses vs silent bad pushes | **Phase: `PUB-V2-01` (Phase B Production Publish)** | Unit tests for `publish gate` covering Core `error` alerts / validator warnings (pause + fallback PR) vs non-Core Tier 3 / extended-FX warnings (pass). |
| **P7:** Tempo-100 vs standard bus policy & seasonal winter coach rules (`fi.json` bug) | **Phase: `COACH-V2` (Coach Speed Limits Audit)** | Documented `COACH-POLICY`, primary statutory citations in `sources[]`, and cross-class `bus <= car` / `winter <= summer` unit tests. |
| **P8:** `limit`/`max_limit`/`uncommon` invariants, UK `mph`, & allowlist sync | **Phase: `COACH-V2` (Coach Speed Limits Audit)** | Full offline `pytest` (`test_registry_contracts.py`, `test_validate_invariants.py`), `mph` range guards, and `audit osm-speeds` verification with updated `speed_audit_allowlist.json`. |
| **P9:** `CC BY-SA` / `ODbL` OSM license taint during Coach audit | **Phase: `COACH-V2` (Coach Speed Limits Audit)** | `ets2-realism audit taint` = 0 violations + AST DAG isolation tests passing. |
| **P10:** Clean-room IP leakage (`raw_cache_dir`) & non-deterministic baseline JSONs | **Phase: `PATCH-V2` (Baseline Diff & Refresh CLI)** | Unit tests rejecting `raw_cache_dir` anywhere under `repo_root` + `verify_baseline_bundle()` byte-for-byte determinism check. |
| **P11:** Hardcoded `1.62` / `36`-country / `uk`-only leftside assumptions & wheel bundle sync | **Phase: `PATCH-V2` (Baseline Diff & Refresh CLI)** | Remove `slug == "uk"` hardcode in `validate/invariants.py`; synthetic `1.63` + Ireland DLC tests; `pytest tests/test_wheel_packaging.py` green. |
| **P12:** HashFS v2 stripped-root & `dlc_*.scs` discovery misses | **Phase: `PATCH-V2` (Baseline Diff & Refresh CLI)** | Synthetic stripped-root HashFS v2 + `dlc_ireland.scs` unit tests verifying `baseline diff` flags DLC-hosted countries/boards loudly. |

---

## Sources

- **Codebase Forensics (Verified 2026-12-13 — Confidence: HIGH):**
  - `.github/workflows/phase-a-release.yml`, `src/ets2_realism/publish/{release.py,ledger.py,workflow_summary.py}`, `src/ets2_realism/package/{builder.py,synthesize.py}`, `src/ets2_realism/validate/{workshop.py,_contents.py,invariants.py}`, `src/ets2_realism/baseline/{extractor.py,models.py}`, `src/ets2_realism/cli/baseline_cmd.py`, `src/ets2_realism/audit/{osm_speeds.py,models.py,taint.py}`, `src/ets2_realism/registry/models.py`, `src/ets2_realism/paths.py`, `pyproject.toml`, `data/laws/countries/{de,fi,gb}.json`, `data/laws/speed_audit_allowlist.json`, `data/baselines/ets2_1.62_def/speed_limits.json`, `tests/{test_registry_contracts.py,test_wheel_packaging.py}`.
- **SCS Software Official Documentation (Confidence: HIGH):**
  - Local mirror `.agents/skills/scs-modding-wiki/docs/tools/scs_workshop_uploader/` (`workshop_mod_structure.md`, `versions.sii.md`, `difference_between_workshop_mod_and_the_standard_mod.md`, `validation_errors_and_solutions_for_them.md`, `faq.md`).
- **SteamCMD / Steamworks Workshop CI/CD & Security Advisories (Confidence: HIGH):**
  - Valve Steamworks `workshop_build_item` VDF update specification (omitted keys preserve remote Steam Community metadata).
  - `game-ci/steam-deploy#56` & `duty_guvnor@743bf12` (`config.vdf` / `ConnectCache` token rot & IP-change `Invalid Login Auth Code` vs post-bootstrap inline TOTP).
  - `GHSA-mj96-mh85-r574` (`buildalon/setup-steamcmd` `config.vdf`/`localconfig.vdf` log leakage, CVSS 8.7) and `m00nl1ght-dev/steam-workshop-deploy` `steam_deploy.sh` (`rsync` without `--delete`, `chmod 777 config.vdf`, raw log dump).
- **European Statutory Coach Speed Regulations (Confidence: HIGH — verify per-country primary statutes during `COACH-V2` execution):**
  - EU Going Abroad (`transport.ec.europa.eu/transport-themes/road-safety/going-abroad_en`), UK Highway Code (`gov.uk/speed-limits` — `<=12m` 70 mph vs `>12m` 60 mph & EU/UK 100 km/h limiter), DE StVO §18 (Tempo-100), AT StVO, FR Code de la route, PL Prawo o ruchu drogowym (certified 100), FI Tieliikennelaki 729/2018, EE Liiklusseadus, LT KET 131.

---
*Pitfalls research for: ETS2 Country Realism v2.0 (Phase B SteamCMD Auto-Publish, Coach Speed Limits, Game-Patch Baseline Refresh)*
*Researched: 2026-12-13*
