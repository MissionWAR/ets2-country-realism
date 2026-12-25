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
    assert "Overridden Core anomaly reasons" not in allow_text
    assert "Overridden Core anomaly reasons" not in blocked_text


def test_tracer_gate_allow_core_anomalies_overrides_core_fetch_and_price_anomalies(
    tmp_path: Path,
) -> None:
    from ets2_realism.publish.gate import (
        AnomalyGateReport,
        evaluate_publish_anomaly_gate_from_paths,
        render_gate_report_text,
        serialize_gate_report_bytes,
    )

    seven_core_fallbacks: list[dict[str, object]] = [
        {
            "severity": "warning",
            "code": "price_lockfile_retained",
            "scope": iso2,
            "detail": f"Retained lockfile price for {iso2}",
        }
        for iso2 in ("DE", "FR", "IT", "ES", "PL", "NL", "BE")
    ]
    core_anomalies_fetch = _sample_fetch_summary_payload(
        ok=False,
        eu_tier1_feeds_succeeded=0,
        eu_tier1_feeds_failed=8,
        alerts=[
            *seven_core_fallbacks,
            {
                "severity": "warning",
                "code": "price_jump_rejected",
                "scope": "DE",
                "detail": "Rejected >25% WoW jump for DE",
            },
            {
                "severity": "error",
                "code": "fx_missing_rate",
                "scope": "PLN",
                "detail": "Core FX rate missing for PLN",
            },
        ],
        provider_statuses=[
            {"provider": "ec_weekly_oil_bulletin", "ok": False, "detail": "HTTP 503"},
            {"provider": "fionnhughes_ec_wob", "ok": False, "detail": "HTTP 502"},
        ],
    )
    fetch_path = tmp_path / "fetch_summary.json"
    fetch_path.write_text(
        json.dumps(core_anomalies_fetch, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    validation_path = tmp_path / "validation_summer.json"
    validation_path.write_text(
        json.dumps(_sample_validation_report_payload(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    release_path = tmp_path / "release_summary.json"
    release_path.write_text(
        json.dumps(_sample_release_summary_payload(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    default_report = evaluate_publish_anomaly_gate_from_paths(
        fetch_summary_path=fetch_path,
        validation_report_paths=[validation_path],
        release_summary_path=release_path,
    )
    assert default_report.allow is False
    assert default_report.exit_code == 2
    assert default_report.allow_core_anomalies is False
    assert default_report.overridden_anomaly_reasons == []
    default_codes = {finding.code for finding in default_report.blocking_reasons}
    assert {
        "fetch_run_failed",
        "eu_core_tier1_total_outage",
        "ec_wob_unrecovered_outage",
        "price_jump_rejected",
        "fx_missing_rate",
        "core_fallback_threshold_exceeded",
    } <= default_codes

    overridden_report = evaluate_publish_anomaly_gate_from_paths(
        fetch_summary_path=fetch_path,
        validation_report_paths=[validation_path],
        release_summary_path=release_path,
        allow_core_anomalies=True,
    )
    assert overridden_report.allow is True
    assert overridden_report.exit_code == 0
    assert overridden_report.allow_core_anomalies is True
    assert overridden_report.blocking_reasons == []
    assert overridden_report.overridden_anomaly_reasons == default_report.blocking_reasons

    rendered = render_gate_report_text(overridden_report)
    assert "ALLOW" in rendered
    assert "exit_code=0" in rendered
    assert (
        f"Overridden Core anomaly reasons ({len(overridden_report.overridden_anomaly_reasons)}):"
        in rendered
    )
    assert "[OVERRIDDEN] price_jump_rejected (DE):" in rendered
    assert "[OVERRIDDEN] core_fallback_threshold_exceeded (core_36):" in rendered

    roundtripped = AnomalyGateReport.model_validate_json(
        serialize_gate_report_bytes(overridden_report).decode("utf-8")
    )
    assert roundtripped == overridden_report


@pytest.mark.parametrize(
    ("case_name", "validation_reports", "release_validation_ok", "expected_code"),
    [
        (
            "scs_error_00001",
            [
                ValidationReport(
                    target="dist/workshop/summer",
                    mode="workshop",
                    ok=False,
                    error_count=1,
                    warning_count=0,
                    issues=[
                        ValidationIssue(
                            code="00001",
                            severity="error",
                            path="universal/manifest.sii",
                            detail="Missing or invalid manifest.sii",
                        )
                    ],
                )
            ],
            True,
            "00001",
        ),
        (
            "scs_error_00003",
            [
                ValidationReport(
                    target="dist/workshop/summer",
                    mode="workshop",
                    ok=False,
                    error_count=1,
                    warning_count=0,
                    issues=[
                        ValidationIssue(
                            code="00003",
                            severity="error",
                            path="workshop.vdf",
                            detail="Disallowed file inside workshop package",
                        )
                    ],
                )
            ],
            True,
            "00003",
        ),
        (
            "scs_error_00010",
            [
                ValidationReport(
                    target="dist/workshop/summer",
                    mode="workshop",
                    ok=False,
                    error_count=1,
                    warning_count=0,
                    issues=[
                        ValidationIssue(
                            code="00010",
                            severity="error",
                            path="universal/mod_icon.jpg",
                            detail="Invalid preview icon dimensions",
                        )
                    ],
                )
            ],
            True,
            "00010",
        ),
        (
            "scs_warn_00001",
            [
                ValidationReport(
                    target="dist/workshop/summer",
                    mode="workshop",
                    ok=False,
                    error_count=0,
                    warning_count=1,
                    issues=[
                        ValidationIssue(
                            code="WARN 00001",
                            severity="warning",
                            path="universal/manifest.sii",
                            detail="Workshop warning 00001",
                        )
                    ],
                )
            ],
            True,
            "WARN 00001",
        ),
        (
            "scs_warn_00002",
            [
                ValidationReport(
                    target="dist/workshop/summer",
                    mode="workshop",
                    ok=False,
                    error_count=0,
                    warning_count=1,
                    issues=[
                        ValidationIssue(
                            code="WARN 00002",
                            severity="warning",
                            path="universal/def/country/germany.sui",
                            detail="Workshop warning 00002",
                        )
                    ],
                )
            ],
            True,
            "WARN 00002",
        ),
        (
            "license_taint",
            [
                ValidationReport(
                    target="dist/workshop/summer",
                    mode="workshop",
                    ok=False,
                    error_count=1,
                    warning_count=0,
                    issues=[
                        ValidationIssue(
                            code="ETS2R-INV-LICENSE-TAINT",
                            severity="error",
                            path="universal/readme.txt",
                            detail="Forbidden license taint marker detected",
                        )
                    ],
                )
            ],
            True,
            "ETS2R-INV-LICENSE-TAINT",
        ),
        ("missing_validation_reports", [], True, "missing_validation_reports"),
        (
            "validator_failed_empty_issues",
            [
                ValidationReport(
                    target="dist/workshop/summer",
                    mode="workshop",
                    ok=False,
                    error_count=0,
                    warning_count=0,
                    issues=[],
                )
            ],
            True,
            "validator_failed",
        ),
        (
            "release_summary_validation_failed",
            [_clean_validation_report()],
            False,
            "release_validation_failed",
        ),
    ],
)
def test_gate_allow_core_anomalies_never_bypasses_validator_or_taint_blockers(
    case_name: str,
    validation_reports: list[ValidationReport],
    release_validation_ok: bool,
    expected_code: str,
) -> None:
    from ets2_realism.publish.gate import evaluate_publish_anomaly_gate
    from ets2_realism.publish.release import PhaseAReleaseSummary

    release_summary = PhaseAReleaseSummary.model_validate_json(
        json.dumps(_sample_release_summary_payload(summer_validation_ok=release_validation_ok))
    )
    fetch_with_core_anomalies = _sample_fetch_summary_payload(
        ok=False,
        alerts=[
            {
                "severity": "warning",
                "code": "price_jump_rejected",
                "scope": "DE",
                "detail": "Rejected >25% WoW jump for DE",
            }
        ],
    )

    report = evaluate_publish_anomaly_gate(
        fetch_with_core_anomalies,
        validation_reports,
        release_summary=release_summary,
        allow_core_anomalies=True,
    )

    assert report.allow is False, f"{case_name} must remain blocked under allow_core_anomalies=True"
    assert report.exit_code == 2
    assert report.allow_core_anomalies is True
    blocking_codes = [finding.code for finding in report.blocking_reasons]
    overridden_codes = [finding.code for finding in report.overridden_anomaly_reasons]
    assert expected_code in blocking_codes
    assert expected_code not in overridden_codes
    assert "fetch_run_failed" in overridden_codes
    assert "price_jump_rejected" in overridden_codes
    assert "fetch_run_failed" not in blocking_codes
    assert "price_jump_rejected" not in blocking_codes


def test_gate_allow_core_anomalies_rejects_non_bool_and_preserves_default_ordering() -> None:
    from ets2_realism.publish.gate import evaluate_publish_anomaly_gate

    for bad_flag in (1, 0, "true", None):
        with pytest.raises(ValueError, match="allow_core_anomalies"):
            evaluate_publish_anomaly_gate(
                _sample_fetch_summary_payload(),
                [_clean_validation_report()],
                allow_core_anomalies=cast(bool, bad_flag),
            )

    val_issue = ValidationReport(
        target="dist/workshop/summer",
        mode="workshop",
        ok=False,
        error_count=1,
        warning_count=0,
        issues=[
            ValidationIssue(
                code="00001",
                severity="error",
                path="universal/manifest.sii",
                detail="Invalid manifest",
            )
        ],
    )
    combined_default = evaluate_publish_anomaly_gate(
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
        [val_issue],
    )
    assert combined_default.allow is False
    assert combined_default.exit_code == 2
    assert combined_default.allow_core_anomalies is False
    assert combined_default.overridden_anomaly_reasons == []
    assert [f.code for f in combined_default.blocking_reasons] == ["price_jump_rejected", "00001"]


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


def _sample_published_state(
    *,
    package_version: str = "1.62-2026.47",
    payload_sha256: str = "1" * 64,
    snapshot_sha256: str = "2" * 64,
    anchor_date: str = "2026-07-15",
    file_count: int = 579,
) -> object:
    from ets2_realism.publish.ledger import PublishedEditionState

    return PublishedEditionState(
        anchor_date=anchor_date,
        baseline_game_version="1.62.3.3",
        country_count=36,
        file_count=file_count,
        package_version=package_version,
        payload_sha256=payload_sha256,
        snapshot_sha256=snapshot_sha256,
    )


def _sample_receipt(
    *,
    edition: str = "summer",
    ok: bool = True,
    publishedfileid: int = 3123456789,
    payload_sha256: str | None = "a" * 64,
    package_version: str | None = "1.62-2026.48",
) -> object:
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt
    from ets2_realism.registry.models import Season

    season = cast(Season, edition)
    return SteamCmdPublishReceipt(
        edition=season,
        auth_mode="totp",
        layout="dir",
        publishedfileid=publishedfileid,
        ok=ok,
        exit_code=0 if ok else 5,
        bootstrap_exit_code=0,
        success_confirmed=ok,
        publishedfileid_confirmed=ok,
        vdf_publishedfileid_matched=ok,
        auth_failure_reason=None if ok else "invalid_auth_code",
        error_summary=None if ok else "SteamCMD authentication failed (invalid_auth_code)",
        payload_sha256=payload_sha256,
        package_version=package_version,
    )


def test_finalize_ledger_partial_publish_recovery_and_idempotent_repeat(
    tmp_path: Path,
) -> None:
    from ets2_realism.publish.ledger import (
        PublishedEditionState,
        PublishedLedger,
        finalize_published_ledger,
        load_published_ledger,
        write_published_ledger,
    )
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt
    from ets2_realism.registry.models import Season

    summer_v47 = cast(
        PublishedEditionState,
        _sample_published_state(
            package_version="1.62-2026.47",
            payload_sha256="1" * 64,
            snapshot_sha256="2" * 64,
            anchor_date="2026-07-15",
        ),
    )
    winter_v47 = cast(
        PublishedEditionState,
        _sample_published_state(
            package_version="1.62-2026.47",
            payload_sha256="3" * 64,
            snapshot_sha256="4" * 64,
            anchor_date="2026-01-15",
        ),
    )
    summer_v48 = cast(
        PublishedEditionState,
        _sample_published_state(
            package_version="1.62-2026.48",
            payload_sha256="a" * 64,
            snapshot_sha256="b" * 64,
            anchor_date="2026-07-15",
        ),
    )
    winter_v48 = cast(
        PublishedEditionState,
        _sample_published_state(
            package_version="1.62-2026.48",
            payload_sha256="c" * 64,
            snapshot_sha256="d" * 64,
            anchor_date="2026-01-15",
        ),
    )

    state_path = tmp_path / "state" / "published.json"
    initial_ledger = PublishedLedger(editions={"summer": summer_v47, "winter": winter_v47})
    write_published_ledger(initial_ledger, state_path)

    candidates: dict[Season, PublishedEditionState | None] = {
        "summer": summer_v48,
        "winter": winter_v48,
    }
    summer_ok = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="summer",
            ok=True,
            publishedfileid=3111111111,
            payload_sha256=summer_v48.payload_sha256,
            package_version=summer_v48.package_version,
        ),
    )
    winter_fail = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="winter",
            ok=False,
            publishedfileid=3222222222,
            payload_sha256=winter_v48.payload_sha256,
            package_version=winter_v48.package_version,
        ),
    )

    # Run 1: Summer succeeds, Winter fails -> advance ONLY Summer.
    run1 = finalize_published_ledger(
        initial_ledger,
        candidates,
        [summer_ok, winter_fail],
        changed_editions=["summer", "winter"],
        state_path=state_path,
        write_state=True,
    )
    assert run1.ledger_changed is True
    assert run1.wrote_ledger is True
    assert run1.advanced_editions == ["summer"]
    assert run1.failed_editions == ["winter"]
    assert run1.retained_editions == ["winter"]
    loaded_run1 = load_published_ledger(state_path)
    assert loaded_run1.editions["summer"] == summer_v48
    assert loaded_run1.editions["winter"] == winter_v47

    # Run 2: Retry ONLY Winter with ok=True -> advances Winter, keeps Summer untouched.
    winter_ok = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="winter",
            ok=True,
            publishedfileid=3222222222,
            payload_sha256=winter_v48.payload_sha256,
            package_version=winter_v48.package_version,
        ),
    )
    run2 = finalize_published_ledger(
        loaded_run1,
        candidates,
        [winter_ok],
        changed_editions=["winter"],
        state_path=state_path,
        write_state=True,
    )
    assert run2.ledger_changed is True
    assert run2.wrote_ledger is True
    assert run2.advanced_editions == ["winter"]
    assert run2.failed_editions == []
    assert run2.retained_editions == ["summer"]
    loaded_run2 = load_published_ledger(state_path)
    assert loaded_run2.editions["summer"] == summer_v48
    assert loaded_run2.editions["winter"] == winter_v48
    bytes_after_run2 = state_path.read_bytes()

    # Run 3: Re-submitting already-applied ok=True receipts is a pure idempotent no-op.
    run3 = finalize_published_ledger(
        loaded_run2,
        candidates,
        [summer_ok, winter_ok],
        changed_editions=[],
        state_path=state_path,
        write_state=True,
    )
    assert run3.ledger_changed is False
    assert run3.wrote_ledger is False
    assert run3.advanced_editions == []
    assert run3.failed_editions == []
    assert run3.retained_editions == ["summer", "winter"]
    assert state_path.read_bytes() == bytes_after_run2


def test_finalize_ledger_snapshot_only_advances_snapshot_sha_preserving_core_version(
    tmp_path: Path,
) -> None:
    from ets2_realism.publish.ledger import (
        PublishedEditionState,
        PublishedLedger,
        finalize_published_ledger,
        load_published_ledger,
        write_published_ledger,
    )
    from ets2_realism.registry.models import Season

    summer_prev = cast(
        PublishedEditionState,
        _sample_published_state(
            package_version="1.62-2026.47",
            payload_sha256="1" * 64,
            snapshot_sha256="2" * 64,
            anchor_date="2026-07-15",
            file_count=579,
        ),
    )
    winter_prev = cast(
        PublishedEditionState,
        _sample_published_state(
            package_version="1.62-2026.47",
            payload_sha256="3" * 64,
            snapshot_sha256="4" * 64,
            anchor_date="2026-01-15",
            file_count=579,
        ),
    )
    summer_candidate_snap_only = summer_prev.model_copy(
        update={
            "snapshot_sha256": "9" * 64,
            "package_version": "1.62-2026.99",
            "payload_sha256": "f" * 64,
        }
    )

    state_path = tmp_path / "state" / "published.json"
    existing = PublishedLedger(editions={"summer": summer_prev, "winter": winter_prev})
    write_published_ledger(existing, state_path)

    candidates: dict[Season, PublishedEditionState | None] = {
        "summer": summer_candidate_snap_only,
        "winter": winter_prev,
    }
    res = finalize_published_ledger(
        existing,
        candidates,
        [],
        changed_editions=[],
        snapshot_changed_editions=["summer"],
        state_path=state_path,
        write_state=True,
    )

    assert res.ledger_changed is True
    assert res.wrote_ledger is True
    assert res.advanced_editions == []
    assert res.snapshot_only_advanced_editions == ["summer"]
    assert res.retained_editions == ["winter"]
    assert res.failed_editions == []

    loaded = load_published_ledger(state_path)
    assert loaded.editions["summer"].snapshot_sha256 == "9" * 64
    assert loaded.editions["summer"].package_version == summer_prev.package_version
    assert loaded.editions["summer"].payload_sha256 == summer_prev.payload_sha256
    assert loaded.editions["summer"].anchor_date == summer_prev.anchor_date
    assert loaded.editions["summer"].baseline_game_version == summer_prev.baseline_game_version
    assert loaded.editions["summer"].country_count == summer_prev.country_count
    assert loaded.editions["summer"].file_count == summer_prev.file_count
    assert loaded.editions["winter"] == winter_prev

    # Re-running snapshot-only finalization when snapshot_sha256 already matches is a no-op.
    repeat = finalize_published_ledger(
        loaded,
        candidates,
        [],
        changed_editions=[],
        snapshot_changed_editions=["summer"],
        state_path=state_path,
        write_state=True,
    )
    assert repeat.ledger_changed is False
    assert repeat.wrote_ledger is False
    assert repeat.snapshot_only_advanced_editions == []
    assert repeat.retained_editions == ["summer", "winter"]


def test_finalize_ledger_empty_receipts_and_missing_candidate_or_arg_errors(
    tmp_path: Path,
) -> None:
    from ets2_realism.publish.ledger import (
        PublishedEditionState,
        PublishedLedger,
        finalize_published_ledger,
        write_published_ledger,
    )
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt
    from ets2_realism.registry.models import Season

    summer_state = cast(PublishedEditionState, _sample_published_state(payload_sha256="a" * 64))
    winter_state = cast(PublishedEditionState, _sample_published_state(payload_sha256="b" * 64))

    # 1. Zero receipts on non-empty ledger preserves bytes untouched even with changed_editions.
    state_path = tmp_path / "state" / "published.json"
    non_empty = PublishedLedger(editions={"summer": summer_state, "winter": winter_state})
    original_bytes = write_published_ledger(non_empty, state_path)

    noop_non_empty = finalize_published_ledger(
        non_empty,
        {"summer": summer_state, "winter": winter_state},
        [],
        changed_editions=["summer", "winter"],
        state_path=state_path,
        write_state=True,
    )
    assert noop_non_empty.ledger_changed is False
    assert noop_non_empty.wrote_ledger is False
    assert noop_non_empty.ledger == non_empty
    assert noop_non_empty.advanced_editions == []
    assert noop_non_empty.retained_editions == ["summer", "winter"]
    assert state_path.read_bytes() == original_bytes

    # 2. Zero receipts on empty ledger preserves empty ledger byte-for-byte.
    empty_path = tmp_path / "state" / "empty.json"
    empty_ledger = PublishedLedger()
    empty_bytes = write_published_ledger(empty_ledger, empty_path)
    noop_empty = finalize_published_ledger(
        empty_ledger,
        {"summer": summer_state, "winter": winter_state},
        [],
        changed_editions=["summer", "winter"],
        state_path=empty_path,
        write_state=True,
    )
    assert noop_empty.ledger_changed is False
    assert noop_empty.wrote_ledger is False
    assert noop_empty.ledger == empty_ledger
    assert noop_empty.retained_editions == ["summer", "winter"]
    assert empty_path.read_bytes() == empty_bytes

    # 3. Missing/None candidate_state for confirmed receipt, changed, or snapshot_changed raises.
    summer_ok = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="summer",
            ok=True,
            payload_sha256=summer_state.payload_sha256,
            package_version=summer_state.package_version,
        ),
    )
    missing_candidates: dict[Season, PublishedEditionState | None] = {
        "summer": None,
        "winter": winter_state,
    }
    with pytest.raises(ValueError, match="candidate_state"):
        finalize_published_ledger(
            non_empty,
            missing_candidates,
            [summer_ok],
            state_path=state_path,
            write_state=True,
        )
    with pytest.raises(ValueError, match="candidate_state"):
        finalize_published_ledger(
            non_empty,
            missing_candidates,
            [],
            changed_editions=["summer"],
            state_path=state_path,
            write_state=True,
        )
    with pytest.raises(ValueError, match="candidate_state"):
        finalize_published_ledger(
            non_empty,
            missing_candidates,
            [],
            snapshot_changed_editions=["summer"],
            state_path=state_path,
            write_state=True,
        )
    assert state_path.read_bytes() == original_bytes

    # 4. write_state=True without state_path raises ValueError.
    with pytest.raises(ValueError, match="state_path"):
        finalize_published_ledger(
            non_empty,
            {"summer": summer_state, "winter": winter_state},
            [],
            write_state=True,
        )

    # 5. Half-specified changelogs_in_dir / changelogs_out_dir raises ValueError.
    with pytest.raises(ValueError, match="changelogs"):
        finalize_published_ledger(
            non_empty,
            {"summer": summer_state, "winter": winter_state},
            [],
            changelogs_in_dir=tmp_path / "in",
        )
    with pytest.raises(ValueError, match="changelogs"):
        finalize_published_ledger(
            non_empty,
            {"summer": summer_state, "winter": winter_state},
            [],
            changelogs_out_dir=tmp_path / "out",
        )


