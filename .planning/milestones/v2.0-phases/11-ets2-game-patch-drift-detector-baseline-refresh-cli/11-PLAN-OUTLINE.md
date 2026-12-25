# Phase 11 Plan Outline — ETS2 Game-Patch Drift Detector & Baseline Refresh CLI

**Phase:** `11-ets2-game-patch-drift-detector-baseline-refresh-cli`
**Plans:** 5 plans in 4 waves
**Requirements:** `PATCH-01`, `PATCH-02`, `PATCH-03`, `PATCH-04`
**Architecture:** Bottom-up AST DAG (`baseline/extractor.py` || `validate/` -> `baseline/diff.py` -> `baseline/refresh.py` + `baseline/__init__.py` -> `cli/baseline_cmd.py` + `docs/CLI_REFERENCE.md` + AST/E2E contracts). Zero new PyPI dependencies (`uv.lock` untouched). `docs/CLI_REFERENCE.md` is updated in `11-05` alongside CLI subcommand registration so `tests/test_docs_sync.py` remains green after every wave.

## Plan Decomposition

| Plan ID | Objective | Wave | Depends On | Requirements |
|---------|-----------|------|------------|--------------|
| 11-01 | Add structured stripped-root HashFS v2 `dlc_*.scs` probing (`DlcArchiveProbe`, `probe_dlc_archives`), shared `assert_safe_baseline_out_dir()` guard, and full `repo_root` raw-cache guard in `baseline/extractor.py` | 1 | none | PATCH-03, PATCH-04 |
| 11-02 | Replace hardcoded `slug == "uk"` with baseline-driven `leftside_traffic`/`imperial_units` parity, relax `ETS2R-INV-ICELAND` to a non-downgrade 5-axle 60t floor, make diagnostics version-neutral, and re-export `EXPECTED_CORE_COUNTRY_SLUGS` in `validate/` | 1 | none | PATCH-02, PATCH-04 |
| 11-03 | Build pure bottom-of-DAG 6-domain semantic diff engine (`load_baseline_bundle`, `diff_baseline_bundles`, `render_baseline_diff_markdown`) and synthetic ETS2 `1.63` + Ireland DLC HashFS v2 test fixtures | 2 | 11-01 | PATCH-01 |
| 11-04 | Build guarded Windows-safe sibling-staged atomic baseline refresh engine (`resolve_refresh_out_dir`, `refresh_baseline_bundle` with `verify_build_fn` callback) and `RUF022`-sorted `baseline/__init__.py` exports | 3 | 11-01, 11-03 | PATCH-03 |
| 11-05 | Wire `baseline diff` & `baseline refresh` CLI subcommands, 5-point `--check-registry` readiness checklist, transactional `--verify-build` smoke gate, `docs/CLI_REFERENCE.md` parity, `baseline` AST DAG wall, and full synthetic `1.63` + Ireland DLC E2E regression suite | 4 | 11-02, 11-04 | PATCH-01, PATCH-02, PATCH-03, PATCH-04 |

## File Ownership & Scope Map (Zero Same-Wave Overlap)

### `11-01` (Wave 1 — Foundation Extractor & Guards, TDD)
- **Tracked files modified:**
  - `src/ets2_realism/baseline/extractor.py` — Add `DLC_PROBE_SEEDED_PREFIXES`, frozen `DlcArchiveProbe` model, `probe_dlc_archives()` (stripped-root seeded prefixes, benign `traffic*.sii` vs real country/speed/fuel-board/locale payload classification, strict `ProtectedArchiveStub` / `unsupported_compression` error propagation, schema-v1 compatible `_audit_dlc_archives()`), `assert_safe_baseline_out_dir()` hooked into `write_baseline_bundle()`, and widen `extract_baseline()` `raw_cache_dir` guard from `repo_root / "data"` to all of `find_repo_root()` (D-07, D-10).
  - `tests/test_baseline_extractor.py` — Unit tests for `probe_dlc_archives()` (stripped-root HashFS v2 `dlc_ireland.scs`, benign `dlc_traffic_only.scs`, `AEM!` `ProtectedPayloadError`, `comp_nibble=2` `UnsupportedCompressionError`, empty/zero-DLC install), `assert_safe_baseline_out_dir()` (`_ets2_realism_data`, `site-packages`, `dist-packages`, `ets2_realism` tree, case-insensitive Windows/POSIX segments), and full `repo_root` `raw_cache_dir` rejection.
