---
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
verified: 2026-12-20T20:11:00Z
status: passed
score: 7/7 must-haves resolved (6/7 offline verified; 1/7 optional cloud spike explicitly deferred by maintainer per D-12 / 13-UAT.md)
covered_files:
  - .github/workflows/workshop-spike.yml
  - .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-01-PLAN.md
  - .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-01-SUMMARY.md
  - .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-02-PLAN.md
  - .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-02-SUMMARY.md
  - .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-03-PLAN.md
  - .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-03-SUMMARY.md
  - .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-04-PLAN.md
  - .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-04-SUMMARY.md
  - .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-05-PLAN.md
  - .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-05-SUMMARY.md
  - .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-06-PLAN.md
  - .planning/phases/13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike/13-06-SUMMARY.md
  - docs/CLI_REFERENCE.md
  - docs/WORKSHOP_PUBLISHING.md
  - src/ets2_realism/cli/publish_cmd.py
  - src/ets2_realism/publish/__init__.py
  - src/ets2_realism/publish/gate.py
  - src/ets2_realism/publish/ledger.py
  - src/ets2_realism/publish/release.py
  - src/ets2_realism/publish/steamcmd.py
  - src/ets2_realism/publish/totp.py
  - src/ets2_realism/publish/vdf.py
  - src/ets2_realism/publish/workflow_summary.py
  - tests/test_publish_gate.py
  - tests/test_publish_release.py
  - tests/test_publish_steamcmd.py
  - tests/test_publish_workflow.py
  - tests/test_workflow_summary.py
covered_digest: "v4:sha256:b1e2d93a5540ded3215d7b1699746fdb8cbe6ae3f3959c9406c6c08d04a6cd37"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Optional maintainer-gated multi-day (>= 2-3 consecutive days) hidden-item (`visibility: 2`) cloud spike via `.github/workflows/workshop-spike.yml` (`environment: workshop-sandbox`) — OR explicit D-12 decision to stay on the zero-secret local Friday upload workflow [RESOLVED/DEFERRED per 13-UAT.md D-12]"
    expected: "If executing the cloud spike prior to Phase 14: Day-1 run confirms Valve Linux `steamcmd_linux.tar.gz` stdout format (`Committing update...Success.` + non-command-echo `publishedfileid` parity per Assumption A1); >= 2-3 consecutive daily runs succeed with zero auth token rot and zero secret leakage in logs/receipts (`dist/receipts/workshop-spike-receipt.json` has `ok: true`); and the hidden (`visibility: 2`) Steam Workshop item's title, description, preview artwork, and visibility remain untouched by the strict 4-key update VDF. Alternatively, per D-12, maintainer may explicitly elect to remain local-only without configuring cloud secrets."
    why_human: "Resolved via explicit maintainer D-12 decision in `13-UAT.md`: maintainer elected the zero-secret local Friday workflow to protect primary Steam account `76561198446171414` (no burner Steam account provisioned); optional `workshop-sandbox` cloud spike remains dormant/opt-in."
  - test: "ETS2 1.62+ runtime loading check of the subscribed hidden (`visibility: 2`) test Workshop item [DEFERRED per 13-UAT.md D-12 unless optional cloud publishing is enabled]"
    expected: "Subscribing to the hidden test item in Steam, enabling it in ETS2 1.62+ Mod Manager, and loading into the truck cabin produces 0 `[unit]` errors and 0 `[mods]` errors in `game.log.txt`."
    why_human: "Explicitly maintainer-deferred in `13-UAT.md` per D-12 (protecting primary Steam account `76561198446171414`; required only if optional cloud publishing with a dedicated burner Steam account is pursued later)."
  - test: "SCS Workshop Uploader (`421800`) GUI re-adoption check after backing up `<Documents>\\SCS Workshop Uploader\\mod_items_data.sii` [DEFERRED per 13-UAT.md D-12 unless optional cloud publishing is enabled]"
    expected: "After backing up `mod_items_data.sii` to `mod_items_data.sii.bak` (protecting live Workshop mappings on account `76561198446171414`), temporarily clearing `mod_items_data.sii`, and launching SCS Workshop Uploader (`421800`), the GUI cleanly re-adopts the hidden test item without creating a duplicate item, and restoring `mod_items_data.sii.bak` restores all existing live item mappings."
    why_human: "Explicitly maintainer-deferred in `13-UAT.md` per D-12 (protecting primary Steam account `76561198446171414`; required only if optional cloud publishing with a dedicated burner Steam account is pursued later)."
---

# Phase 13: Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike — Verification Report

**Phase Goal:** Zero-dependency Python SteamCMD publishing primitives, Core-vs-Extended anomaly gating, and selective per-edition ledger finalization are fully offline-tested and empirically proven end-to-end against a hidden Steam Workshop test item over multiple consecutive days before live Workshop IDs are ever touched.
**Verified:** 2026-12-20T20:11:00Z *(reconciled post-`13-UAT.md` D-12 in Phase 14.1)*
**Status:** `passed` *(100% of offline code, tests, workflow, CLI, docs, lint, strict typing, taint, and AST DAG gates PASSED; 1 `verification: backstop` optional cloud-spike truth per `PUB-05` / `D-12` explicitly resolved/deferred as local-only in `13-UAT.md` to protect primary Steam account `76561198446171414`)*
**Re-verification:** Yes — post-`13-UAT.md` `D-12` status reconciliation (Phase 14.1 `D-10`)

---

## Goal Achievement

### Observable Truths

