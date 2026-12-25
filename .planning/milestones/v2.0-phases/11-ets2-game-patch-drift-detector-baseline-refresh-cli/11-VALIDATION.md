---
phase: "11"
slug: "ets2-game-patch-drift-detector-baseline-refresh-cli"
status: complete
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-13"
audited: "2026-12-13"
---

# Phase 11 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | `pytest 9.2.0` + `pytest-cov` (`core = "sysmon"`, `branch = false`, `--cov-fail-under=85`) |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`, `[tool.coverage.*]`) |
| **Quick run command** | `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py tests/test_docs_sync.py -m "not live_network and not local_ets2 and not local_promods"` |
| **Full suite command** | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` |
| **Estimated runtime** | ~38 seconds (quick incl. unmocked Summer+Winter `--verify-build`) / ~75–120 seconds (7-suite & full offline suite) |

---

## Sampling Rate

- **After every task commit:** Run `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py tests/test_docs_sync.py -m "not live_network and not local_ets2 and not local_promods"`
- **After every plan wave:** Add `tests/test_validate_invariants.py` and `tests/test_wheel_packaging.py`
- **Before `/gsd-verify-work`:** Full suite must be green + `ets2-realism audit taint`
- **Max feedback latency:** 45 seconds (quick) / 120 seconds (full suite)

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 11-01-01 | 01 | 1 | PATCH-04 | T-11-01 | `probe_dlc_archives()` discovers stripped-root HashFS v2 `dlc_*.scs` payloads (incl. 3-part `def/country/<slug>.sii`), keeps benign traffic files non-actionable, and propagates `ProtectedPayloadError`/`UnsupportedCompressionError`/`ValueError` | unit (TDD tracer) | `uv run --offline python -u -m pytest -q tests/test_baseline_extractor.py tests/test_baseline_contracts.py -m "not local_ets2"` | ✅ (`tests/test_baseline_extractor.py`, `tests/test_baseline_contracts.py`) | ✅ green |
| 11-01-02 | 01 | 1 | PATCH-03 | T-11-02, T-11-03 | `assert_safe_baseline_out_dir()` blocks `_ets2_realism_data` (incl. `MultiplexedPath`)/`site-packages`/`dist-packages`/`ets2_realism` before `write_baseline_bundle()` writes and `extract_baseline()` blocks `raw_cache_dir` anywhere inside any `ets2-country-realism` checkout (`find_repo_root()`) | unit (TDD) | `uv run --offline ruff check src/ets2_realism/baseline/extractor.py tests/test_baseline_extractor.py && uv run --offline ruff format --check src/ets2_realism/baseline/extractor.py tests/test_baseline_extractor.py && uv run --offline basedpyright src/ets2_realism/baseline/extractor.py tests/test_baseline_extractor.py && uv run --offline python -u -m pytest -q tests/test_baseline_extractor.py tests/test_baseline_contracts.py -m "not local_ets2"` | ✅ (`tests/test_baseline_extractor.py`, `tests/test_baseline_contracts.py`) | ✅ green |
| 11-02-01 | 02 | 1 | PATCH-02, PATCH-04 | T-11-04 | `validate/invariants.py` checks `leftside_traffic`/`imperial_units` against `BaselineCountry` parity (supporting Ireland), emits version-neutral diagnostics, and `validate/__init__.py` publicly re-exports `EXPECTED_CORE_COUNTRY_SLUGS` | unit (TDD tracer) | `uv run --offline ruff check src/ets2_realism/validate/invariants.py src/ets2_realism/validate/__init__.py tests/test_validate_invariants.py && uv run --offline basedpyright src/ets2_realism/validate/invariants.py src/ets2_realism/validate/__init__.py tests/test_validate_invariants.py && uv run --offline python -u -m pytest -q tests/test_validate_invariants.py -k "expected_core_country_slugs or baseline_driven_leftside or version_neutral" -m "not local_ets2"` | ✅ (`tests/test_validate_invariants.py`) | ✅ green |
| 11-02-02 | 02 | 1 | PATCH-04 | T-11-05 | Shared `_violates_iceland_axle_floor()` enforces non-downgrade 5-axle 60t floor (`ETS2R-INV-ICELAND`) in both Core and ProMods validators while accepting `1.63+` axle upgrades | unit (TDD) | `uv run --offline ruff check src/ets2_realism/validate/invariants.py src/ets2_realism/validate/__init__.py tests/test_validate_invariants.py && uv run --offline ruff format --check src/ets2_realism/validate/invariants.py src/ets2_realism/validate/__init__.py tests/test_validate_invariants.py && uv run --offline basedpyright src/ets2_realism/validate/invariants.py src/ets2_realism/validate/__init__.py tests/test_validate_invariants.py && uv run --offline python -u -m pytest -q tests/test_validate_invariants.py tests/test_validate_workshop.py tests/test_cli_scaffold.py -m "not local_ets2"` | ✅ (`tests/test_validate_invariants.py`, `tests/test_validate_workshop.py`, `tests/test_cli_scaffold.py`) | ✅ green |
| 11-03-01 | 03 | 2 | PATCH-01 | T-11-06 | `load_baseline_bundle()` rejects missing files, BOM, CRLF, missing `file_sha256s` keys, and payload SHA-256 mismatches; bottom-of-DAG `diff_baseline_bundles()` diffs all 6 domains across synthetic `1.62 -> 1.63` + Ireland DLC installs | unit (TDD tracer) | `uv run --offline ruff check src/ets2_realism/baseline/diff.py tests/test_baseline_diff_refresh.py && uv run --offline basedpyright src/ets2_realism/baseline/diff.py tests/test_baseline_diff_refresh.py && uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py -m "not local_ets2"` | ✅ (`tests/test_baseline_diff_refresh.py`) | ✅ green |
| 11-03-02 | 03 | 2 | PATCH-01 | T-11-07 | `render_baseline_diff_markdown()` emits deterministic LF-only Markdown with escaped cells and zero timestamps/host paths; full adjacency, severity-matrix (incl. `slow_road` `ACTION_REQUIRED`), manifest-fallback, and ordering edges covered | unit (TDD) | `uv run --offline ruff check src/ets2_realism/baseline/diff.py tests/test_baseline_diff_refresh.py && uv run --offline ruff format --check src/ets2_realism/baseline/diff.py tests/test_baseline_diff_refresh.py && uv run --offline basedpyright src/ets2_realism/baseline/diff.py tests/test_baseline_diff_refresh.py && uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py -m "not local_ets2"` | ✅ (`tests/test_baseline_diff_refresh.py`) | ✅ green |
| 11-04-01 | 04 | 3 | PATCH-03 | T-11-08, T-11-10 | `resolve_refresh_out_dir()` resolves exclusively via `find_repo_root() / DEFAULT_BASELINE_REL` with `assert_safe_baseline_out_dir()` and fail-fast regular-file rejection; `refresh_baseline_bundle()` handles non-blocking `BREAKING` update, idempotent `noop`, and fresh bootstrap | unit (TDD tracer) | `uv run --offline ruff check src/ets2_realism/baseline/refresh.py tests/test_baseline_diff_refresh.py && uv run --offline basedpyright src/ets2_realism/baseline/refresh.py tests/test_baseline_diff_refresh.py && uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py -m "not local_ets2"` | ✅ (`tests/test_baseline_diff_refresh.py`) | ✅ green |
| 11-04-02 | 04 | 3 | PATCH-03 | T-11-09, T-11-10 | Sibling-staged atomic refresh runs pre-commit `verify_baseline_bundle()` & transactional `verify_build_fn`, swaps `manifest.json` last via `os.replace()`, cleans up in `finally:`, and `baseline/__init__.py` exports all 37 `RUF022`-sorted symbols | unit (TDD) | `uv run --offline ruff check src/ets2_realism/baseline/refresh.py src/ets2_realism/baseline/__init__.py tests/test_baseline_diff_refresh.py && uv run --offline ruff format --check src/ets2_realism/baseline/refresh.py src/ets2_realism/baseline/__init__.py tests/test_baseline_diff_refresh.py && uv run --offline basedpyright src/ets2_realism/baseline/refresh.py src/ets2_realism/baseline/__init__.py tests/test_baseline_diff_refresh.py && uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py -m "not local_ets2"` | ✅ (`tests/test_baseline_diff_refresh.py`) | ✅ green |
| 11-05-01 | 05 | 4 | PATCH-01, PATCH-02, PATCH-03, PATCH-04 | T-11-11, T-11-12, T-11-13 | `cli/baseline_cmd.py` wires `baseline diff` & `baseline refresh`, exhaustive 5-point readiness checklist (with longest-first host-path sanitization), atomic `--markdown`, transactional `--verify-build`, and `docs/CLI_REFERENCE.md` parser parity | CLI integration (tracer) | `uv run --offline ruff check src/ets2_realism/cli/baseline_cmd.py tests/test_baseline_diff_refresh.py && uv run --offline basedpyright src/ets2_realism/cli/baseline_cmd.py tests/test_baseline_diff_refresh.py && uv run --offline python -u -m pytest -q tests/test_docs_sync.py tests/test_baseline_diff_refresh.py -m "not local_ets2"` | ✅ (`tests/test_docs_sync.py`, `tests/test_baseline_diff_refresh.py`) | ✅ green |
| 11-05-02 | 05 | 4 | PATCH-02, PATCH-04 | T-11-14 | `tests/test_cli_scaffold.py` permanently locks `baseline/` AST DAG wall (`normalize`..`audit`, `cli`, `httpx`, `openpyxl`) and `baseline diff` `cli_pkg.resolve_bundled_path` monkeypatch seam | contract | `uv run --offline ruff check tests/test_cli_scaffold.py && uv run --offline ruff format --check tests/test_cli_scaffold.py && uv run --offline basedpyright tests/test_cli_scaffold.py && uv run --offline python -u -m pytest -q tests/test_cli_scaffold.py` | ✅ (`tests/test_cli_scaffold.py`) | ✅ green |
| 11-05-03 | 05 | 4 | PATCH-01, PATCH-02, PATCH-03, PATCH-04 | T-11-11, T-11-12, T-11-13, T-11-14 | Full synthetic `1.63` + Ireland DLC E2E CLI regression suite (exit `0`/`1`/`2`, exhaustive `--check-registry`, real unmocked `--verify-build`, opt-in `@pytest.mark.local_ets2`), wheel packaging, and `audit taint` gate | E2E integration + contract | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_validate_invariants.py tests/test_cli_scaffold.py tests/test_docs_sync.py tests/test_wheel_packaging.py -m "not live_network and not local_ets2 and not local_promods" && uv run --offline ets2-realism audit taint` | ✅ (`tests/test_baseline_diff_refresh.py`, `tests/test_wheel_packaging.py`) | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/test_baseline_diff_refresh.py` — offline regression suite covering `PATCH-01`, `PATCH-02`, `PATCH-03`, and `PATCH-04` (synthetic ETS2 `1.63.0.0` + Ireland DLC + stripped-root HashFS v2 `dlc_ireland.scs` + benign `dlc_traffic_only.scs` + unmapped `gas_ie_hvo.sii` + protected/unsupported DLC error propagation + atomic refresh/rollback + site-packages/`repo_root` guards + opt-in `@pytest.mark.local_ets2` smoke test).
- [x] Extend `tests/test_cli_scaffold.py:test_phase5_ast_dag_isolation_walls` — add `"baseline": frozenset({"normalize", "registry", "fetch", "package", "validate", "merge", "publish", "audit", "cli"})` to `wall_specs` (plus universal top-of-DAG `cli/` wall).

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live Steam ETS2 `1.62+` install smoke check (`ets2-realism baseline diff --check-registry`) | PATCH-01, PATCH-02, PATCH-04 | Copyrighted SCS `.scs` game archives cannot be shipped in CI; automated tests cover synthetic HashFS v2 equivalents offline. | Locally with ETS2 installed, run `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py -m local_ets2` and `uv run --offline ets2-realism baseline diff --check-registry`. |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 45s (quick) / 120s (full)
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved

---

## Validation Audit

**Audited:** 2026-12-13 (post-review-fix, after all 8 findings in `11-REVIEW-FIX.md`: `WR-01`–`WR-05`, `IN-01`–`IN-03`)
**Outcome:** All 4 Phase 11 requirements (`PATCH-01`, `PATCH-02`, `PATCH-03`, `PATCH-04`) and all 11 Per-Task Verification Map rows are **COVERED** with green automated behavioral tests. **0 remaining Nyquist gaps.**

### Verified Post-Review-Fix Execution Evidence

| Check | Command | Result |
|-------|---------|--------|
| Quick offline Phase 11 suite (5 test files) | `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py tests/test_docs_sync.py -m "not live_network and not local_ets2 and not local_promods"` | **75 passed, 3 deselected in 38.44s** |
| Phase 11 invariant regression tests | `uv run --offline python -u -m pytest -q tests/test_validate_invariants.py -k "expected_core_country_slugs or baseline_driven_leftside or version_neutral or iceland_axle_non_downgrade_floor" -m "not local_ets2"` | **4 passed, 15 deselected in 0.05s** |
| Static lint, format, strict type-check & license taint | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline ets2-realism audit taint` | **PASSED** (`All checks passed!`, `157 files already formatted`, `0 errors, 0 warnings, 0 notes`, `files_scanned=233, violations=0`) |
| 7-suite post-review-fix gate (`11-VERIFICATION.md`) | Includes `tests/test_validate_invariants.py` (19 tests) + `tests/test_wheel_packaging.py` (3 tests) | **97 passed, 3 deselected** (`covered_digest` unchanged; `src/` and `tests/` untouched during audit) |

