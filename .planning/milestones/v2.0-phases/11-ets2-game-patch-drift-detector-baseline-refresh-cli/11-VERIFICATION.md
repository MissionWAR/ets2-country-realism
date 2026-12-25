---
phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli
verified: 2026-12-13T17:01:00Z
status: passed
score: 12/12 must-haves verified
covered_files:
  - docs/CLI_REFERENCE.md
  - src/ets2_realism/baseline/__init__.py
  - src/ets2_realism/baseline/diff.py
  - src/ets2_realism/baseline/extractor.py
  - src/ets2_realism/baseline/refresh.py
  - src/ets2_realism/cli/baseline_cmd.py
  - src/ets2_realism/validate/__init__.py
  - src/ets2_realism/validate/invariants.py
  - tests/test_baseline_diff_refresh.py
  - tests/test_baseline_extractor.py
  - tests/test_cli_scaffold.py
  - tests/test_validate_invariants.py
covered_digest: "v4:sha256:5230e5e0b35ec448978b06dd7588406cea7334101f504b75f282955efd10bfa2"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 11: ETS2 Game-Patch Drift Detector & Baseline Refresh CLI Verification Report

**Phase Goal:** Maintainer can inspect ETS2 `1.63+` and map-DLC archive drift across all 6 domains, check downstream registry/totem readiness, and atomically refresh clean-room JSON baselines with hardened repo/site-packages guards and baseline-driven country validation.
**Verified:** 2026-12-13T17:01:00Z
**Status:** passed
**Re-verification:** Yes — refreshed after all 8 deep code-review fixes (`7b945be`–`d1b06a3`; `WR-01`–`WR-05`, `IN-01`–`IN-03`)

## Goal Achievement

### Observable Truths

