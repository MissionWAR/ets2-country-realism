"""Shared CLI argument helpers, typing protocols, and atomic file utilities."""

from __future__ import annotations

import argparse
import contextlib
import os
import sys
import tempfile
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any, Protocol

from ets2_realism.package import DEFAULT_AUTHOR

CommandHandler = Callable[[argparse.Namespace], int]


class _SubparsersRegistrar(Protocol):
    """Structural protocol for ``argparse`` subparser registrars without private imports."""

    def add_parser(self, name: str, **kwargs: Any) -> argparse.ArgumentParser: ...


def _make_help_handler(subparser: argparse.ArgumentParser) -> CommandHandler:
    def _show_help(_args: argparse.Namespace) -> int:
        subparser.print_help()
        return 0

    return _show_help


def _parse_iso_date_arg(raw_date: str | None, *, flag_name: str = "--date") -> date | None:
    if raw_date is None:
        return None
    try:
        parsed_date = date.fromisoformat(raw_date)
    except ValueError as exc:
        raise ValueError(f"invalid {flag_name} {raw_date!r} (expected ISO YYYY-MM-DD)") from exc
    if parsed_date.isoformat() != raw_date:
        raise ValueError(f"invalid {flag_name} {raw_date!r} (expected ISO YYYY-MM-DD)")
    return parsed_date


def _write_bytes_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(data)
        os.replace(tmp_path, path)
    except BaseException:
        if tmp_path is not None:
            with contextlib.suppress(OSError):
                tmp_path.unlink()
        raise


def _emit_text_output(text: str, *, out_path: Path | None, append: bool) -> None:
    """Emit UTF-8 LF text to stdout, atomic file overwrite, or inode-preserving append."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if not normalized.endswith("\n"):
        normalized = f"{normalized}\n"
    if out_path is None:
        sys.stdout.write(normalized)
        return
    if append:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(normalized)
        return
    _write_bytes_atomic(out_path, normalized.encode("utf-8"))


def add_baseline_dir_arg(parser: argparse.ArgumentParser) -> None:
    """Register the shared ``--baseline-dir`` option."""
    parser.add_argument(
        "--baseline-dir",
        type=Path,
        default=None,
        help="Directory containing clean-room ETS2 baseline JSON files (default: bundled).",
    )


def add_registry_path_args(
    parser: argparse.ArgumentParser,
    *,
    include_baseline: bool = True,
) -> None:
    """Register shared ``--laws-dir``, ``--mappings``, and optional ``--baseline-dir`` options."""
    parser.add_argument(
        "--laws-dir",
        type=Path,
        default=None,
        help="Directory containing countries/<iso2>.json law records (default: bundled data/laws).",
    )
    parser.add_argument(
        "--mappings",
        type=Path,
        default=None,
        help="Path to ets2_countries.json mapping file (default: bundled).",
    )
    if include_baseline:
        add_baseline_dir_arg(parser)


def add_prices_lock_arg(parser: argparse.ArgumentParser, *, help_text: str) -> None:
    """Register the shared ``--prices-lock`` option with caller-specific help text."""
    parser.add_argument(
        "--prices-lock",
        type=Path,
        default=None,
        help=help_text,
    )


def add_author_arg(parser: argparse.ArgumentParser) -> None:
    """Register the shared ``--author`` option."""
    parser.add_argument(
        "--author",
        type=str,
        default=DEFAULT_AUTHOR,
        help=f"Mod author string for manifest.sii (default: {DEFAULT_AUTHOR!r}).",
    )


def add_json_arg(parser: argparse.ArgumentParser, help_text: str) -> None:
    """Register the shared ``--json`` flag with caller-specific help text."""
    parser.add_argument(
        "--json",
        action="store_true",
        help=help_text,
    )


__all__ = [
    "CommandHandler",
    "_SubparsersRegistrar",
    "_emit_text_output",
    "_make_help_handler",
    "_parse_iso_date_arg",
    "_write_bytes_atomic",
    "add_author_arg",
    "add_baseline_dir_arg",
    "add_json_arg",
    "add_prices_lock_arg",
    "add_registry_path_args",
]
