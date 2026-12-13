---
phase: 11
reviewed: 2026-12-13T16:30:00Z
depth: deep
files_reviewed: 12
files_reviewed_list:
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
findings:
  critical: 0
  warning: 5
  info: 3
  total: 8
  necessity: 0
status: issues_found
---

# Phase 11: Code Review Report

**Reviewed:** 2026-12-13T16:30:00Z
**Depth:** deep
**Files Reviewed:** 12
**Status:** issues_found

## Summary

Performed a deep adversarial cross-file review of Phase 11 (`PATCH-01` through `PATCH-04`) covering clean-room baseline extraction and stripped-root HashFS v2 DLC probing (`baseline/extractor.py`), 6-domain semantic drift detection (`baseline/diff.py`), sibling-staged atomic baseline refreshing (`baseline/refresh.py`), CLI orchestration and 5-point downstream readiness auditing (`cli/baseline_cmd.py`), baseline-driven validation invariants (`validate/invariants.py`, `validate/__init__.py`), CLI documentation (`docs/CLI_REFERENCE.md`), and the 4 test suites.

The overall architecture is clean: the bottom-of-DAG isolation wall in `baseline/` is preserved (zero upward imports, transactional `--verify-build` cleanly injected via callback from `cli/baseline_cmd.py`), `validate/invariants.py` properly generalizes `leftside_traffic`/`imperial_units` parity and the Iceland 5-axle 60t non-downgrade floor with version-neutral diagnostics, and test coverage is thorough with deterministic offline HashFS v2 fixtures.

No **Critical** vulnerabilities or data-loss defects were found. However, cross-file tracing uncovered **5 Warnings** (integrity verification bypass when `manifest.file_sha256s` omits keys, non-deterministic set iteration and host-path leakage in `_sanitize_host_paths()`, `slow_road` drift severity mismatch against Core build invariants, dropped 3-part `def/country/<slug>.sii` DLC fragments in `probe_dlc_archives()`, and a wheel/multi-checkout gap in the `raw_cache_dir` repo-containment guard) plus **3 Info** items. Necessity assessment (`necessity-review.md`) found 0 provably unnecessary guards (`necessity: 0`).

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: `load_baseline_bundle()` silently skips SHA-256 verification when `manifest.file_sha256s` omits a payload key

**File:** `src/ets2_realism/baseline/diff.py:250-258`
**Issue:** `load_baseline_bundle()` checks `if recorded is not None:` before computing and comparing the SHA-256 digest for each of the four required payload files (`countries.json`, `speed_limits.json`, `fuel_boards.json`, `locales.json`). If a corrupted or tampered `manifest.json` omits a filename from `file_sha256s` (or sets `"file_sha256s": {}`), `load_baseline_bundle()` silently accepts the unverified payload without raising an error. By contrast, `_bundle_all_file_bytes()` / `write_baseline_bundle()` (`src/ets2_realism/baseline/extractor.py:320-345, 653-664`) always writes all 4 hashes into `manifest.json`, and `verify_baseline_bundle()` (`src/ets2_realism/baseline/extractor.py:712-717`) treats missing entries (`recorded is None`) as a hard verification failure.
**Fix:** Require every filename in `_PAYLOAD_FILENAMES` to have a matching SHA-256 digest in `manifest.file_sha256s`:
```python
    for filename in _PAYLOAD_FILENAMES:
        recorded = manifest.file_sha256s.get(filename)
        actual = hashlib.sha256(raw_by_name[filename]).hexdigest()
        if recorded != actual:
            raise ValueError(
                f"Baseline payload SHA-256 mismatch for {filename}: "
                f"manifest={recorded}, actual={actual}"
            )
```

### WR-02: `_sanitize_host_paths()` iterates an unordered `set` and omits `resolved_mappings.parent`, risking non-deterministic host-path leaks

**File:** `src/ets2_realism/cli/baseline_cmd.py:119-125` (and call sites at `src/ets2_realism/cli/baseline_cmd.py:255-273`)
**Issue:** `_sanitize_host_paths()` iterates over `{str(path_obj), str(path_obj.resolve()), path_obj.as_posix()}` — a Python `set` whose iteration order varies with `PYTHONHASHSEED`. When `path_obj` is relative (or a suffix of `path_obj.resolve()`, e.g., `Path("data/laws")` vs `D:\CODE\Ets2 Mod V2\data\laws`), visiting the shorter string before `str(path_obj.resolve())` replaces the suffix first (`D:\CODE\Ets2 Mod V2\data/laws`), breaking the match for the resolved path and leaking the host path prefix non-deterministically into `ReadinessIssue.detail` and `--markdown` reports. In addition:
1. `path_obj.resolve().as_posix()` is not included in the replacement variants.
2. `path_replacements` (`lines 255-273`) omits `(resolved_mappings.parent, "data/mappings")`, even though `validate_law_registry()` (`src/ets2_realism/registry/loader.py:233`) emits `str(mappings_file.parent)` in `Prohibited raw SCS file under {mappings_file.parent}: ...`, which leaks the host directory path unsanitized.
**Fix:** Collect all `(variant, placeholder)` pairs including `path_obj.resolve().as_posix()` and `(resolved_mappings.parent, "data/mappings")`, and apply replacements in deterministic longest-first order:
```python
def _sanitize_host_paths(text: str, replacements: Sequence[tuple[Path, str]]) -> str:
    pairs: set[tuple[str, str]] = set()
    for path_obj, placeholder in replacements:
        resolved = path_obj.resolve()
        for variant in (str(path_obj), path_obj.as_posix(), str(resolved), resolved.as_posix()):
            if variant:
                pairs.add((variant, placeholder))
    sanitized = text
    for variant, placeholder in sorted(pairs, key=lambda item: (-len(item[0]), item[0])):
        sanitized = sanitized.replace(variant, placeholder)
    return sanitized
```
And add `(resolved_mappings.parent, "data/mappings")` to `path_replacements` at lines `255-273`.