def test_finalize_ledger_receipt_order_invariance_produces_byte_identical_json(
    tmp_path: Path,
) -> None:
    from ets2_realism.publish.ledger import (
        PublishedEditionState,
        PublishedLedger,
        finalize_published_ledger,
        serialize_finalization_result_bytes,
    )
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt
    from ets2_realism.registry.models import Season

    summer_cand = cast(
        PublishedEditionState,
        _sample_published_state(
            package_version="1.62-2026.48",
            payload_sha256="a" * 64,
            snapshot_sha256="b" * 64,
            anchor_date="2026-07-15",
        ),
    )
    winter_cand = cast(
        PublishedEditionState,
        _sample_published_state(
            package_version="1.62-2026.48",
            payload_sha256="c" * 64,
            snapshot_sha256="d" * 64,
            anchor_date="2026-01-15",
        ),
    )
    summer_ok = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="summer",
            ok=True,
            payload_sha256=summer_cand.payload_sha256,
            package_version=summer_cand.package_version,
        ),
    )
    winter_ok = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="winter",
            ok=True,
            publishedfileid=3222222222,
            payload_sha256=winter_cand.payload_sha256,
            package_version=winter_cand.package_version,
        ),
    )

    candidates: dict[Season, PublishedEditionState | None] = {
        "winter": winter_cand,
        "summer": summer_cand,
    }
    path_ab = tmp_path / "ab" / "published.json"
    path_ba = tmp_path / "ba" / "published.json"

    res_ab = finalize_published_ledger(
        PublishedLedger(),
        candidates,
        [summer_ok, winter_ok],
        changed_editions=["winter", "summer"],
        state_path=path_ab,
        write_state=True,
    )
    res_ba = finalize_published_ledger(
        PublishedLedger(),
        candidates,
        [winter_ok, summer_ok],
        changed_editions=["summer", "winter"],
        state_path=path_ba,
        write_state=True,
    )

    assert res_ab.advanced_editions == ["summer", "winter"]
    assert res_ba.advanced_editions == ["summer", "winter"]
    assert path_ab.read_bytes() == path_ba.read_bytes()
    assert serialize_finalization_result_bytes(res_ab) == serialize_finalization_result_bytes(
        res_ba
    )


