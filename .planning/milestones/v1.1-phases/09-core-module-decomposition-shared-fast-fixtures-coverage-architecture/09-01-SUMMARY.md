---
phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
plan: "01"
subsystem: validate
tags: [validate, sii, single-pass, decomposition, architecture, dag]

requires:
  - phase: 06-vfs-sii-performance-foundation-shared-formatters
    provides: "SiiDocument.input_diagnostics, SiiDocument.all_diagnostics, _validate_scan_hygiene(), and str | bytes | SiiDocument domain parser overloads"
provides:
  - "3-module acyclic validate/ decomposition: workshop.py -> _contents.py -> _manifest.py -> invariants.py -> models.py"
  - "Unified single-pass _parse_and_record_sii_hygiene() across versions.sii, manifest.sii, and all .sii/.sui archive entries"
  - "_ParsedPackagePayloads dataclass replacing the unnamed 5-tuple return from _validate_package_contents()"
  - "Exact 3x scan_sii_structure() reduction (577 Core Workshop / 576 Core local ZIP) and doc-is-None short-circuit regression tests"
affects:
  - 09-02
  - 09-04
  - 09-05

actuals:
  tokens: 29448
  tasks: 3
  commits: 4
  plan_head_before: dcf7cd1187d2fd457f457e0e2bd91653bfa66cff
  plan_head_after: a4d03a39cb2bc935c1e62d86a478ba96e3491f43

tech-stack:
  added: []
  patterns:
    - "Single-pass SII validation via _parse_and_record_sii_hygiene() -> SiiDocument | None + Phase 6 SiiDocument parser overloads"
    - "Explicit __all__ on internal sibling modules (_manifest.py, _contents.py) and facade (workshop.py) for strict basedpyright + RUF022 compliance"

key-files:
  created:
    - src/ets2_realism/validate/_manifest.py
    - src/ets2_realism/validate/_contents.py
  modified:
    - src/ets2_realism/validate/workshop.py
    - tests/test_validate_workshop.py

key-decisions:
  - "Export sibling internal helpers via explicit __all__ in _manifest.py and _contents.py so basedpyright --strict passes with zero reportUnusedFunction diagnostics while keeping validate/__init__.py unchanged"
  - "Run check_license_taint_bytes() on raw bytes before _parse_and_record_sii_hygiene() and _validate_utf8_lf_text() across versions.sii, manifest.sii, description_file, and every .sii/.sui entry (T-09-03)"
  - "Short-circuit domain parsers in _validate_sii_entry() when _parse_and_record_sii_hygiene() returns None (3nK, SCS#/AEM!, or invalid UTF-8) to eliminate redundant 00008 noise while preserving 00008 on valid-UTF-8 malformed domain SII payloads"

patterns-established:
  - "Acyclic internal validate/ DAG: workshop.py -> _contents.py -> _manifest.py -> invariants.py -> models.py (verified via AST test)"
  - "Direct DirectoryArchive/ZipArchive instantiation retained inside workshop.py facade to preserve monkeypatch.setattr('ets2_realism.validate.workshop.ZipArchive', ...)"

requirements-completed:
  - ARCH-01

coverage:
  - id: D1
    description: "Split validate/workshop.py into _manifest.py, _contents.py, and facade workshop.py preserving all 10 public constants, validate/__init__.py exports, ZipArchive monkeypatch seam, and Layer 8 AST isolation"
    requirement: ARCH-01
    verification:
      - kind: unit
        ref: "tests/test_validate_workshop.py#test_validate_internal_dag_and_public_constants"
        status: pass
      - kind: unit
        ref: "tests/test_validate_workshop.py#test_validate_package_has_zero_imports_from_ets2r_package"
        status: pass
      - kind: unit
        ref: "tests/test_validate_workshop.py#test_hi03_pkg_zip_mount_errors_root_links_and_duplicate_noncanonical_zip_entries"
        status: pass
    human_judgment: false
  - id: D2
    description: "Unify single-pass _parse_and_record_sii_hygiene() across versions.sii, manifest.sii, and .sii/.sui entries passing SiiDocument directly into Phase 6 domain parser overloads (577 Workshop / 576 local ZIP scans)"
    requirement: ARCH-01
    verification:
      - kind: unit
        ref: "tests/test_validate_workshop.py#test_single_pass_sii_scan_count_core_workshop_and_local_zip"
        status: pass
      - kind: integration
        ref: "uv run --offline python -u -m pytest tests/test_validate_workshop.py tests/test_validate_invariants.py tests/test_cli_scaffold.py -q --tb=short"
        status: pass
    human_judgment: false
  - id: D3
    description: "Short-circuit secondary domain parsers when _parse_and_record_sii_hygiene() returns None on 3nK/binary/invalid-UTF-8 payloads without suppressing valid-UTF-8 00008 errors"
    requirement: ARCH-01
    verification:
      - kind: unit
        ref: "tests/test_validate_workshop.py#test_single_pass_short_circuits_domain_parsers_on_invalid_utf8_and_3nk"
        status: pass
      - kind: unit
        ref: "tests/test_validate_workshop.py#test_scs_00008_unparseable_sui_speed_limits_and_corrupt_zip"
        status: pass
    human_judgment: false

