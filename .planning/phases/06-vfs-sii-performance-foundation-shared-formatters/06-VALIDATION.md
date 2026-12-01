---
phase: 06
slug: 06-vfs-sii-performance-foundation-shared-formatters
status: verified
nyquist_compliant: true
tdd_mode: true
granularity: fine
wave_0_complete: true
verified: 2026-12-01
---

# Phase 6 — Nyquist Validation Strategy

**Goal:** Enforce test-first (`RED -> GREEN -> REFACTOR`) verification, strict static typing (`basedpyright` strict on Python `3.12`), lint/format hygiene (`ruff`), zero new runtime dependencies (`pyproject.toml` locked at 5 runtime packages), all **7 AST-enforced DAG isolation walls** (`tests/test_cli_scaffold.py` + `tests/test_validate_workshop.py`), exact ASVS Level 2 DoS/TOCTOU/injection/spoofing protections (`64 KiB` bounded stream reads, cumulative OOXML `remaining_budget == 0` safety, `ZipArchive` `duplicate_entry` -> SCS `"00003"` without spurious `"00007"`, non-overlapping `SiiDocument.apply_edits()`, and strict `sii/format.py` escaping), and spy-verified performance invariants (`<= 65536` read chunks, `0` `get_meta()`/`read_bytes()` calls on `VfsStack.list_paths()`/`exists()`, `0` extra `scan_sii_structure()` calls on `SiiDocument.diagnostics` and all 5 `parse_*(doc)` overloads, and `<= 2` `scan_sii_structure()` calls per file in `patch_speed_limits()`) across every task in Phase 6 (`06-01` through `06-03`).

---

## 1. Test Infrastructure & Shared Quality Gates

- **Framework:** `pytest>=9.2,<9.3` with `pytest-cov>=6,<8`, `testpaths = ["tests"]`, `pythonpath = ["src"]`, `--strict-markers`.
- **Zero New Dependencies (`T-06-SC`):** `pyproject.toml` and `uv.lock` remain strictly unchanged from v1.0 (`httpx`, `openpyxl`, `pillow`, `pydantic`, `tzdata` locked in `tests/test_cli_scaffold.py`).
- **Static & Test Gates (executed at every task/wave completion and in `.github/workflows/ci.yml`):**
  - `uv run --offline ruff check`
  - `uv run --offline ruff format --check`
  - `uv run --offline basedpyright` (`typeCheckingMode = "strict"`, Python `3.12`)
  - `uv run --offline pytest -q --tb=short -m "not local_ets2 and not local_promods"` (100% offline CI-safe suite; full suite incl. `@pytest.mark.local_ets2` & `@pytest.mark.local_promods` on maintainer workstation at end-of-phase)
- **Wave 0 Status (`wave_0_complete: true`):** All target test modules already exist (`tests/test_vfs_archives.py`, `tests/test_vfs_stack.py`, `tests/test_validate_workshop.py`, `tests/test_fetch_global_tier1.py`, `tests/test_sii_document.py`, `tests/test_sii_hygiene.py`, `tests/test_sii_speed_limits.py`, `tests/test_sii_country.py`, `tests/test_sii_boards_locales.py`, `tests/test_cli_scaffold.py`); the single new unit test file `tests/test_sii_format.py` is created RED-first in Tracer Task `06-03-01`.
- **Phase 6 vs Phase 9 Boundary Enforcement (`D-07`):** `src/ets2_realism/validate/workshop.py` receives ONLY the `"duplicate_entry"` -> `"00003"` mapping in `06-02-03`; wiring single-pass `SiiDocument.parse()` inside package content validation remains strictly deferred to Phase 9 (`ARCH-01`, `_contents.py` split).

---

## 2. Wave-by-Wave Sampling & Gate Schedule

| Wave | Plan(s) | Requirement(s) | Parallelism | Gate Executed After Wave |
|------|---------|----------------|-------------|--------------------------|
| **Wave 1** | `06-01`, `06-03` | `PERF-01`, `PERF-03` | **Parallel (100% disjoint `files_modified`):** `06-01` touches `vfs/{types,__init__,zip_archive,dir_archive}.py`, `audit/taint.py`, `merge/load_order.py`, `registry/snapshot.py`, `fetch/_parsing.py`, `tests/test_{vfs_archives,fetch_global_tier1}.py`; `06-03` touches `sii/{format,__init__,hygiene,document,country,speed_limits,sign_board,localization}.py`, `package/{synthesize,metadata,totems}.py`, `merge/hardcoded_totems.py`, `tests/test_sii_*.py` | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline pytest -q --tb=short -m "not local_ets2 and not local_promods"` |
| **Wave 2** | `06-02` (`depends_on: ["06-01"]`) | `PERF-02` | **Sequential after `06-01`** (shares `vfs/types.py`, `vfs/zip_archive.py`, `merge/load_order.py`, `tests/test_vfs_archives.py` with `06-01`): `VfsStack` `index_prefixes` + lazy `_IndexSlot`/`_resolved_cache`, `merge/` adoption, `ZipArchive` `duplicate_entry` -> SCS `"00003"` + lockstep test update | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline pytest -q --tb=short -m "not local_ets2 and not local_promods"` |

