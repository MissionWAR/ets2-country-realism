---
last_mapped_commit: fc0737e7d6e48474331f16c17967ccfa76788d4d
last_mapped_at: 2026-12-13
---
# Coding Conventions

**Analysis Date:** 2026-12-13

## Naming Patterns

**Files:**
- Use lowercase `snake_case.py` for all modules under `src/ets2_realism/`, `tests/`, and `scripts/`.
- Prefix internal/helper-only modules with a leading underscore: `src/ets2_realism/cli/_common.py`, `src/ets2_realism/fetch/_html.py`, `src/ets2_realism/fetch/_parsing.py`, `src/ets2_realism/validate/_contents.py`, `src/ets2_realism/validate/_manifest.py`, and `tests/_fixtures.py`.
- Suffix CLI subcommand modules with `_cmd.py` inside `src/ets2_realism/cli/` (e.g., `audit_cmd.py`, `baseline_cmd.py`, `compose_cmd.py`, `fetch_cmd.py`, `package_cmd.py`, `publish_cmd.py`, `registry_cmd.py`, `validate_cmd.py`, `vfs_cmd.py`).
- Place Pydantic schema modules in `models.py` within each domain subpackage (`audit/models.py`, `baseline/models.py`, `fetch/models.py`, `normalize/models.py`, `registry/models.py`, `validate/models.py`) or `types.py` (`vfs/types.py`).
- Name per-country statutory law JSON files with lowercase ISO-3166 alpha-2 codes: `data/laws/countries/<iso2>.json` (e.g., `data/laws/countries/de.json`).

**Functions:**
- Use `snake_case` for all functions and methods.
- Prefix module-private helpers and CLI handler callbacks with a single leading underscore (e.g., `_handle_validate_workshop`, `_emit_validation_report`, `_write_bytes_atomic`, `_extract_input_hygiene`).
- Name CLI subcommand registration functions `register_<domain>_parser(subparsers: _SubparsersRegistrar) -> None` (e.g., `register_validate_parser` in `src/ets2_realism/cli/validate_cmd.py`).
- Name boolean predicates with `is_`, `has_`, `detect_`, or `matches_` prefixes (`is_empty_sii_stub`, `detect_3nk`, `matches_prefixes`, `_has_disallowed_backslash`).
- Name deterministic serializers `serialize_*_bytes` returning UTF-8 LF no-BOM `bytes` (`serialize_registry_json_bytes`, `serialize_snapshot_bytes`, `serialize_audit_report_bytes`, `serialize_sii_text`).

**Variables:**
- Use `snake_case` for local variables, parameters, and instance attributes.
- Use `UPPER_SNAKE_CASE` annotated with `typing.Final[...]` for module constants (e.g., `DEFAULT_TIMEOUT_SECONDS: Final[float] = 20.0`, `DEFAULT_LAWS_REL: Final[str] = "data/laws"`).
- Prefix module-private constants and compiled regexes with a leading underscore and `_RE` suffix for regexes (e.g., `_ALIAS_SLUG_RE: Final[re.Pattern[str]] = re.compile(...)`, `_RETRYABLE_STATUS_CODES: Final[frozenset[int]] = frozenset(...)`).
- Prefix unused parameters with `_` (e.g., `def _show_help(_args: argparse.Namespace) -> int:`).

**Types:**
- Use `PascalCase` for classes, Pydantic `BaseModel` subclasses, dataclasses, `Protocol` definitions, type aliases, and custom exceptions (`CountryLawRecord`, `ValidationReport`, `VfsArchive`, `SiiDiagnostic`, `HttpFetchError`).
- Represent closed string enumerations with `typing.Literal[...]` type aliases rather than `enum.Enum` (`Season = Literal["summer", "winter"]`, `RoadVehicleClass = Literal["car", "truck", "bus"]`, `ValidationSeverity = Literal["error", "warning"]`). The codebase uses zero `Enum` classes.
- Suffix custom exception classes with `Error` and subclass standard built-ins (`ValueError` for invalid format/schema/encoding, `RuntimeError` for transport/archive runtime failures).
- Use PEP 695 generic syntax (`def run_bounded_tasks[T](...) -> list[T]:` in `src/ets2_realism/fetch/http.py`) and PEP 604 unions (`Path | str`, `int | None`) everywhere.

