---
phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli
plan: 01
subsystem: baseline-extractor
tags: [hashfs-v2, dlc-probing, pydantic-v2, clean-room, path-guards, tdd]

# Dependency graph
requires:
  - phase: 10-ci-hardening-documentation
    provides: "v1.1 baseline/extractor.py, vfs/hashfs.py, paths.py (find_repo_root, resolve_game_dir, format_missing_dir_hint), strict ruff/basedpyright/pytest harness"
provides:
  - "DLC_PROBE_SEEDED_PREFIXES, frozen strict Pydantic v2 DlcArchiveProbe model, and probe_dlc_archives() for stripped-root HashFS v2 dlc_*.scs discovery"
  - "Fatal diagnostic/stub propagation (_assert_readable_dlc_archive) raising ProtectedPayloadError, UnsupportedCompressionError, and ValueError while ignoring benign unsupported_metadata"
  - "Schema-v1 compatible _audit_dlc_archives() derived directly from probe_dlc_archives()"
  - "Shared assert_safe_baseline_out_dir() guard enforced inside write_baseline_bundle() against _ets2_realism_data, site-packages, dist-packages, and installed ets2_realism package tree"
  - "Full find_repo_root() raw_cache_dir containment guard in extract_baseline()"
affects:
  - 11-03-baseline-diff
  - 11-04-baseline-refresh
  - 11-05-cli-baseline-cmd

# Actuals (#2632, #3968)
actuals:
  tokens: 6928
  tasks: 2
  commits: 4
commits: 4
plan_head_before: 766e0e0ded3a82071a5c3d8edd6fa4c9b434c44c
plan_head_after: 59cd94e185ec57988c62d743dd60be66a30ee017

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Stripped-root HashFS v2 DLC probing with seeded prefixes + direct def/country*.sii exists() probes"
    - "Fatal archive stub & diagnostic escalation immediately after open_archive(), list_paths(), and fuel-board read_bytes()"
    - "Case-insensitive raw + resolved path-segment and package/resource root containment guard (assert_safe_baseline_out_dir)"

key-files:
  created: []
  modified:
    - src/ets2_realism/baseline/extractor.py
    - tests/test_baseline_extractor.py

key-decisions:
  - "Derived _audit_dlc_archives() from probe_dlc_archives() via legacy_country_audit_count so BaselineManifest schema v1 and committed data/baselines/ets2_1.62_def/manifest.json stay 100% byte-compatible."
  - "Always call read_bytes() + _assert_readable_dlc_archive() on discovered def/sign/board/*.sii entries inside DLC archives before checking prefixes or @@fp_, guaranteeing 3nK\\x01 and unsupported_compression errors surface immediately."
  - "Guarded _write_raw_cache_entry with a fail-fast monkeypatch spy in the forbidden-path loop of test_extract_baseline_raw_cache_dir_rejects_anywhere_in_repo_root so any future containment regression fails cleanly without writing synthetic files into the real checkout."

patterns-established:
  - "DlcArchiveProbe frozen strict Pydantic v2 DTO (ConfigDict(strict=True, frozen=True, extra='forbid')) with has_pipeline_payload property distinguishing benign traffic*.sii from real pipeline payloads"
  - "assert_safe_baseline_out_dir() shared guard invoked prior to mkdir/writes in write_baseline_bundle() and reusable by baseline/refresh.py"

requirements-completed:
  - PATCH-03
  - PATCH-04

coverage:
  - id: D1
    description: "Stripped-root HashFS v2 dlc_*.scs probing (DLC_PROBE_SEEDED_PREFIXES, DlcArchiveProbe, probe_dlc_archives) classifying country, speed-limit, fuel-board, locale, and benign traffic payloads while preserving schema-v1 _audit_dlc_archives()"
    requirement: PATCH-04
    verification:
      - kind: unit
        ref: "tests/test_baseline_extractor.py#test_probe_dlc_archives_stripped_root_classifies_payloads_and_ignores_benign_traffic"
        status: pass
      - kind: unit
        ref: "tests/test_baseline_extractor.py#test_probe_dlc_archives_empty_install_and_empty_archive_edge_cases"
        status: pass
      - kind: integration
        ref: "tests/test_baseline_contracts.py"
        status: pass
    human_judgment: false
  - id: D2
    description: "Fatal DLC archive stub and diagnostic error propagation (ProtectedPayloadError on ProtectedArchiveStub/AEM!/encrypted_zip/3nK\\x01, UnsupportedCompressionError on unsupported_compression, ValueError on corrupt_archive) ignoring benign unsupported_metadata"
    requirement: PATCH-04
    verification:
      - kind: unit
        ref: "tests/test_baseline_extractor.py#test_probe_dlc_archives_propagates_protected_unsupported_and_corrupt_errors"
        status: pass
    human_judgment: false
  - id: D3
    description: "Shared assert_safe_baseline_out_dir() guard blocking _ets2_realism_data, site-packages, dist-packages, and installed ets2_realism package tree before write_baseline_bundle() writes, plus full find_repo_root() raw_cache_dir containment in extract_baseline()"
    requirement: PATCH-03
    verification:
      - kind: unit
        ref: "tests/test_baseline_extractor.py#test_assert_safe_baseline_out_dir_and_write_baseline_bundle_guards"
        status: pass
      - kind: unit
        ref: "tests/test_baseline_extractor.py#test_extract_baseline_raw_cache_dir_rejects_anywhere_in_repo_root"
        status: pass
    human_judgment: false

