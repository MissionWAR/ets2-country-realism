# Phase 9: Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture - Research

**Researched:** 2026-12-06
**Domain:** Python 3.12 modular refactoring, single-pass SII validation, AST DAG & SPDX/license contract testing, pytest session fixtures, and PEP 669 `sysmon` line coverage
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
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

### Deferred Ideas (OUT OF SCOPE)
- Adding `publish format-summary` and `audit format-summary` CLI subcommands (`publish/workflow_summary.py`, `audit/workflow_summary.py`) — kept in **Phase 10 (`CI-01`)**.
- Updating `.github/workflows/ci.yml` and `test_ci_workflow_configuration()` for 40-char Action SHAs, `--cov-fail-under=85`, and the external-CWD wheel smoke test — kept in **Phase 10 (`CI-02`, `CI-03`)**.
- Enabling `--cov-branch` under `sysmon` — deferred to Python 3.14+ because CPython 3.12 `coverage.py` falls back to slow `ctrace` for branch coverage.
- Updating `README.md`, `CONTRIBUTING.md`, `docs/*.md`, and `.planning/config.json` (`"project_code": "ETS2R"`) — kept in **Phase 10 (`CI-04`)**.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ARCH-01 | Split `validate/workshop.py` into `_manifest.py`, `_contents.py` (single-pass SII validation leveraging `SiiDocument.input_diagnostics` and `_validate_scan_hygiene()`), and facade `workshop.py`, and decompose `merge/compose.py` into 5 typed internal stages while preserving all public exports and test monkeypatch seams. | Acyclic internal DAG `workshop.py -> _contents.py -> _manifest.py -> invariants.py -> models.py`; unified `_parse_and_record_sii_hygiene()` cuts `scan_sii_structure()` calls 3× (`1,729 -> 577` on Workshop dir, `1,727 -> 576` on local ZIP) using verified Phase 6 `SiiDocument.all_diagnostics` and `str \| bytes \| SiiDocument` overloads; `ZipArchive` stays in `workshop.py`; 5 typed internal stages + 3 frozen dataclasses inside `merge/compose.py` match Phase 8's `fetch/pipeline.py` structure. |
| ARCH-02 | Split `src/ets2_realism/cli.py` into modular `src/ets2_realism/cli/` package (`__init__.py`, `_common.py`, per-domain `*_cmd.py`) with `cli/audit_cmd.py` as the sole repo importer of `ets2_realism.audit`, preserving `ets2_realism.cli:main`, `build_parser`, and test monkeypatch seams. | Verified all 3 live monkeypatch seams (`run_price_fetch`, `validate_law_registry`, `resolve_bundled_path`) + `cli/__main__.py` for `python -m ets2_realism.cli`; function-local `import ets2_realism.cli as cli_pkg` avoids import-time cycles and passes `basedpyright --strict` + `ruff`; `cli/_common.py` deduplicates 4 shared flag families; `cli/audit_cmd.py` isolates every `ets2_realism.audit` import. |
| ARCH-03 | Modernize `tests/test_cli_scaffold.py` to remove brittle exact-subpackage and exact-version-pin coupling while keeping dynamic AST DAG isolation walls (`paths.py` stdlib-only leaf, `audit/` quarantine, offline domain walls) and adding an automated `uv.lock` GPL-free dependency gate. | Dynamic `[project].version` comparison, flexible layout + hygiene check, normalized runtime/dev package sets + minimum version floors, dynamic subpackage discovery for universal `audit/` + top-of-DAG `cli/` + intra-`cli/` `audit_cmd.py`-only walls, and live-verified 3-field (`License-Expression`, `License`, `Classifier`) copyleft gate covering `GPLv3`/`LGPLv2.1`/`GNU ... General Public License` across all 32 locked packages. |
| ARCH-04 | Introduce shared session-scoped read-only fixtures in `tests/conftest.py` (with teardown SHA-256 anti-mutation guards) across the heavy package/validator/taint test modules, and configure `[tool.coverage.*]` (`core = "sysmon"`, `branch = false`) for near-native Python 3.12 coverage speed. | `tests/__init__.py` + `tests/_fixtures.py` + `tests/conftest.py` pattern avoids both pytest `conftest` double-import and `basedpyright --strict` `reportMissingImports`; teardown guards check canonical + raw `manifest.sii` + ZIP SHA-256; all 8 heavy modules mapped cleanly; `[tool.coverage.*]` + `.gitignore` `.coverage*` entries verified zero-`CoverageWarning` under `COVERAGE_CORE=sysmon` on Python 3.12.13 / `coverage 7.17.3`. |
</phase_requirements>

## Summary

Phase 9 is an internal architecture, test-contract, and test-performance hardening phase with **zero new external dependencies**, **zero CLI/wire-format breaking changes**, and **zero changes to GitHub Actions workflows or user docs** (those stay in Phase 10). All prerequisite Phase 6 primitives (`SiiDocument.input_diagnostics`, `SiiDocument.all_diagnostics`, `_validate_scan_hygiene()`, and `str | bytes | SiiDocument` domain parser overloads) and Phase 8 conventions (single-file multi-stage decomposition with frozen internal dataclasses) are already shipped and live-verified in this repository.

Direct inspection of every target module and test file surfaced **six concrete pitfalls** that planning must design around upfront:
1. **`basedpyright --strict` + pytest `conftest` import trap:** `pyproject.toml` enforces `pythonpath = ["src"]` (asserted in `test_cli_scaffold.py:156`) and `basedpyright` `include = ["src", "tests"]` with no `extraPaths`. Importing `from conftest import ...` breaks `basedpyright --strict` (`reportMissingImports`) and violates pytest's rule against importing `conftest.py`. Placing shared helper functions/dataclasses (`SessionBaselines`, `clone_workshop`, `rebuild_zip_with_mutations`) in `tests/_fixtures.py` with an empty `tests/__init__.py` — and re-exporting them in `tests/conftest.py` alongside the 4 session fixtures — works cleanly in `pytest`, `basedpyright --strict`, and `ruff` with zero `pyproject.toml` path changes.
2. **Copyleft boundary regex & metadata quirks in `uv.lock`:** Naive `\b(?:A|L)?GPL\b` misses `GPLv3` / `LGPLv2.1` / `AGPLv3` because `v` is a word character! Use `r"\b(?:A|L)?GPL(?:v?\d|\b)|GNU\s+(?:Affero\s+|Lesser\s+)?General\s+Public\s+License"` (case-insensitive) across all three headers (`License-Expression`, `License`, `Classifier`). Live verification confirmed all 32 locked packages pass with 0 false positives, 5 packages rely exclusively on `Classifier`, and `colorama` is Windows-only (`PackageNotFoundError` on Linux CI).
3. **Cycle-free monkeypatch resolution in `cli/*_cmd.py`:** All 3 live monkeypatch seams (`ets2_realism.cli.run_price_fetch`, `ets2_realism.cli.validate_law_registry`, `ets2_realism.cli.resolve_bundled_path`) must be explicitly listed in `cli/__init__.py`'s `__all__` (preventing `basedpyright` `reportPrivateImportUsage`) and accessed via function-local `import ets2_realism.cli as cli_pkg` inside handlers (preventing import-time cycles with `cli/__init__.py` importing `register_*_parser`).
4. **Exact SII scan counts & `doc is None` short-circuit:** A Core Workshop package has `579` files (`577` `.sii`/`.sui`: `versions.sii`, `manifest.sii`, 36 `.sui`, 36 `speed_limits.sii`, 460 boards, 43 locales) and currently triggers `1,729` `scan_sii_structure()` calls (`2 + 2 + 575 * 3`). Unifying `_parse_and_record_sii_hygiene()` across all three paths reduces this to strictly **577** calls (`576` for local ZIP, `74` for `session_minimal_workshop_summer`) — **1 scan per `.sii`/`.sui` file**. Skipping domain parsers when `doc is None` (`3nK`, `SCS#`/`AEM!`, invalid UTF-8) avoids duplicate `"00008"` noise while keeping valid-UTF-8 malformed domain SII tests (`test_scs_00008_*`) green.
5. **Teardown guard blind spot on `package_version` + `test_package_builder.py` determinism:** `compute_workshop_canonical_sha256()` deliberately normalizes `package_version` to `"__CANONICAL__"`, so `session_core_editions` teardown must ALSO hash raw `universal/manifest.sii` bytes (in addition to canonical SHA-256 and `local_zip` SHA-256). And `test_build_core_editions_is_byte_deterministic_across_independent_runs` must pass `package_version=session_core_editions["summer"].package_version` on its fresh second leg.
6. **`.gitignore` missing `.coverage` / `.coverage.*`:** Running `--cov=ets2_realism` writes `.coverage` into the repo root; `.gitignore` does not yet ignore `.coverage` or `.coverage.*`, so Phase 9 must add them to avoid untracked file pollution.

