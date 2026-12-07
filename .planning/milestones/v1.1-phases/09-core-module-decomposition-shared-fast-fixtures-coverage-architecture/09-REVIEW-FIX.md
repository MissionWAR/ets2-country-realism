---
phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
fixed_at: 2026-12-06T17:58:00Z
review_path: .planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-REVIEW.md
fix_scope: all
iteration: 1
findings_in_scope: 9
fixed: 9
skipped: 0
status: all_fixed
---

# Phase 09: Code Review Fix Report

**Fixed at:** 2026-12-06T17:58:00Z
**Source review:** `.planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-REVIEW.md`
**Fix scope:** `all`
**Iteration:** 1

**Summary:**
- Findings in scope: 9
- Fixed: 9 (8 `fixed`, 1 `fixed: requires human verification` for necessity finding `WR-06`)
- Skipped: 0

## Verification Environment

- **Execution location:** Main checkout (`workflow.use_worktrees=false` in `.planning/config.json`) on branch `gsd/phase-09-core-module-decomposition-shared-fast-fixtures-coverage-architecture`.
- **Lint (`uv run --offline ruff check src tests`):** Passed (`All checks passed!`).
- **Format (`uv run --offline ruff format --check src tests`):** Passed (`142 files already formatted`).
- **Typecheck (`uv run --offline basedpyright`):** Passed (`0 errors, 0 warnings, 0 notes`).
- **Targeted pytest (`tests/test_validate_workshop.py`, `tests/test_validate_invariants.py`, `tests/test_compose_local.py`, `tests/test_cli_scaffold.py`, `tests/test_session_fixtures.py`, `tests/test_baseline_extractor.py`, `tests/test_baseline_contracts.py` with `-m "not live_network and not local_ets2 and not local_promods"`):** `113 passed, 3 deselected, 1 warning in 132.71s`.
- **Sysmon coverage smoke (`tests/test_session_fixtures.py`, `tests/test_cli_scaffold.py` with `-W error::coverage.exceptions.CoverageWarning --cov=ets2_realism --cov-report=term`):** `23 passed in 10.07s`, zero `CoverageWarning`, `.coverage` removed after check.

## Fixed Issues

### WR-01: Unprotected temp-file write and `except Exception:` in `merge/compose.py` atomic writers

**Status:** `fixed`
**Files modified:** `src/ets2_realism/merge/compose.py`, `tests/test_compose_local.py`
**Commit:** `96e3191`
**Applied fix:** Wrapped `tempfile.NamedTemporaryFile(..., delete=False)` creation, writes, validation, and `os.replace()` inside `try / except BaseException:` with `contextlib.suppress(OSError)` around `unlink(missing_ok=True)` in both `_write_report_json()` and `_stage_validate_and_emit_combo_scs()`. Added `test_compose_atomic_writers_cleanup_temp_files_on_write_error_and_keyboard_interrupt` covering `write()` `OSError` and `KeyboardInterrupt` cleanup.

### WR-02: Early return on `doc is None` in `_validate_sii_entry()` drops `00003` allowlist and duplicate-slug errors

