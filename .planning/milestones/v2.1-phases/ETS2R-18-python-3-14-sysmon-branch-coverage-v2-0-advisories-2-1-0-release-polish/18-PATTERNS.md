# Phase 18: Python 3.14 `sysmon` Branch Coverage, v2.0 Advisories & `2.1.0` Release Polish - Pattern Map

**Mapped:** 2026-12-28
**Files analyzed:** 25 explicit files (1 new, 24 modified) + Wave 2 empirical branch-gap test extensions
**Analogs found:** 25 / 25 (all git-tracked sources verified via `git ls-files`)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
| --- | --- | --- | --- | --- |
| `tests/test_publish_vdf.py` *(new)* | test | transform / validation | `tests/test_publish_steamcmd.py` (L381-455) & `tests/test_cli_scaffold.py` (AST guards) | exact |
| `src/ets2_realism/publish/_io.py` | utility | file-I/O | `src/ets2_realism/publish/_io.py` (self, L17-20) | exact |
| `src/ets2_realism/validate/workshop.py` | service | file-I/O | `src/ets2_realism/validate/workshop.py` (self, L85-87) | exact |
| `src/ets2_realism/vfs/dir_archive.py` | utility | file-I/O | `src/ets2_realism/vfs/dir_archive.py` (self, L24-26) | exact |
| `src/ets2_realism/publish/vdf.py` | utility | transform | `src/ets2_realism/publish/vdf.py` (self, L37-46) | exact |
| `src/ets2_realism/__init__.py` | config | metadata | `src/ets2_realism/__init__.py` (self, L1-12) | exact |
| `pyproject.toml` | config | packaging / tooling | `pyproject.toml` (self, L5-11, L63-103) | exact |
| `uv.lock` | config | packaging | `uv.lock` (self, L177-180 via `uv lock --offline`) | exact |
| `.github/workflows/ci.yml` | config | batch / CI pipeline | `.github/workflows/ci.yml` (self, L13-80) | exact |
| `.github/workflows/phase-a-release.yml` | config | batch / CI pipeline | `.github/workflows/workshop-spike.yml` (L57-65, L137) | exact |
| `.github/workflows/osm-speed-audit.yml` | config | batch / CI pipeline | `.github/workflows/ci.yml` (L23-28) | exact |
| `.github/workflows/workshop-spike.yml` | config | batch / CI pipeline | `.github/workflows/ci.yml` (L23-28) | exact |
| `tests/test_cli_scaffold.py` | test | contract / config / AST | `tests/test_cli_scaffold.py` (self, L340-412, L538-600) | exact |
| `tests/test_publish_workflow.py` | test | contract / file-I/O | `tests/test_publish_workflow.py` (self, L111-210, L407-487, L815-830) | exact |
| `tests/test_publish_promods_sync.py` | test | file-I/O / error-handling | `tests/test_publish_promods_sync.py` (self, L445-480, L1044-1120, L1317-1430, L1550-1744) | exact |
| `tests/test_publish_local_sync.py` | test | CLI / subprocess | `tests/test_publish_local_sync.py` (self, L1789-2060, L4982-5129) | exact |
| `tests/test_paths_discovery.py` | test | file-I/O / metadata | `tests/test_cli_scaffold.py` (L70-89) | exact |
| `tests/test_wheel_packaging.py` | test | packaging / file-I/O | `tests/test_cli_scaffold.py` (L70-76) | exact |
| `tests/test_docs_sync.py` | test | validation / file-I/O | `tests/test_docs_sync.py` (self, L29-40, L370-427, L531-603) | exact |
| `README.md` | docs | documentation | `README.md` (self, L67-70, L196-225) | exact |
| `CONTRIBUTING.md` | docs | documentation | `CONTRIBUTING.md` (self, L25-53, L148-156, L189-202) | exact |
| `docs/USER_GUIDE.md` | docs | documentation | `docs/USER_GUIDE.md` (self, L70-78) | exact |
| `docs/CLI_REFERENCE.md` | docs | documentation | `docs/CLI_REFERENCE.md` (self, L1-10, L55-95) | exact |
| `docs/ARCHITECTURE.md` | docs | documentation | `docs/ARCHITECTURE.md` (self, L1-15, L67-115, L190-249) | exact |
| `docs/WORKSHOP_PUBLISHING.md` | docs | documentation | `docs/WORKSHOP_PUBLISHING.md` (self, hygiene/taint audit) | exact |

