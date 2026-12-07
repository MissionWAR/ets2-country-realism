---
phase: 06-vfs-sii-performance-foundation-shared-formatters
reviewed: 2026-12-01T13:09:40Z
depth: deep
files_reviewed: 34
files_reviewed_list:
  - src/ets2_realism/audit/taint.py
  - src/ets2_realism/fetch/_parsing.py
  - src/ets2_realism/merge/hardcoded_totems.py
  - src/ets2_realism/merge/load_order.py
  - src/ets2_realism/merge/promods_builder.py
  - src/ets2_realism/package/metadata.py
  - src/ets2_realism/package/synthesize.py
  - src/ets2_realism/package/totems.py
  - src/ets2_realism/registry/snapshot.py
  - src/ets2_realism/sii/__init__.py
  - src/ets2_realism/sii/country.py
  - src/ets2_realism/sii/document.py
  - src/ets2_realism/sii/format.py
  - src/ets2_realism/sii/hygiene.py
  - src/ets2_realism/sii/localization.py
  - src/ets2_realism/sii/sign_board.py
  - src/ets2_realism/sii/speed_limits.py
  - src/ets2_realism/validate/workshop.py
  - src/ets2_realism/vfs/__init__.py
  - src/ets2_realism/vfs/dir_archive.py
  - src/ets2_realism/vfs/stack.py
  - src/ets2_realism/vfs/types.py
  - src/ets2_realism/vfs/zip_archive.py
  - tests/test_fetch_global_tier1.py
  - tests/test_publish_release.py
  - tests/test_sii_boards_locales.py
  - tests/test_sii_country.py
  - tests/test_sii_document.py
  - tests/test_sii_format.py
  - tests/test_sii_hygiene.py
  - tests/test_sii_speed_limits.py
  - tests/test_validate_workshop.py
  - tests/test_vfs_archives.py
  - tests/test_vfs_stack.py
findings:
  critical: 0
  high: 0
  medium: 2
  low: 3
  warning: 5
  info: 2
  total: 7
status: resolved
resolved_commit: 6a2fc7c
---

# Phase 06: Code Review Report

**Reviewed:** 2026-12-01T13:09:40Z
**Depth:** deep (ASVS Level 2 security enforcement + cross-file call-chain, VFS cache coherence, SII span-edit integrity, and AST DAG wall audit)
**Files Reviewed:** 34 (all 34 non-`.planning` source and test files added or modified in `master..HEAD`, `2660824..4ca8b3b`, plus cross-file inspection of `src/ets2_realism/vfs/hashfs.py`, `src/ets2_realism/sii/lexer.py`, `src/ets2_realism/baseline/extractor.py`, `src/ets2_realism/merge/compose.py`, `src/ets2_realism/package/__init__.py`, `src/ets2_realism/cli.py`, and `tests/test_cli_scaffold.py`)
**Status:** resolved (MD-01, MD-02, LO-01, LO-02, LO-03, and IN-02 fixed with regression tests in `6a2fc7c`; IN-01 acknowledged as informational)

## Summary

