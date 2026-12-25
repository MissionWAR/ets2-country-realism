---
phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
plan: 04
subsystem: publish
tags: [ledger, release, partial-publish, atomic-write, steamcmd-receipt, pydantic, ast-dag, tdd]

# Dependency graph
requires:
  - phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike
    provides: "`SteamCmdPublishReceipt` (`publish/steamcmd.py` from Plan 13-03) and Core-vs-Extended anomaly gate test harness (`tests/test_publish_gate.py` from Plan 13-02)"
provides:
  - "Backward-compatible `EditionReleaseResult.candidate_state: PublishedEditionState | None = None` populated by `run_phase_a_release()` regardless of `write_state` (`src/ets2_realism/publish/release.py`)"
  - "Acyclic selective per-edition ledger finalizer (`LedgerFinalizationResult`, `finalize_published_ledger`, `serialize_finalization_result_bytes`) and crash-safe atomic `write_published_ledger()` (`src/ets2_realism/publish/ledger.py`)"
  - "Offline `PUB-04` partial-publish recovery, snapshot-only update, ordering-invariance, replay/duplicate rejection, atomic crash recovery, selective changelog promotion, and `candidate_state` test coverage (`tests/test_publish_gate.py`, `tests/test_publish_release.py`)"
affects:
  - 13-05 (CLI `publish finalize-ledger` subcommand and `publish/__init__.py` barrel re-exports)
  - 14 (Phase B automated Friday publishing selective ledger finalization workflow)

# Actuals (#2632, #3968)
actuals:
  tokens: 13733
  tasks: 3
  commits: 6
commits: 6
plan_head_before: 0ad54d83fc46f10d691f17cd10d44b2ffdaf36b8
plan_head_after: fda6c6deec9fbfcb05d85b53c2df21050ceda84d

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Acyclic selective ledger finalization: `publish/ledger.py` accepts `Mapping[Season, PublishedEditionState | None]` and `Sequence[SteamCmdPublishReceipt]` without ever importing `publish/release.py`"
    - "Same-directory crash-safe atomic file writer (`tempfile.NamedTemporaryFile` + `os.replace()` + `except BaseException:` `.tmp` unlink) shared across `write_published_ledger()` and selective `CHANGELOG_{EDITION}.md` promotion"
    - "Pre-mutation validation barrier: duplicate receipts, missing `candidate_state`, stale/cross-edition `payload_sha256`/`package_version`, and missing/symlinked source changelogs all raise before any disk write"

key-files:
  created: []
  modified:
    - src/ets2_realism/publish/release.py
    - src/ets2_realism/publish/ledger.py
    - tests/test_publish_gate.py
    - tests/test_publish_release.py

key-decisions:
  - "Kept `EditionReleaseResult.candidate_state` optional (default `None`) while populating it for both `summer` and `winter` in `run_phase_a_release()` regardless of `write_state`, preserving 100% compatibility with Phase A `publish release --write-state`, `schema_version: 1`, and legacy `EditionReleaseResult` JSON payloads (D-09)"
  - "Accepted `candidate_states: Mapping[Season, PublishedEditionState | None]` directly in `finalize_published_ledger()` instead of `PhaseAReleaseSummary` so `publish/ledger.py` remains strictly below `publish/release.py` in the acyclic import DAG (D-09)"
  - "Validated and read all promoted `CHANGELOG_{EDITION}.md` source files (rejecting missing files, symlinks/junctions, and directory escapes) before writing `state/published.json` or any destination changelog via crash-safe `_write_bytes_atomic()` (T-13-19)"

patterns-established:
  - "Selective per-edition recovery contract: advance `payload_sha256`, `package_version`, and `CHANGELOG_{EDITION}.md` strictly on `SteamCmdPublishReceipt(ok=True)` with matching `payload_sha256`/`package_version`, while advancing ONLY `snapshot_sha256` on unchanged Core `snapshot_changed` editions and treating already-applied receipts as idempotent no-ops"
  - "Canonical `('summer', 'winter')` iteration guarantees byte-identical `state/published.json` and `LedgerFinalizationResult` JSON regardless of receipt input order"

requirements-completed: [PUB-04]