All 4 ROADMAP Success Criteria and all plan-level must-haves across Plans `11-01` through `11-05` were verified directly against source files and live offline test execution (not SUMMARY.md claims):

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | **ROADMAP SC-1 (`PATCH-01`):** Maintainer can run read-only `ets2-realism baseline diff` against an auto-discovered (`resolve_game_dir()`) or explicit ETS2 Steam install (or offline `--candidate-baseline-dir`, mutually exclusive exit `1`) to inspect all 6 archive domains (`version`, `countries`, `speed_limits`, `fuel_boards`, `locales`, `dlc_archives`) with `BREAKING`/`ACTION_REQUIRED`/`INFO` severity, `--json`, atomic LF-only `--markdown`, and `--fail-on-drift` exit code `2` (ignoring `INFO`-only drift). | ✓ VERIFIED | Verified `src/ets2_realism/baseline/diff.py` (`load_baseline_bundle`, `diff_baseline_bundles`, `render_baseline_diff_markdown`) and `src/ets2_realism/cli/baseline_cmd.py` (`_handle_baseline_diff`, lines 597–680). Live behavioral CLI spot-check against committed `data/baselines/ets2_1.62_def` exited `0` with structured JSON across all 6 domains; `test_cli_baseline_diff_live_json_markdown_and_fail_on_drift_exit_codes` and `test_cli_baseline_diff_candidate_baseline_dir_offline_and_mutual_exclusion` PASSED. |
| 2 | **ROADMAP SC-2 (`PATCH-02`):** Maintainer can run `ets2-realism baseline diff --check-registry` (opt-in on `diff`, automatic on `refresh`) to cross-check an extracted ETS2 install against `data/mappings/ets2_countries.json`, `data/laws/countries/`, `normalize/totem_catalog.py` board mappings, `paths.py` (`DEFAULT_BASELINE_REL` + 5-file migration checklist), and `validate.EXPECTED_CORE_COUNTRY_SLUGS`, exhaustively reporting all unmapped `gas_*` boards, spacer anomalies, new DLC countries, and `baseline_game_version` drift via `cli_pkg.resolve_bundled_path` and `cli_pkg.validate_law_registry`. | ✓ VERIFIED | Verified `_run_registry_readiness_check()` in `src/ets2_realism/cli/baseline_cmd.py` (lines 128–372) uses `cli_pkg.resolve_bundled_path`, short-lived `tempfile.TemporaryDirectory` adapter with `_sanitize_host_paths()` for `cli_pkg.validate_law_registry()`, per-board `classify_fuel_board()` without fail-fast truncation, and public `validate.EXPECTED_CORE_COUNTRY_SLUGS`. Verified by `test_cli_baseline_diff_check_registry_exhaustive_five_point_checklist` (reporting `gas_ie_hvo`, `gas_ie_adblue`, and `gas_empty` in one run) and `test_cli_resolve_bundled_path_monkeypatch_seam_is_live` checks #6–#7 (PASSED). |
| 3 | **ROADMAP SC-3 (`PATCH-03`):** Maintainer can run atomic `ets2-realism baseline refresh` (strictly omitting `--raw-cache-dir`, supporting `--dry-run`, transactional pre-commit `--verify-build` Summer/Winter compile + Offline SCS Workshop Validator smoke check, and `--json`) to update clean-room JSON baselines with `verify_baseline_bundle()` SHA-256 checks, `manifest.json`-last `os.replace()`, idempotent `noop`, and guards blocking `_ets2_realism_data` / `site-packages` / `dist-packages` / `ets2_realism` package tree or `--raw-cache-dir` anywhere inside `find_repo_root()`. | ✓ VERIFIED | Verified `src/ets2_realism/baseline/refresh.py` (`resolve_refresh_out_dir`, `refresh_baseline_bundle`), `src/ets2_realism/baseline/extractor.py` (`assert_safe_baseline_out_dir`, `write_baseline_bundle`, widened `raw_cache_dir` check lines 366–373), and `src/ets2_realism/cli/baseline_cmd.py` (`_run_verify_build_smoke`, `_handle_baseline_refresh`, parser lines 828–864). Verified by `test_refresh_baseline_bundle_*` (7 unit/integration tests), `test_assert_safe_baseline_out_dir_and_write_baseline_bundle_guards`, `test_extract_baseline_raw_cache_dir_rejects_anywhere_in_repo_root`, and `test_cli_baseline_refresh_transactional_verify_build_pass_dry_run_and_abort` (real unmocked Summer+Winter build/validator pass, dry-run, and byte-identical abort rollback — PASSED). |
| 4 | **ROADMAP SC-4 (`PATCH-04`):** `validate/invariants.py` checks `leftside_traffic` and `imperial_units` against extracted `BaselineCountry` metadata (zero hardcoded `slug == "uk"`), enforces a non-downgrade Iceland 5-axle 60t floor in Core & ProMods with version-neutral diagnostics, `baseline/extractor.py` probes stripped-root HashFS v2 `dlc_*.scs` payloads (`def/country/`, `def/sign/board/`, `locale/`), and synthetic ETS2 `1.63` + Ireland DLC regression tests pass offline. | ✓ VERIFIED | Verified `src/ets2_realism/validate/invariants.py` (lines 101–105, 178–193, 247, 1087; zero `slug == "uk"` and zero `"1.62"` literals remaining), `src/ets2_realism/baseline/extractor.py` (`DLC_PROBE_SEEDED_PREFIXES`, `DlcArchiveProbe`, `probe_dlc_archives`), and passing tests `test_baseline_driven_leftside_and_imperial_parity_supports_ireland_and_rejects_mismatches`, `test_iceland_axle_non_downgrade_floor_core_and_promods`, `test_version_neutral_invariant_diagnostics_core_and_promods`, and `test_probe_dlc_archives_*` (PASSED). |
| 5 | `probe_dlc_archives()` escalates fatal DLC archive errors (`ProtectedPayloadError` on `ProtectedArchiveStub`, `aem_protected`, `encrypted_zip`, `three_nk_obfuscated`; `UnsupportedCompressionError` on `unsupported_compression`; `ValueError` on `corrupt_archive`) while ignoring benign `unsupported_metadata` and keeping traffic-only DLCs non-actionable (`has_pipeline_payload == False`) and `_audit_dlc_archives()` schema-v1 byte-compatible. | ✓ VERIFIED | Verified `_assert_readable_dlc_archive()` (lines 193–213) invoked after open, `list_paths()`, and fuel-board `read_bytes()`, and `_audit_dlc_archives()` (lines 307–311). Verified by `test_probe_dlc_archives_propagates_protected_unsupported_and_corrupt_errors`, `test_probe_dlc_archives_empty_install_and_empty_archive_edge_cases`, and `tests/test_baseline_contracts.py` (6/6 PASSED). |
| 6 | `load_baseline_bundle()` validates all 5 `REQUIRED_BASELINE_FILES`, rejects missing dirs/files, UTF-8 BOM, CR/CRLF, schema errors, and payload SHA-256 mismatches against `manifest.file_sha256s`. | ✓ VERIFIED | Verified `src/ets2_realism/baseline/diff.py` lines 219–266 and `test_load_baseline_bundle_reads_valid_bundle_and_rejects_corrupt_or_non_lf_inputs` (PASSED). |
| 7 | `diff_baseline_bundles()` honors float tolerances (`rel_tol=1e-5, abs_tol=1e-5`), version boundaries (`patch`=INFO, `major.minor`=ACTION_REQUIRED, `application`=BREAKING), full speed-limit/fuel-board severity matrices, offline `manifest_fallback` vs live `live_probes`, permutation-invariant deterministic sorting, and byte-identical escaped LF-only Markdown with zero timestamps/host paths. | ✓ VERIFIED | Verified `src/ets2_realism/baseline/diff.py` lines 269–1287 and passing tests `test_diff_baseline_bundles_float_tolerance_and_version_boundary_adjacency`, `test_diff_baseline_bundles_speed_limits_and_fuel_boards_severity_matrix`, `test_diff_baseline_bundles_offline_dlc_manifest_fallback_and_benign_traffic_silence`, and `test_diff_baseline_bundles_deterministic_ordering_and_markdown_rendering` (PASSED). |
| 8 | `resolve_refresh_out_dir()` resolves omitted `--out-dir` exclusively via `find_repo_root() / DEFAULT_BASELINE_REL` (failing fast outside a checkout) and `refresh_baseline_bundle()` handles fresh nested bootstrap, non-blocking `BREAKING` refresh, idempotent `noop` (0 `os.replace()` calls), pre/post-commit verification errors, and unconditional `finally:` staging cleanup. | ✓ VERIFIED | Verified `src/ets2_realism/baseline/refresh.py` lines 71–200 and passing tests `test_refresh_baseline_bundle_end_to_end_update_and_idempotent_noop`, `test_refresh_baseline_bundle_fresh_explicit_bootstrap`, `test_resolve_refresh_out_dir_default_checkout_outside_fail_fast_and_safe_guards`, `test_refresh_baseline_bundle_commit_order_manifest_last_and_cleanup_on_mid_commit_error`, and `test_refresh_baseline_bundle_rejects_pre_and_post_commit_verification_errors` (PASSED). |
| 9 | `ets2_realism.baseline.__init__` exports all 37 public symbols in `RUF022`-sorted `__all__`, and `ets2_realism.validate.__init__` publicly re-exports `EXPECTED_CORE_COUNTRY_SLUGS` in `RUF022`-sorted `__all__`. | ✓ VERIFIED | Verified `src/ets2_realism/baseline/__init__.py` (lines 51–89, 37 symbols) and `src/ets2_realism/validate/__init__.py` (line 40); verified by `test_baseline_package_public_barrel_exports_and_zero_upward_imports`, `test_expected_core_country_slugs_public_reexport_and_parity`, and `ruff check` (`0` errors). |
| 10 | Permanent `baseline/` AST DAG isolation wall is locked in `tests/test_cli_scaffold.py` forbidding `normalize`, `registry`, `fetch`, `package`, `validate`, `merge`, `publish`, `audit`, `cli`, `httpx`, and `openpyxl` across `src/ets2_realism/baseline/`, with zero `print()`/`logging`/`enum.Enum` in `baseline/` domain modules. | ✓ VERIFIED | Verified `tests/test_cli_scaffold.py` lines 703–715 (`"baseline"` in `wall_specs`), AST inspection confirming `print=False, logging=False, enum=False` across all 4 `baseline/*.py` files, and `test_phase5_ast_dag_isolation_walls` (PASSED). |
| 11 | `docs/CLI_REFERENCE.md` is 100% synchronized with live `build_parser()` (TOC, Exit Codes including exit `2` for `baseline diff --fail-on-drift`, Command Overview, and full `baseline diff` / `baseline refresh` sections). | ✓ VERIFIED | Verified `docs/CLI_REFERENCE.md` lines 13–16, 96, 105, 185–246 and `tests/test_docs_sync.py` (16/16 PASSED including `test_cli_reference_matches_live_build_parser_version_commands_and_options`). |
| 12 | Clean-room IP, wheel packaging, supply-chain (`uv.lock` / `pyproject.toml`), and committed `1.62` baseline integrity remain intact (`0` new PyPI dependencies, `0` license taint violations). | ✓ VERIFIED | Verified `git diff 766e0e0ded3a82071a5c3d8edd6fa4c9b434c44c..HEAD -- pyproject.toml uv.lock data/baselines/ets2_1.62_def` is empty, `ets2-realism audit taint` PASSED (`files_scanned=233, violations=0`), and `tests/test_wheel_packaging.py` (3/3 PASSED). |