# Metrics
duration: 8min
completed: 2026-12-13
status: complete
---

# Phase 11 Plan 01: Stripped-Root DLC Probing & Baseline Output/Raw-Cache Guards Summary

**Stripped-root HashFS v2 `dlc_*.scs` payload probing (`DLC_PROBE_SEEDED_PREFIXES`, `DlcArchiveProbe`, `probe_dlc_archives`), fatal archive error escalation, shared `assert_safe_baseline_out_dir()` write protection, and full `find_repo_root()` raw-cache containment in `src/ets2_realism/baseline/extractor.py`**

## Performance

- **Duration:** 8 min
- **Started:** 2026-12-13T14:33:05Z
- **Completed:** 2026-12-13T14:41:24Z
- **Tasks:** 2 (1 tracer TDD + 1 auto TDD)
- **Files modified:** 2 (`src/ets2_realism/baseline/extractor.py`, `tests/test_baseline_extractor.py`)

## Accomplishments

- Added `DLC_PROBE_SEEDED_PREFIXES`, strict frozen Pydantic v2 `DlcArchiveProbe` (`has_pipeline_payload` property + `legacy_country_audit_count`), `_assert_readable_dlc_archive()`, and `probe_dlc_archives()` in `src/ets2_realism/baseline/extractor.py` to discover stripped-root HashFS v2 `dlc_*.scs` payloads across `def/country/`, `def/sign/board/`, and `locale/` (including `base/`-mounted paths and direct `exists()` probes for `def/country*.sii`).
- Escalated `ProtectedArchiveStub`, `aem_protected`, `encrypted_zip`, and `three_nk_obfuscated` to `ProtectedPayloadError`, `unsupported_compression` to `UnsupportedCompressionError`, and `corrupt_archive` to `ValueError`, while ignoring benign `unsupported_metadata` diagnostics and classifying `def/country/<slug>/traffic*.sii` into `traffic_paths` with `has_pipeline_payload == False`.
- Derived `_audit_dlc_archives()` directly from `probe_dlc_archives()`, preserving `BaselineManifest` schema v1 (`dlc_country_audit: dict[str, int]`) and 100% byte compatibility with committed `data/baselines/ets2_1.62_def/manifest.json`.
- Implemented `assert_safe_baseline_out_dir()` blocking `_ets2_realism_data`, `site-packages`, `dist-packages` (case-insensitively on raw and resolved paths), the installed `ets2_realism` package tree, and filesystem-backed `importlib.resources.files("_ets2_realism_data")`, hooked directly into `write_baseline_bundle()` before `mkdir()`.
- Widened `extract_baseline()`'s `raw_cache_dir` containment check from `repo_root / "data"` to all of `find_repo_root().resolve()`, preventing raw copyrighted SCS `.sii`/`.sui` payloads from ever being cached inside the Git checkout.
- Exported all 9 public symbols in `RUF022`-sorted `__all__` with zero upward DAG imports and zero changes to `pyproject.toml` or `uv.lock`.

## Task Commits

Each task was committed atomically following strict RED -> GREEN TDD:

1. **Task 1 (RED): Failing stripped-root DLC probe tests** - `91fcd1b` (`test(11-01): add failing tests for stripped-root DLC probing`)
2. **Task 1 (GREEN): Stripped-root HashFS v2 DLC probing implementation** - `98c8393` (`feat(11-01): implement stripped-root HashFS v2 DLC archive probing`)
3. **Task 2 (RED): Failing baseline output and repo_root raw-cache guard tests** - `36cc530` (`test(11-01): add failing tests for baseline output and repo_root raw-cache guards`)
4. **Task 2 (GREEN): Safe baseline output guard and full repo_root raw-cache guard** - `59cd94e` (`feat(11-01): add safe baseline output guard and full repo_root raw-cache guard`)

**Plan metadata:** committed separately in `docs(11-01): ...` after self-check.

## TDD Gate Compliance

| Task | RED Commit | RED Evidence | GREEN Commit | GREEN Verification |
|------|------------|--------------|--------------|--------------------|
| Task 1 (tracer) | `91fcd1b` | `pytest tests/test_baseline_extractor.py -q --tb=short`: `3 failed, 8 passed` (`ImportError` on `DLC_PROBE_SEEDED_PREFIXES`, `DlcArchiveProbe`, `probe_dlc_archives`) | `98c8393` | `ruff check`, `ruff format --check`, `basedpyright` (`0 errors`), `pytest tests/test_baseline_extractor.py tests/test_baseline_contracts.py -m "not local_ets2"`: `17 passed, 2 deselected` |
| Task 2 (auto) | `36cc530` | `pytest tests/test_baseline_extractor.py -q --tb=short`: `2 failed, 11 passed` (`ImportError` on `assert_safe_baseline_out_dir`; `AssertionError: Unexpected raw cache write to D:\CODE\Ets2 Mod V2\version.sii`) | `59cd94e` | Repo-wide `ruff check`, `ruff format --check` (`154 files`), `basedpyright` (`0 errors`), `pytest tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py -m "not local_ets2"`: `37 passed, 2 deselected` |