*Note on Wave 2 empirical branch-gap closure (`D-06`–`D-08`):* Any additional offline unit tests added after measuring Python `3.14` `sysmon` combined line+branch coverage will extend existing module test files under `tests/` (`tests/test_publish_*.py`, `tests/test_baseline_*.py`, `tests/test_cli_*.py`, `tests/test_validate_*.py`, `tests/test_merge_*.py`) copying the shared function-based, `monkeypatch`-only, `basedpyright`-strict pattern below.

---

## Pattern Assignments

### `tests/test_publish_vdf.py` *(new — test, transform / validation)*

**Analogs:**
- `tests/test_publish_steamcmd.py` (lines 381-398, 434-447) — plain-text changenote assertions & `Path.is_junction` monkeypatching
- `tests/test_cli_scaffold.py` (lines 1-30) — `ast.parse` / `REPO_ROOT` conventions

**Imports & module header pattern** (copy from `tests/test_cli_scaffold.py` lines 1-30 & `tests/test_publish_steamcmd.py`):
```python
"""Unit tests for Steamworks VDF changenote Markdown conversion and NTFS junction helpers."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from ets2_realism.publish._io import is_dir_junction
from ets2_realism.publish.vdf import format_plain_text_changenote
from ets2_realism.validate.workshop import _is_dir_junction as validate_is_dir_junction
from ets2_realism.vfs.dir_archive import _is_dir_junction as vfs_is_dir_junction

REPO_ROOT = Path(__file__).resolve().parent.parent
```
*(Note: `basedpyright` strict mode requires `# pyright: ignore[reportPrivateUsage]` when importing `_is_dir_junction` from `validate.workshop` and `vfs.dir_archive`, matching `src/ets2_realism/validate/workshop.py` lines 21-33.)*

**Changenote assertion pattern** (copy from `tests/test_publish_steamcmd.py` lines 381-398):
```python
def test_changenote_strips_italic_asterisks_while_preserving_bullets_arithmetic_and_globs() -> None:
    """Strip inline *italic* and ***bold italic*** spans without harming bullets, math, or globs."""
    sample_md = (
        "* Leading *italic* bullet with *a* single char and (*italic*) plus *italic*, done\n"
        "- Emphasis: ***bold italic*** and *two words*\n"
        "- Math stays intact: 2 * 3 * 4 and 2*3*4\n"
        "- Globs stay intact: def/sign/board/*.sii and locale/*.sii\n"
    )
    plain, truncated = format_plain_text_changenote(sample_md)
    assert truncated is False
    lines = plain.splitlines()
    assert lines == [
        "- Leading italic bullet with a single char and (italic) plus italic, done",
        "- Emphasis: bold italic and two words",
        "- Math stays intact: 2 * 3 * 4 and 2*3*4",
        "- Globs stay intact: def/sign/board/*.sii and locale/*.sii",
    ]
```
Extend with `@pytest.mark.parametrize(("markdown", "expected"), [...])` covering both glob preservation (`(*.sii) and (*.sui)`, `*.scs and *.zip`, `def/country/*.sui`, `*.json`, `promods-*.zip and promods-*.scs`) and standard Markdown italics (`*italic text*`, `Updated *Summer*.`, `(*note*)`, `*Summer* and *Winter*`).

**Junction helper `True`/`False` monkeypatch pattern** (copy from `tests/test_publish_steamcmd.py` lines 434-447 and `tests/test_publish_ledger.py` lines 163-174):
```python
    junction_target = (tmp_path / "junc").resolve()

    def _fake_is_junction(self: Path) -> bool:
        return self.resolve() == junction_target

    monkeypatch.setattr(Path, "is_junction", _fake_is_junction, raising=False)
```
Assert all 3 helpers (`is_dir_junction`, `validate_is_dir_junction`, `vfs_is_dir_junction`) return `True` on `junction_target` and `False` on a non-junction sibling path, plus an `ast.walk()` test over `(REPO_ROOT / "src" / "ets2_realism").rglob("*.py")` confirming zero `getattr(..., "is_junction", ...)` calls remain (`D-10`).

