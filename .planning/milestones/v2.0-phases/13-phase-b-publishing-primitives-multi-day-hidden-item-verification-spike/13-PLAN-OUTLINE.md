# Phase 13 Plan Outline — Phase B Publishing Primitives & Multi-Day Hidden-Item Verification Spike

**Phase:** `13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike`
**Mode:** Chunked outline (`fine` granularity, `TRACER_MODE=true`, `tdd_mode=true`, `security_enforcement=true` ASVS Level 2 / block on `medium`, `REVERSIBILITY_GATES=true`)
**Plans:** 6 plans across 5 waves
**Requirements:** `PUB-01`, `PUB-02`, `PUB-03`, `PUB-04`, `PUB-05` (100% covered)
**Locked Decisions:** `D-01`..`D-12` (100% covered)
**Zero New PyPI Dependencies:** `pyproject.toml` and `uv.lock` remain strictly untouched across all 6 plans.
**AST DAG Wall Preserved:** `src/ets2_realism/publish/` never imports `fetch/`, `merge/`, `audit/`, `cli/`, `httpx`, or `openpyxl` (verified by `tests/test_cli_scaffold.py`).

## Plan Matrix

| Plan ID | Objective | Wave | Depends On | Requirements |
|---------|-----------|------|-----------|-------------|
| 13-01 | Implement zero-dependency Steam Guard 5-char TOTP (`publish/totp.py`) and strict 4-key update VDF, `<= 8,000`-byte plain-text changenote, and `--layout dir|zip` Workshop staging (`publish/vdf.py`) | 1 | none | PUB-01 |
| 13-02 | Implement DAG-clean Core-vs-Extended anomaly gate (`publish/gate.py`) with seeded-source fallback exclusion, validator error/warning blocking, and `0`/`2`/`1` verdict mapping | 1 | none | PUB-03 |
| 13-03 | Implement dual-mode sanitized SteamCMD runner (`publish/steamcmd.py`) with post-bootstrap `+quit`-before-TOTP flow, isolated `0700` `HOME` `config_vdf`, `0600` shredded `+runscript`, secret scrubbing, and `Success.` + `publishedfileid` proof | 2 | 13-01 | PUB-02 |
| 13-04 | Decouple `EditionReleaseResult.candidate_state` (`publish/release.py`) and implement selective per-edition `finalize_published_ledger()` (`publish/ledger.py`) for idempotent partial-publish recovery | 3 | 13-02, 13-03 | PUB-04 |
| 13-05 | Wire `publish/__init__.py` barrel, sanitized receipt step summary (`publish/workflow_summary.py`), and 4 new `cli/publish_cmd.py` subcommands (`gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`) plus `format-summary --mode receipt-summary` | 4 | 13-01, 13-02, 13-03, 13-04 | PUB-01, PUB-02, PUB-03, PUB-04 |
| 13-06 | Author dormant 2-job secret-isolated `.github/workflows/workshop-spike.yml` (`workshop-sandbox`), local+spike runbook `docs/WORKSHOP_PUBLISHING.md`, and extend `tests/test_publish_workflow.py` contract guards | 5 | 13-05 | PUB-05 |

## Wave File-Ownership Verification

- **Wave 1 (`13-01`, `13-02`):** Strictly disjoint `files_modified` (`totp.py`, `vdf.py`, `tests/test_publish_steamcmd.py` vs `gate.py`, `tests/test_publish_gate.py`). Zero overlap.
- **Wave 2 (`13-03`):** Single plan (`steamcmd.py`, `tests/test_publish_steamcmd.py`).
- **Wave 3 (`13-04`):** Single plan (`release.py`, `ledger.py`, `tests/test_publish_gate.py`, `tests/test_publish_release.py`).
- **Wave 4 (`13-05`):** Single plan (`workflow_summary.py`, `__init__.py`, `cli/publish_cmd.py`, `tests/test_publish_steamcmd.py`, `tests/test_publish_gate.py`).
- **Wave 5 (`13-06`):** Single plan (`.github/workflows/workshop-spike.yml`, `docs/WORKSHOP_PUBLISHING.md`, `tests/test_publish_workflow.py`).

