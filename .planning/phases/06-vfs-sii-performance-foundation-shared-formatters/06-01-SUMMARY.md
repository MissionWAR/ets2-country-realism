---
phase: 06-vfs-sii-performance-foundation-shared-formatters
plan: "01"
subsystem: vfs-bounded-streaming-io
tags: [vfs, perf-01, chunked-io, dos-hardening, toctou, ooxml, clean-room, strict-typing]
dependency_graph:
  requires:
    - "05-04 (All 7 AST DAG isolation walls in tests/test_cli_scaffold.py and license taint scanner in audit/taint.py)"
  provides:
    - "DEFAULT_STREAM_CHUNK_BYTES (65536), _ReadableBinaryStream(Protocol), and read_stream_bounded() in Layer 0 src/ets2_realism/vfs/types.py (re-exported from ets2_realism.vfs)"
    - "Unified <= 64 KiB chunked streaming across all 6 bounded binary read sites (vfs/zip_archive.py, vfs/dir_archive.py, audit/taint.py, merge/load_order.py, registry/snapshot.py, fetch/_parsing.py)"
    - "Unit, boundary, zero-budget, chunk-size spy, TOCTOU in-flight overflow, and spoofed-header OOXML decompression cap regression tests in tests/test_vfs_archives.py and tests/test_fetch_global_tier1.py"
  affects:
    - "06-02 (Shares vfs/types.py, vfs/zip_archive.py, merge/load_order.py, and tests/test_vfs_archives.py sequentially in Wave 2)"
    - "Phase 7-10 downstream commands and Windows validate_workshop_package() I/O path"
tech-stack:
  added: []
  patterns:
    - "Structural typing via _ReadableBinaryStream(Protocol) so io.BufferedReader, io.BytesIO, and zipfile.ZipExtFile (IO[bytes]) all pass basedpyright --strict with zero casts or ignores"
    - "Bounded chunk sizing read_size = min(chunk_size, (max_bytes - total) + 1) capping single-call buffers at <= 64 KiB while handling max_bytes == 0 cleanly (reads at most 1 byte)"
key-files:
  created: []
  modified:
    - src/ets2_realism/vfs/types.py
    - src/ets2_realism/vfs/__init__.py
    - src/ets2_realism/vfs/zip_archive.py
    - src/ets2_realism/vfs/dir_archive.py
    - src/ets2_realism/audit/taint.py
    - src/ets2_realism/merge/load_order.py
    - src/ets2_realism/registry/snapshot.py
    - src/ets2_realism/fetch/_parsing.py
    - tests/test_vfs_archives.py
    - tests/test_fetch_global_tier1.py
decisions:
  - "Placed DEFAULT_STREAM_CHUNK_BYTES = 65536, _ReadableBinaryStream(Protocol), and read_stream_bounded() in Layer 0 src/ets2_realism/vfs/types.py (re-exported from ets2_realism.vfs in RUF022 order) so all 6 callers across vfs/, audit/, merge/, registry/, and fetch/ share one audited helper without breaching any AST DAG isolation wall."
  - "Preserved every caller's pre-check stat/header cap, exact verbatim ValueError wording, single-open TOCTOU handle in registry/snapshot.py, and cumulative remaining_budget == 0 behavior in fetch/_parsing.py."
metrics:
  duration: "15m"
  completed: "2026-12-01"
status: complete
actuals:
  tokens: 48597
  tasks: 2
  commits: 0
plan_head_before: 2660824a36f565232b949a17c902bbf1ba16af33
plan_head_after: 2660824a36f565232b949a17c902bbf1ba16af33
---

# Phase 6 Plan 01: Shared 64 KiB `read_stream_bounded()` Across All 6 Bounded Read Sites Summary

Implemented a single audited `64 KiB` chunked stream reader (`DEFAULT_STREAM_CHUNK_BYTES = 65536`, `_ReadableBinaryStream(Protocol)`, and `read_stream_bounded()`) in Layer 0 `src/ets2_realism/vfs/types.py` (re-exported from `ets2_realism.vfs`) and migrated all `6` bounded binary read sites (`vfs/zip_archive.py`, `vfs/dir_archive.py`, `audit/taint.py`, `merge/load_order.py`, `registry/snapshot.py`, and `fetch/_parsing.py`) to eliminate CPython 3.12 / Windows `64–128 MiB` per-file `VirtualAlloc` buffer allocation spikes while preserving exact DoS caps, verbatim `ValueError` messages, single-open TOCTOU invariants, and all `7` AST DAG isolation walls.