**Primary recommendation:** Execute Phase 9 in 4 clean, independently verifiable workstreams matching `ARCH-01` (`validate/` 3-module split + `merge/compose.py` 5-stage split), `ARCH-02` (`cli/` package + `_common.py` + `audit_cmd.py` isolation), `ARCH-03` (`test_cli_scaffold.py` modernization + dynamic AST walls + GPL-free `uv.lock` gate), and `ARCH-04` (`tests/conftest.py` + 8-module fixture migration + `[tool.coverage.*]` `sysmon` config + `.gitignore` + measured coverage baseline).

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|----------|
| Single-pass SII validation & SCS rule enforcement | Offline Validation Library (`src/ets2_realism/validate/`) | SII Engine (`src/ets2_realism/sii/`) | `validate/` owns SCS `00001`–`00010`/invariant mapping via `_manifest.py`, `_contents.py`, and facade `workshop.py`, delegating single-pass lexing/hygiene to Layer 1 `sii/` without importing `package`/`merge`/`fetch`/`publish`/`audit`. |
| Local map-combo composition | Offline Merge Library (`src/ets2_realism/merge/compose.py`) | Offline Validation Library (`validate/workshop.py`) | `merge/compose.py` owns the 5 typed internal stages (context, protected guard, country patching, totem compilation, atomic staged emission) and hard-gates output through `validate_local_zip(..., profile="combo")`. |
| CLI argument parsing & command dispatch | Top-of-DAG CLI Package (`src/ets2_realism/cli/`) | Domain Subpackages (`vfs`..`audit`) | `cli/` is strictly top-of-DAG: no domain subpackage may import `cli/`, and `cli/audit_cmd.py` is the sole repository module allowed to import `ets2_realism.audit`. |
| Architectural DAG & GPL-free contract gates | Test Suite (`tests/test_cli_scaffold.py`) | Lockfile & Packaging Metadata (`pyproject.toml`, `uv.lock`) | Static AST inspection and `importlib.metadata` auditing verify layer walls and zero-copyleft compliance offline on every test run. |
| Fast read-only fixture sharing & line coverage config | Test Infrastructure (`tests/conftest.py`, `tests/_fixtures.py`, `pyproject.toml`) | CI Runner (wired in Phase 10 `CI-03`) | Session-scoped fixtures guarded by SHA-256 teardown checks eliminate redundant 579-file builds across 8 test modules; `[tool.coverage.*]` configures PEP 669 `sysmon` line coverage without slowing default un-instrumented `pytest`. |

## Standard Stack

No external packages are added or upgraded in Phase 9. All tools and libraries are already locked in `uv.lock` and verified in the active `.venv`:

### Core
| Library / Tool | Version | Purpose | Why Standard |
|----------------|---------|---------|--------------|
| Python | `3.12.13` `[VERIFIED: .venv\Scripts\python.exe]` | Runtime + PEP 669 `sys.monitoring` (`sysmon`) | Required minimum `>=3.12` `[VERIFIED: pyproject.toml:10]`; enables near-native `coverage.py` line coverage. |
| `hatchling` | `>=1.27,<2` `[VERIFIED: pyproject.toml:2,31]` | PEP 517 wheel/sdist build backend | Automatically packages `src/ets2_realism/cli/` package under `packages = ["src/ets2_realism"]` `[VERIFIED: pyproject.toml:38-39]`. |
| `pytest` | `9.2.0` `[VERIFIED: .venv\Scripts\python.exe -m pytest --version]` | Test runner & session fixture lifecycle | Locked project test framework `[VERIFIED: pyproject.toml:32]`. |
| `pytest-cov` + `coverage` | `7.1.0` / `7.17.3` `[VERIFIED: .venv\Scripts\python.exe]` | Python 3.12 `sysmon` line coverage plugin | Already locked in `[dependency-groups].dev` `[VERIFIED: pyproject.toml:33]`; zero `CoverageWarning` under `COVERAGE_CORE=sysmon` with `branch = false`. |
| `ruff` | `0.17.5` `[VERIFIED: .venv\Scripts\python.exe -m ruff --version]` | Linting (`E,F,I,UP,B,SIM,RUF`) & formatting | Required build gate `[VERIFIED: pyproject.toml:63-70]`. |
| `basedpyright` | `1.40.2` `[VERIFIED: .venv\Scripts\python.exe -m basedpyright --version]` | Strict static type checking (`src` + `tests`) | Required build gate (`typeCheckingMode = "strict"`) `[VERIFIED: pyproject.toml:72-77]`. |

### Supporting (Stdlib)
| Module | Purpose | When to Use |
|--------|---------|-------------|
| `ast` | Static import/from-import AST inspection | Dynamic DAG isolation walls in `tests/test_cli_scaffold.py`. |
| `tomllib` | Parse `pyproject.toml` and `uv.lock` | Dynamic version/metadata checks & GPL-free lockfile audit (`tests/test_cli_scaffold.py`). |
| `importlib.metadata` | Read installed distribution `License-Expression`, `License`, `Classifier` | GPL-free dependency audit and minimum version floor checks. |
| `dataclasses` | Frozen internal stage records (`_ComposeContext`, `_CountryPatchResult`, `_TotemStageResult`, `_ParsedPackagePayloads`, `SessionBaselines`) | Strict-typed stage boundaries with zero runtime Pydantic overhead on internal-only structs. |
| `hashlib` / `shutil` / `zipfile` | SHA-256 anti-mutation teardown guards & test artifact cloning | `tests/conftest.py` and `tests/_fixtures.py`. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `tests/__init__.py` + `tests/_fixtures.py` + `tests/conftest.py` | Direct `from conftest import ...` + `basedpyright.extraPaths = ["tests"]` | Pytest docs advise against importing `conftest` directly (double-loading risk under `--import-mode=importlib`). `_fixtures.py` + `tests/__init__.py` requires zero `pyproject.toml` changes and passes `pytest` + `basedpyright --strict` + `ruff` cleanly. |
| Function-local `import ets2_realism.cli as cli_pkg` inside `cli/*_cmd.py` | Top-level `import ets2_realism.cli as _cli_pkg` | Function-local import eliminates import-order cycles during `cli/__init__.py` initialization while staying 100% typed under `basedpyright --strict` and clean under Ruff's selected rule set. |

**Installation:**
No installation required — all dependencies are already locked in `uv.lock` and installed in `.venv`.

## Package Legitimacy Audit

> Phase 9 installs **zero** new external packages (`ARCH-01`..`ARCH-04` use only Python stdlib and existing locked dev dependencies).

Live verification of all **32** packages currently locked in `uv.lock` via `.venv\Scripts\python.exe` (`importlib.metadata.metadata(pkg)` across `License-Expression`, `License`, and `Classifier`) confirmed:
- **32/32** packages installed on Windows and present non-empty license metadata across the 3 headers (`empty_all: []`).
- **0/32** copyleft (`GPL`/`LGPL`/`AGPL`) matches across all 3 headers.
- **5/32** packages declare license metadata **exclusively** in `Classifier`: `basedpyright` (`MIT`), `colorama` (`BSD`), `nodejs-wheel-binaries` (`MIT`), `pathspec` (`MPL-2.0`), `trove-classifiers` (`Apache-2.0`).
- **1/32** OS-conditional package (`colorama`) is Windows-only and raises `PackageNotFoundError` on Linux (`ubuntu-latest`), which D-06 explicitly skips while requiring all 5 direct runtime dependencies (`httpx`, `openpyxl`, `pillow`, `pydantic`, `tzdata`) to be installed and audited on every platform.

**Packages removed due to `[SLOP]` verdict:** none
**Packages flagged as suspicious `[SUS]`:** none

## Architecture Patterns

### System Architecture Diagram

```text
                       ┌───────────────────────────────────────────────┐
                       │         Top-of-DAG: ets2_realism.cli/         │
                       │  __init__.py (build_parser, main, 3 seams)    │
                       │  _common.py  (shared arg/date/atomic helpers) │
                       │  __main__.py (python -m ets2_realism.cli)     │
                       ├───────────────┬───────────────────────────────┤
                       │ 8 Domain CMDs │         audit_cmd.py          │
                       │ (NO audit/)   │ (SOLE repo importer of audit) │
                       └───────┬───────┴───────────────┬───────────────┘
                               │                       │
        ┌──────────────────────┼───────────────┐       ▼
        ▼                      ▼               │  ┌─────────┐
┌──────────────────┐  ┌─────────────────────┐  │  │  audit/ │ (quarantined:
│ merge/compose.py │  │     validate/       │  │  └─────────┘  no package/
│ 5 typed stages:  │  │ workshop.py (facade │  │               merge/publish/
│ 1._prepare_ctx   │  │  + Zip/Dir mount)   │  │               validate/openpyxl)
│ 2._protected_chk │  │        │            │  │
│ 3._patch_ctry    │  │        ▼            │  │
│ 4._compile_totem │  │ _contents.py        │  │
│ 5._stage_emit ───┼─►│ (single-pass SII)   │  │
└──────────────────┘  │        │            │  │
                      │        ▼            │  │
                      │ _manifest.py        │  │
                      │ (_parse_and_record  │  │
                      │  _sii_hygiene)      │  │
                      │        │            │  │
                      └────────┼────────────┘  │
                               ▼               ▼
                      ┌──────────────────────────┐
                      │ sii/ (Layer 1 leaf)      │
                      │ SiiDocument.parse() ONCE │
                      │ -> doc.all_diagnostics   │
                      │ -> parse_*(doc) overload │
                      └──────────────────────────┘
                               │
                               ▼
                      ┌──────────────────────────┐
                      │ paths.py (stdlib leaf)   │
                      └──────────────────────────┘
```

### Recommended Project Structure

