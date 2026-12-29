# Phase 17: 4-Edition Local ProMods Workshop Auto-Sync - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-27
**Phase:** 17-4-edition-local-promods-workshop-auto-sync
**Areas discussed:** Sync scope CLI flags, steamcmd-prep profile & summary schema; Core-vs-ProMods failure isolation, gate coupling & git sync; Snapshot resolution, SHA256SUMS strictness & ProMods changenote synthesis; Windows launcher (local_workshop_sync.ps1) flags, JSON config & env precedence

---

## Area 1: Sync scope CLI flags, `steamcmd-prep` profile & summary schema

### Q1.1 — CLI scope selection on `ets2-realism publish local-sync`

| Option | Description | Selected |
|--------|-------------|----------|
| Both `--sync-scope` AND `--include-promods` / `--promods-only` aliases | Default `core`, reject contradictory combinations post-parse | ✓ |
| Only `--sync-scope {core,promods,all}` | Single canonical flag with no boolean aliases | |
| Only `--include-promods` and `--promods-only` | Boolean flags only, no `--sync-scope` choice flag | |

**User's choice:** Both `--sync-scope {core,promods,all}` AND `--include-promods` / `--promods-only` aliases, defaulting to `core` and rejecting conflicting combos post-parse.

### Q1.2 — Ambient `STEAM_PROMODS_*_ITEM_ID` env vars without an explicit scope flag

| Option | Description | Selected |
|--------|-------------|----------|
| Strictly opt-in via explicit scope flag | Ambient env vars alone never trigger ProMods builds on a Core-only run | ✓ |
| Auto-enable when CLI item IDs passed | Ignore ambient env vars unless opted in | |
| Auto-enable on either CLI flags or env vars | Any ProMods ID enables `scope=all` | |

**User's choice:** Strictly opt-in via explicit `--sync-scope` / `--include-promods` / `--promods-only`.

### Q1.3 — `publish steamcmd-prep` `--profile` flag & `PreparedSteamCmdUpload`

| Option | Description | Selected |
|--------|-------------|----------|
| Expose `--profile {core,promods}` + add `profile` field to `PreparedSteamCmdUpload` | Default `core`, useful for manual ProMods staging | ✓ |
| Keep `profile` Python-internal only | Do not expose `--profile` on CLI | |
| Expose `--profile` on CLI but omit from JSON DTO | Keep `PreparedSteamCmdUpload` fields unchanged | |

**User's choice:** Expose `--profile {core,promods}` (default `core`) on `publish steamcmd-prep` AND add `profile: PackageProfile = "core"` to `PreparedSteamCmdUpload`.

### Q1.4 — `LocalSyncSummary` & `--receipts-dir` representation for ProMods

| Option | Description | Selected |
|--------|-------------|----------|
| Core-only `editions` + rich `promods_editions` & `promods_finalization` | Include `packs_discovered`, `countries_patched`, `snapshot_sha256`, `pm_fuel_modules_emitted`; write `promods-{edition}-receipt.json`; render `ProMods Editions:` section only when ProMods is in scope | ✓ |
| Reuse plain `LocalSyncEditionOutcome` for `promods_editions` | No ProMods pack/country counts in summary | |
| Agent discretion | Keep Core-only fields backward-compatible | |

**User's choice:** Keep `editions` Core-only; add `sync_scope`, rich `promods_editions`, and `promods_finalization`; write `promods-{edition}-receipt.json` in `--receipts-dir` and render `ProMods Editions:` only when ProMods is in scope.

---

## Area 2: Core-vs-ProMods failure isolation, gate coupling & git sync

### Q2.1 — `--git-commit` / `--git-push` when Core succeeds (`core_ok=True`) and ProMods fails

| Option | Description | Selected |
|--------|-------------|----------|
| Finalize Core ledger + `--git-commit` + `--git-push` strictly on `core_ok` | Public Git tracks Core only; overall `ok=False`, `exit_code=1` on ProMods failure | ✓ |
| Commit on `core_ok`, withhold `--git-push` unless all 4 succeed | Exit `1` | |
| Skip both `--git-commit` and `--git-push` on ProMods failure | Finalize local Core ledger only | |

**User's choice:** Finalize Core `state/published.json` + `--git-commit` + `--git-push` strictly on `core_ok`, while returning `ok=False` / `exit_code=1` when any ProMods edition fails.

### Q2.2 — ProMods execution if Core SteamCMD upload fails after anomaly gate passes

