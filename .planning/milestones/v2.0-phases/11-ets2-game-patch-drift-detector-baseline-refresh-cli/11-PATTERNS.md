# Phase 11: ETS2 Game-Patch Drift Detector & Baseline Refresh CLI - Pattern Map

**Mapped:** 2026-12-13
**Files analyzed:** 10
**Analogs found:** 10 / 10

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/ets2_realism/baseline/extractor.py` *(modify)* | service / extractor | file-I/O (HashFS v2 archive probing + guards) | `src/ets2_realism/baseline/extractor.py` + `src/ets2_realism/vfs/hashfs.py` | exact |
| `src/ets2_realism/baseline/diff.py` *(new)* | service / domain-module | file-I/O + transform (pure bundle load, 6-domain diff, Markdown render) | `src/ets2_realism/audit/models.py` + `src/ets2_realism/audit/osm_speeds.py` + `tests/test_baseline_contracts.py` | role-match |
| `src/ets2_realism/baseline/refresh.py` *(new)* | service / domain-module | file-I/O (atomic sibling staging + callback verification) | `src/ets2_realism/normalize/lockfile.py` + `src/ets2_realism/baseline/extractor.py` | role-match |
| `src/ets2_realism/baseline/__init__.py` *(modify)* | facade / barrel | module re-export | `src/ets2_realism/baseline/__init__.py` | exact |
| `src/ets2_realism/validate/invariants.py` *(modify)* | validator / service | transform (baseline-driven invariant checks) | `src/ets2_realism/validate/invariants.py` | exact |
| `src/ets2_realism/validate/__init__.py` *(modify)* | facade / barrel | module re-export | `src/ets2_realism/validate/__init__.py` | exact |
| `src/ets2_realism/cli/baseline_cmd.py` *(modify)* | controller / CLI handler | request-response (CLI orchestration, readiness checklist, `--verify-build` callback) | `src/ets2_realism/cli/audit_cmd.py` + `src/ets2_realism/cli/registry_cmd.py` + `src/ets2_realism/cli/baseline_cmd.py` | exact |
| `docs/CLI_REFERENCE.md` *(modify)* | documentation / contract | static CLI specification | `docs/CLI_REFERENCE.md` (`baseline extract` & `audit osm-speeds` sections) | exact |
| `tests/test_baseline_diff_refresh.py` *(new)* | test | unit + CLI integration + synthetic HashFS v2 fixtures | `tests/test_baseline_extractor.py` + `tests/test_vfs_archives.py` + `tests/test_baseline_contracts.py` | exact |
| `tests/test_cli_scaffold.py` *(modify)* | test | AST static analysis + CLI seam verification | `tests/test_cli_scaffold.py` | exact |

## Pattern Assignments

### `src/ets2_realism/baseline/extractor.py` (service / extractor, file-I/O)

**Analogs:** `src/ets2_realism/baseline/extractor.py` (in-place extension), `src/ets2_realism/vfs/hashfs.py` (diagnostic/stub error handling), `src/ets2_realism/paths.py` (`importlib.resources` package root checks)

**Imports & module header pattern** (`src/ets2_realism/baseline/extractor.py` lines 1-58):
```python
"""Deterministic clean-room ETS2 baseline extraction, writing, and verification."""

from __future__ import annotations

import contextlib
import hashlib
import json
from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel

from ets2_realism.baseline.models import (
    BaselineBundle,
    ...
)
from ets2_realism.paths import (
    find_repo_root,
    format_missing_dir_hint,
    resolve_game_dir,
)
from ets2_realism.vfs import (
    HashFsV2Archive,
    VfsArchive,
    VfsLayer,
    VfsStack,
    normalize_vfs_path,
    open_archive,
)
from ets2_realism.vfs.hashfs import DEFAULT_SEEDED_PREFIXES
```
- Add `importlib.resources`, `ConfigDict`, `Field`, `ProtectedArchiveStub`, `ProtectedPayloadError`, `UnsupportedCompressionError` (all strictly within bottom-of-DAG `paths` + `vfs` + `sii` + stdlib + `pydantic`).
- Keep `__all__` sorted per `RUF022` (lines 52-58): add `"DLC_PROBE_SEEDED_PREFIXES"`, `"DlcArchiveProbe"`, `"assert_safe_baseline_out_dir"`, `"probe_dlc_archives"`.

**Existing DLC archive audit pattern to upgrade** (`src/ets2_realism/baseline/extractor.py` lines 127-162):
```python
def _is_dlc_country_path(vfs_path: str) -> bool:
    norm = normalize_vfs_path(vfs_path)
    if norm.startswith("base/"):
        norm = norm[len("base/") :]
    return norm == "def/country.sii" or norm.startswith(("def/country.", "def/country/"))