coverage:
  - id: D1
    description: "Backward-compatible `EditionReleaseResult.candidate_state` populated by `run_phase_a_release()` for both editions regardless of `write_state` and round-tripping through `dist/release_summary.json`"
    requirement: "PUB-04"
    verification:
      - kind: integration
        ref: "tests/test_publish_gate.py#test_tracer_release_candidate_state_flows_into_selective_summer_only_ledger_finalization"
        status: pass
      - kind: integration
        ref: "tests/test_publish_release.py#test_phase_a_release_populates_candidate_state_for_both_write_state_modes"
        status: pass
    human_judgment: false
  - id: D2
    description: "Selective per-edition `finalize_published_ledger()` handling partial-publish recovery, idempotent retry, `snapshot_changed`-only Core updates, empty/missing-candidate/arg guards, canonical receipt-order invariance, and duplicate/stale/cross-edition receipt rejection"
    requirement: "PUB-04"
    verification:
      - kind: unit
        ref: "tests/test_publish_gate.py#test_finalize_ledger_partial_publish_recovery_and_idempotent_repeat"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_finalize_ledger_snapshot_only_advances_snapshot_sha_preserving_core_version"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_finalize_ledger_empty_receipts_and_missing_candidate_or_arg_errors"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_finalize_ledger_receipt_order_invariance_produces_byte_identical_json"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_finalize_ledger_rejects_duplicate_and_stale_or_cross_edition_receipts"
        status: pass
    human_judgment: false
  - id: D3
    description: "Crash-safe atomic `write_published_ledger()` and selective `CHANGELOG_{EDITION}.md` promotion (pre-validating missing/symlinked sources, zero `.tmp` leftovers on `OSError`/`KeyboardInterrupt`), acyclic `publish/ledger.py` imports, AST DAG walls, and zero new PyPI dependencies"
    requirement: "PUB-04"
    verification:
      - kind: unit
        ref: "tests/test_publish_gate.py#test_finalize_ledger_promotes_changelogs_strictly_for_advanced_editions_and_rejects_missing_or_symlink"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_write_published_ledger_and_changelog_promotion_are_atomic_with_zero_tmp_leftovers_on_crash"
        status: pass
      - kind: unit
        ref: "tests/test_publish_gate.py#test_publish_ledger_has_acyclic_imports_no_print_logging_and_sorted_all"
        status: pass
      - kind: unit
        ref: "tests/test_cli_scaffold.py#test_phase5_ast_dag_isolation_walls"
        status: pass
    human_judgment: false

# Metrics
duration: 22 min
completed: 2026-12-20
status: complete
---

# Phase 13 Plan 04: Decoupled Candidate State & Selective Ledger Finalizer Summary

**Decoupled `EditionReleaseResult.candidate_state` in `publish/release.py` and acyclic crash-safe selective per-edition `finalize_published_ledger()` + atomic `write_published_ledger()` in `publish/ledger.py` enabling idempotent partial-publish recovery (`PUB-04`)**

## Performance

- **Duration:** 22 min
- **Started:** 2026-12-20T12:11:03Z
- **Completed:** 2026-12-20T12:32:37Z
- **Tasks:** 3
- **Files modified:** 4 (`src/ets2_realism/publish/release.py`, `src/ets2_realism/publish/ledger.py`, `tests/test_publish_gate.py`, `tests/test_publish_release.py`)

## Accomplishments