## Code Style

**Formatting:**
- Format all Python code with `ruff format` (`ruff>=0.16`, configured in `pyproject.toml`).
- Target Python `3.12` (`target-version = "py312"`) with `line-length = 100`.
- Enforce UTF-8 without BOM and LF (`\n`) line endings across all text files (`.gitattributes` sets `* text=auto eol=lf`; SII/JSON serializers and CI workflow tests explicitly fail on BOM or CR/CRLF).
- Serialize canonical JSON with `json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"` encoded as UTF-8 (`src/ets2_realism/registry/loader.py`).

**Linting:**
- Lint with `ruff check` using rule groups `["E", "F", "I", "UP", "B", "SIM", "RUF"]` across `src/` and `tests/` (`extend-exclude = [".planning", ".agents"]` in `pyproject.toml`).
- Keep zero `# noqa` suppressions across the entire repository; fix lint issues directly instead of suppressing them.

**Static Type Checking:**
- Type-check both `src/` and `tests/` with `basedpyright` in strict mode (`typeCheckingMode = "strict"`, `pythonVersion = "3.12"` in `pyproject.toml`).
- Ship PEP 561 typing metadata via `src/ets2_realism/py.typed`.
- Include `from __future__ import annotations` at the top of every Python module (present in 90/90 `src/` modules and 55/56 `tests/` files).
- Annotate every function parameter and return type, including `-> None` on test functions and CLI registrars.
- Narrow `argparse.Namespace` attributes explicitly with `typing.cast(...)` at the top of each CLI handler (e.g., `target = cast(Path, args.target)` in `src/ets2_realism/cli/validate_cmd.py`).
- Restrict `# pyright: ignore[...]` to targeted, justified cases (only 15 occurrences in `src/`, primarily `# pyright: ignore[reportPrivateUsage]` for intra-package helper imports such as `src/ets2_realism/sii/document.py` importing `_extract_input_hygiene` from `ets2_realism.sii.hygiene`).

## Data Modeling Patterns

**Pydantic v2 (`BaseModel`):**
- Use strict, frozen Pydantic v2 models for all public domain schemas, external JSON inputs/outputs, manifests, and reports (34 modules in `src/`):
```python
class LaneSpeedOverride(BaseModel):
    """Statutory lane speed values for one ETS2 road class."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    lane_speed_class: LaneClass
    limit: int = Field(ge=0, le=200)
    urban_limit: int = Field(ge=0, le=200)
    max_limit: int | None = Field(default=None, ge=0, le=200)
    uncommon: bool | None = None
```
- Prefer `ConfigDict(strict=True, frozen=True, extra="forbid")` (69 models); use `ConfigDict(frozen=True)` (20 models) only when permissive coercion or internal VFS/diagnostic construction is intentional (e.g., `ArchiveDiagnostic` and `VfsEntryMeta` in `src/ets2_realism/vfs/types.py`).
- Enforce cross-field invariants using `@field_validator(...)` (`@classmethod`) and `@model_validator(mode="after")`, raising `ValueError` with descriptive messages (`src/ets2_realism/registry/models.py`).

**Dataclasses & Protocols:**
- Use `@dataclass(frozen=True)` or `@dataclass(frozen=True, slots=True)` for lightweight internal value objects, lexer tokens, and diagnostics where Pydantic overhead is unnecessary (`SiiDiagnostic` in `src/ets2_realism/sii/hygiene.py`, lexer spans in `src/ets2_realism/sii/lexer.py`).
- Use `typing.Protocol` (with `@runtime_checkable` when runtime checks are needed) for structural abstractions like `VfsArchive` (`src/ets2_realism/vfs/types.py`), `_SubparsersRegistrar` (`src/ets2_realism/cli/_common.py`), and `_ReadableBinaryStream`.

