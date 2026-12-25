# Phase 11: ETS2 Game-Patch Drift Detector & Baseline Refresh CLI - Context

**Gathered:** 2026-12-13
**Status:** Ready for planning
**Scope:** Requirements `PATCH-01`, `PATCH-02`, `PATCH-03`, `PATCH-04`

<domain>
## Phase Boundary

Phase 11 delivers read-only ETS2 game-patch drift detection, downstream registry/totem readiness auditing, guarded atomic clean-room baseline refreshing, stripped-root HashFS v2 `dlc_*.scs` payload probing, and baseline-driven country validation so the pipeline handles ETS2 `1.63+` and future map DLCs (such as Ireland) cleanly without manual archive forensics or hardcoded `1.62`/`uk` regressions. Specifically, it delivers:
- **6-Domain Read-Only Drift Detector (`PATCH-01`):** `ets2-realism baseline diff` against an auto-discovered (`resolve_game_dir()`) or explicit ETS2 Steam install (plus offline `--candidate-baseline-dir` bundle-vs-bundle comparison) inspecting all 6 archive domains (`version.scs`, `def.scs` countries/speed limits/fuel boards, `locale.scs` locales/`tz_*`/`fp_*`, and `dlc_*.scs` payload audits) with `BREAKING` / `ACTION_REQUIRED` / `INFO` severity, `--json` output, optional `--markdown PATH` atomic export, and `--fail-on-drift` exit code `2`.
- **Deterministic Downstream Readiness Checklist (`PATCH-02`):** `ets2-realism baseline diff --check-registry` (opt-in on `baseline diff`, automatic in `baseline refresh`'s post-refresh summary) cross-checking an extracted ETS2 install against `data/mappings/ets2_countries.json`, `data/laws/countries/`, `normalize/totem_catalog.py` board classification, `paths.py` `DEFAULT_BASELINE_REL` + wheel migration files, and `validate.EXPECTED_CORE_COUNTRY_SLUGS`, flagging unmapped new `gas_*` boards, new DLC countries, and `baseline_game_version` drift in one deterministic checklist.
- **Guarded Atomic Clean-Room Baseline Refresh (`PATCH-03`):** `ets2-realism baseline refresh` (supporting `--dry-run`, transactional pre-commit `--verify-build` temp Summer/Winter compile + Offline SCS Workshop Validator smoke check, and `--json`) using sibling temp staging, pre-commit `verify_baseline_bundle()` SHA-256 verification, Windows-safe per-file `os.replace()` (committing `manifest.json` last), post-commit verification, and strict guards blocking writes into installed `_ets2_realism_data` / `site-packages` or `--raw-cache-dir` anywhere inside `find_repo_root()`.
- **ETS2 `1.63+` & Future Map-DLC Resilience (`PATCH-04`):** Baseline-driven `leftside_traffic` and `imperial_units` parity in `validate/invariants.py` (replacing hardcoded `slug == "uk"`), non-downgrade `ETS2R-INV-ICELAND` floor + version-neutral diagnostic copy, expanded stripped-root HashFS v2 `dlc_*.scs` probing (`def/country/`, `def/sign/board/`, `locale/`) distinguishing real payloads from benign `traffic.*.sii` files, and offline synthetic `1.63` + Ireland DLC + stripped-root HashFS v2 regression tests (plus opt-in `@pytest.mark.local_ets2` smoke test).

Out of scope for Phase 11 (deferred to later v2.0 phases or explicitly excluded):
- Statutory Summer & Winter Coach (`bus`) speed-limit audit across 36 Vanilla + 20 ProMods territories (**Phase 12**, `COACH-01`..`COACH-04`).
- SteamCMD VDF/TOTP/runner primitives, anomaly gate, selective ledger finalizer, and multi-day hidden-item Workshop spike (**Phase 13**, `PUB-01`..`PUB-05`).
- Live Friday Phase B auto-publish cutover and fallback PR/alert automation (**Phase 14**, `PUB-06`, `PUB-07`).
- Auto-mutating `data/laws/`, `data/mappings/`, or `totems.py` during `baseline refresh` (refresh updates clean-room `data/baselines/` JSONs only).
- Running `baseline diff` against copyrighted SCS game archives inside GitHub Actions CI, or introducing any new PyPI dependencies (`uv.lock` stays untouched).
- Renaming `data/baselines/ets2_1.62_def` or breaking `RealismSnapshot` `schema_version: 1` / `ets2_countries.json` wire compatibility.

</domain>

<decisions>
## Implementation Decisions

### 1. Baseline Directory Versioning & Refresh Target (`PATCH-03`)
- **D-01 — In-Place Refresh on `DEFAULT_BASELINE_REL` + 5-File Major.Minor Migration Checklist:** `baseline refresh` updates the active baseline directory in place (preserving `1.62.x` zero-churn updates and `_ets2_realism_data` wheel packaging). Whenever `old.manifest.game_version` and `new.manifest.game_version` differ in `major.minor` (e.g., `1.62` -> `1.63`), emit an explicit 5-file migration checklist naming `src/ets2_realism/paths.py`, `pyproject.toml`, `data/mappings/ets2_countries.json`, `src/ets2_realism/validate/_contents.py` (`EXPECTED_CORE_COUNTRY_SLUGS`), and `tests/test_wheel_packaging.py`.
- **D-02 — Non-Blocking `BREAKING` Refresh with Prominent Findings:** When `baseline refresh` detects `BREAKING` drift (new/removed country, identity/physics change, new speed-limit vehicle/lane class, or `dlc_*.scs` shipping country/board/locale definitions), still write the verified clean-room baseline JSONs (unless `--dry-run` is passed or `--verify-build` fails) and surface all `BREAKING` findings and the post-refresh checklist prominently; do not require a separate `--force` flag.
- **D-03 — Safe Default `--out-dir` Resolution:** When `--out-dir` is omitted on `baseline refresh`, resolve exclusively via `find_repo_root() / DEFAULT_BASELINE_REL`. When invoked outside an `ets2-country-realism` checkout (e.g., from a standalone wheel install), fail fast with a clear error requiring an explicit `--out-dir` outside `site-packages` (never falling back to CWD or `_ets2_realism_data`).
- **D-04 — Clean No-Op When Identical & Fresh Bootstrap Support:** If the target `--out-dir` already exists and matches the freshly extracted bundle byte-for-byte (`verify_baseline_bundle()` passes with zero diffs), exit `0` as a clean no-op without rewriting files on disk (still executing `--verify-build` if explicitly requested). If an explicit `--out-dir` does not exist yet, allow `baseline refresh` to initialize it atomically.

### 2. Drift Taxonomy, `--fail-on-drift` & Expanded `dlc_*.scs` Probing (`PATCH-01`, `PATCH-02`, `PATCH-04`)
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

### 3. Refresh Safety Guards & Transactional `--verify-build` (`PATCH-03`)
- **D-09 — Transactional Pre-Commit `--verify-build` & Windows-Safe Atomic Staging:** Implement `src/ets2_realism/baseline/refresh.py` using a sibling temporary staging directory (`tempfile.mkdtemp(dir=out_dir.parent, prefix=".ets2r-baseline-stage-")`):
  1. Write all 5 deterministic UTF-8 no-BOM LF JSONs into the staging directory and run `verify_baseline_bundle(bundle, staging_dir)` **before** touching `out_dir`.
  2. When `--verify-build` is requested, run the temp Summer + Winter `build_core_edition()` + Offline SCS Workshop Validator (`validate_workshop_package(..., baseline_dir=staging_dir)` + `validate_local_zip(..., baseline_dir=staging_dir)`) smoke gate in a separate temp build directory **against `staging_dir` BEFORE committing** (orchestrated via a callback passed from top-of-DAG `cli/baseline_cmd.py` so `baseline/refresh.py` preserves zero imports from `package/`/`validate/`/`registry/`). If `--verify-build` fails, abort with exit `1` leaving `out_dir` completely untouched. (If `--dry-run --verify-build` are combined, run the verification against `staging_dir` and discard `staging_dir` without committing.)
  3. On commit, swap the 4 payload JSONs first (`countries.json`, `speed_limits.json`, `fuel_boards.json`, `locales.json`) and `manifest.json` last via per-file `os.replace()`, then run post-commit `verify_baseline_bundle(bundle, out_dir)` and unconditionally clean up `staging_dir` in `finally:`.
- **D-10 — Hardened `--raw-cache-dir` & `_ets2_realism_data` / `site-packages` Guards:**
  - Tighten `extract_baseline()` in `src/ets2_realism/baseline/extractor.py` to reject `raw_cache_dir` **anywhere** inside `find_repo_root()` (expanding the existing `repo_root / "data"` check to all of `repo_root`, forcing raw `.sii`/`.sui` caches to an external/temp path). Omit `--raw-cache-dir` from `ets2-realism baseline refresh` so refresh remains strictly clean-room JSON only.
  - Add a shared `assert_safe_baseline_out_dir(out_dir)` guard invoked by **both** `baseline/refresh.py` and `write_baseline_bundle()` (protecting both `baseline refresh` and `baseline extract`) that refuses to write into `_ets2_realism_data`, the installed `ets2_realism` package tree, or any `site-packages` / `dist-packages` path segment.

### 4. Baseline-Driven Validation & `1.63+` Regression Suite (`PATCH-04`)
- **D-11 — Baseline-Driven `leftside_traffic`/`imperial_units` & Version-Neutral Invariants:** In `src/ets2_realism/validate/invariants.py`:
  - Replace hardcoded `expected_imperial = slug == "uk"` and `expected_leftside = slug == "uk"` (`lines 171-192`) with pure baseline parity: `candidate.imperial_units != baseline.imperial_units` (`ETS2R-INV-IDENTITY`) and `candidate.leftside_traffic != baseline.leftside_traffic` (`ETS2R-INV-LEFTSIDE`), supporting Ireland (`leftside_traffic=True, imperial_units=False`) and any future DLC automatically.
  - Relax `ETS2R-INV-ICELAND` from exact `cand_axles != _ICELAND_AXLES` equality to a non-downgrade 5-axle 60t floor (`len(cand_axles) < len(_ICELAND_AXLES)` or any `cand_axles[idx] < _ICELAND_AXLES[idx]`, alongside the general `cand_axles[idx] < base_axles[idx]` check) so existing v1.0 Iceland regression tests stay green while `1.63+` baseline axle increases will not false-fail.
  - Make `"from 1.62 baseline"` / `"1.62 12-key locales.json whitelist"` diagnostic strings version-neutral (`"from baseline"`, `"baseline locales.json whitelist"`) after verifying no existing test asserts literal `"1.62"` in those messages.
- **D-12 — Synthetic `1.63` + Ireland DLC + Stripped-Root HashFS v2 Regression Suite:** Add `tests/test_baseline_diff_refresh.py` covering the full offline pipeline with synthetic ETS2 `1.63.0.0` archives (including a synthetic `ireland.sui` with `leftside_traffic: true, imperial_units: false`, an unmapped `gas_ie_hvo.sii` board, a stripped-root HashFS v2 `dlc_ireland.scs` containing `def/country/`, `def/sign/board/`, and `locale/`, and a benign `dlc_traffic_only.scs` containing `def/country/italy/traffic.it.sii`), verifying `probe_dlc_archives()`, 6-domain diff severities, `--fail-on-drift` exit codes (`0`/`1`/`2`), `--check-registry`, `--json`, `--markdown`, `--candidate-baseline-dir`, `--dry-run`, transactional pre-commit `--verify-build` (both pass and abort-on-failure), `_ets2_realism_data` / `repo_root` guards, and `validate_core_realism_invariants()` passing on Ireland and rejecting mutated `leftside_traffic`/`imperial_units`. Also include an opt-in `@pytest.mark.local_ets2` smoke test (automatically skipped when local ETS2 is absent).

### Agent's Discretion
- Exact Pydantic field names and internal helper structure in `src/ets2_realism/baseline/diff.py` and `src/ets2_realism/baseline/refresh.py` (following strict `ConfigDict(strict=True, frozen=True, extra="forbid")`, `Literal[...]` severity enums, `RUF022`-sorted `__all__`, and zero `print`/`logging` inside domain modules).
- Exact Markdown table layout and section ordering in `render_baseline_diff_markdown()` and terminal formatting in `cli/baseline_cmd.py`.
- Exact helper design for constructing synthetic stripped-root HashFS v2 `.scs` archives in `tests/test_baseline_diff_refresh.py` (reusing existing HashFS test builders in `tests/test_vfs_hashfs.py` where applicable).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing Phase 11:**

### Project & Milestone Specs
- `.planning/PROJECT.md` — Core value, v2.0 goals (`PATCH-V2`), zero-GPL and clean-room boundaries, Out-of-Scope items (`RealismSnapshot` v1 compatibility, no CI against SCS archives).
- `.planning/REQUIREMENTS.md` — Requirements `PATCH-01`, `PATCH-02`, `PATCH-03`, `PATCH-04` and Out-of-Scope guardrails.
- `.planning/ROADMAP.md` — Phase 11 goal, 4 success criteria, and research skip note.
- `.planning/STATE.md` — Locked v2.0 planning decisions (zero new PyPI deps, AST DAG preservation).

### v2.0 Research Blueprints
- `.planning/research/SUMMARY.md` — Executive summary, Phase 1 (`PATCH-V2`) deliverables, and gap analysis.
- `.planning/research/FEATURES.md` — Pillar 3 deep dive (6-domain drift taxonomy, severity mapping, CLI UX).
- `.planning/research/ARCHITECTURE.md` — Pattern 4 (bottom-of-DAG `baseline/` vs top-of-DAG `cli/baseline_cmd.py`), Flow 3, Anti-Pattern 4 (no `normalize`/`registry` in `baseline/`), and Anti-Pattern 6 (no `_ets2_realism_data` mutation).
- `.planning/research/PITFALLS.md` — Pitfalls 10 (`--raw-cache-dir` & determinism), 11 (`1.62`/`36`/`uk` hardcodings & Ireland DLC time bomb), and 12 (HashFS v2 stripped-root & `dlc_*.scs` discovery).

### Existing Source, Data & Test Files
- `src/ets2_realism/baseline/__init__.py`, `src/ets2_realism/baseline/models.py`, `src/ets2_realism/baseline/extractor.py`
- `src/ets2_realism/cli/baseline_cmd.py`, `src/ets2_realism/cli/_common.py`, `src/ets2_realism/cli/__init__.py`
- `src/ets2_realism/paths.py`, `src/ets2_realism/vfs/hashfs.py`
- `src/ets2_realism/validate/invariants.py`, `src/ets2_realism/validate/_contents.py`, `src/ets2_realism/validate/workshop.py`
- `src/ets2_realism/normalize/totem_catalog.py`, `src/ets2_realism/registry/loader.py`, `src/ets2_realism/package/builder.py`
- `data/baselines/ets2_1.62_def/manifest.json`, `data/mappings/ets2_countries.json`, `pyproject.toml`
- `tests/test_baseline_contracts.py`, `tests/test_validate_invariants.py`, `tests/test_cli_scaffold.py`, `tests/test_wheel_packaging.py`, `tests/test_vfs_hashfs.py`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/ets2_realism/baseline/extractor.py` — Already provides `extract_baseline()`, `write_baseline_bundle()`, `verify_baseline_bundle()`, `_bundle_all_file_bytes()`, and `_open_archive_ctx()` using `DEFAULT_SEEDED_PREFIXES`.
- `src/ets2_realism/paths.py` — Already provides stdlib-only `resolve_game_dir()`, `resolve_bundled_path()`, `find_repo_root()`, `DEFAULT_BASELINE_REL`, `DEFAULT_LAWS_REL`, `DEFAULT_MAPPINGS_REL`, `DEFAULT_PRICES_LOCK_REL`, and `_BUNDLED_DATA_PACKAGE = "_ets2_realism_data"`.
- `src/ets2_realism/cli/_common.py` — Already provides `_write_bytes_atomic()`, `_make_help_handler()`, `add_baseline_dir_arg()`, and `add_json_arg()`.
- `src/ets2_realism/normalize/totem_catalog.py` — Already exposes `classify_fuel_board()` and `classify_all_fuel_boards()` for deterministic unmapped fuel-board detection in `--check-registry`.
- `src/ets2_realism/validate/workshop.py` — Already derives `expected_slugs` dynamically from `bl_countries.countries` when `baseline_dir` is provided (`lines 431-435`) and publicly re-exports `EXPECTED_CORE_COUNTRY_SLUGS`.

### Established Patterns & Critical Seams Discovered During Scouting
- **Existing `1.62.3.3` `dlc_country_audit` Non-Zero Counts (`data/baselines/ets2_1.62_def/manifest.json`):** Nine existing `1.62` DLCs (`dlc_balt.scs: 4`, `dlc_daf_2021.scs: 4`, `dlc_daf_xd.scs: 4`, `dlc_fr.scs: 1`, `dlc_iberia.scs: 2`, `dlc_it.scs: 9`, `dlc_man_tgx_2020.scs: 4`, `dlc_north.scs: 3`, `dlc_volvo_fh_2024.scs: 4`) report non-zero counts because `_is_dlc_country_path()` matches `def/country/<slug>/traffic.*.sii`. Dedicated `probe_dlc_archives()` avoids false `BREAKING` alarms while leaving committed `manifest.json` untouched.
- **AST DAG Walls (`tests/test_cli_scaffold.py`):** `baseline/` sits at the foundation layer above `paths.py`, `vfs/`, and `sii/` — it must NEVER import `normalize/`, `registry/`, `package/`, `validate/`, `merge/`, `publish/`, `audit/`, or `cli/`. Passing a `verify_build_fn` callback from `cli/baseline_cmd.py` into `baseline/refresh.py` keeps the transactional pre-commit `--verify-build` gate 100% DAG-clean.
- **CLI `resolve_bundled_path` Monkeypatch Seam:** Handlers in `cli/baseline_cmd.py` resolving bundled data (`DEFAULT_BASELINE_REL`, `DEFAULT_LAWS_REL`, `DEFAULT_MAPPINGS_REL`, `DEFAULT_PRICES_LOCK_REL`) should call `cli_pkg.resolve_bundled_path(...)` (via `import ets2_realism.cli as cli_pkg`) to preserve the live monkeypatch contract verified by `test_cli_resolve_bundled_path_monkeypatch_seam_is_live`.
- **Conventions:** All domain models use strict frozen Pydantic v2 + `Literal[...]` (zero `Enum` classes), zero `print()`/`logging` inside domain modules, `RUF022`-sorted `__all__`, UTF-8 no-BOM LF JSON (`indent=2, sort_keys=True, ensure_ascii=False`), and strict `basedpyright` + `ruff`.

### Integration Points
- `src/ets2_realism/baseline/__init__.py` — Re-export new public models and functions from `baseline/diff.py`, `baseline/refresh.py`, and `probe_dlc_archives` / `assert_safe_baseline_out_dir` from `baseline/extractor.py`.
- `src/ets2_realism/cli/baseline_cmd.py` (`register_baseline_parser`) — Register `diff` and `refresh` subcommands alongside existing `extract`.
- `src/ets2_realism/validate/invariants.py` — Update `leftside_traffic`, `imperial_units`, `ETS2R-INV-ICELAND`, and version-neutral diagnostic messages.

</code_context>

<specifics>
## Specific Ideas

- On `baseline refresh --dry-run --verify-build`, run the temp Summer+Winter compile + Offline SCS Validator smoke check against the staged temp directory and discard it without touching `out_dir`, giving maintainers a zero-mutation full preflight test for ETS2 `1.63+`.
- Ensure `baseline diff` and `baseline refresh` never introduce volatile timestamps (`extracted_at`) or host-specific paths (`C:\`, `D:\`, `/home/`) into any baseline JSON file written to disk.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within Phase 11 scope.

</deferred>

---

*Phase: 11-ets2-game-patch-drift-detector-baseline-refresh-cli*
*Context gathered: 2026-12-13*
