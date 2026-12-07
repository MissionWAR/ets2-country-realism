# Phase 6: VFS/SII Performance Foundation & Shared Formatters - Context

**Gathered:** 2026-11-27
**Status:** Ready for planning
**Scope:** Requirements `PERF-01`, `PERF-02`, `PERF-03`

<domain>
## Phase Boundary

Phase 6 establishes the v1.1 VFS and SII performance foundation and shared formatting primitives across Windows and Linux without altering public CLI workflows, snapshot schemas, or AST DAG isolation walls. Specifically, it delivers:
- **64 KiB Chunked Bounded I/O (`PERF-01`):** A shared `read_stream_bounded()` helper eliminating CPython 3.12 / Windows `VirtualAlloc` allocation bombs across all 5 unchunked `read(MAX + 1)` call sites plus `ZipArchive._read_zip_bounded()`, preserving exact DoS byte caps and caller error messages.
- **`VfsStack` Prefix/Lazy Indexing & `ZipArchive` Duplicate Diagnostics (`PERF-02`):** Optional `index_prefixes` filtering and lazy `get_meta()` caching directly on `VfsStack` (preserving `not hasattr(stack, "_seeded_prefixes")` ergonomics), immediate `index_prefixes=("def", "locale")` adoption in `merge/`, and structured `ArchiveDiagnostic("duplicate_entry")` emitted by `ZipArchive` and mapped to SCS validator error `"00003"`.
- **Batched `speed_limits.py` Edits, Single-Pass SII Hygiene Primitives & Shared `sii/format.py` (`PERF-03`):** `SiiDocument.apply_edits()` batching for `speed_limits.py` (`<= 2` lex scans per file with safe multi-insert anchor grouping and deletion-anchor guards), `SiiDocument.input_diagnostics` / `all_diagnostics` + shared `_validate_scan_hygiene()` + `str | bytes | SiiDocument` domain parser overloads, and consolidated SII formatters in `src/ets2_realism/sii/format.py`.

Out of scope for Phase 6 (explicitly deferred to later v1.1 phases):
- Standalone wheel packaging (`_ets2_realism_data`), `src/ets2_realism/paths.py`, cross-platform Steam/ETS2 discovery, version `1.1.0`, and dynamic `anchor_year` (**Phase 7**, `PKG-01`..`PKG-04`).
- Live-feed/FX fixes, `fetch/pipeline.py` decomposition, `_HostLimitedTransport` concurrency, and live canaries (**Phase 8**, `FEED-01`..`FEED-05`).
- Splitting `validate/workshop.py` into `_manifest.py`/`_contents.py` (including wiring single-pass `SiiDocument.parse()` inside `_contents.py`), decomposing `merge/compose.py`, splitting `cli.py` into `cli/`, `tests/conftest.py` session fixtures, and `sysmon` coverage config (**Phase 9**, `ARCH-01`..`ARCH-04`).
- CI SHA pinning, `publish`/`audit` workflow summary CLI subcommands, and v1.1 documentation sync (**Phase 10**, `CI-01`..`CI-04`).

</domain>

<decisions>
## Implementation Decisions

### 1. Bounded 64 KiB Stream I/O Helper (`PERF-01`)
- **D-01 — Single Shared `read_stream_bounded()` in `vfs/types.py`:** Add `read_stream_bounded(stream: BinaryIO, max_bytes: int, *, chunk_size: int = 65536, error_message: str | None = None) -> bytes` (or equivalent clean signature) in `src/ets2_realism/vfs/types.py` and re-export it from `src/ets2_realism/vfs/__init__.py`. `ets2_realism.vfs` is already permitted across every AST DAG wall (`vfs/`, `audit/`, `merge/`, `registry/`, `fetch/`).
- **D-02 — Reuse Across All 6 Bounded Read Sites with Exact Error-Message Preservation:** Replace all 5 unchunked `read(MAX + 1)` call sites (`src/ets2_realism/vfs/dir_archive.py`, `src/ets2_realism/audit/taint.py`, `src/ets2_realism/merge/load_order.py`, `src/ets2_realism/registry/snapshot.py`, `src/ets2_realism/fetch/_parsing.py`) **and** delegate `ZipArchive._read_zip_bounded()` (`src/ets2_realism/vfs/zip_archive.py`) to `read_stream_bounded()` so every bounded stream read shares one audited 64 KiB implementation. Preserve exact existing DoS byte ceilings (`128 MiB` for VFS archive entries, `64 MiB` for taint/load-order/snapshot/OOXML) and caller-specific `ValueError` wording so existing security tests continue passing without modification.

