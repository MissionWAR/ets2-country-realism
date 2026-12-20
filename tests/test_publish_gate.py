"""Offline unit and integration tests for PUB-03 Core-vs-Extended anomaly gate."""

from __future__ import annotations

import json
from pathlib import Path

from ets2_realism.normalize.lockfile import load_prices_lockfile
from ets2_realism.normalize.models import CountryFuelLockEntry, PricesLockfile
from ets2_realism.validate.models import ValidationReport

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


def _clean_validation_report(target: str = "dist/workshop/summer") -> ValidationReport:
    return ValidationReport(
        target=target,
        mode="workshop",
        ok=True,
        error_count=0,
        warning_count=0,
        issues=[],
    )


def test_gate_core_fallback_exact_boundary_six_allows_seven_blocks() -> None:
    from ets2_realism.publish.gate import evaluate_publish_anomaly_gate

    six_isos = ["DE", "FR", "IT", "ES", "PL", "NL"]
    six_alerts: list[dict[str, object]] = [
        {
            "severity": "warning",
            "code": "price_lockfile_retained",
            "scope": iso2,
            "detail": f"Retained lockfile price for {iso2}",
        }
        for iso2 in six_isos
    ]
    report_six = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(alerts=six_alerts),
        [_clean_validation_report()],
    )
    assert report_six.allow is True
    assert report_six.exit_code == 0
    assert report_six.core_runtime_fallback_count == 6
    assert report_six.core_runtime_fallback_iso2s == sorted(six_isos)
    assert report_six.blocking_reasons == []

    seven_isos = [*six_isos, "BE"]
    seven_alerts: list[dict[str, object]] = [
        {
            "severity": "warning",
            "code": "price_lockfile_retained",
            "scope": iso2,
            "detail": f"Retained lockfile price for {iso2}",
        }
        for iso2 in seven_isos
    ]
    report_seven = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(alerts=seven_alerts),
        [_clean_validation_report()],
    )
    assert report_seven.allow is False
    assert report_seven.exit_code == 2
    assert report_seven.core_runtime_fallback_count == 7
    assert report_seven.core_runtime_fallback_iso2s == sorted(seven_isos)
    assert any(
        finding.code == "core_fallback_threshold_exceeded"
        for finding in report_seven.blocking_reasons
    )


def test_gate_core_fallback_counts_non_seeded_lockfile_entries_and_deduplicates() -> None:
    from ets2_realism.publish.gate import evaluate_publish_anomaly_gate

    committed_lock = load_prices_lockfile(REPO_ROOT / "state" / "prices.lock.json")

    # Duplicate alerts for DE plus 5 distinct Core countries => still exactly 6 (allow).
    dup_alerts: list[dict[str, object]] = [
        {
            "severity": "warning",
            "code": "price_lockfile_retained",
            "scope": "DE",
            "detail": "Retained DE",
        },
        {
            "severity": "warning",
            "code": "price_feed_missing",
            "scope": "DE",
            "detail": "Missing live feed for DE",
        },
        *[
            {
                "severity": "warning",
                "code": "price_lockfile_retained",
                "scope": iso2,
                "detail": f"Retained {iso2}",
            }
            for iso2 in ("FR", "IT", "ES", "PL", "NL")
        ],
    ]
    report_dedup = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(alerts=dup_alerts),
        [_clean_validation_report()],
        prices_lock=committed_lock,
    )
    assert report_dedup.allow is True
    assert report_dedup.exit_code == 0
    assert report_dedup.core_runtime_fallback_count == 6
    assert report_dedup.core_seeded_fallback_iso2s == ["AL", "BA", "ME", "RS", "RU", "TR", "XK"]

    # 7 non-seeded fallback_used=True Core entries in prices_lock => blocks (exit_code=2).
    updated_countries: dict[str, CountryFuelLockEntry] = dict(committed_lock.countries)
    non_seeded_seven = ["DE", "FR", "IT", "ES", "PL", "NL", "BE"]
    for iso2 in non_seeded_seven:
        updated_countries[iso2] = updated_countries[iso2].model_copy(
            update={"fallback_used": True, "source": "ec_weekly_oil_bulletin"}
        )
    lock_seven = PricesLockfile(
        schema_version=1,
        updated_at=committed_lock.updated_at,
        fx_rates=committed_lock.fx_rates,
        countries=updated_countries,
        alerts=[],
    )
    report_lock_seven = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(alerts=[]),
        [_clean_validation_report()],
        prices_lock=lock_seven,
    )
    assert report_lock_seven.allow is False
    assert report_lock_seven.exit_code == 2
    assert report_lock_seven.core_runtime_fallback_count == 7
    assert report_lock_seven.core_runtime_fallback_iso2s == sorted(non_seeded_seven)
    assert any(
        finding.code == "core_fallback_threshold_exceeded"
        for finding in report_lock_seven.blocking_reasons
    )


