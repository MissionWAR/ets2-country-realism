"""CLI commands for clean-room ETS2 baseline extraction and verification."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import cast

from ets2_realism.baseline import (
    extract_baseline,
    verify_baseline_bundle,
    write_baseline_bundle,
)
from ets2_realism.cli._common import _make_help_handler, _SubparsersRegistrar
from ets2_realism.vfs import ProtectedPayloadError, UnsupportedCompressionError


def _handle_baseline_extract(args: argparse.Namespace) -> int:
    game_dir = cast(Path | None, args.game_dir)
    out_dir = cast(Path, args.out_dir)
    raw_cache_dir = cast(Path | None, args.raw_cache_dir)
    check_only = cast(bool, args.check)

    if raw_cache_dir is not None:
        resolved_out = out_dir.resolve()
        resolved_raw = raw_cache_dir.resolve()
        if (
            resolved_raw == resolved_out
            or resolved_raw.is_relative_to(resolved_out)
            or resolved_out.is_relative_to(resolved_raw)
        ):
            print(
                "error: --raw-cache-dir must not overlap --out-dir",
                file=sys.stderr,
            )
            return 1

    try:
        bundle = extract_baseline(
            game_dir,
            raw_cache_dir=None if check_only else raw_cache_dir,
        )
        m = bundle.manifest
        if check_only:
            issues = verify_baseline_bundle(bundle, out_dir)
            if issues:
                for issue in issues:
                    print(f"mismatch: {issue}", file=sys.stderr)
                return 1
            print(
                f"Baseline check passed ({m.application} {m.game_version}): "
                f"{m.country_count} countries, {m.speed_limit_count} speed limits, "
                f"{m.fuel_board_count} fuel boards ({m.active_fp_board_count} active fp), "
                f"{m.locale_count} locales, {m.tz_key_count} tz keys, {m.fp_key_count} fp keys."
            )
            return 0

        written = write_baseline_bundle(bundle, out_dir)
    except (
        OSError,
        ValueError,
        ProtectedPayloadError,
        UnsupportedCompressionError,
    ) as exc:
        print(f"error: baseline extraction failed: {exc}", file=sys.stderr)
        return 1

    print(
        f"Extracted baseline ({m.application} {m.game_version}) -> {out_dir} "
        f"[{len(written)} JSON files]: {m.country_count} countries, "
        f"{m.speed_limit_count} speed limits, {m.fuel_board_count} fuel boards "
        f"({m.active_fp_board_count} active fp, {m.placeholder_or_blank_board_count} "
        f"placeholder/blank), {m.locale_count} locales, {m.tz_key_count} tz keys, "
        f"{m.fp_key_count} fp keys."
    )
    return 0


def register_baseline_parser(subparsers: _SubparsersRegistrar) -> None:
    """Register the ``baseline`` subcommand group."""
    baseline_parser = subparsers.add_parser(
        "baseline",
        help="Extract and verify clean-room ETS2 baseline JSON schemas.",
    )
    baseline_parser.set_defaults(handler=_make_help_handler(baseline_parser))
    baseline_subparsers = baseline_parser.add_subparsers(
        dest="baseline_command",
        metavar="SUBCOMMAND",
    )
    baseline_extract = baseline_subparsers.add_parser(
        "extract",
        help="Extract clean-room ETS2 baseline JSONs from game archives.",
    )
    baseline_extract.add_argument(
        "--game-dir",
        type=Path,
        default=None,
        help="ETS2 install directory (overrides ETS2_GAME_DIR and default Steam path).",
    )
    baseline_extract.add_argument(
        "--out-dir",
        type=Path,
        default=Path("data/baselines/ets2_1.62_def"),
        help="Target directory for clean-room baseline JSON files.",
    )
    baseline_extract.add_argument(
        "--raw-cache-dir",
        type=Path,
        default=None,
        help="Optional gitignored directory to dump raw .sii/.sui files for local testing.",
    )
    baseline_extract.add_argument(
        "--check",
        action="store_true",
        help="Verify existing baseline JSONs match extraction with zero byte diff.",
    )
    baseline_extract.set_defaults(handler=_handle_baseline_extract)


__all__ = ["register_baseline_parser"]
