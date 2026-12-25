# Phase 11: ETS2 Game-Patch Drift Detector & Baseline Refresh CLI - Research

**Researched:** 2026-12-13
**Domain:** Clean-Room ETS2 `1.62+` / `1.63+` HashFS v2 Archive Drift Detection, Downstream Registry Readiness Auditing, Guarded Atomic Baseline Refresh, and Baseline-Driven Invariant Validation (Python 3.12 + Pydantic v2, zero new PyPI dependencies)
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
#### 1. Baseline Directory Versioning & Refresh Target (`PATCH-03`)
- **D-01 — In-Place Refresh on `DEFAULT_BASELINE_REL` + 5-File Major.Minor Migration Checklist:** `baseline refresh` updates the active baseline directory in place (preserving `1.62.x` zero-churn updates and `_ets2_realism_data` wheel packaging). Whenever `old.manifest.game_version` and `new.manifest.game_version` differ in `major.minor` (e.g., `1.62` -> `1.63`), emit an explicit 5-file migration checklist naming `src/ets2_realism/paths.py`, `pyproject.toml`, `data/mappings/ets2_countries.json`, `src/ets2_realism/validate/_contents.py` (`EXPECTED_CORE_COUNTRY_SLUGS`), and `tests/test_wheel_packaging.py`.
- **D-02 — Non-Blocking `BREAKING` Refresh with Prominent Findings:** When `baseline refresh` detects `BREAKING` drift (new/removed country, identity/physics change, new speed-limit vehicle/lane class, or `dlc_*.scs` shipping country/board/locale definitions), still write the verified clean-room baseline JSONs (unless `--dry-run` is passed or `--verify-build` fails) and surface all `BREAKING` findings and the post-refresh checklist prominently; do not require a separate `--force` flag.
- **D-03 — Safe Default `--out-dir` Resolution:** When `--out-dir` is omitted on `baseline refresh`, resolve exclusively via `find_repo_root() / DEFAULT_BASELINE_REL`. When invoked outside an `ets2-country-realism` checkout (e.g., from a standalone wheel install), fail fast with a clear error requiring an explicit `--out-dir` outside `site-packages` (never falling back to CWD or `_ets2_realism_data`).
- **D-04 — Clean No-Op When Identical & Fresh Bootstrap Support:** If the target `--out-dir` already exists and matches the freshly extracted bundle byte-for-byte (`verify_baseline_bundle()` passes with zero diffs), exit `0` as a clean no-op without rewriting files on disk (still executing `--verify-build` if explicitly requested). If an explicit `--out-dir` does not exist yet, allow `baseline refresh` to initialize it atomically.

#### 2. Drift Taxonomy, `--fail-on-drift` & Expanded `dlc_*.scs` Probing (`PATCH-01`, `PATCH-02`, `PATCH-04`)
- **D-05 — 6-Domain Semantic Diff & `--fail-on-drift` Exit Code `2` Policy:** Keep pure bundle loading (`load_baseline_bundle`) and 6-domain semantic diffing (`diff_baseline_bundles` covering `version.scs`, `countries.json`, `speed_limits.json`, `fuel_boards.json`, `locales.json`, and `dlc_*.scs` probes) inside bottom-of-DAG `src/ets2_realism/baseline/diff.py` (zero imports from `normalize/`, `registry/`, `package/`, `validate/`, `cli/`). Classify findings into `BREAKING`, `ACTION_REQUIRED`, and `INFO`. When `--fail-on-drift` is passed to `ets2-realism baseline diff`, return exit code `2` iff at least one `BREAKING` or `ACTION_REQUIRED` finding is present (or any `--check-registry` readiness issue when `--check-registry` is enabled); ignore pure `INFO`-only drift (exit `0`). Keep exit code `1` for runtime/I/O/archive errors.
- **D-06 — Opt-In `--check-registry` on `baseline diff` + Automatic Post-Refresh Checklist:** Keep `--check-registry` opt-in on `ets2-realism baseline diff` (so plain `baseline diff` stays pure archive drift), while `ets2-realism baseline refresh` automatically runs and prints the readiness checklist at the end of every refresh/dry-run. In top-of-DAG `src/ets2_realism/cli/baseline_cmd.py`, implement the deterministic 5-point readiness checklist against the candidate bundle:
  1. `data/mappings/ets2_countries.json` (`baseline_game_version` drift, missing/extra core country slugs, `country_id` mismatches against `vanilla_1_62: true` entries)
  2. `data/laws/countries/` (missing law files for candidate countries + `validate_law_registry()` compatibility)
  3. `normalize/totem_catalog.py` (`classify_all_fuel_boards()` flagging every unmapped new `gas_*` / fuel board or spacer anomaly)
  4. `paths.py` (`DEFAULT_BASELINE_REL` `major.minor` mismatch + 5-file wheel/packaging migration checklist)
  5. `validate.EXPECTED_CORE_COUNTRY_SLUGS` (re-exported publicly from `ets2_realism.validate.workshop` / `ets2_realism.validate`) vs candidate baseline country slugs
- **D-07 — Structured `probe_dlc_archives()` Preserving Committed `1.62` `manifest.json` Schema v1:** Add a dedicated structured `probe_dlc_archives(game_dir)` function (and frozen Pydantic `DlcArchiveProbe` model) in `src/ets2_realism/baseline/extractor.py` that probes every `dlc_*.scs` archive with stripped-root HashFS v2 seeded prefixes (`def`, `base/def`, `def/country`, `base/def/country`, `def/sign/board`, `base/def/sign/board`, `locale`, `base/locale`) plus direct `exists()` probes for `def/country*.sii`. Explicitly distinguish benign AI traffic definitions (`def/country/<slug>/traffic*.sii`) from real pipeline-impacting payloads (`def/country.sii`, `def/country.*.sii`, `def/country/<slug>.sui`, `def/country/<slug>/speed_limits.sii`, fuel boards in `def/sign/board/*.sii`, and `locale/` entries). Surface real DLC country/speed/fuel-board/locale hits as `BREAKING` drift while keeping the 9 existing `1.62` traffic-only DLCs noise-free and keeping `BaselineManifest` schema v1 (`dlc_country_audit: dict[str, int]`) and committed `data/baselines/ets2_1.62_def/manifest.json` 100% byte-compatible. Never swallow `ProtectedPayloadError` or `UnsupportedCompressionError` when scanning `dlc_*.scs`.
- **D-08 — Extended `baseline diff` CLI Surface (`--markdown`, `--candidate-baseline-dir`):** Alongside `--game-dir`, `--baseline-dir`, `--check-registry`, `--json`, and `--fail-on-drift`, support:
  - `--markdown PATH` — atomically writes a UTF-8 no-BOM LF Markdown drift report to `PATH` (via `_write_bytes_atomic`).
  - `--candidate-baseline-dir PATH` — compares two baseline JSON directories completely offline without requiring a local Steam install (strictly mutually exclusive with `--game-dir`; returns exit `1` if both are supplied).

#### 3. Refresh Safety Guards & Transactional `--verify-build` (`PATCH-03`)
- **D-09 — Transactional Pre-Commit `--verify-build` & Windows-Safe Atomic Staging:** Implement `src/ets2_realism/baseline/refresh.py` using a sibling temporary staging directory (`tempfile.mkdtemp(dir=out_dir.parent, prefix=".ets2r-baseline-stage-")`):
  1. Write all 5 deterministic UTF-8 no-BOM LF JSONs into the staging directory and run `verify_baseline_bundle(bundle, staging_dir)` **before** touching `out_dir`.
  2. When `--verify-build` is requested, run the temp Summer + Winter `build_core_edition()` + Offline SCS Workshop Validator (`validate_workshop_package(..., baseline_dir=staging_dir)` + `validate_local_zip(..., baseline_dir=staging_dir)`) smoke gate in a separate temp build directory **against `staging_dir` BEFORE committing** (orchestrated via a callback passed from top-of-DAG `cli/baseline_cmd.py` so `baseline/refresh.py` preserves zero imports from `package/`/`validate/`/`registry/`). If `--verify-build` fails, abort with exit `1` leaving `out_dir` completely untouched. (If `--dry-run --verify-build` are combined, run the verification against `staging_dir` and discard `staging_dir` without committing.)
  3. On commit, swap the 4 payload JSONs first (`countries.json`, `speed_limits.json`, `fuel_boards.json`, `locales.json`) and `manifest.json` last via per-file `os.replace()`, then run post-commit `verify_baseline_bundle(bundle, out_dir)` and unconditionally clean up `staging_dir` in `finally:`.
- **D-10 — Hardened `--raw-cache-dir` & `_ets2_realism_data` / `site-packages` Guards:**
  - Tighten `extract_baseline()` in `src/ets2_realism/baseline/extractor.py` to reject `raw_cache_dir` **anywhere** inside `find_repo_root()` (expanding the existing `repo_root / "data"` check to all of `repo_root`, forcing raw `.sii`/`.sui` caches to an external/temp path). Omit `--raw-cache-dir` from `ets2-realism baseline refresh` so refresh remains strictly clean-room JSON only.
  - Add a shared `assert_safe_baseline_out_dir(out_dir)` guard invoked by **both** `baseline/refresh.py` and `write_baseline_bundle()` (protecting both `baseline refresh` and `baseline extract`) that refuses to write into `_ets2_realism_data`, the installed `ets2_realism` package tree, or any `site-packages` / `dist-packages` path segment.

#### 4. Baseline-Driven Validation & `1.63+` Regression Suite (`PATCH-04`)
- **D-11 — Baseline-Driven `leftside_traffic`/`imperial_units` & Version-Neutral Invariants:** In `src/ets2_realism/validate/invariants.py`:
  - Replace hardcoded `expected_imperial = slug == "uk"` and `expected_leftside = slug == "uk"` (`lines 171-192`) with pure baseline parity: `candidate.imperial_units != baseline.imperial_units` (`ETS2R-INV-IDENTITY`) and `candidate.leftside_traffic != baseline.leftside_traffic` (`ETS2R-INV-LEFTSIDE`), supporting Ireland (`leftside_traffic=True, imperial_units=False`) and any future DLC automatically.
  - Relax `ETS2R-INV-ICELAND` from exact `cand_axles != _ICELAND_AXLES` equality to a non-downgrade 5-axle 60t floor (`len(cand_axles) < len(_ICELAND_AXLES)` or any `cand_axles[idx] < _ICELAND_AXLES[idx]`, alongside the general `cand_axles[idx] < base_axles[idx]` check) so existing v1.0 Iceland regression tests stay green while `1.63+` baseline axle increases will not false-fail.
  - Make `"from 1.62 baseline"` / `"1.62 12-key locales.json whitelist"` diagnostic strings version-neutral (`"from baseline"`, `"baseline locales.json whitelist"`) after verifying no existing test asserts literal `"1.62"` in those messages.
