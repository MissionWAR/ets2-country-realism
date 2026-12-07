# Phase 09: Core Module Decomposition, Shared Fast Fixtures & Coverage Architecture - Pattern Map

**Mapped:** 2026-12-06
**Files analyzed:** 30 (+ 1 deleted: `src/ets2_realism/cli.py`)
**Analogs found:** 28 / 30

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/ets2_realism/validate/_manifest.py` | utility / validator | file-I/O + transform | `src/ets2_realism/validate/workshop.py` (+ `src/ets2_realism/fetch/_parsing.py`) | exact |
| `src/ets2_realism/validate/_contents.py` | service / validator | file-I/O + transform | `src/ets2_realism/validate/workshop.py` (+ `src/ets2_realism/sii/document.py`) | exact |
| `src/ets2_realism/validate/workshop.py` | facade / service | file-I/O + transform | `src/ets2_realism/validate/workshop.py` (in-place refactor) | exact |
| `src/ets2_realism/merge/compose.py` | service / pipeline | batch + file-I/O | `src/ets2_realism/fetch/pipeline.py` | exact |
| `src/ets2_realism/cli/__init__.py` | controller / router | request-response | `src/ets2_realism/cli.py` (+ `src/ets2_realism/validate/__init__.py`) | exact |
| `src/ets2_realism/cli/__main__.py` | entrypoint | request-response | *None* (mirrors `src/ets2_realism/cli.py:1995-1996`) | no-analog |
| `src/ets2_realism/cli/_common.py` | utility | transform + file-I/O | `src/ets2_realism/cli.py` (+ `src/ets2_realism/fetch/_parsing.py`) | exact |
| `src/ets2_realism/cli/vfs_cmd.py` | controller | request-response + file-I/O | `src/ets2_realism/cli.py` (lines 85-150, 989-1023) | exact |
| `src/ets2_realism/cli/baseline_cmd.py` | controller | request-response + file-I/O | `src/ets2_realism/cli.py` (lines 152-212, 1025-1105) | exact |
| `src/ets2_realism/cli/registry_cmd.py` | controller | request-response + file-I/O | `src/ets2_realism/cli.py` (lines 214-365) | exact |
| `src/ets2_realism/cli/package_cmd.py` | controller | request-response + batch | `src/ets2_realism/cli.py` (lines 367-544) | exact |
| `src/ets2_realism/cli/validate_cmd.py` | controller | request-response + file-I/O | `src/ets2_realism/cli.py` (lines 546-592) | exact |
| `src/ets2_realism/cli/publish_cmd.py` | controller | request-response + batch | `src/ets2_realism/cli.py` (lines 594-675) | exact |
| `src/ets2_realism/cli/fetch_cmd.py` | controller | request-response + batch | `src/ets2_realism/cli.py` (lines 677-750) | exact |
| `src/ets2_realism/cli/compose_cmd.py` | controller | request-response + batch | `src/ets2_realism/cli.py` (lines 752-843) | exact |
| `src/ets2_realism/cli/audit_cmd.py` | controller (quarantined) | request-response + file-I/O | `src/ets2_realism/cli.py` (lines 866-966, 1898-1970) | exact |
| `tests/test_cli_scaffold.py` | test (contract / AST) | file-I/O + transform | `tests/test_cli_scaffold.py` (in-place modernization) | exact |
| `tests/__init__.py` | package marker | static | *None* (empty marker enabling `from tests._fixtures import ...`) | no-analog |
| `tests/_fixtures.py` | test utility | file-I/O + batch | `tests/test_validate_workshop.py` (lines 30-82) + `tests/test_validate_invariants.py` (lines 55-68) | exact |
| `tests/conftest.py` | test fixture provider | file-I/O + batch | `tests/test_validate_workshop.py` (lines 38-49) + `src/ets2_realism/publish/ledger.py` (lines 65-115) | role-match |
| `pyproject.toml` | config | static | `pyproject.toml` (lines 63-88) | exact |
| `.gitignore` | config | static | `.gitignore` (lines 1-7) | exact |
| `tests/test_validate_workshop.py` | test | file-I/O | `tests/test_validate_workshop.py` + `tests/test_sii_document.py` (lines 364-377) | exact |
| `tests/test_validate_invariants.py` | test | file-I/O | `tests/test_validate_invariants.py` (in-place migration) | exact |
| `tests/test_license_taint_gate.py` | test | file-I/O | `tests/test_license_taint_gate.py` (in-place migration) | exact |
| `tests/test_package_builder.py` | test | file-I/O + batch | `tests/test_package_builder.py` (in-place migration) | exact |
| `tests/test_publish_ledger.py` | test | file-I/O | `tests/test_publish_ledger.py` (in-place migration) | exact |
| `tests/test_publish_release.py` | test | file-I/O | `tests/test_publish_release.py` (in-place migration) | exact |
| `tests/test_promods_builder.py` | test | file-I/O + batch | `tests/test_promods_builder.py` (in-place migration) | exact |
| `tests/test_compose_local.py` | test | file-I/O + batch | `tests/test_compose_local.py` (in-place migration) | exact |

*(Note: All analogs above were verified git-tracked via `git ls-files`.)*

---

## Pattern Assignments

### `src/ets2_realism/validate/_manifest.py` (utility / validator, file-I/O + transform)

**Analogs:** `src/ets2_realism/validate/workshop.py` (lines 52-133, 235-425, 554-872) and `src/ets2_realism/fetch/_parsing.py` (lines 1-29 for private `_*.py` helper module conventions).

**Imports & Layer 8 Isolation pattern** (copy from `src/ets2_realism/validate/workshop.py` lines 1-50, stripping `package`/`merge`/`normalize`/`fetch`/`publish`/`audit`/`httpx`/`openpyxl`):
```python
from __future__ import annotations