All 5 ROADMAP Success Criteria (`PUB-01`..`PUB-05`) and all plan-level must-haves across `13-01-PLAN.md` through `13-06-PLAN.md` were verified directly against source files, workflow YAML, runbook Markdown, `gsd-tools` artifact/key-link checks, and live offline test execution (never trusting `SUMMARY.md` claims):

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | **ROADMAP SC-1 (`PUB-01` — Zero-Dependency TOTP, Strict 4-Key VDF & `--layout dir\|zip` Staging):** `publish/totp.py` and `publish/vdf.py` generate RFC 6238 / Steam Guard 5-char alphanumeric TOTP codes (`23456789BCDFGHJKMNPQRTVWXY`) with `<5s` 30-second boundary wait and secret-safe `ValueError`s (`from None`), stage `--layout dir` (`versions.sii + universal/`) or byte-deterministic `--layout zip` (`versions.sii + universal.zip` via `write_deterministic_zip()`), reject symlinks/junctions/root escapes, re-validate via `validate_workshop_package()`, truncate real 56.8 KB `CHANGELOG_SUMMER.md` and multi-byte UTF-8 text cleanly at `<= 8,000` UTF-8 bytes, emit strict 4-key update VDFs (`appid "227300"`, `publishedfileid > 0`, `contentfolder`, `changenote`; omitting `title`/`description`/`previewfile`/`visibility`) strictly outside `contentfolder`, and add zero new PyPI dependencies (`pyproject.toml` and `uv.lock` untouched). | ✓ VERIFIED | Directly inspected `src/ets2_realism/publish/totp.py` (125 lines) and `src/ets2_realism/publish/vdf.py` (506 lines). Confirmed KeyValues tokenizer in `parse_vdf_publishedfileid()`, `assert_vdf_outside_contentfolder()`, `FORBIDDEN_UPDATE_VDF_KEYS` omission, `_is_dir_junction()` + `followlinks=False`, and `git diff --exit-code 353d661..HEAD -- pyproject.toml uv.lock` empty. All 33 tests in `tests/test_publish_steamcmd.py` PASSED in verifier pytest run. |
| 2 | **ROADMAP SC-2 (`PUB-02` — Dual-Mode Sanitized SteamCMD Runner):** `publish/steamcmd.py` executes Valve's native `steamcmd_linux.tar.gz` (or local SteamCMD executable) in `auth_mode="totp"` (post-bootstrap `+quit` strictly before `mint_steam_totp()` and `on_dynamic_secret`) or `auth_mode="config_vdf"` (isolated `0700` temp `HOME`/`XDG_DATA_HOME` with `0600` `config.vdf` leaving real `HOME` untouched), writes `0600` `@ShutdownOnFailedCommand 1`/`@NoPromptForPassword 1` `+runscript` inside `$RUNNER_TEMP`/OS tempdir, unconditionally zero-overwrites (`b"\x00" * size` + `flush()` + `fsync()`) before `unlink()` + `rmtree()` in `finally:` even on `TimeoutExpired`/`OSError`, scrubs secrets longest-first + `ConnectCache` + `login` + `>=32`-char hex tokens before allowlisted diagnostic extraction, performs zero blind auth retries across all 4 Steam auth failure classes, and sets `SteamCmdPublishReceipt.ok=True` iff `bootstrap_exit_code == 0`, `exit_code == 0`, explicit `Success.` (including single-line `Committing update...Success.`), zero `ERROR!`/`FAILED (`, non-command-echo `publishedfileid` stdout match, and post-run VDF parity all hold. | ✓ VERIFIED | Directly inspected `src/ets2_realism/publish/steamcmd.py` (755 lines). Confirmed strict event ordering (`+quit` -> `mint_steam_totp()` -> `on_dynamic_secret()` -> `+runscript` -> `finally:` `secure_shred_file()` + `rmtree()`), secret-redacting `SteamCmdCredentials.__repr__()`, zero `print()`/`logging`, and all mocked-subprocess, shredding, scrubbing, auth-failure non-retry, and receipt proof tests in `tests/test_publish_steamcmd.py` PASSED. |
| 3 | **ROADMAP SC-3 (`PUB-03` — AST-DAG-Clean Core-vs-Extended Anomaly Gate):** `publish/gate.py` reads `dist/fetch_summary.json` strictly as JSON via `load_fetch_summary_json()` (zero `ets2_realism.fetch` imports) and evaluates `ValidationReport` JSONs, optional `PricesLockfile`, and optional `PhaseAReleaseSummary` to allow real committed `state/prices.lock.json` (excluding 7 permanently seeded Core entries `AL`, `BA`, `ME`, `RS`, `RU`, `TR`, `XK` via `SEEDED_LOCKFILE_SOURCES`), block on `> 6` live Core-36 runtime fallbacks (`6` allows, `7` blocks), `fetch_summary.ok=False`, `eu_tier1_feeds_succeeded=0`, unrecovered EC WOB primary+fallback outages (while allowing `fionnhughes_ec_wob` recovery), Core `±25%` `price_jump_rejected`/`price_bounds_rejected` (including `EL`/`UK` aliases), Core 17-currency FX errors, or any Offline SCS Validator error/warning/missing report (`exit_code=2`), while recording benign non-Core Tier 3 staleness and `EXTENDED_GLOBAL_CURRENCIES` FX notices as informational warnings (`exit_code=0`), and failing closed (`ValueError`/`FileNotFoundError`/`ValidationError` -> CLI exit `1`) on corrupt/BOM/`bool`-for-`int`/negative-int inputs. | ✓ VERIFIED | Directly inspected `src/ets2_realism/publish/gate.py` (538 lines). Verified live CLI `ets2-realism publish gate` against committed `state/prices.lock.json`: clean inputs exited `0` (`core_runtime_fallback_count=0`, `core_seeded_fallback_iso2s=["AL","BA","ME","RS","RU","TR","XK"]`), `WARN 00001` exited `2`. All tests in `tests/test_publish_gate.py` and `tests/test_cli_scaffold.py::test_phase5_ast_dag_isolation_walls` PASSED. |
| 4 | **ROADMAP SC-4 (`PUB-04` — Decoupled `candidate_state` & Selective Per-Edition Ledger Finalizer):** `publish/release.py` populates backward-compatible `EditionReleaseResult.candidate_state: PublishedEditionState | None = None` for both editions regardless of `write_state` while keeping `publish release --write-state` and `state/published.json` `schema_version: 1` 100% compatible; acyclic `publish/ledger.py` (never importing `publish/release.py`) implements `finalize_published_ledger()` and crash-safe atomic `_write_bytes_atomic()` / `write_published_ledger()` (`tempfile.NamedTemporaryFile` + `os.replace()` + `except BaseException:` `.tmp` cleanup) advancing each edition's `state/published.json` entry and promoting `CHANGELOG_{EDITION}.md` strictly for confirmed `SteamCmdPublishReceipt(ok=True)` with matching `payload_sha256`/`package_version`, enabling idempotent partial-publish recovery, `snapshot_changed`-only Core updates, canonical `("summer","winter")` receipt-order invariance, and pre-write duplicate/stale/missing/symlink rejection. | ✓ VERIFIED | Directly inspected `src/ets2_realism/publish/release.py` (385 lines) and `src/ets2_realism/publish/ledger.py` (381 lines). Verified zero circular imports (`ledger.py` imports only `SteamCmdPublishReceipt` from `publish/steamcmd.py`), atomic crash recovery, selective changelog promotion, and all tests in `tests/test_publish_gate.py`, `tests/test_publish_ledger.py`, and `tests/test_publish_release.py` PASSED. |
| 5 | **Wave 4 Integration (`PUB-01`..`PUB-04` — Public Barrel, Sanitized Step Summary, 4 New CLI Subcommands & Synced CLI Docs):** `publish/__init__.py` exports all 82 Phase A + Phase B public symbols in `RUF022` isort-style order; `publish/workflow_summary.py` adds `render_publish_receipt_step_summary_markdown()` sanitizing all dynamic fields/diagnostics via `_sanitize_markdown_inline()`; `cli/publish_cmd.py` adds `gate` (`0`/`2`/`1`), `steamcmd-prep` (`--layout dir\|zip`), `steamcmd-run` (zero credential CLI argv flags, env-only `STEAM_*`, flushed `::add-mask::<code>` strictly when `GITHUB_ACTIONS=true`, unconditional sanitized `--receipt-out`, exit `0` iff `receipt.ok`), `finalize-ledger`, and `format-summary --mode receipt-summary` (inode-preserving `--append`) while keeping `release` and legacy modes intact; and `docs/CLI_REFERENCE.md` matches live `build_parser()` 100%. | ✓ VERIFIED | Directly inspected `src/ets2_realism/publish/__init__.py` (185 lines), `src/ets2_realism/publish/workflow_summary.py` (300 lines), `src/ets2_realism/cli/publish_cmd.py` (801 lines), and `docs/CLI_REFERENCE.md`. Live `ets2-realism publish --help` and `publish steamcmd-run --help` confirmed all 6 subcommands and zero credential argv flags. `tests/test_workflow_summary.py`, `tests/test_docs_sync.py`, `tests/test_cli_scaffold.py`, `tests/test_publish_gate.py`, and `tests/test_publish_steamcmd.py` all PASSED. |
| 6 | **ROADMAP SC-5 Offline Infrastructure & Runbook (`PUB-05` — Workflow, Runbook & Security Contracts):** `.github/workflows/workshop-spike.yml` implements a dormant-by-default (`workflow_dispatch` active, `# schedule:` / `#   - cron: "0 9 * * *"` commented out, zero PR triggers, `permissions: { contents: read }`, `persist-credentials: false`, zero Git writes) 2-job secret-isolated workflow (`build-and-validate` zero Steam secrets/tools -> `publish-sandbox` `environment: workshop-sandbox`, 40-char SHA-pinned Actions including `actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093`, Valve native `steamcmd_linux.tar.gz`, zero `${{` in `run:`, zero inline Python, receipt-only artifact upload); `docs/WORKSHOP_PUBLISHING.md` leads with zero-secret local Friday uploads (`421800` GUI + local SteamCMD), protects live account `76561198446171414`, mandates backing up `mod_items_data.sii` before clearing, and links cleanly from `docs/CLI_REFERENCE.md`; `.github/workflows/phase-a-release.yml` is strictly untouched; and zero license taint exists. | ✓ VERIFIED | Directly inspected `.github/workflows/workshop-spike.yml` (215 lines), `docs/WORKSHOP_PUBLISHING.md` (190 lines), and `tests/test_publish_workflow.py` (771 lines). Confirmed `git diff --exit-code 353d661..HEAD -- .github/workflows/phase-a-release.yml` empty, `ets2-realism audit taint --json` (`233` files, `0` violations), and all tests in `tests/test_publish_workflow.py` and `tests/test_docs_sync.py` PASSED. |
| 7 | **ROADMAP SC-5 Empirical Backstop (`PUB-05` / `D-12` — Multi-Day Hidden-Item Live Spike, ETS2 `1.62+` `game.log.txt`, and `421800` GUI Re-Adoption):** Live `>= 2–3` consecutive-day execution of `.github/workflows/workshop-spike.yml` against a separate hidden (`visibility: 2`) Steam Workshop test item on `ubuntu-latest` proving zero headless auth token rot, Day-1 Linux `steamcmd_linux.tar.gz` stdout parity (Assumption `A1`), Steam Community metadata preservation, clean ETS2 `1.62+` `game.log.txt` loading (`0` `[unit]`/`[mods]` errors), and `SCS Workshop Uploader` (`421800`) GUI re-adoption after backing up and clearing `mod_items_data.sii`. | ✓ RESOLVED (`D-12` local-only) | Resolved via explicit maintainer `D-12` decision recorded in `13-UAT.md` (`result: pass` on Test 1; Tests 2–3 explicitly deferred): maintainer elected the zero-secret local Friday workflow to protect primary Steam account `76561198446171414` (no burner Steam account provisioned). Optional cloud `workshop-sandbox` spike, ETS2 `1.62+` `game.log.txt` hidden-item mount, and `421800` re-adoption remain explicitly deferred unless a dedicated burner Steam account is configured later. |