## Import Organization

**Order (enforced by Ruff `I`):**
1. Module docstring (`"""..."""`)
2. `from __future__ import annotations`
3. Python standard library imports (alphabetized; `collections.abc` preferred over `typing` for `Callable`, `Iterable`, `Iterator`, `Mapping`, `Sequence`)
4. Third-party library imports (`httpx`, `openpyxl`, `PIL`, `pydantic`, `pytest`)
5. First-party absolute imports (`ets2_realism.*`, `tests._fixtures`)

**Path Aliases & Import Rules:**
- Always use absolute imports (`from ets2_realism.vfs.types import ...`); do not use relative imports across subpackages.
- Respect AST-enforced architectural DAG boundaries verified in `tests/test_cli_scaffold.py::test_phase5_ast_dag_isolation_walls` and `test_paths_module_is_stdlib_only_leaf`:
  - `src/ets2_realism/paths.py` must import stdlib modules only (`sys.stdlib_module_names | {"__future__"}`) and zero relative imports.
  - `src/ets2_realism/cli/` sits strictly at the top of the DAG; no domain subpackage or `src/ets2_realism/__init__.py` may import `ets2_realism.cli`.
  - `src/ets2_realism/cli/audit_cmd.py` is the **sole** module outside `src/ets2_realism/audit/` permitted to import `ets2_realism.audit`.
  - Offline domain subpackages (`validate/`, `merge/`, `package/`, `publish/`, `normalize/`, `registry/`) must never import `httpx`, `openpyxl`, or forbidden upstream subpackages (e.g., `validate/` never imports `package`, `merge`, `normalize`, `fetch`, `publish`, or `audit`).
- Inside CLI handlers, resolve bundled resources via a deferred `import ets2_realism.cli as cli_pkg` followed by `cli_pkg.resolve_bundled_path(...)` to preserve the monkeypatch seam tested in `tests/test_cli_scaffold.py::test_cli_resolve_bundled_path_monkeypatch_seam_is_live`.

## Error Handling

**Patterns:**
- Raise typed domain exceptions or standard built-ins (`ValueError`, `FileNotFoundError`, `RuntimeError`) from library functions; never call `sys.exit()` or print inside domain modules.
- Chain wrapped exceptions explicitly with `raise ... from exc` (`src/ets2_realism/sii/hygiene.py`, `src/ets2_realism/cli/_common.py`).
- Domain custom exceptions:
  - `ValueError` subclasses: `SiiEncodingError` (`src/ets2_realism/sii/hygiene.py`), `EncryptedProfileError` (`src/ets2_realism/merge/load_order.py`), `Tier2EncodingError` (`src/ets2_realism/fetch/_html.py`), `Tier2SelectorDriftError` (`src/ets2_realism/fetch/tier2_portals.py`).
  - `RuntimeError` subclasses: `ProtectedPayloadError`, `UnsupportedCompressionError` (`src/ets2_realism/vfs/types.py`), `HttpFetchError` (`src/ets2_realism/fetch/http.py`), `Tier2RateLimitedError` (`src/ets2_realism/fetch/tier2_portals.py`).
