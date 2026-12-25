---
phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli
plan: 05
subsystem: cli-baseline
tags: [cli, baseline-diff, baseline-refresh, readiness-checklist, verify-build, docs-sync, ast-dag-wall, tdd, e2e]

# Dependency graph
requires:
  - phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli
    provides: "probe_dlc_archives(), DlcArchiveProbe, assert_safe_baseline_out_dir() from Plan 11-01; baseline-driven invariants and public validate.EXPECTED_CORE_COUNTRY_SLUGS from Plan 11-02; load_baseline_bundle(), diff_baseline_bundles(), render_baseline_diff_markdown() from Plan 11-03; resolve_refresh_out_dir(), refresh_baseline_bundle(), BaselineRefreshResult, and 37-export baseline/__init__.py facade from Plan 11-04"
provides:
  - "Top-of-DAG ets2-realism baseline diff and ets2-realism baseline refresh CLI subcommands in src/ets2_realism/cli/baseline_cmd.py (96% line coverage)"
  - "Deterministic 5-point RegistryReadinessReport checklist (mappings, laws via cli_pkg.validate_law_registry(), exhaustive per-board classify_fuel_board(), DEFAULT_BASELINE_REL + 5-file migration checklist, validate.EXPECTED_CORE_COUNTRY_SLUGS)"
  - "Transactional pre-commit _run_verify_build_smoke() callback compiling Summer + Winter Core editions and validating Workshop + local ZIP outputs before atomic swap"
  - "100% build_parser()-synchronized docs/CLI_REFERENCE.md (TOC, Exit Codes, Command Overview, baseline diff & baseline refresh sections)"
  - "Permanent baseline/ AST DAG isolation wall and baseline diff cli_pkg.resolve_bundled_path monkeypatch seam locks in tests/test_cli_scaffold.py"
  - "Full offline synthetic ETS2 1.63.0.0 + Ireland DLC + stripped-root HashFS v2 E2E CLI regression suite (20 passing offline tests + opt-in @pytest.mark.local_ets2 smoke test) in tests/test_baseline_diff_refresh.py"
affects:
  - phase-12-coach-speed-limits
  - phase-13-steamcmd-publish-primitives
  - phase-14-live-friday-auto-publish

# Measured execution actuals (#2632, #3968)
actuals:
  tokens: 16732
  tasks: 3
  commits: 4
commits: 4
plan_head_before: be3b7062a1c48949c4900ecc99c1d23a53f7f73c
plan_head_after: f046a8d52d6edbfa9bb62bef87405f2664ea3c09

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Top-of-DAG CLI orchestration importing ets2_realism.cli as cli_pkg inside handlers to preserve live cli_pkg.resolve_bundled_path() and cli_pkg.validate_law_registry() monkeypatch seams"
    - "Exhaustive per-board totem readiness audit iterating sorted boards with classify_fuel_board() instead of fail-fast classify_all_fuel_boards()"
    - "Short-lived tempfile.TemporaryDirectory adapter with host-path sanitization so cli_pkg.validate_law_registry() inspects live game installs without leaking temp paths into deterministic Markdown"
    - "Transactional pre-commit --verify-build smoke gate injected via verify_build_fn callback keeping baseline/ strictly bottom-of-DAG"
    - "Explicit exit code 0/1/2 policy on baseline diff (--fail-on-drift returns 2 on BREAKING, ACTION_REQUIRED, or enabled --check-registry issues; 0 on clean or INFO-only; 1 on mutually exclusive flags or archive/I/O errors)"

key-files:
  created: []
  modified:
    - src/ets2_realism/cli/baseline_cmd.py
    - docs/CLI_REFERENCE.md
    - tests/test_cli_scaffold.py
    - tests/test_baseline_diff_refresh.py

key-decisions:
  - "Handled --game-dir / --candidate-baseline-dir mutual exclusion explicitly inside _handle_baseline_diff() rather than argparse add_mutually_exclusive_group() so conflicting flags exit 1 per D-08 instead of argparse exit 2."
  - "Sanitized resolved local/temp paths out of validate_law_registry() messages inside _run_registry_readiness_check() so deterministic --markdown reports never leak host filesystem paths (T-11-13)."
  - "Wrapped build_core_edition() errors inside _run_verify_build_smoke() with an explicit '--verify-build failed compiling <edition>:' prefix so stderr diagnostics unambiguously attribute aborts to the transactional build gate."

