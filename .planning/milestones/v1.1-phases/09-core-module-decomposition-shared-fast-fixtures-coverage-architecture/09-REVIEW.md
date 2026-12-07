---
phase: 09-core-module-decomposition-shared-fast-fixtures-coverage-architecture
reviewed: 2026-12-06T17:15:00Z
depth: deep
files_reviewed: 31
files_reviewed_list:
  - .gitignore
  - pyproject.toml
  - src/ets2_realism/cli/__init__.py
  - src/ets2_realism/cli/__main__.py
  - src/ets2_realism/cli/_common.py
  - src/ets2_realism/cli/audit_cmd.py
  - src/ets2_realism/cli/baseline_cmd.py
  - src/ets2_realism/cli/compose_cmd.py
  - src/ets2_realism/cli/fetch_cmd.py
  - src/ets2_realism/cli/package_cmd.py
  - src/ets2_realism/cli/publish_cmd.py
  - src/ets2_realism/cli/registry_cmd.py
  - src/ets2_realism/cli/validate_cmd.py
  - src/ets2_realism/cli/vfs_cmd.py
  - src/ets2_realism/merge/compose.py
  - src/ets2_realism/validate/_contents.py
  - src/ets2_realism/validate/_manifest.py
  - src/ets2_realism/validate/workshop.py
  - tests/__init__.py
  - tests/_fixtures.py
  - tests/conftest.py
  - tests/test_cli_scaffold.py
  - tests/test_compose_local.py
  - tests/test_license_taint_gate.py
  - tests/test_package_builder.py
  - tests/test_promods_builder.py
  - tests/test_publish_ledger.py
  - tests/test_publish_release.py
  - tests/test_session_fixtures.py
  - tests/test_validate_invariants.py
  - tests/test_validate_workshop.py
findings:
  critical: 0
  warning: 6
  info: 3
  total: 9
  necessity: 1
status: issues_found
---

# Phase 09: Code Review Report

**Reviewed:** 2026-12-06T17:15:00Z
**Depth:** deep
**Files Reviewed:** 31
**Status:** issues_found

## Summary

Deep cross-file review of all 31 Phase 09 files covering the `validate/` 3-module single-pass decomposition, `merge/compose.py` 5-stage decomposition, modular `cli/` 12-module extraction, shared session/module pytest fixtures with anti-mutation guards, sysmon coverage configuration, and dynamic AST DAG + 3-header copyleft CI gates.

**Verified intact (zero critical defects):**
- **Import DAG & quarantine integrity:** `src/ets2_realism/cli/audit_cmd.py` is the sole importer of `ets2_realism.audit` outside `src/ets2_realism/audit/`; `validate/` maintains Layer 8 isolation with a strictly acyclic internal DAG (`models` <- `invariants` <- `_manifest` <- `_contents` <- `workshop` <- `__init__`); `merge/compose.py` honors its offline AST wall; `paths.py` remains a stdlib-only leaf; zero domain subpackages import `ets2_realism.cli`.
- **Monkeypatch seams & CLI security invariants:** All four live seams (`ets2_realism.cli.run_price_fetch`, `validate_law_registry`, `resolve_bundled_path`, and `ets2_realism.validate.workshop.ZipArchive`) are preserved via dynamic lookup/re-export without import cycles. `redact_url_secrets` is preserved in both `cli/fetch_cmd.py` and `cli/audit_cmd.py`. The LO-01 lazy `baseline_dir` invariant holds in `cli/fetch_cmd.py` (never calls `resolve_bundled_path()`), while `cli/validate_cmd.py` resolves `baseline_dir` cleanly through `cli_pkg.resolve_bundled_path` inside error handling.
- **Fixture anti-mutation safety & test fidelity:** Every migrated heavy test module isolates mutations via `clone_workshop()`, `rebuild_zip_with_mutations()`, `shutil.copy*`, or `tmp_path`; `SESSION_PACKAGE_VERSION` (`"1.62-2026.47"`) and paired `(canonical_workshop_sha256, raw_manifest_sha256, local_zip_sha256)` teardown guards close the canonical version blind spot; no test assertions were silently weakened.

