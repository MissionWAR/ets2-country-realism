---
phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli
plan: 03
subsystem: baseline-diff
tags: [baseline-diff, pydantic-v2, semantic-diff, markdown, hashfs-v2, tdd, clean-room]

# Dependency graph
requires:
  - phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli
    provides: "DlcArchiveProbe, probe_dlc_archives(), extract_baseline(), and write_baseline_bundle() from Plan 11-01"
provides:
  - "Pure bottom-of-DAG load_baseline_bundle() with UTF-8 no-BOM LF enforcement and manifest.file_sha256s payload integrity verification"
  - "6-domain semantic diff engine diff_baseline_bundles() across version, countries, speed_limits, fuel_boards, locales, and dlc_archives with BREAKING/ACTION_REQUIRED/INFO classification"
  - "Strict frozen Pydantic v2 diff DTOs (DriftFinding, BaselineDiffSummary, BaselineDiffReport with has_drift/has_actionable_drift)"
  - "Deterministic LF-only render_baseline_diff_markdown() with escaped Markdown table cells, zero timestamps/host paths, and extra_sections support"
  - "Reusable offline synthetic ETS2 1.62 and 1.63.0.0 + Ireland DLC + stripped-root HashFS v2 test fixtures in tests/test_baseline_diff_refresh.py"
affects:
  - 11-04-baseline-refresh
  - 11-05-cli-baseline-cmd

# Measured execution actuals (#2632, #3968)
actuals:
  tokens: 26944
  tasks: 2
  commits: 4
commits: 4
plan_head_before: 52c2171a3445bd9ee5396f90cf8f4b16be52b07b
plan_head_after: 11d0678428ba78c483a986ea4b5e95d9500c260f

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Strict frozen Pydantic v2 diff DTOs (ConfigDict(strict=True, frozen=True, extra='forbid')) with Literal severity/domain types and zero upward DAG imports"
    - "Float-close comparison (math.isclose(..., rel_tol=1e-5, abs_tol=1e-5)) across scalar floats, coordinate tuples, and region/timezone area tuple lists"
    - "Dual-mode DLC drift classification: live DlcArchiveProbe (BREAKING on pipeline payload, noise-free on unchanged benign traffic DLCs) and offline manifest_fallback (ACTION_REQUIRED advising --game-dir on added/increased counts)"
    - "Deterministic LF-only Markdown rendering with _escape_md_cell() escaping pipes/newlines and zero volatile timestamps or host paths"

key-files:
  created:
    - src/ets2_realism/baseline/diff.py
    - tests/test_baseline_diff_refresh.py
  modified: []

key-decisions:
  - "Skipped duplicate speed_limits country-added/removed findings when a country slug is already added or removed in countries, while still flagging BREAKING if a speed_limits entry appears or disappears for an existing country."
  - "Matched per-lane speed rules by lane_speed_class name when comparing blocks so lane reordering emits a single BREAKING lane-order finding without spurious numeric diffs on moved lanes."
  - "Exported all 11 public symbols in RUF022-sorted __all__ with zero upward imports from normalize/, registry/, fetch/, package/, validate/, merge/, publish/, audit/, or cli/ and zero print()/logging/Enum usage."

patterns-established:
  - "Reusable offline synthetic HashFS v2 fixtures (_encode_v2_dir_listing, _build_hashfs_v2, _create_synthetic_162_install, _create_synthetic_163_ireland_install) ready for extension in Plans 11-04 and 11-05"
  - "Deterministic finding ordering by (severity_rank, domain, target, code, summary) independent of input entity or probe ordering"

requirements-completed:
  - PATCH-01

coverage:
  - id: D1
    description: "load_baseline_bundle() loads all 5 canonical baseline JSON files (including committed data/baselines/ets2_1.62_def) while rejecting missing dirs/files, UTF-8 BOM, CR/CRLF, invalid JSON/schema, and payload SHA-256 mismatches against manifest.file_sha256s"
    requirement: PATCH-01
    verification:
      - kind: unit
        ref: "tests/test_baseline_diff_refresh.py#test_load_baseline_bundle_reads_valid_bundle_and_rejects_corrupt_or_non_lf_inputs"
        status: pass
    human_judgment: false
  - id: D2
    description: "Pure bottom-of-DAG 6-domain diff_baseline_bundles() classifies version, countries, speed_limits, fuel_boards, locales, and dlc_archives findings across synthetic ETS2 1.62 -> 1.63 + Ireland DLC + stripped-root HashFS v2 installs while keeping unchanged benign traffic-only DLCs noise-free and handling empty/identical/single-country edges cleanly"
    requirement: PATCH-01
    verification:
      - kind: integration
        ref: "tests/test_baseline_diff_refresh.py#test_diff_baseline_bundles_end_to_end_162_to_163_ireland_all_six_domains"
        status: pass
      - kind: unit
        ref: "tests/test_baseline_diff_refresh.py#test_diff_baseline_bundles_empty_identical_and_single_country_edge_cases"
        status: pass
      - kind: unit
        ref: "tests/test_baseline_diff_refresh.py#test_diff_baseline_bundles_speed_limits_and_fuel_boards_severity_matrix"
        status: pass
      - kind: unit
        ref: "tests/test_baseline_diff_refresh.py#test_diff_baseline_bundles_offline_dlc_manifest_fallback_and_benign_traffic_silence"
        status: pass
    human_judgment: false
  - id: D3
    description: "Float tolerance adjacency (rel_tol=1e-5, abs_tol=1e-5) and version boundary transitions (patch/build INFO vs major.minor ACTION_REQUIRED vs application BREAKING) verified at boundary thresholds"
    requirement: PATCH-01
    verification:
      - kind: unit
        ref: "tests/test_baseline_diff_refresh.py#test_diff_baseline_bundles_float_tolerance_and_version_boundary_adjacency"
        status: pass
    human_judgment: false
  - id: D4
    description: "Deterministic finding ordering by (severity_rank, domain, target, code) regardless of input permutation and byte-identical LF-only render_baseline_diff_markdown() with escaped Markdown table cells, empty-diff copy, extra_sections support, and zero timestamps or host paths"
    requirement: PATCH-01
    verification:
      - kind: unit
        ref: "tests/test_baseline_diff_refresh.py#test_diff_baseline_bundles_deterministic_ordering_and_markdown_rendering"
        status: pass
    human_judgment: false