### 2. `VfsStack` Prefix/Lazy Indexing & `ZipArchive` Duplicate Entry Diagnostics (`PERF-02`)
- **D-03 — `VfsStack` `index_prefixes` + Lazy `get_meta()` with Preserved `seeded_prefixes` Ergonomics:** Add `index_prefixes: Sequence[str] | None = None` to both `VfsStack.__init__()` and `VfsStack.from_paths()`. Keep `seeded_prefixes` as a compatibility kwarg on `VfsStack.__init__()` without setting `self._seeded_prefixes` (preserving `tests/test_vfs_stack.py:278,310` `assert not hasattr(stack, "_seeded_prefixes")`). Scope `_ensure_index()` per-layer `list_paths(query_prefixes)` across `pref`, `base/{pref}`, and enabled `dlc_{id}/{pref}` mounts. Replace eager `get_meta()` materialization with `_IndexSlot` + lazy `_resolved_cache` populated on `resolve()`, so `list_paths()` and `exists()` perform zero `get_meta()` / `stat()` / stub-read syscalls.
- **D-04 — Immediate `index_prefixes=("def", "locale")` Adoption in `merge/`:** Wire `VfsStack(index_prefixes=("def", "locale"))` in `src/ets2_realism/merge/load_order.py` and `src/ets2_realism/merge/promods_builder.py` (verified: all `VfsStack` queries in `merge/` strictly target `def/` and `locale/`, while `manifest.sii` is inspected on raw archives prior to mounting). Keep `src/ets2_realism/baseline/extractor.py` unscoped (`index_prefixes=None`) so `def_entry_count = len(def_stack.list_paths())` still records the exact total `def.scs` entry count while benefiting from lazy `get_meta()`.
- **D-05 — `ZipArchive` `duplicate_entry` Fatal in `validate/` and Non-Fatal in `merge/`:** Add `"duplicate_entry"` to `DiagnosticKind` in `src/ets2_realism/vfs/types.py`. In `ZipArchive._load_central_directory()`, emit `self._diag.add("duplicate_entry", norm, ...)` before overwriting an existing normalized path (preserving last-entry-wins payload resolution). Map `diag.kind in {"path_traversal", "duplicate_entry"}` to SCS validator error `"00003"` in `src/ets2_realism/validate/workshop.py:_map_archive_diagnostics()`. Keep `duplicate_entry` non-fatal / diagnostic-only in `VfsStack` and `merge/` (never aborting `compose-local`, flagging `--strict-protected`, or cluttering `ComposeReport.warnings` on repacked community map mods). Update `tests/test_vfs_archives.py:826-827` in lockstep to assert both the `duplicate_entry` diagnostics and the surviving non-duplicate diagnostic.

### 3. Batched `speed_limits.py` Edits & Single-Pass SII Hygiene Primitives (`PERF-03`)
- **D-06 — `SiiDocument.apply_edits()` Batching for `speed_limits.py` (`<= 2` Scans per File):** Expose `compute_attribute_removal_bounds()`, `compute_insert_after_attribute_edit()`, and `apply_edits()` on `SiiDocument` (`src/ets2_realism/sii/document.py`). Rewrite `sii/speed_limits.py` in-place lane patching to batch edits across all in-place-updated units into a single `doc.apply_edits()` call (`<= 2` `scan_sii_structure()` calls per file: initial parse + 1 batched refresh), grouping multiple insertions onto the same anchor (`pending_inserts_by_anchor` keyed by `anchor.span.end`) to preserve field order and never advancing `last_kept_attr` onto a deleted attribute line.
- **D-07 — `SiiDocument` Hygiene API & Domain Parser Overloads (Single-Pass Validator Wiring Deferred to Phase 9):**
  - Keep `validate_sii_hygiene(source, require_siinunit=...)` unchanged as the canonical byte/text validator API, refactored internally to delegate post-scan checks to a shared `_validate_scan_hygiene(text: str, scan: SiiScanResult) -> list[SiiDiagnostic]` helper in `src/ets2_realism/sii/hygiene.py`.
  - Capture pre-normalization `utf8_bom` and `non_lf_line_ending` diagnostics during `SiiDocument.parse()` on `SiiDocument.input_diagnostics: tuple[SiiDiagnostic, ...]`.
  - Rewire `SiiDocument.diagnostics` to call `_validate_scan_hygiene(self._text, self._scan)` directly (eliminating the redundant lex pass while accurately reflecting the current normalized buffer), and expose `SiiDocument.all_diagnostics -> list[SiiDiagnostic]` returning `[*self._input_diagnostics, *self.diagnostics]`.
  - Extend all 5 SII domain parsers (`parse_country_data`, `parse_country_includes`, `parse_speed_limits`, `parse_sign_board`, `parse_localization_db`) to accept `source: str | bytes | SiiDocument` and reuse the passed `SiiDocument` directly when `isinstance(source, SiiDocument)`.
  - Keep `src/ets2_realism/validate/workshop.py` changes minimal in Phase 6 (only `"duplicate_entry"` -> `"00003"` mapping); defer wiring single-pass `SiiDocument.parse()` into package content validation to Phase 9 (`ARCH-01`, `_contents.py` split) to avoid touching the same validation loop twice.