---

### `src/ets2_realism/publish/_io.py`, `src/ets2_realism/validate/workshop.py`, `src/ets2_realism/vfs/dir_archive.py` *(utility / service, file-I/O)*

**Analogs:** Self-modifications (preserving independent thin 1-line helpers per AST DAG isolation walls: `validate/ -/-> publish/` and `vfs/ -/-> publish/`).

**Current pattern to simplify:**
- `src/ets2_realism/publish/_io.py` lines 17-20:
```python
def is_dir_junction(path: Path) -> bool:
    """Return True if ``path`` is a directory junction (Windows NTFS) without following it."""
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction()) if callable(is_junction) else False
```
- `src/ets2_realism/validate/workshop.py` lines 85-87:
```python
def _is_dir_junction(path: Path) -> bool:
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction()) if callable(is_junction) else False
```
- `src/ets2_realism/vfs/dir_archive.py` lines 24-26:
```python
def _is_dir_junction(path: Path) -> bool:
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction()) if callable(is_junction) else False
```

**Target 1-line replacement (retaining all existing monkeypatch seams):**
- `return path.is_junction()` in all 3 functions.
- Preserved monkeypatch seams verified in codebase:
  - `tests/test_publish_promods_sync.py:461,465,468,1100,1108` (`monkeypatch.setattr(promods_sync_mod, "is_dir_junction", ...)`)
  - `tests/test_publish_ledger.py:171` (`monkeypatch.setattr(Path, "is_junction", ...)`)
  - `tests/test_publish_steamcmd.py:438` (`mp.setattr(Path, "is_junction", ...)`)
  - `tests/test_validate_workshop.py:807` (`monkeypatch.setattr(pathlib.Path, "is_junction", ...)`)
  - `tests/test_vfs_archives.py:869` (`monkeypatch.setattr(pathlib.Path, "is_junction", ...)`)

---

### `src/ets2_realism/publish/vdf.py` *(utility, transform)*

**Analog:** Self (`src/ets2_realism/publish/vdf.py` lines 37-46).

**Compiled regex constant pattern** (lines 37-46):
```python
_MD_LINK_RE: Final[re.Pattern[str]] = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_MD_HEADING_RE: Final[re.Pattern[str]] = re.compile(r"^\s*#{1,6}\s+(.*?)(?:\s+#+\s*)?$")
_MD_BLOCKQUOTE_RE: Final[re.Pattern[str]] = re.compile(r"^\s*>\s?")
_MD_BULLET_RE: Final[re.Pattern[str]] = re.compile(r"^\s*[*+]\s+")
_MD_BOLD_UNDERSCORE_RE: Final[re.Pattern[str]] = re.compile(r"__(?=\S)(.+?)(?<=\S)__")
_MD_ITALIC_ASTERISK_RE: Final[re.Pattern[str]] = re.compile(
    r"(?<![\w/\\*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w/*])"
)
_EXCESS_BLANK_LINES_RE: Final[re.Pattern[str]] = re.compile(r"\n{3,}")
```
Update ONLY `_MD_ITALIC_ASTERISK_RE` (lines 43-45) while preserving `Final[re.Pattern[str]]` typing and linear non-backtracking `[^*\n]+?` quantifier (preventing ReDoS).

---

### `pyproject.toml`, `src/ets2_realism/__init__.py`, `uv.lock` *(config, packaging / metadata)*

**Analogs:** Self (`pyproject.toml` lines 5-11 & 63-103; `src/ets2_realism/__init__.py` lines 1-12).