def test_gate_blocks_on_fetch_ok_false_and_zero_eu_tier1_feeds() -> None:
    from ets2_realism.publish.gate import evaluate_publish_anomaly_gate

    report_fetch_failed = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(ok=False),
        [_clean_validation_report()],
    )
    assert report_fetch_failed.allow is False
    assert report_fetch_failed.exit_code == 2
    assert any(f.code == "fetch_run_failed" for f in report_fetch_failed.blocking_reasons)

    report_zero_eu = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(eu_tier1_feeds_succeeded=0, eu_tier1_feeds_failed=8),
        [_clean_validation_report()],
    )
    assert report_zero_eu.allow is False
    assert report_zero_eu.exit_code == 2
    assert any(f.code == "eu_core_tier1_total_outage" for f in report_zero_eu.blocking_reasons)

    report_one_eu = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(eu_tier1_feeds_succeeded=1, eu_tier1_feeds_failed=7),
        [_clean_validation_report()],
    )
    assert report_one_eu.allow is True
    assert report_one_eu.exit_code == 0
    assert report_one_eu.eu_tier1_feeds_succeeded == 1


def test_gate_ec_wob_fallback_recovered_allows_both_failed_blocks() -> None:
    from ets2_realism.publish.gate import evaluate_publish_anomaly_gate

    # Primary EC WOB failed, fallback fionnhughes_ec_wob recovered -> ALLOW + info warning.
    recovered = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(
            provider_statuses=[
                {"provider": "ec_weekly_oil_bulletin", "ok": False, "detail": "HTTP 503"},
                {"provider": "fionnhughes_ec_wob", "ok": True, "detail": "Recovered"},
            ]
        ),
        [_clean_validation_report()],
    )
    assert recovered.allow is True
    assert recovered.exit_code == 0
    assert recovered.blocking_reasons == []
    assert any(w.code == "ec_wob_fallback_recovered" for w in recovered.informational_warnings)

    # Both EC WOB primary and fallback failed -> BLOCK.
    both_failed = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(
            provider_statuses=[
                {"provider": "ec_weekly_oil_bulletin", "ok": False, "detail": "HTTP 503"},
                {"provider": "fionnhughes_ec_wob", "ok": False, "detail": "HTTP 502"},
            ]
        ),
        [_clean_validation_report()],
    )
    assert both_failed.allow is False
    assert both_failed.exit_code == 2
    assert any(f.code == "ec_wob_unrecovered_outage" for f in both_failed.blocking_reasons)

    # Primary failed and fallback absent -> BLOCK.
    fallback_absent = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(
            provider_statuses=[
                {"provider": "ec_weekly_oil_bulletin", "ok": False, "detail": "Timeout"},
            ]
        ),
        [_clean_validation_report()],
    )
    assert fallback_absent.allow is False
    assert fallback_absent.exit_code == 2
    assert any(f.code == "ec_wob_unrecovered_outage" for f in fallback_absent.blocking_reasons)


def test_gate_blocks_on_core_price_jump_bounds_pipeline_and_core_fx_errors() -> None:
    from ets2_realism.publish.gate import evaluate_publish_anomaly_gate

    # Core price_jump_rejected blocks even if severity is downgraded to warning.
    jump_report = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(
            alerts=[
                {
                    "severity": "warning",
                    "code": "price_jump_rejected",
                    "scope": "DE",
                    "detail": "Rejected >25% WoW jump for DE",
                }
            ]
        ),
        [_clean_validation_report()],
    )
    assert jump_report.allow is False
    assert jump_report.exit_code == 2
    assert jump_report.core_runtime_fallback_iso2s == ["DE"]
    assert any(
        f.code == "price_jump_rejected" and f.scope == "DE" for f in jump_report.blocking_reasons
    )

    # Core price_bounds_rejected blocks even if severity is warning.
    bounds_report = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(
            alerts=[
                {
                    "severity": "warning",
                    "code": "price_bounds_rejected",
                    "scope": "FR",
                    "detail": "Rejected >5.00 EUR/L for FR",
                }
            ]
        ),
        [_clean_validation_report()],
    )
    assert bounds_report.allow is False
    assert bounds_report.exit_code == 2
    assert bounds_report.core_runtime_fallback_iso2s == ["FR"]
    assert any(
        f.code == "price_bounds_rejected" and f.scope == "FR"
        for f in bounds_report.blocking_reasons
    )

    # Pipeline total_tier1_outage error blocks.
    pipeline_report = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(
            alerts=[
                {
                    "severity": "error",
                    "code": "total_tier1_outage",
                    "scope": "pipeline",
                    "detail": "All EU Tier 1 feeds failed",
                }
            ]
        ),
        [_clean_validation_report()],
    )
    assert pipeline_report.allow is False
    assert pipeline_report.exit_code == 2
    assert any(f.code == "total_tier1_outage" for f in pipeline_report.blocking_reasons)

    # Core FX error alerts on PLN, GBP, SEK block.
    for code, ccy in (
        ("fx_missing_rate", "PLN"),
        ("fx_sanity_rejected", "GBP"),
        ("fx_divergence_rejected", "SEK"),
    ):
        fx_report = evaluate_publish_anomaly_gate(
            _sample_fetch_summary_payload(
                alerts=[
                    {
                        "severity": "error",
                        "code": code,
                        "scope": ccy,
                        "detail": f"Core FX error on {ccy}",
                    }
                ]
            ),
            [_clean_validation_report()],
        )
        assert fx_report.allow is False
        assert fx_report.exit_code == 2
        assert any(f.code == code and f.scope == ccy for f in fx_report.blocking_reasons)