- **Edge predicates & probes:** `PATCH-04` empty (zero/empty DLC archives) and encoding (`normalize_vfs_path` + case-insensitive segment matching for output-dir safety).

### `11-02` (Wave 1 — Baseline-Driven Validator Invariants & Public Re-Export, TDD)
- **Tracked files modified:**
  - `src/ets2_realism/validate/invariants.py` — Replace hardcoded `expected_imperial = slug == "uk"` and `expected_leftside = slug == "uk"` with pure `BaselineCountry` parity (`ETS2R-INV-IDENTITY`, `ETS2R-INV-LEFTSIDE`); relax `ETS2R-INV-ICELAND` to a non-downgrade 5-axle 60t floor in both core (`_check_country_identity_and_laws`) and ProMods (`validate_promods_realism_invariants`); update `"from 1.62 baseline"` and `"1.62 12-key locales.json whitelist"` messages to version-neutral copy (D-11).
  - `src/ets2_realism/validate/__init__.py` — Re-export `EXPECTED_CORE_COUNTRY_SLUGS` publicly in `RUF022`-sorted `__all__` (D-06).
  - `tests/test_validate_invariants.py` — Unit regression tests verifying synthetic Ireland (`leftside_traffic=True, imperial_units=False`) passes parity, mutated `leftside_traffic`/`imperial_units` fails `ETS2R-INV-LEFTSIDE`/`ETS2R-INV-IDENTITY`, Iceland 5-axle 60t floor rejects 40t downgrades while accepting 62t/6-axle upgrades, and `from ets2_realism.validate import EXPECTED_CORE_COUNTRY_SLUGS` works.
- **Edge predicates & probes:** `PATCH-04` empty/null boolean parity and non-downgrade axle boundary (`< 5` axles or any axle `< floor` fails; `>= 5` axles meeting floor passes).

### `11-03` (Wave 2 — Pure 6-Domain Semantic Diff Engine & Synthetic `1.63` Fixtures, TDD)
- **New files created:**
  - `src/ets2_realism/baseline/diff.py` — Bottom-of-DAG pure module (zero imports from `normalize/`, `registry/`, `package/`, `validate/`, `cli/`): `DriftSeverity`, `DriftDomain`, frozen `DriftFinding`, `BaselineDiffSummary`, `BaselineDiffReport`, `load_baseline_bundle()` (UTF-8 no-BOM LF validation), 6-domain `diff_baseline_bundles()` (`version`, `countries`, `speed_limits`, `fuel_boards`, `locales`, `dlc_archives` live + offline fallback, `major_minor_changed`, `math.isclose` float tolerance, deterministic ordering), and deterministic `render_baseline_diff_markdown()` with zero timestamps or host paths (D-05, D-07, D-08).
  - `tests/test_baseline_diff_refresh.py` — Initialized with reusable offline synthetic ETS2 `1.63.0.0` + Ireland DLC + stripped-root HashFS v2 `dlc_ireland.scs` + `dlc_traffic_only.scs` + unmapped `gas_ie_hvo.sii` builders plus exhaustive unit tests for `load_baseline_bundle()`, all 6 diff domains, `BREAKING`/`ACTION_REQUIRED`/`INFO` severity classification, offline `dlc_probes=None` fallback, float tolerance boundaries, empty/identical bundles, deterministic finding order, and Markdown rendering (D-05, D-08, D-12).
- **Edge predicates & probes:** `PATCH-01` adjacency (`rel_tol=1e-5, abs_tol=1e-5` boundary & `major.minor` vs patch boundary), empty (zero-diff / empty `dlc_probes` / single-country bundle), and ordering (deterministic sorted output by severity rank, domain, target, code).

### `11-04` (Wave 3 — Guarded Atomic Sibling-Staged Refresh Engine & `baseline` Barrel, TDD)
- **New files created:**
  - `src/ets2_realism/baseline/refresh.py` — Bottom-of-DAG atomic state machine (zero upward imports): `RefreshStatus`, frozen `BaselineRefreshResult`, `resolve_refresh_out_dir()` (`find_repo_root() / DEFAULT_BASELINE_REL`, fail-fast outside checkout, guarded by `assert_safe_baseline_out_dir()`), and `refresh_baseline_bundle()` implementing clean byte-identical no-op (still running `verify_build_fn` if supplied), fresh explicit bootstrap, `--dry-run`, sibling `tempfile.mkdtemp(dir=out_dir.parent)` staging, pre-commit `verify_baseline_bundle()`, transactional `verify_build_fn(staging_dir)` callback, Windows-safe per-file `os.replace()` with `manifest.json` committed last, post-commit `verify_baseline_bundle()`, and unconditional `finally: shutil.rmtree()` cleanup (D-01, D-02, D-03, D-04, D-09, D-10).
