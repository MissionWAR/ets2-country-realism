"""Sanitized GitHub Actions workflow summary, output, and issue-body renderers for OSM audit."""

from __future__ import annotations

from typing import Final

from ets2_realism.audit.models import OsmSpeedAuditReport
from ets2_realism.audit.osm_speeds import (
    DEFAULT_GITHUB_ISSUE_MAX_CHARS,
    _sanitize_markdown_inline,  # pyright: ignore[reportPrivateUsage]
    truncate_markdown_for_github_issue,
)

_MAX_ISO2_LEN: Final[int] = 8
_MAX_VEHICLE_LEN: Final[int] = 16
_MAX_LANE_LEN: Final[int] = 24
_MAX_FIELD_LEN: Final[int] = 24
_MAX_VALUE_LEN: Final[int] = 16
_MAX_ARTIFACT_NAME_LEN: Final[int] = 128


def _format_github_output_line(key: str, value: str) -> str:
    """Format one single-line ``GITHUB_OUTPUT`` entry, rejecting CR/LF or invalid keys."""
    if not key or "=" in key or "\n" in key or "\r" in key:
        raise ValueError(f"Invalid GITHUB_OUTPUT key: {key!r}")
    if "\n" in value or "\r" in value:
        raise ValueError(f"GITHUB_OUTPUT value for {key!r} must be single-line: {value!r}")
    return f"{key}={value}"


def render_osm_audit_github_outputs(report: OsmSpeedAuditReport) -> str:
    """Render canonical 2-key ``GITHUB_OUTPUT`` lines for ``OsmSpeedAuditReport``."""
    pairs: tuple[tuple[str, str], ...] = (
        ("unacknowledged_drift_count", str(report.unacknowledged_drift_count)),
        ("acknowledged_difference_count", str(report.acknowledged_difference_count)),
    )
    lines = [_format_github_output_line(key, value) for key, value in pairs]
    return "\n".join(lines) + "\n"


def render_osm_audit_step_summary_markdown(
    report: OsmSpeedAuditReport,
    *,
    top_n: int = 30,
) -> str:
    """Render the monthly OSM speed-limit drift audit step-summary Markdown."""
    if isinstance(top_n, bool) or top_n < 0:
        raise ValueError(f"top_n must be >= 0, got {top_n!r}")

    lines: list[str] = [
        "### Monthly OSM Speed-Limit Drift Audit Summary",
        "",
        f"- **Countries Checked / Matched:** `{report.countries_checked}` / "
        f"`{report.countries_matched_in_osm}`",
        f"- **Unacknowledged Drift Findings:** `{report.unacknowledged_drift_count}`",
        f"- **Acknowledged Statutory Differences:** `{report.acknowledged_difference_count}`",
    ]
    if report.unacknowledged_drifts and top_n > 0:
        lines.extend(
            [
                "",
                "#### Top Unacknowledged Drift Items (verify against official statutes)",
            ]
        )
        for item in report.unacknowledged_drifts[:top_n]:
            iso2 = _sanitize_markdown_inline(str(item.iso2), max_len=_MAX_ISO2_LEN)
            vehicle = _sanitize_markdown_inline(str(item.vehicle_class), max_len=_MAX_VEHICLE_LEN)
            lane = _sanitize_markdown_inline(str(item.lane_speed_class), max_len=_MAX_LANE_LEN)
            field = _sanitize_markdown_inline(str(item.field), max_len=_MAX_FIELD_LEN)
            law_val = _sanitize_markdown_inline(str(item.law_value), max_len=_MAX_VALUE_LEN)
            osm_val = _sanitize_markdown_inline(str(item.osm_value), max_len=_MAX_VALUE_LEN)
            lines.append(
                f"- `{iso2}` `{vehicle}`.`{lane}`.`{field}`: law=`{law_val}` vs osm=`{osm_val}`"
            )
    return "\n".join(lines) + "\n"


def render_osm_audit_issue_body(
    markdown_text: str,
    *,
    max_chars: int = DEFAULT_GITHUB_ISSUE_MAX_CHARS,
    artifact_name: str = "osm-speed-drift-report",
) -> str:
    """Normalize line endings and truncate an OSM audit Markdown report for a GitHub Issue."""
    if isinstance(max_chars, bool) or max_chars <= 0:
        raise ValueError(f"max_chars must be > 0, got {max_chars!r}")

    normalized = markdown_text.replace("\r\n", "\n").replace("\r", "\n")
    if not normalized.endswith("\n"):
        normalized = f"{normalized}\n"
    safe_artifact_name = (
        _sanitize_markdown_inline(artifact_name, max_len=_MAX_ARTIFACT_NAME_LEN)
        or "osm-speed-drift-report"
    )
    truncated = truncate_markdown_for_github_issue(
        normalized,
        max_chars=max_chars,
        artifact_name=safe_artifact_name,
    )
    if not truncated.endswith("\n"):
        return f"{truncated[: max_chars - 1]}\n"
    return truncated


__all__ = [
    "render_osm_audit_github_outputs",
    "render_osm_audit_issue_body",
    "render_osm_audit_step_summary_markdown",
]
