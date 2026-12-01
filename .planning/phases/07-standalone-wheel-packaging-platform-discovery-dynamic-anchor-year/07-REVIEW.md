---
phase: 07-standalone-wheel-packaging-platform-discovery-dynamic-anchor-year
reviewed: 2026-12-01T21:53:00Z
depth: deep
files_reviewed: 31
files_reviewed_list:
  - pyproject.toml
  - src/ets2_realism/__init__.py
  - src/ets2_realism/audit/osm_speeds.py
  - src/ets2_realism/baseline/__init__.py
  - src/ets2_realism/baseline/extractor.py
  - src/ets2_realism/cli.py
  - src/ets2_realism/fetch/pipeline.py
  - src/ets2_realism/merge/aliases.py
  - src/ets2_realism/merge/compose.py
  - src/ets2_realism/merge/load_order.py
  - src/ets2_realism/merge/promods_builder.py
  - src/ets2_realism/merge/promods_discovery.py
  - src/ets2_realism/normalize/currencies.py
  - src/ets2_realism/package/builder.py
  - src/ets2_realism/paths.py
  - src/ets2_realism/publish/release.py
  - src/ets2_realism/registry/__init__.py
  - src/ets2_realism/registry/snapshot.py
  - src/ets2_realism/registry/timezone.py
  - tests/test_audit_osm_speeds.py
  - tests/test_baseline_extractor.py
  - tests/test_cli_scaffold.py
  - tests/test_compose_local.py
  - tests/test_fetch_pipeline.py
  - tests/test_merge_load_order.py
  - tests/test_paths_discovery.py
  - tests/test_promods_builder.py
  - tests/test_promods_discovery.py
  - tests/test_registry_snapshot.py
  - tests/test_registry_timezone.py
  - tests/test_wheel_packaging.py
findings:
  critical: 0
  high: 0
  medium: 3
  low: 3
  warning: 6
  info: 2
  total: 8
status: resolved
resolved_commit: 3329378
---

# Phase 07: Code Review Report

**Reviewed:** 2026-12-01T21:53:00Z
**Depth:** deep (ASVS Level 2 security enforcement, cross-platform Windows/Linux/macOS/Proton correctness, standalone wheel/sdist build & `-S` isolation audit, dynamic `anchor_year` call-chain propagation, and test-isolation review)
**Files Reviewed:** 31 (all 31 non-`.planning` source, config, and test files added or modified in `eeb40c7..HEAD` [`485a8ec`], plus supply-chain license/hash inspection of `uv.lock` and cross-file verification of unmodified `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/merge/__init__.py`, `src/ets2_realism/audit/__init__.py`, and `src/ets2_realism/normalize/__init__.py`)
**Status:** resolved (all 8 findings `MD-01`, `MD-02`, `MD-03`, `LO-01`, `LO-02`, `LO-03`, `IN-01`, `IN-02` fixed with regression tests in `3329378`)

## Summary