Deep adversarial code and security review of Phase 6 (`06-vfs-sii-performance-foundation-shared-formatters`, branch `gsd/phase-06-vfs-sii-performance-foundation-shared-formatters`, git range `2660824..4ca8b3b`, Plans `06-01`..`06-03`) covering:
- **Plan `06-01` (`PERF-01`):** Shared `64 KiB` chunked stream reader `read_stream_bounded()` (`DEFAULT_STREAM_CHUNK_BYTES = 65536`, `_ReadableBinaryStream` `Protocol`) in Layer 0 `src/ets2_realism/vfs/types.py` (re-exported from `ets2_realism.vfs`), migrated across all 6 bounded read sites (`vfs/zip_archive.py`, `vfs/dir_archive.py`, `audit/taint.py`, `merge/load_order.py`, `registry/snapshot.py`, `fetch/_parsing.py`).
- **Plan `06-02` (`PERF-02`):** `VfsStack` `index_prefixes` filtering (root, `base/`, enabled `dlc_*/`), lazy `_IndexSlot` + `_resolved_cache` materialization (`0` `get_meta()` / `read_bytes()` calls on `list_paths()` and `exists()`, `3nK` cache invalidation on `read_bytes()`), `index_prefixes=("def", "locale")` adoption in `merge/load_order.py` and `merge/promods_builder.py`, and structured `ZipArchive` `"duplicate_entry"` diagnostics mapped to SCS `"00003"` in `validate/workshop.py`.
- **Plan `06-03` (`PERF-03`):** Pure stdlib-only `src/ets2_realism/sii/format.py` (`format_sii_string`, `format_fuel_price`, `format_sii_bool`) with all 6 internal callers migrated and backwards-compatible re-exports preserved, shared `_extract_input_hygiene()` / `_validate_scan_hygiene()` + `SiiDocument.{input_diagnostics,diagnostics,all_diagnostics}` + `str | bytes | SiiDocument` overloads on all 5 SII domain parsers, and batched `SiiDocument.apply_edits()` powering `<= 2` lex-scan in-place lane patching in `sii/speed_limits.py`.

Note on reference docs: `~/.gemini/antigravity/gsd-core/references/necessity-review.md` was unreadable due to sandbox path protection boundaries. Per review rules, `necessity:` is omitted from frontmatter.

**Key positive verifications:**
- **Zero unchunked `read(MAX + 1)` sites remain (`PERF-01`):** Every `.read(` call across `src/ets2_realism/` was audited; all 6 bounded stream read sites delegate to `read_stream_bounded()` with `read_size = min(chunk_size, (max_bytes - total) + 1) <= 65536`, exact `max_bytes == 0` handling (at most 1 byte read), single-open TOCTOU preservation, verbatim `ValueError` wording, and cumulative OOXML `remaining_budget` enforcement.
- **Scope discipline & AST DAG isolation walls strictly intact:** `pyproject.toml`, `uv.lock`, and `src/ets2_realism/baseline/extractor.py` are completely untouched; `src/ets2_realism/validate/workshop.py` has only the single-line `{"path_traversal", "duplicate_entry"}` -> `"00003"` mapping (Phase 9 boundary respected); `sii/format.py` imports only stdlib `math`; `vfs/types.py` remains a stdlib+pydantic Layer 0 leaf; every `stack.*` call in `merge/` targets `def/` or `locale/` exclusively; and `ruff check`, `ruff format --check`, and `basedpyright` (`strict`, Python `3.12`) all pass with `0 errors, 0 warnings, 0 notes`.
- **`ZipArchive` duplicate-entry safety (`D-05`):** Emits `"duplicate_entry"` before overwriting (preserving last-entry-wins payload resolution and winning-entry-only second-loop diagnostics), maps to SCS `"00003"` without spurious `"00007"`, and stays non-fatal across `VfsStack` and `merge/`.

**Summary of defects found (`0` CRITICAL, `0` HIGH, `2` MEDIUM, `3` LOW, `2` INFO):**
No critical or high security/correctness blockers were found. Two **MEDIUM** correctness defects in the newly exposed `SiiDocument` APIs (`apply_edits()` reversing same-offset zero-length inserts; `SiiDocument.diagnostics` dropping `utf8_bom`/`non_lf_line_ending` on direct construction or post-mutation CR/BOM injection) and three **LOW** edge-case defects (`VfsStack(index_prefixes="def")` bare-`str` footgun, `format_fuel_price(-0.0)` returning `"-0.0"`, and `patch_speed_limits()` overlap on truncated EOF-without-brace files) were directly reproduced and should be fixed cleanly before Phase 6 closeout.

## Narrative Findings (AI reviewer)

## Medium Issues

### MD-01: `SiiDocument.apply_edits()` silently reverses the order of multiple zero-length insertions at the same offset [MEDIUM / WARNING]