import io
from collections.abc import Callable
from typing import Final

from PIL import Image, UnidentifiedImageError

from ets2_realism.sii.document import SiiDocument
from ets2_realism.sii.hygiene import SiiEncodingError
from ets2_realism.sii.lexer import parse_sii_bool, unquote_sii_string
from ets2_realism.validate.invariants import check_license_taint_bytes
from ets2_realism.validate.models import ValidationCollector
from ets2_realism.vfs.types import (
    ProtectedPayloadError,
    UnsupportedCompressionError,
    VfsArchive,
    detect_3nk,
)
```

**Core Single-Pass SII Hygiene pattern** (upgrade `src/ets2_realism/validate/workshop.py` lines 257-288 using `src/ets2_realism/sii/document.py` lines 44-89):
```python
# Source analog: validate/workshop.py:257-288 + sii/document.py:44-89
def _parse_and_record_sii_hygiene(
    raw: bytes,
    rel_path: str,
    *,
    require_siinunit: bool,
    collector: ValidationCollector,
) -> SiiDocument | None:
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
        collector.error(code, rel_path, f"{diag.code} at {diag.line}:{diag.column}: {diag.message}")
    return doc
```

**Error handling pattern** (`src/ets2_realism/validate/workshop.py` lines 554-571):
```python
def _read_archive_entry(
    archive: VfsArchive,
    vfs_path: str,
    display_path: str,
    collector: ValidationCollector,
) -> bytes | None:
    try:
        return archive.read_bytes(vfs_path)
    except PermissionError as exc:
        collector.error("00006", display_path, f"Access denied reading {vfs_path!r}: {exc}")
        return None
    except (ProtectedPayloadError, UnsupportedCompressionError) as exc:
        collector.error("00007", display_path, str(exc))
        return None
    except (FileNotFoundError, OSError, ValueError) as exc:
        collector.error("00008", display_path, f"Unable to load {vfs_path!r}: {exc}")
        return None
```

**Manifest decomposition target:** Move `VALID_SCS_CATEGORIES`, `ALLOWED_MANIFEST_ATTRS`, `MAX_ICON_BYTES`, `MAX_DESCRIPTION_BYTES`, `MAX_ICON_PIXELS`, `REQUIRED_ICON_SIZE`, `_detect_unsupported_binary_magic`, `_detect_non_jpeg_image_format`, `_validate_utf8_lf_text`, `_validate_icon_bytes`, `_read_archive_entry`, and decomposed `_validate_manifest_*` helpers (`_validate_manifest_unit_envelope`, `_validate_manifest_workshop_rules`, `_validate_manifest_scalars`, `_validate_manifest_categories`, unified `_validate_manifest_asset_ref`) here. Preserve explicit `"/" in raw or "\\" in raw` → `"00001"` checks on `icon`/`description_file` root names.

---

### `src/ets2_realism/validate/_contents.py` (service / validator, file-I/O + transform)

**Analogs:** `src/ets2_realism/validate/workshop.py` (lines 87-193, 220-234, 514-552, 873-1310) and `src/ets2_realism/fetch/pipeline.py` (lines 137-187 for typed internal `@dataclass` records).

**Core Data Structure pattern** (replacing unnamed 5-tuple returned at `src/ets2_realism/validate/workshop.py:1218`):
```python
@dataclass
class _ParsedPackagePayloads:
    country_models: dict[str, CountryDataModel]
    speed_models: dict[str, SpeedLimitsFile]
    sign_boards: dict[str, SignBoardTemplate]
    fuel_locales: dict[str, list[LocalizationEntry]]
    promods_locales: dict[str, dict[str, list[LocalizationEntry]]]