*Why 2-wave ordering:*
1. `06-01` (`PERF-01`) and `06-03` (`PERF-03`) have zero overlapping files and execute safely in parallel in Wave 1.
2. `06-02` (`PERF-02`) shares 4 files (`src/ets2_realism/vfs/types.py`, `src/ets2_realism/vfs/zip_archive.py`, `src/ets2_realism/merge/load_order.py`, `tests/test_vfs_archives.py`) with `06-01`, so running `06-02` in Wave 2 guarantees zero concurrent merge conflicts.

---

## 3. Per-Task Verification Map

| Task ID | Plan | Wave | Req(s) | Locked Decisions | Threat Ref(s) | TDD / Mode | Test File(s) | Automated Verify Command | Failure Signal (`<fails_when>`) | Status |
|---------|------|------|--------|------------------|---------------|------------|--------------|--------------------------|---------------------------------|--------|
| `06-01-01` | `06-01` | 1 | `PERF-01` | `D-01`, `D-02` | `T-06-01`, `T-06-02`, `T-06-SC` | `tracer` (RED -> GREEN, `easy`) | `tests/test_vfs_archives.py`, `tests/test_vfs_stack.py` | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline pytest tests/test_vfs_archives.py tests/test_vfs_stack.py -x` | `read_stream_bounded()` requests `> chunk_size` bytes, fails boundary or `max_bytes == 0` checks, breaks `ZipArchive`/`DirectoryArchive` error wording, fails `basedpyright --strict` on `ZipExtFile`, or breaks any VFS archive/stack test | passed |
| `06-01-02` | `06-01` | 1 | `PERF-01` | `D-01`, `D-02` | `T-06-01`, `T-06-02`, `T-06-03`, `T-06-04` | `auto` (`tdd="true"`, `easy`) | `tests/test_vfs_archives.py`, `tests/test_license_taint_gate.py`, `tests/test_merge_load_order.py`, `tests/test_registry_snapshot.py`, `tests/test_fetch_global_tier1.py`, `tests/test_cli_scaffold.py`, `tests/test_validate_workshop.py` | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline pytest tests/test_vfs_archives.py tests/test_license_taint_gate.py tests/test_merge_load_order.py tests/test_registry_snapshot.py tests/test_fetch_global_tier1.py tests/test_cli_scaffold.py tests/test_validate_workshop.py -x` | Any of the 6 bounded read sites retains unchunked `read(MAX + 1)`, any existing security/TOCTOU/OOXML error wording test fails, any AST DAG isolation wall fails, or `ruff`/`basedpyright`/`pytest` fail | passed |
| `06-03-01` | `06-03` | 1 | `PERF-03` | `D-08` | `T-06-08`, `T-06-11`, `T-06-SC` | `tracer` (RED -> GREEN, `easy`) | `tests/test_sii_format.py`, `tests/test_package_synthesize.py`, `tests/test_package_icons_metadata.py`, `tests/test_totem_compiler.py`, `tests/test_hardcoded_totems.py`, `tests/test_cli_scaffold.py` | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline pytest tests/test_sii_format.py tests/test_package_synthesize.py tests/test_package_icons_metadata.py tests/test_totem_compiler.py tests/test_hardcoded_totems.py tests/test_cli_scaffold.py -x` | Any duplicated formatter remains outside `sii/format.py`, `basedpyright` flags private import usage on `package/__init__.py`, `_format_float`/`_format_tuple3`/`_format_tuple4` are moved, any AST DAG wall fails, or `ruff`/`basedpyright`/`pytest` fail | passed |
| `06-03-02` | `06-03` | 1 | `PERF-03` | `D-07` | `T-06-10` | `auto` (`tdd="true"`, `moderate`) | `tests/test_sii_hygiene.py`, `tests/test_sii_document.py`, `tests/test_sii_country.py`, `tests/test_sii_speed_limits.py`, `tests/test_sii_boards_locales.py` | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline pytest tests/test_sii_hygiene.py tests/test_sii_document.py tests/test_sii_country.py tests/test_sii_speed_limits.py tests/test_sii_boards_locales.py -x` | `doc.diagnostics` triggers `scan_sii_structure()`, `doc.all_diagnostics` diverges from `validate_sii_hygiene()`, `SiiDocument.parse()` stops raising `SiiEncodingError` on invalid UTF-8, any of the 5 domain parsers re-lexes a passed `SiiDocument`, or `ruff`/`basedpyright`/`pytest` fail | passed |
| `06-03-03` | `06-03` | 1 | `PERF-03` | `D-06` | `T-06-09` | `auto` (`tdd="true"`, `moderate`) | `tests/test_sii_document.py`, `tests/test_sii_speed_limits.py` + full offline suite | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline pytest -q --tb=short -m "not local_ets2 and not local_promods"` | `patch_speed_limits()` executes `> 2` `scan_sii_structure()` calls on multi-unit in-place edits, multi-insert ordering reverses, simultaneous delete+insert corrupts deleted lines or shared braces, `apply_edits()` allows overlapping spans, or `ruff`/`basedpyright`/`pytest` fail | passed |
| `06-02-01` | `06-02` | 2 | `PERF-02` | `D-03` | `T-06-06`, `T-06-SC` | `tracer` (RED -> GREEN, `moderate`) | `tests/test_vfs_stack.py`, `tests/test_vfs_archives.py` | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline pytest tests/test_vfs_stack.py tests/test_vfs_archives.py -x` | `list_paths()` or `exists()` calls `get_meta()` or `read_bytes()`, `index_prefixes` misses `base/` or `dlc_` mounts or leaks unrelated prefixes, `hasattr(stack, "_seeded_prefixes")` becomes `True`, `3nK` cache invalidation fails, or `ruff`/`basedpyright`/`pytest` fail | passed |
| `06-02-02` | `06-02` | 2 | `PERF-02` | `D-04` | `T-06-06` | `auto` (`tdd="true"`, `easy`) | `tests/test_vfs_stack.py`, `tests/test_merge_load_order.py`, `tests/test_promods_builder.py`, `tests/test_compose_local.py`, `tests/test_baseline_extractor.py` | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline pytest tests/test_vfs_stack.py tests/test_merge_load_order.py tests/test_promods_builder.py tests/test_compose_local.py tests/test_baseline_extractor.py -x` | `merge/load_order.py` or `merge/promods_builder.py` still indexes non-`def`/non-`locale` entries, `manifest.sii` detection breaks, `baseline/extractor.py` `def_entry_count` changes, or any merge/ProMods/compose/baseline test fails | passed |
| `06-02-03` | `06-02` | 2 | `PERF-02` | `D-05` | `T-06-05`, `T-06-07` | `auto` (`tdd="true"`, `moderate`) | `tests/test_vfs_archives.py`, `tests/test_vfs_stack.py`, `tests/test_validate_workshop.py` + full offline suite | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline pytest -q --tb=short -m "not local_ets2 and not local_promods"` | `ZipArchive` omits `duplicate_entry` diagnostics or breaks last-entry-wins resolution, `validate/workshop.py` emits spurious `"00007"` on duplicate ZIP entries, `merge/` treats `duplicate_entry` as fatal/protected, or `ruff`/`basedpyright`/`pytest` fail | passed |