patterns-established:
  - "Permanent 7-domain AST DAG wall in tests/test_cli_scaffold.py including baseline/ forbidding normalize, registry, fetch, package, validate, merge, publish, audit, cli, httpx, and openpyxl"
  - "Complete Phase 11 offline maintainer CLI workflow (baseline diff --check-registry --markdown --fail-on-drift -> baseline refresh --dry-run --verify-build -> baseline refresh --verify-build)"

requirements-completed:
  - PATCH-01
  - PATCH-02
  - PATCH-03
  - PATCH-04

coverage:
  - id: D1
    description: "ets2-realism baseline diff CLI supporting --game-dir, offline --candidate-baseline-dir (mutually exclusive exit 1), --baseline-dir via cli_pkg.resolve_bundled_path, --check-registry, --json, atomic LF-only --markdown (zero timestamps/host paths), and --fail-on-drift exit 0/1/2 policy propagating ProtectedPayloadError/UnsupportedCompressionError"
    requirement: PATCH-01
    verification:
      - kind: integration
        ref: "tests/test_baseline_diff_refresh.py#test_cli_baseline_diff_and_refresh_end_to_end_tracer"
        status: pass
      - kind: integration
        ref: "tests/test_baseline_diff_refresh.py#test_cli_baseline_diff_live_json_markdown_and_fail_on_drift_exit_codes"
        status: pass
      - kind: integration
        ref: "tests/test_baseline_diff_refresh.py#test_cli_baseline_diff_candidate_baseline_dir_offline_and_mutual_exclusion"
        status: pass
    human_judgment: false
  - id: D2
    description: "Deterministic 5-point RegistryReadinessReport checklist (mappings, laws via short-lived temp-dir cli_pkg.validate_law_registry() adapter, exhaustive per-board classify_fuel_board() without fail-fast truncation, DEFAULT_BASELINE_REL + 5-file major.minor migration checklist, and validate.EXPECTED_CORE_COUNTRY_SLUGS) respecting cli_pkg.resolve_bundled_path"
    requirement: PATCH-02
    verification:
      - kind: integration
        ref: "tests/test_baseline_diff_refresh.py#test_cli_baseline_diff_check_registry_exhaustive_five_point_checklist"
        status: pass
      - kind: unit
        ref: "tests/test_cli_scaffold.py#test_cli_resolve_bundled_path_monkeypatch_seam_is_live"
        status: pass
    human_judgment: false
  - id: D3
    description: "ets2-realism baseline refresh CLI (strictly omitting --raw-cache-dir) supporting --game-dir, safe default --out-dir via resolve_refresh_out_dir(), --dry-run, transactional pre-commit --verify-build (Summer+Winter build_core_edition() + validate_workshop_package() + validate_local_zip() with zero-mutation abort on failure), non-blocking BREAKING updates, idempotent noop, and automatic readiness/migration checklists"
    requirement: PATCH-03
    verification:
      - kind: integration
        ref: "tests/test_baseline_diff_refresh.py#test_cli_baseline_refresh_dry_run_update_noop_guards_and_automatic_checklist"
        status: pass
      - kind: integration
        ref: "tests/test_baseline_diff_refresh.py#test_cli_baseline_refresh_transactional_verify_build_pass_dry_run_and_abort"
        status: pass
    human_judgment: false
  - id: D4
    description: "Synchronized docs/CLI_REFERENCE.md (TOC, Exit Codes, Command Overview, baseline diff & baseline refresh option tables), permanent baseline/ AST DAG isolation wall in tests/test_cli_scaffold.py, opt-in @pytest.mark.local_ets2 smoke test, standalone wheel packaging, full offline coverage gate (91.11% >= 85%), and clean license-taint scan"
    requirement: PATCH-04
    verification:
      - kind: unit
        ref: "tests/test_docs_sync.py#test_cli_reference_matches_live_build_parser_version_commands_and_options"
        status: pass
      - kind: unit
        ref: "tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
      - kind: integration
        ref: "tests/test_wheel_packaging.py"
        status: pass
    human_judgment: false

# Metrics
duration: 23min
completed: 2026-12-13
status: complete
---

# Phase 11 Plan 05: Baseline `diff`/`refresh` CLI, 5-Point Readiness Checklist, Docs Sync & Full E2E Suite Summary

**Top-of-DAG `ets2-realism baseline diff` and `ets2-realism baseline refresh` CLI subcommands (`96%` module coverage), deterministic 5-point `RegistryReadinessReport` checklist with exhaustive per-board fuel-totem auditing, transactional pre-commit `--verify-build` Summer+Winter smoke gate, 100% parser-synced `docs/CLI_REFERENCE.md`, permanent `baseline/` AST DAG isolation wall, and full offline Phase 11 verification gate (`877 passed`, `91.11%` `sysmon` coverage, `0` taint violations).**