- Extended `src/ets2_realism/publish/release.py` with backward-compatible `EditionReleaseResult.candidate_state: PublishedEditionState | None = None`, populated for both `summer` and `winter` editions in `run_phase_a_release()` regardless of `write_state` and round-tripping cleanly through `dist/release_summary.json`, while preserving existing `publish release --write-state`, `state/published.json` `schema_version: 1`, and legacy payloads omitting `candidate_state` (`D-09`).
- Extended `src/ets2_realism/publish/ledger.py` while keeping the `publish/` module graph strictly acyclic (never importing `publish/release.py`, `publish/gate.py`, `publish/workflow_summary.py`, `cli/`, `fetch/`, `merge/`, `audit/`, `httpx`, or `openpyxl`), adding `LedgerFinalizationResult`, `serialize_finalization_result_bytes()`, `finalize_published_ledger()`, crash-safe `_write_bytes_atomic()`, atomic `write_published_ledger()`, and `RUF022`-sorted `__all__` with zero `print()`/`logging` calls and zero PyPI dependency changes (`pyproject.toml` and `uv.lock` untouched).
- Hardened selective per-edition ledger advancement (`T-13-16`..`T-13-19`): advances an edition strictly on `SteamCmdPublishReceipt(ok=True)` whose `payload_sha256` and `package_version` (when set) match `candidate_state`, preserves failed/missing editions for idempotent retry, advances only `snapshot_sha256` for unchanged Core `snapshot_changed` editions, enforces canonical `("summer", "winter")` receipt-order invariance, rejects duplicate/stale/cross-edition receipts and missing `candidate_state`/misconfigured args before writing, pre-validates promoted `CHANGELOG_{EDITION}.md` sources against missing files and symlinks/junctions, and cleans up `.tmp` files inside `except BaseException:`.
- Verified end-to-end across `tests/test_publish_gate.py`, `tests/test_publish_release.py`, `tests/test_publish_ledger.py`, `tests/test_workflow_summary.py`, and `tests/test_cli_scaffold.py` (`100 passed`), full-repo `ruff check`, `ruff format --check` (`164 files already formatted`), `basedpyright` (`0 errors, 0 warnings, 0 notes`), `ets2-realism audit taint --json` (`233 files scanned, 0 violations`), and `git diff --exit-code pyproject.toml uv.lock` (`0`).

## TDD Gate Compliance

All 3 tasks executed under strict `TDD_MODE=true` with machine-verified JUnit XML RED evidence (`gsd-tools check tdd-red-evidence` -> `RED_EVIDENCE_OK`) preceding each GREEN implementation commit:

| Task | RED Commit | RED Evidence (`gsd-tools check tdd-red-evidence`) | GREEN Commit | Verification |
|------|------------|---------------------------------------------------|--------------|--------------|
| Task 1 (Tracer) | `cb69a6c` | `RED_EVIDENCE_OK` (`1 failed`, `ImportError: cannot import name 'finalize_published_ledger'` inside `test_tracer_release_candidate_state_flows_into_selective_summer_only_ledger_finalization`) | `2016ab4` | `1 passed` tracer + `ruff` + `basedpyright` (`0 errors`); Tracer feedback gate passed (`⚡ Tracer verified end-to-end — expanding`) |
| Task 2 (Partial-publish, snapshot-only, empty, ordering & replay guards) | `e4aedce` | `RED_EVIDENCE_OK` (`3 failed, 2 passed`: snapshot-only `ledger_changed is False`, missing `candidate_state` did not raise `ValueError`, duplicate receipt did not raise `ValueError`) | `496930d` | `6 passed` + `ruff` + `basedpyright` (`0 errors, 0 warnings`) |
| Task 3 (Atomic crash recovery, selective changelog promotion, Phase A `candidate_state` & hygiene) | `7cc9613` | `RED_EVIDENCE_OK` (`2 failed, 1 passed`: missing source changelog did not raise `FileNotFoundError`, `write_published_ledger` did not use atomic `os.replace`) | `fda6c6d` | `100 passed` (`test_publish_gate.py`, `test_publish_release.py`, `test_publish_ledger.py`, `test_workflow_summary.py`, `test_cli_scaffold.py`), full-repo `ruff check` / `ruff format --check` / `basedpyright` (`0 errors, 0 warnings`), `audit taint` (`0` hits), `git diff --exit-code pyproject.toml uv.lock` clean |

## Task Commits

Each TDD phase was committed atomically:

1. **Task 1 (RED):** `cb69a6c` — `test(13-04): add failing tracer test for candidate_state and selective ledger finalization`
2. **Task 1 (GREEN):** `2016ab4` — `feat(13-04): populate candidate_state and implement selective finalize_published_ledger tracer`
3. **Task 2 (RED):** `e4aedce` — `test(13-04): add PUB-04 partial-publish, ordering, empty, and replay-guard tests`
4. **Task 2 (GREEN):** `496930d` — `feat(13-04): harden finalize_published_ledger partial-publish, ordering, and replay guards`
5. **Task 3 (RED):** `7cc9613` — `test(13-04): add atomic crash recovery, selective changelog, candidate_state, and hygiene tests`
6. **Task 3 (GREEN):** `fda6c6d` — `feat(13-04): complete atomic selective ledger finalizer and changelog promotion`