**Score:** 12/12 truths verified (0 present, behavior-unverified)

### Prohibitions Verification

All 12 plan-level prohibitions across `11-01-PLAN.md`..`11-05-PLAN.md` have active code enforcement and passing behavioral tests:

| # | Req | Prohibition | Enforcement & Test Evidence | Status |
| --- | --- | --- | --- | --- |
| 1 | PATCH-03 | MUST NOT write raw copyrighted SCS `.sii`/`.sui` cache files anywhere inside repo checkout | `extractor.py:366-373` (`find_repo_root().resolve()`); `test_extract_baseline_raw_cache_dir_rejects_anywhere_in_repo_root` PASSED | ✓ VERIFIED |
| 2 | PATCH-04 | MUST NOT swallow `ProtectedArchiveStub`, `aem_protected`, `encrypted_zip`, `three_nk_obfuscated`, or `unsupported_compression` on `dlc_*.scs` | `extractor.py:193-213` (`_assert_readable_dlc_archive`); `test_probe_dlc_archives_propagates_protected_unsupported_and_corrupt_errors` PASSED | ✓ VERIFIED |
| 3 | PATCH-04 | MUST NOT hardcode `slug == "uk"` for `leftside_traffic`/`imperial_units` or require exact equality on Iceland `1.62` axles | `invariants.py:101-105,178-193,247,1087`; `test_baseline_driven_leftside_and_imperial_parity_supports_ireland_and_rejects_mismatches`, `test_iceland_axle_non_downgrade_floor_core_and_promods` PASSED | ✓ VERIFIED |
| 4 | PATCH-02 | MUST NOT introduce upward imports into `ets2_realism.validate` | `test_phase5_ast_dag_isolation_walls` PASSED | ✓ VERIFIED |
| 5 | PATCH-01 | MUST NOT import upward packages or call `print()`/`logging` in `baseline/diff.py` | Direct AST scan (`print=False, logging=False, enum=False`); `test_phase5_ast_dag_isolation_walls` PASSED | ✓ VERIFIED |
| 6 | PATCH-01 | MUST NOT emit volatile timestamps or host paths into `BaselineDiffReport` or Markdown | `diff.py:194-207,1227-1287`; `baseline_cmd.py:119-125`; `test_diff_baseline_bundles_deterministic_ordering_and_markdown_rendering`, `test_cli_baseline_diff_live_json_markdown_and_fail_on_drift_exit_codes` PASSED | ✓ VERIFIED |
| 7 | PATCH-03 | MUST NOT write baseline files into `_ets2_realism_data`/`site-packages`/`dist-packages`/`ets2_realism` or resolve default refresh via `resolve_bundled_path()` | `extractor.py:619-650`; `refresh.py:71-83`; `test_assert_safe_baseline_out_dir_and_write_baseline_bundle_guards`, `test_resolve_refresh_out_dir_default_checkout_outside_fail_fast_and_safe_guards` PASSED | ✓ VERIFIED |
| 8 | PATCH-03 | MUST NOT import upward packages in `baseline/refresh.py`/`__init__.py` or expose `raw_cache_dir` in `refresh_baseline_bundle()` | `refresh.py:86-94`; `test_baseline_package_public_barrel_exports_and_zero_upward_imports`, `test_phase5_ast_dag_isolation_walls` PASSED | ✓ VERIFIED |
| 9 | PATCH-01 | MUST NOT swallow `ProtectedPayloadError`/`UnsupportedCompressionError` in CLI or return exit `0` on `--fail-on-drift` with actionable/readiness issues | `baseline_cmd.py:658-680,712-720`; `test_cli_baseline_diff_live_json_markdown_and_fail_on_drift_exit_codes`, `test_cli_baseline_diff_check_registry_exhaustive_five_point_checklist` PASSED | ✓ VERIFIED |
| 10 | PATCH-02 | MUST NOT truncate unmapped fuel-board diagnostics at first `ValueError` or bypass `cli_pkg.resolve_bundled_path`/`validate_law_registry` | `baseline_cmd.py:135-138,250-268,287-315`; `test_cli_baseline_diff_check_registry_exhaustive_five_point_checklist`, `test_cli_resolve_bundled_path_monkeypatch_seam_is_live` PASSED | ✓ VERIFIED |
| 11 | PATCH-03 | MUST NOT expose `--raw-cache-dir` on `baseline refresh`, mutate `data/laws/`/`mappings/`/`site-packages`, or mutate `out_dir` when `--verify-build` fails | `baseline_cmd.py:828-864`; `test_cli_baseline_refresh_dry_run_update_noop_guards_and_automatic_checklist`, `test_cli_baseline_refresh_transactional_verify_build_pass_dry_run_and_abort` PASSED | ✓ VERIFIED |
| 12 | PATCH-04 | MUST NOT break `baseline/` AST wall or require live Steam archives in CI | `test_phase5_ast_dag_isolation_walls` PASSED; 94/94 offline tests pass with `-m "not live_network and not local_ets2 and not local_promods"` | ✓ VERIFIED |

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `src/ets2_realism/baseline/extractor.py` | `DLC_PROBE_SEEDED_PREFIXES`, `DlcArchiveProbe`, `probe_dlc_archives`, `assert_safe_baseline_out_dir`, full `repo_root` `raw_cache_dir` guard, schema-v1 `_audit_dlc_archives` | ✓ VERIFIED | 719 lines; 9 `RUF022`-sorted exports; wired into `diff.py`, `refresh.py`, `baseline/__init__.py`, `cli/baseline_cmd.py`. |
| `src/ets2_realism/baseline/diff.py` | `load_baseline_bundle`, 6-domain `diff_baseline_bundles`, `render_baseline_diff_markdown`, strict frozen Pydantic v2 DTOs | ✓ VERIFIED | 1,287 lines; 11 `RUF022`-sorted exports; zero upward imports; wired into `refresh.py`, `baseline/__init__.py`, `cli/baseline_cmd.py`. |
| `src/ets2_realism/baseline/refresh.py` | `resolve_refresh_out_dir`, `refresh_baseline_bundle`, `BaselineRefreshResult`, sibling staging, `manifest.json`-last `os.replace()` | ✓ VERIFIED | 200 lines; 6 `RUF022`-sorted exports; zero upward imports; wired into `baseline/__init__.py`, `cli/baseline_cmd.py`. |
| `src/ets2_realism/baseline/__init__.py` | Unified bottom-of-DAG barrel facade re-exporting all 37 public symbols | ✓ VERIFIED | 89 lines; exact 37 `RUF022`-sorted exports verified by unit test. |
| `src/ets2_realism/validate/invariants.py` | Baseline-driven `leftside_traffic`/`imperial_units`, `_violates_iceland_axle_floor()`, version-neutral diagnostics | ✓ VERIFIED | 1,209 lines; zero `slug == "uk"` and zero `"1.62"` strings; wired into Core, ProMods, and Combo validation. |
| `src/ets2_realism/validate/__init__.py` | Public re-export of `EXPECTED_CORE_COUNTRY_SLUGS` in `RUF022`-sorted `__all__` | ✓ VERIFIED | 63 lines; imported directly by `cli/baseline_cmd.py`. |
| `src/ets2_realism/cli/baseline_cmd.py` | `baseline diff` & `baseline refresh` CLI handlers, 5-point `RegistryReadinessReport`, `_run_verify_build_smoke()` | ✓ VERIFIED | 873 lines; 5 `RUF022`-sorted exports; registered in `build_parser()` via `register_baseline_parser()`. |
| `docs/CLI_REFERENCE.md` | Synced TOC, Exit Codes (`2`), Command Overview, `baseline diff` & `baseline refresh` sections | ✓ VERIFIED | 896 lines; UTF-8 no-BOM LF; 16/16 `tests/test_docs_sync.py` checks pass. |
| `tests/test_baseline_extractor.py` | Stripped-root DLC probing, error propagation, safe output guard, `repo_root` raw-cache tests | ✓ VERIFIED | 1,297 lines (>= 1,000); 13/13 offline tests pass. |
| `tests/test_validate_invariants.py` | Baseline-driven parity, Iceland non-downgrade floor, version-neutral copy, `EXPECTED_CORE_COUNTRY_SLUGS` tests | ✓ VERIFIED | 949 lines (>= 760); 19/19 tests pass. |
| `tests/test_cli_scaffold.py` | Permanent `"baseline"` AST DAG wall + `baseline diff` `cli_pkg.resolve_bundled_path` seam tests | ✓ VERIFIED | 836 lines; 18/18 tests pass. |
| `tests/test_baseline_diff_refresh.py` | Synthetic `1.63` + Ireland DLC + stripped-root HashFS v2 diff/refresh/CLI E2E suite + `@pytest.mark.local_ets2` smoke | ✓ VERIFIED | 2,661 lines (>= 950); 20/20 offline tests pass (`1` opt-in `local_ets2` cleanly deselected offline). |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `baseline/extractor.py` | `vfs/hashfs.py` & `paths.py` | `_open_archive_ctx(..., seeded_prefixes=DLC_PROBE_SEEDED_PREFIXES)`, `ProtectedArchiveStub`, `find_repo_root()` | ✓ WIRED | Verified lines 42–53, 193–242, 366–373, 619–656. |
| `baseline/diff.py` | `baseline/extractor.py` & `baseline/models.py` | `DlcArchiveProbe`, `BaselineBundle` + 5 schema models | ✓ WIRED | Verified lines 15–28, 219–266, 1005–1217. |
| `baseline/refresh.py` | `baseline/extractor.py`, `baseline/diff.py`, `paths.py` | `assert_safe_baseline_out_dir`, `extract_baseline`, `probe_dlc_archives`, `load_baseline_bundle`, `diff_baseline_bundles`, `find_repo_root`, `DEFAULT_BASELINE_REL` | ✓ WIRED | Verified lines 14–28, 71–200. |
| `validate/__init__.py` | `validate/workshop.py` | Re-exports `EXPECTED_CORE_COUNTRY_SLUGS` | ✓ WIRED | Verified lines 25, 40; identity check `is` passes. |
| `cli/baseline_cmd.py` | `baseline/__init__.py`, `cli/__init__.py`, `normalize/totem_catalog.py`, `validate/__init__.py`, `package/__init__.py` | Calls `diff_baseline_bundles`, `refresh_baseline_bundle`, `cli_pkg.resolve_bundled_path`, `cli_pkg.validate_law_registry`, `classify_fuel_board`, `EXPECTED_CORE_COUNTRY_SLUGS`, `build_core_edition`, `validate_workshop_package`, `validate_local_zip` | ✓ WIRED | Verified lines 16–53, 128–468, 597–865; all seams exercised in tests. |
| `docs/CLI_REFERENCE.md` | `tests/test_docs_sync.py` | Live `build_parser()` leaf command & long-flag parity | ✓ WIRED | `test_cli_reference_matches_live_build_parser_version_commands_and_options` PASSED. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| --- | --- | --- | --- | --- |
| `baseline/extractor.py` | `probes: list[DlcArchiveProbe]` | Real `HashFsV2Archive` / `ZipArchive` VFS walk + `exists()` + `read_bytes()` on `dlc_*.scs` | Yes — parses real binary archive entries | ✓ FLOWING |
| `baseline/diff.py` | `findings: list[DriftFinding]` | Loaded `BaselineBundle` JSON payloads (SHA-256 verified) vs live/candidate `BaselineBundle` + `dlc_probes` | Yes — real semantic field diffs across 6 domains | ✓ FLOWING |
| `baseline/refresh.py` | `result: BaselineRefreshResult` | Staged `write_baseline_bundle()` + `verify_baseline_bundle()` + `verify_build_fn(staging_dir)` + per-file `os.replace()` | Yes — real atomic filesystem commit & verification | ✓ FLOWING |
| `cli/baseline_cmd.py` | `readiness: RegistryReadinessReport` | Real `ets2_countries.json`, `data/laws/countries/`, `validate_law_registry()`, `classify_fuel_board()`, `DEFAULT_BASELINE_REL`, `EXPECTED_CORE_COUNTRY_SLUGS` | Yes — real 5-area cross-check against repo/bundled data | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Lint, format, strict type-check & license taint | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism audit taint` | `All checks passed!`, `157 files already formatted`, `0 errors, 0 warnings, 0 notes`, `License taint scan PASSED: files_scanned=233, violations=0` | ✓ PASS |
| Live CLI `baseline diff --check-registry --fail-on-drift --json` on committed `1.62` baseline | `uv run --offline ets2-realism baseline diff --baseline-dir data/baselines/ets2_1.62_def --candidate-baseline-dir data/baselines/ets2_1.62_def --check-registry --fail-on-drift --json` | Exit `0`, valid JSON with `total_findings: 0`, `issue_count: 0`, all 6 domains and 5 checked areas populated | ✓ PASS |
| Full Phase 11 + cross-cutting offline test suites (7 suites) | `uv run --offline python -u -m pytest -v tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_validate_invariants.py tests/test_cli_scaffold.py tests/test_docs_sync.py tests/test_wheel_packaging.py -m "not live_network and not local_ets2 and not local_promods"` | `94 passed, 3 deselected in 119.59s` | ✓ PASS |
| Supply-chain & committed baseline immutability | `git diff --stat 766e0e0ded3a82071a5c3d8edd6fa4c9b434c44c..HEAD -- pyproject.toml uv.lock data/baselines/ets2_1.62_def` | Empty diff (`0` changes) | ✓ PASS |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| `PATCH-01` | 11-03, 11-05 | Read-only 6-domain `ets2-realism baseline diff` (`resolve_game_dir()`, `--json`, `--fail-on-drift` exit `2`, `BREAKING`/`ACTION_REQUIRED`/`INFO`) | ✓ SATISFIED | `src/ets2_realism/baseline/diff.py`, `src/ets2_realism/cli/baseline_cmd.py`, 10+ passing tests in `tests/test_baseline_diff_refresh.py` |
| `PATCH-02` | 11-02, 11-05 | Deterministic `ets2-realism baseline diff --check-registry` across mappings, laws, totems, paths, and `validate.EXPECTED_CORE_COUNTRY_SLUGS` | ✓ SATISFIED | `src/ets2_realism/validate/__init__.py`, `src/ets2_realism/cli/baseline_cmd.py`, `test_cli_baseline_diff_check_registry_exhaustive_five_point_checklist`, `test_cli_resolve_bundled_path_monkeypatch_seam_is_live` |
| `PATCH-03` | 11-01, 11-04, 11-05 | Atomic `ets2-realism baseline refresh` (`--dry-run`, `--verify-build`, SHA-256 `verify_baseline_bundle()`, `_ets2_realism_data`/`site-packages` & `repo_root` guards) | ✓ SATISFIED | `src/ets2_realism/baseline/extractor.py`, `src/ets2_realism/baseline/refresh.py`, `src/ets2_realism/cli/baseline_cmd.py`, 9+ passing tests in `tests/test_baseline_extractor.py` & `tests/test_baseline_diff_refresh.py` |
| `PATCH-04` | 11-01, 11-02, 11-05 | Baseline-driven `leftside_traffic`/`imperial_units` (replacing `slug == "uk"`), stripped-root HashFS v2 `dlc_*.scs` probing, synthetic `1.63` + Ireland DLC regression tests | ✓ SATISFIED | `src/ets2_realism/validate/invariants.py`, `src/ets2_realism/baseline/extractor.py`, `tests/test_validate_invariants.py`, `tests/test_baseline_extractor.py`, `tests/test_baseline_diff_refresh.py` |

Orphaned requirements: **None** (all 4 Phase 11 requirements in `REQUIREMENTS.md` are claimed and satisfied).

### Anti-Patterns Found

None. Programmatic AST and regex scans across all 7 modified/created source modules under `src/ets2_realism/` found:
- `0` debt markers (`TBD`, `FIXME`, `XXX`)
- `0` cleanup warnings (`TODO`, `HACK`, `PLACEHOLDER`)
- `0` stub/placeholder handlers
- `0` `print()`, `logging`, or `enum.Enum` occurrences in `src/ets2_realism/baseline/`
- `0` remaining `"1.62"` or `slug == "uk"` hardcodings in `src/ets2_realism/validate/invariants.py`

### Optional Local Smoke Note (Informational — Not Blocking)

Per `REQUIREMENTS.md` (Out of Scope) and `11-VALIDATION.md`, copyrighted SCS `.scs` archives cannot ship in CI; all `PATCH-01`..`PATCH-04` must-haves are verified offline using synthetic HashFS v2 archives. Maintainers on a workstation with ETS2 installed may optionally run the opt-in local smoke test:
```bash
uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py -m local_ets2
```

### Post-Review-Fix Re-Verification (`2026-12-13T17:01:00Z`)

After fixing all 8 deep code-review findings (`11-REVIEW-FIX.md`, commits `7b945be`, `2c5264f`, `ac43074`, `f27f501`, `367a119`, `0b0843a`, `0acbc25`, `d1b06a3`), re-verification confirmed:
- `uv run --offline ruff check` (`All checks passed!`), `uv run --offline ruff format --check` (`157 files already formatted`), `uv run --offline basedpyright` (`0 errors, 0 warnings, 0 notes`), and `uv run --offline ets2-realism audit taint` (`files_scanned=233, violations=0`).
- Offline test suites (`test_baseline_diff_refresh.py`, `test_baseline_extractor.py`, `test_baseline_contracts.py`, `test_validate_invariants.py`, `test_cli_scaffold.py`, `test_docs_sync.py`, `test_wheel_packaging.py`): **97 passed, 3 deselected**.
- Refreshed canonical `covered_digest`: `v4:sha256:5230e5e0b35ec448978b06dd7588406cea7334101f504b75f282955efd10bfa2`.

### Gaps Summary

No gaps found. All 4 ROADMAP success criteria, all 12 observable truths, all 12 plan prohibitions, and all 4 Phase 11 requirements (`PATCH-01`..`PATCH-04`) are verified in the codebase with passing automated tests, strict type-checking, lint/format hygiene, standalone wheel packaging, AST DAG wall enforcement, and zero license-taint violations.

---

_Verified: 2026-12-13T16:27:30Z_
_Verifier: the agent (gsd-verifier)_