- **D-12 — Synthetic `1.63` + Ireland DLC + Stripped-Root HashFS v2 Regression Suite:** Add `tests/test_baseline_diff_refresh.py` covering the full offline pipeline with synthetic ETS2 `1.63.0.0` archives (including a synthetic `ireland.sui` with `leftside_traffic: true, imperial_units: false`, an unmapped `gas_ie_hvo.sii` board, a stripped-root HashFS v2 `dlc_ireland.scs` containing `def/country/`, `def/sign/board/`, and `locale/`, and a benign `dlc_traffic_only.scs` containing `def/country/italy/traffic.it.sii`), verifying `probe_dlc_archives()`, 6-domain diff severities, `--fail-on-drift` exit codes (`0`/`1`/`2`), `--check-registry`, `--json`, `--markdown`, `--candidate-baseline-dir`, `--dry-run`, transactional pre-commit `--verify-build` (both pass and abort-on-failure), `_ets2_realism_data` / `repo_root` guards, and `validate_core_realism_invariants()` passing on Ireland and rejecting mutated `leftside_traffic`/`imperial_units`. Also include an opt-in `@pytest.mark.local_ets2` smoke test (automatically skipped when local ETS2 is absent).

### the agent's Discretion
- Exact Pydantic field names and internal helper structure in `src/ets2_realism/baseline/diff.py` and `src/ets2_realism/baseline/refresh.py` (following strict `ConfigDict(strict=True, frozen=True, extra="forbid")`, `Literal[...]` severity enums, `RUF022`-sorted `__all__`, and zero `print`/`logging` inside domain modules).
- Exact Markdown table layout and section ordering in `render_baseline_diff_markdown()` and terminal formatting in `cli/baseline_cmd.py`.
- Exact helper design for constructing synthetic stripped-root HashFS v2 `.scs` archives in `tests/test_baseline_diff_refresh.py` (reusing existing HashFS test builders in `tests/test_vfs_archives.py` / `tests/test_baseline_extractor.py` where applicable).

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within Phase 11 scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| PATCH-01 | Read-only `ets2-realism baseline diff` against auto-discovered (`resolve_game_dir()`) or explicit ETS2 Steam install inspecting all 6 archive domains (`version.scs`, `def.scs` countries/speed limits/fuel boards, `locale.scs` locales/`tz_*`/`fp_*`, `dlc_*.scs` audits) with `BREAKING`/`ACTION_REQUIRED`/`INFO` severity, `--json`, and `--fail-on-drift` exit code `2` | Verified `baseline/models.py` schema fields, `baseline/extractor.py` extraction entrypoints, `paths.py` `resolve_game_dir()`, `cli/_common.py` `_write_bytes_atomic()`, and 6-domain semantic diff matrix for `baseline/diff.py` + `cli/baseline_cmd.py`. |
| PATCH-02 | `ets2-realism baseline diff --check-registry` cross-checking extracted ETS2 install against `data/mappings/ets2_countries.json`, `data/laws/countries/`, `totems.py` board mappings, and `paths.py`, flagging unmapped new `gas_*` boards, new DLC countries, and `baseline_game_version` drift in one deterministic checklist | Verified `registry/loader.py:validate_law_registry()`, `registry/models.py:CountryMappingRegistry`, `normalize/totem_catalog.py:classify_fuel_board()`, `paths.py:DEFAULT_BASELINE_REL`, `validate/_contents.py:EXPECTED_CORE_COUNTRY_SLUGS` (needs public re-export in `validate/__init__.py`), and `cli_pkg.resolve_bundled_path` monkeypatch seam. |
| PATCH-03 | Atomic `ets2-realism baseline refresh` (`--dry-run`, `--verify-build` temp Summer/Winter compile + Offline SCS Workshop Validator smoke check) updating clean-room JSON baselines with `verify_baseline_bundle()` SHA-256 verification and guards blocking writes into installed `_ets2_realism_data` site-packages or `--raw-cache-dir` inside `repo_root` | Verified `extractor.py:217-224` narrow `repo/data` guard to widen to `repo_root`, `extractor.py:470-536` `write_baseline_bundle`/`verify_baseline_bundle`, `package/builder.py:build_core_edition()`, `validate/workshop.py:validate_workshop_package()` & `validate_local_zip()`, and `tests/test_wheel_packaging.py` `isolated_site` layout. |
| PATCH-04 | Validator and baseline extractor handle ETS2 `1.63+` and future map DLCs cleanly by checking `leftside_traffic`/`imperial_units` against extracted baseline metadata (replacing hardcoded `slug == "uk"`), probing stripped-root HashFS v2 `dlc_*.scs` payloads (`def/country/`, `def/sign/board/`, `locale/`), and passing synthetic `1.63` + Ireland DLC regression tests | Verified `validate/invariants.py:171-275, 855-860, 1085-1094` exact hardcoded lines, `vfs/hashfs.py:267-271, 620-625, 686-835` `ProtectedArchiveStub` and `unsupported_compression` diagnostic trap, and existing synthetic HashFS v2 builders in `tests/test_baseline_extractor.py:41-136` & `tests/test_vfs_archives.py:98-205`. |
</phase_requirements>

## Summary

Phase 11 is a 100% internal, zero-new-dependency Python 3.12 engineering phase grounded directly in the shipped `v1.1` `baseline/`, `vfs/`, `validate/`, `normalize/`, `registry/`, `package/`, and `cli/` modules (`pyproject.toml:10-36`, `uv.lock` untouched) [VERIFIED: pyproject.toml:1-36]. No external APIs or new third-party packages are needed, and every source seam has been read directly from disk.

Direct codebase inspection surfaced **four high-value implementation seams** the planner must account for upfront:
1. **`docs/CLI_REFERENCE.md` strict parser-sync gate (`tests/test_docs_sync.py:290-333`):** `test_cli_reference_matches_live_build_parser_version_commands_and_options()` dynamically walks `build_parser()` and fails CI if *any* new CLI leaf command (`baseline diff`, `baseline refresh`) or *any* registered `--flag` is missing from `docs/CLI_REFERENCE.md` (both TOC and level-3 command sections) [VERIFIED: tests/test_docs_sync.py:290-333]. Updating `docs/CLI_REFERENCE.md` is therefore mandatory in the same wave/plan that registers the new CLI subcommands.
2. **`ProtectedArchiveStub` and `unsupported_compression` silent-walk trap in `vfs/hashfs.py`:** `open_archive()` does **not** raise on `AEM!`, unknown magic, truncated headers, or unsupported `SCS#` versions — it returns `ProtectedArchiveStub`, whose `list_paths()` returns `[]` and `exists()` returns `False` [VERIFIED: src/ets2_realism/vfs/hashfs.py:686-835]. Similarly, `HashFsV2Archive._walk_with_parser()` catches `UnsupportedCompressionError` on directory listings and records `kind="unsupported_compression"` in `diagnostics` [VERIFIED: src/ets2_realism/vfs/hashfs.py:267-270, 620-625]. Therefore, `probe_dlc_archives()` must explicitly inspect `isinstance(arc, ProtectedArchiveStub)` and fatal `arc.diagnostics` kinds (`unsupported_compression`, `aem_protected`, `encrypted_zip`, `three_nk_obfuscated`, `corrupt_archive`) while ignoring benign `unsupported_metadata` diagnostics from HashFS v2 textures/models.
3. **Missing public re-export of `EXPECTED_CORE_COUNTRY_SLUGS` in `validate/__init__.py`:** `EXPECTED_CORE_COUNTRY_SLUGS` is exported by `validate/_contents.py:144` and `validate/workshop.py:45`, but is currently omitted from `validate/__init__.py:22-61` [VERIFIED: src/ets2_realism/validate/__init__.py:22-61]. Re-exporting it in `validate/__init__.py` (RUF022-sorted) gives `cli/baseline_cmd.py` clean public facade access per D-06.
4. **AST DAG wall coverage & `cli_pkg.resolve_bundled_path` seam:** `tests/test_cli_scaffold.py:659-776` enforces AST import isolation walls across domain subpackages, and `test_cli_resolve_bundled_path_monkeypatch_seam_is_live()` verifies CLI handlers resolve bundled paths via `cli_pkg.resolve_bundled_path(...)` [VERIFIED: tests/test_cli_scaffold.py:173-260, 659-776]. Keeping `baseline/diff.py` and `baseline/refresh.py` strictly at the bottom of the DAG (passing a `verify_build_fn` callback from `cli/baseline_cmd.py` into `baseline/refresh.py`) and adding `"baseline"` to the AST DAG wall test locks this boundary permanently.