**Score:** 7/7 must-haves resolved *(6/7 offline verified; 1/7 optional cloud spike explicitly deferred by maintainer per `D-12` / `13-UAT.md`; 0 behavior-unverified)*

---

### Prohibitions Audit (ADR-550)

All 24 test-tier prohibitions declared across `13-01-PLAN.md` through `13-06-PLAN.md` have wired implementation enforcement AND passing automated test coverage verified in this session (0 unresolved or unverified prohibitions):

| Plan | Req | Prohibitions Enforced | Verification Evidence | Status |
| --- | --- | --- | --- | --- |
| `13-01` | `PUB-01` | Zero forbidden VDF keys (`title`/`description`/`previewfile`/`visibility`) & reject `publishedfileid <= 0`; zero new PyPI deps (`pyproject.toml`/`uv.lock` untouched) & zero domain `print()`/`logging`; never echo `STEAM_SHARED_SECRET` in exceptions; never write `workshop.vdf` inside `contentfolder` or touch live Workshop items | `tests/test_publish_steamcmd.py` (all 33 passed), AST hygiene scan (`prints=[] logging=[]`), `git diff pyproject.toml uv.lock` empty | ✓ VERIFIED |
| `13-02` | `PUB-03` | Zero `fetch/`/`merge/`/`audit/`/`cli/`/`httpx`/`openpyxl` imports in `publish/gate.py`; never allow publishing past validator error/warning/missing report or Core outage/spike/FX error; never fail open on corrupt/BOM/`bool`-for-`int` JSON; never false-block on 7 seeded Core entries in `state/prices.lock.json` or non-Core warnings | `tests/test_publish_gate.py`, `tests/test_cli_scaffold.py::test_phase5_ast_dag_isolation_walls`, live CLI `publish gate` spot-check (`0` allow / `2` block) | ✓ VERIFIED |
| `13-03` | `PUB-02` | Zero blind auth retry loops on 4 Steam auth failure classes; never read/mutate real `~/.local/share/Steam` or `~/Steam/logs/*`; never pass credentials on CLI argv, call `print()`/`logging`, or change `pyproject.toml`/`uv.lock`; never set `receipt.ok=True` on `exit_code == 0` alone without `Success.` + non-echo `publishedfileid` + post-run VDF parity | `tests/test_publish_steamcmd.py` (`test_steamcmd_auth_failures_never_retry_and_classify_reason`, `test_steamcmd_config_vdf_uses_isolated_temp_home_and_never_mutates_real_home`, `test_steamcmd_rejects_command_echo_only_publishedfileid_and_post_run_vdf_mismatch`, `test_publish_steamcmd_has_no_print_logging_or_cyclic_imports`) | ✓ VERIFIED |
| `13-04` | `PUB-04` | Never advance edition `payload_sha256`/`package_version`/`CHANGELOG_{EDITION}.md` without confirmed `ok=True` matching receipt; never break Phase A `publish release --write-state`, `schema_version: 1`, or legacy `EditionReleaseResult`; zero circular `ledger.py`->`release.py` imports or AST DAG violations; reject duplicate receipts & zero leftover `.tmp` files on crash | `tests/test_publish_gate.py`, `tests/test_publish_release.py`, `tests/test_publish_ledger.py` (all passed) | ✓ VERIFIED |
| `13-05` | `PUB-01`–`PUB-04` | Zero credential CLI argv flags on `publish steamcmd-run` (env-only `STEAM_*`); flush `::add-mask::<code>` under `GITHUB_ACTIONS=true` & zero domain `print()`/`logging`; preserve Phase A `release`, legacy `format-summary` modes, 9-command root parser, & AST DAG walls; strict `gate` (`0`/`2`/`1`) & `steamcmd-run` (`0`/`1` + unconditional `--receipt-out`) exits & untouched `pyproject.toml`/`uv.lock` | `tests/test_publish_steamcmd.py`, `tests/test_publish_gate.py`, `tests/test_workflow_summary.py`, `tests/test_cli_scaffold.py`, `tests/test_docs_sync.py`, live `publish steamcmd-run --help` | ✓ VERIFIED |
| `13-06` | `PUB-05` | Never touch live account `76561198446171414`, never modify `.github/workflows/phase-a-release.yml`, never require cloud secrets for offline gates; never activate uncommented `schedule:` cron, PR triggers, `contents: write`, or Git writes in `workshop-spike.yml`; zero third-party SteamCMD Actions/Docker/unpinned Actions/`set -x`/`~/Steam/logs/*`/unsafe artifact uploads; mandatory `mod_items_data.sii` backup instruction before clearing | `tests/test_publish_workflow.py`, `tests/test_docs_sync.py`, `git diff .github/workflows/phase-a-release.yml` empty | ✓ VERIFIED |