Deep adversarial code and security review of Phase 7 (`07-standalone-wheel-packaging-platform-discovery-dynamic-anchor-year`, branch `gsd/phase-07-standalone-wheel-packaging-platform-discovery-dynamic-anchor-year`, git range `eeb40c7..485a8ec`, Plans `07-01`..`07-04`) covering:
- **Plan `07-01` (`PKG-01`, `PKG-02`, `PKG-03` foundation):** Single-sourced version `1.1.0` (`pyproject.toml`, `uv.lock`, `src/ets2_realism/__init__.py`), Hatchling `force-include` mapping 240 clean-room payloads into sibling data-only namespace package `_ets2_realism_data` + unmapped `sdist` includes, stdlib-only leaf `src/ets2_realism/paths.py`, `tests/test_paths_discovery.py`, and targeted `tests/test_cli_scaffold.py` lockstep.
- **Plan `07-02` (`PKG-01`, `PKG-03` domain adoption):** Removal of `DEFAULT_ETS2_GAME_DIR`, `_DEFAULT_WINDOWS_DATA_MOD_DIR`, hardcoded `D:\` defaults, and `parents[3]` coupling across `normalize/currencies.py`, `baseline/{extractor,__init__}.py`, `merge/{promods_discovery,load_order,aliases}.py`, `fetch/pipeline.py`, and `audit/osm_speeds.py`, preserving exact re-export identity (`resolve_game_dir`, `resolve_mod_dir`, `resolve_workshop_dir`) and `allowlist_path=None` opt-out semantics.
- **Plan `07-03` (`PKG-04`, `PKG-01` CLI & dynamic `anchor_year`):** Removal of `DEFAULT_ANCHOR_YEAR = 2026`, addition of `MIN_ANCHOR_YEAR = 1970`, `MAX_ANCHOR_YEAR = 2100`, `default_anchor_year()`, and `--anchor-year` + strict `--snapshot` mutual exclusion across `registry/{timezone,__init__,snapshot}.py`, `package/builder.py`, `publish/release.py`, `merge/{promods_builder,compose}.py`, and `cli.py`.
- **Plan `07-04` (`PKG-02` standalone wheel smoke):** Offline Hatchling wheel build, 240-file clean-room ZIP inventory audit, editable-install parity check, and `-S` external-CWD isolated 6-command CLI smoke matrix in `tests/test_wheel_packaging.py`.

Note on reference docs: `~/.gemini/antigravity/gsd-core/references/necessity-review.md` was unreadable due to system protection boundaries. Per review rules, `necessity:` is omitted from frontmatter.

**Key positive verifications:**
- **Zero hardcoded workstation `D:\` paths or `parents[3]` remain in `src/` or `tests/`:** Only synthetic Windows `game.log.txt` parsing fixtures (`tests/test_merge_load_order.py:201-203`) remain; `DEFAULT_ETS2_GAME_DIR` and `DEFAULT_ANCHOR_YEAR` are completely removed.
- **Wheel & sdist hygiene (`D-01`, `D-06`):** Live verification of both `build_wheel` and `build_sdist -> unpack -> build_wheel` produced a `589,875`-byte (`< 1 MiB`) wheel with exactly `240` `_ets2_realism_data/` files, zero `.sii`/`.sui`/`.scs` entries, zero `ets2_realism/_bundled_data` shadowing paths, and zero `state/published.json` entries; the sdist contains `321` files with zero `_ets2_realism_data/` duplication.
- **Supply-chain / `uv.lock` GPL-free hygiene:** Only 4 dev-only packages were added to `uv.lock` (all with pinned SHA-256 hashes, zero new runtime dependencies): `hatchling 1.33.0` (`MIT`), `pathspec 1.1.1` (`MPL-2.0`), `tomlkit 0.15.2` (`MIT`), and `trove-classifiers 2026.9.21.13` (`Apache-2.0`).
- **Static & platform gates green:** `ruff check` (`All checks passed!`), `ruff format --check` (`129 files already formatted`), and `basedpyright --pythonplatform Linux` (`0 errors, 0 warnings, 0 notes`, verifying strict `sys.platform == "win32"` narrowing for `winreg` and `ctypes.WinDLL`); live Windows `SHGetKnownFolderPath` + `CoTaskMemFree` and `winreg` calls verified cleanly.
- **Subtle API boundaries preserved (`D-03`, Trap #4):** `validate/workshop.py` is unmodified (`baseline_dir=None` still skips baseline cross-checks in Python API while CLI handlers resolve bundled defaults); `registry snapshot --prices-lock=None` keeps 36-country Vanilla-only semantics; `compose-local --aliases` remains `user_aliases_path`; `audit/osm_speeds.py` preserves `allowlist_path=None` opt-out; all write targets (`fetch --lock-path`, `publish release --state/--out-dir/--changelogs-dir`, `baseline extract --out-dir`, `package * --out-dir`, `compose-local --out-dir`) stay strictly CWD-relative; `test_registry_snapshot.py` pins `anchor_year=2026` / `override_date=date(2026, 7, 15)` on every literal-2026 assertion (safe across 2027 rollover).

**Summary of defects found (`0` CRITICAL, `0` HIGH, `3` MEDIUM, `3` LOW, `2` INFO):**
No critical or high security/data-loss blockers were found. Three **MEDIUM** defects were directly reproduced: (1) `resolve_bundled_path()` accepts Windows drive-letter/colon paths such as `"C:/Windows/win.ini"` and lacks `is_relative_to()` containment checks; (2) `resolve_bundled_path()` re-materializes non-`Path` `Traversable` resources on every call instead of once per `D-02`, lacking caching and lock synchronization; and (3) `merge/promods_builder.py:_candidate_repo_roots()` fails to protect an `ets2-country-realism` checkout when a standalone wheel is invoked from any checkout subdirectory (e.g., `src/`, `data/`). Three **LOW** defects (`_handle_fetch` eagerly resolving `baseline_dir` on `--fx-only`, `_is_safe_local_vdf_path()` missing mixed-slash UNC prefixes on POSIX + Unicode `isdigit()` in VDF slot keys, and multi-edition UTC midnight rollover skew in `build_core_editions()` / `build_promods_editions()`) and two **INFO** hardening items are also documented below.

## Narrative Findings (AI reviewer)

## Medium Issues

### MD-01: `resolve_bundled_path()` accepts Windows drive-letter / colon paths and omits containment checks against `repo_root` / `data_root` [MEDIUM / WARNING]

**File:** `src/ets2_realism/paths.py:106-151` (`D-02`, ASVS Level 2 path containment)
**Issue:** `_split_bundled_rel()` validates `rel_posix` by rejecting `"\x00"`, `"\\"`, leading `"/"`, `"."`, and `".."`, but does not reject `":"` (Windows drive prefixes such as `"C:/..."` / `"C:foo"` or NTFS Alternate Data Streams such as `"data/mappings/currencies.json:stream"`). On Windows, splitting `"C:/Windows/win.ini"` on `"/"` produces `("C:", "Windows", "win.ini")`, and `repo_root.joinpath("C:", "Windows", "win.ini")` drops `repo_root` completely and resolves to `WindowsPath('C:Windows/win.ini')`. Neither the `repo_candidate` branch (`lines 125-127`) nor the `isinstance(target, Path)` branch (`lines 138-144`) verifies `is_relative_to()` containment against the root directory.

**Directly reproduced:**
```text
resolve_bundled_path("C:/Windows/win.ini")
-> WindowsPath('C:Windows/win.ini')  # exists=True, escapes D:\CODE\Ets2 Mod V2!
```
While internal callers currently supply `DEFAULT_*_REL` constants, `resolve_bundled_path()` is a public exported API (`__all__`) that explicitly implements path-traversal rejection in `_split_bundled_rel()`; bypassing that guard on Windows breaks its containment contract.

**Fix:** Reject `":"` in `_split_bundled_rel()` (blocking both Windows drive letters and NTFS Alternate Data Streams) and enforce `.resolve().is_relative_to(...)` containment in both `Path` branches of `resolve_bundled_path()`:
```python
def _split_bundled_rel(rel_posix: str) -> tuple[str, ...]:
    """Validate and split a clean relative POSIX resource path."""
    if "\x00" in rel_posix or "\\" in rel_posix or ":" in rel_posix or rel_posix.startswith("/"):
        raise ValueError(f"Invalid bundled resource relative path: {rel_posix!r}")
    parts = tuple(segment for segment in rel_posix.split("/") if segment)
    if not parts or any(part in {".", ".."} for part in parts):
        raise ValueError(f"Invalid bundled resource relative path: {rel_posix!r}")
    return parts
