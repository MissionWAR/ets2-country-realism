---
phase: 10-ci-supply-chain-hardening-workflow-cli-summary-helpers-release-docs
verified: 2026-12-07T10:40:00Z
status: passed
score: 16/16 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files:
  - .github/workflows/ci.yml
  - .github/workflows/osm-speed-audit.yml
  - .github/workflows/phase-a-release.yml
  - .planning/config.json
  - CONTRIBUTING.md
  - README.md
  - docs/ARCHITECTURE.md
  - docs/CLI_REFERENCE.md
  - docs/USER_GUIDE.md
  - src/ets2_realism/audit/__init__.py
  - src/ets2_realism/audit/osm_speeds.py
  - src/ets2_realism/audit/workflow_summary.py
  - src/ets2_realism/cli/_common.py
  - src/ets2_realism/cli/audit_cmd.py
  - src/ets2_realism/cli/publish_cmd.py
  - src/ets2_realism/publish/__init__.py
  - src/ets2_realism/publish/changelog.py
  - src/ets2_realism/publish/workflow_summary.py
  - tests/test_cli_scaffold.py
  - tests/test_publish_workflow.py
  - tests/test_workflow_summary.py
covered_digest: "v4:sha256:b7bf2076ed9f07d5dd97487c5b0dba2fd99bcdebbfadcf1225b606ddfd69c45e"
---

# Phase 10: CI Supply-Chain Hardening, Workflow CLI Summary Helpers & Release Docs Verification Report

