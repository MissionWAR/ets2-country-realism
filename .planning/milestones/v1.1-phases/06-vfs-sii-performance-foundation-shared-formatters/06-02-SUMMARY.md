---
phase: 06-vfs-sii-performance-foundation-shared-formatters
plan: "02"
subsystem: vfs-stack-lazy-indexing-and-zip-duplicates
tags: [vfs, perf-02, lazy-indexing, index-prefixes, zip-diagnostics, scs-00003, strict-typing]
dependency_graph:
  requires:
    - "06-01 (Shared 64 KiB read_stream_bounded() in vfs/types.py and ZipArchive/load_order.py updates)"
  provides:
    - "VfsStack.__init__() and VfsStack.from_paths() index_prefixes filtering across root, base/, and enabled dlc_*/ mounts with preserved not hasattr(stack, '_seeded_prefixes') ergonomics"
    - "_IndexSlot + lazy _resolved_cache materialization in VfsStack so list_paths() and exists() execute 0 get_meta() and 0 read_bytes() calls, with 3nK cache coherence on read_bytes()"
    - "Immediate VfsStack(index_prefixes=('def', 'locale')) adoption in merge/load_order.py and merge/promods_builder.py while keeping baseline/extractor.py unscoped"
    - "DiagnosticKind 'duplicate_entry' in vfs/types.py emitted by ZipArchive._load_central_directory() before overwriting (preserving last-entry-wins) and mapped to SCS validator error '00003' in validate/workshop.py without spurious '00007'"
  affects:
    - "Phase 9 ARCH-01 (validate/workshop.py split into _manifest.py/_contents.py preserves duplicate_entry -> 00003 mapping)"
    - "Multi-archive ProMods & local map combo workflows (skip non-def/non-locale texture/model trees)"
tech-stack:
  added: []
  patterns:
    - "Lightweight _IndexSlot(frozen=True, slots=True) winning-layer table separating cheap path enumeration from lazy get_meta()/stub-inspection in resolve()"
    - "Structured ArchiveDiagnostic(kind='duplicate_entry') emitted before overwrite in ZipArchive while keeping VfsStack and merge/ strictly non-fatal"
key-files:
  created: []
  modified:
    - src/ets2_realism/vfs/types.py
    - src/ets2_realism/vfs/zip_archive.py
    - src/ets2_realism/vfs/stack.py
    - src/ets2_realism/merge/load_order.py
    - src/ets2_realism/merge/promods_builder.py
    - src/ets2_realism/validate/workshop.py
    - tests/test_vfs_archives.py
    - tests/test_vfs_stack.py
    - tests/test_validate_workshop.py
decisions:
  - "Added index_prefixes: Sequence[str] | None = None to VfsStack.__init__() and VfsStack.from_paths() (normalizing '' to unscoped None and () to empty) while retaining seeded_prefixes only as a compatibility kwarg without setting self._seeded_prefixes (D-03)."
  - "Adopted VfsStack(index_prefixes=('def', 'locale')) in merge/load_order.py and merge/promods_builder.py while leaving baseline/extractor.py unscoped so def_entry_count stays exact (D-04)."
  - "Added 'duplicate_entry' to DiagnosticKind in vfs/types.py, emitted it in ZipArchive._load_central_directory() before overwriting (preserving last-entry-wins), mapped {'path_traversal', 'duplicate_entry'} to SCS '00003' in validate/workshop.py without emitting '00007', kept VfsStack/merge non-fatal, and updated tests/test_vfs_archives.py:826-827 in lockstep (D-05)."
metrics:
  duration: "25m"
  completed: "2026-12-01"
status: complete
actuals:
  tasks: 3
  commits: 3
---

# Phase 6 Plan 02: `VfsStack` Prefix/Lazy Indexing & `ZipArchive` Duplicate Diagnostics Summary

Implemented scoped lazy indexing on `VfsStack` (`index_prefixes`, `_IndexSlot`, and lazy `_resolved_cache`), adopted `index_prefixes=("def", "locale")` in `merge/load_order.py` and `merge/promods_builder.py` (keeping `baseline/extractor.py` unscoped), and added structured `ArchiveDiagnostic("duplicate_entry")` in `ZipArchive` mapped cleanly to SCS validator error `"00003"` in `validate/workshop.py` (with zero spurious `"00007"` and non-fatal handling across `VfsStack` and `merge/`).

