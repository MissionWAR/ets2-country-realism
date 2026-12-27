"""Offline TDD tests for local ProMods ledger isolation, AST purity, and sync orchestration."""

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
from ets2_realism.registry.loader import serialize_registry_json_bytes
from ets2_realism.registry.models import LaneSpeedOverride, Season
from ets2_realism.registry.snapshot import (
    RealismSnapshot,
    RealismSnapshotCountry,
    RealismSnapshotFuel,
)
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