- For structured validation and archive inspection, accumulate deduplicated diagnostics via collector objects (`ValidationCollector` in `src/ets2_realism/validate/models.py`, `DiagnosticCollector` in `src/ets2_realism/vfs/types.py`) and return immutable reports rather than aborting on the first issue. Warnings in `ValidationReport` fail hard (`ok = len(issues) == 0`).
- In CLI handlers (`src/ets2_realism/cli/*_cmd.py`), catch expected operational exceptions `(OSError, ValueError, ValidationError, ...)` at the boundary, redact any URL secrets with `redact_url_secrets(...)` when handling network errors, write `error: <context>: <exc>` to `sys.stderr` (or emit structured JSON when `--json` is passed), and return integer POSIX exit codes (`0` on success, `1` on failure):
```python
try:
    report = validate_local_zip(target, baseline_dir=resolved_baseline_dir, profile=profile)
except (OSError, ValueError, ValidationError) as exc:
    print(f"error: local ZIP validation failed: {exc}", file=sys.stderr)
    return 1
return _emit_validation_report(report, as_json=as_json)
```
- Perform atomic file writes using `tempfile.NamedTemporaryFile(..., delete=False)` in the target parent directory followed by `os.replace(tmp_path, path)` with cleanup on `BaseException` (`_write_bytes_atomic` in `src/ets2_realism/cli/_common.py`).
- Validate numeric bounds and reject `bool` where `int` is expected (`if isinstance(max_workers, bool) ...`) and non-finite floats (`math.isfinite(timeout)` in `src/ets2_realism/cli/audit_cmd.py`).

## Logging

**Framework:** None (`logging` module is intentionally unused across `src/`).

**Patterns:**
- Keep all library/domain modules (`vfs/`, `sii/`, `baseline/`, `registry/`, `normalize/`, `fetch/`, `package/`, `validate/`, `merge/`, `publish/`, `audit/`) completely silent — zero `print()` calls and zero `logging` calls.
- Emit all user-facing output strictly from `src/ets2_realism/cli/*_cmd.py` using `print(...)` to `stdout`, `print(..., file=sys.stderr)` for errors/issues, or `_emit_text_output(...)` for LF-normalized file/stdout output.
- Support `--json` on inspection, validation, audit, and build subcommands, emitting sorted, indented JSON (`json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False)`).
- Always pass error strings from HTTP/network layers through `redact_url_secrets()` (`src/ets2_realism/fetch/http.py`) so query credentials (`apikey`, `api_key`, `token`, `key`, `code`) are masked as `***`.

## Comments

**When to Comment:**
- Reserve inline comments for non-obvious invariants, protocol constraints, concurrency guarantees, or decision references (e.g., `# 30 MiB`, `# 6 concurrent requests to host-a.example must never exceed 2 in-flight`).
- Use horizontal section dividers (`# ---------------------------------------------------------------------------`) sparingly to organize long modules or test files by logical subsystem (`src/ets2_realism/paths.py`, `tests/test_validate_workshop.py`).
- Do not commit `TODO`, `FIXME`, `HACK`, or `XXX` comments (currently 0 across `src/`, `tests/`, and `scripts/`).
- Avoid `# pragma: no cover` (only 1 exists in the codebase: `src/ets2_realism/__init__.py` for the uninstalled-tree `PackageNotFoundError` version fallback).

**Docstrings:**
- Write a single-line or concise multi-line Sphinx/reST-style docstring (`"""..."""` with double-backtick inline code like `` ``ets2-realism`` ``) at the top of every module (90/90 `src/` modules have module docstrings).
- Document public classes (136/148 classes) and public functions (278/376 public functions) with imperative one-line summaries explaining contract, invariants, or raised exceptions.
- Omit redundant parameter/return boilerplate when strict type annotations already document the contract completely.

## Function Design

**Size:**
- Keep CLI handlers and validation steps cohesive by factoring repeated argument registration into `src/ets2_realism/cli/_common.py` (`add_registry_path_args`, `add_baseline_dir_arg`, `add_prices_lock_arg`, `add_author_arg`, `add_json_arg`) and splitting large validators/parsers into focused private helper modules (`validate/_manifest.py`, `validate/_contents.py`, `fetch/_html.py`, `fetch/_parsing.py`).