## Files Created/Modified

- `src/ets2_realism/baseline/extractor.py` - Added `DLC_PROBE_SEEDED_PREFIXES`, `_FORBIDDEN_OUT_DIR_SEGMENTS`, `DlcArchiveProbe`, `_assert_readable_dlc_archive()`, `probe_dlc_archives()`, `assert_safe_baseline_out_dir()`; wired `_audit_dlc_archives()`, `write_baseline_bundle()`, and full `find_repo_root()` `raw_cache_dir` guard; updated `RUF022`-sorted `__all__` (9 exports).
- `tests/test_baseline_extractor.py` - Extended `_build_hashfs_v2()` with backwards-compatible `comp_nibbles`, `extra_meta_entries`, and `raw_dir_blobs`; added 5 comprehensive offline TDD test functions (`1,297` lines total).

## Decisions Made

- Added an optional `raw_dir_blobs: dict[str, bytes] | None = None` keyword parameter to `_build_hashfs_v2()` in `tests/test_baseline_extractor.py` alongside `comp_nibbles` and `extra_meta_entries` so corrupt HashFS v2 directory listings trigger `corrupt_archive` specifically during `list_paths()`, exercising the post-`list_paths()` `_assert_readable_dlc_archive()` call.
- Guarded `_write_raw_cache_entry` with a fail-fast spy inside the forbidden-path loop of `test_extract_baseline_raw_cache_dir_rejects_anywhere_in_repo_root` so a failing guard never drops synthetic `.sii` files into the developer's real repository root.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- During the initial Task 2 RED run (before the `raw_cache_dir` guard was widened from `repo_root / "data"` to `repo_root`), `extract_baseline(install_dir, raw_cache_dir=repo_root)` wrote synthetic `def/`, `locale/`, and `version.sii` into the repo root as expected when unguarded. Those 3 synthetic items were immediately removed and the test's forbidden-path loop was wrapped with a fail-fast `_write_raw_cache_entry` spy so RED verification fails cleanly with zero working-tree side effects.
- In Task 1, `_create_synthetic_ets2_install()` already provisions `dlc_east.scs` and `dlc_north.scs`, so `test_probe_dlc_archives_stripped_root_classifies_payloads_and_ignores_benign_traffic` was updated to assert across all 4 DLCs (`dlc_east.scs`, `dlc_ireland.scs`, `dlc_north.scs`, `dlc_traffic_only.scs`).

## Threat Mitigations Verified

- **T-11-01 (Tampering — DLC archive diagnostics):** `_assert_readable_dlc_archive()` executes after `open_archive()`, `list_paths()`, and fuel-board `read_bytes()`, verified against `AEM!`, unknown magic, encrypted ZIP, `3nK\x01`, `comp_nibble=2`, and corrupt directory listings while ignoring `unsupported_metadata`.
- **T-11-02 (Tampering — package/site-packages write guard):** `assert_safe_baseline_out_dir()` blocks forbidden segments (case-insensitively on raw and resolved paths), installed `ets2_realism` package tree, and filesystem-backed `_ets2_realism_data` before `write_baseline_bundle()` creates directories.
- **T-11-03 (Information Disclosure — raw SCS cache leak):** `extract_baseline()` rejects `raw_cache_dir` anywhere inside `find_repo_root().resolve()` regardless of CWD.
- **T-11-SC (Supply chain):** `git diff pyproject.toml uv.lock` is empty (zero new PyPI dependencies).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Foundation extractor primitives (`probe_dlc_archives`, `DlcArchiveProbe`, `DLC_PROBE_SEEDED_PREFIXES`, `assert_safe_baseline_out_dir`) are ready for downstream consumption by Plan `11-03` (`baseline/diff.py`), Plan `11-04` (`baseline/refresh.py`), and Plan `11-05` (`cli/baseline_cmd.py`).
- No blockers or deferred issues.

## Self-Check: PASSED

- Verified modified files exist: `src/ets2_realism/baseline/extractor.py`, `tests/test_baseline_extractor.py`.
- Verified all 4 task commits (`91fcd1b`, `98c8393`, `36cc530`, `59cd94e`) are ancestors of `HEAD` (`59cd94e185ec57988c62d743dd60be66a30ee017`).
- Verified `ruff check`, `ruff format --check`, `basedpyright`, and `pytest` (`37 passed, 2 deselected`) all exit `0`.
- Verified `git diff pyproject.toml uv.lock` is empty and no untracked `.gsd/` or temporary artifacts exist.

---
*Phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli*
*Completed: 2026-12-13*
