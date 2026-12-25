---
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
plan: 05
subsystem: cli
tags: [cli, publish, steamcmd, anomaly-gate, ledger, workflow-summary, barrel, docs-sync, tdd]

# Dependency graph
requires:
  - phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
    provides: "Zero-dependency TOTP & 4-key VDF staging (13-01), Core-vs-Extended anomaly gate (13-02), sanitized SteamCMD runner (13-03), and decoupled candidate_state + selective ledger finalizer (13-04)"
provides:
  - "Sanitized `render_publish_receipt_step_summary_markdown()` in `src/ets2_realism/publish/workflow_summary.py`"
  - "Complete 82-export `RUF022` isort-sorted `src/ets2_realism/publish/__init__.py` public barrel"
  - "4 new `ets2-realism publish` CLI subcommands (`gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`) plus `format-summary --mode receipt-summary` in `src/ets2_realism/cli/publish_cmd.py`"
  - "Synchronized `docs/CLI_REFERENCE.md` matching live `build_parser()` (including Exit Code 2 and `STEAM_*` environment variables)"
affects:
  - 13-06 (`.github/workflows/workshop-spike.yml` and `docs/WORKSHOP_PUBLISHING.md` invoking these CLI subcommands)
  - 14 (Phase B automated Friday Workshop publishing workflow)

# Actuals (#2632, #3968)
actuals:
  tokens: 25230
  tasks: 3
  commits: 6
commits: 6
plan_head_before: f8936c1816575baac7c2c6c47f59b8f1a27c7361
plan_head_after: b4e216ba2e1bb3234564d490d504014fa1e9b966

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Env-only SteamCMD CLI credential marshaling (`_read_steamcmd_credentials_from_env`) with zero secret CLI argv flags and flushed `::add-mask::<code>` callback strictly under `GITHUB_ACTIONS=true`"
    - "Explicit runtime dependency binding (`runner=subprocess.run, clock=time.time, sleeper=time.sleep`) at CLI boundary so subprocess and clock monkeypatching works transparently across CLI integration tests"
    - "Strict POSIX exit-code translation (`publish gate`: 0 allow / 2 blocked / 1 error; `publish steamcmd-run`: 0 iff `receipt.ok` else 1 with unconditional sanitized `--receipt-out` persistence)"

key-files:
  created: []
  modified:
    - src/ets2_realism/publish/workflow_summary.py
    - src/ets2_realism/publish/__init__.py
    - src/ets2_realism/cli/publish_cmd.py
    - docs/CLI_REFERENCE.md
    - tests/test_publish_gate.py
    - tests/test_publish_steamcmd.py
    - tests/test_workflow_summary.py

key-decisions:
  - "Updated `tests/test_workflow_summary.py::test_publish_barrel_exports_workflow_summary_renderers` to enforce Ruff `RUF022` isort-style `__all__` ordering (ALL_CAPS -> CamelCase -> lowercase) rather than raw ASCII sort so `publish/__init__.py` exports all 82 Phase A & Phase B symbols with zero `RUF022` warnings"
  - "Passed `runner=subprocess.run, clock=time.time, sleeper=time.sleep` explicitly from `_handle_publish_steamcmd_run()` into `run_steamcmd_publish()` so test monkeypatching of stdlib `subprocess.run` and `time` is not bypassed by definition-time defaults"
  - "Synchronized `docs/CLI_REFERENCE.md` immediately in Wave 4 for all 4 new `publish` subcommands, `receipt-summary`, Exit Code 2, and `STEAM_*` environment variables while deferring the relative `WORKSHOP_PUBLISHING.md` cross-link to Plan `13-06` so `tests/test_docs_sync.py` remains 100% green"

patterns-established:
  - "All 6 `publish` subcommands (`release`, `format-summary`, `gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`) delegate cleanly to `ets2_realism.publish` barrel exports and shared `_emit_text_output()` atomic/append helpers"
  - "Receipt step-summary Markdown sanitizes every dynamic receipt field and allowlisted diagnostic line via `_sanitize_markdown_inline()` before inode-preserving `--out ... --append` emission"

requirements-completed: [PUB-01, PUB-02, PUB-03, PUB-04]