### Requirement Coverage Summary

| Requirement | Status | Key Automated Behavioral Tests |
|-------------|--------|--------------------------------|
| `PATCH-01` | COVERED | `test_load_baseline_bundle_reads_valid_bundle_and_rejects_corrupt_or_non_lf_inputs` (incl. `WR-01`), `test_diff_baseline_bundles_end_to_end_162_to_163_ireland_all_six_domains`, `test_diff_baseline_bundles_float_tolerance_and_version_boundary_adjacency`, `test_diff_baseline_bundles_speed_limits_and_fuel_boards_severity_matrix`, `test_diff_baseline_bundles_slow_road_numeric_drift_is_action_required` (`WR-03`), `test_diff_baseline_bundles_offline_dlc_manifest_fallback_and_benign_traffic_silence`, `test_diff_baseline_bundles_deterministic_ordering_and_markdown_rendering`, `test_cli_baseline_diff_live_json_markdown_and_fail_on_drift_exit_codes`, `test_cli_baseline_diff_candidate_baseline_dir_offline_and_mutual_exclusion` |
| `PATCH-02` | COVERED | `test_expected_core_country_slugs_public_reexport_and_parity`, `test_cli_baseline_diff_check_registry_exhaustive_five_point_checklist`, `test_sanitize_host_paths_longest_first_posix_and_mappings_parent` (`WR-02`), `test_cli_resolve_bundled_path_monkeypatch_seam_is_live` (checks #6–#7) |
| `PATCH-03` | COVERED | `test_assert_safe_baseline_out_dir_and_write_baseline_bundle_guards` (incl. `IN-01`), `test_extract_baseline_raw_cache_dir_rejects_anywhere_in_repo_root` (incl. `WR-05`), `test_resolve_refresh_out_dir_default_checkout_outside_fail_fast_and_safe_guards` (incl. `IN-03`), `test_refresh_baseline_bundle_end_to_end_update_and_idempotent_noop`, `test_refresh_baseline_bundle_fresh_explicit_bootstrap`, `test_refresh_baseline_bundle_dry_run_and_transactional_verify_build_callback`, `test_refresh_baseline_bundle_commit_order_manifest_last_and_cleanup_on_mid_commit_error`, `test_refresh_baseline_bundle_rejects_pre_and_post_commit_verification_errors`, `test_baseline_package_public_barrel_exports_and_zero_upward_imports`, `test_cli_baseline_refresh_dry_run_update_noop_guards_and_automatic_checklist`, `test_cli_baseline_refresh_transactional_verify_build_pass_dry_run_and_abort` |
| `PATCH-04` | COVERED | `test_probe_dlc_archives_stripped_root_classifies_payloads_and_ignores_benign_traffic`, `test_probe_dlc_archives_detects_three_part_country_sii_fragments` (`WR-04`), `test_probe_dlc_archives_empty_install_and_empty_archive_edge_cases`, `test_probe_dlc_archives_propagates_protected_unsupported_and_corrupt_errors`, `test_baseline_driven_leftside_and_imperial_parity_supports_ireland_and_rejects_mismatches`, `test_version_neutral_invariant_diagnostics_core_and_promods`, `test_iceland_axle_non_downgrade_floor_core_and_promods`, `test_phase5_ast_dag_isolation_walls`, `test_cli_reference_matches_live_build_parser_version_commands_and_options`, `test_local_ets2_baseline_diff_smoke` (`@pytest.mark.local_ets2`) |
