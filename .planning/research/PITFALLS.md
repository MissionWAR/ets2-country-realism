# Pitfalls Research: ETS2 Country Realism v2.1

**Domain:** ETS2 1.62+ Clean-Room Mod Compiler, Local SteamCMD Workshop Automation, Steam Web API Verification, Global Statutory Traffic-Law Auditing, and Python 3.14 CI/Coverage Tooling
**Researched:** 2026-12-26
**Confidence:** HIGH (grounded directly in live codebase inspection, empirical script probes against `data/laws/countries/`, `uv.lock`, `coverage 7.17.3`, `publish/vdf.py`, AST DAG tests, and official Steam Web API / `coverage.py` documentation)

---

## Critical Pitfalls

### Pitfall 1: AST DAG Isolation Wall Breaches in `publish/` (`merge/` and `httpx` Are Forbidden)

**What goes wrong:**
Implementing 4-edition Local ProMods Auto-Sync inside `src/ets2_realism/publish/local_sync.py` by importing `build_promods_edition` from `ets2_realism.merge.promods_builder`, OR implementing the post-upload Steam Web API smoke probe inside `src/ets2_realism/publish/` using `httpx`, immediately breaks `test_phase5_ast_dag_isolation_walls` in `tests/test_cli_scaffold.py` and violates the documented layered DAG in `docs/ARCHITECTURE.md`.

**Why it happens:**
`tests/test_cli_scaffold.py` (`wall_specs["publish"]`) explicitly enforces:
- Forbidden third-party roots in `publish/`: `httpx`, `openpyxl`.
- Forbidden internal subpackages in `publish/`: `fetch`, `merge`, `audit`, `cli`.
Developers adding ProMods compilation or HTTP probing to `publish/` naturally reach for `merge.promods_builder` and `httpx` without checking the compile-time AST gate first.

**How to avoid:**
1. **For Local ProMods Sync:** Keep `publish/local_sync.py` decoupled from `merge/` by accepting an injectable `ProModsBuilder` protocol/callback (wired at the top-of-DAG `src/ets2_realism/cli/publish_cmd.py`, which is legally permitted to import both `merge` and `publish`). This preserves `publish/` as an offline orchestration layer with zero `merge/` dependency and makes `local_sync.py` trivially mockable in offline tests.
2. **For Steam Web API Smoke Probe (`PUB-V2X-01`):** Implement `src/ets2_realism/publish/smoke_probe.py` strictly with Python **stdlib `urllib.request` + `ssl.create_default_context()`** (plus an injectable transport callable for offline unit tests). This keeps `publish/` 100% `httpx`-free, adds zero PyPI dependencies (`uv.lock` untouched), and preserves every existing AST wall.

**Warning signs:**
- `test_phase5_ast_dag_isolation_walls` fails with `AST DAG isolation violation in publish/: ... import httpx` or `from ets2_realism.merge...`.
- Pressure to weaken `wall_specs["publish"]` in `tests/test_cli_scaffold.py`.

**Phase to address:**
Phase 15 (Local ProMods Auto-Sync) and Phase 16 (Post-Upload Steam Web API Smoke Probe).

---

### Pitfall 2: `prepare_steamcmd_upload()` Hardcodes `profile="core"`, Rejecting All ProMods Payloads

**What goes wrong:**
Passing a freshly built ProMods Companion Workshop directory (`promods-summer` / `promods-winter`, containing ~60+ countries and `local_module.{pm_fuel,pm_me_fuel,pm_tgs_fuel}.sii`) into `prepare_steamcmd_upload()` (`src/ets2_realism/publish/vdf.py:454-458`) unconditionally fails Offline SCS Validation with `ETS2R-INV-COUNTRY-COUNT` ("Expected exact 36 Vanilla+DLC countries").

**Why it happens:**
`src/ets2_realism/publish/vdf.py:454` currently hardcodes `profile="core"` when calling `validate_workshop_package(resolved_contentfolder, baseline_dir=resolved_baseline_dir, profile="core")`. While `validate_workshop_package()` already supports `profile="promods"` (verified in `src/ets2_realism/validate/_contents.py:595`), `vdf.py` and `publish steamcmd-prep` never exposed a `profile` parameter.

**How to avoid:**
- Add `profile: PackageProfile = "core"` to `prepare_steamcmd_upload()` (defaulting to `"core"` for backwards compatibility) and forward `profile="promods"` for ProMods editions.
- Expose `--profile {core,promods}` (default `core`) on `ets2-realism publish steamcmd-prep` if users or scripts invoke staging directly for ProMods, and add an offline regression test staging a synthetic ProMods Workshop tree with `profile="promods"` plus a negative test proving `profile="core"` still rejects ProMods payloads.

**Warning signs:**
- ProMods dry-run or staging fails with `Staged Workshop contentfolder failed Offline SCS Validation ... ETS2R-INV-COUNTRY-COUNT`.

**Phase to address:**
Phase 15 (Local ProMods Auto-Sync).

---

### Pitfall 3: Public Repo Contamination & ProMods Ledger Schema Corruption (`state/published.json` vs `state/promods_published.local.json`)

**What goes wrong:**
1. Writing ProMods state, changelogs, or build outputs inside tracked repository paths risks committing proprietary-derived ProMods metadata or local Workshop IDs via `--git-commit` / `--git-push` or manual `git add -A`.
2. Adding `"promods_summer"` / `"promods_winter"` keys into `state/published.json` breaks public CI (`phase-a-release.yml`), because `PublishedLedger` (`src/ets2_realism/publish/ledger.py:56`) enforces `ConfigDict(strict=True, extra="forbid")` with `schema_version: Literal[1]` and `editions: dict[Season, PublishedEditionState]` (`Season = Literal["summer", "winter"]`).

**Why it happens:**
`.gitignore` currently ignores `scripts/local_workshop_sync.local.json`, `dist/`, `out/`, `build/`, `raw/`, and `vendor/`, **but does NOT ignore `state/promods_published.local.json` or any local ProMods changelog files**. Additionally, a developer extending `local_sync.py` might inadvertently append `state/promods_published.local.json` to `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` (`publish/local_sync.py:62`) or stage ProMods builds outside `%TEMP%`.

