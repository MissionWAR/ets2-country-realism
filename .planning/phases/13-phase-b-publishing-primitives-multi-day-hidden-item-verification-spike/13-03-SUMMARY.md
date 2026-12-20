---
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
plan: 03
subsystem: publish
tags: [steamcmd, totp, config-vdf, runscript, secret-scrubbing, shredding, pydantic, stdlib, tdd]

# Dependency graph
requires:
  - phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
    provides: Zero-dependency Steam Guard TOTP (`publish/totp.py`) and strict 4-key VDF writer/parser (`publish/vdf.py`) from Plan 13-01
provides:
  - Dual-mode sanitized SteamCMD Workshop runner (`src/ets2_realism/publish/steamcmd.py`) supporting post-bootstrap inline 5-char TOTP (`auth_mode="totp"`) and isolated `0700` temp `HOME`/`XDG_DATA_HOME` `config_vdf` fallback (`auth_mode="config_vdf"`)
  - Strict frozen `SteamCmdCredentials` (secret-redacting `__repr__`) and `SteamCmdPublishReceipt` DTOs with atomic UTF-8 no-BOM LF JSON serialization (`write_publish_receipt`, `load_publish_receipt`)
  - Comprehensive offline mocked-subprocess, shredding, scrubbing, auth-failure non-retry, and receipt proof test suite (`tests/test_publish_steamcmd.py`)
affects:
  - 13-04 (Selective per-edition ledger finalizer consuming `SteamCmdPublishReceipt` and `load_publish_receipt()`)
  - 13-05 (CLI `publish steamcmd-run`, `publish/workflow_summary.py`, and `publish/__init__.py` barrel re-exports)
  - 13-06 (`.github/workflows/workshop-spike.yml` and `docs/WORKSHOP_PUBLISHING.md`)

# Actuals (#2632, #3968)
actuals:
  tokens: 19207
  tasks: 3
  commits: 6
commits: 6
plan_head_before: 2e80b5cc57fb025080534daf17dc973663e935fc
plan_head_after: ce9577900adf44c930c9b1962a9fcb9689a73b5a

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Post-bootstrap ordering: run `steamcmd +quit` self-update before minting 5-char TOTP and invoking `on_dynamic_secret(code)` so cold bootstrap never expires the 30s window"
    - "Isolated 0700 temp HOME/XDG_DATA_HOME with 0600 `config.vdf` copies and 0600 `+runscript` unconditionally zero-overwritten before `unlink()` and `rmtree()` in `finally:`"
    - "Longest-first literal secret scrubbing + ConnectCache/login/>=32-char hex redaction feeding strictly allowlisted diagnostic extraction"
    - "Strict upload proof: `bootstrap_exit_code == 0`, `exit_code == 0`, explicit `Success.` (including single-line `Committing update...Success.`), zero `ERROR!`/`FAILED (`, non-command-echo `publishedfileid` stdout match, and post-run VDF parity"

key-files:
  created:
    - src/ets2_realism/publish/steamcmd.py
  modified:
    - tests/test_publish_steamcmd.py

key-decisions:
  - "Preserved post-bootstrap inline 5-char TOTP (`auth_mode='totp'`) as primary while adding isolated `0700` temp `HOME`/`XDG_DATA_HOME` `config_vdf` fallback alongside it so real `~/.local/share/Steam` and `~/Steam` are never read or mutated (D-02, T-13-13)"
  - "Required all five proof gates (`bootstrap_exit_code == 0`, `exit_code == 0`, explicit `Success.` with zero `ERROR!`/`FAILED (`, non-command-echo `publishedfileid` match in stdout, and post-run VDF `publishedfileid` parity) before setting `SteamCmdPublishReceipt.ok = True` (D-03, T-13-14)"
  - "Enforced zero blind authentication retry loops by executing a single upload invocation and mapping Steam auth errors (`Invalid Login Auth Code`, `Access Denied`, `Rate Limit Exceeded`, `Cached credentials not found`) into canonical `auth_failure_reason` codes (D-02, T-13-15)"

