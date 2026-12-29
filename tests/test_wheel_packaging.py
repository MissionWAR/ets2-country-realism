"""Offline standalone wheel build, clean-room ZIP audit, and isolated CLI smoke tests."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import sysconfig
import textwrap
import tomllib
import zipfile
from pathlib import Path
from typing import Final, cast

import pytest
from hatchling.build import build_wheel

import ets2_realism

REPO_ROOT: Final[Path] = Path(__file__).resolve().parent.parent
MAX_WHEEL_BYTES: Final[int] = 1 * 1024 * 1024
EXPECTED_DATA_PREFIX: Final[str] = "_ets2_realism_data/"
EXPECTED_BUNDLED_FILE_COUNT: Final[int] = 240


def _load_expected_version() -> str:
    raw = cast(
        dict[str, object],
        tomllib.loads((REPO_ROOT / "pyproject.toml").read_text("utf-8")),
    )
    project_obj = raw.get("project")
    assert isinstance(project_obj, dict)
    project = cast(dict[str, object], project_obj)
    version_value = project.get("version")
    assert isinstance(version_value, str)
    assert bool(version_value.strip()), "[project].version must be non-empty"
    return version_value


EXPECTED_VERSION: Final[str] = _load_expected_version()


def _write_deterministic_zip(path: Path, entries: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in sorted(entries):
            zi = zipfile.ZipInfo(filename=rel, date_time=(1980, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, entries[rel])
    return path


def _create_synthetic_promods_eu_def(target: Path) -> Path:
    """Create a minimal clean-room synthetic ProMods EU def archive for offline smoke testing."""
    uk_promods_sui = (
        b"country_data : country.data.uk\n{\n"
        b"\tcountry_id: 10\n"
        b'\tname: "United Kingdom"\n'
        b'\tname_localized: "@@uk@@"\n'
        b'\tcountry_code: "UK"\n'
        b"\tiso_country_code: gbr\n"
        b"\tpos: (-50000, 0, -15000)\n"
        b"\tfuel_price: 1.50\n"
        b"\tlights_mandatory: false\n"
        b"\tdriving_tired_offence: true\n"
        b"\timperial_units: true\n"
        b"\tleftside_traffic: true\n"
        b"\ttime_zone: 60\n"
        b'\ttime_zone_name: "@@tz_bst@@"\n'
        b"\tmass_limit_per_axle_count[]: 18000\n"
        b"\tmass_limit_per_axle_count[]: 26000\n"
        b"\tmass_limit_per_axle_count[]: 38000\n"
        b"\tmass_limit_per_axle_count[]: 40000\n"
        b"\tmass_limit_per_axle_count[]: 44000\n"
        b'\tregions[]: "scotland"\n'
        b'\tregions[]: "wales"\n'
        b"\tregion_areas[]: (-60000, -40000, -30000, -20000)\n"
        b"\tregion_areas[]: (-58000, -50000, -18000, -12000)\n"
        b"}\n"
    )
    ireland_sui = (
        b"country_data : country.data.ireland\n{\n"
        b"\tcountry_id: 27\n"
        b'\tname: "Ireland"\n'
        b'\tcountry_code: "IRL"\n'
        b"\tiso_country_code: irl\n"
        b"\tfuel_price: 1.60\n"
        b"\tlights_mandatory: false\n"
        b"\tdriving_tired_offence: true\n"
        b"\tleftside_traffic: true\n"
        b"\ttime_zone: 60\n"
        b'\ttime_zone_name: "IST"\n'
        b"\tmass_limit_per_axle_count[]: 18000\n"
        b"\tmass_limit_per_axle_count[]: 26000\n"
        b"\tmass_limit_per_axle_count[]: 36000\n"
        b"\tmass_limit_per_axle_count[]: 40000\n"
        b"}\n"
    )
    ireland_spd = (
        b"SiiNunit\n{\n"
        b"country_speed_limit : .speed_limit.car\n{\n"
        b"\tvehicle_speed_class: car\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 80\n\turban_limit[]: 50\n"
        b"\tlane_speed_class[]: expressway\n\tlimit[]: 100\n\turban_limit[]: 50\n"
        b"\tlane_speed_class[]: motorway\n\tlimit[]: 120\n\turban_limit[]: 50\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.truck\n{\n"
        b"\tvehicle_speed_class: truck\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 80\n\turban_limit[]: 50\n\tmax_limit[]: 80\n"
        b"\tlane_speed_class[]: expressway\n\tlimit[]: 80\n\turban_limit[]: 50\n\tmax_limit[]: 80\n"
        b"\tlane_speed_class[]: motorway\n\tlimit[]: 90\n\turban_limit[]: 50\n\tmax_limit[]: 90\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.bus\n{\n"
        b"\tvehicle_speed_class: bus\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 80\n\turban_limit[]: 50\n"
        b"\tlane_speed_class[]: expressway\n\tlimit[]: 100\n\turban_limit[]: 50\n"
        b"\tlane_speed_class[]: motorway\n\tlimit[]: 100\n\turban_limit[]: 50\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.train\n{\n"
        b"\tvehicle_speed_class: train\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 120\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.tram\n{\n"
        b"\tvehicle_speed_class: tram\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 45\n"
        b"}\n}\n"
    )
    pm_fuel_loc = (
        b"SiiNunit\n{\n"
        b"localization_db : .pm_fuel\n{\n"
        b'\tkey[]: "fp_de_diesel_v4"\n'
        b'\tval[]: "160.<sup>0</sup>"\n'
        b"}\n}\n"
    )
    return _write_deterministic_zip(
        target,
        {
            "def/country.promods.sii": b'SiiNunit\n{\n@include "country/ireland.sui"\n}\n',
            "def/country/uk.sui": uk_promods_sui,
            "def/country/ireland.sui": ireland_sui,
            "def/country/ireland/speed_limits.sii": ireland_spd,
            "locale/en_gb/local_module.pm_fuel.sii": pm_fuel_loc,
        },
    )


def _snapshot_tree(root: Path) -> dict[str, tuple[int, int]]:
    return {
        path.relative_to(root).as_posix(): (path.stat().st_size, path.stat().st_mtime_ns)
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _dedup_site_paths(isolated_site: Path) -> list[str]:
    candidates: list[str] = [str(isolated_site)]
    for scheme_key in ("purelib", "platlib"):
        raw = sysconfig.get_path(scheme_key)
        if raw:
            candidates.append(raw)
    result: list[str] = []
    seen: set[str] = set()
    for item in candidates:
        norm = os.path.normcase(os.path.abspath(item))
        if norm not in seen:
            seen.add(norm)
            result.append(item)
    return result


@pytest.fixture(scope="module")
def built_wheel_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Build a real standalone wheel offline via Hatchling into an isolated temp directory."""
    dist_dir = tmp_path_factory.mktemp("wheel_build") / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    prev_cwd = Path.cwd()
    try:
        os.chdir(REPO_ROOT)
        wheel_filename = build_wheel(str(dist_dir))
    finally:
        os.chdir(prev_cwd)

    wheel_path = dist_dir / wheel_filename
    assert wheel_path.is_file()
    assert wheel_path.name.startswith(f"ets2_country_realism-{EXPECTED_VERSION}-")
    assert wheel_path.suffix == ".whl"
    return wheel_path


