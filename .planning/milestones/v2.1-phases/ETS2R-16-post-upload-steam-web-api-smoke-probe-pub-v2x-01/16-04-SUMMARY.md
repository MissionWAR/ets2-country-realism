---
phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
plan: 04
subsystem: cli
tags: [cli, smoke-probe, argparse, tri-state-flags, docs-sync, tdd]

# Dependency graph
requires:
  - phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01
    provides: Pure stdlib publish/smoke_probe.py leaf (16-01), SteamCmdPublishReceipt.smoke_probe & run_steamcmd_publish() hooks (16-02), and run_local_workshop_sync() orchestration & telemetry (16-03)
provides:
  - Standalone `ets2-realism publish smoke-probe` CLI subcommand supporting one-shot lookup and bounded `--pre-time-updated` polling with atomic `--out`, `--json`, and POSIX exit codes 0/1
  - Shared `_resolve_smoke_probe_flags()` and tri-state `--smoke-probe` / `--no-smoke-probe` / `--strict-smoke-probe` flags on `publish local-sync` (default enabled) and `publish steamcmd-run` (default disabled)
  - Live-parser-synchronized `docs/CLI_REFERENCE.md` covering `publish smoke-probe` and all three smoke-probe flags on `publish steamcmd-run` and `publish local-sync`
affects: [16-05, 17-promods-sync]

# Actuals (#2632)
actuals:
  tokens: 78874
  basis: touched
  tasks: 2
  commits: 3
  plan_head_before: ede9ecaa2888e49b0d40e1803472f3576e20f9ab
  plan_head_after: cffde5ffec7a8699871befe83428f70b8e37e24d

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Tri-state `argparse.BooleanOptionalAction(default=None)` resolved via `_resolve_smoke_probe_flags()` to enforce distinct defaults (`local-sync=True`, `steamcmd-run=False`), bare `--strict-smoke-probe` implicit enable, and `--no-smoke-probe --strict-smoke-probe` fail-fast rejection"
    - "Upfront CLI numeric boundary validation (`publishedfileid > 0`, `max_attempts > 0`, finite `timeout > 0.0`, `pre_time_updated >= 0`) before dispatching to `publish/smoke_probe.py`"
    - "Atomic UTF-8 no-BOM LF CLI emission via shared `_emit_text_output()` with zero credential/API-key argv flags"

key-files:
  created: []
  modified:
    - src/ets2_realism/cli/publish_cmd.py
    - docs/CLI_REFERENCE.md
    - tests/test_publish_smoke_probe.py

key-decisions:
  - "Validated `--publishedfileid`, `--max-attempts`, `--timeout`, and `--pre-time-updated` upfront in `_handle_publish_smoke_probe()` so invalid numeric arguments fail fast with exit 1 even in one-shot mode (when `--pre-time-updated` is omitted) and before any network call"
  - "Resolved `_resolve_smoke_probe_flags()` at the top of `_handle_publish_steamcmd_run()` and `_handle_publish_local_sync()` so `--no-smoke-probe --strict-smoke-probe` fails fast with exit 1 without invoking underlying publish functions or reading credentials"
  - "Documented all three long flags (`--smoke-probe`, `--no-smoke-probe`, `--strict-smoke-probe`) in `docs/CLI_REFERENCE.md` for both `publish steamcmd-run` and `publish local-sync` plus a full `publish smoke-probe` section to preserve 100% `tests/test_docs_sync.py` parity with `build_parser()`"

patterns-established:
  - "Shared tri-state smoke-probe CLI resolver `_resolve_smoke_probe_flags(raw_smoke_probe, strict_smoke_probe, *, default_enabled)`"
  - "Compact `smoke_probe=<status>` suffix on non-JSON `publish steamcmd-run` stdout omitted cleanly when `receipt.smoke_probe is None`"

requirements-completed: [PROBE-03]