---

### Required Artifacts

All 6 plans passed `gsd-tools query verify.artifacts` (`all_passed: true`, exit `0`) and direct code inspection:

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `src/ets2_realism/publish/totp.py` | Zero-dependency 5-char Steam Guard HMAC-SHA1 TOTP + `<5s` 30s boundary guard | ✓ VERIFIED | 125 lines; 9 `RUF022`-sorted exports; zero `print()`/`logging`; wired into `publish/steamcmd.py` and `publish/__init__.py`. |
| `src/ets2_realism/publish/vdf.py` | Strict 4-key update VDF writer, `<= 8,000`-byte plain-text changenote, `--layout dir\|zip` stager | ✓ VERIFIED | 506 lines; 15 `RUF022`-sorted exports; zero `print()`/`logging`; wired into `publish/steamcmd.py`, `publish/__init__.py`, and `cli/publish_cmd.py`. |
| `src/ets2_realism/publish/gate.py` | AST-DAG-clean Core-vs-Extended anomaly gate with `0`/`2`/`1` exit-code contract | ✓ VERIFIED | 538 lines; 18 `RUF022`-sorted exports; zero `fetch/` imports or `print()`/`logging`; wired into `publish/__init__.py` and `cli/publish_cmd.py`. |
| `src/ets2_realism/publish/steamcmd.py` | Dual-mode sanitized SteamCMD runner (`totp` + isolated `0700` `HOME` `config_vdf`), `0600` shredded `+runscript`, secret scrubbing, strict receipt | ✓ VERIFIED | 755 lines; 20 `RUF022`-sorted exports; zero `print()`/`logging`; wired into `publish/ledger.py`, `publish/workflow_summary.py`, `publish/__init__.py`, and `cli/publish_cmd.py`. |
| `src/ets2_realism/publish/release.py` | Backward-compatible `EditionReleaseResult.candidate_state` populated regardless of `write_state` | ✓ VERIFIED | 385 lines; populates `candidate_state` for both `summer` and `winter` and round-trips via `dist/release_summary.json`; wired into `cli/publish_cmd.py` and `publish/__init__.py`. |
| `src/ets2_realism/publish/ledger.py` | Acyclic `finalize_published_ledger()`, `LedgerFinalizationResult`, crash-safe atomic `_write_bytes_atomic()` | ✓ VERIFIED | 381 lines; 11 `RUF022`-sorted exports; never imports `publish/release.py`; wired into `publish/release.py`, `publish/__init__.py`, and `cli/publish_cmd.py`. |
| `src/ets2_realism/publish/workflow_summary.py` | Sanitized `render_publish_receipt_step_summary_markdown()` alongside existing Phase A renderers | ✓ VERIFIED | 300 lines; 5 sorted exports; sanitizes all fields & diagnostics via `_sanitize_markdown_inline()`; wired into `publish/__init__.py` and `cli/publish_cmd.py`. |
| `src/ets2_realism/publish/__init__.py` | `RUF022` isort-sorted public barrel re-exporting all 82 Phase A & Phase B symbols | ✓ VERIFIED | 185 lines; exact 82 exports (22 ALL_CAPS -> 17 CamelCase -> 43 lowercase); verified by `ruff check` and `tests/test_workflow_summary.py`. |
| `src/ets2_realism/cli/publish_cmd.py` | 4 new subcommands (`gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`) + `format-summary --mode receipt-summary` | ✓ VERIFIED | 801 lines; registered in `build_parser()`; zero credential argv flags; preserves `release` and legacy `format-summary` modes. |
| `.github/workflows/workshop-spike.yml` | Dormant 2-job secret-isolated hidden-item verification workflow (`environment: workshop-sandbox`) | ✓ VERIFIED | 215 lines; UTF-8 no-BOM LF; 40-char SHA-pinned Actions; native `steamcmd_linux.tar.gz`; dormant commented cron; `contents: read`; `persist-credentials: false`; receipt-only upload. |
| `docs/WORKSHOP_PUBLISHING.md` | Local-first Friday upload runbook + optional `workshop-sandbox` spike, `game.log.txt`, & `mod_items_data.sii` backup + `421800` checklist | ✓ VERIFIED | 190 lines; UTF-8 no-BOM LF; zero stale tokens; zero taint; leads with zero-secret local Friday upload. |
| `docs/CLI_REFERENCE.md` | Synced CLI reference with `publish` Phase B subcommands, Exit Code `2`, `STEAM_*` env vars, & `[WORKSHOP_PUBLISHING.md](WORKSHOP_PUBLISHING.md)` link | ✓ VERIFIED | 1,068 lines; 100% live `build_parser()` & relative link parity verified by `tests/test_docs_sync.py`. |
| `tests/test_publish_steamcmd.py` | Offline unit & CLI suite for `PUB-01` + `PUB-02` (`totp`, `vdf`, `steamcmd`, CLI `steamcmd-prep`/`steamcmd-run`) | ✓ VERIFIED | 2,418 lines (>= 620); 33 tests passing. |
| `tests/test_publish_gate.py` | Offline unit & CLI suite for `PUB-03` + `PUB-04` (`gate`, `finalize_published_ledger`, `receipt-summary`, CLI `gate`/`finalize-ledger`) | ✓ VERIFIED | 2,651 lines (>= 520); all tests passing. |
| `tests/test_publish_workflow.py` | Universal 4-workflow security guard + job-level secret-isolation, native SteamCMD, & runbook taint contract tests | ✓ VERIFIED | 771 lines (>= 600); all tests passing. |
| `tests/test_publish_release.py` & `tests/test_workflow_summary.py` | Extended `candidate_state` & `RUF022` barrel regression tests | ✓ VERIFIED | 1,309 lines & 1,470+ lines; all tests passing. |

