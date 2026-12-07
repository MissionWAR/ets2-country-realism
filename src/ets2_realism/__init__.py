"""Clean-room ETS2 1.62+ country realism generator and VFS/SII toolkit."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("ets2-country-realism")
except PackageNotFoundError:  # pragma: no cover - raw source tree without dist-info
    __version__ = "1.1.0"

__all__ = ["__version__"]
