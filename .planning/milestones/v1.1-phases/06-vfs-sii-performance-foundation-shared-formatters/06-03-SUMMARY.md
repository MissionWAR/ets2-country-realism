---
phase: 06-vfs-sii-performance-foundation-shared-formatters
plan: "03"
subsystem: sii-formatters-single-pass-hygiene-batched-edits
tags: [perf-03, sii-format, sii-hygiene, sii-document, speed-limits, single-pass, batch-edits, ast-dag]
dependency_graph:
  requires:
    - "Phase 1 structural SII/SUI lexer, hygiene validator, surgical SiiDocument, and domain adapters (`src/ets2_realism/sii/`)"
    - "Phase 2/4 clean-room synthesizers & hardcoded totem rewriter (`package/{synthesize,metadata,totems}.py`, `merge/hardcoded_totems.py`)"
  provides:
    - "Pure stdlib-only (`math`) Layer 0 scalar formatter leaf `src/ets2_realism/sii/format.py` exporting `format_sii_string`, `format_fuel_price`, and `format_sii_bool`, re-exported from `ets2_realism.sii` (`RUF022`-sorted) with all 6 internal callers migrated and backwards-compatible re-exports preserved (`D-08`)"
    - "Shared `_extract_input_hygiene()` and `_validate_scan_hygiene(text, scan)` in `src/ets2_realism/sii/hygiene.py`, pre-normalization `SiiDocument.input_diagnostics`, zero-rescan `SiiDocument.diagnostics`, combined `SiiDocument.all_diagnostics`, and `str | bytes | SiiDocument` overloads across all 5 SII domain parsers (`D-07`)"
    - "Batch-editing API on `SiiDocument` (`compute_attribute_removal_bounds()`, `compute_insert_after_attribute_edit()`, `apply_edits()` with span-bounds and post-descending-sort non-overlap enforcement) and batched `sii/speed_limits.py` in-place lane patching executing in `<= 2` `scan_sii_structure()` calls per file (`== 1` on no-op) (`D-06`)"
  affects:
    - "Phase 9 `ARCH-01` (`validate/_contents.py` split consumes `SiiDocument.input_diagnostics`, `SiiDocument.all_diagnostics`, and the 5 `SiiDocument` domain parser overloads directly)"
tech-stack:
  added: []
  patterns:
    - "Layer 0 stdlib-only (`math`) scalar formatter consolidation with explicit `format_sii_string as format_sii_string` re-export for `basedpyright --strict` (`D-08`)"
    - "Two-stage SII hygiene decomposition (`_extract_input_hygiene` + `_validate_scan_hygiene`) reusing cached `SiiDocument._scan` with 0 extra lex passes (`D-07`)"
    - "Reverse-sorted non-overlapping span batch application (`end <= prev_start`) with `pending_inserts_by_anchor` grouping keyed by `anchor.span.end` and deleted-anchor guard (`D-06`)"
key-files:
  created:
    - src/ets2_realism/sii/format.py
    - tests/test_sii_format.py
  modified:
    - src/ets2_realism/sii/__init__.py
    - src/ets2_realism/sii/hygiene.py
    - src/ets2_realism/sii/document.py
    - src/ets2_realism/sii/country.py
    - src/ets2_realism/sii/speed_limits.py
    - src/ets2_realism/sii/sign_board.py
    - src/ets2_realism/sii/localization.py
    - src/ets2_realism/package/synthesize.py
    - src/ets2_realism/package/metadata.py
    - src/ets2_realism/package/totems.py
    - src/ets2_realism/merge/hardcoded_totems.py
    - tests/test_sii_document.py
    - tests/test_sii_hygiene.py
    - tests/test_sii_speed_limits.py
    - tests/test_sii_country.py
    - tests/test_sii_boards_locales.py
decisions:
  - "Kept `src/ets2_realism/sii/format.py` pure stdlib (`math` only) with `format_sii_string`, `format_fuel_price`, and `format_sii_bool`, leaving synthesis-only `_format_float`, `_format_tuple3`, and `_format_tuple4` local inside `package/synthesize.py` (`D-08`)."
  - "Preserved explicit `format_sii_string as format_sii_string` re-export in `package/synthesize.py` (keeping `package/__init__.py` green under `basedpyright --strict`) and `_format_fuel_price` / `_format_sii_string` aliases in `sii/country.py`, while migrating `merge/hardcoded_totems.py` directly to Layer 0 `sii.format`."
  - "Validated non-overlap (`end <= prev_start`) across reverse-sorted edits in `SiiDocument._apply_reverse_edits()` before splicing so overlapping spans raise `ValueError` atomically while valid boundary delete+insert pairs `(pos, pos + L, '')` + `(pos, pos, text)` apply cleanly."
  - "Left `src/ets2_realism/validate/workshop.py` strictly untouched per `D-07` (single-pass validation wiring deferred to Phase 9 `ARCH-01`)."