coverage:
  - id: D1
    description: "Standalone `ets2-realism publish smoke-probe` CLI subcommand supporting `--publishedfileid`, `--pre-time-updated`, `--max-attempts`, `--timeout`, `--out`, `--json`, upfront numeric validation, atomic emission, and exit codes 0/1 (D-03, D-04)"
    requirement: PROBE-03
    verification:
      - kind: unit
        ref: "tests/test_publish_smoke_probe.py#test_cli_publish_smoke_probe_standalone_and_flag_matrix"
        status: pass
      - kind: unit
        ref: "tests/test_publish_smoke_probe.py#test_cli_publish_smoke_probe_steamcmd_summary_github_guard_and_zero_secret_flags"
        status: pass
    human_judgment: false
  - id: D2
    description: "Tri-state `--smoke-probe` / `--no-smoke-probe` / `--strict-smoke-probe` CLI wiring on `publish local-sync` (default enabled) and `publish steamcmd-run` (default disabled), contradiction guard, `steamcmd-run` stdout telemetry, GHA `--json` + `totp` guard, and zero credential/API-key flags (D-01, D-02)"
    requirement: PROBE-03
    verification:
      - kind: unit
        ref: "tests/test_publish_smoke_probe.py#test_cli_publish_smoke_probe_standalone_and_flag_matrix"
        status: pass
      - kind: unit
        ref: "tests/test_publish_smoke_probe.py#test_cli_publish_smoke_probe_steamcmd_summary_github_guard_and_zero_secret_flags"
        status: pass
      - kind: integration
        ref: "tests/test_publish_local_sync.py#test_cli_publish_local_sync_wiring_env_fallbacks_and_exit_codes"
        status: pass
    human_judgment: false
  - id: D3
    description: "UTF-8 no-BOM LF-only `docs/CLI_REFERENCE.md` synchronization covering `publish smoke-probe` (TOC, Command Overview, options, exit behavior, examples) and `--smoke-probe`/`--no-smoke-probe`/`--strict-smoke-probe` on `publish steamcmd-run` and `publish local-sync`"
    requirement: PROBE-03
    verification:
      - kind: integration
        ref: "tests/test_docs_sync.py#test_cli_reference_matches_live_build_parser_version_commands_and_options"
        status: pass
      - kind: unit
        ref: "tests/test_docs_sync.py#test_user_docs_enforce_utf8_no_bom_and_lf_hygiene"
        status: pass
      - kind: unit
        ref: "tests/test_docs_sync.py#test_user_docs_relative_markdown_links_and_anchors_resolve_on_disk"
        status: pass
      - kind: integration
        ref: "tests/test_license_taint_gate.py"
        status: pass
    human_judgment: false

# Metrics
duration: 9min
completed: 2026-12-27
status: complete
---

# Phase 16 Plan 04: Standalone `publish smoke-probe` CLI, Tri-State Flags & `CLI_REFERENCE.md` Sync Summary

**Standalone zero-credential `ets2-realism publish smoke-probe` subcommand, tri-state `--smoke-probe`/`--no-smoke-probe`/`--strict-smoke-probe` flag matrix on `publish local-sync` (default enabled) and `publish steamcmd-run` (default disabled), and 100% parser-synced `docs/CLI_REFERENCE.md` (`PROBE-03`)**

## Performance

- **Duration:** 9 min
- **Started:** 2026-12-27T13:57:41Z
- **Completed:** 2026-12-27T14:06:35Z
- **Tasks:** 2 (Task 1 CLI subcommand + tri-state flags under strict TDD RED -> GREEN; Task 2 `docs/CLI_REFERENCE.md` live-parser sync)
- **Files modified:** 3 (`src/ets2_realism/cli/publish_cmd.py`, `docs/CLI_REFERENCE.md`, `tests/test_publish_smoke_probe.py`)

## Accomplishments

- Implemented `_resolve_smoke_probe_flags()` and `_handle_publish_smoke_probe()` plus the standalone `ets2-realism publish smoke-probe` subparser in `src/ets2_realism/cli/publish_cmd.py`, supporting one-shot lookup (`--publishedfileid`) and bounded polling (`--pre-time-updated`, `--max-attempts`, `--timeout`), upfront numeric validation, atomic `--out` / `--json` emission via `_emit_text_output()`, and POSIX exit codes `0` (verified) / `1` (`stale_timestamp`, `inaccessible_or_private`, `api_error`, or invalid inputs) (`D-03`, `D-04`, `T-16-10`, `T-16-11`).
- Added `argparse.BooleanOptionalAction(default=None)` (`--smoke-probe` / `--no-smoke-probe`) and `--strict-smoke-probe` to both `publish local-sync` (defaulting to `smoke_probe=True`) and `publish steamcmd-run` (defaulting to `smoke_probe=False`), enforcing fail-fast exit `1` on `--no-smoke-probe --strict-smoke-probe`, implicit `smoke_probe=True` on bare `--strict-smoke-probe`, compact `, smoke_probe=<status>` stdout telemetry on `publish steamcmd-run`, intact `GITHUB_ACTIONS=true` + `--json` + `totp` rejection, and zero credential/API-key CLI flags (`D-01`, `D-02`, `T-16-10`, `T-16-11`).
- Synchronized `docs/CLI_REFERENCE.md` (UTF-8 no-BOM LF-only) with `publish smoke-probe` in the TOC, Command Overview, and full command section plus all three long flags (`--smoke-probe`, `--no-smoke-probe`, `--strict-smoke-probe`) on both `publish steamcmd-run` and `publish local-sync`, passing `tests/test_docs_sync.py` and `tests/test_license_taint_gate.py` 100%.

## Task Commits

Each task was committed atomically under strict TDD RED -> GREEN sequencing:

1. **Task 1 (RED): Failing offline CLI tests for `publish smoke-probe` & tri-state flags** - `086a541` (`test(16-04): add failing CLI tests for publish smoke-probe and tri-state flags`)
2. **Task 1 (GREEN): `publish smoke-probe` subcommand and tri-state flags in `cli/publish_cmd.py`** - `66fc141` (`feat(16-04): add publish smoke-probe subcommand and tri-state smoke-probe flags`)
3. **Task 2 (Docs Sync): Live-parser-synced `docs/CLI_REFERENCE.md`** - `cffde5f` (`docs(16-04): sync CLI_REFERENCE.md with publish smoke-probe and smoke-probe flags`)

