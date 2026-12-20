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
    blocking_reasons: list[GateFinding] = Field(default_factory=list)
    informational_warnings: list[GateFinding] = Field(default_factory=list)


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


def _extract_alerts_loose(fetch_data: Mapping[str, object]) -> list[Mapping[str, object]]:
    raw_alerts = fetch_data.get("alerts", [])
    if not isinstance(raw_alerts, list):
        return []
    result: list[Mapping[str, object]] = []
    for item in cast(list[object], raw_alerts):
        if isinstance(item, Mapping):
            result.append(cast(Mapping[str, object], item))
    return result


def _extract_provider_statuses_loose(
    fetch_data: Mapping[str, object],
) -> list[tuple[str, bool]]:
    raw_statuses = fetch_data.get("provider_statuses", [])
    if not isinstance(raw_statuses, list):
        return []
    result: list[tuple[str, bool]] = []
    for item in cast(list[object], raw_statuses):
        if not isinstance(item, Mapping):
            continue
        mapping = cast(Mapping[str, object], item)
        provider = mapping.get("provider")
        ok = mapping.get("ok")
        if isinstance(provider, str) and provider.strip() and isinstance(ok, bool):
            result.append((provider.strip(), ok))
    return result


def load_validation_report_json(path: Path) -> ValidationReport:
    """Load and validate an Offline SCS Validator JSON report."""
    if not path.is_file():
        raise FileNotFoundError(f"Validation report does not exist: {path}")
    return ValidationReport.model_validate_json(path.read_text("utf-8"))


def load_release_summary_json(path: Path) -> PhaseAReleaseSummary:
    """Load and validate a Phase A ``release_summary.json`` report."""
    if not path.is_file():
        raise FileNotFoundError(f"Release summary does not exist: {path}")
    return PhaseAReleaseSummary.model_validate_json(path.read_text("utf-8"))


def evaluate_publish_anomaly_gate(
    fetch_data: Mapping[str, object],
    validation_reports: Sequence[ValidationReport],
    *,
    prices_lock: PricesLockfile | None = None,
    release_summary: PhaseAReleaseSummary | None = None,
    max_core_fallbacks: int = DEFAULT_MAX_CORE_FALLBACKS,
) -> AnomalyGateReport:
    """Evaluate Core-vs-Extended anomaly gate rules across fetch and validation artifacts."""
    del release_summary

    blocking_reasons: list[GateFinding] = []
    informational_warnings: list[GateFinding] = []

    if fetch_data.get("ok") is False:
        blocking_reasons.append(
            GateFinding(
                code="fetch_run_failed",
                severity="blocking",
                scope="pipeline",
                detail="Fetch summary reported ok=False; automated publishing paused.",
            )
        )

    raw_eu_ok = fetch_data.get(
        "eu_tier1_feeds_succeeded",
        fetch_data.get("tier1_feeds_succeeded", 0),
    )
    eu_tier1_feeds_succeeded = (
        raw_eu_ok if isinstance(raw_eu_ok, int) and not isinstance(raw_eu_ok, bool) else 0
    )
    if eu_tier1_feeds_succeeded == 0:
        blocking_reasons.append(
            GateFinding(
                code="eu_core_tier1_total_outage",
                severity="blocking",
                scope="pipeline",
                detail="All EU Core Tier 1 fuel feeds failed (eu_tier1_feeds_succeeded=0).",
            )
        )

    provider_statuses = _extract_provider_statuses_loose(fetch_data)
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
            blocking_reasons.append(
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

    for alert in _extract_alerts_loose(fetch_data):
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
            blocking_reasons.append(
                GateFinding(
                    code=code,
                    severity="blocking",
                    scope=resolved_iso2,
                    detail=detail,
                )
            )
        elif severity == "error":
            if code == "total_tier1_outage" or raw_scope.lower() == "pipeline":
                blocking_reasons.append(
                    GateFinding(
                        code=code,
                        severity="blocking",
                        scope=raw_scope,
                        detail=detail,
                    )
                )
            elif resolved_iso2 is not None and resolved_iso2 in VANILLA_36_ISO2S:
                blocking_reasons.append(
                    GateFinding(
                        code=code,
                        severity="blocking",
                        scope=resolved_iso2,
                        detail=detail,
                    )
                )
            elif upper_scope in CORE_CURRENCY_CODES:
                blocking_reasons.append(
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
    if core_runtime_fallback_count > max_core_fallbacks:
        blocking_reasons.append(
            GateFinding(
                code="core_fallback_threshold_exceeded",
                severity="blocking",
                scope="core_36",
                detail=(
                    f"Core-36 runtime fallbacks ({core_runtime_fallback_count}) exceeded "
                    f"maximum allowed ({max_core_fallbacks}): "
                    f"{', '.join(sorted_runtime_fallbacks)}."
                ),
            )
        )

    allow = len(blocking_reasons) == 0
    exit_code: Literal[0, 2] = GATE_EXIT_ALLOW if allow else GATE_EXIT_BLOCKED

    return AnomalyGateReport(
        allow=allow,
        exit_code=exit_code,
        max_core_fallbacks=max_core_fallbacks,
        core_runtime_fallback_count=core_runtime_fallback_count,
        core_runtime_fallback_iso2s=sorted_runtime_fallbacks,
        core_seeded_fallback_iso2s=sorted(core_seeded_fallbacks),
        eu_tier1_feeds_succeeded=eu_tier1_feeds_succeeded,
        validation_reports_checked=len(validation_reports),
        blocking_reasons=blocking_reasons,
        informational_warnings=informational_warnings,
    )


def evaluate_publish_anomaly_gate_from_paths(
    *,
    fetch_summary_path: Path,
    validation_report_paths: Sequence[Path],
    prices_lock_path: Path | None = None,
    release_summary_path: Path | None = None,
    max_core_fallbacks: int = DEFAULT_MAX_CORE_FALLBACKS,
) -> AnomalyGateReport:
    """Load gate inputs from filesystem paths and evaluate the publish anomaly gate."""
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
    )


def serialize_gate_report_bytes(report: AnomalyGateReport) -> bytes:
    """Serialize ``AnomalyGateReport`` to canonical UTF-8 no-BOM LF sorted JSON bytes."""
    payload: object = report.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")


def render_gate_report_text(report: AnomalyGateReport) -> str:
    """Render a deterministic human-readable text summary of ``AnomalyGateReport``."""
    verdict = "ALLOW" if report.allow else "BLOCKED"
    return f"Publish anomaly gate: {verdict} (exit_code={report.exit_code})\n"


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