### 4. Consolidated `src/ets2_realism/sii/format.py` (`PERF-03`)
- **D-08 — Focused 3-Helper `sii/format.py` with Full Internal Caller Migration & Preserved Re-Exports:** Create `src/ets2_realism/sii/format.py` consolidating the 3 duplicated SII formatting helpers (`format_sii_string`, `format_fuel_price`, `format_sii_bool`) and re-export all 3 from `src/ets2_realism/sii/__init__.py` (`__all__`). Leave synthesis-only numeric/tuple helpers (`_format_float`, `_format_tuple3`, `_format_tuple4`) inside `package/synthesize.py`. Migrate all internal callers (`sii/country.py`, `sii/speed_limits.py`, `package/synthesize.py`, `package/metadata.py`, `package/totems.py`, `merge/hardcoded_totems.py`) to import directly from `ets2_realism.sii.format` (or `ets2_realism.sii`), while preserving backwards-compatible `format_sii_string` re-exports from `package/synthesize.py` and `package/__init__.py` (and `_format_fuel_price` / `_format_sii_string` aliases in `sii/country.py` if referenced internally).

### Agent's Discretion
- Exact helper parameter naming and default chunk size constant naming (`DEFAULT_STREAM_CHUNK_BYTES = 65536`) in `src/ets2_realism/vfs/types.py`.
- Exact internal dataclass layout for `_IndexSlot` in `src/ets2_realism/vfs/stack.py` and whether `patch_speed_limits()` batches across multiple units in one `apply_edits()` call when mixing in-place and region-replacement units (guaranteeing `<= 2` scans for in-place edits).
- Exact new test names and parametrized edge cases across `tests/test_vfs_archives.py`, `tests/test_vfs_stack.py`, `tests/test_sii_speed_limits.py`, `tests/test_sii_hygiene.py`, `tests/test_validate_workshop.py`, and new `tests/test_sii_format.py` (or existing SII test modules).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or executing Phase 6:**

### Project & Milestone Specs
- `.planning/PROJECT.md` — Core value, v1.1 milestone scope, zero-GPL and SCS hygiene constraints.
- `.planning/REQUIREMENTS.md` — Requirements `PERF-01`, `PERF-02`, `PERF-03` and Out-of-Scope boundaries.
- `.planning/ROADMAP.md` — Phase 6 goal, 4 success criteria, research skip note, and Phase 9 handoff boundary (`ARCH-01`).
- `.planning/STATE.md` — Locked v1.0 and v1.1 architectural decisions.
- `.planning/phases/01-vfs-1-62-baseline-extraction-structural-sii-engine/01-CONTEXT.md` — Phase 1 VFS/SII surgical mutation, BOM/LF normalization, and hygiene invariants.