```text
src/ets2_realism/
├── __init__.py
├── py.typed
├── paths.py                         # Unchanged stdlib-only leaf
├── cli/                             # REPLACES src/ets2_realism/cli.py (git rm cli.py)
│   ├── __init__.py                  # CommandHandler, build_parser(), main(), __all__ incl. 3 seams
│   ├── __main__.py                  # Preserves `python -m ets2_realism.cli` (omitted from cov)
│   ├── _common.py                   # _make_help_handler, _parse_iso_date_arg, _write_bytes_atomic,
│   │                                # add_registry_path_args, add_baseline_dir_arg, add_prices_lock_arg,
│   │                                # add_author_arg, add_json_arg
│   ├── vfs_cmd.py                   # register_vfs_parser() + _handle_vfs_inspect()
│   ├── baseline_cmd.py              # register_baseline_parser() + _handle_baseline_extract()
│   ├── registry_cmd.py              # register_registry_parser() + validate/snapshot/snapshot-verify
│   ├── package_cmd.py               # register_package_parser() + icons/promods-icons/promods/build
│   ├── validate_cmd.py              # register_validate_parser() + workshop/local + report emitter
│   ├── publish_cmd.py               # register_publish_parser() + release (Phase 10 adds format-summary)
│   ├── fetch_cmd.py                 # register_fetch_parser() + _handle_fetch()
│   ├── compose_cmd.py               # register_compose_parser() + _handle_compose_local()
│   └── audit_cmd.py                 # SOLE importer of ets2_realism.audit; osm-speeds + taint
├── validate/
│   ├── __init__.py                  # Unchanged public exports
│   ├── models.py                    # Unchanged
│   ├── invariants.py                # Unchanged
│   ├── _manifest.py                 # NEW: manifest helpers + shared _parse_and_record_sii_hygiene()
│   ├── _contents.py                 # NEW: _ParsedPackagePayloads, single-pass _validate_sii_entry(),
│   │                                #      _check_expected_core_files(), _validate_package_contents(),
│   │                                #      _dispatch_profile_invariants()
│   └── workshop.py                  # Facade: all 10 constants, ZipArchive/DirectoryArchive mount,
│                                    #         _validate_versions_sii(), _validate_declared_package_target(),
│                                    #         _validate_workshop_root_entries(), validate_workshop_package(),
│                                    #         validate_local_zip()
└── merge/
    └── compose.py                   # Single-file 5-stage typed decomposition (zero new files in merge/)

tests/
├── __init__.py                      # Empty package marker for clean `from tests._fixtures import ...`
├── _fixtures.py                     # SessionBaselines, clone_workshop(), rebuild_zip_with_mutations(), paths
├── conftest.py                      # Re-exports helpers + 4 anti-mutation-guarded session fixtures
└── test_cli_scaffold.py             # Modernized contracts, dynamic AST walls, GPL-free uv.lock gate
```

### Pattern 1: Acyclic 3-Module `validate/` Split & Single-Pass `_parse_and_record_sii_hygiene()`

**What:** Split `src/ets2_realism/validate/workshop.py` (`1,682` LOC) into a strict one-way internal DAG (`workshop.py` → `_contents.py` → `_manifest.py` → `invariants.py` → `models.py`) and unify all SII hygiene + parsing behind `_parse_and_record_sii_hygiene()`.

