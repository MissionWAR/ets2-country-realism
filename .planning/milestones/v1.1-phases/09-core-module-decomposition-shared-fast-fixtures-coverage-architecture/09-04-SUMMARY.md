---
phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
plan: "04"
subsystem: cli
tags: [cli, argparse, quarantine, monkeypatch, refactor, audit-isolation]

# Dependency graph
requires:
  - phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
    provides: "09-01 validate/workshop.py 3-module split and 09-02 merge/compose.py 5-stage decomposition"
  - phase: 07-standalone-wheel-packaging-platform-discovery-dynamic-anchor-year
    provides: "resolve_bundled_path() in paths.py and standalone wheel entrypoints"
  - phase: 08-live-feed-fx-reliability-bounded-concurrency-live-canaries
    provides: "run_price_fetch(), redact_url_secrets(), and LO-01 lazy baseline_dir resolution"
provides:
  - "Modular src/ets2_realism/cli/ package foundation (__init__.py, __main__.py, _common.py, quarantined audit_cmd.py, vfs_cmd.py, baseline_cmd.py, and temporary non-audit _legacy.py) replacing monolithic src/ets2_realism/cli.py"
  - "Root CLI router exporting CommandHandler, build_parser, main, resolve_bundled_path, run_price_fetch, and validate_law_registry in RUF022-sorted __all__"
  - "Quarantined src/ets2_realism/cli/audit_cmd.py as the SOLE repository importer of ets2_realism.audit outside src/ets2_realism/audit/"
  - "Shared _SubparsersRegistrar Protocol, _make_help_handler, _parse_iso_date_arg, _write_bytes_atomic, and add_* argument registration helpers in cli/_common.py"
  - "Minimal 2-line cli.py -> cli lockstep update in tests/test_cli_scaffold.py"
affects:
  - "09-07-PLAN (extracts remaining 6 domains from cli/_legacy.py and deletes _legacy.py)"
  - "09-08-PLAN (modernizes tests/test_cli_scaffold.py with intra-cli/ audit_cmd.py-only AST quarantine wall)"
  - "Phase 10 CI-01 (adds publish format-summary and audit format-summary subcommands)"

# Actuals (#2632) & measured commit ledger (#3968)
actuals:
  tokens: 17082
  tasks: 2
  commits: 2
plan_head_before: 0bd9030acd20331cdeeac7f87ec0fcfbb0ce3207
plan_head_after: b68ec1e65cbbad8d73b140bbad4ff0973158f32d

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Cycle-free monkeypatch seam resolution via function-local `import ets2_realism.cli as cli_pkg` inside runtime _handle_* functions"
    - "Structural typing Protocol `_SubparsersRegistrar` in cli/_common.py avoiding private `argparse._SubParsersAction` usage under basedpyright --strict"
    - "Intra-package CC BY-SA audit quarantine: cli/audit_cmd.py is the sole importer of ets2_realism.audit while cli/__init__.py imports only register_audit_parser"

key-files:
  created:
    - src/ets2_realism/cli/__init__.py
    - src/ets2_realism/cli/__main__.py
    - src/ets2_realism/cli/_common.py
    - src/ets2_realism/cli/audit_cmd.py
    - src/ets2_realism/cli/_legacy.py
    - src/ets2_realism/cli/vfs_cmd.py
    - src/ets2_realism/cli/baseline_cmd.py
  modified:
    - tests/test_cli_scaffold.py
  deleted:
    - src/ets2_realism/cli.py

key-decisions:
  - "Used a structural Protocol `_SubparsersRegistrar` in cli/_common.py so every `register_*_parser` function passes basedpyright --strict with zero private `argparse._SubParsersAction` imports or ignores"
  - "Preserved exact original top-level subcommand registration order (`vfs`, `baseline`, `registry`, `package`, `validate`, `publish`, `fetch`, `compose-local`, `audit`) and exact per-flag help strings across all subparsers"
  - "Resolved `resolve_bundled_path`, `validate_law_registry`, and `run_price_fetch` dynamically through function-local `import ets2_realism.cli as cli_pkg` to avoid import cycles while keeping all 3 live test monkeypatch seams intact"

patterns-established:
  - "Per-domain CLI command modules expose a single `register_<domain>_parser(subparsers: _SubparsersRegistrar) -> None` in `__all__` and reuse `cli/_common.py` argument helpers"
  - "Only `src/ets2_realism/cli/audit_cmd.py` may import `ets2_realism.audit`; all other `cli/*.py` modules remain strictly free of audit imports"