- **Tracked files modified:**
  - `src/ets2_realism/baseline/__init__.py` — Re-export new public constants, models, and functions from `extractor.py`, `diff.py`, and `refresh.py` in `RUF022` `__all__` order.
  - `tests/test_baseline_diff_refresh.py` — Append refresh engine unit tests: idempotent clean no-op (no file rewrite), fresh explicit directory bootstrap, non-blocking `BREAKING` refresh, `--dry-run` (zero target mutation + `--dry-run` with `verify_build_fn`), transactional `verify_build_fn` abort leaving `out_dir` byte-identical, `manifest.json` swapped last + temp dir cleanup on mid-commit error, outside-checkout default fail-fast, and `site-packages`/`_ets2_realism_data` guard enforcement.
- **Edge predicates & probes:** `PATCH-03` idempotency (second run on identical input exits as `noop` without rewriting files) and concurrency/atomicity (unique sibling `mkdtemp` prefix, `manifest.json` committed last, zero partial writes on exception, unconditional `finally` cleanup).

### `11-05` (Wave 4 — CLI Subcommands, 5-Point Readiness Checklist, Docs Sync & Full E2E Contracts)
- **Tracked files modified:**
  - `src/ets2_realism/cli/baseline_cmd.py` — Register `ets2-realism baseline diff` (`--game-dir`, `--candidate-baseline-dir`, `--baseline-dir`, `--check-registry`, `--json`, `--markdown`, `--fail-on-drift`) and `ets2-realism baseline refresh` (`--game-dir`, `--out-dir`, `--dry-run`, `--verify-build`, `--json`, omitting `--raw-cache-dir`); implement top-of-DAG 5-point deterministic readiness checklist (`ets2_countries.json`, `data/laws/countries/` + `cli_pkg.validate_law_registry()`, exhaustive per-board `totem_catalog.classify_fuel_board()`, `paths.DEFAULT_BASELINE_REL` + 5-file migration checklist, `validate.EXPECTED_CORE_COUNTRY_SLUGS`) via `cli_pkg.resolve_bundled_path`; wire transactional `_run_verify_build_smoke()` callback (`build_core_edition` Summer+Winter + `validate_workshop_package` + `validate_local_zip`); enforce `--game-dir`/`--candidate-baseline-dir` mutual exclusion (exit `1`), `--fail-on-drift` exit code `2` policy, and atomic `--markdown` export via `_write_bytes_atomic()` (D-01..D-10).
  - `docs/CLI_REFERENCE.md` — Sync Table of Contents, Exit Codes (`2` for `baseline diff --fail-on-drift`), Command Overview (`extract`, `diff`, `refresh`), and full `### \`baseline diff\`` / `### \`baseline refresh\`` sections documenting every registered `--flag` in backticks (keeps `tests/test_docs_sync.py` green).
  - `tests/test_cli_scaffold.py` — Add `"baseline"` to `wall_specs` in `test_phase5_ast_dag_isolation_walls` (permanent zero-upward-import lock) and verify `baseline diff` observes `cli_pkg.resolve_bundled_path` in `test_cli_resolve_bundled_path_monkeypatch_seam_is_live`.
  - `tests/test_baseline_diff_refresh.py` — Append end-to-end CLI tests (`baseline diff` live synthetic `1.63` + Ireland DLC, `--candidate-baseline-dir` offline diff, mutual exclusion exit `1`, `--check-registry` flagging `gas_ie_hvo` + Ireland + `1.63` 5-file checklist, `--json`, `--markdown` LF atomic output, `--fail-on-drift` exit `0`/`1`/`2`, `baseline refresh` `--dry-run`, real `--verify-build` pass & abort-on-failure, automatic post-refresh checklist, and opt-in `@pytest.mark.local_ets2` smoke test) (D-12).
- **Edge predicates & probes:** `PATCH-01` CLI exit-code boundaries (`0`/`1`/`2`), `PATCH-02` exhaustive multi-board readiness reporting without fail-fast truncation, and full cross-cutting gates (`ruff`, `basedpyright`, `test_docs_sync.py`, `test_cli_scaffold.py`, `test_wheel_packaging.py`).

## OUTLINE COMPLETE
