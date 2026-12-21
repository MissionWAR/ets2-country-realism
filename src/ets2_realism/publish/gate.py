"""AST-DAG-clean Core-vs-Extended anomaly gate for Phase B automated publishing."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final, Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from ets2_realism.normalize.currencies import (
    CORE_REFERENCE_FX_RATES,
    EXTENDED_GLOBAL_CURRENCIES,
    VANILLA_36_ISO2S,
)
from ets2_realism.normalize.fuel import SEEDED_LOCKFILE_SOURCES, normalize_iso2_alias
from ets2_realism.normalize.lockfile import load_prices_lockfile
from ets2_realism.normalize.models import PricesLockfile
from ets2_realism.publish.release import PhaseAReleaseSummary
from ets2_realism.publish.workflow_summary import load_fetch_summary_json
from ets2_realism.validate.models import ValidationReport

GateFindingSeverity = Literal["blocking", "info"]
GateExitCode = Literal[0, 1, 2]

CORE_CURRENCY_CODES: Final[frozenset[str]] = frozenset(CORE_REFERENCE_FX_RATES.keys())
DEFAULT_MAX_CORE_FALLBACKS: Final[int] = 6
EC_WOB_FALLBACK_PROVIDERS: Final[frozenset[str]] = frozenset({"fionnhughes_ec_wob"})
EC_WOB_PRIMARY_PROVIDER: Final[str] = "ec_weekly_oil_bulletin"
GATE_EXIT_ALLOW: Final[Literal[0]] = 0
GATE_EXIT_BLOCKED: Final[Literal[2]] = 2
GATE_EXIT_ERROR: Final[Literal[1]] = 1
RUNTIME_FALLBACK_ALERT_CODES: Final[frozenset[str]] = frozenset(
    {
        "price_lockfile_retained",
        "price_feed_missing",
        "price_anchor_missing",
        "price_jump_rejected",
        "price_bounds_rejected",
    }
)
_CORE_PRICE_BREAKER_CODES: Final[frozenset[str]] = frozenset(
    {"price_jump_rejected", "price_bounds_rejected"}
)


class GateFinding(BaseModel):
    """Single blocking reason or informational warning emitted by the publish anomaly gate."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    code: str = Field(min_length=1)
    severity: GateFindingSeverity
    scope: str = Field(min_length=1)
    detail: str = Field(min_length=1)