```
And verify containment before returning `repo_candidate` and `Path`-backed `target`:
```python
    repo_root = find_repo_root()
    if repo_root is not None:
        resolved_repo_root = repo_root.resolve()
        repo_candidate = resolved_repo_root.joinpath(*parts)
        if repo_candidate.exists():
            resolved_candidate = repo_candidate.resolve()
            if not resolved_candidate.is_relative_to(resolved_repo_root):
                raise ValueError(
                    f"Bundled resource path {rel_posix!r} escapes checkout root {resolved_repo_root}"
                )
            return repo_candidate
```
Add `"C:/Windows/win.ini"`, `"C:secret.json"`, and `"data/mappings/currencies.json:stream"` to `test_resolve_bundled_path_rejects_invalid_relative_paths` in `tests/test_paths_discovery.py`.

---

### MD-02: `resolve_bundled_path()` re-materializes non-`Path` `Traversable` resources on every call without caching or thread synchronization (violates `D-02`) [MEDIUM / WARNING]

**File:** `src/ets2_realism/paths.py:42-43, 146-150` (`D-02`)
**Issue:** Locked decision `D-02` specifies: *"materialize non-`Path` `Traversable` **once** via a process-scoped `contextlib.ExitStack` registered with `atexit.register`."* Currently, `paths.py:150` unconditionally invokes:
```python
    return _RESOURCE_EXIT_STACK.enter_context(importlib.resources.as_file(target))