**Parameters:**
- Accept `Path | str` at public filesystem API boundaries and normalize immediately via `Path(...)` (`load_law_registry(laws_dir: Path | str, mappings_path: Path | str)`).
- Use keyword-only parameters (`*, ...`) for optional flags, configuration knobs, and dependency-injection seams (`transport`, `sleep_fn`, `allowed_hosts`, `max_retries`, `baseline_dir`, `explicit`, `as_json`):
```python
def read_stream_bounded(
    stream: _ReadableBinaryStream,
    max_bytes: int,
    *,
    chunk_size: int = DEFAULT_STREAM_CHUNK_BYTES,
    error_message: str | None = None,
) -> bytes:
```
- Inject `httpx.BaseTransport` / `httpx.Client` and `sleep_fn: Callable[[float], None]` as keyword-only parameters in HTTP fetchers so tests remain 100% deterministic and offline without monkeypatching `time.sleep` or sockets.

**Return Values:**
- Return immutable models (`BaseModel` with `frozen=True`), frozen dataclasses, or explicit `list[...]` / `tuple[...]` copies (never expose internal mutable lists/sets from collectors — e.g., `return list(self._items)` in `DiagnosticCollector.items` and `ValidationCollector.items`).
- Return `int` exit codes (`0` or `1`) from `main()` and every CLI handler function (`CommandHandler = Callable[[argparse.Namespace], int]`).
- Keep execution strictly synchronous across the entire codebase (`async def` is not used); use bounded `ThreadPoolExecutor` via `run_bounded_tasks()` (`src/ets2_realism/fetch/http.py`) with per-host `BoundedSemaphore` capping for concurrent I/O.

## Module Design

**Exports:**
- Define an explicit, sorted `__all__` in every subpackage `__init__.py` (all 13 `__init__.py` files under `src/ets2_realism/` define `__all__`), in `src/ets2_realism/paths.py`, and in every `cli/*_cmd.py` module (exporting only `register_<domain>_parser`).
- Sort `__all__` entries in Ruff `RUF022` order (constants first, then classes/types, then functions, alphabetically within each group).

**Barrel Files:**
- Use every subpackage `__init__.py` (`audit/`, `baseline/`, `cli/`, `fetch/`, `merge/`, `normalize/`, `package/`, `publish/`, `registry/`, `sii/`, `validate/`, `vfs/`) as a clean public barrel re-exporting that subpackage's public API.
- Import across subpackages from the barrel (`from ets2_realism.validate import validate_workshop_package`) or from explicit public schema submodules (`from ets2_realism.baseline.models import CountriesBaseline`), never from private `_*` modules of another subpackage.

## Clean-Room & SCS Modding Conventions

- Never commit raw `.sii`/`.sui` game files under `data/` (enforced by `validate_law_registry` and `tests/test_baseline_contracts.py::test_no_raw_scs_files_committed_under_data`).
- Never introduce license-taint markers (`CC BY-SA`, `ODbL`, `OpenStreetMap`, `osm-legal-default-speeds`, `GlobalPetrolPrices`, `CC BY-NC-ND`, `MyLPG`, `IEA`) into `data/`, `state/`, changelogs, snapshots, or mod outputs (`ets2-realism audit taint` and `ETS2R-INV-LICENSE-TAINT`).
- Never introduce GPL/LGPL/AGPL dependencies into `pyproject.toml` or `uv.lock` (audited by `tests/test_cli_scaffold.py::test_zero_gpl_dependencies_in_lockfile_and_metadata`).
- Enforce SCS SII/SUI formatting rules in generated mod files (`src/ets2_realism/sii/hygiene.py`): UTF-8 without BOM, LF line endings, `@include` strictly at column 0, POSIX `/` path separators with no `..` traversal, and `[a-z0-9_]{1,12}` dot-separated unit name segments.
- Pin all GitHub Actions `uses:` references to 40-character commit SHAs, avoid `${{ ... }}` interpolation inside `run:` blocks, and keep zero inline Python heredocs or `python -c` scripts in `.github/workflows/*.yml` (enforced by `tests/test_cli_scaffold.py` and `tests/test_publish_workflow.py`).

---

*Convention analysis: 2026-12-13*
