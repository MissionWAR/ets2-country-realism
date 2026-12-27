"""Offline TDD tests for local ProMods ledger isolation, AST purity, and sync orchestration."""

from __future__ import annotations

import hashlib
import subprocess
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path

from ets2_realism.package import BuiltEditionPaths
from ets2_realism.publish.ledger import compute_workshop_canonical_sha256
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
