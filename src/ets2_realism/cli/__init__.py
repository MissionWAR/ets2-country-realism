"""Command-line entrypoint for ets2-realism."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from typing import cast

from ets2_realism import __version__
from ets2_realism.cli._common import CommandHandler
from ets2_realism.cli.audit_cmd import register_audit_parser
from ets2_realism.cli.baseline_cmd import register_baseline_parser
from ets2_realism.cli.compose_cmd import register_compose_parser
from ets2_realism.cli.fetch_cmd import register_fetch_parser
from ets2_realism.cli.package_cmd import register_package_parser
from ets2_realism.cli.publish_cmd import register_publish_parser
from ets2_realism.cli.registry_cmd import register_registry_parser
from ets2_realism.cli.validate_cmd import register_validate_parser
from ets2_realism.cli.vfs_cmd import register_vfs_parser
from ets2_realism.fetch import run_price_fetch
from ets2_realism.paths import resolve_bundled_path
from ets2_realism.registry import validate_law_registry


def build_parser() -> argparse.ArgumentParser:
    """Build the root CLI argument parser for ``ets2-realism``."""
    parser = argparse.ArgumentParser(
        prog="ets2-realism",
        description="Clean-room ETS2 1.62+ country realism generator and VFS/SII toolkit.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    register_vfs_parser(subparsers)
    register_baseline_parser(subparsers)
    register_registry_parser(subparsers)
    register_package_parser(subparsers)
    register_validate_parser(subparsers)
    register_publish_parser(subparsers)
    register_fetch_parser(subparsers)
    register_compose_parser(subparsers)
    register_audit_parser(subparsers)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Execute the ``ets2-realism`` CLI and return a POSIX exit status code."""
    parser = build_parser()
    arg_list = list(argv) if argv is not None else None
    try:
        args = parser.parse_args(arg_list)
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        return code if isinstance(code, int) else 1

    raw_handler: object = getattr(args, "handler", None)
    if callable(raw_handler):
        handler = cast(CommandHandler, raw_handler)
        return handler(args)

    parser.print_help()
    return 0


__all__ = [
    "CommandHandler",
    "build_parser",
    "main",
    "resolve_bundled_path",
    "run_price_fetch",
    "validate_law_registry",
]