```
Every call to `resolve_bundled_path()` against a zipped or non-`Path` `Traversable` (e.g., `zipimport`, Shiv, PEX) creates a brand-new temporary file or recursively extracts an entire directory (e.g., all 226 JSON files in `data/laws`) into a fresh temp directory and pushes another cleanup callback onto `_RESOURCE_EXIT_STACK`. There is also no lock protecting `_RESOURCE_EXIT_STACK` across concurrent callers.

**Directly reproduced:**
```text
3 identical calls to resolve_bundled_path(DEFAULT_CURRENCIES_REL) on a non-Path Traversable:
-> importlib.resources.as_file() entered 3 times (expected 1)
```
In long-lived processes or repeated library invocations from zipped wheels, this accumulates unbounded temporary extractions on disk until interpreter exit.

**Fix:** Cache materialized non-`Path` resources under a module-level `threading.Lock`, keyed by `(id(_RESOURCE_EXIT_STACK), parts)` and verifying `cached.exists()` so tests that replace/close `_RESOURCE_EXIT_STACK` remain cleanly isolated while normal runs materialize strictly once:
```python
import threading
...
_RESOURCE_LOCK: Final[threading.Lock] = threading.Lock()
_MATERIALIZED_RESOURCES: Final[dict[tuple[int, tuple[str, ...]], Path]] = {}
```
```python
    cache_key = (id(_RESOURCE_EXIT_STACK), parts)
    with _RESOURCE_LOCK:
        cached = _MATERIALIZED_RESOURCES.get(cache_key)
        if cached is not None and cached.exists():
            return cached
        materialized = _RESOURCE_EXIT_STACK.enter_context(importlib.resources.as_file(target))
        _MATERIALIZED_RESOURCES[cache_key] = materialized
        return materialized
```
Extend `test_resolve_bundled_path_materializes_non_path_traversable_via_exit_stack` in `tests/test_paths_discovery.py` to call `resolve_bundled_path(DEFAULT_CURRENCIES_REL)` twice and assert `entered == [backing_file]` (materialized exactly once).

---

### MD-03: `_candidate_repo_roots()` fails to protect `ets2-country-realism` checkouts when a standalone wheel is invoked from any checkout subdirectory [MEDIUM / WARNING]

**File:** `src/ets2_realism/merge/promods_builder.py:95-107` (`D-03`, `T-04-05`, Trap #3)
**Issue:** `_candidate_repo_roots()` was updated to avoid treating `.venv/Lib/` as a repository root under wheel installs:
```python
    package_repo = find_repo_root(Path(__file__).resolve().parent)
    if package_repo is not None:
        roots.append(package_repo)
    cwd = Path.cwd().resolve()
    if cwd != package_repo and _is_repo_root(cwd):
        roots.append(cwd)
    return roots
```
Because `package_repo` is `None` in a standalone non-editable wheel install, and `_is_repo_root(cwd)` only inspects `cwd` itself (never walking `cwd.parents`), running a wheel-installed `ets2-realism package promods` or `ets2-realism compose-local` from **any subdirectory** of an `ets2-country-realism` checkout (for example, `cd repo/src && ets2-realism package promods --out-dir .` or `--out-dir ../data`) computes `_candidate_repo_roots(None) == []`. As a result, `assert_out_dir_not_tracked()` silently permits writing proprietary ProMods/Combo `.scs`/`.sui` output directly inside tracked directories (`src/`, `data/`, `tests/`), bypassing `T-04-05`.

**Directly reproduced:**
```text
Simulated wheel install (package_repo=None) with CWD = REPO_ROOT / "src":
_candidate_repo_roots(None) -> []
assert_out_dir_not_tracked(Path(".")) -> ALLOWED (did not raise ValueError!)
```

**Fix:** Also probe `cwd_repo = find_repo_root(cwd)` (which safely walks `(cwd, *cwd.parents)` matching only verified `ets2-country-realism` checkouts — zero false-positive risk for `$HOME/.git` dotfiles repos) while keeping `_is_repo_root(cwd)` for arbitrary `.git` CWDs:
```python
def _candidate_repo_roots(explicit_root: Path | None) -> list[Path]:
    roots: list[Path] = []
    if explicit_root is not None:
        roots.append(explicit_root.resolve())
        return roots

    package_repo = find_repo_root(Path(__file__).resolve().parent)
    if package_repo is not None:
        roots.append(package_repo)
    cwd = Path.cwd().resolve()
    cwd_repo = find_repo_root(cwd)
    if cwd_repo is not None and cwd_repo not in roots:
        roots.append(cwd_repo)
    if cwd not in roots and _is_repo_root(cwd):
        roots.append(cwd)
    return roots
