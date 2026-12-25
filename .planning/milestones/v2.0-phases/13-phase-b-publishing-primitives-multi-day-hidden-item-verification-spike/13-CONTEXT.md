# Phase 13: Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike - Context

**Gathered:** 2026-12-20
**Status:** Ready for planning
**Scope:** Requirements `PUB-01`, `PUB-02`, `PUB-03`, `PUB-04`, `PUB-05`

<domain>
## Phase Boundary

Phase 13 delivers zero-dependency Python SteamCMD publishing primitives, Core-vs-Extended anomaly gating, selective per-edition ledger finalization, and the opt-in isolated hidden-item verification workflow (`.github/workflows/workshop-spike.yml`) plus runbook documentation (`docs/WORKSHOP_PUBLISHING.md`), enabling both convenient local Friday publishing and an optional multi-day (`>= 2–3` consecutive days) cloud CI hidden-item verification spike before live Workshop IDs are ever touched in Phase 14. Specifically, it delivers:
- **Zero-Dependency SteamCMD Primitives (`PUB-01`):** `src/ets2_realism/publish/{vdf.py,totp.py,steamcmd.py}` with strict 4-key Steamworks update VDFs (`appid "227300"`, non-zero `publishedfileid`, Offline-SCS-Validated `contentfolder`, sanitized plain-text `changenote <= 8,000` UTF-8 bytes; strictly omitting `title`/`description`/`previewfile`/`visibility`), placed strictly outside `contentfolder`, dual-mode headless auth (post-bootstrap inline 30s 5-char Steam Guard TOTP primary + `config.vdf` fallback), and zero new PyPI dependencies (`uv.lock` untouched).
- **Sanitized SteamCMD Runner (`PUB-02`):** Native `steamcmd_linux.tar.gz` (plus local SteamCMD path support) executed via a `0600` `$RUNNER_TEMP` (or OS temp) `+runscript` file shredded/deleted in `finally:`, never dumping raw `~/Steam/logs/*` or credentials, scrubbing secrets/TOTP codes/tokens from stdout/stderr before emitting allowlisted diagnostics, and requiring BOTH `exit_code == 0` AND explicit `Success.` + `publishedfileid` confirmation.
- **Core-vs-Extended Anomaly Gate (`PUB-03`):** `src/ets2_realism/publish/gate.py` evaluating `dist/fetch_summary.json` (read as JSON — zero `fetch/` imports) and Offline SCS Validator reports to block publishing on Core 36 feed outages, Core `±25%` price-spike trips, Core FX error alerts, Core fallback `> 6` of `36` countries, or any validator error/warning (`00001`–`00010`, `WARN 00001`/`00002`), while allowing benign non-Core Tier 3 staleness and extended-FX warnings through.
- **Selective Per-Edition Ledger Finalizer (`PUB-04`):** Decouples artifact compilation from `state/published.json` recording via per-edition `SteamCmdPublishReceipt`s and `finalize-ledger` in `publish/ledger.py` + `cli/publish_cmd.py` (while keeping existing `publish release --write-state` intact for Phase A), enabling idempotent partial-publish recovery if one edition fails.
- **Opt-In Hidden-Item Verification Workflow & Runbook (`PUB-05`):** Isolated `.github/workflows/workshop-spike.yml` (`environment: workshop-sandbox`, native `steamcmd_linux.tar.gz`, 40-char SHA-pinned Actions, zero inline Python heredocs, zero `${{ }}` in `run:`, `workflow_dispatch` active + commented-out daily cron block) and `docs/WORKSHOP_PUBLISHING.md` covering easy local Friday uploads (SCS Workshop Uploader `421800` + optional local `steamcmd`), optional cloud spike setup, ETS2 `1.62+` `game.log.txt` verification, and safe `421800` re-adoption after backing up `mod_items_data.sii`.