**File:** `src/ets2_realism/sii/document.py:177-185, 283-298` (`D-06`, `T-06-09`)
**Issue:** `SiiDocument.apply_edits()` is now a public batch-editing API (`"Apply non-overlapping (start, end, replacement) span edits in one re-scan."`) that delegates to `_apply_reverse_edits()`:
```python
edits.sort(key=lambda item: (item[0], item[1]), reverse=True)
prev_start: int | None = None
for start, end, _ in edits:
    if prev_start is not None and end > prev_start:
        raise ValueError(...)
    prev_start = start
updated = self._text
for start, end, replacement in edits:
    updated = updated[:start] + replacement + updated[end:]
```
Because Python's Timsort is stable, two zero-length insertions at the exact same offset — e.g. `[(pos, pos, "\t# first\n"), (pos, pos, "\t# second\n")]` — tie on `(start, end) == (pos, pos)` and remain in input order `[first, second]`. The overlap check accepts them (`end == prev_start` is `pos <= pos`), and then the splicing loop inserts `first` at `pos` and immediately prepends `second` at `pos` **ahead** of `first`.

**Directly reproduced:**
```text
doc.apply_edits([(pos, pos, "\t# first\n"), (pos, pos, "\t# second\n")])
-> emits "\t# second\n\t# first\n" (silently reversed!)
```
While `sii/speed_limits.py` currently avoids triggering this by merging inserts per anchor in `pending_inserts_by_anchor`, any direct or downstream Phase 7–10 caller passing multiple zero-length insertions at the same boundary to `SiiDocument.apply_edits()` will suffer silent ordering corruption.

**Fix:** Break `(start, end)` ties in `_apply_reverse_edits()` by descending original index so later-listed zero-length inserts splice first and earlier-listed inserts land first in the rendered string, while preserving exact boundary delete+insert behavior (`(pos, pos + L, "")` still has a strictly greater key than `(pos, pos, text)` and runs first):
```python
def _apply_reverse_edits(self, edits: list[tuple[int, int, str]]) -> None:
    if not edits:
        return
    ordered = sorted(
        enumerate(edits),
        key=lambda item: (item[1][0], item[1][1], item[0]),
        reverse=True,
    )
    prev_start: int | None = None
    for _, (start, end, _) in ordered:
        if prev_start is not None and end > prev_start:
            raise ValueError(
                f"Overlapping edit span [{start}, {end}) crosses later edit at {prev_start}"
            )
        prev_start = start
    updated = self._text
    for _, (start, end, replacement) in ordered:
        updated = updated[:start] + replacement + updated[end:]
    self._text = updated
    self._refresh()
```
Add a regression test in `tests/test_sii_document.py` verifying `doc.apply_edits([(pos, pos, "\t# first\n"), (pos, pos, "\t# second\n")])` preserves `first` before `second`.

---

### MD-02: `SiiDocument.diagnostics` silently misses `utf8_bom` and `non_lf_line_ending` on direct `SiiDocument(text)` construction or post-mutation CR/BOM injection [MEDIUM / WARNING]

**File:** `src/ets2_realism/sii/document.py:32-42, 81-89`, `src/ets2_realism/sii/hygiene.py:301-348` (`D-07`, `T-06-10`)
**Issue:** Prior to Phase 6, `SiiDocument.diagnostics` called `validate_sii_hygiene(self._text, require_siinunit=self._require_siinunit)`, which checked both buffer-level BOM/`\r` hygiene and structural/path hygiene on `self._text`. In Phase 6, `SiiDocument.diagnostics` was rewired to `_validate_scan_hygiene(self._text, self._scan)`, which assumes `self._text` is already BOM-free and LF-normalized.

As a result, two realistic code paths now silently return `[]` for invalid buffers:
1. Constructing `SiiDocument("SiiNunit\r\n{\r\n}\r\n", require_siinunit=True)` directly via `__init__` yields `doc.diagnostics == []`, `doc.input_diagnostics == ()`, and `doc.all_diagnostics == []` (whereas `validate_sii_hygiene()` returns `[SiiDiagnostic(code="non_lf_line_ending", ...)]`).
2. Mutating a parsed `SiiDocument` via `doc.replace_span(...)` or `doc.apply_edits(...)` with a replacement containing `"\r\n"` or leading `"\ufeff"` yields `doc.diagnostics == []` even though `validate_sii_hygiene(doc.text, require_siinunit=True)` flags `non_lf_line_ending` / `utf8_bom`.