## Performance

- **Duration:** 23 min (including 9m45s full 877-test offline coverage run)
- **Started:** 2026-12-13T15:54:47Z
- **Completed:** 2026-12-13T16:17:40Z
- **Tasks:** 3 (1 tracer TDD + 2 auto)
- **Files modified:** 4 (`src/ets2_realism/cli/baseline_cmd.py`, `docs/CLI_REFERENCE.md`, `tests/test_cli_scaffold.py`, `tests/test_baseline_diff_refresh.py`)

## Accomplishments

- Implemented `src/ets2_realism/cli/baseline_cmd.py` (`873` lines, `96%` line coverage: `296/309` statements) exposing `MIGRATION_CHECKLIST_FILES`, `ReadinessCheckArea`, strict frozen Pydantic v2 `ReadinessIssue` and `RegistryReadinessReport` (`ok` property), and `register_baseline_parser()` in `RUF022`-sorted `__all__` with zero `audit` imports and zero `enum.Enum` usage.
- Wired `ets2-realism baseline diff` with `--game-dir`, `--candidate-baseline-dir` (explicit exit `1` mutual exclusion), `--baseline-dir` (resolved via `cli_pkg.resolve_bundled_path`), opt-in `--check-registry`, `--json`, atomic LF-only `--markdown PATH` (`_write_bytes_atomic`, zero timestamps/host paths), and `--fail-on-drift` (exit `2` on `BREAKING`, `ACTION_REQUIRED`, or enabled `--check-registry` issues; exit `0` on clean or `INFO`-only drift; exit `1` on runtime/I/O/archive errors including `ProtectedPayloadError` and `UnsupportedCompressionError`).
- Implemented `_run_registry_readiness_check()` covering all 5 deterministic readiness areas (`mappings`, `laws` with short-lived `tempfile.TemporaryDirectory` adapter for `cli_pkg.validate_law_registry()` and host-path sanitization, exhaustive per-board `classify_fuel_board()` reporting all unmapped `gas_*` boards and spacer anomalies without fail-fast truncation, `paths.DEFAULT_BASELINE_REL` + 5-file D-01 `major.minor` migration checklist, and `validate.EXPECTED_CORE_COUNTRY_SLUGS`).
- Wired `ets2-realism baseline refresh` (strictly omitting `--raw-cache-dir`) with fail-fast `resolve_refresh_out_dir()` before archive access, `--dry-run`, transactional pre-commit `--verify-build` (`_run_verify_build_smoke()` compiling Summer + Winter via `build_core_edition()` and running `validate_workshop_package()` + `validate_local_zip()` against `staged_baseline_dir` before any `os.replace()` swap), non-blocking `BREAKING` updates, idempotent `noop`, and automatic readiness/migration checklists.
- Synchronized `docs/CLI_REFERENCE.md` (Table of Contents, Exit Codes including exit `2` for `baseline diff --fail-on-drift`, Command Overview, and full `### \`baseline diff\`` and `### \`baseline refresh\`` sections documenting every registered `--flag` in backticks) passing all `tests/test_docs_sync.py` checks.
- Permanently locked `"baseline"` in `tests/test_cli_scaffold.py:test_phase5_ast_dag_isolation_walls` (forbidding `normalize`, `registry`, `fetch`, `package`, `validate`, `merge`, `publish`, `audit`, `cli`, `httpx`, and `openpyxl`) and added checks `# 6` and `# 7` in `test_cli_resolve_bundled_path_monkeypatch_seam_is_live` proving `baseline diff` and `baseline diff --check-registry` dynamically observe `cli_pkg.resolve_bundled_path`.
- Completed `tests/test_baseline_diff_refresh.py` (`2,661` lines, `20` passing offline tests + `1` opt-in `@pytest.mark.local_ets2` smoke test) proving synthetic ETS2 `1.63.0.0` + Ireland DLC + stripped-root HashFS v2 E2E workflows, exhaustive multi-board readiness reporting (`gas_ie_hvo`, `gas_ie_adblue`, `gas_empty`), real unmocked Summer+Winter `--verify-build` pass/dry-run/abort rollback, and output-directory safety guards.

## TDD Gate Compliance

