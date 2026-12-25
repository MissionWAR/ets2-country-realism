"""Internal stdlib-only atomic write, junction, and UTF-8 no-BOM helpers for ``publish/``."""

from __future__ import annotations

import contextlib
import os
import tempfile
from pathlib import Path

__all__ = [
    "is_dir_junction",
    "read_utf8_no_bom",
    "write_bytes_atomic",
]


def is_dir_junction(path: Path) -> bool:
    """Return True if ``path`` is a directory junction (Windows NTFS) without following it."""
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction()) if callable(is_junction) else False


def read_utf8_no_bom(path: Path, *, label: str) -> str:
    """Read a required UTF-8 file in a single pass, failing closed on missing files or UTF-8 BOM."""
    if not path.is_file():
        raise FileNotFoundError(f"{label} does not exist: {path}")
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{label} must not contain a UTF-8 BOM: {path}")
    return raw.decode("utf-8")


def write_bytes_atomic(path: Path, data: bytes) -> None:
    """Atomically write ``data`` to ``path`` via a sibling temp file and ``os.replace()``."""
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