def test_finalize_ledger_rejects_duplicate_and_stale_or_cross_edition_receipts(
    tmp_path: Path,
) -> None:
    from ets2_realism.publish.ledger import (
        PublishedEditionState,
        PublishedLedger,
        finalize_published_ledger,
        write_published_ledger,
    )
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt
    from ets2_realism.registry.models import Season

    summer_cand = cast(
        PublishedEditionState,
        _sample_published_state(
            package_version="1.62-2026.48",
            payload_sha256="a" * 64,
            snapshot_sha256="b" * 64,
        ),
    )
    winter_cand = cast(
        PublishedEditionState,
        _sample_published_state(
            package_version="1.62-2026.48",
            payload_sha256="c" * 64,
            snapshot_sha256="d" * 64,
        ),
    )
    candidates: dict[Season, PublishedEditionState | None] = {
        "summer": summer_cand,
        "winter": winter_cand,
    }
    state_path = tmp_path / "state" / "published.json"
    original_bytes = write_published_ledger(PublishedLedger(), state_path)

    # Duplicate receipts for the same edition (ok=True + ok=True, and ok=False + ok=True).
    summer_ok = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="summer",
            ok=True,
            payload_sha256=summer_cand.payload_sha256,
            package_version=summer_cand.package_version,
        ),
    )
    summer_fail = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="summer",
            ok=False,
            payload_sha256=summer_cand.payload_sha256,
            package_version=summer_cand.package_version,
        ),
    )
    with pytest.raises(ValueError, match="Duplicate publish receipt"):
        finalize_published_ledger(
            PublishedLedger(),
            candidates,
            [summer_ok, summer_ok],
            state_path=state_path,
            write_state=True,
        )
    with pytest.raises(ValueError, match="Duplicate publish receipt"):
        finalize_published_ledger(
            PublishedLedger(),
            candidates,
            [summer_fail, summer_ok],
            state_path=state_path,
            write_state=True,
        )

    # Cross-edition / stale payload_sha256 replay rejected.
    cross_edition_sha = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="summer",
            ok=True,
            payload_sha256=winter_cand.payload_sha256,
            package_version=summer_cand.package_version,
        ),
    )
    with pytest.raises(ValueError, match="payload_sha256"):
        finalize_published_ledger(
            PublishedLedger(),
            candidates,
            [cross_edition_sha],
            state_path=state_path,
            write_state=True,
        )

    # Stale package_version mismatch rejected.
    stale_version = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="summer",
            ok=True,
            payload_sha256=summer_cand.payload_sha256,
            package_version="1.62-2026.47",
        ),
    )
    with pytest.raises(ValueError, match="package_version"):
        finalize_published_ledger(
            PublishedLedger(),
            candidates,
            [stale_version],
            state_path=state_path,
            write_state=True,
        )
    assert state_path.read_bytes() == original_bytes

    # Optional payload_sha256=None and package_version=None on ok=True receipt accepted.
    minimal_ok = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="summer",
            ok=True,
            payload_sha256=None,
            package_version=None,
        ),
    )
    accepted = finalize_published_ledger(
        PublishedLedger(),
        candidates,
        [minimal_ok],
        changed_editions=["summer"],
        state_path=state_path,
        write_state=True,
    )
    assert accepted.ledger_changed is True
    assert accepted.advanced_editions == ["summer"]
    assert accepted.ledger.editions["summer"] == summer_cand


