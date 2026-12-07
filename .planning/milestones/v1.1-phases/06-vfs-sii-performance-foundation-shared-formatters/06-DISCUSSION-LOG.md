# Phase 6: VFS/SII Performance Foundation & Shared Formatters - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-27
**Phase:** 06-VFS/SII Performance Foundation & Shared Formatters
**Areas discussed:** Bounded 64 KiB I/O Contract (`PERF-01`); `VfsStack` Prefix Scoping & `ZipArchive` Duplicate Semantics (`PERF-02`); `SiiDocument` Hygiene API & Single-Pass Wiring Timing (`PERF-03`); Consolidated `sii/format.py` Scope (`PERF-03`)

---

## Gray Area Selection

| Option | Description | Selected |
|--------|-------------|----------|
| 1. Bounded 64 KiB I/O helper (`PERF-01`) | Shared home (`vfs/types.py`), `ZipArchive._read_zip_bounded()` reuse, and caller-specific `ValueError` preservation | ✓ |
| 2. `VfsStack` caller adoption & `ZipArchive` `duplicate_entry` (`PERF-02`) | Adopting `index_prefixes=("def", "locale")` in `merge/` now vs opt-in only, and `duplicate_entry` behavior in `compose-local` vs `validate` | ✓ |
| 3. `SiiDocument` hygiene API & single-pass timing (`PERF-03`) | `input_diagnostics`/`all_diagnostics` + 5 domain parser overloads, and wiring single-pass validation in Phase 6 vs Phase 9 | ✓ |
| 4. Consolidated `sii/format.py` scope (`PERF-03`) | 3 duplicated helpers vs all 6 SII literal formatters + caller import migration | ✓ |

**User's choice:** Discuss all 4 areas briefly in 1 round of targeted choices.

---

## Area 1: Bounded 64 KiB I/O Helper (`PERF-01`)

### Question 1: Where should `read_stream_bounded()` live and how broadly should it be reused?

| Option | Description | Selected |
|--------|-------------|----------|
| Centralize in `vfs/types.py` across all 6 sites (Recommended) | Add `read_stream_bounded()` in `vfs/types.py` (re-exported by `vfs/__init__.py`), reuse across all 5 unchunked sites + `ZipArchive._read_zip_bounded()`, preserving caller-specific `ValueError` messages | ✓ |
| Centralize for the 5 unchunked sites only | Leave `ZipArchive._read_zip_bounded()` untouched | |
| Split between `vfs/types.py` and local helpers | Avoid adding `vfs` imports in `registry/snapshot.py` and `fetch/_parsing.py` | |

**User's choice:** Centralize in `vfs/types.py` (re-exported by `vfs/__init__.py`), reuse across all 6 sites (5 unchunked + `ZipArchive._read_zip_bounded()`), and preserve caller-specific `ValueError` messages.

---

## Area 2: `VfsStack` Prefix Scoping & `ZipArchive` Duplicate Semantics (`PERF-02`)

### Question 2: Should `merge/` adopt `index_prefixes` now, and how should `duplicate_entry` behave in `compose-local`?

| Option | Description | Selected |
|--------|-------------|----------|
| Wire `index_prefixes=("def", "locale")` in `merge/` now; keep `duplicate_entry` fatal (`"00003"`) in `validate/` and non-fatal in `merge/` (Recommended) | Adopt in `merge/load_order.py` & `merge/promods_builder.py`, keep `baseline/extractor.py` unscoped for total `def_entry_count`, and keep `duplicate_entry` diagnostic-only in `merge/` | ✓ |
| Keep `index_prefixes` opt-in on `VfsStack` only in Phase 6 | Defer `merge/` caller adoption; keep `duplicate_entry` fatal in `validate/` and non-fatal in `merge/` | |
| Wire `index_prefixes` in `merge/` AND surface `duplicate_entry` in `ComposeReport.warnings` | Also emit non-fatal warnings in `compose-local` reports when community mods contain duplicate ZIP entries | |

**User's choice:** Wire `index_prefixes=("def", "locale")` into `merge/load_order.py` & `merge/promods_builder.py` now (keeping `baseline/extractor.py` unscoped); keep `duplicate_entry` fatal (`"00003"`) in `validate/` and non-fatal in `merge/`.

---

## Area 3: `SiiDocument` Hygiene API & Single-Pass Wiring Timing (`PERF-03`)

### Question 3: What should ship in Phase 6 vs Phase 9?

| Option | Description | Selected |
|--------|-------------|----------|
| Full `SiiDocument` hygiene API + 5 parser overloads in Phase 6; defer `validate/workshop.py` single-pass wiring to Phase 9 (Recommended) | Ship `input_diagnostics`, `all_diagnostics`, `_validate_scan_hygiene()`, and `str \| bytes \| SiiDocument` overloads on all 5 SII parsers in Phase 6; keep `validate/workshop.py` minimal (`"00003"` only) until Phase 9's `_contents.py` split | ✓ |
| Ship full API + 5 overloads AND wire single-pass into `validate/workshop.py` immediately in Phase 6 | Capture the 3x validator CPU speedup immediately before Phase 9's split | |
| Ship only `input_diagnostics` + `_validate_scan_hygiene()` in Phase 6 | Defer `all_diagnostics` and `str \| bytes \| SiiDocument` parser overloads until Phase 9 | |

**User's choice:** Add `input_diagnostics`, `all_diagnostics`, `_validate_scan_hygiene()`, and `str | bytes | SiiDocument` parser overloads across all 5 SII parsers in Phase 6; defer wiring `validate/workshop.py` single-pass to Phase 9's `_contents.py` split.

---

## Area 4: Consolidated `sii/format.py` Scope (`PERF-03`)

### Question 4: Which helpers belong in `sii/format.py` and how far should import cleanup go?

| Option | Description | Selected |
|--------|-------------|----------|
| Consolidate the 3 shared helpers + migrate all internal callers + preserve re-exports (Recommended) | Put `format_sii_string`, `format_fuel_price`, `format_sii_bool` in `sii/format.py`, migrate all internal callers (`country.py`, `speed_limits.py`, `package/{synthesize,metadata,totems}.py`, `merge/hardcoded_totems.py`), and keep `package.synthesize` / `package.__init__` re-exports | ✓ |
| Consolidate all 6 pure SII literal formatters into `sii/format.py` | Also move `_format_float`, `_format_tuple3`, `_format_tuple4` from `package/synthesize.py` | |
| Consolidate the 3 shared helpers and update only `sii/country.py` + `package/synthesize.py` | Leave `metadata.py`/`totems.py`/`hardcoded_totems.py` importing via `package.synthesize` | |

**User's choice:** Consolidate the 3 shared helpers (`format_sii_string`, `format_fuel_price`, `format_sii_bool`) in `sii/format.py`, migrate all internal callers, and preserve `package.synthesize`/`package.__init__` re-exports.
