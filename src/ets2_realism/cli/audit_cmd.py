"""Quarantined CLI commands for OSM speed-limit drift audit and license-taint checks.

This module is the SOLE module in the repository outside ``src/ets2_realism/audit/``
permitted to import ``ets2_realism.audit``.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import cast

from pydantic import ValidationError

from ets2_realism.audit import (
    DEFAULT_GITHUB_ISSUE_MAX_CHARS,
    DEFAULT_WESTNORDOST_RULES_URL,
    OsmSpeedAuditReport,
    render_osm_audit_github_outputs,
    render_osm_audit_issue_body,
    render_osm_audit_step_summary_markdown,
    render_osm_speed_drift_markdown,
    run_osm_speed_audit,
    scan_repo_and_artifacts_for_taint,
    serialize_audit_report_bytes,
)
from ets2_realism.cli._common import (
    _emit_text_output,
    _make_help_handler,
    _SubparsersRegistrar,
    _write_bytes_atomic,
    add_json_arg,
    add_registry_path_args,
)
from ets2_realism.fetch import DEFAULT_TIMEOUT_SECONDS, HttpFetchError, redact_url_secrets
from ets2_realism.paths import DEFAULT_ALLOWLIST_REL
from ets2_realism.vfs import ProtectedPayloadError, UnsupportedCompressionError


def _handle_audit_osm_speeds(args: argparse.Namespace) -> int:
    iso2_raw = cast(str | None, args.iso2)
    include_overpass = cast(bool, args.overpass)
    include_taginfo = cast(bool, args.taginfo)
    rules_url = cast(str, args.rules_url)
    rules_file = cast(Path | None, args.rules_file)
    allowlist_path = cast(Path | None, args.allowlist)
    laws_dir = cast(Path | None, args.laws_dir)
    mappings_path = cast(Path | None, args.mappings)
    out_md = cast(Path | None, args.out_md)
    out_json = cast(Path | None, args.out_json)
    timeout = cast(float, args.timeout)
    fail_on_drift = cast(bool, args.fail_on_drift)
    as_json = cast(bool, args.json)

    if not math.isfinite(timeout) or timeout <= 0.0:
        print(f"error: --timeout must be finite and > 0, got {timeout!r}", file=sys.stderr)
        return 1

    iso2_filter: list[str] | None = None
    if iso2_raw is not None and iso2_raw.strip():
        iso2_filter = [part.strip().upper() for part in iso2_raw.split(",") if part.strip()]

    try:
        import ets2_realism.cli as cli_pkg

        resolved_allowlist = cli_pkg.resolve_bundled_path(
            DEFAULT_ALLOWLIST_REL,
            explicit=allowlist_path,
        )
        report = run_osm_speed_audit(
            laws_dir=laws_dir,
            mappings_path=mappings_path,
            allowlist_path=resolved_allowlist,
            rules_file=rules_file,
            rules_url=rules_url,
            iso2_filter=iso2_filter,
            include_overpass=include_overpass,
            include_taginfo=include_taginfo,
            timeout=timeout,
        )
        if out_md is not None:
            md_text = render_osm_speed_drift_markdown(report)
            _write_bytes_atomic(out_md, md_text.encode("utf-8"))
        if out_json is not None:
            _write_bytes_atomic(out_json, serialize_audit_report_bytes(report))
    except (OSError, ValueError, ValidationError, HttpFetchError) as exc:
        print(f"error: audit osm-speeds failed: {redact_url_secrets(str(exc))}", file=sys.stderr)
        return 1

    if as_json:
        payload: object = report.model_dump(mode="json")
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        print(
            f"OSM speed audit: checked={report.countries_checked}, "
            f"matched={report.countries_matched_in_osm}, "
            f"unacknowledged_drift={report.unacknowledged_drift_count}, "
            f"acknowledged={report.acknowledged_difference_count}"
        )

    if fail_on_drift and report.unacknowledged_drift_count > 0:
        return 1
    return 0


def _handle_audit_taint(args: argparse.Namespace) -> int:
    repo_root = cast(Path, args.repo_root)
    snapshots = cast(list[Path] | None, args.snapshot) or []
    packages = cast(list[Path] | None, args.package) or []
    as_json = cast(bool, args.json)

    try:
        report = scan_repo_and_artifacts_for_taint(
            repo_root,
            snapshot_paths=snapshots,
            package_paths=packages,
        )
    except (
        OSError,
        ValueError,
        ValidationError,
        ProtectedPayloadError,
        UnsupportedCompressionError,
    ) as exc:
        print(f"error: audit taint failed: {exc}", file=sys.stderr)
        return 1

    if as_json:
        payload: object = report.model_dump(mode="json")
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        status = "PASSED" if report.ok else "FAILED"
        print(
            f"License taint scan {status}: files_scanned={report.files_scanned}, "
            f"snapshots={report.snapshots_scanned}, packages={report.packages_scanned}, "
            f"violations={report.violation_count}"
        )
        for violation in report.violations:
            print(
                f"error: [{violation.marker}] {violation.path}:{violation.line_number}: "
                f"{violation.excerpt}",
                file=sys.stderr,
            )
    return 0 if report.ok else 1


def _handle_audit_format_summary(args: argparse.Namespace) -> int:
    mode = cast(str, args.mode)
    report_json_path = cast(Path, args.report_json)
    report_md_path = cast(Path, args.report_md)
    max_chars = cast(int, args.max_chars)
    artifact_name = cast(str, args.artifact_name)
    top_n = cast(int, args.top_n)
    out_path = cast(Path | None, args.out)
    append = cast(bool, args.append)

    if append and out_path is None:
        print("error: --append requires --out", file=sys.stderr)
        return 1
    if isinstance(max_chars, bool) or max_chars <= 0:
        print(f"error: --max-chars must be > 0, got {max_chars!r}", file=sys.stderr)
        return 1
    if isinstance(top_n, bool) or top_n < 0:
        print(f"error: --top-n must be >= 0, got {top_n!r}", file=sys.stderr)
        return 1

    try:
        if mode == "step-summary":
            report = OsmSpeedAuditReport.model_validate_json(
                report_json_path.read_text(encoding="utf-8")
            )
            rendered = render_osm_audit_step_summary_markdown(report, top_n=top_n)
        elif mode == "github-output":
            report = OsmSpeedAuditReport.model_validate_json(
                report_json_path.read_text(encoding="utf-8")
            )
            rendered = render_osm_audit_github_outputs(report)
        elif mode == "issue-body":
            markdown_text = report_md_path.read_text(encoding="utf-8")
            rendered = render_osm_audit_issue_body(
                markdown_text,
                max_chars=max_chars,
                artifact_name=artifact_name,
            )
        else:
            raise ValueError(f"Unsupported format-summary mode: {mode!r}")

        _emit_text_output(rendered, out_path=out_path, append=append)
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: audit format-summary failed: {exc}", file=sys.stderr)
        return 1

    return 0


def register_audit_parser(subparsers: _SubparsersRegistrar) -> None:
    """Register the quarantined ``audit`` subcommand group."""
    audit_parser = subparsers.add_parser(
        "audit",
        help="Quarantined internal OSM speed-limit drift audit and CC BY 4.0 license-taint checks.",
    )
    audit_parser.set_defaults(handler=_make_help_handler(audit_parser))
    audit_subparsers = audit_parser.add_subparsers(
        dest="audit_command",
        metavar="SUBCOMMAND",
    )

    audit_osm_parser = audit_subparsers.add_parser(
        "osm-speeds",
        help="Compare data/laws/ statutory limits against westnordost/osm-legal-default-speeds.",
    )
    audit_osm_parser.add_argument(
        "--iso2",
        type=str,
        default=None,
        help="Optional comma-separated ISO-2 country codes to audit (default: all countries).",
    )
    audit_osm_parser.add_argument(
        "--overpass",
        action="store_true",
        help="Opt-in Overpass tags-only spot-checks (requires <= 10 selected ISO-2 codes).",
    )
    audit_osm_parser.add_argument(
        "--taginfo",
        action="store_true",
        help="Opt-in Taginfo API v4 global maxspeed value distributions.",
    )
    audit_osm_parser.add_argument(
        "--rules-url",
        type=str,
        default=DEFAULT_WESTNORDOST_RULES_URL,
        help=(
            "HTTPS URL to westnordost legal_default_speeds.json "
            f"(default: {DEFAULT_WESTNORDOST_RULES_URL})."
        ),
    )
    audit_osm_parser.add_argument(
        "--rules-file",
        type=Path,
        default=None,
        help="Optional local path to westnordost legal_default_speeds.json (offline mode).",
    )
    audit_osm_parser.add_argument(
        "--allowlist",
        type=Path,
        default=None,
        help="Clean-room statutory deviation allowlist JSON (default: bundled).",
    )
    add_registry_path_args(audit_osm_parser, include_baseline=False)
    audit_osm_parser.add_argument(
        "--out-md",
        type=Path,
        default=None,
        help="Optional output path for sanitized Markdown drift report.",
    )
    audit_osm_parser.add_argument(
        "--out-json",
        type=Path,
        default=None,
        help="Optional output path for deterministic sorted JSON drift report.",
    )
    audit_osm_parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT_SECONDS,
        help=f"HTTP timeout in seconds (default: {DEFAULT_TIMEOUT_SECONDS}).",
    )
    audit_osm_parser.add_argument(
        "--fail-on-drift",
        action="store_true",
        help="Exit non-zero if unacknowledged speed-limit drift is detected.",
    )
    add_json_arg(
        audit_osm_parser,
        "Print OsmSpeedAuditReport as deterministic sorted JSON.",
    )
    audit_osm_parser.set_defaults(handler=_handle_audit_osm_speeds)

    audit_taint_parser = audit_subparsers.add_parser(
        "taint",
        help="Scan data/, state/, snapshots, and packages for forbidden license/source markers.",
    )
    audit_taint_parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path("."),
        help="Repository root directory to scan (default: current directory).",
    )
    audit_taint_parser.add_argument(
        "--snapshot",
        action="append",
        type=Path,
        default=None,
        help="Repeatable realism-snapshot-*.json path to include in taint scan.",
    )
    audit_taint_parser.add_argument(
        "--package",
        action="append",
        type=Path,
        default=None,
        help="Repeatable unpacked Workshop dir or .zip/.scs package path to scan.",
    )
    add_json_arg(
        audit_taint_parser,
        "Print TaintScanReport as deterministic sorted JSON.",
    )
    audit_taint_parser.set_defaults(handler=_handle_audit_taint)

    audit_format_summary = audit_subparsers.add_parser(
        "format-summary",
        help=(
            "Format sanitized GitHub Actions step summary, truncated issue body, or "
            "GITHUB_OUTPUT lines for OSM speed-limit drift audits."
        ),
    )
    audit_format_summary.add_argument(
        "--mode",
        choices=("step-summary", "issue-body", "github-output"),
        required=True,
        help="Workflow summary output format to render.",
    )
    audit_format_summary.add_argument(
        "--report-json",
        type=Path,
        default=Path("dist/audit/osm_speed_drift_report.json"),
        help=(
            "Path to OsmSpeedAuditReport JSON (default: dist/audit/osm_speed_drift_report.json)."
        ),
    )
    audit_format_summary.add_argument(
        "--report-md",
        type=Path,
        default=Path("dist/audit/osm_speed_drift_report.md"),
        help=("Path to OSM audit Markdown report (default: dist/audit/osm_speed_drift_report.md)."),
    )
    audit_format_summary.add_argument(
        "--max-chars",
        type=int,
        default=DEFAULT_GITHUB_ISSUE_MAX_CHARS,
        help=(
            "Maximum character count for issue-body truncation "
            f"(default: {DEFAULT_GITHUB_ISSUE_MAX_CHARS})."
        ),
    )
    audit_format_summary.add_argument(
        "--artifact-name",
        type=str,
        default="osm-speed-drift-report",
        help="Workflow artifact name referenced in truncation footer.",
    )
    audit_format_summary.add_argument(
        "--top-n",
        type=int,
        default=30,
        help="Maximum number of unacknowledged drift items in step-summary (default: 30).",
    )
    audit_format_summary.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional output path (defaults to stdout).",
    )
    audit_format_summary.add_argument(
        "--append",
        action="store_true",
        help="Append UTF-8 LF output in place (requires --out; preserves file inode).",
    )
    audit_format_summary.set_defaults(handler=_handle_audit_format_summary)


__all__ = ["register_audit_parser"]
