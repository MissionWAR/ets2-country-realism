---
phase: ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
verified: 2026-12-29T18:39:24Z
status: passed
score: 12/12 must-haves verified
covered_files:
  - ".github/workflows/phase-a-release.yml"
  - ".github/workflows/workshop-spike.yml"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-01-PLAN.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-01-SUMMARY.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-02-PLAN.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-02-SUMMARY.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-03-PLAN.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-03-SUMMARY.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-04-PLAN.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-04-SUMMARY.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-05-PLAN.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-05-SUMMARY.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-REVIEW-FIX.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-SECURITY.md"
  - ".planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-UAT.md"
  - "docs/CLI_REFERENCE.md"
  - "src/ets2_realism/cli/publish_cmd.py"
  - "src/ets2_realism/publish/__init__.py"
  - "src/ets2_realism/publish/local_sync.py"
  - "src/ets2_realism/publish/smoke_probe.py"
  - "src/ets2_realism/publish/steamcmd.py"
  - "src/ets2_realism/publish/workflow_summary.py"
  - "tests/test_publish_local_sync.py"
  - "tests/test_publish_smoke_probe.py"
  - "tests/test_publish_steamcmd.py"
  - "tests/test_publish_workflow.py"
  - "tests/test_workflow_summary.py"
covered_digest: "v5:sha256:17990cb786e21ff6ab755450ee9049ea5fee7d369b46e5aeb5a8c742d33a7550"
behavior_unverified: 0
overrides_applied: 0
decision_coverage:
  honored: 17
  total: 17
  not_honored: []
re_verification: true
---

# Phase 16: Post-Upload Steam Web API Smoke Probe (`PUB-V2X-01`) Verification Report