**`pyproject.toml` locked compatibility + coverage pattern** (lines 5-11, 63-93):
```toml
[project]
name = "ets2-country-realism"
version = "1.1.0"  # -> "2.1.0"
...
requires-python = ">=3.12"  # KEEP LOCKED

[tool.ruff]
target-version = "py312"    # KEEP LOCKED

[tool.basedpyright]
pythonVersion = "3.12"      # KEEP LOCKED

[tool.coverage.run]
source = ["ets2_realism"]
branch = false              # -> branch = true
core = "sysmon"             # -> REMOVE key entirely (do not hardcode)
omit = ["*/__main__.py"]
```

**`src/ets2_realism/__init__.py` fallback pattern** (lines 7-10):
```python
try:
    __version__ = version("ets2-country-realism")
except PackageNotFoundError:  # pragma: no cover - raw source tree without dist-info
    __version__ = "1.1.0"  # -> "2.1.0"
```

**`uv.lock` sync rule:** Never edit manually and never run `--upgrade`; run `uv lock --offline` then `uv sync --locked --offline` and verify `git diff uv.lock` mutates only the `ets2-country-realism` self-package `version` line.

---

### `.github/workflows/ci.yml`, `.github/workflows/phase-a-release.yml`, `.github/workflows/osm-speed-audit.yml`, `.github/workflows/workshop-spike.yml` *(config, batch / CI pipeline)*

**Analogs:**
- `.github/workflows/ci.yml` (lines 13-80) — SHA-pinned checkout/setup-uv, `COVERAGE_CORE: sysmon`, offline wheel build, and isolated external-CWD 5-command wheel smoke
- `.github/workflows/workshop-spike.yml` (lines 128-139) — exact SteamCMD `curl` retry/timeout command to mirror in `phase-a-release.yml`

**Pinned setup & coverage pattern** (copy from `.github/workflows/ci.yml` lines 13-45):
```yaml
jobs:
  quality:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - name: Checkout repository
        uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4
        with:
          persist-credentials: false

      - name: Set up uv and Python 3.12  # -> Python 3.14
        uses: astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5
        with:
          enable-cache: true
          python-version: "3.12"  # -> "3.14"
...
      - name: Run pytest test suite with coverage gate
        env:
          COVERAGE_CORE: sysmon
        run: uv run pytest -m "not live_network and not local_ets2 and not local_promods" --cov=ets2_realism --cov-report=term-missing:skip-covered --cov-fail-under=85 --no-cov-on-fail
        # -> add --cov-branch; update smoke venv --python 3.12 -> --python 3.14
```
For the parallel `compat-py312` job in `ci.yml`, reuse the exact `runs-on: ubuntu-latest`, `timeout-minutes: 15`, `permissions: { contents: read }`, SHA-pinned `checkout` (`persist-credentials: false`), SHA-pinned `setup-uv` (`python-version: "3.12"`), `UV_PYTHON: "3.12"`, `uv sync --locked`, un-instrumented `uv run --offline pytest -m "not live_network and not local_ets2 and not local_promods" -q --tb=short` (zero `--cov` / `--cov-branch` / `COVERAGE_CORE`), `uv build --wheel --no-build-isolation --offline --out-dir dist-wheel`, and the verbatim external-CWD 5-command wheel smoke block from `ci.yml` lines 52-80 with `--python 3.12`.

**SteamCMD `curl` retry pattern** (copy verbatim from `.github/workflows/workshop-spike.yml` lines 136-138 into `.github/workflows/phase-a-release.yml` lines 341 & 495):
```bash
          mkdir -p "$RUNNER_TEMP/steamcmd"
          curl -fsSL --retry 3 --retry-delay 5 --max-time 60 -o "$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" "https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz"
          tar -xzf "$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" -C "$RUNNER_TEMP/steamcmd"
```

---

### `tests/test_cli_scaffold.py` & `tests/test_publish_workflow.py` *(test, contract / config / file-I/O)*

**Analogs:** Self (`tests/test_cli_scaffold.py` lines 340-412, 538-600; `tests/test_publish_workflow.py` lines 111-150, 407-487, 815-830).

