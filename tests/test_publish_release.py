"""Integration tests for Phase A changelog rendering, release orchestration, and CLI wiring."""

from __future__ import annotations

import json
import shutil
from datetime import date
from pathlib import Path
from typing import cast

import pytest

from ets2_realism.cli import main
from ets2_realism.normalize.lockfile import load_prices_lockfile, write_prices_lockfile
from ets2_realism.normalize.models import LockAlert
from ets2_realism.publish.changelog import render_edition_changelog
from ets2_realism.publish.ledger import (
    PublishedLedger,
    load_published_ledger,
    write_published_ledger,
)
from ets2_realism.publish.release import (
    PhaseAReleaseSummary,
    run_phase_a_release,
)
from ets2_realism.registry import LawRegistryBundle
from ets2_realism.registry.snapshot import (
    RealismSnapshot,
    build_realism_snapshot,
    verify_snapshot_file,
)
from ets2_realism.validate.invariants import check_license_taint_bytes
from ets2_realism.validate.models import ValidationCollector
from tests._fixtures import (
    BASELINE_DIR,
    ICONS_DIR,
    LAWS_DIR,
    LOCK_PATH,
    MAPPINGS_PATH,
    REPO_ROOT,
    SessionBaselines,
)

COMMITTED_STATE_PATH = REPO_ROOT / "state" / "published.json"


def _copy_laws_tree(dst_laws: Path) -> None:
    shutil.copytree(LAWS_DIR, dst_laws)


def test_committed_state_published_json_parses_cleanly() -> None:
    assert COMMITTED_STATE_PATH.is_file(), "state/published.json must be committed"
    raw = COMMITTED_STATE_PATH.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw
    assert raw.endswith(b"\n")

    ledger = load_published_ledger(COMMITTED_STATE_PATH)
    assert ledger.schema_version == 1
    assert set(ledger.editions.keys()).issubset({"summer", "winter"})
    for edition_state in ledger.editions.values():
        assert len(edition_state.payload_sha256) == 64
        assert len(edition_state.snapshot_sha256) == 64
        assert edition_state.country_count == 36
        assert edition_state.file_count > 0


def test_render_edition_changelog_initial_and_diff(
    session_law_registry: LawRegistryBundle,
    session_baselines: SessionBaselines,
) -> None:
    snap_summer = build_realism_snapshot(
        session_law_registry,
        session_baselines.countries,
        session_baselines.locales,
        "summer",
    )
    snap_winter = build_realism_snapshot(
        session_law_registry,
        session_baselines.countries,
        session_baselines.locales,
        "winter",
    )

    initial_bytes = render_edition_changelog(
        "summer",
        "1.62-2026.47",
        "a" * 64,
        "b" * 64,
        snap_summer,
    )
    assert not initial_bytes.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in initial_bytes
    assert initial_bytes.endswith(b"\n")
    initial_text = initial_bytes.decode("utf-8")
    assert "Summer" in initial_text
    assert "1.62-2026.47" in initial_text
    assert "MIT" in initial_text
    assert "CC BY 4.0" in initial_text
    assert "a" * 64 in initial_text
    for coach_token in (
        "- **Touring-Coach (`bus`) Policy:**",
        "M3 Class III",
        "Tempo-100",
        "2002/85/EC",
        "60 mph",
        "Finland",
        "Estonia",
    ):
        assert coach_token in initial_text, f"Missing initial-release Coach token {coach_token!r}"
    initial_collector = ValidationCollector()
    check_license_taint_bytes(initial_bytes, "CHANGELOG_SUMMER.md", initial_collector)
    initial_taint_report = initial_collector.build_report("CHANGELOG_SUMMER.md", "workshop")
    assert initial_taint_report.ok is True
    assert initial_taint_report.issues == []

    # Deterministic repeat rendering
    assert (
        render_edition_changelog("summer", "1.62-2026.47", "a" * 64, "b" * 64, snap_summer)
        == initial_bytes
    )

    # Structured diff when previous_snapshot is provided
    diff_bytes = render_edition_changelog(
        "winter",
        "1.62-2026.48",
        "c" * 64,
        "d" * 64,
        snap_winter,
        previous_snapshot=snap_summer,
    )
    diff_text = diff_bytes.decode("utf-8")
    assert "HR" in diff_text  # Croatia seasonal lights_mandatory diff
    assert "FI" in diff_text  # Finland seasonal speed limit diff
    assert "DE" in diff_text  # Germany seasonal DST offset/name diff