duration: 73min
completed: 2026-12-06
status: complete
---

# Phase 09 Plan 01: Offline SCS Validator Decomposition & Single-Pass SII Parsing Summary

**Split the 1,681-line `validate/workshop.py` into an acyclic 3-module DAG (`workshop.py` -> `_contents.py` -> `_manifest.py`) with unified single-pass `SiiDocument.parse()` validation cutting `scan_sii_structure()` calls 3x (1,727 -> 577 Workshop / 576 local ZIP)**

## Performance

- **Duration:** 73 min wall-clock (includes ~47 min idle wait from a missed Windows pwsh exit wakeup on Task 1 pytest; active execution ~26 min)
- **Started:** 2026-12-06T10:19:04Z
- **Completed:** 2026-12-06T11:32:19Z
- **Tasks:** 3
- **Files modified:** 4 (2 created, 2 modified)

## Accomplishments
- Extracted `src/ets2_realism/validate/_manifest.py` (597 lines) containing the 6 manifest/icon constants, low-level binary/JPEG/UTF-8/archive helpers, unified single-pass `_parse_and_record_sii_hygiene()` using `SiiDocument.parse()` + `doc.all_diagnostics`, and decomposed `_validate_manifest_*` helpers (`_validate_manifest_unit_envelope`, `_validate_manifest_workshop_rules`, `_validate_manifest_scalars`, `_validate_manifest_categories`, unified `_validate_manifest_asset_ref`).
- Extracted `src/ets2_realism/validate/_contents.py` (682 lines) introducing `@dataclass _ParsedPackagePayloads`, single-pass `_validate_sii_entry()` passing `doc` directly into `parse_country_data(doc)`, `parse_speed_limits(doc)`, `parse_sign_board(doc)`, and `parse_localization_db(doc)` with `doc is None` short-circuiting, `_check_expected_core_files()`, `_validate_package_contents()`, and `_dispatch_profile_invariants()`.
- Finalized `src/ets2_realism/validate/workshop.py` (552 lines, down from 1,681) as a clean facade with explicit `__all__` preserving all 10 public constants, direct `DirectoryArchive`/`ZipArchive` instantiation for the `ets2_realism.validate.workshop.ZipArchive` monkeypatch seam, and extracted `_validate_versions_sii()`, `_validate_declared_package_target()`, and `_validate_workshop_root_entries()` while leaving `src/ets2_realism/validate/__init__.py` untouched.
- Added regression tests in `tests/test_validate_workshop.py` verifying strictly `577` Workshop / `576` local ZIP `scan_sii_structure()` calls, `doc is None` short-circuiting via `parse_country_data` spy on invalid UTF-8 and `3nK\x01`, all 10 public constants on `workshop.py`, and acyclic internal `validate/` AST DAG. Full `test_validate_workshop.py` + `test_validate_invariants.py` + `test_cli_scaffold.py` runtime dropped from `580.19s` (73 tests) to `302.83s` (76 tests) even prior to Plan 09-05 session fixtures.

## Task Commits

Each task was committed atomically (with RED `test(09-01)` preceding GREEN `feat(09-01)`):