**How to avoid:**
- Add `state/promods_published.local.json` (and `*.local.json` under `state/`, plus any local ProMods receipt/changelog scratch paths) to `.gitignore` in the very first task of the Local ProMods Sync phase.
- Keep `state/published.json` **strictly Vanilla Core `schema_version: 1`**. Persist ProMods sync state exclusively in gitignored `state/promods_published.local.json` (recording `packs_discovered`, `payload_sha256`, `snapshot_sha256`, `package_version`, `anchor_date`, `baseline_game_version`, `country_count`, `file_count`).
- Keep `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` strictly locked to the 4 public Core files (`state/published.json`, `state/prices.lock.json`, `CHANGELOG_SUMMER.md`, `CHANGELOG_WINTER.md`) and add a unit test proving `--git-commit` NEVER stages `state/promods_published.local.json` even when passed in `updated_paths`.
- Always compile ephemeral ProMods builds inside `ephemeral_root` under `%TEMP%` (never inside tracked repo folders; `merge/promods_builder.py:assert_out_dir_not_tracked()` already enforces this).

**Warning signs:**
- `git status` shows untracked `state/promods_published.local.json` or `CHANGELOG_PROMODS_*.md`.
- `load_published_ledger(Path("state/published.json"))` raises Pydantic `ValidationError` on unknown edition keys.

**Phase to address:**
Phase 15 (Local ProMods Auto-Sync).

---

### Pitfall 4: Silent Degraded ProMods Builds, `package_version` Anchor Freeze & Item-ID Cross-Overwrite

**What goes wrong:**
1. **Silent partial-pack overwrite:** If ProMods local sync runs with `require_all_packs=False` and one ProMods archive (`ME`, `MA`, or `TGS`) was renamed/missing during a ProMods update, `build_promods_edition()` silently compiles an EU-only package and SteamCMD overwrites the live ProMods Companion Workshop item (`3846827813` / `3846828948`), stripping Middle East, Maghreb, and Great Steppe realism for all subscribers.
2. **Stuck `package_version` or spurious Friday re-uploads:** `build_promods_edition()` (`src/ets2_realism/merge/promods_builder.py:217-222`) defaults `package_version` to `default_package_version(date.fromisoformat(snapshot.anchor_date), game_version)`, which evaluates to `1.62-2026.29` (July 15) or `1.62-2026.03` (Jan 15) instead of the weekly ISO build date (`1.62-2026.52`). Without Core's two-pass canonical-hash -> `resolve_next_package_version()` -> restamp flow, ProMods `package_version` stays frozen forever OR drifts if timestamps leak in.
3. **Workshop item-ID cross-overwrite:** Pasting the same numeric ID into two slots (e.g., Core Summer ID into ProMods Summer, or swapping `3846827813` and `3846828948`) overwrites the wrong Workshop item; adding forbidden VDF keys (`title`, `description`, `previewfile`, `visibility`) wipes Workshop store-page copy/artwork.

**Why it happens:**
`build_promods_edition()` was originally designed for manual single-user CLI runs (`require_all_packs=False`, anchor-date versioning), whereas unattended Friday Workshop sync requires strict multi-pack completeness, weekly ISO-week versioning, and 4-way ID isolation.

**How to avoid:**
- Default ProMods Workshop local-sync to **`require_all_packs=True`** (requiring EU def+assets, TGS defmap+assets, ME defmap+assets, MA defmap — verified in `promods_discovery.py:293-304`) with an explicit opt-in escape hatch (`--allow-partial-promods`) only for intentional partial builds. Fail fast BEFORE any SteamCMD call if required archives are missing or unreadable.
- Use the exact same two-pass canonical SHA-256 flow as `publish/release.py`: build with previous (or initial ISO-week) `package_version`, compute `compute_workshop_canonical_sha256(workshop_dir)` (which normalizes `universal/manifest.sii` `package_version` to `"__CANONICAL__"`), compare against `state/promods_published.local.json`, call `resolve_next_package_version(..., build_date)`, and restamp `package_version` only when changed (asserting post-restamp canonical SHA-256 parity). Note: `render_promods_description_txt()` is already verified timestamp-free.
- Enforce **pairwise distinctness** across all configured non-None Workshop item IDs (`summer`, `winter`, `promods_summer`, `promods_winter`) in both `publish/local_sync.py` and `scripts/local_workshop_sync.ps1` before staging or uploading.
- Reuse strict 4-key `WorkshopUpdateVdfSpec` (`appid`, `publishedfileid`, `contentfolder`, `changenote`) exclusively — zero `title`/`description`/`previewfile`/`visibility` keys.

**Warning signs:**
- `ProModsBuildReport.packs_discovered` drops from 7–8 packs to 2 (`promods_eu_assets`, `promods_eu_def`).
- `manifest.sii` shows `1.62-2026.29` / `1.62-2026.03` on every release, or ProMods re-uploads on Fridays when neither snapshots nor ProMods archives changed.

**Phase to address:**
Phase 15 (Local ProMods Auto-Sync).

---

### Pitfall 5: `phase-a-release-bundle` Snapshot Resolution & `SHA256SUMS.txt` Verification Gap

**What goes wrong:**
While `.github/workflows/phase-a-release.yml:226-240` **already uploads `dist/snapshots/`** (`realism-snapshot-summer.json`, `realism-snapshot-winter.json`, `SHA256SUMS.txt`) inside `phase-a-release-bundle` (and `publish/release.py:349-363` always emits them even on no-op weeks), `publish/local_sync.py:_resolve_bundle_paths()` currently ignores `dist/snapshots/` completely. Furthermore, existing Core tests in `tests/test_publish_local_sync.py:_stage_fake_bundle()` write placeholder 22-byte `{"edition": "summer"}\n` snapshot stubs without `SHA256SUMS.txt`.

**Why it happens:**
v2.0 `local_sync.py` only consumed `dist/workshop/{summer,winter}` for Core editions and never needed the v1 global snapshots. Adding ProMods sync naively by assuming `dist/snapshots/realism-snapshot-{edition}.json` is always valid (or failing to verify `SHA256SUMS.txt`) risks either breaking all existing Core-only `test_publish_local_sync.py` fixtures or feeding tampered/corrupt snapshots into `build_promods_edition()`.

