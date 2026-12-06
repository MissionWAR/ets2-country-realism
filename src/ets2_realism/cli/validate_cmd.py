"""CLI commands for Offline SCS Workshop and local ZIP package validation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

from pydantic import ValidationError

from ets2_realism.cli._common import (
    _make_help_handler,
    _SubparsersRegistrar,
    add_baseline_dir_arg,
    add_json_arg,
)
from ets2_realism.paths import DEFAULT_BASELINE_REL
from ets2_realism.validate import (
    PackageProfile,
    ValidationReport,
    validate_local_zip,
    validate_workshop_package,
)


def _emit_validation_report(report: ValidationReport, *, as_json: bool) -> int:
    if as_json:
        payload: object = report.model_dump(mode="json")
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
        return 0 if report.ok else 1

    if report.ok:
        print(f"Validation passed ({report.mode}): {report.target} (0 errors, 0 warnings).")
        return 0

    for issue in report.issues:
        loc = f" [{issue.path}]" if issue.path else ""
        print(f"{issue.severity.upper()} {issue.code}{loc}: {issue.detail}", file=sys.stderr)
    return 1


def _handle_validate_workshop(args: argparse.Namespace) -> int:
    target = cast(Path, args.target)
    baseline_dir = cast(Path | None, args.baseline_dir)
    profile = cast(PackageProfile, args.profile)
    as_json = cast(bool, args.json)
    try:
        import ets2_realism.cli as cli_pkg

        resolved_baseline_dir = cli_pkg.resolve_bundled_path(
            DEFAULT_BASELINE_REL, explicit=baseline_dir
        )
        report = validate_workshop_package(
            target,
            baseline_dir=resolved_baseline_dir,
            profile=profile,
        )
    except (FileNotFoundError, OSError, ValueError, ValidationError) as exc:
        print(f"error: workshop validation failed: {exc}", file=sys.stderr)
        return 1
    return _emit_validation_report(report, as_json=as_json)


def _handle_validate_local(args: argparse.Namespace) -> int:
    target = cast(Path, args.target)
    baseline_dir = cast(Path | None, args.baseline_dir)
    profile = cast(PackageProfile, args.profile)
    as_json = cast(bool, args.json)
    try:
        import ets2_realism.cli as cli_pkg

        resolved_baseline_dir = cli_pkg.resolve_bundled_path(
            DEFAULT_BASELINE_REL, explicit=baseline_dir
        )
        report = validate_local_zip(target, baseline_dir=resolved_baseline_dir, profile=profile)
    except (FileNotFoundError, OSError, ValueError, ValidationError) as exc:
        print(f"error: local ZIP validation failed: {exc}", file=sys.stderr)
        return 1
    return _emit_validation_report(report, as_json=as_json)


def register_validate_parser(subparsers: _SubparsersRegistrar) -> None:
    """Register the ``validate`` subcommand group."""
    validate_parser = subparsers.add_parser(
        "validate",
        help="Run the Offline SCS Workshop Validator and 1.62 realism invariant checks.",
    )
    validate_parser.set_defaults(handler=_make_help_handler(validate_parser))
    validate_subparsers = validate_parser.add_subparsers(
        dest="validate_command",
        metavar="SUBCOMMAND",
    )

    validate_workshop = validate_subparsers.add_parser(
        "workshop",
        help="Validate an unpacked Steam Workshop directory root (versions.sii + universal/).",
    )
    validate_workshop.add_argument(
        "target",
        type=Path,
        help="Path to the staged Workshop root directory.",
    )
    add_baseline_dir_arg(validate_workshop)
    validate_workshop.add_argument(
        "--profile",
        choices=("core", "promods", "combo"),
        default="core",
        help="Validation profile: core (default), promods, or combo.",
    )
    add_json_arg(validate_workshop, "Print validation report as JSON.")
    validate_workshop.set_defaults(handler=_handle_validate_workshop)

    validate_local = validate_subparsers.add_parser(
        "local",
        help="Validate a standalone local playtest .zip package.",
    )
    validate_local.add_argument(
        "target",
        type=Path,
        help="Path to the standalone local .zip archive.",
    )
    add_baseline_dir_arg(validate_local)
    validate_local.add_argument(
        "--profile",
        choices=("core", "promods", "combo"),
        default="core",
        help="Validation profile: core (default), promods, or combo.",
    )
    add_json_arg(validate_local, "Print validation report as JSON.")
    validate_local.set_defaults(handler=_handle_validate_local)


__all__ = ["register_validate_parser"]