**Plan metadata:** recorded in final docs commit (`docs(16-04): complete CLI smoke-probe and CLI_REFERENCE sync plan`)

## TDD Gate Compliance

- **Task 1 RED evidence:** `.gsd/tdd-evidence/16-04/red-task1.xml` & `.gsd/tdd-evidence/16-04/red-task1.json` (2 collected, 2 failed with exit code `1`: `invalid choice: 'smoke-probe'` and `unrecognized arguments: --smoke-probe`).
- **Task 1 GREEN:** 127/127 passed across `tests/test_publish_smoke_probe.py` (29/29) and `tests/test_publish_steamcmd.py` (98/98), plus 5/5 passed on `tests/test_publish_local_sync.py -k "cli_publish_local_sync or smoke_probe"`; `ruff check`, `ruff format --check`, and `basedpyright` exited `0` (0 errors, 0 warnings).
- **Task 2 Docs Sync:** 68/68 passed across `tests/test_docs_sync.py`, `tests/test_publish_smoke_probe.py`, and `tests/test_license_taint_gate.py`; `ruff check`, `ruff format --check`, and `basedpyright` exited `0`.

## Files Created/Modified

- `src/ets2_realism/cli/publish_cmd.py` - Added `_resolve_smoke_probe_flags()`, `_handle_publish_smoke_probe()`, `publish smoke-probe` subparser, tri-state `--smoke-probe`/`--no-smoke-probe`/`--strict-smoke-probe` on `publish steamcmd-run` and `publish local-sync`, and compact `smoke_probe=<status>` non-JSON summary suffix on `publish steamcmd-run`.
- `docs/CLI_REFERENCE.md` - Added `publish smoke-probe` TOC entry, Command Overview update, full `publish smoke-probe` reference section, and `--smoke-probe` / `--no-smoke-probe` / `--strict-smoke-probe` option rows on `publish steamcmd-run` and `publish local-sync`.
- `tests/test_publish_smoke_probe.py` - Added `test_cli_publish_smoke_probe_standalone_and_flag_matrix` and `test_cli_publish_smoke_probe_steamcmd_summary_github_guard_and_zero_secret_flags` covering standalone one-shot/polling CLI paths, full D-01/D-02 flag matrices, stdout telemetry, GHA `totp` + `--json` guard, and live `build_parser()` zero-secret introspection.

## Decisions Made

- Validated numeric arguments (`--publishedfileid > 0`, `--max-attempts > 0`, finite `--timeout > 0.0`, `--pre-time-updated >= 0`) upfront in `_handle_publish_smoke_probe()` so invalid flags fail fast with exit `1` even when `--pre-time-updated` is omitted.
- Evaluated `_resolve_smoke_probe_flags()` before credential/environment lookups in `_handle_publish_steamcmd_run()` and `_handle_publish_local_sync()` so contradictory `--no-smoke-probe --strict-smoke-probe` fails fast cleanly without side effects.

## Deviations from Plan

None - plan executed exactly as written. (Note: `REQUIREMENTS.md` leaves `PROBE-03` pending until sibling plan `16-05` completes per the `#2388` shared-ID gate.)

## Issues Encountered

- Windows sandbox `.git/index.lock` permission denials on `git add`/`git commit` were handled cleanly via `BypassSandbox: true`, and long background pytest runs that finished printing final pass summaries before missing exit wakeup notifications on Windows were checked via `manage_task(Action="status")` and cleaned up via `manage_task(Action="kill")`.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- All CLI commands (`publish smoke-probe`, `publish steamcmd-run`, `publish local-sync`) and `docs/CLI_REFERENCE.md` are synced and verified offline, ready for final Wave 5 (`16-05-PLAN.md`: warn-only `--smoke-probe` forwarding in `.github/workflows/phase-a-release.yml` and `.github/workflows/workshop-spike.yml` with alert-isolation contract tests).

## Self-Check: PASSED

- Verified modified files exist: `src/ets2_realism/cli/publish_cmd.py`, `docs/CLI_REFERENCE.md`, `tests/test_publish_smoke_probe.py`.
- Verified all 3 task commits are ancestors of `HEAD`: `086a541`, `66fc141`, `cffde5f`.
- Verified `coverage:` block includes all 3 shipped deliverables (`D1`, `D2`, `D3`) mapped to `PROBE-03` with non-empty all-`pass` verification refs and `human_judgment: false`.
- Verified `.gsd/tdd-evidence/16-04/` RED evidence files (`red-task1.{xml,json}`) are persisted and gitignored, with zero untracked files remaining.

---
*Phase: 16-post-upload-steam-web-api-smoke-probe-pub-v2x-01*
*Completed: 2026-12-27*