**Verified in-repo contracts:**
- `SiiDocument.parse(source: str | bytes, *, require_siinunit: bool = False) -> SiiDocument` captures pre-normalization BOM/CRLF in `input_diagnostics` and raises `SiiEncodingError` on invalid UTF-8 `[VERIFIED: src/ets2_realism/sii/document.py:44-55]`:
  ```python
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
- `SiiDocument.all_diagnostics` combines pre-normalization BOM/CRLF with `_validate_scan_hygiene(self._text, self._scan)` using `self._scan` with **zero extra lex scans** `[VERIFIED: src/ets2_realism/sii/document.py:77-89]`:
  ```python
  @property
  def input_diagnostics(self) -> tuple[SiiDiagnostic, ...]:
      return self._input_diagnostics

  @property
  def diagnostics(self) -> list[SiiDiagnostic]:
      return _validate_scan_hygiene(self._text, self._scan)

  @property
  def all_diagnostics(self) -> list[SiiDiagnostic]:
      return [*self._input_diagnostics, *self.diagnostics]
  ```
- All 4 validator-consumed SII domain parsers accept `source: str | bytes | SiiDocument` and reuse `source` directly when `isinstance(source, SiiDocument)`:
  - `def parse_country_data(source: str | bytes | SiiDocument) -> CountryDataModel:` `[VERIFIED: src/ets2_realism/sii/country.py:137-139]`
  - `def parse_speed_limits(source: str | bytes | SiiDocument) -> SpeedLimitsFile:` `[VERIFIED: src/ets2_realism/sii/speed_limits.py:268-270]`
  - `def parse_sign_board(source: str | bytes | SiiDocument) -> SignBoardTemplate:` `[VERIFIED: src/ets2_realism/sii/sign_board.py:149-151]`
  - `def parse_localization_db(source: str | bytes | SiiDocument) -> list[LocalizationEntry]:` `[VERIFIED: src/ets2_realism/sii/localization.py:45-47]`
- All 10 public constants on `validate/workshop.py` `[VERIFIED: src/ets2_realism/validate/workshop.py:52-174]`:
  - `VALID_SCS_CATEGORIES`, `ALLOWED_MANIFEST_ATTRS`, `FORBIDDEN_TOTEM_EXTENSIONS`, `ALLOWED_SCS_ASSET_EXTENSIONS`, `FORBIDDEN_EXTENSIONS`, `MAX_ICON_BYTES`, `MAX_DESCRIPTION_BYTES`, `MAX_ICON_PIXELS`, `REQUIRED_ICON_SIZE`, `EXPECTED_CORE_COUNTRY_SLUGS`.
  - `validate/__init__.py` re-exports 9 of those constants plus `validate_local_zip` and `validate_workshop_package` from `ets2_realism.validate.workshop` `[VERIFIED: src/ets2_realism/validate/__init__.py:22-34]`.
- Test monkeypatch seam `[VERIFIED: tests/test_validate_workshop.py:810,815]`:
  ```python
  monkeypatch.setattr("ets2_realism.validate.workshop.ZipArchive", _raise_perm)
  monkeypatch.setattr("ets2_realism.validate.workshop.ZipArchive", _raise_val)
  ```
  Keeping `ZipArchive` and `DirectoryArchive` instantiated inside `workshop.py` (`_validate_declared_package_target()` and `validate_local_zip()`) keeps this seam 100% intact.

**Exact placement across the 3 modules:**
- `validate/_manifest.py`:
  - Constants: `VALID_SCS_CATEGORIES`, `ALLOWED_MANIFEST_ATTRS`, `MAX_ICON_BYTES`, `MAX_DESCRIPTION_BYTES`, `MAX_ICON_PIXELS`, `REQUIRED_ICON_SIZE`.
  - Shared low-level helpers (reused by `_contents.py` and `workshop.py`): `_detect_unsupported_binary_magic()`, `_read_archive_entry()`, `_parse_and_record_sii_hygiene()`, `_validate_utf8_lf_text()`, `_validate_icon_bytes()`.
  - Manifest decomposition: `_validate_manifest_unit_envelope()`, `_validate_manifest_workshop_rules()`, `_validate_manifest_scalars()`, `_validate_manifest_categories()`, `_validate_manifest_asset_ref()` (unified helper taking `attr_key`, `expected_ext`, `location_hint`, `on_bytes: Callable[[bytes, str, ValidationCollector], None]`), and `_validate_manifest()`.
- `validate/_contents.py`:
  - Constants: `FORBIDDEN_TOTEM_EXTENSIONS`, `ALLOWED_SCS_ASSET_EXTENSIONS`, `FORBIDDEN_EXTENSIONS`, `EXPECTED_CORE_COUNTRY_SLUGS`, plus path regexes and `_REQUIRED_VEHICLE_CLASSES`.
  - `@dataclass class _ParsedPackagePayloads`: `country_models`, `speed_models`, `sign_boards`, `fuel_locales`, `promods_locales`.
  - Helpers: `_has_unsafe_raw_path()`, `_map_archive_diagnostics()`, `_is_valid_localized_description()`, `_validate_country_required_fields()`, `_validate_speed_limits_required_blocks()`, `_validate_sii_entry()` (single-pass!), `_check_expected_core_files()`, `_validate_package_contents() -> _ParsedPackagePayloads`, `_dispatch_profile_invariants()`.
- `validate/workshop.py`:
  - Re-exports all 10 constants in `__all__` (so `basedpyright --strict` permits `from ets2_realism.validate.workshop import ...`).
  - `_load_optional_baselines()`, `_is_dir_junction()`, `_is_unsafe_root_link()`, `_inspect_raw_zip()`, `_validate_versions_sii()`, `_validate_declared_package_target()` (unifying dir & `.zip` branches, instantiating `DirectoryArchive`/`ZipArchive` directly), `_validate_workshop_root_entries()`, `validate_workshop_package()`, `validate_local_zip()`.

**Note on duplicate diagnostic suppression:**
In current `workshop.py`, `manifest.sii` (`626-631`, `785-790`, `837-842`) and `versions.sii` (`1398-1403`) manually re-ran `validate_unit_name_segments()` and `validate_string_path_hygiene()` even though `_validate_scan_hygiene()` (`src/ets2_realism/sii/hygiene.py:353-365`) already runs both on every unit and attribute and emits them via `doc.all_diagnostics`! Since `ValidationCollector` deduplicates identical `(severity, code, path, detail)` tuples and tests check `"00007" in _issue_codes(report)` / `"00003" in _issue_codes(report)`, `_parse_and_record_sii_hygiene()` already covers `unit_segment_invalid`, `unit_segment_too_long` (`"00007"`), `path_backslash`, and `path_parent_traversal` (`"00003"`). Keeping path checks on `icon`/`description_file` (`"/" in raw or "\\" in raw` → `"00001"`) remains required because `"subdir/mod_icon.jpg"` is a valid POSIX path (no hygiene error) yet invalid as a manifest root filename (`test_scs_00001_icon_path_with_subdirectory`).

### Pattern 2: 5-Stage Single-File Decomposition in `src/ets2_realism/merge/compose.py`

**What:** Follow Phase 8's exact convention from `src/ets2_realism/fetch/pipeline.py:137-150` (`@dataclass(frozen=True)` private stage dataclasses + private stage functions inside the same module, zero new files).

**Verified public exports** `[VERIFIED: src/ets2_realism/merge/compose.py:641-647]`:
```python
__all__ = [
    "COMBO_SCS_FILENAMES",
    "ComposeCountryAudit",
    "ComposeReport",
    "LoadOrderSourceKind",
    "compose_local",
]
```
Re-exported verbatim by `src/ets2_realism/merge/__init__.py:11-17`.

**Exact 5-stage contracts:**
1. `@dataclass(frozen=True) class _ComposeContext` produced by `_prepare_compose_context(...)`:
   - Holds `edition`, `source_kind`, `entries`, `modlist_order`, `effective_out_dir`, `resolved_baseline_dir`, `bl_fuel_boards`, `bl_locales`, `snapshot`, `ref_date`, `package_version`, `resolver`, `effective_mod_dir`, `effective_workshop_dir`, `initial_warnings: tuple[str, ...]`.
   - Preserves exact early validation order: `snapshot_path is not None and anchor_year is not None` check → `_resolve_load_order()` → `assert_out_dir_not_tracked()` (only when `not dry_run`) → bundled path resolutions → baselines → `load_or_build_snapshot()` → `game_version` / `resolved_version` → `CountryResolver` → `mod_dir`/`workshop_dir` + missing-dir warning.
2. `_build_protected_abort_report(ctx, vfs_result, *, dry_run, strict_protected, no_totems, patch_hardcoded_totems, warnings, report_json_path) -> ComposeReport | None`:
   - Appends unsubstituted protected archive warnings; when `strict_protected` triggers, emits errors, builds `ComposeReport(ok=False, ...)`, writes optional `--report-json`, and returns it so `compose_local()` returns immediately.
3. `@dataclass(frozen=True) class _CountryPatchResult` produced by `_patch_scanned_countries(scan_result, ctx, *, policy, author, warnings)`:
   - Seeds `payloads` (`manifest.sii`, `mod_icon.jpg`, `description.txt`), patches all scanned countries + speed limits, returns `(payloads, country_audits, countries_patched, countries_unmatched, speed_limits_patched)`.
4. `@dataclass(frozen=True) class _TotemStageResult` produced by `_compile_combo_totems(vfs_stack, ctx, payloads, *, no_totems, patch_hardcoded_totems)`:
   - Mutates `payloads` in-place with Vanilla Option 4b boards, optional hardcoded totems, 43-locale `local_module.ets2r_fuel.sii`, and `compile_promods_fuel_locales()`, returning `(vanilla_boards_emitted, promods_fuel_modules_emitted, hardcoded_enabled, hardcoded_patched, hardcoded_actions)`.
5. `_stage_validate_and_emit_combo_scs(payloads, ctx) -> tuple[Path, str]`:
   - Verifies `ensure_contained(final_path, ctx.effective_out_dir)`, stages deterministic temp ZIP in target dir, validates with `validate_local_zip(staged_path, baseline_dir=ctx.resolved_baseline_dir, profile="combo")`, and atomically `os.replace()`s (cleaning up `staged_path` on any error).

### Pattern 3: Modular `src/ets2_realism/cli/` Package & Preserved Monkeypatch Seams

**What:** Replace `src/ets2_realism/cli.py` (`1,997` LOC) with `src/ets2_realism/cli/` containing `__init__.py`, `__main__.py`, `_common.py`, and 9 per-domain `*_cmd.py` modules.

**All 3 live-verified monkeypatch seams (MUST be re-exported in `cli/__init__.py` `__all__`):**
1. `run_price_fetch`:
   - `monkeypatch.setattr("ets2_realism.cli.run_price_fetch", _boom_fetch)` `[VERIFIED: tests/test_fetch_fx.py:594]`
   - `monkeypatch.setattr(cli_mod, "run_price_fetch", _spy_run_price_fetch)` & `orig_run_price_fetch` `[VERIFIED: tests/test_fetch_pipeline.py:2310,2332]`
2. `validate_law_registry`:
   - `monkeypatch.setattr("ets2_realism.cli.validate_law_registry", _boom)` `[VERIFIED: tests/test_publish_release.py:511]`
3. `resolve_bundled_path`:
   - `monkeypatch.setattr(cli_mod, "resolve_bundled_path", _fail_if_called)` `[VERIFIED: tests/test_fetch_pipeline.py:1708]`
   - `monkeypatch.setattr(cli_mod, "resolve_bundled_path", _fail_resolve)` `[VERIFIED: tests/test_fetch_pipeline.py:2367]`

**Dynamic resolution pattern inside `cli/*_cmd.py` (cycle-free + `basedpyright --strict` clean):**
- In `cli/__init__.py`:
  ```python
  from ets2_realism.fetch import run_price_fetch
  from ets2_realism.paths import resolve_bundled_path
  from ets2_realism.registry import validate_law_registry

  __all__ = [
      "CommandHandler",
      "build_parser",
      "main",
      "resolve_bundled_path",
      "run_price_fetch",
      "validate_law_registry",
  ]
  ```
- Inside handler bodies (NOT top-level module scope!) in `fetch_cmd.py`, `registry_cmd.py`, `validate_cmd.py`, `audit_cmd.py`:
  ```python
  import ets2_realism.cli as cli_pkg
  report = cli_pkg.run_price_fetch(...)
  ```
  - **Important invariant from Phase 8 (`LO-01`):** `cli/fetch_cmd.py` must NEVER call `cli_pkg.resolve_bundled_path()` (so `fetch --fx-only` does not eagerly touch bundled baselines, preserving `test_fetch_pipeline.py:1693-1723`).
- **`cli/audit_cmd.py` sole-importer rule:** `cli/__init__.py` imports ONLY `from ets2_realism.cli.audit_cmd import register_audit_parser`. Neither `cli/__init__.py`, `cli/_common.py`, nor any of the other 8 `*_cmd.py` modules imports `ets2_realism.audit`.
- **Shared helpers in `cli/_common.py`:**
  - `CommandHandler = Callable[[argparse.Namespace], int]`
  - `_make_help_handler(subparser: argparse.ArgumentParser) -> CommandHandler`
  - `_parse_iso_date_arg(raw_date: str | None, *, flag_name: str = "--date") -> date | None`
  - `_write_bytes_atomic(path: Path, data: bytes) -> None`
  - `add_registry_path_args(parser: argparse.ArgumentParser, *, include_baseline: bool = True) -> None` (note: `audit osm-speeds` passes `include_baseline=False` because it has `--laws-dir` and `--mappings` only `[VERIFIED: src/ets2_realism/cli.py:1898-1909]`)
  - `add_baseline_dir_arg(parser: argparse.ArgumentParser) -> None` (used by `validate workshop`, `validate local`, `fetch`)
  - `add_prices_lock_arg(parser: argparse.ArgumentParser, *, help_text: str) -> None`
  - `add_author_arg(parser: argparse.ArgumentParser) -> None`
  - `add_json_arg(parser: argparse.ArgumentParser, help_text: str) -> None`

### Pattern 4: Dynamic AST DAG Walls & 3-Field GPL-Free Lockfile Gate (`tests/test_cli_scaffold.py`)

**What:** Modernize `tests/test_cli_scaffold.py` (`388` LOC) so routine minor dependency bumps or future v2 subpackages never break scaffold tests while strengthening architectural and licensing security walls.

1. **Dynamic AST discovery & walls:**
   - Extract `_scan_file_forbidden_imports(py_file: pathlib.Path, *, forbidden_roots, forbidden_ets2r_subpackages) -> list[str]` from `_scan_forbidden_imports()` `[VERIFIED: tests/test_cli_scaffold.py:249-297]` so both directory and single-file scans share identical `ast.Import` / `ast.ImportFrom` (including relative `node.level > 0`) handling.
   - Dynamically discover all package directories under `src/ets2_realism/`:
     ```python
     discovered_subpkgs = sorted(
         entry.name
         for entry in src_root.iterdir()
         if entry.is_dir() and entry.name != "__pycache__" and (entry / "__init__.py").is_file()
     )
     ```
   - Enforce 4 wall families:
     1. Existing 6 offline `wall_specs` (`validate`, `merge`, `package`, `publish`, `normalize`, `registry`) `[VERIFIED: tests/test_cli_scaffold.py:305-314]` + `audit/` outbound wall `[VERIFIED: tests/test_cli_scaffold.py:351-360]`.
     2. Universal `audit/` quarantine wall across every dynamically discovered subpackage `subpkg not in {"audit", "cli"}` + top-level `src/ets2_realism/__init__.py`.
     3. **Top-of-DAG `cli/` wall:** Every dynamically discovered subpackage `subpkg != "cli"` (including `audit/`) + `src/ets2_realism/__init__.py` has zero imports of `ets2_realism.cli`.
     4. **Intra-`cli/` quarantine wall:** Assert `(src_root / "cli" / "audit_cmd.py").is_file()`, scan every other `.py` file under `src/ets2_realism/cli/` for zero imports of `ets2_realism.audit`, and verify `audit_cmd.py` is the only file in `cli/` referencing `ets2_realism.audit`.
   - Keep `test_paths_module_is_stdlib_only_leaf()` intact `[VERIFIED: tests/test_cli_scaffold.py:363-387]`.
2. **GPL-free `uv.lock` gate (`test_zero_gpl_dependencies_in_lockfile_and_metadata`):**
   - Extract normalized direct runtime dependency names from `pyproject.toml` (`[project].dependencies`) via `re.split(r"[<>=!~;\s\[]", spec, 1)[0].strip().lower()`.
   - Parse all package names from `uv.lock` `[[package]]`.
   - For every package name:
     - Look up `importlib.metadata.metadata(pkg)`. On `PackageNotFoundError`: fail if `pkg` (normalized) is in direct runtime dependencies; otherwise skip (platform-conditional dev/transitive dep like Windows-only `colorama` on Linux CI).
     - Inspect all three fields: `License-Expression`, `License`, and all `Classifier` entries starting with `"License ::"`.
     - Fail if all three are empty/blank (silent unlicensed dependency).
     - Fail if any value matches `_COPYLEFT_LICENSE_RE = re.compile(r"\b(?:A|L)?GPL(?:v?\d|\b)|GNU\s+(?:Affero\s+|Lesser\s+)?General\s+Public\s+License", re.IGNORECASE)`.

### Pattern 5: Anti-Mutation-Guarded Session Fixtures (`tests/_fixtures.py` + `tests/conftest.py`)

**What:** Share expensive read-only artifacts once per pytest session across all 8 heavy test modules without risking cross-test state bleed or `basedpyright --strict` import errors.

- **`tests/__init__.py` + `tests/_fixtures.py`:**
  - Empty `tests/__init__.py` causes pytest to add `REPO_ROOT` to `sys.path` and matches `basedpyright`'s workspace root resolution, making `from tests._fixtures import SessionBaselines, clone_workshop, rebuild_zip_with_mutations` valid in **both** `pytest` and `basedpyright --strict` without touching `pyproject.toml`'s `pythonpath = ["src"]` (asserted in `test_cli_scaffold.py:156`).
  - `tests/conftest.py` imports and re-exports `SessionBaselines`, `clone_workshop`, `rebuild_zip_with_mutations` from `tests._fixtures` and defines all 4 session fixtures:
    1. `session_baselines` (`scope="session"`) → `SessionBaselines(countries, speeds, locales, fuel_boards)`.
    2. `session_law_registry` (`scope="session"`) → `load_law_registry(LAWS_DIR, MAPPINGS_PATH)`.
    3. `session_core_editions` (`scope="session"`) → builds Summer & Winter with `package_version="1.62-2026.47"` into `tmp_path_factory.mktemp("session_core_dist")`.
       - **Teardown anti-mutation guard:** Captures before `yield` and asserts identical after `yield`:
         - `compute_workshop_canonical_sha256(info.workshop_dir)` (canonical tree digest)
         - `hashlib.sha256((info.workshop_dir / "universal" / "manifest.sii").read_bytes()).hexdigest()` (catches even `package_version`-only edits!)
         - `hashlib.sha256(info.local_zip_path.read_bytes()).hexdigest()` (full ZIP digest)
    4. `session_minimal_workshop_summer` (`scope="session"`) → clones `session_core_editions["summer"].workshop_dir` into `tmp_path_factory.mktemp("minimal_ws_summer")`, deletes `universal/def/sign/board/` and `universal/locale/` (76 files total: `versions.sii`, `manifest.sii`, `mod_icon.jpg`, `description.txt`, 36 `.sui`, 36 `speed_limits.sii`), asserts canonical + raw `manifest.sii` SHA-256 unchanged on teardown.

**8-Module Migration Map (verified against live test files):**
1. `tests/test_validate_workshop.py`:
   - Remove module-scoped `built_editions`, `_clone_workshop`, `_rebuild_zip_with_mutations`; consume `session_core_editions` + `session_minimal_workshop_summer` + `clone_workshop`/`rebuild_zip_with_mutations` from `tests._fixtures`.
   - Use `session_core_editions` for positive full-baseline tests, CLI `validate` tests (CLI resolves bundled `baseline_dir` by default), local ZIP tests, totem/board/locale tests, and profile `promods`/`combo` tests.
   - Use `session_minimal_workshop_summer` (76 files, 87% smaller) for `baseline_dir=None` negative SCS tests (`00001`–`00010`, `WARN 00001`, `WARN 00002`, root links, extensionless files, unquoted strings, manifest/icon/versions mutations).
2. `tests/test_validate_invariants.py`:
   - Remove duplicate module-scoped `built_editions` and `baselines`; consume `session_core_editions` and `session_baselines`.
3. `tests/test_license_taint_gate.py`:
   - In `test_generated_snapshots_and_built_core_packages_pass_license_taint_gate`, consume `session_core_editions` instead of rebuilding both editions; keep full combined `scan_repo_and_artifacts_for_taint()` across all 4 packages, then run `scan_package_for_taint()` on 1 Workshop dir (`summer.workshop_dir`) + 1 local ZIP (`winter.local_zip_path`) instead of redundant 4-package double scanning.
4. `tests/test_package_builder.py`:
   - In `test_build_core_editions_workshop_tree_and_local_zip_contracts`, consume `session_core_editions` (assert `info.workshop_dir.parts[-2:] == ("workshop", edition)` and `info.local_zip_path.parts[-2:] == ("local", expected_zip_names[edition])` and `info.package_version == "1.62-2026.47"`).
   - In `test_build_core_editions_is_byte_deterministic_across_independent_runs`, compare `session_core_editions` against 1 fresh `build_core_editions(..., package_version=session_core_editions["summer"].package_version)` (cuts 9 builds → 5 builds while proving full byte-for-byte determinism!).
5. `tests/test_publish_ledger.py`:
   - `test_canonical_sha256_ignores_manifest_package_version_only`: reuse `session_core_editions["summer"]` (`"1.62-2026.47"`) as `built_a`, build only `built_b` (`"1.62-2026.48"`).
   - `test_canonical_sha256_detects_single_byte_mutation` (5-way parametrized): `clone_workshop(session_core_editions["winter"].workshop_dir, tmp_path / "winter_mut")` instead of rebuilding Winter 5 times.
   - `test_canonical_sha256_rejects_directory_junction`: read-only `session_core_editions["summer"].workshop_dir` (cuts 7 builds → **1 build**!).
6. `tests/test_publish_release.py`:
   - Inject `session_law_registry` and `session_baselines` into the 7 pure changelog/diff tests that currently call `load_law_registry(LAWS_DIR, MAPPINGS_PATH)` and re-parse baseline JSONs (`lines 64, 409, 455, 521, 805, 942, 983` `[VERIFIED: grep tests/test_publish_release.py]`).
7. `tests/test_promods_builder.py`:
   - Add a module-scoped `synthetic_promods_mod_dir` fixture calling `_create_synthetic_promods_mod_dir(tmp_path_factory.mktemp("pm_mod"))` (read-only) so the 7 tests calling `_create_synthetic_promods_mod_dir()` (`lines 501, 546, 599, 656, 762, 821, 851`) share one synthetic ProMods mod directory (mutating tests clone into `tmp_path`).
8. `tests/test_compose_local.py`:
   - Keep `no_totems=False` (full totems) on primary E2E combo tests and hardcoded-totem tests; pass `no_totems=True` on focused load-order, self-exclusion, nested `@include`, `anchor_year`, missing-mod-dir, and `--strict-protected` tests that do not assert totem boards/locales.

### Anti-Patterns to Avoid
- **Never mutate a session fixture in place:** Always `clone_workshop(src, tmp_path / ...)` before modifying any file; the teardown SHA-256 guard will catch any violation loudly.
- **Never `import conftest` from test modules:** Causes `basedpyright --strict` `reportMissingImports` and pytest plugin double-loading; import shared helpers/types from `tests._fixtures`.
- **Never import `ets2_realism.cli` from a domain subpackage** or `ets2_realism.audit` from anywhere outside `src/ets2_realism/cli/audit_cmd.py` and `src/ets2_realism/audit/`.
- **Never add `--cov` to `[tool.pytest.ini_options].addopts`:** Keeps default local `pytest` un-instrumented and fast (`D-08`).
- **Never enable `branch = true` on Python 3.12:** Triggers `CoverageWarning (no-sysmon)` and silent fallback to slow `ctrace`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Single-pass SII BOM/CRLF + structural hygiene | Custom regex or second `validate_sii_hygiene(raw)` pass | Phase 6 `SiiDocument.parse()` + `doc.all_diagnostics` + `parse_*(doc)` `[VERIFIED: src/ets2_realism/sii/document.py:44-89]` | Already captures pre-normalization `utf8_bom`/`non_lf_line_ending` and reuses `self._scan` with 0 extra lex scans. |
| Workshop tree integrity digest for teardown guard | Ad-hoc `os.walk` string concatenation | `compute_workshop_canonical_sha256()` `[VERIFIED: src/ets2_realism/publish/ledger.py:65-115]` + raw `manifest.sii` SHA-256 | Length-prefixed, POSIX-normalized, junction/symlink-safe canonical hash already shipped and tested. |
| Python import wall analysis | Regex grep over `.py` files | Stdlib `ast.parse()` / `ast.walk()` extending `_scan_forbidden_imports()` `[VERIFIED: tests/test_cli_scaffold.py:249-297]` | Handles multi-line imports, relative `from .. import ...`, and never false-positives on comments/docstrings. |
| Lockfile & TOML parsing | Custom line-splitting parser | Stdlib `tomllib.loads()` + `importlib.metadata.metadata()` | Native Python 3.12 TOML 1.0 parser and PEP 566/639 metadata reader. |
| Fast line coverage tracing | Custom `sys.settrace` hook | `coverage.py 7.17.3` `[tool.coverage.run]` `core = "sysmon"`, `branch = false` | Uses CPython 3.12 PEP 669 `sys.monitoring` for near-native speed with zero warnings. |

**Key insight:** Every underlying primitive needed by Phase 9 (`SiiDocument.all_diagnostics`, `SiiDocument` parser overloads, `compute_workshop_canonical_sha256`, `_scan_forbidden_imports`, `coverage` `sysmon`) already exists in the codebase or locked environment — Phase 9 composes them cleanly without inventing new machinery.

## Runtime State Inventory

> Phase 9 replaces `src/ets2_realism/cli.py` with the `src/ets2_realism/cli/` package and splits `src/ets2_realism/validate/workshop.py` into 3 modules.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None — verified by inspecting `state/prices.lock.json`, `state/published.json`, and `data/`; no serialized data embeds Python module paths (`cli.py` or `validate/workshop.py`). | None. |
| Live service config | None — verified by grepping `.github/workflows/*.yml`; workflows invoke the console script `ets2-realism` (`ets2_realism.cli:main`), which resolves identically against `cli/__init__.py`. | None (workflow SHA/heredoc/cov updates are deferred to Phase 10). |
| OS-registered state | None — verified no Task Scheduler / systemd / launchd jobs exist for this repo. | None. |
| Secrets/env vars | None — no env var names change (`ETS2_*_DIR`, `TANKERKOENIG_API_KEY`, etc. untouched); `COVERAGE_CORE=sysmon` is an optional CLI env var documented for coverage runs. | None. |
| Build artifacts / installed packages | 1. `src/ets2_realism/__pycache__/cli.cpython-312.pyc` (orphaned bytecode once `src/ets2_realism/cli.py` is deleted via `git rm`).<br>2. `.venv/Scripts/ets2-realism.exe` / editable `.pth` install points to `ets2_realism.cli:main` (works seamlessly once `cli.py` is removed and `cli/__init__.py` exists; verify `test_wheel_packaging.py` builds a clean wheel containing `ets2_realism/cli/*.py` and NOT `cli.py`).<br>3. `.coverage` / `.coverage.*` SQLite files created at repo root during `--cov` runs. | 1. Delete `src/ets2_realism/cli.py` via `git rm` (and remove stale `__pycache__/cli.cpython-*.pyc` if present).<br>2. Run `test_wheel_packaging.py` to prove fresh wheels package `ets2_realism/cli/` cleanly.<br>3. Add `.coverage` and `.coverage.*` to `.gitignore`. |

## Common Pitfalls

### Pitfall 1: `basedpyright --strict` Fails on `from conftest import ...`
**What goes wrong:** Test files importing `SessionBaselines` or `clone_workshop` directly via `from conftest import ...` fail `basedpyright --strict` with `reportMissingImports: Import "conftest" could not be resolved`, and violate pytest's guidance against importing `conftest.py` directly.
**Why it happens:** `pyproject.toml:72-81` sets `include = ["src", "tests"]` with no `extraPaths` and `pythonpath = ["src"]` (which `test_cli_scaffold.py:156` asserts).
**How to avoid:** Create empty `tests/__init__.py` + `tests/_fixtures.py` housing `SessionBaselines`, `clone_workshop`, `rebuild_zip_with_mutations`, and path constants; import and re-export them from `tests/conftest.py`; have test modules import types/helpers via `from tests._fixtures import ...`.
**Warning signs:** `uv run --offline basedpyright` reporting `reportMissingImports` on test imports.

### Pitfall 2: Naive `\bGPL\b` Regex Misses `GPLv3` / `LGPLv2.1` & Cross-Platform `colorama` Failure
**What goes wrong:** (a) `\b(?:A|L)?GPL\b` misses `GPLv3`, `LGPLv2.1`, and `AGPLv3` because `v` is a word character; (b) checking only `License-Expression` / `License` fails on 5 of 32 locked packages (`basedpyright`, `colorama`, `nodejs-wheel-binaries`, `pathspec`, `trove-classifiers`) that declare license exclusively in `Classifier`; (c) failing unconditionally on `PackageNotFoundError` breaks Linux CI (`ubuntu-latest`) where Windows-only `colorama` is not installed.
**Why it happens:** PEP 639 (`License-Expression`) is only partially adopted across PyPI ecosystems, and `uv.lock` is universal (multi-platform).
**How to avoid:** Use `re.compile(r"\b(?:A|L)?GPL(?:v?\d|\b)|GNU\s+(?:Affero\s+|Lesser\s+)?General\s+Public\s+License", re.IGNORECASE)` across all 3 headers (`License-Expression`, `License`, `Classifier` starting with `"License ::"`), fail on completely empty metadata across all 3 headers, and skip `PackageNotFoundError` ONLY for packages NOT in `[project].dependencies`.
**Warning signs:** Test passes locally on Windows but fails on `ubuntu-latest` with `PackageNotFoundError: colorama`, or fails to catch synthetic `GPLv3` test cases.

### Pitfall 3: Circular Import or `reportPrivateImportUsage` on `cli/` Monkeypatch Seams
**What goes wrong:** Top-level `import ets2_realism.cli as _cli` inside `cli/fetch_cmd.py` runs while `cli/__init__.py` is still importing `register_fetch_parser`, risking partially initialized module access; omitting `run_price_fetch`, `validate_law_registry`, `resolve_bundled_path` from `cli/__init__.py`'s `__all__` causes `basedpyright --strict` to emit `reportPrivateImportUsage`.
**Why it happens:** `cli/__init__.py` imports `register_*_parser` from every `*_cmd.py` at import time.
**How to avoid:** Explicitly list all 3 seam callables in `cli/__init__.py`'s `__all__`, and do `import ets2_realism.cli as cli_pkg` inside the runtime `_handle_*` function bodies in `fetch_cmd.py`, `registry_cmd.py`, `validate_cmd.py`, and `audit_cmd.py`.
**Warning signs:** `AttributeError: partially initialized module 'ets2_realism.cli'` or `basedpyright` `reportPrivateImportUsage`.

### Pitfall 4: `test_package_builder.py` Determinism Mismatch & `package_version` Mutation Blind Spot
**What goes wrong:** (a) `test_build_core_editions_is_byte_deterministic_across_independent_runs` calls `build_core_editions()` with `package_version=None` (using current UTC ISO week), which will not match `session_core_editions` (`package_version="1.62-2026.47"`); (b) `compute_workshop_canonical_sha256()` normalizes `package_version` to `"__CANONICAL__"`, so a teardown guard using only canonical SHA-256 would miss a mutation to `package_version` inside `universal/manifest.sii`.
**Why it happens:** Canonical hashing intentionally ignores `package_version` for weekly no-op diff gating (`src/ets2_realism/publish/ledger.py:47-57`).
**How to avoid:** Pass `package_version=session_core_editions["summer"].package_version` on the fresh second build in `test_package_builder.py`, and include raw `universal/manifest.sii` SHA-256 alongside canonical SHA-256 and `local_zip` SHA-256 in the `session_core_editions` teardown guard.
**Warning signs:** Determinism test fails with different `manifest.sii` bytes or `local_zip_sha256`.

### Pitfall 5: Over-Applying `session_minimal_workshop_summer` to Full-Baseline / CLI / Totem Tests
**What goes wrong:** Passing `session_minimal_workshop_summer` (76 files, no `def/sign/board/` or `locale/`) to any test that passes `baseline_dir=BASELINE_DIR` or invokes `ets2-realism validate workshop` (which resolves bundled `baseline_dir` by default!) fails with `ETS2R-INV-TOTEM` missing-board/locale errors.
**Why it happens:** `validate_totem_invariants()` runs whenever `bl_fuel_boards is not None and bl_locales is not None` `[VERIFIED: src/ets2_realism/validate/workshop.py:1248-1256]`.
**How to avoid:** Restrict `session_minimal_workshop_summer` strictly to `baseline_dir=None` negative SCS tests in `tests/test_validate_workshop.py` (which never touch boards/locales); keep `session_core_editions` for all positive, baseline, ZIP, totem, and CLI tests.
**Warning signs:** Unexpected `ETS2R-INV-TOTEM` errors in negative SCS tests.

### Pitfall 6: Untracked `.coverage` File After `--cov` Runs
**What goes wrong:** Running `COVERAGE_CORE=sysmon uv run --offline pytest --cov=ets2_realism ...` writes `.coverage` into the repo root, leaving a dirty working tree because `.gitignore` (`lines 1-23`) currently lacks `.coverage` and `.coverage.*`.
**Why it happens:** `coverage.py` defaults to writing `.coverage` in CWD.
**How to avoid:** Add `.coverage` and `.coverage.*` to `.gitignore` in the `ARCH-04` plan.
**Warning signs:** `git status` shows untracked `.coverage`.

## Code Examples

### 1. Single-Pass `_parse_and_record_sii_hygiene()` (`src/ets2_realism/validate/_manifest.py`)
```python
# Source: Composed from verified SiiDocument.parse / all_diagnostics (sii/document.py:44-89)
# and existing SCS mapping (validate/workshop.py:257-288)
def _parse_and_record_sii_hygiene(
    raw: bytes,
    rel_path: str,
    *,
    require_siinunit: bool,
    collector: ValidationCollector,
) -> SiiDocument | None:
    """Validate binary magic + SII hygiene in a single parse; return ``SiiDocument`` or ``None``."""
    if detect_3nk(raw):
        collector.error("00004", rel_path, "3nK\\x01 obfuscated SII/SUI payload is not allowed")
        return None

    magic_err = _detect_unsupported_binary_magic(raw)
    if magic_err is not None:
        collector.error("00007", rel_path, magic_err)
        return None

    try:
        doc = SiiDocument.parse(raw, require_siinunit=require_siinunit)
    except SiiEncodingError as exc:
        collector.error("00004", rel_path, str(exc))
        return None

    for diag in doc.all_diagnostics:
        if diag.code in {"path_backslash", "path_parent_traversal"}:
            code = "00003"
        elif diag.code in {"unit_segment_invalid", "unit_segment_too_long"}:
            code = "00007"
        else:
            code = "00004"
        collector.error(
            code,
            rel_path,
            f"{diag.code} at {diag.line}:{diag.column}: {diag.message}",
        )
    return doc
```

### 2. Single-Pass `_validate_sii_entry()` (`src/ets2_realism/validate/_contents.py`)
```python
# Source: Composed from validate/workshop.py:1054-1197 + Phase 6 SiiDocument parser overloads
doc = _parse_and_record_sii_hygiene(
    raw,
    display_path,
    require_siinunit=require_siinunit,
    collector=collector,
)
if doc is None:
    return  # 3nK / SCS# / AEM! / invalid UTF-8 already reported; skip redundant domain parse

if doc.find_units(class_name="mod_package"):
    collector.error(
        "00003",
        display_path,
        "mod_package unit is only allowed inside manifest.sii",
    )

# Pass `doc` directly -> 0 additional scan_sii_structure() calls!
country_model = parse_country_data(doc)
# speed_model = parse_speed_limits(doc)
# board_model = parse_sign_board(doc)
# loc_entries = parse_localization_db(doc)
```

### 3. Single-Pass Scan-Count Spy Unit Test (Verifies 3× Reduction)
```python
# Source: Pattern verified in tests/test_sii_document.py:372-373 & tests/test_sii_speed_limits.py:289
import ets2_realism.sii.document as doc_mod
import ets2_realism.sii.hygiene as hygiene_mod
from ets2_realism.sii.lexer import scan_sii_structure as real_scan

def test_single_pass_sii_scan_count_core_workshop_and_local_zip(
    session_core_editions: dict[str, BuiltEditionPaths],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = 0

    def _counting_scan(text: str, *, require_siinunit: bool = False):
        nonlocal calls
        calls += 1
        return real_scan(text, require_siinunit=require_siinunit)

    monkeypatch.setattr(doc_mod, "scan_sii_structure", _counting_scan)
    monkeypatch.setattr(hygiene_mod, "scan_sii_structure", _counting_scan)

    ws_report = validate_workshop_package(
        session_core_editions["summer"].workshop_dir,
        baseline_dir=BASELINE_DIR,
    )
    assert ws_report.ok is True
    # 577 .sii/.sui files (versions.sii + manifest.sii + 36 .sui + 36 speed_limits + 460 boards + 43 locales)
    assert calls == 577

    calls = 0
    zip_report = validate_local_zip(
        session_core_editions["summer"].local_zip_path,
        baseline_dir=BASELINE_DIR,
    )
    assert zip_report.ok is True
    # 576 .sii/.sui files (no versions.sii in local ZIP)
    assert calls == 576
```

### 4. Copyleft-Free `uv.lock` Gate (`tests/test_cli_scaffold.py`)
```python
_COPYLEFT_LICENSE_RE = re.compile(
    r"\b(?:A|L)?GPL(?:v?\d|\b)|GNU\s+(?:Affero\s+|Lesser\s+)?General\s+Public\s+License",
    re.IGNORECASE,
)

def test_zero_gpl_dependencies_in_lockfile_and_metadata() -> None:
    pyproject_raw = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text("utf-8"))
    direct_runtime = {
        _normalize_dep_name(spec)
        for spec in _as_str_list(_as_table(pyproject_raw["project"])["dependencies"])
    }
    lock_data = tomllib.loads((REPO_ROOT / "uv.lock").read_text("utf-8"))
    locked_names = sorted(
        {
            str(_as_table(entry)["name"])
            for entry in cast(list[object], lock_data["package"])
            if isinstance(_as_table(entry).get("name"), str)
        }
    )

    audited_direct: set[str] = set()
    for pkg_name in locked_names:
        norm = pkg_name.lower().replace("_", "-")
        try:
            meta = importlib.metadata.metadata(pkg_name)
        except importlib.metadata.PackageNotFoundError:
            assert norm not in direct_runtime, f"Direct runtime dependency missing: {pkg_name}"
            continue

        if norm in direct_runtime:
            audited_direct.add(norm)

        license_expr = (meta.get("License-Expression") or "").strip()
        license_hdr = (meta.get("License") or "").strip()
        license_classifiers = [
            c.strip()
            for c in (meta.get_all("Classifier") or [])
            if c.startswith("License ::")
        ]
        all_fields = [v for v in (license_expr, license_hdr, *license_classifiers) if v]
        assert all_fields, f"Package {pkg_name!r} has empty license metadata across all 3 headers"
        for field_val in all_fields:
            assert _COPYLEFT_LICENSE_RE.search(field_val) is None, (
                f"Forbidden copyleft license in {pkg_name!r}: {field_val!r}"
            )

    assert direct_runtime <= audited_direct
```

### 5. `[tool.coverage.*]` Configuration (`pyproject.toml`)
```toml
[tool.coverage.run]
source = ["ets2_realism"]
branch = false  # Python 3.12 PEP 669 sysmon supports line coverage without ctrace fallback; revisit on 3.14+
core = "sysmon"
omit = ["*/__main__.py"]