**Primary recommendation:** Build bottom-up across four clean concerns: (1) `baseline/extractor.py` (`DlcArchiveProbe`, `probe_dlc_archives`, `assert_safe_baseline_out_dir`, tightened `repo_root` raw-cache guard) + `validate/invariants.py` (baseline-driven `leftside_traffic`/`imperial_units`, non-downgrade `ETS2R-INV-ICELAND`, version-neutral strings) + `validate/__init__.py` re-export; (2) pure `baseline/diff.py` (`load_baseline_bundle`, 6-domain `diff_baseline_bundles`, `render_baseline_diff_markdown`) and `baseline/refresh.py` (guarded sibling-temp atomic refresh + transactional pre-commit `verify_build_fn` hook); (3) top-of-DAG `cli/baseline_cmd.py` (`baseline diff` + `--check-registry` + `--markdown` + `--candidate-baseline-dir` + `baseline refresh` + `--verify-build` callback) + `docs/CLI_REFERENCE.md` sync; (4) comprehensive offline regression suite in `tests/test_baseline_diff_refresh.py` + AST DAG wall lock for `baseline/`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| ETS2 HashFS v1/v2 archive probing & clean-room JSON extraction (`probe_dlc_archives`, `extract_baseline`, `assert_safe_baseline_out_dir`) | Foundation / Baseline (`src/ets2_realism/baseline/extractor.py`) | VFS (`src/ets2_realism/vfs/`) & `paths.py` | Bottom-of-DAG clean-room boundary; zero upward imports into `normalize/`, `registry/`, `package/`, `validate/`, or `cli/`. |
| Pure bundle loading, 6-domain semantic diffing & Markdown rendering (`load_baseline_bundle`, `diff_baseline_bundles`, `render_baseline_diff_markdown`) | Foundation / Baseline (`src/ets2_realism/baseline/diff.py`) | — | Pure deterministic data comparison over frozen `BaselineBundle` + `list[DlcArchiveProbe]`; 100% offline-testable without registry/package coupling. |
| Guarded atomic staging, SHA-256 verification & Windows-safe per-file `os.replace()` commit (`refresh_baseline_bundle`, `resolve_refresh_out_dir`) | Foundation / Baseline (`src/ets2_realism/baseline/refresh.py`) | CLI callback (`verify_build_fn`) | Atomic filesystem state machine stays at bottom of DAG; transactional build/validate smoke check injected as a callback from `cli/`. |
| 5-point downstream readiness checklist (`--check-registry`) & transactional `--verify-build` orchestration | CLI Orchestrator (`src/ets2_realism/cli/baseline_cmd.py`) | `normalize/`, `registry/`, `package/`, `validate/`, `paths.py` | Top-of-DAG is the sole legal tier allowed to combine `baseline/`, `normalize/totem_catalog.py`, `registry/loader.py`, `package/builder.py`, and `validate/workshop.py`. |
| Baseline-driven `leftside_traffic`/`imperial_units` parity & non-downgrade `ETS2R-INV-ICELAND` floor | Offline Validator (`src/ets2_realism/validate/invariants.py`) | `baseline/models.py` | Validator already consumes `BaselineCountry` metadata and owns all `ETS2R-INV-*` invariants. |
| CLI reference documentation parity (`docs/CLI_REFERENCE.md`) | Documentation / Contract Test (`docs/`, `tests/test_docs_sync.py`) | — | Enforced automatically by `test_cli_reference_matches_live_build_parser_version_commands_and_options()`. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python stdlib (`argparse`, `contextlib`, `hashlib`, `importlib.resources`, `json`, `math`, `os`, `pathlib`, `re`, `shutil`, `sys`, `tempfile`) | Python `3.12.13` (`>=3.12`) [VERIFIED: pyproject.toml:10] | Atomic staging (`tempfile.mkdtemp`, `os.replace`), SHA-256, JSON serialization, path guards | Zero external dependency footprint; `uv.lock` remains 100% untouched. |
| `pydantic` | `>=2.14,<3` [VERIFIED: pyproject.toml:16] | Strict frozen domain schemas (`ConfigDict(strict=True, frozen=True, extra="forbid")`) for `DlcArchiveProbe`, `DriftFinding`, `BaselineDiffReport`, `RegistryReadinessReport`, `BaselineRefreshResult` | Existing project-wide contract; guarantees deterministic `model_dump(mode="json")` serialization and strict type validation. |

### Supporting (Dev / Verification — Already Installed)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `pytest` + `pytest-cov` | `9.2.0` (`>=9.2,<9.3`) [VERIFIED: pyproject.toml:32-33] | Offline unit/integration tests + `sysmon` coverage (`>=85%` gate) | Every task & phase verification. |
| `ruff` | `0.17.5` (`>=0.16`) [VERIFIED: pyproject.toml:34] | Lint (`E,F,I,UP,B,SIM,RUF` incl. `RUF022` `__all__` sorting) & formatting (100 chars) | Every task & phase gate. |
| `basedpyright` | `1.40.2` (`>=1.40,<2`) [VERIFIED: pyproject.toml:30] | `typeCheckingMode = "strict"` static type checking on `src` & `tests` | Every task & phase gate. |
| `hatchling` | `>=1.27,<2` [VERIFIED: pyproject.toml:2,31] | Offline standalone wheel build check in `tests/test_wheel_packaging.py` | Wave/phase verification. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Hand-written domain-semantic diff in `baseline/diff.py` | `deepdiff` (PyPI) | Rejected: adds new PyPI dependency (violates v2.0 zero-new-deps lock) and cannot encode ETS2 domain severities (`BREAKING`/`ACTION_REQUIRED`/`INFO`) or float tolerances cleanly. |
| Per-file `os.replace()` with `manifest.json` committed last | Directory rename (`os.replace(staging_dir, out_dir)`) | Rejected: `os.replace()` on non-empty directories raises `PermissionError`/`OSError` (`ENOTEMPTY`) on Windows (`win32`). Per-file `os.replace()` on same-filesystem sibling staging works atomically on both Windows and POSIX. |

**Installation:** None — **zero** packages are added to `pyproject.toml` or `uv.lock`.

## Package Legitimacy Audit

> No external packages are installed or added in Phase 11 (`pyproject.toml` and `uv.lock` remain untouched; `tests/test_cli_scaffold.py:test_zero_gpl_dependencies_in_lockfile_and_metadata` continues enforcing the existing clean-room lockfile).

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| *(none — zero new packages)* | — | — | — | — | N/A | Zero new dependencies |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```text
  [Local ETS2 Steam Install]              [Committed / Explicit Baseline Dir]
  version.scs, def.scs, locale.scs,       manifest.json, countries.json,
  dlc_*.scs                               speed_limits.json, fuel_boards.json,
         │                                locales.json
         │ resolve_game_dir()                    │
         ▼                                       │ load_baseline_bundle()
  extract_baseline(game_dir)                     │
  + probe_dlc_archives(game_dir)                 │
         │  (raises on ProtectedArchiveStub /    │
         │   unsupported_compression / raw       │
         │   cache inside repo_root)             │
         ▼                                       ▼
  [Candidate BaselineBundle + list[DlcArchiveProbe]]   [Old BaselineBundle]
         │                                                  │
         └────────────────────────┬─────────────────────────┘
                                  │
                                  ▼
                diff_baseline_bundles(old, candidate, dlc_probes)
                  [6 Domains: version | countries | speed_limits |
                              fuel_boards | locales | dlc_archives]
                  [Severities: BREAKING | ACTION_REQUIRED | INFO]
                                  │
            ┌─────────────────────┴──────────────────────┐
            ▼                                            ▼
    [baseline diff]                             [baseline refresh]
      │                                           │ resolve_refresh_out_dir()
      ├─ optional --check-registry                │ + assert_safe_baseline_out_dir()
      │  (5-point downstream readiness            │   (blocks _ets2_realism_data,
      │   audit via CLI top-of-DAG)               │    site-packages, pkg tree)
      │                                           ▼
      ├─ optional --markdown PATH          [Byte-identical to target?]
      │  (_write_bytes_atomic LF)            ├─ YES ──▶ Clean no-op (exit 0;
      │                                      │          still runs --verify-build
      ├─ stdout (human or --json)            │          if requested)
      │                                      └─ NO  ──▶ Sibling temp staging dir
      └─ Exit Code:                                      │
          0 = clean or INFO-only                         ▼
          2 = --fail-on-drift &                    Write 5 JSONs + pre-commit
              (BREAKING | ACTION_REQUIRED |        verify_baseline_bundle()
               readiness issues)                         │
          1 = runtime / I/O / archive error              ├─ if --verify-build:
                                                         │   callback -> temp Summer+Winter
                                                         │   build_core_edition() +
                                                         │   validate_workshop_package() +
                                                         │   validate_local_zip()
                                                         │   (abort exit 1 on fail;
                                                         │    out_dir untouched!)
                                                         ├─ if --dry-run: discard staging
                                                         └─ commit: os.replace() 4 payloads,
                                                            then os.replace() manifest.json
                                                            last -> post-commit verify ->
                                                            finally: rmtree(staging) ->
                                                            print automatic 5-point
                                                            readiness + 5-file checklist
```

### Recommended Project Structure

```text
src/ets2_realism/
├── baseline/
│   ├── __init__.py          # [MOD] Re-export diff, refresh, probe_dlc_archives, DlcArchiveProbe, assert_safe_baseline_out_dir
│   ├── models.py            # [UNCHANGED] BaselineManifest schema v1 stays 100% byte-compatible
│   ├── extractor.py         # [MOD] Add DlcArchiveProbe, probe_dlc_archives(), assert_safe_baseline_out_dir(); widen raw_cache_dir guard to repo_root
│   ├── diff.py              # [NEW] load_baseline_bundle(), diff_baseline_bundles(), render_baseline_diff_markdown(), frozen Pydantic diff models
│   └── refresh.py           # [NEW] resolve_refresh_out_dir(), refresh_baseline_bundle(), BaselineRefreshResult (accepts verify_build_fn callback)
├── validate/
│   ├── __init__.py          # [MOD] Re-export EXPECTED_CORE_COUNTRY_SLUGS publicly
│   └── invariants.py        # [MOD] Baseline-driven leftside_traffic/imperial_units, non-downgrade ETS2R-INV-ICELAND floor, version-neutral copy
└── cli/
    └── baseline_cmd.py      # [MOD] Register `baseline diff` and `baseline refresh`, 5-point readiness audit, transactional --verify-build callback
docs/
└── CLI_REFERENCE.md         # [MOD] Sync TOC, overview, exit codes, and `baseline diff` / `baseline refresh` sections + all flags (required by test_docs_sync.py!)
tests/
├── test_baseline_diff_refresh.py  # [NEW] Synthetic 1.63 + Ireland DLC + stripped-root HashFS v2 + guards + --verify-build + @pytest.mark.local_ets2
└── test_cli_scaffold.py           # [MOD] Add `"baseline"` to AST DAG isolation walls (zero upward imports)
```

### Verified In-Repo Seams & Discrete Values (Verbatim Reference)

Every discrete value below was verified by opening the source-of-truth file this session:

1. **`src/ets2_realism/paths.py:21-32`** [VERIFIED: src/ets2_realism/paths.py:21-32]:
   ```python
   DEFAULT_BASELINE_REL: Final[str] = "data/baselines/ets2_1.62_def"
   DEFAULT_ICONS_REL: Final[str] = "assets/icons"
   DEFAULT_LAWS_REL: Final[str] = "data/laws"
   DEFAULT_MAPPINGS_REL: Final[str] = "data/mappings/ets2_countries.json"
   DEFAULT_PRICES_LOCK_REL: Final[str] = "state/prices.lock.json"
   _BUNDLED_DATA_PACKAGE: Final[str] = "_ets2_realism_data"
   _PROJECT_NAME: Final[str] = "ets2-country-realism"
   ```