---

### Key Link Verification

All 26 declared key links across `13-01-PLAN.md`..`13-06-PLAN.md` passed `gsd-tools query verify.key-links` (`all_verified: true`, exit `0`):

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `publish/vdf.py` | `validate/workshop.py` & `package/builder.py` | `validate_workshop_package()` & `write_deterministic_zip()` | ✓ WIRED | Verified lines 15, 17, 456, 483. |
| `publish/gate.py` | `publish/workflow_summary.py`, `normalize/{currencies,fuel}.py`, `validate/models.py` | `load_fetch_summary_json()`, `VANILLA_36_ISO2S`, `CORE_REFERENCE_FX_RATES`, `EXTENDED_GLOBAL_CURRENCIES`, `SEEDED_LOCKFILE_SOURCES`, `normalize_iso2_alias`, `ValidationReport` | ✓ WIRED | Zero `fetch/` imports; verified lines 12–21, 240–474. |
| `publish/steamcmd.py` | `publish/totp.py` & `publish/vdf.py` | `mint_steam_totp()` strictly post-`+quit`, `parse_vdf_publishedfileid()` pre/post parity, `StagingLayout` | ✓ WIRED | Verified lines 22–28, 520–734. |
| `publish/ledger.py` <-> `publish/release.py` | `publish/steamcmd.py` | One-way acyclic edges: `release.py` -> `ledger.py` -> `steamcmd.py`; `EditionReleaseResult.candidate_state` flows into `finalize_published_ledger()` | ✓ WIRED | Verified `ledger.py` line 17 & `release.py` line 72; AST test confirms zero cycle. |
| `publish/workflow_summary.py` | `publish/steamcmd.py` | `render_publish_receipt_step_summary_markdown(receipt)` + `_sanitize_markdown_inline()` | ✓ WIRED | Verified lines 16, 207–290. |
| `cli/publish_cmd.py` | `publish/__init__.py` & `cli/_common.py` | Delegates all 6 subcommands via barrel exports & `_emit_text_output()` | ✓ WIRED | Verified lines 17–56, 178–800. |
| `.github/workflows/workshop-spike.yml` | `cli/publish_cmd.py` | Invokes `publish steamcmd-prep`, `publish steamcmd-run`, `publish format-summary --mode receipt-summary` via `env:` inputs/secrets | ✓ WIRED | Verified lines 156–207; `tests/test_publish_workflow.py` passes. |
| `docs/CLI_REFERENCE.md` | `docs/WORKSHOP_PUBLISHING.md` & `cli/` | `[WORKSHOP_PUBLISHING.md](WORKSHOP_PUBLISHING.md)` link & live `build_parser()` sync | ✓ WIRED | Verified by `tests/test_docs_sync.py` & `tests/test_publish_workflow.py`. |