| Task | RED Commit | RED Failure Verified | GREEN Commit | GREEN Verification |
|------|------------|----------------------|--------------|--------------------|
| Task 1 (tracer) | `0418e60` | `pytest tests/test_baseline_diff_refresh.py -k test_cli_baseline_diff_and_refresh_end_to_end_tracer`: `1 failed` (`AssertionError`: argparse `invalid choice: 'diff' (choose from extract)`) | `68a7b35` | `ruff check`, `ruff format --check`, `basedpyright` (`0 errors`), `pytest tests/test_docs_sync.py tests/test_baseline_diff_refresh.py -m "not local_ets2"`: `30 passed in 1.35s` |
| Task 2 (auto) | — (contract test extension) | Verified AST DAG wall (`baseline/`) and `cli_pkg.resolve_bundled_path` seam checks `# 6` & `# 7` | `9d1bc3d` | `ruff check`, `ruff format --check`, `basedpyright` (`0 errors`), `pytest tests/test_cli_scaffold.py`: `18 passed in 1.63s` |
| Task 3 (auto) | — (E2E regression expansion) | Verified all 6 new E2E CLI tests + opt-in `@pytest.mark.local_ets2` smoke test | `f046a8d` | Full repo `ruff check`, `ruff format --check` (`157` files), `basedpyright` (`0` errors), `ets2-realism audit taint` (`PASSED: files_scanned=233, violations=0`), 7-suite gate (`94 passed, 3 deselected`), full offline suite (`877 passed, 35 deselected`, `91.11%` coverage >= `85%`) |

## Task Commits

Each task was committed atomically (`test(11-05):` RED preceding `feat(11-05):` GREEN):

1. **Task 1 (RED):** `0418e60` — `test(11-05): add failing E2E tracer test for baseline diff and refresh CLI`
2. **Task 1 (GREEN):** `68a7b35` — `feat(11-05): wire baseline diff/refresh CLI, readiness checklist, verify-build gate, and CLI docs`
3. **Task 2:** `9d1bc3d` — `test(11-05): lock baseline AST DAG isolation wall and resolve_bundled_path seam`
4. **Task 3:** `f046a8d` — `test(11-05): add synthetic 1.63 + Ireland DLC E2E CLI suite and local_ets2 smoke test`

**Plan metadata:** committed separately in `docs(11-05): ...` after self-check.

## Files Created/Modified

- `src/ets2_realism/cli/baseline_cmd.py` - Top-of-DAG `baseline diff` and `baseline refresh` subcommands, strict frozen Pydantic v2 5-point `RegistryReadinessReport` checklist (`_run_registry_readiness_check`), LF-only Markdown readiness renderer (`_render_readiness_markdown_sections`), and transactional Summer+Winter `--verify-build` smoke gate (`_run_verify_build_smoke`).
- `docs/CLI_REFERENCE.md` - Synchronized TOC, Exit Codes (`2` for `baseline diff --fail-on-drift`), Command Overview (`extract`, `diff`, `refresh`), and complete `baseline diff` / `baseline refresh` command documentation with every registered flag in backticks.
- `tests/test_cli_scaffold.py` - Added `"baseline"` to `wall_specs` in `test_phase5_ast_dag_isolation_walls` and checks `# 6` & `# 7` in `test_cli_resolve_bundled_path_monkeypatch_seam_is_live`.
- `tests/test_baseline_diff_refresh.py` - Added `test_cli_baseline_diff_and_refresh_end_to_end_tracer`, `test_cli_baseline_diff_live_json_markdown_and_fail_on_drift_exit_codes`, `test_cli_baseline_diff_candidate_baseline_dir_offline_and_mutual_exclusion`, `test_cli_baseline_diff_check_registry_exhaustive_five_point_checklist`, `test_cli_baseline_refresh_dry_run_update_noop_guards_and_automatic_checklist`, `test_cli_baseline_refresh_transactional_verify_build_pass_dry_run_and_abort`, and opt-in `@pytest.mark.local_ets2` `test_local_ets2_baseline_diff_smoke`.

## Decisions Made

- Enforced `--game-dir` vs `--candidate-baseline-dir` mutual exclusion directly in `_handle_baseline_diff()` rather than `argparse`'s mutually exclusive group so conflicting inputs return exit `1` per `D-08` (reserving exit `2` for `--fail-on-drift` drift/readiness gates and argparse syntax errors).
- Added `_sanitize_host_paths()` around `cli_pkg.validate_law_registry()` diagnostics inside `_run_registry_readiness_check()` so temporary directory paths or host checkout paths never appear in `--markdown` reports (`T-11-13`).
- Wrapped `build_core_edition()` exceptions inside `_run_verify_build_smoke()` with `"--verify-build failed compiling <edition>:"` so abort diagnostics clearly identify the pre-commit build gate.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- Strict `basedpyright` caught `ValidationIssue.detail` (vs `.message`) and invariant `list[Literal[...]]` inference on `migration_checklist` during Task 1 GREEN verification; both were fixed cleanly inline before committing `68a7b35`.