**`pyproject.toml` gate assertion pattern** (`tests/test_cli_scaffold.py` lines 385-391):
```python
    coverage_cfg = _as_table(tool["coverage"])
    cov_run = _as_table(coverage_cfg["run"])
    assert _as_str_list(cov_run["source"]) == ["ets2_realism"]
    assert cov_run["branch"] is False       # -> assert cov_run["branch"] is True
    assert cov_run["core"] == "sysmon"      # -> assert "core" not in cov_run
    assert "*/__main__.py" in _as_str_list(cov_run["omit"])
```

**Job-scoped YAML slicing pattern** (`tests/test_publish_workflow.py` lines 111-147):
```python
def _extract_job_block(yaml_text: str, job_name: str) -> str:
    """Slice a top-level job block (2-space indented under ``jobs:``) out of a workflow YAML."""
    lines = yaml_text.splitlines()
    jobs_idx: int | None = None
    for idx, line in enumerate(lines):
        if re.match(r"^jobs:\s*(?:#.*)?$", line):
            jobs_idx = idx
            break
    assert jobs_idx is not None, "Workflow YAML is missing top-level 'jobs:' section"
    ...
```
Use `_extract_job_block` (or mirror it in `tests/test_cli_scaffold.py`) to assert `ci.yml` `quality` vs `compat-py312` tokens per `D-04`, and assert every job in `phase-a-release.yml`, `osm-speed-audit.yml`, and `workshop-spike.yml` pins `python-version: "3.14"` with zero `"3.12"` leaks.

**Exact SteamCMD `curl` contract assertion** (copy verbatim from `tests/test_publish_workflow.py` lines 821-825 into `test_phase_a_workflow_jobs2_and_3_workshop_publish_isolation_and_chaining()` lines 465-470):
```python
    assert (
        "curl -fsSL --retry 3 --retry-delay 5 --max-time 60 -o "
        '"$RUNNER_TEMP/steamcmd/steamcmd_linux.tar.gz" '
        '"https://client-update.steamstatic.com/installer/steamcmd_linux.tar.gz"'
    ) in block
```

---

### `tests/test_publish_promods_sync.py` *(test, file-I/O / error-handling — `D-05`: `CR-01`, `WR-01`, `WR-02`, `WR-03`)*

**Analog:** Self (`tests/test_publish_promods_sync.py` lines 1044-1120, 1317-1430, 1550-1744).

**Imports & typed test-fixture conventions** (lines 1-30):
```python
from __future__ import annotations

import ast
import hashlib
import json
import os
import subprocess
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from ets2_realism.package import BuiltEditionPaths
from ets2_realism.publish import promods_sync as promods_sync_mod
from ets2_realism.publish.ledger import (
    compute_workshop_canonical_sha256,
    resolve_next_package_version,
)
from tests._fixtures import BASELINE_DIR, REPO_ROOT, clone_workshop
```

**Manifest restamp & guard test pattern** (`WR-01`, copy from lines 1044-1091):
```python
    workshop_dir, _ = _create_synthetic_promods_workshop_tree(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "workshop_restamp",
    )
    _stamp_manifest_for_test(workshop_dir, "1.62-2026.51")
    before_sha = compute_workshop_canonical_sha256(workshop_dir)
    manifest_path = workshop_dir / "universal" / "manifest.sii"
    before_bytes = manifest_path.read_bytes()
```
- Assert backslash (`"1.62-2026\\52"`) is rejected by `_validate_restamp_package_version()` without touching `manifest.sii`.
- Trigger post-write failure (wrong `expected_canonical_sha256` AND monkeypatched `promods_sync_mod.validate_workshop_package` returning `ok=False`) and assert `manifest_path.read_bytes() == before_bytes` (atomic rollback verified at `src/ets2_realism/publish/promods_sync.py:705-744`).