def test_finalize_ledger_promotes_changelogs_strictly_for_advanced_editions_and_rejects_missing_or_symlink(  # noqa: E501
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from ets2_realism.publish.ledger import (
        PublishedEditionState,
        PublishedLedger,
        finalize_published_ledger,
        load_published_ledger,
        write_published_ledger,
    )
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt
    from ets2_realism.registry.models import Season

    summer_v47 = cast(
        PublishedEditionState,
        _sample_published_state(package_version="1.62-2026.47", payload_sha256="1" * 64),
    )
    winter_v47 = cast(
        PublishedEditionState,
        _sample_published_state(package_version="1.62-2026.47", payload_sha256="2" * 64),
    )
    summer_v48 = cast(
        PublishedEditionState,
        _sample_published_state(package_version="1.62-2026.48", payload_sha256="a" * 64),
    )
    winter_v48 = cast(
        PublishedEditionState,
        _sample_published_state(package_version="1.62-2026.48", payload_sha256="b" * 64),
    )

    state_path = tmp_path / "state" / "published.json"
    existing = PublishedLedger(editions={"summer": summer_v47, "winter": winter_v47})
    initial_state_bytes = write_published_ledger(existing, state_path)

    candidates: dict[Season, PublishedEditionState | None] = {
        "summer": summer_v48,
        "winter": winter_v48,
    }
    summer_ok = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="summer",
            ok=True,
            payload_sha256=summer_v48.payload_sha256,
            package_version=summer_v48.package_version,
        ),
    )
    winter_fail = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="winter",
            ok=False,
            payload_sha256=winter_v48.payload_sha256,
            package_version=winter_v48.package_version,
        ),
    )

    # 1. Missing source changelog aborts BEFORE mutating state/published.json or output dir.
    missing_in = tmp_path / "missing_in"
    missing_in.mkdir()
    missing_out = tmp_path / "missing_out"
    missing_out.mkdir()
    with pytest.raises(FileNotFoundError, match=r"CHANGELOG_SUMMER\.md"):
        finalize_published_ledger(
            existing,
            candidates,
            [summer_ok, winter_fail],
            changed_editions=["summer", "winter"],
            state_path=state_path,
            write_state=True,
            changelogs_in_dir=missing_in,
            changelogs_out_dir=missing_out,
        )
    assert state_path.read_bytes() == initial_state_bytes
    assert not (missing_out / "CHANGELOG_SUMMER.md").exists()

    # 2. Symlinked source changelog aborts BEFORE mutating state/published.json or output dir.
    changelogs_in = tmp_path / "changelogs_in"
    changelogs_out = tmp_path / "changelogs_out"
    changelogs_in.mkdir()
    changelogs_out.mkdir()
    summer_md_bytes = b"# Summer 1.62-2026.48\n\n- Updated fuel prices.\n"
    winter_md_bytes = b"# Winter 1.62-2026.48\n\n- Updated winter rules.\n"
    (changelogs_in / "CHANGELOG_SUMMER.md").write_bytes(summer_md_bytes)
    (changelogs_in / "CHANGELOG_WINTER.md").write_bytes(winter_md_bytes)
    prior_winter_out = b"# Winter 1.62-2026.47\n\n- Previous release.\n"
    (changelogs_out / "CHANGELOG_WINTER.md").write_bytes(prior_winter_out)

    src_summer_resolved = (changelogs_in / "CHANGELOG_SUMMER.md").resolve()
    orig_is_symlink = Path.is_symlink

    def _fake_is_symlink(self: Path) -> bool:
        if self.resolve() == src_summer_resolved:
            return True
        return orig_is_symlink(self)

    with monkeypatch.context() as ctx:
        ctx.setattr(Path, "is_symlink", _fake_is_symlink)
        with pytest.raises(ValueError, match="Symlink"):
            finalize_published_ledger(
                existing,
                candidates,
                [summer_ok, winter_fail],
                changed_editions=["summer", "winter"],
                state_path=state_path,
                write_state=True,
                changelogs_in_dir=changelogs_in,
                changelogs_out_dir=changelogs_out,
            )
    assert state_path.read_bytes() == initial_state_bytes
    assert not (changelogs_out / "CHANGELOG_SUMMER.md").exists()
    assert (changelogs_out / "CHANGELOG_WINTER.md").read_bytes() == prior_winter_out

    # 3. Valid selective promotion writes ONLY CHANGELOG_SUMMER.md and preserves Winter untouched.
    result = finalize_published_ledger(
        existing,
        candidates,
        [summer_ok, winter_fail],
        changed_editions=["summer", "winter"],
        state_path=state_path,
        write_state=True,
        changelogs_in_dir=changelogs_in,
        changelogs_out_dir=changelogs_out,
    )
    expected_summer_dst = changelogs_out / "CHANGELOG_SUMMER.md"
    assert result.promoted_changelogs == [expected_summer_dst]
    assert expected_summer_dst.read_bytes() == summer_md_bytes
    assert not expected_summer_dst.read_bytes().startswith(b"\xef\xbb\xbf")
    assert b"\r" not in expected_summer_dst.read_bytes()
    assert (changelogs_out / "CHANGELOG_WINTER.md").read_bytes() == prior_winter_out
    loaded = load_published_ledger(state_path)
    assert loaded.editions["summer"] == summer_v48
    assert loaded.editions["winter"] == winter_v47