patterns-established:
  - "Atomic 0600 secret file writer (`os.open(..., 0o600)` + `os.chmod(..., 0o600)`) paired with `secure_shred_file()` (zero-byte overwrite + `flush()` + `fsync()` before `unlink()`) verified on normal, `TimeoutExpired`, and `OSError` paths across Windows and POSIX"
  - "Domain callback decoupling (`on_dynamic_secret: Callable[[str], None] | None`) allows CLI adapters to emit `::add-mask::<code>` while keeping `publish/steamcmd.py` 100% free of `print()` and `logging`"

requirements-completed: [PUB-02]

coverage:
  - id: D1
    description: "Post-bootstrap `+quit`-before-TOTP ordering, `0600` shredded `+runscript` with `@ShutdownOnFailedCommand 1` / `@NoPromptForPassword 1`, and scrubbed `SteamCmdPublishReceipt` wired to `publish/totp.py` and `publish/vdf.py`"
    requirement: "PUB-02"
    verification:
      - kind: integration
        ref: "tests/test_publish_steamcmd.py#test_tracer_end_to_end_steamcmd_totp_bootstrap_ordering_shred_and_receipt"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_totp_boundary_wait_occurs_after_bootstrap_and_receipt_json_roundtrips"
        status: pass
    human_judgment: false
  - id: D2
    description: "Isolated `0700` temp `HOME`/`XDG_DATA_HOME` `config_vdf` fallback leaving real `HOME` untouched, zero-byte shredding before `unlink()` on `TimeoutExpired`/`OSError`, `0600` chmod + `$RUNNER_TEMP` default, runscript injection rejection, and longest-first secret/ConnectCache/login/>=32-hex scrubbing + allowlisted diagnostics"
    requirement: "PUB-02"
    verification:
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_config_vdf_uses_isolated_temp_home_and_never_mutates_real_home"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_shreds_zero_bytes_before_unlink_on_timeout_and_oserror"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_invokes_0600_chmod_and_uses_runner_temp_env"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_rejects_runscript_injection_and_empty_or_invalid_credentials"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_scrubs_adjacent_secrets_connectcache_login_and_hex_tokens_and_allowlists_diagnostics"
        status: pass
    human_judgment: false
  - id: D3
    description: "Strict `Success.` (including single-line `Committing update...Success.`), empty/error rejection, non-command-echo `publishedfileid` and post-run VDF parity proof, bootstrap failure abort, non-retry auth-failure classification across all 4 Steam auth errors, AST DAG isolation, zero `print()`/`logging`, and zero PyPI dependency changes"
    requirement: "PUB-02"
    verification:
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_accepts_single_line_committing_update_success_and_rejects_empty_or_error_output"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_rejects_command_echo_only_publishedfileid_and_post_run_vdf_mismatch"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_bootstrap_failure_aborts_before_totp_or_upload"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_steamcmd_auth_failures_never_retry_and_classify_reason"
        status: pass
      - kind: unit
        ref: "tests/test_publish_steamcmd.py#test_publish_steamcmd_has_no_print_logging_or_cyclic_imports"
        status: pass
      - kind: unit
        ref: "tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false

# Metrics
duration: 15 min
completed: 2026-12-20
status: complete
---

# Phase 13 Plan 03: Dual-Mode Sanitized SteamCMD Runner Summary

**Zero-dependency dual-mode SteamCMD publishing runner (`publish/steamcmd.py`) enforcing post-bootstrap `+quit`-before-TOTP ordering, isolated `0700` temp `HOME` `config_vdf` fallback, `0600` zero-overwritten `+runscript`, longest-first secret scrubbing, zero blind auth retries, and strict `Success.` + `publishedfileid` + post-run VDF receipt proof**

## Performance

- **Duration:** 15 min
- **Started:** 2026-12-20T11:38:29Z
- **Completed:** 2026-12-20T11:54:07Z
- **Tasks:** 3
- **Files modified:** 2 (`src/ets2_realism/publish/steamcmd.py` created, `tests/test_publish_steamcmd.py` extended to 1,826 lines / 29 tests)

## Accomplishments