**Builder-exception & ledger-failure isolation pattern** (`CR-01` & `WR-02`, copy from lines 1332-1371 & 1647-1735):
- Inject a typed `promods_builder` callable raising `ProtectedPayloadError`, `UnsupportedCompressionError`, `zlib.error`, and `zipfile.BadZipFile` into `run_local_promods_sync()` (and `run_local_workshop_sync(sync_scope="all")` from lines 1647-1744) — assert `status == "failed"`, scrubbed `error_summary`, and Core ledger still advances while ProMods fails cleanly.
- Assert `ProModsBuildOutput(countries_patched=0, ...)` raises `ValidationError`.
- Monkeypatch `promods_sync_mod.write_publish_receipt` to raise `OSError` after a successful `run_steamcmd_publish()` -> assert returned outcome preserves `receipt.ok is True` while marking `status == "failed"` and advancing the ledger for the confirmed upload (`src/ets2_realism/publish/promods_sync.py:1193-1208`).
- Monkeypatch `promods_sync_mod.write_local_promods_ledger` to raise `OSError` -> assert `run_local_promods_sync()` returns `wrote_ledger is False`, `ledger == existing_ledger`, scrubbed `error_summary`, and never raises uncaught out of `sync_scope="all"`.
- Parametrize `promods_sync_mod._scrub_sensitive_text(...)` (`# pyright: ignore[reportPrivateUsage]`) over Windows/POSIX/UNC spaced paths, explicit `local_paths` literals, and bare `promods-*.zip` filenames (`WR-03`).

---

### `tests/test_publish_local_sync.py` *(test, CLI / subprocess — `D-05`: `CR-01` CLI catch, `WR-04`, `WR-05`)*

**Analog:** Self (`tests/test_publish_local_sync.py` lines 1789-1831, 1922-2060, 4982-5129).

**Non-interactive Windows PowerShell test harness** (reuse verbatim from lines 1789-1831 & 1922-1940):
```python
def _run_pwsh_redirected(
    pwsh_bin: str,
    pwsh_args: Sequence[str],
    *,
    tmp_dir: Path,
    label: str,
    timeout: float = 30.0,
    env: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run PowerShell non-interactively with temp-file stdio (avoids Windows pipe-EOF timeouts)."""
    cmd = [pwsh_bin, "-NoProfile", "-NonInteractive", *pwsh_args]
    ...
```
```python
def _write_stub_uv_cmd(bin_dir: Path) -> Path:
    """Create a fast stub uv.cmd recording received argv lines to ETS2R_STUB_UV_OUT."""
```
- Mirror `test_windows_local_sync_ps1_promods_and_smoke_probe_precedence_and_guards()` (lines 1943-2060): strip ambient `STEAM_*`/`ETS2_*` env vars, prepend `stub_bin` to `PATH`, set `ETS2R_STUB_UV_OUT`, invoke `-ExecutionPolicy Bypass -File <ps1> -ConfigPath <cfg> -NoPause`, and inspect recorded `uv` argv lines (or confirm `uv_out` was NOT created on exit code `1` upfront JSON contradiction for `WR-05`).
- For `CR-01` CLI exit-1 test, mirror `test_cli_publish_local_sync_matching_combos_env_precedence_and_option_forwarding()` (lines 4982-5129): monkeypatch `publish_cmd_mod.run_local_workshop_sync` to raise `ProtectedPayloadError` / `UnsupportedCompressionError` / `zlib.error` and assert `main(["publish", "local-sync", "--include-promods", "--dry-run"]) == 1` with error output on `capsys.readouterr().err`.

---

### `tests/test_paths_discovery.py` & `tests/test_wheel_packaging.py` *(test, packaging / metadata — `D-14`)*

**Analog:** `tests/test_cli_scaffold.py` (lines 70-89).

**Dynamic `tomllib` version pattern** (copy from `tests/test_cli_scaffold.py` lines 70-81):
```python
def _pyproject_version() -> str:
    raw: dict[str, object] = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text("utf-8"))
    project = _as_table(raw["project"])
    version_value = project["version"]
    assert isinstance(version_value, str)
    assert bool(version_value.strip()), "[project].version must be non-empty"
    return version_value


def test_package_version() -> None:
    pyproject_version = _pyproject_version()
    assert ets2_realism.__version__ == pyproject_version
    assert importlib.metadata.version("ets2-country-realism") == pyproject_version
```
- In `tests/test_paths_discovery.py` (lines 43-48, 74-76): add `import ast` and `import tomllib`, use `_pyproject_version()` in `_make_fake_checkout()` and in renamed `test_version_single_sourced_from_pyproject()`, and also parse `src/ets2_realism/__init__.py` via `ast.parse()` to verify the `except PackageNotFoundError:` `__version__` fallback literal equals `_pyproject_version()`.
- In `tests/test_wheel_packaging.py` (line 24): replace `EXPECTED_VERSION: Final[str] = "1.1.0"` with a `tomllib`-loaded helper against `REPO_ROOT / "pyproject.toml"`.