Out of scope for Phase 13 (deferred to Phase 14 or explicitly excluded):
- Modifying `.github/workflows/phase-a-release.yml` for live Friday Phase B auto-publishing, fallback Release PR automation, or `workshop-publish-alert` issue creation (**Phase 14**, `PUB-06`, `PUB-07`).
- Deleting, overwriting, or modifying the maintainer's existing live Steam Workshop items (`https://steamcommunity.com/profiles/76561198446171414/myworkshopfiles/`).
- Creating a Steam account automatically or requiring GitHub Steam secrets to be populated during Phase 13 implementation/tests.
- Third-party SteamCMD GitHub Actions (`buildalon/setup-steamcmd`, `m00nl1ght-dev/steam-workshop-deploy`, etc.) or Dockerized SteamCMD images.
- Adding any new PyPI runtime or dev dependencies (`uv.lock` stays untouched), relaxing AST DAG isolation walls (`publish/` cannot import `fetch/`, `merge/`, `audit/`, `httpx`, or `openpyxl`), or bumping `RealismSnapshot` past `schema_version: 1`.

</domain>

<decisions>
## Implementation Decisions

### 1. Steam Account, Auth Mode & Local-First Optional CI Model (`PUB-01`, `PUB-02`, `PUB-05`)
- **D-01 — Dual-Mode Code (Local + Optional Cloud CI) with Zero Secrets Required:** Build all `PUB-01`..`PUB-05` primitives completely offline-tested so they work equally well **locally on the maintainer's PC** (zero cloud secrets, zero rotating Azure IPs, zero `$5+` second account required) AND in **optional GitHub Actions CI** (`workshop-spike.yml` / future Phase 14). Existing live Workshop items on the maintainer's main Steam account (`76561198446171414`) MUST NOT be deleted or modified during Phase 13.
- **D-02 — Dual-Mode Headless Auth (`totp` Primary + `config_vdf` Fallback):** Implement both authentication paths inside `src/ets2_realism/publish/{totp.py,steamcmd.py}`:
  - `totp` primary: stdlib HMAC-SHA1 5-char Steam Guard alphanumeric TOTP minted *after* `steamcmd +quit` self-update (waiting across `<5s` 30-second boundaries before login), intended for a dedicated unrestricted `$5+` Steam publisher account with `STEAM_SHARED_SECRET`.
  - `config_vdf` fallback: supports cached `config.vdf` (`ConnectCache`) via `STEAM_CONFIG_VDF` (base64-decoded into `0600` temp config path and scrubbed/removed in `finally:`) so the maintainer can optionally test cloud auth without disabling the official Steam Mobile App on their phone.
  - Zero blind retry loops on auth failures (`Invalid Login Auth Code`, `Access Denied`, `Rate Limit Exceeded`).
- **D-03 — Sanitized Runner & Explicit Success Proof:** `src/ets2_realism/publish/steamcmd.py` executes native `steamcmd_linux.tar.gz` (or explicit local SteamCMD executable) via a `0600` temp `+runscript` file inside `$RUNNER_TEMP` (falling back to OS tempdir locally) overwritten/deleted in `finally:`. Never enable `set -x`, never dump raw `~/Steam/logs/*`, emit `::add-mask::` for dynamic TOTP codes in Actions, scrub all secrets/tokens/account names/hex tokens `>=32` chars from stdout/stderr in Python before emitting allowlisted diagnostics, and mark a `SteamCmdPublishReceipt` `ok=True` iff BOTH `exit_code == 0` AND explicit `Success.` + exact `publishedfileid` confirmation appear in stdout.