def test_phase_a_release_initial_run_and_noop_across_weeks(tmp_path: Path) -> None:
    state_path = tmp_path / "state" / "published.json"
    out_dir = tmp_path / "dist"
    changelogs_dir = tmp_path / "changelogs"
    write_published_ledger(PublishedLedger(), state_path)

    # Run 1: empty ledger -> builds & validates both editions, writes snapshots, changelogs, state
    summary_1 = run_phase_a_release(
        state_path=state_path,
        out_dir=out_dir,
        changelogs_dir=changelogs_dir,
        laws_dir=LAWS_DIR,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        build_date=date(2026, 11, 20),  # 2026-W47
        write_state=True,
    )
    assert isinstance(summary_1, PhaseAReleaseSummary)
    assert summary_1.any_changed is True
    assert summary_1.summer_changed is True
    assert summary_1.winter_changed is True
    assert summary_1.changed_editions == ["summer", "winter"]
    assert summary_1.editions["summer"].package_version == "1.62-2026.47"
    assert summary_1.editions["winter"].package_version == "1.62-2026.47"
    assert summary_1.editions["summer"].validation_ok is True
    assert summary_1.editions["winter"].validation_ok is True

    assert (out_dir / "workshop" / "summer" / "versions.sii").is_file()
    assert (out_dir / "workshop" / "winter" / "versions.sii").is_file()
    assert (out_dir / "local" / "ETS2_Country_Realism_Core_Summer.zip").is_file()
    assert (out_dir / "local" / "ETS2_Country_Realism_Core_Winter.zip").is_file()
    assert (out_dir / "snapshots" / "realism-snapshot-summer.json").is_file()
    assert (out_dir / "snapshots" / "realism-snapshot-winter.json").is_file()
    assert (changelogs_dir / "CHANGELOG_SUMMER.md").is_file()
    assert (changelogs_dir / "CHANGELOG_WINTER.md").is_file()
    assert (out_dir / "release_summary.json").is_file()

    # Validate v1 snapshot schema (76 territories) and SHA256SUMS.txt integrity cleanly
    summer_snap_path = out_dir / "snapshots" / "realism-snapshot-summer.json"
    winter_snap_path = out_dir / "snapshots" / "realism-snapshot-winter.json"
    checksums_path = out_dir / "snapshots" / "SHA256SUMS.txt"
    assert checksums_path.is_file()

    sums_raw = checksums_path.read_bytes()
    assert not sums_raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in sums_raw
    assert sums_raw.endswith(b"\n")
    sums_lines = sums_raw.decode("utf-8").splitlines()
    assert len(sums_lines) == 2
    assert sums_lines[0].endswith("  realism-snapshot-summer.json")
    assert sums_lines[1].endswith("  realism-snapshot-winter.json")

    summer_verify = verify_snapshot_file(
        summer_snap_path,
        checksums_path=checksums_path,
        expected_edition="summer",
    )
    winter_verify = verify_snapshot_file(
        winter_snap_path,
        checksums_path=checksums_path,
        expected_edition="winter",
    )
    assert summer_verify.ok is True
    assert summer_verify.checksum_verified is True
    assert summer_verify.country_count == 225
    assert winter_verify.ok is True
    assert winter_verify.checksum_verified is True
    assert winter_verify.country_count == 225

    summer_snap = RealismSnapshot.model_validate_json(summer_snap_path.read_text("utf-8"))
    assert summer_snap.schema_version == 1
    assert len(summer_snap.countries) == 225

    state_bytes_after_run1 = state_path.read_bytes()
    ledger_after_run1 = load_published_ledger(state_path)
    assert ledger_after_run1.editions["summer"].package_version == "1.62-2026.47"
    assert ledger_after_run1.editions["winter"].package_version == "1.62-2026.47"
    assert ledger_after_run1.editions["summer"].country_count == 36
    assert ledger_after_run1.editions["winter"].country_count == 36

    # Run 2: exact same data on a LATER ISO week (+14 days -> 2026-W49) -> clean NO-OP!
    summary_2 = run_phase_a_release(
        state_path=state_path,
        out_dir=out_dir,
        changelogs_dir=changelogs_dir,
        laws_dir=LAWS_DIR,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        build_date=date(2026, 12, 4),  # 2026-W49
        write_state=True,
    )
    assert summary_2.any_changed is False
    assert summary_2.summer_changed is False
    assert summary_2.winter_changed is False
    assert summary_2.changed_editions == []
    assert summary_2.editions["summer"].package_version == "1.62-2026.47"
    assert summary_2.editions["winter"].package_version == "1.62-2026.47"
    assert state_path.read_bytes() == state_bytes_after_run1

    # Run 3: force_run=True on unchanged tree emits bundles/snapshots/changelogs
    # WITHOUT artificially mutating package_version or state/published.json
    forced_changelogs_dir = tmp_path / "forced_changelogs"
    summary_3 = run_phase_a_release(
        state_path=state_path,
        out_dir=out_dir,
        changelogs_dir=forced_changelogs_dir,
        laws_dir=LAWS_DIR,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        build_date=date(2026, 12, 4),
        write_state=True,
        force_run=True,
    )
    assert summary_3.force_run is True
    assert summary_3.any_changed is False
    assert summary_3.editions["summer"].package_version == "1.62-2026.47"
    assert summary_3.editions["winter"].package_version == "1.62-2026.47"
    assert (forced_changelogs_dir / "CHANGELOG_SUMMER.md").is_file()
    assert (forced_changelogs_dir / "CHANGELOG_WINTER.md").is_file()
    assert state_path.read_bytes() == state_bytes_after_run1
    forced_summer_md = (forced_changelogs_dir / "CHANGELOG_SUMMER.md").read_text("utf-8")
    assert "**Previous Version:** unchanged (forced rebuild)" in forced_summer_md
    assert "**Previous Version:** `1.62-2026.47`" not in forced_summer_md