**Directly reproduced:**
```text
SiiDocument("SiiNunit\r\n{\r\n}\r\n", require_siinunit=True).diagnostics -> []
doc.replace_span(0, len(doc.text), "SiiNunit\r\n{\r\n}\r\n"); doc.diagnostics -> []
validate_sii_hygiene(doc.text, require_siinunit=True) -> [SiiDiagnostic(code='non_lf_line_ending', ...)]
```

**Fix:** Perform O(n) C-speed `text.startswith("\ufeff")` and `"\r" in text` buffer guards at the start of `_validate_scan_hygiene(text, scan)` (zero extra `scan_sii_structure()` calls). On already-normalized buffers from `SiiDocument.parse()` and `validate_sii_hygiene()`, both checks are false (no-ops), preserving 100% exact `doc.all_diagnostics == validate_sii_hygiene()` parity while restoring BOM/CRLF detection for direct `SiiDocument(...)` construction and post-mutation edits:
```python
def _validate_scan_hygiene(text: str, scan: SiiScanResult) -> list[SiiDiagnostic]:
    diagnostics: list[SiiDiagnostic] = []
    if text.startswith("\ufeff"):
        diagnostics.append(
            SiiDiagnostic(
                code="utf8_bom",
                message="Unicode BOM U+FEFF is disallowed in normalized SII/SUI",
                line=1,
                column=1,
            )
        )
    if "\r" in text:
        cr_idx = text.find("\r")
        cr_line = text[:cr_idx].count("\n") + 1
        diagnostics.append(
            SiiDiagnostic(
                code="non_lf_line_ending",
                message="CR/CRLF line endings must be normalized to LF ('\\n')",
                line=cr_line,
                column=1,
            )
        )
    ...
```
Add regression tests in `tests/test_sii_document.py` for direct `SiiDocument("SiiNunit\r\n{\r\n}\r\n")` and post-`replace_span` CRLF injection asserting `non_lf_line_ending` is reported with `0` extra `scan_sii_structure()` calls.

---

## Low Issues

### LO-01: `VfsStack(index_prefixes="def")` silently splits a bare `str` into single-character prefixes `("d", "e", "f")` [LOW / WARNING]

**File:** `src/ets2_realism/vfs/stack.py:183, 189-195, 212, 270-278` (`D-03`)
**Issue:** `index_prefixes: Sequence[str] | None = None` accepts a bare `str` cleanly under both runtime Python and `basedpyright --strict` because `str` implements `Sequence[str]`. Passing `VfsStack(index_prefixes="def")` or `VfsStack.from_paths([z], index_prefixes="def")` iterates character-by-character, setting `self._index_prefixes = ("d", "e", "f")`, silently excluding all `def/` entries and matching unrelated `d/`, `e/`, `f/` paths with no error.

**Directly reproduced:**
```text
VfsStack.from_paths([z], index_prefixes="def").list_paths() -> ['d/sneaky.sii']
stack._index_prefixes -> ('d', 'e', 'f')
```
Additionally, in `_ensure_index()` (`lines 275-278`), if `enabled_dlcs` contains both `"balt"` and `"dlc_balt"`, `query_prefixes` appends duplicate `"dlc_balt/{pref}"` entries (harmless functionally, but unnecessary work).

**Fix:** Reject bare `str` explicitly in `VfsStack.__init__()` and deduplicate `query_prefixes`:
```python
if isinstance(index_prefixes, str):
    raise TypeError(
        "index_prefixes must be a sequence of path prefixes (e.g. ('def',)), not a bare str"
    )
```
And deduplicate `query_prefixes = list(dict.fromkeys(query_prefixes))` when non-empty.

---

### LO-02: `format_fuel_price(-0.0)` emits `"-0.0"` instead of `"0.0"` [LOW / WARNING]