| Option | Description | Selected |
|--------|-------------|----------|
| Continue into ProMods sync independently | True bidirectional isolation; anomaly gate still blocks all 4 before any upload | ✓ |
| Abort ProMods sync if any Core upload fails | Skip ProMods | |
| Abort ProMods only if BOTH Core editions fail | Proceed if at least one Core succeeded/skipped | |

**User's choice:** Continue into ProMods sync independently.

### Q2.3 — Standalone `--promods-only` mode (`bundle_dir`, `gate_report`, `--git-commit`)

| Option | Description | Selected |
|--------|-------------|----------|
| Optional `bundle_dir`/`gate_report` (`None` in standalone ProMods-only) + silent git no-op | Core `editions` marked `skipped_not_targeted`; Core ledger/prices.lock/git untouched | ✓ |
| Optional `bundle_dir`/`gate_report` + reject `--git-commit`/`--git-push` as CLI error | Exit `1` on git flags | |
| Always download Phase A bundle even in `--promods-only` | Keeps `bundle_dir`/`gate_report` non-null | |

**User's choice:** Make `bundle_dir` and `gate_report` optional (`None` in standalone ProMods-only) and treat `--git-commit` / `--git-push` as a clean no-op.

### Q2.4 — Pre-flight / per-edition ProMods error capture & selective local ledger updates

| Option | Description | Selected |
|--------|-------------|----------|
| Structured `status="failed"` outcomes for both pre-flight and per-edition errors + selective per-edition ledger update | Preserves Core summary/finalization on `--sync-scope all`; advances Summer even if Winter fails | ✓ |
| Selective ledger update, but raise immediately on pre-flight errors | Skips JSON summary on pre-flight errors | |
| All-or-nothing local ProMods ledger update | Only write if all targeted ProMods editions succeed | |

**User's choice:** Record both pre-flight and per-edition ProMods failures as structured `status="failed"` outcomes and selectively advance `state/promods_published.local.json` per confirmed edition.

---

## Area 3: Snapshot resolution, `SHA256SUMS.txt` strictness & ProMods changenote synthesis

### Q3.1 — `SHA256SUMS.txt` verification strictness across all 3 snapshot tiers

| Option | Description | Selected |
|--------|-------------|----------|
| Fail-closed across all 3 tiers | Require `SHA256SUMS.txt` and `verify_snapshot_file()` for `--snapshots-dir`, bundle `dist/snapshots/`, and `snapshots-latest` | ✓ |
| Fail-closed for bundle & `snapshots-latest`, optional for `--snapshots-dir` | Verify if present locally | |
| Fail-closed with `--allow-unverified-snapshots` escape hatch | Explicit opt-in bypass | |

**User's choice:** Fail-closed across all 3 tiers.

### Q3.2 — Fallback boundary for `gh release download snapshots-latest`

| Option | Description | Selected |
|--------|-------------|----------|
| Strict Core-ProMods parity on `--sync-scope all`; `snapshots-latest` only for standalone `--promods-only` | Fail ProMods if bundle lacks `dist/snapshots/` and no `--snapshots-dir` given | ✓ |
| Fall back to `snapshots-latest` even on `--sync-scope all` | Whenever `dist/snapshots/` is missing | |
| Fall back whenever `--bundle-dir` is omitted | Fail fast only on explicit `--bundle-dir` | |

**User's choice:** Strict parity on `--sync-scope all`; reserve `gh release download snapshots-latest` strictly for standalone `--promods-only` without `--snapshots-dir` / `--bundle-dir`.

### Q3.3 — Synthesized ProMods Workshop changenote content

| Option | Description | Selected |
|--------|-------------|----------|
| Structured ProMods header + sanitized weekly Core changelog highlights | Edition, version, build_date, logical pack names, country counts, fuel modules, short snapshot SHA + bundle `CHANGELOG_{EDITION}.md` highlights (`<= 8,000` UTF-8 bytes) | ✓ |
| Compact ProMods-only metadata summary | Omit Core changelog bullets | |
| Agent discretion | Include packs, counts, weekly changes, `<= 8,000` bytes | |

**User's choice:** Structured ProMods header + sanitized weekly change summary from bundle `CHANGELOG_{EDITION}.md` when available.

### Q3.4 — `build_date` source & single-build ISO-week restamping