metrics:
  duration: "12m wall-clock"
  completed: "2026-12-01"
status: complete
actuals:
  tokens: 14730
  tasks: 3
  commits: 0
plan_head_before: 2660824a36f565232b949a17c902bbf1ba16af33
plan_head_after: 2660824a36f565232b949a17c902bbf1ba16af33
---

# Phase 6 Plan 03: Consolidated `sii/format.py`, Single-Pass SII Hygiene Primitives & Batched `speed_limits.py` Edits Summary

Consolidated the 3 duplicated SII scalar literal formatters (`format_sii_string`, `format_fuel_price`, `format_sii_bool`) into pure stdlib-only `src/ets2_realism/sii/format.py` and migrated all 6 internal callers while preserving backwards-compatible re-exports (`D-08`), extracted shared `_extract_input_hygiene()` and `_validate_scan_hygiene(text, scan)` in `src/ets2_realism/sii/hygiene.py` to power zero-rescan `SiiDocument.diagnostics` + pre-normalization `SiiDocument.input_diagnostics` + `SiiDocument.all_diagnostics` and `str | bytes | SiiDocument` overloads across all 5 SII domain parsers (`D-07`), and implemented non-overlapping batched `SiiDocument.apply_edits()` to rewrite `src/ets2_realism/sii/speed_limits.py` in-place lane patching from `O(lanes * fields)` lex scans down to `<= 2` `scan_sii_structure()` calls per file (`== 1` on no-op) (`D-06`).

*(Note: Per Wave 1 parallel coordination rules, git staging/commits and full-repo gate execution are performed sequentially by the orchestrator after both Wave 1 executors complete.)*

## Tasks Completed

| Task | Name | Mode | Key Files |
|------|------|------|-----------|
| 1 (`06-03-01`) | Create consolidated `src/ets2_realism/sii/format.py`, re-export from `sii/__init__.py`, migrate all 6 internal callers, preserve backwards-compatible re-exports | Tracer (RED -> GREEN) | `src/ets2_realism/sii/{format,__init__,country,speed_limits}.py`, `src/ets2_realism/package/{synthesize,metadata,totems}.py`, `src/ets2_realism/merge/hardcoded_totems.py`, `tests/test_sii_format.py` |
| 2 (`06-03-02`) | Extract `_extract_input_hygiene()` / `_validate_scan_hygiene()`, wire `SiiDocument.{input_diagnostics,diagnostics,all_diagnostics}`, and add `str \| bytes \| SiiDocument` overloads to all 5 SII domain parsers | Auto TDD (RED -> GREEN) | `src/ets2_realism/sii/{hygiene,document,country,speed_limits,sign_board,localization}.py`, `tests/test_sii_{hygiene,document,country,speed_limits,boards_locales}.py` |
| 3 (`06-03-03`) | Expose batched `SiiDocument.apply_edits()` with overlap safety and rewrite `speed_limits.py` in-place lane patching to `<= 2` lex scans per file | Auto TDD (RED -> GREEN) | `src/ets2_realism/sii/{document,speed_limits}.py`, `tests/test_sii_{document,speed_limits}.py` |

## Achieved Coverage & Contracts