# Metrics
duration: 9min
completed: 2026-12-13
status: complete
---

# Phase 11 Plan 03: Pure 6-Domain Semantic Diff Engine & Synthetic `1.63` + Ireland Fixtures Summary

**Pure bottom-of-DAG `load_baseline_bundle()`, 6-domain `diff_baseline_bundles()`, strict frozen Pydantic v2 diff DTOs, deterministic LF-only `render_baseline_diff_markdown()`, and reusable offline synthetic ETS2 `1.62`/`1.63` + Ireland DLC + stripped-root HashFS v2 test fixtures (`95%` module line coverage).**

## Performance

- **Duration:** 9 min
- **Started:** 2026-12-13T15:24:55Z
- **Completed:** 2026-12-13T15:33:36Z
- **Tasks:** 2 (1 tracer TDD + 1 auto TDD)
- **Files created:** 2 (`src/ets2_realism/baseline/diff.py`, `tests/test_baseline_diff_refresh.py`)

## Accomplishments

- Implemented `load_baseline_bundle()` in `src/ets2_realism/baseline/diff.py` validating directory/file existence for all 5 `REQUIRED_BASELINE_FILES`, rejecting UTF-8 BOM (`\xef\xbb\xbf`) and CR/CRLF (`\r`), deserializing all 5 strict Pydantic models, and verifying SHA-256 digests of every payload file against `manifest.file_sha256s` (mitigating `T-11-06`).
- Implemented strict frozen Pydantic v2 DTOs (`DriftFinding`, `BaselineDiffSummary`, `BaselineDiffReport` with `has_drift` and `has_actionable_drift` properties) and `diff_baseline_bundles()` comparing all 6 ETS2 archive domains (`version`, `countries`, `speed_limits`, `fuel_boards`, `locales`, `dlc_archives`) with `math.isclose(..., rel_tol=1e-5, abs_tol=1e-5)` float tolerance, dual live-probe / offline `manifest_fallback` DLC classification, and deterministic `(severity_rank, domain, target, code, summary)` sorting.
- Implemented `_escape_md_cell()` and `render_baseline_diff_markdown()` producing byte-identical LF-only Markdown reports with zero volatile timestamps or host paths, escaped `|` and newline characters, `"No drift detected."` empty-report copy, and `extra_sections` support for Plan `11-05` (mitigating `T-11-07`).
- Built reusable offline synthetic HashFS v2 archive builders (`_encode_v2_dir_listing`, `_build_hashfs_v2`, `_create_synthetic_162_install`, `_create_synthetic_163_ireland_install`) and 7 comprehensive unit/integration tests (`1,463` lines) in `tests/test_baseline_diff_refresh.py`, achieving `95%` line coverage on `src/ets2_realism/baseline/diff.py`.
- Verified zero upward imports, zero `print()`/`logging`/`enum.Enum` usage in `src/ets2_realism/baseline/diff.py`, and zero changes to `pyproject.toml` or `uv.lock`.

## TDD Gate Compliance

| Task | RED Commit | RED Evidence (JUnit XML) | RED Failure Verified | GREEN Commit | GREEN Verification |
|------|------------|--------------------------|----------------------|--------------|--------------------|
| Task 1 (tracer) | `0e5047d` | `.gsd/tdd-evidence/11-03/task1-red.xml` (gitignored) | 3/3 failed cleanly with `ModuleNotFoundError: No module named 'ets2_realism.baseline.diff'` inside test bodies | `90b8c3c` | `ruff check`, `ruff format --check`, `basedpyright` (`0 errors`), `pytest tests/test_baseline_diff_refresh.py -m "not local_ets2"`: `3 passed in 15.54s` |
| Task 2 (auto) | `097dfc1` | `.gsd/tdd-evidence/11-03/task2-red.xml` (gitignored) | 1 failed (`ImportError: cannot import name 'render_baseline_diff_markdown'`), 3 edge tests verified diff engine behavior | `11d0678` | Repo-wide `ruff check`, `ruff format --check` (`156 files`), `basedpyright` (`0 errors`), `pytest tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py -m "not local_ets2"`: `44 passed, 2 deselected in 3.20s` (`95%` coverage on `diff.py`) |