[tool.coverage.report]
show_missing = true
skip_covered = true
exclude_also = [
    "if __name__ == .__main__.:",
    "if TYPE_CHECKING:",
    "\\.\\.\\.",
]
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `coverage.py` default `ctrace` on Python 3.12 | `core = "sysmon"` (`branch = false`) via PEP 669 | Python 3.12 / `coverage >= 7.6` (verified on `7.17.3`) | Near-native test runtime with zero `CoverageWarning`; `--cov-branch` deferred to Python 3.14+. |
| Triple SII lexing (`validate_sii_hygiene` + `SiiDocument.parse` + `parse_*(raw)`) | Single-pass `SiiDocument.parse()` + `doc.all_diagnostics` + `parse_*(doc)` | Phase 6 (`PERF-03`) → wired in Phase 9 (`ARCH-01`) | 3× fewer `scan_sii_structure()` calls (`1,729 → 577` on Core Workshop validation). |
| Single `License` header check | 3-header check (`License-Expression`, `License`, `Classifier`) | PEP 639 (adopted across modern hatchling/uv wheels) | Catches both modern SPDX expressions and legacy Classifier-only wheels (5/32 packages in `uv.lock`). |
| Monolithic `cli.py` holding `ets2_realism.audit` import | Modular `cli/` package with `cli/audit_cmd.py` sole `audit/` importer | Phase 9 (`ARCH-02`, `ARCH-03`) | Enforces AST-verified intra-`cli/` quarantine and lets Phase 10 add `publish/audit format-summary` cleanly. |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Full offline suite line coverage under `COVERAGE_CORE=sysmon` on Windows / `ubuntu-latest` is expected around ~88–92% (comfortably above Phase 10's `--cov-fail-under=85` floor). | Validation Architecture | Low — Phase 9 (`D-08`) explicitly measures and records the exact baseline percentage on the full offline suite before Phase 10 locks `--cov-fail-under=85` into `ci.yml`. |

## Open Questions

None — all architectural boundaries, monkeypatch seams, SII parser overloads, `uv.lock` license fields, and `sysmon` runtime behaviors have been verified directly against the repository and active `.venv`.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python (`python.exe` in `.venv`) | All Phase 9 work | ✓ | `3.12.13` `[VERIFIED: .venv\Scripts\python.exe]` | — |
| `pytest` | Test suite & session fixtures | ✓ | `9.2.0` `[VERIFIED: .venv\Scripts\python.exe -m pytest --version]` | — |
| `pytest-cov` / `coverage` | `ARCH-04` `sysmon` coverage baseline | ✓ | `7.1.0` / `7.17.3` `[VERIFIED: .venv\Scripts\python.exe]` | — |
| `ruff` | Lint & format gate | ✓ | `0.17.5` `[VERIFIED: .venv\Scripts\python.exe -m ruff --version]` | — |
| `basedpyright` | Strict type-check gate | ✓ | `1.40.2` `[VERIFIED: .venv\Scripts\python.exe -m basedpyright --version]` | — |
| `uv` | Offline runner & wheel build | ✓ | Installed (`uv run --offline`) | `.venv\Scripts\python.exe -m ...` if `.venv\Scripts\ets2-realism.exe` is locked |

**Missing dependencies with no fallback:** None.
**Missing dependencies with fallback:** None.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | `pytest 9.2.0` + `pytest-cov 7.1.0` + `coverage 7.17.3` `[VERIFIED: .venv\Scripts\python.exe]` |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options]`, adding `[tool.coverage.run]` & `[tool.coverage.report]`) |
| Quick run command | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_validate_workshop.py -q --tb=short` |
| Full offline suite command | `uv run --offline python -u -m pytest -q --tb=short -m "not local_ets2 and not local_promods"` |
| Static quality gates | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright` |
| Coverage baseline command (`D-08`) | `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest -m "not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ARCH-01 | `validate/workshop.py` split (`_manifest.py`, `_contents.py`, facade `workshop.py`), single-pass SII scan count (`577` Workshop / `576` local ZIP / `74` minimal), `ZipArchive` seam, Layer 8 isolation | unit + integration | `uv run --offline python -u -m pytest tests/test_validate_workshop.py tests/test_validate_invariants.py -q --tb=short` | ✅ (add single-pass scan-count test in `test_validate_workshop.py`) |
| ARCH-01 | `merge/compose.py` 5-stage decomposition preserves public exports, `merge/` AST wall, and all combo behaviors | integration | `uv run --offline python -u -m pytest tests/test_compose_local.py tests/test_cli_scaffold.py -q --tb=short` | ✅ |
| ARCH-02 | `cli/` package replaces `cli.py`, `ets2_realism.cli:main` & `build_parser`, 3 monkeypatch seams (`run_price_fetch`, `validate_law_registry`, `resolve_bundled_path`), `cli/audit_cmd.py` sole `audit/` importer, standalone wheel smoke | unit + integration | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py tests/test_fetch_fx.py tests/test_fetch_pipeline.py tests/test_publish_release.py tests/test_wheel_packaging.py -q --tb=short` | ✅ |
| ARCH-03 | Dynamic version/layout/dependency checks, dynamic universal `audit/` + top-of-DAG `cli/` + intra-`cli/` `audit_cmd.py`-only AST walls, GPL-free `uv.lock` 3-header license gate | unit / contract | `uv run --offline python -u -m pytest tests/test_cli_scaffold.py -q --tb=short` | ✅ (modernize & add `test_zero_gpl_dependencies_in_lockfile_and_metadata` + intra-`cli/` wall assertions) |
| ARCH-04 | `tests/conftest.py` + `tests/_fixtures.py` anti-mutation-guarded session fixtures across 8 heavy modules, `[tool.coverage.*]` `sysmon` config with zero `CoverageWarning` | integration + coverage | `COVERAGE_CORE=sysmon uv run --offline python -u -m pytest -m "not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning` | ❌ Wave 0 (`tests/__init__.py`, `tests/_fixtures.py`, `tests/conftest.py` to be created) |

