"""Offline unit and integration tests for PUB-03 Core-vs-Extended anomaly gate."""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _sample_fetch_summary_payload(
    *,
    ok: bool = True,
    eu_tier1_feeds_succeeded: int = 8,
    eu_tier1_feeds_failed: int = 0,
    alerts: list[dict[str, object]] | None = None,
    provider_statuses: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    statuses = (
        [
            {
                "provider": "ec_weekly_oil_bulletin",
                "ok": True,
                "detail": None,
                "data_date": "2026-12-14",
            },
            {
                "provider": "uk_desnz",
                "ok": True,
                "detail": None,
                "data_date": "2026-12-14",
            },
        ]
        if provider_statuses is None
        else provider_statuses
    )
    return {
        "ok": ok,
        "fx_only": False,
        "dry_run": False,
        "lock_path": "state/prices.lock.json",
        "tier1_feeds_succeeded": eu_tier1_feeds_succeeded,
        "tier1_feeds_failed": eu_tier1_feeds_failed,
        "eu_tier1_feeds_succeeded": eu_tier1_feeds_succeeded,
        "eu_tier1_feeds_failed": eu_tier1_feeds_failed,
        "global_tier1_feeds_succeeded": 5,
        "global_tier1_feeds_failed": 0,
        "tier2_feeds_succeeded": 5,
        "tier2_feeds_failed": 0,
        "countries_updated": 180,
        "countries_fallback": 45,
        "fx_currencies_validated": 151,
        "alerts": [] if alerts is None else alerts,
        "provider_statuses": statuses,
    }


def _sample_validation_report_payload(
    *,
    target: str = "dist/workshop/summer",
    mode: str = "workshop",
    ok: bool = True,
    error_count: int = 0,
    warning_count: int = 0,
    issues: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    return {
        "target": target,
        "mode": mode,
        "ok": ok,
        "error_count": error_count,
        "warning_count": warning_count,
        "issues": [] if issues is None else issues,
    }


def _sample_release_summary_payload(
    *,
    summer_validation_ok: bool = True,
    winter_validation_ok: bool = True,
) -> dict[str, object]:
    return {
        "build_date": "2026-12-18",
        "force_run": False,
        "any_changed": True,
        "snapshots_changed": True,
        "summer_changed": True,
        "winter_changed": False,
        "changed_editions": ["summer"],
        "editions": {
            "summer": {
                "edition": "summer",
                "changed": True,
                "snapshot_changed": True,
                "package_version": "1.62-2026.51",
                "previous_package_version": "1.62-2026.50",
                "payload_sha256": "a" * 64,
                "snapshot_sha256": "b" * 64,
                "workshop_dir": "dist/workshop/summer",
                "local_zip_path": "dist/local/ETS2_Country_Realism_Core_Summer.zip",
                "snapshot_path": "dist/snapshots/realism-snapshot-summer.json",
                "changelog_path": "CHANGELOG_SUMMER.md",
                "validation_ok": summer_validation_ok,
            },
            "winter": {
                "edition": "winter",
                "changed": False,
                "snapshot_changed": False,
                "package_version": "1.62-2026.50",
                "previous_package_version": "1.62-2026.50",
                "payload_sha256": "c" * 64,
                "snapshot_sha256": "d" * 64,
                "workshop_dir": "dist/workshop/winter",
                "local_zip_path": "dist/local/ETS2_Country_Realism_Core_Winter.zip",
                "snapshot_path": "dist/snapshots/realism-snapshot-winter.json",
                "changelog_path": None,
                "validation_ok": winter_validation_ok,
            },
        },
    }


def test_tracer_gate_allows_committed_prices_lock_clean_fetch_and_clean_validation(
    tmp_path: Path,
) -> None:
    from ets2_realism.publish.gate import (
        evaluate_publish_anomaly_gate_from_paths,
        serialize_gate_report_bytes,
    )

    fetch_path = tmp_path / "fetch_summary.json"
    fetch_path.write_text(
        json.dumps(_sample_fetch_summary_payload(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    validation_path = tmp_path / "validation_summer.json"
    validation_path.write_text(
        json.dumps(_sample_validation_report_payload(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    report = evaluate_publish_anomaly_gate_from_paths(
        fetch_summary_path=fetch_path,
        validation_report_paths=[validation_path],
        prices_lock_path=REPO_ROOT / "state" / "prices.lock.json",
    )

    assert report.allow is True
    assert report.exit_code == 0
    assert report.blocking_reasons == []
    assert report.core_runtime_fallback_count == 0
    assert report.core_runtime_fallback_iso2s == []
    assert report.core_seeded_fallback_iso2s == ["AL", "BA", "ME", "RS", "RU", "TR", "XK"]
    assert report.validation_reports_checked == 1

    serialized = serialize_gate_report_bytes(report)
    assert not serialized.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in serialized
    assert serialized.endswith(b"\n")
    parsed: object = json.loads(serialized.decode("utf-8"))
    assert isinstance(parsed, dict)
    expected_bytes = (
        json.dumps(parsed, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    assert serialized == expected_bytes
