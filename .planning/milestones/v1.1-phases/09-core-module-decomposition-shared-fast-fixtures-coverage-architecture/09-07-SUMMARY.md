---
phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
plan: "07"
subsystem: cli
tags: [cli, argparse, monkeypatch, wheel, quarantine, refactor]

# Dependency graph
requires:
  - phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
    provides: "09-04 modular cli/ package foundation (__init__.py, __main__.py, _common.py, quarantined audit_cmd.py, vfs_cmd.py, baseline_cmd.py, temporary _legacy.py)"
  - phase: 07-standalone-wheel-packaging-platform-discovery-dynamic-anchor-year
    provides: "Standalone Hatchling wheel build (_ets2_realism_data), resolve_bundled_path(), and external-CWD CLI smoke suite"
  - phase: 08-live-feed-fx-reliability-bounded-concurrency-live-canaries
    provides: "run_price_fetch(), redact_url_secrets(), --max-workers, and LO-01 lazy baseline_dir invariant"
provides:
  - "Final 6 per-domain CLI modules under src/ets2_realism/cli/: registry_cmd.py, fetch_cmd.py, validate_cmd.py, package_cmd.py, publish_cmd.py, compose_cmd.py"
  - "Finalized src/ets2_realism/cli/__init__.py registering all 9 domain parsers in exact original order (vfs, baseline, registry, package, validate, publish, fetch, compose-local, audit) with temporary _legacy.py deleted"
  - "Verified preservation of all 3 live monkeypatch seams (run_price_fetch, validate_law_registry, resolve_bundled_path), redact_url_secrets, LO-01 lazy baseline invariant, audit_cmd.py sole-importer quarantine, python -m ets2_realism.cli --version, and standalone offline wheel packaging"
affects:
  - "09-08-PLAN (modernizes tests/test_cli_scaffold.py with top-of-DAG cli/ wall and intra-cli/ audit_cmd.py-only AST quarantine wall)"
  - "Phase 10 CI-01 (adds publish format-summary onto cli/publish_cmd.py and audit format-summary onto cli/audit_cmd.py)"

# Actuals (#2632) & measured commit ledger (#3968)
actuals:
  tokens: 26727
  tasks: 2
  commits: 2
plan_head_before: 62b4a25545569089916ddba5e3b4f18621898085
plan_head_after: ec1e1b929b5aa587633b5807786e82df5add83e4

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Cycle-free dynamic monkeypatch seam lookup via function-local `import ets2_realism.cli as cli_pkg` across registry_cmd.py, fetch_cmd.py, validate_cmd.py, and audit_cmd.py"
    - "Uniform per-domain CLI modules exporting a single `register_<domain>_parser(subparsers: _SubparsersRegistrar) -> None` and sharing `cli/_common.py` argument helpers"

key-files:
  created:
    - src/ets2_realism/cli/registry_cmd.py
    - src/ets2_realism/cli/fetch_cmd.py
    - src/ets2_realism/cli/validate_cmd.py
    - src/ets2_realism/cli/package_cmd.py
    - src/ets2_realism/cli/publish_cmd.py
    - src/ets2_realism/cli/compose_cmd.py
  modified:
    - src/ets2_realism/cli/__init__.py
  deleted:
    - src/ets2_realism/cli/_legacy.py

key-decisions:
  - "Kept exact original 9-subcommand registration order (`vfs`, `baseline`, `registry`, `package`, `validate`, `publish`, `fetch`, `compose-local`, `audit`) across both Task 1 and Task 2 commits"
  - "Kept `cli/fetch_cmd.py` strictly free of `resolve_bundled_path()` (preserving Phase 8 LO-01 lazy baseline invariant) and free of unused `_parse_iso_date_arg` imports"
  - "Kept Phase 10's `publish format-summary` out of `cli/publish_cmd.py` (only `publish release` registered in Phase 9)"

patterns-established:
  - "Every non-audit `src/ets2_realism/cli/*_cmd.py` module has zero imports of `ets2_realism.audit`, keeping `src/ets2_realism/cli/audit_cmd.py` as the sole repository importer outside `src/ets2_realism/audit/`"

requirements-completed:
  - ARCH-02