def test_write_published_ledger_and_changelog_promotion_are_atomic_with_zero_tmp_leftovers_on_crash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from ets2_realism.publish.ledger import (
        PublishedEditionState,
        PublishedLedger,
        finalize_published_ledger,
        write_published_ledger,
    )
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt
    from ets2_realism.registry.models import Season

    summer_v47 = cast(
        PublishedEditionState,
        _sample_published_state(package_version="1.62-2026.47", payload_sha256="1" * 64),
    )
    summer_v48 = cast(
        PublishedEditionState,
        _sample_published_state(package_version="1.62-2026.48", payload_sha256="a" * 64),
    )

    state_dir = tmp_path / "state"
    state_path = state_dir / "published.json"
    original_state_bytes = write_published_ledger(
        PublishedLedger(editions={"summer": summer_v47}),
        state_path,
    )

    changelogs_in = tmp_path / "changelogs_in"
    changelogs_out = tmp_path / "changelogs_out"
    changelogs_in.mkdir()
    changelogs_out.mkdir()
    (changelogs_in / "CHANGELOG_SUMMER.md").write_bytes(b"# Summer 48\n")
    original_changelog_bytes = b"# Summer 47\n"
    (changelogs_out / "CHANGELOG_SUMMER.md").write_bytes(original_changelog_bytes)

    summer_ok = cast(
        SteamCmdPublishReceipt,
        _sample_receipt(
            edition="summer",
            ok=True,
            payload_sha256=summer_v48.payload_sha256,
            package_version=summer_v48.package_version,
        ),
    )
    candidates: dict[Season, PublishedEditionState | None] = {"summer": summer_v48}

    from collections.abc import Callable

    exc_factories: tuple[Callable[[], BaseException], ...] = (
        lambda: OSError("simulated crash"),
        lambda: KeyboardInterrupt("simulated interrupt"),
    )
    for exc_factory in exc_factories:
        exc_type = type(exc_factory())

        def _fail_replace(
            _src: object,
            _dst: object,
            _factory: Callable[[], BaseException] = exc_factory,
        ) -> None:
            raise _factory()

        with monkeypatch.context() as ctx:
            ctx.setattr("ets2_realism.publish.ledger.os.replace", _fail_replace)

            with pytest.raises(exc_type):
                write_published_ledger(
                    PublishedLedger(editions={"summer": summer_v48}),
                    state_path,
                )
            assert state_path.read_bytes() == original_state_bytes
            assert list(state_dir.glob("*.tmp")) == []

            with pytest.raises(exc_type):
                finalize_published_ledger(
                    PublishedLedger(editions={"summer": summer_v47}),
                    candidates,
                    [summer_ok],
                    changed_editions=["summer"],
                    write_state=False,
                    changelogs_in_dir=changelogs_in,
                    changelogs_out_dir=changelogs_out,
                )
            assert (changelogs_out / "CHANGELOG_SUMMER.md").read_bytes() == original_changelog_bytes
            assert list(changelogs_out.glob("*.tmp")) == []


def test_publish_ledger_has_acyclic_imports_no_print_logging_and_sorted_all() -> None:
    import ets2_realism.publish.ledger as ledger_mod

    ledger_path = REPO_ROOT / "src" / "ets2_realism" / "publish" / "ledger.py"
    source = ledger_path.read_text("utf-8")
    tree = ast.parse(source, filename=str(ledger_path))

    forbidden_roots = {"logging", "httpx", "openpyxl"}
    forbidden_ets2r = {"fetch", "merge", "audit", "cli"}
    forbidden_publish_siblings = {"release", "gate", "workflow_summary"}

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "print":
                pytest.fail("publish/ledger.py must not call print()")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                assert root not in forbidden_roots, f"Forbidden import: {alias.name}"
                parts = alias.name.split(".")
                if parts[0] == "ets2_realism" and len(parts) >= 2:
                    assert parts[1] not in forbidden_ets2r, (
                        f"Forbidden internal import: {alias.name}"
                    )
                    if parts[1] == "publish" and len(parts) >= 3:
                        assert parts[2] not in forbidden_publish_siblings, (
                            f"Forbidden cyclic publish import: {alias.name}"
                        )
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            root = node.module.split(".")[0]
            assert root not in forbidden_roots, f"Forbidden import: {node.module}"
            parts = node.module.split(".")
            if parts[0] == "ets2_realism" and len(parts) >= 2:
                assert parts[1] not in forbidden_ets2r, f"Forbidden internal import: {node.module}"
                if parts[1] == "publish" and len(parts) >= 3:
                    assert parts[2] not in forbidden_publish_siblings, (
                        f"Forbidden cyclic publish import: {node.module}"
                    )

    exported = ledger_mod.__all__
    assert len(exported) == len(set(exported)), "Duplicate entries in publish/ledger.py __all__"
    assert exported == sorted(exported)