def test_wheel_zip_clean_room_inventory_and_size(built_wheel_path: Path) -> None:
    """Verify wheel size < 1 MiB, exact 240 clean-room payloads, and zero taint/shadowing."""
    wheel_size = built_wheel_path.stat().st_size
    assert 0 < wheel_size < MAX_WHEEL_BYTES, (
        f"Expected compressed wheel < {MAX_WHEEL_BYTES} bytes, got {wheel_size}"
    )

    with zipfile.ZipFile(built_wheel_path, "r") as zf:
        file_names = [info.filename for info in zf.infolist() if not info.is_dir()]

    file_set = set(file_names)

    # Zero proprietary SCS/SII/SUI assets anywhere in the wheel (ETS2R-INV-LICENSE-TAINT).
    tainted = [name for name in file_names if name.lower().endswith((".sii", ".sui", ".scs"))]
    assert tainted == [], f"Unexpected proprietary archive/unit files in wheel: {tainted}"

    # Zero Hatchling editable-shadowing paths or mutable CI release-ledger state.
    shadowed = [name for name in file_names if name.startswith("ets2_realism/_bundled_data")]
    assert shadowed == [], f"Unexpected shadowing _bundled_data paths in wheel: {shadowed}"
    published = [name for name in file_names if name.endswith("state/published.json")]
    assert published == [], f"Unexpected mutable state/published.json in wheel: {published}"

    # Core package modules and dist-info metadata must be present.
    assert "ets2_realism/__init__.py" in file_set
    assert "ets2_realism/paths.py" in file_set
    assert f"ets2_country_realism-{EXPECTED_VERSION}.dist-info/METADATA" in file_set

    # Exact 240 clean-room payloads under sibling namespace package _ets2_realism_data.
    bundled_files = [name for name in file_names if name.startswith(EXPECTED_DATA_PREFIX)]
    assert len(bundled_files) == EXPECTED_BUNDLED_FILE_COUNT, (
        f"Expected {EXPECTED_BUNDLED_FILE_COUNT} _ets2_realism_data files, got {len(bundled_files)}"
    )

    required_exact = {
        "_ets2_realism_data/data/mappings/currencies.json",
        "_ets2_realism_data/data/mappings/ets2_countries.json",
        "_ets2_realism_data/data/mappings/country_aliases.json",
        "_ets2_realism_data/data/curated/tier3_fuel_baselines.json",
        "_ets2_realism_data/data/laws/speed_audit_allowlist.json",
        "_ets2_realism_data/data/baselines/ets2_1.62_def/countries.json",
        "_ets2_realism_data/data/baselines/ets2_1.62_def/fuel_boards.json",
        "_ets2_realism_data/data/baselines/ets2_1.62_def/locales.json",
        "_ets2_realism_data/data/baselines/ets2_1.62_def/manifest.json",
        "_ets2_realism_data/data/baselines/ets2_1.62_def/speed_limits.json",
        "_ets2_realism_data/assets/icons/summer.jpg",
        "_ets2_realism_data/assets/icons/winter.jpg",
        "_ets2_realism_data/assets/icons/promods_summer.jpg",
        "_ets2_realism_data/assets/icons/promods_winter.jpg",
        "_ets2_realism_data/state/prices.lock.json",
    }
    missing_required = sorted(required_exact - file_set)
    assert missing_required == [], f"Missing required wheel assets: {missing_required}"

    country_law_entries = [
        name
        for name in bundled_files
        if name.startswith("_ets2_realism_data/data/laws/countries/") and name.endswith(".json")
    ]
    assert len(country_law_entries) == 225

    baseline_entries = [
        name
        for name in bundled_files
        if name.startswith("_ets2_realism_data/data/baselines/ets2_1.62_def/")
        and name.endswith(".json")
    ]
    assert len(baseline_entries) == 5

    icon_entries = [
        name
        for name in bundled_files
        if name.startswith("_ets2_realism_data/assets/icons/") and name.endswith(".jpg")
    ]
    assert len(icon_entries) == 4