## Tasks Completed

| Task | Name | Key Files |
|------|------|-----------|
| 1 (`tracer`, TDD) | Add `index_prefixes` filtering and lazy `_IndexSlot` / `_resolved_cache` materialization to `VfsStack` | `src/ets2_realism/vfs/stack.py`, `tests/test_vfs_stack.py` |
| 2 (`auto`, TDD) | Adopt `index_prefixes=("def", "locale")` in `merge/load_order.py` and `merge/promods_builder.py` (keeping `baseline/extractor.py` unscoped) | `src/ets2_realism/merge/load_order.py`, `src/ets2_realism/merge/promods_builder.py`, `tests/test_vfs_stack.py` |
| 3 (`auto`, TDD) | Emit structured `ArchiveDiagnostic("duplicate_entry")` in `ZipArchive`, map to SCS `"00003"` in `validate/workshop.py`, and update `tests/test_vfs_archives.py` & `tests/test_validate_workshop.py` in lockstep | `src/ets2_realism/vfs/types.py`, `src/ets2_realism/vfs/zip_archive.py`, `src/ets2_realism/validate/workshop.py`, `tests/test_vfs_archives.py`, `tests/test_validate_workshop.py`, `tests/test_vfs_stack.py` |

## Verification Results

- **`uv run --offline ruff check` (full repo):** `All checks passed!`
- **`uv run --offline ruff format --check` (full repo):** `126 files already formatted`
- **`uv run --offline basedpyright` (full repo, strict Python `3.12`):** `0 errors, 0 warnings, 0 notes`
- **Targeted Wave 2 pytest suite (`tests/test_vfs_archives.py`, `tests/test_vfs_stack.py`, `tests/test_merge_load_order.py`, `tests/test_promods_builder.py`, `tests/test_compose_local.py`, `tests/test_baseline_extractor.py`, `tests/test_validate_workshop.py`, `tests/test_cli_scaffold.py` with `-m "not local_ets2 and not local_promods"`):** `135 passed, 2 deselected, 1 warning`
- **Key invariants verified:**
  - `list_paths()` and `exists()` perform `0` `get_meta()` and `0` `read_bytes()` calls (spy-verified).
  - `not hasattr(stack, "_seeded_prefixes")` preserved.
  - `3nK\x01` payload discovery in `read_bytes()` invalidates `_resolved_cache` cleanly so subsequent `resolve()` returns updated `meta.three_nk is True`.
  - `r_dup` in `tests/test_validate_workshop.py` asserts both `"00003" in _issue_codes(r_dup)` and `"00007" not in _issue_codes(r_dup)`.
  - `baseline/extractor.py` untouched; `validate/workshop.py` modified by only 1 line (`D-05`/`D-07`).

## Threat Mitigations Verified

| Threat ID | Mitigation Verified |
|-----------|---------------------|
| **T-06-05** | `ZipArchive._load_central_directory()` emits `"duplicate_entry"` before overwriting while preserving last-entry-wins; `validate/workshop.py` maps `"duplicate_entry"` directly to SCS error `"00003"` without false-positive `"00007"`. |
| **T-06-06** | `VfsStack._ensure_index()` clears `_resolved_cache` on every rebuild after `mount()`, and `read_bytes()` evicts the cached entry when `3nK\x01` is discovered dynamically on first read. |
| **T-06-07** | `duplicate_entry` remains non-fatal in `VfsStack` and `merge/`, preventing regressions on community map mods containing duplicate entries. |
| **T-06-SC** | Zero new external runtime dependencies (`pyproject.toml` and `uv.lock` untouched). |

## Deviations from Plan

None — plan executed as designed (executor experienced a transient network TLS error right at the final pytest step after completing all 9 planned file edits; orchestrator completed the final test verification, diff review, and summary write-up).

## Self-Check: PASSED

- All `9` modified files verified against `06-02-PLAN.md` `files_modified` (`baseline/extractor.py` untouched, `validate/workshop.py` minimal 1-line `D-05` mapping).
- Full-repo `ruff check`, `ruff format --check`, `basedpyright`, and `135` targeted tests all green.
