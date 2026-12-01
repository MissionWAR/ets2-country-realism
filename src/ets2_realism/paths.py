"""Stdlib-only leaf for bundled clean-room asset resolution and cross-platform ETS2 discovery."""

from __future__ import annotations

import atexit
import contextlib
import functools
import importlib.resources
import os
import re
import sys
import threading
import tomllib
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Final, Literal, cast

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
_VDF_CHUNK_BYTES: Final[int] = 65536
_VDF_TOKEN_RE: Final[re.Pattern[str]] = re.compile(r'"((?:\\.|[^"\\])*)"|(\{)|(\})|//[^\r\n]*')
_VDF_UNESCAPE_RE: Final[re.Pattern[str]] = re.compile(r'\\(["\\])')

_MISSING_DIR_HINTS: Final[dict[Literal["game", "mod", "workshop"], tuple[str, str, str]]] = {
    "game": ("ETS2 game directory", "ETS2_GAME_DIR", "--game-dir"),
    "mod": ("ETS2 mod directory", "ETS2_MOD_DIR", "--mod-dir"),
    "workshop": ("ETS2 Steam Workshop directory", "ETS2_WORKSHOP_DIR", "--workshop-dir"),
}

_RESOURCE_EXIT_STACK: Final[contextlib.ExitStack] = contextlib.ExitStack()
_RESOURCE_LOCK: Final = threading.Lock()
_MATERIALIZED_RESOURCES: Final[dict[tuple[int, tuple[str, ...]], Path]] = {}
atexit.register(_RESOURCE_EXIT_STACK.close)


def _evict_materialized_resource(cache_key: tuple[int, tuple[str, ...]]) -> None:
    with _RESOURCE_LOCK:
        _MATERIALIZED_RESOURCES.pop(cache_key, None)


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
    "format_missing_dir_hint",
    "resolve_bundled_path",
    "resolve_game_dir",
    "resolve_mod_dir",
    "resolve_workshop_dir",
]


# ---------------------------------------------------------------------------
# Part A: Bundled read-only clean-room resource resolution (D-02)
# ---------------------------------------------------------------------------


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
    if "\x00" in rel_posix or "\\" in rel_posix or ":" in rel_posix or rel_posix.startswith("/"):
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
        resolved_repo_root = repo_root.resolve()
        repo_candidate = resolved_repo_root.joinpath(*parts)
        if repo_candidate.exists():
            if not repo_candidate.resolve().is_relative_to(resolved_repo_root):
                raise ValueError(
                    f"Bundled resource path {rel_posix!r} escapes checkout root "
                    f"{resolved_repo_root}"
                )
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
        if isinstance(data_root, Path):
            resolved_data_root = data_root.resolve()
            if not target.resolve().is_relative_to(resolved_data_root):
                raise ValueError(
                    f"Bundled resource path {rel_posix!r} escapes package root {resolved_data_root}"
                )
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

    stack = _RESOURCE_EXIT_STACK
    cache_key = (id(stack), parts)
    with _RESOURCE_LOCK:
        cached = _MATERIALIZED_RESOURCES.get(cache_key)
        if cached is not None and cached.exists():
            return cached
        materialized = stack.enter_context(importlib.resources.as_file(target))
        _MATERIALIZED_RESOURCES[cache_key] = materialized
        stack.callback(_evict_materialized_resource, cache_key)
        return materialized


# ---------------------------------------------------------------------------
# Part B: Bounded pure-Python libraryfolders.vdf parser (D-07, T-07-01, T-07-02)
# ---------------------------------------------------------------------------


def _read_vdf_bounded(vdf_path: Path) -> str | None:
    """Read a Steam VDF file in <= 64 KiB chunks capped strictly at ``MAX_VDF_BYTES``."""
    if not vdf_path.is_file():
        return None
    chunks: list[bytes] = []
    total = 0
    try:
        with vdf_path.open("rb") as fh:
            while True:
                remaining = (MAX_VDF_BYTES - total) + 1
                chunk = fh.read(min(_VDF_CHUNK_BYTES, remaining))
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_VDF_BYTES:
                    return None
                chunks.append(chunk)
    except OSError:
        return None
    return b"".join(chunks).decode("utf-8", errors="replace")


