"""Offline unit and integration tests for PUB-03 Core-vs-Extended anomaly gate."""

from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import cast

import pytest
from pydantic import ValidationError

from ets2_realism.normalize.lockfile import load_prices_lockfile
from ets2_realism.normalize.models import CountryFuelLockEntry, PricesLockfile
from ets2_realism.validate.models import (
    ValidationIssue,
    ValidationReport,
    ValidationSeverity,
)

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


def test_gate_blocks_on_missing_validation_reports_and_scs_errors_warnings_taint() -> None:
    from ets2_realism.publish.gate import evaluate_publish_anomaly_gate

    # 0 validation reports supplied -> BLOCK.
    empty_report = evaluate_publish_anomaly_gate(_sample_fetch_summary_payload(), [])
    assert empty_report.allow is False
    assert empty_report.exit_code == 2
    assert empty_report.validation_reports_checked == 0
    assert any(f.code == "missing_validation_reports" for f in empty_report.blocking_reasons)

    # SCS error (00003), warnings (WARN 00001 / WARN 00002), and license taint -> BLOCK.
    validator_cases: tuple[tuple[str, ValidationSeverity, str], ...] = (
        ("00003", "error", "workshop.vdf"),
        ("WARN 00001", "warning", "universal/manifest.sii"),
        ("WARN 00002", "warning", "universal/def/country/germany.sui"),
        ("ETS2R-INV-LICENSE-TAINT", "error", "universal/readme.txt"),
    )
    for code, severity, path in validator_cases:
        issue = ValidationIssue(
            code=code,
            severity=severity,
            path=path,
            detail=f"Validator issue {code}",
        )
        val_report = ValidationReport(
            target="dist/workshop/summer",
            mode="workshop",
            ok=False,
            error_count=1 if severity == "error" else 0,
            warning_count=1 if severity == "warning" else 0,
            issues=[issue],
        )
        gate_report = evaluate_publish_anomaly_gate(
            _sample_fetch_summary_payload(),
            [val_report],
        )
        assert gate_report.allow is False
        assert gate_report.exit_code == 2
        assert any(f.code == code for f in gate_report.blocking_reasons)

    # Inconsistent synthetic reports (ok=False with empty issues; ok=True with non-zero counts).
    inconsistent_reports = [
        ValidationReport(
            target="dist/workshop/summer",
            mode="workshop",
            ok=False,
            error_count=0,
            warning_count=0,
            issues=[],
        ),
        ValidationReport(
            target="dist/workshop/summer",
            mode="workshop",
            ok=True,
            error_count=0,
            warning_count=1,
            issues=[],
        ),
        ValidationReport(
            target="dist/workshop/winter",
            mode="workshop",
            ok=True,
            error_count=1,
            warning_count=0,
            issues=[],
        ),
    ]
    for synthetic in inconsistent_reports:
        gate_report = evaluate_publish_anomaly_gate(
            _sample_fetch_summary_payload(),
            [synthetic],
        )
        assert gate_report.allow is False
        assert gate_report.exit_code == 2
        assert any(f.code == "validator_failed" for f in gate_report.blocking_reasons)

    # Synthetic ok=True with non-empty issues still blocks.
    sneaky_issue_report = ValidationReport(
        target="dist/workshop/summer",
        mode="workshop",
        ok=True,
        error_count=0,
        warning_count=0,
        issues=[
            ValidationIssue(
                code="00005",
                severity="error",
                path="universal/def/country/poland.sui",
                detail="Syntax error in country unit",
            )
        ],
    )
    gate_sneaky = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(),
        [sneaky_issue_report],
    )
    assert gate_sneaky.allow is False
    assert gate_sneaky.exit_code == 2
    assert any(f.code == "00005" for f in gate_sneaky.blocking_reasons)