**How to avoid:**
- Extend `_resolve_bundle_paths()` to optionally resolve `snapshots/realism-snapshot-{summer,winter}.json` and `snapshots/SHA256SUMS.txt` (enforcing `_assert_safe_bundle_path()` symlink/junction containment checks).
- Only require and verify (`verify_snapshot_file(..., checksums_path=..., expected_edition=edition)`) those snapshots when ProMods editions are actually targeted — keeping Core-only sync and all existing `test_publish_local_sync.py` fixtures 100% green without breaking contracts.
- Support explicit `--snapshots-dir` (or downloading from rolling `snapshots-latest` GitHub Release when syncing ProMods standalone without a Phase A Core bundle), always enforcing `SHA256SUMS.txt` verification when present.

**Warning signs:**
- Existing `tests/test_publish_local_sync.py` tests fail on `verify_snapshot_file()` when Core-only sync runs.
- ProMods local sync crashes with `FileNotFoundError` on legacy/root-layout bundles or skips `SHA256SUMS.txt` integrity checks.

**Phase to address:**
Phase 15 (Local ProMods Auto-Sync).

---

### Pitfall 6: Steam Web API Smoke Probe False Negatives (CDN Lag, Private `result: 9`, Clock Skew)

**What goes wrong:**
1. **CDN propagation lag:** Querying `ISteamRemoteStorage/GetPublishedFileDetails/v1/` immediately after `workshop_build_item` prints `Success.` frequently returns the **old** `time_updated` for **5–60+ seconds** (occasionally 2–3 minutes) due to Steam edge caching.
2. **Clock skew:** Comparing Valve's `time_updated` against local `time.time()` fails whenever the local Windows workstation clock runs ahead of Valve's servers or Valve stamps `time_updated` at upload-start.
3. **Private/hidden sandbox items (`result: 9`):** `GetPublishedFileDetails` is an unauthenticated public POST endpoint. For hidden (`visibility: 2`) items (like `workshop-spike.yml`!) or private items, Steam returns **HTTP 200 OK** with inner JSON `result: 9` and **omits `time_updated` entirely**.
4. **Spurious probes & strict-receipt schema breakage:** Probing during `--dry-run`, `skipped_unchanged`, or failed SteamCMD uploads causes false errors; adding untyped or non-default fields to `SteamCmdPublishReceipt` (`ConfigDict(extra="forbid")`) breaks v2.0 receipt deserialization.

**Why it happens:**
Developers treat `GetPublishedFileDetails` like a strongly consistent local REST API returning HTTP 404 on missing/private items and reflecting writes synchronously.

**How to avoid:**
- **Pre/post delta comparison (never local wall clock):** Fetch `pre_time_updated` best-effort *before* `run_steamcmd_publish()` for targeted editions that will actually upload; after `receipt.ok == True`, poll with bounded exponential backoff (e.g., 4–5 attempts across ~45–60s total budget with injectable `sleeper` for fast offline unit tests) checking strictly **`post_time_updated > pre_time_updated`**. If pre-probe failed or first-time upload had no baseline, record status `"baseline_unavailable"` and verify `post_time_updated > 0` rather than comparing against local `time.time()`.
- **Classify `result != 1` / `result == 9` explicitly:** Treat HTTP 200 + `publishedfiledetails[0].result == 9` (or missing `time_updated`) as structured status `"inaccessible_or_private"` (warning in default mode; document clearly that `--strict-smoke-probe` targets public Workshop items only).
- **Skip cleanly when no upload occurred:** Never invoke the probe on `--dry-run`, `skipped_unchanged`, `skipped_not_targeted`, or `receipt.ok == False`.
- **Backwards-compatible receipt schema:** Add `smoke_probe: WorkshopSmokeProbeResult | None = None` with `default=None` keeping `schema_version: Literal[1] = 1`.
- **Warn-by-default + opt-in `--strict-smoke-probe`:** Network timeouts, HTTP 429/5xx, or CDN cache lag exceeding retry budget emit a structured warning in receipt/summary without rolling back a verified SteamCMD upload (so `state/published.json` still advances and avoids duplicate uploads), unless `--strict-smoke-probe` is explicitly set.

**Warning signs:**
- Smoke probe fails intermittently right after a genuinely successful Workshop upload (visible live on Steam Store 15 seconds later).
- `workshop-spike.yml` hidden sandbox tests fail with `KeyError: 'time_updated'` on HTTP 200 responses.
- Smoke probe fails on Windows machines whose clock is +30s fast vs NTP.

**Phase to address:**
Phase 16 (Post-Upload Steam Web API Smoke Probe — `PUB-V2X-01`).

---

### Pitfall 7: Global Coach Audit Scope Off-by-One (`170` Remaining, Not `169`), 20 Existing ProMods `motorway.urban_limit` Bugs & 74 `bus == truck` Placeholders

**What goes wrong:**
1. **Off-by-one scope bug:** `data/laws/countries/` has `225` territories, and Phase 12 audited `AUDITED_EUROPEAN_ISO2S` = **`55`** unique countries (`36` Vanilla+DLC + `19` non-vanilla ProMods EU; Kosovo `XK` overlaps!). Therefore **`225 - 55 = 170`** territories remain, NOT `169`. Pinning or partitioning only `169` leaves `224/225` audited (likely dropping one of the `3` ProMods EU fuel territories not in Phase 12: `AM`, `AZ`, or `GL`!).
2. **20 active ProMods non-EU countries have the Phase 12 `motorway.urban_limit` trap:** Empirical repo inspection shows **all 20** non-EU countries with `motorway.limit > local_road.limit` and `motorway.urban_limit < motorway.limit` are active ProMods EU/ME/MA/TGS territories (`AM, AZ, CN, DZ, EG, IL, IQ, JO, KG, KZ, LB, LY, MA, MN, PS, SA, SY, TJ, TM, TN`), where `motorway.urban_limit` is set to `50` or `60` km/h — triggering false urban speed-camera fines on 100–140 km/h city-zone motorways!
3. **74 copy-paste `bus == truck` placeholders & imperial unit pitfalls:** Empirical scan shows `74` of the `170` remaining territories have `bus` identically copied from `truck`, `15` use `speed_unit: "mph"` (`AG, BM, BS, DM, FK, GD, KN, KY, LC, LR, PR, TC, US, VC, VG` — where `test_coach_speed_limits.py:217` rejects any `mph > 75` and `BM` currently encodes `22 mph` despite Bermuda signing in `35 km/h`!), and `53` are no-motorway territories where `motorway.urban_limit` must stay aligned with `local_road.urban_limit` (never inflated).
4. **License taint (`ETS2R-INV-LICENSE-TAINT`):** Copying Wikipedia "Speed limits by country" tables (`CC BY-SA 4.0`) or OSM `westnordost` rules (`ODbL` / `CC BY-SA`), or even mentioning `"OpenStreetMap"`, `"ODbL"`, `"CC BY-SA"`, or `"IEA"` in a `speed_audit_allowlist.json` `statutory_rationale`, violates `ETS2R-INV-LICENSE-TAINT` and fails `ets2-realism audit taint` in CI.