# ---------------------------------------------------------------------------
# Plan 13-05 (Wave 4): publish barrel, receipt step summary & publish CLI
# ---------------------------------------------------------------------------


def _ruf022_sort_key(name: str) -> tuple[int, str]:
    if name.isupper():
        return (0, name)
    if name[:1].isupper():
        return (1, name)
    return (2, name)


def test_tracer_cli_publish_gate_and_receipt_step_summary_and_barrel_exports(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """End-to-end Wave 4 tracer: publish gate (0/2/1), receipt-summary --append, & barrel."""
    import ets2_realism.publish as publish_pkg
    from ets2_realism.cli import main
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt, write_publish_receipt

    # 1. publish gate ALLOW (exit 0) against real committed state/prices.lock.json
    fetch_ok = tmp_path / "fetch_ok.json"
    fetch_ok.write_text(json.dumps(_sample_fetch_summary_payload()), encoding="utf-8")

    val_ok = tmp_path / "val_ok.json"
    val_ok.write_text(json.dumps(_sample_validation_report_payload()), encoding="utf-8")

    gate_out = tmp_path / "gate_report.json"
    rc_allow = main(
        [
            "publish",
            "gate",
            "--fetch-summary",
            str(fetch_ok),
            "--validation-report",
            str(val_ok),
            "--prices-lock",
            str(REPO_ROOT / "state" / "prices.lock.json"),
            "--json",
            "--out",
            str(gate_out),
        ]
    )
    cap_allow = capsys.readouterr()
    assert rc_allow == 0
    assert cap_allow.out == ""
    assert cap_allow.err == ""

    gate_bytes = gate_out.read_bytes()
    assert not gate_bytes.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in gate_bytes
    assert gate_bytes.endswith(b"\n")
    gate_payload = json.loads(gate_bytes.decode("utf-8"))
    assert gate_payload["allow"] is True
    assert gate_payload["exit_code"] == 0

    # 2. publish gate BLOCKED (exit 2) on WARN 00001 validator warning
    val_warn = tmp_path / "val_warn.json"
    val_warn.write_text(
        json.dumps(
            _sample_validation_report_payload(
                ok=False,
                error_count=0,
                warning_count=1,
                issues=[
                    {
                        "code": "WARN 00001",
                        "severity": "warning",
                        "path": "universal/manifest.sii",
                        "detail": "Missing optional description_file entry",
                    }
                ],
            )
        ),
        encoding="utf-8",
    )
    rc_blocked = main(
        [
            "publish",
            "gate",
            "--fetch-summary",
            str(fetch_ok),
            "--validation-report",
            str(val_warn),
            "--json",
        ]
    )
    cap_blocked = capsys.readouterr()
    assert rc_blocked == 2
    assert cap_blocked.err == ""
    blocked_payload = json.loads(cap_blocked.out)
    assert blocked_payload["allow"] is False
    assert blocked_payload["exit_code"] == 2

    # 3. publish gate ERROR (exit 1) on corrupt JSON
    corrupt_fetch = tmp_path / "corrupt_fetch.json"
    corrupt_fetch.write_text("{not valid json", encoding="utf-8")
    rc_err = main(
        [
            "publish",
            "gate",
            "--fetch-summary",
            str(corrupt_fetch),
            "--validation-report",
            str(val_ok),
        ]
    )
    cap_err = capsys.readouterr()
    assert rc_err == 1
    assert "error:" in cap_err.err

    # 4. publish format-summary --mode receipt-summary --out ... --append (inode + sanitization)
    malicious_receipt = SteamCmdPublishReceipt(
        edition="summer",
        auth_mode="totp",
        layout="dir",
        publishedfileid=3123456789,
        ok=False,
        exit_code=5,
        bootstrap_exit_code=0,
        success_confirmed=False,
        publishedfileid_confirmed=False,
        vdf_publishedfileid_matched=True,
        auth_failure_reason="invalid_auth_code",
        error_summary=(
            "Bad <script>alert(1)</script> a|b [link](https://evil.example) `backtick`\r\nnext"
        ),
        payload_sha256="a" * 64,
        package_version="1.62-2026.51",
        diagnostics=[
            "ERROR! <img src=x> pipe|cell [click](https://evil.example) `code`\r\nline2",
        ],
    )
    receipt_path = tmp_path / "receipt.json"
    write_publish_receipt(malicious_receipt, receipt_path)

    summary_file = tmp_path / "step_summary.md"
    summary_file.write_bytes(b"# Existing Header\n\n")
    before_inode = summary_file.stat().st_ino

    rc_summary = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "receipt-summary",
            "--receipt",
            str(receipt_path),
            "--out",
            str(summary_file),
            "--append",
        ]
    )
    cap_summary = capsys.readouterr()
    assert rc_summary == 0
    assert cap_summary.out == ""
    assert cap_summary.err == ""
    assert summary_file.stat().st_ino == before_inode

    summary_bytes = summary_file.read_bytes()
    assert not summary_bytes.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in summary_bytes
    assert summary_bytes.endswith(b"\n")
    summary_text = summary_bytes.decode("utf-8")
    assert summary_text.startswith("# Existing Header\n\n")
    assert "### SteamCMD Workshop Publish Receipt (Summer)" in summary_text
    assert "<script>" not in summary_text
    assert "<img" not in summary_text
    assert "&lt;script&gt;" in summary_text
    assert r"a\|b" in summary_text
    assert r"\[link\](" in summary_text
    assert "'backtick'" in summary_text
    assert "'code'" in summary_text

    # 5. --append without --out -> exit 1
    rc_no_out = main(
        [
            "publish",
            "format-summary",
            "--mode",
            "receipt-summary",
            "--receipt",
            str(receipt_path),
            "--append",
        ]
    )
    cap_no_out = capsys.readouterr()
    assert rc_no_out == 1
    assert "error: --append requires --out" in cap_no_out.err

    # 6. publish barrel exports all Phase 13 public symbols in RUF022 isort-style order
    required_exports = {
        "AnomalyGateReport",
        "LedgerFinalizationResult",
        "PreparedSteamCmdUpload",
        "SteamCmdPublishReceipt",
        "SteamTotpResult",
        "evaluate_publish_anomaly_gate_from_paths",
        "finalize_published_ledger",
        "mint_steam_totp",
        "prepare_steamcmd_upload",
        "render_publish_receipt_step_summary_markdown",
        "run_steamcmd_publish",
    }
    assert required_exports <= set(publish_pkg.__all__)
    assert len(publish_pkg.__all__) == len(set(publish_pkg.__all__))
    assert publish_pkg.__all__ == sorted(publish_pkg.__all__, key=_ruf022_sort_key)