```
Add a regression test in `tests/test_promods_builder.py` verifying that with `package_repo=None` and `CWD = REPO_ROOT / "src"`, `assert_out_dir_not_tracked(Path("."))` raises `ValueError`.

---

## Low Issues

### LO-01: `_handle_fetch` eagerly resolves `DEFAULT_BASELINE_REL` before `--fx-only` early return in `run_price_fetch()` [LOW / WARNING]

**File:** `src/ets2_realism/cli.py:694-706`, `src/ets2_realism/fetch/pipeline.py:256-294` (`D-03`, `07-PATTERNS.md:520,718`)
**Issue:** `run_price_fetch()` accepts `baseline_dir: Path | None = None` and intentionally defers `resolve_bundled_path(DEFAULT_BASELINE_REL, explicit=baseline_dir)` until after `if fx_only: return run_fx_only_fetch(...)`. However, `_handle_fetch` in `cli.py:695` eagerly calls `resolve_bundled_path(DEFAULT_BASELINE_REL, explicit=baseline_dir)` unconditionally before calling `run_price_fetch()`, causing `ets2-realism fetch --fx-only` to fail if bundled baseline files are unavailable and duplicating path resolution logic. (Similarly, `_handle_audit_osm_speeds` at `cli.py:881-882` redundantly resolves `laws_dir` and `mappings_path` even though `run_osm_speed_audit()` already resolves `None` defaults.)

**Directly reproduced:**
```text
cli.main(["fetch", "--fx-only", "--dry-run"]) with simulated missing bundled baseline:
-> exit code 1, error: price fetch failed: ... data/baselines/ets2_1.62_def
```

**Fix:** Remove line `695` in `src/ets2_realism/cli.py` and pass `baseline_dir=baseline_dir` directly to `run_price_fetch(...)`. Optionally pass `laws_dir=laws_dir, mappings_path=mappings_path` directly in `_handle_audit_osm_speeds` while keeping `resolved_allowlist = resolve_bundled_path(DEFAULT_ALLOWLIST_REL, explicit=allowlist_path)` (which is required so CLI `--allowlist=None` resolves the bundled allowlist while Python API `allowlist_path=None` remains opt-out).

---

### LO-02: `_is_safe_local_vdf_path()` misses mixed-slash UNC prefixes (`\/`, `/\`) on POSIX and `_parse_library_folders_vdf()` uses Unicode `str.isdigit()` [LOW / WARNING]

**File:** `src/ets2_realism/paths.py:185-195, 236-248` (`D-07`, `T-04-08`)
**Issue:**
1. `_is_safe_local_vdf_path()` checks `stripped.startswith(("\\\\", "//"))` and `Path(stripped).drive.startswith("\\\\")`. On Windows, `WindowsPath.drive` catches mixed-slash UNC paths (`\/evil\share`, `/\evil\share`, `\/?\UNC\evil\share`), but on Linux/macOS `PosixPath.drive` is always `""`, so all three return `True`.
2. `_parse_library_folders_vdf()` checks `key.isdigit()` and `stack[1].isdigit()`, which in Python matches non-ASCII Unicode digits (`"²".isdigit() == True`, `"٢".isdigit() == True`).

**Directly reproduced (simulated `PosixPath`):**
```text
_is_safe_local_vdf_path(r"\/evil\share")      -> True (on POSIX)
_is_safe_local_vdf_path(r"/\evil\share")      -> True (on POSIX)
_is_safe_local_vdf_path(r"\/?\UNC\evil\share") -> True (on POSIX)
```

**Fix:** Normalize slashes before prefix checking in `_is_safe_local_vdf_path()` so UNC rejection is identical across all OSes, and use ASCII-only digit checks (`s.isascii() and s.isdigit()`) in `_parse_library_folders_vdf()`:
```python
def _is_safe_local_vdf_path(raw_path: str) -> bool:
    """Reject empty, NUL-byte, and UNC paths to prevent SMB/NTLMv2 credential leaks."""
    if "\x00" in raw_path:
        return False
    stripped = raw_path.strip()
    if not stripped:
        return False
    if stripped.replace("\\", "/").startswith("//"):
        return False
    return not Path(stripped).drive.startswith("\\\\")