**Why it happens:**
Auditing 170 territories in one giant unstructured batch encourages rubber-stamping existing `bus == truck` placeholders, overlooking `motorway.urban_limit` parity across `car`/`truck`/`bus`, or reaching for secondary encyclopedia tables instead of primary national traffic acts.

**How to avoid:**
- Use `ALL_225_ISO2S - AUDITED_EUROPEAN_ISO2S` programmatically (`assert len(remaining) == 170` and `assert len(AUDITED_EUROPEAN_ISO2S | remaining) == 225`) so zero territories can slip through.
- Partition the 170 territories cleanly into **5 regional/pack-aligned batches**, each deeply verified against primary national road codes / transport ministry statutes / UNECE records and pinned in `tests/test_coach_speed_limits.py`:
  1. **ProMods Non-EU Active Packs (`23`):** `AM, AZ, GL` (PM EU fuel) + `EG, IL, IQ, JO, LB, PS, SA, SY` (PM ME) + `DZ, EH, LY, MA, TN` (PM MA) + `CN, KG, KZ, MN, TJ, TM, UZ` (PM TGS) — fixes all 20 ProMods `motorway.urban_limit` traps first!
  2. **Rest of Asia & Middle East (`~38`):** `JP, KR, TW, TH, MY, ID, VN, PH, SG, IN, PK, IR, AE, QA, KW, BH, OM, YE`, etc.
  3. **Americas & Caribbean (`~47`, incl. `13` `mph` territories):** `US, CA, MX, BR, AR, CL, CO, PE, PR`, Caribbean mph islands.
  4. **Sub-Saharan Africa & Indian Ocean (`~46`, incl. `LR` `mph`):** `ZA, NG, KE, ET, GH, TZ, SN, CI, CM, AO, MZ, MU`, etc.
  5. **Oceania, Pacific & South Atlantic (`~16`, incl. `FK` `mph`):** `AU, NZ, PG, FJ, WS, TO, VU`, `FK`, etc.
- **Do NOT flip `speed_unit` (`mph` <-> `kmh`) casually:** `merge/policy.py` enforces an `imperial_units` parity guard (`skipped_imperial_mismatch`); changing `speed_unit` affects `snapshot_country.imperial_units` and map-mod compatibility. Keep `mph` integer values `<= 75` (matching `test_coach_speed_limits.py`).
- **Keep no-motorway territories clean:** For countries with no motorway network, cap `motorway.limit` at the rural highway limit and keep `motorway.urban_limit == local_road.urban_limit`.
- **Clean-room allowlist hygiene:** Run `ets2-realism audit osm-speeds` after auditing to populate `data/laws/speed_audit_allowlist.json` (currently `0` non-EU entries!) with primary-statute-only rationales, followed by `uv run --offline ets2-realism audit taint` to prove `0` taint violations.

**Warning signs:**
- Plans or tests assert `169` instead of `170` remaining territories.
- More than ~30% of audited countries remain untouched `bus == truck` without statutory verification.
- Monthly `osm-speed-audit.yml` reports dozens of unacknowledged non-EU `bus` drifts after v2.1 lands.
- `ets2-realism audit taint` flags any word matching `FORBIDDEN_LICENSE_TAINT_PATTERNS` in `data/laws/`.

**Phase to address:**
Phase 17 (Full 225/225 Global Coach Speed-Limit Audit — split into 4–5 regional plans).

---

### Pitfall 8: Python 3.14 `sysmon` Branch Coverage Trap (85% Floor Drop, Python 3.12 `CoverageWarning` / Slowdown, and Hardcoded `1.1.0` / `branch = false` Tests)

**What goes wrong:**
1. **Branch coverage % drop below 85% CI floor:** Current Python 3.12 **line** coverage is `91.56%` (`6.56%` headroom over `85%`). Enabling `--cov-branch` adds every `if/else`, loop exit, and defensive error branch to the coverage denominator — typically dropping combined coverage by **4–8 percentage points**, risking an immediate `--cov-fail-under=85` CI failure on defensive-branch-heavy modules (`paths.py`, `validate/`, `publish/`, `vfs/`).
2. **Python 3.12 `sysmon` + `branch = true` warning & 5–10× slowdown (empirically reproduced!):** Running `coverage 7.17.3` on Python 3.12 with `core = "sysmon"` and `--cov-branch` emits:
   `CoverageWarning: Can't use core=sysmon: sys.monitoring can't measure branches in this version, using default core (no-sysmon)`
   and silently falls back to `ctrace`, causing heavy tests (`session_core_editions`) to crawl 5–10× slower.
3. **Six hardcoded test/doc/workflow assertions break simultaneously on `2.1.0` + `branch = true` + Python 3.14:**
   - `src/ets2_realism/__init__.py:10` (`__version__ = "1.1.0"` fallback)
   - `tests/test_paths_discovery.py:45,75,76` (`assert ets2_realism.__version__ == "1.1.0"`, `assert importlib.metadata.version(...) == "1.1.0"`)
   - `tests/test_wheel_packaging.py:24` (`EXPECTED_VERSION: Final[str] = "1.1.0"`)
   - `tests/test_cli_scaffold.py:389` (`assert cov_run["branch"] is False`)
   - `tests/test_docs_sync.py:303-308,396` (enforces `docs/CLI_REFERENCE.md` matches live `__version__` AND enforces `"branch = false"` in `CONTRIBUTING.md` + `docs/ARCHITECTURE.md`)
   - `.github/workflows/ci.yml:57` (`uv venv "$TMP_SMOKE_DIR/venv" --python 3.12` hardcoded inside the wheel smoke test!)
   - `README.md:68-69`, `docs/USER_GUIDE.md:73-74`, `docs/ARCHITECTURE.md:7,112,194`, `CONTRIBUTING.md:45` (hardcoded `1.1.0` wheel names and `branch = false`).