**Phase Goal:** Maintainer and automated workflows receive read-only, zero-dependency post-upload Steam Workshop visibility confirmation proving live `time_updated` advanced after `workshop_build_item` without risking TOTP expiry, weakening AST DAG isolation walls, or rolling back confirmed uploads on transient CDN lag.
**Verified:** 2026-12-29T18:39:24Z
**Status:** passed
**Re-verification:** Yes — stale-digest verification refresh (#4682) on the v2.1 release branch (`gsd/phase-18-python-3-14-sysmon-branch-coverage-v2-0-advisories-2-1-0-release-polish`) after downstream Phases 17–18 updated 10 covered files; all prior code-review fixes (`16-REVIEW-DISPOSITION.md`: `9/9` fixed, `0` open), ASVS Level 2 security verification (`16-SECURITY.md`: `14/14` closed, `threats_open: 0`), Nyquist validation (`16-VALIDATION.md`: `status: validated`, `nyquist_compliant: true`), and human UAT sign-offs (`16-UAT.md`: `status: complete`, `3/3 passed`) remain intact

## Re-Verification Delta Summary

- **Previous status:** `passed` (`12/12` truths verified on `2026-12-27T17:56:00Z` at commit `6410f83`; prior digest `v5:sha256:8793957f7f0e67bda2bf12222c37becbf806fd1ac21ca9ce7991c426def9c674`).
- **Stale-digest trigger inspected directly via `git diff 6410f83..HEAD`:** Four core Phase 16 files (`src/ets2_realism/publish/smoke_probe.py`, `src/ets2_realism/publish/steamcmd.py`, `src/ets2_realism/publish/workflow_summary.py`, `tests/test_workflow_summary.py`) are **byte-unchanged** since `6410f83`. Exactly `10` covered files changed in downstream Phases 17–18, all verified non-regressive against Phase 16 must-haves:
  1. `.github/workflows/phase-a-release.yml` (`0273304`, `3ccad2a`): Upgraded runner Python `3.12 -> 3.14` (`UV_PYTHON: "3.14"`) and added `--retry 3 --retry-delay 5 --max-time 60` to SteamCMD `curl` downloads (`PY314-03`). Verified directly at lines 381–393, 535–547, and 744–835: warn-only `--smoke-probe` (no `--strict-smoke-probe`, zero `STEAM_WEB_API_KEY`) and hard-failure-only `finalize-release` `workshop-publish-alert` gating remain completely intact.
  2. `.github/workflows/workshop-spike.yml` (`3ccad2a`): Upgraded runner Python `3.12 -> 3.14` (`UV_PYTHON: "3.14"`). Verified directly at lines 187–197: warn-only `--smoke-probe` on `publish-sandbox` (no `--strict-smoke-probe`, zero `STEAM_WEB_API_KEY`) remains completely intact.
  3. `docs/CLI_REFERENCE.md` (`47b9ee2`, `b892220`): Added Phase 17 ProMods flags (`--profile`, `--sync-scope`, `--include-promods`, `--promods-only`, etc.) and Phase 18 `2.1.0` version references. Verified directly at lines 857–927: `--smoke-probe`, `--no-smoke-probe`, and `--strict-smoke-probe` rows on both `publish steamcmd-run` and `publish local-sync`, plus the full `### \`publish smoke-probe\`` section and TOC/Overview entries remain 100% intact and pass `tests/test_docs_sync.py`.
  4. `src/ets2_realism/cli/publish_cmd.py` (`db955c5`, `f0fcb33`): Added Phase 17 `--profile`, `--sync-scope`/`--include-promods`/`--promods-only`, and `merge.build_promods_edition` DI adapter. Verified directly at lines 414–520: `_resolve_smoke_probe_flags()`, `_handle_publish_smoke_probe()`, tri-state `--smoke-probe`/`--no-smoke-probe`/`--strict-smoke-probe` defaults (`local-sync=True`, `steamcmd-run=False`), `GITHUB_ACTIONS=true` + `--json` + `totp` guard, and zero credential/API-key CLI flags remain completely intact.
  5. `src/ets2_realism/publish/__init__.py` (`6578fe1`): Added Phase 17 `promods_sync` and `LocalSyncScope` barrel exports while retaining all `15` `smoke_probe` exports in strict RUF022 3-group `__all__` order.
  6. `src/ets2_realism/publish/local_sync.py` (`6578fe1`, `c2b996e`): Added 4-edition ProMods orchestration and extracted `_format_smoke_probe_part(receipt)` to render identical `smoke_probe=<status>(<pre>-><post>, attempts=<n>)` tokens across both Core and ProMods editions (omitted cleanly when `smoke_probe is None`), while preserving `smoke_probe=False` Python defaults, `strict_smoke_probe=True` validation, and zero-HTTP dry-run/gate/skip bypasses.
  7. `tests/test_publish_local_sync.py` (`f1d346d`..`845e938`): Expanded with Phase 17 ProMods & PowerShell launcher tests while preserving all Phase 16 `smoke_probe` and barrel tests (`7 passed` under `-k "smoke_probe or barrel"`).
  8. `tests/test_publish_smoke_probe.py` (`2656cfd`): Added Phase 18 branch-coverage assertions for `_validate_endpoint_url()` and `_sanitize_probe_detail()` (42 additive lines; zero Phase 16 assertions weakened or removed).
  9. `tests/test_publish_steamcmd.py` (`0eb9dfe`, `2656cfd`): Added Phase 17 `--profile` VDF tests and Phase 18 branch-coverage tests (496 additive lines; all Phase 16 receipt, Hook A/B, and `WR-04`/`CR-01` tests preserved).
  10. `tests/test_publish_workflow.py` (`c15dbb2`, `a0b932f`): Added Phase 18 SteamCMD `curl` retry and Python `3.14`/`compat-py312` workflow contract tests (71 additive lines; `test_phase_a_and_spike_workflows_forward_warn_only_smoke_probe_without_alert_spam` untouched and passing).
- **Zero third-party dependency drift verified:** `git diff 6410f83..HEAD -- pyproject.toml uv.lock` shows strictly Phase 18's `1.1.0 -> 2.1.0` self-version bump and `[tool.coverage.run] branch = true` (omitting hardcoded `core = "sysmon"`). `src/ets2_realism/publish/smoke_probe.py` remains pure stdlib + already-locked `pydantic` with zero internal `ets2_realism.*` imports and zero added PyPI dependencies.
- **All 9 prior code-review fixes (`16-REVIEW-DISPOSITION.md`: `9/9` fixed, `0` open) empirically re-verified on current HEAD:** `CR-01` (`http.client.HTTPException` retryable), `WR-01` (`steam_result != 1` before missing `time_updated`), `WR-02` (rejects CRLF/whitespace/control chars & returns canonical URL), `WR-03` (ASCII-only `Content-Length` guard), `WR-04` (`publishedfileid` parity in `SteamCmdPublishReceipt`), `WR-05` (`_NoRedirectHandler` closes `fp`), `WR-06` (`_format_smoke_probe_inline(probe)` signature), `IN-01` (`render_smoke_probe_result_text` strips `\r`/`\n`), and `IN-02` (reused `skipped_probe`).
- **Companion phase sign-offs intact:** `16-SECURITY.md` (`status: verified`, `14/14` threats closed, `threats_open: 0`), `16-VALIDATION.md` (`status: validated`, `nyquist_compliant: true`), and `16-UAT.md` (`status: complete`, `3/3 passed`, `0` pending).
- **Regressions:** None (`263 passed in 137.99s` across 7 core test suites + `7 passed` in `tests/test_publish_local_sync.py -k 'smoke_probe or barrel'` = `270` active passing tests; `ruff check`, `ruff format --check` across `173` files, `basedpyright`, and `ets2-realism audit taint --json` all passed with `0` errors and `0` violations).

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Pure stdlib leaf `src/ets2_realism/publish/smoke_probe.py` uses only Python stdlib + `pydantic` with zero internal `ets2_realism.*`, `httpx`, `openpyxl`, `logging`, or `print()` violations, zero third-party dependency additions, RUF022 3-group `__all__`, and preserves `publish/ -/-> {httpx, fetch}` in `test_phase5_ast_dag_isolation_walls` (ROADMAP SC-1 / D-05). | ✓ VERIFIED | [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L1-L60) is byte-unchanged since `6410f83` (pure stdlib + `pydantic`); `test_publish_smoke_probe_ast_purity_and_ruf022_all` and `test_phase5_ast_dag_isolation_walls` pass in live `263 passed` run; `git diff 6410f83..HEAD -- pyproject.toml uv.lock` confirms zero added third-party dependencies (only Phase 18's `2.1.0` self-version bump and `branch = true`). |
| 2 | `query_published_file_details()` enforces an exact allowlist for `https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/`, uses `ssl.create_default_context()`, blocks HTTP `3xx` redirects cleanly without socket leaks, caps response reads at `<= 256 KiB`, sends zero auth headers/API keys, and exposes injectable transport/clock/sleeper callables (ROADMAP SC-1 / D-05 / T-16-01, T-16-02). | ✓ VERIFIED | [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L124-L347) byte-unchanged; empirical checks (`WR-02`, `WR-05` -> `ALL_EMPIRICAL_REGRESSION_PROBES_OK`) and expanded `tests/test_publish_smoke_probe.py` pass in live `263 passed` run. |
| 3 | `run_post_upload_smoke_probe()` defaults to 5 attempts with `[3, 6, 12, 24]`s backoff (`45s` cap) and `10.0s` timeout, handles transient HTTP `429`/`5xx`/timeouts/connection/HTTP-protocol errors cleanly with bounded `Retry-After` clamping, fails fast on `result == 9`/missing `time_updated` as `inaccessible_or_private` while classifying other non-1 Steam errors as `api_error`, enforces exact `post > pre` and `post >= upload_started_epoch - 120` boundaries, and propagates `KeyboardInterrupt` (ROADMAP SC-1 / D-06..D-09). | ✓ VERIFIED | [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L489-L571) byte-unchanged; empirical checks (`CR-01` `IncompleteRead` -> `api_error`, `WR-01` `result=2` -> `api_error`) and full `tests/test_publish_smoke_probe.py` pass in live `263 passed` run. |
| 4 | Frozen strict `SmokeProbeResult` (`ConfigDict(strict=True, frozen=True, extra='forbid')`) enforces all 6 statuses, cross-validates `verified == (status == 'verified')`, caps `detail` at `<= 200` chars with zero raw HTTP HTML leakage, and serializes to canonical UTF-8 no-BOM LF sorted JSON and sanitized LF-only text (D-11). | ✓ VERIFIED | [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L79-L108) and [smoke_probe.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/smoke_probe.py#L844-L863) byte-unchanged; empirical check (`IN-01` `'\r' not in txt and 'Detail: foo bar' in txt`) and `tests/test_publish_smoke_probe.py` pass. |
| 5 | `SteamCmdPublishReceipt` (`schema_version: 1`) adds backward-compatible `smoke_probe: SmokeProbeResult | None = None`, enforces tamper-resistant strict-probe invariants (including `publishedfileid` parity) before `finalize_published_ledger()`, and `publish/__init__.py` exports all 15 `smoke_probe` symbols in RUF022 3-group order while `steamcmd.__all__` stays ASCII-sorted (ROADMAP SC-2 / D-11, D-12, D-14 / T-16-07). | ✓ VERIFIED | [steamcmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/steamcmd.py#L225-L250) byte-unchanged (`WR-04` verified empirically); [\_\_init\_\_.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/__init__.py#L140-L288) retains all 15 `smoke_probe` exports in RUF022 3-group order after Phase 17 `promods_sync` additions; `test_publish_barrel_exports_phase16_smoke_probe_symbols_in_ruf022_order` and `tests/test_publish_local_sync.py -k 'smoke_probe or barrel'` (`7 passed`) pass. |
| 6 | `run_steamcmd_publish()` defaults to `smoke_probe=False`, rejects `strict_smoke_probe=True` when `smoke_probe=False`, captures pre-upload `time_updated` strictly before `steamcmd +quit` and `mint_steam_totp()` (never aborting upload on pre-query error), shreds `0600` secrets & removes `work_dir` in `finally:` before post-upload polling, attaches `status='skipped'` on failed uploads, keeps `receipt.ok=True` and advances `state/published.json` on warn-only errors, and flips `receipt.ok=False` (retaining 5 SteamCMD proofs `True`, blocking `finalize_published_ledger()`) only under `strict_smoke_probe=True` (ROADMAP SC-2 / D-01, D-06, D-07, D-10, D-12, D-13). | ✓ VERIFIED | [steamcmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/steamcmd.py#L720-L1045) byte-unchanged since `6410f83`; full `tests/test_publish_steamcmd.py` passes in live `263 passed` run. |
| 7 | `publish/workflow_summary.py` renders compact sanitized allowlisted smoke-probe telemetry across `receipt-summary`, `pr-body`, and `alert-issue` via `_sanitize_markdown_inline()` (`<=160`/`<=240` chars, LF-only) and omits it cleanly when `smoke_probe is None` for v2.0 parity (ROADMAP SC-3 / D-15). | ✓ VERIFIED | [workflow_summary.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/publish/workflow_summary.py#L211-L260) byte-unchanged since `6410f83`; empirical signature check (`WR-06` `['probe']`) and full `tests/test_workflow_summary.py` pass in live `263 passed` run. |
| 8 | `publish/local_sync.py` records `smoke_probe`/`strict_smoke_probe` on `LocalSyncSummary`, defaults `smoke_probe=False`, rejects `strict_smoke_probe=True` when `smoke_probe=False`, dispatches zero HTTP calls on `--dry-run`, gate-blocked, `skipped_unchanged`, and `skipped_not_targeted`, isolates strict partial-edition failures cleanly, and renders compact `smoke_probe=` tokens in `render_local_sync_summary_text()` omitted when `None` (ROADMAP SC-3 / D-01, D-10, D-13, D-14, D-15). | ✓ VERIFIED | Inspected `git diff 6410f83..HEAD -- src/ets2_realism/publish/local_sync.py`: Phase 17 extracted `_format_smoke_probe_part(receipt)` identically for both Core and ProMods editions while preserving all Phase 16 flags, defaults, and bypasses; `tests/test_publish_local_sync.py -k 'smoke_probe or barrel'` (`7 passed`) passes. |
| 9 | Standalone `ets2-realism publish smoke-probe` CLI supports `--publishedfileid`, optional `--pre-time-updated`, `--max-attempts`, `--timeout`, `--json`, and atomic `--out`, maps exit `0`/`1`, and defines zero credential/API-key flags (ROADMAP SC-3 / D-03, D-04). | ✓ VERIFIED | Direct read of [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L430-L479) confirms `_handle_publish_smoke_probe()` untouched by Phase 17/18 changes; `tests/test_publish_smoke_probe.py` CLI tests pass in live `263 passed` run. |
| 10 | Tri-state `--smoke-probe`/`--no-smoke-probe`/`--strict-smoke-probe` flags on `publish local-sync` (default enabled) and `publish steamcmd-run` (default disabled) reject `--no-smoke-probe --strict-smoke-probe` with exit `1` and implicitly enable `smoke_probe=True` on bare `--strict-smoke-probe` (ROADMAP SC-3 / D-01, D-02). | ✓ VERIFIED | Direct read of `_resolve_smoke_probe_flags()` in [publish_cmd.py](file:///D:/CODE/Ets2%20Mod%20V2/src/ets2_realism/cli/publish_cmd.py#L414-L428) confirms exact tri-state logic intact; CLI flag matrix passes in live `263 passed` run. |
| 11 | `docs/CLI_REFERENCE.md` documents `publish smoke-probe` (TOC, Command Overview, options, exit behavior, examples) plus `--smoke-probe`, `--no-smoke-probe`, and `--strict-smoke-probe` on both `publish steamcmd-run` and `publish local-sync` in UTF-8 no-BOM LF-only encoding, passing `tests/test_docs_sync.py` and `tests/test_license_taint_gate.py` (ROADMAP SC-3 / PROBE-03). | ✓ VERIFIED | Direct read of [CLI_REFERENCE.md](file:///D:/CODE/Ets2%20Mod%20V2/docs/CLI_REFERENCE.md#L857-L927) confirms all Phase 16 sections & flags remain intact after Phase 17/18 doc updates; `tests/test_docs_sync.py`, `tests/test_license_taint_gate.py`, and `ets2-realism audit taint --json` (`233 files, 0 violations`) all pass. |
| 12 | `.github/workflows/phase-a-release.yml` (`publish-workshop-summer`, `publish-workshop-winter`) and `.github/workflows/workshop-spike.yml` (`publish-sandbox`) forward warn-only `--smoke-probe` (never `--strict-smoke-probe`, zero `STEAM_WEB_API_KEY`), keeping `finalize-release` `workshop-publish-alert` triggers strictly on hard failures and passing all `tests/test_publish_workflow.py` security/contract gates (ROADMAP SC-4 / D-16, D-17). | ✓ VERIFIED | Direct read of [phase-a-release.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/phase-a-release.yml#L381-L393), [phase-a-release.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/phase-a-release.yml#L535-L547), [phase-a-release.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/phase-a-release.yml#L744-L835), and [workshop-spike.yml](file:///D:/CODE/Ets2%20Mod%20V2/.github/workflows/workshop-spike.yml#L187-L197); `tests/test_publish_workflow.py` passes in live `263 passed` run. |

**Score:** 12/12 truths verified (0 present, behavior-unverified; 3/3 human UAT items passed in `16-UAT.md`)

### Advisory (New Scope, Unevidenced)

None.

### Decision Coverage

All 17 `16-CONTEXT.md` decisions (`D-01` through `D-17`) remain honored (`17/17` honored, `0` not honored).

### Prohibitions Review (ADR-550 D3/D4)

All 6 `must_haves.prohibitions` across `16-01-PLAN.md`–`16-05-PLAN.md` (`verification: judgment`) continue to pass all automated checks on current HEAD and retain their explicit end-of-phase human sign-off in `16-UAT.md`:

| Plan / Req | Category | Prohibition Statement | Verification Status |
| --- | --- | --- | --- |
| `16-01` (`PROBE-01`) | `values` | MUST NOT require or transmit Steam Web API keys (`STEAM_WEB_API_KEY`), `Authorization` headers, or cookies. | ✓ **SIGNED OFF (`result: pass`)** — `16-UAT.md` Test #2 (re-verified on current HEAD; `smoke_probe.py` byte-unchanged). |
| `16-02` (`PROBE-02`) | `safety` | MUST NOT roll back confirmed SteamCMD uploads or block `state/published.json` advancement on transient Steam Web API lag in default warn-only mode (`strict_smoke_probe=False`). | ✓ **SIGNED OFF (`result: pass`)** — `16-UAT.md` Test #2 (re-verified on current HEAD; `steamcmd.py` byte-unchanged & tests pass). |
| `16-02` (`PROBE-02`) | `safety` | MUST NOT dispatch any outbound HTTP requests to `api.steampowered.com` when `smoke_probe=False` or after a failed SteamCMD upload. | ✓ **SIGNED OFF (`result: pass`)** — `16-UAT.md` Test #2 (re-verified on current HEAD across all 7 SteamCMD failure modes). |
| `16-03` (`PROBE-02`) | `safety` | MUST NOT dispatch any outbound HTTP requests to `api.steampowered.com` during `--dry-run`, gate-blocked, `skipped_unchanged`, or `skipped_not_targeted` runs in `run_local_workshop_sync()`. | ✓ **SIGNED OFF (`result: pass`)** — `16-UAT.md` Test #2 (re-verified on current HEAD; `test_local_sync_smoke_probe_zero_http_bypasses_dry_run_gate_and_skips` passes). |
| `16-04` (`PROBE-03`) | `values` | MUST NOT add any credential or Steam Web API key CLI flags (`--api-key`, `--password`, `--shared-secret`, `--token`) to `publish smoke-probe`, `publish steamcmd-run`, or `publish local-sync`. | ✓ **SIGNED OFF (`result: pass`)** — `16-UAT.md` Test #2 (re-verified on current HEAD via live `build_parser()` introspection after Phase 17 CLI additions). |
| `16-05` (`PROBE-03`) | `transparency` | MUST NOT open or retain the `workshop-publish-alert` GitHub issue solely because of a warn-only smoke-probe warning in `.github/workflows/phase-a-release.yml`. | ✓ **SIGNED OFF (`result: pass`)** — `16-UAT.md` Test #2 (re-verified on current HEAD; `test_phase_a_and_spike_workflows_forward_warn_only_smoke_probe_without_alert_spam` passes). |

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `src/ets2_realism/publish/smoke_probe.py` | Pure stdlib + pydantic leaf, SSRF/redirect/256 KiB hardened transport, polling state machine, DTO & sanitized formatters | ✓ VERIFIED | Byte-unchanged since `6410f83` (`863` lines, AST-pure, `gsd-tools verify.artifacts` `2/2` on `16-01`). |
| `src/ets2_realism/publish/steamcmd.py` | `SteamCmdPublishReceipt.smoke_probe`, strict-probe & `publishedfileid` invariants, pre-TOTP / post-shred hooks | ✓ VERIFIED | Byte-unchanged since `6410f83` (`gsd-tools verify.artifacts` `3/3` on `16-02`). |
| `src/ets2_realism/publish/__init__.py` | RUF022 3-group barrel exports for all 15 `smoke_probe` symbols | ✓ VERIFIED | Preserves all 15 `smoke_probe` exports in strict RUF022 3-group order alongside Phase 17 exports; barrel tests pass. |
| `src/ets2_realism/publish/workflow_summary.py` | Sanitized allowlisted smoke-probe Markdown rendering (`receipt-summary`, `pr-body`, `alert-issue`) | ✓ VERIFIED | Byte-unchanged since `6410f83` (`gsd-tools verify.artifacts` `4/4` on `16-03`). |
| `src/ets2_realism/publish/local_sync.py` | `LocalSyncSummary` flags, zero-HTTP dry-run/skip bypasses, warn/strict forwarding & text telemetry | ✓ VERIFIED | Verified after Phase 17 `_format_smoke_probe_part()` refactor; `7 passed` in `tests/test_publish_local_sync.py -k 'smoke_probe or barrel'`. |
| `src/ets2_realism/cli/publish_cmd.py` | `publish smoke-probe` subcommand + tri-state `--smoke-probe`/`--no-smoke-probe`/`--strict-smoke-probe` flags | ✓ VERIFIED | Verified directly after Phase 17 CLI additions (`gsd-tools verify.artifacts` `3/3` on `16-04`); CLI matrix & zero-secret parser tests pass. |
| `docs/CLI_REFERENCE.md` | Live-parser-synced docs for `publish smoke-probe` and all 3 flags on `steamcmd-run` / `local-sync` | ✓ VERIFIED | Verified directly after Phase 17/18 updates; UTF-8 no-BOM LF-only; passes `tests/test_docs_sync.py` and `tests/test_license_taint_gate.py`. |
| `.github/workflows/phase-a-release.yml` & `.github/workflows/workshop-spike.yml` | Warn-only `--smoke-probe` forwarding with untouched `finalize-release` alert gating | ✓ VERIFIED | Verified directly after Phase 18 Python `3.14` & `curl` retry updates (`gsd-tools verify.artifacts` `3/3` on `16-05`); passes `tests/test_publish_workflow.py`. |
| `tests/test_publish_smoke_probe.py`, `tests/test_publish_steamcmd.py`, `tests/test_workflow_summary.py`, `tests/test_publish_local_sync.py`, `tests/test_publish_workflow.py` | Offline unit, integration, security, CLI & workflow contract test suites including all gap-closure regressions | ✓ VERIFIED | All Phase 16 assertions retained plus Phase 17–18 additions; `270` active targeted tests pass (`263 + 7`, `0` failed, `0` skipped). |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `publish/smoke_probe.py` | `tests/test_cli_scaffold.py` | `test_phase5_ast_dag_isolation_walls` (`publish/ -/-> {httpx, fetch, merge, audit}`) | ✓ WIRED | `gsd-tools verify.key-links` `2/2` (`16-01`) + passes live with `0` violations. |
| `publish/steamcmd.py` | `publish/smoke_probe.py` | Hook A `query_published_file_details()` & Hook B `run_post_upload_smoke_probe()` | ✓ WIRED | `gsd-tools verify.key-links` `2/2` (`16-02`) + passes live offline tests. |
| `publish/steamcmd.py` | `publish/ledger.py` | `SteamCmdPublishReceipt.ok=False` under strict failure + `publishedfileid` parity (`WR-04`) blocking `finalize_published_ledger()` | ✓ WIRED | Verified by `tests/test_publish_steamcmd.py` in live `263 passed` run. |
| `publish/workflow_summary.py` | `publish/changelog.py` | `_sanitize_markdown_inline()` escaping `smoke_probe.status` & `smoke_probe.detail` | ✓ WIRED | `gsd-tools verify.key-links` `2/2` (`16-03`) + passes live `tests/test_workflow_summary.py`. |
| `publish/local_sync.py` | `publish/steamcmd.py` | `run_local_workshop_sync()` forwarding `smoke_probe`, `strict_smoke_probe`, `smoke_probe_transport` | ✓ WIRED | `gsd-tools verify.key-links` `2/2` (`16-03`) + passes live `tests/test_publish_local_sync.py`. |
| `cli/publish_cmd.py` | `publish/smoke_probe.py` & `docs/CLI_REFERENCE.md` | `_handle_publish_smoke_probe()`, `_resolve_smoke_probe_flags()`, and `tests/test_docs_sync.py` | ✓ WIRED | `gsd-tools verify.key-links` `2/2` (`16-04`) + live `tests/test_docs_sync.py` passes. |
| `.github/workflows/{phase-a-release,workshop-spike}.yml` | `tests/test_publish_workflow.py` | `_extract_job_block()` assertions for warn-only `--smoke-probe` & alert-issue isolation | ✓ WIRED | `gsd-tools verify.key-links` `2/2` (`16-05`) + live `tests/test_publish_workflow.py` passes. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| `publish/smoke_probe.py` | `SmokeProbeResult.post_time_updated` | Live stdlib HTTPS `POST` -> `_read_bounded_http_body()` -> `_parse_published_file_details_response()` | Yes (parsed from `response.publishedfiledetails[].time_updated`) | ✓ FLOWING |
| `publish/steamcmd.py` | `SteamCmdPublishReceipt.smoke_probe` | Hook A `pre_time_updated` + Hook B `run_post_upload_smoke_probe()` (or reused `skipped_probe`) | Yes (serialized into `--receipt-out` JSON) | ✓ FLOWING |
| `publish/workflow_summary.py` | `_format_smoke_probe_inline(receipt.smoke_probe)` | Loaded `SteamCmdPublishReceipt` -> `_sanitize_markdown_inline()` -> Markdown output | Yes (flows to `receipt-summary`, `pr-body`, `alert-issue`) | ✓ FLOWING |
| `publish/local_sync.py` | `LocalSyncSummary.{smoke_probe,strict_smoke_probe}` & edition `receipt.smoke_probe` | CLI/Python args + `run_steamcmd_publish()` receipts -> JSON & text summary via `_format_smoke_probe_part()` | Yes (flows to stdout / `--out` / `--receipts-dir` for both Core and ProMods editions) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Lint, format, strict type check & license taint audit | `cmd /c "uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism audit taint --json"` | `All checks passed!`, `173 files already formatted`, `0 errors, 0 warnings, 0 notes`, `files_scanned: 233, ok: true, violation_count: 0` (exit 0) | ✓ PASS |
| Full Phase 16 unit, CLI, SteamCMD, summary, workflow, docs, taint & AST suites | `cmd /c "uv run --offline python -u -m pytest --no-cov tests/test_publish_smoke_probe.py tests/test_publish_steamcmd.py tests/test_workflow_summary.py tests/test_publish_workflow.py tests/test_docs_sync.py tests/test_license_taint_gate.py tests/test_cli_scaffold.py -q --tb=short"` | `263 passed in 137.99s` (`0` failed, `0` skipped) | ✓ PASS |
| Phase 16 `local_sync` integration & barrel tests | `uv run --offline python -u -m pytest --no-cov tests/test_publish_local_sync.py -k 'smoke_probe or barrel' -q --tb=short` | `7 passed, 37 deselected in 137.48s` (`0` failed) | ✓ PASS |
| Debt-marker scan across all 14 Phase 16 implementation/doc/workflow/test files | `git grep -n -E '\b(TBD\|FIXME\|XXX\|TODO\|HACK\|PLACEHOLDER)\b' -- ...` | `0` matches (exit 1) | ✓ PASS |
| Zero third-party dependency drift (`pyproject.toml`, `uv.lock`) | `git diff 6410f83..HEAD -- pyproject.toml uv.lock` | Only Phase 18's `1.1.0 -> 2.1.0` self-version bump and `[tool.coverage.run] branch = true`; zero added dependencies | ✓ PASS |
| Empirical re-verification of all fixed defects (`CR-01`, `WR-01`–`WR-06`, `IN-01`) | `uv run --offline python -u -` running targeted probes against `smoke_probe.py`, `steamcmd.py`, and `workflow_summary.py` | `ALL_EMPIRICAL_REGRESSION_PROBES_OK` (exit 0) | ✓ PASS |
| Live Steam Web API read-only lookup (`3846827813`, `3846828948` & `3677355841`, `3677360442`) | Recorded in `16-UAT.md` (`smoke_probe.py` byte-unchanged since live UAT run) | Public items `3846827813` (`1795799387`) & `3846828948` (`1795799507`) exited `0` (`verified`, `http_status=200`, `steam_result=1`, `attempts=1`); non-public IDs `3677355841` & `3677360442` exited `1` fail-fast on attempt `1` (`inaccessible_or_private`, `steam_result=9`) | ✓ PASS |

### Probe Execution

N/A — Phase 16 declares no `scripts/*/tests/probe-*.sh` shell probes.

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `PROBE-01` | `16-01` | Pure stdlib `publish/smoke_probe.py` leaf (`urllib.request` + `ssl`, no-redirect, strict allowlist, bounded read, injectable transport/sleeper, zero new deps, AST wall, bounded polling & error handling) | ✓ SATISFIED | `smoke_probe.py` byte-unchanged, all automated unit/security (`T-16-01`..`T-16-04`)/AST purity checks pass on current HEAD, live Valve lookup & ADR-550 D4 sign-off preserved in `16-UAT.md`. |
| `PROBE-02` | `16-02, 16-03` | Pre-TOTP capture & post-shred polling in `publish/steamcmd.py`, backward-compatible `SteamCmdPublishReceipt.smoke_probe`, warn-by-default non-rollback, strict-mode hard-fail, zero-HTTP dry-run/skip bypasses | ✓ SATISFIED | `steamcmd.py` byte-unchanged, `local_sync.py` Phase 17 changes verified non-regressive (`7 passed`), all ordering/shredding/invariant (`T-16-05`–`T-16-07`, `T-16-09`) checks pass, ADR-550 D4 sign-off preserved in `16-UAT.md`. |
| `PROBE-03` | `16-03, 16-04, 16-05` | Sanitized telemetry in `workflow_summary.py` & `local_sync.py`, standalone `publish smoke-probe`, tri-state CLI flags, synced `docs/CLI_REFERENCE.md`, warn-only `--smoke-probe` in `phase-a-release.yml` & `workshop-spike.yml` | ✓ SATISFIED | All CLI, docs-sync, telemetry, security (`T-16-08`, `T-16-10`–`T-16-13`), and workflow contract tests pass after Phase 17–18 edits (`263 + 7 = 270` tests), with `16-UAT.md` sign-offs preserved (`3/3 passed`). |

**Orphaned requirements in `REQUIREMENTS.md` for Phase 16:** None (`PROBE-01`, `PROBE-02`, `PROBE-03` are all claimed and satisfied).

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| — | — | Zero `TBD`, `FIXME`, `XXX`, `TODO`, `HACK`, `PLACEHOLDER`, stub returns, license-taint violations, or open review/security findings across all 14 Phase 16 implementation/doc/workflow/test files (including all Phase 17–18 downstream updates) | — | None |

### Human Verification Required

None remaining — all 3 end-of-phase human verification items remain signed off in [16-UAT.md](file:///D:/CODE/Ets2%20Mod%20V2/.planning/phases/ETS2R-16-post-upload-steam-web-api-smoke-probe-pub-v2x-01/16-UAT.md) (`status: complete`, `total: 3`, `passed: 3`, `issues: 0`, `pending: 0`), and none of the downstream Phase 17–18 edits touched `smoke_probe.py`, `steamcmd.py`, or `workflow_summary.py`:
1. Live Steam Web API read-only probe (`3846827813`, `3846828948` verified + `3677355841`, `3677360442` fail-fast `result=9`) -> **`result: pass`**.
2. ADR-550 D4 judgment-tier prohibitions sign-off (`16-01`–`16-05`) -> **`result: pass`**.
3. `WR-06` necessity sign-off (`16-REVIEW-FIX.md`, commit `0bc12d1`) -> **`result: pass`**.

### Gaps Summary

Zero gaps remaining and zero regressions introduced by Phases 17–18. All `12/12` observable truths are verified, all `3/3` phase requirements (`PROBE-01`, `PROBE-02`, `PROBE-03`) are satisfied, `270` targeted offline tests pass (`263 passed` across 7 core suites + `7 passed` in `tests/test_publish_local_sync.py -k 'smoke_probe or barrel'`), `ruff check` / `ruff format --check` (`173` files) / `basedpyright` (`0` errors) / `ets2-realism audit taint --json` (`0` violations across `233` files) all pass cleanly, `16-REVIEW-DISPOSITION.md` has `0` open findings (`9/9` fixed), `16-SECURITY.md` is `verified` (`14/14` closed, `threats_open: 0`), `16-VALIDATION.md` is `validated` (`nyquist_compliant: true`), and `16-UAT.md` is `complete` (`3/3 passed`). Phase 16 verification digest is refreshed (`v5:sha256:17990cb786e21ff6ab755450ee9049ea5fee7d369b46e5aeb5a8c742d33a7550`) and ready for milestone audit.

---

_Verified: 2026-12-29T18:39:24Z_
_Verifier: the agent (gsd-verifier)_