**Phase Goal:** All three GitHub Actions workflows are supply-chain hardened with verified 40-char Action SHAs, zero inline Python heredocs, enforced line-coverage and external-CWD wheel smoke gates, and fully synchronized v1.1 documentation and project metadata.
**Verified:** 2026-12-07T10:40:00Z
**Status:** passed
**Re-verification:** No — initial verification (conducted on `HEAD` `7f6ef3a`, after code-review fixes `35a6ca2` resolving `CR-01`, `WR-01`..`WR-03`, and `IN-01`..`IN-03`)

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | `ets2-realism publish format-summary` (`src/ets2_realism/publish/workflow_summary.py`) implements `render_fetch_step_summary_markdown()`, `render_release_pr_body_markdown()`, `render_release_github_outputs()`, and `load_fetch_summary_json()` importing strictly stdlib, `EXTENDED_GLOBAL_CURRENCIES`, `_EXTENDED_FX_ALERT_ROLLUP_THRESHOLD`, `_sanitize_markdown_inline`, and `PhaseAReleaseSummary` with zero `fetch/` or `audit/` imports (SC-1, `10-01`, `D-01`) | ✓ VERIFIED | Direct AST import inspection of `src/ets2_realism/publish/workflow_summary.py` confirmed exact allowed imports only. `src/ets2_realism/publish/__init__.py` exports all 4 helpers in sorted `__all__` (including `IN-01` fix). `tests/test_cli_scaffold.py::test_phase5_ast_dag_isolation_walls` and `tests/test_workflow_summary.py` passed with `100%` `sysmon` line coverage across `workflow_summary.py`. |
| 2 | `ets2-realism publish format-summary` (`src/ets2_realism/cli/publish_cmd.py`) registers `--mode {step-summary,pr-body,github-output}`, `--fetch-summary`, `--release-summary`, `--out`, and `--append`; degrades gracefully on missing `--fetch-summary` in `pr-body` mode while failing fast (exit `1`) on missing/corrupt/non-object JSON in `step-summary`/`github-output`; omits alerts heading on `alerts: []`; and emits `changed_editions=` when empty (SC-1, `10-01`, `D-02`, `D-04`) | ✓ VERIFIED | Verified live via `python -u -m ets2_realism.cli publish format-summary --help`, code inspection of `src/ets2_realism/cli/publish_cmd.py:121-155,238-271`, and passing CLI/unit tests in `tests/test_workflow_summary.py` (`test_cli_publish_format_summary_pr_body_missing_fetch_summary_degrades_gracefully`, `test_cli_publish_format_summary_missing_required_inputs_fail_fast`, `test_cli_publish_format_summary_corrupt_or_non_object_json_fails_fast`, `test_render_release_github_outputs_order_empty_editions_and_guards`). |
| 3 | Shared `_emit_text_output()` (`src/ets2_realism/cli/_common.py`) writes UTF-8 LF to stdout when `--out` is omitted, overwrites atomically via `_write_bytes_atomic()` without `--append`, preserves file inode (`st_ino`) via UTF-8 `newline="\n"` append with `--append`, rejects `--append` without `--out` (exit `1`), and both `workflow_summary.py` modules reject embedded `\r`/`\n` in `GITHUB_OUTPUT` keys/values with `ValueError` (SC-1, `10-01`, `10-02`, `D-03`) | ✓ VERIFIED | Inspected `src/ets2_realism/cli/_common.py:67-80,144-156`, `src/ets2_realism/publish/workflow_summary.py:149-156`, and `src/ets2_realism/audit/workflow_summary.py:22-28`. Verified behaviorally via passing tests covering CRLF/CR-to-LF normalization, `st_ino` preservation, atomic overwrite, `--append` without `--out` rejection, and forged CR/LF models in `tests/test_workflow_summary.py`. |
| 4 | `render_fetch_step_summary_markdown()` and `render_release_pr_body_markdown()` preserve legacy `tier1_feeds_*` fallback keys, sanitize inline Markdown via `_sanitize_markdown_inline()` (including `WR-02` backslash-escape fix), itemize `<=5` extended FX warnings while rolling up `>5` into `extended_fx_alerts` sorted by code, roll up `stale_tier3_curated`, and emit 6 canonical `GITHUB_OUTPUT` keys in fixed order (`10-01`, `D-01`, `D-09`) | ✓ VERIFIED | Inspected `src/ets2_realism/publish/workflow_summary.py:46-208` and `src/ets2_realism/publish/changelog.py:62-76` (`collapsed.replace("\\", "\\\\")` first). Verified via passing unit tests (`test_render_fetch_step_summary_legacy_fallback_keys_and_empty_alerts`, `test_render_fetch_step_summary_extended_fx_rollup_boundary_5_vs_6_and_stale_tier3`, `test_render_markdown_neutralizes_injection_payloads_and_caps_lengths`, `test_review_fixes_issue_body_max_chars_backslash_sanitizer_and_exports`) and `tests/test_publish_release.py -k changelog` (`6 passed`). |
| 5 | `ets2-realism audit format-summary` (`src/ets2_realism/audit/workflow_summary.py`) implements `render_osm_audit_github_outputs()`, `render_osm_audit_step_summary_markdown()`, and `render_osm_audit_issue_body()` importing strictly stdlib, `OsmSpeedAuditReport`, `DEFAULT_GITHUB_ISSUE_MAX_CHARS`, `_sanitize_markdown_inline`, and `truncate_markdown_for_github_issue` with zero `publish/` imports; `audit/__init__.py` re-exports all 3; and `src/ets2_realism/cli/audit_cmd.py` registers all 8 flags while remaining the sole repository importer of `ets2_realism.audit` (SC-1, `10-02`, `D-01`, `D-04`) | ✓ VERIFIED | Direct AST import inspection of `src/ets2_realism/audit/workflow_summary.py` confirmed exact allowed imports only. Verified live `python -u -m ets2_realism.cli audit format-summary --help`, inspected `src/ets2_realism/audit/__init__.py:48-93` and `src/ets2_realism/cli/audit_cmd.py:150-196,312-371`. Passed `test_phase5_ast_dag_isolation_walls` and `test_audit_barrel_exports_and_workflow_summary_ast_quarantine` with `100%` `sysmon` line coverage. |
| 6 | All 3 `audit format-summary` modes fail fast (exit `1`) on missing/corrupt input, `--append` without `--out`, `--max-chars <= 0`, or `--top-n < 0` (rejecting `bool` in public renderers); empty drifts or `top_n=0` omit the top-items heading; `render_osm_audit_step_summary_markdown()` sanitizes fields in input order up to `top_n`; and `render_osm_audit_issue_body()` enforces `<= max_chars` line-boundary truncation (`58,000` default, including `WR-01` exact/small-cap clamping) (`10-02`, `D-02`, `D-03`, `D-04`, `D-09`) | ✓ VERIFIED | Inspected `src/ets2_realism/audit/workflow_summary.py:31-102`, `src/ets2_realism/audit/osm_speeds.py:112-126` (`WR-02`), and `src/ets2_realism/cli/audit_cmd.py:150-196` (`WR-03`). Verified via passing behavioral tests covering `58,000`/`50`/`1` caps, `top_n` `0`/`2`/`30`/`35`/`-1`/`bool`, injection payloads, and fail-fast CLI error paths in `tests/test_workflow_summary.py`. |
| 7 | `.github/workflows/ci.yml` pins `actions/checkout` and `astral-sh/setup-uv` to verified 40-char lowercase hex commit SHAs (`# v4`/`# v5`), sets `persist-credentials: false`, keeps `permissions: contents: read`, and maintains UTF-8 no-BOM LF hygiene with zero `${{` in `run:` blocks and zero inline Python (SC-2, `10-03`, `D-07`, `D-08`) | ✓ VERIFIED | Inspected `.github/workflows/ci.yml:1-80` (`actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4`, `persist-credentials: false`, `astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5`, `contents: read`). Passed both `tests/test_cli_scaffold.py::test_ci_workflow_configuration` and `tests/test_publish_workflow.py::test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene`. |
| 8 | `.github/workflows/ci.yml` enforces `COVERAGE_CORE: sysmon` with `uv run pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` and runs an explicit `uv run --offline ets2-realism audit taint` step (SC-3, `10-03`, `D-05`) | ✓ VERIFIED | Inspected `.github/workflows/ci.yml:41-47`. Enforced by passing `tests/test_cli_scaffold.py::test_ci_workflow_configuration`. Verified live `ets2-realism audit taint --json` (`ok: true, files_scanned: 231, violation_count: 0`) and `COVERAGE_CORE=sysmon` with `-W error::coverage.exceptions.CoverageWarning` (`0` warnings; full branch offline suite previously measured `827 passed, 90.54% >= 85%`). |
| 9 | `.github/workflows/ci.yml` builds the standalone wheel offline inside `quality` (`uv build --wheel --no-build-isolation --offline --out-dir dist-wheel`), populates an isolated `/tmp` virtualenv offline from `uv.lock` (`UV_PROJECT_ENVIRONMENT="$TMP_SMOKE_DIR/venv" uv sync --locked --offline --no-dev --no-install-project`) + installs the single built wheel (`uv pip install --offline --no-deps "$WHEEL_PATH"`, fixing `CR-01`), changes CWD outside `$GITHUB_WORKSPACE`, verifies `ets2-realism` resolves inside the `/tmp` venv, and runs all 5 pure-CLI smoke commands with `trap` cleanup and zero inline Python (SC-3, `10-03`, `D-06`) | ✓ VERIFIED | Inspected `.github/workflows/ci.yml:49-80` (includes `CR-01` fix and single-wheel bash array check from `35a6ca2`). Enforced by passing `tests/test_cli_scaffold.py::test_ci_workflow_configuration` (`383-397`). Local isolated wheel build & external-CWD smoke matrix directly passed in `tests/test_wheel_packaging.py` (`3/3 passed`). |
| 10 | `.github/workflows/phase-a-release.yml` pins all 3 third-party actions to verified 40-char commit SHAs, retains checkout credentials (omits `persist-credentials: false`) for `git push --force origin HEAD:release/phase-a-weekly`, keeps fast un-instrumented `uv run --offline pytest -q --tb=short` (zero `--cov`), and replaces all 3 inline Python heredocs with `ets2-realism publish format-summary` (`step-summary` guarded by `[ -f dist/fetch_summary.json ]`, `github-output` appending to `$GITHUB_OUTPUT`, and `pr-body` captured into `PR_BODY`) (SC-1, SC-2, `10-04`, `D-02`, `D-05`, `D-07`, `D-08`) | ✓ VERIFIED | Inspected `.github/workflows/phase-a-release.yml:30-195`: 3/3 `uses:` pinned to 40-char SHAs, `0` inline Python snippets, 3 `ets2-realism publish format-summary` calls (lines 65, 98, 188), zero `--cov`, `persist-credentials: false` absent. All release workflow tests in `tests/test_publish_workflow.py` passed. |
| 11 | `.github/workflows/osm-speed-audit.yml` pins all 3 third-party actions to verified 40-char commit SHAs, adds `persist-credentials: false` on `actions/checkout`, and replaces all 3 inline Python heredocs with `ets2-realism audit format-summary` (`github-output`, `step-summary` guarded by `[ -f dist/audit/osm_speed_drift_report.json ]`, and `issue-body` with `--max-chars 58000 --artifact-name osm-speed-drift-report --out "$ISSUE_BODY_FILE"`) (SC-1, SC-2, `10-04`, `D-02`, `D-07`, `D-08`) | ✓ VERIFIED | Inspected `.github/workflows/osm-speed-audit.yml:36-132`: 3/3 `uses:` pinned to 40-char SHAs, `persist-credentials: false` set (line 39), `0` inline Python snippets, 3 `ets2-realism audit format-summary` calls (lines 66, 81, 93). All audit workflow tests in `tests/test_publish_workflow.py` passed. |
| 12 | `tests/test_publish_workflow.py` enforces universally across `sorted(.github/workflows/*.y*ml)`: UTF-8 no-BOM LF hygiene, 40-char SHA pinning on every `uses:`, zero inline Python (heredocs, single/double-quoted `python -c`, `python -`, `python3.12`, short flags, bare heredocs), zero `${{` in `run:` blocks, `persist-credentials: false` on read-only checkouts (`ci.yml`, `osm-speed-audit.yml`) vs omitted on `phase-a-release.yml`, exact `format-summary` invocations, and preserved step ordering (SC-2, `10-04`, `D-09`) | ✓ VERIFIED | Inspected `tests/test_publish_workflow.py:15-152,189-483` (including `IN-02` broadened regexes and `test_extract_embedded_python_snippets_catches_heredoc_and_inline_python`). All `12/12` tests in `tests/test_publish_workflow.py` passed live. |
| 13 | *(Backstop)* Workflow contract tests in `tests/test_publish_workflow.py` are strictly read-only, while `phase-a-release.yml` and `osm-speed-audit.yml` keep concurrency groups with `cancel-in-progress: false` so scheduled and manual runs never interleave Git, PR, or Issue writes (`10-04` backstop) | ✓ VERIFIED | Direct AST scan of `tests/test_publish_workflow.py` proved `write_calls == []` (zero file writes/unlinks/subprocesses). Both `phase-a-release.yml:19-21` (`group: phase-a-release`, `cancel-in-progress: false`) and `osm-speed-audit.yml:24-26` (`group: osm-speed-audit`, `cancel-in-progress: false`) are directly verified and asserted by passing `tests/test_publish_workflow.py`. |
| 14 | `.planning/config.json` updates strictly `"project_code"` from `"ETS2V2"` to `"ETS2R"` preserving all other fields verbatim, and `README.md` + `CONTRIBUTING.md` reflect standalone `uv tool install`/`pip install`/`.whl`, separated `From Source / Contributors`, 5 active Tier 2 portals + open `CC BY 4.0` D2 `fuel-prices.eu`, `COVERAGE_CORE=sysmon` `--cov-fail-under=85`, `live_network` canaries, automated 3-header `uv.lock` GPL-free gate, offline wheel build/smoke, and modular `cli/` + `workflow_summary.py` architecture (SC-4, `10-05`, `D-10`, `D-11`) | ✓ VERIFIED | `git diff f7d6e8a..HEAD -- .planning/config.json` showed strictly a 1-line diff (`"project_code": "ETS2V2"` -> `"ETS2R"`). Direct read and programmatic verification of `README.md` and `CONTRIBUTING.md` confirmed UTF-8 no-BOM LF, zero stale tokens (`0.1.0`, `cli.py`, `D:\`, `ETS2Data`, retired Tier 2 portals), all relative links resolve on disk, and all required v1.1 sections present. |
| 15 | `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, and `docs/ARCHITECTURE.md` are fully synchronized with v1.1: standalone-first install, cross-platform `paths.py` discovery, `--max-workers` (`1..16`, default `8`), `--anchor-year` (`1970..2100`, `--snapshot` exclusion), `publish format-summary` & `audit format-summary`, 100% parity with live `build_parser()`, and full v1.1 modular architecture (`paths.py`, `_ets2_realism_data`, modular `cli/` + `cli/audit_cmd.py`, `sii/format.py`, 3-module `validate/`, 5-stage `merge/compose.py`, 6-stage `fetch/pipeline.py`, quarantined `workflow_summary.py`, SHA-pinned CI) with zero stale `0.1.0`/`cli.py`/`D:\` tokens (SC-4, `10-06`, `D-10`, `D-11`) | ✓ VERIFIED | Direct programmatic parity test against live `build_parser()` returned `DOCS_AND_CLI_PARITY_OK: 18 leaf commands, 149 options, 5 docs clean`. Direct count verification confirmed `docs/ARCHITECTURE.md` matches live repo counts (`90` src modules, `12` CLI modules, `52` test modules). All 5 docs passed UTF-8 no-BOM LF, zero stale tokens, relative link checks, and `ets2-realism audit taint --json` (`0` violations). |
| 16 | *(Backstop)* Documentation accurately states exact version `1.1.0`, 3-decimal `ROUND_HALF_UP` EUR/L pricing contract, `58,000`-char line-boundary issue truncation, and `85%` Python 3.12 `sysmon` line coverage floor without conflating line vs branch coverage (`10-06` backstop) | ✓ VERIFIED | Cross-checked live code constants (`pyproject.toml` version `1.1.0`, `core = "sysmon"`, `branch = false`; `round_eur_per_liter(1.2345) == 1.235`; `DEFAULT_GITHUB_ISSUE_MAX_CHARS == 58_000`) directly against `docs/ARCHITECTURE.md:7,153,190,194`, `docs/CLI_REFERENCE.md:5,767,776`, and `CONTRIBUTING.md:45` (`BACKSTOP_AND_COUNTS_OK`). |

**Score:** 16/16 truths verified (0 present, behavior-unverified)

### Prohibitions Verification (`must_haves.prohibitions`)

All 7 declared `test`-tier prohibitions across `10-01-PLAN.md`..`10-06-PLAN.md` have passing, executed enforcement evidence:

| Plan | Prohibition Statement | Tier | Enforcement Evidence | Status |
| --- | --- | --- | --- | --- |
| `10-01` | MUST NOT share helper imports across `publish/` and `audit/` or allow `publish/workflow_summary.py` to import `fetch` or `audit` | `test` | `test_phase5_ast_dag_isolation_walls` PASSED + direct AST import audit | ✓ ENFORCED |
| `10-02` | MUST NOT import `ets2_realism.publish` from `audit/workflow_summary.py` or allow any module outside `cli/audit_cmd.py` to import `ets2_realism.audit` | `test` | `test_phase5_ast_dag_isolation_walls` + `test_audit_barrel_exports_and_workflow_summary_ast_quarantine` PASSED | ✓ ENFORCED |
| `10-03` | MUST NOT omit `not live_network` from `-m` filter in `.github/workflows/ci.yml` | `test` | `tests/test_cli_scaffold.py::test_ci_workflow_configuration` PASSED (`"not live_network and not local_ets2 and not local_promods" in ci_text`) | ✓ ENFORCED |
| `10-03` | MUST NOT execute `ci.yml` standalone wheel smoke test from `$GITHUB_WORKSPACE` or editable checkout | `test` | `.github/workflows/ci.yml:55-75` (`mktemp -d`, `--no-install-project`, `--no-deps "$WHEEL_PATH"`, `cd "$TMP_SMOKE_DIR/workdir"`, `CLI_BIN` guard) + `test_ci_workflow_configuration` + `test_isolated_wheel_external_cwd_cli_smoke_matrix` PASSED | ✓ ENFORCED |
| `10-04` | MUST NOT add `persist-credentials: false` to `phase-a-release.yml` or grant `contents: write` to `ci.yml` / `osm-speed-audit.yml` | `test` | `tests/test_publish_workflow.py::test_all_workflows_pin_actions_to_full_sha_zero_inline_python_and_checkout_hygiene` PASSED | ✓ ENFORCED |
| `10-05` | MUST NOT misrepresent quarantined ODbL / CC BY-SA OSM audit data as an input to mod builds or publish private `D:\` paths in `README.md` or `CONTRIBUTING.md` | `test` | `README.md:190` & `CONTRIBUTING.md:76` explicitly state read-only advisory / never mod-build input; `0` `D:\` hits; `audit taint --json` `0` violations | ✓ ENFORCED |
| `10-06` | MUST NOT misrepresent quarantined ODbL / CC BY-SA OSM audit data as inputs to mod builds or retain private `D:\` paths in `docs/{USER_GUIDE,CLI_REFERENCE,ARCHITECTURE}.md` | `test` | `docs/CLI_REFERENCE.md:681` & `docs/ARCHITECTURE.md:100,186` explicitly state read-only advisory / never mod-build input; `0` `D:\` hits; `audit taint --json` `0` violations | ✓ ENFORCED |

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `src/ets2_realism/cli/_common.py` | Shared `_emit_text_output()` exported in `__all__` | ✓ VERIFIED | 156 LOC; `_emit_text_output()` at lines 67-80, exported in `__all__`, wired into both `cli/publish_cmd.py` and `cli/audit_cmd.py` |
| `src/ets2_realism/publish/workflow_summary.py` | Quarantined Phase A renderers + strict `load_fetch_summary_json()` | ✓ VERIFIED | 215 LOC; 4 public exports in `__all__`, zero `fetch/`/`audit/` imports, `100%` `sysmon` line coverage |
| `src/ets2_realism/publish/__init__.py` | Sorted barrel re-exports for publish workflow summary renderers | ✓ VERIFIED | Re-exports all 4 helpers alphabetically in `__all__` |
| `src/ets2_realism/publish/changelog.py` | Backslash-first `_sanitize_markdown_inline()` (`WR-02`) | ✓ VERIFIED | `collapsed.replace("\\", "\\\\")` at line 66; tested by `test_workflow_summary.py` and `test_publish_release.py -k changelog` |
| `src/ets2_realism/cli/publish_cmd.py` | `publish format-summary` CLI registration and handler | ✓ VERIFIED | Lines 121-155, 238-271; delegates to `_emit_text_output()` and `publish/workflow_summary.py` |
| `src/ets2_realism/audit/workflow_summary.py` | Quarantined OSM audit renderers (`github-output`, `step-summary`, `issue-body`) | ✓ VERIFIED | 109 LOC; 3 public exports in `__all__`, zero `publish/` imports, `WR-01` exact/small-cap clamping, `100%` `sysmon` line coverage |
| `src/ets2_realism/audit/__init__.py` | Barrel re-exports for audit workflow summary renderers | ✓ VERIFIED | Re-exports all 3 helpers in `__all__` |
| `src/ets2_realism/audit/osm_speeds.py` | Backslash-first `_sanitize_markdown_inline()` (`WR-02`) | ✓ VERIFIED | `collapsed.replace("\\", "\\\\")` at line 116; tested by `test_workflow_summary.py` and `test_audit_osm_speeds.py` |
| `src/ets2_realism/cli/audit_cmd.py` | `audit format-summary` CLI registration (sole `audit/` importer) | ✓ VERIFIED | Lines 150-196, 312-371 (`WR-03` cleaned); sole repo importer of `ets2_realism.audit` |
| `.github/workflows/ci.yml` | SHA-pinned CI workflow with `sysmon` `>=85%`, `audit taint`, and external-CWD wheel smoke | ✓ VERIFIED | 80 LOC, UTF-8 no-BOM LF; 2/2 SHA pins, `persist-credentials: false`, `CR-01` offline sync + `--no-deps`, 5 pure-CLI smoke commands |
| `.github/workflows/phase-a-release.yml` | SHA-pinned weekly release workflow with zero heredocs | ✓ VERIFIED | 195 LOC, UTF-8 no-BOM LF; 3/3 SHA pins, `0` inline Python, 3 `publish format-summary` calls, zero `--cov`, credentials kept for bot push |
| `.github/workflows/osm-speed-audit.yml` | SHA-pinned read-only audit workflow with `persist-credentials: false` & zero heredocs | ✓ VERIFIED | 132 LOC, UTF-8 no-BOM LF; 3/3 SHA pins, `persist-credentials: false`, `0` inline Python, 3 `audit format-summary` calls |
| `tests/test_workflow_summary.py` | Unit + CLI tests for all 6 `format-summary` modes & review fixes | ✓ VERIFIED | 1465 LOC, 34 tests, all passing |
| `tests/test_cli_scaffold.py` | Lockstep `test_ci_workflow_configuration()` & AST/GPL-free gates | ✓ VERIFIED | 635 LOC, 15 tests, all passing |
| `tests/test_publish_workflow.py` | Universal SHA-pinning, zero-inline-Python & checkout hygiene suite | ✓ VERIFIED | 483 LOC, 12 tests, strictly read-only AST, all passing |
| `.planning/config.json` | Aligned `"project_code": "ETS2R"` | ✓ VERIFIED | Strictly 1-line diff from `"ETS2V2"` to `"ETS2R"`, all other keys intact |
| `README.md`, `CONTRIBUTING.md`, `docs/{USER_GUIDE,CLI_REFERENCE,ARCHITECTURE}.md` | Synchronized v1.1 release documentation | ✓ VERIFIED | UTF-8 no-BOM LF, zero stale tokens, all relative links valid, `18` commands / `149` options synced with `build_parser()` |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `src/ets2_realism/publish/workflow_summary.py` | `src/ets2_realism/publish/changelog.py` | `from ets2_realism.publish.changelog import _EXTENDED_FX_ALERT_ROLLUP_THRESHOLD, _sanitize_markdown_inline` | ✓ WIRED | Lines 11-14; reused directly without duplication |
| `src/ets2_realism/publish/workflow_summary.py` | `src/ets2_realism/publish/release.py` | `from ets2_realism.publish.release import PhaseAReleaseSummary` | ✓ WIRED | Line 15; consumed by `render_release_github_outputs()` |
| `src/ets2_realism/cli/publish_cmd.py` | `src/ets2_realism/cli/_common.py` | `_emit_text_output(rendered, out_path=out_path, append=append)` | ✓ WIRED | Line 150 |
| `src/ets2_realism/cli/publish_cmd.py` | `src/ets2_realism/publish/__init__.py` | Imports `PhaseAReleaseSummary` & 3 renderers (+ `load_fetch_summary_json`) | ✓ WIRED | Lines 23-30 |
| `src/ets2_realism/audit/workflow_summary.py` | `src/ets2_realism/audit/osm_speeds.py` | `from ets2_realism.audit.osm_speeds import DEFAULT_GITHUB_ISSUE_MAX_CHARS, _sanitize_markdown_inline, truncate_markdown_for_github_issue` | ✓ WIRED | Lines 8-12; zero `publish/` imports |
| `src/ets2_realism/audit/workflow_summary.py` | `src/ets2_realism/audit/models.py` | `from ets2_realism.audit.models import OsmSpeedAuditReport` | ✓ WIRED | Line 7 |
| `src/ets2_realism/cli/audit_cmd.py` | `src/ets2_realism/cli/_common.py` | `_emit_text_output(rendered, out_path=out_path, append=append)` | ✓ WIRED | Line 191 |
| `src/ets2_realism/cli/audit_cmd.py` | `src/ets2_realism/audit/__init__.py` | Imports `DEFAULT_GITHUB_ISSUE_MAX_CHARS`, `OsmSpeedAuditReport`, and 3 renderers | ✓ WIRED | Lines 18-29; sole repo importer of `ets2_realism.audit` |
| `.github/workflows/ci.yml` | `pyproject.toml` | `COVERAGE_CORE: sysmon` + `-m "not live_network and not local_ets2 and not local_promods"` aligned with `[tool.coverage.*]` & `addopts` | ✓ WIRED | Lines 42-44 match `pyproject.toml` |
| `.github/workflows/phase-a-release.yml` | `src/ets2_realism/cli/publish_cmd.py` | 3 `uv run --offline ets2-realism publish format-summary` calls (`step-summary`, `github-output`, `pr-body`) | ✓ WIRED | Lines 65, 98, 188 |
| `.github/workflows/osm-speed-audit.yml` | `src/ets2_realism/cli/audit_cmd.py` | 3 `uv run --offline ets2-realism audit format-summary` calls (`github-output`, `step-summary`, `issue-body`) | ✓ WIRED | Lines 66, 81, 93 |
| `tests/test_cli_scaffold.py` & `tests/test_publish_workflow.py` | `.github/workflows/*.yml` | `_PINNED_SHA_RE`, `_extract_embedded_python_snippets`, `test_ci_workflow_configuration` | ✓ WIRED | Universal contract gates passing across all 3 workflows |
| `docs/CLI_REFERENCE.md` | `src/ets2_realism/cli/{publish_cmd,audit_cmd}.py` | Exact command/option documentation verified programmatically against live `build_parser()` | ✓ WIRED | `18` leaf commands / `149` options verified |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| `src/ets2_realism/cli/publish_cmd.py` | `fetch_data` / `summary` -> `rendered` | `load_fetch_summary_json(fetch_summary_path)` / `PhaseAReleaseSummary.model_validate_json(...)` -> `_emit_text_output()` | Yes (real parsed JSON / Pydantic model -> sanitized Markdown or 6 `key=value` lines) | ✓ FLOWING |
| `src/ets2_realism/cli/audit_cmd.py` | `report` / `markdown_text` -> `rendered` | `OsmSpeedAuditReport.model_validate_json(...)` / `report_md_path.read_text()` -> `_emit_text_output()` | Yes (real validated audit model / Markdown -> sanitized summary, truncated issue body, or 2 `key=value` lines) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Static lint, formatting, and strict typing | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright` | `All checks passed!`, `151 files already formatted`, `0 errors, 0 warnings, 0 notes` | ✓ PASS |
| Targeted Phase 10 unit, workflow, scaffold, audit & wheel smoke suite | `uv run --offline python -u -m pytest tests/test_workflow_summary.py tests/test_publish_workflow.py tests/test_cli_scaffold.py tests/test_audit_osm_speeds.py tests/test_wheel_packaging.py -v` | `74 passed in 41.48s` | ✓ PASS |
| Changelog sanitizer regression after `WR-02` | `uv run --offline python -u -m pytest tests/test_publish_release.py -k changelog -v` | `6 passed, 9 deselected in 0.58s` | ✓ PASS |
| `COVERAGE_CORE=sysmon` coverage on new workflow summary modules | `$env:COVERAGE_CORE="sysmon"; uv run --offline python -u -m pytest tests/test_workflow_summary.py tests/test_publish_workflow.py tests/test_cli_scaffold.py -W error::coverage.exceptions.CoverageWarning --cov=ets2_realism.publish.workflow_summary --cov=ets2_realism.audit.workflow_summary --cov-report=term-missing` | `61 passed in 1.30s`, `151/151` stmts (`100%`), `0` `CoverageWarning` | ✓ PASS |
| Clean-room taint audit | `uv run --offline python -u -m ets2_realism.cli audit taint --json` | `{"files_scanned": 231, "ok": true, "violation_count": 0}` | ✓ PASS |
| CLI version & `format-summary` parser surfaces | `uv run --offline python -u -m ets2_realism.cli --version` + `{publish,audit} format-summary --help` | `ets2-realism 1.1.0`; all expected flags & defaults rendered | ✓ PASS |
| Live `build_parser()` doc parity, link & stale-token check | Read-only Python parity script over `build_parser()`, `.planning/config.json`, and all 5 docs | `DOCS_AND_CLI_PARITY_OK: 18 leaf commands, 149 options, 5 docs clean`; `DEBT_MARKERS: []` | ✓ PASS |
| Backstop AST & repo count verification | Read-only Python script over `tests/test_publish_workflow.py` AST, live constants, and repo module counts | `BACKSTOP_AND_COUNTS_OK: write_calls=[], src_py=90, cli_py=12, test_py=52` | ✓ PASS |

### Probe Execution

No `scripts/*/tests/probe-*.sh` probes are declared or applicable in Phase 10.

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `CI-01` | `10-01`, `10-02`, `10-04` | Quarantined `ets2-realism publish format-summary` and `ets2-realism audit format-summary` with dedicated tests, removing all 6 inline Python heredocs from `phase-a-release.yml` and `osm-speed-audit.yml` | ✓ SATISFIED | `publish/workflow_summary.py` + `audit/workflow_summary.py` (`100%` `sysmon` coverage, 34 tests in `tests/test_workflow_summary.py`, AST walls passing), `0` inline Python in all 3 workflows |
| `CI-02` | `10-03`, `10-04` | Pin all third-party GitHub Actions to verified immutable 40-char commit SHAs across all 3 workflows with universal SHA-pinning and zero-inline-heredoc contract tests | ✓ SATISFIED | 8/8 `uses:` refs across `{ci,phase-a-release,osm-speed-audit}.yml` pinned to 40-char SHAs; `persist-credentials: false` on read-only workflows; universal tests passing in `tests/test_publish_workflow.py` & `tests/test_cli_scaffold.py` |
| `CI-03` | `10-03`, `10-04` | Enforce `COVERAGE_CORE=sysmon` `--cov=ets2_realism --cov-fail-under=85 --no-cov-on-fail` and external-CWD standalone wheel smoke test (`uv build --wheel --no-build-isolation --offline`) in `ci.yml` | ✓ SATISFIED | `.github/workflows/ci.yml:41-80` (with `CR-01` offline sync + `--no-deps` fix), enforced by `test_ci_workflow_configuration()`, verified locally via `test_wheel_packaging.py` (`3/3`) and branch full-suite `sysmon` coverage (`827 passed, 90.54%`) |
| `CI-04` | `10-05`, `10-06` | Sync `README.md`, `CONTRIBUTING.md`, `docs/{USER_GUIDE,CLI_REFERENCE,ARCHITECTURE}.md`, and `.planning/config.json` (`"project_code": "ETS2R"`) with v1.1 standalone install, `--max-workers`, `--anchor-year`, summary subcommands, and modular architecture | ✓ SATISFIED | `.planning/config.json` 1-line diff (`ETS2R`); all 5 docs UTF-8 no-BOM LF, zero stale tokens, valid links, `18` commands / `149` options synced with live `build_parser()` |

**Orphaned Requirements:** None (`CI-01`, `CI-02`, `CI-03`, `CI-04` are all 4 requirements mapped to Phase 10 in `.planning/REQUIREMENTS.md` and all 4 are claimed and satisfied).

### Anti-Patterns Found

None. Automated scan across all 12 Phase 10 Python code and test modules found `0` debt markers (`TBD`/`FIXME`/`XXX`/`TODO`/`HACK`/`PLACEHOLDER`), `0` stub/empty handlers, and `0` license-taint violations (`231` files scanned). All 6 actionable findings from `10-REVIEW.md` (`CR-01`, `WR-01`..`WR-03`, `IN-01`, `IN-02`) were verified fixed on `HEAD` (`35a6ca2`), with only cosmetic `IN-03` (`uv run` vs `uv run --offline` spelling in `ci.yml`) intentionally deferred in `10-REVIEW-DISPOSITION.md` while the single-wheel bash array check from `IN-03` was applied.

### Human Verification Required

None. All 16 observable truths (including both `verification: backstop` items and all 7 `test`-tier prohibitions) were verified programmatically against `HEAD` (`7f6ef3a`).

### Gaps Summary

No gaps found. All Phase 10 must-haves, ROADMAP Success Criteria (`SC-1`..`SC-4`), requirements (`CI-01`..`CI-04`), and code-review remediations (`CR-01`, `WR-01`..`WR-03`, `IN-01`, `IN-02`) are verified present, substantive, wired, and passing on `HEAD`.

---

_Verified: 2026-12-07T10:40:00Z_
_Verifier: the agent (gsd-verifier)_