2. **`src/ets2_realism/baseline/models.py:11-36`** [VERIFIED: src/ets2_realism/baseline/models.py:11-36]:
   - `BoardClassification = Literal["active_fp", "placeholder", "blank"]`
   - `BaselineManifest` fields: `game_version`, `application`, `extractor_schema_version = 1`, `def_entry_count`, `locale_entry_count`, `country_count`, `speed_limit_count`, `total_sign_boards`, `fuel_board_count`, `active_fp_board_count`, `placeholder_or_blank_board_count`, `excluded_fuel_keyword_boards`, `locale_count`, `tz_key_count`, `fp_key_count`, `dlc_country_audit: dict[str, int]`, `file_sha256s: dict[str, str]`.
3. **`src/ets2_realism/baseline/extractor.py:50-73, 127-162, 216-225`** [VERIFIED: src/ets2_realism/baseline/extractor.py:50-73,127-162,216-225]:
   - `EXTRACTOR_SCHEMA_VERSION = 1`
   - `_FUEL_BOARD_PREFIXES = ("gas_", "es_95_", "es_diesel_", "pt_95_", "pt_diesel_")`
   - `_PAYLOAD_FILENAMES = ("countries.json", "speed_limits.json", "fuel_boards.json", "locales.json")`
   - Existing narrow raw-cache guard (lines `217-224`):
     ```python
     repo_data_dir = (repo_root / "data").resolve()
     if cache_root.resolve().is_relative_to(repo_data_dir):
         raise ValueError(
             f"raw_cache_dir must not be inside repo data directory: {cache_root}"
         )
     ```
4. **`data/baselines/ets2_1.62_def/manifest.json:2-137`** [VERIFIED: data/baselines/ets2_1.62_def/manifest.json:2-137]:
   - `game_version`: `"1.62.3.3"`, `application`: `"eut2"`, `extractor_schema_version`: `1`
   - `country_count`: `36`, `speed_limit_count`: `36`, `fuel_board_count`: `461`, `active_fp_board_count`: `373`, `placeholder_or_blank_board_count`: `88`, `locale_count`: `43`, `tz_key_count`: `12`, `fp_key_count`: `99`, `total_sign_boards`: `12942`
   - 9 existing DLCs with non-zero traffic-only `dlc_country_audit` counts: `dlc_balt.scs: 4`, `dlc_daf_2021.scs: 4`, `dlc_daf_xd.scs: 4`, `dlc_fr.scs: 1`, `dlc_iberia.scs: 2`, `dlc_it.scs: 9`, `dlc_man_tgx_2020.scs: 4`, `dlc_north.scs: 3`, `dlc_volvo_fh_2024.scs: 4`.
5. **`src/ets2_realism/validate/invariants.py:32-36, 171-275, 855-860, 1085-1094`** [VERIFIED: src/ets2_realism/validate/invariants.py:32-36,171-275,855-860,1085-1094]:
   - `_ICELAND_AXLES: Final[list[int]] = [18000, 29000, 38000, 46000, 60000]`
   - `_REQUIRED_ROAD_CLASSES = ("car", "truck", "bus")`, `_RAIL_CLASSES = ("train", "tram")`
   - Hardcoded lines to replace:
     - Lines `171-174`: `expected_imperial = slug == "uk"` -> pure `candidate.imperial_units != baseline.imperial_units` (`ETS2R-INV-IDENTITY`)
     - Lines `183-186`: `expected_leftside = slug == "uk"` -> pure `candidate.leftside_traffic != baseline.leftside_traffic` (`ETS2R-INV-LEFTSIDE`)
     - Line `246` (and ProMods line `1085-1088`): `cand_axles != _ICELAND_AXLES` -> non-downgrade floor `len(cand_axles) < len(_ICELAND_AXLES) or any(cand_axles[idx] < floor for idx, floor in enumerate(_ICELAND_AXLES))` (`ETS2R-INV-ICELAND`)
     - Lines `202`, `216`: `"from 1.62 baseline"` -> `"from baseline"`
     - Lines `273`, `858`: `"(not in 1.62 12-key locales.json whitelist)"` -> `"(not in baseline locales.json whitelist)"`
6. **`src/ets2_realism/validate/_contents.py:84-123` & `validate/workshop.py:45, 431-435` & `validate/__init__.py:22-61`** [VERIFIED: src/ets2_realism/validate/_contents.py:84-123]:
   - `EXPECTED_CORE_COUNTRY_SLUGS` (36 slugs) is already dynamically bypassed by `validate_workshop_package()` and `validate_local_zip()` whenever `baseline_dir` is supplied (`validate/workshop.py:431-435, 516-520`), and is exported in `validate/workshop.py:45`, but **must be added to `validate/__init__.py`** to expose `ets2_realism.validate.EXPECTED_CORE_COUNTRY_SLUGS`.
7. **`src/ets2_realism/normalize/totem_catalog.py:14-126`** [VERIFIED: src/ets2_realism/normalize/totem_catalog.py:14-126]:
   - `STRUCTURAL_SPACER_BOARDS = frozenset({"gas_empty"})`
   - `classify_fuel_board(board: FuelBoardEntry) -> TotemBoardClassification | None` raises `ValueError` on unmapped boards or spacer `font_size != 0.0 or font_opacity != 0.0`.
   - `classify_all_fuel_boards(baseline)` stops at the first `ValueError`; therefore `--check-registry` should iterate `sorted(candidate.fuel_boards.boards, key=lambda b: b.board_name)` calling `classify_fuel_board(board)` per board (plus checking `excluded_fuel_keyword_boards` overlap) so **every** unmapped board in a patch is surfaced in one run!
8. **`src/ets2_realism/registry/models.py:107-137` & `registry/loader.py:220-455`** [VERIFIED: src/ets2_realism/registry/models.py:107-137]:
   - `CountryMappingRegistry`: `schema_version: Literal[1] = 1`, `baseline_game_version: str`, `countries: list[CountryMappingEntry]`.
   - `CountryMappingEntry`: `ets2_slug`, `iso2`, `iso3`, `country_id: int | None`, `name_english`, `vanilla_1_62: bool`.
   - `validate_law_registry(laws_dir, mappings_path, baseline_dir) -> list[str]` reads `countries.json` and `speed_limits.json` from `baseline_dir`.

### Pattern 1: Strict 6-Domain Semantic Diff Matrix (`src/ets2_realism/baseline/diff.py`)

**What:** Deterministic, pure comparison between `old: BaselineBundle` and `new: BaselineBundle` plus optional `dlc_probes: Sequence[DlcArchiveProbe] | None` covering all 6 ETS2 archive domains with exact severity classification.

| Domain | Signal | Severity | Notes |
|--------|--------|----------|-------|
| `version` | `application` changed | `BREAKING` | Engine/game identity mismatch (e.g. `eut2` vs `ats`) |
| `version` | `game_version` `major.minor` changed (e.g., `1.62.3.3` -> `1.63.0.0`) | `ACTION_REQUIRED` | Sets `major_minor_changed = True`; triggers 5-file migration checklist |
| `version` | `game_version` patch/build changed within same `major.minor` (e.g., `1.62.3.3` -> `1.62.3.4`) | `INFO` | Benign hotfix; `--fail-on-drift` alone exits `0` unless `--check-registry` flags `baseline_game_version` |
| `countries` | Country `slug` added or removed | `BREAKING` | Requires `ets2_countries.json`, `data/laws/countries/<iso2>.json`, and `EXPECTED_CORE_COUNTRY_SLUGS` updates |
| `countries` | `country_id`, `unit_name`, `iso_country_code`, `iso_country_code_quoted`, `leftside_traffic`, or `imperial_units` changed | `BREAKING` | Core identity/physics/unit contract shift |
| `countries` | `mass_limit_per_axle_count`, `regions`, `region_areas`, `secondary_time_zone*`, or `extra_attributes` changed | `ACTION_REQUIRED` | Flows through `synthesize_country_sui()` and `max_of_map_and_real`; use `math.isclose(..., rel_tol=1e-5, abs_tol=1e-5)` for float area tuples |
| `countries` | `fuel_price`, `lights_mandatory`, `driving_tired_offence`, `trailer_standalone`, `time_zone`, `time_zone_name`, `pos`, `name`, `name_localized`, `country_code`, `vfs_path`, `include_path` changed | `INFO` | Overridden by registry or auto-synced on refresh; float-close comparison on `fuel_price` and `pos` |
| `speed_limits` | Added or removed `vehicle_speed_class` (any class, incl. new class beyond `car`/`truck`/`bus`/`train`/`tram` or dropped `train`/`tram`) | `BREAKING` | Requires explicit synthesis/policy support |
| `speed_limits` | Added, removed, or reordered `lane_speed_class` in `car`/`truck`/`bus`, OR changed `uncommon` flag, OR changed `max_limit` nullability (`(old is None) != (new is None)`) | `BREAKING` | Fails `validate/invariants.py:300-333` and `registry/loader.py:198-217` unless law files are updated |
| `speed_limits` | Numeric `limit`, `urban_limit`, `max_limit` value edits (same nullability) or rail (`train`/`tram`) lane value edits | `INFO` | Informational comparison against statutory laws |
| `fuel_boards` | Fuel board added or removed (`boards`) | `ACTION_REQUIRED` | Requires `totem_catalog` classification verification |
| `fuel_boards` | `classification`, `fp_key`, `slot.font_face`, `slot.font_size`, or `slot.font_opacity` changed | `ACTION_REQUIRED` | Affects totem formatting (`7-seg` `<sup>` check) and spacer invariants |
| `fuel_boards` | `excluded_fuel_keyword_boards` added or removed | `ACTION_REQUIRED` | Confirm new exclusion is truly a highway sign, not a new fuel totem |
| `fuel_boards` | Other slot geometry/color/layout attributes changed | `INFO` | Automatically preserved when baseline is refreshed |
| `locales` | `active_locales` added or removed | `ACTION_REQUIRED` | Changes emitted `locale/<lang>/local_module.ets2r_fuel.sii` count |
| `locales` | `tz_keys` added or removed | `ACTION_REQUIRED` | Signals new `@@tz_*@@` localization support (e.g., `tz_cet`, `tz_wet`) or removals |
| `locales` | `fp_keys` added or removed | `ACTION_REQUIRED` | Signals SCS `fuel_price_strings.sui` key additions/removals |
| `dlc_archives` | *(Live `dlc_probes`)* Any `dlc_*.scs` with `has_pipeline_payload == True` (`country_paths`, `speed_limit_paths`, `fuel_board_paths`, or `locale_paths` non-empty) | `BREAKING` | Signals SCS shifted country/speed/board/locale definitions out of `def.scs` into a `dlc_*.scs` |
| `dlc_archives` | *(Live `dlc_probes`)* Added/removed `dlc_*.scs` with zero pipeline payloads, OR benign `traffic_paths` count delta only | `INFO` | Keeps the 9 existing `1.62` traffic-only DLCs (`dlc_it.scs`, `dlc_balt.scs`, etc.) 100% noise-free |
| `dlc_archives` | *(Offline `--candidate-baseline-dir` fallback, `dlc_probes=None`)* Added `dlc_*.scs` with `audit_count > 0` or increased `audit_count` | `ACTION_REQUIRED` | Offline manifest only records counts, not per-path breakdown; directs user to re-run against `--game-dir` |
| `dlc_archives` | *(Offline fallback)* Added/removed `dlc_*.scs` with `audit_count == 0`, or decreased count | `INFO` | Benign DLC inventory delta |