coverage:
  - id: D1
    description: "Extracted registry_cmd.py, fetch_cmd.py, and validate_cmd.py with dynamic cli_pkg monkeypatch seams (run_price_fetch, validate_law_registry, resolve_bundled_path), redact_url_secrets error redaction, LO-01 lazy baseline invariant, and zero ets2_realism.audit imports"
    requirement: "ARCH-02"
    verification:
      - kind: integration
        ref: "uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest tests/test_registry_snapshot.py tests/test_fetch_fx.py tests/test_fetch_pipeline.py tests/test_validate_workshop.py tests/test_publish_release.py -x (0 ruff/basedpyright errors, 123 passed)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Extracted package_cmd.py, publish_cmd.py, and compose_cmd.py, wired all 9 domain parsers in exact original order into cli/__init__.py, deleted temporary src/ets2_realism/cli/_legacy.py, and verified python -m ets2_realism.cli --version plus standalone offline wheel packaging and external-CWD CLI smoke matrix"
    requirement: "ARCH-02"
    verification:
      - kind: integration
        ref: "uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m ets2_realism.cli --version (0 errors, 148 files formatted, ets2-realism 1.1.0)"
        status: pass
      - kind: integration
        ref: "uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_registry_snapshot.py tests/test_fetch_fx.py tests/test_fetch_pipeline.py tests/test_package_builder.py tests/test_validate_workshop.py tests/test_publish_release.py tests/test_compose_local.py tests/test_wheel_packaging.py -q --tb=short (154 passed, 1 skipped local-ETS2-dir test, 0 failures; built wheel verified to contain exact 12 ets2_realism/cli/*.py files and neither cli.py nor _legacy.py)"
        status: pass
    human_judgment: false

# Metrics
duration: 20min
completed: 2026-12-06
status: complete
---

# Phase 09 Plan 07: Remaining 6 CLI Domain Modules, `_legacy.py` Removal & Wheel Packaging Verification Summary

**Completed the modular `src/ets2_realism/cli/` migration by extracting `registry_cmd.py`, `fetch_cmd.py`, `validate_cmd.py`, `package_cmd.py`, `publish_cmd.py`, and `compose_cmd.py`, wiring all 9 domain parsers in exact original order into `cli/__init__.py`, deleting temporary `_legacy.py`, and verifying `python -m ets2_realism.cli --version` and standalone offline wheel packaging.**

## Performance

- **Duration:** 20 min
- **Started:** 2026-12-06T16:15:42Z
- **Completed:** 2026-12-06T16:35:23Z
- **Tasks:** 2
- **Files modified:** 8 (6 created, 1 modified, 1 deleted)