## Threat Mitigations Verified

- **T-11-11 (Tampering — CLI input & exit-code boundary):** `_handle_baseline_diff()` rejects simultaneous `--game-dir` and `--candidate-baseline-dir` with exit `1`, fails closed (exit `1`) on `ProtectedPayloadError`, `UnsupportedCompressionError`, `ValidationError`, `ValueError`, and `OSError`, and returns exit `2` on `--fail-on-drift` for any `BREAKING`, `ACTION_REQUIRED`, or enabled `--check-registry` issue; `_handle_baseline_refresh()` omits `--raw-cache-dir` and calls `resolve_refresh_out_dir()` before opening any archive.
- **T-11-12 (Tampering — transactional `--verify-build` gate):** `_run_verify_build_smoke()` compiles Summer and Winter Core editions inside an isolated `tempfile.TemporaryDirectory` against `staged_baseline_dir` and validates both `validate_workshop_package(..., profile="core")` and `validate_local_zip(..., profile="core")` before commit, aborting with exit `1` and leaving `out_dir` 100% byte-identical on failure.
- **T-11-13 (Information Disclosure — Markdown & temp-dir adapter):** `--markdown` writes UTF-8 no-BOM LF bytes atomically via `_write_bytes_atomic()` with zero timestamps or host filesystem paths (verified by regex and host-path assertions), and the live-install `validate_law_registry()` adapter uses a self-cleaning `tempfile.TemporaryDirectory`.
- **T-11-14 (Elevation of Privilege — AST DAG wall & docs sync):** `tests/test_cli_scaffold.py` permanently enforces the `"baseline"` AST DAG wall and live `cli_pkg.resolve_bundled_path` seam, and `tests/test_docs_sync.py` verifies 100% `docs/CLI_REFERENCE.md` parity with `build_parser()`.
- **T-11-SC (Supply chain):** `git diff pyproject.toml uv.lock` is empty and committed `data/baselines/ets2_1.62_def/` is untouched.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 11 (`PATCH-01`, `PATCH-02`, `PATCH-03`, `PATCH-04`) is 100% implemented and verified end-to-end across all 5 plans (`11-01` through `11-05`).
- Ready for Phase 11 verification and Phase 12 (`COACH-01`..`COACH-04`).
- No blockers or deferred issues.

## Self-Check: PASSED

- Verified modified files exist on disk:
  - `FOUND: src/ets2_realism/cli/baseline_cmd.py` (`873` lines, `96%` line coverage)
  - `FOUND: docs/CLI_REFERENCE.md` (UTF-8 no-BOM LF, 100% `build_parser()` parity)
  - `FOUND: tests/test_cli_scaffold.py` (`"baseline"` AST DAG wall + `cli_pkg.resolve_bundled_path` checks `# 6` & `# 7`)
  - `FOUND: tests/test_baseline_diff_refresh.py` (`2,661` lines >= `950`, `20` passing offline tests + `1` opt-in `@pytest.mark.local_ets2` test)
- Verified all 4 task commits are ancestors of `HEAD` (`f046a8d52d6edbfa9bb62bef87405f2664ea3c09`):
  - `FOUND: 0418e60` (`test(11-05): add failing E2E tracer test for baseline diff and refresh CLI`)
  - `FOUND: 68a7b35` (`feat(11-05): wire baseline diff/refresh CLI, readiness checklist, verify-build gate, and CLI docs`)
  - `FOUND: 9d1bc3d` (`test(11-05): lock baseline AST DAG isolation wall and resolve_bundled_path seam`)
  - `FOUND: f046a8d` (`test(11-05): add synthetic 1.63 + Ireland DLC E2E CLI suite and local_ets2 smoke test`)
- Verified repo-wide `ruff check`, `ruff format --check` (`157` files), `basedpyright` (`0` errors), `ets2-realism audit taint` (`PASSED: files_scanned=233, violations=0`), 7-suite gate (`94 passed, 3 deselected`), and full offline `pytest` coverage gate (`877 passed, 35 deselected`, `91.11% >= 85%`) all exit `0`.
- Verified `git diff pyproject.toml uv.lock data/baselines/ets2_1.62_def` is empty and zero untracked `.gsd/` or temporary artifacts exist.

---
*Phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli*
*Completed: 2026-12-13*