---

### `tests/test_docs_sync.py` & All 6 `USER_DOCS` (`README.md`, `CONTRIBUTING.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, `docs/ARCHITECTURE.md`, `docs/WORKSHOP_PUBLISHING.md`) *(test & docs — `D-15`)*

**Analogs:** Self (`tests/test_docs_sync.py` lines 29-40, 370-427, 531-603).

**Stale-token ban pattern** (`tests/test_docs_sync.py` lines 29-40):
```python
_STALE_TOKEN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("legacy version 0.1.0", re.compile(r"\b0\.1\.0\b")),
    ("legacy version 1.1.0", re.compile(r"\b1\.1\.0\b")),  # ADD per D-15
    ("monolithic cli.py reference", re.compile(r"(?<![A-Za-z0-9_])cli\.py\b")),
    ...
)
```

**Coupled coverage-doc assertion to update atomically** (`tests/test_docs_sync.py` lines 394-403):
```python
    for name, text in (("CONTRIBUTING.md", contributing), ("docs/ARCHITECTURE.md", arch)):
        for required in (
            "branch = false",  # -> "branch = true"
            "test_live_canaries.py",
            "test_zero_gpl_dependencies_in_lockfile_and_metadata",
            "cli/audit_cmd.py",
            "publish/workflow_summary.py",
            "audit/workflow_summary.py",
        ):
```

**Milestone doc-sync + zero-taint test pattern** (copy from `tests/test_docs_sync.py` lines 531-603):
```python
def test_docs_document_v2_0_publishing_baseline_and_structural_architecture() -> None:
    """Verify v2.0 README/ARCHITECTURE/CONTRIBUTING sync and clean-room WORKSHOP_PUBLISHING.md."""
    readme = (REPO_ROOT / "README.md").read_text("utf-8")
    arch = (REPO_ROOT / "docs" / "ARCHITECTURE.md").read_text("utf-8")
    contributing = (REPO_ROOT / "CONTRIBUTING.md").read_text("utf-8")
    ...
    collector = ValidationCollector()
    check_license_taint_bytes(
        workshop_pub_path.read_bytes(), "docs/WORKSHOP_PUBLISHING.md", collector
    )
    report = collector.build_report("docs/WORKSHOP_PUBLISHING.md", "workshop")
    assert report.ok is True, (
        f"License taint detected in docs/WORKSHOP_PUBLISHING.md: {report.issues}"
    )
    assert report.issues == []
```
Copy this exact structure for a new `test_docs_document_v2_1_sysmon_branch_coverage_promods_sync_and_version_parity()` asserting:
- Live `pyproject.toml` version (`tomllib` lookup, equal to `ets2_realism.__version__`) appears across `README.md`, `docs/USER_GUIDE.md`, `docs/CLI_REFERENCE.md`, and `docs/ARCHITECTURE.md`.
- `--cov-branch`, `compat-py312`, `Python 3.14` appear in `README.md`, `CONTRIBUTING.md`, and `docs/ARCHITECTURE.md`.
- `publish/smoke_probe.py` and `publish/promods_sync.py` (plus `publish local-sync` 4-edition ProMods auto-sync) appear in `docs/ARCHITECTURE.md` and `README.md`.
- All 6 `USER_DOCS` remain UTF-8 no-BOM LF-only, link/anchor valid, and free of license taint.

---

## Shared Patterns