def test_single_edition_winter_change_keeps_summer_untouched(tmp_path: Path) -> None:
    laws_copy = tmp_path / "laws"
    _copy_laws_tree(laws_copy)
    state_path = tmp_path / "state" / "published.json"
    out_dir = tmp_path / "dist"
    changelogs_dir = tmp_path / "changelogs"
    write_published_ledger(PublishedLedger(), state_path)

    # Initial release on 2026-W47
    first = run_phase_a_release(
        state_path=state_path,
        out_dir=out_dir,
        changelogs_dir=changelogs_dir,
        laws_dir=laws_copy,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        build_date=date(2026, 11, 20),
        write_state=True,
    )
    assert first.any_changed is True
    initial_ledger = load_published_ledger(state_path)

    # Mutate ONLY Croatia's winter rule (winter.lights_mandatory -> False)
    hr_path = laws_copy / "countries" / "hr.json"
    hr_data = cast(dict[str, object], json.loads(hr_path.read_text("utf-8")))
    winter_block = cast(dict[str, object], hr_data["winter"])
    assert winter_block["lights_mandatory"] is True
    winter_block["lights_mandatory"] = False
    hr_path.write_text(
        json.dumps(hr_data, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # Next week release on 2026-W48 -> ONLY winter updates, summer stays untouched!
    second_changelogs = tmp_path / "changelogs_run2"
    second = run_phase_a_release(
        state_path=state_path,
        out_dir=out_dir,
        changelogs_dir=second_changelogs,
        laws_dir=laws_copy,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        build_date=date(2026, 11, 27),
        write_state=True,
    )
    assert second.any_changed is True
    assert second.summer_changed is False
    assert second.winter_changed is True
    assert second.changed_editions == ["winter"]
    assert second.editions["summer"].package_version == "1.62-2026.47"
    assert second.editions["winter"].package_version == "1.62-2026.48"
    assert not (second_changelogs / "CHANGELOG_SUMMER.md").exists()
    assert (second_changelogs / "CHANGELOG_WINTER.md").is_file()

    updated_ledger = load_published_ledger(state_path)
    assert updated_ledger.editions["summer"] == initial_ledger.editions["summer"]
    assert updated_ledger.editions["winter"].package_version == "1.62-2026.48"
    assert (
        updated_ledger.editions["winter"].payload_sha256
        != initial_ledger.editions["winter"].payload_sha256
    )


def test_validation_failure_aborts_before_mutating_state(tmp_path: Path) -> None:
    icons_copy = tmp_path / "icons"
    shutil.copytree(ICONS_DIR, icons_copy)
    # Corrupt winter.jpg with truncated JPEG bytes so Offline SCS Validator fails with 00004
    (icons_copy / "winter.jpg").write_bytes(b"\xff\xd8\xff\xe0corrupt-truncated")

    state_path = tmp_path / "state" / "published.json"
    out_dir = tmp_path / "dist"
    changelogs_dir = tmp_path / "changelogs"
    original_state_bytes = write_published_ledger(PublishedLedger(), state_path)

    with pytest.raises(ValueError, match="00004"):
        run_phase_a_release(
            state_path=state_path,
            out_dir=out_dir,
            changelogs_dir=changelogs_dir,
            laws_dir=LAWS_DIR,
            mappings_path=MAPPINGS_PATH,
            baseline_dir=BASELINE_DIR,
            icons_dir=icons_copy,
            build_date=date(2026, 11, 20),
            write_state=True,
        )

    assert state_path.read_bytes() == original_state_bytes
    assert not (out_dir / "release_summary.json").exists()
    assert not (changelogs_dir / "CHANGELOG_SUMMER.md").exists()
    assert not (changelogs_dir / "CHANGELOG_WINTER.md").exists()


def test_cli_publish_release_end_to_end_json(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    state_path = tmp_path / "state" / "published.json"
    out_dir = tmp_path / "dist"
    changelogs_dir = tmp_path / "changelogs"
    write_published_ledger(PublishedLedger(), state_path)

    exit_code = main(
        [
            "publish",
            "release",
            "--state",
            str(state_path),
            "--out-dir",
            str(out_dir),
            "--changelogs-dir",
            str(changelogs_dir),
            "--laws-dir",
            str(LAWS_DIR),
            "--mappings",
            str(MAPPINGS_PATH),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--icons-dir",
            str(ICONS_DIR),
            "--build-date",
            "2026-11-20",
            "--write-state",
            "--json",
        ]
    )
    captured = capsys.readouterr()
    assert exit_code == 0, captured.err

    parsed = PhaseAReleaseSummary.model_validate_json(captured.out)
    assert parsed.any_changed is True
    assert parsed.changed_editions == ["summer", "winter"]
    assert parsed.editions["summer"].package_version == "1.62-2026.47"

    # Second CLI invocation on later date -> clean exit 0 no-op
    exit_code_2 = main(
        [
            "publish",
            "release",
            "--state",
            str(state_path),
            "--out-dir",
            str(out_dir),
            "--changelogs-dir",
            str(changelogs_dir),
            "--laws-dir",
            str(LAWS_DIR),
            "--mappings",
            str(MAPPINGS_PATH),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--icons-dir",
            str(ICONS_DIR),
            "--build-date",
            "2026-12-04",
            "--write-state",
            "--json",
        ]
    )
    captured_2 = capsys.readouterr()
    assert exit_code_2 == 0, captured_2.err
    parsed_2 = PhaseAReleaseSummary.model_validate_json(captured_2.out)
    assert parsed_2.any_changed is False
    assert parsed_2.changed_editions == []


def test_changelog_diff_renders_max_limit_uncommon_currency_and_local_prices(
    session_law_registry: LawRegistryBundle,
    session_baselines: SessionBaselines,
) -> None:
    snap_prev = build_realism_snapshot(
        session_law_registry,
        session_baselines.countries,
        session_baselines.locales,
        "summer",
    )

    prev_ro = snap_prev.countries["RO"]
    mut_truck_lanes = [
        lane.model_copy(update={"max_limit": 100, "uncommon": True})
        if lane.lane_speed_class == "motorway"
        else lane
        for lane in prev_ro.speed_limits["truck"]
    ]
    mut_ro = prev_ro.model_copy(
        update={
            "speed_limits": {**prev_ro.speed_limits, "truck": mut_truck_lanes},
            "fuel": prev_ro.fuel.model_copy(
                update={"currency": "EUR", "local_prices": {"diesel": 7.45}}
            ),
        }
    )
    snap_curr = snap_prev.model_copy(update={"countries": {**snap_prev.countries, "RO": mut_ro}})

    rendered = render_edition_changelog(
        "summer",
        "1.62-2026.48",
        "e" * 64,
        "f" * 64,
        snap_curr,
        previous_snapshot=snap_prev,
    ).decode("utf-8")
    assert "[max=100]" in rendered
    assert "[uncommon=true]" in rendered
    assert "[RON]" in rendered and "[EUR]" in rendered
    assert "local_prices(diesel: None -> 7.45)" in rendered
    assert "Coach (`bus`) Speed-Limit Policy" not in rendered


def test_changelog_emits_coach_policy_callout_only_when_bus_speed_limits_change(
    session_law_registry: LawRegistryBundle,
    session_baselines: SessionBaselines,
) -> None:
    snap_summer = build_realism_snapshot(
        session_law_registry,
        session_baselines.countries,
        session_baselines.locales,
        "summer",
    )
    snap_winter = build_realism_snapshot(
        session_law_registry,
        session_baselines.countries,
        session_baselines.locales,
        "winter",
    )
    marker = "> **Coach (`bus`) Speed-Limit Policy:**"

    def _diff_section(md: str) -> str:
        heading = "## Changes Since Previous Snapshot"
        assert heading in md
        tail = md.split(heading, 1)[1]
        return heading + tail.split("\n## ", 1)[0]

    # 1. Real Summer -> Winter diff (FI and EE seasonal bus speed drops)
    diff_bytes = render_edition_changelog(
        "winter",
        "1.62-2026.48",
        "a" * 64,
        "b" * 64,
        snap_winter,
        previous_snapshot=snap_summer,
    )
    assert not diff_bytes.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in diff_bytes
    diff_text = diff_bytes.decode("utf-8")
    seasonal_section = _diff_section(diff_text)
    callout_lines = [line for line in seasonal_section.splitlines() if line.startswith(marker)]
    assert len(callout_lines) == 1
    callout = callout_lines[0]
    for token in ("M3 Class III", "Tempo-100", "2002/85/EC", "60 mph", "Finland", "Estonia"):
        assert token in callout, f"Missing Coach policy token {token!r} in changelog callout"

    collector = ValidationCollector()
    check_license_taint_bytes(diff_bytes, "CHANGELOG_WINTER.md", collector)
    report = collector.build_report("CHANGELOG_WINTER.md", "workshop")
    assert report.ok is True
    assert report.issues == []

    # 2. Synthetic single-country bus-only diff (DE bus motorway mutated)
    bus_snap = snap_summer.model_copy(deep=True)
    de_bus_lanes = [
        lane.model_copy(update={"limit": 90, "max_limit": 90})
        if lane.lane_speed_class == "motorway"
        else lane
        for lane in bus_snap.countries["DE"].speed_limits["bus"]
    ]
    bus_snap.countries["DE"] = bus_snap.countries["DE"].model_copy(
        update={"speed_limits": {**bus_snap.countries["DE"].speed_limits, "bus": de_bus_lanes}}
    )
    bus_md = render_edition_changelog(
        "summer",
        "1.62-2026.48",
        "c" * 64,
        "d" * 64,
        bus_snap,
        previous_snapshot=snap_summer,
    ).decode("utf-8")
    bus_section = _diff_section(bus_md)
    assert len([line for line in bus_section.splitlines() if line.startswith(marker)]) == 1

    # 3. Fuel-only diff -> zero Coach policy callout
    fuel_snap = snap_summer.model_copy(deep=True)
    de_fuel = fuel_snap.countries["DE"].fuel
    fuel_snap.countries["DE"] = fuel_snap.countries["DE"].model_copy(
        update={
            "fuel": de_fuel.model_copy(
                update={
                    "eur_per_liter": round(de_fuel.eur_per_liter + 0.05, 3),
                    "local_prices": {
                        **de_fuel.local_prices,
                        "diesel": round(de_fuel.local_prices.get("diesel", 1.50) + 0.05, 3),
                    },
                }
            )
        }
    )
    fuel_md = render_edition_changelog(
        "summer",
        "1.62-2026.48",
        "e" * 64,
        "f" * 64,
        fuel_snap,
        previous_snapshot=snap_summer,
    ).decode("utf-8")
    assert "Coach (`bus`) Speed-Limit Policy" not in fuel_md
    assert "fuel:" in fuel_md

    # 4. Car-only diff -> zero Coach policy callout
    car_snap = snap_summer.model_copy(deep=True)
    fr_car_lanes = [
        lane.model_copy(update={"limit": 120, "max_limit": 120})
        if lane.lane_speed_class == "motorway"
        else lane
        for lane in car_snap.countries["FR"].speed_limits["car"]
    ]
    car_snap.countries["FR"] = car_snap.countries["FR"].model_copy(
        update={"speed_limits": {**car_snap.countries["FR"].speed_limits, "car": fr_car_lanes}}
    )
    car_md = render_edition_changelog(
        "summer",
        "1.62-2026.48",
        "1" * 64,
        "2" * 64,
        car_snap,
        previous_snapshot=snap_summer,
    ).decode("utf-8")
    assert "Coach (`bus`) Speed-Limit Policy" not in car_md
    assert "- **`FR`" in car_md and "speed_limits:" in car_md

    # 5. Identical-snapshot diff -> zero Coach policy callout
    same_md = render_edition_changelog(
        "summer",
        "1.62-2026.48",
        "3" * 64,
        "4" * 64,
        snap_summer,
        previous_snapshot=snap_summer,
    ).decode("utf-8")
    assert "Coach (`bus`) Speed-Limit Policy" not in same_md
    assert "- No country law field changes" in same_md


def test_cli_publish_release_previous_snapshots_dir_and_registry_validate_error_guard(
    session_law_registry: LawRegistryBundle,
    session_baselines: SessionBaselines,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Wire --previous-snapshots-dir with winter snapshot vs summer build to force structured diff
    prev_snaps_dir = tmp_path / "prev_snaps"
    prev_snaps_dir.mkdir()
    winter_snap = build_realism_snapshot(
        session_law_registry,
        session_baselines.countries,
        session_baselines.locales,
        "winter",
    )
    (prev_snaps_dir / "realism-snapshot-summer.json").write_text(
        winter_snap.model_dump_json(indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    state_path = tmp_path / "state" / "published.json"
    out_dir = tmp_path / "dist"
    changelogs_dir = tmp_path / "changelogs"
    write_published_ledger(PublishedLedger(), state_path)

    exit_code = main(
        [
            "publish",
            "release",
            "--state",
            str(state_path),
            "--out-dir",
            str(out_dir),
            "--changelogs-dir",
            str(changelogs_dir),
            "--laws-dir",
            str(LAWS_DIR),
            "--mappings",
            str(MAPPINGS_PATH),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--icons-dir",
            str(ICONS_DIR),
            "--build-date",
            "2026-11-20",
            "--previous-snapshots-dir",
            str(prev_snaps_dir),
            "--json",
        ]
    )
    captured = capsys.readouterr()
    assert exit_code == 0, captured.err
    summer_md = (changelogs_dir / "CHANGELOG_SUMMER.md").read_text("utf-8")
    assert "## Changes Since Previous Snapshot" in summer_md
    assert "HR" in summer_md

    # LO-05: _handle_registry_validate catches unexpected OSError cleanly
    def _boom(*_args: object, **_kwargs: object) -> list[str]:
        raise PermissionError("Simulated permission error")

    monkeypatch.setattr("ets2_realism.cli.validate_law_registry", _boom)
    exit_err = main(["registry", "validate", "--json"])
    err_out = capsys.readouterr()
    assert exit_err == 1
    payload = cast(dict[str, object], json.loads(err_out.out))
    assert payload["ok"] is False
    assert payload["issue_count"] == 1


def test_changelog_d16_fuel_table_alerts_and_open_data_attributions(
    session_law_registry: LawRegistryBundle,
    session_baselines: SessionBaselines,
) -> None:
    base_lock = load_prices_lockfile(LOCK_PATH)

    # 1. Clean live lock (no alerts, no fallback) omits alerts but renders 36-country fuel table
    clean_lock = base_lock.model_copy(
        update={
            "alerts": [],
            "countries": {
                iso2: entry.model_copy(update={"fallback_used": False})
                for iso2, entry in base_lock.countries.items()
            },
            "fx_rates": {
                ccy: fx.model_copy(update={"fallback_used": False})
                for ccy, fx in base_lock.fx_rates.items()
            },
        }
    )
    snap_clean = build_realism_snapshot(
        session_law_registry,
        session_baselines.countries,
        session_baselines.locales,
        "summer",
        prices_lock=clean_lock,
    )
    clean_md = render_edition_changelog(
        "summer",
        "1.62-2026.47",
        "a" * 64,
        "b" * 64,
        snap_clean,
        prices_lock=clean_lock,
    ).decode("utf-8")

    assert "## 36-Country Fuel Price Summary" in clean_md
    assert "- **Countries Covered:** `36` (Core) / `225` (Snapshot)" in clean_md
    assert "| `KZ` |" not in clean_md
    assert "| ISO2 | Currency | EUR/L Diesel | Local Diesel | Local 95 | Source | Freshness |" in (
        clean_md
    )
    assert "| `GB` | GBP (p/L) |" in clean_md
    assert "| `HU` | HUF |" in clean_md
    assert "| `DE` | EUR |" in clean_md
    assert "## Circuit-Breaker & Staleness Alerts" not in clean_md
    for iso2 in ("DE", "GB", "BG", "IS"):
        assert f"| `{iso2}` |" in clean_md
    # Verify GB pence formatting & IS integer formatting in table (no raw <sup> tags in Markdown)
    assert "<sup>" not in clean_md
    for attribution in (
        "EC Weekly Oil Bulletin CC BY 4.0",
        "fuel-prices.eu CC BY 4.0",
        "UK DESNZ OGL v3",
        "Norway SSB CC BY 4.0",
        "France Licence Ouverte",
        "Italy MIMIT IODL 2.0",
        "Spain MITECO",
        "Netherlands CBS",
        "Germany Tankerkönig CC BY 4.0",
        "Frankfurter v2 MIT",
        "ECB",
        "fawazahmed0 CC0",
    ):
        assert attribution in clean_md, f"Missing D-16 attribution in changelog: {attribution!r}"

    # 2. Lock with circuit-breaker & staleness alerts highlights Alerts section and sanitizes MD
    evil_detail = "Bad feed\n## Injected Heading\n`backtick` <script>x</script> " + ("A" * 300)
    alerted_lock = clean_lock.model_copy(
        update={
            "alerts": [
                LockAlert(
                    severity="warning",
                    code="price_jump_rejected",
                    scope="DE",
                    detail="Diesel jumped +32.0% WoW; retained previous lockfile value.",
                ),
                LockAlert(
                    severity="warning",
                    code="stale_tier1",
                    scope="NO",
                    detail=evil_detail,
                ),
            ]
        }
    )
    alerted_md = render_edition_changelog(
        "summer",
        "1.62-2026.47",
        "a" * 64,
        "b" * 64,
        snap_clean,
        prices_lock=alerted_lock,
    ).decode("utf-8")
    assert "## Circuit-Breaker & Staleness Alerts" in alerted_md
    assert "price_jump_rejected" in alerted_md
    assert "stale_tier1" in alerted_md
    assert "\n## Injected Heading" not in alerted_md
    assert "<script>" not in alerted_md
    assert "&lt;script&gt;x&lt;/script&gt;" in alerted_md
    stale_line = next(line for line in alerted_md.splitlines() if "stale_tier1" in line)
    detail_part = stale_line.split(":** ", 1)[1]
    assert "`" not in detail_part
    assert len(detail_part) <= 240


def test_phase_a_release_prices_lock_mutation_bumps_both_editions_and_cli_flag(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    base_lock = load_prices_lockfile(REPO_ROOT / "state" / "prices.lock.json")
    lock_path = tmp_path / "state" / "prices.lock.json"
    write_prices_lockfile(base_lock, lock_path)

    state_path = tmp_path / "state" / "published.json"
    out_dir = tmp_path / "dist"
    changelogs_dir = tmp_path / "changelogs"
    write_published_ledger(PublishedLedger(), state_path)

    # Initial CLI run with --prices-lock
    exit_1 = main(
        [
            "publish",
            "release",
            "--state",
            str(state_path),
            "--prices-lock",
            str(lock_path),
            "--out-dir",
            str(out_dir),
            "--changelogs-dir",
            str(changelogs_dir),
            "--laws-dir",
            str(LAWS_DIR),
            "--mappings",
            str(MAPPINGS_PATH),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--icons-dir",
            str(ICONS_DIR),
            "--build-date",
            "2026-11-20",
            "--write-state",
            "--json",
        ]
    )
    cap_1 = capsys.readouterr()
    assert exit_1 == 0, cap_1.err
    res_1 = PhaseAReleaseSummary.model_validate_json(cap_1.out)
    assert res_1.any_changed is True
    assert res_1.changed_editions == ["summer", "winter"]
    assert res_1.editions["summer"].validation_ok is True
    assert res_1.editions["winter"].validation_ok is True

    # Confirm 579 Workshop files (incl. 460 boards + 43 locales) and D-16 changelog content
    summer_ws_files = [p for p in (out_dir / "workshop" / "summer").rglob("*") if p.is_file()]
    assert len(summer_ws_files) == 579
    assert not any(p.suffix.lower() in {".dds", ".tobj"} for p in summer_ws_files)
    summer_md = (changelogs_dir / "CHANGELOG_SUMMER.md").read_text("utf-8")
    assert "## 36-Country Fuel Price Summary" in summer_md
    assert "EC Weekly Oil Bulletin CC BY 4.0" in summer_md

    # Mutate DE diesel price in prices.lock.json -> bumps BOTH editions cleanly next week
    de_old = base_lock.countries["DE"]
    de_new = de_old.model_copy(
        update={
            "eur_per_liter": round(de_old.eur_per_liter + 0.05, 3),
            "local_prices": {
                **de_old.local_prices,
                "diesel": round(de_old.local_prices["diesel"] + 0.05, 4),
            },
        }
    )
    updated_lock = base_lock.model_copy(update={"countries": {**base_lock.countries, "DE": de_new}})
    write_prices_lockfile(updated_lock, lock_path)

    res_2 = run_phase_a_release(
        state_path=state_path,
        prices_lock_path=lock_path,
        out_dir=out_dir,
        changelogs_dir=changelogs_dir,
        laws_dir=LAWS_DIR,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        build_date=date(2026, 11, 27),
        write_state=True,
    )
    assert res_2.any_changed is True
    assert res_2.summer_changed is True
    assert res_2.winter_changed is True
    assert res_2.editions["summer"].package_version == "1.62-2026.48"
    assert res_2.editions["winter"].package_version == "1.62-2026.48"


def test_md06_non_core_promods_snapshot_change_sets_snapshots_changed_without_bumping_core(
    tmp_path: Path,
) -> None:
    """MD-06 regression: non-Core ProMods price change sets snapshots_changed without Core bump."""
    base_lock = load_prices_lockfile(REPO_ROOT / "state" / "prices.lock.json")
    lock_path = tmp_path / "state" / "prices.lock.json"
    write_prices_lockfile(base_lock, lock_path)

    state_path = tmp_path / "state" / "published.json"
    out_dir = tmp_path / "dist"
    changelogs_dir = tmp_path / "changelogs"
    write_published_ledger(PublishedLedger(), state_path)

    # Run 1: initial baseline publish
    res_1 = run_phase_a_release(
        state_path=state_path,
        prices_lock_path=lock_path,
        out_dir=out_dir,
        changelogs_dir=changelogs_dir,
        laws_dir=LAWS_DIR,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        build_date=date(2026, 11, 20),
        write_state=True,
    )
    assert res_1.any_changed is True
    assert res_1.snapshots_changed is True
    prev_summer_snap_sha = res_1.editions["summer"].snapshot_sha256

    # Run 2: mutate ONLY Ukraine (UA — non-Core ProMods territory)
    ua_old = base_lock.countries["UA"]
    ua_new = ua_old.model_copy(
        update={
            "eur_per_liter": round(ua_old.eur_per_liter + 0.08, 3),
            "local_prices": {
                **ua_old.local_prices,
                "diesel": round(ua_old.local_prices["diesel"] + 3.5, 4),
            },
        }
    )
    updated_lock = base_lock.model_copy(update={"countries": {**base_lock.countries, "UA": ua_new}})
    write_prices_lockfile(updated_lock, lock_path)

    res_2 = run_phase_a_release(
        state_path=state_path,
        prices_lock_path=lock_path,
        out_dir=out_dir,
        changelogs_dir=changelogs_dir,
        laws_dir=LAWS_DIR,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        build_date=date(2026, 11, 27),
        write_state=True,
    )
    assert res_2.any_changed is False
    assert res_2.snapshots_changed is True
    assert res_2.editions["summer"].changed is False
    assert res_2.editions["summer"].snapshot_changed is True
    assert res_2.editions["summer"].package_version == "1.62-2026.47"
    assert res_2.editions["winter"].package_version == "1.62-2026.47"
    assert res_2.editions["summer"].snapshot_sha256 != prev_summer_snap_sha

    ledger_after_2 = load_published_ledger(state_path)
    assert ledger_after_2.editions["summer"].package_version == "1.62-2026.47"
    assert ledger_after_2.editions["summer"].snapshot_sha256 == (
        res_2.editions["summer"].snapshot_sha256
    )

    # Run 3: identical lockfile again -> both any_changed and snapshots_changed are False
    res_3 = run_phase_a_release(
        state_path=state_path,
        prices_lock_path=lock_path,
        out_dir=out_dir,
        changelogs_dir=changelogs_dir,
        laws_dir=LAWS_DIR,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        build_date=date(2026, 12, 4),
        write_state=True,
    )
    assert res_3.any_changed is False
    assert res_3.snapshots_changed is False


def test_changelog_d08_d12_global_coverage_tier3_rollup_and_expanded_attributions(
    session_law_registry: LawRegistryBundle,
    session_baselines: SessionBaselines,
) -> None:
    from ets2_realism.normalize.lockfile import CURATED_TIER3_SOURCES

    base_lock = load_prices_lockfile(LOCK_PATH)

    # Simulate realistic mix: live EU Tier 1 (DE), live Global Tier 1 (US), live Tier 2 (SA),
    # and 140+ Tier 3 curated baselines (with 12 overdue >180d) + 100+ extended fallback FX.
    updated_countries = dict(base_lock.countries)
    updated_countries["DE"] = updated_countries["DE"].model_copy(
        update={"source": "ec_weekly_oil_bulletin", "fallback_used": False}
    )
    updated_countries["US"] = updated_countries["US"].model_copy(
        update={"source": "us_eia_v2", "fallback_used": False}
    )
    updated_countries["SA"] = updated_countries["SA"].model_copy(
        update={"source": "sa_aramco", "fallback_used": False}
    )

    t3_iso2s = sorted(
        iso2 for iso2, entry in updated_countries.items() if entry.source in CURATED_TIER3_SOURCES
    )
    assert len(t3_iso2s) >= 140  # 140+ Tier 3 curated global baselines

    # Ensure deterministic extended fallback FX rollup (>20) even after live FX runs succeed
    from ets2_realism.normalize.currencies import EXTENDED_GLOBAL_CURRENCIES

    updated_fx = dict(base_lock.fx_rates)
    ext_fx_keys = sorted(c for c in updated_fx if c in EXTENDED_GLOBAL_CURRENCIES)
    for ccy in ext_fx_keys[:40]:
        updated_fx[ccy] = updated_fx[ccy].model_copy(update={"fallback_used": True})

    synthetic_alerts = [
        LockAlert(
            severity="warning",
            code="tier2_rate_limited",
            scope="sa_aramco",
            detail="HTTP 403 Akamai WAF",
        ),
        *[
            LockAlert(
                severity="warning",
                code="stale_tier3_curated",
                scope=iso2,
                detail=f"Tier 3 curated baseline for {iso2} is 200 days old (limit=180d).",
            )
            for iso2 in t3_iso2s[:12]
        ],
    ]
    mixed_lock = base_lock.model_copy(
        update={
            "countries": updated_countries,
            "fx_rates": updated_fx,
            "alerts": synthetic_alerts,
        }
    )
    snap = build_realism_snapshot(
        session_law_registry,
        session_baselines.countries,
        session_baselines.locales,
        "summer",
        prices_lock=mixed_lock,
    )
    md = render_edition_changelog(
        "summer",
        "1.62-2026.47",
        "a" * 64,
        "b" * 64,
        snap,
        prices_lock=mixed_lock,
    ).decode("utf-8")

    # Core table strictly 36 data rows
    assert "## 36-Country Fuel Price Summary" in md
    table_start = md.index("| ISO2 | Currency |")
    table_end = md.index("## Global Snapshot Coverage")
    table_rows = [line for line in md[table_start:table_end].splitlines() if line.startswith("| `")]
    assert len(table_rows) == 36

    # Compact Global Snapshot Coverage summary block right before Attribution & Licensing
    assert "## Global Snapshot Coverage" in md
    assert md.index("## Global Snapshot Coverage") < md.index("## Attribution & Licensing")
    assert (
        "`225`"
        in md[md.index("## Global Snapshot Coverage") : md.index("## Attribution & Licensing")]
    )
    assert "Live Tier 1 EU" in md
    assert "Live Tier 1 Global" in md
    assert "Live Tier 2 National Portals" in md
    assert f"Tier 3 Curated Global Baselines:** `{len(t3_iso2s)}` territories" in md

    # Noise-controlled Tier 3 rollup: 1 summary line instead of 140+ individual ISO-2 codes!
    expected_t3_summary = (
        f"- **Tier 3 Curated Global Baselines Retained:** `{len(t3_iso2s)}` territories "
        "(`12` overdue >180d)"
    )
    assert expected_t3_summary in md
    assert "`stale_tier3_curated`" not in md
    # Core / Tier 1 / Tier 2 anomalies remain itemized
    assert "`tier2_rate_limited` (`sa_aramco`)" in md
    # Large extended fallback FX list summarized concisely instead of printing 140+ codes
    alerts_section = md[
        md.index("## Circuit-Breaker & Staleness Alerts") : md.index(
            "## 36-Country Fuel Price Summary"
        )
    ]
    assert "extended global currencies" in alerts_section
    assert "`ZW`" not in alerts_section

    # Expanded Global Tier 1 & active Tier 2 open-data attributions (D-05, D-12)
    for attr in (
        "U.S. EIA",
        "Brazil ANP",
        "Argentina Energía",
        "Colombia MinMinas/CREG",
        "Chile CNE",
        "Malaysia OpenDOSM CC BY 4.0",
        "Japan METI",
        "Korea KNOC Opinet",
        "Iceland Gasvaktin MIT",
        "Switzerland BFS OPEN-BY",
        "Moldova ANRE",
        "North Macedonia ERC",
        "Saudi Aramco",
    ):
        assert attr in md, f"Missing D-12 attribution: {attr!r}"
    for retired_attr in (
        "Russia Rosstat",
        "Israel MoE",
        "UAE MOEI",
        "South Africa DMRE/CEF",
        "Nigeria NBS",
    ):
        assert retired_attr not in md, f"Retired Tier 2 attribution remained: {retired_attr!r}"


def test_changelog_rolls_up_extended_fx_warning_alerts_while_keeping_core_itemized_hi03(
    session_law_registry: LawRegistryBundle,
    session_baselines: SessionBaselines,
) -> None:
    """HI-03: >5 extended global FX warning alerts roll up into one line; Core FX stays itemized."""
    base_lock = load_prices_lockfile(LOCK_PATH)
    ext_fx_alerts = [
        LockAlert(
            severity="warning",
            code="fx_lockfile_retained",
            scope=ccy,
            detail=f"Retained previous lockfile rate for {ccy}.",
        )
        for ccy in ("AED", "AFN", "AMD", "AOA", "ARS", "BHD", "BND")
    ]
    core_fx_alert = LockAlert(
        severity="warning",
        code="fx_divergence_warning",
        scope="PLN",
        detail="PLN FX divergence 2.5% exceeds 2.0% threshold.",
    )
    lock = base_lock.model_copy(update={"alerts": [core_fx_alert, *ext_fx_alerts]})
    snap = build_realism_snapshot(
        session_law_registry,
        session_baselines.countries,
        session_baselines.locales,
        "summer",
        prices_lock=lock,
    )
    md = render_edition_changelog(
        "summer", "1.62-2026.47", "a" * 64, "b" * 64, snap, prices_lock=lock
    ).decode("utf-8")
    alerts_section = md[
        md.index("## Circuit-Breaker & Staleness Alerts") : md.index(
            "## 36-Country Fuel Price Summary"
        )
    ]
    assert "`fx_divergence_warning` (`PLN`)" in alerts_section
    assert "`extended_fx_alerts` (`extended_fx`)" in alerts_section
    assert "`7` extended global FX warning alerts" in alerts_section
    assert "`fx_lockfile_retained` (`AED`)" not in alerts_section


def test_changelog_neutralizes_markdown_link_image_and_pipe_injection_md06(
    session_law_registry: LawRegistryBundle,
    session_baselines: SessionBaselines,
) -> None:
    """MD-06: Alert detail strings escape [, ], and | to block Markdown image/link injection."""
    base_lock = load_prices_lockfile(LOCK_PATH)
    evil_alert = LockAlert(
        severity="warning",
        code="tier2_portal_outage",
        scope="sa_aramco",
        detail="Upstream ![img](https://evil.example/px) [click](https://phish.example) a|b",
    )
    lock = base_lock.model_copy(update={"alerts": [evil_alert]})
    snap = build_realism_snapshot(
        session_law_registry,
        session_baselines.countries,
        session_baselines.locales,
        "summer",
        prices_lock=lock,
    )
    md = render_edition_changelog(
        "summer", "1.62-2026.47", "a" * 64, "b" * 64, snap, prices_lock=lock
    ).decode("utf-8")
    assert "![img](" not in md
    assert "[click](" not in md
    assert "!\\[img\\](" in md
    assert "\\[click\\](" in md
    assert "a\\|b" in md


def test_cli_previous_snapshots_dir_uses_bounded_hygiene_loader_and_dynamic_anchor_year(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Previous snapshots use load_realism_snapshot (no BOM) & anchor_year tracks build_date."""
    state_path = tmp_path / "state" / "published.json"
    out_dir = tmp_path / "dist"
    changelogs_dir = tmp_path / "changelogs"
    prev_dir = tmp_path / "prev_snapshots"
    prev_dir.mkdir(parents=True)
    write_published_ledger(PublishedLedger(), state_path)

    # Leading UTF-8 BOM in previous snapshot must be rejected by load_realism_snapshot()
    (prev_dir / "realism-snapshot-summer.json").write_bytes(b"\xef\xbb\xbf{}")
    exit_bom = main(
        [
            "publish",
            "release",
            "--state",
            str(state_path),
            "--out-dir",
            str(out_dir),
            "--changelogs-dir",
            str(changelogs_dir),
            "--laws-dir",
            str(LAWS_DIR),
            "--mappings",
            str(MAPPINGS_PATH),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--icons-dir",
            str(ICONS_DIR),
            "--build-date",
            "2027-01-15",
            "--previous-snapshots-dir",
            str(prev_dir),
        ]
    )
    bom_out = capsys.readouterr()
    assert exit_bom == 1
    assert "BOM" in bom_out.err

    # Without --anchor-year, build_date=2027-01-15 resolves snapshots anchored to 2027
    exit_2027 = main(
        [
            "publish",
            "release",
            "--state",
            str(state_path),
            "--out-dir",
            str(out_dir),
            "--changelogs-dir",
            str(changelogs_dir),
            "--laws-dir",
            str(LAWS_DIR),
            "--mappings",
            str(MAPPINGS_PATH),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--icons-dir",
            str(ICONS_DIR),
            "--build-date",
            "2027-01-15",
            "--json",
        ]
    )
    out_2027 = capsys.readouterr()
    assert exit_2027 == 0, out_2027.err
    summer_snap = RealismSnapshot.model_validate_json(
        (out_dir / "snapshots" / "realism-snapshot-summer.json").read_text("utf-8")
    )
    assert summer_snap.anchor_date == "2027-07-15"


def test_phase_a_release_populates_candidate_state_for_both_write_state_modes(
    tmp_path: Path,
) -> None:
    from ets2_realism.publish.release import EditionReleaseResult

    state_path = tmp_path / "state" / "published.json"
    out_dir = tmp_path / "dist"
    changelogs_dir = tmp_path / "changelogs"
    initial_state_bytes = write_published_ledger(PublishedLedger(), state_path)

    # 1. write_state=False populates candidate_state and round-trips through release_summary.json
    # without mutating state/published.json.
    dry_summary = run_phase_a_release(
        state_path=state_path,
        out_dir=out_dir,
        changelogs_dir=changelogs_dir,
        laws_dir=LAWS_DIR,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        build_date=date(2026, 11, 20),
        write_state=False,
    )
    assert state_path.read_bytes() == initial_state_bytes
    roundtripped = PhaseAReleaseSummary.model_validate_json(
        (out_dir / "release_summary.json").read_text("utf-8")
    )
    assert roundtripped == dry_summary
    for edition in ("summer", "winter"):
        ed_res = roundtripped.editions[edition]
        assert ed_res.candidate_state is not None
        assert ed_res.candidate_state.package_version == ed_res.package_version
        assert ed_res.candidate_state.payload_sha256 == ed_res.payload_sha256
        assert ed_res.candidate_state.snapshot_sha256 == ed_res.snapshot_sha256
        assert ed_res.candidate_state.country_count == 36
        assert ed_res.candidate_state.file_count > 0

    # 2. write_state=True writes state/published.json identically to candidate_state.
    written_summary = run_phase_a_release(
        state_path=state_path,
        out_dir=out_dir,
        changelogs_dir=changelogs_dir,
        laws_dir=LAWS_DIR,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        build_date=date(2026, 11, 20),
        write_state=True,
    )
    loaded_ledger = load_published_ledger(state_path)
    assert loaded_ledger.editions["summer"] == written_summary.editions["summer"].candidate_state
    assert loaded_ledger.editions["winter"] == written_summary.editions["winter"].candidate_state

    # 3. Backward compatibility: legacy EditionReleaseResult payload omitting candidate_state
    # validates cleanly with candidate_state=None.
    legacy_payload = cast(
        dict[str, object],
        written_summary.editions["summer"].model_dump(mode="python"),
    )
    del legacy_payload["candidate_state"]
    legacy_result = EditionReleaseResult.model_validate(legacy_payload)
    assert legacy_result.candidate_state is None