coverage:
  - id: D1
    description: "Sanitized `render_publish_receipt_step_summary_markdown()`, 82-export `RUF022`-sorted `publish/__init__.py` barrel, `publish gate` (`0`/`2`/`1`) CLI, and `publish format-summary --mode receipt-summary` (`--out`/`--append` inode preservation & injection neutralization)"
    requirement: "PUB-03"
    verification:
      - kind: integration
        ref: "tests/test_publish_gate.py#test_tracer_cli_publish_gate_and_receipt_step_summary_and_barrel_exports"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_render_publish_receipt_step_summary_pass_fail_and_sanitization"
        status: pass
      - kind: unit
        ref: "tests/test_workflow_summary.py#test_publish_barrel_exports_workflow_summary_renderers"
        status: pass
    human_judgment: false
  - id: D2
    description: "`publish steamcmd-prep` (`--layout dir|zip`, Offline SCS Validation, BOM check, error exits) and `publish steamcmd-run` (zero credential argv flags, env-only `STEAM_*`, `GITHUB_ACTIONS=true` flushed `::add-mask::`, local `--json`, `config_vdf`, and unconditional sanitized `--receipt-out` persistence)"
    requirement: "PUB-02"
    verification:
      - kind: integration
        ref: "tests/test_publish_steamcmd.py#test_cli_publish_steamcmd_prep_dir_and_zip_and_error_exits"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_cli_publish_steamcmd_run_forbids_credential_argv_flags_and_rejects_missing_env"
        status: pass
      - kind: integration
        ref: "tests/test_publish_steamcmd.py#test_cli_publish_steamcmd_run_totp_masks_dynamic_code_in_github_actions_and_writes_receipt"
        status: pass
      - kind: integration
        ref: "tests/test_publish_steamcmd.py#test_cli_publish_steamcmd_run_local_json_and_config_vdf_and_failure_receipt_exit_1"
        status: pass
    human_judgment: false
  - id: D3
    description: "`publish finalize-ledger` CLI (selective partial-publish ledger & changelog promotion, zero-receipt no-op, duplicate/stale/missing/half-dir error exits), 6-subcommand `publish --help` + zero-print/logging AST hygiene, and Wave 4 synchronized `docs/CLI_REFERENCE.md`"
    requirement: "PUB-04"
    verification:
      - kind: integration
        ref: "tests/test_publish_gate.py#test_cli_publish_finalize_ledger_partial_publish_and_selective_changelog_promotion"
        status: pass
      - kind: integration
        ref: "tests/test_publish_gate.py#test_cli_publish_finalize_ledger_zero_receipts_noop_and_error_exits"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_cli_publish_help_lists_all_six_subcommands_and_domain_modules_have_no_print_or_logging"
        status: pass
      - kind: unit
        ref: "tests/test_docs_sync.py#test_cli_reference_matches_live_build_parser_version_commands_and_options"
        status: pass
      - kind: unit
        ref: "tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false

# Metrics
duration: 17 min
completed: 2026-12-20
status: complete
---

# Phase 13 Plan 05: Publish Barrel, Receipt Summary & CLI Subcommands Integration Summary

**Wired all 82 Phase A & Phase B `publish/` barrel exports (`RUF022`-sorted), sanitized `render_publish_receipt_step_summary_markdown()`, 4 new `ets2-realism publish` CLI subcommands (`gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`), `format-summary --mode receipt-summary`, and synchronized `docs/CLI_REFERENCE.md`**

## Performance

- **Duration:** 17 min
- **Started:** 2026-12-20T12:37:00Z
- **Completed:** 2026-12-20T12:54:16Z
- **Tasks:** 3
- **Files modified:** 7 (`src/ets2_realism/publish/workflow_summary.py`, `src/ets2_realism/publish/__init__.py`, `src/ets2_realism/cli/publish_cmd.py`, `docs/CLI_REFERENCE.md`, `tests/test_publish_gate.py`, `tests/test_publish_steamcmd.py`, `tests/test_workflow_summary.py`)

## Accomplishments