4. **Editable install metadata drift:** Bumping `pyproject.toml` to `2.1.0` without running `uv sync --locked` (or `uv pip install --no-deps --offline -e .`) leaves `.venv` `dist-info` metadata reporting `"1.1.0"`, breaking `test_package_version()`.
5. **Accidentally bumping `target-version` / `pythonVersion` to `3.14`:** Changing `[project] requires-python`, `[tool.ruff] target-version = "py312"`, or `[tool.basedpyright] pythonVersion = "3.12"` breaks `tests/test_cli_scaffold.py:351,374,377` and allows 3.14-only syntax that breaks Python 3.12 compatibility!

**Why it happens:**
Tooling upgrades touch `pyproject.toml`, workflows, tests, and docs across 10+ files simultaneously, and developers underestimate how much branch coverage lowers percentage scores compared to line-only coverage.

**How to avoid:**
- **Verify `uv.lock` wheel readiness (already confirmed):** All 32 locked packages in `uv.lock` already include Linux + Windows `cp314` or `py3-none` wheels (`coverage==7.17.3` has 34 `cp314` wheels, `pillow==13.0.0` has 21 `cp314` wheels, `pydantic-core==2.50.4` has 31 `cp314` wheels). No `uv.lock` dependency upgrades are strictly required for Python 3.14!
- **Measure Python 3.14 branch coverage BEFORE enforcing the gate:** Run the full offline suite on Python 3.14 with `COVERAGE_CORE=sysmon` + `--cov-branch --cov-report=term-missing:skip-covered`, measure exact combined %, and add targeted branch-closing tests to the lowest-branch modules so combined coverage sits comfortably at **`>= 87%`** (`+2%` buffer above `85%`). Benchmark wall-clock time on `ubuntu-latest` (keeping `COVERAGE_CORE=ctrace` in mind only if `sysmon` hits an upstream branch-perf edge case).
- **Keep Python 3.12 compatibility CI job un-instrumented:** Run `uv run pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` (no `--cov`) on the Python 3.12 compatibility job so it finishes in <30s with zero `no-sysmon` warnings. Update primary Python 3.14 `ci.yml` wheel smoke step to `uv venv "$TMP_SMOKE_DIR/venv" --python 3.14`.
- **Keep `requires-python = ">=3.12"`, `ruff target-version = "py312"`, and `basedpyright pythonVersion = "3.12"` unchanged** so strict type-checking and linting continue guaranteeing 3.12 compatibility even when running on Python 3.14!
- **Update all `1.1.0` and `branch = false` references atomically** (and refactor `tests/test_paths_discovery.py` + `tests/test_wheel_packaging.py` to read `[project].version` dynamically from `pyproject.toml` via `tomllib`, matching `test_cli_scaffold.py:_pyproject_version()`, so future version bumps never break tests!). Always run `uv sync --locked` after editing `pyproject.toml`.

**Warning signs:**
- `CoverageWarning: Can't use core=sysmon ... (no-sysmon)` appears in CI or local pytest output.
- Combined branch+line coverage drops to `84.x%` and fails `--cov-fail-under=85`.
- `test_package_version` fails with `AssertionError: '1.1.0' == '2.1.0'` (stale editable `dist-info`).

**Phase to address:**
Phase 18 (Python 3.14 `sysmon` Branch Coverage, v2.0 Advisory Fixes & `2.1.0` Release Polish).

---

### Pitfall 9: Subtle Regressions in the 3 v2.0 Advisory Fixes (`_io.py`, `vdf.py`, `phase-a-release.yml`)

**What goes wrong:**
1. **`publish/vdf.py:39` `_MD_ITALIC_ASTERISK_RE` glob corruption (empirically reproduced!):** Currently `format_plain_text_changenote("Updated *.sui and def/country/*.sii files.")` strips BOTH asterisks, producing `"Updated .sui and def/country/.sii files."` because backticks are stripped BEFORE `_MD_ITALIC_ASTERISK_RE` runs and `(?<=\S)` matches `/` before the second `*`. A hasty regex tweak can either break genuine `*italic*` emphasis or still eat `*` across two globs like `*.scs` and `dir/*.zip`.
2. **`publish/_io.py:18-20` `is_dir_junction` cleanup:** Removing `getattr(path, "is_junction", None)` in favor of direct `path.is_junction()` works on Python 3.12+ (Windows & POSIX), **but** `src/ets2_realism/validate/workshop.py:78-80` has an independent copy `_is_dir_junction()` — do NOT try to import `publish._io` from `validate/workshop.py` (violates AST DAG wall: `validate/` cannot import `publish/`!).
3. **`phase-a-release.yml:331,484` `curl` retry flags:** Adding retry flags must match `workshop-spike.yml:133` (`curl -fsSL --retry 3 --retry-delay 5 --max-time 60 -o ...`) without altering the URL or breaking `tests/test_publish_workflow.py` assertions, AND must be applied to **both** `publish-workshop-summer` (line 331) and `publish-workshop-winter` (line 484).

**Why it happens:**
"Minor advisory cleanups" look trivial, so developers skip edge-case unit tests or refactor shared helpers across AST DAG boundaries.