### Pattern 2: Structured `probe_dlc_archives()` with Strict Error Propagation (`src/ets2_realism/baseline/extractor.py`)

**What:** Probes every `dlc_*.scs` in `game_dir` using stripped-root HashFS v2 seeded prefixes and direct `exists()` probes, cleanly separating benign AI `traffic*.sii` entries from real pipeline payloads while never swallowing `ProtectedPayloadError` or `UnsupportedCompressionError`.

**Key implementation rules:**
1. Seeded prefixes:
   ```python
   DLC_PROBE_SEEDED_PREFIXES: tuple[str, ...] = (
       "def",
       "base/def",
       "def/country",
       "base/def/country",
       "def/sign/board",
       "base/def/sign/board",
       "locale",
       "base/locale",
   )
   ```
2. Fatal archive guard (immediately after `open_archive()` AND after `list_paths()`):
   - If `isinstance(dlc_arc, ProtectedArchiveStub)`: raise `ProtectedPayloadError(f"Protected or unreadable DLC archive {dlc_path.name}: {first.kind}: {first.detail}")`.
   - Inspect `dlc_arc.diagnostics`:
     - Any `diag.kind == "unsupported_compression"` -> raise `UnsupportedCompressionError(...)`.
     - Any `diag.kind in {"aem_protected", "encrypted_zip", "three_nk_obfuscated"}` -> raise `ProtectedPayloadError(...)`.
     - Any `diag.kind == "corrupt_archive"` -> raise `ValueError(...)`.
     - Explicitly **ignore** `diag.kind == "unsupported_metadata"` (normal for HashFS v2 texture/model descriptors in SCS DLCs).
3. Path classification (after stripping optional leading `"base/"` via `norm = normalize_vfs_path(vfs_path); stripped = norm.removeprefix("base/")`):
   - **Traffic-only (benign):** `parts = stripped.split("/")` where `len(parts) == 4 and parts[0] == "def" and parts[1] == "country" and parts[3].startswith("traffic") and parts[3].endswith(".sii")`.
   - **Country payloads (`BREAKING`):** `stripped == "def/country.sii"` OR `stripped.startswith("def/country.")` (e.g., `def/country.ireland.sii`) OR (`len(parts) == 3 and parts[0] == "def" and parts[1] == "country" and parts[2].endswith(".sui")`).
   - **Speed-limit payloads (`BREAKING`):** `len(parts) == 4 and parts[0] == "def" and parts[1] == "country" and parts[3] == "speed_limits.sii"`.
   - **Fuel-board payloads (`BREAKING`):** `stripped.startswith("def/sign/board/") and stripped.endswith(".sii")` where either `Path(stripped).stem.startswith(_FUEL_BOARD_PREFIXES)` OR (`b"@@fp_"` in `dlc_arc.read_bytes(vfs_path)`). Reading the candidate board file also verifies readability and surfaces any `UnsupportedCompressionError`/`ProtectedPayloadError` on compressed entries.
   - **Locale payloads (`BREAKING`):** `stripped.startswith("locale/") and stripped.endswith((".sii", ".sui"))`.
4. **Schema v1 compatibility (`manifest.json`):** `DlcArchiveProbe` also exposes `legacy_country_audit_count: int` (count of discovered paths matching `_is_dlc_country_path(p)`), so `_audit_dlc_archives(game_dir)` derives `dict[str, int]` from `probe_dlc_archives(game_dir)` with **zero change** to `BaselineManifest` or committed `data/baselines/ets2_1.62_def/manifest.json`.

### Pattern 3: Shared Output-Directory & Raw-Cache Guards (`src/ets2_realism/baseline/extractor.py`)