def _open_archive_ctx(
    path: Path,
    *,
    seeded_prefixes: Sequence[str] = DEFAULT_SEEDED_PREFIXES,
) -> contextlib.AbstractContextManager[VfsArchive]:
    return contextlib.closing(open_archive(path, seeded_prefixes=seeded_prefixes))


def _audit_dlc_archives(game_dir: Path) -> dict[str, int]:
    audit: dict[str, int] = {}
    for dlc_path in sorted(game_dir.glob("dlc_*.scs"), key=lambda p: p.name):
        ...
```
- Derive `_audit_dlc_archives(game_dir)` from `probe_dlc_archives(game_dir)` using `probe.legacy_country_audit_count` so committed `manifest.json` (`dlc_country_audit: dict[str, int]`) remains 100% byte-compatible.

**Fatal `ProtectedArchiveStub` & `unsupported_compression` inspection pattern** (`src/ets2_realism/vfs/hashfs.py` lines 615-646, 686-700):
```python
# In HashFsV2Archive._read_tables (lines 620-625):
compression = "unknown"
self._diag.add(
    "unsupported_compression",
    f"hash:{entry_hash:016x}",
    f"Unsupported HashFS v2 compression nibble {comp_nibble}",
)
# Benign metadata diagnostic to IGNORE (lines 642-646):
self._diag.add(
    "unsupported_metadata",
    f"hash:{entry_hash:016x}",
    f"Skipped entry with non-0x80/0x81 metadata kind(s): {kinds_text}",
)
# ProtectedArchiveStub (lines 686-700):
# open_archive() returns ProtectedArchiveStub instead of raising; list_paths() returns [].
```
- In `probe_dlc_archives()`, inspect `isinstance(dlc_arc, ProtectedArchiveStub)` and `dlc_arc.diagnostics` immediately after `open_archive()` AND after `list_paths()`: raise `UnsupportedCompressionError` on `diag.kind == "unsupported_compression"`, raise `ProtectedPayloadError` on `ProtectedArchiveStub` or `diag.kind in {"aem_protected", "encrypted_zip", "three_nk_obfuscated"}`, raise `ValueError` on `diag.kind == "corrupt_archive"`, and ignore `diag.kind == "unsupported_metadata"`.

**Raw-cache guard to widen from `repo_root / "data"` to `repo_root`** (`src/ets2_realism/baseline/extractor.py` lines 216-225):
```python
    cache_root: Path | None = Path(raw_cache_dir) if raw_cache_dir is not None else None
    if cache_root is not None:
        repo_root = find_repo_root()
        if repo_root is not None:
            repo_data_dir = (repo_root / "data").resolve()
            if cache_root.resolve().is_relative_to(repo_data_dir):
                raise ValueError(
                    f"raw_cache_dir must not be inside repo data directory: {cache_root}"
                )
```
- Widen `repo_data_dir` -> `resolved_repo_root = repo_root.resolve()` and keep `"raw_cache_dir"` in the `ValueError` message so `tests/test_baseline_extractor.py:836` (`pytest.raises(ValueError, match="raw_cache_dir")`) stays green.

**Write guard hook point** (`src/ets2_realism/baseline/extractor.py` lines 470-481):
```python
def write_baseline_bundle(bundle: BaselineBundle, out_dir: Path | str) -> dict[str, Path]:
    """Write deterministic clean-room JSON baseline files with UTF-8 no-BOM LF."""
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    ...
```
- Call `target_dir = assert_safe_baseline_out_dir(out_dir)` at the top of `write_baseline_bundle()` (before `mkdir`).
- Copy `_BUNDLED_DATA_PACKAGE` / `importlib.resources.files("_ets2_realism_data")` containment pattern from `src/ets2_realism/paths.py` lines 144-165.

---

### `src/ets2_realism/baseline/diff.py` (service / domain-module, file-I/O + transform)

**Analogs:** `src/ets2_realism/audit/models.py` (strict frozen Pydantic v2 finding/report schemas), `src/ets2_realism/audit/osm_speeds.py` (deterministic Markdown table rendering), `tests/test_baseline_contracts.py` (loading all 5 baseline JSON files into `BaselineBundle`)

**Strict frozen Pydantic model pattern** (`src/ets2_realism/audit/models.py` lines 10-18, 56-73, 119-137):
```python
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

VehicleSpeedClass = Literal["car", "truck", "bus"]
...

