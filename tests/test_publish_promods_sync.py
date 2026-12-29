"""Offline TDD tests for local ProMods ledger isolation, AST purity, and sync orchestration."""

from __future__ import annotations

import ast
import hashlib
import json
import os
import subprocess
import zipfile
import zlib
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
from ets2_realism.registry.loader import serialize_registry_json_bytes
from ets2_realism.registry.models import LaneSpeedOverride, Season
from ets2_realism.registry.snapshot import (
    RealismSnapshot,
    RealismSnapshotCountry,
    RealismSnapshotFuel,
)
from ets2_realism.vfs.types import ProtectedPayloadError, UnsupportedCompressionError
from tests._fixtures import BASELINE_DIR, REPO_ROOT, clone_workshop

_SYNTHETIC_GEORGIA_SUI = (
    "country_data : country.data.georgia\n"
    "{\n"
    "\tcountry_id: 245\n"
    '\tname: "Georgia"\n'
    '\tname_localized: "@@georgia@@"\n'
    '\tcountry_code: "GE"\n'
    '\tiso_country_code: "ge"\n'
    "\tpos: (50000, 0, 20000)\n"
    "\tfuel_price: 1.05\n"
    "\tlights_mandatory: false\n"
    "\timperial_units: false\n"
    "\tdriving_tired_offence: true\n"
    "\ttime_zone: 180\n"
    '\ttime_zone_name: "@@tz_eest@@"\n'
    "\tmass_limit_per_axle_count[]: 18000\n"
    "\tmass_limit_per_axle_count[]: 26000\n"
    "\tmass_limit_per_axle_count[]: 36000\n"
    "\tmass_limit_per_axle_count[]: 40000\n"
    "\tmass_limit_per_axle_count[]: 44000\n"
    "}\n"
)


def _create_synthetic_promods_workshop_tree(
    base_core_workshop_dir: Path,
    dest_dir: Path,
) -> tuple[Path, int]:
    """Clone a valid Core Workshop tree and add ProMods UK regions + synthetic Georgia."""
    workshop_dir = clone_workshop(base_core_workshop_dir, dest_dir)
    country_dir = workshop_dir / "universal" / "def" / "country"
    uk_sui_path = country_dir / "uk.sui"
    uk_text = uk_sui_path.read_text("utf-8")
    assert uk_text.rstrip().endswith("}")
    insert_idx = uk_text.rfind("}")
    uk_patched = (
        uk_text[:insert_idx]
        + '\tregions[]: "scotland"\n'
        + '\tregions[]: "wales"\n'
        + uk_text[insert_idx:]
    )
    uk_sui_path.write_bytes(uk_patched.encode())
    (country_dir / "georgia.sui").write_bytes(_SYNTHETIC_GEORGIA_SUI.encode())
    georgia_spd_dir = country_dir / "georgia"
    georgia_spd_dir.mkdir(parents=True, exist_ok=True)
    germany_spd_bytes = (country_dir / "germany" / "speed_limits.sii").read_bytes()
    (georgia_spd_dir / "speed_limits.sii").write_bytes(germany_spd_bytes)
    file_count = sum(1 for p in workshop_dir.rglob("*") if p.is_file())
    return workshop_dir, file_count


def _write_synthetic_snapshot_dir(
    snapshots_dir: Path,
    *,
    edition: Season = "summer",
    anchor_date: str = "2026-07-01",
) -> tuple[Path, str]:
    """Write a schema_version=1 RealismSnapshot JSON + SHA256SUMS.txt."""
    snapshots_dir.mkdir(parents=True, exist_ok=True)
    lanes = [
        LaneSpeedOverride(lane_speed_class="local_road", limit=100, urban_limit=50),
        LaneSpeedOverride(lane_speed_class="expressway", limit=100, urban_limit=50),
        LaneSpeedOverride(lane_speed_class="motorway", limit=130, urban_limit=80),
    ]
    truck_lanes = [
        LaneSpeedOverride(lane_speed_class="local_road", limit=60, urban_limit=50, max_limit=60),
        LaneSpeedOverride(lane_speed_class="expressway", limit=80, urban_limit=50, max_limit=80),
        LaneSpeedOverride(lane_speed_class="motorway", limit=80, urban_limit=80, max_limit=80),
    ]
    snapshot = RealismSnapshot(
        schema_version=1,
        edition=edition,
        anchor_date=anchor_date,
        baseline_game_version="1.62.3.3s",
        countries={
            "DE": RealismSnapshotCountry(
                iso2="DE",
                iso3="deu",
                ets2_slug="germany",
                iana_timezone="Europe/Berlin",
                time_zone=120,
                time_zone_name="@@tz_cest@@",
                observes_dst=True,
                lights_mandatory=False,
                driving_tired_offence=True,
                imperial_units=False,
                mass_limit_per_axle_count=[18000, 26000, 36000, 40000, 40000],
                speed_limits={"car": lanes, "truck": truck_lanes, "bus": truck_lanes},
                fuel=RealismSnapshotFuel(
                    currency="EUR",
                    eur_per_liter=1.65,
                    local_prices={"diesel": 1.65},
                    source="ec_wob",
                ),
            )
        },
    )
    snap_name = f"realism-snapshot-{edition}.json"
    snap_path = snapshots_dir / snap_name
    raw = serialize_registry_json_bytes(snapshot)
    snap_path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    checksums_path = snapshots_dir / "SHA256SUMS.txt"
    checksums_path.write_bytes(f"{digest}  {snap_name}\n".encode())
    return snapshots_dir, digest