### 2. Workshop Payload Layout & Changenote Formatting (`PUB-01`, `PUB-05`)
- **D-04 — Default `universal/` Dir Layout + Optional `--layout zip`:** `steamcmd-prep` defaults to staging the pre-validated `universal/` directory layout (`versions.sii` + `universal/`, matching existing `package/builder.py` and `SCS Workshop Uploader` `421800`), and supports `--layout zip` (`versions.sii` + `universal.zip`, packing the 579 files into 2 files total). Re-run Offline SCS Workshop Validator (`validate_workshop_package()`) against the staged `contentfolder` itself before emitting the `.vdf`. Place the generated `workshop.vdf` strictly **outside** `contentfolder` (never inside `contentfolder`).
- **D-05 — Strict 4-Key Update VDF Contract:** `src/ets2_realism/publish/vdf.py` emits strictly 4 keys under `"workshopitem"`: `"appid"` (`"227300"`), `"publishedfileid"` (validated non-zero positive integer, strictly rejecting `"0"`), `"contentfolder"` (absolute POSIX/OS path to staged Workshop root), and `"changenote"`. Strictly omit `"title"`, `"description"`, `"previewfile"`, and `"visibility"` so live Steam Community metadata, artwork, and visibility are preserved. Escape `\` and `"` safely and enforce zero raw control characters.
- **D-06 — Plain-Text Changenote Derived from `CHANGELOG_{EDITION}.md` (`<= 8,000` UTF-8 Bytes):** Convert `CHANGELOG_SUMMER.md` / `CHANGELOG_WINTER.md` into clean Steam-safe plain text (stripping Markdown heading `#`, backtick `` ` ``, bold/italic markers, and normalizing bullet prefixes while keeping meaningful release notes and version/hash info), truncating cleanly on a line boundary with an ellipsis suffix so the encoded UTF-8 payload never exceeds `8,000` bytes.

### 3. Anomaly Gate Policy, Exit Codes & Selective Ledger Contract (`PUB-03`, `PUB-04`)
- **D-07 — Core-vs-Extended Anomaly Gate (`publish/gate.py`):** Evaluate `dist/fetch_summary.json` (parsed as plain JSON — zero `fetch/` imports, preserving AST DAG walls), Offline SCS Validator reports, and `dist/release_summary.json` (optional/contextual):
  - **BLOCK (pause automated publishing):**
    - `fetch_summary.ok == False`,
    - EC Weekly Oil Bulletin **and** its fallback both failed (i.e. EU Core Tier 1 outage unrecovered; do *not* block if a primary feed hiccuped but fallback recovered),
    - Any `LockAlert` with `severity == "error"` affecting any Core 36 country or Core currency,
    - Any Core 36 `±25%` fuel price jump / out-of-bounds circuit-breaker trigger,
    - Core 36 countries falling back to `state/prices.lock.json` exceeding **`6` of `36`** (`> ~15%`),
    - Any Offline SCS Validator error **or** warning (`00001`–`00010`, `WARN 00001`/`00002`, or `ETS2R-INV-LICENSE-TAINT`).
  - **ALLOW (record as informational warnings only):** `stale_tier3_curated` on non-Core territories, `extended_fx_alerts` on non-Core currencies, and single non-Core Tier 2 portal fallbacks.
  - Note: Keep the Core country/currency sets sourced cleanly from bundled clean-room registries (`data/baselines/` / `data/mappings/` / `normalize/currencies.py`) so `publish/gate.py` stays strictly offline and DAG-clean.
- **D-08 — Gate POSIX Exit Code Convention:** `ets2-realism publish gate` uses `0` = allow, `2` = anomaly gate blocked/paused, `1` = runtime/parse/I/O error (matching `ets2-realism baseline diff --fail-on-drift`). Support `--json` and optional `--out` output.
- **D-09 — Backward-Compatible `publish release --write-state` + 4 New CLI Subcommands:** Keep existing `ets2-realism publish release --write-state` intact for Phase A workflows, and add 4 focused subcommands to `src/ets2_realism/cli/publish_cmd.py`:
  1. `ets2-realism publish gate` — evaluates `fetch_summary.json` + validation reports + optional `release_summary.json` (`0`/`2`/`1`).
  2. `ets2-realism publish steamcmd-prep` — validates staged Workshop root, packs optional `--layout zip`, formats sanitized plain-text changenote, and writes strict 4-key `workshop.vdf` strictly outside `contentfolder`.
  3. `ets2-realism publish steamcmd-run` — executes SteamCMD (bootstrap + post-bootstrap TOTP or `config_vdf`) via `0600` shredded `+runscript`, scrubs stdout/stderr, verifies `exit_code == 0` + `Success.` + `publishedfileid`, and writes a sanitized `SteamCmdPublishReceipt` JSON.
  4. `ets2-realism publish finalize-ledger` — accepts one or more per-edition `SteamCmdPublishReceipt` JSONs plus candidate `PhaseAReleaseSummary` and updates `state/published.json` **strictly for editions whose receipt has `ok == True`** (leaving failed/skipped editions at their previous ledger state for idempotent partial-publish recovery).

### 4. Opt-In Spike Workflow & Publishing Runbook (`PUB-05`)
- **D-10 — Dormant-by-Default `.github/workflows/workshop-spike.yml`:**
  - Trigger: active `workflow_dispatch` only, with a **commented-out daily `schedule` cron block** (`0 9 * * *`) ready to uncomment for a 3-day spike run once `workshop-sandbox` secrets are configured (zero failed scheduled emails while unconfigured).
  - Strictly forbid `pull_request` / `pull_request_target` triggers and zero Git writes (`contents: read` only, `persist-credentials: false`).
  - Scope Steam secrets strictly inside GitHub Environment `workshop-sandbox`.
  - Expose `workflow_dispatch` inputs:
    - `edition`: `summer` | `winter` (default: `summer`)
    - `layout`: `dir` | `zip` (default: `dir`)
    - `auth_mode`: `totp` | `config_vdf` (default: `totp`)
  - Download/extract Valve's native `steamcmd_linux.tar.gz` (`lib32gcc-s1`), pin **every** Action to its verified 40-char commit SHA (resolving the exact live SHA for `actions/download-artifact@v4` during planning if used), zero inline Python heredocs, zero `${{ }}` inside `run:`, and upload **only** the sanitized `SteamCmdPublishReceipt` JSON artifact (never `~/Steam` or `$RUNNER_TEMP`).
- **D-11 — Concise `docs/WORKSHOP_PUBLISHING.md` Runbook:** Add `docs/WORKSHOP_PUBLISHING.md` covering:
  1. **Easy Local Friday Upload (Zero Cloud Secrets):** Downloading the weekly `phase-a-release-bundle` artifact, staging `dist/workshop/{summer,winter}/`, and uploading via either `SCS Workshop Uploader` (`421800`) GUI or local `ets2-realism publish steamcmd-prep` + `steamcmd-run`.
  2. **Optional Cloud Hidden-Item Spike Setup (`workshop-sandbox`):** Configuring either `STEAM_SHARED_SECRET` (dedicated `$5+` unrestricted account) or `STEAM_CONFIG_VDF`, bootstrapping a separate `visibility: 2` test item, uncommenting the 3-day cron, and reviewing sanitized receipt artifacts.
  3. **ETS2 `1.62+` Runtime & `421800` Re-Adoption Verification Checklist:** Subscribing to the hidden item, verifying `0` `[unit]`/`[mods]` errors in `game.log.txt`, **backing up** `Documents\SCS Workshop Uploader\mod_items_data.sii` before clearing it, confirming `421800` re-adopts the hidden item cleanly, and stating the explicit Phase 14 cutover gate criteria.
- **D-12 [informational]:** Multi-day live empirical spike execution (`>= 2–3` consecutive days on `ubuntu-latest` + `game.log.txt` + `421800` re-adoption) is **maintainer-gated and optional until the maintainer configures `workshop-sandbox`**. Phase 13 code/tests/workflow/docs completion passes offline gates (`ruff`, `basedpyright`, `pytest`, `audit taint`, `test_publish_workflow.py`); Phase 14 live cutover remains hard-gated on empirical spike PASS (or maintainer decision to stay local-only).

### Agent's Discretion
- Exact Pydantic field names and internal helper layout in `src/ets2_realism/publish/{vdf.py,totp.py,steamcmd.py,gate.py}` and `SteamCmdPublishReceipt` (following strict `ConfigDict(strict=True, frozen=True, extra="forbid")`, `Literal[...]` enums, `RUF022`-sorted `__all__`, zero `print()`/`logging` in domain modules, and UTF-8 no-BOM LF JSON).
- Exact stdout/stderr redaction regex patterns and allowlisted diagnostic extractor in `publish/steamcmd.py` (must scrub `STEAM_PASSWORD`, `STEAM_SHARED_SECRET`, `STEAM_USERNAME`, dynamic TOTP codes, `ConnectCache` values, and long hex tokens `>=32` chars).
- Exact `publish/workflow_summary.py` formatter extension (if needed) to render sanitized spike receipt step summaries without inline YAML Python.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing Phase 13:**

### Project & Milestone Specs
- `.planning/PROJECT.md` — Core value, v2.0 goals (`PUB-V2-01`, `PUB-V2-02`), zero-GPL and clean-room boundaries, Out-of-Scope items (no third-party SteamCMD Actions/Docker).
- `.planning/REQUIREMENTS.md` — Requirements `PUB-01`, `PUB-02`, `PUB-03`, `PUB-04`, `PUB-05` and Out-of-Scope security rules.
- `.planning/ROADMAP.md` — Phase 13 goal, 5 success criteria, and Phase 14 dependency gate.
- `.planning/STATE.md` — Locked v2.0 planning decisions (zero new PyPI deps, native `steamcmd_linux.tar.gz`, dual-mode auth, AST DAG preservation).

### v2.0 Research Blueprints
- `.planning/research/SUMMARY.md` — Executive summary, stack decisions, Phase 3 (`PUB-V2-02`) deliverables, and gap analysis.
- `.planning/research/PITFALLS.md` — Pitfalls `P1` (`config.vdf` rot & TOTP timing races), `P2` (layout mismatch & `421800` re-adoption), `P3` (4-key VDF metadata preservation), `P4` (partial-publish ledger skew), `P5` (secret leakage & exit-code traps), and `P6` (Core-vs-Extended anomaly gate calibration).

### Existing Source, Workflow & Test Files
- `src/ets2_realism/publish/__init__.py`, `src/ets2_realism/publish/ledger.py`, `src/ets2_realism/publish/release.py`, `src/ets2_realism/publish/changelog.py`, `src/ets2_realism/publish/workflow_summary.py`
- `src/ets2_realism/cli/publish_cmd.py`, `src/ets2_realism/cli/_common.py`
- `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/validate/models.py`
- `src/ets2_realism/normalize/currencies.py`, `src/ets2_realism/normalize/models.py`
- `src/ets2_realism/fetch/models.py` (schema reference ONLY — `publish/` must NOT import `fetch/`)
- `state/published.json`
- `.github/workflows/phase-a-release.yml`, `.github/workflows/ci.yml`, `.github/workflows/osm-speed-audit.yml`
- `tests/test_publish_workflow.py`, `tests/test_publish_release.py`, `tests/test_cli_scaffold.py`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/ets2_realism/publish/ledger.py` — `PublishedEditionState`, `PublishedLedger` (`schema_version: 1`), `compute_workshop_canonical_sha256()`, `load_published_ledger()`, `serialize_ledger_bytes()`, and `write_published_ledger()`.
- `src/ets2_realism/publish/release.py` — `EditionReleaseResult`, `PhaseAReleaseSummary`, and `run_phase_a_release()` (already keeps `write_state: bool = False` default and emits `dist/release_summary.json`).
- `src/ets2_realism/publish/workflow_summary.py` — Existing pattern for reading `dist/fetch_summary.json` as plain `dict[str, object]` without importing `fetch/`, plus `_is_extended_fx_warning()` classifying `EXTENDED_GLOBAL_CURRENCIES` warnings.
- `src/ets2_realism/validate/workshop.py` — `validate_workshop_package()` for re-verifying staged `contentfolder` inside `steamcmd-prep` (note: `validate/` is independent from `publish/` and permitted to be imported by `publish/`).
- `src/ets2_realism/cli/_common.py` — `_write_bytes_atomic()`, `_emit_text_output()`, `add_json_arg()`, and `_make_help_handler()`.

### Established Patterns & Critical Seams Discovered During Scouting
- **AST DAG Isolation Walls (`tests/test_cli_scaffold.py:706`):** `publish/` may import `baseline/`, `normalize/`, `package/`, `paths.py`, `registry/`, `sii/`, `validate/`, and `vfs/`, but MUST NEVER import `fetch/`, `merge/`, `audit/`, `httpx`, or `openpyxl`. `publish/gate.py` reads `dist/fetch_summary.json` as JSON (matching `publish/workflow_summary.py`).
- **Universal Workflow Contract Tests (`tests/test_publish_workflow.py:107`):** `test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene` automatically scans ALL `.github/workflows/*.y*ml` files — so `.github/workflows/workshop-spike.yml` MUST use 40-char SHA Action pins, zero `${{ }}` inside `run:`, zero inline Python, UTF-8 no-BOM LF, and `persist-credentials: false` (since it performs zero Git writes).
- **Existing `state/published.json` Schema v1:** Currently tracks `summer` and `winter` (`1.62-2026.50`, `36` countries, `579` files). Selective `finalize-ledger` preserves exact `schema_version: 1` compatibility.
- **No `logging` or `print()` in Domain Modules:** All domain modules return strict frozen Pydantic v2 models; stdout/stderr emission and exit-code translation live strictly in `src/ets2_realism/cli/publish_cmd.py`.

### Integration Points
- `src/ets2_realism/publish/__init__.py` — Re-export new public models and helpers from `vdf.py`, `totp.py`, `steamcmd.py`, `gate.py`, and selective ledger finalization from `ledger.py`.
- `src/ets2_realism/cli/publish_cmd.py` (`register_publish_parser`) — Register `gate`, `steamcmd-prep`, `steamcmd-run`, and `finalize-ledger` alongside existing `release` and `format-summary`.
- `.github/workflows/workshop-spike.yml` (NEW) — Opt-in hidden-item verification workflow (`environment: workshop-sandbox`).
- `docs/WORKSHOP_PUBLISHING.md` (NEW) — Local Friday upload guide + optional cloud spike setup and `game.log.txt`/`421800` checklist.
- `tests/test_publish_gate.py` (NEW), `tests/test_publish_steamcmd.py` (NEW), and `tests/test_publish_workflow.py` (extend for `workshop-spike.yml` assertions).

</code_context>

<specifics>
## Specific Ideas

- Maintainer explicitly wants zero risk to their main Steam account (`76561198446171414`, phone Steam Guard enabled, live Workshop items already published there) — keep all Phase 13 cloud automation strictly opt-in and make local Friday publishing effortless (`docs/WORKSHOP_PUBLISHING.md`).
- When documenting the `421800` re-adoption check, explicitly instruct backing up `Documents\SCS Workshop Uploader\mod_items_data.sii` before clearing it so existing live Workshop item mappings are never lost.
- Note in `workshop-spike.yml` that `steamcmd` bootstrap (`steamcmd +quit`) runs *before* minting the 30s TOTP code inside `publish steamcmd-run`, never in an earlier workflow step.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within Phase 13 scope (live Friday `phase-a-release.yml` cutover and fallback PR/alert automation remain in Phase 14).

</deferred>

---

*Phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike*
*Context gathered: 2026-12-20*
