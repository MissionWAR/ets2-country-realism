# Phase 13: Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike - Research

**Researched:** 2026-12-20
**Domain:** Headless SteamCMD Workshop Publishing (`AppID 227300`), Zero-Dependency Python 3.12 Stdlib Primitives, Core-vs-Extended Anomaly Gating, Selective Per-Edition Ledger Finalization, and Isolated GitHub Actions Verification
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01 — Dual-Mode Code (Local + Optional Cloud CI) with Zero Secrets Required:** Build all `PUB-01`..`PUB-05` primitives completely offline-tested so they work equally well **locally on the maintainer's PC** (zero cloud secrets, zero rotating Azure IPs, zero `$5+` second account required) AND in **optional GitHub Actions CI** (`workshop-spike.yml` / future Phase 14). Existing live Workshop items on the maintainer's main Steam account (`76561198446171414`) MUST NOT be deleted or modified during Phase 13.
- **D-02 — Dual-Mode Headless Auth (`totp` Primary + `config_vdf` Fallback):** Implement both authentication paths inside `src/ets2_realism/publish/{totp.py,steamcmd.py}`:
  - `totp` primary: stdlib HMAC-SHA1 5-char Steam Guard alphanumeric TOTP minted *after* `steamcmd +quit` self-update (waiting across `<5s` 30-second boundaries before login), intended for a dedicated unrestricted `$5+` Steam publisher account with `STEAM_SHARED_SECRET`.
  - `config_vdf` fallback: supports cached `config.vdf` (`ConnectCache`) via `STEAM_CONFIG_VDF` (base64-decoded into `0600` temp config path and scrubbed/removed in `finally:`) so the maintainer can optionally test cloud auth without disabling the official Steam Mobile App on their phone.
  - Zero blind retry loops on auth failures (`Invalid Login Auth Code`, `Access Denied`, `Rate Limit Exceeded`).