### WR-03: `diff_baseline_bundles()` classifies `slow_road` numeric speed-limit drift as `INFO`, causing `--fail-on-drift` to miss drift that breaks Core build validation

**File:** `src/ets2_realism/baseline/diff.py:542-576` (cross-referenced with `src/ets2_realism/package/synthesize.py:202-215` and `src/ets2_realism/validate/invariants.py:313-320`)
**Issue:** Cross-file tracing shows a severity contract mismatch on `slow_road` lanes:
- `synthesize_speed_limits_sii()` (`src/ets2_realism/package/synthesize.py:202-215`) emits all road-class lanes (`car`, `truck`, `bus`), including `slow_road`, from `data/laws/countries/<iso2>.json` rather than from the baseline.
- `validate_core_realism_invariants()` (`src/ets2_realism/validate/invariants.py:313-320`) enforces exact equality `cand_lane == base_lane` on `slow_road` and fails with `ETS2R-INV-SPEED-BLOCKS` if `limit`, `urban_limit`, or `max_limit` differs from the baseline.
- `validate_law_registry()` (`src/ets2_realism/registry/loader.py:205-217`) does not check `slow_road` numeric values either.
- Yet `_diff_lane_pair()` (`src/ets2_realism/baseline/diff.py:542-576`) classifies `slow_road` changes to `limit`, `urban_limit`, and non-null `max_limit` as `INFO`.

If an ETS2 patch modifies a `slow_road` numeric speed limit (for example, in Bulgaria), `ets2-realism baseline diff --check-registry --fail-on-drift` exits `0` (reporting no actionable drift), while `baseline refresh --verify-build` and `validate workshop` fail with `ETS2R-INV-SPEED-BLOCKS` until the country law JSON is updated.
**Fix:** Classify numeric `slow_road` value changes on road vehicle classes as `ACTION_REQUIRED` in `_diff_lane_pair()`:
```python
    is_slow_road = is_road and lane_name == "slow_road"

    if old_lane.max_limit != new_lane.max_limit:
        nullability_changed = (old_lane.max_limit is None) != (new_lane.max_limit is None)
        if is_road and nullability_changed:
            severity: DriftSeverity = "BREAKING"
            code = "speed_limit_max_limit_nullability_changed"
        elif is_slow_road:
            severity = "ACTION_REQUIRED"
            code = "speed_limit_slow_road_changed"
        else:
            severity = "INFO"
            code = "speed_limit_value_changed" if is_road else "speed_limit_rail_changed"
        ...

    for field in ("limit", "urban_limit"):
        ov: int | None = getattr(old_lane, field)
        nv: int | None = getattr(new_lane, field)
        if ov != nv:
            findings.append(
                DriftFinding(
                    severity="ACTION_REQUIRED" if is_slow_road else "INFO",
                    domain="speed_limits",
                    code=(
                        "speed_limit_slow_road_changed"
                        if is_slow_road
                        else ("speed_limit_value_changed" if is_road else "speed_limit_rail_changed")
                    ),
                    target=f"speed_limits:{slug}.{vehicle_class}.{lane_name}.{field}",
                    summary=f"Speed limit {slug!r} {vehicle_class}.{lane_name} {field} changed",
                    old_value=_fmt_value(ov),
                    new_value=_fmt_value(nv),
                )
            )
```

### WR-04: `probe_dlc_archives()` drops 3-part `def/country/<slug>.sii` country fragments, misclassifying them as benign `INFO` in live diff mode

