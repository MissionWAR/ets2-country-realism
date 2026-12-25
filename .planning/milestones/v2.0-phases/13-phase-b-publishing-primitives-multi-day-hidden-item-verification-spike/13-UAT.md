---
status: complete
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
source: [13-VERIFICATION.md, 13-01-SUMMARY.md, 13-02-SUMMARY.md, 13-03-SUMMARY.md, 13-04-SUMMARY.md, 13-05-SUMMARY.md, 13-06-SUMMARY.md]
started: 2026-12-20T18:15:00Z
updated: 2026-12-20T20:33:33.247Z
---

## Current Test

[testing complete]

## Tests

### 1. Optional maintainer-gated multi-day (>= 2-3 consecutive days) hidden-item (`visibility: 2`) cloud spike via `.github/workflows/workshop-spike.yml` (`environment: workshop-sandbox`) — OR explicit D-12 decision to stay on the zero-secret local Friday upload workflow
expected: If executing the cloud spike prior to Phase 14: Day-1 run confirms Valve Linux `steamcmd_linux.tar.gz` stdout format (`Committing update...Success.` + non-command-echo `publishedfileid` parity per Assumption A1); >= 2-3 consecutive daily runs succeed with zero auth token rot and zero secret leakage in logs/receipts (`dist/receipts/workshop-spike-receipt.json` has `ok: true`); and the hidden (`visibility: 2`) Steam Workshop item's title, description, preview artwork, and visibility remain untouched by the strict 4-key update VDF. Alternatively, per D-12, maintainer may explicitly elect to remain local-only without configuring cloud secrets.
result: pass
notes: "Maintainer explicitly elected local-only per D-12 (no burner Steam account; protecting primary 10-year-old Steam account 76561198446171414). Cloud workshop-spike.yml remains dormant/opt-in for contributors."

### 2. ETS2 1.62+ runtime loading check of the subscribed hidden (`visibility: 2`) test Workshop item (required prior to Phase 14 cutover if cloud publishing is pursued)
expected: Subscribing to the hidden test item in Steam, enabling it in ETS2 1.62+ Mod Manager, and loading into the truck cabin produces 0 `[unit]` errors and 0 `[mods]` errors in `game.log.txt`.
result: skipped
reason: "Deferred follow-up: Maintainer elected local-only per D-12 (no burner Steam account; optional cloud workshop-sandbox spike deferred unless a dedicated bot account is added later)"

### 3. SCS Workshop Uploader (`421800`) GUI re-adoption check after backing up `<Documents>\SCS Workshop Uploader\mod_items_data.sii` (required prior to Phase 14 cutover if cloud publishing is pursued)
expected: After backing up `mod_items_data.sii` to `mod_items_data.sii.bak` (protecting live Workshop mappings on account `76561198446171414`), temporarily clearing `mod_items_data.sii`, and launching SCS Workshop Uploader (`421800`), the GUI cleanly re-adopts the hidden test item without creating a duplicate item, and restoring `mod_items_data.sii.bak` restores all existing live item mappings.
result: skipped
reason: "Deferred follow-up: Maintainer elected local-only per D-12 (no burner Steam account; optional cloud workshop-sandbox spike deferred unless a dedicated bot account is added later)"

### 4. Zero-dependency Python 3.12 stdlib 5-char Steam Guard HMAC-SHA1 TOTP generator with <5s 30s boundary guard, injectable clock/sleeper, and secret-safe ValueError handling
expected: Zero-dependency Python 3.12 stdlib 5-char Steam Guard HMAC-SHA1 TOTP generator with <5s 30s boundary guard, injectable clock/sleeper, and secret-safe ValueError handling
result: pass
source: automated
coverage_id: 13-01-D1

### 5. Strict 4-key Steamworks update VDF writer (appid 227300, publishedfileid > 0, contentfolder, changenote; omitting title/description/previewfile/visibility) strictly outside contentfolder with <= 8,000 UTF-8-byte plain-text changenote truncation
expected: Strict 4-key Steamworks update VDF writer (appid 227300, publishedfileid > 0, contentfolder, changenote; omitting title/description/previewfile/visibility) strictly outside contentfolder with <= 8,000 UTF-8-byte plain-text changenote truncation
result: pass
source: automated
coverage_id: 13-01-D2

