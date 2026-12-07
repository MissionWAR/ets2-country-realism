# Phase 6: VFS/SII Performance Foundation & Shared Formatters - Pattern Map

**Mapped:** 2026-11-28
**Phase Scope:** `PERF-01`, `PERF-02`, `PERF-03` (Locked decisions `D-01`..`D-08` in `06-CONTEXT.md`)
**Files analyzed:** 27 planned new/modified files (1 net-new source module `src/ets2_realism/sii/format.py`, 17 modified source modules across `vfs/`, `sii/`, `audit/`, `merge/`, `registry/`, `fetch/`, `package/`, `validate/`, 1 net-new test module `tests/test_sii_format.py`, and 8 modified test modules)
**Analogs found:** 27 / 27 (all target modules have exact or role-match git-tracked analogs in the live v1.0 codebase)

---

## 1. Recommended Plan & Wave Structure (Zero File Conflicts)

Phase 6 cleanly decomposes into **3 focused plans across 2 execution waves** with **zero concurrent file edits**:

```text
Wave 1 (Parallel — 100% disjoint file sets):
├── Plan 06-01 (PERF-01): Shared 64 KiB read_stream_bounded() across all 6 bounded read sites
└── Plan 06-03 (PERF-03): sii/format.py, SiiDocument input_diagnostics / _validate_scan_hygiene /
                          5 parser overloads, and batched SiiDocument.apply_edits() in speed_limits.py

Wave 2 (Sequential — depends on 06-01 due to 4 shared VFS/merge/test files):
└── Plan 06-02 (PERF-02): VfsStack index_prefixes + lazy get_meta(), merge/ adoption,
                          and ZipArchive duplicate_entry -> SCS "00003"
```

### Shared-File Dependency Matrix (Why `06-02` Follows `06-01` and `06-03` Runs in Parallel)

| Shared File | Touched by `06-01` (`PERF-01`) | Touched by `06-02` (`PERF-02`) | Touched by `06-03` (`PERF-03`) |
|---|---|---|---|
| `src/ets2_realism/vfs/types.py` | Add `DEFAULT_STREAM_CHUNK_BYTES`, `read_stream_bounded()` | Add `"duplicate_entry"` to `DiagnosticKind` | — |
| `src/ets2_realism/vfs/zip_archive.py` | Delegate `_read_zip_bounded()` to `read_stream_bounded()` | Emit `"duplicate_entry"` in `_load_central_directory()` | — |
| `src/ets2_realism/merge/load_order.py` | Replace `fh.read(max_bytes + 1)` at line 182 | Wire `VfsStack(index_prefixes=("def", "locale"))` at line 1027 | — |
| `tests/test_vfs_archives.py` | Add `read_stream_bounded()` + `DirectoryArchive` chunked-read tests | Lockstep update lines `826-827` + `duplicate_entry` tests | — |
| All `sii/`, `package/`, `merge/hardcoded_totems.py` files | — | — | Exclusive to `06-03` |

> **Phase 9 Boundary (`06-CONTEXT.md` D-07):** `src/ets2_realism/validate/workshop.py` is touched **only** in `06-02` (single-line `"duplicate_entry"` -> `"00003"` mapping at line `525`). Wiring single-pass `SiiDocument.parse()` into package content validation stays deferred to Phase 9 (`ARCH-01`, `_contents.py` split).

---

## 2. Verified AST DAG & Import Wall Check

Verified directly against `tests/test_cli_scaffold.py:276-336` (`test_phase5_ast_dag_isolation_walls`) and `tests/test_validate_workshop.py:88-130` (`test_validate_package_has_zero_imports_from_ets2r_package`):

### Current Live Forbidden Subpackages per Wall

| Subpackage | Forbidden Third-Party Roots | Forbidden `ets2_realism.*` Subpackages | Is `ets2_realism.vfs` Allowed? | Is `ets2_realism.sii` Allowed? |
|---|---|---|---|---|
| `vfs/` | *(none in wall)* | `audit` | Yes (self) | N/A (not imported) |
| `sii/` | *(none in wall)* | `audit` | N/A (not imported) | Yes (self) |
| `audit/` | `openpyxl` | `package`, `merge`, `publish`, `validate` | **YES** (already imports `vfs.types` at `audit/taint.py:13`) | **YES** |
| `merge/` | `httpx`, `openpyxl` | `fetch`, `publish`, `audit` | **YES** (already imports `vfs.types` at `merge/load_order.py:40`) | **YES** (already imports `sii.*` at `merge/hardcoded_totems.py:19-21`) |
| `registry/` | `httpx`, `openpyxl` | `fetch`, `package`, `validate`, `merge`, `publish`, `audit` | **YES** (Layer 0 leaf `vfs.types` is NOT forbidden) | **YES** |
| `fetch/` | *(none in wall)* | `audit` | **YES** (Layer 0 leaf `vfs.types` is NOT forbidden; `vfs.types` has zero HTTP/openpyxl deps) | **YES** |
| `package/` | `httpx`, `openpyxl` | `fetch`, `merge`, `validate`, `publish`, `audit` | **YES** | **YES** (already imports `sii.hygiene` / `sii.speed_limits`) |
| `validate/` | `httpx`, `openpyxl` | `package`, `merge`, `normalize`, `fetch`, `publish`, `audit` | **YES** (already imports `vfs.*`) | **YES** (already imports `sii.*`) |

### New Import Edges Introduced in Phase 6 (All 100% AST-DAG Clean, Zero Cycles)

| Source Module | New Import Edge | Target Layer | Cycle / Wall Status |
|---|---|---|---|
| `src/ets2_realism/registry/snapshot.py` | `from ets2_realism.vfs.types import read_stream_bounded` | Layer 0 (`vfs.types`) | **CLEAN** — `vfs.types` imports only stdlib + `pydantic` |
| `src/ets2_realism/fetch/_parsing.py` | `from ets2_realism.vfs.types import read_stream_bounded` | Layer 0 (`vfs.types`) | **CLEAN** — `vfs.types` imports zero `fetch/`/`audit/` |
| `src/ets2_realism/audit/taint.py` | `read_stream_bounded` added to existing `from ets2_realism.vfs.types import ...` | Layer 0 (`vfs.types`) | **CLEAN** — already imports `vfs.types` |
| `src/ets2_realism/merge/load_order.py` | `read_stream_bounded` added to existing `from ets2_realism.vfs.types import ...` | Layer 0 (`vfs.types`) | **CLEAN** — already imports `vfs.types` |
| `src/ets2_realism/vfs/dir_archive.py` | `read_stream_bounded` added to existing `from ets2_realism.vfs.types import ...` | Layer 0 (`vfs.types`) | **CLEAN** — intra-package leaf |
| `src/ets2_realism/vfs/zip_archive.py` | `read_stream_bounded` added to existing `from ets2_realism.vfs.types import ...` | Layer 0 (`vfs.types`) | **CLEAN** — intra-package leaf |
| `src/ets2_realism/sii/format.py` | Stdlib `math` only | Layer 0 (`sii.format`) | **CLEAN** — zero internal/third-party imports |
| `src/ets2_realism/sii/{country,speed_limits,__init__}.py` | `from ets2_realism.sii.format import ...` | Layer 0 (`sii.format`) | **CLEAN** — intra-package leaf |
| `src/ets2_realism/package/{synthesize,metadata,totems}.py` | `from ets2_realism.sii.format import ...` | Layer 0 (`sii.format`) | **CLEAN** — `package/` already imports `sii/` |
| `src/ets2_realism/merge/hardcoded_totems.py` | `from ets2_realism.sii.format import format_sii_string` | Layer 0 (`sii.format`) | **CLEAN** — `merge/` already imports `sii/` (and drops dependency on `package.synthesize` here) |