def test_editable_install_is_not_shadowed() -> None:
    """Confirm editable uv sync install still imports directly from REPO_ROOT/src/ets2_realism."""
    assert ets2_realism.__file__ is not None
    resolved_pkg_file = Path(ets2_realism.__file__).resolve()
    expected_src_pkg = (REPO_ROOT / "src" / "ets2_realism").resolve()
    assert resolved_pkg_file.is_relative_to(expected_src_pkg), (
        f"Editable install shadowed: {resolved_pkg_file} is not inside {expected_src_pkg}"
    )


def test_isolated_wheel_external_cwd_cli_smoke_matrix(
    built_wheel_path: Path,
    tmp_path: Path,
) -> None:
    """Unpack built wheel and run all 6 CLI workflows via -S from an external CWD."""
    isolated_site = tmp_path / "isolated_site"
    isolated_site.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(built_wheel_path, "r") as zf:
        zf.extractall(isolated_site)

    pre_snapshot = _snapshot_tree(isolated_site)
    assert pre_snapshot, "Unpacked isolated_site should not be empty"

    workdir = tmp_path / "workdir"
    workdir.mkdir(parents=True, exist_ok=True)
    empty_mod = tmp_path / "empty_mod"
    empty_mod.mkdir(parents=True, exist_ok=True)
    out_dir = tmp_path / "out"
    pm_out = tmp_path / "pm_out"

    synthetic_modlist = tmp_path / "modlist.txt"
    synthetic_modlist.write_text("# Clean-room empty modlist for isolated wheel smoke\n", "utf-8")
    synthetic_eu_def = _create_synthetic_promods_eu_def(tmp_path / "promods-eu-def-v285.scs")

    site_paths = _dedup_site_paths(isolated_site)
    config_payload = {
        "site_paths": site_paths,
        "isolated_site": str(isolated_site.resolve()),
        "repo_root": str(REPO_ROOT.resolve()),
        "out_dir": str(out_dir),
        "pm_out": str(pm_out),
        "synthetic_eu_def": str(synthetic_eu_def),
        "synthetic_modlist": str(synthetic_modlist),
        "empty_mod": str(empty_mod),
        "expected_version": EXPECTED_VERSION,
    }

    runner_script = textwrap.dedent(
        """\
        import contextlib
        import io
        import json
        import os
        import sys
        from pathlib import Path

        cfg = json.loads(os.environ["ETS2R_WHEEL_SMOKE_CFG"])
        repo_root = Path(cfg["repo_root"]).resolve()
        isolated_site = Path(cfg["isolated_site"]).resolve()

        # Prepend isolated wheel + venv site-packages without executing .venv .pth hooks.
        sys.path[:0] = cfg["site_paths"]

        import ets2_realism
        import ets2_realism.cli as cli
        import ets2_realism.paths as paths

        assert ets2_realism.__file__ is not None, "ets2_realism.__file__ is None"
        pkg_file = Path(ets2_realism.__file__).resolve()
        assert pkg_file.is_relative_to(isolated_site), (
            f"Expected isolated_site import, got {pkg_file}"
        )
        assert not pkg_file.is_relative_to(repo_root), (
            f"Leaked editable REPO_ROOT import: {pkg_file}"
        )
        assert paths.find_repo_root() is None, (
            f"Expected find_repo_root() is None outside checkout, got {paths.find_repo_root()}"
        )

        def run_cli(argv: list[str]) -> tuple[int, str, str]:
            out_buf = io.StringIO()
            err_buf = io.StringIO()
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                rc = cli.main(argv)
            return rc, out_buf.getvalue(), err_buf.getvalue()

        results: dict[str, object] = {"pkg_file": str(pkg_file)}

        # 1. --version
        rc, out, err = run_cli(["--version"])
        assert rc == 0, f"--version failed ({rc}): {err}"
        expected_ver_line = f"ets2-realism {cfg['expected_version']}"
        assert out.strip() == expected_ver_line, f"Unexpected --version output: {out!r}"
        results["version"] = out.strip()

        # 2. registry validate --json
        rc, out, err = run_cli(["registry", "validate", "--json"])
        assert rc == 0, f"registry validate failed ({rc}): {err}"
        reg_json = json.loads(out)
        assert reg_json["ok"] is True, f"registry validate not ok: {reg_json}"
        assert reg_json["country_count"] == 225, (
            f"Expected 225 countries, got {reg_json['country_count']}"
        )
        results["registry_country_count"] = reg_json["country_count"]

        # 3. package build --edition summer
        out_dir = Path(cfg["out_dir"])
        rc, out, err = run_cli([
            "package",
            "build",
            "--edition",
            "summer",
            "--out-dir",
            str(out_dir),
        ])
        assert rc == 0, f"package build failed ({rc}): stdout={out!r} stderr={err!r}"
        core_zip = out_dir / "local" / "ETS2_Country_Realism_Core_Summer.zip"
        assert core_zip.is_file(), f"Missing core summer zip: {core_zip}"
        results["core_zip_bytes"] = core_zip.stat().st_size

        # 4. validate local
        rc, out, err = run_cli(["validate", "local", str(core_zip)])
        assert rc == 0, f"validate local failed ({rc}): stdout={out!r} stderr={err!r}"
        results["validate_local_rc"] = rc

        # 5. package promods --edition summer
        pm_out = Path(cfg["pm_out"])
        rc, out, err = run_cli([
            "package",
            "promods",
            "--edition",
            "summer",
            "--promods-eu",
            cfg["synthetic_eu_def"],
            "--out-dir",
            str(pm_out),
        ])
        assert rc == 0, f"package promods failed ({rc}): stdout={out!r} stderr={err!r}"
        pm_zips = sorted(p.name for p in pm_out.rglob("*.zip"))
        assert pm_zips, f"Expected ProMods companion zip in {pm_out}"
        results["promods_zips"] = pm_zips

        # 6. compose-local --season summer --dry-run --json
        rc, out, err = run_cli([
            "compose-local",
            "--season",
            "summer",
            "--modlist",
            cfg["synthetic_modlist"],
            "--mod-dir",
            cfg["empty_mod"],
            "--dry-run",
            "--json",
        ])
        assert rc == 0, f"compose-local failed ({rc}): stdout={out!r} stderr={err!r}"
        compose_json = json.loads(out)
        assert compose_json["ok"] is True, f"compose-local not ok: {compose_json}"
        results["compose_ok"] = compose_json["ok"]

        print(json.dumps(results, sort_keys=True))
        """
    )

    clean_env = dict(os.environ)
    for env_key in ("PYTHONPATH", "ETS2_GAME_DIR", "ETS2_MOD_DIR", "ETS2_WORKSHOP_DIR"):
        clean_env.pop(env_key, None)
    clean_env["PYTHONDONTWRITEBYTECODE"] = "1"
    clean_env["PYTHONUTF8"] = "1"
    clean_env["ETS2R_WHEEL_SMOKE_CFG"] = json.dumps(config_payload)

    proc = subprocess.run(
        [sys.executable, "-S", "-c", runner_script],
        cwd=workdir,
        env=clean_env,
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, (
        f"Isolated wheel smoke subprocess failed (rc={proc.returncode}):\n"
        f"--- STDOUT ---\n{proc.stdout}\n"
        f"--- STDERR ---\n{proc.stderr}"
    )

    parsed_obj: object = json.loads(proc.stdout)
    assert isinstance(parsed_obj, dict)
    summary = cast(dict[str, object], parsed_obj)
    assert summary["version"] == f"ets2-realism {EXPECTED_VERSION}"
    assert summary["registry_country_count"] == 225
    assert summary["validate_local_rc"] == 0
    assert summary["compose_ok"] is True

    assert (out_dir / "local" / "ETS2_Country_Realism_Core_Summer.zip").is_file()
    assert list(pm_out.rglob("*.zip"))

    # Verify site-packages read-only invariant: zero files created or modified inside isolated_site.
    post_snapshot = _snapshot_tree(isolated_site)
    assert post_snapshot == pre_snapshot, (
        "isolated_site was mutated during external-CWD CLI execution!\n"
        f"Added: {sorted(set(post_snapshot) - set(pre_snapshot))}\n"
        f"Removed: {sorted(set(pre_snapshot) - set(post_snapshot))}\n"
        f"Changed: {sorted(k for k in pre_snapshot if post_snapshot.get(k) != pre_snapshot[k])}"
    )
