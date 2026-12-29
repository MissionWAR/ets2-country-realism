"""Scaffold, CLI tracer, and active-phase boundary tests for ets2-realism."""

from __future__ import annotations

import argparse
import ast
import importlib.metadata
import importlib.util
import pathlib
import re
import subprocess
import sys
import tomllib
from typing import cast

import pydantic
import pytest

import ets2_realism
import ets2_realism.cli as cli_pkg
from ets2_realism.cli import build_parser, main
from ets2_realism.paths import (
    DEFAULT_ALLOWLIST_REL,
    DEFAULT_BASELINE_REL,
    DEFAULT_LAWS_REL,
    DEFAULT_MAPPINGS_REL,
    resolve_bundled_path,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent

_COPYLEFT_LICENSE_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:A|L)?GPL(?:v?\d|(?![A-Za-z0-9]))"
    r"|GNU\s+(?:Affero\s+|Lesser\s+|Library\s+(?:or\s+Lesser\s+)?)?General\s+Public\s+License",
    re.IGNORECASE,
)


def _as_table(value: object) -> dict[str, object]:
    assert isinstance(value, dict)
    return cast(dict[str, object], value)


def _as_str_list(value: object) -> list[str]:
    assert isinstance(value, list)
    items = cast(list[object], value)
    result: list[str] = []
    for item in items:
        assert isinstance(item, str)
        result.append(item)
    return result


def _normalize_dep_name(spec: str) -> str:
    """Extract a normalized PEP 503 package name from a requirement specifier."""
    return re.split(r"[<>=!~;\s\[]", spec, maxsplit=1)[0].strip().lower().replace("_", "-")


def _parse_version_prefix(version_str: str, parts: int = 2) -> tuple[int, ...]:
    """Parse the leading numeric version components from a PEP 440 version string."""
    parsed: list[int] = []
    for segment in version_str.split(".")[:parts]:
        match = re.match(r"^(\d+)", segment.strip())
        assert match is not None, f"Non-numeric version segment {segment!r} in {version_str!r}"
        parsed.append(int(match.group(1)))
    assert len(parsed) == parts, f"Expected >= {parts} version parts in {version_str!r}"
    return tuple(parsed)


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