> **Package layout gate (`tests/test_cli_scaffold.py:64-90`):** Checks only top-level entries under `src/ets2_realism/`. Adding `src/ets2_realism/sii/format.py` inside existing `sii/` requires zero changes to `test_active_phase_only_package_layout()`.

---

## 3. File Classification

All source and test analogs verified git-tracked via `git ls-files`.

| Plan | New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|---|
| `06-01` | `src/ets2_realism/vfs/types.py` | utility / model | streaming file-I/O | `src/ets2_realism/vfs/zip_archive.py:32-49` | exact |
| `06-01` | `src/ets2_realism/vfs/__init__.py` | barrel facade | re-export | `src/ets2_realism/vfs/__init__.py` (self) | exact |
| `06-01` | `src/ets2_realism/vfs/zip_archive.py` | archive service | streaming file-I/O | `src/ets2_realism/vfs/zip_archive.py` (self) | exact |
| `06-01` | `src/ets2_realism/vfs/dir_archive.py` | archive service | streaming file-I/O | `src/ets2_realism/vfs/zip_archive.py:32-49` | exact |
| `06-01` | `src/ets2_realism/audit/taint.py` | scanner service | file-I/O | `src/ets2_realism/audit/taint.py:37-48` | exact |
| `06-01` | `src/ets2_realism/merge/load_order.py` | loader service | file-I/O | `src/ets2_realism/merge/load_order.py:172-185` | exact |
| `06-01` | `src/ets2_realism/registry/snapshot.py` | snapshot service | file-I/O | `src/ets2_realism/registry/snapshot.py:222-235` | exact |
| `06-01` | `src/ets2_realism/fetch/_parsing.py` | parser utility | streaming file-I/O | `src/ets2_realism/fetch/_parsing.py:139-180` | exact |
| `06-02` | `src/ets2_realism/vfs/types.py` | types / literal | diagnostic schema | `src/ets2_realism/vfs/types.py:11-20` | exact |
| `06-02` | `src/ets2_realism/vfs/zip_archive.py` | archive service | central-dir index | `src/ets2_realism/vfs/zip_archive.py:98-140` | exact |
| `06-02` | `src/ets2_realism/vfs/stack.py` | overlay engine | lazy index/lookup | `src/ets2_realism/vfs/stack.py:133-350` | exact |
| `06-02` | `src/ets2_realism/merge/load_order.py` | stack builder | VFS mount | `src/ets2_realism/merge/load_order.py:1024-1033` | exact |
| `06-02` | `src/ets2_realism/merge/promods_builder.py` | build orchestrator | VFS mount | `src/ets2_realism/merge/promods_builder.py:226-250` | exact |
| `06-02` | `src/ets2_realism/validate/workshop.py` | validator | diagnostic mapping | `src/ets2_realism/validate/workshop.py:514-533` | exact |
| `06-03` | `src/ets2_realism/sii/format.py` **(NEW)** | utility | pure transform | `src/ets2_realism/sii/country.py:102-117` & `src/ets2_realism/package/synthesize.py:20-57` | exact |
| `06-03` | `src/ets2_realism/sii/__init__.py` | barrel facade | re-export | `src/ets2_realism/sii/__init__.py` (self) | exact |
| `06-03` | `src/ets2_realism/sii/hygiene.py` | validator utility | transform | `src/ets2_realism/sii/hygiene.py:235-337` | exact |
| `06-03` | `src/ets2_realism/sii/document.py` | document model | span transform | `src/ets2_realism/sii/document.py:29-258` | exact |
| `06-03` | `src/ets2_realism/sii/speed_limits.py` | domain adapter | batched span transform | `src/ets2_realism/sii/document.py:298-371` | exact |
| `06-03` | `src/ets2_realism/sii/country.py` | domain adapter | parse/patch transform | `src/ets2_realism/sii/country.py:102-292` | exact |
| `06-03` | `src/ets2_realism/sii/sign_board.py` | domain parser | parse transform | `src/ets2_realism/sii/sign_board.py:149-204` | exact |
| `06-03` | `src/ets2_realism/sii/localization.py` | domain parser | parse transform | `src/ets2_realism/sii/localization.py:45-57` | exact |
| `06-03` | `src/ets2_realism/package/synthesize.py` | synthesizer | transform + re-export | `src/ets2_realism/package/synthesize.py:20-57` | exact |
| `06-03` | `src/ets2_realism/package/metadata.py` | renderer | transform | `src/ets2_realism/package/metadata.py:1-10` | exact |
| `06-03` | `src/ets2_realism/package/totems.py` | compiler | transform | `src/ets2_realism/package/totems.py:20-25` | exact |
| `06-03` | `src/ets2_realism/merge/hardcoded_totems.py` | rewriter | transform | `src/ets2_realism/merge/hardcoded_totems.py:15-24` | exact |
| `06-03` | `tests/test_sii_format.py` **(NEW)** | unit test | pure unit | `tests/test_sii_hygiene.py` | role-match |

> **Explicitly Unmodified File Verified:** `src/ets2_realism/baseline/extractor.py:231` (`def_stack = VfsStack([VfsLayer(name="def", priority=0, archive=def_arc)])`) stays unscoped (`index_prefixes=None`) so `def_entry_count = len(def_paths)` (`extractor.py:233`) continues recording the exact total `def.scs` entry count while automatically gaining lazy `get_meta()` (`D-04`).

---

## 4. Pattern Assignments (File-by-File)

### Plan `06-01`: 64 KiB Chunked Bounded I/O (`PERF-01`)

#### `src/ets2_realism/vfs/types.py` (add `DEFAULT_STREAM_CHUNK_BYTES` & `read_stream_bounded()`)
**Analog:** `src/ets2_realism/vfs/zip_archive.py:25,32-49`

**Reference implementation to generalize (`zip_archive.py:32-49`):**
```python
_ZIP_READ_CHUNK_BYTES = 65536


def _read_zip_bounded(zf: zipfile.ZipFile, info: zipfile.ZipInfo) -> bytes:
    ...
    chunks: list[bytes] = []
    total = 0
    with zf.open(info, "r") as member:
        while chunk := member.read(_ZIP_READ_CHUNK_BYTES):
            total += len(chunk)
            if total > MAX_ZIP_ENTRY_BYTES:
                raise ValueError(
                    f"ZIP entry {info.filename!r} exceeded decompression cap "
                    f"({MAX_ZIP_ENTRY_BYTES} bytes)"
                )
            chunks.append(chunk)
    return b"".join(chunks)
```

