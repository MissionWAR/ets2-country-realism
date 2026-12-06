"""CLI commands for icon generation and Core/ProMods package building."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

from pydantic import ValidationError

from ets2_realism.cli._common import (
    _make_help_handler,
    _parse_iso_date_arg,
    _SubparsersRegistrar,
    add_author_arg,
    add_baseline_dir_arg,
    add_json_arg,
    add_prices_lock_arg,
    add_registry_path_args,
)
from ets2_realism.merge import build_promods_editions
from ets2_realism.package import (
    build_core_editions,
    generate_all_icons,
    generate_promods_icons,
)
from ets2_realism.registry import Season
from ets2_realism.vfs import (
    ProtectedPayloadError,
    UnsupportedCompressionError,
)


def _handle_package_icons(args: argparse.Namespace) -> int:
    out_dir = cast(Path, args.out_dir)
    try:
        written_core = generate_all_icons(out_dir)
        written_promods = generate_promods_icons(out_dir)
    except (OSError, ValueError) as exc:
        print(f"error: icon generation failed: {exc}", file=sys.stderr)
        return 1

    for edition in ("summer", "winter"):
        path = written_core[edition]
        print(f"Generated {edition} icon ({path.stat().st_size} bytes) -> {path}")
    for edition in ("summer", "winter"):
        pm_path = written_promods[edition]
        print(f"Generated promods_{edition} icon ({pm_path.stat().st_size} bytes) -> {pm_path}")
    return 0


def _handle_package_promods_icons(args: argparse.Namespace) -> int:
    out_dir = cast(Path, args.out_dir)
    try:
        written = generate_promods_icons(out_dir)
    except (OSError, ValueError) as exc:
        print(f"error: ProMods icon generation failed: {exc}", file=sys.stderr)
        return 1

    for edition in ("summer", "winter"):
        path = written[edition]
        print(f"Generated promods_{edition} icon ({path.stat().st_size} bytes) -> {path}")
    return 0


def _handle_package_promods(args: argparse.Namespace) -> int:
    edition_choice = cast(str, args.edition)
    mod_dir = cast(Path | None, args.mod_dir)
    game_dir = cast(Path | None, args.game_dir)
    out_dir = cast(Path, args.out_dir)
    snapshot_path = cast(Path | None, args.snapshot)
    checksums_path = cast(Path | None, args.checksums)
    require_all_packs = cast(bool, args.require_all_packs)
    eu_def = cast(Path | None, args.promods_eu)
    eu_assets = cast(Path | None, args.promods_eu_assets)
    me_def = cast(Path | None, args.promods_me)
    me_assets = cast(Path | None, args.promods_me_assets)
    ma_def = cast(Path | None, args.promods_ma)
    ma_assets = cast(Path | None, args.promods_ma_assets)
    tgs_def = cast(Path | None, args.promods_tgs)
    tgs_assets = cast(Path | None, args.promods_tgs_assets)
    laws_dir = cast(Path | None, args.laws_dir)
    mappings_path = cast(Path | None, args.mappings)
    aliases_path = cast(Path | None, args.aliases)
    baseline_dir = cast(Path | None, args.baseline_dir)
    icons_dir = cast(Path | None, args.icons_dir)
    prices_lock_path = cast(Path | None, args.prices_lock)
    package_version = cast(str | None, args.package_version)
    author = cast(str, args.author)
    anchor_year = cast(int | None, args.anchor_year)
    as_json = cast(bool, args.json)

    editions: tuple[Season, ...] = (
        ("summer", "winter")
        if edition_choice == "all"
        else ("summer",)
        if edition_choice == "summer"
        else ("winter",)
    )

    try:
        reports = build_promods_editions(
            out_dir,
            editions=editions,
            mod_dir=mod_dir,
            game_dir=game_dir,
            snapshot_path=snapshot_path,
            checksums_path=checksums_path,
            require_all_packs=require_all_packs,
            eu_def=eu_def,
            eu_assets=eu_assets,
            me_def=me_def,
            me_assets=me_assets,
            ma_def=ma_def,
            ma_assets=ma_assets,
            tgs_def=tgs_def,
            tgs_assets=tgs_assets,
            laws_dir=laws_dir,
            mappings_path=mappings_path,
            aliases_path=aliases_path,
            baseline_dir=baseline_dir,
            icons_dir=icons_dir,
            prices_lock_path=prices_lock_path,
            package_version=package_version,
            author=author,
            anchor_year=anchor_year,
        )
    except (
        FileNotFoundError,
        OSError,
        ValueError,
        ValidationError,
        ProtectedPayloadError,
        UnsupportedCompressionError,
    ) as exc:
        print(f"error: ProMods companion build failed: {exc}", file=sys.stderr)
        return 1

    if as_json:
        payload: object = {
            edition: reports[edition].model_dump(mode="json") for edition in editions
        }
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
        return 0

    for edition in editions:
        rep = reports[edition]
        print(
            f"Built {rep.edition} ProMods Edition ({rep.package_version}): "
            f"{rep.countries_patched} countries ({rep.vanilla_countries_emitted} vanilla + "
            f"{rep.promods_countries_emitted} ProMods), pm_fuel={rep.pm_fuel_modules_emitted}, "
            f"workshop={rep.workshop_dir} ({rep.workshop_file_count} files), "
            f"local={rep.local_zip_path} (sha256={rep.local_zip_sha256[:12]}...)"
        )
    return 0


def _handle_package_build(args: argparse.Namespace) -> int:
    edition_choice = cast(str, args.edition)
    out_dir = cast(Path, args.out_dir)
    laws_dir = cast(Path | None, args.laws_dir)
    mappings_path = cast(Path | None, args.mappings)
    baseline_dir = cast(Path | None, args.baseline_dir)
    icons_dir = cast(Path | None, args.icons_dir)
    prices_lock_path = cast(Path | None, args.prices_lock)
    package_version = cast(str | None, args.package_version)
    author = cast(str, args.author)
    raw_date = cast(str | None, args.date)
    anchor_year = cast(int | None, args.anchor_year)

    try:
        override_date = _parse_iso_date_arg(raw_date)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    editions: tuple[Season, ...] = (
        ("summer", "winter")
        if edition_choice == "all"
        else ("summer",)
        if edition_choice == "summer"
        else ("winter",)
    )

    try:
        built = build_core_editions(
            out_dir,
            editions=editions,
            laws_dir=laws_dir,
            mappings_path=mappings_path,
            baseline_dir=baseline_dir,
            icons_dir=icons_dir,
            prices_lock_path=prices_lock_path,
            package_version=package_version,
            author=author,
            anchor_year=anchor_year,
            override_date=override_date,
        )
    except (FileNotFoundError, OSError, ValueError, ValidationError) as exc:
        print(f"error: package build failed: {exc}", file=sys.stderr)
        return 1

    for edition in editions:
        info = built[edition]
        print(
            f"Built {info.edition} Core ({info.package_version}): "
            f"workshop={info.workshop_dir} ({info.workshop_file_count} files), "
            f"local={info.local_zip_path} (sha256={info.local_zip_sha256[:12]}...)"
        )
    return 0


def register_package_parser(subparsers: _SubparsersRegistrar) -> None:
    """Register the ``package`` subcommand group."""
    package_parser = subparsers.add_parser(
        "package",
        help="Generate clean-room icons and build seasonal Workshop/local Core packages.",
    )
    package_parser.set_defaults(handler=_make_help_handler(package_parser))
    package_subparsers = package_parser.add_subparsers(
        dest="package_command",
        metavar="SUBCOMMAND",
    )

    package_icons = package_subparsers.add_parser(
        "icons",
        help="Generate clean-room 276x162 Core and ProMods Summer/Winter JPEG icons.",
    )
    package_icons.add_argument(
        "--out-dir",
        type=Path,
        default=Path("assets/icons"),
        help="Output directory for Core & ProMods JPEG icons (default: assets/icons).",
    )
    package_icons.set_defaults(handler=_handle_package_icons)

    package_promods_icons = package_subparsers.add_parser(
        "promods-icons",
        help="Generate clean-room 276x162 ProMods Summer and Winter JPEG icons.",
    )
    package_promods_icons.add_argument(
        "--out-dir",
        type=Path,
        default=Path("assets/icons"),
        help="Output directory for promods_{summer,winter}.jpg (default: assets/icons).",
    )
    package_promods_icons.set_defaults(handler=_handle_package_promods_icons)

    package_promods = package_subparsers.add_parser(
        "promods",
        help="Build standalone all-in-one ProMods Editions from local ProMods archives (offline).",
    )
    package_promods.add_argument(
        "--edition",
        choices=("summer", "winter", "all"),
        default="all",
        help="Seasonal ProMods Edition(s) to compile (default: all).",
    )
    package_promods.add_argument(
        "--mod-dir",
        type=Path,
        default=None,
        help="ETS2 mod directory containing ProMods def/defmap & assets archives.",
    )
    package_promods.add_argument(
        "--game-dir",
        type=Path,
        default=None,
        help="Optional ETS2 install dir containing Vanilla def.scs (defaults to 1.62 baseline).",
    )
    package_promods.add_argument(
        "--out-dir",
        type=Path,
        default=Path("dist"),
        help="Root output directory for workshop/promods-* and local/ targets (default: dist).",
    )
    package_promods.add_argument(
        "--snapshot",
        type=Path,
        default=None,
        help="Optional offline v1 realism-snapshot-{summer,winter}.json path.",
    )
    package_promods.add_argument(
        "--checksums",
        type=Path,
        default=None,
        help="Optional SHA256SUMS.txt manifest path to verify --snapshot.",
    )
    package_promods.add_argument(
        "--require-all-packs",
        action="store_true",
        help="Fail fast unless EU, ME, MA, and TGS def/defmap + EU/ME/TGS assets are all present.",
    )
    package_promods.add_argument(
        "--promods-eu", type=Path, default=None, help="Explicit EU def path."
    )
    package_promods.add_argument(
        "--promods-eu-assets", type=Path, default=None, help="Explicit EU assets path."
    )
    package_promods.add_argument(
        "--promods-me", type=Path, default=None, help="Explicit ME defmap path."
    )
    package_promods.add_argument(
        "--promods-me-assets", type=Path, default=None, help="Explicit ME assets path."
    )
    package_promods.add_argument(
        "--promods-ma", type=Path, default=None, help="Explicit MA defmap path."
    )
    package_promods.add_argument(
        "--promods-ma-assets", type=Path, default=None, help="Explicit MA assets path."
    )
    package_promods.add_argument(
        "--promods-tgs", type=Path, default=None, help="Explicit TGS defmap path."
    )
    package_promods.add_argument(
        "--promods-tgs-assets", type=Path, default=None, help="Explicit TGS assets path."
    )
    add_registry_path_args(package_promods, include_baseline=False)
    package_promods.add_argument(
        "--aliases",
        type=Path,
        default=None,
        help="Path to bundled country_aliases.json mapping file (default: bundled).",
    )
    add_baseline_dir_arg(package_promods)
    package_promods.add_argument(
        "--icons-dir",
        type=Path,
        default=None,
        help=(
            "Directory containing checked-in promods_{summer,winter}.jpg icons (default: bundled)."
        ),
    )
    add_prices_lock_arg(
        package_promods,
        help_text=(
            "Path to canonical state/prices.lock.json lockfile "
            "(default: bundled; used when --snapshot is omitted)."
        ),
    )
    package_promods.add_argument(
        "--package-version",
        type=str,
        default=None,
        help="Optional explicit package_version override.",
    )
    add_author_arg(package_promods)
    package_promods.add_argument(
        "--anchor-year",
        type=int,
        default=None,
        help=(
            "Anchor year for seasonal DST resolution when --snapshot is omitted "
            "(default: current UTC year)."
        ),
    )
    add_json_arg(package_promods, "Print ProModsBuildReport mapping as JSON.")
    package_promods.set_defaults(handler=_handle_package_promods)

    package_build = package_subparsers.add_parser(
        "build",
        help="Build unpacked Workshop roots and deterministic local ZIP Core mods.",
    )
    package_build.add_argument(
        "--edition",
        choices=("summer", "winter", "all"),
        default="all",
        help="Seasonal edition(s) to compile (default: all).",
    )
    package_build.add_argument(
        "--out-dir",
        type=Path,
        default=Path("dist"),
        help="Root output directory for workshop/ and local/ targets (default: dist).",
    )
    add_registry_path_args(package_build)
    package_build.add_argument(
        "--icons-dir",
        type=Path,
        default=None,
        help="Directory containing checked-in summer.jpg and winter.jpg icons (default: bundled).",
    )
    add_prices_lock_arg(
        package_build,
        help_text="Path to canonical state/prices.lock.json lockfile (default: bundled).",
    )
    package_build.add_argument(
        "--package-version",
        type=str,
        default=None,
        help="Optional explicit package_version override (default: ISO week of anchor date).",
    )
    add_author_arg(package_build)
    package_build.add_argument(
        "--date",
        type=str,
        default=None,
        help="Optional ISO YYYY-MM-DD override date for timezone resolution.",
    )
    package_build.add_argument(
        "--anchor-year",
        type=int,
        default=None,
        help="Anchor year when --date is omitted (default: current UTC year).",
    )
    package_build.set_defaults(handler=_handle_package_build)


__all__ = ["register_package_parser"]