def test_cli_version(capsys: pytest.CaptureFixture[str]) -> None:
    pyproject_version = _pyproject_version()
    assert ets2_realism.__version__ == pyproject_version
    assert importlib.metadata.version("ets2-country-realism") == pyproject_version
    exit_code = main(["--version"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out.strip() == f"ets2-realism {pyproject_version}"


def test_cli_help(capsys: pytest.CaptureFixture[str]) -> None:
    parser = build_parser()
    assert isinstance(parser, argparse.ArgumentParser)
    exit_code = main(["--help"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "ets2-realism" in captured.out
    assert "--version" in captured.out


def test_cli_module_entrypoint_version_and_legacy_removal() -> None:
    """Verify ``python -m ets2_realism.cli --version`` and permanent removal of ``_legacy.py``."""
    cli_dir = REPO_ROOT / "src" / "ets2_realism" / "cli"
    assert cli_dir.is_dir()
    assert not (REPO_ROOT / "src" / "ets2_realism" / "cli.py").exists()
    assert not (cli_dir / "_legacy.py").exists()
    assert importlib.util.find_spec("ets2_realism.cli._legacy") is None

    expected_cli_files = {
        "__init__.py",
        "__main__.py",
        "_common.py",
        "vfs_cmd.py",
        "baseline_cmd.py",
        "registry_cmd.py",
        "package_cmd.py",
        "validate_cmd.py",
        "publish_cmd.py",
        "fetch_cmd.py",
        "compose_cmd.py",
        "audit_cmd.py",
    }
    actual_cli_files = {entry.name for entry in cli_dir.iterdir() if entry.is_file()}
    assert expected_cli_files <= actual_cli_files

    completed = subprocess.run(
        [sys.executable, "-m", "ets2_realism.cli", "--version"],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert completed.returncode == 0, completed.stderr
    assert completed.stderr == ""
    assert completed.stdout.strip() == f"ets2-realism {_pyproject_version()}"


def test_cli_build_parser_subcommand_registration_order() -> None:
    """Verify exact 9-subcommand registration order in ``build_parser()`` and ``--help``."""
    expected_order = (
        "vfs",
        "baseline",
        "registry",
        "package",
        "validate",
        "publish",
        "fetch",
        "compose-local",
        "audit",
    )
    parser = build_parser()
    actions_obj: object = getattr(parser, "_actions", None)
    assert isinstance(actions_obj, list)

    registered_choices: list[tuple[str, ...]] = []
    for action in cast(list[argparse.Action], actions_obj):
        if isinstance(action.choices, dict):
            choices_map = cast(dict[str, object], action.choices)
            registered_choices.append(tuple(choices_map.keys()))

    assert len(registered_choices) == 1
    assert registered_choices[0] == expected_order

    help_text = parser.format_help()
    help_subcommands = tuple(re.findall(r"^    ([a-z][a-z0-9-]*)\b", help_text, re.MULTILINE))
    assert help_subcommands == expected_order


def test_cli_resolve_bundled_path_monkeypatch_seam_is_live(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify registry/validate/audit dynamically observe ``cli.resolve_bundled_path``."""
    assert "resolve_bundled_path" in cli_pkg.__all__
    assert cli_pkg.resolve_bundled_path is resolve_bundled_path

    calls: list[tuple[str, pathlib.Path | str | None]] = []
    stop_on: set[str] = set()

    def _fake_resolve(
        rel_posix: str,
        *,
        explicit: pathlib.Path | str | None = None,
    ) -> pathlib.Path:
        calls.append((rel_posix, explicit))
        if rel_posix in stop_on:
            raise ValueError(f"sentinel-resolve-seam:{rel_posix}")
        if explicit is not None and pathlib.Path(explicit).is_dir():
            return pathlib.Path(explicit)
        return pathlib.Path(f"sentinel-{rel_posix.replace('/', '-')}")

    monkeypatch.setattr(cli_pkg, "resolve_bundled_path", _fake_resolve)

    # 1. registry validate resolves laws, mappings, and baseline via cli_pkg.resolve_bundled_path.
    calls.clear()
    stop_on = {DEFAULT_BASELINE_REL}
    exit_code = main(["registry", "validate"])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert calls == [
        (DEFAULT_LAWS_REL, None),
        (DEFAULT_MAPPINGS_REL, None),
        (DEFAULT_BASELINE_REL, None),
    ]
    assert f"sentinel-resolve-seam:{DEFAULT_BASELINE_REL}" in captured.err

    # 2. registry snapshot resolves all 3 bundled assets and forwards explicit overrides.
    calls.clear()
    stop_on = {DEFAULT_BASELINE_REL}
    explicit_laws = pathlib.Path("nonexistent-sentinel-laws")
    exit_code = main(
        [
            "registry",
            "snapshot",
            "--season",
            "summer",
            "--laws-dir",
            str(explicit_laws),
            "--out",
            "nonexistent-sentinel-out.json",
        ]
    )
    captured = capsys.readouterr()
    assert exit_code == 1
    assert calls == [
        (DEFAULT_LAWS_REL, explicit_laws),
        (DEFAULT_MAPPINGS_REL, None),
        (DEFAULT_BASELINE_REL, None),
    ]
    assert f"sentinel-resolve-seam:{DEFAULT_BASELINE_REL}" in captured.err

    # 3. validate workshop resolves baseline via cli_pkg.resolve_bundled_path.
    calls.clear()
    stop_on = {DEFAULT_BASELINE_REL}
    exit_code = main(["validate", "workshop", "nonexistent-workshop-target"])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert calls == [(DEFAULT_BASELINE_REL, None)]
    assert f"sentinel-resolve-seam:{DEFAULT_BASELINE_REL}" in captured.err

    # 4. validate local resolves baseline via cli_pkg.resolve_bundled_path.
    calls.clear()
    stop_on = {DEFAULT_BASELINE_REL}
    exit_code = main(["validate", "local", "nonexistent-local-target.zip"])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert calls == [(DEFAULT_BASELINE_REL, None)]
    assert f"sentinel-resolve-seam:{DEFAULT_BASELINE_REL}" in captured.err

    # 5. audit osm-speeds resolves allowlist via cli_pkg.resolve_bundled_path (offline rules file).
    calls.clear()
    stop_on = {DEFAULT_ALLOWLIST_REL}
    exit_code = main(["audit", "osm-speeds", "--rules-file", "nonexistent-rules.json"])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert calls == [(DEFAULT_ALLOWLIST_REL, None)]
    assert f"sentinel-resolve-seam:{DEFAULT_ALLOWLIST_REL}" in captured.err

    # 6. baseline diff resolves baseline via cli_pkg.resolve_bundled_path.
    calls.clear()
    stop_on = {DEFAULT_BASELINE_REL}
    exit_code = main(["baseline", "diff", "--candidate-baseline-dir", "nonexistent-candidate"])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert calls == [(DEFAULT_BASELINE_REL, None)]
    assert f"sentinel-resolve-seam:{DEFAULT_BASELINE_REL}" in captured.err

    # 7. baseline diff --check-registry resolves mappings via cli_pkg.resolve_bundled_path.
    committed_bl = REPO_ROOT / "data" / "baselines" / "ets2_1.62_def"
    calls.clear()
    stop_on = {DEFAULT_MAPPINGS_REL}
    exit_code = main(
        [
            "baseline",
            "diff",
            "--baseline-dir",
            str(committed_bl),
            "--candidate-baseline-dir",
            str(committed_bl),
            "--check-registry",
        ]
    )
    captured = capsys.readouterr()
    assert exit_code == 1
    assert (DEFAULT_MAPPINGS_REL, None) in calls
    assert f"sentinel-resolve-seam:{DEFAULT_MAPPINGS_REL}" in captured.err


def test_pydantic_available() -> None:
    assert _parse_version_prefix(pydantic.__version__, 2) >= (2, 14)


def test_active_phase_only_package_layout() -> None:
    pkg_root = REPO_ROOT / "src" / "ets2_realism"
    assert pkg_root.is_dir()

    entries = {entry.name for entry in pkg_root.iterdir() if entry.name != "__pycache__"}
    required_core_entries = {
        "__init__.py",
        "py.typed",
        "cli",
        "paths.py",
        "vfs",
        "sii",
        "baseline",
        "normalize",
        "registry",
        "fetch",
        "package",
        "validate",
        "merge",
        "publish",
        "audit",
    }

    assert required_core_entries <= entries
    assert "cli.py" not in entries

    for entry in sorted(pkg_root.iterdir()):
        if entry.name == "__pycache__":
            continue
        if entry.is_file():
            assert entry.name == "py.typed" or entry.suffix == ".py", (
                f"Unexpected non-Python file in src/ets2_realism/: {entry.name}"
            )
        elif entry.is_dir():
            assert (entry / "__init__.py").is_file(), (
                f"Package directory missing __init__.py: {entry.name}"
            )
        else:
            pytest.fail(f"Unexpected entry type in src/ets2_realism/: {entry.name}")


def test_pyproject_metadata_and_quality_gates() -> None:
    raw: dict[str, object] = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text("utf-8"))

    build_system = _as_table(raw["build-system"])
    build_requires = {_normalize_dep_name(spec) for spec in _as_str_list(build_system["requires"])}
    assert "hatchling" in build_requires
    assert build_system["build-backend"] == "hatchling.build"

    project = _as_table(raw["project"])
    assert project["name"] == "ets2-country-realism"
    project_version = project["version"]
    assert isinstance(project_version, str) and bool(project_version.strip())
    assert project_version == ets2_realism.__version__
    assert project["requires-python"] == ">=3.12"
    assert project["license"] == "MIT"

    runtime_names = {_normalize_dep_name(spec) for spec in _as_str_list(project["dependencies"])}
    assert {"httpx", "openpyxl", "pillow", "pydantic", "tzdata"} <= runtime_names

    scripts = _as_table(project["scripts"])
    assert scripts["ets2-realism"] == "ets2_realism.cli:main"

    dep_groups = _as_table(raw["dependency-groups"])
    dev_names = {_normalize_dep_name(spec) for spec in _as_str_list(dep_groups["dev"])}
    assert {
        "basedpyright",
        "hatchling",
        "pytest",
        "pytest-cov",
        "ruff",
        "types-openpyxl",
    } <= dev_names

    tool = _as_table(raw["tool"])
    basedpyright = _as_table(tool["basedpyright"])
    assert basedpyright["typeCheckingMode"] == "strict"
    assert basedpyright["pythonVersion"] == "3.12"

    ruff = _as_table(tool["ruff"])
    assert ruff["target-version"] == "py312"
    ruff_lint = _as_table(ruff["lint"])
    assert {"E", "F", "I", "UP", "B", "SIM", "RUF"} <= set(_as_str_list(ruff_lint["select"]))

    pytest_cfg = _as_table(_as_table(tool["pytest"])["ini_options"])
    assert _as_str_list(pytest_cfg["testpaths"]) == ["tests"]
    assert _as_str_list(pytest_cfg["pythonpath"]) == ["src"]
    addopts = _as_str_list(pytest_cfg["addopts"])
    assert "-m" in addopts
    assert "not live_network" in addopts
    assert not any(arg.startswith("--cov") for arg in addopts)
    markers = _as_str_list(pytest_cfg["markers"])
    assert any(marker.startswith("live_network:") for marker in markers)

    coverage_cfg = _as_table(tool["coverage"])
    cov_run = _as_table(coverage_cfg["run"])
    assert _as_str_list(cov_run["source"]) == ["ets2_realism"]
    assert cov_run["branch"] is True
    assert "core" not in cov_run
    assert "*/__main__.py" in _as_str_list(cov_run["omit"])

    cov_report = _as_table(coverage_cfg["report"])
    assert cov_report["show_missing"] is True
    assert cov_report["skip_covered"] is True
    exclude_also = _as_str_list(cov_report["exclude_also"])
    assert r"\.\.\." not in exclude_also
    assert r"^\s*\.\.\.\s*$" in exclude_also
    assert r":\s*\.\.\.\s*$" in exclude_also
    # Stub-anchored patterns must match Protocol stubs but not executable lines containing "...".
    stub_patterns = [re.compile(pat) for pat in exclude_also]
    assert any(pat.search("        ...") for pat in stub_patterns)
    assert any(pat.search("    def foo(self) -> None: ...") for pat in stub_patterns)
    assert not any(pat.search('f"sha256={info.local_zip_sha256[:12]}..."') for pat in stub_patterns)


def test_uv_lock_contains_verified_packages() -> None:
    lock_path = REPO_ROOT / "uv.lock"
    assert lock_path.is_file(), "uv.lock must exist"

    lock_data: dict[str, object] = tomllib.loads(lock_path.read_text("utf-8"))
    raw_packages = lock_data.get("package")
    assert isinstance(raw_packages, list)

    package_names: set[str] = set()
    for entry in cast(list[object], raw_packages):
        table = _as_table(entry)
        name = table.get("name")
        if isinstance(name, str):
            package_names.add(name)

    expected = {
        "httpx",
        "openpyxl",
        "pydantic",
        "tzdata",
        "pillow",
        "basedpyright",
        "hatchling",
        "pytest",
        "pytest-cov",
        "ruff",
        "types-openpyxl",
    }
    assert expected <= package_names


def test_copyleft_license_matcher_rejects_gpl_variants_and_accepts_permissive() -> None:
    """Verify _COPYLEFT_LICENSE_RE rejects GPL/LGPL/AGPL variants and allows permissive strings."""
    copyleft_samples = (
        "GPL",
        "GPL-3.0",
        "GPL-3.0-only",
        "GPL_3.0",
        "GPLv3",
        "LGPL",
        "LGPL_2.1",
        "LGPLv2.1",
        "AGPL-3.0-only",
        "AGPL_3",
        "AGPLv3",
        "License :: OSI Approved :: GNU General Public License v3 (GPLv3)",
        "License :: OSI Approved :: GNU Lesser General Public License v2 (LGPLv2)",
        "GNU Lesser General Public License v2",
        "GNU Library General Public License v2",
        "GNU Library or Lesser General Public License v2",
        "GNU Affero General Public License v3",
    )
    for sample in copyleft_samples:
        assert _COPYLEFT_LICENSE_RE.search(sample) is not None, (
            f"Expected copyleft license matcher to reject: {sample!r}"
        )

    permissive_samples = (
        "MIT",
        "MIT-CMU",
        "Apache-2.0",
        "Apache-2.0 OR BSD-2-Clause",
        "BSD-3-Clause",
        "MPL-2.0",
        "PSF-2.0",
        "License :: OSI Approved :: MIT License",
        "License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)",
        "License :: OSI Approved :: Apache Software License",
    )
    for sample in permissive_samples:
        assert _COPYLEFT_LICENSE_RE.search(sample) is None, (
            f"Unexpected copyleft false positive on permissive license: {sample!r}"
        )


def test_zero_gpl_dependencies_in_lockfile_and_metadata() -> None:
    """Audit all uv.lock packages across all 3 metadata headers for zero copyleft (D-06)."""
    pyproject_raw: dict[str, object] = tomllib.loads(
        (REPO_ROOT / "pyproject.toml").read_text("utf-8")
    )
    project = _as_table(pyproject_raw["project"])
    direct_runtime = {_normalize_dep_name(spec) for spec in _as_str_list(project["dependencies"])}
    assert len(direct_runtime) >= 5

    lock_data: dict[str, object] = tomllib.loads((REPO_ROOT / "uv.lock").read_text("utf-8"))
    raw_packages = lock_data.get("package")
    assert isinstance(raw_packages, list)

    locked_names = sorted(
        {
            name
            for entry in cast(list[object], raw_packages)
            if isinstance((name := _as_table(entry).get("name")), str)
        }
    )
    assert len(locked_names) >= 11

    audited_direct: set[str] = set()
    for pkg_name in locked_names:
        norm = _normalize_dep_name(pkg_name)
        try:
            meta = importlib.metadata.metadata(pkg_name)
        except importlib.metadata.PackageNotFoundError:
            assert norm not in direct_runtime, f"Direct runtime dependency missing: {pkg_name}"
            continue

        if norm in direct_runtime:
            audited_direct.add(norm)

        license_exprs = [v.strip() for v in (meta.get_all("License-Expression") or []) if v.strip()]
        license_hdrs = [v.strip() for v in (meta.get_all("License") or []) if v.strip()]
        license_classifiers = [
            stripped
            for classifier in (meta.get_all("Classifier") or [])
            if (stripped := classifier.strip()).startswith("License ::")
        ]
        all_fields = [*license_exprs, *license_hdrs, *license_classifiers]
        assert all_fields, f"Package {pkg_name!r} has empty license metadata across all 3 headers"
        for field_val in all_fields:
            assert _COPYLEFT_LICENSE_RE.search(field_val) is None, (
                f"Forbidden copyleft license in {pkg_name!r}: {field_val!r}"
            )

    assert direct_runtime <= audited_direct


def _extract_job_block(yaml_text: str, job_name: str) -> str:
    """Slice a top-level job block (2-space indented under ``jobs:``) out of a workflow YAML."""
    lines = yaml_text.splitlines()
    jobs_idx: int | None = None
    for idx, line in enumerate(lines):
        if re.match(r"^jobs:\s*(?:#.*)?$", line):
            jobs_idx = idx
            break
    assert jobs_idx is not None, "Workflow YAML is missing top-level 'jobs:' section"

    target_header = f"  {job_name}:"
    start_idx: int | None = None
    for idx in range(jobs_idx + 1, len(lines)):
        line = lines[idx]
        if line and not line.startswith(" ") and not line.startswith("#"):
            break
        if line.startswith(target_header) and (
            len(line) == len(target_header) or line[len(target_header)].isspace()
        ):
            start_idx = idx
            break
    assert start_idx is not None, f"Missing job {job_name!r} under top-level 'jobs:' section"

    end_idx = len(lines)
    sibling_job_re = re.compile(r"^  [A-Za-z0-9_-]+:\s*(?:#.*)?$")
    for idx in range(start_idx + 1, len(lines)):
        line = lines[idx]
        if line and not line.startswith(" ") and not line.startswith("#"):
            end_idx = idx
            break
        if sibling_job_re.match(line):
            end_idx = idx
            break

    return "\n".join(lines[start_idx:end_idx])


def test_ci_workflow_configuration() -> None:
    ci_path = REPO_ROOT / ".github" / "workflows" / "ci.yml"
    assert ci_path.is_file(), ".github/workflows/ci.yml must exist"

    raw_bytes = ci_path.read_bytes()
    assert not raw_bytes.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" not in raw_bytes
    assert b"\r" not in raw_bytes
    assert raw_bytes.endswith(b"\n")

    ci_text = raw_bytes.decode("utf-8")

    uses_line_re = re.compile(r"^\s*(?:-\s+)?uses:\s*(.+?)\s*$")
    pinned_sha_re = re.compile(
        r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_./-]+)?@[0-9a-f]{40}(?:\s+#.*)?$"
    )
    uses_values = [
        match.group(1) for line in ci_text.splitlines() if (match := uses_line_re.match(line))
    ]
    assert len(uses_values) >= 4, f"Expected >= 4 pinned uses: entries, got {uses_values!r}"
    for uses_value in uses_values:
        assert pinned_sha_re.match(uses_value) is not None, (
            f"Unpinned or malformed action reference in ci.yml: {uses_value!r}"
        )

    assert "permissions:" in ci_text
    assert "contents: read" in ci_text
    assert "contents: write" not in ci_text
    assert "pull-requests: write" not in ci_text

    wheel_smoke_commands = (
        "uv venv",
        "uv sync --locked --offline --no-dev --no-install-project",
        "uv pip install",
        "--offline --no-deps",
        "ets2-realism --version",
        "ets2-realism registry validate --json",
        "ets2-realism package build --edition summer --out-dir out",
        "ets2-realism validate local out/local/ETS2_Country_Realism_Core_Summer.zip",
        (
            "ets2-realism compose-local --season summer --modlist empty_modlist.txt "
            "--mod-dir empty_mod --dry-run --json"
        ),
    )

    quality_block = _extract_job_block(ci_text, "quality")
    quality_required = (
        "runs-on: ubuntu-latest",
        "timeout-minutes: 15",
        "persist-credentials: false",
        "actions/checkout@",
        "astral-sh/setup-uv@",
        'python-version: "3.14"',
        'UV_PYTHON: "3.14"',
        "uv sync --locked",
        "uv run ruff check",
        "uv run ruff format --check",
        "uv run basedpyright",
        "COVERAGE_CORE: sysmon",
        "not live_network and not local_ets2 and not local_promods",
        "--cov=ets2_realism",
        "--cov-branch",
        "--cov-report=term-missing:skip-covered",
        "--cov-fail-under=85",
        "--no-cov-on-fail",
        "ets2-realism audit taint",
        "uv build --wheel --no-build-isolation --offline",
        "--out-dir dist-wheel",
        '--python "$UV_PYTHON"',
        *wheel_smoke_commands,
    )
    for fragment in quality_required:
        assert fragment in quality_block, f"Missing required ci.yml quality fragment: {fragment!r}"
    assert 'python-version: "3.12"' not in quality_block
    assert "--python 3.12" not in quality_block
    assert "--python 3.14" not in quality_block

    compat_block = _extract_job_block(ci_text, "compat-py312")
    compat_required = (
        "runs-on: ubuntu-latest",
        "timeout-minutes: 15",
        "permissions:",
        "contents: read",
        "persist-credentials: false",
        "actions/checkout@",
        "astral-sh/setup-uv@",
        'python-version: "3.12"',
        'UV_PYTHON: "3.12"',
        "uv sync --locked",
        "not live_network and not local_ets2 and not local_promods",
        "uv build --wheel --no-build-isolation --offline",
        "--out-dir dist-wheel",
        '--python "$UV_PYTHON"',
        *wheel_smoke_commands,
    )
    for fragment in compat_required:
        assert fragment in compat_block, (
            f"Missing required ci.yml compat-py312 fragment: {fragment!r}"
        )
    assert "--python 3.12" not in compat_block
    assert "--python 3.14" not in compat_block
    # Both smoke scripts must be verbatim identical once parameterized via $UV_PYTHON.
    smoke_marker = "        run: |\n          set -euo pipefail\n"
    assert smoke_marker in quality_block and smoke_marker in compat_block
    assert quality_block.split(smoke_marker, 1)[1].rstrip() == (
        compat_block.split(smoke_marker, 1)[1].rstrip()
    )
    for forbidden in (
        "--cov",
        "--cov-branch",
        "COVERAGE_CORE",
        "ruff",
        "basedpyright",
        "needs:",
        "contents: write",
        "pull-requests: write",
    ):
        assert forbidden not in compat_block, (
            f"Forbidden token {forbidden!r} found in ci.yml compat-py312"
        )


def test_pydantic_distribution_metadata() -> None:
    version_str = importlib.metadata.version("pydantic")
    assert _parse_version_prefix(version_str, 2) >= (2, 14)


def test_phase2_runtime_distribution_metadata() -> None:
    tzdata_version = importlib.metadata.version("tzdata")
    assert _parse_version_prefix(tzdata_version, 2) >= (2025, 2)

    pillow_version = importlib.metadata.version("pillow")
    assert _parse_version_prefix(pillow_version, 2) >= (12, 0)


def test_phase3_runtime_distribution_metadata() -> None:
    httpx_version = importlib.metadata.version("httpx")
    assert _parse_version_prefix(httpx_version, 2) >= (0, 28)

    openpyxl_version = importlib.metadata.version("openpyxl")
    assert _parse_version_prefix(openpyxl_version, 2) >= (3, 1)


def _scan_file_forbidden_imports(
    py_file: pathlib.Path,
    *,
    forbidden_roots: frozenset[str],
    forbidden_ets2r_subpackages: frozenset[str],
) -> list[str]:
    violations: list[str] = []
    tree = ast.parse(py_file.read_text("utf-8"), filename=str(py_file))
    rel = py_file.relative_to(REPO_ROOT).as_posix()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.name
                root = name.split(".", 1)[0]
                if root in forbidden_roots:
                    violations.append(f"{rel}: import {name}")
                for subpkg in forbidden_ets2r_subpackages:
                    if name == f"ets2_realism.{subpkg}" or name.startswith(
                        f"ets2_realism.{subpkg}."
                    ):
                        violations.append(f"{rel}: import {name}")
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level > 0:
                top_rel = module.split(".", 1)[0] if module else ""
                if top_rel in forbidden_ets2r_subpackages:
                    violations.append(f"{rel}: from {'.' * node.level}{module} import ...")
                elif not module:
                    for alias in node.names:
                        if alias.name in forbidden_ets2r_subpackages:
                            violations.append(f"{rel}: from {'.' * node.level} import {alias.name}")
                continue

            root = module.split(".", 1)[0] if module else ""
            if root in forbidden_roots:
                violations.append(f"{rel}: from {module} import ...")
            for subpkg in forbidden_ets2r_subpackages:
                if module == f"ets2_realism.{subpkg}" or module.startswith(
                    f"ets2_realism.{subpkg}."
                ):
                    violations.append(f"{rel}: from {module} import ...")
            if module == "ets2_realism":
                for alias in node.names:
                    if alias.name in forbidden_ets2r_subpackages:
                        violations.append(f"{rel}: from ets2_realism import {alias.name}")
    return violations


def _scan_forbidden_imports(
    pkg_dir: pathlib.Path,
    *,
    forbidden_roots: frozenset[str],
    forbidden_ets2r_subpackages: frozenset[str],
) -> list[str]:
    violations: list[str] = []
    for py_file in sorted(pkg_dir.rglob("*.py")):
        violations.extend(
            _scan_file_forbidden_imports(
                py_file,
                forbidden_roots=forbidden_roots,
                forbidden_ets2r_subpackages=forbidden_ets2r_subpackages,
            )
        )
    return violations


def test_phase5_ast_dag_isolation_walls() -> None:
    """Enforce dynamic AST DAG isolation walls across all subpackages and cli/ (D-05)."""
    src_root = REPO_ROOT / "src" / "ets2_realism"
    online_third_party = frozenset({"httpx", "openpyxl"})

    discovered_subpkgs = sorted(
        entry.name
        for entry in src_root.iterdir()
        if entry.is_dir() and entry.name != "__pycache__" and (entry / "__init__.py").is_file()
    )
    assert len(discovered_subpkgs) >= 11, f"Unexpected subpackage count: {discovered_subpkgs}"

    # 1. All 7 offline domain AST DAG walls.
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

    for subpkg, forbidden_subpkgs in wall_specs.items():
        pkg_dir = src_root / subpkg
        assert pkg_dir.is_dir(), f"Expected subpackage directory {pkg_dir}"
        violations = _scan_forbidden_imports(
            pkg_dir,
            forbidden_roots=online_third_party,
            forbidden_ets2r_subpackages=forbidden_subpkgs,
        )
        assert violations == [], f"AST DAG isolation violation in {subpkg}/: {violations}"

    # 2. audit/ outbound wall: must never import package, merge, publish, validate, or openpyxl.
    audit_dir = src_root / "audit"
    assert audit_dir.is_dir(), f"Expected subpackage directory {audit_dir}"
    audit_outbound_violations = _scan_forbidden_imports(
        audit_dir,
        forbidden_roots=frozenset({"openpyxl"}),
        forbidden_ets2r_subpackages=frozenset({"package", "merge", "publish", "validate"}),
    )
    assert audit_outbound_violations == [], (
        f"Forbidden outbound import in audit/: {audit_outbound_violations}"
    )

    # 3. Universal audit/ quarantine wall across every discovered subpackage (except audit & cli)
    #    plus src/ets2_realism/__init__.py.
    root_init = src_root / "__init__.py"
    assert root_init.is_file(), f"Expected package root init {root_init}"
    root_audit_violations = _scan_file_forbidden_imports(
        root_init,
        forbidden_roots=frozenset(),
        forbidden_ets2r_subpackages=frozenset({"audit"}),
    )
    assert root_audit_violations == [], (
        f"Audit quarantine breach in __init__.py: {root_audit_violations}"
    )

    for subpkg in discovered_subpkgs:
        if subpkg in {"audit", "cli"}:
            continue
        pkg_dir = src_root / subpkg
        audit_violations = _scan_forbidden_imports(
            pkg_dir,
            forbidden_roots=frozenset(),
            forbidden_ets2r_subpackages=frozenset({"audit"}),
        )
        assert audit_violations == [], f"Audit quarantine breach in {subpkg}/: {audit_violations}"

    # 4. Top-of-DAG cli/ wall: NO domain subpackage (including audit/) nor __init__.py may
    #    ever import ets2_realism.cli.
    root_cli_violations = _scan_file_forbidden_imports(
        root_init,
        forbidden_roots=frozenset(),
        forbidden_ets2r_subpackages=frozenset({"cli"}),
    )
    assert root_cli_violations == [], (
        f"Top-of-DAG cli/ breach in __init__.py: {root_cli_violations}"
    )

    for subpkg in discovered_subpkgs:
        if subpkg == "cli":
            continue
        pkg_dir = src_root / subpkg
        cli_violations = _scan_forbidden_imports(
            pkg_dir,
            forbidden_roots=frozenset(),
            forbidden_ets2r_subpackages=frozenset({"cli"}),
        )
        assert cli_violations == [], f"Top-of-DAG cli/ wall breach in {subpkg}/: {cli_violations}"

    # 5. Intra-cli/ quarantine wall: ONLY src/ets2_realism/cli/audit_cmd.py may import
    #    ets2_realism.audit.
    cli_dir = src_root / "cli"
    audit_cmd_file = cli_dir / "audit_cmd.py"
    assert audit_cmd_file.is_file(), f"Expected quarantined audit CLI module {audit_cmd_file}"
    assert (
        _scan_file_forbidden_imports(
            audit_cmd_file,
            forbidden_roots=frozenset(),
            forbidden_ets2r_subpackages=frozenset({"audit"}),
        )
        != []
    ), "Expected cli/audit_cmd.py to import ets2_realism.audit"

    for py_file in sorted(cli_dir.rglob("*.py")):
        if py_file == audit_cmd_file:
            continue
        intra_cli_violations = _scan_file_forbidden_imports(
            py_file,
            forbidden_roots=frozenset(),
            forbidden_ets2r_subpackages=frozenset({"audit"}),
        )
        assert intra_cli_violations == [], (
            f"Intra-cli audit quarantine breach in {py_file.name}: {intra_cli_violations}"
        )


def test_paths_module_is_stdlib_only_leaf() -> None:
    """Enforce stdlib-only imports and zero relative imports on ``paths.py`` (D-02, D-05)."""
    paths_file = REPO_ROOT / "src" / "ets2_realism" / "paths.py"
    assert paths_file.is_file(), f"Expected leaf module {paths_file}"

    allowed_roots = sys.stdlib_module_names | {"__future__"}
    tree = ast.parse(paths_file.read_text("utf-8"), filename=str(paths_file))
    violations: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".", 1)[0]
                if root not in allowed_roots:
                    violations.append(f"import {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level > 0:
                violations.append(f"from {'.' * node.level}{module} import ...")
                continue
            root = module.split(".", 1)[0]
            if root not in allowed_roots:
                violations.append(f"from {module} import ...")

    assert violations == [], f"Non-stdlib or relative import in paths.py: {violations}"