```

---

### LO-03: Multi-edition `build_core_editions()` and `build_promods_editions()` can split `anchor_year` across a UTC New Year midnight boundary [LOW / WARNING]

**File:** `src/ets2_realism/package/builder.py:299-337`, `src/ets2_realism/merge/promods_builder.py:456-524` (`D-09`, `PKG-04`)
**Issue:** Single-edition `build_core_edition()` resolves `ref_date` once and passes `override_date=ref_date` to `build_realism_snapshot()` so `resolved_version` and `snapshot.anchor_date` can never skew. However, multi-edition `build_core_editions()` (`builder.py:317-336`) and `build_promods_editions()` (`promods_builder.py:496-523`) forward `anchor_year=None` separately into each loop iteration. When `--edition all` executes across `YYYY-12-31T23:59:59Z -> (YYYY+1)-01-01T00:00:01Z`, `"summer"` resolves `anchor_year=YYYY` while `"winter"` resolves `anchor_year=YYYY + 1`, emitting mismatched seasonal years from one invocation.

**Fix:** Resolve the active anchor year once before iterating in both functions:
- In `build_core_editions()`:
  ```python
  effective_anchor_year = (
      anchor_year
      if anchor_year is not None or override_date is not None
      else default_anchor_year()
  )
  ```
- In `build_promods_editions()`:
  ```python
  effective_anchor_year = (
      anchor_year
      if anchor_year is not None or snapshot_path is not None
      else default_anchor_year()
  )
  ```
Pass `anchor_year=effective_anchor_year` into each per-edition call.

---

## Info

### IN-01: `tests/test_wheel_packaging.py` subprocess `clean_env` does not strip `ETS2_*_DIR` environment variables

**File:** `tests/test_wheel_packaging.py:412-416`
**Issue:** `clean_env` pops `PYTHONPATH` but inherits `ETS2_GAME_DIR`, `ETS2_MOD_DIR`, and `ETS2_WORKSHOP_DIR` from the host environment. Although the 6 smoke commands pass `--mod-dir` explicitly on `compose-local` and `--promods-eu` on `package promods`, `compose-local` still calls `resolve_workshop_dir()` which reads `ETS2_WORKSHOP_DIR`.
**Fix:** Pop `ETS2_GAME_DIR`, `ETS2_MOD_DIR`, and `ETS2_WORKSHOP_DIR` (alongside `PYTHONPATH`) from `clean_env` for airtight host-environment isolation.

---

### IN-02: `resolve_season_anchor_date()` raises `TypeError` instead of `ValueError` for non-`int` numeric `anchor_year`

**File:** `src/ets2_realism/registry/timezone.py:141-146`
**Issue:** Line `142` guards `isinstance(resolved_year, bool) or not (MIN_ANCHOR_YEAR <= resolved_year <= MAX_ANCHOR_YEAR)`. Passing a non-`int` float like `2026.5` from untyped Python callers passes the range check and fails later in `date(resolved_year, month, day)` with `TypeError` rather than the descriptive `ValueError`.
**Fix:** Change the guard to `if isinstance(resolved_year, bool) or not isinstance(resolved_year, int) or not (MIN_ANCHOR_YEAR <= resolved_year <= MAX_ANCHOR_YEAR):`.

---

_Reviewed: 2026-12-01T21:53:00Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_

## Resolution Log

**Resolved in commit `3329378` (`2026-12-01`):**

| ID | Severity | Status | Fix Summary | Regression Test |
|----|----------|--------|-------------|-----------------|
| MD-01 | Medium | RESOLVED | `_split_bundled_rel()` in `src/ets2_realism/paths.py` now rejects `":"` (closing Windows drive-letter and NTFS ADS escapes), and `resolve_bundled_path()` enforces `.resolve().is_relative_to(...)` containment against both `repo_root` and `Path`-backed `data_root`. | `tests/test_paths_discovery.py::test_resolve_bundled_path_rejects_invalid_relative_paths`, `tests/test_paths_discovery.py::test_review_md01_resolve_bundled_path_enforces_root_containment` |
| MD-02 | Medium | RESOLVED | `resolve_bundled_path()` in `src/ets2_realism/paths.py` now caches materialized non-`Path` `Traversable` paths in `_MATERIALIZED_RESOURCES` under `_RESOURCE_LOCK` (`threading.Lock`, stdlib-only), keyed by `(id(_RESOURCE_EXIT_STACK), parts)`, verifying `cached.exists()` and evicting cleanly via `stack.callback(...)` on stack close. | `tests/test_paths_discovery.py::test_resolve_bundled_path_materializes_non_path_traversable_via_exit_stack` |
| MD-03 | Medium | RESOLVED | `_candidate_repo_roots()` in `src/ets2_realism/merge/promods_builder.py` now also probes `find_repo_root(cwd)` (deduplicated alongside `package_repo` and `_is_repo_root(cwd)`), protecting `ets2-country-realism` checkouts even when a standalone wheel is invoked from a checkout subdirectory. | `tests/test_promods_builder.py::test_review_md03_wheel_from_checkout_subdirectory_protects_repo` |
| LO-01 | Low | RESOLVED | `_handle_fetch()` in `src/ets2_realism/cli.py` now forwards `baseline_dir=baseline_dir` directly to `run_price_fetch()` so `--fx-only` no longer eagerly resolves `DEFAULT_BASELINE_REL`; `_handle_audit_osm_speeds()` likewise forwards `laws_dir` and `mappings_path` directly while keeping `resolved_allowlist` for CLI defaults. | `tests/test_fetch_pipeline.py::test_review_lo01_cli_fetch_fx_only_does_not_eagerly_resolve_baseline` |
| LO-02 | Low | RESOLVED | `_is_safe_local_vdf_path()` in `src/ets2_realism/paths.py` rejects any path whose first two characters are both in `("/", "\\")` (covering `\\`, `//`, `\/`, `/\`) on all platforms including POSIX, and `_parse_library_folders_vdf()` uses `_is_ascii_digits()` (`isascii() and isdigit()`) for all slot keys. | `tests/test_paths_discovery.py::test_review_lo02_vdf_mixed_slash_unc_posix_and_unicode_digit_slot_rejection` |
| LO-03 | Low | RESOLVED | `build_core_editions()` (`src/ets2_realism/package/builder.py`) and `build_promods_editions()` (`src/ets2_realism/merge/promods_builder.py`, after D-10 fail-fast checks) now resolve `default_anchor_year()` once before looping over seasonal editions while preserving `override_date` and `--snapshot` semantics. | `tests/test_package_builder.py::test_review_lo03_build_core_editions_pins_anchor_year_once_across_editions`, `tests/test_promods_builder.py::test_review_lo03_build_promods_editions_pins_anchor_year_once_across_editions` |
| IN-01 | Info | RESOLVED | `test_isolated_wheel_external_cwd_cli_smoke_matrix` in `tests/test_wheel_packaging.py` now strips `ETS2_GAME_DIR`, `ETS2_MOD_DIR`, and `ETS2_WORKSHOP_DIR` alongside `PYTHONPATH` from `clean_env`. | `tests/test_wheel_packaging.py::test_isolated_wheel_external_cwd_cli_smoke_matrix` |
| IN-02 | Info | RESOLVED | `resolve_season_anchor_date()` in `src/ets2_realism/registry/timezone.py` validates via `_validate_anchor_year()` (`isinstance(value, bool) or not isinstance(value, int) or not (MIN_ANCHOR_YEAR <= value <= MAX_ANCHOR_YEAR)`), raising `ValueError` instead of `TypeError` for non-`int` inputs. | `tests/test_registry_timezone.py::test_resolve_season_anchor_date_defaults_custom_year_and_override` |

- **Verification after `3329378` (main checkout, `workflow.use_worktrees=false`):**
  - `uv run --offline ruff check` -> `All checks passed!`
  - `uv run --offline ruff format --check` -> `129 files already formatted`
  - `uv run --offline basedpyright` -> `0 errors, 0 warnings, 0 notes`
  - `uv run --offline basedpyright --pythonplatform Linux` -> `0 errors, 0 warnings, 0 notes`
  - `uv run --offline python -u -m pytest -q --tb=short tests/test_paths_discovery.py tests/test_cli_scaffold.py tests/test_wheel_packaging.py tests/test_registry_timezone.py tests/test_registry_snapshot.py tests/test_promods_builder.py tests/test_compose_local.py tests/test_package_builder.py tests/test_fetch_pipeline.py` -> `125 passed, 2 skipped in 186.86s` (the 2 skips are optional `@pytest.mark.local_promods` / local ETS2 archive tests).