**File:** `src/ets2_realism/sii/format.py:24-31` (`D-08`, `T-06-08`)
**Issue:** `format_fuel_price()` guards `if not math.isfinite(value) or value < 0:`. In IEEE 754, `-0.0 < 0` evaluates to `False`, and `f"{-0.0:.6f}"` preserves the sign bit (`"-0.000000"`), causing `format_fuel_price(-0.0)` to return `"-0.0"` (directly reproduced). By contrast, sibling `_format_float()` in `src/ets2_realism/package/synthesize.py:45-50` explicitly normalizes `-0.0` to `"0"`.

**Fix:** Normalize zero explicitly before formatting in `src/ets2_realism/sii/format.py`:
```python
def format_fuel_price(value: float) -> str:
    """Format a non-negative finite EUR/L fuel price with up to 6 decimals and ``.0`` floor."""
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"Invalid fuel_price: {value!r}")
    if value == 0.0:
        return "0.0"
    formatted = f"{value:.6f}".rstrip("0")
    if formatted.endswith("."):
        formatted += "0"
    return formatted
```
Add `(-0.0, "0.0")` to `test_format_fuel_price_valid_values` in `tests/test_sii_format.py`.

---

### LO-03: `patch_speed_limits()` raises `ValueError: Overlapping edit span` on truncated/unclosed EOF units without a trailing newline [LOW / WARNING]

**File:** `src/ets2_realism/sii/document.py:247-251`, `src/ets2_realism/sii/speed_limits.py:174-189` (`D-06`, `T-06-09`)
**Issue:** When an unclosed `country_speed_limit` unit terminates at EOF without a closing `}` or trailing `\n`, deleting its final attribute line while simultaneously inserting a replacement field anchored on the immediately preceding attribute produces overlapping spans:
- `compute_attribute_removal_bounds()` (`document.py:249-250`) deletes the preceding `\n` (`(l_start - 1, l_end)`).
- `compute_insert_after_attribute_edit()` (`document.py:173-174`) inserts immediately after that same `\n` (`(l_start, l_start)`).

**Directly reproduced:**
```text
patch_speed_limits(
    "country_speed_limit : .car {\n\tlane_speed_class[]: local_road\n\tlimit[]: 90",
    {"car": [LaneSpeedRule(lane_speed_class="local_road", limit=None, urban_limit=50)]},
)
-> ValueError: Overlapping edit span [60, 73) crosses later edit at 61
```
This cannot occur on valid SII files (where a closing `}` follows the last attribute), so impact is low, but pre-Phase-6 sequential `remove_attribute_line()` + `insert_lines_after_attribute()` handled this malformed input without crashing.

**Fix:** In `_collect_unit_in_place_edits()`, record pending removals with their `(attr, r_start, r_end)` and if `r_start < attr.line_span.start` coincides with a pending insert positioned at `attr.line_span.start`, clamp the removal start to `attr.line_span.start` (so the `\n` stays owned by the preceding line and the insert sits cleanly at `[l_start, l_start)` adjacent to `[l_start, l_end)`).

---

## Info

### IN-01: Two `# pyright: ignore[reportPrivateUsage]` suppressions introduced in `src/ets2_realism/sii/document.py`

**File:** `src/ets2_realism/sii/document.py:9-10`
**Issue:** Importing `_extract_input_hygiene` and `_validate_scan_hygiene` from `ets2_realism.sii.hygiene` introduces the only two `# pyright: ignore` suppressions anywhere in `src/ets2_realism/` (Phase 5 achieved zero type-checker suppressions across `src/`).
**Fix:** Either define `__all__` in `src/ets2_realism/sii/hygiene.py` or drop the leading underscore on package-internal helpers (`extract_input_hygiene` / `validate_scan_hygiene`) while omitting them from `ets2_realism/sii/__init__.py` (keep `_validate_scan_hygiene = validate_scan_hygiene` alias if referenced in tests).

---

### IN-02: `validate_ooxml_zip_safety()` can fail fast against `remaining_budget` on honest ZIP headers