## Tasks Completed

| Task | Name | Commit | Key Files |
|------|------|--------|-----------|
| 1 (`tracer`, TDD) | Implement shared `64 KiB` `read_stream_bounded()` in `vfs/types.py` (re-exported in `vfs/__init__.py`) and wire through `ZipArchive` and `DirectoryArchive` | *(deferred to Wave 1 orchestrator)* | `src/ets2_realism/vfs/{types,__init__,zip_archive,dir_archive}.py`, `tests/test_vfs_archives.py` |
| 2 (`auto`, TDD) | Migrate remaining `4` bounded read call sites (`audit/taint.py`, `merge/load_order.py`, `registry/snapshot.py`, `fetch/_parsing.py`) to `read_stream_bounded()` | *(deferred to Wave 1 orchestrator)* | `src/ets2_realism/audit/taint.py`, `src/ets2_realism/merge/load_order.py`, `src/ets2_realism/registry/snapshot.py`, `src/ets2_realism/fetch/_parsing.py`, `tests/test_fetch_global_tier1.py` |

*(Per Wave 1 parallel coordination rules, git staging and atomic commits are deferred to the orchestrator after both `06-01` and `06-03` complete.)*

## Verification Results

- **Source scan for remaining unchunked `.read(... + 1)` across `src/ets2_realism/**/*.py`:** `ZERO_HITS`
- **Stub scan across modified source files:** `ZERO_STUBS`
- **`uv run --offline ruff check` (all 10 modified files):** `All checks passed!`
- **`uv run --offline ruff format --check` (all 10 modified files):** `10 files already formatted`
- **`uv run --offline basedpyright` (all 10 modified files, strict mode Python `3.12`):** `0 errors, 0 warnings, 0 notes`
- **Task 1 TDD gate (`tests/test_vfs_archives.py` + `tests/test_vfs_stack.py` incl. local markers):** `37 passed` (after confirming RED `ImportError` first)
- **Task 2 TDD gate (`tests/test_vfs_archives.py`, `tests/test_vfs_stack.py`, `tests/test_license_taint_gate.py`, `tests/test_merge_load_order.py`, `tests/test_registry_snapshot.py`, `tests/test_fetch_global_tier1.py`, `tests/test_cli_scaffold.py`, `tests/test_validate_workshop.py` with `-m "not local_ets2 and not local_promods"`):** `157 passed, 1 warning` (after confirming RED chunk-size spy failure first)

## Threat Mitigations Verified

| Threat ID | Mitigation Verified |
|-----------|---------------------|
| **T-06-01** | All `6` bounded binary read sites delegate to `read_stream_bounded()` with `read_size = min(chunk_size, (max_bytes - total) + 1) <= 65536`; enforced via binary handle spy in `tests/test_vfs_archives.py` and `ZipExtFile.read` spy in `tests/test_fetch_global_tier1.py`. |
| **T-06-02** | `read_stream_bounded()` enforces hard streaming byte limits independent of `ZipInfo.file_size` and handles `max_bytes == 0` (`remaining_budget == 0`) by reading at most `1` byte (passing empty trailing members and immediately rejecting 1-byte overflow or spoofed-header bombs). |
| **T-06-03** | `registry/snapshot.py` keeps `read_stream_bounded()` inside the single `with path.open("rb") as fh:` context (`opened_paths.count(snap_path) == 1` verified in `tests/test_registry_snapshot.py`), and `DirectoryArchive.read_bytes()` catches in-flight file growth past `MAX_DIR_ENTRY_BYTES` even when `stat().st_size` reports a small size. |
| **T-06-04** | `src/ets2_realism/vfs/types.py` remains strictly stdlib + `pydantic` (Layer 0 leaf); all `7` AST DAG isolation walls pass in `tests/test_cli_scaffold.py` and `tests/test_validate_workshop.py`. |
| **T-06-SC** | Zero new external runtime dependencies (`pyproject.toml` and `uv.lock` untouched). |

## Deviations from Plan

None — plan executed exactly as written.

## Self-Check: PASSED

- All `10` modified source/test files verified on disk and clean under `ruff check`, `ruff format --check`, and `basedpyright --strict`.
- Zero unchunked `.read(... + 1)` calls remain in `src/ets2_realism/`.
- All `157` offline tests across the `8` target suites (plus `37` VFS archive/stack tests incl. local markers) passed with zero failures.