### 6. Dual-layout (--layout dir|zip) deterministic Workshop staging with symlink/junction guards, Offline SCS Validator re-verification, concurrency isolation, AST DAG compliance, and zero new PyPI dependencies
expected: Dual-layout (--layout dir|zip) deterministic Workshop staging with symlink/junction guards, Offline SCS Validator re-verification, concurrency isolation, AST DAG compliance, and zero new PyPI dependencies
result: pass
source: automated
coverage_id: 13-01-D3

### 7. AST-DAG-clean Core-vs-Extended anomaly gate passes real committed state/prices.lock.json (7 permanently seeded Core entries excluded) with clean fetch_summary.json and ValidationReport JSON while maintaining zero fetch/ imports
expected: AST-DAG-clean Core-vs-Extended anomaly gate passes real committed state/prices.lock.json (7 permanently seeded Core entries excluded) with clean fetch_summary.json and ValidationReport JSON while maintaining zero fetch/ imports
result: pass
source: automated
coverage_id: 13-02-D1

### 8. Exact Core-vs-Extended blocking and allow boundary matrix: 6 vs 7 runtime Core fallbacks, fetch ok=False, EU Tier 1 zero-feed outage, EC WOB recovery vs unrecovered outage, Core price-spike/bounds/EL/UK aliases, Core FX errors, and benign Extended/Tier 3 informational warnings
expected: Exact Core-vs-Extended blocking and allow boundary matrix: 6 vs 7 runtime Core fallbacks, fetch ok=False, EU Tier 1 zero-feed outage, EC WOB recovery vs unrecovered outage, Core price-spike/bounds/EL/UK aliases, Core FX errors, and benign Extended/Tier 3 informational warnings
result: pass
source: automated
coverage_id: 13-02-D2

### 9. Offline SCS Validator blocking (empty reports, 00001-00010, WARN 00001/00002, ETS2R-INV-LICENSE-TAINT, inconsistent reports, release_summary validation_ok=False), fail-closed BOM/corrupt/bool-for-int/negative-int rejection, and deterministic text/JSON serialization
expected: Offline SCS Validator blocking (empty reports, 00001-00010, WARN 00001/00002, ETS2R-INV-LICENSE-TAINT, inconsistent reports, release_summary validation_ok=False), fail-closed BOM/corrupt/bool-for-int/negative-int rejection, and deterministic text/JSON serialization
result: pass
source: automated
coverage_id: 13-02-D3

### 10. Post-bootstrap `+quit`-before-TOTP ordering, `0600` shredded `+runscript` with `@ShutdownOnFailedCommand 1` / `@NoPromptForPassword 1`, and scrubbed `SteamCmdPublishReceipt` wired to `publish/totp.py` and `publish/vdf.py`
expected: Post-bootstrap `+quit`-before-TOTP ordering, `0600` shredded `+runscript` with `@ShutdownOnFailedCommand 1` / `@NoPromptForPassword 1`, and scrubbed `SteamCmdPublishReceipt` wired to `publish/totp.py` and `publish/vdf.py`
result: pass
source: automated
coverage_id: 13-03-D1

### 11. Isolated `0700` temp `HOME`/`XDG_DATA_HOME` `config_vdf` fallback leaving real `HOME` untouched, zero-byte shredding before `unlink()` on `TimeoutExpired`/`OSError`, `0600` chmod + `$RUNNER_TEMP` default, runscript injection rejection, and longest-first secret/ConnectCache/login/>=32-hex scrubbing + allowlisted diagnostics
expected: Isolated `0700` temp `HOME`/`XDG_DATA_HOME` `config_vdf` fallback leaving real `HOME` untouched, zero-byte shredding before `unlink()` on `TimeoutExpired`/`OSError`, `0600` chmod + `$RUNNER_TEMP` default, runscript injection rejection, and longest-first secret/ConnectCache/login/>=32-hex scrubbing + allowlisted diagnostics
result: pass
source: automated
coverage_id: 13-03-D2