- **D-03 — Sanitized Runner & Explicit Success Proof:** `src/ets2_realism/publish/steamcmd.py` executes native `steamcmd_linux.tar.gz` (or explicit local SteamCMD executable) via a `0600` temp `+runscript` file inside `$RUNNER_TEMP` (falling back to OS tempdir locally) overwritten/deleted in `finally:`. Never enable `set -x`, never dump raw `~/Steam/logs/*`, emit `::add-mask::` for dynamic TOTP codes in Actions, scrub all secrets/tokens/account names/hex tokens `>=32` chars from stdout/stderr in Python before emitting allowlisted diagnostics, and mark a `SteamCmdPublishReceipt` `ok=True` iff BOTH `exit_code == 0` AND explicit `Success.` + exact `publishedfileid` confirmation appear in stdout.
- **D-04 — Default `universal/` Dir Layout + Optional `--layout zip`:** `steamcmd-prep` defaults to staging the pre-validated `universal/` directory layout (`versions.sii` + `universal/`, matching existing `package/builder.py` and `SCS Workshop Uploader` `421800`), and supports `--layout zip` (`versions.sii` + `universal.zip`, packing the 579 files into 2 files total). Re-run Offline SCS Workshop Validator (`validate_workshop_package()`) against the staged `contentfolder` itself before emitting the `.vdf`. Place the generated `workshop.vdf` strictly **outside** `contentfolder` (never inside `contentfolder`).
- **D-05 — Strict 4-Key Update VDF Contract:** `src/ets2_realism/publish/vdf.py` emits strictly 4 keys under `"workshopitem"`: `"appid"` (`"227300"`), `"publishedfileid"` (validated non-zero positive integer, strictly rejecting `"0"`), `"contentfolder"` (absolute POSIX/OS path to staged Workshop root), and `"changenote"`. Strictly omit `"title"`, `"description"`, `"previewfile"`, and `"visibility"` so live Steam Community metadata, artwork, and visibility are preserved. Escape `\` and `"` safely and enforce zero raw control characters.
- **D-06 — Plain-Text Changenote Derived from `CHANGELOG_{EDITION}.md` (`<= 8,000` UTF-8 Bytes):** Convert `CHANGELOG_SUMMER.md` / `CHANGELOG_WINTER.md` into clean Steam-safe plain text (stripping Markdown heading `#`, backtick `` ` ``, bold/italic markers, and normalizing bullet prefixes while keeping meaningful release notes and version/hash info), truncating cleanly on a line boundary with an ellipsis suffix so the encoded UTF-8 payload never exceeds `8,000` bytes.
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

### the agent's Discretion
- Exact Pydantic field names and internal helper layout in `src/ets2_realism/publish/{vdf.py,totp.py,steamcmd.py,gate.py}` and `SteamCmdPublishReceipt` (following strict `ConfigDict(strict=True, frozen=True, extra="forbid")`, `Literal[...]` enums, `RUF022`-sorted `__all__`, zero `print()`/`logging` in domain modules, and UTF-8 no-BOM LF JSON).
- Exact stdout/stderr redaction regex patterns and allowlisted diagnostic extractor in `publish/steamcmd.py` (must scrub `STEAM_PASSWORD`, `STEAM_SHARED_SECRET`, `STEAM_USERNAME`, dynamic TOTP codes, `ConnectCache` values, and long hex tokens `>=32` chars).
- Exact `publish/workflow_summary.py` formatter extension (if needed) to render sanitized spike receipt step summaries without inline YAML Python.

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within Phase 13 scope (live Friday `phase-a-release.yml` cutover and fallback PR/alert automation remain in Phase 14).
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| PUB-01 | Offline-tested Python publishing primitives (`publish/{vdf,totp,steamcmd}.py`) generate strict 4-key Steamworks update VDFs (`appid "227300"`, non-zero `publishedfileid`, `contentfolder` pointing at Offline-SCS-Validated Workshop staging, sanitized `changenote` `<= 8,000` bytes; omitting `title`/`description`/`previewfile`/`visibility`) placed outside `contentfolder`, with dual-mode headless auth (post-bootstrap inline 30s 5-char Steam Guard TOTP primary + `config.vdf` fallback) and zero new PyPI dependencies (`uv.lock` untouched) | Verified Valve `workshop_build_item` VDF update omission contract (`partner.steamgames.com/doc/features/workshop/implementation`), Valve literal-LF VDF string handling, 56.8 KB real `CHANGELOG_SUMMER.md` truncation requirements, stdlib HMAC-SHA1 Steam Guard 5-char TOTP (`23456789BCDFGHJKMNPQRTVWXY`), and existing `validate_workshop_package()` support for both `universal/` and `universal.zip` (`src/ets2_realism/validate/workshop.py:302-327`). |
| PUB-02 | Sanitized SteamCMD runner (`publish/steamcmd.py`) executes Valve's native `steamcmd_linux.tar.gz` via `0600` `$RUNNER_TEMP` `+runscript` shredded in `finally:`, never dumps raw `~/Steam/logs/*` or credentials, scrubs all secrets and TOTP codes from stdout/stderr before emitting allowlisted diagnostics, and requires both `exit_code == 0` and explicit `Success.` + `publishedfileid` confirmation | Verified Valve Linux SteamCMD tarball URL (`https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz`), `lib32gcc-s1` multi-arch dependency, `@ShutdownOnFailedCommand 1` + `@NoPromptForPassword 1` runscript directives, isolated `0700` temp `HOME`/`XDG_DATA_HOME` for `config_vdf` (`~/.local/share/Steam/config/config.vdf` + `~/Steam/config/config.vdf`), `Committing update...Success.` console signature + post-run VDF parity check, and `on_dynamic_secret` CLI callback for `::add-mask::`. |
| PUB-03 | Core-vs-Extended anomaly gate (`publish/gate.py`) evaluates `fetch_summary.json` and Offline SCS Validator results to block automated publishing on Core 36 feed outages, Core `±25%` price-spike trips, or any validator error/warning (`00001`–`00010`, `WARN 00001`/`00002`), while allowing benign non-Core Tier 3 staleness or extended-FX notices through without false pauses | Inspected live `state/prices.lock.json`, `src/ets2_realism/fetch/pipeline.py`, `src/ets2_realism/normalize/{currencies,fuel,fx,lockfile}.py`, and `src/ets2_realism/validate/models.py`. Uncovered critical calibration catch: live `state/prices.lock.json` already has 7 permanently seeded/Tier 3 Core entries (`RU` + `AL/BA/ME/RS/TR/XK`), so Core fallback counting MUST track runtime fallback alerts / non-seeded `fallback_used=True` Core entries rather than naive total `fallback_used` count. Preserves AST DAG wall (`publish/` cannot import `fetch/`). |
| PUB-04 | Selective per-edition ledger finalizer (`publish/ledger.py`, `cli/publish_cmd.py`) decouples artifact compilation from `state/published.json` recording so each edition's SHA-256 and changelog only advance after confirmed SteamCMD upload success, enabling idempotent partial-publish recovery if one edition fails | Inspected `PublishedEditionState`/`PublishedLedger` (`publish/ledger.py:25-45`) and `EditionReleaseResult`/`PhaseAReleaseSummary` (`publish/release.py:55-82`). Identified schema gap: `EditionReleaseResult` currently omits `anchor_date`, `baseline_game_version`, `country_count`, and `file_count`. Adding backward-compatible `candidate_state: PublishedEditionState | None = None` to `EditionReleaseResult` enables isolated `finalize-ledger` without breaking existing `tests/test_workflow_summary.py` or `state/published.json` `schema_version: 1`. |
| PUB-05 | Isolated hidden-item verification workflow (`.github/workflows/workshop-spike.yml` using GitHub Environment `workshop-sandbox`, native `steamcmd_linux.tar.gz`, 40-char SHA-pinned Actions, zero inline Python heredocs) passes a multi-day (`>= 2–3` consecutive days) empirical spike against a hidden (`visibility: 2`) test Workshop item proving durable headless auth (zero token rot), Workshop metadata preservation, clean ETS2 `1.62+` `game.log.txt` loading (`0` `[unit]`/`[mods]` errors), and `SCS Workshop Uploader` (`421800`) GUI re-adoption after clearing `mod_items_data.sii` | Live-verified 40-char commit SHA for `actions/download-artifact@v4` (`d3f86a106a0bac45b974a628896c90dbdf5c8093`, `v4.3.0`) via GitHub API, verified universal workflow contract enforcement in `tests/test_publish_workflow.py:107-153`, designed 2-job secret-isolated `workshop-spike.yml` (`build-and-validate` -> `publish-sandbox` with dormant commented-out cron), and scoped `docs/WORKSHOP_PUBLISHING.md` local + spike runbook. |
</phase_requirements>

## Summary

Phase 13 builds the entire offline-tested Python 3.12 publishing engine (`publish/{vdf,totp,steamcmd,gate}.py`, selective `publish/ledger.py`, extended `publish/workflow_summary.py`, and 4 new `cli/publish_cmd.py` subcommands), an isolated opt-in verification workflow (`.github/workflows/workshop-spike.yml`), and the local-first + cloud-spike runbook (`docs/WORKSHOP_PUBLISHING.md`) with **zero new PyPI dependencies** (`uv.lock` untouched) and **zero AST DAG wall relaxations** (`publish/` remains strictly isolated from `fetch/`, `merge/`, `audit/`, `httpx`, and `openpyxl` per `tests/test_cli_scaffold.py:706-722`).

Direct codebase inspection and live API/documentation verification uncovered four high-impact implementation details that would otherwise cause subtle bugs or false CI blocks during Phase 13 execution:
1. **Core-36 fallback calibration trap in live `state/prices.lock.json`:** Inspecting the real committed `state/prices.lock.json` revealed **7** Core-36 countries currently have `fallback_used=True` by design (`RU` on `tier3_curated_baseline` after `ru_rosstat` retirement, plus `AL`, `BA`, `ME`, `RS`, `TR`, `XK` on `baseline_1.62_seeded`). Counting raw `fallback_used=True` across `VANILLA_36_ISO2S` against the `> 6` threshold would immediately false-block on a healthy lockfile. Instead, `publish/gate.py` must count **runtime live-feed fallbacks** — Core-36 countries with fallback alerts in `fetch_summary.json` (`price_lockfile_retained`, `price_feed_missing`, `price_jump_rejected`, `price_bounds_rejected`, `price_anchor_missing`) unioned with optional `prices.lock.json` Core entries where `fallback_used is True` AND `source not in SEEDED_LOCKFILE_SOURCES`.
2. **Real `CHANGELOG_{EDITION}.md` size (56,841 bytes) & Valve VDF newline semantics:** Both committed `CHANGELOG_SUMMER.md` and `CHANGELOG_WINTER.md` are 56.8 KB (due to 225-territory FX diffs), far exceeding Steam's 8,000-byte `changenote` limit. Meanwhile, Valve's KeyValues VDF parser interprets literal LF newlines natively inside double-quoted strings whereas escaped `\\n` renders as literal `\n` characters on the Workshop page. Therefore, `publish/vdf.py` must strip Markdown formatting, escape `\` and `"`, strip non-LF control characters, keep clean LF newlines, and truncate cleanly on a line boundary with an ellipsis suffix so UTF-8 byte length is strictly `<= 8,000`.
3. **Decoupled `finalize-ledger` data contract:** `EditionReleaseResult` (`src/ets2_realism/publish/release.py:55-69`) does not currently include `anchor_date`, `baseline_game_version`, `country_count`, or `file_count` required to construct a `PublishedEditionState` (`src/ets2_realism/publish/ledger.py:25-35`). Adding an optional backward-compatible field `candidate_state: PublishedEditionState | None = None` to `EditionReleaseResult` (populated by `run_phase_a_release()`) lets `publish finalize-ledger` update `state/published.json` strictly from `release_summary.json` + per-edition `SteamCmdPublishReceipt` JSONs without downloading the 579-file `dist/workshop/` tree or breaking existing tests.
4. **Live-verified Action SHA & Valve URL:** `actions/download-artifact@v4` resolves directly via GitHub API to commit SHA `d3f86a106a0bac45b974a628896c90dbdf5c8093` (`v4.3.0`), and Valve's current official Linux SteamCMD tarball URL is `https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz` (superseding legacy `steamcdn-a.akamaihd.net`).

**Primary recommendation:** Implement Phase 13 in clean offline-first slices — (1) `publish/totp.py` + `publish/vdf.py` (`steamcmd-prep`), (2) `publish/steamcmd.py` (`steamcmd-run`), (3) `publish/gate.py` (`gate`) + selective `publish/ledger.py` (`finalize-ledger`) + `publish/workflow_summary.py`, and (4) 2-job secret-isolated `.github/workflows/workshop-spike.yml` + `docs/WORKSHOP_PUBLISHING.md` + comprehensive offline unit/contract tests — keeping multi-day live execution cleanly opt-in via `workshop-sandbox`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Steam Guard 5-char TOTP minting & 30s window guard | Offline Python Domain (`publish/totp.py`) | CLI Adapter (`cli/publish_cmd.py`) | Pure stdlib HMAC-SHA1 with injectable clock/sleep for deterministic unit testing; zero printing or env reads inside domain logic. |
| Strict 4-key VDF generation, `--layout zip` staging & plain-text changenote | Offline Python Domain (`publish/vdf.py`) | Offline Validator (`validate/workshop.py`) + `package/builder.py` | Reuses existing `validate_workshop_package()` and `write_deterministic_zip()` inside AST-permitted edges; guarantees `.vdf` is outside `contentfolder`. |
| Sanitized SteamCMD execution, secret scrubbing & success verification | Offline Python Domain (`publish/steamcmd.py`) | CLI Adapter (`cli/publish_cmd.py`) | Owns `0600` temp `+runscript`, isolated `0700` temp `HOME` for `config_vdf`, overwrite+unlink cleanup in `finally:`, and allowlisted stdout/stderr scrubbing; CLI emits `::add-mask::` and translates exit codes. |
| Core-vs-Extended anomaly gating | Offline Python Domain (`publish/gate.py`) | Bundled Registries (`normalize/currencies.py`, `validate/models.py`) | Parses `dist/fetch_summary.json` as plain JSON (zero `fetch/` imports) and `ValidationReport` JSONs to enforce Core-36 vs Extended policy with POSIX exit codes (`0`/`2`/`1`). |
| Selective per-edition ledger finalization | Offline Python Domain (`publish/ledger.py`, `publish/release.py`) | CLI Adapter (`cli/publish_cmd.py`) | Keeps `schema_version: 1` `state/published.json` intact and advances each edition's state (and optional changelog promotion) strictly when its `SteamCmdPublishReceipt.ok` is `True`. |
| Isolated CI Build & Sandbox Verification | GitHub Actions (`workshop-spike.yml`: `build-and-validate` -> `publish-sandbox`) | GitHub Environment (`workshop-sandbox`) | Separates untrusted build/validation (zero secrets) from SteamCMD upload (environment-scoped secrets, `contents: read`, `persist-credentials: false`, zero Git writes). |
| Local Friday upload & `421800` re-adoption verification | Maintainer Workstation + ETS2 `1.62+` / `421800` | Runbook (`docs/WORKSHOP_PUBLISHING.md`) | Game mounting (`game.log.txt`) and `SCS Workshop Uploader` (`421800`) re-adoption after backing up `mod_items_data.sii` can only be executed on the maintainer's ETS2 Steam install. |

## Standard Stack

### Core
| Library / Component | Version | Purpose | Why Standard |
|---------------------|---------|---------|--------------|
| Python 3.12 Stdlib | `>=3.12` (`pyproject.toml:9`) `[VERIFIED: pyproject.toml:9]` | `hmac`, `hashlib`, `struct`, `base64`, `subprocess`, `tempfile`, `os`, `stat`, `re`, `json`, `zipfile`, `shutil`, `pathlib`, `time` | Zero new PyPI deps (`uv.lock` untouched); eliminates unmaintained `vdf` and incompatible `pyotp` (which only emits decimal RFC 6238 digits, not Steam's 26-char alphabet). |
| `pydantic` | `2.14.3` (`>=2.14,<3`) `[VERIFIED: uv run python]` | Strict frozen DTOs (`WorkshopUpdateVdfSpec`, `SteamTotpResult`, `SteamCmdPublishReceipt`, `AnomalyGateReport`, `LedgerFinalizationResult`) | Already locked in `pyproject.toml:15`; enforces `ConfigDict(strict=True, frozen=True, extra="forbid")` across all domain models. |
| Valve Native `steamcmd_linux.tar.gz` + `lib32gcc-s1` | Rolling official bootstrap tarball `[CITED: developer.valvesoftware.com/wiki/SteamCMD]` | Headless `+workshop_build_item` execution on `ubuntu-latest` (`$RUNNER_TEMP/steamcmd`) | Avoids CVEs in third-party SteamCMD Actions (`GHSA-c5qx-p38x-qf5w`, `GHSA-x6gv-2rvh-qmp6`) and Ubuntu 26.04 Docker 32-bit seccomp failures (`game-ci/steam-deploy` PR #98). |

### Supporting (CI Actions & Existing Dev Tools)
| Tool / Action | Verified Version / 40-Char Commit SHA | Purpose | Verification Provenance |
|---------------|---------------------------------------|---------|-------------------------|
| `actions/checkout` | `11d5960a326750d5838078e36cf38b85af677262` (`# v4`) | Read-only repo checkout (`persist-credentials: false`) | `[VERIFIED: .github/workflows/ci.yml:19]` |
| `astral-sh/setup-uv` | `d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86` (`# v5`) | Python 3.12 + locked `uv` bootstrap | `[VERIFIED: .github/workflows/ci.yml:24]` |
| `actions/upload-artifact` | `ea165f8d65b6e75b540449e92b4886f43607fa02` (`# v4`) | Upload validated payload & sanitized receipt JSON | `[VERIFIED: .github/workflows/phase-a-release.yml:112]` |
| `actions/download-artifact` | `d3f86a106a0bac45b974a628896c90dbdf5c8093` (`# v4`, `v4.3.0`) | Pass validated payload from `build-and-validate` to `publish-sandbox` | `[VERIFIED: https://api.github.com/repos/actions/download-artifact/git/ref/tags/v4]` |
| `pytest` / `ruff` / `basedpyright` | `9.2.0` / `0.17.5` / `1.40.2` `[VERIFIED: uv run]` | Offline tests, lint/format (`RUF022` `__all__` sorting), strict type checking | `[VERIFIED: pyproject.toml:27-33]` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Native `steamcmd_linux.tar.gz` + Python wrapper | `buildalon/setup-steamcmd`, `m00nl1ght-dev/steam-workshop-deploy`, or `steamcmd/steamcmd` Docker | **Explicitly forbidden by `PROJECT.md` / `13-CONTEXT.md`:** documented token-leak CVEs (`GHSA-c5qx-p38x-qf5w`), `.git/` Workshop leak (`GHSA-x6gv-2rvh-qmp6`), `rsync` missing `--delete`, and Docker 32-bit seccomp regressions. |
| Stdlib `hmac`/`hashlib`/`struct` TOTP (`~40 LOC`) | `pyotp` or `steam` PyPI package | Adds PyPI dependencies (violates `uv.lock` untouched constraint); `pyotp` does not implement Steam's 26-char alphabet. |
| Stdlib strict 4-key VDF serializer (`~60 LOC`) | `vdf` PyPI package | Unmaintained PyPI dependency; we only serialize a fixed 4-key `"workshopitem"` block and parse `"publishedfileid"` back cleanly. |

**Installation:**
```bash
# Zero new packages to install — uv.lock remains untouched!
uv sync --locked
```

## Package Legitimacy Audit

Zero external PyPI, npm, or crates packages are added in Phase 13 (`pyproject.toml` and `uv.lock` remain strictly unchanged). All new functionality uses Python 3.12 stdlib + existing locked `pydantic` (`2.14.3`) + Valve's official `https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz` binary on CI.

## Architecture Patterns

### System Architecture Diagram

```
+------------------------------------------------------------------------------+
|  JOB 1: build-and-validate (CI — zero Steam secrets) OR Local Workstation    |
|                                                                              |
|  state/prices.lock.json + dist/fetch_summary.json                            |
|            |                                                                 |
|            v                                                                 |
|  [publish release] ---> dist/workshop/{summer,winter}/ (versions.sii +       |
|            |            universal/) + dist/release_summary.json              |
|            |            (with candidate_state: PublishedEditionState)        |
|            |            + CHANGELOG_{SUMMER,WINTER}.md                       |
|            v                                                                 |
|  [validate workshop --json] + [audit taint] ---> ValidationReport JSON       |
|            |                                                                 |
|            v                                                                 |
|  [publish gate] (exit 0=allow, 2=pause/block, 1=error)                       |
|            |                                                                 |
+------------|-----------------------------------------------------------------+
             | (CI: actions/upload-artifact -> actions/download-artifact@SHA)
             v
+------------------------------------------------------------------------------+
|  JOB 2: publish-sandbox (CI env: workshop-sandbox) OR Local Workstation      |
|                                                                              |
|  [validate workshop] + [audit taint] (re-verify downloaded payload)          |
|            |                                                                 |
|            v                                                                 |
|  [publish steamcmd-prep]                                                     |
|    - --layout dir (default: versions.sii + universal/)                       |
|      OR --layout zip (stages versions.sii + deterministic universal.zip)     |
|    - Re-runs validate_workshop_package() on staged contentfolder             |
|    - Converts CHANGELOG_{EDITION}.md -> plain text (<= 8,000 UTF-8 bytes)    |
|    - Writes strict 4-key workshop.vdf STRICTLY OUTSIDE contentfolder         |
|            |                                                                 |
|            v                                                                 |
|  [publish steamcmd-run]                                                      |
|    1. Bootstrap: steamcmd +quit (self-update BEFORE minting TOTP)            |
|    2. Auth branch:                                                           |
|       - totp: wait if <5s left in 30s window -> mint 5-char TOTP ->          |
|               CLI emits ::add-mask::<code>                                   |
|       - config_vdf: base64 decode STEAM_CONFIG_VDF -> 0600 inside            |
|                     isolated 0700 temp HOME/XDG_DATA_HOME                    |
|    3. Write 0600 +runscript in $RUNNER_TEMP (@ShutdownOnFailedCommand 1,     |
|       @NoPromptForPassword 1, login ..., workshop_build_item ..., quit)      |
|    4. Run subprocess (zero set -x, zero raw ~/Steam/logs/* dumps)            |
|    5. finally: zero-overwrite + unlink runscript & config.vdf, rmtree temp   |
|    6. Scrub secrets/tokens/hex>=32 -> verify exit_code==0 + Success. +       |
|       exact publishedfileid -> write sanitized SteamCmdPublishReceipt JSON   |
|            |                                                                 |
+------------|-----------------------------------------------------------------+
             | (Phase 14 / local selective finalization)
             v
+------------------------------------------------------------------------------+
|  [publish finalize-ledger]                                                   |
|    Inputs: state/published.json + dist/release_summary.json +                |
|            per-edition SteamCmdPublishReceipt JSON(s)                        |
|    - Advances state/published.json ONLY for editions with receipt.ok == True |
|    - Preserves previous state for failed/missing editions (idempotent retry) |
|    - Optionally promotes CHANGELOG_{EDITION}.md ONLY for succeeded editions  |
+------------------------------------------------------------------------------+
```

### Recommended Project Structure

```text
src/ets2_realism/
├── publish/
│   ├── __init__.py          # RUF022-sorted re-exports of new primitives & models
│   ├── changelog.py         # (existing, unchanged)
│   ├── gate.py              # NEW: Core-vs-Extended AnomalyGateReport & evaluator (zero fetch/ imports)
│   ├── ledger.py            # MOD: add LedgerFinalizationResult & finalize_published_ledger()
│   ├── release.py           # MOD: add optional candidate_state: PublishedEditionState | None = None
│   ├── steamcmd.py          # NEW: SteamCmdPublishReceipt, runscript, scrubbing, dual-mode runner
│   ├── totp.py              # NEW: SteamTotpResult, 5-char HMAC-SHA1 TOTP + 30s boundary guard
│   ├── vdf.py               # NEW: WorkshopUpdateVdfSpec, 4-key VDF writer, --layout zip stager, changenote
│   └── workflow_summary.py  # MOD: add render_publish_receipt_step_summary_markdown()
└── cli/
    └── publish_cmd.py       # MOD: add gate, steamcmd-prep, steamcmd-run, finalize-ledger + spike summary mode
.github/workflows/
└── workshop-spike.yml       # NEW: 2-job opt-in hidden-item verification workflow (workshop-sandbox)
docs/
└── WORKSHOP_PUBLISHING.md   # NEW: Local Friday upload guide + optional cloud spike & 421800 checklist
tests/
├── test_publish_gate.py     # NEW: Core-vs-Extended gate + CLI 0/2/1 + selective finalize-ledger tests
├── test_publish_steamcmd.py # NEW: TOTP vectors, 4-key VDF, changenote, runner scrubbing/shredding tests
└── test_publish_workflow.py # MOD: add workshop-spike.yml contract & secret-isolation assertions
```

### Pattern 1: Exact In-Repo Discrete Contracts (AST DAG, Alert Codes, Validation Codes)

All in-repo discrete values verified directly from source files this session:

1. **AST DAG Isolation Wall for `publish/`** (`[VERIFIED: tests/test_cli_scaffold.py:694-715]`):
   Verbatim wall specification:
   - `online_third_party = frozenset({"httpx", "openpyxl"})`
   - `"publish": frozenset({"fetch", "merge", "audit"})`
   - Permitted internal imports for `publish/`: `baseline/`, `normalize/`, `package/`, `paths.py`, `registry/`, `sii/`, `validate/`, `vfs/`.
   - **Rule:** `publish/gate.py` MUST load `dist/fetch_summary.json` via `load_fetch_summary_json()` (plain `dict[str, object]`), NEVER importing `ets2_realism.fetch`. `publish/vdf.py` MAY import `ets2_realism.validate.workshop.validate_workshop_package` and `ets2_realism.package.builder.write_deterministic_zip`.

2. **Core Country & Currency Sets** (`[VERIFIED: src/ets2_realism/normalize/currencies.py:183-279,369-380]`):
   Verbatim constants:
   - `VANILLA_36_ISO2S` (36 ISO-2 codes from `VANILLA_SLUG_TO_ISO2`: `AL, AT, BA, BE, BG, CH, CZ, DE, DK, EE, ES, FI, FR, GB, GR, HR, HU, IS, IT, LT, LU, LV, ME, MK, NL, NO, PL, PT, RO, RS, RU, SE, SI, SK, TR, XK`)
   - `CORE_REFERENCE_FX_RATES` (`tier in {"pinned", "core"}` — 17 Core currencies: `EUR` + 16 non-EUR Core currencies)
   - `EXTENDED_GLOBAL_CURRENCIES` (`tier == "extended"`)
   - `SEEDED_LOCKFILE_SOURCES` (`[VERIFIED: src/ets2_realism/normalize/fuel.py:44-52]`):
     `"baseline_1.62_seeded"`, `"promods_curated_seed"`, `"tier3_curated_baseline"`

3. **Exact `FetchRunReport` JSON Keys & Alert Codes** (`[VERIFIED: src/ets2_realism/fetch/models.py:114-129]`, `[VERIFIED: src/ets2_realism/fetch/pipeline.py:424-436,563-582,681-687,815-824,992-998]`, `[VERIFIED: src/ets2_realism/normalize/fuel.py:173-325]`, `[VERIFIED: src/ets2_realism/normalize/fx.py:157-397]`, `[VERIFIED: src/ets2_realism/normalize/lockfile.py:135-219]`):
   - Top-level `fetch_summary.json` keys: `"ok"`, `"eu_tier1_feeds_succeeded"`, `"eu_tier1_feeds_failed"`, `"tier1_feeds_succeeded"`, `"tier1_feeds_failed"`, `"global_tier1_feeds_succeeded"`, `"global_tier1_feeds_failed"`, `"tier2_feeds_succeeded"`, `"tier2_feeds_failed"`, `"countries_updated"`, `"countries_fallback"`, `"fx_currencies_validated"`, `"alerts"`, `"provider_statuses"`.
   - EU Core Tier 1 / fallback `provider_statuses[].provider` names: `"ec_weekly_oil_bulletin"`, `"fionnhughes_ec_wob"`, `"fuel_prices_eu"`, `"uk_desnz"`, `"no_ssb_09654"`, `"fr_economie_ods"`, `"de_tankerkoenig"`, `"es_miteco"`, `"nl_cbs_80416ned"`.
   - Blocking error alert codes (`severity == "error"`):
     - Pipeline: `"total_tier1_outage"` (`scope="pipeline"`)
     - Fuel (`scope=<ISO2>`): `"price_jump_rejected"`, `"price_bounds_rejected"`
     - FX (`scope=<ISO4217>`): `"fx_missing_rate"`, `"fx_sanity_rejected"`, `"fx_divergence_rejected"`
   - Runtime fallback alert codes (`scope=<ISO2>`):
     - `"price_lockfile_retained"`, `"price_feed_missing"`, `"price_anchor_missing"`, `"price_jump_rejected"`, `"price_bounds_rejected"`
   - Benign / non-blocking warning codes on non-Core scopes:
     - `"stale_tier3_curated"` (Tier 3 >180d)
     - `"fx_*"` warnings where `scope in EXTENDED_GLOBAL_CURRENCIES` (`"fx_lockfile_retained"`, `"fx_reference_fallback"`, `"fx_primary_fallback"`, `"fx_divergence_warning"`, `"fx_divergence_rejected"`, `"fx_sanity_rejected"`, `"fx_validator_unavailable"`)
     - `"tier2_portal_outage"`, `"global_tier1_outage"`, `"price_lockfile_retained"` (for non-Core ISO-2), `"supplemental_grade_rejected"`, `"price_jump_override_accepted"`
     - Single recovered EU feed `"feed_outage"` (e.g., `es_miteco` HTTP 503 when `ec_weekly_oil_bulletin` succeeded!)

4. **Exact Offline SCS Validator Report Contract** (`[VERIFIED: src/ets2_realism/validate/models.py:10-37]`):
   - `ValidationSeverity = Literal["error", "warning"]`
   - `ValidationMode = Literal["workshop", "local_zip"]`
   - `ValidationReport`: `target: str`, `mode: ValidationMode`, `ok: bool`, `error_count: int`, `warning_count: int`, `issues: list[ValidationIssue]`
   - `ValidationIssue`: `code: str`, `severity: ValidationSeverity`, `path: str | None = None`, `detail: str`
   - SCS Workshop Uploader error/warning codes (`[VERIFIED: .agents/skills/scs-modding-wiki/docs/tools/scs_workshop_uploader/warning_and_error_codes.md:9-27]`): errors `"00001"`–`"00010"`, warnings `"WARN 00001"` / `"WARN 00002"`, plus project invariant `"ETS2R-INV-LICENSE-TAINT"` and `"ETS2R-INV-ZERO-DDS"`.
   - Because `ValidationCollector.build_report()` already sets `ok = len(self._items) == 0`, ANY error OR warning sets `ok=False`, `error_count > 0` or `warning_count > 0`.

### Pattern 2: Strict 4-Key VDF Serialization & Plain-Text Changenote (`publish/vdf.py`)

**What:** Generate a Steamworks `workshop_build_item` update VDF containing strictly `"appid"`, `"publishedfileid"`, `"contentfolder"`, and `"changenote"`, strictly rejecting `"0"` and strictly asserting `vdf_path` is outside `contentfolder`.
**When to use:** In `ets2-realism publish steamcmd-prep` (both local and CI).
**Key rules verified against Valve docs** (`[CITED: https://partner.steamgames.com/doc/features/workshop/implementation]`):
- Omit `"title"`, `"description"`, `"previewfile"`, and `"visibility"` so Steam preserves remote Community metadata, artwork, and visibility.
- Encode strictly UTF-8 without BOM, LF line endings.
- Escape `\` -> `\\` and `"` -> `\"` (critical on Windows where `contentfolder` contains backslashes like `D:\CODE\...`, which must serialize as `"D:\\CODE\\..."`).
- Keep literal LF `\n` newlines inside `"changenote"` (Valve's KeyValues parser supports multiline quoted strings natively; escaping `\n` as `\\n` prints literal `\n` text on Steam). Strip all other control characters (`\x00-\x08`, `\x0b-\x0c`, `\x0e-\x1f`, `\x7f`) and normalize `\r\n`/`\r` -> `\n`.
- Enforce `len(changenote.encode("utf-8")) <= 8_000` (truncating cleanly on a line boundary with suffix `\n... (truncated to 8,000-byte Steam limit)` when converting 56.8 KB `CHANGELOG_{EDITION}.md`).
- For `--layout zip`: stage a fresh directory containing ONLY `versions.sii` and `universal.zip` (built via `write_deterministic_zip()` from the files inside `<workshop_dir>/universal/`), then run `validate_workshop_package(staged_dir, baseline_dir=...)` before writing `workshop.vdf`.

### Pattern 3: Post-Bootstrap 5-Char Steam Guard TOTP & Dual-Mode Runner (`publish/totp.py`, `publish/steamcmd.py`)

**What:** Run `steamcmd +quit` self-update bootstrap FIRST, THEN mint the 5-char TOTP code (waiting across `<5s` 30-second boundaries) or inject `config.vdf` into an isolated `0700` temp `HOME`/`XDG_DATA_HOME`, execute via `0600` `$RUNNER_TEMP` `+runscript`, overwrite and unlink all secret files in `finally:`, and scrub stdout/stderr before emitting allowlisted diagnostics.
**When to use:** In `ets2-realism publish steamcmd-run`.
**Key rules:**
- `totp.py`: stdlib `hmac.new(secret_bytes, struct.pack(">Q", int(ts) // 30), hashlib.sha1).digest()`, dynamic truncation `offset = digest[-1] & 0x0F`, `code_int = struct.unpack(">I", digest[offset:offset+4])[0] & 0x7FFFFFFF`, 5 iterations of `alphabet[code_int % 26]; code_int //= 26` with `alphabet = "23456789BCDFGHJKMNPQRTVWXY"`.
- `+runscript` directives: always start with `@ShutdownOnFailedCommand 1` and `@NoPromptForPassword 1` so SteamCMD fails fast instead of hanging on stdin prompts or masking failed commands with `+quit`'s exit code `0`.
- Reject `\r`, `\n`, `\x00`, and `"` in credential strings (`username`, `password`) before formatting the `+runscript` to block command injection (ASVS V5).
- `config_vdf` isolation: write base64-decoded `STEAM_CONFIG_VDF` with `0600` permissions inside a fresh `0700` temp home (`<tmp_home>/.local/share/Steam/config/config.vdf` AND `<tmp_home>/Steam/config/config.vdf`) and pass `HOME=<tmp_home>` + `XDG_DATA_HOME=<tmp_home>/.local/share` in subprocess `env`. Never touch the developer's real `~/.local/share/Steam` or `~/Steam`!
- Zero-overwrite (`b"\x00" * size` + flush) every temporary secret file (`runscript`, `config.vdf`) before `unlink()` in `finally:`.
- `on_dynamic_secret` callback: `cli/publish_cmd.py` passes a callback that writes `::add-mask::{totp}\n` to stdout (flushed!) when `os.environ.get("GITHUB_ACTIONS") == "true"`, keeping `publish/steamcmd.py` 100% free of `print()`/`logging`.
- Zero blind retry loops on auth failures (`Invalid Login Auth Code`, `Access Denied`, `Rate Limit Exceeded`, `Cached credentials not found`).

### Pattern 4: Selective Per-Edition Ledger Finalization (`publish/ledger.py`, `publish/release.py`)

**What:** Decouple `run_phase_a_release()` from `state/published.json` mutation so Phase B commits each edition's state strictly after confirmed SteamCMD upload success.
**When to use:** In `ets2-realism publish finalize-ledger`.
**Implementation details:**
- Add `candidate_state: PublishedEditionState | None = None` to `EditionReleaseResult` (`src/ets2_realism/publish/release.py:55-69`) and populate it inside `run_phase_a_release()` for every built edition (`summer`, `winter`) regardless of `write_state`.
- Add `finalize_published_ledger(...) -> LedgerFinalizationResult` in `src/ets2_realism/publish/ledger.py`:
  - Rejects duplicate receipts for the same edition.
  - For any edition with a receipt where `receipt.ok is True`: cross-checks `receipt.payload_sha256` and `receipt.package_version` (when set on the receipt) against `release_summary.editions[edition]` to reject stale/mismatched receipts, then advances `editions[edition]` to `candidate_state`.
  - For any edition with `receipt.ok is False` OR missing receipt while `edition_res.changed is True`: preserves `existing_ledger.editions[edition]` untouched (idempotent partial-publish recovery!).
  - For unchanged Core editions (`edition_res.changed is False`, no upload needed) where `edition_res.snapshot_changed is True` and previous state exists: advances ONLY `snapshot_sha256` while preserving `package_version` and `payload_sha256` (matching existing `MD-06` logic in `release.py:324-328`).
  - Uses atomic write (`tempfile` + `os.replace`) for `state/published.json` (preserving exact `schema_version: 1`, UTF-8 no-BOM LF sorted JSON).
  - Supports optional `--changelogs-in-dir` + `--changelogs-out-dir` to promote `CHANGELOG_{EDITION}.md` strictly for `advanced_editions`.

### Pattern 5: 2-Job Dormant Opt-In Verification Workflow (`.github/workflows/workshop-spike.yml`)

**What:** Mirror Phase 14's security isolation in miniature: `build-and-validate` (zero secrets) -> `publish-sandbox` (`environment: workshop-sandbox`), strictly passing `tests/test_publish_workflow.py` universal guards.
**Key rules:**
- Top-level `permissions: { contents: read }`, `persist-credentials: false` on BOTH jobs' checkouts, zero `git add`/`git commit`/`git push`.
- Triggers: `workflow_dispatch:` with `edition` (`summer`/`winter`), `layout` (`dir`/`zip`), `auth_mode` (`totp`/`config_vdf`), plus commented-out `# schedule:` / `#   - cron: "0 9 * * *"`. Strictly NO `pull_request` / `pull_request_target`.
- All 4 Actions pinned to verified 40-char commit SHAs (`actions/checkout`, `astral-sh/setup-uv`, `actions/upload-artifact`, `actions/download-artifact`).
- Zero `${{ }}` inside any `run:` block (pass every input/secret via `env:`), zero inline Python (`python -c`, heredocs, `python -`).
- Native SteamCMD download in `publish-sandbox`:
  ```bash
  sudo dpkg --add-architecture i386
  sudo apt-get update
  sudo apt-get install -y --no-install-recommends lib32gcc-s1
  mkdir -p "$RUNNER_TEMP/steamcmd"
  curl -fsSL -o "$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" "https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz"
  tar -xzf "$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" -C "$RUNNER_TEMP/steamcmd"
  ```
- Upload ONLY `dist/receipts/workshop-spike-receipt.json` (`if: always()`); NEVER upload `$HOME/Steam`, `$RUNNER_TEMP`, or `workshop.vdf`.

### Anti-Patterns to Avoid
- **Anti-Pattern 1: Importing `ets2_realism.fetch` from `publish/gate.py`:** Instantly breaks `tests/test_cli_scaffold.py:710` (`"publish": frozenset({"fetch", "merge", "audit"})`). Always parse `dist/fetch_summary.json` as plain JSON using `load_fetch_summary_json()`.
- **Anti-Pattern 2: Writing `workshop.vdf` inside `dist/workshop/<edition>/`:** Causes SCS Workshop Validator error `00003` (extraneous root entry) and uploads the `.vdf` into subscribers' ETS2 mod folder! Always write `.vdf` outside `contentfolder` and enforce `not vdf_path.resolve().is_relative_to(contentfolder.resolve())`.
- **Anti-Pattern 3: Counting raw `countries_fallback` from `fetch_summary.json` or raw `fallback_used=True` from `prices.lock.json`:** `fetch_summary.json` `countries_fallback` is ~170+ (all 225 territories), and `state/prices.lock.json` already has 7 seeded/Tier 3 Core entries (`RU` + 6 Western Balkans/Turkey). Count runtime live-feed Core fallbacks (`price_lockfile_retained`/etc. alerts + non-seeded `fallback_used=True` Core entries) instead.
- **Anti-Pattern 4: Minting TOTP in a prior step before `steamcmd +quit` self-updates:** Cold `steamcmd` self-update takes 15–45 seconds and expires the 30-second TOTP window before login. Always run bootstrap `+quit` inside `steamcmd-run` *before* minting TOTP.
- **Anti-Pattern 5: Using `print()` or `logging` in `src/ets2_realism/publish/*.py`:** Violates project domain-module conventions; return strict frozen Pydantic models and keep stdout/stderr emission + `::add-mask::` strictly inside `src/ets2_realism/cli/publish_cmd.py`.
- **Anti-Pattern 6: Escaping `\n` as `\\n` inside VDF `"changenote"`:** Prints literal `\n` characters on the Steam Workshop page; keep literal LF `\n` newlines inside UTF-8 no-BOM LF `.vdf` files.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Workshop package structure & SCS `00001`–`00010` validation | Custom directory check inside `steamcmd-prep` | `ets2_realism.validate.workshop.validate_workshop_package()` (`[VERIFIED: src/ets2_realism/validate/workshop.py:424]`) | Already validates BOTH `versions.sii + universal/` AND `versions.sii + universal.zip`, rejects side-by-side collisions, checks `manifest.sii` Workshop exclusions (`display_name`, `compatible_versions`), `mod_icon.jpg`, SII hygiene, and `ETS2R-INV-LICENSE-TAINT`. |
| Deterministic `universal.zip` packing for `--layout zip` | Custom `zipfile` loop with OS mtimes/permissions | `ets2_realism.package.builder.write_deterministic_zip()` (`[VERIFIED: src/ets2_realism/package/builder.py:98]`) | Already pins fixed 1980-01-01 timestamp, Unix `0644` external attrs, `ZIP_DEFLATED` level 6, sorted canonical POSIX paths, and returns SHA-256. |
| Core 36 country & 17 Core currency lists | Hardcoded ISO-2 / ISO-4217 sets inside `publish/gate.py` | `VANILLA_36_ISO2S`, `CORE_REFERENCE_FX_RATES`, `EXTENDED_GLOBAL_CURRENCIES` (`[VERIFIED: src/ets2_realism/normalize/currencies.py:224,279,369]`) + `SEEDED_LOCKFILE_SOURCES` (`[VERIFIED: src/ets2_realism/normalize/fuel.py:44]`) | Single clean-room source of truth, 100% offline and AST-DAG legal from `publish/`. |
| Atomic file writing & CLI output helpers | Ad-hoc `open(..., "w")` in CLI handlers | `_write_bytes_atomic()`, `_emit_text_output()`, `add_json_arg()` (`[VERIFIED: src/ets2_realism/cli/_common.py:46-83,131]`) | Guarantees crash-safe temp+`os.replace`, UTF-8 no-BOM LF normalization, and inode-preserving `--append` for `$GITHUB_STEP_SUMMARY` / `$GITHUB_OUTPUT`. |
| Steam Workshop upload binary | Custom Steam CM protocol / protobuf client | Valve's official native `steamcmd_linux.tar.gz` (`https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz`) | Only officially supported headless CLI for `ISteamUGC` `workshop_build_item`. |

**Key insight:** Every building block needed around SteamCMD (`validate_workshop_package`, `write_deterministic_zip`, `load_fetch_summary_json`, `VANILLA_36_ISO2S`, `CORE_REFERENCE_FX_RATES`, `PublishedLedger`, `_write_bytes_atomic`) already exists and is battle-tested in `src/ets2_realism/`. Phase 13 only needs thin, focused, stdlib-only SteamCMD primitives and clean composition.

## Common Pitfalls

### Pitfall 1: Live `state/prices.lock.json` Has 7 Seeded/Tier 3 Core Entries (`> 6` False Block!)
**What goes wrong:** Implementing the D-07 rule "Core 36 countries falling back to `state/prices.lock.json` exceeding `6` of `36`" as `sum(1 for c in VANILLA_36_ISO2S if lock.countries[c].fallback_used) > 6` causes `publish gate` to **block permanently on day 1**, even on a completely healthy Friday fetch!
**Why it happens:** Empirical inspection of the committed `state/prices.lock.json` (`[VERIFIED: uv run python]` this session) shows 7 of the 36 Vanilla+DLC countries already have `fallback_used=True` by design: `RU` (`tier3_curated_baseline` — live `ru_rosstat` feed retired in `RETIRED_LIVE_SOURCES`) plus 6 Western Balkan/Turkey entries (`AL`, `BA`, `ME`, `RS`, `TR`, `XK` on `baseline_1.62_seeded` when unserved by `fuel_prices_eu`). Meanwhile, `fetch/pipeline.py:815-824` only emits `price_lockfile_retained` when a **previously-live** country loses its live feed.
**How to avoid:** Count Core-36 runtime fallbacks as the union of:
1. Core-36 `iso2` appearing in `fetch_summary.json["alerts"]` with fallback/rejection codes `{"price_lockfile_retained", "price_feed_missing", "price_anchor_missing", "price_jump_rejected", "price_bounds_rejected"}`, AND
2. (When `--prices-lock` is provided) Core-36 `iso2` where `entry.fallback_used is True` AND `entry.source not in SEEDED_LOCKFILE_SOURCES`.
Verify via unit test that the real committed `state/prices.lock.json` + healthy `fetch_summary.json` **passes** `publish gate` (`exit 0`), while 7 live EU countries falling back (`DE, FR, IT, ES, PL, NL, BE` -> `price_lockfile_retained`) **blocks** (`exit 2`).
**Warning signs:** `publish gate` failing against committed `state/prices.lock.json` with `core_fallback_count == 7`.

### Pitfall 2: 56.8 KB `CHANGELOG_{EDITION}.md` Exceeding Steam's 8,000-Byte Changenote Limit
**What goes wrong:** Passing `CHANGELOG_SUMMER.md` (currently **56,841 bytes** across 255 lines `[VERIFIED: Get-ChildItem CHANGELOG_SUMMER.md]`) directly or checking `len(text) <= 8000` (characters instead of UTF-8 bytes) trips Steam's `k_EResultLimitExceeded` (`ERROR! Failed to update workshop item (Limit Exceeded)`).
**Why it happens:** `CHANGELOG_{EDITION}.md` diffs all 225 global snapshot territories and contains multi-byte UTF-8 characters (`—` = 3 bytes, `ö` = 2 bytes).
**How to avoid:** Convert Markdown to clean plain text (preserving the Release Summary header + top changes), strip Markdown formatting (`#`, `` ` ``, `**`, `>`), strip non-LF control chars, and truncate on a clean line boundary using **`len(encoded_utf8) <= 8_000`** with a deterministic ellipsis suffix (`\n... (truncated; see CHANGELOG_{EDITION}.md)`). Always assert `len(result.encode("utf-8")) <= 8_000` in unit tests using real `CHANGELOG_SUMMER.md` and multi-byte Unicode strings.
**Warning signs:** Multi-byte strings passing `len(s) <= 8000` while `len(s.encode("utf-8")) > 8000`.

### Pitfall 3: SteamCMD `workshop_build_item` Console Output Variations (`Committing update...Success.`)
**What goes wrong:** Checking `re.search(r"(?m)^Success\.$", stdout)` fails on real SteamCMD output because SteamCMD prints `Committing update...Success.` on **one single line** (`[CITED: steamcommunity.com / partner.steamgames.com]`). Additionally, some SteamCMD versions update `"publishedfileid"` back into the `.vdf` file without echoing the numeric ID on the `Success.` line itself.
**Why it happens:** SteamCMD writes progress dots (`Preparing content.........`) and `Committing update...Success.` without inserting a newline before `Success.`.
**How to avoid:**
1. Match `Success.` flexibly (`r"(?:Committing update\.\.\.\s*Success\.|(?m)^\s*Success\.\s*$|\bSuccess\.(?:\s|\(|$))"`), while simultaneously requiring **zero** `ERROR!` or `FAILED (` lines in stdout/stderr and `exit_code == 0`.
2. Verify exact `publishedfileid` confirmation: require the exact numeric `str(publishedfileid)` as a whole token in non-command-echo stdout lines (per D-03 / PUB-02 strict contract) **AND** verify that if the post-run `.vdf` file still exists on disk, its parsed `"publishedfileid"` equals the exact expected `publishedfileid` (guarding against accidental item creation or wrong-ID mutation).
3. Record the exact allowlisted stage lines (`Preparing ...`, `Uploading ...`, `Committing update...Success.`) inside `SteamCmdPublishReceipt.diagnostics` so Day 1 of the empirical `workshop-spike.yml` run proves the exact `ubuntu-latest` SteamCMD stdout format.
**Warning signs:** False failure on real SteamCMD where `exit_code == 0` and `Committing update...Success.` appears in `diagnostics`.

### Pitfall 4: `EditionReleaseResult` Missing Fields Needed by `finalize-ledger`
**What goes wrong:** Writing `finalize-ledger` to take only `release_summary.json` + receipts fails because `EditionReleaseResult` (`src/ets2_realism/publish/release.py:55-69`) lacks `anchor_date`, `baseline_game_version`, `country_count`, and `file_count`, all of which are required fields on `PublishedEditionState` (`src/ets2_realism/publish/ledger.py:25-35`).
**Why it happens:** In Phase A (`v1.1`), `run_phase_a_release(--write-state)` wrote `state/published.json` inline while `_StagedEdition` was still in memory, so `release_summary.json` never needed those 4 fields.
**How to avoid:** Add `candidate_state: PublishedEditionState | None = None` to `EditionReleaseResult` (default `None` so existing `tests/test_workflow_summary.py:142` keeps passing untouched) and populate it in `run_phase_a_release()` for both `summer` and `winter` editions. `finalize-ledger` reads `edition_res.candidate_state` directly and raises a clear `ValueError` if missing.
**Warning signs:** `test_workflow_summary.py` failing with Pydantic `missing` field errors if a required field without default is added to `EditionReleaseResult`.

### Pitfall 5: `config.vdf` Overwriting Maintainer's Local Steam Credentials
**What goes wrong:** Decoding `STEAM_CONFIG_VDF` directly into `~/.local/share/Steam/config/config.vdf` on a developer machine or CI runner can corrupt/overwrite the maintainer's real Steam session or leave plaintext `ConnectCache` tokens behind after the command exits.
**Why it happens:** Linux SteamCMD reads `$HOME/.local/share/Steam/config/config.vdf` (and `$HOME/Steam/config/config.vdf` on legacy paths).
**How to avoid:** When `auth_mode == "config_vdf"`, create a dedicated `0700` temp directory under `temp_dir` (`$RUNNER_TEMP` or OS tempdir), write `config.vdf` with `0600` permissions inside `<tmp_home>/.local/share/Steam/config/config.vdf` AND `<tmp_home>/Steam/config/config.vdf`, pass `HOME=<tmp_home>` and `XDG_DATA_HOME=<tmp_home>/.local/share` in the subprocess environment, and overwrite + unlink every `config.vdf` copy + `rmtree(<tmp_home>)` in `finally:`.
**Warning signs:** Any code touching `Path.home() / ".local"` or `Path.home() / "Steam"` directly.

### Pitfall 6: `tests/test_publish_workflow.py` Auto-Scans ALL `.github/workflows/*.y*ml`
**What goes wrong:** Adding `.github/workflows/workshop-spike.yml` with a floating Action tag (`@v4`), `${{ inputs.edition }}` inside `run:`, inline `python -c`, CRLF line endings, or missing `persist-credentials: false` immediately fails the existing universal test `test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene` (`[VERIFIED: tests/test_publish_workflow.py:107-153]`).
**Why it happens:** That test globs `WORKFLOWS_DIR.glob("*.y*ml")` dynamically across the entire `.github/workflows/` directory.
**How to avoid:** Pass ALL inputs and secrets through job/step `env:` blocks, pin all 4 Actions to their 40-char SHAs, write UTF-8 no-BOM LF only, set `persist-credentials: false` on every `actions/checkout`, and extend `tests/test_publish_workflow.py` to assert `workshop-spike.yml` job-level secret isolation (`build-and-validate` has zero Steam references; `publish-sandbox` uses `environment: workshop-sandbox`).
**Warning signs:** Using `${{ inputs.* }}` or `${{ secrets.* }}` inside any `run:` block.

### Pitfall 7: Windows `chmod(0o600)` & Temp-File Handling in Local Tests
**What goes wrong:** On Windows (`nt`), `os.chmod(path, 0o600)` does not set POSIX mode bits (`stat.S_IMODE(st.st_mode)` returns `0o666` on NTFS!), causing naive `assert (path.stat().st_mode & 0o777) == 0o600` unit tests to fail on Windows while passing on Linux.
**Why it happens:** Windows NTFS maps POSIX `chmod` only to the read-only attribute bit, ignoring group/other permission masks.
**How to avoid:** Always call `os.chmod(path, 0o600)` (or `os.open(..., 0o600)` on POSIX) in production code AND guard POSIX mode-bit assertions in `tests/test_publish_steamcmd.py` with `if os.name == "posix": assert stat.S_IMODE(...) == 0o600` while also verifying on all OSes via spy/mock that `0o600` creation/chmod was invoked and that overwrite-before-unlink + file deletion happened in `finally:`.
**Warning signs:** Platform-dependent `AssertionError: 0o666 != 0o600` on Windows dev machines.

## Code Examples

Verified patterns grounded in this session's codebase reads and official documentation:

### 1. Steam Guard 5-Char Alphanumeric TOTP with 30s Window Guard (`publish/totp.py`)
```python
# Source: Verified Steam Guard HMAC-SHA1 TOTP spec (30s period, 26-char alphabet)
import base64
import hashlib
import hmac
import math
import struct
import time
from collections.abc import Callable
from typing import Final

from pydantic import BaseModel, ConfigDict, Field

STEAM_TOTP_ALPHABET: Final[str] = "23456789BCDFGHJKMNPQRTVWXY"
STEAM_TOTP_DIGITS: Final[int] = 5
STEAM_TOTP_PERIOD_SECONDS: Final[int] = 30
DEFAULT_MIN_REMAINING_SECONDS: Final[float] = 5.0


class SteamTotpResult(BaseModel):
    """Minted 5-char Steam Guard TOTP metadata (never log ``code`` unmasked)."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    code: str = Field(min_length=5, max_length=5)
    timestamp: int = Field(ge=0)
    seconds_remaining: float = Field(gt=0.0, le=30.0)
    waited_for_boundary: bool


def decode_shared_secret(shared_secret_b64: str) -> bytes:
    cleaned = shared_secret_b64.strip()
    if not cleaned:
        raise ValueError("STEAM_SHARED_SECRET must be non-empty base64")
    try:
        raw = base64.b64decode(cleaned, validate=True)
    except ValueError as exc:
        # Never echo secret material in exception text
        raise ValueError("STEAM_SHARED_SECRET is not valid base64") from exc
    if not raw:
        raise ValueError("STEAM_SHARED_SECRET decoded to empty bytes")
    return raw


def generate_steam_totp_code(shared_secret_b64: str, *, timestamp: float | None = None) -> str:
    secret = decode_shared_secret(shared_secret_b64)
    ts = time.time() if timestamp is None else timestamp
    if not math.isfinite(ts) or ts < 0.0:
        raise ValueError("timestamp must be finite and >= 0")
    counter = int(ts) // STEAM_TOTP_PERIOD_SECONDS
    digest = hmac.new(secret, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    chars: list[str] = []
    alphabet_len = len(STEAM_TOTP_ALPHABET)
    for _ in range(STEAM_TOTP_DIGITS):
        chars.append(STEAM_TOTP_ALPHABET[code_int % alphabet_len])
        code_int //= alphabet_len
    return "".join(chars)
```

### 2. Strict 4-Key Update VDF Renderer & Outside-`contentfolder` Guard (`publish/vdf.py`)
```python
# Source: https://partner.steamgames.com/doc/features/workshop/implementation
from pathlib import Path
from typing import Final

ETS2_APP_ID: Final[int] = 227300
MAX_CHANGENOTE_UTF8_BYTES: Final[int] = 8_000
ALLOWED_UPDATE_VDF_KEYS: Final[tuple[str, ...]] = (
    "appid",
    "publishedfileid",
    "contentfolder",
    "changenote",
)
FORBIDDEN_UPDATE_VDF_KEYS: Final[frozenset[str]] = frozenset(
    {"title", "description", "previewfile", "visibility"}
)


def escape_vdf_value(value: str) -> str:
    """Escape backslashes and quotes for Valve KeyValues VDF while preserving clean LF."""
    normalized = value.replace("\r\n", "\n").replace("\r", "\n")
    for ch in normalized:
        code = ord(ch)
        if code == 0x7F or (code < 0x20 and ch != "\n"):
            raise ValueError(f"Disallowed control character U+{code:04X} in VDF value")
    return normalized.replace("\\", "\\\\").replace('"', '\\"')


def assert_vdf_outside_contentfolder(vdf_path: Path, contentfolder: Path) -> None:
    resolved_content = contentfolder.resolve()
    resolved_vdf = vdf_path.resolve()
    if resolved_vdf == resolved_content or resolved_vdf.is_relative_to(resolved_content):
        raise ValueError(
            f"Workshop VDF path {vdf_path} MUST be placed strictly outside "
            f"contentfolder {contentfolder} (prevents SCS error 00003)"
        )
```

### 3. Core-vs-Extended Anomaly Gate Classification (`publish/gate.py`)
```python
# Source: Verified against src/ets2_realism/normalize/currencies.py:224,279,369,
#         src/ets2_realism/normalize/fuel.py:44-52, and src/ets2_realism/validate/models.py:10-37
from ets2_realism.normalize.currencies import (
    CORE_REFERENCE_FX_RATES,
    EXTENDED_GLOBAL_CURRENCIES,
    VANILLA_36_ISO2S,
)
from ets2_realism.normalize.fuel import SEEDED_LOCKFILE_SOURCES

CORE_CURRENCY_CODES: Final[frozenset[str]] = frozenset(CORE_REFERENCE_FX_RATES.keys())
DEFAULT_MAX_CORE_FALLBACKS: Final[int] = 6
_RUNTIME_FALLBACK_ALERT_CODES: Final[frozenset[str]] = frozenset(
    {
        "price_lockfile_retained",
        "price_feed_missing",
        "price_anchor_missing",
        "price_jump_rejected",
        "price_bounds_rejected",
    }
)
# Blocking decision:
# 1. fetch_summary["ok"] is not True -> BLOCK ("fetch_run_failed")
# 2. eu_tier1_feeds_succeeded == 0 -> BLOCK ("eu_core_tier1_total_outage")
# 3. ec_weekly_oil_bulletin ok==False AND fionnhughes_ec_wob missing/ok==False -> BLOCK ("ec_wob_unrecovered_outage")
# 4. Any alert with severity=="error" and (code=="total_tier1_outage" or scope=="pipeline"
#    or scope in VANILLA_36_ISO2S or scope in CORE_CURRENCY_CODES) -> BLOCK
# 5. Core-36 runtime fallback count > max_core_fallbacks (6) -> BLOCK ("core_fallback_threshold_exceeded")
# 6. Any ValidationReport with not ok or error_count > 0 or warning_count > 0 or issues -> BLOCK ("validator_failed")
# 7. Optional PhaseAReleaseSummary edition with validation_ok is False -> BLOCK ("release_validation_failed")
```

### 4. Selective Per-Edition Ledger Finalization (`publish/ledger.py`)
```python
# Source: Extends src/ets2_realism/publish/ledger.py:25-45 & publish/release.py:55-69
# - EditionReleaseResult gains backward-compatible `candidate_state: PublishedEditionState | None = None`
# - finalize_published_ledger(existing_ledger, release_summary, receipts) advances ONLY editions
#   with receipt.ok == True (verifying payload_sha256 & package_version match when present on receipt).
# - Editions with receipt.ok == False or missing receipt while changed==True retain their prior
#   PublishedEditionState untouched so re-running uploads only the failed edition.
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `https://steamcdn-a.akamaihd.net/client/installer/steamcmd_linux.tar.gz` | `https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz` | 2024–2026 Valve CDN migration `[CITED: Valve Developer Community]` | Uses Valve's primary `steamstatic.com` endpoint instead of deprecated Akamai CDN subdomain. |
| Third-party SteamCMD Actions (`buildalon/setup-steamcmd`, `m00nl1ght-dev/steam-workshop-deploy`) & Docker (`steamcmd/steamcmd`) | Native `steamcmd_linux.tar.gz` + `lib32gcc-s1` + first-party Python stdlib wrapper | 2025–2026 (`GHSA-c5qx-p38x-qf5w`, `GHSA-x6gv-2rvh-qmp6`, `game-ci/steam-deploy` PR #98) | Eliminates public-log token leaks, `.git/` Workshop leaks, `rsync` cross-contamination, and Ubuntu 26.04 32-bit Docker seccomp crashes. |
| Monolithic `publish release --write-state` before upload | Decoupled `publish release` -> `publish gate` -> `steamcmd-prep` -> `steamcmd-run` -> selective `finalize-ledger` | Phase 13 (v2.0) | Eliminates partial-publish `state/published.json` ledger skew and supports idempotent per-edition recovery. |

**Deprecated/outdated:**
- `steamcdn-a.akamaihd.net` SteamCMD installer URL: superseded by `client-update.steamstatic.com/installer/steamcmd_linux.tar.gz`.
- Passing `+login "$USER" "$PASS" "$TOTP"` on CLI argv: superseded by `0600` temp `+runscript` inside `$RUNNER_TEMP` overwritten and unlinked in `finally:` (avoids argv/`ps` exposure and shell quoting bugs).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Valve's Linux `steamcmd_linux.tar.gz` `workshop_build_item` prints exact `publishedfileid` in stdout on item updates (in addition to `Committing update...Success.` and updating the VDF). | Architecture / Pitfall 3 / PUB-02 | Medium — If Linux SteamCMD prints only `Committing update...Success.` without echoing the numeric ID on updates, a strict stdout-only ID regex would mark a real upload `ok=False` on Day 1 of the empirical spike. Mitigation: emit allowlisted stage lines in `diagnostics` + verify post-run VDF `"publishedfileid"` parity, and empirically confirm exact Linux SteamCMD stdout on Day 1 of `workshop-spike.yml` (D-12). |
| A2 | `universal.zip` (`--layout zip`) mounts cleanly in ETS2 `1.62+` (`0` `[unit]`/`[mods]` errors in `game.log.txt`) AND re-adopts cleanly in `SCS Workshop Uploader` (`421800`) after clearing `mod_items_data.sii`. | D-04 / PUB-05 | Low — Default layout is `universal/` (`--layout dir`, already identical to `package/builder.py` and `421800`), so `--layout zip` is opt-in and empirically tested during the hidden-item spike. |
| A3 | `STEAM_CONFIG_VDF` (`ConnectCache`) durability vs `STEAM_SHARED_SECRET` TOTP across `>= 2–3` consecutive days on rotating `ubuntu-latest` IPs. | D-02 / PUB-05 | Medium — `game-ci/steam-deploy#56` reports `config.vdf` token rot on rotating runner IPs; that is precisely why `totp` is primary and `workshop-spike.yml` tests multi-day durability before Phase 14 cutover. |
| A4 | `steamcmd.sh +quit` handles internal exit code `42` self-update restart loop and exits `0` once bootstrapped on `ubuntu-latest`. | Pattern 3 / `publish/steamcmd.py` | Low — Verified behavior of Valve's Linux `steamcmd.sh` wrapper script; empirically confirmed on first `workshop-spike.yml` run. |

## Open Questions (RESOLVED)

1. **Exact Linux `steamcmd_linux.tar.gz` stdout lines on `workshop_build_item` update (`A1`) — RESOLVED:**
   - What we know: Valve docs and community logs confirm `Preparing content...`, `Uploading content...`, `Committing update...Success.`, and automatic VDF `"publishedfileid"` write-back.
   - What's unclear: Whether the current Linux `steamcmd` build echoes the numeric `publishedfileid` in stdout on *updates* (`publishedfileid > 0`), or only on initial creation / inside the VDF file.
   - **Disposition (RESOLVED):** Implemented in `13-03-PLAN.md` (`src/ets2_realism/publish/steamcmd.py`) per locked decision `D-03` and `PUB-02`: `run_steamcmd_publish()` enforces `bootstrap_exit_code == 0`, `exit_code == 0`, explicit `Success.` (including single-line `Committing update...Success.`) with zero `ERROR!`/`FAILED (`, non-command-echo `publishedfileid` confirmation in stdout, AND post-run VDF `"publishedfileid"` parity while recording allowlisted stage lines in `SteamCmdPublishReceipt.diagnostics`. Day-1 empirical confirmation of the exact `ubuntu-latest` Linux SteamCMD update stdout is documented as an explicit verification step in `docs/WORKSHOP_PUBLISHING.md` (`13-06-PLAN.md`).
2. **Maintainer's `workshop-sandbox` secret readiness (`D-12`) — RESOLVED:**
   - What we know: Maintainer's existing main Steam account (`76561198446171414`) has live Workshop items and phone Steam Guard enabled; Phase 13 must not touch it or require secrets to be populated during code implementation.
   - What's unclear: When the maintainer will provision `workshop-sandbox` (either a dedicated `$5+` Steam account with `STEAM_SHARED_SECRET` or an experimental `STEAM_CONFIG_VDF` test) and execute the 3-day spike.
   - **Disposition (RESOLVED):** Resolved per locked decisions `D-01`, `D-10`, `D-11`, and `D-12` in `13-06-PLAN.md`: `.github/workflows/workshop-spike.yml` ships dormant by default (`workflow_dispatch` active + commented-out daily cron `# schedule:` / `#   - cron: "0 9 * * *"`), zero cloud secrets are required for Phase 13 offline gates, live Workshop items on account `76561198446171414` are untouched, and Phase 14 live cutover remains hard-gated on maintainer-executed empirical spike PASS (or explicit local-only choice) in `docs/WORKSHOP_PUBLISHING.md`.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| `uv` | Locked test/lint/typecheck runner | ✓ | `0.11.31` | — |
| Python 3.12 (`.venv` via `uv run`) | Runtime & test execution | ✓ | `3.12` (`pydantic 2.14.3`) | — |
| `pytest` | Offline unit & contract suite | ✓ | `9.2.0` | — |
| `ruff` | Lint (`RUF022` etc.) & format gate | ✓ | `0.17.5` | — |
| `basedpyright` | Strict static type checking | ✓ | `1.40.2` | — |
| `git` | Commit & workflow hygiene | ✓ | `2.50.0.windows.1` | — |
| `steamcmd` (local binary) | Optional live local upload / spike | ✗ | — | 100% mocked via injectable subprocess runner in offline `pytest`; downloaded natively on `ubuntu-latest` in `workshop-spike.yml`; local users install Valve SteamCMD or use `SCS Workshop Uploader` (`421800`). |

**Missing dependencies with no fallback:**
- None — all Phase 13 implementation and verification gates run 100% offline.

**Missing dependencies with fallback:**
- Local `steamcmd` binary (not needed for offline implementation/tests; documented in `docs/WORKSHOP_PUBLISHING.md` for optional local CLI publishing).

## Validation Architecture

`workflow.nyquist_validation` is `true` in `.planning/config.json`.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | `pytest 9.2.0` (`pyproject.toml:71-79`) |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options]`, `[tool.coverage.run]` with `core = "sysmon"`, CI `--cov-fail-under=85`) |
| Quick run command | `uv run --offline python -u -m pytest tests/test_publish_steamcmd.py tests/test_publish_gate.py tests/test_publish_workflow.py -q --tb=short` |
| Full suite command | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q --tb=short && uv run --offline ets2-realism audit taint` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| PUB-01 | 5-char Steam Guard TOTP RFC-style known vectors, 30s `<5s` boundary wait, strict 4-key VDF (rejects `0`, omits `title`/`description`/`previewfile`/`visibility`, outside `contentfolder`, backslash/quote escaping, zero control chars), plain-text changenote `<= 8,000` UTF-8 bytes from real 56.8 KB `CHANGELOG_SUMMER.md`, `--layout dir` + `--layout zip` staging & Offline SCS Validator re-verification, `uv.lock` untouched | unit + integration | `uv run --offline python -u -m pytest tests/test_publish_steamcmd.py -k "totp or vdf or changenote or prep" -q` | ❌ Wave 0 (`tests/test_publish_steamcmd.py`) |
| PUB-02 | Post-bootstrap (`+quit` BEFORE TOTP) dual-mode (`totp` + `config_vdf`) runner, `0600` `$RUNNER_TEMP` `+runscript` & isolated `0700` `HOME` `config.vdf` overwrite+unlink in `finally:` (even on exception), `::add-mask::` callback, full stdout/stderr scrubbing (password, shared secret, TOTP, username, `ConnectCache`, hex `>=32`), zero blind auth retries, strict `exit_code == 0` AND `Success.` + `publishedfileid` proof | unit (mocked subprocess) | `uv run --offline python -u -m pytest tests/test_publish_steamcmd.py -k "runner or scrub or receipt or auth" -q` | ❌ Wave 0 (`tests/test_publish_steamcmd.py`) |
| PUB-03 | Core-vs-Extended anomaly gate: blocks on `ok=False`, unrecovered EC WOB + fallback outage, Core-36 `±25%` `price_jump_rejected` / `price_bounds_rejected`, Core currency error alerts, `> 6` Core live fallbacks, or any validator error/warning (`00001`–`00010`, `WARN 00001`/`00002`, `ETS2R-INV-LICENSE-TAINT`); allows benign Tier 3 staleness, extended-FX warnings, recovered `es_miteco` hiccup, and committed `state/prices.lock.json`; POSIX exit codes `0`/`2`/`1`; AST DAG wall intact | unit + CLI + AST wall | `uv run --offline python -u -m pytest tests/test_publish_gate.py tests/test_cli_scaffold.py -k "gate or ast_dag" -q` | ❌ Wave 0 (`tests/test_publish_gate.py`) |
| PUB-04 | `EditionReleaseResult.candidate_state` populated by `run_phase_a_release()`, `finalize-ledger` advances `state/published.json` ONLY for `receipt.ok == True` editions (preserving failed/missing editions for idempotent retry), rejects mismatched `payload_sha256`/duplicate receipts, preserves `schema_version: 1`, optional selective changelog promotion, backward-compatible `publish release --write-state` | unit + integration | `uv run --offline python -u -m pytest tests/test_publish_gate.py tests/test_publish_release.py -k "finalize_ledger or ledger or release" -q` | ❌ Wave 0 (`tests/test_publish_gate.py`) / ✅ (`tests/test_publish_release.py`) |
| PUB-05 (offline contract) | `.github/workflows/workshop-spike.yml` hygiene (UTF-8 no-BOM LF, 40-char SHA Action pins, zero `${{` in `run:`, zero inline Python, `persist-credentials: false`, `contents: read`, zero Git writes, zero PR triggers, dormant commented cron, `environment: workshop-sandbox` isolated to `publish-sandbox`, native `steamcmd_linux.tar.gz`, no third-party SteamCMD Actions/Docker, no `set -x` / raw log uploads) + `docs/WORKSHOP_PUBLISHING.md` exists & zero taint | workflow contract + taint | `uv run --offline python -u -m pytest tests/test_publish_workflow.py -q && uv run --offline ets2-realism audit taint` | ✅ extend (`tests/test_publish_workflow.py`) |
| PUB-05 (empirical spike) | Multi-day (`>= 2–3` consecutive days) hidden (`visibility: 2`) test Workshop upload on `ubuntu-latest`, Workshop metadata preservation check, ETS2 `1.62+` `game.log.txt` (`0` `[unit]`/`[mods]` errors), `SCS Workshop Uploader` (`421800`) re-adoption after backing up & clearing `mod_items_data.sii` | manual-only (maintainer-gated per D-12) | Maintainer triggers `.github/workflows/workshop-spike.yml` once `workshop-sandbox` secrets are provisioned & follows `docs/WORKSHOP_PUBLISHING.md` checklist | N/A (external Steam + ETS2 install) |

### Sampling Rate
- **Per task commit:** `uv run --offline ruff check && uv run --offline basedpyright && uv run --offline python -u -m pytest tests/test_publish_steamcmd.py tests/test_publish_gate.py tests/test_publish_workflow.py -q --tb=short`
- **Per wave merge:** `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q --tb=short`
- **Phase gate:** Full suite green + `uv run --offline ets2-realism audit taint` + `uv run --offline python -u -m pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-fail-under=85` + `git diff uv.lock` empty before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `tests/test_publish_steamcmd.py` — covers `PUB-01` & `PUB-02` (TOTP vectors/window guard, 4-key VDF, 56.8 KB changenote truncation, `--layout dir`/`zip` prep, dual-mode mocked SteamCMD runner, `0600` shredding, scrubbing, allowlisted diagnostics, receipt proof, CLI `steamcmd-prep` & `steamcmd-run`)
- [ ] `tests/test_publish_gate.py` — covers `PUB-03` & `PUB-04` (Core-vs-Extended anomaly gate matrix, committed `prices.lock.json` pass case, `0`/`2`/`1` CLI exit codes, selective `finalize-ledger` partial-publish recovery, stale receipt rejection, selective changelog promotion, step summary rendering)
- [ ] Extend `tests/test_publish_workflow.py` — covers `PUB-05` contract assertions for `.github/workflows/workshop-spike.yml` and `docs/WORKSHOP_PUBLISHING.md`

## Security Domain

`workflow.security_enforcement` is `true` (`security_asvs_level: 2`, `security_block_on: "medium"`) in `.planning/config.json`.

### Applicable ASVS Level 2 Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes | Dedicated unrestricted (`$5+`) Steam publisher account + post-bootstrap inline 30s HMAC-SHA1 5-char Steam Guard TOTP (`totp.py`); optional `config.vdf` isolated inside `0700` temp `HOME`; zero blind auth retry loops (prevents Steam rate-limit lockouts). |
| V3 Session Management | yes | Ephemeral per-run temp `+runscript` (`0600`) and isolated `config.vdf` (`0600`) overwritten with zero bytes and unlinked in `finally:`; zero persistence of Steam session caches (`~/Steam`, `ConnectCache`) into artifacts or repo. |
| V4 Access Control | yes | Steam secrets confined strictly to GitHub Environment `workshop-sandbox` in job `publish-sandbox` ONLY (`build-and-validate` has zero secrets); workflow restricted to `workflow_dispatch` (+ commented cron), forbidding `pull_request` / `pull_request_target`; `permissions: { contents: read }`, `persist-credentials: false`, zero Git writes. |
| V5 Input Validation | yes | Strict Pydantic v2 models (`ConfigDict(strict=True, frozen=True, extra="forbid")`); reject `publishedfileid <= 0`; reject `\r`/`\n`/`\x00`/`"` in SteamCMD credentials/runscript args; reject VDF path inside `contentfolder`; reject non-LF control chars in VDF values; enforce `<= 8,000` UTF-8 bytes on changenote; reject symlinks/junctions via `validate_workshop_package()`; zero `${{ }}` shell interpolation in YAML `run:`. |
| V6 Cryptography | yes | Stdlib `hmac` + `hashlib.sha1` + `struct` for RFC 6238 / Valve Steam Guard TOTP; stdlib `hashlib.sha256` for canonical payload/receipt verification; no custom crypto primitives. |
| V7 Error Handling & Logging | yes | Zero `set -x`; never dump raw `~/Steam/logs/*` or `config.vdf`; emit `::add-mask::` for dynamic TOTP codes in Actions; scrub all credential values, usernames, `ConnectCache` tokens, and hex tokens `>=32` chars from stdout/stderr before emitting allowlisted diagnostics; never echo secrets in exception messages. |
| V14 Supply Chain & CI | yes | Zero new PyPI dependencies (`uv.lock` untouched); 100% of GitHub Actions pinned to 40-char commit SHAs; zero third-party SteamCMD Actions or Docker images; native Valve `steamcmd_linux.tar.gz` only. |

### Known Threat Patterns for SteamCMD CI/CD

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Public CI log secret exfiltration (`GHSA-c5qx-p38x-qf5w` / `GHSA-mj96-mh85-r574`) | Information Disclosure | `0600` temp `+runscript` (never argv passwords), `::add-mask::` for dynamic TOTP, Python secret/hex-token scrubber, allowlisted diagnostics only, never `cat ~/Steam/logs/*`, upload receipt JSON only. |
| Untrusted PR secret theft | Elevation of Privilege | Forbid `pull_request`/`pull_request_target` on `workshop-spike.yml`; scope secrets strictly inside GitHub Environment `workshop-sandbox`; isolate `build-and-validate` from `publish-sandbox`. |
| Runscript command injection via credential/path newlines | Tampering | Reject `\r`, `\n`, `\x00`, and unescaped quotes in credentials and paths before writing `+runscript`; pass workflow inputs exclusively via `env:` (zero `${{ }}` in `run:`). |
| Workshop metadata overwrite or duplicate item creation | Tampering | Strict 4-key VDF (`appid`, `publishedfileid > 0`, `contentfolder`, `changenote`); unit-test absence of `title`/`description`/`previewfile`/`visibility`/`"publishedfileid" "0"`. |
| Workshop `.vdf` / `.git/` payload contamination (`GHSA-x6gv-2rvh-qmp6`) | Tampering / Information Disclosure | Assert `vdf_path` is strictly outside `contentfolder`; re-run `validate_workshop_package()` + `audit taint` inside publish job immediately prior to upload. |
| Silent upload failure or partial-publish ledger corruption | Repudiation / Tampering | `@ShutdownOnFailedCommand 1`, require BOTH `exit_code == 0` AND explicit `Success.` + `publishedfileid` match; update `state/published.json` strictly per-edition from `ok == True` receipts. |

## Sources

### Primary (HIGH confidence)
- **Codebase Source-of-Truth Files (read directly this session):**
  - `src/ets2_realism/publish/{__init__,ledger,release,changelog,workflow_summary}.py`
  - `src/ets2_realism/cli/{publish_cmd,_common,validate_cmd,baseline_cmd}.py`
  - `src/ets2_realism/validate/{workshop,models,_contents}.py`
  - `src/ets2_realism/normalize/{currencies,fuel,fx,lockfile,models}.py`
  - `src/ets2_realism/fetch/{models,pipeline}.py`
  - `src/ets2_realism/package/{builder,metadata}.py`
  - `src/ets2_realism/audit/taint.py`
  - `state/published.json`, `state/prices.lock.json`, `CHANGELOG_SUMMER.md`, `pyproject.toml`
  - `.github/workflows/{ci,phase-a-release}.yml`
  - `tests/{test_publish_workflow,test_publish_release,test_cli_scaffold,test_wheel_packaging}.py`
- **Local Official SCS Modding Wiki Mirror (`.agents/skills/scs-modding-wiki`):**
  - `docs/tools/scs_workshop_uploader/{workshop_mod_structure,versions.sii,warning_and_error_codes,difference_between_workshop_mod_and_the_standard_mod,faq,steam_formatting}.md`
- **Valve Official Steamworks Documentation (fetched live via Jina):**
  - `https://partner.steamgames.com/doc/features/workshop/implementation` — verified `workshop_build_item` VDF update omission rules, `publishedfileid` auto-update behavior, and `Steam\workshopbuilds\depot_build_<appid>.log`.
- **GitHub Official API (fetched live via Jina):**
  - `https://api.github.com/repos/actions/download-artifact/git/ref/tags/v4` — verified 40-char commit SHA `d3f86a106a0bac45b974a628896c90dbdf5c8093` (`v4.3.0`).

### Secondary (MEDIUM confidence)
- **Web Search corroborated with official references:**
  - Valve Linux SteamCMD primary URL (`https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz`), `lib32gcc-s1` multi-arch package, `~/.local/share/Steam/config/config.vdf` path, and Valve KeyValues VDF multiline string handling (literal LF vs `\\n`).
  - Steam Guard 5-char alphanumeric HMAC-SHA1 TOTP specification (`23456789BCDFGHJKMNPQRTVWXY`, 30s period, big-endian 8-byte counter, dynamic truncation `& 0x7FFFFFFF`).
  - SteamCMD `workshop_build_item` console output (`Committing update...Success.`).

### Tertiary (LOW confidence)
- Exact `ubuntu-latest` SteamCMD stdout `publishedfileid` echo behavior on existing-item updates (`A1`) — flagged in Assumptions Log and Open Questions for Day-1 empirical spike confirmation.

## Metadata

**Confidence breakdown:**
- Standard stack: **HIGH** — zero new PyPI deps; all local versions and all 4 GitHub Action 40-char commit SHAs live-verified.
- Architecture: **HIGH** — every AST DAG wall, Pydantic model, alert code, validation code, and workflow contract test verified by direct file reads this session.
- Pitfalls: **HIGH** — uncovered 3 real codebase-specific catches (`state/prices.lock.json` 7 seeded Core entries, 56.8 KB `CHANGELOG_SUMMER.md`, `EditionReleaseResult.candidate_state` decoupling gap) plus Valve VDF/SteamCMD nuances.

**Research date:** 2026-12-20
**Valid until:** 2027-01-19 (30 days; re-verify `actions/download-artifact@v4` SHA only if upgrading major version)
