"""CLI commands for law registry validation and realism snapshot export/verification."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

from pydantic import ValidationError

from ets2_realism.baseline import (
    BaselineManifest,
    CountriesBaseline,
    LocalesBaseline,
)
from ets2_realism.cli._common import (
    _make_help_handler,
    _parse_iso_date_arg,
    _SubparsersRegistrar,
    add_json_arg,
    add_prices_lock_arg,
    add_registry_path_args,
)
from ets2_realism.normalize import PricesLockfile, load_prices_lockfile
from ets2_realism.paths import (
    DEFAULT_BASELINE_REL,
    DEFAULT_LAWS_REL,
    DEFAULT_MAPPINGS_REL,
)
from ets2_realism.registry import (
    Season,
    build_realism_snapshot,
    load_law_registry,
    verify_snapshot_file,
    write_realism_snapshot,
)


def _handle_registry_validate(args: argparse.Namespace) -> int:
    laws_dir = cast(Path | None, args.laws_dir)
    mappings_path = cast(Path | None, args.mappings)
    baseline_dir = cast(Path | None, args.baseline_dir)
    as_json = cast(bool, args.json)

    try:
        import ets2_realism.cli as cli_pkg

        resolved_laws_dir = cli_pkg.resolve_bundled_path(DEFAULT_LAWS_REL, explicit=laws_dir)
        resolved_mappings_path = cli_pkg.resolve_bundled_path(
            DEFAULT_MAPPINGS_REL, explicit=mappings_path
        )
        resolved_baseline_dir = cli_pkg.resolve_bundled_path(
            DEFAULT_BASELINE_REL, explicit=baseline_dir
        )
        issues = cli_pkg.validate_law_registry(
            resolved_laws_dir,
            resolved_mappings_path,
            resolved_baseline_dir,
        )
        country_count = 0
        if not issues:
            bundle = load_law_registry(resolved_laws_dir, resolved_mappings_path)
            country_count = len(bundle.laws_by_iso2)
    except (FileNotFoundError, OSError, ValueError, ValidationError) as exc:
        if as_json:
            payload_err: dict[str, object] = {
                "country_count": 0,
                "issue_count": 1,
                "issues": [str(exc)],
                "ok": False,
            }
            print(json.dumps(payload_err, indent=2, sort_keys=True, ensure_ascii=False))
            return 1
        print(f"error: registry validation failed: {exc}", file=sys.stderr)
        return 1

    if as_json:
        payload: dict[str, object] = {
            "country_count": country_count,
            "issue_count": len(issues),
            "issues": issues,
            "ok": not issues,
        }
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
        return 0 if not issues else 1

    if issues:
        for issue in issues:
            print(f"error: {issue}", file=sys.stderr)
        return 1

    print(f"Registry validation passed ({country_count} countries).")
    return 0


def _handle_registry_snapshot(args: argparse.Namespace) -> int:
    season = cast(Season, args.season)
    raw_date = cast(str | None, args.date)
    anchor_year = cast(int | None, args.anchor_year)
    laws_dir = cast(Path | None, args.laws_dir)
    mappings_path = cast(Path | None, args.mappings)
    baseline_dir = cast(Path | None, args.baseline_dir)
    prices_lock_path = cast(Path | None, args.prices_lock)
    out_path = cast(Path, args.out)

    try:
        override_date = _parse_iso_date_arg(raw_date)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    try:
        import ets2_realism.cli as cli_pkg

        resolved_laws_dir = cli_pkg.resolve_bundled_path(DEFAULT_LAWS_REL, explicit=laws_dir)
        resolved_mappings_path = cli_pkg.resolve_bundled_path(
            DEFAULT_MAPPINGS_REL, explicit=mappings_path
        )
        resolved_baseline_dir = cli_pkg.resolve_bundled_path(
            DEFAULT_BASELINE_REL, explicit=baseline_dir
        )
        registry = load_law_registry(resolved_laws_dir, resolved_mappings_path)
        bl_countries = CountriesBaseline.model_validate_json(
            (resolved_baseline_dir / "countries.json").read_text("utf-8")
        )
        bl_locales = LocalesBaseline.model_validate_json(
            (resolved_baseline_dir / "locales.json").read_text("utf-8")
        )
        manifest_path = resolved_baseline_dir / "manifest.json"
        if manifest_path.is_file():
            bl_manifest = BaselineManifest.model_validate_json(manifest_path.read_text("utf-8"))
            game_version = bl_manifest.game_version
        else:
            game_version = registry.mappings.baseline_game_version

        loaded_prices_lock: PricesLockfile | None = (
            load_prices_lockfile(prices_lock_path) if prices_lock_path is not None else None
        )

        snapshot = build_realism_snapshot(
            registry,
            bl_countries,
            bl_locales,
            season,
            anchor_year=anchor_year,
            override_date=override_date,
            baseline_game_version=game_version,
            prices_lock=loaded_prices_lock,
        )
        write_realism_snapshot(snapshot, out_path)
    except (FileNotFoundError, OSError, ValueError, ValidationError) as exc:
        print(f"error: snapshot export failed: {exc}", file=sys.stderr)
        return 1

    print(
        f"Wrote realism snapshot ({snapshot.edition}, {snapshot.anchor_date}, "
        f"{len(snapshot.countries)} countries) -> {out_path}"
    )
    return 0


def _handle_registry_snapshot_verify(args: argparse.Namespace) -> int:
    snapshot_path = cast(Path, args.snapshot_path)
    checksums_path = cast(Path | None, args.checksums)
    expected_edition = cast(Season | None, args.expected_edition)
    as_json = cast(bool, args.json)

    result = verify_snapshot_file(
        snapshot_path,
        checksums_path=checksums_path,
        expected_edition=expected_edition,
    )

    if as_json:
        payload: object = result.model_dump(mode="json")
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
        return 0 if result.ok else 1

    if not result.ok:
        for issue in result.issues:
            print(f"error: {issue}", file=sys.stderr)
        return 1

    checksum_note = "checksum verified" if result.checksum_verified else "no checksum manifest"
    print(
        f"Snapshot verification passed ({result.edition}, {result.anchor_date}, "
        f"{result.country_count} countries, {checksum_note}): {snapshot_path}"
    )
    return 0


def register_registry_parser(subparsers: _SubparsersRegistrar) -> None:
    """Register the ``registry`` subcommand group."""
    registry_parser = subparsers.add_parser(
        "registry",
        help="Validate and inspect canonical per-country realism law registries.",
    )
    registry_parser.set_defaults(handler=_make_help_handler(registry_parser))
    registry_subparsers = registry_parser.add_subparsers(
        dest="registry_command",
        metavar="SUBCOMMAND",
    )
    registry_validate = registry_subparsers.add_parser(
        "validate",
        help="Validate country law JSON files and mappings against the ETS2 baseline.",
    )
    add_registry_path_args(registry_validate)
    add_json_arg(registry_validate, "Print validation report as JSON.")
    registry_validate.set_defaults(handler=_handle_registry_validate)

    registry_snapshot = registry_subparsers.add_parser(
        "snapshot",
        help="Export a deterministic schema_version=1 realism-snapshot JSON file.",
    )
    registry_snapshot.add_argument(
        "--season",
        choices=("summer", "winter"),
        required=True,
        help="Seasonal edition to resolve (summer or winter).",
    )
    registry_snapshot.add_argument(
        "--date",
        type=str,
        default=None,
        help="Optional ISO YYYY-MM-DD override date for timezone resolution.",
    )
    registry_snapshot.add_argument(
        "--anchor-year",
        type=int,
        default=None,
        help="Anchor year when --date is omitted (default: current UTC year).",
    )
    add_registry_path_args(registry_snapshot)
    add_prices_lock_arg(
        registry_snapshot,
        help_text="Optional path to state/prices.lock.json to inject live/locked fuel prices.",
    )
    registry_snapshot.add_argument(
        "--out",
        type=Path,
        required=True,
        help="Output JSON file path for the generated realism snapshot.",
    )
    registry_snapshot.set_defaults(handler=_handle_registry_snapshot)

    registry_snapshot_verify = registry_subparsers.add_parser(
        "snapshot-verify",
        help="Verify a v1 realism snapshot file offline (schema, hygiene, and SHA256SUMS.txt).",
    )
    registry_snapshot_verify.add_argument(
        "snapshot_path",
        type=Path,
        help="Path to the realism-snapshot-{summer,winter}.json file to verify.",
    )
    registry_snapshot_verify.add_argument(
        "--checksums",
        type=Path,
        default=None,
        help=(
            "Optional path to SHA256SUMS.txt manifest (auto-checks sibling SHA256SUMS.txt "
            "next to snapshot_path when omitted)."
        ),
    )
    registry_snapshot_verify.add_argument(
        "--expected-edition",
        choices=("summer", "winter"),
        default=None,
        help="Optional expected seasonal edition (summer or winter).",
    )
    add_json_arg(registry_snapshot_verify, "Print SnapshotVerificationResult as JSON.")
    registry_snapshot_verify.set_defaults(handler=_handle_registry_snapshot_verify)


__all__ = ["register_registry_parser"]