def _unescape_vdf_string(raw: str) -> str:
    """Unescape VDF ``\\\\`` and ``\\"`` sequences in a single pass."""
    return _VDF_UNESCAPE_RE.sub(r"\1", raw)


def _is_ascii_digits(value: str) -> bool:
    """Return True iff ``value`` consists solely of ASCII decimal digits ``0``-``9``."""
    return value.isascii() and value.isdigit()


def _is_safe_local_vdf_path(raw_path: str) -> bool:
    """Reject empty, NUL-byte, and UNC paths to prevent SMB/NTLMv2 credential leaks."""
    if "\x00" in raw_path:
        return False
    stripped = raw_path.strip()
    if not stripped:
        return False
    if len(stripped) >= 2 and stripped[0] in {"/", "\\"} and stripped[1] in {"/", "\\"}:
        return False
    return not Path(stripped).drive.startswith("\\\\")


def _dedupe_paths(paths: Iterable[Path]) -> list[Path]:
    """Return paths deduplicated while preserving first-seen order."""
    seen: set[Path] = set()
    result: list[Path] = []
    for item in paths:
        if item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result


def _parse_library_folders_vdf(vdf_path: Path) -> tuple[list[Path], list[Path]]:
    """Parse Steam ``libraryfolders.vdf`` into ``(ets2_priority_libs, other_libs)``."""
    text = _read_vdf_bounded(vdf_path)
    if text is None:
        return ([], [])

    priority_libs: list[Path] = []
    other_libs: list[Path] = []
    stack: list[str] = []
    pending_key: str | None = None
    current_slot_path: str | None = None
    current_slot_has_ets2 = False

    for match in _VDF_TOKEN_RE.finditer(text):
        quoted, open_brace, close_brace = match.groups()
        if quoted is not None:
            token = _unescape_vdf_string(quoted)
            if pending_key is None:
                pending_key = token
                continue

            key = pending_key
            pending_key = None
            key_lower = key.lower()

            if len(stack) == 1 and stack[0] == "libraryfolders":
                # Legacy flat format: "1" "E:\\SteamLib"
                if _is_ascii_digits(key) and _is_safe_local_vdf_path(token):
                    other_libs.append(Path(token.strip()))
            elif len(stack) == 2 and stack[0] == "libraryfolders" and _is_ascii_digits(stack[1]):
                # Modern nested slot entry: "path" "..."
                if key_lower == "path" and _is_safe_local_vdf_path(token):
                    current_slot_path = token.strip()
            elif (
                len(stack) == 3
                and stack[0] == "libraryfolders"
                and _is_ascii_digits(stack[1])
                and stack[2] == "apps"
                and key == ETS2_STEAM_APP_ID
            ):
                current_slot_has_ets2 = True
        elif open_brace is not None:
            block_name = pending_key.lower() if pending_key is not None else ""
            pending_key = None
            stack.append(block_name)
            if len(stack) == 2 and stack[0] == "libraryfolders" and _is_ascii_digits(stack[1]):
                current_slot_path = None
                current_slot_has_ets2 = False
        elif close_brace is not None:
            pending_key = None
            if len(stack) == 2 and stack[0] == "libraryfolders" and _is_ascii_digits(stack[1]):
                if current_slot_path is not None:
                    lib_path = Path(current_slot_path)
                    if current_slot_has_ets2:
                        priority_libs.append(lib_path)
                    else:
                        other_libs.append(lib_path)
                current_slot_path = None
                current_slot_has_ets2 = False
            if stack:
                stack.pop()

    deduped_priority = _dedupe_paths(priority_libs)
    priority_set = set(deduped_priority)
    deduped_other = [lib for lib in _dedupe_paths(other_libs) if lib not in priority_set]
    return (deduped_priority, deduped_other)


# ---------------------------------------------------------------------------
# Part C: Cross-platform Steam, Game, Workshop & mod/ discovery (D-07)
# ---------------------------------------------------------------------------