## Files Created/Modified

- `src/ets2_realism/publish/release.py` — Added optional backward-compatible `EditionReleaseResult.candidate_state: PublishedEditionState | None = None` populated in `run_phase_a_release()` regardless of `write_state`.
- `src/ets2_realism/publish/ledger.py` — Added acyclic `LedgerFinalizationResult`, `finalize_published_ledger()`, `serialize_finalization_result_bytes()`, crash-safe `_write_bytes_atomic()`, atomic `write_published_ledger()`, and `RUF022`-sorted `__all__`.
- `tests/test_publish_gate.py` — Extended to 2,027 lines with 9 new `PUB-04` offline unit and integration tests covering tracer decoupling, partial-publish recovery & idempotent retry, `snapshot_changed`-only advancement, empty/missing-candidate/arg validation, receipt-order invariance, duplicate/stale/cross-edition receipt rejection, selective changelog promotion with missing/symlink pre-validation, atomic crash recovery (`OSError` & `KeyboardInterrupt`, zero `.tmp` leftovers), and acyclic import / `RUF022` hygiene.
- `tests/test_publish_release.py` — Extended to 1,309 lines with `test_phase_a_release_populates_candidate_state_for_both_write_state_modes` verifying `candidate_state` across `write_state=False`/`True`, `release_summary.json` round-trip, and legacy payload backward compatibility.

## Decisions Made

- Kept `EditionReleaseResult.candidate_state` optional (`None` default) while always populating it inside `run_phase_a_release()` regardless of `write_state`, preserving 100% compatibility with Phase A `publish release --write-state`, `state/published.json` `schema_version: 1`, and legacy `EditionReleaseResult` JSON payloads (`D-09`).
- Passed `candidate_states: Mapping[Season, PublishedEditionState | None]` directly into `finalize_published_ledger()` rather than importing `PhaseAReleaseSummary` from `publish/release.py`, preserving the strictly acyclic `publish/` module import DAG (`D-09`).
- Pre-validated and loaded all promoted `CHANGELOG_{EDITION}.md` files (rejecting missing files, symlinks/junctions, and directory escapes) prior to mutating `state/published.json` or writing any destination changelog via `_write_bytes_atomic()`, guaranteeing crash-safe atomic recovery (`T-13-19`).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- During Task 1 GREEN, `basedpyright` caught `existing_state == candidate` not narrowing `existing_state` from `PublishedEditionState | None` and dict comprehension key inference widening `Season` to `str` in the tracer test; fixed inline with `existing_state is not None and existing_state == candidate` and explicit `dict[Season, PublishedEditionState | None]` / `list[Season]` annotations before committing `2016ab4`.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `src/ets2_realism/publish/release.py` (`EditionReleaseResult.candidate_state`) and `src/ets2_realism/publish/ledger.py` (`LedgerFinalizationResult`, `finalize_published_ledger()`, `serialize_finalization_result_bytes()`, atomic `write_published_ledger()`) are complete, strictly typed, and AST-DAG-clean — ready for Wave 4 (`13-05` CLI `publish finalize-ledger`, `publish/workflow_summary.py`, and `publish/__init__.py` barrel re-exports).
- `PUB-04` domain engine and offline test coverage are complete with zero blockers.

---
*Phase: 13-phase-b-publishing-primitives-multi-day-hidden-item-verification-spike*
*Completed: 2026-12-20*

## Self-Check: PASSED

- Modified files verified on disk: `src/ets2_realism/publish/release.py`, `src/ets2_realism/publish/ledger.py`, `tests/test_publish_gate.py`, `tests/test_publish_release.py`, `13-04-SUMMARY.md`.
- Task commits verified as ancestors of `HEAD`: `cb69a6c`, `2016ab4`, `e4aedce`, `496930d`, `7cc9613`, `fda6c6d`.
- Zero stub patterns (`TODO`/`FIXME`/`NotImplementedError`/`placeholder`) found in modified source files.