### Sampling Rate
- **Per task commit:** Targeted test files for the modified domain + `uv run --offline ruff check && uv run --offline basedpyright`
- **Per wave merge:** Full offline suite (`uv run --offline python -u -m pytest -q --tb=short -m "not local_ets2 and not local_promods"`) + `ruff` + `basedpyright`
- **Phase gate:** Full offline suite green under `COVERAGE_CORE=sysmon --cov=ets2_realism --cov-report=term-missing:skip-covered -W error::coverage.exceptions.CoverageWarning`, `test_wheel_packaging.py` green, `ets2-realism audit taint --json` green, and baseline coverage % recorded in Phase 9 verification report.

### Wave 0 Gaps
- [ ] `tests/__init__.py` — package marker enabling clean `from tests._fixtures import ...` under `pytest` and `basedpyright --strict`
- [ ] `tests/_fixtures.py` — `SessionBaselines`, `clone_workshop()`, `rebuild_zip_with_mutations()`, shared repo path constants
- [ ] `tests/conftest.py` — `session_baselines`, `session_law_registry`, `session_core_editions` (teardown SHA-256 guard), `session_minimal_workshop_summer` (76-file clone + teardown SHA-256 guard)
- [ ] Single-pass `scan_sii_structure` call-count test in `tests/test_validate_workshop.py` (covers `ARCH-01` 3× speedup contract)
- [ ] `test_zero_gpl_dependencies_in_lockfile_and_metadata` + `cli/` top-of-DAG & intra-`cli/` quarantine wall tests in `tests/test_cli_scaffold.py` (covers `ARCH-03`)