- Implemented `src/ets2_realism/publish/steamcmd.py` using strictly Python 3.12 stdlib + existing locked `pydantic` + AST-DAG-legal internal imports (`publish/totp.py`, `publish/vdf.py`, `registry/models.py`) with `RUF022`-sorted `__all__`, zero `print()`/`logging`, zero cyclic imports, and zero PyPI dependency changes (`pyproject.toml` and `uv.lock` strictly unchanged).
- Enforced strict execution ordering and credential isolation: `steamcmd +quit` bootstrap executes before `mint_steam_totp()` (including `<5s` 30s window boundary waits) and `on_dynamic_secret(code)` callback; `config_vdf` mode writes `0600` `config.vdf` strictly inside an isolated `0700` temp `HOME`/`XDG_DATA_HOME` without touching real `HOME`; `+runscript` writes `@ShutdownOnFailedCommand 1` / `@NoPromptForPassword 1` with `0600` permissions inside `$RUNNER_TEMP` (or OS tempdir); and `finally:` unconditionally zero-overwrites (`b"\x00" * size` + `flush()` + `fsync()`) every secret temp file before `unlink()` and `shutil.rmtree()`, even on `subprocess.TimeoutExpired` and `OSError`.
- Hardened output scrubbing and strict upload verification: `scrub_steamcmd_output()` performs longest-first literal secret redaction plus `ConnectCache`, `login`, and `>=32`-char hex token scrubbing before `extract_allowlisted_diagnostics()` filters safe stage lines; `classify_auth_failure()` maps all 4 Steam auth failure classes with zero blind retry loops; `evaluate_steamcmd_output()` accepts single-line `Committing update...Success.` while rejecting empty output, `ERROR!`/`FAILED (`, command-echo-only `publishedfileid` matches, and post-run VDF ID drift; and `write_publish_receipt()` / `load_publish_receipt()` provide atomic UTF-8 no-BOM LF JSON round-tripping.

## TDD Gate Compliance

All 3 tasks executed under strict `TDD_MODE=true` with machine-verified JUnit XML RED evidence (`gsd-tools check tdd-red-evidence` -> `RED_EVIDENCE_OK`) preceding each GREEN implementation commit:

| Task | RED Commit | RED Evidence (`gsd-tools check tdd-red-evidence`) | GREEN Commit | Verification |
|------|------------|---------------------------------------------------|--------------|--------------|
| Task 1 (Tracer) | `c26d22f` | `RED_EVIDENCE_OK` (`1 failed`, `ModuleNotFoundError` inside `test_tracer_end_to_end_steamcmd_totp_bootstrap_ordering_shred_and_receipt`) | `00bfcef` | `1 passed` tracer + `ruff` + `basedpyright`; Tracer feedback gate re-run passed (`⚡ Tracer verified end-to-end — expanding`) |
| Task 2 (`config_vdf` isolation, shredding, injection, scrubbing) | `c28fd1f` | `RED_EVIDENCE_OK` (`5 failed, 1 passed`: `NotImplementedError` on `config_vdf`, unhandled `TimeoutExpired`, `RUNNER_TEMP` mismatch, injection `DID NOT RAISE ValueError`, partial secret bleed `ExtendedSuffix99`) | `90ba9f9` | `6 passed` + `ruff` + `basedpyright` (`0 errors, 0 warnings`) |
| Task 3 (Strict proof, non-retry auth, receipt round-trip & hygiene) | `0546d8c` | `RED_EVIDENCE_OK` (`8 failed, 1 passed`: single-line `Committing update...Success.`, command-echo filter, bootstrap abort, 4 `classify_auth_failure` cases, receipt round-trip) | `ce95779` | `47 passed` (`tests/test_publish_steamcmd.py` + `tests/test_cli_scaffold.py`), full-repo `ruff check` / `ruff format --check` / `basedpyright` (`0 errors, 0 warnings`), `ets2-realism audit taint --json` (`233` files scanned, `0` violations), `git diff --exit-code pyproject.toml uv.lock` clean |

## Task Commits

Each TDD phase was committed atomically:

1. **Task 1 (RED):** `c26d22f` — `test(13-03): add failing tracer test for post-bootstrap TOTP SteamCMD runner`
2. **Task 1 (GREEN):** `00bfcef` — `feat(13-03): implement sanitized post-bootstrap SteamCMD runner tracer`
3. **Task 2 (RED):** `c28fd1f` — `test(13-03): add failing tests for config_vdf isolation, shredding on error, and secret scrubbing`
4. **Task 2 (GREEN):** `90ba9f9` — `feat(13-03): complete config_vdf home isolation, timeout shredding, and secret scrubbing`
5. **Task 3 (RED):** `0546d8c` — `test(13-03): add failing tests for receipt proof, non-retry auth failures, and hygiene`
6. **Task 3 (GREEN):** `ce95779` — `feat(13-03): harden receipt verification, auth failure classification, and PUB-02 runner`