def test_gate_blocks_when_optional_release_summary_has_validation_ok_false(
    tmp_path: Path,
) -> None:
    from ets2_realism.publish.gate import evaluate_publish_anomaly_gate_from_paths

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

    clean_release_path = tmp_path / "release_clean.json"
    clean_release_path.write_text(
        json.dumps(_sample_release_summary_payload(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    clean_gate = evaluate_publish_anomaly_gate_from_paths(
        fetch_summary_path=fetch_path,
        validation_report_paths=[validation_path],
        release_summary_path=clean_release_path,
    )
    assert clean_gate.allow is True
    assert clean_gate.exit_code == 0

    bad_release_path = tmp_path / "release_bad.json"
    bad_release_path.write_text(
        json.dumps(
            _sample_release_summary_payload(winter_validation_ok=False),
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    bad_gate = evaluate_publish_anomaly_gate_from_paths(
        fetch_summary_path=fetch_path,
        validation_report_paths=[validation_path],
        release_summary_path=bad_release_path,
    )
    assert bad_gate.allow is False
    assert bad_gate.exit_code == 2
    assert any(
        f.code == "release_validation_failed" and f.scope == "winter"
        for f in bad_gate.blocking_reasons
    )


def test_gate_fails_closed_on_missing_corrupt_bom_and_bool_for_int_inputs(
    tmp_path: Path,
) -> None:
    from ets2_realism.publish.gate import (
        evaluate_publish_anomaly_gate,
        evaluate_publish_anomaly_gate_from_paths,
        load_release_summary_json,
        load_validation_report_json,
    )

    valid_fetch = tmp_path / "fetch_valid.json"
    valid_fetch.write_text(
        json.dumps(_sample_fetch_summary_payload()) + "\n",
        encoding="utf-8",
    )
    valid_val = tmp_path / "val_valid.json"
    valid_val.write_text(
        json.dumps(_sample_validation_report_payload()) + "\n",
        encoding="utf-8",
    )

    # Missing files raise FileNotFoundError.
    with pytest.raises(FileNotFoundError):
        evaluate_publish_anomaly_gate_from_paths(
            fetch_summary_path=tmp_path / "missing_fetch.json",
            validation_report_paths=[valid_val],
        )
    with pytest.raises(FileNotFoundError):
        load_validation_report_json(tmp_path / "missing_val.json")
    with pytest.raises(FileNotFoundError):
        load_release_summary_json(tmp_path / "missing_release.json")
    with pytest.raises(FileNotFoundError):
        evaluate_publish_anomaly_gate_from_paths(
            fetch_summary_path=valid_fetch,
            validation_report_paths=[valid_val],
            prices_lock_path=tmp_path / "missing_lock.json",
        )

    # UTF-8 BOM rejected across all 4 JSON input files.
    bom_fetch = tmp_path / "fetch_bom.json"
    bom_fetch.write_bytes(b"\xef\xbb\xbf" + valid_fetch.read_bytes())
    with pytest.raises(ValueError, match="BOM"):
        evaluate_publish_anomaly_gate_from_paths(
            fetch_summary_path=bom_fetch,
            validation_report_paths=[valid_val],
        )

    bom_val = tmp_path / "val_bom.json"
    bom_val.write_bytes(b"\xef\xbb\xbf" + valid_val.read_bytes())
    with pytest.raises(ValueError, match="BOM"):
        load_validation_report_json(bom_val)

    bom_release = tmp_path / "release_bom.json"
    bom_release.write_bytes(
        b"\xef\xbb\xbf" + (json.dumps(_sample_release_summary_payload()) + "\n").encode("utf-8")
    )
    with pytest.raises(ValueError, match="BOM"):
        load_release_summary_json(bom_release)

    bom_lock = tmp_path / "lock_bom.json"
    bom_lock.write_bytes(b"\xef\xbb\xbf" + (REPO_ROOT / "state" / "prices.lock.json").read_bytes())
    with pytest.raises(ValueError, match="BOM"):
        evaluate_publish_anomaly_gate_from_paths(
            fetch_summary_path=valid_fetch,
            validation_report_paths=[valid_val],
            prices_lock_path=bom_lock,
        )

    # Corrupt JSON rejected across all inputs.
    corrupt = tmp_path / "corrupt.json"
    corrupt.write_text("{corrupt", encoding="utf-8")
    with pytest.raises(ValueError):
        evaluate_publish_anomaly_gate_from_paths(
            fetch_summary_path=corrupt,
            validation_report_paths=[valid_val],
        )
    with pytest.raises((ValueError, ValidationError)):
        load_validation_report_json(corrupt)
    with pytest.raises((ValueError, ValidationError)):
        load_release_summary_json(corrupt)

    # Missing or non-bool fetch_summary["ok"] rejected.
    missing_ok = _sample_fetch_summary_payload()
    del missing_ok["ok"]
    with pytest.raises(ValueError, match="ok"):
        evaluate_publish_anomaly_gate(missing_ok, [_clean_validation_report()])

    bad_ok = _sample_fetch_summary_payload()
    bad_ok["ok"] = "true"
    with pytest.raises(ValueError, match="ok"):
        evaluate_publish_anomaly_gate(bad_ok, [_clean_validation_report()])

    # bool-for-int, float, str, None, and negative int on eu_tier1_feeds_succeeded rejected.
    for bad_int in (True, False, 1.5, "8", -1, None):
        bad_payload = _sample_fetch_summary_payload()
        bad_payload["eu_tier1_feeds_succeeded"] = bad_int
        with pytest.raises(ValueError):
            evaluate_publish_anomaly_gate(bad_payload, [_clean_validation_report()])

    # max_core_fallbacks rejects bool, negative int, and float.
    with pytest.raises(ValueError, match="max_core_fallbacks"):
        evaluate_publish_anomaly_gate(
            _sample_fetch_summary_payload(),
            [_clean_validation_report()],
            max_core_fallbacks=True,
        )
    with pytest.raises(ValueError, match="max_core_fallbacks"):
        evaluate_publish_anomaly_gate(
            _sample_fetch_summary_payload(),
            [_clean_validation_report()],
            max_core_fallbacks=-1,
        )
    with pytest.raises(ValueError, match="max_core_fallbacks"):
        evaluate_publish_anomaly_gate(
            _sample_fetch_summary_payload(),
            [_clean_validation_report()],
            max_core_fallbacks=cast(int, 1.5),
        )

    # Malformed alerts and provider_statuses rejected.
    for bad_alerts in ("not-a-list", ["bad-entry"], 123):
        bad_payload = _sample_fetch_summary_payload()
        bad_payload["alerts"] = bad_alerts
        with pytest.raises(ValueError):
            evaluate_publish_anomaly_gate(bad_payload, [_clean_validation_report()])

    for bad_statuses in (
        "not-a-list",
        ["bad-entry"],
        [{"provider": "", "ok": True}],
        [{"provider": "ec_weekly_oil_bulletin", "ok": "yes"}],
    ):
        bad_payload = _sample_fetch_summary_payload()
        bad_payload["provider_statuses"] = bad_statuses
        with pytest.raises(ValueError):
            evaluate_publish_anomaly_gate(bad_payload, [_clean_validation_report()])


def test_gate_render_text_and_serialize_json_are_deterministic() -> None:
    from ets2_realism.publish.gate import (
        evaluate_publish_anomaly_gate,
        render_gate_report_text,
        serialize_gate_report_bytes,
    )

    committed_lock = load_prices_lockfile(REPO_ROOT / "state" / "prices.lock.json")
    allow_report = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(
            alerts=[
                {
                    "severity": "warning",
                    "code": "stale_tier3_curated",
                    "scope": "AF",
                    "detail": "Tier 3 overdue",
                }
            ]
        ),
        [_clean_validation_report()],
        prices_lock=committed_lock,
    )
    allow_text = render_gate_report_text(allow_report)
    assert allow_text == render_gate_report_text(allow_report)
    assert "\r" not in allow_text
    assert allow_text.endswith("\n")
    assert "ALLOW" in allow_text
    assert "exit_code=0" in allow_text
    assert "0/6" in allow_text
    assert "stale_tier3_curated" in allow_text

    blocked_report = evaluate_publish_anomaly_gate(
        _sample_fetch_summary_payload(
            alerts=[
                {
                    "severity": "error",
                    "code": "price_jump_rejected",
                    "scope": "DE",
                    "detail": "Rejected >25% jump for DE",
                }
            ]
        ),
        [_clean_validation_report()],
    )
    blocked_text = render_gate_report_text(blocked_report)
    assert blocked_text == render_gate_report_text(blocked_report)
    assert "\r" not in blocked_text
    assert blocked_text.endswith("\n")
    assert "BLOCKED" in blocked_text
    assert "exit_code=2" in blocked_text
    assert "1/6" in blocked_text
    assert "price_jump_rejected" in blocked_text

    json_a = serialize_gate_report_bytes(blocked_report)
    json_b = serialize_gate_report_bytes(blocked_report)
    assert json_a == json_b
    assert not json_a.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in json_a
    assert json_a.endswith(b"\n")


def test_publish_gate_has_no_print_logging_or_fetch_imports_and_sorted_all() -> None:
    import ets2_realism.publish.gate as gate_mod

    gate_path = REPO_ROOT / "src" / "ets2_realism" / "publish" / "gate.py"
    source = gate_path.read_text("utf-8")
    tree = ast.parse(source, filename=str(gate_path))

    forbidden_roots = {"logging", "httpx", "openpyxl"}
    forbidden_ets2r = {"fetch", "merge", "audit", "cli"}

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "print":
                pytest.fail("publish/gate.py must not call print()")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                assert root not in forbidden_roots, f"Forbidden import: {alias.name}"
                if alias.name.startswith("ets2_realism."):
                    parts = alias.name.split(".")
                    if len(parts) >= 2:
                        assert parts[1] not in forbidden_ets2r, (
                            f"Forbidden internal import: {alias.name}"
                        )
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            root = node.module.split(".")[0]
            assert root not in forbidden_roots, f"Forbidden import: {node.module}"
            if node.module.startswith("ets2_realism."):
                parts = node.module.split(".")
                if len(parts) >= 2:
                    assert parts[1] not in forbidden_ets2r, (
                        f"Forbidden internal import: {node.module}"
                    )

    exported = gate_mod.__all__
    assert len(exported) == len(set(exported)), "Duplicate entries in publish/gate.py __all__"
    expected_sorted = sorted(
        exported,
        key=lambda name: (0 if name.isupper() else (1 if name[:1].isupper() else 2), name),
    )
    assert exported == expected_sorted


def test_tracer_release_candidate_state_flows_into_selective_summer_only_ledger_finalization(
    tmp_path: Path,
) -> None:
    from datetime import date

    from ets2_realism.publish.ledger import (
        PublishedEditionState,
        PublishedLedger,
        finalize_published_ledger,
        load_published_ledger,
        write_published_ledger,
    )
    from ets2_realism.publish.release import PhaseAReleaseSummary, run_phase_a_release
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt
    from ets2_realism.registry.models import Season
    from tests._fixtures import BASELINE_DIR, ICONS_DIR, LAWS_DIR, MAPPINGS_PATH

    state_path = tmp_path / "state" / "published.json"
    out_dir = tmp_path / "dist"
    changelogs_dir = tmp_path / "changelogs"
    initial_bytes = write_published_ledger(PublishedLedger(), state_path)

    summary = run_phase_a_release(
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
    assert state_path.read_bytes() == initial_bytes
    assert load_published_ledger(state_path) == PublishedLedger()

    roundtripped = PhaseAReleaseSummary.model_validate_json(
        (out_dir / "release_summary.json").read_text("utf-8")
    )
    assert roundtripped == summary
    summer_candidate = roundtripped.editions["summer"].candidate_state
    winter_candidate = roundtripped.editions["winter"].candidate_state
    assert summer_candidate is not None
    assert winter_candidate is not None
    assert summer_candidate.country_count == 36
    assert summer_candidate.file_count > 0
    assert summer_candidate.package_version == roundtripped.editions["summer"].package_version
    assert summer_candidate.payload_sha256 == roundtripped.editions["summer"].payload_sha256
    assert summer_candidate.snapshot_sha256 == roundtripped.editions["summer"].snapshot_sha256
    assert winter_candidate.country_count == 36
    assert winter_candidate.file_count > 0
    assert winter_candidate.package_version == roundtripped.editions["winter"].package_version
    assert winter_candidate.payload_sha256 == roundtripped.editions["winter"].payload_sha256
    assert winter_candidate.snapshot_sha256 == roundtripped.editions["winter"].snapshot_sha256

    summer_receipt = SteamCmdPublishReceipt(
        edition="summer",
        auth_mode="totp",
        layout="dir",
        publishedfileid=3123456789,
        ok=True,
        exit_code=0,
        bootstrap_exit_code=0,
        success_confirmed=True,
        publishedfileid_confirmed=True,
        vdf_publishedfileid_matched=True,
        payload_sha256=summer_candidate.payload_sha256,
        package_version=summer_candidate.package_version,
    )

    existing_ledger = load_published_ledger(state_path)
    candidate_states: dict[Season, PublishedEditionState | None] = {
        edition: result.candidate_state for edition, result in roundtripped.editions.items()
    }
    snapshot_changed: list[Season] = [
        edition for edition, result in roundtripped.editions.items() if result.snapshot_changed
    ]
    finalized = finalize_published_ledger(
        existing_ledger,
        candidate_states,
        [summer_receipt],
        changed_editions=roundtripped.changed_editions,
        snapshot_changed_editions=snapshot_changed,
        state_path=state_path,
        write_state=True,
    )

    assert finalized.ledger_changed is True
    assert finalized.wrote_ledger is True
    assert finalized.advanced_editions == ["summer"]
    assert finalized.failed_editions == []
    assert finalized.retained_editions == ["winter"]

    loaded = load_published_ledger(state_path)
    assert loaded.schema_version == 1
    assert set(loaded.editions.keys()) == {"summer"}
    assert loaded.editions["summer"] == summer_candidate
    assert "winter" not in loaded.editions

    raw_state = state_path.read_bytes()
    assert not raw_state.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw_state
    assert raw_state.endswith(b"\n")
    parsed_state: object = json.loads(raw_state.decode("utf-8"))
    expected_state_bytes = (
        json.dumps(parsed_state, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    assert raw_state == expected_state_bytes