**Target pattern in `src/ets2_realism/vfs/types.py`:**
- Add `Final` to `typing` import (line `7`).
- Define a minimal structural protocol `_ReadableBinaryStream(Protocol)` with `def read(self, size: int = ..., /) -> bytes: ...` (or `IO[bytes]` — see Trap #1 below for why `BinaryIO` alone rejects `zipfile.ZipExtFile` under `basedpyright --strict`!).
- Define `DEFAULT_STREAM_CHUNK_BYTES: Final[int] = 65536`.
- Define:
  ```python
  def read_stream_bounded(
      stream: _ReadableBinaryStream,
      max_bytes: int,
      *,
      chunk_size: int = DEFAULT_STREAM_CHUNK_BYTES,
      error_message: str | None = None,
  ) -> bytes:
      """Read a binary stream in bounded chunks, raising ``ValueError`` if ``max_bytes`` is exceeded."""
      if max_bytes < 0:
          raise ValueError(f"max_bytes must be non-negative, got {max_bytes}")
      if chunk_size <= 0:
          raise ValueError(f"chunk_size must be positive, got {chunk_size}")
      chunks: list[bytes] = []
      total = 0
      while True:
          read_size = min(chunk_size, (max_bytes - total) + 1)
          chunk = stream.read(read_size)
          if not chunk:
              break
          total += len(chunk)
          if total > max_bytes:
              raise ValueError(
                  error_message
                  if error_message is not None
                  else f"Stream exceeded maximum allowed size ({max_bytes} bytes)"
              )
          chunks.append(chunk)
      return b"".join(chunks)
  ```
- **Why `read_size = min(chunk_size, (max_bytes - total) + 1)` matters:**
  1. Never requests more than `64 KiB` on any single `read()` call (eliminating the Windows `VirtualAlloc` 64/128 MiB bomb).
  2. When `max_bytes == 0` (possible in `fetch/_parsing.py` when `remaining_budget == 0`), `read_size = 1` cleanly passes empty members (`b""`) and immediately rejects any 1+ byte member without infinite looping.
  3. When tests monkeypatch small caps (e.g., `64` or `128` bytes), reads at most `cap + 1` bytes rather than 64 KiB.

---

#### `src/ets2_realism/vfs/__init__.py` (re-export `read_stream_bounded`)
**Current lines `21-30` and `33-56`:**
- Import `DEFAULT_STREAM_CHUNK_BYTES` (optional) and `read_stream_bounded` from `ets2_realism.vfs.types`.
- Add `"read_stream_bounded"` to `__all__` in strict `RUF022` alphabetical order (after `"open_archive"`, line `55`).

---

#### Exact Verbatim Error-Message Preservation Across All 6 Call Sites (`D-02`)

Every caller MUST preserve its exact pre-check AND stream-overflow `ValueError` message so all existing security regression tests pass untouched:

| # | File & Current Lines | Cap Constant | Pre-Check Error (Keep Verbatim) | `read_stream_bounded(..., error_message=...)` Exact Wording | Existing Test Assertion |
|---|---|---|---|---|---|
| 1 | `src/ets2_realism/vfs/zip_archive.py:32-49` | `MAX_ZIP_ENTRY_BYTES = 128 * 1024 * 1024` | `f"ZIP entry {info.filename!r} exceeds size cap ({info.file_size} > {MAX_ZIP_ENTRY_BYTES} bytes)"` | `f"ZIP entry {info.filename!r} exceeded decompression cap ({MAX_ZIP_ENTRY_BYTES} bytes)"` | `test_vfs_archives.py` |
| 2 | `src/ets2_realism/vfs/dir_archive.py:193-205` | `MAX_DIR_ENTRY_BYTES = 128 * 1024 * 1024` | `f"Entry {norm!r} exceeds maximum directory entry size ({size} > {MAX_DIR_ENTRY_BYTES} bytes)"` | `f"Entry {norm!r} exceeded maximum directory entry size ({MAX_DIR_ENTRY_BYTES} bytes)"` | `test_vfs_archives.py:1018` `match="exceeds maximum directory entry size"` |
| 3 | `src/ets2_realism/audit/taint.py:37-48` | `MAX_TAINT_TEXT_BYTES = 64 * 1024 * 1024` | `f"File {path} size ({size} bytes) exceeds taint scanner limit ({limit} bytes)"` | `f"File {path} exceeded taint scanner limit ({limit} bytes) while reading"` | `test_license_taint_gate.py:245` `match="taint scanner limit"` |
| 4 | `src/ets2_realism/merge/load_order.py:172-185` | `MAX_TEXT_INPUT_BYTES = 64 * 1024 * 1024` | `f"Input file {path} exceeds maximum allowed size ({size} > {max_bytes} bytes)"` | `f"Input file {path} exceeded maximum allowed size ({max_bytes} bytes)"` | `test_merge_load_order.py:446` (`MAX_TEXT_INPUT_BYTES == 64 MiB`) |
| 5 | `src/ets2_realism/registry/snapshot.py:222-235` | `MAX_SNAPSHOT_BYTES = 64 * 1024 * 1024`, `MAX_CHECKSUMS_BYTES = 1 * 1024 * 1024` | `f"{label} {path} exceeds maximum allowed size ({size} > {max_bytes} bytes)"` | `f"{label} {path} exceeded maximum allowed size ({max_bytes} bytes)"` | `test_registry_snapshot.py:674-689` (`match="exceeds maximum allowed size"` + single-open `opened_paths.count == 1`) |
| 6 | `src/ets2_realism/fetch/_parsing.py:153-172` | `DEFAULT_OOXML_MAX_UNCOMPRESSED_BYTES = 67_108_864` (`remaining_budget`) | `f"OOXML entry {info.filename!r} declared size exceeds uncompressed cap"` | `f"OOXML total uncompressed payload exceeds safety cap ({max_uncompressed_bytes} bytes)"` | `test_fetch_global_tier1.py:131` `match=r"uncompressed|exceeds"` |

**Exact call-site replacement pattern (example — `dir_archive.py:199-205`):**
```python
        with resolved.open("rb") as fh:
            data = read_stream_bounded(
                fh,
                MAX_DIR_ENTRY_BYTES,
                error_message=(
                    f"Entry {norm!r} exceeded maximum directory entry size "
                    f"({MAX_DIR_ENTRY_BYTES} bytes)"
                ),
            )
```

**Exact call-site replacement pattern (`fetch/_parsing.py:163-172`):**
```python
                remaining_budget = max_uncompressed_bytes - total_uncompressed
                with zf.open(info, "r") as member:
                    # Stream-read with hard cap (do not trust ZipInfo.file_size header alone)
                    data = read_stream_bounded(
                        member,
                        remaining_budget,
                        error_message=(
                            "OOXML total uncompressed payload exceeds safety cap "
                            f"({max_uncompressed_bytes} bytes)"
                        ),
                    )
                total_uncompressed += len(data)
```
*(Note: `read_stream_bounded` raises immediately when `len(chunk_sum) > remaining_budget`, so `total_uncompressed + len(data) <= max_uncompressed_bytes` always holds on return — even if a spoofed `ZipInfo.file_size` is `0` while actual decompressed data is gigabytes!)*

---

### Plan `06-02`: `VfsStack` Prefix/Lazy Indexing & `ZipArchive` `duplicate_entry` (`PERF-02`)

#### `src/ets2_realism/vfs/types.py` (add `"duplicate_entry"` to `DiagnosticKind`)
**Current lines `11-20`:**
```python
DiagnosticKind = Literal[
    "three_nk_obfuscated",
    "aem_protected",
    "unknown_magic",
    "encrypted_zip",
    "unsupported_compression",
    "unsupported_metadata",
    "corrupt_archive",
    "path_traversal",
    "duplicate_entry",
]
```

---

#### `src/ets2_realism/vfs/zip_archive.py` (emit `"duplicate_entry"` in `_load_central_directory()`)
**Current lines `122-141`:**
```python
            if not norm:
                continue

            if norm in self._entries:
                prev_info = self._entries[norm]
                self._diag.add(
                    "duplicate_entry",
                    norm,
                    f"Duplicate normalized ZIP entry {norm!r} "
                    f"(previous {prev_info.filename!r} overwritten by {info.filename!r})",
                )
            self._entries[norm] = info
```
- Preserves last-entry-wins payload resolution (`self._entries[norm] = info`).
- Second loop (`lines 127-140`) continues iterating ONLY winning `self._entries.items()`, so overwritten encrypted/bad-compression entries still leave zero stale `encrypted_zip`/`unsupported_compression` diagnostics.

---

#### `src/ets2_realism/validate/workshop.py` (map `"duplicate_entry"` -> `"00003"`)
**Current lines `514-533` (`_map_archive_diagnostics`):**
```python
def _map_archive_diagnostics(
    archive: VfsArchive,
    *,
    prefix: str,
    collector: ValidationCollector,
) -> None:
    rel_prefix = f"{prefix}/" if prefix else ""
    for diag in archive.diagnostics:
        entry_loc = (
            f"{rel_prefix}{diag.entry_path}" if diag.entry_path else (prefix or str(archive.path))
        )
        if diag.kind in {"path_traversal", "duplicate_entry"}:
            collector.error("00003", entry_loc, diag.detail)
        elif diag.kind == "three_nk_obfuscated":
            collector.error("00004", entry_loc, diag.detail)
        elif diag.kind == "corrupt_archive":
            collector.error("00008", entry_loc, diag.detail)
        else:
            collector.error("00007", entry_loc, diag.detail)
```
- **Why critical:** `_inspect_raw_zip()` (`workshop.py:490-498`) already emits `"00003"` on duplicate ZIP entries, and then `_map_archive_diagnostics()` runs on `ZipArchive.diagnostics`. Without this update, `"duplicate_entry"` would fall into `else:` and emit a **spurious `"00007"`** alongside `"00003"`.

---

#### `src/ets2_realism/vfs/stack.py` (`index_prefixes` + lazy `_IndexSlot` / `_resolved_cache`)
**Analog:** Existing `@dataclass(frozen=True, slots=True)` structs `VfsLayer` (lines `133-140`) and `EffectiveVfsEntry` (lines `142-159`), plus `matches_prefixes` in `src/ets2_realism/vfs/types.py:86-90`.

**Imports to update (`stack.py:12-23`):** add `matches_prefixes` from `ets2_realism.vfs.types`.

**New internal dataclass:**
```python
@dataclass(frozen=True, slots=True)
class _IndexSlot:
    canonical_path: str
    raw_path: str
    layer_name: str
    priority: int
    mount_scope: str
    archive: VfsArchive
```

**Updated signatures (`stack.py:164-202`):**
```python
    def __init__(
        self,
        layers: Sequence[VfsLayer] = (),
        *,
        seeded_prefixes: Sequence[str] = DEFAULT_SEEDED_PREFIXES,
        enabled_dlcs: Iterable[str] | None = None,
        index_prefixes: Sequence[str] | None = None,
    ) -> None:
        del seeded_prefixes  # Retained for call-site compatibility; layers own their seeds.
        self._enabled_dlcs: set[str] | None = (
            set(enabled_dlcs) if enabled_dlcs is not None else None
        )
        if index_prefixes is None:
            self._index_prefixes: tuple[str, ...] | None = None
        else:
            norm_prefixes = [normalize_vfs_path(p, allow_empty=True) for p in index_prefixes]
            self._index_prefixes = (
                None if "" in norm_prefixes else tuple(dict.fromkeys(norm_prefixes))
            )
        self._layers: list[tuple[int, VfsLayer]] = []
        self._seq_counter = 0
        self._slots: dict[str, _IndexSlot] = {}
        self._resolved_cache: dict[str, EffectiveVfsEntry] = {}
        self._dirty = True
        ...

    @classmethod
    def from_paths(
        cls,
        paths: Sequence[Path | tuple[str, Path]],
        *,
        seeded_prefixes: Sequence[str] = DEFAULT_SEEDED_PREFIXES,
        enabled_dlcs: Iterable[str] | None = None,
        index_prefixes: Sequence[str] | None = None,
    ) -> VfsStack:
        stack = cls(enabled_dlcs=enabled_dlcs, index_prefixes=index_prefixes)
        ...
```
- **Contract invariant (`tests/test_vfs_stack.py:278,310`):** MUST NOT assign `self._seeded_prefixes`! Keep `del seeded_prefixes`.

**Scoped `_ensure_index()` (`stack.py:240-273`):**
- When `self._index_prefixes is None`: call `layer.archive.list_paths()`.
- When `self._index_prefixes == ()`: skip enumeration (`raw_paths = []`).
- Otherwise build `query_prefixes` once per `_ensure_index()`:
  ```python
  query_prefixes: list[str] = []
  for pref in self._index_prefixes:
      query_prefixes.append(pref)
      query_prefixes.append(f"base/{pref}")
      if self._enabled_dlcs:
          for dlc in sorted(self._enabled_dlcs):
              dlc_root = dlc if dlc.startswith("dlc_") else f"dlc_{dlc}"
              query_prefixes.append(f"{dlc_root}/{pref}")
  ```
  Call `layer.archive.list_paths(query_prefixes)` and also verify `if self._index_prefixes is not None and not matches_prefixes(canonical_path, self._index_prefixes): continue` after `classify_mount_path()` (guards against non-filtering custom mock `VfsArchive`s).
- Store `_IndexSlot` in `new_slots[canonical_path]` — **ZERO `layer.archive.get_meta()` calls**!
- Assign `self._slots = new_slots`, `self._resolved_cache.clear()`, `self._dirty = False`.

**Lazy `_lookup_slot()` / `resolve()` / `exists()` / `list_paths()` / `read_bytes()` (`stack.py:275-340`):**
```python
    def _lookup_slot(self, norm: str) -> _IndexSlot | None:
        slot = self._slots.get(norm)
        if slot is None and norm.startswith("base/"):
            stripped = norm[len("base/") :]
            if stripped:
                slot = self._slots.get(stripped)
        return slot

    def resolve(self, path: str) -> EffectiveVfsEntry | None:
        norm = normalize_vfs_path(path)
        self._ensure_index()
        slot = self._lookup_slot(norm)
        if slot is None:
            return None
        cached = self._resolved_cache.get(slot.canonical_path)
        if cached is not None:
            return cached
        meta = slot.archive.get_meta(slot.raw_path) or VfsEntryMeta(path=slot.raw_path)
        is_stub = False
        if (
            slot.canonical_path.lower().endswith((".sii", ".sui"))
            and not meta.encrypted
            and meta.compression != "unknown"
            and 0 <= meta.size <= MAX_STUB_INSPECT_BYTES
        ):
            try:
                payload = slot.archive.read_bytes(slot.raw_path)
                is_stub = is_empty_sii_stub(payload)
            except (ProtectedPayloadError, UnsupportedCompressionError, OSError, ValueError):
                is_stub = False
            meta = slot.archive.get_meta(slot.raw_path) or meta
        entry = EffectiveVfsEntry(
            canonical_path=slot.canonical_path,
            raw_path=slot.raw_path,
            layer_name=slot.layer_name,
            priority=slot.priority,
            mount_scope=slot.mount_scope,
            archive=slot.archive,
            meta=meta,
            is_empty_stub=is_stub,
        )
        self._resolved_cache[slot.canonical_path] = entry
        return entry

    def exists(self, path: str) -> bool:
        norm = normalize_vfs_path(path)
        self._ensure_index()
        return self._lookup_slot(norm) is not None

    def list_paths(self, prefix: str = "") -> list[str]:
        self._ensure_index()
        return filter_paths_by_prefixes(self._slots, [prefix])
```
- **3nK cache-coherence in `read_bytes()` (`stack.py:334-339`):** If `read_bytes(path)` reads a payload with `detect_3nk(data)` where `not entry.meta.three_nk` (e.g., an oversized `.sii` > `MAX_STUB_INSPECT_BYTES` or non-`.sii` file), invalidate `self._resolved_cache.pop(entry.canonical_path, None)` so any subsequent `resolve(path)` refreshes `meta.three_nk == True` without doing extra `get_meta()` calls on normal cached hits.

---

#### `src/ets2_realism/merge/load_order.py:1027` & `src/ets2_realism/merge/promods_builder.py:227` (`D-04`)
- Verified via grep across all `src/ets2_realism/merge/*.py`: every `VfsStack` query in `merge/` targets strictly `def/` (`def/country*`, `def/sign/board/*`) or `locale/` (`locale/*/local_module.*`), while `manifest.sii` is inspected on raw `archive` before mounting (`load_order.py:737-739`).
- `src/ets2_realism/merge/load_order.py:1027`: `stack = VfsStack(index_prefixes=("def", "locale"))`
- `src/ets2_realism/merge/promods_builder.py:227`: `stack = VfsStack(index_prefixes=("def", "locale"))`

---

### Plan `06-03`: Consolidated `sii/format.py`, Single-Pass Hygiene & Parser Overloads, Batched `speed_limits.py` (`PERF-03`)

#### `src/ets2_realism/sii/format.py` **(NEW — `D-08`)**
**Analogs:** `src/ets2_realism/sii/country.py:102-117` and `src/ets2_realism/package/synthesize.py:20-57`

```python
"""Shared clean-room SII/SUI scalar literal formatters."""

from __future__ import annotations

import math

__all__ = [
    "format_fuel_price",
    "format_sii_bool",
    "format_sii_string",
]


def format_sii_string(value: str) -> str:
    """Format a safe SII string literal, rejecting backslashes and NUL bytes."""
    if "\\" in value or "\x00" in value:
        raise ValueError(f"Disallowed backslash or NUL in SII string literal: {value!r}")
    escaped = (
        value.replace('"', '\\"').replace("\r", "\\r").replace("\n", "\\n").replace("\t", "\\t")
    )
    return f'"{escaped}"'


def format_fuel_price(value: float) -> str:
    """Format a non-negative finite EUR/L fuel price with up to 6 decimals and ``.0`` floor."""
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"Invalid fuel_price: {value!r}")
    formatted = f"{value:.6f}".rstrip("0")
    if formatted.endswith("."):
        formatted += "0"
    return formatted


def format_sii_bool(value: bool) -> str:
    """Format a Python boolean as an SII lowercase ``true``/``false`` literal."""
    return "true" if value else "false"
```

#### Caller Migrations & Preserved Re-Exports (`D-08`)
- `src/ets2_realism/sii/__init__.py`: import `format_fuel_price`, `format_sii_bool`, `format_sii_string` from `ets2_realism.sii.format`; add all 3 to `__all__` in `RUF022` alphabetical order (between `"VehicleSpeedLimitBlock"` and `"normalize_sii_bytes"`).
- `src/ets2_realism/sii/country.py`: remove `import math` (line `5`) and local `_format_fuel_price` / `_format_sii_string` (lines `102-117`); import `format_fuel_price`, `format_sii_bool`, `format_sii_string` from `ets2_realism.sii.format`; keep `_format_fuel_price = format_fuel_price` and `_format_sii_string = format_sii_string` aliases; replace lines `274,279` inline `"true" if ... else "false"` with `format_sii_bool(...)`.
- `src/ets2_realism/sii/speed_limits.py`: import `format_sii_bool` from `ets2_realism.sii.format`; replace inline `"true" if ... else "false"` at lines `134` and `148`.
- `src/ets2_realism/package/synthesize.py`:
  - Remove local `format_sii_string`, `_format_bool`, `_format_fuel_price` (lines `20-31`, `47-58`).
  - Import with **explicit re-export** for `basedpyright --strict`:
    ```python
    from ets2_realism.sii.format import (
        format_fuel_price,
        format_sii_bool,
        format_sii_string as format_sii_string,
    )
    ```
    *(Or define `__all__` containing `"format_sii_string"`, `"synthesize_country_sui"`, `"synthesize_speed_limits_sii"` so `package/__init__.py:44` passes `basedpyright` `reportPrivateImportUsage` cleanly!)*
  - Leave `_format_float`, `_format_tuple3`, `_format_tuple4` (lines `60-80`) untouched inside `package/synthesize.py` (`D-08`).
- `src/ets2_realism/package/__init__.py`: unchanged — `from ets2_realism.package.synthesize import format_sii_string` (line `44`) and `"format_sii_string"` in `__all__` (line `82`) continue working identically.
- `src/ets2_realism/package/metadata.py:7`: change `from ets2_realism.package.synthesize import format_sii_string` -> `from ets2_realism.sii.format import format_sii_string`.
- `src/ets2_realism/package/totems.py:22`: change `from ets2_realism.package.synthesize import format_sii_string` -> `from ets2_realism.sii.format import format_sii_string`.
- `src/ets2_realism/merge/hardcoded_totems.py:17`: change `from ets2_realism.package.synthesize import format_sii_string` -> `from ets2_realism.sii.format import format_sii_string`.

---

#### `src/ets2_realism/sii/hygiene.py` (extract `_validate_scan_hygiene()` & shared input-hygiene helper)
**Current lines `9-13` and `235-337`:**
- Add `SiiScanResult` to the `from ets2_realism.sii.lexer import ...` block (line `9`).
- Extract two cohesive helpers:
  1. `_extract_input_hygiene(source: str | bytes, *, strict_utf8: bool) -> tuple[str | None, list[SiiDiagnostic]]` (handles exact `bytes` vs `str` BOM diagnostics and `cr_line` `non_lf_line_ending` diagnostic from current lines `243-291`, raising `SiiEncodingError` when `strict_utf8=True` for `SiiDocument.parse()`, or appending `invalid_utf8` and returning `(None, diagnostics)` when `strict_utf8=False` for `validate_sii_hygiene()`).
  2. `_validate_scan_hygiene(text: str, scan: SiiScanResult) -> list[SiiDiagnostic]` (exact body of current lines `294-337`: lexer diagnostics, `@include` col-0 + path hygiene, unit name segments + attribute path hygiene, root attribute path hygiene).
- Rewrite `validate_sii_hygiene(source, *, require_siinunit=False)` to call `_extract_input_hygiene(source, strict_utf8=False)` -> if `text is None`: return `input_diags` -> `scan = scan_sii_structure(text, require_siinunit=require_siinunit)` -> return `[*input_diags, *_validate_scan_hygiene(text, scan)]`.
- Preserves **100% byte-for-byte identical diagnostics** (exact codes, messages, lines, columns, ordering) for every existing `validate_sii_hygiene()` caller!

---

#### `src/ets2_realism/sii/document.py` (`input_diagnostics`, `all_diagnostics`, single-scan `diagnostics`, `apply_edits()`)
**Current lines `7-75`, `138-258`:**
1. **Imports (`lines 7-12`):** import `_extract_input_hygiene`, `_validate_scan_hygiene`, `SiiDiagnostic`, `serialize_sii_text` from `ets2_realism.sii.hygiene` (dropping `normalize_sii_bytes` and `validate_sii_hygiene` if no longer called directly).
2. **`__init__` & `parse()` (`lines 32-50`):**
   ```python
   def __init__(
       self,
       text: str,
       *,
       require_siinunit: bool = False,
       input_diagnostics: Sequence[SiiDiagnostic] = (),
   ) -> None:
       self._text = text
       self._require_siinunit = require_siinunit
       self._input_diagnostics: tuple[SiiDiagnostic, ...] = tuple(input_diagnostics)
       self._scan: SiiScanResult = scan_sii_structure(text, require_siinunit=require_siinunit)

   @classmethod
   def parse(
       cls,
       source: str | bytes,
       *,
       require_siinunit: bool = False,
   ) -> SiiDocument:
       text, input_diags = _extract_input_hygiene(source, strict_utf8=True)
       assert text is not None
       return cls(text, require_siinunit=require_siinunit, input_diagnostics=input_diags)
   ```
3. **Diagnostic properties (`lines 72-75`):**
   ```python
   @property
   def input_diagnostics(self) -> tuple[SiiDiagnostic, ...]:
       """Pre-normalization BOM/CRLF diagnostics captured when parsing raw input."""
       return self._input_diagnostics

   @property
   def diagnostics(self) -> list[SiiDiagnostic]:
       """Structural and path-hygiene diagnostics for the current normalized buffer."""
       return _validate_scan_hygiene(self._text, self._scan)

   @property
   def all_diagnostics(self) -> list[SiiDiagnostic]:
       """Combined pre-normalization input diagnostics and current buffer diagnostics."""
       return [*self._input_diagnostics, *self.diagnostics]
   ```
   - `doc.diagnostics` runs **0** calls to `scan_sii_structure()` (reuses `self._scan`).
   - `doc.input_diagnostics` preserves raw `utf8_bom` and `non_lf_line_ending` without polluting `doc.diagnostics` after mutation/rendering.
4. **Batched edit helpers (`lines 138-258`):**
   - `compute_attribute_removal_bounds(self, attr: SiiAttributeSpan) -> tuple[int, int]`: delegates to `self._attribute_removal_bounds(attr)`.
   - `compute_insert_after_attribute_edit(self, attr: SiiAttributeSpan, lines: Sequence[str]) -> tuple[int, int, str]`: extracts the exact logic from `insert_lines_after_attribute()` (lines `151-167`, including same-line `}` handling and trailing-newline handling). `insert_lines_after_attribute()` then becomes a 3-line wrapper calling `compute_insert_after_attribute_edit()` + `replace_span()`.
   - `apply_edits(self, edits: Sequence[tuple[int, int, str]]) -> None`:
     - Returns immediately (no `_refresh()`) if `not edits`.
     - Validates `0 <= start <= end <= len(self._text)` for every `(start, end, _)` in `edits` (raising `ValueError` matching `replace_span()`).
     - Delegates to `self._apply_reverse_edits(list(edits))` (which sorts by `(start, end)` descending, splices, and calls `self._refresh()` **once**).
     - **Important guard in `_apply_reverse_edits()`:** After sorting descending by `(start, end)`, check that no earlier-applied edit's `start` is `<` a later-applied edit's `end` (`if prev_start is not None and end > prev_start: raise ValueError(...)`). This catches accidental overlapping spans while permitting the valid simultaneous delete `(pos, pos + L, "")` + insert `(pos, pos, text)` pair (where `end == prev_start == pos`)!

---

#### 5 SII Domain Parser Overloads (`source: str | bytes | SiiDocument` — `D-07`)

Identical 1-line guard across all 5 parsers — zero extra `scan_sii_structure()` when given an existing `SiiDocument`:

| Parser Function | File & Line | Exact Signature Change |
|---|---|---|
| `parse_country_includes` | `src/ets2_realism/sii/country.py:129` | `def parse_country_includes(source: str | bytes | SiiDocument) -> list[str]:` |
| `parse_country_data` | `src/ets2_realism/sii/country.py:148` | `def parse_country_data(source: str | bytes | SiiDocument) -> CountryDataModel:` |
| `parse_speed_limits` | `src/ets2_realism/sii/speed_limits.py:250` | `def parse_speed_limits(source: str | bytes | SiiDocument) -> SpeedLimitsFile:` |
| `parse_sign_board` | `src/ets2_realism/sii/sign_board.py:149` | `def parse_sign_board(source: str | bytes | SiiDocument) -> SignBoardTemplate:` |
| `parse_localization_db` | `src/ets2_realism/sii/localization.py:45` | `def parse_localization_db(source: str | bytes | SiiDocument) -> list[LocalizationEntry]:` |

**Body line 1 in each parser:**
```python
doc = source if isinstance(source, SiiDocument) else SiiDocument.parse(source)
```

---

#### `src/ets2_realism/sii/speed_limits.py` (batched lane edits via `SiiDocument.apply_edits()` — `D-06`)
**Current lines `152-178` (`_patch_unit_lanes_in_place`) and `267-294` (`patch_speed_limits`):**

Replace `_patch_unit_lanes_in_place` with a collector returning `list[tuple[int, int, str]]`:
```python
def _collect_unit_in_place_edits(
    doc: SiiDocument,
    unit: SiiUnitBlock,
    groups: Sequence[_LaneSpanGroup],
    new_lanes: Sequence[LaneSpeedRule],
) -> list[tuple[int, int, str]]:
    edits: list[tuple[int, int, str]] = []
    pending_inserts_by_anchor: dict[int, tuple[SiiAttributeSpan, list[str]]] = {}

    for group, rule in zip(groups, new_lanes, strict=True):
        last_kept_attr = group.lane_attr
        for field_name in _LANE_FIELDS:
            existing_attr = group.fields.get(field_name)
            desired = _desired_field_str(rule, field_name)

            if existing_attr is not None and desired is not None:
                if existing_attr.raw_value != desired:
                    edits.append(
                        (existing_attr.value_span.start, existing_attr.value_span.end, desired)
                    )
                last_kept_attr = existing_attr
            elif existing_attr is not None and desired is None:
                r_start, r_end = doc.compute_attribute_removal_bounds(existing_attr)
                edits.append((r_start, r_end, ""))
                # Intentionally do NOT advance last_kept_attr onto a removed line!
            elif existing_attr is None and desired is not None:
                indent = last_kept_attr.indent or unit.indent
                line = f"{indent}{field_name}[]: {desired}"
                anchor_key = last_kept_attr.span.end
                bucket = pending_inserts_by_anchor.get(anchor_key)
                if bucket is None:
                    pending_inserts_by_anchor[anchor_key] = (last_kept_attr, [line])
                else:
                    bucket[1].append(line)

    for anchor, lines in pending_inserts_by_anchor.values():
        edits.append(doc.compute_insert_after_attribute_edit(anchor, lines))
    return edits
```

And in `patch_speed_limits()` (`lines 267-294`):
1. Validate every `vehicle_class in unit_index_by_class` first (preserving existing `ValueError` on missing class before mutating).
2. Partition `updates` into `in_place_edits: list[tuple[int, int, str]]` (across ALL in-place units — `car`, `truck`, `bus` together!) and `region_replacements: list[tuple[int, Sequence[LaneSpeedRule]]]`.
3. Call `doc.apply_edits(in_place_edits)` **once** for all in-place units -> guarantees **`<= 2` `scan_sii_structure()` calls** per file (1 initial parse + 1 batched refresh, or **1** scan when no values changed!).
4. Process any `region_replacements` afterward via `_replace_unit_lane_region(doc, unit_index, new_lanes)` (re-reading `doc.units[unit_index]` cleanly after the batched in-place refresh).

---

## 5. Shared Cross-Cutting Patterns

### Strict Typing & Linting Gates
**Source:** `pyproject.toml` (verified via `tests/test_cli_scaffold.py:126-135`)
- `from __future__ import annotations` as first statement in every module.
- `basedpyright` `typeCheckingMode = "strict"` on Python `3.12`:
  - Avoid `Any`; prefer `Protocol`, `Sequence`, `Final`, `Literal`, `@dataclass(frozen=True, slots=True)`.
  - Explicit re-exports (`from mod import sym as sym` or `__all__`) wherever another module imports a re-exported symbol (`package/synthesize.py` -> `package/__init__.py`).
- `ruff` rules `["E", "F", "I", "UP", "B", "SIM", "RUF"]`:
  - `RUF022`: `__all__` must be sorted in isort-style (UPPER_CASE constants, PascalCase classes, snake_case functions).
  - `UP`: use `X | Y`, `list[...]`, `tuple[...]`, `collections.abc.Sequence`.
- All tests 100% offline (`uv run pytest -m "not local_ets2 and not local_promods"`).

### Test Spy / Monkeypatch Patterns
**Source:** `tests/test_vfs_stack.py:298-318`, `tests/test_registry_snapshot.py:656-676`
- Wrap target callables (`arc.get_meta`, `arc.read_bytes`, `scan_sii_structure`) with a counter/recording list via `monkeypatch.setattr(...)` to assert exact call counts (`0` `get_meta()` on `list_paths()`/`exists()`, `<= 2` `scan_sii_structure()` in `patch_speed_limits()`, `0` extra `scan_sii_structure()` in `doc.diagnostics` and `parse_*(doc)`).

---

## 6. Edge-Case & Subtle Trap Catalogue (Verified Against Live Code)

| # | Area | Subtle Trap | Exact Prevention Strategy |
|---|---|---|---|
| **1** | `PERF-01` / `basedpyright` | `zipfile.ZipFile.open()` returns `IO[bytes]` (`ZipExtFile`), NOT `BinaryIO`, in Python 3.12 typeshed; typing `stream: BinaryIO` will fail `basedpyright --strict` on `zip_archive.py` and `fetch/_parsing.py`! | Type `stream` in `read_stream_bounded()` as a minimal `Protocol` (`class _ReadableBinaryStream(Protocol): def read(self, size: int = ..., /) -> bytes: ...`) or `IO[bytes]`. |
| **2** | `PERF-01` / `fetch/_parsing.py` | Cumulative OOXML decompression budget (`remaining_budget = max_uncompressed_bytes - total_uncompressed`) can reach `0` before a subsequent member. A naive `chunk_size` loop could fail or over-read if `max_bytes == 0`. | Compute `read_size = min(chunk_size, (max_bytes - total) + 1)` inside `read_stream_bounded()`. When `max_bytes == 0`, `read_size == 1`: empty member returns `b""`; 1-byte member immediately triggers `total > 0` `ValueError` with the exact OOXML error message. |
| **3** | `PERF-01` / `registry/snapshot.py` | `tests/test_registry_snapshot.py:656-675` asserts single-open TOCTOU (`opened_paths.count(snap_path) == 1`). | Call `read_stream_bounded(fh, max_bytes, ...)` inside the existing single `with path.open("rb") as fh:` block in `_read_bounded_bytes()`; never open the file a second time. |
| **4** | `PERF-02` / `vfs/stack.py` | `tests/test_vfs_stack.py:278,310` explicitly assert `assert not hasattr(stack, "_seeded_prefixes")` AND pass `seeded_prefixes=("def",)` to `VfsStack(...)`. | Keep `seeded_prefixes` as a compatibility kwarg on `VfsStack.__init__()` with `del seeded_prefixes` (never set `self._seeded_prefixes`). Forward `index_prefixes` from `VfsStack.from_paths()` to `cls(...)`. |
| **5** | `PERF-02` / `vfs/stack.py` | `VfsStack.exists()` previously delegated to `self.resolve()`, triggering eager `get_meta()` + `read_bytes()` stub inspection. Also, `read_bytes()` on an oversized `.sii` (> `MAX_STUB_INSPECT_BYTES`) can later discover `3nK\x01`. | Implement `exists()` via `_lookup_slot(norm) is not None` (zero `get_meta()` / zero `read_bytes()`). In `resolve()`, cache `EffectiveVfsEntry` in `_resolved_cache`; in `read_bytes()`, pop `_resolved_cache` only if `detect_3nk(data)` flips `three_nk` from `False` to `True`. |
| **6** | `PERF-02` / `validate/workshop.py` | `_inspect_raw_zip()` (`workshop.py:490-498`) already emits `"00003"` for duplicate ZIP entries, AND `_map_archive_diagnostics()` (`workshop.py:514-533`) maps unknown `ArchiveDiagnostic.kind` via `else:` -> `"00007"`. | Update `workshop.py:525` to `if diag.kind in {"path_traversal", "duplicate_entry"}:` so duplicate ZIP entries emit ONLY `"00003"` and never a spurious `"00007"`. Add an explicit negative assertion `"00007" not in _issue_codes(r_dup)` in `tests/test_validate_workshop.py`! |
| **7** | `PERF-02` / `tests/test_vfs_archives.py` | Lines `826-827` currently assert `[d.entry_path for d in dup_arc.diagnostics] == ["def/plain_then_enc.sui"]`, which WILL fail as soon as `ZipArchive` emits `duplicate_entry`. | Update lines `826-827` in lockstep inside Plan `06-02`: assert non-`duplicate_entry` diagnostics == `["def/plain_then_enc.sui"]` (`kind == "encrypted_zip"`) AND `duplicate_entry` diagnostics == `{"def/enc_then_plain.sui", "def/badcomp_then_plain.sui", "def/plain_then_enc.sui"}`. |
| **8** | `PERF-02` / `merge/` non-fatal guarantee | Repacked community map mods occasionally contain duplicate normalized ZIP paths; `compose-local` and `package promods` must NOT fail or falsely flag them as protected. | Verified live: `merge/load_order.py:964-982` (`_inspect_protection`) filters strictly on `d.kind == "encrypted_zip"` and `d.kind == "three_nk_obfuscated"`. Add a regression test in `test_vfs_stack.py` or `test_merge_load_order.py` confirming `duplicate_entry` is non-fatal in `VfsStack` / `build_combo_vfs_stack()`. |
| **9** | `PERF-03` / `sii/speed_limits.py` | Two separate point-insert edits at the same offset `(pos, pos, A)` and `(pos, pos, B)` reverse into `B` before `A` under reverse-sorted splicing! | Accumulate inserts per anchor in `pending_inserts_by_anchor: dict[int, tuple[SiiAttributeSpan, list[str]]]` keyed by `anchor.span.end`, emitting exactly ONE `compute_insert_after_attribute_edit(anchor, grouped_lines)` per anchor. |
| **10** | `PERF-03` / `sii/speed_limits.py` | Removing a field (e.g. `limit[]`) and adding a later field (`urban_limit[]` / `max_limit[]`) in the same lane must NEVER anchor the insert onto the removed attribute line. | Only advance `last_kept_attr = existing_attr` when `desired is not None`. When `limit[]` is deleted at `[pos, pos + L)` and `urban_limit[]` is inserted after `lane_attr` at `(pos, pos)`, descending `(start, end)` sort executes `(pos, pos + L, "")` BEFORE `(pos, pos, new_line)` cleanly — even when `limit[]` shares its line with closing `}`! |
| **11** | `PERF-03` / `sii/document.py` & `hygiene.py` | `validate_sii_hygiene()` emits different BOM messages for `bytes` (`"UTF-8 BOM (0xEF 0xBB 0xBF)..."`) vs `str` (`"Unicode BOM U+FEFF..."`), computes `cr_line` before LF normalization, and returns `invalid_utf8` diagnostic instead of raising `SiiEncodingError`. | Share `_extract_input_hygiene(source, strict_utf8=...)` between `validate_sii_hygiene()` (`strict_utf8=False`) and `SiiDocument.parse()` (`strict_utf8=True`). Keep `SiiDocument.diagnostics` scoped to current normalized buffer (`_validate_scan_hygiene(self._text, self._scan)`), while `input_diagnostics` holds raw BOM/CRLF and `all_diagnostics` combines both. |
| **12** | `PERF-03` / `package/synthesize.py` | Under `basedpyright --strict`, importing `format_sii_string` from `sii.format` without explicit re-export (`as format_sii_string` or `__all__`) triggers `reportPrivateImportUsage` in `package/__init__.py:44`. | Use explicit `from ets2_realism.sii.format import format_sii_string as format_sii_string` (or define `__all__`) in `package/synthesize.py`. |

---

## 7. Required Lockstep & New Unit Tests Map

| Plan | Test File | Required Updates / New Test Cases |
|---|---|---|
| `06-01` | `tests/test_vfs_archives.py` | Add unit tests for `read_stream_bounded()`: exact boundary (`len == max_bytes` succeeds, `max_bytes + 1` raises with custom `error_message`), `max_bytes == 0` (empty succeeds, 1-byte raises), multi-chunk streaming (`chunk_size=16` over >64 bytes), invalid `max_bytes < 0` / `chunk_size <= 0`, and spy proving `DirectoryArchive.read_bytes()` never passes `> 65536` to `fh.read()`. |
| `06-01` | `tests/test_license_taint_gate.py`, `tests/test_merge_load_order.py`, `tests/test_registry_snapshot.py`, `tests/test_fetch_global_tier1.py` | Existing bounded-cap tests MUST remain green verbatim; optionally add a cumulative multi-member OOXML bomb test in `test_fetch_global_tier1.py` (2 small members whose sum exceeds `max_uncompressed_bytes` where second hits `remaining_budget`). |
| `06-02` | `tests/test_vfs_archives.py` | **Lockstep update lines `826-827`** (`dup_arc.diagnostics` filtered by `kind != "duplicate_entry"` and `kind == "duplicate_entry"`). Add explicit test verifying `duplicate_entry` diagnostic detail & last-entry-wins payload. |
| `06-02` | `tests/test_vfs_stack.py` | Add tests for: (1) `index_prefixes=("def", "locale")` scoping across root, `base/`, and `enabled_dlcs` mounts (both `__init__` and `from_paths`); (2) `index_prefixes=()` empty and `index_prefixes=("",)` unscoped; (3) `list_paths()` and `exists()` perform **0** `get_meta()` and **0** `read_bytes()` calls (via monkeypatch spy); (4) `resolve()` caches `EffectiveVfsEntry` (single `get_meta()` on repeated calls) while preserving `3nK` refresh; (5) `assert not hasattr(stack, "_seeded_prefixes")` stays green; (6) `ZipArchive` with `duplicate_entry` remains non-fatal in `VfsStack`. |
| `06-02` | `tests/test_validate_workshop.py` | Strengthen `r_dup` test (`lines 849-856`) to assert `"00003" in _issue_codes(r_dup)` AND `"00007" not in _issue_codes(r_dup)` (proving `ZipArchive` `duplicate_entry` maps to `"00003"`, not `"00007"`). |
| `06-03` | `tests/test_sii_format.py` **(NEW)** | Direct unit tests for `format_sii_string` (escaping `"`, `\r`, `\n`, `\t`; rejecting `\` and `\x00`), `format_fuel_price` (rounding, trailing-zero strip, `.0` floor, negative/NaN/inf rejection), `format_sii_bool`, plus identity/re-export checks from `ets2_realism.sii`, `ets2_realism.package.synthesize`, and `ets2_realism.package`. |
| `06-03` | `tests/test_sii_document.py` & `tests/test_sii_hygiene.py` | Add tests for: `SiiDocument.input_diagnostics` (raw bytes & str BOM + CRLF/CR exact line/col), `SiiDocument.diagnostics` (zero extra `scan_sii_structure()` spy; reflects post-mutation state without stale BOM), `SiiDocument.all_diagnostics` parity with `validate_sii_hygiene()`, `compute_attribute_removal_bounds()`, `compute_insert_after_attribute_edit()`, `apply_edits()` (empty no-op = 0 scans, multi-edit = 1 refresh, invalid/overlapping span rejection). |
| `06-03` | `tests/test_sii_speed_limits.py` | Add tests for: (1) adding 2+ fields (`limit` + `urban_limit` + `max_limit`) onto bare `lane_speed_class[]` verifying exact field order; (2) simultaneously deleting `limit[]` and inserting `max_limit[]` + `uncommon[]` in same lane; (3) shared-brace unit (`{ lane_speed_class[]: local_road\n\tlimit[]: 90 }`) both adding `urban_limit[]` and deleting `limit[]` + inserting `urban_limit[]`; (4) spy on `ets2_realism.sii.document.scan_sii_structure` asserting `patch_speed_limits()` performs **`<= 2` scans** across multi-unit in-place updates; (5) `parse_speed_limits(doc)` reusing `SiiDocument` with 0 extra scans. |
| `06-03` | `tests/test_sii_country.py` & `tests/test_sii_boards_locales.py` | Add tests confirming `parse_country_includes(doc)`, `parse_country_data(doc)`, `parse_sign_board(doc)`, and `parse_localization_db(doc)` accept `SiiDocument` and produce identical models with 0 extra `scan_sii_structure()` calls. |

---

## 8. Metadata

- **Analog search scope:** `src/ets2_realism/{vfs,sii,audit,merge,registry,fetch,package,validate,baseline}/` and `tests/`
- **Files inspected:** 29 live source/test files + 6 planning/research docs
- **Pattern extraction date:** 2026-11-28