---

## 4. Requirement & Locked-Decision Coverage Matrix

| Requirement | Locked Decisions | Owning Plan(s) & Tasks | Key Invariants Verified |
|-------------|------------------|------------------------|-------------------------|
| **PERF-01** | `D-01`, `D-02` | `06-01` (`06-01-01`, `06-01-02`) | Shared `64 KiB` `read_stream_bounded()` (`DEFAULT_STREAM_CHUNK_BYTES = 65536`, `_ReadableBinaryStream` `Protocol`) in `vfs/types.py` + `vfs/__init__.py`; all 6 bounded read sites (`vfs/zip_archive.py`, `vfs/dir_archive.py`, `audit/taint.py`, `merge/load_order.py`, `registry/snapshot.py`, `fetch/_parsing.py`) migrated; exact DoS caps (`128 MiB`/`64 MiB`/`1 MiB`) and verbatim `ValueError` messages preserved; single-open TOCTOU in `registry/snapshot.py`; `remaining_budget == 0` OOXML safety; spy-verified `<= 65536` read sizes; zero AST DAG regressions |
| **PERF-02** | `D-03`, `D-04`, `D-05` | `06-02` (`06-02-01`, `06-02-02`, `06-02-03`) | `VfsStack.__init__()` & `from_paths()` `index_prefixes` scoping across root/`base/`/enabled `dlc_*/` mounts while keeping `not hasattr(stack, "_seeded_prefixes")`; `_IndexSlot` + lazy `_resolved_cache` achieving `0` `get_meta()` / `0` `read_bytes()` calls on `list_paths()` and `exists()` + `3nK` refresh coherence; `index_prefixes=("def", "locale")` adopted in `merge/load_order.py` and `merge/promods_builder.py` while keeping `baseline/extractor.py` unscoped; `ZipArchive` `"duplicate_entry"` diagnostic mapped to SCS `"00003"` in `validate/workshop.py` (never `"00007"`), non-fatal in `VfsStack`/`merge/`, and lockstep `tests/test_vfs_archives.py:826-827` updated |
| **PERF-03** | `D-06`, `D-07`, `D-08` | `06-03` (`06-03-01`, `06-03-02`, `06-03-03`) | Consolidated stdlib-only `src/ets2_realism/sii/format.py` (`format_sii_string`, `format_fuel_price`, `format_sii_bool`) re-exported in `sii/__init__.py`, all 6 internal callers migrated, explicit `basedpyright --strict` re-export in `package/synthesize.py` + `package/__init__.py`, synthesis-only helpers left local; shared `_extract_input_hygiene()` + `_validate_scan_hygiene()`, `SiiDocument.{input_diagnostics,diagnostics,all_diagnostics}` (`0` extra scans on `diagnostics`, exact parity with `validate_sii_hygiene()`), all 5 domain parsers accepting `str | bytes | SiiDocument` (`0` extra scans); `SiiDocument.apply_edits()` with overlap guard + batched `sii/speed_limits.py` in-place patching (`<= 2` lex scans/file, `pending_inserts_by_anchor`, deleted-anchor safety) |