No separate REFACTOR commit was required — both GREEN implementations were minimal, cleanly typed under strict `basedpyright`, and formatted cleanly under `ruff`.

## Task Commits

Each task was committed atomically following strict TDD (`test(11-03):` -> `feat(11-03):`):

1. **Task 1 (RED):** `0e5047d` — `test(11-03): add failing tests for baseline loader and 6-domain diff tracer`
2. **Task 1 (GREEN):** `90b8c3c` — `feat(11-03): implement baseline bundle loader and 6-domain semantic diff engine`
3. **Task 2 (RED):** `097dfc1` — `test(11-03): add failing tests for diff edge cases and deterministic markdown renderer`
4. **Task 2 (GREEN):** `11d0678` — `feat(11-03): implement deterministic markdown renderer and complete 6-domain diff edge coverage`

**Plan metadata:** committed separately in `docs(11-03): ...` after self-check.

## Files Created/Modified

- `src/ets2_realism/baseline/diff.py` - Pure bottom-of-DAG baseline bundle loader (`load_baseline_bundle`), strict frozen Pydantic v2 diff DTOs (`DriftFinding`, `BaselineDiffSummary`, `BaselineDiffReport`), 6-domain semantic diff engine (`diff_baseline_bundles`), and deterministic LF-only Markdown renderer (`render_baseline_diff_markdown`) with `RUF022`-sorted `__all__` (`11` exports).
- `tests/test_baseline_diff_refresh.py` - Reusable offline synthetic HashFS v2 ETS2 `1.62` and `1.63.0.0` + Ireland DLC + stripped-root `dlc_ireland.scs` builders and 7 unit/integration tests covering loader integrity, all 6 diff domains, float tolerance & version boundary adjacency, speed-limit & fuel-board severity matrices, offline DLC manifest fallback, live benign traffic silence, permutation-invariant deterministic ordering, and escaped LF-only Markdown rendering.

## Decisions Made

- Skipped emitting duplicate `speed_limits_country_added`/`speed_limits_country_removed` findings when the country slug is already reported as `country_added`/`country_removed` in `countries`, while still emitting `BREAKING` if a `speed_limits` entry appears or disappears for an existing country.
- Compared shared `lane_speed_class` entries by name so lane reordering emits a clean `BREAKING` `speed_limit_lane_order_changed` finding without noisy false-positive numeric diffs on shifted indices.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## Threat Mitigations Verified

- **T-11-06 (Tampering — baseline bundle loader):** `load_baseline_bundle()` verifies directory and file presence for all 5 `REQUIRED_BASELINE_FILES`, rejects UTF-8 BOM and CR/CRLF prior to JSON decoding, validates all 5 Pydantic schemas, and checks payload SHA-256 digests against `manifest.file_sha256s`.
- **T-11-07 (Information Disclosure / Markdown injection):** `BaselineDiffReport` uses strict frozen Pydantic v2 models (`extra="forbid"`), omits all volatile timestamps and host filesystem paths, and escapes `|` and CR/LF characters via `_escape_md_cell()` in `render_baseline_diff_markdown()`.
- **T-11-SC (Supply chain):** `git diff pyproject.toml uv.lock` is empty (zero new PyPI dependencies).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `src/ets2_realism/baseline/diff.py` (`load_baseline_bundle`, `diff_baseline_bundles`, `render_baseline_diff_markdown`, and strict diff DTOs) and the reusable synthetic ETS2 `1.62` / `1.63` + Ireland DLC HashFS v2 fixtures in `tests/test_baseline_diff_refresh.py` are ready for immediate consumption by Plan `11-04` (`src/ets2_realism/baseline/refresh.py`, `src/ets2_realism/baseline/__init__.py`) and Plan `11-05` (`src/ets2_realism/cli/baseline_cmd.py`).
- No blockers or deferred issues.

## Self-Check: PASSED

- Verified created files exist on disk:
  - `FOUND: src/ets2_realism/baseline/diff.py`
  - `FOUND: tests/test_baseline_diff_refresh.py` (`1,463` lines >= `350`)
- Verified all 4 TDD commits are ancestors of `HEAD` (`11d0678428ba78c483a986ea4b5e95d9500c260f`):
  - `FOUND: 0e5047d`
  - `FOUND: 90b8c3c`
  - `FOUND: 097dfc1`
  - `FOUND: 11d0678`
- Verified AST import check on `src/ets2_realism/baseline/diff.py`: zero upward imports, `has_print=False`, `has_logging=False`, `has_enum=False`.
- Verified RED JUnit XML evidence exists under gitignored `.gsd/tdd-evidence/11-03/` (`task1-red.xml`, `task2-red.xml`) and zero untracked `.gsd/` files appear in `git status --short`.
- Verified `git diff pyproject.toml uv.lock` is empty.

---
*Phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli*
*Completed: 2026-12-13*
