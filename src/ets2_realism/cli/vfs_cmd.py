"""CLI commands for VFS archive inspection."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

from ets2_realism.cli._common import (
    _make_help_handler,
    _SubparsersRegistrar,
    add_json_arg,
)
from ets2_realism.vfs import VfsStack
from ets2_realism.vfs.hashfs import DEFAULT_SEEDED_PREFIXES


def _handle_vfs_inspect(args: argparse.Namespace) -> int:
    raw_paths = cast(list[Path], args.paths)
    raw_prefixes = cast(list[str] | None, args.prefixes)
    limit = cast(int, args.limit)
    as_json = cast(bool, args.json)

    for path in raw_paths:
        if not path.exists():
            print(f"error: VFS path does not exist: {path}", file=sys.stderr)
            return 1

    seeds = tuple(raw_prefixes) if raw_prefixes else DEFAULT_SEEDED_PREFIXES
    try:
        stack = VfsStack.from_paths(raw_paths, seeded_prefixes=seeds)
    except (OSError, ValueError) as exc:
        print(f"error: failed to open VFS archive(s): {exc}", file=sys.stderr)
        return 1

    with stack:
        if raw_prefixes:
            matched: set[str] = set()
            for prefix in raw_prefixes:
                matched.update(stack.list_paths(prefix))
            paths_list = sorted(matched)
        else:
            paths_list = stack.list_paths()

        diagnostics = stack.diagnostics()
        layer_summaries = [
            {
                "name": layer.name,
                "priority": layer.priority,
                "format": layer.archive.format_name,
                "path": str(layer.archive.path),
            }
            for layer in stack.layers
        ]

    sample = paths_list[: max(limit, 0)]
    if as_json:
        payload = {
            "layers": layer_summaries,
            "entry_count": len(paths_list),
            "sample_paths": sample,
            "diagnostics": [diag.model_dump(mode="json") for diag in diagnostics],
        }
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
        return 0

    for layer_info in layer_summaries:
        print(
            f"Layer [{layer_info['priority']}] {layer_info['name']} "
            f"({layer_info['format']}): {layer_info['path']}"
        )
    print(f"Entries: {len(paths_list)}")
    for entry_path in sample:
        print(f"  {entry_path}")
    if len(paths_list) > len(sample):
        print(f"  ... ({len(paths_list) - len(sample)} more)")
    if diagnostics:
        print(f"Diagnostics ({len(diagnostics)}):")
        for diag in diagnostics:
            loc = f" [{diag.entry_path}]" if diag.entry_path else ""
            print(f"  {diag.kind}{loc}: {diag.detail}")
    return 0


def register_vfs_parser(subparsers: _SubparsersRegistrar) -> None:
    """Register the ``vfs`` subcommand group."""
    vfs_parser = subparsers.add_parser(
        "vfs",
        help="Inspect VFS archives and overlays.",
    )
    vfs_parser.set_defaults(handler=_make_help_handler(vfs_parser))
    vfs_subparsers = vfs_parser.add_subparsers(dest="vfs_command", metavar="SUBCOMMAND")
    vfs_inspect = vfs_subparsers.add_parser(
        "inspect",
        help="Inspect one or more .scs/.zip archives or unpacked directories.",
    )
    vfs_inspect.add_argument(
        "paths",
        nargs="+",
        type=Path,
        help="Archive or directory path(s) ordered from lowest to highest priority.",
    )
    vfs_inspect.add_argument(
        "--prefix",
        action="append",
        default=None,
        dest="prefixes",
        help="Seeded or filter VFS prefix (can be repeated).",
    )
    vfs_inspect.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Maximum sample entry paths to display (default: 20).",
    )
    add_json_arg(vfs_inspect, "Print inspection output as JSON.")
    vfs_inspect.set_defaults(handler=_handle_vfs_inspect)


__all__ = ["register_vfs_parser"]