**How to avoid:**
- For `vdf.py`: Protect inline code spans or tighten `_MD_ITALIC_ASTERISK_RE` so closing `*` cannot be preceded by `/` or `\` (`(?<=[^\s/\\*])`) AND opening `*` cannot be followed by `.` (`(?![\s.])`), plus add explicit regression tests covering `"Updated \`def/country/*.sui\` and \`def/sign/board/*.sii\`."`, `"Updated *.sui and def/country/*.sii files."`, `"Match *.scs and dir/*.zip."`, and `"Keep *real italic* text."`.
- For `_io.py` & `validate/workshop.py`: Simplify `path.is_junction()` independently in each module (or move `is_dir_junction` only if keeping it in stdlib leaf `paths.py`, though 1-line `path.is_junction()` doesn't even need a wrapper) and run `basedpyright` to verify strict type checks pass on both Windows and Linux stubs.
- For `phase-a-release.yml`: Update both `curl` lines identically to match `workshop-spike.yml:133` and add an assertion in `tests/test_publish_workflow.py` verifying `--retry 3 --retry-delay 5 --max-time 60` appears in both Summer and Winter jobs.

**Warning signs:**
- Changenotes containing file globs (`*.sui`, `*.sii`, `*.scs`) silently lose their `*` characters.
- `basedpyright` complains on `path.is_junction()` or `test_phase5_ast_dag_isolation_walls` fails on `validate/ -> publish/`.

**Phase to address:**
Phase 18 (Python 3.14 `sysmon` Branch Coverage & v2.1.0 Polish).

---

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Loosening `wall_specs["publish"]` to allow `merge` or `httpx` | Saves ~30 lines of callback/stdlib wiring | Erodes architectural separation between offline publish primitives, VFS/merge, and HTTP clients | **Never** — inject ProMods builder from `cli/publish_cmd.py` and use stdlib `urllib.request` in `smoke_probe.py` |
| Storing ProMods sync state inside public `state/published.json` | Single ledger file to read | Breaks `schema_version: 1` contract, pollutes public repo with local ProMods hashes, breaks `phase-a-release.yml` | **Never** — keep `state/promods_published.local.json` strictly separate and gitignored |
| Rubber-stamping the 74 `bus == truck` non-EU country files | Cuts global Coach audit effort in half | Leaves inaccurate coach speeds across major map-combo countries (`JP`, `AU`, `CN`, `BR`, `IL`, `MA`, `SA`, `ZA`) and fails user trust | **Never** — audit all 170 remaining territories in regional batches against primary statutes |
| Lowering CI `--cov-fail-under` from `85` to `80` when enabling `--cov-branch` | Avoids writing branch-closing tests | Permanently degrades regression safety net on defensive error paths | **Never** — close branch gaps to achieve `>= 87%` combined coverage |
| Putting `# pragma: no branch` broadly across modules | Quick green CI on Python 3.14 | Hides genuinely untested security/validation branches | Only on provably unreachable defensive assertions (e.g., `assert ... is not None` after invariant) |
| Hardcoding `"2.1.0"` in `tests/test_paths_discovery.py` and `tests/test_wheel_packaging.py` | Fast search-and-replace | Breaks again on every future version bump (`2.2.0`, `3.0.0`) | **Never** — read `[project].version` from `pyproject.toml` via `tomllib` |

---

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| **Steam Web API (`ISteamRemoteStorage/GetPublishedFileDetails/v1/`)** | Using `GET` or expecting HTTP 404 on private/missing items, or comparing `time_updated` to local `time.time()` | Use `POST` with `application/x-www-form-urlencoded` (`itemcount=1&publishedfileids[0]=<id>`), parse inner JSON `publishedfiledetails[0]["result"]` (`1` = OK, `9` = private/not found on HTTP 200!), and compare `post_time_updated > pre_time_updated` with bounded backoff polling (5–60s) |
| **SteamCMD `workshop_build_item` (4 Editions)** | Running Core and ProMods uploads concurrently against the same local SteamCMD install, or reusing one VDF/staging dir | Run all 4 editions **strictly sequentially** (shared SteamCMD `appcache`/`config` lock on Windows), with distinct ephemeral staging dirs and VDF files per edition (`summer`, `winter`, `promods-summer`, `promods-winter`), and `working_dir=steamcmd_exe.parent` |
| **GitHub Actions `phase-a-release-bundle` + `gh run download`** | Assuming bundle has only Core `dist/workshop/` or failing to verify `dist/snapshots/SHA256SUMS.txt` | Resolve `dist/snapshots/realism-snapshot-{summer,winter}.json` + `SHA256SUMS.txt` inside `_resolve_bundle_paths()`, enforce symlink/junction containment, and call `verify_snapshot_file()` before invoking ProMods builder |
| **ProMods Multi-Archive Discovery (`EU + ME + MA + TGS`)** | Using `require_all_packs=False` during automated Workshop sync | Enforce `require_all_packs=True` by default for Workshop ProMods sync so a missing/renamed ME/MA/TGS archive aborts cleanly instead of publishing a degraded EU-only Workshop overwrite |
| **Python 3.14 + `coverage.py` 7.17 `sysmon` + Python 3.12 Compat CI** | Running `--cov-branch` with `COVERAGE_CORE=sysmon` on the Python 3.12 compat job | Run `--cov-branch` + `COVERAGE_CORE=sysmon` **exclusively on Python 3.14**; run Python 3.12 compat job un-instrumented (no `--cov`) so it stays fast and warning-free |
| **`westnordost/osm-legal-default-speeds` Monthly Audit** | Forgetting to update `data/laws/speed_audit_allowlist.json` after auditing 170 non-EU countries | Run `ets2-realism audit osm-speeds` after the global Coach audit and add clean-room primary-statute allowlist entries for every legitimate M3 Class III coach policy delta |

---

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| **Running `--cov-branch` on Python 3.12 (`ctrace` fallback)** | Test suite slows from ~15–20s to >2–3 minutes; `session_core_editions` stalls >45s on 460 sign boards | Run coverage **only** on Python 3.14 (`sysmon`); keep Python 3.12 compat CI job un-instrumented | Immediately on every Python 3.12 `--cov-branch` run |
| **Building ProMods twice unconditionally when unchanged** | Local Friday sync wastes 15–30s re-scanning and writing ProMods ZIP/Workshop trees on unchanged weeks | Wait: canonical SHA-256 requires compiling Workshop tree once to detect ProMods archive changes too — keep build fast by compiling in `%TEMP%` and only restamping/staging/uploading when `canonical_sha256` differs from `state/promods_published.local.json` | Every no-op Friday sync if restamping/uploading isn't gated |
| **Unbounded polling on Steam Web API CDN lag** | Local Task Scheduler or CI publish job hangs for 5+ minutes waiting for a stubborn CDN node | Cap smoke probe to 4–5 bounded attempts (`<= 60s` total budget, `10s` per-request socket timeout) and warn-by-default | Whenever Valve CDN lags >60s or Steam Web API has a brief outage |
| **`sysmon` branch coverage overhead in tight loops on Python 3.14** | Python 3.14 CI coverage job takes noticeably longer than Python 3.12 line coverage | Benchmark `ubuntu-latest` Python 3.14 `sysmon` + `--cov-branch` runtime early in Phase 18 (target `< 90s`, well below 15-min timeout) | Large SII lexing / 460 sign-board loops if upstream `sysmon` branch arc overhead spikes |