| Option | Description | Selected |
|--------|-------------|----------|
| `release_summary.build_date` when bundle present, UTC `clock()` in standalone `--promods-only` + single-build `SiiDocument` manifest restamp | Asserts canonical SHA-256 invariance & `profile="promods"` re-validation | ✓ |
| Same + expose `--build-date` CLI flag on `publish local-sync` | Manual CLI date override | |
| Always use local UTC `clock()` | Regardless of Phase A bundle date | |

**User's choice:** Use `release_summary.build_date` whenever a bundle is present and UTC `clock()` in standalone `--promods-only`, with single-build surgical `SiiDocument` manifest restamping.

---

## Area 4: Windows launcher (`scripts/local_workshop_sync.ps1`) flags, JSON config & env precedence

### Q4.1 — Scope & boolean toggle resolution across CLI and JSON

| Option | Description | Selected |
|--------|-------------|----------|
| `$PSBoundParameters` precedence (`CLI > env > JSON > default`) for scope & boolean toggles + pre-flight conflict rejection | Supports `-SyncScope`, `-IncludeProMods`, `-ProModsOnly`, `-AllowPartialPacks`, `-StrictSmokeProbe`, `-NoSmokeProbe` + matching JSON keys | ✓ |
| CLI switches only for booleans, string-only JSON | No boolean JSON keys | |
| Only `-SyncScope` without switch aliases in PowerShell | Matching JSON keys | |

**User's choice:** `$PSBoundParameters` precedence across scope & boolean switches + matching JSON keys + pre-flight conflict rejection.

### Q4.2 — Canonical env vars, JSON keys & `$forbiddenKeys` hardening

| Option | Description | Selected |
|--------|-------------|----------|
| `STEAM_PROMODS_SUMMER_ITEM_ID`, `STEAM_PROMODS_WINTER_ITEM_ID`, existing `ETS2_MOD_DIR` + matching JSON keys + block `steam_web_api_key`/`web_api_key` in `$forbiddenKeys` | Aligns with existing Core env vars and `paths.py` | ✓ |
| Same env vars/JSON keys, keep existing 6 `$forbiddenKeys` only | No web API key additions | |
| Use `ETS2R_PROMODS_MOD_DIR` instead of `ETS2_MOD_DIR` | Separate env var for ProMods | |

**User's choice:** `STEAM_PROMODS_SUMMER_ITEM_ID`, `STEAM_PROMODS_WINTER_ITEM_ID`, existing `ETS2_MOD_DIR`, matching JSON keys, and expanded `$forbiddenKeys` blocking `steam_web_api_key` / `web_api_key`.

### Q4.3 — Pairwise-distinct 4-ID validation placement

| Option | Description | Selected |
|--------|-------------|----------|
| Both `scripts/local_workshop_sync.ps1` (pre-flight) AND `publish/local_sync.py` across all non-empty configured IDs | Defense-in-depth fast fail + unconditional Python enforcement | ✓ |
| `publish/local_sync.py` only | No PowerShell ID duplicate check | |
| Both, but only actively targeted IDs | Ignore non-targeted slots | |

**User's choice:** Enforce pairwise-distinct IDs across all non-empty configured IDs in both `scripts/local_workshop_sync.ps1` and `publish/local_sync.py`.

### Q4.4 — `docs/WORKSHOP_PUBLISHING.md` & `docs/CLI_REFERENCE.md` documentation

| Option | Description | Selected |
|--------|-------------|----------|
| Complete 4-edition `local_workshop_sync.local.json` template (`3846827813`/`3846828948` + placeholder Core IDs), Friday Task Scheduler & mid-week `--promods-only` runbooks, local ledger recovery + `CLI_REFERENCE.md` sync | Keeps `tests/test_docs_sync.py` green | ✓ |
| Generic `<ID>` placeholders everywhere | Omit `3846827813`/`3846828948` from docs | |
| Agent discretion | Keep `tests/test_docs_sync.py` green | |

**User's choice:** Complete 4-edition template, Friday Task Scheduler & mid-week `--promods-only` runbooks, local ledger recovery instructions, and live-parser `docs/CLI_REFERENCE.md` sync.

---

## the agent's Discretion

- Exact internal helper names, `ProModsBuildOutput` DTO shape, and canonical logical pack display labels inside `publish/promods_sync.py`.
- Exact formatting of the `ProMods Editions:` / `ProMods Ledger:` lines in `render_local_sync_summary_text()` (omitted cleanly on `sync_scope="core"`).
- Plan decomposition and wave ordering during Phase 17 planning.

## Deferred Ideas

None — discussion stayed within Phase 17 scope.