class AnomalyGateReport(BaseModel):
    """Structured verdict emitted by ``evaluate_publish_anomaly_gate()``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    allow: bool
    exit_code: Literal[0, 2]
    max_core_fallbacks: int = Field(ge=0)
    core_runtime_fallback_count: int = Field(ge=0)
    core_runtime_fallback_iso2s: list[str] = Field(default_factory=list)
    core_seeded_fallback_iso2s: list[str] = Field(default_factory=list)
    eu_tier1_feeds_succeeded: int = Field(ge=0)
    validation_reports_checked: int = Field(ge=0)
    allow_core_anomalies: bool = False
    blocking_reasons: list[GateFinding] = Field(default_factory=list)
    overridden_anomaly_reasons: list[GateFinding] = Field(default_factory=list)
    informational_warnings: list[GateFinding] = Field(default_factory=list)


def _read_utf8_no_bom(path: Path, *, label: str) -> str:
    if not path.is_file():
        raise FileNotFoundError(f"{label} does not exist: {path}")
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{label} must not contain a UTF-8 BOM: {path}")
    return raw.decode("utf-8")


def _validate_bool(value: object, *, label: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"Expected boolean for {label!r}, got {type(value).__name__}")
    return value


def _validate_non_negative_int(value: object, *, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"Expected integer for {label!r}, got {type(value).__name__}")
    if value < 0:
        raise ValueError(f"Expected non-negative integer for {label!r}, got {value}")
    return value


def _read_required_bool(data: Mapping[str, object], key: str) -> bool:
    if key not in data:
        raise ValueError(f"Missing required boolean field {key!r} in fetch_summary")
    raw = data[key]
    if not isinstance(raw, bool):
        raise ValueError(f"Expected boolean for {key!r}, got {type(raw).__name__}")
    return raw


def _read_non_negative_int(
    data: Mapping[str, object],
    key: str,
    *,
    fallback_key: str | None = None,
    default: int = 0,
) -> int:
    if key in data:
        raw = data[key]
        resolved_key = key
    elif fallback_key is not None and fallback_key in data:
        raw = data[fallback_key]
        resolved_key = fallback_key
    else:
        return default
    return _validate_non_negative_int(raw, label=resolved_key)


def _read_alerts(data: Mapping[str, object]) -> list[Mapping[str, object]]:
    raw_alerts = data.get("alerts", [])
    if not isinstance(raw_alerts, list):
        raise ValueError(f"Expected list for 'alerts', got {type(raw_alerts).__name__}")
    alerts: list[Mapping[str, object]] = []
    for idx, item in enumerate(cast(list[object], raw_alerts)):
        if not isinstance(item, Mapping):
            raise ValueError(f"Expected mapping for alerts[{idx}], got {type(item).__name__}")
        alerts.append(cast(Mapping[str, object], item))
    return alerts


def _read_provider_statuses(data: Mapping[str, object]) -> list[tuple[str, bool]]:
    raw_statuses = data.get("provider_statuses", [])
    if not isinstance(raw_statuses, list):
        raise ValueError(
            f"Expected list for 'provider_statuses', got {type(raw_statuses).__name__}"
        )
    statuses: list[tuple[str, bool]] = []
    for idx, item in enumerate(cast(list[object], raw_statuses)):
        if not isinstance(item, Mapping):
            raise ValueError(
                f"Expected mapping for provider_statuses[{idx}], got {type(item).__name__}"
            )
        mapping = cast(Mapping[str, object], item)
        provider = mapping.get("provider")
        if not isinstance(provider, str) or not provider.strip():
            raise ValueError(f"Expected non-empty string for provider_statuses[{idx}]['provider']")
        ok = mapping.get("ok")
        if not isinstance(ok, bool):
            raise ValueError(
                f"Expected boolean for provider_statuses[{idx}]['ok'], got {type(ok).__name__}"
            )
        statuses.append((provider.strip(), ok))
    return statuses


def _resolve_iso2_scope(scope: str) -> str | None:
    cleaned = scope.strip()
    if len(cleaned) == 2 and cleaned.isascii() and cleaned.isalpha():
        return normalize_iso2_alias(cleaned)
    return None


def _alert_text(alert: Mapping[str, object], key: str, default: str) -> str:
    value = alert.get(key)
    if value is None:
        return default
    text = str(value).strip()
    return text if text else default


def load_validation_report_json(path: Path) -> ValidationReport:
    """Load and strictly validate an Offline SCS Validator JSON report (UTF-8 no-BOM)."""
    text = _read_utf8_no_bom(path, label="Validation report")
    return ValidationReport.model_validate_json(text)


def load_release_summary_json(path: Path) -> PhaseAReleaseSummary:
    """Load and strictly validate a Phase A ``release_summary.json`` report (UTF-8 no-BOM)."""
    text = _read_utf8_no_bom(path, label="Release summary")
    return PhaseAReleaseSummary.model_validate_json(text)


def evaluate_publish_anomaly_gate(
    fetch_data: Mapping[str, object],
    validation_reports: Sequence[ValidationReport],
    *,
    prices_lock: PricesLockfile | None = None,
    release_summary: PhaseAReleaseSummary | None = None,
    max_core_fallbacks: int = DEFAULT_MAX_CORE_FALLBACKS,
    allow_core_anomalies: bool = False,
) -> AnomalyGateReport:
    """Evaluate Core-vs-Extended anomaly gate rules across fetch and validation artifacts."""
    validated_max_core_fallbacks = _validate_non_negative_int(
        max_core_fallbacks,
        label="max_core_fallbacks",
    )
    validated_allow_core_anomalies = _validate_bool(
        allow_core_anomalies,
        label="allow_core_anomalies",
    )
    fetch_ok = _read_required_bool(fetch_data, "ok")
    eu_tier1_feeds_succeeded = _read_non_negative_int(
        fetch_data,
        "eu_tier1_feeds_succeeded",
        fallback_key="tier1_feeds_succeeded",
        default=0,
    )
    alerts = _read_alerts(fetch_data)
    provider_statuses = _read_provider_statuses(fetch_data)

    anomaly_findings: list[GateFinding] = []
    validator_findings: list[GateFinding] = []
    informational_warnings: list[GateFinding] = []

    if not fetch_ok:
        anomaly_findings.append(
            GateFinding(
                code="fetch_run_failed",
                severity="blocking",
                scope="pipeline",
                detail="Fetch summary reported ok=False; automated publishing paused.",
            )
        )

    if eu_tier1_feeds_succeeded == 0:
        anomaly_findings.append(
            GateFinding(
                code="eu_core_tier1_total_outage",
                severity="blocking",
                scope="pipeline",
                detail="All EU Core Tier 1 fuel feeds failed (eu_tier1_feeds_succeeded=0).",
            )
        )

    ec_wob_primary_failed = any(
        provider == EC_WOB_PRIMARY_PROVIDER and not ok for provider, ok in provider_statuses
    )
    if ec_wob_primary_failed:
        ec_wob_fallback_ok = any(
            provider in EC_WOB_FALLBACK_PROVIDERS and ok for provider, ok in provider_statuses
        )
        if ec_wob_fallback_ok:
            informational_warnings.append(
                GateFinding(
                    code="ec_wob_fallback_recovered",
                    severity="info",
                    scope=EC_WOB_PRIMARY_PROVIDER,
                    detail=(
                        "EC Weekly Oil Bulletin primary feed failed, but fallback provider "
                        "recovered."
                    ),
                )
            )
        else:
            anomaly_findings.append(
                GateFinding(
                    code="ec_wob_unrecovered_outage",
                    severity="blocking",
                    scope=EC_WOB_PRIMARY_PROVIDER,
                    detail=(
                        "EC Weekly Oil Bulletin primary feed failed and no fallback provider "
                        "recovered."
                    ),
                )
            )

    core_runtime_fallbacks: set[str] = set()
    core_seeded_fallbacks: set[str] = set()

    if prices_lock is not None:
        for iso2 in sorted(VANILLA_36_ISO2S):
            entry = prices_lock.countries.get(iso2)
            if entry is None or not entry.fallback_used:
                continue
            if entry.source in SEEDED_LOCKFILE_SOURCES:
                core_seeded_fallbacks.add(iso2)
            else:
                core_runtime_fallbacks.add(iso2)

    for alert in alerts:
        severity = _alert_text(alert, "severity", "warning").lower()
        code = _alert_text(alert, "code", "alert")
        raw_scope = _alert_text(alert, "scope", "global")
        detail = _alert_text(alert, "detail", f"Alert {code} on {raw_scope}")
        resolved_iso2 = _resolve_iso2_scope(raw_scope)
        upper_scope = raw_scope.upper()

        if (
            code in RUNTIME_FALLBACK_ALERT_CODES
            and resolved_iso2 is not None
            and resolved_iso2 in VANILLA_36_ISO2S
        ):
            core_runtime_fallbacks.add(resolved_iso2)

        if (
            code in _CORE_PRICE_BREAKER_CODES
            and resolved_iso2 is not None
            and resolved_iso2 in VANILLA_36_ISO2S
        ):
            anomaly_findings.append(
                GateFinding(
                    code=code,
                    severity="blocking",
                    scope=resolved_iso2,
                    detail=detail,
                )
            )
        elif severity == "error":
            if code == "total_tier1_outage" or raw_scope.lower() == "pipeline":
                anomaly_findings.append(
                    GateFinding(
                        code=code,
                        severity="blocking",
                        scope=raw_scope,
                        detail=detail,
                    )
                )
            elif resolved_iso2 is not None and resolved_iso2 in VANILLA_36_ISO2S:
                anomaly_findings.append(
                    GateFinding(
                        code=code,
                        severity="blocking",
                        scope=resolved_iso2,
                        detail=detail,
                    )
                )
            elif upper_scope in CORE_CURRENCY_CODES:
                anomaly_findings.append(
                    GateFinding(
                        code=code,
                        severity="blocking",
                        scope=upper_scope,
                        detail=detail,
                    )
                )
            elif upper_scope in EXTENDED_GLOBAL_CURRENCIES:
                informational_warnings.append(
                    GateFinding(
                        code=code,
                        severity="info",
                        scope=upper_scope,
                        detail=detail,
                    )
                )
            else:
                informational_warnings.append(
                    GateFinding(
                        code=code,
                        severity="info",
                        scope=resolved_iso2 if resolved_iso2 is not None else raw_scope,
                        detail=detail,
                    )
                )
        else:
            informational_warnings.append(
                GateFinding(
                    code=code,
                    severity="info",
                    scope=resolved_iso2 if resolved_iso2 is not None else raw_scope,
                    detail=detail,
                )
            )

    core_runtime_fallback_count = len(core_runtime_fallbacks)
    sorted_runtime_fallbacks = sorted(core_runtime_fallbacks)
    if core_runtime_fallback_count > validated_max_core_fallbacks:
        anomaly_findings.append(
            GateFinding(
                code="core_fallback_threshold_exceeded",
                severity="blocking",
                scope="core_36",
                detail=(
                    f"Core-36 runtime fallbacks ({core_runtime_fallback_count}) exceeded "
                    f"maximum allowed ({validated_max_core_fallbacks}): "
                    f"{', '.join(sorted_runtime_fallbacks)}."
                ),
            )
        )

    if not validation_reports:
        validator_findings.append(
            GateFinding(
                code="missing_validation_reports",
                severity="blocking",
                scope="validator",
                detail="At least one Offline SCS Validator report is required before publishing.",
            )
        )
    else:
        for report in validation_reports:
            failed = (
                not report.ok
                or report.error_count > 0
                or report.warning_count > 0
                or bool(report.issues)
            )
            if not failed:
                continue
            if report.issues:
                for issue in report.issues:
                    issue_scope = issue.path if issue.path else report.target
                    validator_findings.append(
                        GateFinding(
                            code=issue.code,
                            severity="blocking",
                            scope=issue_scope,
                            detail=(
                                f"[{report.target}] {issue.severity.upper()} {issue.code}: "
                                f"{issue.detail}"
                            ),
                        )
                    )
            else:
                validator_findings.append(
                    GateFinding(
                        code="validator_failed",
                        severity="blocking",
                        scope=report.target,
                        detail=(
                            f"Offline SCS Validator report failed for {report.target} "
                            f"(ok={report.ok}, errors={report.error_count}, "
                            f"warnings={report.warning_count})."
                        ),
                    )
                )

    if release_summary is not None:
        for edition in sorted(release_summary.editions):
            edition_res = release_summary.editions[edition]
            if not edition_res.validation_ok:
                validator_findings.append(
                    GateFinding(
                        code="release_validation_failed",
                        severity="blocking",
                        scope=edition,
                        detail=(
                            "Phase A release summary reported validation_ok=False "
                            f"for edition {edition!r}."
                        ),
                    )
                )

    if validated_allow_core_anomalies:
        overridden_anomaly_reasons = list(anomaly_findings)
        blocking_reasons = list(validator_findings)
    else:
        overridden_anomaly_reasons = []
        blocking_reasons = [*anomaly_findings, *validator_findings]

    allow = len(blocking_reasons) == 0
    exit_code: Literal[0, 2] = GATE_EXIT_ALLOW if allow else GATE_EXIT_BLOCKED

    return AnomalyGateReport(
        allow=allow,
        exit_code=exit_code,
        max_core_fallbacks=validated_max_core_fallbacks,
        core_runtime_fallback_count=core_runtime_fallback_count,
        core_runtime_fallback_iso2s=sorted_runtime_fallbacks,
        core_seeded_fallback_iso2s=sorted(core_seeded_fallbacks),
        eu_tier1_feeds_succeeded=eu_tier1_feeds_succeeded,
        validation_reports_checked=len(validation_reports),
        allow_core_anomalies=validated_allow_core_anomalies,
        blocking_reasons=blocking_reasons,
        overridden_anomaly_reasons=overridden_anomaly_reasons,
        informational_warnings=informational_warnings,
    )


def evaluate_publish_anomaly_gate_from_paths(
    *,
    fetch_summary_path: Path,
    validation_report_paths: Sequence[Path],
    prices_lock_path: Path | None = None,
    release_summary_path: Path | None = None,
    max_core_fallbacks: int = DEFAULT_MAX_CORE_FALLBACKS,
    allow_core_anomalies: bool = False,
) -> AnomalyGateReport:
    """Load gate inputs from filesystem paths and evaluate the publish anomaly gate."""
    _read_utf8_no_bom(fetch_summary_path, label="Fetch summary")
    fetch_data = load_fetch_summary_json(fetch_summary_path)
    validation_reports = [load_validation_report_json(path) for path in validation_report_paths]
    prices_lock = load_prices_lockfile(prices_lock_path) if prices_lock_path is not None else None
    release_summary = (
        load_release_summary_json(release_summary_path)
        if release_summary_path is not None
        else None
    )
    return evaluate_publish_anomaly_gate(
        fetch_data,
        validation_reports,
        prices_lock=prices_lock,
        release_summary=release_summary,
        max_core_fallbacks=max_core_fallbacks,
        allow_core_anomalies=allow_core_anomalies,
    )


def serialize_gate_report_bytes(report: AnomalyGateReport) -> bytes:
    """Serialize ``AnomalyGateReport`` to canonical UTF-8 no-BOM LF sorted JSON bytes."""
    payload: object = report.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")


def render_gate_report_text(report: AnomalyGateReport) -> str:
    """Render a deterministic human-readable text summary of ``AnomalyGateReport``."""
    verdict = "ALLOW" if report.allow else "BLOCKED"
    lines: list[str] = [
        f"Publish anomaly gate: {verdict} (exit_code={report.exit_code})",
        f"EU Core Tier 1 feeds succeeded: {report.eu_tier1_feeds_succeeded}",
        (
            f"Core-36 runtime fallbacks: {report.core_runtime_fallback_count}/"
            f"{report.max_core_fallbacks} "
            f"(seeded excluded: {len(report.core_seeded_fallback_iso2s)})"
        ),
        f"Validation reports checked: {report.validation_reports_checked}",
        f"Blocking reasons ({len(report.blocking_reasons)}):",
    ]
    if report.blocking_reasons:
        for finding in report.blocking_reasons:
            lines.append(f"  - [BLOCKING] {finding.code} ({finding.scope}): {finding.detail}")
    else:
        lines.append("  - none")

    if report.allow_core_anomalies or report.overridden_anomaly_reasons:
        lines.append(f"Overridden Core anomaly reasons ({len(report.overridden_anomaly_reasons)}):")
        if report.overridden_anomaly_reasons:
            for finding in report.overridden_anomaly_reasons:
                lines.append(f"  - [OVERRIDDEN] {finding.code} ({finding.scope}): {finding.detail}")
        else:
            lines.append("  - none")

    lines.append(f"Informational warnings ({len(report.informational_warnings)}):")
    if report.informational_warnings:
        for warning in report.informational_warnings:
            lines.append(f"  - [INFO] {warning.code} ({warning.scope}): {warning.detail}")
    else:
        lines.append("  - none")

    return "\n".join(lines) + "\n"


__all__ = [
    "CORE_CURRENCY_CODES",
    "DEFAULT_MAX_CORE_FALLBACKS",
    "EC_WOB_FALLBACK_PROVIDERS",
    "EC_WOB_PRIMARY_PROVIDER",
    "GATE_EXIT_ALLOW",
    "GATE_EXIT_BLOCKED",
    "GATE_EXIT_ERROR",
    "RUNTIME_FALLBACK_ALERT_CODES",
    "AnomalyGateReport",
    "GateExitCode",
    "GateFinding",
    "GateFindingSeverity",
    "evaluate_publish_anomaly_gate",
    "evaluate_publish_anomaly_gate_from_paths",
    "load_release_summary_json",
    "load_validation_report_json",
    "render_gate_report_text",
    "serialize_gate_report_bytes",
]