**File:** `src/ets2_realism/baseline/extractor.py:271-281` (cross-referenced with `src/ets2_realism/baseline/diff.py:1019-1057` and `src/ets2_realism/validate/_contents.py:127`)
**Issue:** `probe_dlc_archives()` counts `def/country/<slug>.sii` in `legacy_country_audit_count` (via `_is_dlc_country_path()`), but its `country_paths` classifier at lines `275-281` only checks `parts[2].endswith(".sui")`. A DLC shipping a 3-part country fragment `def/country/<slug>.sii` (an ETS2 pattern explicitly recognized by `_COUNTRY_SII_FRAGMENT_RE` in `src/ets2_realism/validate/_contents.py:127`) falls through every branch, leaving `has_pipeline_payload == False`. As a result, `_diff_dlc_archives()` (`src/ets2_realism/baseline/diff.py:1043-1057`) downgrades it in live probe mode to `INFO` (`"Benign DLC archive ... added (traffic_paths=0)"`), whereas offline `manifest_fallback` mode flags it as `ACTION_REQUIRED`.
**Fix:** Accept both `.sui` and `.sii` for 3-part paths directly under `def/country/` (leaving 4-part `def/country/<slug>/traffic*.sii` unaffected):
```python
                elif (
                    stripped == "def/country.sii"
                    or stripped.startswith("def/country.")
                    or (
                        len(parts) == 3
                        and parts[0] == "def"
                        and parts[1] == "country"
                        and parts[2].endswith((".sui", ".sii"))
                    )
                ):
                    country_paths.add(stripped)
```

### WR-05: `extract_baseline()` `raw_cache_dir` containment guard can be bypassed from a standalone wheel install or across checkouts

**File:** `src/ets2_realism/baseline/extractor.py:365-374`
**Issue:** `extract_baseline()` checks whether `cache_root` is inside `find_repo_root()` (probing only `Path.cwd()` and `Path(__file__).parent`). When `ets2-realism` is run from a standalone wheel install (where `Path(__file__)` is under `site-packages`) with CWD outside the repository, `find_repo_root()` returns `None`; passing `--raw-cache-dir /path/to/ets2-country-realism/build/raw` then bypasses the clean-room guard and writes raw copyrighted `.sii`/`.sui` files into the repository checkout. The same bypass occurs when invoking from checkout A while targeting checkout B.
**Fix:** Also probe `find_repo_root(cache_root)` so any `ets2-country-realism` checkout containing `cache_root` is rejected regardless of CWD or installation mode:
```python
    if cache_root is not None:
        resolved_cache = cache_root.resolve()
        for candidate_root in (find_repo_root(), find_repo_root(resolved_cache)):
            if candidate_root is not None and resolved_cache.is_relative_to(
                candidate_root.resolve()
            ):
                raise ValueError(
                    f"raw_cache_dir must not be inside repository checkout: {cache_root}"
                )
```
Note: update the zero-arg `lambda: None` monkeypatches of `baseline_extractor.find_repo_root` in `tests/test_baseline_extractor.py:548` and `tests/test_baseline_extractor.py:1293` to accept `_start: pathlib.Path | None = None` (matching `tests/test_baseline_diff_refresh.py:1610`).

## Info

### IN-01: `assert_safe_baseline_out_dir()` `isinstance(data_root, Path)` check does not fire for namespace package `_ets2_realism_data`

**File:** `src/ets2_realism/baseline/extractor.py:639-648`
**Issue:** Because `_ets2_realism_data` is wheel-packaged via `force-include` without `__init__.py` (`pyproject.toml:41-48`), Python 3.12 imports it as a namespace package and `importlib.resources.files("_ets2_realism_data")` returns a `MultiplexedPath` rather than a `pathlib.Path`. Consequently, `isinstance(data_root, Path)` is always `False` in real wheel installs (the path-segment check `_FORBIDDEN_OUT_DIR_SEGMENTS` still protects `"_ets2_realism_data"`, so there is no active bypass).
**Fix:** Check `isinstance(data_root, Path)` and also inspect `getattr(data_root, "_paths", ())` (each resolved `Path`) so the `importlib.resources` guard works for both regular and namespace packages.

### IN-02: `docs/CLI_REFERENCE.md` still describes `baseline extract --raw-cache-dir` as a gitignored directory

**File:** `docs/CLI_REFERENCE.md:168`
**Issue:** Line 168 documents `--raw-cache-dir` as `"Optional gitignored directory to dump raw .sii/.sui files for local testing."`, contradicting Phase 11 D-10 (`src/ets2_realism/baseline/extractor.py:366-374` and `src/ets2_realism/cli/baseline_cmd.py:767`), which now rejects any `--raw-cache-dir` inside the repository checkout including gitignored subdirectories such as `build/raw_cache`.
**Fix:** Update `docs/CLI_REFERENCE.md:168` to state that `--raw-cache-dir` must point to an external directory outside the repository checkout (and must not equal or overlap `--out-dir`).

### IN-03: `baseline refresh` extracts all ETS2 archives before rejecting a regular-file `--out-dir` target

**File:** `src/ets2_realism/cli/baseline_cmd.py:691-701` (and `src/ets2_realism/baseline/refresh.py:71-83, 97-98`)
**Issue:** `_handle_baseline_refresh()` runs `extract_baseline(game_dir)` and `probe_dlc_archives(game_dir)` after `resolve_refresh_out_dir(out_dir)` but before `refresh_baseline_bundle()` checks `if target.exists() and not target.is_dir():`. Passing an existing regular file to `--out-dir` therefore parses all archives before failing.
**Fix:** Move the `if resolved.exists() and not resolved.is_dir(): raise ValueError(...)` check into `resolve_refresh_out_dir()` so invalid non-directory targets fail fast before archive extraction.

---

_Reviewed: 2026-12-13T16:30:00Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_