### 1. Strict `basedpyright` + Function-Based Offline Testing (Zero `unittest.mock`)
**Source:** `tests/test_cli_scaffold.py`, `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`, `pyproject.toml:71-75`
**Apply to:** All new and modified test files (`tests/test_publish_vdf.py`, `tests/test_publish_promods_sync.py`, `tests/test_publish_local_sync.py`, `tests/test_cli_scaffold.py`, `tests/test_publish_workflow.py`, `tests/test_paths_discovery.py`, `tests/test_wheel_packaging.py`, `tests/test_docs_sync.py`, and Wave 2 branch-gap test additions).
- Always begin modules with `from __future__ import annotations`.
- Use top-level `def test_...(...) -> None:` functions (never `class Test...:` suites).
- Never import `unittest.mock` (`Mock`, `MagicMock`, `patch`) — use `pytest.MonkeyPatch` (`monkeypatch.setattr`) and small explicitly typed fake callables matching protocol signatures.
- Narrow dynamic `tomllib.loads(...)` dicts via explicit `assert isinstance(...)` + `cast(dict[str, object], ...)` helpers (`_as_table`, `_as_str_list` in `tests/test_cli_scaffold.py:39-51`) so `basedpyright` strict mode passes with zero errors.

### 2. 40-Character SHA-Pinned, Zero-Inline-Python, Least-Privilege GitHub Actions
**Source:** `.github/workflows/ci.yml:13-30` & `tests/test_publish_workflow.py:150-210`
**Apply to:** `.github/workflows/ci.yml` (`quality` & `compat-py312`), `.github/workflows/phase-a-release.yml`, `.github/workflows/osm-speed-audit.yml`, `.github/workflows/workshop-spike.yml`.
- Every `uses:` MUST match `^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40}(?:\s+#.*)?$`:
  - `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4`
  - `astral-sh/setup-uv@d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86 # v5`
- Zero `${{ ... }}` interpolation inside any `run:` block (pass via step/job `env:`).
- Zero inline Python (`python -c`, `python -`, heredocs) inside any `run:` block.
- Read-only jobs (`ci.yml` `quality` & `compat-py312`, `osm-speed-audit.yml`, `workshop-spike.yml`, and jobs 1–3 of `phase-a-release.yml`) MUST set `persist-credentials: false` on `actions/checkout` and grant no write permissions.

### 3. UTF-8 No-BOM, LF-Only, Trailing-LF & Zero-License-Taint File Hygiene
**Source:** `tests/test_publish_workflow.py:163-167`, `tests/test_docs_sync.py:19-26,593-603`
**Apply to:** All modified `.yml`, `.md`, `.py`, and `.toml` files.
- Every file MUST be UTF-8 without BOM (`not raw.startswith(b"\xef\xbb\xbf")`), LF-only (`b"\r" not in raw`), ending with a trailing `\n`.
- Zero forbidden taint tokens (`CC BY-SA`, `ODbL`, `OpenStreetMap`, `osm-legal-default-speeds`, `GlobalPetrolPrices`, `CC BY-NC-ND`, `MyLPG`, `IEA`) outside the quarantined OSM audit documentation context already vetted by `tests/test_docs_sync.py` and `ets2-realism audit taint`.

### 4. Subpackage AST DAG Isolation Walls
**Source:** `tests/test_cli_scaffold.py:690-836` & `docs/ARCHITECTURE.md:67-80`
**Apply to:** All `src/ets2_realism/` edits (`publish/_io.py`, `validate/workshop.py`, `vfs/dir_archive.py`, `publish/vdf.py`, `__init__.py`).
- Never consolidate `is_dir_junction` / `_is_dir_junction` across subpackages — `validate/` cannot import `publish/` and `vfs/` cannot import `validate/` or `publish/`.
- `src/ets2_realism/__init__.py` must never import `ets2_realism.cli`.
- `publish/` must never import `httpx`, `openpyxl`, `fetch`, `merge`, `audit`, or `cli`.

---

## No Analog Found

None — all 25 new and modified files have exact git-tracked codebase analogs.

---

## Metadata

**Analog search scope:** `pyproject.toml`, `uv.lock`, `src/ets2_realism/`, `.github/workflows/`, `tests/`, `README.md`, `CONTRIBUTING.md`, `docs/`
**Files scanned:** 27 git-tracked files verified via `git ls-files`
**Pattern extraction date:** 2026-12-28
