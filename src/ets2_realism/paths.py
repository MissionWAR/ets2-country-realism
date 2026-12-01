"""Stdlib-only leaf for bundled clean-room asset resolution and cross-platform ETS2 discovery."""

from __future__ import annotations

import atexit
import contextlib
import functools
import importlib.resources
import tomllib
from pathlib import Path
from typing import Final, cast

ETS2_STEAM_APP_ID: Final[str] = "227300"
MAX_VDF_BYTES: Final[int] = 1 * 1024 * 1024

DEFAULT_ALIASES_REL: Final[str] = "data/mappings/country_aliases.json"
DEFAULT_ALLOWLIST_REL: Final[str] = "data/laws/speed_audit_allowlist.json"
DEFAULT_BASELINE_REL: Final[str] = "data/baselines/ets2_1.62_def"
DEFAULT_CURRENCIES_REL: Final[str] = "data/mappings/currencies.json"
DEFAULT_ICONS_REL: Final[str] = "assets/icons"
DEFAULT_LAWS_REL: Final[str] = "data/laws"
DEFAULT_MAPPINGS_REL: Final[str] = "data/mappings/ets2_countries.json"
DEFAULT_PRICES_LOCK_REL: Final[str] = "state/prices.lock.json"
DEFAULT_TIER3_BASELINES_REL: Final[str] = "data/curated/tier3_fuel_baselines.json"

_BUNDLED_DATA_PACKAGE: Final[str] = "_ets2_realism_data"
_PROJECT_NAME: Final[str] = "ets2-country-realism"

_RESOURCE_EXIT_STACK: Final[contextlib.ExitStack] = contextlib.ExitStack()
atexit.register(_RESOURCE_EXIT_STACK.close)

__all__ = [
    "DEFAULT_ALIASES_REL",
    "DEFAULT_ALLOWLIST_REL",
    "DEFAULT_BASELINE_REL",
    "DEFAULT_CURRENCIES_REL",
    "DEFAULT_ICONS_REL",
    "DEFAULT_LAWS_REL",
    "DEFAULT_MAPPINGS_REL",
    "DEFAULT_PRICES_LOCK_REL",
    "DEFAULT_TIER3_BASELINES_REL",
    "ETS2_STEAM_APP_ID",
    "MAX_VDF_BYTES",
    "find_repo_root",
    "resolve_bundled_path",
]


@functools.lru_cache(maxsize=32)
def _is_ets2_realism_repo(directory: Path) -> bool:
    """Return True iff ``directory`` is an ``ets2-country-realism`` source checkout."""
    pyproject = directory / "pyproject.toml"
    currencies = directory / "data" / "mappings" / "currencies.json"
    if not pyproject.is_file() or not currencies.is_file():
        return False
    try:
        parsed = tomllib.loads(pyproject.read_text("utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return False
    project: object = parsed.get("project")
    if not isinstance(project, dict):
        return False
    return cast(dict[str, object], project).get("name") == _PROJECT_NAME


def find_repo_root(start: Path | None = None) -> Path | None:
    """Locate an active ``ets2-country-realism`` checkout, probing CWD before ``__file__``."""
    probes: tuple[Path, ...] = (
        (start.resolve(),)
        if start is not None
        else (Path.cwd().resolve(), Path(__file__).resolve().parent)
    )
    seen: set[Path] = set()
    for probe in probes:
        for candidate in (probe, *probe.parents):
            if candidate in seen:
                continue
            seen.add(candidate)
            if _is_ets2_realism_repo(candidate):
                return candidate
    return None


def _split_bundled_rel(rel_posix: str) -> tuple[str, ...]:
    """Validate and split a clean relative POSIX resource path."""
    if "\x00" in rel_posix or "\\" in rel_posix or rel_posix.startswith("/"):
        raise ValueError(f"Invalid bundled resource relative path: {rel_posix!r}")
    parts = tuple(segment for segment in rel_posix.split("/") if segment)
    if not parts or any(part in {".", ".."} for part in parts):
        raise ValueError(f"Invalid bundled resource relative path: {rel_posix!r}")
    return parts


def resolve_bundled_path(rel_posix: str, *, explicit: Path | str | None = None) -> Path:
    """Resolve a read-only bundled asset: ``explicit > repo checkout > _ets2_realism_data``."""
    if explicit is not None:
        return Path(explicit)

    parts = _split_bundled_rel(rel_posix)

    repo_root = find_repo_root()
    if repo_root is not None:
        repo_candidate = repo_root.joinpath(*parts)
        if repo_candidate.exists():
            return repo_candidate

    try:
        data_root = importlib.resources.files(_BUNDLED_DATA_PACKAGE)
    except ModuleNotFoundError as exc:
        raise FileNotFoundError(
            f"Bundled clean-room resource {rel_posix!r} could not be resolved: "
            f"no active repo checkout found and package {_BUNDLED_DATA_PACKAGE!r} is unavailable."
        ) from exc

    target = data_root.joinpath(*parts)
    if isinstance(target, Path):
        if not target.exists():
            raise FileNotFoundError(
                f"Bundled clean-room resource {rel_posix!r} not found in "
                f"{_BUNDLED_DATA_PACKAGE!r} ({target})."
            )
        return target

    if not (target.is_file() or target.is_dir()):
        raise FileNotFoundError(
            f"Bundled clean-room resource {rel_posix!r} not found in {_BUNDLED_DATA_PACKAGE!r}."
        )
    return _RESOURCE_EXIT_STACK.enter_context(importlib.resources.as_file(target))