---

## 5. Security, Performance & AST DAG Sign-Off Checklist (ASVS Level 2)

- [x] **Zero new runtime dependencies (`T-06-SC`):** `pyproject.toml` and `uv.lock` remain strictly pinned to the exact 5 runtime packages (`httpx`, `openpyxl`, `pillow`, `pydantic`, `tzdata`).
- [x] **Chunked bounded stream DoS protection (`T-06-01`, `T-06-02`, `T-06-03`):** Every bounded binary read in `vfs/`, `audit/`, `merge/`, `registry/`, and `fetch/` delegates to `read_stream_bounded()` with `read_size <= 65536`, preserving `128 MiB`/`64 MiB`/`1 MiB` caps, single-open TOCTOU (`registry/snapshot.py`), and cumulative OOXML `remaining_budget == 0` enforcement (`fetch/_parsing.py`).
- [x] **ZIP duplicate-entry & VFS cache safety (`T-06-05`, `T-06-06`, `T-06-07`):** `ZipArchive` emits `"duplicate_entry"` mapped to SCS `"00003"` with `"00007" not in _issue_codes(r_dup)`, `VfsStack` clears `_resolved_cache` on `mount()` and `3nK\x01` discovery, and `merge/` remains non-fatal on community map mods with duplicate entries.
- [x] **SII escaping, hygiene & span-edit integrity (`T-06-08`, `T-06-09`, `T-06-10`):** `sii/format.py` rejects `\`/`\x00` and non-finite/negative fuel prices (normalizing `-0.0` to `"0.0"`), `SiiDocument.apply_edits()` rejects out-of-bounds and overlapping edits while preserving same-offset insertion order, `speed_limits.py` preserves multi-insert order and shared braces in `<= 2` scans/file, and `SiiDocument.all_diagnostics` matches `validate_sii_hygiene()` byte-for-byte on BOM/CRLF/structural fixtures.
- [x] **AST DAG isolation walls intact (`T-06-04`, `T-06-11`):** `tests/test_cli_scaffold.py::test_phase5_ast_dag_isolation_walls` and `tests/test_validate_workshop.py` confirm zero wall violations across `vfs.types`, `sii.format`, `registry/`, `fetch/`, `package/`, `merge/`, `validate/`, and `audit/`.

---

## 6. CI vs Local End-of-Phase Verification Policy (`human_verify_mode: end-of-phase`)

1. **GitHub Actions CI (`ubuntu-latest`):**
   - `.github/workflows/ci.yml`: remains strictly read-only (`contents: read`), executing `ruff check`, `ruff format --check`, `basedpyright`, and 100% offline `pytest` with zero live sockets.
2. **Local Maintainer Workstation (`human_verify_mode: end-of-phase` checks after Wave 2 — PASSED `2026-12-01`):**
   - Local workstation markers (`uv run --offline pytest -q --tb=short -m "local_ets2 or local_promods"`): **4/4 passed** in `173.57s` against local ETS2 1.62 and ProMods archives.
   - Windows `validate_workshop_package()` wall time on built Summer Core package: **`1.887s`** (`ok=True, issues=0`), down from `~19.5s` (~10.3× speedup, within the `~1–2s` ROADMAP Phase 6 Success Criterion #1 target).