**Key concerns requiring remediation (6 warnings, 3 info; 0 critical):**
1. Atomic temp-file staging in `merge/compose.py` leaves temp `.json`/`.scs` artifacts orphaned on `write()` failure or `BaseException` (`KeyboardInterrupt`).
2. Early return on `doc is None` in `validate/_contents.py:_validate_sii_entry()` drops `00003` allowlist and duplicate-country diagnostics for `3nK`/invalid-UTF-8 SII/SUI files.
3. `validate/workshop.py:_validate_workshop_root_entries()` follows symlinks when peeking 4 magic bytes of extraneous `.scs` files.
4. `tests/test_cli_scaffold.py:_COPYLEFT_LICENSE_RE` misses underscore-separated GPL identifiers (`GPL_3.0`, `LGPL_2.1`) and `"GNU Library General Public License"`, and the 3-header audit uses single-value `.get()`.
5. Unanchored `"\\.\\.\\."` in `pyproject.toml` `[tool.coverage.report].exclude_also` silently excludes production CLI lines containing literal `"..."` strings from coverage tracking.
6. Five redundant `SiiEncodingError` catches in `validate/_contents.py` guard an impossible state on pre-parsed `SiiDocument` instances (`necessity`).

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: Unprotected temp-file write and `except Exception:` in `merge/compose.py` atomic writers