---

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| `publish/totp.py` | `code: str` | Real HMAC-SHA1 over big-endian `int(ts) // 30` with decoded `STEAM_SHARED_SECRET` bytes mapped onto 26-char Steam Guard alphabet | Yes — verified against RFC 6238 vectors (`GG5F5`, `PV9M4`, `PY4YB`) | ✓ FLOWING |
| `publish/vdf.py` | `workshop.vdf` & `universal.zip` | Real cloned Workshop tree (`versions.sii` + `universal/**`) validated by `validate_workshop_package()` + real 56.8 KB `CHANGELOG_SUMMER.md` | Yes — real validated staging & byte-accurate UTF-8 VDF output | ✓ FLOWING |
| `publish/gate.py` | `AnomalyGateReport` | Real `dist/fetch_summary.json`, `ValidationReport` JSONs, committed `state/prices.lock.json`, and `VANILLA_36_ISO2S` / `CORE_REFERENCE_FX_RATES` / `SEEDED_LOCKFILE_SOURCES` | Yes — real Core-36 vs Extended verdict flowing to POSIX exit `0`/`2`/`1` | ✓ FLOWING |
| `publish/steamcmd.py` | `SteamCmdPublishReceipt` | Real `runscript` / isolated `0700` `HOME` `config.vdf` + subprocess stdout/stderr scrubbed through `scrub_steamcmd_output()` & verified against VDF | Yes — real scrubbed diagnostics & 5-gate proof receipt | ✓ FLOWING |
| `publish/ledger.py` | `PublishedLedger` & `promoted_changelogs` | Real `PhaseAReleaseSummary` `candidate_state` + per-edition `SteamCmdPublishReceipt` JSONs written atomically via `os.replace()` | Yes — real selective `state/published.json` & `CHANGELOG_{EDITION}.md` updates | ✓ FLOWING |