### 12. Strict `Success.` (including single-line `Committing update...Success.`), empty/error rejection, non-command-echo `publishedfileid` and post-run VDF parity proof, bootstrap failure abort, non-retry auth-failure classification across all 4 Steam auth errors, AST DAG isolation, zero `print()`/`logging`, and zero PyPI dependency changes
expected: Strict `Success.` (including single-line `Committing update...Success.`), empty/error rejection, non-command-echo `publishedfileid` and post-run VDF parity proof, bootstrap failure abort, non-retry auth-failure classification across all 4 Steam auth errors, AST DAG isolation, zero `print()`/`logging`, and zero PyPI dependency changes
result: pass
source: automated
coverage_id: 13-03-D3

### 13. Backward-compatible `EditionReleaseResult.candidate_state` populated by `run_phase_a_release()` for both editions regardless of `write_state` and round-tripping through `dist/release_summary.json`
expected: Backward-compatible `EditionReleaseResult.candidate_state` populated by `run_phase_a_release()` for both editions regardless of `write_state` and round-tripping through `dist/release_summary.json`
result: pass
source: automated
coverage_id: 13-04-D1

### 14. Selective per-edition `finalize_published_ledger()` handling partial-publish recovery, idempotent retry, `snapshot_changed`-only Core updates, empty/missing-candidate/arg guards, canonical receipt-order invariance, and duplicate/stale/cross-edition receipt rejection
expected: Selective per-edition `finalize_published_ledger()` handling partial-publish recovery, idempotent retry, `snapshot_changed`-only Core updates, empty/missing-candidate/arg guards, canonical receipt-order invariance, and duplicate/stale/cross-edition receipt rejection
result: pass
source: automated
coverage_id: 13-04-D2

### 15. Crash-safe atomic `write_published_ledger()` and selective `CHANGELOG_{EDITION}.md` promotion (pre-validating missing/symlinked sources, zero `.tmp` leftovers on `OSError`/`KeyboardInterrupt`), acyclic `publish/ledger.py` imports, AST DAG walls, and zero new PyPI dependencies
expected: Crash-safe atomic `write_published_ledger()` and selective `CHANGELOG_{EDITION}.md` promotion (pre-validating missing/symlinked sources, zero `.tmp` leftovers on `OSError`/`KeyboardInterrupt`), acyclic `publish/ledger.py` imports, AST DAG walls, and zero new PyPI dependencies
result: pass
source: automated
coverage_id: 13-04-D3

### 16. Sanitized `render_publish_receipt_step_summary_markdown()`, 82-export `RUF022`-sorted `publish/__init__.py` barrel, `publish gate` (`0`/`2`/`1`) CLI, and `publish format-summary --mode receipt-summary` (`--out`/`--append` inode preservation & injection neutralization)
expected: Sanitized `render_publish_receipt_step_summary_markdown()`, 82-export `RUF022`-sorted `publish/__init__.py` barrel, `publish gate` (`0`/`2`/`1`) CLI, and `publish format-summary --mode receipt-summary` (`--out`/`--append` inode preservation & injection neutralization)
result: pass
source: automated
coverage_id: 13-05-D1

### 17. `publish steamcmd-prep` (`--layout dir|zip`, Offline SCS Validation, BOM check, error exits) and `publish steamcmd-run` (zero credential argv flags, env-only `STEAM_*`, `GITHUB_ACTIONS=true` flushed `::add-mask::`, local `--json`, `config_vdf`, and unconditional sanitized `--receipt-out` persistence)
expected: `publish steamcmd-prep` (`--layout dir|zip`, Offline SCS Validation, BOM check, error exits) and `publish steamcmd-run` (zero credential argv flags, env-only `STEAM_*`, `GITHUB_ACTIONS=true` flushed `::add-mask::`, local `--json`, `config_vdf`, and unconditional sanitized `--receipt-out` persistence)
result: pass
source: automated
coverage_id: 13-05-D2