- Implemented `render_publish_receipt_step_summary_markdown(receipt: SteamCmdPublishReceipt) -> str` in `src/ets2_realism/publish/workflow_summary.py`, sanitizing every dynamic field (`edition`, `layout`, `auth_mode`, `package_version`, `payload_sha256`, `auth_failure_reason`, `error_summary`, and every allowlisted diagnostic line) through `_sanitize_markdown_inline()` with zero `print()`/`logging` or `fetch/` imports.
- Updated `src/ets2_realism/publish/__init__.py` to re-export all 82 public constants, type aliases, models, and functions across `changelog.py`, `gate.py`, `ledger.py`, `release.py`, `steamcmd.py`, `totp.py`, `vdf.py`, and `workflow_summary.py` in `RUF022` isort-style sorted `__all__` order (22 ALL_CAPS -> 17 CamelCase -> 43 lowercase), updating `tests/test_workflow_summary.py` accordingly while keeping all AST DAG isolation walls green.
- Extended `src/ets2_realism/cli/publish_cmd.py` with `format-summary --mode receipt-summary --receipt` and 4 new subcommands (`gate` returning strict `0`/`2`/`1`, `steamcmd-prep` supporting `--layout dir|zip` + BOM rejection + Offline SCS Validation, `steamcmd-run` enforcing zero secret CLI argv flags + env-only `STEAM_*` credentials + flushed `::add-mask::<code>` under `GITHUB_ACTIONS=true` + unconditional sanitized `--receipt-out`, and `finalize-ledger` performing selective per-edition ledger and changelog advancement) while keeping existing `publish release --write-state` and legacy `format-summary` modes 100% backward-compatible.
- Synchronized `docs/CLI_REFERENCE.md` in Wave 4 with live `build_parser()` (TOC, Exit Code 2, Command Overview, `publish format-summary --receipt` / `receipt-summary`, `publish gate`, `publish steamcmd-prep`, `publish steamcmd-run`, `publish finalize-ledger`, and `STEAM_*` environment variables), verified by `154 passed` across `test_publish_steamcmd.py`, `test_publish_gate.py`, `test_workflow_summary.py`, `test_publish_release.py`, `test_publish_ledger.py`, `test_cli_scaffold.py`, and `test_docs_sync.py`, full-repo `ruff check`, `ruff format --check` (`164 files already formatted`), `basedpyright` (`0 errors, 0 warnings`), `ets2-realism audit taint --json` (`233 files scanned, 0 violations`), and `git diff --exit-code pyproject.toml uv.lock` (`0`).

## TDD Gate Compliance

All 3 tasks executed under strict `TDD_MODE=true` with machine-verified JUnit XML RED evidence (`gsd-tools check tdd-red-evidence` -> `RED_EVIDENCE_OK`) preceding each GREEN implementation commit:

| Task | RED Commit | RED Evidence (`gsd-tools check tdd-red-evidence`) | GREEN Commit | Verification |
|------|------------|---------------------------------------------------|--------------|--------------|
| Task 1 (Tracer: barrel, receipt summary, `gate`, `receipt-summary`) | `1a77d4f` | `RED_EVIDENCE_OK` (`2 failed`: `assert 2 == 0` on unregistered `publish gate` + `ImportError` on `render_publish_receipt_step_summary_markdown`) | `bf14561` | `76 passed` (`test_publish_gate.py`, `test_workflow_summary.py`, `test_cli_scaffold.py`) + `ruff` + `basedpyright`; Tracer feedback gate passed (`⚡ Tracer verified end-to-end — expanding`, `3 passed` in `0.34s`) |
| Task 2 (`publish steamcmd-prep` & `publish steamcmd-run`) | `5387cd5` | `RED_EVIDENCE_OK` (`4 failed`: unregistered `steamcmd-prep` and `steamcmd-run` subcommands) | `3f6d801` | `33 passed` (`tests/test_publish_steamcmd.py`) + `ruff` + `basedpyright` (`0 errors, 0 warnings`) |
| Task 3 (`publish finalize-ledger`, `CLI_REFERENCE.md`, Wave 4 gate) | `3ee003f` | `RED_EVIDENCE_OK` (`3 failed`: unregistered `finalize-ledger` subcommand & missing `'finalize-ledger'` in `publish --help`) | `b4e216b` | `154 passed` (`test_publish_steamcmd.py`, `test_publish_gate.py`, `test_workflow_summary.py`, `test_publish_release.py`, `test_publish_ledger.py`, `test_cli_scaffold.py`, `test_docs_sync.py`), full-repo `ruff check` / `ruff format --check` / `basedpyright` (`0 errors, 0 warnings`), `ets2-realism audit taint --json` (`0` violations), `git diff --exit-code pyproject.toml uv.lock` clean |

## Task Commits

Each TDD phase was committed atomically:

1. **Task 1 (RED):** `1a77d4f` — `test(13-05): add failing tracer tests for publish gate CLI, receipt summary, and barrel exports`
2. **Task 1 (GREEN):** `bf14561` — `feat(13-05): wire publish barrel, receipt step summary, publish gate CLI, and receipt-summary mode`
3. **Task 2 (RED):** `5387cd5` — `test(13-05): add failing CLI tests for publish steamcmd-prep and steamcmd-run`
4. **Task 2 (GREEN):** `3f6d801` — `feat(13-05): wire publish steamcmd-prep and publish steamcmd-run CLI subcommands`
5. **Task 3 (RED):** `3ee003f` — `test(13-05): add failing CLI tests for publish finalize-ledger and subcommand inventory`
6. **Task 3 (GREEN):** `b4e216b` — `feat(13-05): wire publish finalize-ledger CLI, sync CLI reference, and complete Wave 4 integration`