**File:** `src/ets2_realism/fetch/_parsing.py:161-175`
**Issue:** Line 161 checks `if info.file_size > max_uncompressed_bytes:` rather than `if info.file_size > remaining_budget:`. For an honest multi-member ZIP where member 2's declared `file_size` exceeds the remaining cumulative budget (e.g., 50 MiB + 50 MiB against a 64 MiB cap), the loop opens member 2 and streams `14 MiB + 1` bytes in 64 KiB chunks before `read_stream_bounded()` raises. Security is already fully enforced (including for spoofed `file_size == 0` headers), so this is purely a fast-fail optimization.
**Fix:** Compute `remaining_budget = max_uncompressed_bytes - total_uncompressed` before the header check and fail fast when `info.file_size > remaining_budget` (keeping the exact `OOXML total uncompressed payload exceeds safety cap ({max_uncompressed_bytes} bytes)` message when `info.file_size <= max_uncompressed_bytes` so existing error-wording tests stay identical).

---

_Reviewed: 2026-12-01T13:09:40Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_

## Resolution Log

**Resolved in commit `6a2fc7c` (`2026-12-01`):**
- **MD-01 (RESOLVED):** `_apply_reverse_edits()` in `src/ets2_realism/sii/document.py` now breaks `(start, end)` ties by descending original index (`enumerate(edits)` sorted by `(start, end, idx)` descending), preserving input order for multiple zero-length insertions at the same offset. Regression test: `tests/test_sii_document.py::test_review_md01_apply_edits_preserves_zero_length_insert_order`.
- **MD-02 (RESOLVED):** `_validate_scan_hygiene()` in `src/ets2_realism/sii/hygiene.py` now checks `text.startswith("\ufeff")` and `"\r" in text` with `0` extra `scan_sii_structure()` calls, preserving `all_diagnostics == validate_sii_hygiene()` parity while restoring BOM/CRLF detection on direct `SiiDocument(text)` construction and post-mutation edits. Regression test: `tests/test_sii_document.py::test_review_md02_direct_and_post_mutation_bom_crlf_diagnostics`.
- **LO-01 (RESOLVED):** `VfsStack.__init__()` in `src/ets2_realism/vfs/stack.py` raises `TypeError` when `isinstance(index_prefixes, str)` and deduplicates `query_prefixes` in `_ensure_index()`. Regression test: `tests/test_vfs_stack.py::test_review_lo01_vfs_stack_rejects_bare_str_index_prefixes`.
- **LO-02 (RESOLVED):** `format_fuel_price()` in `src/ets2_realism/sii/format.py` explicitly normalizes `value == 0.0` (including `-0.0`) to `"0.0"`. Regression test: `tests/test_sii_format.py::test_format_fuel_price_normalizes_negative_zero`.
- **LO-03 (RESOLVED):** `_collect_unit_in_place_edits()` in `src/ets2_realism/sii/speed_limits.py` handles EOF-without-trailing-newline removals that eat `anchor.line_span.end` by inserting at `(anchor.line_span.end, anchor.line_span.end, "\n" + ...)`. Regression test: `tests/test_sii_speed_limits.py::test_review_lo03_patch_speed_limits_truncated_eof_delete_and_insert`.
- **IN-02 (RESOLVED):** `validate_ooxml_zip_safety()` in `src/ets2_realism/fetch/_parsing.py` now checks `info.file_size > remaining_budget` before opening honest multi-member ZIP entries while retaining the exact safety-cap error message and streaming spoofed-header enforcement.
- **IN-01 (ACKNOWLEDGED):** Two `# pyright: ignore[reportPrivateUsage]` lines in `src/ets2_realism/sii/document.py` remain intentionally scoped to package-internal `_extract_input_hygiene`/`_validate_scan_hygiene` helpers per `D-07`.
- **Verification after `6a2fc7c`:** `ruff check` (`All checks passed!`), `ruff format --check` (`126 files already formatted`), `basedpyright` (`0 errors, 0 warnings, 0 notes`), and `157 passed in 1.23s` across all 10 Phase 6 regression suites.