class SpeedDriftFinding(BaseModel):
    """Single speed-limit comparison discrepancy between data/laws/ and OSM default rules."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")
    ...
```
- Use `Literal[...]` for `DriftSeverity = Literal["BREAKING", "ACTION_REQUIRED", "INFO"]` and `DriftDomain = Literal["version", "countries", "speed_limits", "fuel_boards", "locales", "dlc_archives"]` (zero `Enum` classes).
- Every model (`DriftFinding`, `BaselineDiffSummary`, `BaselineDiffReport`) uses `model_config = ConfigDict(strict=True, frozen=True, extra="forbid")`.

**Bundle loading pattern** (`tests/test_baseline_contracts.py` lines 58-80 + `src/ets2_realism/normalize/lockfile.py` lines 100-109):
```python
# Validate UTF-8 no-BOM LF before parsing (from lockfile.py lines 102-109):
if not path.is_file():
    raise FileNotFoundError(f"Prices lockfile does not exist: {path}")
raw = path.read_bytes()
if raw.startswith(b"\xef\xbb\xbf"):
    raise ValueError(f"Prices lockfile must not contain a UTF-8 BOM: {path}")
if b"\r" in raw:
    raise ValueError(f"Prices lockfile must use LF line endings only: {path}")
return PricesLockfile.model_validate_json(raw.decode("utf-8"))

# Load all 5 models into BaselineBundle (from test_baseline_contracts.py lines 58-80):
manifest = BaselineManifest.model_validate_json((baseline_dir / "manifest.json").read_text("utf-8"))
countries = CountriesBaseline.model_validate_json((baseline_dir / "countries.json").read_text("utf-8"))
speed_limits = SpeedLimitsBaseline.model_validate_json((baseline_dir / "speed_limits.json").read_text("utf-8"))
fuel_boards = FuelBoardsBaseline.model_validate_json((baseline_dir / "fuel_boards.json").read_text("utf-8"))
locales = LocalesBaseline.model_validate_json((baseline_dir / "locales.json").read_text("utf-8"))
return BaselineBundle(manifest=manifest, countries=countries, speed_limits=speed_limits, fuel_boards=fuel_boards, locales=locales)
```
- In `load_baseline_bundle(baseline_dir: Path | str) -> BaselineBundle`, validate directory existence, reject BOM/CRLF if desired or enforce clean UTF-8 decoding, verify required 5 JSON files exist, and return `BaselineBundle`.

**Deterministic Markdown table rendering pattern** (`src/ets2_realism/audit/osm_speeds.py` lines 586-643 & `src/ets2_realism/audit/workflow_summary.py` lines 50-75):
```python
    lines: list[str] = [
        "# ...",
        "",
        f"- **Generated At:** `{...}`",  # Note: Phase 11 omits volatile timestamps for determinism!
        ...,
        "",
        "## Section",
        "",
    ]
    if not items:
        lines.append("None.")
    else:
        lines.extend(
            [
                "| Severity | Domain | Target | Detail |",
                "|----------|--------|--------|--------|",
            ]
        )
        for item in items:
            lines.append(f"| `{item.severity}` | `{item.domain}` | ...")
    return "\n".join(lines) + "\n"
```
- Note: Do **not** include volatile timestamps or host-specific paths in `BaselineDiffReport` or `render_baseline_diff_markdown()`.
- Enforce DAG wall: `baseline/diff.py` may ONLY import stdlib, `pydantic`, `ets2_realism.baseline.models`, `ets2_realism.baseline.extractor` (`DlcArchiveProbe`), and `ets2_realism.sii.speed_limits`. Zero imports from `normalize/`, `registry/`, `package/`, `validate/`, `cli/`, `audit/`. Zero `print()` or `logging`.

---

### `src/ets2_realism/baseline/refresh.py` (service / domain-module, file-I/O)

**Analogs:** `src/ets2_realism/normalize/lockfile.py` (atomic temp write + `os.replace()` + cleanup), `src/ets2_realism/baseline/extractor.py` (`_bundle_all_file_bytes`, `verify_baseline_bundle`, `_PAYLOAD_FILENAMES`), `src/ets2_realism/paths.py` (`find_repo_root`, `DEFAULT_BASELINE_REL`)

**Atomic temp-write & `os.replace()` cleanup pattern** (`src/ets2_realism/normalize/lockfile.py` lines 112-133):
```python
def write_prices_lockfile(lockfile: PricesLockfile, path: Path) -> bytes:
    """Atomically write ``PricesLockfile`` deterministically to ``path`` and return bytes."""
    raw = serialize_lockfile_bytes(lockfile)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(raw)
        os.replace(tmp_path, path)
    except BaseException:
        if tmp_path is not None:
            with contextlib.suppress(OSError):
                tmp_path.unlink()
        raise
    return raw
```
- Adapt for multi-file bundle commit (D-09):
  - Create sibling staging dir with `tempfile.mkdtemp(dir=staging_parent, prefix=".ets2r-baseline-stage-")` (`staging_parent = None` for `dry_run`, `staging_parent = target.parent` for commit; ensure `target.parent.mkdir(parents=True, exist_ok=True)` before `mkdtemp` for fresh explicit `--out-dir`).
  - Write all 5 deterministic bytes via `_bundle_all_file_bytes(new_bundle)` into `staging_dir`.
  - Run pre-commit `verify_baseline_bundle(new_bundle, staging_dir)`.
  - Run optional `verify_build_fn: Callable[[Path], None] | None` against `staging_dir` BEFORE touching `target`.
  - Swap the 4 `_PAYLOAD_FILENAMES` first via `os.replace(staging_dir / name, target / name)`, then `os.replace(staging_dir / "manifest.json", target / "manifest.json")` LAST.
  - Run post-commit `verify_baseline_bundle(new_bundle, target)`.
  - Clean up `staging_dir` unconditionally in `finally: shutil.rmtree(staging_dir, ignore_errors=True)`.

**Safe default `--out-dir` resolution pattern** (`src/ets2_realism/paths.py` lines 23, 97-112):
```python
DEFAULT_BASELINE_REL: Final[str] = "data/baselines/ets2_1.62_def"
...
def resolve_refresh_out_dir(out_dir: Path | str | None = None) -> Path:
    if out_dir is None:
        repo_root = find_repo_root()
        if repo_root is None:
            raise ValueError(
                "Cannot resolve default baseline refresh target outside an "
                "ets2-country-realism checkout; pass an explicit --out-dir outside site-packages."
            )
        target = repo_root / DEFAULT_BASELINE_REL
    else:
        target = Path(out_dir)
    return assert_safe_baseline_out_dir(target)
```
- Never call `resolve_bundled_path(DEFAULT_BASELINE_REL)` here — that resolves into read-only `_ets2_realism_data` when installed as a wheel.
- Enforce DAG wall: `baseline/refresh.py` must NEVER import `package/`, `validate/`, `registry/`, `normalize/`, or `cli/`. Accept `verify_build_fn: Callable[[Path], None] | None = None` instead.

---

### `src/ets2_realism/baseline/__init__.py` (facade / barrel)

**Analog:** `src/ets2_realism/baseline/__init__.py` (lines 1-43)

**Barrel re-export & `RUF022` `__all__` sorting pattern** (`src/ets2_realism/baseline/__init__.py` lines 5-43):
```python
from ets2_realism.baseline.diff import (
    BaselineDiffReport,
    DriftDomain,
    DriftFinding,
    DriftSeverity,
    diff_baseline_bundles,
    load_baseline_bundle,
    render_baseline_diff_markdown,
)
from ets2_realism.baseline.extractor import (
    DLC_PROBE_SEEDED_PREFIXES,
    EXTRACTOR_SCHEMA_VERSION,
    DlcArchiveProbe,
    assert_safe_baseline_out_dir,
    extract_baseline,
    probe_dlc_archives,
    resolve_game_dir,
    verify_baseline_bundle,
    write_baseline_bundle,
)
from ets2_realism.baseline.refresh import (
    BaselineRefreshResult,
    RefreshStatus,
    refresh_baseline_bundle,
    resolve_refresh_out_dir,
)
```
- Follow `RUF022` sort order inside `__all__`: `ALL_CAPS` constants alphabetically first, then `PascalCase` classes/types alphabetically, then `snake_case` functions alphabetically.

---

### `src/ets2_realism/validate/invariants.py` (validator / service, transform)

**Analog:** `src/ets2_realism/validate/invariants.py` (lines 171-275, 850-860, 1085-1094)

**Baseline parity & non-downgrade floor replacement pattern** (`src/ets2_realism/validate/invariants.py` lines 171-274):
```python
# CURRENT (lines 171-192) — replace hardcoded `slug == "uk"` with pure baseline parity:
    expected_imperial = slug == "uk"
    if candidate.imperial_units != baseline.imperial_units or (
        bool(candidate.imperial_units) != expected_imperial
    ):
        collector.error(
            "ETS2R-INV-IDENTITY",
            sui_path,
            f"imperial_units mismatch for {slug!r}: got {candidate.imperial_units!r}, "
            f"expected {baseline.imperial_units!r}",
        )

    expected_leftside = slug == "uk"
    if candidate.leftside_traffic != baseline.leftside_traffic or (
        bool(candidate.leftside_traffic) != expected_leftside
    ):
        collector.error(
            "ETS2R-INV-LEFTSIDE",
            sui_path,
            f"leftside_traffic violation for {slug!r}: got {candidate.leftside_traffic!r}, "
            f"expected {baseline.leftside_traffic!r}",
        )
```
- Replace lines 171-192 with direct `candidate.imperial_units != baseline.imperial_units` (`ETS2R-INV-IDENTITY`) and `candidate.leftside_traffic != baseline.leftside_traffic` (`ETS2R-INV-LEFTSIDE`).
- Replace exact equality on line 246 (`if slug == "iceland" and cand_axles != _ICELAND_AXLES:`) AND ProMods line 1085-1088 (`model.mass_limit_per_axle_count[: len(_ICELAND_AXLES)] != _ICELAND_AXLES`) with non-downgrade 5-axle 60t floor:
  ```python
  if slug == "iceland" and (
      len(cand_axles) < len(_ICELAND_AXLES)
      or any(cand_axles[idx] < floor for idx, floor in enumerate(_ICELAND_AXLES))
  ):
  ```
- Replace `"from 1.62 baseline"` (lines 202, 216) -> `"from baseline"`, and `"(not in 1.62 12-key locales.json whitelist)"` (lines 273, 858) -> `"(not in baseline locales.json whitelist)"`.

---

### `src/ets2_realism/validate/__init__.py` (facade / barrel)

**Analog:** `src/ets2_realism/validate/__init__.py` (lines 22-61)

**Public re-export pattern** (`src/ets2_realism/validate/__init__.py` lines 22-46):
```python
from ets2_realism.validate.workshop import (
    ALLOWED_MANIFEST_ATTRS,
    ALLOWED_SCS_ASSET_EXTENSIONS,
    EXPECTED_CORE_COUNTRY_SLUGS,
    FORBIDDEN_EXTENSIONS,
    ...
)

__all__ = [
    "ALLOWED_MANIFEST_ATTRS",
    "ALLOWED_SCS_ASSET_EXTENSIONS",
    "EXPECTED_CORE_COUNTRY_SLUGS",
    "FORBIDDEN_EXTENSIONS",
    ...
]
```
- `EXPECTED_CORE_COUNTRY_SLUGS` is already imported and exported by `validate/workshop.py:45`; adding it to `validate/__init__.py` in `RUF022` order exposes `from ets2_realism.validate import EXPECTED_CORE_COUNTRY_SLUGS` cleanly for `cli/baseline_cmd.py`.

---

### `src/ets2_realism/cli/baseline_cmd.py` (controller / CLI handler, request-response)

**Analogs:** `src/ets2_realism/cli/audit_cmd.py` (`--json`, `--out-md` atomic write, `--fail-on-drift`, exit codes), `src/ets2_realism/cli/registry_cmd.py` (`cli_pkg.resolve_bundled_path` + `cli_pkg.validate_law_registry` monkeypatch seam), `src/ets2_realism/cli/baseline_cmd.py` (existing `baseline extract` handler & parser registration), `src/ets2_realism/normalize/totem_catalog.py` (`classify_fuel_board`)

**CLI handler, monkeypatch seam & error handling pattern** (`src/ets2_realism/cli/audit_cmd.py` lines 43-106 & `src/ets2_realism/cli/registry_cmd.py` lines 41-95):
```python
def _handle_registry_validate(args: argparse.Namespace) -> int:
    laws_dir = cast(Path | None, args.laws_dir)
    mappings_path = cast(Path | None, args.mappings)
    baseline_dir = cast(Path | None, args.baseline_dir)
    as_json = cast(bool, args.json)

    try:
        import ets2_realism.cli as cli_pkg

        resolved_laws_dir = cli_pkg.resolve_bundled_path(DEFAULT_LAWS_REL, explicit=laws_dir)
        resolved_mappings_path = cli_pkg.resolve_bundled_path(
            DEFAULT_MAPPINGS_REL, explicit=mappings_path
        )
        resolved_baseline_dir = cli_pkg.resolve_bundled_path(
            DEFAULT_BASELINE_REL, explicit=baseline_dir
        )
        issues = cli_pkg.validate_law_registry(
            resolved_laws_dir,
            resolved_mappings_path,
            resolved_baseline_dir,
        )
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: ... failed: {exc}", file=sys.stderr)
        return 1
```
- **Critical monkeypatch seam:** Always import `import ets2_realism.cli as cli_pkg` inside handlers and call `cli_pkg.resolve_bundled_path(...)` and `cli_pkg.validate_law_registry(...)` (never bare `resolve_bundled_path(...)` from `paths.py`), matching `tests/test_cli_scaffold.py:173-260`.
- **Exception tuple for archive + schema ops** (`src/ets2_realism/cli/baseline_cmd.py` lines 60-67 & `audit_cmd.py` lines 121-129):
  ```python
  except (
      OSError,
      ValueError,
      ValidationError,
      ProtectedPayloadError,
      UnsupportedCompressionError,
  ) as exc:
      print(f"error: ...: {exc}", file=sys.stderr)
      return 1
  ```
- **Atomic `--markdown` output & `--json` printing pattern** (`src/ets2_realism/cli/audit_cmd.py` lines 84-96):
  ```python
  if markdown_path is not None:
      md_text = render_baseline_diff_markdown(diff_report, readiness=readiness_report)
      _write_bytes_atomic(markdown_path, md_text.encode("utf-8"))

  if as_json:
      payload: object = ...
      print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
  ```
- **Per-board exhaustive totem audit pattern** (`src/ets2_realism/normalize/totem_catalog.py` lines 70-125):
  - Unlike `classify_all_fuel_boards()` (which stops at the first `ValueError`), iterate `sorted(candidate.fuel_boards.boards, key=lambda b: b.board_name)`, check `board.board_name in excluded_set`, and call `classify_fuel_board(board)` inside `try/except ValueError` so **all** unmapped boards (e.g. `gas_ie_hvo`) and spacer anomalies are collected in one deterministic checklist.
- **Exit code contract for `baseline diff` (D-05, D-08):**
  - Return `1` if both `--game-dir` and `--candidate-baseline-dir` are passed, or on any runtime/I/O/archive/validation exception.
  - Return `2` when `--fail-on-drift` is set and `(breaking_count > 0 or action_required_count > 0 or (check_registry and readiness_issue_count > 0))`.
  - Return `0` when clean or `INFO`-only drift.
- **Subparser registration pattern** (`src/ets2_realism/cli/baseline_cmd.py` lines 80-119 + `src/ets2_realism/cli/_common.py` lines 83-141):
  - Reuse `add_baseline_dir_arg()` and `add_json_arg()` from `ets2_realism.cli._common`.
  - Register `diff` and `refresh` under `baseline_subparsers` alongside existing `extract`.
  - Omit `--raw-cache-dir` from `baseline refresh` (D-10).

---

### `docs/CLI_REFERENCE.md` (documentation / contract)

**Analog:** `docs/CLI_REFERENCE.md` (lines 13-15, 88-104, 150-183) + `tests/test_docs_sync.py` (lines 290-333)

**Mandatory parser-sync contract** (`tests/test_docs_sync.py` lines 316-332):
```python
    assert set(doc_leaves) == set(live_leaves), (
        f"Leaf command mismatch between docs/CLI_REFERENCE.md and build_parser(): ..."
    )
    toc_section = top_sections["Table of Contents"]
    missing_items: list[str] = []
    for cmd_name, flags in sorted(live_leaves.items()):
        if f"`{cmd_name}`" not in toc_section:
            missing_items.append(f"TOC missing leaf command {cmd_name!r}")
        section_body = doc_leaves[cmd_name]
        for flag in flags:
            if f"`{flag}`" not in section_body:
                missing_items.append(f"{cmd_name}: missing option flag {flag!r}")
```
- Update 4 sections in `docs/CLI_REFERENCE.md` in the same commit as `cli/baseline_cmd.py`:
  1. **Table of Contents** (lines 13-14): add `- [\`baseline diff\`](#baseline-diff)` and `- [\`baseline refresh\`](#baseline-refresh)`.
  2. **Exit Codes** (lines 90-95): document exit code `2` also used by `baseline diff --fail-on-drift` for actionable drift (`BREAKING` / `ACTION_REQUIRED` / `--check-registry` issues).
  3. **Command Overview** (line 103): update `baseline` row subcommands to `` `extract`, `diff`, `refresh` ``.
  4. **`## \`baseline\`` section** (lines 150-183): add `### \`baseline diff\`` and `### \`baseline refresh\`` sections listing **every** registered `--flag` in backticks, matching the table + exit behavior + examples layout of `### \`baseline extract\``. Keep UTF-8 no-BOM LF and zero local drive paths (`D:\`, etc.).

---

### `tests/test_baseline_diff_refresh.py` (test, unit + CLI integration + synthetic HashFS v2 fixtures)

**Analogs:** `tests/test_baseline_extractor.py` (HashFS v2 synthetic ETS2 install builder + CLI `main()` invocation + `raw_cache_dir` guard test), `tests/test_vfs_archives.py` (custom `comp_nibble` HashFS v2 builder for `UnsupportedCompressionError`), `tests/test_baseline_contracts.py` (`@pytest.mark.local_ets2` skip guard)

**Synthetic HashFS v2 archive builder pattern** (`tests/test_baseline_extractor.py` lines 34-154 & `tests/test_vfs_archives.py` lines 98-167):
```python
def _encode_v2_dir_listing(items: list[str]) -> bytes:
    encoded = [item.encode("utf-8") for item in items]
    header = struct.pack("<I", len(encoded))
    lengths = bytes(len(e) for e in encoded)
    return header + lengths + b"".join(encoded)


def _build_hashfs_v2(
    dest: pathlib.Path,
    files: dict[str, bytes],
    *,
    dirs: dict[str, list[str]],
    compress: bool = True,
) -> pathlib.Path:
    ...
```
- Extend with an optional `comp_nibbles: dict[str, int] | None = None` (from `tests/test_vfs_archives.py:142-161`) to build a synthetic `dlc_future_zstd.scs` with `comp_nibble=2` (`UnsupportedCompressionError`), plus `b"AEM!" + b"\x00" * 64` for `ProtectedPayloadError`.
- Build a **stripped-root** HashFS v2 `dlc_ireland.scs` by **omitting `""` from `dirs`** and seeding only `"def/country"`, `"def/sign/board"`, `"locale"` (mirroring how `locale.scs` is built in `tests/test_baseline_extractor.py`).

**Opt-in `@pytest.mark.local_ets2` smoke test pattern** (`tests/test_baseline_contracts.py` lines 48-55):
```python
def _has_local_ets2() -> bool:
    game_dir = resolve_game_dir()
    return (
        game_dir.is_dir()
        and (game_dir / "version.scs").is_file()
        and (game_dir / "def.scs").is_file()
        and (game_dir / "locale.scs").is_file()
    )

@pytest.mark.local_ets2
@pytest.mark.skipif(not _has_local_ets2(), reason="Local ETS2 archives not available")
def test_local_ets2_baseline_diff_smoke() -> None:
    ...
```

**CLI & guard assertion pattern** (`tests/test_baseline_extractor.py` lines 816-838):
```python
    repo_data_cache = (
        pathlib.Path(__file__).resolve().parent.parent / "data" / "forbidden_raw_cache"
    )
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError, match="raw_cache_dir"):
        extract_baseline(install_dir, raw_cache_dir=repo_data_cache)
```
- Test `raw_cache_dir` at repo root / `src/` / `state/` (not just `data/`), plus `assert_safe_baseline_out_dir()` against `tmp_path / "site-packages" / "bl"`, `tmp_path / "_ets2_realism_data" / "bl"`, and `Path(ets2_realism.__file__).parent / "bl"` for both `baseline extract` and `baseline refresh`.

---

### `tests/test_cli_scaffold.py` (test, AST static analysis + CLI seam)

**Analog:** `tests/test_cli_scaffold.py` (lines 173-260, 659-692)

**AST DAG isolation wall pattern** (`tests/test_cli_scaffold.py` lines 671-691):
```python
    # 1. All 6 offline domain AST DAG walls.
    wall_specs: dict[str, frozenset[str]] = {
        "baseline": frozenset(
            {"normalize", "registry", "fetch", "package", "validate", "merge", "publish", "audit"}
        ),
        "validate": frozenset({"package", "merge", "normalize", "fetch", "publish", "audit"}),
        "merge": frozenset({"fetch", "publish", "audit"}),
        "package": frozenset({"fetch", "merge", "validate", "publish", "audit"}),
        "publish": frozenset({"fetch", "merge", "audit"}),
        "normalize": frozenset(
            {"fetch", "registry", "package", "validate", "merge", "publish", "audit"}
        ),
        "registry": frozenset({"fetch", "package", "validate", "merge", "publish", "audit"}),
    }
```
- Note: Section 4 of `test_phase5_ast_dag_isolation_walls` (lines 740-749) already enforces zero `cli` imports across all discovered subpackages, and Section 3 (lines 718-727) already enforces zero `audit` imports. Adding `"baseline"` to `wall_specs` permanently locks zero upward imports (`normalize`, `registry`, `fetch`, `package`, `validate`, `merge`, `publish`, `audit`) inside `src/ets2_realism/baseline/`.

**`cli_pkg.resolve_bundled_path` monkeypatch seam extension** (`tests/test_cli_scaffold.py` lines 252-260):
```python
    # 6. baseline diff resolves baseline via cli_pkg.resolve_bundled_path.
    calls.clear()
    stop_on = {DEFAULT_BASELINE_REL}
    exit_code = main(["baseline", "diff", "--candidate-baseline-dir", "nonexistent-candidate"])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert calls == [(DEFAULT_BASELINE_REL, None)]
    assert f"sentinel-resolve-seam:{DEFAULT_BASELINE_REL}" in captured.err
```

## Shared Patterns

### Strict Frozen Pydantic v2 Models & `Literal` Types
**Source:** `src/ets2_realism/audit/models.py` (lines 10-18) & `src/ets2_realism/normalize/totem_catalog.py` (lines 58-68)
**Apply to:** `src/ets2_realism/baseline/extractor.py` (`DlcArchiveProbe`), `src/ets2_realism/baseline/diff.py` (`DriftFinding`, `BaselineDiffReport`), `src/ets2_realism/baseline/refresh.py` (`BaselineRefreshResult`), `src/ets2_realism/cli/baseline_cmd.py` (readiness checklist DTOs if modeled)
```python
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

DriftSeverity = Literal["BREAKING", "ACTION_REQUIRED", "INFO"]

class ExampleModel(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")
```
- Zero `enum.Enum` classes; zero `print()` or `logging` inside domain modules (`baseline/`, `validate/`).

### Deterministic Canonical UTF-8 No-BOM LF JSON Serialization
**Source:** `src/ets2_realism/baseline/extractor.py` (lines 165-169) & `src/ets2_realism/cli/audit_cmd.py` (lines 93-95)
**Apply to:** `src/ets2_realism/baseline/diff.py`, `src/ets2_realism/baseline/refresh.py`, `src/ets2_realism/cli/baseline_cmd.py`
```python
def _serialize_model_bytes(model: BaseModel) -> bytes:
    payload: object = model.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")
```

### Atomic Single-File & Multi-File Writes on Windows
**Source:** `src/ets2_realism/cli/_common.py` (lines 46-65) & `src/ets2_realism/normalize/lockfile.py` (lines 112-133)
**Apply to:** `src/ets2_realism/cli/baseline_cmd.py` (`--markdown PATH` via `_write_bytes_atomic`) & `src/ets2_realism/baseline/refresh.py` (sibling `tempfile.mkdtemp(dir=target.parent)` + per-file `os.replace()` with `manifest.json` last + `finally: shutil.rmtree()`)
```python
from ets2_realism.cli._common import _write_bytes_atomic

_write_bytes_atomic(markdown_path, md_text.encode("utf-8"))
```

### CLI `cli_pkg.resolve_bundled_path` & `cli_pkg.validate_law_registry` Monkeypatch Seam
**Source:** `src/ets2_realism/cli/__init__.py` (lines 21-22, 72-79) & `src/ets2_realism/cli/registry_cmd.py` (lines 48-61)
**Apply to:** `src/ets2_realism/cli/baseline_cmd.py` (`_handle_baseline_diff`, `_run_registry_readiness_check`, `_run_verify_build_smoke`)
```python
import ets2_realism.cli as cli_pkg

resolved_baseline_dir = cli_pkg.resolve_bundled_path(
    DEFAULT_BASELINE_REL, explicit=baseline_dir
)
```

### `RUF022`-Sorted `__all__` Exports & `basedpyright` Strict Typing
**Source:** `src/ets2_realism/baseline/__init__.py` (lines 26-43) & `src/ets2_realism/validate/__init__.py` (lines 36-61)
**Apply to:** Every created or modified Python module (`extractor.py`, `diff.py`, `refresh.py`, `baseline/__init__.py`, `validate/__init__.py`, `cli/baseline_cmd.py`)
- Sort `__all__` in `RUF022` order (`ALL_CAPS`, then `PascalCase`, then `snake_case`).
- Use `from __future__ import annotations`, explicit `cast(...)` on `argparse.Namespace` attributes in `cli/baseline_cmd.py`, and explicit type annotations on every helper/return value to satisfy `basedpyright` (`typeCheckingMode = "strict"`).

## No Analog Found

None — all 10 new and modified files have exact or strong role-matched analogs in the existing `v1.1` codebase.

## Metadata

**Analog search scope:** `src/ets2_realism/baseline/`, `src/ets2_realism/audit/`, `src/ets2_realism/normalize/`, `src/ets2_realism/validate/`, `src/ets2_realism/cli/`, `src/ets2_realism/vfs/`, `src/ets2_realism/paths.py`, `docs/CLI_REFERENCE.md`, `tests/`
**Files scanned:** 16 tracked source/doc/test files (verified via `git ls-files`)
**Pattern extraction date:** 2026-12-13