---

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| **Accidental `--git-commit` / `--git-push` of ProMods state or local IDs** | Leaks maintainer's local paths, ProMods archive names, or non-public ProMods state into public GitHub repo | Add `state/promods_published.local.json` to `.gitignore`; keep `LOCAL_SYNC_ALLOWLISTED_GIT_FILES` frozen to the 4 public Core files; unit-test rejection |
| **SSRF / Redirect Following in Steam Web API Smoke Probe** | Malicious redirect or crafted endpoint URL could hit internal cloud metadata (`169.254.169.254`) or non-Steam hosts | Hardcode `https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/`, validate `scheme == "https"` and `host == "api.steampowered.com"`, disable HTTP 3xx redirects via custom `HTTPRedirectHandler`, enforce TLS `ssl.create_default_context()`, and bound response reads to `<= 256 KiB` via `read_stream_bounded()` |
| **Leaking Steam credentials or raw HTTP responses in smoke-probe receipts** | Public GitHub Actions artifacts (`workshop-receipt-*.json`) or PR/issue summaries could leak unexpected upstream data | Send zero auth headers/API keys to `GetPublishedFileDetails`; persist ONLY allowlisted typed fields (`status`, `pre_time_updated`, `post_time_updated`, `attempts`, `http_status`, `steam_result`, bounded sanitized `error_summary`) |
| **Storing Steam secrets in `scripts/local_workshop_sync.local.json`** | Maintainer workstation compromise or accidental copy leaks Steam password / TOTP secret | Preserve existing `$forbiddenKeys` rejection in `scripts/local_workshop_sync.ps1` (allowing only non-secret `promods_summer_item_id`, `promods_winter_item_id`, `mod_dir`, etc.) and keep `cached_login` passwordless |
| **License Contamination (`CC BY-SA` / `ODbL`) in Global 170-Country Coach Audit** | Legal taint of `CC BY 4.0` `data/laws/` registry and CI failure on `ETS2R-INV-LICENSE-TAINT` | Never copy Wikipedia tables or OSM dumps; cite only primary statutes/ministries; run `ets2-realism audit taint` on every batch |

---

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| **Breaking existing Core-only `publish local-sync` CLI / `local_workshop_sync.ps1` invocations** | Maintainer's existing Windows Task Scheduler job breaks if ProMods item IDs or ProMods archives suddenly become mandatory | Keep ProMods sync cleanly opt-in (enabled when `--include-promods` / `--target-edition` includes ProMods OR when ProMods item IDs are configured), preserving 100% backwards compatibility for 2-edition Core-only runs |
| **Failing the entire 4-edition sync when ProMods archives are temporarily absent** | Core Summer & Winter fail to publish on Friday just because a ProMods pack wasn't updated yet for a new ETS2 patch | Support clear per-edition targeting (`--target-edition` / `--editions` supporting `core`, `promods`, `all`, or individual editions) and isolate ProMods upload failures from Core ledger finalization (so confirmed Core uploads still finalize `state/published.json`!) |
| **False-alarm hard failures from transient Steam CDN lag** | Maintainer gets noisy Friday failure alerts even though SteamCMD succeeded and Workshop updated 20 seconds later | Make Steam Web API smoke probe **warn-by-default** (recording clear status in receipt & summary) and reserve hard-fail exit code for explicit `--strict-smoke-probe` |
| **Inconsistent `motorway.urban_limit` in ProMods ME/MA/TGS** | Players driving on urban motorways in Israel, Jordan, Egypt, Morocco, Saudi Arabia, Kazakhstan, or China get instant 50–60 km/h speed-camera fines in a 100–140 km/h zone | Fix all 20 ProMods non-EU `motorway.urban_limit` entries across `car`, `truck`, and `bus` during Batch 1 of the global Coach audit |

---

## "Looks Done But Isn't" Checklist

- [ ] **Local ProMods Sync (`.gitignore` & Git safety):** Often forgets `.gitignore` entry for `state/promods_published.local.json` — verify `git check-ignore -v state/promods_published.local.json` exits `0` and `--git-commit` never stages it.
- [ ] **Local ProMods Sync (Validator profile):** Often forgets `prepare_steamcmd_upload(..., profile="promods")` — verify an end-to-end offline test builds, stages, validates, and generates 4-key VDFs for BOTH Core (`profile="core"`) and ProMods (`profile="promods"`).
- [ ] **Local ProMods Sync (Idempotency):** Often forgets weekly ISO-week `package_version` restamping for ProMods — verify running ProMods sync twice on unchanged inputs produces identical canonical SHA-256 and `skipped_unchanged` on run #2.
- [ ] **Steam Web API Smoke Probe:** Often only tests happy-path HTTP 200 + `result: 1` — verify offline tests cover `result: 9` (private sandbox item), CDN lag succeeding on retry #3, lag timing out into warn-by-default vs `--strict-smoke-probe` exit `1`, HTTP 429/5xx, 3xx redirect rejection, `pre_time_updated` clock-skew immunity, and `--dry-run` / `skipped_unchanged` non-invocation.
- [ ] **Global Coach Audit (Count & Parity):** Often stops at `169` instead of `170` remaining territories — verify `len(ALL_225_PINNED_BUS_SUMMER) == 225`, `0` remaining unverified `motorway.urban_limit` inversions on motorway countries, `0` `ets2-realism audit taint` violations, and clean `data/laws/speed_audit_allowlist.json` coverage.
- [ ] **Python 3.14 & `2.1.0` Bump:** Often updates `pyproject.toml` but misses `src/ets2_realism/__init__.py`, `tests/test_paths_discovery.py`, `tests/test_wheel_packaging.py`, `tests/test_cli_scaffold.py`, `tests/test_docs_sync.py`, `ci.yml` `--python 3.14` smoke venv, or `.venv` `dist-info` refresh — verify `git grep "1\.1\.0"` returns **zero** stale matches across `src/`, `tests/`, `docs/`, `README.md`, and `pyproject.toml`.
- [ ] **v2.0 Advisory Fixes:** Often fixes `curl` retry in only Summer job or misses glob-italic edge cases — verify BOTH `publish-workshop-summer` and `publish-workshop-winter` in `phase-a-release.yml` carry `--retry 3 --retry-delay 5 --max-time 60`, and `format_plain_text_changenote("Updated *.sui and def/country/*.sii files.")` preserves both `*`.