## Acyclic Module Import Graph (`src/ets2_realism/publish/`)

To prevent circular imports between `publish/ledger.py` and `publish/release.py` (which already imports `publish/ledger.py`), single-plan authors MUST preserve this strict internal DAG:

- `totp.py` -> stdlib + `pydantic`
- `vdf.py` -> stdlib + `pydantic` + `package/builder.py` (`write_deterministic_zip`) + `validate/workshop.py` (`validate_workshop_package`) + `registry/models.py` (`Season`)
- `steamcmd.py` -> stdlib + `pydantic` + `publish/totp.py` + `publish/vdf.py` + `registry/models.py` (`Season`)
- `ledger.py` -> stdlib + `pydantic` + `registry/models.py` (`Season`) + `publish/steamcmd.py` (`SteamCmdPublishReceipt`) — accepts `candidate_states: Mapping[Season, PublishedEditionState]` + `changed_editions` + `snapshot_changed_editions` + `receipts` (never imports `publish/release.py`)
- `release.py` -> `publish/ledger.py` + `publish/changelog.py` + `package/` + `registry/` + `validate/`
- `workflow_summary.py` -> stdlib + `normalize/currencies.py` + `publish/release.py` + `publish/steamcmd.py`
- `gate.py` -> stdlib + `pydantic` + `normalize/currencies.py` + `normalize/fuel.py` + `normalize/lockfile.py` + `validate/models.py` + `publish/workflow_summary.py` (`load_fetch_summary_json`) + `publish/release.py` (`PhaseAReleaseSummary`, optional)

## Plan Specifications

### Plan `13-01` — Steam Guard TOTP & Strict 4-Key VDF / Workshop Staging Primitives

- **Wave:** `1` | **Depends On:** `none` | **Requirements:** `PUB-01`
- **Plan Type:** `tdd` | **Autonomous:** `true`
- **Files Modified (`files_modified`):**
  - `src/ets2_realism/publish/totp.py` *(new)*
  - `src/ets2_realism/publish/vdf.py` *(new)*
  - `tests/test_publish_steamcmd.py` *(new — Wave 0 scaffold + PUB-01 suite)*