**Status:** `fixed`
**Files modified:** `src/ets2_realism/validate/_contents.py`, `tests/test_validate_workshop.py`
**Commit:** `594bc71`
**Applied fix:** Removed the blanket early return on `doc is None` in `_validate_sii_entry()` and instead guarded `doc`-dependent calls (`doc.find_units(...)` and each allowlisted branch's `parse_*(doc)`) while preserving `seen_country_slugs` duplicate tracking and fallthrough `00003` diagnostics for rogue `.sii`/`.sui` and locale files. Added `test_rogue_and_duplicate_3nk_or_invalid_utf8_sii_still_emit_00003`.

### WR-03: `_validate_workshop_root_entries()` opens extraneous `.scs` symlinks without symlink/containment guard

**Status:** `fixed`
**Files modified:** `src/ets2_realism/validate/workshop.py`, `tests/test_validate_workshop.py`
**Commit:** `2166931`
**Applied fix:** Passed `resolved_workshop_root` into `_validate_workshop_root_entries()` and gated both `FORBIDDEN_TOTEM_EXTENSIONS` and `.scs` magic-byte peeking behind `not _is_unsafe_root_link(entry, resolved_workshop_root)` before `entry.is_file()` / `entry.open("rb")`. Added `test_extraneous_root_scs_symlink_is_not_opened_for_magic_peek`.

### WR-04: `_COPYLEFT_LICENSE_RE` misses underscore-delimited GPL tokens and `"GNU Library General Public License"`, and metadata audit uses `.get()`

**Status:** `fixed`
**Files modified:** `tests/test_cli_scaffold.py`
**Commit:** `07a9007`
**Applied fix:** Replaced `\b` boundaries in `_COPYLEFT_LICENSE_RE` with `(?<![A-Za-z0-9])` / `(?![A-Za-z0-9])`, added `Library\s+(?:or\s+Lesser\s+)?` to match historical LGPL names, switched `test_zero_gpl_dependencies_in_lockfile_and_metadata()` to inspect all occurrences via `meta.get_all(...)` with pre-check `.strip()`, and expanded `copyleft_samples` with `GPL_3.0`, `LGPL_2.1`, `AGPL_3`, and `GNU Library [or Lesser] General Public License v2`.

### WR-05: Unanchored `"\\.\\.\\."` in `[tool.coverage.report].exclude_also` silently excludes production lines with `"..."`

**Status:** `fixed`
**Files modified:** `pyproject.toml`, `tests/test_cli_scaffold.py`
**Commit:** `c78e565`
**Applied fix:** Replaced unanchored `"\\.\\.\\."` in `pyproject.toml` `[tool.coverage.report].exclude_also` with stub-anchored `"^\\s*\\.\\.\\.\\s*$"` and `":\\s*\\.\\.\\.\\s*$"`, and added regression assertions in `test_pyproject_metadata_and_quality_gates()` verifying Protocol stubs match while executable lines containing literal `"..."` do not.

### IN-01: Harden `session_core_editions` dict container check and pin explicit `prices_lock_path=LOCK_PATH`

**Status:** `fixed`
**Files modified:** `tests/_fixtures.py`, `tests/conftest.py`, `tests/test_session_fixtures.py`
**Commit:** `1067825`
**Applied fix:** Passed `prices_lock_path=LOCK_PATH` explicitly in `session_core_editions`, snapshotted `initial_editions = dict(editions)` before `yield`, and extracted `assert_editions_unmutated()` to verify both dict container integrity and artifact SHA-256 digests on teardown. Added `test_assert_editions_unmutated_detects_container_pop_and_key_replacement`.

### IN-02: Uncaught `OSError` in `cli/baseline_cmd.py` write/verify paths and redundant `FileNotFoundError` in CLI `except` tuples

**Status:** `fixed`
**Files modified:** `src/ets2_realism/cli/baseline_cmd.py`, `src/ets2_realism/cli/compose_cmd.py`, `src/ets2_realism/cli/fetch_cmd.py`, `src/ets2_realism/cli/package_cmd.py`, `src/ets2_realism/cli/publish_cmd.py`, `src/ets2_realism/cli/registry_cmd.py`, `src/ets2_realism/cli/validate_cmd.py`, `tests/test_baseline_extractor.py`
**Commit:** `d0ab7d4`
**Applied fix:** Extended the `try/except` block in `_handle_baseline_extract()` to cover `verify_baseline_bundle()` and `write_baseline_bundle()`, removed redundant `FileNotFoundError`/`NotADirectoryError` entries from CLI `except` tuples already catching `OSError`, and added `test_cli_baseline_extract_handles_oserror_during_write_and_check`.

### IN-03: Stage 4 (`_compile_combo_totems`) mutates frozen Stage 3 DTO's `payloads` dict in-place

**Status:** `fixed`
**Files modified:** `src/ets2_realism/merge/compose.py`, `tests/test_compose_local.py`
**Commit:** `f8364b6`
**Applied fix:** Added `payloads: dict[str, bytes]` to `_TotemStageResult`, refactored `_compile_combo_totems()` to build and return its own payload dictionary without mutating Stage 3's `_CountryPatchResult.payloads`, merged `payloads = {**patch_res.payloads, **totem_res.payloads}` inside `compose_local()`, and updated `output_entry_count=len(payloads)`. Added `test_compose_stage4_totems_returns_separate_payloads_without_mutating_stage3`.

### WR-06: Impossible-state guard — redundant `SiiEncodingError` in `except` clauses over pre-parsed `SiiDocument`

**Status:** `fixed: requires human verification`
**Category:** `necessity`
**Files modified:** `src/ets2_realism/validate/_contents.py`
**Commit:** `7de56d6`
**Applied fix:** Removed the unused `SiiEncodingError` import from `src/ets2_realism/validate/_contents.py` and simplified the five parser `except` clauses over pre-parsed `SiiDocument` objects to `except (ValueError, ValidationError) as exc:`. Marked `fixed: requires human verification` per necessity-category policy.

---

_Fixed: 2026-12-06T17:58:00Z_
_Fixer: the agent (gsd-code-fixer)_
_Iteration: 1_