## Files Created/Modified

- `src/ets2_realism/publish/workflow_summary.py` — Added `render_publish_receipt_step_summary_markdown()` with `_sanitize_markdown_inline()` sanitization across all dynamic receipt fields and allowlisted diagnostics.
- `src/ets2_realism/publish/__init__.py` — Re-exported all 82 Phase A and Phase B public symbols in `RUF022` isort-style sorted `__all__` order.
- `src/ets2_realism/cli/publish_cmd.py` — Extended `format-summary` with `--mode receipt-summary` / `--receipt` and registered `gate`, `steamcmd-prep`, `steamcmd-run`, and `finalize-ledger`.
- `docs/CLI_REFERENCE.md` — Synchronized TOC, Exit Code 2, Command Overview, `publish format-summary`, new `publish` subcommands, and `STEAM_*` environment variables with live `build_parser()`.
- `tests/test_publish_gate.py` — Added Wave 4 CLI integration tests for `publish gate`, `publish format-summary --mode receipt-summary`, `render_publish_receipt_step_summary_markdown()`, `publish finalize-ledger`, and 6-subcommand / AST hygiene verification.
- `tests/test_publish_steamcmd.py` — Added Wave 4 CLI integration and security tests for `publish steamcmd-prep` (`dir`/`zip`/errors) and `publish steamcmd-run` (zero credential flags, env fail-fast, `GITHUB_ACTIONS=true` `::add-mask::`, local `--json`, `config_vdf`, and receipt-on-failure exit `1`).
- `tests/test_workflow_summary.py` — Updated `test_publish_barrel_exports_workflow_summary_renderers` to validate `render_publish_receipt_step_summary_markdown` and `RUF022` isort-style barrel ordering.

## Decisions Made

- Enforced Ruff `RUF022` isort-style `__all__` sorting (ALL_CAPS -> CamelCase -> lowercase) in both `publish/__init__.py` and `tests/test_workflow_summary.py` so the 82-export barrel satisfies `ruff check` and tests without conflict.
- Explicitly forwarded `runner=subprocess.run, clock=time.time, sleeper=time.sleep` from `_handle_publish_steamcmd_run()` to `run_steamcmd_publish()` so runtime monkeypatching of stdlib `subprocess.run` and `time` works cleanly across CLI tests rather than binding definition-time defaults.
- Deferred the relative `WORKSHOP_PUBLISHING.md` cross-link in `docs/CLI_REFERENCE.md` to Plan `13-06` (Wave 5) while syncing all live parser commands, flags, TOC anchors, Exit Code 2, and `STEAM_*` variables in Wave 4 so `tests/test_docs_sync.py` stays green across every wave.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- In Task 1 GREEN, Windows `Path.write_text()` without `newline="\n"` inserted `\r\n` into the test's own pre-existing `# Existing Header` prefix before `--append`; switched the test seed to `write_bytes(b"# Existing Header\n\n")` so LF-only output verification checked both prefix and appended receipt bytes cleanly.
- In Task 2 GREEN, `basedpyright` flagged an untyped `lambda _s: None` in the new CLI test; replaced with a typed `_noop_sleep(_seconds: float) -> None` helper before committing `3f6d801`.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- All 6 `ets2-realism publish` subcommands (`release`, `format-summary`, `gate`, `steamcmd-prep`, `steamcmd-run`, `finalize-ledger`), the 82-export `ets2_realism.publish` barrel, and synchronized `docs/CLI_REFERENCE.md` are complete and offline-verified — ready for Wave 5 (`13-06` `.github/workflows/workshop-spike.yml`, `docs/WORKSHOP_PUBLISHING.md`, and `tests/test_publish_workflow.py`).
- Requirements `PUB-01`, `PUB-02`, `PUB-03`, and `PUB-04` are fully wired end-to-end across domain modules, public barrel, CLI, tests, and CLI reference with zero blockers.

---
*Phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike*
*Completed: 2026-12-20*

## Self-Check: PASSED

- Modified files verified on disk: `src/ets2_realism/publish/workflow_summary.py`, `src/ets2_realism/publish/__init__.py`, `src/ets2_realism/cli/publish_cmd.py`, `docs/CLI_REFERENCE.md`, `tests/test_publish_gate.py`, `tests/test_publish_steamcmd.py`, `tests/test_workflow_summary.py`, `13-05-SUMMARY.md`.
- Task commits verified as ancestors of `HEAD`: `1a77d4f`, `bf14561`, `5387cd5`, `3f6d801`, `3ee003f`, `b4e216b`.
- Zero stub patterns (`TODO`/`FIXME`/`NotImplementedError`/`placeholder`) found in modified source files.