## Files Created/Modified

- `src/ets2_realism/publish/steamcmd.py` — Dual-mode sanitized SteamCMD Workshop runner (`SteamAuthMode`, `SteamCmdCredentials`, `SteamCmdPublishReceipt`, `SubprocessRunner`, `validate_runscript_token`, `decode_config_vdf_b64`, `render_steamcmd_runscript`, `secure_shred_file`, `scrub_steamcmd_output`, `extract_allowlisted_diagnostics`, `classify_auth_failure`, `evaluate_steamcmd_output`, `serialize_receipt_bytes`, `write_publish_receipt`, `load_publish_receipt`, `run_steamcmd_publish`).
- `tests/test_publish_steamcmd.py` — Extended with 15 new `PUB-02` unit and mocked-subprocess integration tests (total 29 tests across `PUB-01` + `PUB-02`, 1,826 lines) covering bootstrap-before-TOTP ordering, isolated `0700` `HOME` `config_vdf`, zero-byte shredding on normal/`TimeoutExpired`/`OSError`, `0600` chmod + `$RUNNER_TEMP`, runscript injection rejection, longest-first/ConnectCache/login/`>=32`-hex scrubbing, allowlisted diagnostics, single-line `Committing update...Success.`, empty/`ERROR!`/`FAILED (` rejection, command-echo-only ID rejection, post-run VDF mismatch rejection, bootstrap abort, 4 non-retry auth failure classes, TOTP `<5s` wait ordering, atomic receipt JSON round-trip, and AST DAG / hygiene checks.

## Decisions Made

- Kept post-bootstrap inline 5-char TOTP (`auth_mode="totp"`) as primary while adding isolated `0700` temp `HOME`/`XDG_DATA_HOME` `config_vdf` fallback alongside it (`D-02`, `T-13-13`), writing both `<tmp_home>/.local/share/Steam/config/config.vdf` and `<tmp_home>/Steam/config/config.vdf` with `0600` mode and shredding both copies in `finally:`.
- Enforced strict 5-part proof (`bootstrap_exit_code == 0`, `exit_code == 0`, explicit `Success.` with zero `ERROR!`/`FAILED (`, non-command-echo `publishedfileid` stdout confirmation, and post-run VDF `"publishedfileid"` parity) while recording allowlisted stage diagnostics in `SteamCmdPublishReceipt.diagnostics` so Day 1 of `workshop-spike.yml` empirically confirms Linux `steamcmd` update stdout (`D-03`, `A1`).
- Used `os.open(..., 0o600)` + `os.chmod(..., 0o600)` for ephemeral secret files so POSIX creates them without a TOCTOU permission window while Windows test suites still verify explicit `0600` chmod invocation alongside zero-byte-before-unlink shredding (`T-13-12`).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- In Task 3 GREEN, Python 3.12 rejected inline mid-expression `(?m)` inside `_SUCCESS_MARKER_RE` (`re.error: global flags not at the start of the expression`); fixed immediately by passing `re.MULTILINE` to `re.compile(..., re.MULTILINE)` before committing `ce95779`.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `src/ets2_realism/publish/steamcmd.py` delivers the complete `SteamCmdPublishReceipt`, `load_publish_receipt()`, and `run_steamcmd_publish()` contracts ready for Wave 3 (`13-04` selective per-edition `publish/ledger.py` finalization) and Wave 4 (`13-05` `publish/workflow_summary.py`, `publish/__init__.py`, and `cli/publish_cmd.py`).
- `PUB-02` domain engine and offline mocked-subprocess test coverage are complete with zero blockers.

---
*Phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike*
*Completed: 2026-12-20*

## Self-Check: PASSED

- Created/modified files verified on disk: `src/ets2_realism/publish/steamcmd.py`, `tests/test_publish_steamcmd.py`, `13-03-SUMMARY.md`.
- Task commits verified as ancestors of `HEAD`: `c26d22f`, `00bfcef`, `c28fd1f`, `90ba9f9`, `0546d8c`, `ce95779`.
- Zero stub patterns (`TODO`/`FIXME`/`NotImplementedError`/`placeholder`) found in created source file.