## Security Domain

`security_enforcement` is enabled (`security_asvs_level: 2`) `[VERIFIED: .planning/config.json:41-43]`.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Offline CLI/library refactor; zero auth flows modified. |
| V3 Session Management | no | No session tokens or web sessions. |
| V4 Access Control | yes | AST-enforced clean-room quarantine walls (`audit/` isolated strictly to `cli/audit_cmd.py`; `cli/` top-of-DAG; `paths.py` stdlib-only leaf; 6 offline domain walls) + `assert_out_dir_not_tracked()` & `ensure_contained()` preserved verbatim in `merge/compose.py`. |
| V5 Input Validation | yes | Preserve all SCS path-traversal (`_has_unsafe_raw_path`), symlink/junction (`_is_unsafe_root_link`), ZIP bomb/compression (`_inspect_raw_zip`), JPEG decompression-bomb (`MAX_ICON_PIXELS`, `MAX_ICON_BYTES`), and strict UTF-8/3nK/AEM! checks across `validate/_{manifest,contents}.py` and `validate/workshop.py`; preserve `--timeout` / `--max-workers` / ISO date validation in `cli/`. |
| V6 Cryptography | yes | Use stdlib `hashlib.sha256` & `compute_workshop_canonical_sha256()` for deterministic ZIP verification and teardown anti-mutation guards; no custom crypto. |
| V14 Configuration & Supply Chain | yes | Automated `uv.lock` GPL-free 3-header license gate (`ARCH-03` `D-06`), `ETS2R-INV-LICENSE-TAINT` byte scanning preserved in `_manifest.py`, `_contents.py`, and `workshop.py`, and `redact_url_secrets()` preserved in `cli/fetch_cmd.py` and `cli/audit_cmd.py` exception handlers. |