def test_gate_blocks_on_core_iso2_aliases_el_and_uk() -> None:
    from ets2_realism.publish.gate import evaluate_publish_anomaly_gate

    el_report = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(
            alerts=[
                {
                    "severity": "error",
                    "code": "price_jump_rejected",
                    "scope": "EL",
                    "detail": "Greece jump rejected",
                }
            ]
        ),
        [_clean_validation_report()],
    )
    assert el_report.allow is False
    assert el_report.exit_code == 2
    assert el_report.core_runtime_fallback_iso2s == ["GR"]
    assert any(
        f.code == "price_jump_rejected" and f.scope == "GR" for f in el_report.blocking_reasons
    )

    uk_report = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(
            alerts=[
                {
                    "severity": "error",
                    "code": "price_bounds_rejected",
                    "scope": "UK",
                    "detail": "UK bounds rejected",
                }
            ]
        ),
        [_clean_validation_report()],
    )
    assert uk_report.allow is False
    assert uk_report.exit_code == 2
    assert uk_report.core_runtime_fallback_iso2s == ["GB"]
    assert any(
        f.code == "price_bounds_rejected" and f.scope == "GB" for f in uk_report.blocking_reasons
    )


def test_gate_allows_benign_tier3_extended_fx_tier2_and_recovered_national_notices() -> None:
    from ets2_realism.publish.gate import evaluate_publish_anomaly_gate

    benign_alerts: list[dict[str, object]] = [
        {
            "severity": "warning",
            "code": "stale_tier3_curated",
            "scope": "AF",
            "detail": "Tier 3 overdue >180d",
        },
        {
            "severity": "warning",
            "code": "stale_tier3_curated",
            "scope": "SY",
            "detail": "Tier 3 overdue >180d",
        },
        {
            "severity": "warning",
            "code": "stale_tier3_curated",
            "scope": "BR",
            "detail": "Tier 3 overdue >180d",
        },
        {
            "severity": "warning",
            "code": "fx_divergence_warning",
            "scope": "ARS",
            "detail": "Extended FX warning on ARS",
        },
        {
            "severity": "error",
            "code": "fx_sanity_rejected",
            "scope": "LBP",
            "detail": "Extended FX sanity error on LBP",
        },
        {
            "severity": "warning",
            "code": "fx_lockfile_retained",
            "scope": "AUD",
            "detail": "Extended FX lockfile retained on AUD",
        },
        {
            "severity": "error",
            "code": "fx_missing_rate",
            "scope": "USD",
            "detail": "Extended FX missing rate on USD",
        },
        {
            "severity": "warning",
            "code": "tier2_portal_outage",
            "scope": "sa_aramco",
            "detail": "Saudi Aramco portal timeout",
        },
        {
            "severity": "warning",
            "code": "global_tier1_outage",
            "scope": "us_eia",
            "detail": "US EIA temporary 503",
        },
        {
            "severity": "warning",
            "code": "price_lockfile_retained",
            "scope": "US",
            "detail": "Non-Core US fallback",
        },
        {
            "severity": "warning",
            "code": "price_lockfile_retained",
            "scope": "JP",
            "detail": "Non-Core JP fallback",
        },
        {
            "severity": "warning",
            "code": "price_lockfile_retained",
            "scope": "IE",
            "detail": "Non-Core IE fallback",
        },
        {
            "severity": "warning",
            "code": "price_jump_override_accepted",
            "scope": "DE",
            "detail": "Accepted >25% override for DE",
        },
        {
            "severity": "warning",
            "code": "supplemental_grade_rejected",
            "scope": "FR",
            "detail": "Supplemental LPG grade rejected",
        },
        {
            "severity": "warning",
            "code": "feed_outage",
            "scope": "es_miteco",
            "detail": "Spain national portal HTTP 503 (covered by EC WOB)",
        },
    ]

    report = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(alerts=benign_alerts),
        [_clean_validation_report()],
    )
    assert report.allow is True
    assert report.exit_code == 0
    assert report.blocking_reasons == []
    assert report.core_runtime_fallback_count == 0
    assert report.core_runtime_fallback_iso2s == []
    assert len(report.informational_warnings) == len(benign_alerts)
    recorded_codes = {w.code for w in report.informational_warnings}
    assert {
        "stale_tier3_curated",
        "fx_divergence_warning",
        "fx_sanity_rejected",
        "fx_lockfile_retained",
        "fx_missing_rate",
        "tier2_portal_outage",
        "global_tier1_outage",
        "price_lockfile_retained",
        "price_jump_override_accepted",
        "supplemental_grade_rejected",
        "feed_outage",
    } <= recorded_codes