## Accomplishments
- Extracted `registry_cmd.py`, `fetch_cmd.py`, and `validate_cmd.py` from `src/ets2_realism/cli/_legacy.py`, preserving dynamic function-local `import ets2_realism.cli as cli_pkg` resolution for all 3 live monkeypatch seams (`cli_pkg.run_price_fetch`, `cli_pkg.validate_law_registry`, `cli_pkg.resolve_bundled_path`), `redact_url_secrets(str(exc))` on fetch errors, finite positive `--timeout`, `--max-workers` `1..16` bounds, and the Phase 8 `LO-01` lazy baseline invariant (zero `resolve_bundled_path` references in `fetch_cmd.py`).
- Extracted `package_cmd.py`, `publish_cmd.py` (with only `publish release`, keeping Phase 10's `publish format-summary` out of scope), and `compose_cmd.py`, wired all 9 `register_*_parser` calls into `src/ets2_realism/cli/__init__.py` in exact original subcommand order (`vfs`, `baseline`, `registry`, `package`, `validate`, `publish`, `fetch`, `compose-local`, `audit`), and removed `src/ets2_realism/cli/_legacy.py` plus its `__pycache__` artifact.
- Confirmed `src/ets2_realism/cli/audit_cmd.py` remains the SOLE importer of `ets2_realism.audit` under `src/ets2_realism/cli/`, `uv run --offline python -u -m ets2_realism.cli --version` outputs `ets2-realism 1.1.0`, freshly built standalone Hatchling wheels package all 12 `ets2_realism/cli/*.py` files with neither `cli.py` nor `_legacy.py`, and all 154 CI-safe tests across the 9-module verification suite (including all 3 `tests/test_wheel_packaging.py` tests and 6 external-CWD CLI workflows) pass with 0 `ruff` and 0 `basedpyright --strict` diagnostics.

## Task Commits

Each task was committed atomically:

1. **Task 1: Extract registry_cmd.py, fetch_cmd.py, and validate_cmd.py preserving all 3 dynamic monkeypatch seams and LO-01 lazy baseline invariant** - `40aed64` (refactor)
2. **Task 2: Extract package_cmd.py, publish_cmd.py, compose_cmd.py, delete _legacy.py, and verify wheel packaging + python -m ets2_realism.cli** - `ec1e1b9` (refactor)

## Files Created/Modified
- `src/ets2_realism/cli/registry_cmd.py` - Extracted `registry validate`, `registry snapshot`, and `registry snapshot-verify` handlers and `register_registry_parser`, resolving `cli_pkg.validate_law_registry` and `cli_pkg.resolve_bundled_path` dynamically.
- `src/ets2_realism/cli/fetch_cmd.py` - Extracted `fetch` handler and `register_fetch_parser`, resolving `cli_pkg.run_price_fetch` dynamically with `redact_url_secrets`, `--timeout`/`--max-workers` validation, and zero `resolve_bundled_path` calls.
- `src/ets2_realism/cli/validate_cmd.py` - Extracted `_emit_validation_report`, `validate workshop`, `validate local`, and `register_validate_parser`, resolving `cli_pkg.resolve_bundled_path` dynamically.
- `src/ets2_realism/cli/package_cmd.py` - Extracted `package icons`, `package promods-icons`, `package promods`, `package build`, and `register_package_parser`.
- `src/ets2_realism/cli/publish_cmd.py` - Extracted `publish release` and `register_publish_parser` (Phase 10 `CI-01` will add `format-summary`).
- `src/ets2_realism/cli/compose_cmd.py` - Extracted `compose-local` and `register_compose_parser` preserving all load-order, protected-archive, totem, and dry-run options.
- `src/ets2_realism/cli/__init__.py` - Finalized root CLI router importing and registering all 9 `register_*_parser` functions in exact original order with `_legacy` removed.
- `src/ets2_realism/cli/_legacy.py` - Deleted (intentional removal upon completing extraction of all 9 CLI domain modules).

## Decisions Made
- Preserved exact 9-subcommand registration order (`vfs`, `baseline`, `registry`, `package`, `validate`, `publish`, `fetch`, `compose-local`, `audit`) across both Task 1 and Task 2 commits by temporarily exposing per-domain `register_{package,publish,compose}_parser` wrappers from `_legacy.py` during Task 1 before moving them into their final modules and deleting `_legacy.py` in Task 2.
- Omitted `_parse_iso_date_arg` from `fetch_cmd.py` because `fetch` does not accept a `--date` flag (avoiding unused-import `F401`).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- `ARCH-02` is completely delivered: `src/ets2_realism/cli/` contains strictly `__init__.py`, `__main__.py`, `_common.py`, and the 9 domain `*_cmd.py` modules, with `audit_cmd.py` as the sole `ets2_realism.audit` importer and standalone wheels passing all external-CWD CLI checks.
- Wave 4 Plan `09-08` is unblocked to modernize `tests/test_cli_scaffold.py` (dynamic subpackage/version contracts, top-of-DAG `cli/` wall, intra-`cli/` `audit_cmd.py`-only AST quarantine wall, and `uv.lock` GPL-free dependency gate) and run the final Phase 9 `sysmon` coverage baseline.

---
*Phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture*
*Completed: 2026-12-06*

## Self-Check: PASSED

- All 6 newly created domain modules (`registry_cmd.py`, `fetch_cmd.py`, `validate_cmd.py`, `package_cmd.py`, `publish_cmd.py`, `compose_cmd.py`), finalized `cli/__init__.py`, and `09-07-SUMMARY.md` verified present on disk.
- `src/ets2_realism/cli/_legacy.py` and `src/ets2_realism/cli.py` verified absent.
- Both atomic task commits (`40aed64`, `ec1e1b9`) verified as ancestors of `HEAD`.