### Known Threat Patterns for Python Offline Packager / Validator Refactor

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| License contamination / copyleft dependency drift (`GPL`/`AGPL`/`LGPL` or `CC BY-SA` taint) | Repudiation / Compliance Tampering | Enforce `test_zero_gpl_dependencies_in_lockfile_and_metadata` across `uv.lock` (all 3 metadata headers) and AST-quarantine `ets2_realism.audit` exclusively to `cli/audit_cmd.py`. |
| Path traversal / symlink / NTFS junction escape during validation or staging | Elevation of Privilege / Tampering | Preserve `_is_unsafe_root_link()`, `_has_unsafe_raw_path()`, `validate_rel_path()`, and `ensure_contained()` during `validate/` and `merge/compose.py` refactors. |
| Secret leakage in CLI error output (`TANKERKOENIG_API_KEY`, query tokens) | Information Disclosure | Preserve `redact_url_secrets(str(exc))` in `cli/fetch_cmd.py` and `cli/audit_cmd.py` (`test_fetch_fx.py:594-599`). |
| Test-fixture mutation causing silent false-green security/validator checks | Tampering | Guard `session_core_editions` and `session_minimal_workshop_summer` with teardown canonical + raw `manifest.sii` + ZIP SHA-256 assertions in `tests/conftest.py`. |

## Sources

### Primary (HIGH confidence — Verified Directly in Workspace)
- `D:/CODE/Ets2 Mod V2/.planning/phases/09-core-module-decomposition-shared-fast-fixtures-coverage-architecture/09-CONTEXT.md` — Locked decisions `D-01`..`D-08` and Phase 10 deferral boundaries.
- `D:/CODE/Ets2 Mod V2/.planning/REQUIREMENTS.md` — Requirements `ARCH-01`..`ARCH-04`.
- `D:/CODE/Ets2 Mod V2/.planning/research/v1.1-REFACTOR-CI.md` — v1.1 architecture, monkeypatch seam, fixture, and `sysmon` blueprint.
- `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/validate/__init__.py` — All 10 constants, manifest/contents/versions logic, `ZipArchive` mounting.
- `src/ets2_realism/sii/document.py`, `src/ets2_realism/sii/hygiene.py`, `src/ets2_realism/sii/{country,speed_limits,sign_board,localization}.py` — Phase 6 `all_diagnostics`, `_validate_scan_hygiene`, and `str | bytes | SiiDocument` overloads.
- `src/ets2_realism/merge/compose.py`, `src/ets2_realism/merge/__init__.py`, `src/ets2_realism/fetch/pipeline.py` — 5-stage target and Phase 8 6-stage structural precedent.
- `src/ets2_realism/cli.py`, `src/ets2_realism/publish/ledger.py`, `src/ets2_realism/package/builder.py`, `pyproject.toml`, `.gitignore`.
- `tests/{test_cli_scaffold,test_validate_workshop,test_validate_invariants,test_license_taint_gate,test_package_builder,test_publish_ledger,test_publish_release,test_promods_builder,test_compose_local,test_fetch_fx,test_fetch_pipeline,test_wheel_packaging}.py`.
- Live `.venv\Scripts\python.exe` verification of Python `3.12.13`, `pytest 9.2.0`, `pytest-cov 7.1.0`, `coverage 7.17.3`, `ruff 0.17.5`, `basedpyright 1.40.2`, `COVERAGE_CORE=sysmon` zero-warning execution, and all 32 `uv.lock` package license headers.

### Secondary (MEDIUM confidence)
- None needed — all technical facts were directly verified in-repo and against the live locked toolchain.

### Tertiary (LOW confidence)
- Estimated ~88–92% full-suite line coverage on `ubuntu-latest` (`[ASSUMED]`; will be measured directly during Phase 9 verification per `D-08`).

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — zero new packages; all locked tool versions and `sysmon` behavior verified live in `.venv`.
- Architecture: HIGH — every module boundary, export, monkeypatch seam, AST wall, and SII parser overload verified verbatim in source files.
- Pitfalls: HIGH — all 6 pitfalls empirically validated against `pyproject.toml`, `uv.lock`, `.gitignore`, and live test suites.

**Research date:** 2026-12-06
**Valid until:** 2027-01-05 (30 days; stable internal Python 3.12 codebase)