requirements-completed:
  - ARCH-02

coverage:
  - id: D1
    description: "Replaced monolithic src/ets2_realism/cli.py with modular src/ets2_realism/cli/ package foundation (__init__.py, __main__.py, _common.py, quarantined audit_cmd.py, temporary _legacy.py) preserving ets2_realism.cli:main, build_parser(), python -m ets2_realism.cli, and all 3 live monkeypatch seams (run_price_fetch, validate_law_registry, resolve_bundled_path)"
    requirement: "ARCH-02"
    verification:
      - kind: integration
        ref: "uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -m ets2_realism.cli --version (0 errors, 0 warnings, 143 files formatted)"
        status: pass
      - kind: unit
        ref: "tests/test_cli_scaffold.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_fetch_fx.py tests/test_fetch_pipeline.py tests/test_publish_release.py (all 3 monkeypatch seams + audit quarantine verified, 0 failures)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Extracted cli/vfs_cmd.py and cli/baseline_cmd.py from cli/_legacy.py and wired both into cli/__init__.py in exact original subcommand order with zero ets2_realism.audit imports"
    requirement: "ARCH-02"
    verification:
      - kind: integration
        ref: "uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_audit_osm_speeds.py tests/test_license_taint_gate.py tests/test_fetch_fx.py tests/test_fetch_pipeline.py tests/test_publish_release.py tests/test_vfs_archives.py tests/test_vfs_stack.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py -m 'not live_network and not local_ets2 and not local_promods' -q --tb=short (163 passed, 2 deselected)"
        status: pass
    human_judgment: false

# Metrics
duration: 10min
completed: 2026-12-06
status: complete
---

# Phase 09 Plan 04: Modular `cli/` Package Foundation, Quarantined `audit_cmd.py`, `vfs_cmd.py` & `baseline_cmd.py` Summary

**Replaced the monolithic 1,996-line `src/ets2_realism/cli.py` with the modular `src/ets2_realism/cli/` package foundation (`__init__.py`, `__main__.py`, `_common.py`, quarantined `audit_cmd.py`, `vfs_cmd.py`, `baseline_cmd.py`, and temporary non-audit `_legacy.py`) while preserving `ets2_realism.cli:main`, `python -m ets2_realism.cli`, exact subcommand order/flags, and all 3 live monkeypatch seams.**

## Performance

- **Duration:** 10 min
- **Started:** 2026-12-06T11:56:35Z
- **Completed:** 2026-12-06T12:07:02Z
- **Tasks:** 2
- **Files modified:** 9 (7 created, 1 modified, 1 deleted)

## Accomplishments
- Replaced `src/ets2_realism/cli.py` (deleted via `git rm`) with `src/ets2_realism/cli/__init__.py` exporting `CommandHandler`, `build_parser`, `main`, `resolve_bundled_path`, `run_price_fetch`, and `validate_law_registry` in RUF022-sorted `__all__`, plus `src/ets2_realism/cli/__main__.py` preserving `python -m ets2_realism.cli`.
- Created `src/ets2_realism/cli/_common.py` with `CommandHandler`, structural `_SubparsersRegistrar` Protocol, `_make_help_handler`, `_parse_iso_date_arg`, `_write_bytes_atomic`, and shared `add_registry_path_args`, `add_baseline_dir_arg`, `add_prices_lock_arg`, `add_author_arg`, and `add_json_arg` helpers.
- Isolated all `ets2_realism.audit` imports exclusively inside `src/ets2_realism/cli/audit_cmd.py` (`osm-speeds` and `taint`), preserving `redact_url_secrets(str(exc))`, finite positive `--timeout` validation, `_write_bytes_atomic`, and dynamic `resolve_bundled_path` lookup via function-local `import ets2_realism.cli as cli_pkg`.
- Extracted `src/ets2_realism/cli/vfs_cmd.py` (`vfs inspect`) and `src/ets2_realism/cli/baseline_cmd.py` (`baseline extract`) from temporary `src/ets2_realism/cli/_legacy.py` and wired them into `cli/__init__.py` in exact original subcommand order (`vfs`, `baseline`, `registry`, `package`, `validate`, `publish`, `fetch`, `compose-local`, `audit`).
- Applied the minimal 2-line `"cli.py"` -> `"cli"` lockstep update in `tests/test_cli_scaffold.py` while passing all 163 CI-safe tests across 10 CLI/audit/FX/publish/VFS/baseline test modules with 0 `ruff` and 0 `basedpyright --strict` diagnostics.

