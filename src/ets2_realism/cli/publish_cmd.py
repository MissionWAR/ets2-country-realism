"""CLI commands for Phase A diff-gated release orchestration."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

from pydantic import ValidationError

from ets2_realism.cli._common import (
    _emit_text_output,
    _make_help_handler,
    _parse_iso_date_arg,
    _SubparsersRegistrar,
    add_author_arg,
    add_json_arg,
    add_prices_lock_arg,
    add_registry_path_args,
)
from ets2_realism.publish import (
    DEFAULT_MAX_CORE_FALLBACKS,
    GATE_EXIT_ERROR,
    PhaseAReleaseSummary,
    evaluate_publish_anomaly_gate_from_paths,
    load_fetch_summary_json,
    load_publish_receipt,
    render_fetch_step_summary_markdown,
    render_gate_report_text,
    render_publish_receipt_step_summary_markdown,
    render_release_github_outputs,
    render_release_pr_body_markdown,
    run_phase_a_release,
    serialize_gate_report_bytes,
)
from ets2_realism.registry import (
    RealismSnapshot,
    Season,
    load_realism_snapshot,
)


def _handle_publish_release(args: argparse.Namespace) -> int:
    state_path = cast(Path, args.state)
    prices_lock_path = cast(Path | None, args.prices_lock)
    out_dir = cast(Path, args.out_dir)
    changelogs_dir = cast(Path, args.changelogs_dir)
    laws_dir = cast(Path | None, args.laws_dir)
    mappings_path = cast(Path | None, args.mappings)
    baseline_dir = cast(Path | None, args.baseline_dir)
    icons_dir = cast(Path | None, args.icons_dir)
    raw_build_date = cast(str | None, args.build_date)
    author = cast(str, args.author)
    anchor_year = cast(int | None, args.anchor_year)
    write_state = cast(bool, args.write_state)
    force_run = cast(bool, args.force)
    previous_snapshots_dir = cast(Path | None, args.previous_snapshots_dir)
    as_json = cast(bool, args.json)

    try:
        parsed_build_date = _parse_iso_date_arg(raw_build_date, flag_name="--build-date")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    try:
        previous_snapshots: dict[Season, RealismSnapshot] | None = None
        if previous_snapshots_dir is not None:
            if not previous_snapshots_dir.is_dir():
                raise FileNotFoundError(
                    f"--previous-snapshots-dir does not exist or is not a directory: "
                    f"{previous_snapshots_dir}"
                )
            loaded_prev: dict[Season, RealismSnapshot] = {}
            for edition_name in ("summer", "winter"):
                snap_file = previous_snapshots_dir / f"realism-snapshot-{edition_name}.json"
                if snap_file.is_file():
                    loaded_prev[edition_name] = load_realism_snapshot(snap_file)
            if loaded_prev:
                previous_snapshots = loaded_prev

        summary = run_phase_a_release(
            state_path=state_path,
            prices_lock_path=prices_lock_path,
            out_dir=out_dir,
            changelogs_dir=changelogs_dir,
            laws_dir=laws_dir,
            mappings_path=mappings_path,
            baseline_dir=baseline_dir,
            icons_dir=icons_dir,
            build_date=parsed_build_date,
            author=author,
            anchor_year=anchor_year,
            write_state=write_state,
            force_run=force_run,
            previous_snapshots=previous_snapshots,
        )
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: Phase A release failed: {exc}", file=sys.stderr)
        return 1

    if as_json:
        payload: object = summary.model_dump(mode="json")
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
        return 0

    changed_label = ", ".join(summary.changed_editions) if summary.changed_editions else "none"
    print(
        f"Phase A release complete ({summary.build_date}): "
        f"any_changed={str(summary.any_changed).lower()}, "
        f"snapshots_changed={str(summary.snapshots_changed).lower()}, "
        f"changed_editions=[{changed_label}], "
        f"force_run={str(summary.force_run).lower()}"
    )
    for edition in ("summer", "winter"):
        res = summary.editions[edition]
        status = "CHANGED" if res.changed else "NO-OP"
        print(
            f"  {edition}: {status} version={res.package_version} "
            f"payload_sha256={res.payload_sha256[:12]}... "
            f"snapshot_sha256={res.snapshot_sha256[:12]}..."
        )
    return 0


def _handle_publish_format_summary(args: argparse.Namespace) -> int:
    mode = cast(str, args.mode)
    fetch_summary_path = cast(Path, args.fetch_summary)
    release_summary_path = cast(Path, args.release_summary)
    receipt_path = cast(Path, args.receipt)
    out_path = cast(Path | None, args.out)
    append = cast(bool, args.append)

    if append and out_path is None:
        print("error: --append requires --out", file=sys.stderr)
        return 1

    try:
        if mode == "step-summary":
            fetch_data = load_fetch_summary_json(fetch_summary_path)
            rendered = render_fetch_step_summary_markdown(fetch_data)
        elif mode == "pr-body":
            if not fetch_summary_path.exists() and not fetch_summary_path.is_symlink():
                rendered = render_release_pr_body_markdown(None)
            else:
                fetch_data = load_fetch_summary_json(fetch_summary_path)
                rendered = render_release_pr_body_markdown(fetch_data)
        elif mode == "github-output":
            summary = PhaseAReleaseSummary.model_validate_json(
                release_summary_path.read_text("utf-8")
            )
            rendered = render_release_github_outputs(summary)
        elif mode == "receipt-summary":
            receipt = load_publish_receipt(receipt_path)
            rendered = render_publish_receipt_step_summary_markdown(receipt)
        else:
            raise ValueError(f"Unsupported publish format-summary mode: {mode!r}")

        _emit_text_output(rendered, out_path=out_path, append=append)
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: publish format-summary failed: {exc}", file=sys.stderr)
        return 1

    return 0


def _handle_publish_gate(args: argparse.Namespace) -> int:
    fetch_summary_path = cast(Path, args.fetch_summary)
    validation_report_paths = cast(list[Path] | None, args.validation_report) or []
    prices_lock_path = cast(Path | None, args.prices_lock)
    release_summary_path = cast(Path | None, args.release_summary)
    max_core_fallbacks = cast(int, args.max_core_fallbacks)
    out_path = cast(Path | None, args.out)
    as_json = cast(bool, args.json)

    try:
        report = evaluate_publish_anomaly_gate_from_paths(
            fetch_summary_path=fetch_summary_path,
            validation_report_paths=validation_report_paths,
            prices_lock_path=prices_lock_path,
            release_summary_path=release_summary_path,
            max_core_fallbacks=max_core_fallbacks,
        )
        if as_json:
            rendered = serialize_gate_report_bytes(report).decode("utf-8")
        else:
            rendered = render_gate_report_text(report)
        _emit_text_output(rendered, out_path=out_path, append=False)
    except (OSError, ValueError, ValidationError) as exc:
        print(f"error: publish gate failed: {exc}", file=sys.stderr)
        return GATE_EXIT_ERROR

    return report.exit_code


def register_publish_parser(subparsers: _SubparsersRegistrar) -> None:
    """Register the ``publish`` subcommand group."""
    publish_parser = subparsers.add_parser(
        "publish",
        help="Run Phase A diff-gated release orchestration and changelog generation.",
    )
    publish_parser.set_defaults(handler=_make_help_handler(publish_parser))
    publish_subparsers = publish_parser.add_subparsers(
        dest="publish_command",
        metavar="SUBCOMMAND",
    )

    publish_release = publish_subparsers.add_parser(
        "release",
        help="Build, offline-validate, diff-gate, and emit Phase A seasonal Core releases.",
    )
    publish_release.add_argument(
        "--state",
        type=Path,
        default=Path("state/published.json"),
        help="Path to the v1 published release ledger (default: state/published.json).",
    )
    add_prices_lock_arg(
        publish_release,
        help_text="Path to canonical state/prices.lock.json lockfile (default: bundled).",
    )
    publish_release.add_argument(
        "--out-dir",
        type=Path,
        default=Path("dist"),
        help="Output directory for workshop/, local/, snapshots/, and release_summary.json.",
    )
    publish_release.add_argument(
        "--changelogs-dir",
        type=Path,
        default=Path("."),
        help="Output directory for CHANGELOG_SUMMER.md and CHANGELOG_WINTER.md (default: .).",
    )
    add_registry_path_args(publish_release)
    publish_release.add_argument(
        "--icons-dir",
        type=Path,
        default=None,
        help="Directory containing checked-in summer.jpg and winter.jpg icons (default: bundled).",
    )
    publish_release.add_argument(
        "--build-date",
        type=str,
        default=None,
        help="Optional ISO YYYY-MM-DD date used for ISO-week package_version resolution.",
    )
    add_author_arg(publish_release)
    publish_release.add_argument(
        "--anchor-year",
        type=int,
        default=None,
        help="Anchor year for seasonal DST resolution (default: build date year).",
    )
    publish_release.add_argument(
        "--write-state",
        action="store_true",
        help="Update --state published ledger file when one or more editions changed.",
    )
    publish_release.add_argument(
        "--force",
        action="store_true",
        help="Emit validated changelogs and artifacts even when canonical hashes are unchanged.",
    )
    publish_release.add_argument(
        "--previous-snapshots-dir",
        type=Path,
        default=None,
        help=(
            "Optional directory containing previous realism-snapshot-{summer,winter}.json "
            "files for structured changelog diffing."
        ),
    )
    add_json_arg(publish_release, "Print PhaseAReleaseSummary as JSON.")
    publish_release.set_defaults(handler=_handle_publish_release)

    publish_format_summary = publish_subparsers.add_parser(
        "format-summary",
        help="Format sanitized GitHub Actions step summary, PR body, or GITHUB_OUTPUT lines.",
    )
    publish_format_summary.add_argument(
        "--mode",
        choices=("step-summary", "pr-body", "github-output", "receipt-summary"),
        required=True,
        help="Output mode: step-summary, pr-body, github-output, or receipt-summary.",
    )
    publish_format_summary.add_argument(
        "--fetch-summary",
        type=Path,
        default=Path("dist/fetch_summary.json"),
        help="Path to dist/fetch_summary.json (default: dist/fetch_summary.json).",
    )
    publish_format_summary.add_argument(
        "--release-summary",
        type=Path,
        default=Path("dist/release_summary.json"),
        help="Path to dist/release_summary.json (default: dist/release_summary.json).",
    )
    publish_format_summary.add_argument(
        "--receipt",
        type=Path,
        default=Path("dist/receipts/workshop-spike-receipt.json"),
        help=(
            "Path to SteamCmdPublishReceipt JSON for --mode receipt-summary "
            "(default: dist/receipts/workshop-spike-receipt.json)."
        ),
    )
    publish_format_summary.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional output file path (writes to stdout when omitted).",
    )
    publish_format_summary.add_argument(
        "--append",
        action="store_true",
        help="Append to --out preserving file inode (requires --out).",
    )
    publish_format_summary.set_defaults(handler=_handle_publish_format_summary)

    publish_gate = publish_subparsers.add_parser(
        "gate",
        help=(
            "Evaluate Core-vs-Extended fetch anomalies and Offline SCS Validator reports "
            "(exit 0=allow, 2=blocked, 1=error)."
        ),
    )
    publish_gate.add_argument(
        "--fetch-summary",
        type=Path,
        default=Path("dist/fetch_summary.json"),
        help="Path to dist/fetch_summary.json (default: dist/fetch_summary.json).",
    )
    publish_gate.add_argument(
        "--validation-report",
        type=Path,
        action="append",
        default=None,
        help="Repeatable path to Offline SCS ValidationReport JSON file.",
    )
    add_prices_lock_arg(
        publish_gate,
        help_text="Optional path to state/prices.lock.json for Core-36 fallback calibration.",
    )
    publish_gate.add_argument(
        "--release-summary",
        type=Path,
        default=None,
        help="Optional path to dist/release_summary.json for validation_ok cross-checking.",
    )
    publish_gate.add_argument(
        "--max-core-fallbacks",
        type=int,
        default=DEFAULT_MAX_CORE_FALLBACKS,
        help=(
            "Maximum allowed live Core-36 runtime fallbacks before blocking "
            f"(default: {DEFAULT_MAX_CORE_FALLBACKS})."
        ),
    )
    publish_gate.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional atomic output file path (writes to stdout when omitted).",
    )
    add_json_arg(publish_gate, "Emit AnomalyGateReport as deterministic sorted JSON.")
    publish_gate.set_defaults(handler=_handle_publish_gate)


__all__ = ["register_publish_parser"]