### v1.1 Research Blueprints
- `.planning/research/v1.1-SUMMARY.md` — Synthesized v1.1 discoveries, empirical 160x Windows I/O benchmark, and lockstep contract tests.
- `.planning/research/v1.1-REFACTOR-CI.md` — Sections `1.6` (`sii/format.py`) and `2.1`–`2.5` (exact `VfsStack` lazy indexing, 5 unchunked `read(MAX+1)` line numbers, `ZipArchive` `duplicate_entry` lockstep updates, `speed_limits.py` batching edge cases, and `SiiDocument.input_diagnostics` / `_validate_scan_hygiene()` design).

### Existing Source & Test Files
- `src/ets2_realism/vfs/types.py`, `src/ets2_realism/vfs/__init__.py`, `src/ets2_realism/vfs/dir_archive.py`, `src/ets2_realism/vfs/zip_archive.py`, `src/ets2_realism/vfs/stack.py`
- `src/ets2_realism/audit/taint.py`, `src/ets2_realism/merge/load_order.py`, `src/ets2_realism/merge/promods_builder.py`, `src/ets2_realism/registry/snapshot.py`, `src/ets2_realism/fetch/_parsing.py`
- `src/ets2_realism/sii/__init__.py`, `src/ets2_realism/sii/document.py`, `src/ets2_realism/sii/hygiene.py`, `src/ets2_realism/sii/country.py`, `src/ets2_realism/sii/speed_limits.py`, `src/ets2_realism/sii/sign_board.py`, `src/ets2_realism/sii/localization.py`
- `src/ets2_realism/package/synthesize.py`, `src/ets2_realism/package/__init__.py`, `src/ets2_realism/package/metadata.py`, `src/ets2_realism/package/totems.py`, `src/ets2_realism/merge/hardcoded_totems.py`
- `src/ets2_realism/validate/workshop.py` (specifically `_map_archive_diagnostics` around lines `514-533`)
- `tests/test_vfs_archives.py` (lines `826-827`), `tests/test_vfs_stack.py` (lines `278,310`), `tests/test_sii_speed_limits.py`, `tests/test_cli_scaffold.py` (AST DAG isolation walls)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/ets2_realism/vfs/zip_archive.py:32-49` (`_read_zip_bounded`) — Existing 64 KiB chunked streaming loop that serves as the exact behavioral reference for `read_stream_bounded()` in `vfs/types.py`.
- `src/ets2_realism/sii/document.py:249-258` (`_apply_reverse_edits`) — Existing reverse-sorted batch span applicator ready to be exposed cleanly via `apply_edits()`.
- `src/ets2_realism/sii/hygiene.py:293-337` — Post-scan hygiene check block cleanly extractable into `_validate_scan_hygiene(text, scan)`.

### Established Patterns
- Frozen Pydantic v2 models (`ConfigDict(frozen=True)`), `@dataclass(frozen=True, slots=True)` for hot VFS structures (`VfsLayer`, `EffectiveVfsEntry`), strict `basedpyright` (`typeCheckingMode = "strict"`), `ruff` (`E`, `F`, `I`, `UP`, `B`, `SIM`, `RUF`), and 100% offline `pytest`.
- AST DAG isolation walls in `tests/test_cli_scaffold.py`: `vfs/` and `sii/` are Layer 1 foundation packages allowed to be imported by all upper domain packages; neither imports any upper package or third-party HTTP/OOXML dependencies.

### Integration Points
- Phase 9 (`ARCH-01`) will directly consume Phase 6's `SiiDocument.input_diagnostics`, `SiiDocument.all_diagnostics`, `_validate_scan_hygiene()`, and `str | bytes | SiiDocument` parser overloads when splitting `validate/workshop.py` into single-pass `validate/_contents.py`.
- All downstream phases (Phases 7–10) immediately benefit from the ~17x Windows `validate_workshop_package()` speedup delivered by `read_stream_bounded()` in `DirectoryArchive`.

</code_context>

<deferred>
## Deferred Ideas

- Wiring single-pass `SiiDocument.parse()` inside `validate/workshop.py` — intentionally deferred to **Phase 9 (`ARCH-01`)** when `validate/workshop.py` is split into `_manifest.py`, `_contents.py`, and `workshop.py`.
- Moving synthesis-specific numeric/tuple formatters (`_format_float`, `_format_tuple3`, `_format_tuple4`) out of `package/synthesize.py` — kept local until another subpackage needs them.

</deferred>

---
*Phase: 06-vfs-sii-performance-foundation-shared-formatters*
*Context gathered: 2026-11-27*