**What:** Two clean-room & installation-safety guards that prevent any write into installed packages or any raw `.sii`/`.sui` leak into the Git checkout:
- **`assert_safe_baseline_out_dir(out_dir: Path | str) -> Path`:**
  - Checks BOTH raw `Path(out_dir)` and `resolved = Path(out_dir).resolve()`:
    1. Rejects if any path segment (`part.lower()`) is in `{"_ets2_realism_data", "site-packages", "dist-packages"}`.
    2. Rejects if `resolved.is_relative_to(pkg_root)` where `pkg_root = Path(__file__).resolve().parent.parent` (the `ets2_realism/` package root — works identically for editable checkouts, venv installs, and `tests/test_wheel_packaging.py`'s `isolated_site/ets2_realism/`).
    3. If `importlib.resources.files("_ets2_realism_data")` resolves to a filesystem `Path`, rejects if `resolved.is_relative_to(data_root.resolve())`.
  - Called by **both** `write_baseline_bundle()` (protecting `baseline extract`) and `refresh_baseline_bundle()` / `resolve_refresh_out_dir()` (protecting `baseline refresh`).
- **Tightened `raw_cache_dir` guard in `extract_baseline()` (`extractor.py:216-225`):**
  - Replace `repo_data_dir = (repo_root / "data").resolve()` with `resolved_repo_root = repo_root.resolve()` and reject `cache_root.resolve().is_relative_to(resolved_repo_root)` with a `ValueError` message containing `"raw_cache_dir"` (preserving `tests/test_baseline_extractor.py:836`).

### Pattern 4: Transactional Sibling-Temp Atomic Refresh with Callback (`src/ets2_realism/baseline/refresh.py`)

**What:** Windows-safe atomic update preserving zero upward imports in `baseline/`:
1. Resolve `target = resolve_refresh_out_dir(out_dir)` (D-03: default `find_repo_root() / DEFAULT_BASELINE_REL`, failing fast if `find_repo_root()` is `None`) and call `assert_safe_baseline_out_dir(target)`.
2. Compare against existing `target` (if `(target / "manifest.json").is_file()`):
   - Load `old_bundle = load_baseline_bundle(target)` and compute `diff_report = diff_baseline_bundles(old_bundle, new_bundle, dlc_probes=dlc_probes)`.
   - Run `verify_baseline_bundle(new_bundle, target)`: if `issues == []`, treat as clean no-op (`status = "noop"`, do **not** rewrite files; still invoke `verify_build_fn(target)` if supplied).
3. If not identical (or bootstrapping a fresh explicit `out_dir`):
   - If `dry_run and verify_build_fn is None`: return `status = "dry_run"` without creating any directory on disk.
   - Otherwise create `staging_dir = Path(tempfile.mkdtemp(dir=staging_parent, prefix=".ets2r-baseline-stage-"))` where `staging_parent = None` for `dry_run` (system temp, zero footprint next to `target`) and `staging_parent = target.parent` for commit (guarantees same filesystem for atomic `os.replace()`).
   - Inside `try:`:
     1. Write all 5 deterministic UTF-8 no-BOM LF JSONs (`_bundle_all_file_bytes(new_bundle)`) into `staging_dir`.
     2. Run pre-commit `verify_baseline_bundle(new_bundle, staging_dir)` (abort on any issue).
     3. If `verify_build_fn is not None`: call `verify_build_fn(staging_dir)`. Any exception aborts immediately leaving `target` 100% untouched.
     4. If `dry_run`: return `status = "dry_run"` with `verified_build = True`.
     5. Commit (`not dry_run`): `target.mkdir(parents=True, exist_ok=True)`, swap the 4 payload JSONs first via `os.replace(staging_dir / name, target / name)`, swap `manifest.json` **last**, then run post-commit `verify_baseline_bundle(new_bundle, target)`.
   - Inside `finally:`: `shutil.rmtree(staging_dir, ignore_errors=True)`.

### Anti-Patterns to Avoid
- **Importing `normalize/`, `registry/`, `package/`, `validate/`, or `cli/` inside `src/ets2_realism/baseline/`:** Violates the AST DAG architecture (will fail the new `baseline` AST wall in `tests/test_cli_scaffold.py`). Keep cross-layer `--check-registry` and `--verify-build` orchestration in `src/ets2_realism/cli/baseline_cmd.py`.
- **Resolving `baseline refresh` default `--out-dir` via `resolve_bundled_path(DEFAULT_BASELINE_REL)`:** In a standalone wheel install, that returns a path inside read-only `site-packages/_ets2_realism_data/` (violating D-03 & `test_wheel_packaging.py`). Always use `find_repo_root() / DEFAULT_BASELINE_REL` for refresh writes.
- **Forgetting `docs/CLI_REFERENCE.md` after adding CLI subcommands/flags:** Breaks `tests/test_docs_sync.py:test_cli_reference_matches_live_build_parser_version_commands_and_options()`.
- **Using `classify_all_fuel_boards()` directly in `--check-registry`:** Raises on the first unmapped board instead of reporting all unmapped boards in a deterministic list. Call `classify_fuel_board()` per board + check `excluded_fuel_keyword_boards` overlap.
- **Calling `resolve_bundled_path(...)` directly from `paths.py` inside `cli/baseline_cmd.py`:** Breaks the `cli_pkg.resolve_bundled_path` monkeypatch seam tested by `tests/test_cli_scaffold.py:173-260`. Always use `import ets2_realism.cli as cli_pkg` -> `cli_pkg.resolve_bundled_path(...)` and `cli_pkg.validate_law_registry(...)`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Cross-platform Steam ETS2 discovery | Custom Windows registry / VDF parsing | `ets2_realism.paths.resolve_game_dir()` [VERIFIED: src/ets2_realism/paths.py:456-475] | Already handles `explicit > ETS2_GAME_DIR > winreg/libraryfolders.vdf (UNC-safe, 1 MiB bounded) > Linux/Flatpak/Snap/macOS`. |
| Baseline JSON byte determinism & SHA-256 checks | Custom file comparison / hashing loop | `extractor._bundle_all_file_bytes()` + `verify_baseline_bundle()` [VERIFIED: src/ets2_realism/baseline/extractor.py:187-196, 484-536] | Already enforces UTF-8 no-BOM LF, exact sorted JSON bytes, zero `.sii`/`.sui`, and `manifest.json` `file_sha256s` match. |
| Atomic `--markdown` report writing | Direct `Path.write_text()` | `ets2_realism.cli._common._write_bytes_atomic()` [VERIFIED: src/ets2_realism/cli/_common.py:46-65] | Same-dir temp file + `os.replace()` + cleanup on exception. |
| Law registry cross-validation against candidate baseline | Reimplementing axle/lane/unit/mapping checks | `cli_pkg.validate_law_registry(laws_dir, mappings_path, tmp_bl_dir)` [VERIFIED: src/ets2_realism/registry/loader.py:220-455] | Already verifies schema, canonical formatting, `iso3`, `country_id`, `speed_unit`, axle floors, `lane_speed_class` order, `uncommon`, and `max_limit` nullability. |
| Fuel board classification audit | Custom `gas_*` regexes in CLI | `normalize.totem_catalog.classify_fuel_board()` [VERIFIED: src/ets2_realism/normalize/totem_catalog.py:70-108] | Single source of truth for `STRUCTURAL_SPACER_BOARDS`, `NON_GAS_LEGACY_BOARDS`, `REGION_ALIAS_TO_ISO2`, and `GRADE_SUFFIX_TO_CANONICAL`. |
| Pre-commit `--verify-build` smoke check | Custom SII synthesis or ZIP checker | `package.builder.build_core_edition()` + `validate.workshop.validate_workshop_package()` + `validate.workshop.validate_local_zip()` [VERIFIED: src/ets2_realism/package/builder.py:148-296, src/ets2_realism/validate/workshop.py:422-560] | Exercises the exact production Summer/Winter compiler and Offline SCS Workshop Validator (`00001`–`00010`, `WARN`, `ETS2R-INV-*`) with dynamic `expected_slugs` from `baseline_dir`. |

**Key insight:** Nearly every building block already exists in the `v1.1` codebase with strict typing and test coverage; Phase 11's value comes from cleanly composing these verified seams without breaching the AST DAG walls.

## Common Pitfalls

### Pitfall 1: `tests/test_docs_sync.py` Failure on New CLI Subcommands / Flags
**What goes wrong:** Adding `baseline diff` and `baseline refresh` to `register_baseline_parser()` causes `test_cli_reference_matches_live_build_parser_version_commands_and_options()` to fail with `Leaf command mismatch between docs/CLI_REFERENCE.md and build_parser()` or `missing option flag`.
**Why it happens:** `tests/test_docs_sync.py:290-333` inspects the live `argparse` tree and asserts exact leaf-command equality, TOC links, and presence of every `--flag` inside each leaf command's `### \`<cmd>\`` section in `docs/CLI_REFERENCE.md`.
**How to avoid:** Update `docs/CLI_REFERENCE.md` (TOC, Command Overview, Exit Codes, `baseline extract`, `baseline diff`, `baseline refresh`) in the same plan that adds the CLI subcommands, keeping UTF-8 no-BOM LF formatting and zero forbidden tokens (no `D:\`, `ETS2Data`, etc.).
**Warning signs:** Running `uv run --offline python -u -m pytest tests/test_docs_sync.py` immediately reports exact missing commands/flags.

### Pitfall 2: Silent `0`-Hit False Negatives on Protected/Unsupported `dlc_*.scs` Archives
**What goes wrong:** Calling `open_archive(dlc_path)` followed by `dlc_arc.list_paths(...)` on an `AEM!` encrypted DLC, unknown-magic DLC, or HashFS v2 DLC using a new compression algorithm (e.g., Zstd nibble `2`) silently returns `[]` instead of raising `ProtectedPayloadError` or `UnsupportedCompressionError`.
**Why it happens:** `open_archive()` returns `ProtectedArchiveStub` (`list_paths() -> []`), and `HashFsV2Archive._walk_with_parser()` catches `UnsupportedCompressionError` while logging diagnostics (`vfs/hashfs.py:267-270, 620-625, 686-835`).
**How to avoid:** Inside `probe_dlc_archives()`, explicitly raise `ProtectedPayloadError` if `isinstance(dlc_arc, ProtectedArchiveStub)` or if `dlc_arc.diagnostics` contains `aem_protected` / `encrypted_zip` / `three_nk_obfuscated`, raise `UnsupportedCompressionError` if `unsupported_compression` appears in `dlc_arc.diagnostics`, and ignore only benign `unsupported_metadata`.
**Warning signs:** Negative tests with an `AEM!` or `comp_nibble=2` `dlc_future.scs` returning exit `0` instead of exit `1`.

### Pitfall 3: False `BREAKING` Alarms on the 9 Existing ETS2 `1.62` Traffic-Only DLCs
**What goes wrong:** Treating any `dlc_country_audit[name] > 0` as `BREAKING` immediately triggers 9 false alarms on stock ETS2 `1.62.3.3` (`dlc_balt.scs: 4`, `dlc_daf_2021.scs: 4`, `dlc_daf_xd.scs: 4`, `dlc_fr.scs: 1`, `dlc_iberia.scs: 2`, `dlc_it.scs: 9`, `dlc_man_tgx_2020.scs: 4`, `dlc_north.scs: 3`, `dlc_volvo_fh_2024.scs: 4`) [VERIFIED: data/baselines/ets2_1.62_def/manifest.json:6-114].
**Why it happens:** Existing `_is_dlc_country_path()` matches `def/country/<slug>/traffic*.sii`, which are benign AI vehicle traffic spawn configs, not country definitions.
**How to avoid:** In `probe_dlc_archives()`, classify `def/country/<slug>/traffic*.sii` into `traffic_paths` (benign / `INFO` if count changes) and only mark `country_paths`, `speed_limit_paths`, `fuel_board_paths`, and `locale_paths` as `has_pipeline_payload=True` (`BREAKING`). Keep `manifest.json`'s `dlc_country_audit: dict[str, int]` identical to `v1.1` so `test_baseline_contracts.py` stays 100% green.
**Warning signs:** Running `baseline diff` against a stock synthetic install with `dlc_north.scs` containing `def/country/iceland/traffic.dlc_north.sii` reporting `BREAKING` drift.

### Pitfall 4: `validate_core_realism_invariants()` Breaking on Non-UK LHT Countries (Ireland DLC)
**What goes wrong:** Adding synthetic `ireland.sui` (`leftside_traffic: true`, `imperial_units: false`) fails `ETS2R-INV-LEFTSIDE` because `validate/invariants.py:171-192` checks `expected_leftside = slug == "uk"`.
**Why it happens:** Hardcoded `v1.0` assumption that only `uk` drives on the left among the 36 `1.62` countries.
**How to avoid:** Compare `candidate.imperial_units != baseline.imperial_units` and `candidate.leftside_traffic != baseline.leftside_traffic` directly against `BaselineCountry`, and relax `ETS2R-INV-ICELAND` to a non-downgrade 5-axle 60t floor in both `_check_country_identity_and_laws()` (`line 246`) and `validate_promods_realism_invariants()` (`line 1085`).
**Warning signs:** Synthetic Ireland test failing `ETS2R-INV-LEFTSIDE`, or synthetic `1.63` Iceland 62t/6-axle baseline failing `ETS2R-INV-ICELAND`.

### Pitfall 5: `baseline refresh` Mutating `out_dir` on `--verify-build` Failure or Cross-Filesystem `os.replace()` Error on Windows
**What goes wrong:** Writing into `out_dir` before running `--verify-build` leaves a broken baseline on disk if Summer/Winter compilation fails; or staging in system `%TEMP%` (`C:\Users\...\Temp`) and calling `os.replace()` into `D:\CODE\...` raises `OSError: [WinError 17] The system cannot move the file to a different disk drive`.
**Why it happens:** `os.replace()` requires source and destination to reside on the same filesystem/volume.
**How to avoid:** For commit mode (`not dry_run`), always create the staging dir as a **sibling** of `out_dir` (`tempfile.mkdtemp(dir=out_dir.parent, prefix=".ets2r-baseline-stage-")`), run pre-commit `verify_baseline_bundle()` + `verify_build_fn(staging_dir)` BEFORE touching `out_dir`, then swap the 4 payload JSONs first and `manifest.json` last via `os.replace()`, cleaning up `staging_dir` in `finally:`. For `dry_run` with `--verify-build`, stage in system temp (`dir=None`) so zero temp folders are created inside the repo.
**Warning signs:** Testing `--verify-build` failure and finding `out_dir` modified, or testing on a separate drive letter (`D:\`).

### Pitfall 6: `baseline diff` `--check-registry` Missing Multiple Unmapped Boards or Mutating Nothing vs Temp Dir
**What goes wrong:** Calling `classify_all_fuel_boards()` raises on the first unmapped `gas_ie_hvo` board and hides subsequent unmapped boards (`gas_ie_adblue`, etc.); meanwhile `validate_law_registry()` expects a filesystem `baseline_dir` path rather than an in-memory `BaselineBundle`.
**Why it happens:** `totem_catalog.classify_all_fuel_boards()` is fail-fast for packaging, and `registry.loader.validate_law_registry()` reads `countries.json` and `speed_limits.json` from disk.
**How to avoid:** Iterate `sorted(candidate.fuel_boards.boards, key=lambda b: b.board_name)` calling `classify_fuel_board(board)` per board inside `try/except ValueError`, and materialize `countries.json` + `speed_limits.json` into a short-lived `tempfile.TemporaryDirectory()` (cleaned up immediately) when invoking `cli_pkg.validate_law_registry()` in live `--game-dir` mode.

## Code Examples

### Example 1: Strict Frozen Pydantic Diff & Probe Models (`baseline/extractor.py` & `baseline/diff.py`)
```python
# Source: Project conventions verified in src/ets2_realism/validate/models.py:10-37 & registry/models.py:11-34
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

DriftSeverity = Literal["BREAKING", "ACTION_REQUIRED", "INFO"]
DriftDomain = Literal[
    "version",
    "countries",
    "speed_limits",
    "fuel_boards",
    "locales",
    "dlc_archives",
]

class DlcArchiveProbe(BaseModel):
    """Structured stripped-root HashFS v2 payload probe for one ``dlc_*.scs`` archive."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    archive_name: str
    country_paths: list[str] = Field(default_factory=list)
    speed_limit_paths: list[str] = Field(default_factory=list)
    fuel_board_paths: list[str] = Field(default_factory=list)
    locale_paths: list[str] = Field(default_factory=list)
    traffic_paths: list[str] = Field(default_factory=list)
    legacy_country_audit_count: int = 0

    @property
    def has_pipeline_payload(self) -> bool:
        return bool(
            self.country_paths
            or self.speed_limit_paths
            or self.fuel_board_paths
            or self.locale_paths
        )
```

### Example 2: Site-Packages & Package-Tree Output Guard (`baseline/extractor.py`)
```python
# Source: Verified against src/ets2_realism/paths.py:31,144-165 & tests/test_wheel_packaging.py:264-327
import importlib.resources
from pathlib import Path

_FORBIDDEN_OUT_DIR_SEGMENTS: frozenset[str] = frozenset(
    {"_ets2_realism_data", "site-packages", "dist-packages"}
)

def assert_safe_baseline_out_dir(out_dir: Path | str) -> Path:
    """Refuse writes into _ets2_realism_data, ets2_realism package tree, or site-packages."""
    raw = Path(out_dir)
    resolved = raw.resolve()

    for candidate in (raw, resolved):
        for part in candidate.parts:
            if part.lower() in _FORBIDDEN_OUT_DIR_SEGMENTS:
                raise ValueError(
                    f"Refusing to write baseline files into protected package path: {out_dir}"
                )

    pkg_root = Path(__file__).resolve().parent.parent  # src/ets2_realism or site/ets2_realism
    if resolved.is_relative_to(pkg_root):
        raise ValueError(
            f"Refusing to write baseline files inside installed ets2_realism package: {out_dir}"
        )

    try:
        data_root = importlib.resources.files("_ets2_realism_data")
    except ModuleNotFoundError:
        data_root = None
    if isinstance(data_root, Path) and resolved.is_relative_to(data_root.resolve()):
        raise ValueError(
            f"Refusing to write baseline files into _ets2_realism_data package: {out_dir}"
        )

    return resolved
```

### Example 3: Baseline-Driven Invariants (`validate/invariants.py`)
```python
# Source: Verified replacement for src/ets2_realism/validate/invariants.py:171-192, 246-251
if candidate.imperial_units != baseline.imperial_units:
    collector.error(
        "ETS2R-INV-IDENTITY",
        sui_path,
        f"imperial_units mismatch for {slug!r}: got {candidate.imperial_units!r}, "
        f"expected {baseline.imperial_units!r}",
    )

if candidate.leftside_traffic != baseline.leftside_traffic:
    collector.error(
        "ETS2R-INV-LEFTSIDE",
        sui_path,
        f"leftside_traffic violation for {slug!r}: got {candidate.leftside_traffic!r}, "
        f"expected {baseline.leftside_traffic!r}",
    )

# Non-downgrade Iceland 5-axle 60t floor (prevents 1.63+ axle increases from false-failing)
if slug == "iceland" and (
    len(cand_axles) < len(_ICELAND_AXLES)
    or any(cand_axles[idx] < floor for idx, floor in enumerate(_ICELAND_AXLES))
):
    collector.error(
        "ETS2R-INV-ICELAND",
        sui_path,
        f"Iceland mass_limit_per_axle_count[] must meet or exceed 5-axle 60t floor "
        f"{_ICELAND_AXLES}, got {cand_axles}",
    )
```

### Example 4: CLI Monkeypatch Seam & Callback Injection (`cli/baseline_cmd.py`)
```python
# Source: Verified seam in src/ets2_realism/cli/registry_cmd.py:48-61 & tests/test_cli_scaffold.py:173-260
import tempfile
from pathlib import Path
import ets2_realism.cli as cli_pkg
from ets2_realism.package import build_core_edition
from ets2_realism.paths import (
    DEFAULT_ICONS_REL,
    DEFAULT_LAWS_REL,
    DEFAULT_MAPPINGS_REL,
    DEFAULT_PRICES_LOCK_REL,
)
from ets2_realism.validate import validate_local_zip, validate_workshop_package

def _run_verify_build_smoke(staged_baseline_dir: Path) -> None:
    resolved_laws = cli_pkg.resolve_bundled_path(DEFAULT_LAWS_REL)
    resolved_mappings = cli_pkg.resolve_bundled_path(DEFAULT_MAPPINGS_REL)
    resolved_icons = cli_pkg.resolve_bundled_path(DEFAULT_ICONS_REL)
    resolved_lock = cli_pkg.resolve_bundled_path(DEFAULT_PRICES_LOCK_REL)
    with tempfile.TemporaryDirectory(prefix="ets2r-verify-build-") as tmp_str:
        build_root = Path(tmp_str)
        for season in ("summer", "winter"):
            built = build_core_edition(
                season,
                build_root,
                laws_dir=resolved_laws,
                mappings_path=resolved_mappings,
                baseline_dir=staged_baseline_dir,
                icons_dir=resolved_icons,
                prices_lock_path=resolved_lock,
            )
            ws_report = validate_workshop_package(
                built.workshop_dir, baseline_dir=staged_baseline_dir, profile="core"
            )
            zip_report = validate_local_zip(
                built.local_zip_path, baseline_dir=staged_baseline_dir, profile="core"
            )
            if not ws_report.ok or not zip_report.ok:
                issues = [*ws_report.issues, *zip_report.issues]
                summary = "; ".join(f"{i.code}: {i.detail}" for i in issues[:5])
                raise ValueError(f"--verify-build failed for {season}: {summary}")
```

## State of the Art

| Old Approach (`v1.1`) | Current Approach (Phase 11 / `v2.0`) | When Changed | Impact |
|-----------------------|--------------------------------------|--------------|--------|
| `baseline extract --check` (binary byte-equality pass/fail only) | `baseline diff` (6-domain semantic drift + `BREAKING`/`ACTION_REQUIRED`/`INFO` + `--check-registry` + `--json` + `--markdown` + `--candidate-baseline-dir` + `--fail-on-drift` exit `2`) | Phase 11 | Turns ETS2 `1.63+` patch forensics into a 10-second deterministic triage report. |
| Raw in-place `baseline extract` (no staging, no site-packages guard, narrow `repo/data` raw-cache guard) | Atomic `baseline refresh` (sibling temp staging, pre/post `verify_baseline_bundle()`, transactional `--verify-build`, `assert_safe_baseline_out_dir()`, full `repo_root` raw-cache block) | Phase 11 | Eliminates partial writes, installed-package corruption, and raw `.sii`/`.sui` checkout leaks. |
| Hardcoded `expected_leftside = slug == "uk"` + exact `_ICELAND_AXLES` equality + `_audit_dlc_archives()` counts mixing traffic files | Baseline-driven `leftside_traffic`/`imperial_units`, non-downgrade `ETS2R-INV-ICELAND` floor, and structured stripped-root `probe_dlc_archives()` separating traffic from real payloads | Phase 11 | Future-proofs validator & extractor for ETS2 `1.63+` and Ireland / new map DLCs. |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| *(empty)* | — | — | — |

All factual claims, file paths, schemas, constants, error codes, and test contracts in this research were verified directly against the repository source files and local toolchain in this session.

## Open Questions

None — all architectural, schema, CLI, guard, and testing decisions were locked in `11-CONTEXT.md` (D-01 through D-12) and verified against the codebase.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| `uv` | Offline venv & test runner | ✓ | `0.11.31` | — |
| Python | Runtime & test execution | ✓ | `3.12.13` | — |
| `pytest` + `pytest-cov` | Automated test & coverage suite | ✓ | `9.2.0` | — |
| `ruff` | Lint (`RUF022`, etc.) & formatting | ✓ | `0.17.5` | — |
| `basedpyright` | Strict type checking | ✓ | `1.40.2` | — |
| Local ETS2 Steam install | Opt-in `@pytest.mark.local_ets2` smoke test only | Sandboxed (outside repo workspace) | — | 100% of Phase 11 CI/regression tests run offline via synthetic HashFS v2 fixtures; `@pytest.mark.local_ets2` auto-skips when archives are absent or unreadable. |

**Missing dependencies with no fallback:** None.
**Missing dependencies with fallback:** Local ETS2 install is only needed for the opt-in `@pytest.mark.local_ets2` smoke test (deselected in CI and skipped gracefully when unavailable).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | `pytest 9.2.0` + `pytest-cov` (`core = "sysmon"`, `branch = false`, `--cov-fail-under=85`) [VERIFIED: pyproject.toml:79-103] |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options]`, `[tool.coverage.*]`) [VERIFIED: pyproject.toml:79-103] |
| Quick run command | `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py tests/test_docs_sync.py -m "not live_network and not local_ets2 and not local_promods"` |
| Full suite command | `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail` |

*(Windows execution note: Always pass `-u` on Python/pytest commands and set `WaitMsBeforeAsync: 10000` + `NotificationTimeoutSeconds: 45` for full suites. Targeted tests without `session_core_editions` finish in `< 10s`; suites invoking `session_core_editions` such as `tests/test_validate_invariants.py` take `~60–90s` on first fixture build.)*

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| PATCH-01 | 6-domain `diff_baseline_bundles()`, `BREAKING`/`ACTION_REQUIRED`/`INFO` severity, `--json`, `--markdown`, `--candidate-baseline-dir`, mutual-exclusion exit `1`, `--fail-on-drift` exit codes (`0` clean/INFO-only, `2` BREAKING/ACTION_REQUIRED, `1` I/O/archive error) | unit + CLI integration | `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py -k "diff" -m "not local_ets2"` | ❌ Wave 0 (`tests/test_baseline_diff_refresh.py`) |
| PATCH-02 | `baseline diff --check-registry` 5-point readiness checklist (`ets2_countries.json` version/slug/`country_id`, `data/laws/countries/` + `validate_law_registry()`, `totem_catalog` unmapped `gas_ie_hvo` + spacer check, `paths.py` 5-file migration checklist, `validate.EXPECTED_CORE_COUNTRY_SLUGS`), plus automatic post-refresh checklist & `cli_pkg.resolve_bundled_path` seam | unit + CLI integration | `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py -k "check_registry or readiness or checklist" -m "not local_ets2"` | ❌ Wave 0 (`tests/test_baseline_diff_refresh.py`) |
| PATCH-03 | Atomic `baseline refresh` sibling staging, `manifest.json` swapped last, clean no-op when byte-identical, fresh explicit bootstrap, `--dry-run`, transactional pre-commit `--verify-build` (pass + abort leaving `out_dir` untouched + `--dry-run --verify-build`), `assert_safe_baseline_out_dir()` blocking `_ets2_realism_data`/`site-packages`/`ets2_realism` (both `refresh` & `extract`), `repo_root` `--raw-cache-dir` block, outside-checkout default fail-fast | unit + CLI integration | `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py -k "refresh or guard or raw_cache or verify_build" -m "not local_ets2"` | ❌ Wave 0 (`tests/test_baseline_diff_refresh.py`); ✅ existing `tests/test_baseline_extractor.py` |
| PATCH-04 | Baseline-driven `leftside_traffic`/`imperial_units` parity (Ireland passes, mutated LHT/imperial rejected), non-downgrade `ETS2R-INV-ICELAND` floor (40t rejected, 62t/6-axle accepted), version-neutral diagnostics, stripped-root HashFS v2 `probe_dlc_archives()` (`dlc_ireland.scs` `BREAKING` vs `dlc_traffic_only.scs` noise-free + `ProtectedPayloadError`/`UnsupportedCompressionError` propagation), opt-in `@pytest.mark.local_ets2` smoke | unit + integration | `uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_validate_invariants.py -k "ireland or iceland or dlc or leftside" -m "not local_ets2"` | ❌ Wave 0 (`tests/test_baseline_diff_refresh.py`); ✅ existing `tests/test_validate_invariants.py` |
| Cross-cutting | AST DAG wall for `baseline/` (zero upward imports), `docs/CLI_REFERENCE.md` live parser/flag parity, standalone wheel clean-room `240`-file & read-only `isolated_site` invariants | contract / smoke | `uv run --offline python -u -m pytest -q tests/test_cli_scaffold.py tests/test_docs_sync.py tests/test_wheel_packaging.py` | ✅ existing (`tests/test_cli_scaffold.py`, `tests/test_docs_sync.py`, `tests/test_wheel_packaging.py`) |

### Sampling Rate
- **Per task commit:** `uv run --offline ruff check && uv run --offline ruff format --check && uv run --offline basedpyright && uv run --offline python -u -m pytest -q tests/test_baseline_diff_refresh.py tests/test_baseline_extractor.py tests/test_baseline_contracts.py tests/test_cli_scaffold.py tests/test_docs_sync.py -m "not live_network and not local_ets2 and not local_promods"`
- **Per wave merge:** Add `tests/test_validate_invariants.py` and `tests/test_wheel_packaging.py`
- **Phase gate:** Full suite green (`ruff check`, `ruff format --check`, `basedpyright`, full offline `pytest` with `--cov=ets2_realism --cov-fail-under=85`, and `ets2-realism audit taint`) before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_baseline_diff_refresh.py` — new offline regression suite covering `PATCH-01`, `PATCH-02`, `PATCH-03`, and `PATCH-04` (synthetic ETS2 `1.63.0.0` + Ireland DLC + stripped-root HashFS v2 `dlc_ireland.scs` + benign `dlc_traffic_only.scs` + unmapped `gas_ie_hvo.sii` + protected/unsupported DLC error propagation + atomic refresh/rollback + site-packages/`repo_root` guards + opt-in `@pytest.mark.local_ets2` smoke test).
- [ ] Extend `tests/test_cli_scaffold.py:test_phase5_ast_dag_isolation_walls` — add `"baseline": frozenset({"normalize", "registry", "fetch", "package", "validate", "merge", "publish", "audit", "cli"})` to `wall_specs` (permanent AST lock for Anti-Pattern 4).
- [ ] Extend `tests/test_cli_scaffold.py:test_cli_resolve_bundled_path_monkeypatch_seam_is_live` — optional assertion verifying `baseline diff --check-registry` also observes `cli_pkg.resolve_bundled_path`.
- [ ] Note on existing test filenames: HashFS v1/v2 builders live in `tests/test_vfs_archives.py:98-205` and `tests/test_baseline_extractor.py:41-136` (there is no `tests/test_vfs_hashfs.py`). Reuse `_build_hashfs_v2` pattern from `tests/test_baseline_extractor.py` (with optional `comp_nibble` parameter as in `tests/test_vfs_archives.py:98-167`) inside `tests/test_baseline_diff_refresh.py`.

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Purely offline local archive & JSON tooling; zero credentials or network calls. |
| V3 Session Management | no | Stateless CLI execution. |
| V4 Access Control | yes | `assert_safe_baseline_out_dir()` prevents writes into installed `_ets2_realism_data`, `site-packages`, `dist-packages`, or `ets2_realism` package trees; `resolve_refresh_out_dir()` fails fast outside a repo checkout. |
| V5 Input Validation | yes | Strict Pydantic v2 (`ConfigDict(strict=True, frozen=True, extra="forbid")`), `normalize_vfs_path()`, mutually exclusive CLI flag validation (`--game-dir` vs `--candidate-baseline-dir`), bounded HashFS/ZIP decompression (`vfs/hashfs.py:31-32`). |
| V6 Cryptography | yes | Stdlib `hashlib.sha256` exclusively via `verify_baseline_bundle()` for pre-commit and post-commit clean-room integrity checks. |
| V12 Files & Resources | yes | Clean-room IP boundary: `extract_baseline()` blocks `--raw-cache-dir` anywhere inside `find_repo_root()`; `baseline refresh` omits `--raw-cache-dir` entirely; `verify_baseline_bundle()` rejects `.sii`/`.sui`, BOM, and CRLF; sibling temp staging cleaned unconditionally in `finally:`; `_write_bytes_atomic()` for `--markdown`. |

### Known Threat Patterns for Python Local Archive / File CLI

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Clean-room IP leakage (raw `.sii`/`.sui` dumped inside Git repo) | Information Disclosure | Widen `extract_baseline()` guard from `repo_root / "data"` to all of `find_repo_root()`; omit `--raw-cache-dir` on `baseline refresh`; run `verify_baseline_bundle()` pre- and post-commit. |
| Installed package / `site-packages` tampering | Tampering | Shared `assert_safe_baseline_out_dir()` called in both `write_baseline_bundle()` and `refresh_baseline_bundle()`, inspecting both raw and `.resolve()` path segments + `ets2_realism` / `_ets2_realism_data` roots. |
| Partial / torn baseline writes on crash or `--verify-build` failure | Tampering / DoS | Sibling temp staging (`tempfile.mkdtemp(dir=out_dir.parent)`), pre-commit `verify_baseline_bundle()` + transactional `--verify-build`, per-file `os.replace()` with `manifest.json` last, `finally: shutil.rmtree()`. |
| Zip/HashFS bomb or obfuscated/unsupported DLC archive bypass | DoS / Tampering | Existing `MAX_V2_TABLE_BYTES` / `MAX_ENTRY_DECOMPRESSED_BYTES` caps in `vfs/hashfs.py`; explicit `ProtectedArchiveStub` and `unsupported_compression` error propagation in `probe_dlc_archives()`. |
| Host path / timestamp leakage into committed JSON baselines | Information Disclosure | Zero `extracted_at`, host OS, or local filesystem paths inside `BaselineManifest` or payload JSONs; verified by `test_baseline_contracts.py` and `test_baseline_diff_refresh.py`. |

## Sources

### Primary (HIGH confidence)
- Direct codebase verification (2026-12-13):
  - `src/ets2_realism/baseline/__init__.py`, `models.py`, `extractor.py`
  - `src/ets2_realism/paths.py`
  - `src/ets2_realism/vfs/hashfs.py`
  - `src/ets2_realism/sii/speed_limits.py`
  - `src/ets2_realism/validate/__init__.py`, `_contents.py`, `invariants.py`, `models.py`, `workshop.py`
  - `src/ets2_realism/normalize/__init__.py`, `totem_catalog.py`
  - `src/ets2_realism/registry/__init__.py`, `loader.py`, `models.py`
  - `src/ets2_realism/package/__init__.py`, `builder.py`, `totems.py`
  - `src/ets2_realism/cli/__init__.py`, `_common.py`, `baseline_cmd.py`, `registry_cmd.py`, `validate_cmd.py`
  - `data/baselines/ets2_1.62_def/manifest.json`, `locales.json`, `data/mappings/ets2_countries.json`
  - `docs/CLI_REFERENCE.md`, `pyproject.toml`
  - `tests/test_baseline_contracts.py`, `test_baseline_extractor.py`, `test_cli_scaffold.py`, `test_docs_sync.py`, `test_validate_invariants.py`, `test_vfs_archives.py`, `test_wheel_packaging.py`, `_fixtures.py`, `conftest.py`
- Project context & v2.0 blueprints: `.planning/phases/11-ets2-game-patch-drift-detector-baseline-refresh-cli/11-CONTEXT.md`, `.planning/REQUIREMENTS.md`, `.planning/STATE.md`, `.planning/research/{SUMMARY,FEATURES,ARCHITECTURE,PITFALLS}.md`.
- Local SCS Modding Wiki mirror: `.agents/skills/scs-modding-wiki/SKILL.md`, `docs/tools/game_archive_extractor.md`.

### Secondary (MEDIUM confidence)
- None needed — all Phase 11 behaviors are internal Python contracts verified directly against repository sources.

### Tertiary (LOW confidence)
- None.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — zero new PyPI dependencies; all existing versions verified in `pyproject.toml` and live `uv` environment.
- Architecture: HIGH — every module boundary, AST DAG wall, CLI monkeypatch seam, and `docs/CLI_REFERENCE.md` sync contract verified directly from source.
- Pitfalls: HIGH — uncovered `ProtectedArchiveStub` silent `list_paths()` trap, `test_docs_sync.py` CLI flag enforcement, missing `validate/__init__.py` re-export, and `classify_all_fuel_boards()` fail-fast behavior directly from disk.

**Research date:** 2026-12-13
**Valid until:** 2027-01-12 (stable internal Python architecture)