def test_render_publish_receipt_step_summary_pass_fail_and_sanitization() -> None:
    """Verify PASS/FAILED receipt step-summary Markdown rendering and inline sanitization."""
    from ets2_realism.publish.steamcmd import SteamCmdPublishReceipt
    from ets2_realism.publish.workflow_summary import render_publish_receipt_step_summary_markdown

    ok_receipt = SteamCmdPublishReceipt(
        edition="winter",
        auth_mode="config_vdf",
        layout="zip",
        publishedfileid=3987654321,
        ok=True,
        exit_code=0,
        bootstrap_exit_code=0,
        success_confirmed=True,
        publishedfileid_confirmed=True,
        vdf_publishedfileid_matched=True,
        package_version="1.62-2026.51",
        payload_sha256="b" * 64,
        diagnostics=["Uploading content...", "Committing update...Success."],
    )
    rendered_ok = render_publish_receipt_step_summary_markdown(ok_receipt)
    assert rendered_ok.endswith("\n")
    assert "\r" not in rendered_ok
    assert "### SteamCMD Workshop Publish Receipt (Winter)" in rendered_ok
    assert "PASS" in rendered_ok
    assert "`3987654321`" in rendered_ok
    assert "`config_vdf`" in rendered_ok
    assert "`zip`" in rendered_ok
    assert "`1.62-2026.51`" in rendered_ok
    assert f"`{'b' * 64}`" in rendered_ok
    assert "#### Allowlisted Diagnostics" in rendered_ok
    assert "Committing update...Success." in rendered_ok

    fail_receipt = SteamCmdPublishReceipt(
        edition="summer",
        auth_mode="totp",
        layout="dir",
        publishedfileid=3123456789,
        ok=False,
        exit_code=5,
        bootstrap_exit_code=0,
        success_confirmed=False,
        publishedfileid_confirmed=False,
        vdf_publishedfileid_matched=True,
        auth_failure_reason="access_denied",
        error_summary="Access Denied <tag> | `secret`\nnext",
        diagnostics=[],
    )
    rendered_fail = render_publish_receipt_step_summary_markdown(fail_receipt)
    assert rendered_fail.endswith("\n")
    assert "FAILED" in rendered_fail
    assert "`access_denied`" in rendered_fail
    assert "&lt;tag&gt;" in rendered_fail
    assert r"\|" in rendered_fail
    assert "'secret'" in rendered_fail
    assert "#### Allowlisted Diagnostics" not in rendered_fail