### 18. `publish finalize-ledger` CLI (selective partial-publish ledger & changelog promotion, zero-receipt no-op, duplicate/stale/missing/half-dir error exits), 6-subcommand `publish --help` + zero-print/logging AST hygiene, and Wave 4 synchronized `docs/CLI_REFERENCE.md`
expected: `publish finalize-ledger` CLI (selective partial-publish ledger & changelog promotion, zero-receipt no-op, duplicate/stale/missing/half-dir error exits), 6-subcommand `publish --help` + zero-print/logging AST hygiene, and Wave 4 synchronized `docs/CLI_REFERENCE.md`
result: pass
source: automated
coverage_id: 13-05-D3

### 19. Dormant 2-job secret-isolated `.github/workflows/workshop-spike.yml` (`build-and-validate` zero secrets -> `publish-sandbox` `environment: workshop-sandbox`, 40-char SHA-pinned Actions including `actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093`, Valve native `steamcmd_linux.tar.gz`, zero `${{` in `run:`, zero inline Python, `contents: read`, `persist-credentials: false`, zero Git writes, receipt-only upload)
expected: Dormant 2-job secret-isolated `.github/workflows/workshop-spike.yml` (`build-and-validate` zero secrets -> `publish-sandbox` `environment: workshop-sandbox`, 40-char SHA-pinned Actions including `actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093`, Valve native `steamcmd_linux.tar.gz`, zero `${{` in `run:`, zero inline Python, `contents: read`, `persist-credentials: false`, zero Git writes, receipt-only upload)
result: pass
source: automated
coverage_id: 13-06-D1

### 20. Local-first + optional cloud spike runbook `docs/WORKSHOP_PUBLISHING.md` (zero-secret Friday `421800` + local SteamCMD upload, optional `workshop-sandbox` setup, ETS2 `1.62+` `game.log.txt` & mandatory `mod_items_data.sii` backup + `421800` re-adoption checklist, account `76561198446171414` safety warning, Phase 14 cutover gate) linked from `docs/CLI_REFERENCE.md`
expected: Local-first + optional cloud spike runbook `docs/WORKSHOP_PUBLISHING.md` (zero-secret Friday `421800` + local SteamCMD upload, optional `workshop-sandbox` setup, ETS2 `1.62+` `game.log.txt` & mandatory `mod_items_data.sii` backup + `421800` re-adoption checklist, account `76561198446171414` safety warning, Phase 14 cutover gate) linked from `docs/CLI_REFERENCE.md`
result: pass
source: automated
coverage_id: 13-06-D2

### 21. Complete Phase 13 offline quality, coverage, taint, and dependency-freeze gate (`ruff check`, `ruff format --check`, `basedpyright`, full offline `pytest --cov=ets2_realism --cov-fail-under=85` -> 958 passed & 91.45% coverage, `audit taint --json` -> 0 violations, `pyproject.toml`/`uv.lock`/`.github/workflows/phase-a-release.yml` untouched)
expected: Complete Phase 13 offline quality, coverage, taint, and dependency-freeze gate (`ruff check`, `ruff format --check`, `basedpyright`, full offline `pytest --cov=ets2_realism --cov-fail-under=85` -> 958 passed & 91.45% coverage, `audit taint --json` -> 0 violations, `pyproject.toml`/`uv.lock`/`.github/workflows/phase-a-release.yml` untouched)
result: pass
source: automated
coverage_id: 13-06-D3

## Summary

total: 21
passed: 19
issues: 0
pending: 0
skipped: 2
blocked: 0

## Gaps

## Deferred Follow-Ups

- test: 2
  idea: "Run ETS2 1.62+ game.log.txt loading check on a hidden cloud-spike Workshop item if/when a dedicated burner Steam publisher account is provisioned for cloud CI (deferred per D-12 local-only decision)"
  deferred_at: 2026-12-20
- test: 3
  idea: "Run SCS Workshop Uploader (421800) GUI re-adoption check after backing up mod_items_data.sii if/when a dedicated burner Steam publisher account is provisioned for cloud CI (deferred per D-12 local-only decision)"
  deferred_at: 2026-12-20