def _windows_steam_registry_roots() -> list[Path]:
    """Read candidate Steam installation directories from Windows Registry."""
    if sys.platform != "win32":
        return []

    import winreg

    roots: list[Path] = []
    queries = (
        (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath"),
    )
    for hive, subkey, value_name in queries:
        try:
            with winreg.OpenKey(hive, subkey) as key:
                raw_val: object
                raw_val, _ = winreg.QueryValueEx(key, value_name)
        except OSError:
            continue
        if isinstance(raw_val, str) and _is_safe_local_vdf_path(raw_val):
            roots.append(Path(raw_val.strip()))
    return roots


def _windows_documents_dir() -> Path:
    """Return the Windows Documents folder via ``SHGetKnownFolderPath`` with fallback."""
    fallback = Path.home() / "Documents"
    if sys.platform != "win32":
        return fallback

    import ctypes

    class _GUID(ctypes.Structure):
        _fields_ = (
            ("Data1", ctypes.c_uint32),
            ("Data2", ctypes.c_uint16),
            ("Data3", ctypes.c_uint16),
            ("Data4", ctypes.c_ubyte * 8),
        )

    # FOLDERID_Documents: {FDD39AD0-238F-46F9-893A-DB5A1C376252}
    folder_id = _GUID(
        0xFDD39AD0,
        0x238F,
        0x46F9,
        (ctypes.c_ubyte * 8)(0x89, 0x3A, 0xDB, 0x5A, 0x1C, 0x37, 0x62, 0x52),
    )
    path_ptr = ctypes.c_void_p()
    co_free: Callable[[ctypes.c_void_p], None] | None = None
    try:
        ole32 = ctypes.WinDLL("ole32")
        co_free = cast(
            Callable[[ctypes.c_void_p], None],
            ctypes.WINFUNCTYPE(None, ctypes.c_void_p)(("CoTaskMemFree", ole32)),
        )
        shell32 = ctypes.WinDLL("shell32")
        sh_get = ctypes.WINFUNCTYPE(
            ctypes.c_long,
            ctypes.POINTER(_GUID),
            ctypes.c_uint32,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p),
        )(("SHGetKnownFolderPath", shell32))
        hr = sh_get(ctypes.byref(folder_id), 0, None, ctypes.byref(path_ptr))
        if hr != 0 or not path_ptr.value:
            return fallback
        resolved = ctypes.wstring_at(path_ptr.value).strip()
        return Path(resolved) if resolved and "\x00" not in resolved else fallback
    except (OSError, AttributeError, ValueError):
        return fallback
    finally:
        if path_ptr.value and co_free is not None:
            with contextlib.suppress(OSError, AttributeError):
                co_free(path_ptr)


def _canonical_steam_root() -> Path:
    """Return the platform's canonical default Steam installation root."""
    if sys.platform == "win32":
        prog_x86 = os.environ.get("PROGRAMFILES(X86)", "").strip() or r"C:\Program Files (x86)"
        return Path(prog_x86) / "Steam"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Steam"
    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return base / "Steam"


def _discover_steam_roots() -> list[Path]:
    """Return deduplicated candidate Steam roots for the active platform."""
    candidates: list[Path] = []
    if sys.platform == "win32":
        candidates.extend(_windows_steam_registry_roots())
        prog_x86 = os.environ.get("PROGRAMFILES(X86)", "").strip() or r"C:\Program Files (x86)"
        prog_64 = os.environ.get("PROGRAMFILES", "").strip() or r"C:\Program Files"
        candidates.append(Path(prog_x86) / "Steam")
        candidates.append(Path(prog_64) / "Steam")
    elif sys.platform == "darwin":
        candidates.append(Path.home() / "Library" / "Application Support" / "Steam")
    else:
        home = Path.home()
        xdg = os.environ.get("XDG_DATA_HOME", "").strip()
        if xdg:
            candidates.append(Path(xdg) / "Steam")
        candidates.extend(
            (
                home / ".local" / "share" / "Steam",
                home / ".steam" / "steam",
                home / ".steam" / "root",
                home / ".var" / "app" / "com.valvesoftware.Steam" / ".local" / "share" / "Steam",
                home / "snap" / "steam" / "common" / ".local" / "share" / "Steam",
            )
        )
    return _dedupe_paths(candidates)