def test_tracer_local_promods_sync_end_to_end_and_idempotent(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    """Vertical tracer: fake ProModsBuildCallback -> profile=promods VDF -> receipt -> ledger."""
    from ets2_realism.publish.promods_sync import (
        ProModsBuildOutput,
        ProModsSyncConfig,
        load_local_promods_ledger,
        run_local_promods_sync,
    )
    from ets2_realism.publish.steamcmd import load_publish_receipt

    snapshots_dir, expected_snap_sha = _write_synthetic_snapshot_dir(
        tmp_path / "snapshots",
        edition="summer",
        anchor_date="2026-07-01",
    )
    promods_state_path = tmp_path / "state" / "promods_published.local.json"
    receipts_dir = tmp_path / "receipts"
    fake_steamcmd = tmp_path / "steamcmd" / "steamcmd.exe"
    fake_steamcmd.parent.mkdir(parents=True, exist_ok=True)
    fake_steamcmd.write_bytes(b"fake")

    build_calls: list[tuple[Season, str | None, bool]] = []
    steamcmd_calls: list[list[str]] = []

    def fake_builder(
        edition: Season,
        *,
        out_dir: Path,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput:
        assert snapshot_path is not None and snapshot_path.is_file()
        assert checksums_path is not None and checksums_path.is_file()
        assert baseline_dir is not None
        build_calls.append((edition, package_version, require_all_packs))
        workshop_dir, file_count = _create_synthetic_promods_workshop_tree(
            session_core_editions[edition].workshop_dir,
            out_dir / f"workshop_{edition}",
        )
        return ProModsBuildOutput(
            edition=edition,
            package_version=package_version or "1.62-2026.52",
            packs_discovered=[
                "promods_eu_def",
                "promods_eu_assets",
                "promods_tgs_defmap",
                "promods_me_defmap",
                "promods_ma_defmap",
            ],
            countries_patched=37,
            vanilla_countries_emitted=36,
            promods_countries_emitted=1,
            pm_fuel_modules_emitted=["pm_fuel", "pm_me_fuel", "pm_tgs_fuel"],
            workshop_dir=workshop_dir,
            workshop_file_count=file_count,
            validation_ok=True,
        )

    def fake_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = None,
        errors: str | None = None,
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        cwd: str | Path | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        del capture_output, text, encoding, errors, timeout, env, cwd, check
        cmd = [str(a) for a in args]
        steamcmd_calls.append(cmd)
        if "+quit" in cmd:
            return subprocess.CompletedProcess(
                args=cmd,
                returncode=0,
                stdout="Steam Console Client\n",
                stderr="",
            )
        return subprocess.CompletedProcess(
            args=cmd,
            returncode=0,
            stdout=(
                "Logging in user 'maintainer_user'...\n"
                "Logged in OK\n"
                "Preparing update...\n"
                "Uploading content...\n"
                "Committing update...Success.\n"
                "PublishedFileID 3846827813\n"
            ),
            stderr="",
        )

    cfg = ProModsSyncConfig(
        target_editions=("summer",),
        item_ids={"summer": 3846827813},
        promods_state_path=promods_state_path,
        receipts_dir=receipts_dir,
        snapshots_dir=snapshots_dir,
        baseline_dir=BASELINE_DIR,
        steamcmd_executable=fake_steamcmd,
        steam_username="maintainer_user",
        layout="dir",
        require_all_packs=True,
        dry_run=False,
        force=False,
        build_date=date(2026, 12, 25),
    )

    outcomes, finalization = run_local_promods_sync(
        cfg,
        promods_builder=fake_builder,
        runner=fake_runner,
    )

    assert outcomes["summer"].status == "uploaded", outcomes["summer"].error_summary
    assert outcomes["summer"].publishedfileid == 3846827813
    assert outcomes["summer"].package_version == "1.62-2026.52"
    assert outcomes["summer"].snapshot_sha256 == expected_snap_sha
    assert outcomes["summer"].countries_patched == 37
    assert outcomes["summer"].packs_discovered == [
        "promods_eu_def",
        "promods_eu_assets",
        "promods_tgs_defmap",
        "promods_me_defmap",
        "promods_ma_defmap",
    ]
    assert outcomes["summer"].pm_fuel_modules_emitted == [
        "pm_fuel",
        "pm_me_fuel",
        "pm_tgs_fuel",
    ]
    assert outcomes["summer"].receipt is not None
    assert outcomes["summer"].receipt.ok is True
    assert outcomes["winter"].status == "skipped_not_targeted"

    receipt_path = receipts_dir / "promods-summer-receipt.json"
    assert receipt_path.is_file()
    persisted_receipt = load_publish_receipt(receipt_path)
    assert persisted_receipt.ok is True
    assert persisted_receipt.publishedfileid == 3846827813

    assert finalization is not None
    assert finalization.wrote_ledger is True
    assert finalization.advanced_editions == ["summer"]
    assert promods_state_path.is_file()

    ledger = load_local_promods_ledger(promods_state_path, missing_ok=False)
    assert ledger.schema_version == 1
    summer_state = ledger.editions["summer"]
    assert summer_state.package_version == "1.62-2026.52"
    assert summer_state.snapshot_sha256 == expected_snap_sha
    assert summer_state.vanilla_country_count == 36
    assert summer_state.promods_country_count == 1
    assert summer_state.country_count == 37
    assert summer_state.packs_discovered == [
        "promods_eu_def",
        "promods_eu_assets",
        "promods_tgs_defmap",
        "promods_me_defmap",
        "promods_ma_defmap",
    ]
    assert summer_state.pm_fuel_modules_emitted == [
        "pm_fuel",
        "pm_me_fuel",
        "pm_tgs_fuel",
    ]
    assert len(steamcmd_calls) == 2

    # Second idempotent run with identical payload must skip upload with zero SteamCMD calls.
    outcomes_2, finalization_2 = run_local_promods_sync(
        cfg,
        promods_builder=fake_builder,
        runner=fake_runner,
    )
    assert outcomes_2["summer"].status == "skipped_unchanged"
    assert outcomes_2["summer"].payload_sha256 == summer_state.payload_sha256
    assert outcomes_2["summer"].package_version == "1.62-2026.52"
    assert finalization_2 is not None
    assert finalization_2.wrote_ledger is False
    assert len(steamcmd_calls) == 2

    # Sanity-check expected canonical hash helper is non-empty and deterministic.
    sample_dir, _ = _create_synthetic_promods_workshop_tree(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "verify_hash",
    )
    assert compute_workshop_canonical_sha256(sample_dir) == summer_state.payload_sha256

    # Verify .gitignore protects state/promods_published.local.json.
    gitignore_text = (REPO_ROOT / ".gitignore").read_text("utf-8")
    assert "state/promods_published.local.json" in gitignore_text
    chk = subprocess.run(
        ["git", "check-ignore", "-v", "state/promods_published.local.json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert chk.returncode == 0


def _sample_promods_edition_state(
    *,
    payload_sha256: str = "a" * 64,
    snapshot_sha256: str = "b" * 64,
    package_version: str = "1.62-2026.52",
) -> promods_sync_mod.LocalProModsEditionState:
    return promods_sync_mod.LocalProModsEditionState(
        anchor_date="2026-07-01",
        baseline_game_version="1.62.3.3s",
        country_count=78,
        vanilla_country_count=36,
        promods_country_count=42,
        file_count=512,
        package_version=package_version,
        payload_sha256=payload_sha256,
        snapshot_sha256=snapshot_sha256,
        packs_discovered=[
            "promods_eu_def",
            "promods_eu_assets",
            "promods_tgs_defmap",
            "promods_me_defmap",
            "promods_ma_defmap",
        ],
        pm_fuel_modules_emitted=["pm_fuel", "pm_me_fuel", "pm_tgs_fuel"],
    )


def test_local_promods_ledger_round_trip_and_strict_hygiene(tmp_path: Path) -> None:
    """PMSYNC-02: LocalProModsLedger v1 round-trips LF no-BOM JSON and rejects corrupt inputs."""
    ledger_path = tmp_path / "state" / "promods_published.local.json"
    assert promods_sync_mod.load_local_promods_ledger(ledger_path, missing_ok=True) == (
        promods_sync_mod.LocalProModsLedger()
    )
    with pytest.raises(FileNotFoundError):
        promods_sync_mod.load_local_promods_ledger(ledger_path, missing_ok=False)

    ledger = promods_sync_mod.LocalProModsLedger(
        editions={"summer": _sample_promods_edition_state()}
    )
    raw = promods_sync_mod.write_local_promods_ledger(ledger, ledger_path)
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw
    assert raw.endswith(b"\n")
    assert ledger_path.read_bytes() == raw

    loaded = promods_sync_mod.load_local_promods_ledger(ledger_path, missing_ok=False)
    assert loaded == ledger
    assert loaded.schema_version == 1

    # Reject UTF-8 BOM
    bom_path = tmp_path / "bom.local.json"
    bom_path.write_bytes(b"\xef\xbb\xbf" + raw)
    with pytest.raises(ValueError, match="UTF-8 BOM"):
        promods_sync_mod.load_local_promods_ledger(bom_path, missing_ok=False)

    # Reject CRLF
    crlf_path = tmp_path / "crlf.local.json"
    crlf_path.write_bytes(raw.replace(b"\n", b"\r\n"))
    with pytest.raises(ValueError, match="LF line endings"):
        promods_sync_mod.load_local_promods_ledger(crlf_path, missing_ok=False)

    # Reject extra unknown top-level keys (extra="forbid")
    extra_payload = json.loads(raw.decode("utf-8"))
    extra_payload["unexpected_key"] = True
    extra_path = tmp_path / "extra.local.json"
    extra_path.write_bytes((json.dumps(extra_payload, indent=2) + "\n").encode())
    with pytest.raises(ValidationError):
        promods_sync_mod.load_local_promods_ledger(extra_path, missing_ok=False)

    # Reject invalid hex SHA-256
    with pytest.raises(ValidationError):
        _sample_promods_edition_state(payload_sha256="not-a-sha256")

    # Reject writing onto a directory target cleanly with ValueError
    dir_target = tmp_path / "promods_dir_target"
    dir_target.mkdir()
    with pytest.raises(ValueError, match=r"regular file|directory"):
        promods_sync_mod.write_local_promods_ledger(ledger, dir_target)


def test_assert_promods_state_isolated_and_symlink_guards(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PMSYNC-02: refuse published.json, resolved Core collisions, and symlinks/junctions."""
    core_path = tmp_path / "state" / "published.json"
    custom_core = tmp_path / "custom_core_ledger.json"

    # Case-insensitive published.json filename always refused, even in arbitrary dirs
    with pytest.raises(ValueError, match="published\\.json"):
        promods_sync_mod.assert_promods_state_isolated(tmp_path / "published.json")
    with pytest.raises(ValueError, match="published\\.json"):
        promods_sync_mod.assert_promods_state_isolated(tmp_path / "Published.JSON")

    # Resolved-path equality with custom core_state_path refused
    with pytest.raises(ValueError, match="Core ledger path"):
        promods_sync_mod.assert_promods_state_isolated(custom_core, core_state_path=custom_core)

    # Distinct local path allowed
    local_path = tmp_path / "state" / "promods_published.local.json"
    promods_sync_mod.assert_promods_state_isolated(local_path, core_state_path=core_path)

    # Symlink / junction guard on ledger path and parent directory (deterministic via monkeypatch)
    def _match_ledger_path(p: Path) -> bool:
        return p == local_path

    def _match_parent_path(p: Path) -> bool:
        return p == local_path.parent

    def _match_none(_p: Path) -> bool:
        return False

    monkeypatch.setattr(promods_sync_mod, "is_dir_junction", _match_ledger_path)
    with pytest.raises(ValueError, match="symlink or junction"):
        promods_sync_mod.assert_promods_state_isolated(local_path, core_state_path=core_path)

    monkeypatch.setattr(promods_sync_mod, "is_dir_junction", _match_parent_path)
    with pytest.raises(ValueError, match="parent directory must not be a symlink or junction"):
        promods_sync_mod.assert_promods_state_isolated(local_path, core_state_path=core_path)
    monkeypatch.setattr(promods_sync_mod, "is_dir_junction", _match_none)

    # Exercise real OS symlink when host permits symlink creation
    real_target = tmp_path / "real_target.json"
    real_target.write_bytes(b"{}\n")
    link_path = tmp_path / "symlink_promods.local.json"
    try:
        os.symlink(real_target, link_path)
    except OSError:
        pass
    else:
        with pytest.raises(ValueError, match="symlink or junction"):
            promods_sync_mod.assert_promods_state_isolated(link_path, core_state_path=core_path)


def test_resolve_next_package_version_structural_compatibility_with_local_promods_state() -> None:
    """PMSYNC-02: resolve_next_package_version() accepts LocalProModsEditionState directly."""
    build_day = date(2026, 12, 25)  # ISO week 2026-W52
    sha_v1 = "1" * 64
    sha_v2 = "2" * 64

    v_initial, changed_initial = resolve_next_package_version(None, sha_v1, build_day)
    assert (v_initial, changed_initial) == ("1.62-2026.52", True)

    state_v1 = _sample_promods_edition_state(payload_sha256=sha_v1, package_version=v_initial)
    assert resolve_next_package_version(state_v1, sha_v1, build_day) == ("1.62-2026.52", False)

    v_bump2, changed_2 = resolve_next_package_version(state_v1, sha_v2, build_day)
    assert (v_bump2, changed_2) == ("1.62-2026.52.2", True)

    state_v2 = _sample_promods_edition_state(
        payload_sha256=sha_v1,
        package_version="1.62-2026.52.2",
    )
    assert resolve_next_package_version(state_v2, sha_v2, build_day) == ("1.62-2026.52.3", True)

    state_v9 = _sample_promods_edition_state(
        payload_sha256=sha_v1,
        package_version="1.62-2026.52.9",
    )
    assert resolve_next_package_version(state_v9, sha_v2, build_day) == ("1.62-2026.52.10", True)

    # Next ISO week resets suffix cleanly
    next_week = date(2027, 1, 1)  # 2026-W53
    assert resolve_next_package_version(state_v9, sha_v2, next_week) == ("1.62-2026.53", True)


def test_publish_promods_sync_ast_purity_and_ruf022_all() -> None:
    """PMSYNC-02: publish/promods_sync.py obeys AST walls, zero print(), and RUF022 __all__."""
    src_path = REPO_ROOT / "src" / "ets2_realism" / "publish" / "promods_sync.py"
    tree = ast.parse(src_path.read_text("utf-8"), filename=str(src_path))
    forbidden_roots = {"logging", "httpx", "openpyxl"}
    forbidden_subpkgs = {"fetch", "merge", "audit", "cli"}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                assert parts[0] not in forbidden_roots, f"Forbidden import: {alias.name}"
                if parts[0] == "ets2_realism" and len(parts) > 1:
                    assert parts[1] not in forbidden_subpkgs, f"Forbidden import: {alias.name}"
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            parts = node.module.split(".")
            assert parts[0] not in forbidden_roots, f"Forbidden import: {node.module}"
            if parts[0] == "ets2_realism" and len(parts) > 1:
                assert parts[1] not in forbidden_subpkgs, f"Forbidden import: {node.module}"
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "print"
        ):
            raise AssertionError("publish/promods_sync.py must never call print()")

    exported = promods_sync_mod.__all__
    assert len(exported) == len(set(exported)), "Duplicate entries in promods_sync.__all__"
    assert exported == sorted(
        exported,
        key=lambda name: (0 if name.isupper() else (1 if name[:1].isupper() else 2), name),
    )


def test_gitignore_ignores_local_promods_ledger() -> None:
    """PMSYNC-02: .gitignore protects state/promods_published.local.json from Git tracking."""
    gitignore_lines = (REPO_ROOT / ".gitignore").read_text("utf-8").splitlines()
    assert "state/promods_published.local.json" in gitignore_lines

    result = subprocess.run(
        ["git", "check-ignore", "-v", "state/promods_published.local.json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert ".gitignore" in result.stdout
    assert "state/promods_published.local.json" in result.stdout


def _write_multi_edition_snapshot_dir(
    snapshots_dir: Path,
    *,
    editions: Sequence[Season] = ("summer", "winter"),
    anchor_dates: Mapping[Season, str] | None = None,
    fuel_eur: float = 1.65,
    include_checksums: bool = True,
) -> tuple[Path, dict[Season, str]]:
    """Write v1 realism snapshots for multiple editions plus optional SHA256SUMS.txt."""
    snapshots_dir.mkdir(parents=True, exist_ok=True)
    default_anchors: dict[Season, str] = {"summer": "2026-07-15", "winter": "2026-01-15"}
    lanes = [
        LaneSpeedOverride(lane_speed_class="local_road", limit=100, urban_limit=50),
        LaneSpeedOverride(lane_speed_class="expressway", limit=100, urban_limit=50),
        LaneSpeedOverride(lane_speed_class="motorway", limit=130, urban_limit=80),
    ]
    truck_lanes = [
        LaneSpeedOverride(lane_speed_class="local_road", limit=60, urban_limit=50, max_limit=60),
        LaneSpeedOverride(lane_speed_class="expressway", limit=80, urban_limit=50, max_limit=80),
        LaneSpeedOverride(lane_speed_class="motorway", limit=80, urban_limit=80, max_limit=80),
    ]
    digests: dict[Season, str] = {}
    sum_lines: list[str] = []
    for edition in editions:
        anchor = (
            anchor_dates[edition]
            if anchor_dates is not None and edition in anchor_dates
            else default_anchors[edition]
        )
        snapshot = RealismSnapshot(
            schema_version=1,
            edition=edition,
            anchor_date=anchor,
            baseline_game_version="1.62.3.3s",
            countries={
                "DE": RealismSnapshotCountry(
                    iso2="DE",
                    iso3="deu",
                    ets2_slug="germany",
                    iana_timezone="Europe/Berlin",
                    time_zone=120 if edition == "summer" else 60,
                    time_zone_name="@@tz_cest@@" if edition == "summer" else "CET",
                    observes_dst=True,
                    lights_mandatory=False,
                    driving_tired_offence=True,
                    imperial_units=False,
                    mass_limit_per_axle_count=[18000, 26000, 36000, 40000, 40000],
                    speed_limits={"car": lanes, "truck": truck_lanes, "bus": truck_lanes},
                    fuel=RealismSnapshotFuel(
                        currency="EUR",
                        eur_per_liter=fuel_eur,
                        local_prices={"diesel": fuel_eur},
                        source="ec_wob",
                    ),
                )
            },
        )
        snap_name = f"realism-snapshot-{edition}.json"
        raw = serialize_registry_json_bytes(snapshot)
        (snapshots_dir / snap_name).write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        digests[edition] = digest
        sum_lines.append(f"{digest}  {snap_name}\n")

    if include_checksums:
        sum_lines.sort(key=lambda line: line.split("  ", 1)[1])
        (snapshots_dir / "SHA256SUMS.txt").write_bytes("".join(sum_lines).encode("utf-8"))
    return snapshots_dir, digests


def test_resolve_promods_snapshots_three_tier_precedence_and_fail_closed(tmp_path: Path) -> None:
    """PMSYNC-04 (D-10): 3-tier precedence & fail-closed SHA256SUMS.txt across all 3 tiers."""
    from ets2_realism.publish.promods_sync import (
        ResolvedProModsSnapshots,
        resolve_promods_snapshots,
    )

    explicit_dir, explicit_shas = _write_multi_edition_snapshot_dir(
        tmp_path / "explicit", fuel_eur=1.71
    )
    bundle_dir, bundle_shas = _write_multi_edition_snapshot_dir(tmp_path / "bundle", fuel_eur=1.65)
    gh_calls: list[list[str]] = []

    def fake_gh_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = None,
        errors: str | None = None,
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        cwd: str | Path | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        del capture_output, text, encoding, errors, timeout, env, cwd, check
        cmd = [str(a) for a in args]
        gh_calls.append(cmd)
        dir_idx = cmd.index("--dir") + 1
        target_dir = Path(cmd[dir_idx])
        _write_multi_edition_snapshot_dir(target_dir, fuel_eur=1.59)
        return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="ok\n", stderr="")

    # Tier 1: explicit --snapshots-dir wins over bundle and gh (zero gh calls)
    res_t1 = resolve_promods_snapshots(
        targeted_editions=("summer", "winter"),
        allow_gh_fallback=True,
        explicit_snapshots_dir=explicit_dir,
        bundle_snapshots_dir=bundle_dir,
        download_dir=tmp_path / "dl_unused",
        runner=fake_gh_runner,
    )
    assert isinstance(res_t1, ResolvedProModsSnapshots)
    assert res_t1.source == "explicit_dir"
    assert res_t1.snapshot_sha256s == explicit_shas
    assert res_t1.snapshots["summer"].countries["DE"].fuel.eur_per_liter == 1.71
    assert gh_calls == []

    # Tier 2: bundle dist/snapshots/ wins over gh (zero gh calls)
    res_t2 = resolve_promods_snapshots(
        targeted_editions=("summer", "winter"),
        allow_gh_fallback=True,
        explicit_snapshots_dir=None,
        bundle_snapshots_dir=bundle_dir,
        download_dir=tmp_path / "dl_unused_2",
        runner=fake_gh_runner,
    )
    assert res_t2.source == "bundle"
    assert res_t2.snapshot_sha256s == bundle_shas
    assert res_t2.snapshots["winter"].countries["DE"].fuel.eur_per_liter == 1.65
    assert gh_calls == []

    # Tier 3: standalone --promods-only downloads snapshots-latest via gh
    dl_dir = tmp_path / "dl_tier3"
    res_t3 = resolve_promods_snapshots(
        targeted_editions=("summer", "winter"),
        allow_gh_fallback=True,
        explicit_snapshots_dir=None,
        bundle_snapshots_dir=None,
        download_dir=dl_dir,
        runner=fake_gh_runner,
    )
    assert res_t3.source == "gh_release"
    assert res_t3.snapshots["summer"].countries["DE"].fuel.eur_per_liter == 1.59
    assert len(gh_calls) == 1
    assert gh_calls[0][:4] == ["gh", "release", "download", "snapshots-latest"]
    assert "--clobber" in gh_calls[0]
    assert "SHA256SUMS.txt" in gh_calls[0]

    # Fail-closed on ALL 3 tiers when SHA256SUMS.txt is missing (never accept unverified)
    missing_sums_t1, _ = _write_multi_edition_snapshot_dir(
        tmp_path / "no_sums_t1", include_checksums=False
    )
    with pytest.raises(ValueError, match="SHA256SUMS"):
        resolve_promods_snapshots(
            targeted_editions=("summer",),
            allow_gh_fallback=False,
            explicit_snapshots_dir=missing_sums_t1,
            bundle_snapshots_dir=bundle_dir,  # must never blend/fallback across tier boundary
        )

    missing_sums_t2, _ = _write_multi_edition_snapshot_dir(
        tmp_path / "no_sums_t2", include_checksums=False
    )
    with pytest.raises(ValueError, match="SHA256SUMS"):
        resolve_promods_snapshots(
            targeted_editions=("summer",),
            allow_gh_fallback=True,
            bundle_snapshots_dir=missing_sums_t2,
            download_dir=tmp_path / "dl_never_called",
            runner=fake_gh_runner,
        )
    assert len(gh_calls) == 1

    def fake_gh_no_sums(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = None,
        errors: str | None = None,
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        cwd: str | Path | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        del capture_output, text, encoding, errors, timeout, env, cwd, check
        cmd = [str(a) for a in args]
        target_dir = Path(cmd[cmd.index("--dir") + 1])
        _write_multi_edition_snapshot_dir(target_dir, include_checksums=False)
        return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="", stderr="")

    with pytest.raises(ValueError, match="SHA256SUMS"):
        resolve_promods_snapshots(
            targeted_editions=("summer",),
            allow_gh_fallback=True,
            download_dir=tmp_path / "dl_no_sums_t3",
            runner=fake_gh_no_sums,
        )

    # Empty SHA256SUMS.txt fails closed
    empty_sums_dir, _ = _write_multi_edition_snapshot_dir(tmp_path / "empty_sums")
    (empty_sums_dir / "SHA256SUMS.txt").write_bytes(b"")
    with pytest.raises(ValueError, match=r"verification failed|empty|SHA256SUMS"):
        resolve_promods_snapshots(
            targeted_editions=("summer",),
            allow_gh_fallback=False,
            explicit_snapshots_dir=empty_sums_dir,
        )

    # Tampered snapshot digest fails closed across Tier 1, Tier 2, and Tier 3
    tampered_dir, _ = _write_multi_edition_snapshot_dir(tmp_path / "tampered")
    snap_file = tampered_dir / "realism-snapshot-summer.json"
    snap_file.write_bytes(snap_file.read_bytes().replace(b"1.65", b"1.99"))
    with pytest.raises(ValueError, match=r"SHA-256 mismatch|verification failed"):
        resolve_promods_snapshots(
            targeted_editions=("summer",),
            allow_gh_fallback=False,
            explicit_snapshots_dir=tampered_dir,
        )


def test_resolve_promods_snapshots_strict_all_parity_and_symlink_guards(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PMSYNC-04 (D-11): strict all parity blocks gh fallback; symlinks/junctions rejected."""
    from ets2_realism.publish.promods_sync import resolve_promods_snapshots

    gh_called = False

    def exploding_gh_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = None,
        errors: str | None = None,
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        cwd: str | Path | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        nonlocal gh_called
        del args, capture_output, text, encoding, errors, timeout, env, cwd, check
        gh_called = True
        raise AssertionError("gh must NEVER be called when allow_gh_fallback=False")

    # Strict all parity: missing bundle dist/snapshots/ and no --snapshots-dir fails without gh
    with pytest.raises(ValueError, match="snapshots"):
        resolve_promods_snapshots(
            targeted_editions=("summer", "winter"),
            allow_gh_fallback=False,
            explicit_snapshots_dir=None,
            bundle_snapshots_dir=None,
            download_dir=tmp_path / "dl_blocked",
            runner=exploding_gh_runner,
        )
    assert gh_called is False

    # Never blend files across directories (explicit dir has summer only, bundle has winter)
    summer_only_dir, _ = _write_multi_edition_snapshot_dir(
        tmp_path / "summer_only", editions=("summer",)
    )
    bundle_both_dir, _ = _write_multi_edition_snapshot_dir(
        tmp_path / "bundle_both", editions=("summer", "winter")
    )
    with pytest.raises(ValueError, match=r"winter|Missing"):
        resolve_promods_snapshots(
            targeted_editions=("summer", "winter"),
            allow_gh_fallback=False,
            explicit_snapshots_dir=summer_only_dir,
            bundle_snapshots_dir=bundle_both_dir,
        )

    # Junction / symlink rejection on snapshots_dir, SHA256SUMS.txt, and snapshot file
    valid_dir, _ = _write_multi_edition_snapshot_dir(tmp_path / "valid_guard")
    sums_path = valid_dir / "SHA256SUMS.txt"
    snap_path = valid_dir / "realism-snapshot-summer.json"

    def _make_junction_matcher(target: Path) -> object:
        def _matcher(p: Path) -> bool:
            return p == target

        return _matcher

    def _never_junction(_p: Path) -> bool:
        return False

    for bad_target in (valid_dir, sums_path, snap_path):
        monkeypatch.setattr(
            promods_sync_mod,
            "is_dir_junction",
            _make_junction_matcher(bad_target),
        )
        with pytest.raises(ValueError, match="symlink or junction"):
            resolve_promods_snapshots(
                targeted_editions=("summer",),
                allow_gh_fallback=False,
                explicit_snapshots_dir=valid_dir,
            )
    monkeypatch.setattr(promods_sync_mod, "is_dir_junction", _never_junction)

    # Real OS symlink check when host allows creating symlinks
    outside_sums = tmp_path / "outside_sums.txt"
    outside_sums.write_bytes(sums_path.read_bytes())
    sym_dir, _ = _write_multi_edition_snapshot_dir(tmp_path / "sym_test", include_checksums=False)
    sym_sums = sym_dir / "SHA256SUMS.txt"
    try:
        os.symlink(outside_sums, sym_sums)
    except OSError:
        pass
    else:
        with pytest.raises(ValueError, match="symlink or junction"):
            resolve_promods_snapshots(
                targeted_editions=("summer",),
                allow_gh_fallback=False,
                explicit_snapshots_dir=sym_dir,
            )


def test_synthesize_promods_changenote_order_highlights_utf8_bounds_and_zero_leakage() -> None:
    """PMSYNC-04 (D-13): canonical EU,TGS,ME,MA order, highlights, <=8000B UTF-8, zero leakage."""
    from ets2_realism.publish.promods_sync import synthesize_promods_changenote

    bundle_changelog = (
        "# ETS2 Country Realism — Summer Edition Changelog\n\n"
        "## Release Summary\n\n"
        "- **Package Version:** `1.62-2026.52`\n\n"
        "## Changes Since Previous Snapshot\n\n"
        "- **`DE` (`germany`)**: fuel: `1.62 EUR/L` -> `1.65 EUR/L` (build by AliceDev at "
        "C:\\Users\\AliceDev\\Documents\\ETS2\\mod\\promods-def-v275.scs)\n"
        "- **`FR` (`france`)**: synced from /Users/AliceDev/mod/promods-me-defmap.scs\n"
        "- **`PL` (`poland`)**: speed_limits updated from /home/alicedev/work/test.scs\n\n"
        "## 36-Country Fuel Price Summary\n\n"
        "| ISO2 | Currency | EUR/L Diesel |\n"
        "|------|----------|-------------:|\n"
        "| `DE` | EUR | 1.650 |\n"
    )

    note, truncated = synthesize_promods_changenote(
        edition="summer",
        package_version="1.62-2026.52",
        build_date="2026-12-25",
        packs_discovered=[
            "promods_ma_defmap",
            "promods_eu_assets",
            "promods_tgs_defmap",
            "promods_eu_def",
            "promods_me_defmap",
            "promods_me_assets",
            "C:\\Users\\AliceDev\\Documents\\Euro Truck Simulator 2\\mod\\promods-def-v275.scs",
        ],
        countries_patched=78,
        vanilla_countries_emitted=36,
        promods_countries_emitted=42,
        pm_fuel_modules_emitted=["pm_fuel", "pm_me_fuel", "pm_tgs_fuel"],
        snapshot_sha256="4351cc71a0a1" + "0" * 52,
        bundle_changelog_markdown=bundle_changelog,
        steam_username="AliceDev",
    )
    assert truncated is False
    assert len(note.encode("utf-8")) <= 8_000
    assert "ProMods Summer Edition 1.62-2026.52 (2026-12-25)" in note
    assert "Packs: EU, TGS, ME, MA" in note
    assert "Countries Patched: 78 (36 Vanilla+DLC + 42 ProMods)" in note
    assert "ProMods Fuel Modules: pm_fuel, pm_me_fuel, pm_tgs_fuel" in note
    assert "Snapshot SHA-256: 4351cc71a0a1" in note
    assert "DE (germany)" in note
    assert "36-Country Fuel Price Summary" not in note
    # Zero leakage of local paths, .scs archive filenames, or Steam username
    assert "C:\\Users" not in note
    assert "/Users/" not in note
    assert "/home/" not in note
    assert ".scs" not in note.lower()
    assert "alicedev" not in note.lower()

    # Empty / absent / highlight-free bundle changelog still yields valid structured header
    header_only, header_trunc = synthesize_promods_changenote(
        edition="winter",
        package_version="1.62-2026.52",
        build_date="2026-12-25",
        packs_discovered=["promods_eu_def"],
        countries_patched=56,
        vanilla_countries_emitted=36,
        promods_countries_emitted=20,
        pm_fuel_modules_emitted=["pm_fuel"],
        snapshot_sha256="abcdef012345" + "9" * 52,
        bundle_changelog_markdown=None,
    )
    assert header_trunc is False
    assert "ProMods Winter Edition 1.62-2026.52 (2026-12-25)" in header_only
    assert "Packs: EU" in header_only

    # Exact UTF-8 8,000-byte boundary vs 8,001-byte multi-byte truncation
    base_note, base_trunc = synthesize_promods_changenote(
        edition="summer",
        package_version="1.62-2026.52",
        build_date="2026-12-25",
        packs_discovered=["promods_eu_def"],
        countries_patched=37,
        vanilla_countries_emitted=36,
        promods_countries_emitted=1,
        pm_fuel_modules_emitted=["pm_fuel"],
        snapshot_sha256="1234567890ab" + "0" * 52,
        bundle_changelog_markdown="## Changes Since Previous Snapshot\n\n- X\n",
    )
    assert base_trunc is False
    prefix_overhead_bytes = len(base_note.encode("utf-8")) - 1  # subtract the single "X" byte
    # Craft multi-byte payload (2-byte UTF-8 'é') hitting exactly 8,000 UTF-8 bytes
    remaining_for_8000 = 8_000 - prefix_overhead_bytes
    pair_count = remaining_for_8000 // 2
    filler_8000 = ("é" * pair_count) + ("a" * (remaining_for_8000 % 2))
    exact_note, exact_trunc = synthesize_promods_changenote(
        edition="summer",
        package_version="1.62-2026.52",
        build_date="2026-12-25",
        packs_discovered=["promods_eu_def"],
        countries_patched=37,
        vanilla_countries_emitted=36,
        promods_countries_emitted=1,
        pm_fuel_modules_emitted=["pm_fuel"],
        snapshot_sha256="1234567890ab" + "0" * 52,
        bundle_changelog_markdown=f"## Changes Since Previous Snapshot\n\n- {filler_8000}\n",
    )
    assert exact_trunc is False
    assert len(exact_note.encode("utf-8")) == 8_000

    over_note, over_trunc = synthesize_promods_changenote(
        edition="summer",
        package_version="1.62-2026.52",
        build_date="2026-12-25",
        packs_discovered=["promods_eu_def"],
        countries_patched=37,
        vanilla_countries_emitted=36,
        promods_countries_emitted=1,
        pm_fuel_modules_emitted=["pm_fuel"],
        snapshot_sha256="1234567890ab" + "0" * 52,
        bundle_changelog_markdown=f"## Changes Since Previous Snapshot\n\n- {filler_8000}é\n",
    )
    assert over_trunc is True
    over_bytes = over_note.encode("utf-8")
    assert len(over_bytes) <= 8_000
    assert over_bytes.decode("utf-8") == over_note


def _stamp_manifest_for_test(workshop_dir: Path, package_version: str) -> None:
    """Helper for test builders to set initial package_version in universal/manifest.sii."""
    from ets2_realism.sii.document import SiiDocument

    manifest_path = workshop_dir / "universal" / "manifest.sii"
    doc = SiiDocument.parse(manifest_path.read_bytes(), require_siinunit=True)
    mod_unit = doc.get_unit(class_name="mod_package")
    assert mod_unit is not None
    attr = mod_unit.get_scalar("package_version")
    assert attr is not None
    doc.update_attribute_value(attr, f'"{package_version}"')
    manifest_path.write_bytes(doc.to_bytes())


def _make_steam_web_api_payload(publishedfileid: int, time_updated: int) -> bytes:
    payload = {
        "response": {
            "result": 1,
            "resultcount": 1,
            "publishedfiledetails": [
                {
                    "publishedfileid": str(publishedfileid),
                    "result": 1,
                    "time_updated": time_updated,
                    "visibility": 0,
                }
            ],
        }
    }
    return json.dumps(payload).encode("utf-8")


def test_restamp_promods_manifest_version_invariance_and_guards(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PMSYNC-03 (D-12): surgical SiiDocument restamp keeps canonical SHA-256 invariant."""
    from ets2_realism.publish.promods_sync import restamp_promods_manifest_version

    workshop_dir, _ = _create_synthetic_promods_workshop_tree(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "workshop_restamp",
    )
    _stamp_manifest_for_test(workshop_dir, "1.62-2026.51")
    before_sha = compute_workshop_canonical_sha256(workshop_dir)

    # Restamp to new week, then .2, .3, .10 — canonical SHA-256 must stay identical
    for new_ver in ("1.62-2026.52", "1.62-2026.52.2", "1.62-2026.52.3", "1.62-2026.52.10"):
        restamp_promods_manifest_version(
            workshop_dir,
            new_ver,
            expected_canonical_sha256=before_sha,
            baseline_dir=BASELINE_DIR,
        )
        manifest_text = (workshop_dir / "universal" / "manifest.sii").read_text("utf-8")
        assert f'package_version: "{new_ver}"' in manifest_text
        assert compute_workshop_canonical_sha256(workshop_dir) == before_sha

    # Wrong expected canonical SHA-256 fails closed
    with pytest.raises(ValueError, match="canonical SHA-256"):
        restamp_promods_manifest_version(
            workshop_dir,
            "1.62-2026.52.11",
            expected_canonical_sha256="0" * 64,
            baseline_dir=BASELINE_DIR,
        )

    # Control chars / quotes / empty package_version rejected before touching manifest
    for bad_ver in ("", "   ", '1.62-"bad"', "1.62\n2026.52", "1.62\r2026.52", "1.62\x00bad"):
        with pytest.raises(ValueError, match="package_version"):
            restamp_promods_manifest_version(
                workshop_dir,
                bad_ver,
                expected_canonical_sha256=before_sha,
                baseline_dir=BASELINE_DIR,
            )

    # Symlink / junction guard on manifest.sii
    manifest_path = workshop_dir / "universal" / "manifest.sii"

    def _match_manifest(p: Path) -> bool:
        return p == manifest_path

    def _match_none(_p: Path) -> bool:
        return False

    monkeypatch.setattr(promods_sync_mod, "is_dir_junction", _match_manifest)
    with pytest.raises(ValueError, match="symlink or junction"):
        restamp_promods_manifest_version(
            workshop_dir,
            "1.62-2026.52.12",
            expected_canonical_sha256=before_sha,
            baseline_dir=BASELINE_DIR,
        )
    monkeypatch.setattr(promods_sync_mod, "is_dir_junction", _match_none)

    # Missing manifest.sii rejected cleanly
    empty_dir = tmp_path / "missing_manifest"
    empty_dir.mkdir()
    with pytest.raises(ValueError, match="manifest\\.sii"):
        restamp_promods_manifest_version(
            empty_dir,
            "1.62-2026.52",
            expected_canonical_sha256=before_sha,
            baseline_dir=BASELINE_DIR,
        )


def test_run_local_promods_sync_single_build_weekly_restamp_and_build_date(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    """PMSYNC-03 (D-12): single build + restamp on version bump, build_date precedence, dry-run."""
    from ets2_realism.publish.promods_sync import (
        LocalProModsLedger,
        ProModsBuildOutput,
        load_local_promods_ledger,
        run_local_promods_sync,
        write_local_promods_ledger,
    )

    snapshots_dir, _ = _write_multi_edition_snapshot_dir(
        tmp_path / "bundle_snapshots",
        editions=("summer", "winter"),
    )
    changelogs_dir = tmp_path / "bundle_changelogs"
    changelogs_dir.mkdir()
    (changelogs_dir / "CHANGELOG_SUMMER.md").write_bytes(
        b"# ETS2 Country Realism\n\n## Changes Since Previous Snapshot\n\n"
        b"- **`DE` (`germany`)**: weekly fuel update\n"
    )

    promods_state_path = tmp_path / "state" / "promods_published.local.json"
    # Seed week 2026.51 with a DIFFERENT payload_sha256 so week 2026.52 triggers restamp
    write_local_promods_ledger(
        LocalProModsLedger(
            editions={
                "summer": _sample_promods_edition_state(
                    payload_sha256="f" * 64,
                    package_version="1.62-2026.51",
                )
            }
        ),
        promods_state_path,
    )

    fake_steamcmd = tmp_path / "steamcmd" / "steamcmd.exe"
    fake_steamcmd.parent.mkdir(parents=True, exist_ok=True)
    fake_steamcmd.write_bytes(b"fake")

    build_invocations: list[tuple[Season, str | None, bool]] = []
    observed_vdf_texts: list[str] = []
    observed_manifest_versions: list[str] = []

    def single_build_spy(
        edition: Season,
        *,
        out_dir: Path,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput:
        del mod_dir, snapshot_path, checksums_path, baseline_dir
        build_invocations.append((edition, package_version, require_all_packs))
        workshop_dir, file_count = _create_synthetic_promods_workshop_tree(
            session_core_editions[edition].workshop_dir,
            out_dir / f"workshop_{edition}",
        )
        effective_ver = package_version or "1.62-2026.51"
        _stamp_manifest_for_test(workshop_dir, effective_ver)
        return ProModsBuildOutput(
            edition=edition,
            package_version=effective_ver,
            packs_discovered=[
                "promods_eu_def",
                "promods_tgs_defmap",
                "promods_me_defmap",
                "promods_ma_defmap",
            ],
            countries_patched=37,
            vanilla_countries_emitted=36,
            promods_countries_emitted=1,
            pm_fuel_modules_emitted=["pm_fuel", "pm_me_fuel", "pm_tgs_fuel"],
            workshop_dir=workshop_dir,
            workshop_file_count=file_count,
            validation_ok=True,
        )

    def capturing_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = None,
        errors: str | None = None,
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        cwd: str | Path | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        del capture_output, text, encoding, errors, timeout, env, cwd, check
        cmd = [str(a) for a in args]
        if "+quit" in cmd:
            return subprocess.CompletedProcess(
                args=cmd, returncode=0, stdout="Steam Console Client\n", stderr=""
            )
        # Inspect runscript -> VDF -> staged manifest.sii while ephemeral dir is alive
        rs_idx = cmd.index("+runscript") + 1
        rs_text = Path(cmd[rs_idx]).read_text("utf-8")
        for line in rs_text.splitlines():
            if line.startswith("workshop_build_item "):
                vdf_str = line.split(" ", 1)[1].strip().strip('"')
                vdf_text = Path(vdf_str).read_text("utf-8")
                observed_vdf_texts.append(vdf_text)
                for vline in vdf_text.splitlines():
                    if '"contentfolder"' in vline:
                        cf = vline.split('"')[-2].replace("\\\\", "\\")
                        m_text = (Path(cf) / "universal" / "manifest.sii").read_text("utf-8")
                        observed_manifest_versions.append(m_text)
        return subprocess.CompletedProcess(
            args=cmd,
            returncode=0,
            stdout=(
                "Logging in user 'maintainer_user'...\n"
                "Logged in OK\n"
                "Committing update...Success.\n"
                "PublishedFileID 3846827813\n"
            ),
            stderr="",
        )

    # Clock is in 2027-01-01 (2026-W53), but release_summary_build_date is 2026-12-25 (2026-W52):
    # Bundle build_date MUST win over clock() so Core & ProMods ISO weeks match.
    jan_1_2027_epoch = 1798761600.0
    ephemeral_parent = tmp_path / "ephemeral_parent"
    outcomes, finalization = run_local_promods_sync(
        ephemeral_root=ephemeral_parent,
        targeted_editions=("summer",),
        promods_builder=single_build_spy,
        item_ids={"summer": 3846827813},
        allow_gh_snapshot_fallback=False,
        bundle_snapshots_dir=snapshots_dir,
        bundle_changelogs_dir=changelogs_dir,
        release_summary_build_date="2026-12-25",
        promods_state_path=promods_state_path,
        core_state_path=tmp_path / "state" / "published.json",
        receipts_dir=tmp_path / "receipts",
        baseline_dir=BASELINE_DIR,
        steamcmd_executable=fake_steamcmd,
        steam_username="maintainer_user",
        layout="dir",
        require_all_packs=True,
        runner=capturing_runner,
        clock=lambda: jan_1_2027_epoch,
    )

    assert outcomes["summer"].status == "uploaded", outcomes["summer"].error_summary
    assert outcomes["summer"].package_version == "1.62-2026.52"
    # Single build only (initial version was 1.62-2026.51, surgically restamped to 1.62-2026.52)
    assert build_invocations == [("summer", "1.62-2026.51", True)]
    assert len(observed_manifest_versions) == 1
    assert 'package_version: "1.62-2026.52"' in observed_manifest_versions[0]
    assert len(observed_vdf_texts) == 1
    assert "Packs: EU, TGS, ME, MA" in observed_vdf_texts[0]
    assert "weekly fuel update" in observed_vdf_texts[0]
    assert finalization.wrote_ledger is True
    # Ephemeral per-run directory cleaned up in finally:
    assert list(ephemeral_parent.iterdir()) == []

    # Standalone --promods-only dry-run without release_summary_build_date uses clock() -> 2026.53
    # and performs zero SteamCMD calls and zero ledger writes.
    before_ledger = load_local_promods_ledger(promods_state_path, missing_ok=False)
    dry_outcomes, dry_final = run_local_promods_sync(
        ephemeral_root=ephemeral_parent,
        targeted_editions=("summer",),
        promods_builder=single_build_spy,
        item_ids={"summer": 3846827813},
        allow_gh_snapshot_fallback=False,
        snapshots_dir=snapshots_dir,
        release_summary_build_date=None,
        promods_state_path=promods_state_path,
        core_state_path=tmp_path / "state" / "published.json",
        receipts_dir=tmp_path / "receipts",
        baseline_dir=BASELINE_DIR,
        steamcmd_executable=fake_steamcmd,
        steam_username="maintainer_user",
        layout="dir",
        require_all_packs=False,
        force=True,
        dry_run=True,
        runner=capturing_runner,
        clock=lambda: jan_1_2027_epoch,
    )
    assert dry_outcomes["summer"].status == "dry_run_prepared"
    assert dry_outcomes["summer"].package_version == "1.62-2026.52"
    assert build_invocations[-1] == ("summer", "1.62-2026.52", False)
    assert dry_final.wrote_ledger is False
    assert len(observed_vdf_texts) == 1  # zero new SteamCMD invocations
    assert load_local_promods_ledger(promods_state_path, missing_ok=False) == before_ledger


def test_run_local_promods_sync_failure_isolation_selective_ledger_and_smoke_probe(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    """PMSYNC-03 (D-06, D-09): pre-flight & per-edition isolation, selective ledger, smoke probe."""
    from ets2_realism.publish.promods_sync import (
        ProModsBuildOutput,
        load_local_promods_ledger,
        run_local_promods_sync,
    )
    from ets2_realism.publish.smoke_probe import SteamWebApiResponse

    promods_state_path = tmp_path / "state" / "promods_published.local.json"
    core_state_path = tmp_path / "state" / "published.json"
    fake_steamcmd = tmp_path / "steamcmd" / "steamcmd.exe"
    fake_steamcmd.parent.mkdir(parents=True, exist_ok=True)
    fake_steamcmd.write_bytes(b"fake")

    def unused_builder(
        edition: Season,
        *,
        out_dir: Path,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput:
        del edition, out_dir, mod_dir, snapshot_path, checksums_path
        del require_all_packs, baseline_dir, package_version
        raise AssertionError("Builder must not be called on pre-flight snapshot failure")

    # 1. Pre-flight snapshot failure returns structured status="failed" + sanitized error_summary
    #    (never raises unhandled exception, never leaks local path or steam_username)
    missing_dir = tmp_path / "Users" / "AliceDev" / "missing_snaps"
    pf_outcomes, pf_final = run_local_promods_sync(
        ephemeral_root=tmp_path / "eph_pf",
        targeted_editions=("summer", "winter"),
        promods_builder=unused_builder,
        item_ids={"summer": 3846827813, "winter": 3846828948},
        allow_gh_snapshot_fallback=False,
        snapshots_dir=missing_dir,
        promods_state_path=promods_state_path,
        core_state_path=core_state_path,
        baseline_dir=BASELINE_DIR,
        steamcmd_executable=fake_steamcmd,
        steam_username="AliceDev",
    )
    assert pf_outcomes["summer"].status == "failed"
    assert pf_outcomes["winter"].status == "failed"
    assert pf_outcomes["summer"].error_summary is not None
    assert "alicedev" not in pf_outcomes["summer"].error_summary.lower()
    assert ":\\" not in pf_outcomes["summer"].error_summary
    assert pf_final.wrote_ledger is False
    assert pf_final.failed_editions == ["summer", "winter"]

    # 2. Summer upload + smoke probe succeeds while Winter fails strict_smoke_probe (stale ts):
    #    Summer selectively advances state/promods_published.local.json; Winter stays absent.
    snapshots_dir, _ = _write_multi_edition_snapshot_dir(
        tmp_path / "snaps_selective", editions=("summer", "winter")
    )
    probe_calls: list[int] = []
    summer_probe_count = 0

    def fake_smoke_transport(
        url: str,
        body: bytes,
        headers: Mapping[str, str],
        timeout_seconds: float,
        /,
    ) -> SteamWebApiResponse:
        nonlocal summer_probe_count
        del url, headers, timeout_seconds
        body_text = body.decode("utf-8")
        if "3846827813" in body_text:
            probe_calls.append(3846827813)
            summer_probe_count += 1
            # First call is pre-upload baseline (1000), second call is post-upload (1050)
            ts = 1000 if summer_probe_count == 1 else 1050
            return SteamWebApiResponse(
                status_code=200,
                headers={"Content-Type": "application/json"},
                body=_make_steam_web_api_payload(3846827813, ts),
            )
        probe_calls.append(3846828948)
        # Winter timestamp stays stale at 2000 -> strict_smoke_probe fails Winter!
        return SteamWebApiResponse(
            status_code=200,
            headers={"Content-Type": "application/json"},
            body=_make_steam_web_api_payload(3846828948, 2000),
        )

    def dual_builder(
        edition: Season,
        *,
        out_dir: Path,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput:
        del mod_dir, snapshot_path, checksums_path, baseline_dir
        assert require_all_packs is True
        workshop_dir, file_count = _create_synthetic_promods_workshop_tree(
            session_core_editions[edition].workshop_dir,
            out_dir / f"workshop_{edition}",
        )
        ver = package_version or "1.62-2026.52"
        _stamp_manifest_for_test(workshop_dir, ver)
        return ProModsBuildOutput(
            edition=edition,
            package_version=ver,
            packs_discovered=["promods_eu_def", "promods_tgs_defmap"],
            countries_patched=37,
            vanilla_countries_emitted=36,
            promods_countries_emitted=1,
            pm_fuel_modules_emitted=["pm_fuel", "pm_tgs_fuel"],
            workshop_dir=workshop_dir,
            workshop_file_count=file_count,
            validation_ok=True,
        )

    def ok_steamcmd_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = None,
        errors: str | None = None,
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        cwd: str | Path | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        del capture_output, text, encoding, errors, timeout, env, cwd, check
        cmd = [str(a) for a in args]
        if "+quit" in cmd:
            return subprocess.CompletedProcess(
                args=cmd, returncode=0, stdout="Steam Console Client\n", stderr=""
            )
        rs_idx = cmd.index("+runscript") + 1
        rs_text = Path(cmd[rs_idx]).read_text("utf-8")
        item_id = "3846827813" if "promods_summer" in rs_text else "3846828948"
        return subprocess.CompletedProcess(
            args=cmd,
            returncode=0,
            stdout=(
                "Logging in user 'AliceDev'...\n"
                "Logged in OK\n"
                "Committing update...Success.\n"
                f"PublishedFileID {item_id}\n"
            ),
            stderr="",
        )

    sel_outcomes, sel_final = run_local_promods_sync(
        ephemeral_root=tmp_path / "eph_sel",
        targeted_editions=("summer", "winter"),
        promods_builder=dual_builder,
        item_ids={"summer": 3846827813, "winter": 3846828948},
        allow_gh_snapshot_fallback=False,
        snapshots_dir=snapshots_dir,
        release_summary_build_date="2026-12-25",
        promods_state_path=promods_state_path,
        core_state_path=core_state_path,
        receipts_dir=tmp_path / "receipts_sel",
        baseline_dir=BASELINE_DIR,
        steamcmd_executable=fake_steamcmd,
        steam_username="AliceDev",
        layout="dir",
        require_all_packs=True,
        smoke_probe=True,
        strict_smoke_probe=True,
        smoke_probe_transport=fake_smoke_transport,
        runner=ok_steamcmd_runner,
        sleeper=lambda _s: None,
    )

    assert sel_outcomes["summer"].status == "uploaded", sel_outcomes["summer"].error_summary
    assert sel_outcomes["summer"].receipt is not None
    assert sel_outcomes["summer"].receipt.smoke_probe is not None
    assert sel_outcomes["summer"].receipt.smoke_probe.status == "verified"

    assert sel_outcomes["winter"].status == "failed"
    assert sel_outcomes["winter"].receipt is not None
    assert sel_outcomes["winter"].receipt.smoke_probe is not None
    assert sel_outcomes["winter"].receipt.smoke_probe.status == "stale_timestamp"

    assert sel_final.wrote_ledger is True
    assert sel_final.advanced_editions == ["summer"]
    assert sel_final.failed_editions == ["winter"]
    ledger = load_local_promods_ledger(promods_state_path, missing_ok=False)
    assert "summer" in ledger.editions
    assert "winter" not in ledger.editions
    assert 3846827813 in probe_calls
    assert 3846828948 in probe_calls


def test_local_workshop_sync_git_commit_never_stages_promods_ledger(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    """PMSYNC-02 (D-05, T-17-09): --git-commit stages only the 4 Core files, never ProMods."""
    from ets2_realism.publish.ledger import (
        PublishedEditionState,
        PublishedLedger,
        write_published_ledger,
    )
    from ets2_realism.publish.local_sync import (
        LOCAL_SYNC_ALLOWLISTED_GIT_FILES,
        run_local_workshop_sync,
    )
    from ets2_realism.publish.promods_sync import (
        ProModsBuildOutput,
        load_local_promods_ledger,
    )
    from ets2_realism.publish.release import EditionReleaseResult, PhaseAReleaseSummary
    from tests._fixtures import LOCK_PATH, SESSION_PACKAGE_VERSION

    assert LOCAL_SYNC_ALLOWLISTED_GIT_FILES == (
        "state/published.json",
        "state/prices.lock.json",
        "CHANGELOG_SUMMER.md",
        "CHANGELOG_WINTER.md",
    )

    bundle_dir = tmp_path / "git_excl_bundle"
    dist_root = bundle_dir / "dist"
    (dist_root / "changelogs").mkdir(parents=True, exist_ok=True)
    snap_dir, snap_shas = _write_multi_edition_snapshot_dir(dist_root / "snapshots")

    editions_map: dict[Season, EditionReleaseResult] = {}
    for edition in ("summer", "winter"):
        ed_key: Season = edition
        built = session_core_editions[edition]
        ws_dst = dist_root / "workshop" / edition
        clone_workshop(built.workshop_dir, ws_dst)
        canonical_sha = compute_workshop_canonical_sha256(ws_dst)
        (dist_root / "changelogs" / f"CHANGELOG_{edition.upper()}.md").write_text(
            f"# ETS2 Country Realism ({edition.capitalize()}) {SESSION_PACKAGE_VERSION}\n\n"
            f"- Weekly update for {edition}.\n",
            encoding="utf-8",
            newline="\n",
        )
        candidate = PublishedEditionState(
            anchor_date="2026-12-25",
            baseline_game_version="1.62.3.3s",
            country_count=36,
            file_count=built.workshop_file_count,
            package_version=SESSION_PACKAGE_VERSION,
            payload_sha256=canonical_sha,
            snapshot_sha256=snap_shas[ed_key],
        )
        editions_map[ed_key] = EditionReleaseResult(
            edition=ed_key,
            changed=True,
            snapshot_changed=True,
            package_version=SESSION_PACKAGE_VERSION,
            previous_package_version=None,
            payload_sha256=canonical_sha,
            snapshot_sha256=snap_shas[ed_key],
            workshop_dir=Path(f"dist/workshop/{edition}"),
            local_zip_path=Path(f"dist/local/{edition}.zip"),
            snapshot_path=Path(f"dist/snapshots/realism-snapshot-{edition}.json"),
            changelog_path=Path(f"CHANGELOG_{edition.upper()}.md"),
            validation_ok=True,
            candidate_state=candidate,
        )

    release_summary = PhaseAReleaseSummary(
        build_date="2026-12-25",
        force_run=False,
        any_changed=True,
        snapshots_changed=True,
        summer_changed=True,
        winter_changed=True,
        changed_editions=["summer", "winter"],
        editions=editions_map,
    )
    (dist_root / "release_summary.json").write_text(
        json.dumps(release_summary.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    (dist_root / "fetch_summary.json").write_text(
        json.dumps(
            {
                "ok": True,
                "eu_tier1_feeds_succeeded": 8,
                "eu_tier1_feeds_failed": 0,
                "global_tier1_feeds_succeeded": 3,
                "global_tier1_feeds_failed": 0,
                "tier2_feeds_succeeded": 4,
                "tier2_feeds_failed": 0,
                "countries_updated": 36,
                "countries_fallback": 0,
                "provider_statuses": [{"provider": "ec_weekly_oil_bulletin", "ok": True}],
                "alerts": [],
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    (dist_root / "prices.lock.json").write_bytes(LOCK_PATH.read_bytes())

    repo_root = tmp_path / "repo"
    core_state_path = repo_root / "state" / "published.json"
    promods_state_path = repo_root / "state" / "promods_published.local.json"
    prices_lock_out = repo_root / "state" / "prices.lock.json"
    write_published_ledger(PublishedLedger(), core_state_path)

    steamcmd_exe = tmp_path / "steamcmd" / "steamcmd.exe"
    steamcmd_exe.parent.mkdir(parents=True, exist_ok=True)
    steamcmd_exe.write_bytes(b"")

    git_cmds: list[list[str]] = []

    def promods_builder(
        edition: Season,
        *,
        out_dir: Path,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput:
        del mod_dir, snapshot_path, checksums_path, require_all_packs, baseline_dir
        ver = package_version or "1.62-2026.52"
        ws_dir, file_count = _create_synthetic_promods_workshop_tree(
            session_core_editions[edition].workshop_dir,
            out_dir / f"workshop_{edition}",
        )
        _stamp_manifest_for_test(ws_dir, ver)
        return ProModsBuildOutput(
            edition=edition,
            package_version=ver,
            packs_discovered=["promods_eu_def", "promods_tgs_defmap"],
            countries_patched=37,
            vanilla_countries_emitted=36,
            promods_countries_emitted=1,
            pm_fuel_modules_emitted=["pm_fuel", "pm_tgs_fuel"],
            workshop_dir=ws_dir,
            workshop_file_count=file_count,
            validation_ok=True,
        )

    def git_and_steam_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        cwd: str | Path | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        del capture_output, text, encoding, errors, timeout, env, cwd, check
        cmd = [str(a) for a in args]
        if cmd[0] == "git":
            git_cmds.append(cmd)
            if cmd[1:4] == ["diff", "--cached", "--quiet"]:
                return subprocess.CompletedProcess(cmd, 1, "", "")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        script_text = Path(cmd[cmd.index("+runscript") + 1]).read_text("utf-8")
        if "workshop-summer.vdf" in script_text:
            item = "3111111111"
        elif "workshop-winter.vdf" in script_text:
            item = "3222222222"
        elif "promods_summer.vdf" in script_text:
            item = "3846827813"
        else:
            item = "3846828948"
        return subprocess.CompletedProcess(
            cmd,
            0,
            f"Logged in OK\nPublishedFileID {item}\nCommitting update...Success.\n",
            "",
        )

    summary = run_local_workshop_sync(
        steamcmd_executable=steamcmd_exe,
        steam_username="local_maintainer",
        summer_item_id=3111111111,
        winter_item_id=3222222222,
        promods_summer_item_id=3846827813,
        promods_winter_item_id=3846828948,
        sync_scope="all",
        bundle_dir=bundle_dir,
        state_path=core_state_path,
        promods_state_path=promods_state_path,
        prices_lock_out_path=prices_lock_out,
        changelogs_out_dir=repo_root,
        repo_root=repo_root,
        baseline_dir=BASELINE_DIR,
        git_commit=True,
        git_push=False,
        promods_builder=promods_builder,
        runner=git_and_steam_runner,
    )
    assert snap_dir.is_dir()
    assert summary.ok is True
    assert summary.exit_code == 0
    assert summary.git_committed is True
    assert summary.git_pushed is False
    assert promods_state_path.is_file()
    assert set(load_local_promods_ledger(promods_state_path, missing_ok=False).editions.keys()) == {
        "summer",
        "winter",
    }

    add_cmds = [cmd for cmd in git_cmds if cmd[:3] == ["git", "add", "--"]]
    assert len(add_cmds) == 1
    staged_files = set(add_cmds[0][3:])
    assert staged_files == set(LOCAL_SYNC_ALLOWLISTED_GIT_FILES)
    assert "state/promods_published.local.json" not in staged_files
    assert all("promods" not in f.lower() for f in staged_files)


@pytest.mark.parametrize(
    "exc_cls",
    [
        ProtectedPayloadError,
        UnsupportedCompressionError,
        zlib.error,
        zipfile.BadZipFile,
    ],
)
def test_promods_sync_cr01_vfs_errors_preserve_core_isolation(
    exc_cls: type[Exception],
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    """CR-01 (D-05): VFS/archive builder errors degrade cleanly and preserve Core isolation."""
    from ets2_realism.publish.ledger import (
        PublishedEditionState,
        PublishedLedger,
        load_published_ledger,
        write_published_ledger,
    )
    from ets2_realism.publish.local_sync import run_local_workshop_sync
    from ets2_realism.publish.promods_sync import ProModsBuildOutput, run_local_promods_sync
    from ets2_realism.publish.release import EditionReleaseResult, PhaseAReleaseSummary
    from tests._fixtures import LOCK_PATH, SESSION_PACKAGE_VERSION

    mod_dir = tmp_path / "Users" / "Alice Smith" / "Euro Truck Simulator 2" / "mod"
    mod_dir.mkdir(parents=True, exist_ok=True)
    snapshots_dir, _ = _write_multi_edition_snapshot_dir(
        tmp_path / "snaps", editions=("summer", "winter")
    )
    promods_state_path = tmp_path / "state" / "promods_published.local.json"
    core_state_path = tmp_path / "state" / "published.json"
    fake_steamcmd = tmp_path / "steamcmd" / "steamcmd.exe"
    fake_steamcmd.parent.mkdir(parents=True, exist_ok=True)
    fake_steamcmd.write_bytes(b"fake")

    def failing_builder(
        edition: Season,
        *,
        out_dir: Path,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput:
        del edition, out_dir, snapshot_path, checksums_path
        del require_all_packs, baseline_dir, package_version
        archive_hint = (
            f"{mod_dir}\\promods-def-v285.scs"
            if mod_dir is not None
            else r"C:\Users\Alice Smith\mod\promods-me-v285.zip"
        )
        raise exc_cls(f"Archive unreadable at {archive_hint} for AliceDev")

    outcomes, finalization = run_local_promods_sync(
        ephemeral_root=tmp_path / "eph",
        targeted_editions=("summer", "winter"),
        promods_builder=failing_builder,
        item_ids={"summer": 3846827813, "winter": 3846828948},
        allow_gh_snapshot_fallback=False,
        snapshots_dir=snapshots_dir,
        mod_dir=mod_dir,
        promods_state_path=promods_state_path,
        core_state_path=core_state_path,
        baseline_dir=BASELINE_DIR,
        steamcmd_executable=fake_steamcmd,
        steam_username="AliceDev",
    )

    assert finalization.wrote_ledger is False
    assert finalization.failed_editions == ["summer", "winter"]
    for edition in ("summer", "winter"):
        ed_key: Season = edition
        outcome = outcomes[ed_key]
        assert outcome.status == "failed"
        assert outcome.error_summary is not None
        assert "alicedev" not in outcome.error_summary.lower()
        assert "alice smith" not in outcome.error_summary.lower()
        assert "promods-def-v285.scs" not in outcome.error_summary.lower()
        assert "promods-me-v285.zip" not in outcome.error_summary.lower()
        assert str(tmp_path).lower() not in outcome.error_summary.lower()

    # Core-vs-ProMods isolation under sync_scope="all": Core still finalizes cleanly
    if exc_cls is ProtectedPayloadError:
        bundle_dir = tmp_path / "iso_bundle"
        dist_root = bundle_dir / "dist"
        (dist_root / "changelogs").mkdir(parents=True, exist_ok=True)
        _, snap_shas = _write_multi_edition_snapshot_dir(dist_root / "snapshots")

        editions_map: dict[Season, EditionReleaseResult] = {}
        for edition in ("summer", "winter"):
            ed_key = edition
            built = session_core_editions[edition]
            ws_dst = dist_root / "workshop" / edition
            clone_workshop(built.workshop_dir, ws_dst)
            canonical_sha = compute_workshop_canonical_sha256(ws_dst)
            (dist_root / "changelogs" / f"CHANGELOG_{edition.upper()}.md").write_text(
                f"# ETS2 Country Realism ({edition.capitalize()}) {SESSION_PACKAGE_VERSION}\n\n"
                f"- Weekly update for {edition}.\n",
                encoding="utf-8",
                newline="\n",
            )
            candidate = PublishedEditionState(
                anchor_date="2026-12-25",
                baseline_game_version="1.62.3.3s",
                country_count=36,
                file_count=built.workshop_file_count,
                package_version=SESSION_PACKAGE_VERSION,
                payload_sha256=canonical_sha,
                snapshot_sha256=snap_shas[ed_key],
            )
            editions_map[ed_key] = EditionReleaseResult(
                edition=ed_key,
                changed=True,
                snapshot_changed=True,
                package_version=SESSION_PACKAGE_VERSION,
                previous_package_version=None,
                payload_sha256=canonical_sha,
                snapshot_sha256=snap_shas[ed_key],
                workshop_dir=Path(f"dist/workshop/{edition}"),
                local_zip_path=Path(f"dist/local/{edition}.zip"),
                snapshot_path=Path(f"dist/snapshots/realism-snapshot-{edition}.json"),
                changelog_path=Path(f"CHANGELOG_{edition.upper()}.md"),
                validation_ok=True,
                candidate_state=candidate,
            )

        release_summary = PhaseAReleaseSummary(
            build_date="2026-12-25",
            force_run=False,
            any_changed=True,
            snapshots_changed=True,
            summer_changed=True,
            winter_changed=True,
            changed_editions=["summer", "winter"],
            editions=editions_map,
        )
        (dist_root / "release_summary.json").write_text(
            json.dumps(release_summary.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        (dist_root / "fetch_summary.json").write_text(
            json.dumps(
                {
                    "ok": True,
                    "eu_tier1_feeds_succeeded": 8,
                    "eu_tier1_feeds_failed": 0,
                    "global_tier1_feeds_succeeded": 3,
                    "global_tier1_feeds_failed": 0,
                    "tier2_feeds_succeeded": 4,
                    "tier2_feeds_failed": 0,
                    "countries_updated": 36,
                    "countries_fallback": 0,
                    "provider_statuses": [{"provider": "ec_weekly_oil_bulletin", "ok": True}],
                    "alerts": [],
                },
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
            newline="\n",
        )
        (dist_root / "prices.lock.json").write_bytes(LOCK_PATH.read_bytes())

        repo_root = tmp_path / "iso_repo"
        iso_core_state = repo_root / "state" / "published.json"
        iso_promods_state = repo_root / "state" / "promods_published.local.json"
        iso_prices_lock = repo_root / "state" / "prices.lock.json"
        write_published_ledger(PublishedLedger(), iso_core_state)

        def core_only_steam_runner(
            args: Sequence[str],
            *,
            capture_output: bool = True,
            text: bool = True,
            encoding: str | None = "utf-8",
            errors: str | None = "replace",
            timeout: float | None = None,
            env: Mapping[str, str] | None = None,
            cwd: str | Path | None = None,
            check: bool = False,
        ) -> subprocess.CompletedProcess[str]:
            del capture_output, text, encoding, errors, timeout, env, cwd, check
            cmd = [str(a) for a in args]
            if "+quit" in cmd:
                return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
            script_text = Path(cmd[cmd.index("+runscript") + 1]).read_text("utf-8")
            item = "3111111111" if "workshop-summer.vdf" in script_text else "3222222222"
            return subprocess.CompletedProcess(
                cmd,
                0,
                f"Logged in OK\nPublishedFileID {item}\nCommitting update...Success.\n",
                "",
            )

        summary = run_local_workshop_sync(
            steamcmd_executable=fake_steamcmd,
            steam_username="AliceDev",
            summer_item_id=3111111111,
            winter_item_id=3222222222,
            promods_summer_item_id=3846827813,
            promods_winter_item_id=3846828948,
            sync_scope="all",
            bundle_dir=bundle_dir,
            mod_dir=mod_dir,
            state_path=iso_core_state,
            promods_state_path=iso_promods_state,
            prices_lock_out_path=iso_prices_lock,
            changelogs_out_dir=repo_root,
            repo_root=repo_root,
            baseline_dir=BASELINE_DIR,
            promods_builder=failing_builder,
            runner=core_only_steam_runner,
        )

        # Core succeeded and wrote Core ledger + prices.lock + changelogs
        assert summary.editions["summer"].status == "uploaded"
        assert summary.editions["winter"].status == "uploaded"
        assert summary.finalization is not None
        assert summary.finalization.wrote_ledger is True
        assert summary.prices_lock_updated is True
        core_ledger = load_published_ledger(iso_core_state)
        assert set(core_ledger.editions.keys()) == {"summer", "winter"}
        assert (repo_root / "CHANGELOG_SUMMER.md").is_file()
        assert (repo_root / "CHANGELOG_WINTER.md").is_file()

        # ProMods failed isolated without crashing or mutating ProMods ledger
        assert summary.ok is False
        assert summary.exit_code == 1
        assert summary.promods_editions["summer"].status == "failed"
        assert summary.promods_editions["winter"].status == "failed"
        assert summary.promods_finalization is not None
        assert summary.promods_finalization.wrote_ledger is False
        assert not iso_promods_state.exists()


def test_restamp_promods_manifest_wr01_backslash_rejection_and_atomic_rollback(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """WR-01 (D-05): reject backslashes/quotes/control chars and restore manifest.sii on failure."""
    from ets2_realism.publish.promods_sync import restamp_promods_manifest_version
    from ets2_realism.validate.models import PackageProfile, ValidationIssue, ValidationReport

    workshop_dir, _ = _create_synthetic_promods_workshop_tree(
        session_core_editions["summer"].workshop_dir,
        tmp_path / "workshop_wr01",
    )
    _stamp_manifest_for_test(workshop_dir, "1.62-2026.51")
    before_sha = compute_workshop_canonical_sha256(workshop_dir)
    manifest_path = workshop_dir / "universal" / "manifest.sii"
    before_bytes = manifest_path.read_bytes()

    # 1. Backslash, double quote, and ASCII control chars rejected without modifying manifest.sii
    for bad_ver in (
        "1.62-2026\\52",
        '1.62-"2026.52"',
        "1.62\x00-2026.52",
        "1.62\x1f-2026.52",
        "1.62\x7f-2026.52",
    ):
        with pytest.raises(ValueError, match="package_version"):
            restamp_promods_manifest_version(
                workshop_dir,
                bad_ver,
                expected_canonical_sha256=before_sha,
                baseline_dir=BASELINE_DIR,
            )
        assert manifest_path.read_bytes() == before_bytes

    # 2. Post-write canonical SHA-256 mismatch rolls back manifest.sii byte-for-byte
    with pytest.raises(ValueError, match="canonical SHA-256"):
        restamp_promods_manifest_version(
            workshop_dir,
            "1.62-2026.52",
            expected_canonical_sha256="0" * 64,
            baseline_dir=BASELINE_DIR,
        )
    assert manifest_path.read_bytes() == before_bytes

    # 3. Post-write profile="promods" validation failure rolls back manifest.sii byte-for-byte
    def _failing_validate(
        target_dir: Path,
        *,
        baseline_dir: Path | None = None,
        profile: PackageProfile = "core",
    ) -> ValidationReport:
        del baseline_dir
        assert profile == "promods"
        return ValidationReport(
            target=str(target_dir),
            mode="workshop",
            ok=False,
            error_count=1,
            warning_count=0,
            issues=[
                ValidationIssue(
                    code="00004",
                    severity="error",
                    path="universal/manifest.sii",
                    detail="Injected WR-01 post-write validation failure",
                )
            ],
        )

    monkeypatch.setattr(promods_sync_mod, "validate_workshop_package", _failing_validate)
    with pytest.raises(ValueError, match="profile='promods'"):
        restamp_promods_manifest_version(
            workshop_dir,
            "1.62-2026.52",
            expected_canonical_sha256=before_sha,
            baseline_dir=BASELINE_DIR,
        )
    assert manifest_path.read_bytes() == before_bytes


def test_promods_sync_wr02_countries_patched_receipt_preservation_and_ledger_guard(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """WR-02 (D-05): countries_patched>=1, receipt preserved on write OSError, guarded ledger."""
    from ets2_realism.publish.promods_sync import (
        LocalProModsEditionState,
        LocalProModsLedger,
        ProModsBuildOutput,
        load_local_promods_ledger,
        run_local_promods_sync,
        write_local_promods_ledger,
    )
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt

    # (a) ProModsBuildOutput rejects countries_patched == 0
    with pytest.raises(ValidationError):
        ProModsBuildOutput(
            edition="summer",
            package_version="1.62-2026.52",
            packs_discovered=["promods_eu_def"],
            countries_patched=0,
            vanilla_countries_emitted=0,
            promods_countries_emitted=0,
            pm_fuel_modules_emitted=["pm_fuel"],
            workshop_dir=tmp_path / "ws_zero",
            workshop_file_count=10,
            validation_ok=True,
        )

    snapshots_dir, _ = _write_multi_edition_snapshot_dir(
        tmp_path / "snaps_wr02", editions=("summer", "winter")
    )
    fake_steamcmd = tmp_path / "steamcmd" / "steamcmd.exe"
    fake_steamcmd.parent.mkdir(parents=True, exist_ok=True)
    fake_steamcmd.write_bytes(b"fake")

    def ok_builder(
        edition: Season,
        *,
        out_dir: Path,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput:
        del mod_dir, snapshot_path, checksums_path, require_all_packs, baseline_dir
        ws_dir, file_count = _create_synthetic_promods_workshop_tree(
            session_core_editions[edition].workshop_dir,
            out_dir / f"workshop_{edition}",
        )
        ver = package_version or "1.62-2026.52"
        _stamp_manifest_for_test(ws_dir, ver)
        return ProModsBuildOutput(
            edition=edition,
            package_version=ver,
            packs_discovered=["promods_eu_def", "promods_tgs_defmap"],
            countries_patched=37,
            vanilla_countries_emitted=36,
            promods_countries_emitted=1,
            pm_fuel_modules_emitted=["pm_fuel", "pm_tgs_fuel"],
            workshop_dir=ws_dir,
            workshop_file_count=file_count,
            validation_ok=True,
        )

    def ok_steam_runner(
        args: Sequence[str],
        *,
        capture_output: bool = True,
        text: bool = True,
        encoding: str | None = "utf-8",
        errors: str | None = "replace",
        timeout: float | None = None,
        env: Mapping[str, str] | None = None,
        cwd: str | Path | None = None,
        check: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        del capture_output, text, encoding, errors, timeout, env, cwd, check
        cmd = [str(a) for a in args]
        if "+quit" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Steam Console Client\n", "")
        script_text = Path(cmd[cmd.index("+runscript") + 1]).read_text("utf-8")
        item = "3846827813" if "promods_summer.vdf" in script_text else "3846828948"
        return subprocess.CompletedProcess(
            cmd,
            0,
            f"Logged in OK\nPublishedFileID {item}\nCommitting update...Success.\n",
            "",
        )

    # (b) write_publish_receipt OSError after receipt.ok==True preserves receipt & advances ledger
    def _failing_write_receipt(receipt: SteamCmdPublishReceipt, path: Path) -> bytes:
        del receipt
        raise OSError(f"disk full writing {path} for AliceDev")

    with monkeypatch.context() as mp:
        mp.setattr(promods_sync_mod, "write_publish_receipt", _failing_write_receipt)
        promods_state_b = tmp_path / "state_b" / "promods_published.local.json"
        core_state_b = tmp_path / "state_b" / "published.json"
        outcomes_b, final_b = run_local_promods_sync(
            ephemeral_root=tmp_path / "eph_b",
            targeted_editions=("summer",),
            promods_builder=ok_builder,
            item_ids={"summer": 3846827813},
            allow_gh_snapshot_fallback=False,
            snapshots_dir=snapshots_dir,
            promods_state_path=promods_state_b,
            core_state_path=core_state_b,
            receipts_dir=tmp_path / "receipts_b",
            baseline_dir=BASELINE_DIR,
            steamcmd_executable=fake_steamcmd,
            steam_username="AliceDev",
            runner=ok_steam_runner,
        )

    summer_b = outcomes_b["summer"]
    assert summer_b.status == "failed"
    assert summer_b.receipt is not None
    assert summer_b.receipt.ok is True
    assert summer_b.error_summary is not None
    assert "disk full" in summer_b.error_summary.lower()
    assert "alicedev" not in summer_b.error_summary.lower()
    assert final_b.wrote_ledger is True
    assert final_b.advanced_editions == ["summer"]
    assert final_b.failed_editions == ["summer"]
    persisted_b = load_local_promods_ledger(promods_state_b, missing_ok=False)
    assert "summer" in persisted_b.editions

    # (c) write_local_promods_ledger OSError returns structured failure and retains existing_ledger
    promods_state_c = tmp_path / "state_c" / "promods_published.local.json"
    core_state_c = tmp_path / "state_c" / "published.json"
    existing_ledger = LocalProModsLedger(
        editions={
            "winter": LocalProModsEditionState(
                anchor_date="2026-12-18",
                baseline_game_version="1.62.3.3s",
                country_count=37,
                vanilla_country_count=36,
                promods_country_count=1,
                file_count=100,
                package_version="1.62-2026.51",
                payload_sha256="a" * 64,
                snapshot_sha256="b" * 64,
                packs_discovered=["promods_eu_def"],
                pm_fuel_modules_emitted=["pm_fuel"],
            )
        }
    )
    write_local_promods_ledger(existing_ledger, promods_state_c, core_state_path=core_state_c)

    def _failing_write_ledger(
        ledger: LocalProModsLedger,
        path: Path,
        *,
        core_state_path: Path | None = None,
    ) -> bytes:
        del ledger, core_state_path
        raise OSError(f"read-only fs at {path} for AliceDev")

    with monkeypatch.context() as mp:
        mp.setattr(promods_sync_mod, "write_local_promods_ledger", _failing_write_ledger)
        outcomes_c, final_c = run_local_promods_sync(
            ephemeral_root=tmp_path / "eph_c",
            targeted_editions=("summer",),
            promods_builder=ok_builder,
            item_ids={"summer": 3846827813},
            allow_gh_snapshot_fallback=False,
            snapshots_dir=snapshots_dir,
            promods_state_path=promods_state_c,
            core_state_path=core_state_c,
            baseline_dir=BASELINE_DIR,
            steamcmd_executable=fake_steamcmd,
            steam_username="AliceDev",
            runner=ok_steam_runner,
        )

    assert final_c.wrote_ledger is False
    assert final_c.ledger_changed is False
    assert final_c.ledger == existing_ledger
    assert final_c.advanced_editions == []
    assert "summer" in final_c.failed_editions
    assert outcomes_c["summer"].status == "failed"
    assert outcomes_c["summer"].error_summary is not None
    assert "Failed to write local ProMods ledger" in outcomes_c["summer"].error_summary
    assert "alicedev" not in outcomes_c["summer"].error_summary.lower()
    assert str(promods_state_c).lower() not in outcomes_c["summer"].error_summary.lower()


@pytest.mark.parametrize(
    ("raw_text", "steam_username", "forbidden_tokens", "expected_marker"),
    [
        (
            r"Failed reading C:\Users\Alice Smith\Documents"
            r"\Euro Truck Simulator 2\mod\promods-v285.scs",
            "AliceSmithUser",
            ("alice smith", "euro truck simulator 2", "promods-v285.scs", "c:\\users"),
            "[REDACTED_PATH]",
        ),
        (
            "Failed reading /home/alice smith/Euro Truck Simulator 2/mod/promods-eu-v285.zip",
            None,
            ("alice smith", "euro truck simulator 2", "promods-eu-v285.zip", "/home/"),
            "[REDACTED_PATH]",
        ),
        (
            r"UNC archive error on \\fileserver\My Mods\promods.scs while unpacking",
            None,
            ("fileserver", "my mods", "promods.scs"),
            "[REDACTED_PATH]",
        ),
        (
            "Corrupt zip promods-me-v285.zip and promods-eu-v285.scs for AliceDev",
            "AliceDev",
            ("promods-me-v285.zip", "promods-eu-v285.scs", "alicedev"),
            "[REDACTED_ARCHIVE]",
        ),
    ],
)
def test_scrub_sensitive_text_wr03_spaced_paths_literals_and_promods_zip(
    raw_text: str,
    steam_username: str | None,
    forbidden_tokens: tuple[str, ...],
    expected_marker: str,
    tmp_path: Path,
) -> None:
    """WR-03 (D-05): scrub spaced Windows/POSIX/UNC paths, exact local_paths, and promods-*.zip."""
    scrubbed = promods_sync_mod._scrub_sensitive_text(  # pyright: ignore[reportPrivateUsage]
        raw_text,
        steam_username=steam_username,
    )
    assert expected_marker in scrubbed
    for token in forbidden_tokens:
        assert token not in scrubbed.lower()

    # Exact local_paths literal scrubbing (Windows, POSIX, and mixed-case longest-first)
    custom_root = tmp_path / "Custom Root With Spaces" / "Mod Folder"
    custom_root.mkdir(parents=True, exist_ok=True)
    nested_root = custom_root / "Sub Dir"
    nested_root.mkdir(parents=True, exist_ok=True)
    literal_msg = (
        f"Win={str(nested_root).upper()} | Posix={custom_root.as_posix().lower()} | "
        "Archive=promods-me-v285.zip"
    )
    scrubbed_literals = promods_sync_mod._scrub_sensitive_text(  # pyright: ignore[reportPrivateUsage]
        literal_msg,
        local_paths=(custom_root, nested_root, None),
    )
    assert "[REDACTED_PATH]" in scrubbed_literals
    assert "[REDACTED_ARCHIVE]" in scrubbed_literals
    assert "custom root with spaces" not in scrubbed_literals.lower()
    assert "sub dir" not in scrubbed_literals.lower()
    assert "promods-me-v285.zip" not in scrubbed_literals.lower()


def test_promods_sync_ledger_restamp_changelog_and_item_id_edge_branches(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cover directory-target, prefix-fallback, restamp, changelog, and item-ID guard branches."""
    # Directory path rejected by load/write_local_promods_ledger
    ledger_dir = tmp_path / "promods_dir"
    ledger_dir.mkdir()
    core_state = tmp_path / "published.json"
    with pytest.raises(ValueError, match="not a regular file"):
        promods_sync_mod.load_local_promods_ledger(ledger_dir, core_state_path=core_state)
    with pytest.raises(ValueError, match="is a directory, not a file"):
        promods_sync_mod.write_local_promods_ledger(
            promods_sync_mod.LocalProModsLedger(), ledger_dir, core_state_path=core_state
        )

    # _derive_game_version_prefix fallback on non-numeric version
    derive_prefix = promods_sync_mod._derive_game_version_prefix  # pyright: ignore[reportPrivateUsage]
    assert derive_prefix("1.63.1.2s") == "1.63"
    assert derive_prefix("invalid") == "1.62"

    # restamp_promods_manifest_version structural guards
    missing_ws = tmp_path / "missing_ws"
    with pytest.raises(ValueError, match="Workshop directory does not exist"):
        promods_sync_mod.restamp_promods_manifest_version(
            missing_ws,
            "1.62-2026.52",
            expected_canonical_sha256="0" * 64,
            baseline_dir=BASELINE_DIR,
        )

    ws = tmp_path / "ws_guards"
    uni = ws / "universal"
    uni.mkdir(parents=True)
    with pytest.raises(ValueError, match=r"Missing universal/manifest\.sii"):
        promods_sync_mod.restamp_promods_manifest_version(
            ws,
            "1.62-2026.52",
            expected_canonical_sha256="0" * 64,
            baseline_dir=BASELINE_DIR,
        )

    manifest = uni / "manifest.sii"
    manifest.write_bytes(b"SiiNunit\n{\nother_unit : .x\n{\n}\n}\n")
    with pytest.raises(ValueError, match="Missing mod_package unit"):
        promods_sync_mod.restamp_promods_manifest_version(
            ws,
            "1.62-2026.52",
            expected_canonical_sha256="0" * 64,
            baseline_dir=BASELINE_DIR,
        )

    manifest.write_bytes(b'SiiNunit\n{\nmod_package : .p\n{\n\tauthor: "MissionWAR"\n}\n}\n')
    with pytest.raises(ValueError, match="Missing package_version attribute"):
        promods_sync_mod.restamp_promods_manifest_version(
            ws,
            "1.62-2026.52",
            expected_canonical_sha256="0" * 64,
            baseline_dir=BASELINE_DIR,
        )

    # Junction checks on universal/ and manifest.sii
    uni_resolved = uni.resolve()
    manifest_resolved = manifest.resolve()

    def _is_uni_junc(p: Path) -> bool:
        return p.resolve() == uni_resolved

    def _is_manifest_junc(p: Path) -> bool:
        return p.resolve() == manifest_resolved

    with monkeypatch.context() as mp:
        mp.setattr(promods_sync_mod, "is_dir_junction", _is_uni_junc)
        with pytest.raises(ValueError, match="universal/ directory must not be a symlink"):
            promods_sync_mod.restamp_promods_manifest_version(
                ws,
                "1.62-2026.52",
                expected_canonical_sha256="0" * 64,
                baseline_dir=BASELINE_DIR,
            )
    with monkeypatch.context() as mp:
        mp.setattr(promods_sync_mod, "is_dir_junction", _is_manifest_junc)
        with pytest.raises(ValueError, match=r"manifest\.sii must not be a symlink"):
            promods_sync_mod.restamp_promods_manifest_version(
                ws,
                "1.62-2026.52",
                expected_canonical_sha256="0" * 64,
                baseline_dir=BASELINE_DIR,
            )

    # _read_optional_bundle_changelog guards
    read_changelog = promods_sync_mod._read_optional_bundle_changelog  # pyright: ignore[reportPrivateUsage]
    assert read_changelog(None, "summer") is None
    assert read_changelog(tmp_path / "no_changelogs_dir", "summer") is None
    cl_dir = tmp_path / "changelogs"
    cl_dir.mkdir()
    assert read_changelog(cl_dir, "summer") is None
    cl_file = cl_dir / "CHANGELOG_SUMMER.md"
    cl_file.write_bytes(b"# Summer\n")
    assert read_changelog(cl_dir, "summer") == "# Summer\n"

    cl_dir_resolved = cl_dir.resolve()
    cl_file_resolved = cl_file.resolve()

    def _is_cl_dir_junc(p: Path) -> bool:
        return p.resolve() == cl_dir_resolved

    def _is_cl_file_junc(p: Path) -> bool:
        return p.resolve() == cl_file_resolved

    with monkeypatch.context() as mp:
        mp.setattr(promods_sync_mod, "is_dir_junction", _is_cl_dir_junc)
        with pytest.raises(ValueError, match="Changelogs directory must not be a symlink"):
            read_changelog(cl_dir, "summer")
    with monkeypatch.context() as mp:
        mp.setattr(promods_sync_mod, "is_dir_junction", _is_cl_file_junc)
        with pytest.raises(ValueError, match="Bundle changelog file must not be a symlink"):
            read_changelog(cl_dir, "summer")

    # _validate_optional_item_id guards
    val_id = promods_sync_mod._validate_optional_item_id  # pyright: ignore[reportPrivateUsage]
    assert val_id(None, edition="summer") is None
    assert val_id(3846827813, edition="summer") == 3846827813
    for bad_id in (True, 0, -5):
        with pytest.raises(ValueError, match="Invalid Workshop publishedfileid"):
            val_id(bad_id, edition="summer")