---

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Lint, format, strict type-check & license taint | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism audit taint --json` | `All checks passed!`, `165 files already formatted`, `0 errors, 0 warnings, 0 notes`, `files_scanned: 233, ok: true, violation_count: 0` | ✓ PASS |
| Protected files immutability (`pyproject.toml`, `uv.lock`, `phase-a-release.yml`) | `git diff --exit-code 353d661c9812a62ecd4af9098676f182d8476515..HEAD -- pyproject.toml uv.lock .github/workflows/phase-a-release.yml` | Exit `0` (empty diff across all 3 protected files) | ✓ PASS |
| Commit ancestry verification across all 35 Phase 13 commits | `gsd-tools query verify.commits be4d805 ... a309d69` | `all_valid: true` (`35/35` valid, `0` invalid) | ✓ PASS |
| Live CLI `publish --help` & `publish steamcmd-run --help` | `uv run --offline ets2-realism publish --help` & `publish steamcmd-run --help` | Exit `0`; all 6 `publish` subcommands registered; zero credential CLI argv flags on `steamcmd-run` | ✓ PASS |
| Live CLI `publish gate` against real committed `state/prices.lock.json` | `uv run --offline ets2-realism publish gate --fetch-summary ... --validation-report ... --prices-lock state/prices.lock.json --json` (clean & `WARN 00001` cases) | Clean exited `0` (`allow: true`, `core_runtime_fallback_count: 0`, 7 seeded Core excluded); `WARN 00001` exited `2` (`allow: false`) | ✓ PASS |
| All 8 Phase 13 & cross-cutting offline pytest suites | `uv run --offline python -u -m pytest -q tests/test_publish_steamcmd.py tests/test_publish_gate.py tests/test_publish_workflow.py tests/test_publish_ledger.py tests/test_workflow_summary.py tests/test_cli_scaffold.py tests/test_docs_sync.py tests/test_publish_release.py -m "not live_network and not local_ets2 and not local_promods"` | **169 passed in 371.18s (0:06:11)** (`0` failures) | ✓ PASS |
| Standalone wheel packaging regression check | `uv run --offline python -u -m pytest -q tests/test_wheel_packaging.py -m "not live_network and not local_ets2 and not local_promods"` | **3 passed in 60.52s** (`0` failures) | ✓ PASS |
| Live multi-day `workshop-spike.yml` run, ETS2 `1.62+` `game.log.txt`, & `421800` re-adoption | *(External Steam Workshop / ETS2 runtime / `421800` desktop GUI)* | Cannot run offline without live `workshop-sandbox` credentials and ETS2 install (`D-12` maintainer-gated) | ? SKIP *(routed to Human Verification)* |

---

### Probe Execution

No `scripts/*/tests/probe-*.sh` probes exist or are declared for Phase 13 (`N/A`).

---

### Requirements Coverage

Every Phase 13 requirement ID in `.planning/REQUIREMENTS.md` (`PUB-01`..`PUB-05`) is accounted for across PLAN frontmatter (0 orphaned requirements; `PUB-06` and `PUB-07` belong to Phase 14):

| Requirement | Source Plan(s) | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `PUB-01` | `13-01-PLAN.md`, `13-05-PLAN.md` | Zero-dependency `publish/{vdf,totp,steamcmd}.py` strict 4-key update VDFs placed outside `contentfolder`, `<= 8,000`-byte plain-text changenote, dual-mode headless auth (`totp` + `config_vdf`), zero new PyPI deps (`uv.lock` untouched) | ✓ SATISFIED | `src/ets2_realism/publish/{totp,vdf}.py`, `src/ets2_realism/cli/publish_cmd.py`, `tests/test_publish_steamcmd.py` (33 passed), `git diff pyproject.toml uv.lock` empty. |
| `PUB-02` | `13-03-PLAN.md`, `13-05-PLAN.md` | Sanitized `publish/steamcmd.py` running Valve native `steamcmd_linux.tar.gz` via `0600` shredded `$RUNNER_TEMP` `+runscript`, zero raw `~/Steam/logs/*` dumps, secret/TOTP scrubbing, allowlisted diagnostics, strict `exit_code == 0` + `Success.` + `publishedfileid` proof | ✓ SATISFIED | `src/ets2_realism/publish/steamcmd.py`, `src/ets2_realism/cli/publish_cmd.py`, `tests/test_publish_steamcmd.py` (all mocked-subprocess, shredding, scrubbing, non-retry, and `::add-mask::` tests passed). |
| `PUB-03` | `13-02-PLAN.md`, `13-05-PLAN.md` | AST-DAG-clean Core-vs-Extended anomaly gate (`publish/gate.py`) blocking Core 36 feed outages, Core `±25%` spikes, Core FX errors, `> 6` runtime Core fallbacks, or any validator error/warning (`00001`–`00010`, `WARN 00001`/`00002`), while allowing benign Tier 3 staleness and extended-FX warnings | ✓ SATISFIED | `src/ets2_realism/publish/gate.py`, `src/ets2_realism/cli/publish_cmd.py`, `tests/test_publish_gate.py`, live CLI `publish gate` spot-check (`0` allow / `2` block), `test_phase5_ast_dag_isolation_walls` passed. |
| `PUB-04` | `13-04-PLAN.md`, `13-05-PLAN.md` | Selective per-edition ledger finalizer (`publish/ledger.py`, `publish/release.py`, `cli/publish_cmd.py`) decoupling compilation from `state/published.json` recording for idempotent partial-publish recovery | ✓ SATISFIED | `src/ets2_realism/publish/{release,ledger}.py`, `src/ets2_realism/cli/publish_cmd.py`, `tests/test_publish_gate.py`, `tests/test_publish_release.py`, `tests/test_publish_ledger.py` (all passed). |
| `PUB-05` | `13-06-PLAN.md` | Isolated `.github/workflows/workshop-spike.yml` (`workshop-sandbox`, native `steamcmd_linux.tar.gz`, 40-char SHA-pinned Actions, zero inline Python) + `docs/WORKSHOP_PUBLISHING.md` + multi-day (`>= 2–3` days) empirical hidden-item (`visibility: 2`) spike proving auth durability, metadata preservation, ETS2 `1.62+` `game.log.txt` clean mount, and `421800` re-adoption after clearing `mod_items_data.sii` | ✓ SATISFIED (offline 100%; optional cloud spike deferred per `D-12` / `13-UAT.md`) | Offline workflow, runbook, `CLI_REFERENCE.md` cross-link, and 771-line security contract suite (`tests/test_publish_workflow.py`) are 100% SATISFIED; external live multi-day `workshop-sandbox` spike, ETS2 `1.62+` `game.log.txt`, and `421800` re-adoption were explicitly maintainer-deferred in `13-UAT.md` per `D-12` to protect primary Steam account `76561198446171414` (cloud publishing remains strictly opt-in). |

---

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| *(None found)* | — | Scanned all 11 Phase 13 source, workflow, and runbook files for debt markers (`TBD`, `FIXME`, `XXX`), cleanup comments (`TODO`, `HACK`, `PLACEHOLDER`), stub returns, `print()`/`logging` in `src/ets2_realism/publish/*.py`, and license taint | — | Zero blockers, warnings, or debt markers found. |

---

### Human Verification Record (`D-12` Maintainer Deferral — Resolved in `13-UAT.md`)

All offline Phase 13 deliverables (`PUB-01`..`PUB-04` and the offline infrastructure/docs/tests of `PUB-05`) are 100% implemented and verified. During `13-UAT.md`, the maintainer resolved the `D-12` / `PUB-05` empirical backstop by explicitly electing the zero-secret local Friday workflow (protecting primary Steam account `76561198446171414`, with no burner Steam account provisioned). The 3 optional cloud-spike checks below from [docs/WORKSHOP_PUBLISHING.md](../../../docs/WORKSHOP_PUBLISHING.md) Sections 2–4 remain explicitly preserved as the prerequisite checklist if a dedicated burner Steam account is ever added for opt-in Cloud Phase B:

### 1. Multi-Day (`>= 2–3` Consecutive Days) Hidden-Item Cloud Spike (`workshop-sandbox`)

**Test:** Follow [docs/WORKSHOP_PUBLISHING.md](../../../docs/WORKSHOP_PUBLISHING.md) Section 2 to create a separate hidden (`visibility: 2`) Steam Workshop test item (strictly separate from live Workshop items on account `76561198446171414`), provision GitHub Environment `workshop-sandbox` (`STEAM_SANDBOX_ITEM_ID`, `STEAM_USERNAME`, plus `STEAM_PASSWORD` + `STEAM_SHARED_SECRET` for `totp` or `STEAM_CONFIG_VDF` for `config_vdf`), trigger manual `workflow_dispatch` on `.github/workflows/workshop-spike.yml` (`edition`, `layout`, `auth_mode`), and optionally uncomment `# schedule:` / `#   - cron: "0 9 * * *"` for `>= 2–3` consecutive days (re-commenting afterward).
**Expected:**
- Day-1 receipt (`workshop-spike-receipt` artifact / `dist/receipts/workshop-spike-receipt.json`) confirms `ok: true`, `bootstrap_exit_code: 0`, `exit_code: 0`, `success_confirmed: true` (`Committing update...Success.`), and `publishedfileid_confirmed: true` (empirically confirming `13-RESEARCH.md` Assumption `A1` on Valve Linux `steamcmd_linux.tar.gz`), with zero secrets or raw tokens in `diagnostics` or Actions logs.
- `>= 2–3` consecutive daily runs succeed with zero headless auth token rot.
- Live Steam Community page for the hidden (`visibility: 2`) test item confirms **title**, **description**, **preview image**, and **visibility (`Hidden`)** were preserved untouched by the strict 4-key update VDF while **Change Notes** updated cleanly to plain text (`<= 8,000` bytes).
**Why human:** External live Steam Workshop authentication, rotating `ubuntu-latest` runner token durability, and Valve SteamCMD Linux stdout behavior cannot be executed or verified offline (`13-06-PLAN.md` `verification: backstop`, `D-12`).

### 2. ETS2 `1.62+` Clean Runtime Mounting (`game.log.txt`)

**Test:** Subscribe to the hidden (`visibility: 2`) test Workshop item in Steam, launch Euro Truck Simulator 2 (`1.62+`), enable ONLY the hidden test item in Mod Manager, load into the truck cabin, and inspect `game.log.txt` (see [docs/WORKSHOP_PUBLISHING.md](../../../docs/WORKSHOP_PUBLISHING.md) Section 3).
**Expected:** `0` `[unit]` errors and `0` `[mods]` errors in `game.log.txt` for the mounted hidden Workshop package (both `--layout dir` and, if evaluated, `--layout zip`).
**Why human:** Requires a live Steam Workshop subscription and local ETS2 `1.62+` client execution.

### 3. `SCS Workshop Uploader` (`421800`) GUI Re-Adoption After Backing Up `mod_items_data.sii`

**Test:** Following the safety callout in [docs/WORKSHOP_PUBLISHING.md](../../../docs/WORKSHOP_PUBLISHING.md) Section 3, **first back up `<Documents>\SCS Workshop Uploader\mod_items_data.sii` to `mod_items_data.sii.bak`** (protecting existing live Workshop item mappings on account `76561198446171414`), temporarily move/clear `mod_items_data.sii`, launch `SCS Workshop Uploader` (`421800`), verify it recognizes/re-adopts the hidden test item, then close `421800` and restore `mod_items_data.sii.bak`.
**Expected:** `SCS Workshop Uploader` (`421800`) re-adopts the hidden test item cleanly without creating a duplicate Workshop item, and restoring `mod_items_data.sii.bak` restores all existing live item mappings untouched.
**Why human:** Requires interactive desktop execution of Steam Tool `421800` against live Steam Cloud Workshop metadata.

---

### Gaps Summary

**Zero code, test, workflow, or documentation gaps found.** All 6 offline must-have groups (`PUB-01`, `PUB-02`, `PUB-03`, `PUB-04`, Wave 4 CLI/barrel/docs integration, and `PUB-05` workflow/runbook/security contracts), all 24 test-tier prohibitions, all 26 key links, and all offline quality gates (`ruff check`, `ruff format --check`, `basedpyright`, `ets2-realism audit taint --json`, 169 passing Phase 13 tests, 3 passing wheel packaging tests, and untouched `pyproject.toml`/`uv.lock`/`.github/workflows/phase-a-release.yml`) are verified green.

Overall status is **`passed`** (reconciled post-`13-UAT.md` `D-12`): the maintainer explicitly elected the zero-secret local Friday workflow to protect primary Steam account `76561198446171414` (no burner Steam account provisioned). The optional multi-day `workshop-sandbox` cloud spike, ETS2 `1.62+` `game.log.txt` hidden-item mount check, and `SCS Workshop Uploader` (`421800`) GUI re-adoption check remain explicitly deferred per `13-CONTEXT.md` `D-12` and serve as the prerequisite checklist only if opt-in Cloud Phase B is enabled later with a dedicated burner Steam account.

---

_Verified: 2026-12-20T18:12:00Z_
_Verifier: the agent (gsd-verifier)_