def _discover_steam_libraries() -> list[Path]:
    """Return Steam libraries ordered by AppID ``227300`` priority, other VDF libs, Steam roots."""
    steam_roots = _discover_steam_roots()
    priority_libs: list[Path] = []
    other_libs: list[Path] = []
    seen_vdfs: set[Path] = set()
    for root in steam_roots:
        for rel_vdf in (
            Path("steamapps") / "libraryfolders.vdf",
            Path("config") / "libraryfolders.vdf",
        ):
            vdf_path = root / rel_vdf
            if vdf_path in seen_vdfs:
                continue
            seen_vdfs.add(vdf_path)
            ets2_libs, fallback_libs = _parse_library_folders_vdf(vdf_path)
            priority_libs.extend(ets2_libs)
            other_libs.extend(fallback_libs)
    return _dedupe_paths((*priority_libs, *other_libs, *steam_roots))


def resolve_game_dir(game_dir: Path | str | None = None) -> Path:
    """Resolve ETS2 install dir: ``explicit > ETS2_GAME_DIR > Steam discovery > default``."""
    if game_dir is not None:
        return Path(game_dir)

    env_dir = os.environ.get("ETS2_GAME_DIR", "").strip()
    if env_dir:
        return Path(env_dir)

    existing_dir_fallback: Path | None = None
    for lib in _discover_steam_libraries():
        candidate = lib / "steamapps" / "common" / "Euro Truck Simulator 2"
        if (candidate / "def.scs").is_file():
            return candidate
        if existing_dir_fallback is None and candidate.is_dir():
            existing_dir_fallback = candidate
    if existing_dir_fallback is not None:
        return existing_dir_fallback

    return _canonical_steam_root() / "steamapps" / "common" / "Euro Truck Simulator 2"


def resolve_workshop_dir(
    explicit: Path | str | None = None,
    *,
    game_dir: Path | None = None,
) -> Path:
    """Resolve ETS2 Workshop dir: ``explicit > ETS2_WORKSHOP_DIR > game sibling > discovery``."""
    if explicit is not None:
        return Path(explicit)

    env_dir = os.environ.get("ETS2_WORKSHOP_DIR", "").strip()
    if env_dir:
        return Path(env_dir)

    if game_dir is not None:
        steamapps_candidate = (
            game_dir.resolve().parent.parent / "workshop" / "content" / ETS2_STEAM_APP_ID
        )
        if steamapps_candidate.is_dir():
            return steamapps_candidate

    for lib in _discover_steam_libraries():
        candidate = lib / "steamapps" / "workshop" / "content" / ETS2_STEAM_APP_ID
        if candidate.is_dir():
            return candidate

    return _canonical_steam_root() / "steamapps" / "workshop" / "content" / ETS2_STEAM_APP_ID


def resolve_mod_dir(explicit: Path | str | None = None) -> Path:
    """Resolve ETS2 ``mod/`` dir: ``explicit > ETS2_MOD_DIR > OS/Proton discovery > default``."""
    if explicit is not None:
        return Path(explicit)

    env_dir = os.environ.get("ETS2_MOD_DIR", "").strip()
    if env_dir:
        return Path(env_dir)

    if sys.platform == "win32":
        return _windows_documents_dir() / "Euro Truck Simulator 2" / "mod"

    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Euro Truck Simulator 2" / "mod"

    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    native_base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    native_mod_dir = native_base / "Euro Truck Simulator 2" / "mod"
    if native_mod_dir.is_dir():
        return native_mod_dir

    for lib in _discover_steam_libraries():
        proton_mod_dir = (
            lib
            / "steamapps"
            / "compatdata"
            / ETS2_STEAM_APP_ID
            / "pfx"
            / "drive_c"
            / "users"
            / "steamuser"
            / "Documents"
            / "Euro Truck Simulator 2"
            / "mod"
        )
        if proton_mod_dir.is_dir():
            return proton_mod_dir

    return native_mod_dir


def format_missing_dir_hint(kind: Literal["game", "mod", "workshop"], path: Path) -> str:
    """Format an actionable hint naming the relevant ``ETS2_*_DIR`` env var and CLI flag."""
    label, env_var, cli_flag = _MISSING_DIR_HINTS[kind]
    return f"{label} does not exist: {path} (set {env_var} or pass {cli_flag} <path>)"