def test_cli_publish_finalize_ledger_partial_publish_and_selective_changelog_promotion(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify publish finalize-ledger advances only confirmed editions and promotes their logs."""
    from datetime import date

    from ets2_realism.cli import main
    from ets2_realism.publish import (
        PublishedLedger,
        SteamCmdPublishReceipt,
        load_published_ledger,
        run_phase_a_release,
        write_publish_receipt,
        write_published_ledger,
    )
    from tests._fixtures import BASELINE_DIR, ICONS_DIR, LAWS_DIR, MAPPINGS_PATH

    state_path = tmp_path / "state" / "published.json"
    write_published_ledger(PublishedLedger(), state_path)

    out_dir = tmp_path / "dist"
    cl_in = tmp_path / "changelogs_in"
    cl_out = tmp_path / "changelogs_out"
    cl_in.mkdir(parents=True, exist_ok=True)
    cl_out.mkdir(parents=True, exist_ok=True)

    summary = run_phase_a_release(
        state_path=state_path,
        prices_lock_path=REPO_ROOT / "state" / "prices.lock.json",
        out_dir=out_dir,
        changelogs_dir=cl_in,
        laws_dir=LAWS_DIR,
        mappings_path=MAPPINGS_PATH,
        baseline_dir=BASELINE_DIR,
        icons_dir=ICONS_DIR,
        build_date=date(2026, 11, 20),
        write_state=False,
    )
    summer_cand = summary.editions["summer"].candidate_state
    winter_cand = summary.editions["winter"].candidate_state
    assert summer_cand is not None
    assert winter_cand is not None
    assert (cl_in / "CHANGELOG_SUMMER.md").is_file()
    assert (cl_in / "CHANGELOG_WINTER.md").is_file()

    summer_receipt = tmp_path / "receipts" / "summer.json"
    winter_receipt = tmp_path / "receipts" / "winter.json"
    write_publish_receipt(
        SteamCmdPublishReceipt(
            edition="summer",
            auth_mode="totp",
            layout="dir",
            publishedfileid=3111111111,
            ok=True,
            exit_code=0,
            bootstrap_exit_code=0,
            success_confirmed=True,
            publishedfileid_confirmed=True,
            vdf_publishedfileid_matched=True,
            payload_sha256=summer_cand.payload_sha256,
            package_version=summer_cand.package_version,
        ),
        summer_receipt,
    )
    write_publish_receipt(
        SteamCmdPublishReceipt(
            edition="winter",
            auth_mode="totp",
            layout="dir",
            publishedfileid=3222222222,
            ok=False,
            exit_code=5,
            bootstrap_exit_code=0,
            success_confirmed=False,
            publishedfileid_confirmed=False,
            vdf_publishedfileid_matched=True,
            auth_failure_reason="invalid_auth_code",
            error_summary="Invalid Login Auth Code",
            payload_sha256=winter_cand.payload_sha256,
            package_version=winter_cand.package_version,
        ),
        winter_receipt,
    )

    final_out = tmp_path / "finalization.json"
    rc = main(
        [
            "publish",
            "finalize-ledger",
            "--state",
            str(state_path),
            "--release-summary",
            str(out_dir / "release_summary.json"),
            "--receipt",
            str(summer_receipt),
            "--receipt",
            str(winter_receipt),
            "--write-state",
            "--changelogs-in-dir",
            str(cl_in),
            "--changelogs-out-dir",
            str(cl_out),
            "--json",
            "--out",
            str(final_out),
        ]
    )
    cap = capsys.readouterr()
    assert rc == 0
    assert cap.out == ""
    assert cap.err == ""

    final_bytes = final_out.read_bytes()
    assert not final_bytes.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in final_bytes
    assert final_bytes.endswith(b"\n")
    final_data = json.loads(final_bytes.decode("utf-8"))
    assert final_data["ledger_changed"] is True
    assert final_data["wrote_ledger"] is True
    assert final_data["advanced_editions"] == ["summer"]
    assert final_data["failed_editions"] == ["winter"]

    loaded_ledger = load_published_ledger(state_path)
    assert set(loaded_ledger.editions.keys()) == {"summer"}
    assert loaded_ledger.editions["summer"] == summer_cand
    assert "winter" not in loaded_ledger.editions

    assert (cl_out / "CHANGELOG_SUMMER.md").is_file()
    assert (cl_out / "CHANGELOG_SUMMER.md").read_bytes() == (
        cl_in / "CHANGELOG_SUMMER.md"
    ).read_bytes()
    assert not (cl_out / "CHANGELOG_WINTER.md").exists()


def test_cli_publish_finalize_ledger_zero_receipts_noop_and_error_exits(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify zero-receipt no-op (exit 0) and duplicate/stale/missing/half-dir errors (exit 1)."""
    from ets2_realism.cli import main
    from ets2_realism.publish import (
        PublishedEditionState,
        PublishedLedger,
        SteamCmdPublishReceipt,
        write_publish_receipt,
        write_published_ledger,
    )

    summer_prev = cast(
        PublishedEditionState,
        _sample_published_state(
            package_version="1.62-2026.50",
            payload_sha256="1" * 64,
            snapshot_sha256="2" * 64,
        ),
    )
    summer_next = cast(
        PublishedEditionState,
        _sample_published_state(
            package_version="1.62-2026.51",
            payload_sha256="a" * 64,
            snapshot_sha256="b" * 64,
        ),
    )
    winter_prev = cast(
        PublishedEditionState,
        _sample_published_state(
            package_version="1.62-2026.50",
            payload_sha256="3" * 64,
            snapshot_sha256="4" * 64,
            anchor_date="2026-01-15",
        ),
    )

    state_path = tmp_path / "state" / "published.json"
    initial_bytes = write_published_ledger(
        PublishedLedger(editions={"summer": summer_prev, "winter": winter_prev}),
        state_path,
    )

    summary_payload = _sample_release_summary_payload()
    editions_map = cast(dict[str, dict[str, object]], summary_payload["editions"])
    editions_map["summer"]["candidate_state"] = summer_next.model_dump(mode="json")
    editions_map["summer"]["snapshot_changed"] = False
    editions_map["winter"]["candidate_state"] = winter_prev.model_dump(mode="json")
    editions_map["winter"]["snapshot_changed"] = False

    summary_path = tmp_path / "release_summary.json"
    summary_path.write_text(json.dumps(summary_payload), encoding="utf-8")

    # 1. Zero receipts, dry-run -> exit 0 no-op, state untouched
    rc_noop = main(
        [
            "publish",
            "finalize-ledger",
            "--state",
            str(state_path),
            "--release-summary",
            str(summary_path),
            "--json",
        ]
    )
    cap_noop = capsys.readouterr()
    assert rc_noop == 0
    assert cap_noop.err == ""
    noop_data = json.loads(cap_noop.out)
    assert noop_data["ledger_changed"] is False
    assert noop_data["wrote_ledger"] is False
    assert state_path.read_bytes() == initial_bytes

    # 2. Duplicate receipts -> exit 1, state untouched
    r1 = tmp_path / "r1.json"
    r2 = tmp_path / "r2.json"
    ok_receipt = SteamCmdPublishReceipt(
        edition="summer",
        auth_mode="totp",
        layout="dir",
        publishedfileid=3111111111,
        ok=True,
        exit_code=0,
        bootstrap_exit_code=0,
        success_confirmed=True,
        publishedfileid_confirmed=True,
        vdf_publishedfileid_matched=True,
        payload_sha256=summer_next.payload_sha256,
        package_version=summer_next.package_version,
    )
    write_publish_receipt(ok_receipt, r1)
    write_publish_receipt(ok_receipt, r2)

    rc_dup = main(
        [
            "publish",
            "finalize-ledger",
            "--state",
            str(state_path),
            "--release-summary",
            str(summary_path),
            "--receipt",
            str(r1),
            "--receipt",
            str(r2),
            "--write-state",
        ]
    )
    cap_dup = capsys.readouterr()
    assert rc_dup == 1
    assert "error:" in cap_dup.err
    assert state_path.read_bytes() == initial_bytes

    # 3. Stale/mismatched payload_sha256 receipt -> exit 1, state untouched
    stale_receipt = tmp_path / "stale.json"
    write_publish_receipt(
        ok_receipt.model_copy(update={"payload_sha256": "f" * 64}),
        stale_receipt,
    )
    rc_stale = main(
        [
            "publish",
            "finalize-ledger",
            "--state",
            str(state_path),
            "--release-summary",
            str(summary_path),
            "--receipt",
            str(stale_receipt),
            "--write-state",
        ]
    )
    cap_stale = capsys.readouterr()
    assert rc_stale == 1
    assert "error:" in cap_stale.err
    assert state_path.read_bytes() == initial_bytes

    # 4. Missing --release-summary -> exit 1, state untouched
    rc_missing = main(
        [
            "publish",
            "finalize-ledger",
            "--state",
            str(state_path),
            "--release-summary",
            str(tmp_path / "does_not_exist.json"),
        ]
    )
    cap_missing = capsys.readouterr()
    assert rc_missing == 1
    assert "error:" in cap_missing.err
    assert state_path.read_bytes() == initial_bytes

    # 5. --changelogs-in-dir without --changelogs-out-dir -> exit 1, state untouched
    rc_half = main(
        [
            "publish",
            "finalize-ledger",
            "--state",
            str(state_path),
            "--release-summary",
            str(summary_path),
            "--receipt",
            str(r1),
            "--changelogs-in-dir",
            str(tmp_path),
            "--write-state",
        ]
    )
    cap_half = capsys.readouterr()
    assert rc_half == 1
    assert "error:" in cap_half.err
    assert state_path.read_bytes() == initial_bytes


def test_evaluate_publish_anomaly_gate_from_paths_reads_fetch_summary_strictly_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify gate reads fetch_summary.json strictly once while keeping fail-closed BOM checks."""
    from ets2_realism.publish.gate import evaluate_publish_anomaly_gate_from_paths

    fetch_path = tmp_path / "fetch_summary.json"
    fetch_path.write_text(json.dumps(_sample_fetch_summary_payload()) + "\n", encoding="utf-8")
    val_path = tmp_path / "val_summer.json"
    val_path.write_text(json.dumps(_sample_validation_report_payload()) + "\n", encoding="utf-8")

    read_bytes_count = 0
    read_text_count = 0
    orig_read_bytes = Path.read_bytes
    orig_read_text = Path.read_text

    def _spy_read_bytes(self: Path) -> bytes:
        nonlocal read_bytes_count
        if self == fetch_path:
            read_bytes_count += 1
        return orig_read_bytes(self)

    def _spy_read_text(
        self: Path,
        encoding: str | None = None,
        errors: str | None = None,
    ) -> str:
        nonlocal read_text_count
        if self == fetch_path:
            read_text_count += 1
        return orig_read_text(self, encoding=encoding, errors=errors)

    monkeypatch.setattr(Path, "read_bytes", _spy_read_bytes)
    monkeypatch.setattr(Path, "read_text", _spy_read_text)

    report = evaluate_publish_anomaly_gate_from_paths(
        fetch_summary_path=fetch_path,
        validation_report_paths=[val_path],
    )
    assert report.allow is True
    assert read_bytes_count == 1
    assert read_text_count == 0

    bom_fetch = tmp_path / "fetch_summary_bom.json"
    bom_fetch.write_bytes(b"\xef\xbb\xbf" + orig_read_bytes(fetch_path))
    with pytest.raises(ValueError, match="BOM"):
        evaluate_publish_anomaly_gate_from_paths(
            fetch_summary_path=bom_fetch,
            validation_report_paths=[val_path],
        )


def test_cli_publish_help_lists_all_seven_subcommands_and_domain_modules_have_no_print_or_logging(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify publish help exposes all 7 subcommands and publish/ modules avoid print/logging."""
    from ets2_realism.cli import main

    rc_help = main(["publish", "--help"])
    assert rc_help == 0
    help_out = capsys.readouterr().out
    for subcmd in (
        "release",
        "format-summary",
        "gate",
        "steamcmd-prep",
        "steamcmd-run",
        "finalize-ledger",
        "local-sync",
    ):
        assert subcmd in help_out, f"Missing subcommand {subcmd!r} in `publish --help`"

    for rel_path in (
        Path("src/ets2_realism/publish/_io.py"),
        Path("src/ets2_realism/publish/local_sync.py"),
        Path("src/ets2_realism/publish/gate.py"),
        Path("src/ets2_realism/publish/steamcmd.py"),
        Path("src/ets2_realism/publish/ledger.py"),
        Path("src/ets2_realism/publish/workflow_summary.py"),
        Path("src/ets2_realism/publish/__init__.py"),
    ):
        full_path = REPO_ROOT / rel_path
        assert full_path.is_file(), f"Missing domain module: {rel_path}"
        tree = ast.parse(full_path.read_text("utf-8"), filename=str(rel_path))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "print"
            ):
                pytest.fail(f"{rel_path} must not call print()")
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".", 1)[0] != "logging", (
                        f"{rel_path} must not import logging"
                    )
            if isinstance(node, ast.ImportFrom) and node.module is not None:
                assert node.module.split(".", 1)[0] != "logging", (
                    f"{rel_path} must not import from logging"
                )