**File:** `src/ets2_realism/merge/compose.py:199-211, 678-703`
**Issue:** Two atomic-write helpers in `merge/compose.py` do not match the `BaseException`-safe cleanup discipline used in `src/ets2_realism/cli/_common.py:45-64`:
1. In `_write_report_json()` (`lines 199-211`), `tmp_fh.write(rendered)` executes inside `with tempfile.NamedTemporaryFile(..., delete=False)` *outside* the `try:` block (`line 207`). If `write()` raises `OSError` (e.g. disk full) or `KeyboardInterrupt`, `.tmp_ets2r_report_*.json` is never unlinked.
2. Both `_write_report_json()` (`line 209`) and `_stage_validate_and_emit_combo_scs()` (`line 701`) catch `except Exception:` instead of `except BaseException:`. If a user aborts `compose-local` with Ctrl+C (`KeyboardInterrupt`) during `write_deterministic_zip()` or `validate_local_zip()`, an unvalidated `.tmp_ets2r_combo_*.scs` archive is left behind in `effective_out_dir` (which may be ETS2's live `mod/` folder, where ETS2 enumerates `.scs` files regardless of a leading dot on Windows).
3. Calling `unlink(missing_ok=True)` without `contextlib.suppress(OSError)` can also mask the original exception if cleanup hits a Windows file-lock `PermissionError`.
**Fix:**
```python
import contextlib

# In _write_report_json():
tmp_path: Path | None = None
try:
    with tempfile.NamedTemporaryFile(
        dir=report_path.parent,
        prefix=".tmp_ets2r_report_",
        suffix=".json",
        delete=False,
    ) as tmp_fh:
        tmp_path = Path(tmp_fh.name)
        tmp_fh.write(rendered)
    os.replace(tmp_path, report_path)
except BaseException:
    if tmp_path is not None:
        with contextlib.suppress(OSError):
            tmp_path.unlink(missing_ok=True)
    raise

# In _stage_validate_and_emit_combo_scs():
staged_path: Path | None = None
try:
    with tempfile.NamedTemporaryFile(
        dir=ctx.effective_out_dir,
        prefix=".tmp_ets2r_combo_",
        suffix=".scs",
        delete=False,
    ) as tmp_fh:
        staged_path = Path(tmp_fh.name)
    output_sha256 = write_deterministic_zip(staged_path, payloads)
    val_report = validate_local_zip(
        staged_path,
        baseline_dir=ctx.resolved_baseline_dir,
        profile="combo",
    )
    if not val_report.ok:
        details = "; ".join(
            f"{issue.code} [{issue.path}]: {issue.detail}" for issue in val_report.issues[:10]
        )
        raise ValueError(
            f"ComboPatch pre-write validation failed for {final_path.name}: {details}"
        )
    os.replace(staged_path, final_path)
except BaseException:
    if staged_path is not None:
        with contextlib.suppress(OSError):
            staged_path.unlink(missing_ok=True)
    raise
```

### WR-02: Early return on `doc is None` in `_validate_sii_entry()` drops `00003` allowlist and duplicate-slug errors

**File:** `src/ets2_realism/validate/_contents.py:303-310, 319-430`
**Issue:** After calling `_parse_and_record_sii_hygiene()`, `_validate_sii_entry()` immediately returns when `doc is None` (`lines 309-310`), which happens on `3nK\x01`, `SCS#`/`AEM!` binary magic, or invalid UTF-8. While this correctly prevents spurious `00008` parser failures on known realism files, it also bypasses path-level `00003` checks further down the function:
1. A rogue `.sii`/`.sui` file outside the realism allowlist (e.g. `def/economy_data.sii` or `locale/en_gb/local_module.rogue.sii`) whose bytes are `3nK\x01` or invalid UTF-8 emits only `00004` (or `00007`) and omits `00003`, regressing pre-Phase-09 diagnostic parity (valid-UTF-8 rogue files with hygiene faults still emit both `00003` and `00004`, as asserted in `tests/test_validate_workshop.py:719-726`).
2. A duplicate country definition (`def/country/<slug>.sui` + `def/country/<slug>.sii`) where the second file is `3nK`/invalid UTF-8 skips `seen_country_slugs` registration and duplicate `00003` reporting.
*(Validation still returns `ok=False`, so this does not create a validation bypass.)*
**Fix:** Keep `_parse_and_record_sii_hygiene()` running once per file, but guard only `doc`-dependent calls (`doc.find_units(...)` and `parse_*(doc)`) with `if doc is not None:` while still checking duplicate `seen_country_slugs` and emitting `00003` for non-allowlisted paths:
```python
    if doc is not None and doc.find_units(class_name="mod_package"):
        collector.error(
            "00003",
            display_path,
            "mod_package unit is only allowed inside manifest.sii",
        )

    sui_match = _COUNTRY_SUI_RE.fullmatch(vfs_path)
    country_match = sui_match if sui_match is not None else country_sii_match
    if country_match is not None:
        slug = country_match.group(1)
        if slug in seen_country_slugs:
            collector.error(
                "00003",
                display_path,
                f"Duplicate country definition for slug {slug!r} "
                f"(already defined by {seen_country_slugs[slug]!r})",
            )
            return
        seen_country_slugs[slug] = vfs_path
        if doc is None:
            return
        ...
    # Repeat `if doc is None: return` inside each allowlisted matcher branch
    # so unmatched rogue paths still fall through to lines 418-430 (`00003`).
```

### WR-03: `_validate_workshop_root_entries()` opens extraneous `.scs` symlinks without symlink/containment guard

**File:** `src/ets2_realism/validate/workshop.py:375-414`
**Issue:** Both `_validate_versions_sii()` (`lines 194-210`) and `_validate_declared_package_target()` (`lines 276-337`) reject symlinks, directory junctions, and links escaping `resolved_workshop_root` before opening any file. By contrast, `_validate_workshop_root_entries()` executes `if entry.is_file() and entry.suffix.lower() == ".scs":` followed by `with entry.open("rb") as fh:` (`lines 400-403`) without checking `entry.is_symlink()` or `_is_unsafe_root_link()`. Because `Path.is_file()` follows symlinks, an extraneous symlink named `evil.scs` at the Workshop root causes the validator to read 4 bytes from the external link target (which on Windows can trigger an outbound SMB/NTLMv2 request if pointed at a UNC path, or block on a FIFO on Unix).
**Fix:** Pass `resolved_workshop_root` into `_validate_workshop_root_entries()` (or check `not entry.is_symlink()`) before opening `entry`:
```python
            if (
                not _is_unsafe_root_link(entry, resolved_workshop_root)
                and entry.is_file()
                and entry.suffix.lower() == ".scs"
            ):
                try:
                    with entry.open("rb") as fh:
                        magic = fh.read(4)
```

### WR-04: `_COPYLEFT_LICENSE_RE` misses underscore-delimited GPL tokens and `"GNU Library General Public License"`, and metadata audit uses `.get()`

**File:** `tests/test_cli_scaffold.py:22-25, 308-316`
**Issue:**
1. `_COPYLEFT_LICENSE_RE` (`lines 22-25`) uses `\b(?:A|L)?GPL(?:v?\d|\b)|GNU\s+(?:Affero\s+|Lesser\s+)?General\s+Public\s+License`. Because `_` is a regex word character (`\w`), underscore-delimited license identifiers such as `"GPL_3.0"`, `"LGPL_2.1"`, and `"AGPL_3"` fail both `v?\d` and `\b` and silently pass the copyleft gate. Likewise, `"GNU Library General Public License"` (LGPL v2.0's official historical name) and `"GNU Library or Lesser General Public License"` without a parenthesized `(LGPL)` suffix are not matched.
2. In `test_zero_gpl_dependencies_in_lockfile_and_metadata()` (`lines 308-315`), `meta.get("License-Expression")` and `meta.get("License")` only inspect the first occurrence of each header (rather than `meta.get_all(...)`), and `classifier.startswith("License ::" )` runs prior to `.strip()`, which would miss a classifier with leading whitespace.
**Fix:**
```python
_COPYLEFT_LICENSE_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:A|L)?GPL(?:v?\d|(?![A-Za-z0-9]))"
    r"|GNU\s+(?:Affero\s+|Lesser\s+|Library\s+(?:or\s+Lesser\s+)?)?General\s+Public\s+License",
    re.IGNORECASE,
)

# In test_zero_gpl_dependencies_in_lockfile_and_metadata():
license_exprs = [v.strip() for v in (meta.get_all("License-Expression") or []) if v.strip()]
license_hdrs = [v.strip() for v in (meta.get_all("License") or []) if v.strip()]
license_classifiers = [
    stripped
    for classifier in (meta.get_all("Classifier") or [])
    if (stripped := classifier.strip()).startswith("License ::")
]
all_fields = [*license_exprs, *license_hdrs, *license_classifiers]
```
Add `"GPL_3.0"`, `"LGPL_2.1"`, and `"GNU Library General Public License v2"` to `copyleft_samples` in `test_copyleft_license_matcher_rejects_gpl_variants_and_accepts_permissive()`.

### WR-05: Unanchored `"\\.\\.\\."` in `[tool.coverage.report].exclude_also` silently excludes production lines with `"..."`

**File:** `pyproject.toml:98-102`
**Issue:** `[tool.coverage.report].exclude_also` includes the unanchored pattern `"\\.\\.\\."`, intended to skip `Protocol` stub ellipses (`src/ets2_realism/cli/_common.py:22`). Because `coverage.py` evaluates `exclude_also` with `re.search()` on every line, any executable production line containing a literal `"..."` substring — including `src/ets2_realism/cli/vfs_cmd.py:78`, `src/ets2_realism/cli/package_cmd.py:155,210`, and `src/ets2_realism/cli/publish_cmd.py:107-108` — is silently excluded from coverage measurement and will never be reported as missed.
**Fix:** Replace `"\\.\\.\\."` with stub-anchored patterns that only match `...` statement/inline stub bodies:
```toml
exclude_also = [
    "if __name__ == .__main__.:",
    "if TYPE_CHECKING:",
    "^\\s*\\.\\.\\.\\s*$",
    ":\\s*\\.\\.\\.\\s*$",
]
```

### WR-06: Impossible-state guard — redundant `SiiEncodingError` in `except` clauses over pre-parsed `SiiDocument`

**File:** `src/ets2_realism/validate/_contents.py:19, 334, 355, 376, 391, 408`
**Category:** necessity
**Issue:** `_validate_sii_entry()` catches `(SiiEncodingError, ValueError, ValidationError)` around `parse_country_data(doc)`, `parse_speed_limits(doc)`, `parse_sign_board(doc)`, and `parse_localization_db(doc)` after `doc` has already been parsed by `_parse_and_record_sii_hygiene()`. The guarded `SiiEncodingError` branch cannot independently trigger:
1. `SiiEncodingError` is only raised during raw byte decode/encode (`src/ets2_realism/sii/hygiene.py:58, 69, 260`), which none of the four parsers execute when given an `SiiDocument` (`src/ets2_realism/sii/country.py:139`, `speed_limits.py:216`, `sign_board.py:151`, `localization.py:47`).
2. `SiiEncodingError` subclasses `ValueError` (`src/ets2_realism/sii/hygiene.py:37`), so `ValueError` in the exact same `except` tuple already subsumes it.
**Fix:** Remove the `SiiEncodingError` import from `src/ets2_realism/validate/_contents.py:19` and simplify the five clauses to `except (ValueError, ValidationError) as exc:`.

## Info

### IN-01: Harden `session_core_editions` dict container check and pin explicit `prices_lock_path=LOCK_PATH`

**File:** `tests/conftest.py:68-94`
**Issue:**
1. `session_core_editions` yields a mutable `dict[str, BuiltEditionPaths]` and iterates `for ed, info in editions.items():` during teardown (`line 88`). If a test mutates the dict itself (e.g. `pop()` or key replacement), teardown would either skip checking the removed edition or raise a `KeyError`. Capturing `initial_editions = dict(editions)` before `yield` (and asserting `editions == initial_editions` before checking hashes against `initial_editions.items()`) or yielding a `types.MappingProxyType` makes the container tamper-evident.
2. `build_core_editions()` (`lines 74-81`) explicitly passes `LAWS_DIR`, `MAPPINGS_PATH`, `BASELINE_DIR`, and `ICONS_DIR`, but omits `prices_lock_path=LOCK_PATH`, relying on implicit repo-root discovery for the fifth input.
**Fix:** Pass `prices_lock_path=LOCK_PATH` in `session_core_editions` and snapshot the `(ed, info)` mapping before `yield` so teardown verifies both dict identity and file digests.

### IN-02: Uncaught `OSError` in `cli/baseline_cmd.py` write/verify paths and redundant `FileNotFoundError` in CLI `except` tuples

**File:** `src/ets2_realism/cli/baseline_cmd.py:55-78` (and `cli/compose_cmd.py:87-89`, `cli/fetch_cmd.py:69`, `cli/package_cmd.py:131-132, 201`, `cli/publish_cmd.py:85`, `cli/registry_cmd.py:66, 153`, `cli/validate_cmd.py:60, 78`)
**Issue:**
1. In `cli/baseline_cmd.py`, `verify_baseline_bundle(bundle, out_dir)` (`line 56`) and `write_baseline_bundle(bundle, out_dir)` (`line 69`) run outside the `try/except` block, so an unwritable `--out-dir` or unreadable baseline file emits a raw traceback instead of `error: ...` and exit code 1.
2. Multiple CLI handlers list `(FileNotFoundError, OSError, ...)` (and `NotADirectoryError` in `compose_cmd.py:88`), even though `FileNotFoundError` and `NotADirectoryError` are `OSError` subclasses.
**Fix:** Extend the `try/except` block in `_handle_baseline_extract()` to cover `verify_baseline_bundle()` and `write_baseline_bundle()`, and optionally drop redundant `OSError` subclasses from the `except` tuples.

### IN-03: Stage 4 (`_compile_combo_totems`) mutates frozen Stage 3 DTO's `payloads` dict in-place

**File:** `src/ets2_realism/merge/compose.py:599-666, 798-804`
**Issue:** Stage 3 returns a frozen `_CountryPatchResult` dataclass whose `payloads: dict[str, bytes]` field is mutated in-place by Stage 4 (`_compile_combo_totems()`). While functionally valid in Python, returning a separate totem payload mapping (or merging explicitly in `compose_local()`) would keep the 5-stage pipeline side-effect-free and easier to test stage-by-stage.
**Fix:** Return `payloads: dict[str, bytes]` on `_TotemStageResult` (or pass a fresh dict) and merge `payloads = {**patch_res.payloads, **totem_res.payloads}` inside `compose_local()`.

---

_Reviewed: 2026-12-06T17:15:00Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_