## Task Commits

Each task was committed atomically:

1. **Task 1: Replace cli.py with cli/ package tracer (__init__.py, __main__.py, _common.py, quarantined audit_cmd.py, temporary _legacy.py) and 2-line scaffold lockstep** - `b019eff` (refactor)
2. **Task 2: Extract vfs_cmd.py and baseline_cmd.py from _legacy.py and wire into cli/__init__.py** - `b68ec1e` (refactor)

## Files Created/Modified
- `src/ets2_realism/cli/__init__.py` - Root CLI router exporting `CommandHandler`, `build_parser`, `main`, and the 3 live monkeypatch seams (`resolve_bundled_path`, `run_price_fetch`, `validate_law_registry`).
- `src/ets2_realism/cli/__main__.py` - Module entrypoint invoking `raise SystemExit(main())` for `python -m ets2_realism.cli`.
- `src/ets2_realism/cli/_common.py` - Shared `CommandHandler`, `_SubparsersRegistrar` Protocol, `_make_help_handler`, `_parse_iso_date_arg`, `_write_bytes_atomic`, and `add_*` argument registration helpers.
- `src/ets2_realism/cli/audit_cmd.py` - Quarantined `audit osm-speeds` and `audit taint` handlers/parser registration; SOLE repository importer of `ets2_realism.audit` outside `src/ets2_realism/audit/`.
- `src/ets2_realism/cli/vfs_cmd.py` - Extracted `vfs inspect` handler and `register_vfs_parser`.
- `src/ets2_realism/cli/baseline_cmd.py` - Extracted `baseline extract` handler and `register_baseline_parser`.
- `src/ets2_realism/cli/_legacy.py` - Temporary non-audit bridge holding the remaining 6 CLI domains (`registry`, `package`, `validate`, `publish`, `fetch`, `compose-local`) until Plan `09-07` extracts and deletes it.
- `tests/test_cli_scaffold.py` - Minimal 2-line `"cli.py"` -> `"cli"` lockstep update on lines 89 and 106.
- `src/ets2_realism/cli.py` - Deleted (intentional replacement by `src/ets2_realism/cli/` package).

## Decisions Made
- Defined `_SubparsersRegistrar` as a `typing.Protocol` in `src/ets2_realism/cli/_common.py` so per-domain `register_*_parser` signatures type-check cleanly under `basedpyright --strict` without referencing private `argparse._SubParsersAction`.
- Preserved exact option ordering on `package promods` (`--laws-dir`, `--mappings`, `--aliases`, `--baseline-dir`) by invoking `add_registry_path_args(package_promods, include_baseline=False)` followed by `--aliases` and `add_baseline_dir_arg(package_promods)`.
- Kept `ARCH-02` shared-ID status aligned with Plan `09-07` (remaining 6 domains + `_legacy.py` removal).

## Deviations from Plan

None - plan executed exactly as written.

*(Note: During sandboxed Task 2 pytest execution, `tests/test_baseline_contracts.py` deselected 2 `@pytest.mark.local_ets2` tests via `-m "not live_network and not local_ets2 and not local_promods"` because the local Steam directory `D:\SteamLibrary\...` is outside the sandbox filesystem boundary; all 69 CI-safe tests in the Task 2 suite and all 163 CI-safe tests across the 10-module overall verification suite passed with zero failures.)*

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- `src/ets2_realism/cli/` foundation and quarantined `audit_cmd.py` are live and verified; Wave 3 Plan `09-07` can immediately extract the remaining 6 non-audit domains (`registry_cmd.py`, `package_cmd.py`, `validate_cmd.py`, `publish_cmd.py`, `fetch_cmd.py`, `compose_cmd.py`) from `src/ets2_realism/cli/_legacy.py` and delete `_legacy.py`.
- Wave 4 Plan `09-08` can enforce the permanent intra-`cli/` `audit_cmd.py`-only AST quarantine wall and top-of-DAG `cli/` wall in `tests/test_cli_scaffold.py`.

---
*Phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture*
*Completed: 2026-12-06*

## Self-Check: PASSED

- All 7 created files under `src/ets2_realism/cli/`, modified `tests/test_cli_scaffold.py`, and `09-04-SUMMARY.md` exist on disk.
- `src/ets2_realism/cli.py` is deleted.
- Both atomic task commits (`b019eff`, `b68ec1e`) are verified ancestors of `HEAD`.
