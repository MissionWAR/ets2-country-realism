# Phase 9: Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture - Context

**Gathered:** 2026-12-02
**Status:** Ready for planning
**Scope:** Requirements `ARCH-01`, `ARCH-02`, `ARCH-03`, `ARCH-04`

<domain>
## Phase Boundary

Phase 9 decomposes the remaining monolithic v1.0 core modules into cohesive, maintainable units while preserving every public export and test monkeypatch seam, modernizes scaffold/AST/license contract tests, and establishes fast session-scoped test fixtures alongside Python 3.12 `sysmon` line-coverage configuration. Specifically, it delivers:
- **Validator Split (Single-Pass SII Parse) & 5-Stage `merge/compose.py` (`ARCH-01`):** Split `src/ets2_realism/validate/workshop.py` (`1,681` LOC) into `_manifest.py`, `_contents.py`, and facade `workshop.py` with unified single-pass `SiiDocument.parse()` + `doc.all_diagnostics` (using Phase 6's `SiiDocument.input_diagnostics`, `_validate_scan_hygiene()`, and `str | bytes | SiiDocument` domain parser overloads), and decompose `src/ets2_realism/merge/compose.py` (`647` LOC) into 5 typed internal stages while keeping all public exports and monkeypatch seams intact.
- **Modular `src/ets2_realism/cli/` Package (`ARCH-02`):** Replace `src/ets2_realism/cli.py` (`1,996` LOC) with `src/ets2_realism/cli/` (`__init__.py`, `_common.py`, and 9 per-domain `*_cmd.py` modules) where `cli/audit_cmd.py` is the sole repository importer of `ets2_realism.audit`, preserving `ets2_realism.cli:main`, `build_parser`, and all live-verified test monkeypatch seams (`run_price_fetch`, `validate_law_registry`, `resolve_bundled_path`).
- **Modernized `tests/test_cli_scaffold.py`, Dynamic AST Walls & GPL-Free Lockfile Gate (`ARCH-03`):** Remove brittle exact-subpackage and exact-version-pin assertions, dynamically enforce AST DAG isolation walls (including `paths.py` stdlib-only leaf, universal `audit/` quarantine, top-of-DAG `cli/` wall, and intra-`cli/` `audit_cmd.py`-only wall), and add an automated `uv.lock` GPL-free dependency gate.
- **Shared Session Fixtures & Python 3.12 `sysmon` Coverage Config (`ARCH-04`):** Introduce `tests/conftest.py` with read-only session-scoped fixtures guarded by teardown SHA-256 anti-mutation checks across all 8 heavy test modules (including a 76-file `session_minimal_workshop_summer` clone for `baseline_dir=None` negative SCS tests), and configure `[tool.coverage.*]` (`core = "sysmon"`, `branch = false`) in `pyproject.toml`.

Out of scope for Phase 9 (explicitly deferred to Phase 10):
- Adding `ets2-realism publish format-summary` (`publish/workflow_summary.py`) and `ets2-realism audit format-summary` (`audit/workflow_summary.py`) or modifying `.github/workflows/{phase-a-release,osm-speed-audit}.yml` (**Phase 10**, `CI-01`).
- Pinning GitHub Actions to 40-char commit SHAs across `.github/workflows/*.yml` or updating `test_ci_workflow_configuration()` / `test_publish_workflow.py` for SHA-pinning & zero-heredoc checks (**Phase 10**, `CI-02`).
- Wiring `COVERAGE_CORE=sysmon --cov=ets2_realism --cov-fail-under=85 --no-cov-on-fail` and the external-CWD wheel smoke test into `.github/workflows/ci.yml` (**Phase 10**, `CI-03`).
- Updating `README.md`, `CONTRIBUTING.md`, `docs/*.md`, and `.planning/config.json` (`"project_code": "ETS2R"`) (**Phase 10**, `CI-04`).
- Changing any CLI flag names, defaults, exit codes, snapshot schema (`schema_version: 1`), or SCS validation codes.

</domain>

<decisions>
## Implementation Decisions

### 1. Validator Decomposition & Single-Pass SII Parsing (`ARCH-01`)
- **D-01 — 3-Module Split of `src/ets2_realism/validate/workshop.py` (`_manifest.py`, `_contents.py`, facade `workshop.py`):**
  - Split `validate/workshop.py` into three cohesive modules inside `src/ets2_realism/validate/` while preserving Layer 8 AST isolation (zero imports from `package`, `merge`, `normalize`, `fetch`, `publish`, `audit`, `httpx`, `openpyxl`):
    - `src/ets2_realism/validate/_manifest.py`: Decompose `_validate_manifest()` into cohesive per-concern helpers (`_validate_manifest_unit_envelope`, `_validate_manifest_workshop_rules`, `_validate_manifest_scalars`, `_validate_manifest_categories`, unified `_validate_manifest_asset_ref` deduplicating `icon` & `description_file`, `_validate_icon_bytes`, `_validate_utf8_lf_text`).
    - `src/ets2_realism/validate/_contents.py`: Introduce `@dataclass _ParsedPackagePayloads` replacing the unnamed 5-tuple return value of `_validate_package_contents()`, extract `_validate_sii_entry()` and `_check_expected_core_files()`, and house `_validate_package_contents()` and `_dispatch_profile_invariants()`.
    - `src/ets2_realism/validate/workshop.py`: Keep all 10 public constants (`VALID_SCS_CATEGORIES`, `ALLOWED_MANIFEST_ATTRS`, `FORBIDDEN_TOTEM_EXTENSIONS`, `ALLOWED_SCS_ASSET_EXTENSIONS`, `FORBIDDEN_EXTENSIONS`, `MAX_ICON_BYTES`, `MAX_DESCRIPTION_BYTES`, `MAX_ICON_PIXELS`, `REQUIRED_ICON_SIZE`, `EXPECTED_CORE_COUNTRY_SLUGS`), `validate_workshop_package()`, `validate_local_zip()`, and `ZipArchive`/`DirectoryArchive` mounting inside `workshop.py` so `monkeypatch.setattr("ets2_realism.validate.workshop.ZipArchive", ...)` (`tests/test_validate_workshop.py:810,815`) remains 100% intact. Extract `_validate_versions_sii()`, `_validate_declared_package_target()`, and `_validate_workshop_root_entries()`. Keep `validate/__init__.py` exports unchanged.
- **D-02 — Unified Single-Pass `SiiDocument.parse()` Across `_contents.py`, `_manifest.py`, and `versions.sii`:**
  - Introduce one shared `_parse_and_record_sii_hygiene(raw: bytes, rel_path: str, *, require_siinunit: bool, collector: ValidationCollector) -> SiiDocument | None` helper used across **all three** validation paths (`_contents.py` `.sii`/`.sui` entries, `_manifest.py` `manifest.sii`, and `workshop.py` `versions.sii`):
    1. Check `detect_3nk(raw)` (`"00004"`) and `_detect_unsupported_binary_magic(raw)` (`"00007"`) and return `None`.
    2. Invoke `SiiDocument.parse(raw, require_siinunit=require_siinunit)` **once**; on `SiiEncodingError`, emit `"00004"` and return `None`.
    3. Map `doc.all_diagnostics` (`[*doc.input_diagnostics, *doc.diagnostics]`, backed by Phase 6's `_validate_scan_hygiene()`) to SCS codes (`"00003"` for path backslash/traversal, `"00007"` for unit segment violations, `"00004"` for BOM/CRLF/syntax/encoding/header issues) and return `doc`.
  - In `_contents.py:_validate_sii_entry()`, pass the parsed `doc` directly into `parse_country_data(doc)`, `parse_speed_limits(doc)`, `parse_sign_board(doc)`, and `parse_localization_db(doc)` (Phase 6's `str | bytes | SiiDocument` overloads), cutting `scan_sii_structure()` calls by 3× (`1,734` → `578` per full Core package validation) — verified by a scan-count unit test.
  - When `_parse_and_record_sii_hygiene()` returns `None` (`3nK`, `SCS#`/`AEM!`, or invalid UTF-8 already reported as `"00004"`/`"00007"`), **skip** invoking secondary domain parsers (guaranteeing strictly `<= 1` parse and zero redundant `"00008"` noise on binary/encoding rejects; valid UTF-8 malformed domain SII files still parse into `doc` and emit `"00008"` as tested by `test_scs_00008_*`).

### 2. `merge/compose.py` 5-Stage Internal Decomposition (`ARCH-01`)
- **D-03 — Single-File 5-Stage Typed Decomposition Inside `src/ets2_realism/merge/compose.py`:**
  - Decompose `compose_local()` into 5 private typed internal stage functions + frozen internal stage dataclasses (`_ComposeContext`, `_CountryPatchResult`, `_TotemStageResult`) **inside `src/ets2_realism/merge/compose.py`** (matching Phase 8's 6-stage `fetch/pipeline.py` pattern with zero new files in `merge/`):
    1. `_prepare_compose_context()` — load-order resolution, `assert_out_dir_not_tracked` guard, baselines, `load_or_build_snapshot()`, `CountryResolver`, `mod_dir`/`workshop_dir`.
    2. `_build_protected_abort_report()` — unsubstituted protected archive warnings + optional `--strict-protected` early-abort report & `--report-json` write.
    3. `_patch_scanned_countries()` — alias resolution, `_check_map_owned_country_fields()`, `apply_country_policy()`, `apply_speed_limits_policy()`, `ComposeCountryAudit` & payloads.
    4. `_compile_combo_totems()` — Vanilla Option 4b boards, optional `patch_hardcoded_numeric_totems()`, synchronized 43-locale `local_module.ets2r_fuel.sii`, and `compile_promods_fuel_locales()`.
    5. `_stage_validate_and_emit_combo_scs()` — `ensure_contained`, deterministic temp ZIP staging, `validate_local_zip(..., profile="combo")` hard gate, atomic `os.replace()` into `zz_ETS2_Realism_ComboPatch_*.scs`.
  - Keep all public exports (`COMBO_SCS_FILENAMES`, `ComposeCountryAudit`, `ComposeReport`, `LoadOrderSourceKind`, `compose_local`) unchanged in `merge/compose.py` and `merge/__init__.py`, and preserve the `merge/` AST wall (zero `fetch`, `publish`, `audit`, `httpx`, `openpyxl`).

### 3. Modular `src/ets2_realism/cli/` Package (`ARCH-02`)
- **D-04 — Modular `cli/` Package Layout, Minimal Monkeypatch Facade & `_common.py` Helpers:**
  - Replace `src/ets2_realism/cli.py` with `src/ets2_realism/cli/` containing:
    - `__init__.py` — `CommandHandler`, `build_parser()`, `main()`, and minimal re-exports for the **3 live-verified test monkeypatch seams**: `run_price_fetch` (`tests/test_fetch_fx.py:594`, `tests/test_fetch_pipeline.py:2310,2332`), `validate_law_registry` (`tests/test_publish_release.py:511`), and `resolve_bundled_path` (`tests/test_fetch_pipeline.py:1708,2367`).
    - `_common.py` — `_make_help_handler`, `_parse_iso_date_arg`, `_write_bytes_atomic`, and shared `add_argument` registration helpers (`add_registry_path_args`, `add_prices_lock_arg`, `add_author_arg`, `add_json_arg`) eliminating copy-pasted flag blocks while preserving exact CLI flag names, defaults, help output, and exit codes.
    - 9 per-domain command modules: `vfs_cmd.py`, `baseline_cmd.py`, `registry_cmd.py`, `package_cmd.py`, `validate_cmd.py`, `publish_cmd.py`, `fetch_cmd.py`, `compose_cmd.py`, and `audit_cmd.py`.
  - Inside `cli/fetch_cmd.py`, `cli/registry_cmd.py`, and every `cli/*_cmd.py` calling `resolve_bundled_path`, resolve `run_price_fetch`, `validate_law_registry`, and `resolve_bundled_path` dynamically through the `ets2_realism.cli` package object (e.g. `import ets2_realism.cli as _cli_pkg`) so existing `monkeypatch.setattr("ets2_realism.cli.*", ...)` and `monkeypatch.setattr(cli_mod, ...)` calls keep working without changing any tests.
  - Keep `src/ets2_realism/cli/audit_cmd.py` as the **sole** module in the entire repository permitted to import `ets2_realism.audit`. Neither `cli/__init__.py` nor any other `cli/*_cmd.py` may import `ets2_realism.audit` (`cli/__init__.py` imports only `register_audit_parser` from `ets2_realism.cli.audit_cmd`).
  - Keep Phase 10's `publish format-summary` and `audit format-summary` subcommands out of Phase 9 (`CI-01` adds them cleanly onto `cli/publish_cmd.py` and `cli/audit_cmd.py`).

### 4. Modernized `tests/test_cli_scaffold.py`, Dynamic AST Walls & GPL-Free Gate (`ARCH-03`)
- **D-05 — Dynamic Contract Assertions & Hardened AST DAG Walls (`tests/test_cli_scaffold.py`):**
  - **Dynamic version checks:** Compare `ets2_realism.__version__`, `importlib.metadata.version("ets2-country-realism")`, and `main(["--version"])` against `pyproject.toml`'s `[project].version` without hardcoding `"1.1.0"` literals.
  - **Flexible, hygienic package layout:** Replace the frozen exact upper-bound set in `test_active_phase_only_package_layout()` with: (a) required core entries `{"__init__.py", "py.typed", "cli", "paths.py", "vfs", "sii", "baseline", "normalize", "registry", "fetch", "package", "validate", "merge", "publish", "audit"} <= entries`, (b) `"cli.py" not in entries`, and (c) hygiene check confirming every non-`__pycache__` entry under `src/ets2_realism/` is `py.typed`, a `.py` file, or a valid Python package directory containing `__init__.py`.
  - **Deprecate exact specifier pinning:** Replace exact specifier strings (`"httpx>=0.28,<0.29"`, `"pytest>=9.2,<9.3"`, `tuple(httpx_parts) == (0, 28)`) with normalized required runtime/dev package name sets + minimum installed version floors while retaining core metadata/quality gates (`requires-python == ">=3.12"`, `license == "MIT"`, `scripts["ets2-realism"] == "ets2_realism.cli:main"`, `basedpyright.typeCheckingMode == "strict"`, required Ruff rule families `{"E", "F", "I", "UP", "B", "SIM", "RUF"} <= set(select)`, `live_network` addopts/marker, and `[tool.coverage.*]` assertions).
  - **Dynamic AST DAG isolation walls:** Keep all 6 offline `wall_specs`, the `audit/` outbound wall, and `test_paths_module_is_stdlib_only_leaf()`; dynamically discover every non-`audit`, non-`cli` subpackage directory under `src/ets2_realism/` for the universal `audit/` quarantine wall; add a **top-of-DAG `cli/` wall** forbidding any domain subpackage from importing `ets2_realism.cli`; and add an **intra-`cli/` quarantine wall** verifying that inside `src/ets2_realism/cli/`, **only** `cli/audit_cmd.py` imports `ets2_realism.audit`.
  - **Phase 10 CI boundary:** Leave `test_ci_workflow_configuration()` matching current `.github/workflows/ci.yml` so Phase 10 (`CI-02`/`CI-03`) updates `ci.yml` and its workflow contract assertions in lockstep.
- **D-06 — Automated `uv.lock` GPL-Free Dependency Gate (`test_zero_gpl_dependencies_in_lockfile_and_metadata`):**
  - Parse all package names declared in `uv.lock` (runtime + dev) and audit every installed package via `importlib.metadata.metadata(pkg)` across **all three** metadata fields: `License-Expression`, `License`, and `Classifier` (verified live: 5 of 32 locked packages declare license only in `Classifier`).
  - Fail if **any** audited package matches a copyleft blocklist token (`GPL`, `AGPL`, `LGPL` — case-insensitive boundary match) in any of the three fields, **OR** if an installed package has completely empty license metadata across all three fields.
  - Skip OS-marker packages absent from the current platform's environment (`PackageNotFoundError`, e.g., `colorama` on Linux `ubuntu-latest`), while strictly asserting that **every** direct runtime dependency from `[project].dependencies` IS installed and audited on every platform.

### 5. Shared Session Fixtures & Python 3.12 `sysmon` Coverage Config (`ARCH-04`)
- **D-07 — `tests/conftest.py` Read-Only Session Fixtures (Anti-Mutation Guarded) & Full 8-Module Migration:**
  - Create `tests/conftest.py` providing:
    - `session_baselines` (`scope="session"`): frozen `SessionBaselines(countries, speeds, locales, fuel_boards)` loaded once.
    - `session_law_registry` (`scope="session"`): `load_law_registry(LAWS_DIR, MAPPINGS_PATH)` loaded once.
    - `session_core_editions` (`scope="session"`): builds Summer & Winter Core editions once into `tmp_path_factory.mktemp("session_core_dist")` with deterministic `package_version`, guarded by a **teardown SHA-256 anti-mutation check** covering both `workshop_dir` canonical hashes and both `local_zip` SHA-256 hashes.
    - `session_minimal_workshop_summer` (`scope="session"`): clones `session_core_editions["summer"].workshop_dir` into `tmp_path_factory.mktemp("minimal_ws_summer")` and deletes `universal/def/sign/board/` and `universal/locale/` (76-file valid Workshop package for `baseline_dir=None` negative SCS rule tests), also guarded by a **teardown SHA-256 anti-mutation check**.
    - Shared helpers `clone_workshop(src, dst)` and `rebuild_zip_with_mutations(...)` for tests cloning into function-scoped `tmp_path` before mutating.
  - Migrate all **8** heavy test modules:
    1. `tests/test_validate_workshop.py` — `session_core_editions` for positive/totem/ZIP/baseline tests; `session_minimal_workshop_summer` for `baseline_dir=None` negative manifest/icon/versions/path-hygiene tests.
    2. `tests/test_validate_invariants.py` — `session_core_editions` + `session_baselines`.
    3. `tests/test_license_taint_gate.py` — `session_core_editions`; preserve full combined `scan_repo_and_artifacts_for_taint()` scan plus 1 Workshop dir + 1 local ZIP `scan_package_for_taint()` call (eliminating redundant 4-package double scanning).
    4. `tests/test_package_builder.py` — reuse `session_core_editions` for contract assertions and first leg of byte-determinism test.
    5. `tests/test_publish_ledger.py` — clone `session_core_editions["winter"].workshop_dir` inside the 5-way parametrized single-byte mutation test.
    6. `tests/test_publish_release.py` — reuse `session_law_registry` + `session_baselines` in pure changelog tests.
    7. `tests/test_promods_builder.py` — share module-scoped `synthetic_promods_mod_dir` + `session_core_editions` where applicable.
    8. `tests/test_compose_local.py` — preserve full totems (`no_totems=False`) on primary E2E & hardcoded-totem tests; pass `no_totems=True` on focused load-order / self-exclusion / strict-protected tests.
- **D-08 — Python 3.12 `sysmon` Coverage Config in `pyproject.toml` & Baseline Verification:**
  - Add `[tool.coverage.run]` (`source = ["ets2_realism"]`, `branch = false`, `core = "sysmon"`, `omit = ["*/__main__.py"]`) and `[tool.coverage.report]` (`show_missing = true`, `skip_covered = true`, `exclude_also = ["if __name__ == .__main__.:", "if TYPE_CHECKING:", "\\.\\.\\."]`) to `pyproject.toml`.
  - Keep `[tool.pytest.ini_options].addopts` free of `--cov` so default local `pytest` stays fast and un-instrumented.
  - Record one measured `COVERAGE_CORE=sysmon uv run --offline pytest -m "not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered` run during Phase 9 verification to confirm zero `CoverageWarning` and establish the exact baseline coverage percentage for Phase 10's CI gate (`CI-03`).

### Agent's Discretion
- Exact internal helper names inside `validate/_manifest.py`, `validate/_contents.py`, `validate/workshop.py`, `merge/compose.py`, and `cli/_common.py` (subject to preserving all public exports, monkeypatch seams, and strict `basedpyright`/`ruff` checks).
- Exact deterministic `package_version` used by `session_core_editions` in `tests/conftest.py` (ensuring any test asserting a specific version either matches or builds its own explicitly).
- Exact structure of new unit tests verifying single-pass `scan_sii_structure` call counts (`<= 1` scan per valid `.sii`/`.sui` file), `cli/` AST quarantine walls, and GPL-free lockfile checks.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or executing Phase 9:**

### Project & Milestone Specs
- `.planning/PROJECT.md` — Core value, v1.1 maintainability/coverage goals, zero-GPL and AST quarantine constraints.
- `.planning/REQUIREMENTS.md` — Requirements `ARCH-01`, `ARCH-02`, `ARCH-03`, `ARCH-04` and Out-of-Scope boundaries (`--cov-branch` excluded on Python 3.12).
- `.planning/ROADMAP.md` — Phase 9 goal, 4 success criteria, research skip note, and Phase 10 handoff boundaries (`CI-01`..`CI-04`).
- `.planning/STATE.md` — Locked v1.0 and v1.1 architectural decisions.
- `.planning/phases/06-vfs-sii-performance-foundation-shared-formatters/06-CONTEXT.md` — Phase 6 `SiiDocument.input_diagnostics` / `all_diagnostics`, `_validate_scan_hygiene()`, and `str | bytes | SiiDocument` parser overloads consumed by `validate/_contents.py`.

### v1.1 Research Blueprints
- `.planning/research/v1.1-SUMMARY.md` — Section `2.4` (Modular Decomposition, Preserved Seams, Shared Test Fixtures & Coverage Gate) and Section `4` (Cross-Cutting Pitfalls & Constraints).
- `.planning/research/v1.1-REFACTOR-CI.md` — Sections `1.1`, `1.2`, `1.4`, `1.5`, `1.7`, `2.5`, and `3.1`–`3.3` (exact monkeypatch seams, `cli/` package layout, 5-stage `merge/compose.py` split, 3-module `validate/` split, single-pass SII validation, `tests/test_cli_scaffold.py` modernization, 8-module fixture migration inventory, and `sysmon` coverage config).

### Existing Source & Test Files
- `pyproject.toml`, `uv.lock`
- `src/ets2_realism/validate/__init__.py`, `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/validate/models.py`, `src/ets2_realism/validate/invariants.py`
- `src/ets2_realism/sii/document.py`, `src/ets2_realism/sii/hygiene.py`, `src/ets2_realism/sii/country.py`, `src/ets2_realism/sii/speed_limits.py`, `src/ets2_realism/sii/sign_board.py`, `src/ets2_realism/sii/localization.py`
- `src/ets2_realism/merge/__init__.py`, `src/ets2_realism/merge/compose.py`
- `src/ets2_realism/cli.py`
- `tests/test_cli_scaffold.py`, `tests/test_validate_workshop.py`, `tests/test_validate_invariants.py`, `tests/test_license_taint_gate.py`, `tests/test_package_builder.py`, `tests/test_publish_ledger.py`, `tests/test_publish_release.py`, `tests/test_promods_builder.py`, `tests/test_compose_local.py`, `tests/test_fetch_fx.py`, `tests/test_fetch_pipeline.py`, `tests/test_wheel_packaging.py`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets & Patterns
- `src/ets2_realism/sii/document.py` & `src/ets2_realism/sii/hygiene.py` — Phase 6 already delivered `SiiDocument.input_diagnostics`, `SiiDocument.all_diagnostics`, `_validate_scan_hygiene()`, and `str | bytes | SiiDocument` overloads on all 5 SII domain parsers (`parse_country_data`, `parse_country_includes`, `parse_speed_limits`, `parse_sign_board`, `parse_localization_db`).
- `src/ets2_realism/fetch/pipeline.py` — Phase 8's 6-stage single-file decomposition with frozen internal stage dataclasses (`_FxStageResult`, `_FuelCollectionResult`, etc.) serves as the exact structural reference for `merge/compose.py`'s 5-stage decomposition.
- `src/ets2_realism/publish/ledger.py` — Provides `compute_workshop_canonical_sha256()` (and SHA-256 file hashing) usable by `tests/conftest.py`'s session-fixture teardown anti-mutation guards.
- `tests/test_cli_scaffold.py:249-387` — Existing `_scan_forbidden_imports()` and stdlib-only `paths.py` AST check helpers are directly extensible for dynamic subpackage discovery, the top-of-DAG `cli/` wall, and the intra-`cli/` `audit_cmd.py`-only quarantine wall.

### Critical Live Seams Discovered During Scouting
- **3 Live `ets2_realism.cli` Monkeypatch Seams (Not Just 2):** In addition to `cli.run_price_fetch` (`test_fetch_fx.py:594`, `test_fetch_pipeline.py:2310,2332`) and `cli.validate_law_registry` (`test_publish_release.py:511`), Phases 7–8 added `monkeypatch.setattr(cli_mod, "resolve_bundled_path", ...)` (`test_fetch_pipeline.py:1708,2367`). All 3 must be re-exported on `cli/__init__.py` and resolved dynamically by `cli/*_cmd.py`.
- **`uv.lock` Cross-Platform License Metadata Quirks:** Live inspection of all 32 locked packages confirmed 100% permissive licenses (`MIT`, `BSD`, `Apache-2.0`, `PSF-2.0`, `MPL-2.0`, `MIT-CMU`), with 5 packages (`basedpyright`, `colorama`, `nodejs-wheel-binaries`, `pathspec`, `trove-classifiers`) declaring license metadata exclusively in `Classifier` headers, and `colorama` being Windows-only (`PackageNotFoundError` on Linux CI).
- **`test_validate_workshop.py` `ZipArchive` Seam & `00008` Expectations:** `tests/test_validate_workshop.py:810,815` monkeypatches `"ets2_realism.validate.workshop.ZipArchive"`, and `test_scs_00008_unparseable_sui_speed_limits_and_corrupt_zip` feeds valid-UTF-8 syntactically parseable SII with invalid domain values (so skipping domain parsers when `doc is None` on `3nK`/binary/invalid-UTF-8 preserves all `"00004"`, `"00007"`, and `"00008"` test contracts cleanly).

### Integration Points
- Phase 10 (`CI-01`) will add `ets2-realism publish format-summary` to `src/ets2_realism/cli/publish_cmd.py` and `ets2-realism audit format-summary` to `src/ets2_realism/cli/audit_cmd.py` — keeping `cli/audit_cmd.py` cleanly isolated as the sole `ets2_realism.audit` importer makes `CI-01` drop straight in.
- Phase 10 (`CI-02`, `CI-03`) will pin GitHub Actions to 40-char SHAs, wire `COVERAGE_CORE=sysmon --cov=ets2_realism --cov-fail-under=85 --no-cov-on-fail` into `.github/workflows/ci.yml` on top of Phase 9's `[tool.coverage.*]` config, and update `test_ci_workflow_configuration()` in lockstep.

</code_context>

<deferred>
## Deferred Ideas

- Adding `publish format-summary` and `audit format-summary` CLI subcommands (`publish/workflow_summary.py`, `audit/workflow_summary.py`) — kept in **Phase 10 (`CI-01`)**.
- Updating `.github/workflows/ci.yml` and `test_ci_workflow_configuration()` for 40-char Action SHAs, `--cov-fail-under=85`, and the external-CWD wheel smoke test — kept in **Phase 10 (`CI-02`, `CI-03`)**.
- Enabling `--cov-branch` under `sysmon` — deferred to Python 3.14+ because CPython 3.12 `coverage.py` falls back to slow `ctrace` for branch coverage.
- Updating `README.md`, `CONTRIBUTING.md`, `docs/*.md`, and `.planning/config.json` (`"project_code": "ETS2R"`) — kept in **Phase 10 (`CI-04`)**.

</deferred>

---
*Phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture*
*Context gathered: 2026-12-02*