- **Locked Decisions Owned:** `D-01`, `D-02` (TOTP primitive + `<5s` 30s window guard), `D-04`, `D-05`, `D-06`
- **Threat-ID Range:** `T-13-01`..`T-13-05` (+ reserved `T-13-SC`)
  - `T-13-01`: Secret disclosure via `ValueError` messages in `decode_shared_secret()` (never echo secret bytes/base64)
  - `T-13-02`: Workshop metadata overwrite or duplicate item creation (enforce strict 4-key VDF, reject `publishedfileid <= 0`, forbid `title`/`description`/`previewfile`/`visibility`)
  - `T-13-03`: Workshop `.vdf` payload contamination / SCS `00003` (`assert_vdf_outside_contentfolder()` rejects `vdf_path` inside `contentfolder`)
  - `T-13-04`: KeyValues VDF control-character / quote / backslash injection (`escape_vdf_value()` rejects non-LF control chars `U+0000`–`U+001F`/`U+007F`, escapes `\` and `"`, preserves clean literal LF)
  - `T-13-05`: Symlink / directory-junction traversal during `--layout dir|zip` staging (reject symlinks/junctions and re-run `validate_workshop_package()` on staged `contentfolder` before emitting VDF)
- **Edge-Probe Categories Owned (`PUB-01` — 4/4):**
  - `empty`: empty/whitespace `STEAM_SHARED_SECRET`, empty/whitespace changenote, empty staging dir, `publishedfileid == 0` / negative IDs
  - `encoding`: UTF-8 no-BOM LF `.vdf` bytes, multi-byte UTF-8 (`—`, `ö`, non-ASCII) byte-accurate `<= 8,000` truncation on real 56.8 KB `CHANGELOG_SUMMER.md`, Windows backslash escaping, non-LF control-char rejection
  - `idempotency`: byte-identical `.vdf` and `universal.zip` (`write_deterministic_zip`) across repeated `prepare_steamcmd_upload()` calls
  - `concurrency`: injectable `clock`/`sleeper` verifying `<5s` boundary wait and isolated target staging directories with zero shared global mutable state
- **Assumption Delta Ownership:** Owns `<assumption_delta_decision>` for **staging layout pluralization** (`--layout dir` default `versions.sii + universal/` matching `421800` + optional `--layout zip` `versions.sii + universal.zip`, both verified by `validate_workshop_package()`, per `D-04`).
- **Tracer-First Leading Slice:** `type="tracer"` task wiring one end-to-end offline path from a cloned Core `summer` Workshop directory + real `CHANGELOG_SUMMER.md` through `prepare_steamcmd_upload()` (`--layout dir`) -> `validate_workshop_package()` -> strict 4-key `workshop.vdf` + `mint_steam_totp()` verified by automated pytest before expanding to `--layout zip`, edge-case rejection matrix, and TOTP known vectors / boundary guard.

---

### Plan `13-02` — Core-vs-Extended Anomaly Gate (`publish/gate.py`)

- **Wave:** `1` | **Depends On:** `none` | **Requirements:** `PUB-03`
- **Plan Type:** `tdd` | **Autonomous:** `true`
- **Files Modified (`files_modified`):**
  - `src/ets2_realism/publish/gate.py` *(new)*
  - `tests/test_publish_gate.py` *(new — Wave 0 scaffold + PUB-03 suite)*
- **Locked Decisions Owned:** `D-07`, `D-08` (domain verdict / exit-code mapping)
- **Threat-ID Range:** `T-13-06`..`T-13-09` (+ reserved `T-13-SC`)
  - `T-13-06`: Fail-closed malformed/corrupt JSON handling on `fetch_summary.json`, `ValidationReport` JSONs, optional `prices.lock.json`, and optional `release_summary.json` (never silently allow on parse/type error; strict int-vs-bool checks)
  - `T-13-07`: Core-36 feed outage / `±25%` price-spike / Core FX error misclassification allowing corrupted prices to publish
  - `T-13-08`: Validator error/warning or license-taint bypass (block on any `00001`–`00010`, `WARN 00001`/`00002`, `ETS2R-INV-LICENSE-TAINT`, `not report.ok`, `error_count > 0`, `warning_count > 0`, or non-empty `issues`)
  - `T-13-09`: AST DAG isolation wall regression (`publish/gate.py` must load `fetch_summary.json` via `load_fetch_summary_json()` with zero `ets2_realism.fetch` imports)
- **Edge-Probe Categories Owned (`PUB-03` — 2/2):**
  - `boundary`: exact Core-36 runtime fallback threshold (`6` allowed vs `7` blocked; committed `state/prices.lock.json` with 7 seeded Core entries excluded via `SEEDED_LOCKFILE_SOURCES` -> allowed), `0` vs `1` validator warnings, `eu_tier1_feeds_succeeded == 0` vs `1`, EC WOB failed + `fionnhughes_ec_wob` recovered (allow) vs both failed (block)
  - `precision`: exact `VANILLA_36_ISO2S` vs non-Core ISO-2 and `CORE_REFERENCE_FX_RATES` vs `EXTENDED_GLOBAL_CURRENCIES` scope discrimination, strict `bool` rejection inside integer JSON fields, benign `stale_tier3_curated` & `extended_fx_alerts` recorded as informational warnings without blocking
- **Tracer-First Leading Slice:** `type="tracer"` task wiring `evaluate_publish_anomaly_gate()` end-to-end against real committed `state/prices.lock.json`, a clean `fetch_summary.json`, and a clean `ValidationReport` (returning `allow=True`, exit code `0`), verified alongside `tests/test_cli_scaffold.py` AST DAG check before expanding to the full Core-vs-Extended block/allow matrix.

---

### Plan `13-03` — Dual-Mode Sanitized SteamCMD Runner (`publish/steamcmd.py`)

- **Wave:** `2` | **Depends On:** `13-01` | **Requirements:** `PUB-02`
- **Plan Type:** `tdd` | **Autonomous:** `true`
- **Files Modified (`files_modified`):**
  - `src/ets2_realism/publish/steamcmd.py` *(new)*
  - `tests/test_publish_steamcmd.py` *(extended with PUB-02 mocked-subprocess runner, scrubbing, shredding, and receipt tests)*
- **Locked Decisions Owned:** `D-01`, `D-02` (dual-mode `totp` + `config_vdf` runner + zero blind auth retries), `D-03`
- **Threat-ID Range:** `T-13-10`..`T-13-15` (+ reserved `T-13-SC`)
  - `T-13-10`: Public CI log / receipt secret exfiltration (`scrub_steamcmd_output()` strips password, shared secret, username, dynamic TOTP code, `ConnectCache` values, and hex tokens `>=32` chars; allowlisted diagnostics only; never reads `~/Steam/logs/*`)
  - `T-13-11`: `+runscript` command injection (reject `\r`, `\n`, `\x00`, and `"` in credentials and paths before formatting `@ShutdownOnFailedCommand 1` / `@NoPromptForPassword 1` runscript)
  - `T-13-12`: Residual temp secret files on error/crash (create `0600` `+runscript` inside `$RUNNER_TEMP` or OS tempdir; zero-overwrite `b"\x00" * size` + `flush()` before `unlink()` in `finally:`; guard POSIX `0o600` mode check with `os.name == "posix"` plus mock `chmod` verification on Windows)
  - `T-13-13`: Overwriting maintainer's local `~/.local/share/Steam/config/config.vdf` (for `config_vdf` mode, write `0600` `config.vdf` strictly inside an isolated `0700` temp `HOME`/`XDG_DATA_HOME`, pass via subprocess `env`, and zero-overwrite + `rmtree` in `finally:`)
  - `T-13-14`: Silent upload failure / false-positive receipt (`ok=True` iff `exit_code == 0` AND explicit `Success.` AND zero `ERROR!`/`FAILED (` AND exact `publishedfileid` confirmation in non-command-echo stdout AND post-run VDF `"publishedfileid"` parity)
  - `T-13-15`: Steam Guard rate-limit lockout from blind retry loops (fail immediately with sanitized auth-failure classification on `Invalid Login Auth Code`, `Access Denied`, `Rate Limit Exceeded`, or `Cached credentials not found`)
- **Edge-Probe Categories Owned (`PUB-02` — 3/3):**
  - `adjacency`: single-line `Committing update...Success.` matching, adjacent secrets/tokens in combined stdout/stderr lines, TOTP window adjacency right before `login`
  - `empty`: empty stdout/stderr with `exit_code == 0` MUST yield `ok=False`, empty/invalid base64 `STEAM_CONFIG_VDF`, missing `username`/`password`
  - `ordering`: strict call ordering verified via mocked runner trace — (1) `steamcmd +quit` bootstrap executes BEFORE `mint_steam_totp()` and `on_dynamic_secret(code)` callback, (2) `+runscript` runs upload, (3) `finally:` zero-overwrites BEFORE `unlink()` even on `subprocess.TimeoutExpired` / `OSError`
- **Assumption Delta Ownership:** Owns `<assumption_delta_decision>` for **dual-mode auth pluralization** (`totp` primary post-bootstrap 5-char TOTP + `config_vdf` fallback via isolated `0700` temp `HOME` `STEAM_CONFIG_VDF`, per `D-02`, and documents empirical assumption `A1` on Linux `steamcmd` stdout `publishedfileid` echo).
- **Tracer-First Leading Slice:** `type="tracer"` task wiring `run_steamcmd_publish()` end-to-end in `totp` mode with an injectable fake `SubprocessRunner` proving `+quit` bootstrap -> TOTP mint + `on_dynamic_secret` callback -> `0600` `+runscript` -> zero-overwrite + unlink in `finally:` -> scrubbed `SteamCmdPublishReceipt(ok=True)`, before expanding to `config_vdf` isolated `HOME`, secret-scrubbing matrix, auth-failure non-retry classification, and post-run VDF mismatch rejection.

---

### Plan `13-04` — Selective Per-Edition Ledger Finalization (`publish/release.py` & `publish/ledger.py`)

- **Wave:** `3` | **Depends On:** `13-02`, `13-03` | **Requirements:** `PUB-04`
- **Plan Type:** `tdd` | **Autonomous:** `true`
- **Files Modified (`files_modified`):**
  - `src/ets2_realism/publish/release.py` *(modified — add backward-compatible `candidate_state: PublishedEditionState | None = None` to `EditionReleaseResult`)*
  - `src/ets2_realism/publish/ledger.py` *(modified — add `LedgerFinalizationResult`, atomic ledger write, and `finalize_published_ledger()`)*
  - `tests/test_publish_gate.py` *(extended with `finalize_published_ledger()` unit/partial-publish/changelog-promotion tests)*
  - `tests/test_publish_release.py` *(extended to verify `candidate_state` populated regardless of `write_state` while keeping `publish release --write-state` backward-compatible)*
- **Locked Decisions Owned:** `D-09` (backward-compatible `publish release --write-state` + decoupled selective `finalize-ledger` domain engine)
- **Threat-ID Range:** `T-13-16`..`T-13-19` (+ reserved `T-13-SC`)
  - `T-13-16`: Partial-publish ledger skew (never advance an edition whose receipt has `ok=False` or whose receipt is missing when `changed=True`)
  - `T-13-17`: Stale or cross-edition receipt replay (cross-check `receipt.payload_sha256` and `receipt.package_version` against candidate state whenever present on the receipt; reject mismatches with `ValueError`)
  - `T-13-18`: Duplicate receipt ambiguity (strictly reject multiple receipts targeting the same edition)
  - `T-13-19`: Partial/corrupt `state/published.json` write on interruption (atomic `tempfile` + `os.replace` preserving `schema_version: 1`, UTF-8 no-BOM LF sorted JSON, and clean `.tmp` cleanup in `except BaseException`)
- **Edge-Probe Categories Owned (`PUB-04` — 4/4):**
  - `adjacency`: Summer `ok=True` + Winter `ok=False` (or missing) advances ONLY Summer and promotes ONLY `CHANGELOG_SUMMER.md`; `changed=False` + `snapshot_changed=True` advances ONLY `snapshot_sha256` preserving `package_version`/`payload_sha256`
  - `empty`: zero receipts provided (no-op preserving existing ledger), empty initial `PublishedLedger(editions={})`, missing `candidate_state` rejected cleanly
  - `ordering`: `[winter, summer]` vs `[summer, winter]` receipt order produces byte-identical `state/published.json`; duplicate edition receipts rejected
  - `concurrency`: crash-safe atomic write (`os.replace`) for `state/published.json` and selective changelog promotion with zero leftover temp files on error
- **Tracer-First Leading Slice:** `type="tracer"` task populating `EditionReleaseResult.candidate_state` in `run_phase_a_release(write_state=False)` and piping it with a Summer-only `ok=True` `SteamCmdPublishReceipt` into `finalize_published_ledger()` so `state/published.json` advances strictly for `summer` while leaving `winter` untouched, before expanding to idempotent retry, stale/duplicate receipt rejection, `snapshot_changed`-only handling, and selective changelog promotion.

---

### Plan `13-05` — Publish Barrel, Sanitized Receipt Step Summary & 4 CLI Subcommands

- **Wave:** `4` | **Depends On:** `13-01`, `13-02`, `13-03`, `13-04` | **Requirements:** `PUB-01`, `PUB-02`, `PUB-03`, `PUB-04`
- **Plan Type:** `tdd` | **Autonomous:** `true`
- **Files Modified (`files_modified`):**
  - `src/ets2_realism/publish/workflow_summary.py` *(modified — add `render_publish_receipt_step_summary_markdown()`)*
  - `src/ets2_realism/publish/__init__.py` *(modified — `RUF022`-sorted re-exports of all Phase 13 public models & functions)*
  - `src/ets2_realism/cli/publish_cmd.py` *(modified — register `gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`, and extend `format-summary --mode receipt-summary`)*
  - `tests/test_publish_steamcmd.py` *(extended with end-to-end CLI tests for `steamcmd-prep` and `steamcmd-run` including `::add-mask::` under `GITHUB_ACTIONS=true`)*
  - `tests/test_publish_gate.py` *(extended with end-to-end CLI tests for `gate` `0`/`2`/`1`, `finalize-ledger`, and `format-summary --mode receipt-summary`)*
- **Locked Decisions Owned:** `D-01`, `D-02`, `D-03` (`::add-mask::` CLI callback), `D-04`, `D-08` (CLI `0`/`2`/`1` + `--json`/`--out`), `D-09` (all 4 CLI subcommands + backward-compatible `release` & `format-summary`)
- **Threat-ID Range:** `T-13-20`..`T-13-23` (+ reserved `T-13-SC`)
  - `T-13-20`: Unmasked dynamic TOTP leak in GitHub Actions logs (`steamcmd-run` wires flushed `::add-mask::<code>\n` callback when `GITHUB_ACTIONS=true`, while keeping domain modules free of `print()`/`logging`)
  - `T-13-21`: Credential exposure via CLI argv (`steamcmd-run` reads `STEAM_USERNAME`, `STEAM_PASSWORD`, `STEAM_SHARED_SECRET`, `STEAM_CONFIG_VDF` strictly from environment variables — never exposes password/secret CLI flags)
  - `T-13-22`: Markdown/control-character injection into `$GITHUB_STEP_SUMMARY` (`render_publish_receipt_step_summary_markdown()` passes all dynamic fields through `_sanitize_markdown_inline()`)
  - `T-13-23`: Silent policy bypass on wrong CLI exit code (`publish gate` strictly returns `0` allow / `2` blocked / `1` error; `publish steamcmd-run` returns `0` iff `receipt.ok` else `1` while still writing sanitized `--receipt-out` JSON)
- **Edge-Probe Categories Owned:** Exercises CLI boundary integration of `PUB-01`..`PUB-04` (including `--out`/`--append` inode preservation, `--json` output, missing env vars, and `tests/test_workflow_summary.py` `__all__` alphabetical sort check).
- **Tracer-First Leading Slice:** `type="tracer"` task updating `publish/__init__.py` + `workflow_summary.py` and wiring `ets2-realism publish gate` (`0`/`2`/`1`) + `format-summary --mode receipt-summary` via `main([...])`, before expanding to `steamcmd-prep` / `steamcmd-run` (with `::add-mask::` callback) and `finalize-ledger` CLI handlers.

---

### Plan `13-06` — Dormant 2-Job `workshop-spike.yml`, Runbook `docs/WORKSHOP_PUBLISHING.md` & Workflow Contract Tests

- **Wave:** `5` | **Depends On:** `13-05` | **Requirements:** `PUB-05`
- **Plan Type:** `execute` | **Autonomous:** `true` *(per `D-12`, live multi-day empirical spike execution on `ubuntu-latest` + ETS2 `1.62+` `game.log.txt` + `421800` re-adoption is maintainer-gated and optional until `workshop-sandbox` is provisioned; Phase 13 completion passes all offline gates, and Phase 14 live cutover remains hard-gated on empirical spike PASS or local-only choice)*
- **Files Modified (`files_modified`):**
  - `.github/workflows/workshop-spike.yml` *(new — dormant 2-job secret-isolated hidden-item verification workflow)*
  - `docs/WORKSHOP_PUBLISHING.md` *(new — local Friday upload guide, optional `workshop-sandbox` spike setup, ETS2 `1.62+` `game.log.txt` & `mod_items_data.sii` backup + `421800` re-adoption checklist, Phase 14 cutover gate)*
  - `tests/test_publish_workflow.py` *(modified — add `workshop-spike.yml` to read-only universal guards + dedicated job-level secret-isolation, dormant-cron, native-SteamCMD, and `docs/WORKSHOP_PUBLISHING.md` contract assertions)*
- **Locked Decisions Owned:** `D-01`, `D-10`, `D-11`, `D-12`
- **Threat-ID Range:** `T-13-24`..`T-13-28` (+ reserved `T-13-SC`)
  - `T-13-24`: Untrusted PR secret theft (forbid `pull_request`/`pull_request_target`; scope Steam secrets strictly to `environment: workshop-sandbox` inside `publish-sandbox`; `build-and-validate` has zero Steam secret or SteamCMD references)
  - `T-13-25`: Shell injection / inline Python bypass in workflow YAML (zero `${{ }}` inside any `run:` block — pass all inputs/secrets through `env:`; zero inline `python -c`/heredocs; invoke only `uv run --offline ets2-realism ...`)
  - `T-13-26`: CI supply-chain tampering (all 4 Actions pinned to verified 40-char commit SHAs including `actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4`; Valve native `https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz` + `lib32gcc-s1` only; zero third-party SteamCMD Actions or Docker)
  - `T-13-27`: Session/secret artifact exfiltration (zero `set -x`; never `cat ~/Steam/logs/*`; upload ONLY `dist/receipts/workshop-spike-receipt.json` with `if: always()`, never `$HOME/Steam`, `$RUNNER_TEMP`, or `workshop.vdf`)
  - `T-13-28`: Unintended repository mutation or live Workshop item / `mod_items_data.sii` loss (`permissions: { contents: read }`, `persist-credentials: false` on both jobs, zero `git add`/`commit`/`push`, dormant commented-out cron, explicit runbook warnings protecting `76561198446171414` live items and requiring `mod_items_data.sii` backup before clearing)
- **Edge-Probe Categories Owned (`PUB-05` — 4/4):**
  - `adjacency`: strict 2-job secret boundary (`build-and-validate` vs `publish-sandbox`), commented-out `# schedule:` cron adjacent to active `workflow_dispatch:`
  - `empty`: dormant default state (zero scheduled runs while `workshop-sandbox` is unconfigured; zero-secret local Friday upload documented first in `docs/WORKSHOP_PUBLISHING.md`)
  - `encoding`: strict UTF-8 no-BOM LF on `.github/workflows/workshop-spike.yml` and `docs/WORKSHOP_PUBLISHING.md`; zero license taint (`ets2-realism audit taint`)
  - `ordering`: verified 2-job execution order (`build-and-validate` -> `publish-sandbox`: checkout -> setup-uv -> download-artifact -> re-validate workshop + taint -> download native `steamcmd_linux.tar.gz` -> `steamcmd-prep` -> `steamcmd-run` [runs `+quit` before TOTP internally] -> `format-summary --mode receipt-summary` -> upload receipt JSON `if: always()`)
- **Tracer-First Leading Slice:** `type="tracer"` task authoring `.github/workflows/workshop-spike.yml` (UTF-8 no-BOM LF, 2-job secret-isolated, all 4 Actions pinned to 40-char SHAs, dormant cron) and passing the existing universal scanner in `tests/test_publish_workflow.py` immediately, before expanding to dedicated `workshop-spike.yml` job-isolation contract tests, `docs/WORKSHOP_PUBLISHING.md`, and the full Phase 13 offline gate (`ruff check`, `ruff format --check`, `basedpyright`, `pytest --cov=ets2_realism --cov-fail-under=85`, `ets2-realism audit taint`, `git diff uv.lock` empty).

## Multi-Source Coverage Audit

| Source | Items Audited | Coverage | Gaps |
|--------|---------------|----------|------|
| **ROADMAP Goal & Success Criteria** | 5 success criteria (`PUB-01`..`PUB-05`, offline primitives + opt-in multi-day spike infrastructure) | 5/5 COVERED (`13-01`..`13-06`) | 0 |
| **REQUIREMENTS (`PUB-01`..`PUB-05`)** | `PUB-01`, `PUB-02`, `PUB-03`, `PUB-04`, `PUB-05` | 5/5 COVERED | 0 |
| **CONTEXT Locked Decisions (`D-01`..`D-12`)** | `D-01` through `D-12` | 12/12 COVERED | 0 |
| **RESEARCH Pitfalls & Verified Contracts** | 7 pitfalls (`prices.lock.json` 7 seeded Core entries, 56.8 KB changenote, `Committing update...Success.`, `candidate_state`, isolated `0700` `HOME`, universal workflow scanner + verified `download-artifact` SHA, Windows `chmod` guard) | 7/7 COVERED | 0 |
| **Edge-Probe Categories (`PUB-01`..`PUB-05`)** | 17 categories (`4 + 3 + 2 + 4 + 4`) | 17/17 COVERED | 0 |
| **Threat-ID Partitioning (`T-13-NN`)** | `T-13-01`..`T-13-28` (+ reserved `T-13-SC` per plan) | 6 disjoint ranges | 0 collisions |

## OUTLINE COMPLETE