```

**Single-Pass SII Entry Validation pattern** (replaces triple parse in `src/ets2_realism/validate/workshop.py` lines 1054-1197):
```python
doc = _parse_and_record_sii_hygiene(
    raw,
    display_path,
    require_siinunit=require_siinunit,
    collector=collector,
)
if doc is None:
    return  # 3nK / SCS# / AEM! / invalid UTF-8 already reported; skip redundant domain parse

if doc.find_units(class_name="mod_package"):
    collector.error("00003", display_path, "mod_package unit is only allowed inside manifest.sii")

# Pass `doc` directly into Phase 6 SiiDocument overloads -> 0 extra scan_sii_structure() calls:
# parse_country_data(doc), parse_speed_limits(doc), parse_sign_board(doc), parse_localization_db(doc)
```

**Internal DAG rule:** `_contents.py` imports ONLY from `_manifest.py`, `invariants.py`, `models.py`, `baseline/models.py`, `sii/*`, `vfs/types.py` — NEVER from `workshop.py`.

---

### `src/ets2_realism/validate/workshop.py` (facade / service, file-I/O + transform)

**Analog:** `src/ets2_realism/validate/workshop.py` (lines 195-219, 322-336, 427-513, 1312-1682) + `src/ets2_realism/validate/__init__.py` (lines 22-61).

**Public Export & Monkeypatch Seam pattern:**
- Re-export all 10 public constants (`VALID_SCS_CATEGORIES`, `ALLOWED_MANIFEST_ATTRS`, `FORBIDDEN_TOTEM_EXTENSIONS`, `ALLOWED_SCS_ASSET_EXTENSIONS`, `FORBIDDEN_EXTENSIONS`, `MAX_ICON_BYTES`, `MAX_DESCRIPTION_BYTES`, `MAX_ICON_PIXELS`, `REQUIRED_ICON_SIZE`, `EXPECTED_CORE_COUNTRY_SLUGS`) plus `validate_workshop_package`, `validate_local_zip` in explicit `__all__` (so `basedpyright --strict` permits `from ets2_realism.validate.workshop import ...` and `validate/__init__.py` stays unchanged).
- Keep `ZipArchive` and `DirectoryArchive` imported and instantiated directly in `workshop.py` (`_validate_declared_package_target` and `validate_local_zip`, lines 1641-1650) so `monkeypatch.setattr("ets2_realism.validate.workshop.ZipArchive", ...)` (`tests/test_validate_workshop.py:810,815`) remains 100% intact.
- Replace `versions.sii` double-parse with `_parse_and_record_sii_hygiene(versions_raw, "versions.sii", require_siinunit=True, collector=collector)` from `_manifest.py`.

---

### `src/ets2_realism/merge/compose.py` (service / pipeline, batch + file-I/O)

**Analog:** `src/ets2_realism/fetch/pipeline.py` (lines 137-187 for frozen internal stage dataclasses; lines 914-1026 for linear 6-stage top-level orchestrator).

**Frozen Internal Stage Dataclasses pattern** (copy structure from `src/ets2_realism/fetch/pipeline.py` lines 146-187):
```python
@dataclass(frozen=True)
class _PipelineContext:
    now_dt: datetime
    now_iso: str
    now_date_str: str
    existing_lock: PricesLockfile | None
    baseline_seed: PricesLockfile
    tier3_baselines: dict[str, Tier3FuelBaselineEntry]
    tier2_timeout: float
```
Apply identically inside `src/ets2_realism/merge/compose.py` with:
- `@dataclass(frozen=True) class _ComposeContext`
- `@dataclass(frozen=True) class _CountryPatchResult`
- `@dataclass(frozen=True) class _TotemStageResult`

**Linear Stage-Orchestrator pattern** (copy flow from `src/ets2_realism/fetch/pipeline.py` lines 935-1025):
```python
# In compose_local():
# 1. ctx = _prepare_compose_context(...)
# 2. with build_combo_vfs_stack(...) as vfs_result:
#      early_abort = _build_protected_abort_report(ctx, vfs_result, ...)
#      if early_abort is not None:
#          return early_abort
# 3.   patch_res = _patch_scanned_countries(scan_result, ctx, ...)
# 4.   totem_res = _compile_combo_totems(vfs_result.stack, ctx, patch_res.payloads, ...)
# 5.   if not dry_run: output_path, output_sha256 = _stage_validate_and_emit_combo_scs(patch_res.payloads, ctx)
```

**Preserved Public Exports & Atomic Staging** (`src/ets2_realism/merge/compose.py` lines 565-601, 641-647):
- Keep `__all__ = ["COMBO_SCS_FILENAMES", "ComposeCountryAudit", "ComposeReport", "LoadOrderSourceKind", "compose_local"]` identical.
- Keep `assert_out_dir_not_tracked` (stage 1), `ensure_contained` + `NamedTemporaryFile(dir=effective_out_dir, ...)` + `validate_local_zip(..., profile="combo")` + `os.replace()` + `staged_path.unlink(missing_ok=True)` on exception (stage 5).
- Zero new files in `src/ets2_realism/merge/`; zero imports from `fetch`, `publish`, `audit`, `httpx`, `openpyxl`.

---

### `src/ets2_realism/cli/__init__.py` (controller / router, request-response)

**Analogs:** `src/ets2_realism/cli.py` (lines 976-988, 1974-1993) and `src/ets2_realism/validate/__init__.py` (lines 1-62 for explicit `__all__` facade re-exports).

**Imports & Minimal Monkeypatch Facade pattern:**
```python
from __future__ import annotations

import argparse
from collections.abc import Sequence
from typing import cast

from ets2_realism import __version__
from ets2_realism.cli._common import CommandHandler
from ets2_realism.cli.audit_cmd import register_audit_parser
from ets2_realism.cli.baseline_cmd import register_baseline_parser
from ets2_realism.cli.compose_cmd import register_compose_parser
from ets2_realism.cli.fetch_cmd import register_fetch_parser
from ets2_realism.cli.package_cmd import register_package_parser
from ets2_realism.cli.publish_cmd import register_publish_parser
from ets2_realism.cli.registry_cmd import register_registry_parser
from ets2_realism.cli.validate_cmd import register_validate_parser
from ets2_realism.cli.vfs_cmd import register_vfs_parser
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
**Quarantine rule:** `cli/__init__.py` imports ONLY `register_audit_parser` from `ets2_realism.cli.audit_cmd` and NEVER imports `ets2_realism.audit`.

**Entrypoint pattern** (copy verbatim from `src/ets2_realism/cli.py` lines 1974-1993):
```python
def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    arg_list = list(argv) if argv is not None else None
    try:
        args = parser.parse_args(arg_list)
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        return code if isinstance(code, int) else 1

    raw_handler: object = getattr(args, "handler", None)
    if callable(raw_handler):
        handler = cast(CommandHandler, raw_handler)
        return handler(args)

    parser.print_help()
    return 0
```

---

### `src/ets2_realism/cli/_common.py` (utility, transform + file-I/O)

**Analogs:** `src/ets2_realism/cli.py` (lines 82, 265-275, 845-864, 968-974) and `src/ets2_realism/fetch/_parsing.py` (shared internal utility module convention).

**Core Helpers to Extract verbatim from `src/ets2_realism/cli.py`:**
- `CommandHandler = Callable[[argparse.Namespace], int]` (line 82)
- `_parse_iso_date_arg(raw_date: str | None, *, flag_name: str = "--date") -> date | None` (lines 265-274)
- `_write_bytes_atomic(path: Path, data: bytes) -> None` (lines 845-863)
- `_make_help_handler(subparser: argparse.ArgumentParser) -> CommandHandler` (lines 968-973)
- Shared argument-registration helpers eliminating duplicated `add_argument` blocks while keeping exact flag names, types, defaults, and help strings:
  - `add_registry_path_args(parser: argparse.ArgumentParser, *, include_baseline: bool = True) -> None`
  - `add_baseline_dir_arg(parser: argparse.ArgumentParser) -> None`
  - `add_prices_lock_arg(parser: argparse.ArgumentParser, *, help_text: str) -> None`
  - `add_author_arg(parser: argparse.ArgumentParser) -> None`
  - `add_json_arg(parser: argparse.ArgumentParser, help_text: str) -> None`

**Isolation rule:** `_common.py` imports ONLY stdlib + `DEFAULT_AUTHOR` (from `ets2_realism.package` or passed as default) — NEVER `ets2_realism.audit`.

---

### `src/ets2_realism/cli/{vfs,baseline,registry,package,validate,publish,fetch,compose,audit}_cmd.py` (controllers, request-response)

**Analog:** `src/ets2_realism/cli.py` (handler + parser sections per domain).

**Per-Domain Registration & Handler Structure pattern** (modeled on `src/ets2_realism/cli.py` lines 989-1023):
```python
def register_<domain>_parser(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],  # or Any/type-checked alias
) -> None:
    domain_parser = subparsers.add_parser("<domain>", help="...")
    domain_parser.set_defaults(handler=_make_help_handler(domain_parser))
    domain_sub = domain_parser.add_subparsers(dest="<domain>_command", metavar="SUBCOMMAND")
    sub = domain_sub.add_parser("<action>", help="...")
    ...
    sub.set_defaults(handler=_handle_<domain>_<action>)
```
*(Note for `basedpyright --strict`: type `subparsers` cleanly using `argparse._SubParsersAction[argparse.ArgumentParser]` with `pyright: ignore[reportPrivateUsage]` or a small `Protocol` `_SubparsersRegistrar` in `_common.py` defining `def add_parser(self, name: str, **kwargs: Any) -> argparse.ArgumentParser: ...` — the `Protocol` avoids private `_SubParsersAction` usage entirely under strict `basedpyright`!)*

**Domain-specific critical patterns:**
1. **`fetch_cmd.py`** (analog: `cli.py:677-750`):
   - Resolve `run_price_fetch` dynamically via function-local `import ets2_realism.cli as cli_pkg; report = cli_pkg.run_price_fetch(...)` (preserves `tests/test_fetch_fx.py:594`, `tests/test_fetch_pipeline.py:2310,2332`).
   - NEVER call `resolve_bundled_path()` inside `fetch_cmd.py` (preserves Phase 8 `LO-01` lazy baseline invariant in `tests/test_fetch_pipeline.py:1695-1723,2367-2375`).
   - Preserve `redact_url_secrets(str(exc))` on caught exceptions (`cli.py:717-719`).
2. **`registry_cmd.py`** (analog: `cli.py:214-365`):
   - Resolve BOTH `validate_law_registry` and `resolve_bundled_path` dynamically via function-local `import ets2_realism.cli as cli_pkg` (`cli.py:221-228, 294-296`, preserving `tests/test_publish_release.py:511`).
3. **`validate_cmd.py`** (analog: `cli.py:546-592`):
   - Resolve `resolve_bundled_path` dynamically via function-local `import ets2_realism.cli as cli_pkg` (`cli.py:568, 586`).
   - House `_emit_validation_report()` locally inside `validate_cmd.py`.
4. **`audit_cmd.py`** (analog: `cli.py:866-966, 1898-1970`):
   - **SOLE module in the entire repository permitted to import `ets2_realism.audit`.**
   - Resolve `resolve_bundled_path` dynamically via function-local `import ets2_realism.cli as cli_pkg` (`cli.py:890`).
   - Preserve `redact_url_secrets(str(exc))` (`cli.py:907-909`) and `_write_bytes_atomic()` from `cli._common`.
   - Pass `include_baseline=False` to `add_registry_path_args()` for `audit osm-speeds`.
5. **`vfs_cmd.py`, `baseline_cmd.py`, `package_cmd.py`, `publish_cmd.py`, `compose_cmd.py`** (analogs: `cli.py:85-212, 367-544, 594-675, 752-843`):
   - Move handlers + parser registrations verbatim using `_common.py` helpers; zero imports of `ets2_realism.audit`.
   - Leave `publish format-summary` and `audit format-summary` out of Phase 9 (deferred to Phase 10 `CI-01`).

---

### `tests/test_cli_scaffold.py` (test / contract / AST, file-I/O + transform)

**Analog:** `tests/test_cli_scaffold.py` (lines 22-388, in-place modernization).

**Helper Reuse pattern** (`tests/test_cli_scaffold.py` lines 22-42):
- Reuse `_as_table()`, `_as_str_list()`, `_pyproject_version()` for `pyproject.toml` and `uv.lock` parsing.
- Remove hardcoded `"1.1.0"` literals on lines 47, 54, 118; compare `ets2_realism.__version__`, `importlib.metadata.version("ets2-country-realism")`, and `main(["--version"])` dynamically against `_pyproject_version()`.

**AST Scanner Extraction pattern** (`tests/test_cli_scaffold.py` lines 249-360):
```python
# Extract single-file helper _scan_file_forbidden_imports(py_file, ...) from _scan_forbidden_imports()
# lines 256-297 so both package directory scans and intra-cli/ per-file scans share identical AST logic.
discovered_subpkgs = sorted(
    entry.name
    for entry in src_root.iterdir()
    if entry.is_dir() and entry.name != "__pycache__" and (entry / "__init__.py").is_file()
)
```
Enforce all 5 AST checks:
1. Existing 6 offline `wall_specs` (`validate`, `merge`, `package`, `publish`, `normalize`, `registry`) + `audit/` outbound wall.
2. Universal `audit/` quarantine wall across every dynamically discovered subpackage `subpkg not in {"audit", "cli"}` + `src/ets2_realism/__init__.py`.
3. Top-of-DAG `cli/` wall: every dynamically discovered subpackage `subpkg != "cli"` + `src/ets2_realism/__init__.py` has zero imports of `ets2_realism.cli`.
4. Intra-`cli/` quarantine wall: `(src_root / "cli" / "audit_cmd.py").is_file()` and every other `.py` file under `src/ets2_realism/cli/` has zero imports of `ets2_realism.audit`.
5. Keep `test_paths_module_is_stdlib_only_leaf()` (lines 363-387) and `test_ci_workflow_configuration()` (lines 195-219) intact (Phase 10 updates `ci.yml` + workflow assertions in lockstep).

**GPL-Free `uv.lock` Gate pattern** (combining `tests/test_cli_scaffold.py:164-193` with `importlib.metadata.metadata()`):
- Normalize direct runtime deps from `[project].dependencies`; iterate all `[[package]]` names in `uv.lock`.
- On `PackageNotFoundError`: fail if package is a direct runtime dependency, skip otherwise (e.g., Windows-only `colorama` on Linux CI).
- Check all 3 headers (`License-Expression`, `License`, `Classifier` starting with `"License ::"`), fail on completely empty metadata across all 3 headers, and assert `_COPYLEFT_LICENSE_RE.search(val) is None` where `_COPYLEFT_LICENSE_RE = re.compile(r"\b(?:A|L)?GPL(?:v?\d|\b)|GNU\s+(?:Affero\s+|Lesser\s+)?General\s+Public\s+License", re.IGNORECASE)`.

---

### `tests/_fixtures.py` & `tests/conftest.py` (test utility & fixture provider, file-I/O + batch)

**Analogs:** `tests/test_validate_workshop.py` (lines 30-82), `tests/test_validate_invariants.py` (lines 42-69), and `src/ets2_realism/publish/ledger.py` (lines 65-115).

**Shared Helpers & Frozen Dataclass pattern (`tests/_fixtures.py`):**
Copy `REPO_ROOT`, `BASELINE_DIR`, `LAWS_DIR`, `MAPPINGS_PATH`, `ICONS_DIR`, `LOCK_PATH`, `clone_workshop()` (from `test_validate_workshop.py:51-53`), and `rebuild_zip_with_mutations()` (from `test_validate_workshop.py:56-81`), plus:
```python
@dataclass(frozen=True)
class SessionBaselines:
    countries: CountriesBaseline
    speeds: SpeedLimitsBaseline
    locales: LocalesBaseline
    fuel_boards: FuelBoardsBaseline
```

**Anti-Mutation-Guarded Session Fixture pattern (`tests/conftest.py`):**
```python
# Source analog: test_validate_workshop.py:38-48 + publish/ledger.py:65-115
@pytest.fixture(scope="session")
def session_core_editions(
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[dict[str, BuiltEditionPaths]]:
    out_dir = tmp_path_factory.mktemp("session_core_dist")
    built = build_core_editions(
        out_dir,
        laws_dir=LAWS_DIR,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        package_version="1.62-2026.47",
    )
    editions = {"summer": built["summer"], "winter": built["winter"]}
    before = {
        ed: (
            compute_workshop_canonical_sha256(info.workshop_dir),
            hashlib.sha256((info.workshop_dir / "universal" / "manifest.sii").read_bytes()).hexdigest(),
            hashlib.sha256(info.local_zip_path.read_bytes()).hexdigest(),
        )
        for ed, info in editions.items()
    }
    yield editions
    for ed, info in editions.items():
        after = (
            compute_workshop_canonical_sha256(info.workshop_dir),
            hashlib.sha256((info.workshop_dir / "universal" / "manifest.sii").read_bytes()).hexdigest(),
            hashlib.sha256(info.local_zip_path.read_bytes()).hexdigest(),
        )
        assert after == before[ed], f"session_core_editions[{ed!r}] was mutated during tests!"
```
Apply the same canonical + raw `manifest.sii` SHA-256 teardown guard to `session_minimal_workshop_summer` (clone `summer.workshop_dir`, `shutil.rmtree` `universal/def/sign/board` and `universal/locale` → 76 files). Re-export `SessionBaselines`, `clone_workshop`, `rebuild_zip_with_mutations` in `conftest.py`, while test modules import types/helpers from `tests._fixtures` (keeps `basedpyright --strict` and pytest clean without touching `pythonpath = ["src"]`).

---

### `pyproject.toml` & `.gitignore` (config, static)

**Analogs:** `pyproject.toml` (lines 63-88) and `.gitignore` (lines 1-7).

**Coverage Config pattern** (append beneath `[tool.pytest.ini_options]` in `pyproject.toml`, keeping `addopts` untouched):
```toml
[tool.coverage.run]
source = ["ets2_realism"]
branch = false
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
In `.gitignore` (under `# Python / tooling`, lines 1-7): append `.coverage` and `.coverage.*`.

---

### 8 Heavy Test Modules Migrated to Session Fixtures (test, file-I/O + batch)

1. **`tests/test_validate_workshop.py`** — Replace module-scoped `built_editions`, `_clone_workshop`, `_rebuild_zip_with_mutations` (lines 38-82) with `session_core_editions`, `session_minimal_workshop_summer` (ONLY on `baseline_dir=None` negative SCS tests), and `from tests._fixtures import clone_workshop, rebuild_zip_with_mutations`. Add single-pass scan-count spy test modeled directly on `tests/test_sii_document.py` lines 364-377:
   ```python
   # Analog: tests/test_sii_document.py:364-377
   monkeypatch.setattr(doc_mod, "scan_sii_structure", _counting_scan)
   monkeypatch.setattr(hygiene_mod, "scan_sii_structure", _counting_scan)
   # Assert calls == 577 (Core Workshop dir) and calls == 576 (Core local ZIP)
   ```
2. **`tests/test_validate_invariants.py`** — Delete module-scoped `built_editions`, `baselines`, `_clone_workshop` (lines 42-69); consume `session_core_editions`, `session_baselines: SessionBaselines`, and `from tests._fixtures import SessionBaselines, clone_workshop`.
3. **`tests/test_license_taint_gate.py`** — Inject `session_core_editions` into `test_generated_snapshots_and_built_core_packages_pass_license_taint_gate` (lines 63-113); keep full 4-package `scan_repo_and_artifacts_for_taint()`, reduce redundant standalone loop (lines 108-112) to 1 Workshop dir (`summer.workshop_dir`) + 1 local ZIP (`winter.local_zip_path`).
4. **`tests/test_package_builder.py`** — Inject `session_core_editions` into `test_build_core_editions_workshop_tree_and_local_zip_contracts` (lines 46-160, asserting `parts[-2:]`) and as first leg of `test_build_core_editions_is_byte_deterministic_across_independent_runs` (passing `package_version=session_core_editions["summer"].package_version` to the fresh second leg).
5. **`tests/test_publish_ledger.py`** — Inject `session_core_editions` into lines 50-115 (`test_canonical_sha256_ignores_manifest_package_version_only` reuses `summer` as `built_a`; 5-way parametrized `test_canonical_sha256_detects_single_byte_mutation` calls `clone_workshop(session_core_editions["winter"].workshop_dir, tmp_path / "winter_mut")`; `test_canonical_sha256_rejects_directory_junction` uses read-only `summer.workshop_dir`).
6. **`tests/test_publish_release.py`** — Inject `session_law_registry` and `session_baselines` into the pure changelog/diff tests (starting at lines 63-73, 520-529, etc.) instead of calling `load_law_registry()` and parsing baseline JSONs repeatedly.
7. **`tests/test_promods_builder.py`** — Add module-scoped `synthetic_promods_mod_dir` fixture calling `_create_synthetic_promods_mod_dir(tmp_path_factory.mktemp("pm_mod"))` (lines 63-105) and reuse read-only across the synthetic ProMods tests (cloning into `tmp_path` only when mutated).
8. **`tests/test_compose_local.py`** — Keep `no_totems=False` on primary E2E combo and hardcoded-totem tests; pass `no_totems=True` on focused load-order, self-exclusion, nested `@include`, `anchor_year`, missing-mod-dir, and `--strict-protected` tests.

---

## Shared Patterns

### 1. Single-Pass SII Parse & Hygiene Reuse
**Source:** `src/ets2_realism/sii/document.py` (lines 44-89) & `src/ets2_realism/validate/workshop.py` (lines 257-288)
**Apply to:** `src/ets2_realism/validate/_manifest.py`, `src/ets2_realism/validate/_contents.py`, `src/ets2_realism/validate/workshop.py`
```python
# SiiDocument.parse() captures pre-normalization BOM/CRLF in input_diagnostics,
# runs scan_sii_structure() ONCE, and exposes all_diagnostics with 0 extra scans.
# Domain parsers (parse_country_data, parse_speed_limits, parse_sign_board,
# parse_localization_db) accept SiiDocument directly (Phase 6 overloads).
text, input_diags = _extract_input_hygiene(source, strict_utf8=True)
doc = SiiDocument.parse(raw, require_siinunit=require_siinunit)
for diag in doc.all_diagnostics: ...
```

### 2. Cycle-Free Monkeypatch Seam Resolution in `cli/`
**Source:** `tests/test_fetch_fx.py:594`, `tests/test_fetch_pipeline.py:1708,2310,2332,2367`, `tests/test_publish_release.py:511`
**Apply to:** `src/ets2_realism/cli/__init__.py`, `src/ets2_realism/cli/fetch_cmd.py`, `src/ets2_realism/cli/registry_cmd.py`, `src/ets2_realism/cli/validate_cmd.py`, `src/ets2_realism/cli/audit_cmd.py`
```python
# In cli/__init__.py: export all 3 seams in __all__:
#   "resolve_bundled_path", "run_price_fetch", "validate_law_registry"
# Inside runtime _handle_* functions (NOT module top-level, avoiding import cycles):
import ets2_realism.cli as cli_pkg

resolved = cli_pkg.resolve_bundled_path(DEFAULT_BASELINE_REL, explicit=baseline_dir)
```

### 3. Atomic Write & Path Containment
**Source:** `src/ets2_realism/cli.py` (lines 845-863) & `src/ets2_realism/merge/compose.py` (lines 146-164, 565-600)
**Apply to:** `src/ets2_realism/cli/_common.py`, `src/ets2_realism/cli/audit_cmd.py`, `src/ets2_realism/merge/compose.py`
```python
# Stage into same parent directory via NamedTemporaryFile(..., delete=False),
# validate if applicable, os.replace(tmp_path, target), unlink tmp_path in except block.
with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False) as tmp_file:
    tmp_path = Path(tmp_file.name)
    tmp_file.write(data)
os.replace(tmp_path, path)
```

### 4. Secret Redaction in Network/CLI Error Output
**Source:** `src/ets2_realism/cli.py` (lines 717-719, 907-909)
**Apply to:** `src/ets2_realism/cli/fetch_cmd.py`, `src/ets2_realism/cli/audit_cmd.py`
```python
except (FileNotFoundError, OSError, ValueError, ValidationError) as exc:
    print(f"error: price fetch failed: {redact_url_secrets(str(exc))}", file=sys.stderr)
    return 1
```

### 5. AST DAG Isolation Walls
**Source:** `tests/test_cli_scaffold.py` (lines 249-387)
**Apply to:** `src/ets2_realism/validate/*`, `src/ets2_realism/merge/compose.py`, `src/ets2_realism/cli/*`, `tests/test_cli_scaffold.py`
- `validate/` → zero `package`, `merge`, `normalize`, `fetch`, `publish`, `audit`, `httpx`, `openpyxl`, `cli`.
- `merge/` → zero `fetch`, `publish`, `audit`, `httpx`, `openpyxl`, `cli`.
- Every domain subpackage (`!= "cli"`) + `ets2_realism/__init__.py` → zero `cli` imports.
- Every file in `src/ets2_realism/cli/` except `audit_cmd.py` → zero `audit` imports.

### 6. Strict Typing & Module Style Conventions
**Source:** `pyproject.toml` (lines 63-77), `src/ets2_realism/fetch/pipeline.py` (lines 1-187)
**Apply to:** All new/modified `src/` and `tests/` Python files
- `from __future__ import annotations` on line 3 of every module.
- `Final[...]` for module constants; `@dataclass(frozen=True)` for internal stage records; explicit `__all__` on public facades.
- `cast(...)` for `argparse.Namespace` attribute extraction (`basedpyright --strict` + Ruff `E,F,I,UP,B,SIM,RUF`, line-length 100).

---

## No Analog Found

Files with no close existing analog in the codebase (planner should use `09-RESEARCH.md` patterns directly):

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `src/ets2_realism/cli/__main__.py` | entrypoint | request-response | No `__main__.py` exists anywhere under `src/ets2_realism/`; write minimal 5-line wrapper calling `raise SystemExit(main())` (matching `cli.py:1995-1996`, omitted by `[tool.coverage.run].omit = ["*/__main__.py"]`). |
| `tests/__init__.py` | package marker | static | `tests/` currently has no `__init__.py`; create an empty package marker (or 1-line docstring) to enable `from tests._fixtures import ...` under both `pytest` and `basedpyright --strict` without modifying `pyproject.toml`'s `pythonpath = ["src"]`. |

---

## Metadata

**Analog search scope:** `src/ets2_realism/` (all 11 subpackages + `cli.py` + `paths.py`), `tests/` (all 46 test modules), `pyproject.toml`, `.gitignore`
**Files scanned:** 16 tracked source/test/config files inspected directly (non-overlapping line ranges) + full `git ls-files` inventory
**Pattern extraction date:** 2026-12-06