- **Consolidated SII Scalar Formatters (`D-08`):** `src/ets2_realism/sii/format.py` imports stdlib `math` only and exports `format_fuel_price`, `format_sii_bool`, and `format_sii_string` (`RUF022`-sorted `__all__`, re-exported from `ets2_realism.sii`). All 6 internal callers (`sii/country.py`, `sii/speed_limits.py`, `package/synthesize.py`, `package/metadata.py`, `package/totems.py`, `merge/hardcoded_totems.py`) import from `ets2_realism.sii.format`. Explicit `format_sii_string as format_sii_string` in `package/synthesize.py` keeps `package/__init__.py` passing `basedpyright --strict`, `_format_fuel_price`/`_format_sii_string` aliases remain in `sii/country.py`, and `_format_float`/`_format_tuple3`/`_format_tuple4` remain local in `package/synthesize.py`.
- **Single-Pass SII Hygiene Primitives & 5 Parser Overloads (`D-07`):** `sii/hygiene.py` exposes `_extract_input_hygiene(source, strict_utf8=...)` and `_validate_scan_hygiene(text, scan)` keeping `validate_sii_hygiene()` byte-for-byte identical. `SiiDocument.parse()` records pre-normalization `utf8_bom` and `non_lf_line_ending` diagnostics on `SiiDocument.input_diagnostics` while continuing to raise `SiiEncodingError` on invalid UTF-8 bytes; `SiiDocument.diagnostics` evaluates `_validate_scan_hygiene(self._text, self._scan)` with **0** extra `scan_sii_structure()` calls; `SiiDocument.all_diagnostics` achieves exact parity with `validate_sii_hygiene()`. All 5 domain parsers (`parse_country_includes`, `parse_country_data`, `parse_speed_limits`, `parse_sign_board`, `parse_localization_db`) accept `str | bytes | SiiDocument` with **0** extra lex scans when given a `SiiDocument`. `src/ets2_realism/validate/workshop.py` was not modified.
- **Batched `SiiDocument.apply_edits()` & `speed_limits.py` (`D-06`):** `SiiDocument` exposes `compute_attribute_removal_bounds()`, `compute_insert_after_attribute_edit()`, and `apply_edits()` (0 scans on empty edit list, span bounds validation, and atomic post-descending-sort `end <= prev_start` overlap rejection that permits boundary delete+insert pairs). `patch_speed_limits()` validates all `vehicle_class` keys upfront, collects all in-place lane edits across all targeted units via `_collect_unit_in_place_edits()` using `pending_inserts_by_anchor` keyed by `anchor.span.end` (never advancing `last_kept_attr` onto deleted lines), and executes a single `doc.apply_edits()` call (`<= 2` `scan_sii_structure()` calls per file, `== 1` on no-op, down from `15` on the multi-unit fixture).

## Verification Results (Wave 1 Scoped)

- `uv run --offline ruff check <19 06-03 files>`: `All checks passed!`
- `uv run --offline ruff format --check <19 06-03 files>`: `19 files already formatted`
- `uv run --offline basedpyright <19 06-03 files>`: `0 errors, 0 warnings, 0 notes` (strict mode, Python `3.12`)
- `uv run --offline python -u -m pytest tests/test_sii_format.py tests/test_sii_hygiene.py tests/test_sii_document.py tests/test_sii_country.py tests/test_sii_speed_limits.py tests/test_sii_boards_locales.py tests/test_package_synthesize.py tests/test_package_icons_metadata.py tests/test_totem_compiler.py tests/test_hardcoded_totems.py -x`: **113 passed in 2.12s**
- `uv run --offline python -u -m pytest tests/test_cli_scaffold.py -x`: **12 passed in 0.79s** (all 7 AST DAG isolation walls and package layout gates intact)

## Threat Mitigations Verified

| Threat ID | Mitigation Verified |
|-----------|---------------------|
| **T-06-08** | `format_sii_string()` strictly rejects `\` and `\x00` and escapes `"`, `\r`, `\n`, `\t`; `format_fuel_price()` enforces `math.isfinite(value) and value >= 0`; verified across 31 test cases in `tests/test_sii_format.py`. |
| **T-06-09** | `SiiDocument.apply_edits()` validates `0 <= start <= end <= len(text)` and enforces `end <= prev_start` in `_apply_reverse_edits()` before splicing; `_collect_unit_in_place_edits()` groups inserts via `pending_inserts_by_anchor` keyed by `anchor.span.end` and never advances `last_kept_attr` onto deleted lines; verified across bare-lane 4-field insert, simultaneous delete+insert, and shared-brace fixtures in `tests/test_sii_{document,speed_limits}.py`. |
| **T-06-10** | `_extract_input_hygiene()` preserves raw UTF-8/Unicode BOM and CR/CRLF line diagnostics on `SiiDocument.input_diagnostics`; exact parity between `doc.all_diagnostics` and `validate_sii_hygiene()` asserted in `tests/test_sii_hygiene.py`. |
| **T-06-11** | `sii/format.py` verified via AST inspection to import only stdlib `math`; explicit `format_sii_string as format_sii_string` in `package/synthesize.py` passes `basedpyright --strict` with `package/__init__.py`; all 7 AST DAG walls pass in `tests/test_cli_scaffold.py`. |
| **T-06-SC** | Zero changes to `pyproject.toml` or `uv.lock`. |

## Deviations from Plan

None — plan executed exactly as written.

## Known Stubs

None.

## Self-Check: PASSED

- All 18 created/modified source & test files verified present on disk (`src/ets2_realism/sii/format.py`, `tests/test_sii_format.py`, and all 16 modified modules).
- `src/ets2_realism/validate/workshop.py` verified unmodified (`git diff` empty).
- Zero stub patterns (`TODO`/`FIXME`/`coming soon`) found across all 18 files.
- All scoped `ruff check`, `ruff format --check`, `basedpyright`, and `pytest` (`113 + 12 = 125` tests) passed with 0 errors.