1. **Task 1 (tracer): Create `validate/_manifest.py` and wire `manifest.sii` + `versions.sii`** - `89b9145` (`feat(09-01): extract validate/_manifest.py with single-pass SII hygiene`)
2. **Task 2 (RED): Add failing single-pass scan-count and short-circuit tests** - `80ba7e0` (`test(09-01): add failing single-pass SII scan count and short-circuit tests`) — intentionally failed on `assert 1727 == 577` and `assert '00008' not in {'00004', '00008'}`
3. **Task 2 (GREEN): Extract `validate/_contents.py` and finalize `workshop.py` facade** - `267af11` (`feat(09-01): extract validate/_contents.py and finalize workshop.py facade`)
4. **Task 3: Complete `_contents.parse_country_data` spy and internal DAG/public constants tests** - `a4d03a3` (`test(09-01): add _contents parser spy and internal DAG regression tests`)

## Files Created/Modified
- `src/ets2_realism/validate/_manifest.py` — Created; houses 6 manifest constants, `_parse_and_record_sii_hygiene()`, icon/UTF-8/archive helpers, and decomposed `_validate_manifest_*` helpers.
- `src/ets2_realism/validate/_contents.py` — Created; houses 4 asset/country constants, `_ParsedPackagePayloads`, single-pass `_validate_sii_entry()`, `_check_expected_core_files()`, `_validate_package_contents()`, and `_dispatch_profile_invariants()`.
- `src/ets2_realism/validate/workshop.py` — Refactored into 552-line facade preserving all 10 public constants in `__all__`, direct `DirectoryArchive`/`ZipArchive` mounting, `_validate_versions_sii()`, `_validate_declared_package_target()`, `_validate_workshop_root_entries()`, `validate_workshop_package()`, and `validate_local_zip()`.
- `tests/test_validate_workshop.py` — Added `test_single_pass_sii_scan_count_core_workshop_and_local_zip`, `test_single_pass_short_circuits_domain_parsers_on_invalid_utf8_and_3nk`, and `test_validate_internal_dag_and_public_constants`.

## Decisions Made
- Defined explicit `__all__` in `_manifest.py` and `_contents.py` (RUF022-sorted) so `basedpyright --strict` recognizes sibling-imported internal helpers without `reportUnusedFunction` errors.
- Preserved `check_license_taint_bytes()` before `_parse_and_record_sii_hygiene()` / `_validate_utf8_lf_text()` on every text/SII entry to keep Threat T-09-03 mitigations intact.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- `basedpyright --strict` initially flagged `_validate_manifest` in `_manifest.py` as `reportUnusedFunction` before adding explicit `__all__` on `_manifest.py`; resolved inline in Task 1.
- On Windows (`pwsh`), backgrounded full `pytest` runs occasionally missed exit wakeup notifications after printing their final summary; resolved by wrapping invocations with `cmd /c` and checking `manage_task(Action="status")` on wakeup reminders.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- `validate/` decomposition (`ARCH-01` validator half) is complete and verified with `76 passed` (`ruff check`, `ruff format --check`, `basedpyright --strict` all clean with 0 errors).
- Ready for Plan `09-02` (`merge/compose.py` 5-stage decomposition, completing `ARCH-01`) and Wave 2 Plan `09-05` (migrating `tests/test_validate_workshop.py` to `session_core_editions` and `session_minimal_workshop_summer`).

## Self-Check: PASSED

- Verified files exist on disk: `src/ets2_realism/validate/_manifest.py`, `src/ets2_realism/validate/_contents.py`, `src/ets2_realism/validate/workshop.py`, `tests/test_validate_workshop.py`.
- Verified all 4 commits are ancestors of `HEAD`: `89b9145`, `80ba7e0`, `267af11`, `a4d03a3`.
- Verified `src/ets2_realism/validate/__init__.py` unmodified, 0 `validate_sii_hygiene` calls remaining in `src/ets2_realism/validate/`, and 0 stub markers in created/modified modules.
- Verified full gates: `ruff check` (0 errors), `ruff format --check` (133 files formatted), `basedpyright` (0 errors, 0 warnings, 0 notes), `pytest tests/test_validate_workshop.py tests/test_validate_invariants.py tests/test_cli_scaffold.py` (`76 passed, 1 warning in 302.83s`).

---
*Phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture*
*Completed: 2026-12-06*