---

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| **Accidental upload of partial/EU-only ProMods build or wrong item ID** | MEDIUM | Re-install missing ProMods archives (`EU + ME + MA + TGS`), run `ets2-realism publish local-sync --force` with verified distinct item IDs (`3846827813` / `3846828948`) to immediately push the intact package over the bad revision; Steam Workshop preserves previous revisions in maintainer UI if needed. |
| **Accidental commit of `state/promods_published.local.json` before push** | LOW | `git rm --cached state/promods_published.local.json`, add to `.gitignore`, amend local commit before pushing. (If already pushed, purge path and verify zero proprietary ProMods assets were included.) |
| **Steam Web API smoke probe false failure after real upload** | LOW | Re-run read-only probe against the PublishedFileID (`time_updated` confirms live update); because warn-by-default still finalized the ledger, zero duplicate upload occurred. |
| **Combined Python 3.14 branch coverage drops below 85% in CI** | LOW | Inspect `--cov-report=term-missing:skip-covered` top partial-branch offenders, add focused unit tests for uncovered error/edge branches until combined coverage is `>= 87%`. |
| **Monthly `osm-speed-audit.yml` flags newly audited non-EU Coach limits** | LOW | Review flagged ISO-2 codes against primary statutes; if our M3 Class III policy is statutorily right, add clean-room rationale to `data/laws/speed_audit_allowlist.json` and run `ets2-realism audit taint`. |

---

## Pitfall-to-Phase Mapping

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| AST DAG `publish/ -> merge/` wall breach | Phase 15 (Local ProMods Auto-Sync) | `uv run pytest tests/test_cli_scaffold.py -k test_phase5_ast_dag_isolation_walls` passes with zero wall weakenings |
| `prepare_steamcmd_upload()` hardcoded `profile="core"` | Phase 15 (Local ProMods Auto-Sync) | Offline test stages synthetic ProMods tree with `profile="promods"` (`validation_ok=True`) and confirms `profile="core"` rejects it |
| Repo contamination & `state/published.json` schema clash | Phase 15 (Local ProMods Auto-Sync) | `git check-ignore state/promods_published.local.json` passes; unit test verifies `--git-commit` never stages ProMods ledger |
| Partial-pack ProMods upload, `package_version` freeze, ID cross-overwrite | Phase 15 (Local ProMods Auto-Sync) | Unit tests verify `require_all_packs=True` abort, pairwise distinct 4-ID guard, and canonical SHA-256 idempotency on run #2 |
| `phase-a-release-bundle` snapshot resolution & `SHA256SUMS.txt` check | Phase 15 (Local ProMods Auto-Sync) | Unit test verifies `verify_snapshot_file()` runs on bundle snapshots for ProMods while Core-only tests stay green |
| AST DAG `publish/ -> httpx` breach & SSRF/redirect risks | Phase 16 (Steam Web API Smoke Probe) | Stdlib `urllib.request` implementation passes AST DAG test, rejects 3xx redirects & non-`api.steampowered.com` hosts, bounds reads to `256 KiB` |
| Steam Web API CDN lag, `result: 9` private items, clock skew, receipt schema | Phase 16 (Steam Web API Smoke Probe) | Offline unit tests cover retry backoff, `post > pre` delta, `result: 9` handling, warn-by-default vs `--strict-smoke-probe`, and v1 receipt backwards compatibility |
| `170` vs `169` scope off-by-one, 20 ProMods `motorway.urban_limit` bugs, 74 `bus == truck` placeholders, license taint | Phase 17 (Full 225/225 Global Coach Audit) | `tests/test_coach_speed_limits.py` pins all `225/225` countries across 5 regional batches; `ets2-realism audit taint` reports `0` violations; `audit osm-speeds` verified against updated `speed_audit_allowlist.json` |
| Python 3.14 `--cov-branch` < 85% floor, 3.12 `no-sysmon` slowdown, hardcoded `1.1.0` / `branch = false` tests, 3 v2.0 advisory items | Phase 18 (Python 3.14 Branch Coverage & v2.1.0 Polish) | Python 3.14 CI passes `--cov-branch --cov-fail-under=85` (`>= 87%` actual) under `sysmon`; Python 3.12 compat CI passes un-instrumented; `git grep "1\.1\.0"` clean; glob-italic, `is_junction()`, and `curl` retry tests pass |

---

## Sources

- **Codebase direct inspection (HIGH confidence):**
  - `.github/workflows/phase-a-release.yml` (bundle artifact contents lines 226–240; `curl` lines 331, 484)
  - `.github/workflows/ci.yml` & `.github/workflows/workshop-spike.yml` (`curl --retry 3 --retry-delay 5 --max-time 60` line 133; `--python 3.12` venv line 57)
  - `src/ets2_realism/publish/{local_sync,vdf,ledger,steamcmd,_io,release}.py` (hardcoded `profile="core"` in `vdf.py:454`; `_MD_ITALIC_ASTERISK_RE` glob bug reproduced empirically; `LOCAL_SYNC_ALLOWLISTED_GIT_FILES`)
  - `src/ets2_realism/merge/{promods_builder,promods_discovery,promods_fuel}.py` (`require_all_packs`, `anchor_date` versioning, 23 active non-EU ProMods territories)
  - `src/ets2_realism/validate/{workshop,_contents,invariants}.py` & `src/ets2_realism/audit/taint.py`
  - `tests/{test_cli_scaffold,test_coach_speed_limits,test_docs_sync,test_paths_discovery,test_wheel_packaging,test_publish_workflow}.py` (AST DAG walls, `55` audited EU vs `170` remaining territories, hardcoded `1.1.0` and `branch = false` assertions)
  - `uv.lock` (32 locked packages audited: `coverage==7.17.3`, `pillow==13.0.0`, `pydantic-core==2.50.4` all have Linux + Windows `cp314` wheels)
  - Empirical `coverage 7.17.3` Python 3.12.13 `--cov-branch` + `COVERAGE_CORE=sysmon` warning reproduction (`warning-no-sysmon`)
- **External documentation (HIGH/MEDIUM confidence):**
  - Steamworks Web API documentation (`ISteamRemoteStorage/GetPublishedFileDetails/v1/` visibility, `EResult` codes, CDN caching behavior)
  - `coverage.py` 7.9+ / 7.17 documentation on Python 3.14 PEP 669 `sysmon` branch coverage and `ctrace` fallback caveats

---
*Pitfalls research for: ETS2 Country Realism v2.1*
*Researched: 2026-12-26*
