"""Unit tests for stdlib-only bundled asset resolution and cross-platform ETS2 path discovery."""

from __future__ import annotations

import ast
import contextlib
import ctypes
import importlib.metadata
import importlib.resources
import sys
import tomllib
import types
from collections.abc import Callable, Generator
from pathlib import Path
from typing import Literal, Protocol, cast

import pytest

import ets2_realism
import ets2_realism.paths as paths_mod
from ets2_realism.paths import (
    DEFAULT_ALIASES_REL,
    DEFAULT_ALLOWLIST_REL,
    DEFAULT_BASELINE_REL,
    DEFAULT_CURRENCIES_REL,
    DEFAULT_ICONS_REL,
    DEFAULT_LAWS_REL,
    DEFAULT_MAPPINGS_REL,
    DEFAULT_PRICES_LOCK_REL,
    DEFAULT_TIER3_BASELINES_REL,
    ETS2_STEAM_APP_ID,
    MAX_VDF_BYTES,
    find_repo_root,
    format_missing_dir_hint,
    resolve_bundled_path,
    resolve_game_dir,
    resolve_mod_dir,
    resolve_workshop_dir,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _pyproject_version() -> str:
    raw = cast(
        dict[str, object],
        tomllib.loads((REPO_ROOT / "pyproject.toml").read_text("utf-8")),
    )
    project_obj = raw.get("project")
    assert isinstance(project_obj, dict)
    project = cast(dict[str, object], project_obj)
    version_value = project.get("version")
    assert isinstance(version_value, str)
    assert bool(version_value.strip()), "[project].version must be non-empty"
    return version_value


def _init_fallback_version() -> str:
    init_path = REPO_ROOT / "src" / "ets2_realism" / "__init__.py"
    tree = ast.parse(init_path.read_text("utf-8"), filename=str(init_path))
    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        if isinstance(node.type, ast.Name) and node.type.id == "PackageNotFoundError":
            for stmt in node.body:
                if (
                    isinstance(stmt, ast.Assign)
                    and len(stmt.targets) == 1
                    and isinstance(stmt.targets[0], ast.Name)
                    and stmt.targets[0].id == "__version__"
                    and isinstance(stmt.value, ast.Constant)
                    and isinstance(stmt.value.value, str)
                ):
                    assert bool(stmt.value.value.strip()), "Fallback __version__ must be non-empty"
                    return stmt.value.value
    raise AssertionError(
        "Could not locate PackageNotFoundError __version__ fallback in __init__.py"
    )


def _make_fake_checkout(root: Path, *, project_name: str = "ets2-country-realism") -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "pyproject.toml").write_text(
        f'[project]\nname = "{project_name}"\nversion = "{_pyproject_version()}"\n',
        encoding="utf-8",
    )
    mappings_dir = root / "data" / "mappings"
    mappings_dir.mkdir(parents=True, exist_ok=True)
    (mappings_dir / "currencies.json").write_text('{"currencies": {}}\n', encoding="utf-8")
    return root


class _FakeTraversable:
    """Minimal non-Path Traversable stub exercising importlib.resources.as_file()."""

    def __init__(self, backing: Path) -> None:
        self._backing = backing

    def joinpath(self, *descendants: str) -> _FakeTraversable:
        return _FakeTraversable(self._backing.joinpath(*descendants))

    def is_file(self) -> bool:
        return self._backing.is_file()

    def is_dir(self) -> bool:
        return self._backing.is_dir()

    @property
    def backing(self) -> Path:
        return self._backing


def test_version_single_sourced_from_pyproject() -> None:
    expected = _pyproject_version()
    assert ets2_realism.__version__ == expected
    assert importlib.metadata.version("ets2-country-realism") == expected
    assert _init_fallback_version() == expected


def test_default_rel_constants_resolve_in_live_repo() -> None:
    expected_rels = (
        (DEFAULT_LAWS_REL, "data/laws"),
        (DEFAULT_MAPPINGS_REL, "data/mappings/ets2_countries.json"),
        (DEFAULT_ALIASES_REL, "data/mappings/country_aliases.json"),
        (DEFAULT_CURRENCIES_REL, "data/mappings/currencies.json"),
        (DEFAULT_TIER3_BASELINES_REL, "data/curated/tier3_fuel_baselines.json"),
        (DEFAULT_BASELINE_REL, "data/baselines/ets2_1.62_def"),
        (DEFAULT_ICONS_REL, "assets/icons"),
        (DEFAULT_PRICES_LOCK_REL, "state/prices.lock.json"),
        (DEFAULT_ALLOWLIST_REL, "data/laws/speed_audit_allowlist.json"),
    )
    for actual, expected in expected_rels:
        assert actual == expected
        resolved = resolve_bundled_path(actual)
        assert resolved == (REPO_ROOT / actual)
        assert resolved.exists()


def test_resolve_bundled_path_explicit_returned_verbatim_even_when_missing(
    tmp_path: Path,
) -> None:
    missing_path = tmp_path / "does_not_exist" / "custom_currencies.json"
    assert resolve_bundled_path(DEFAULT_CURRENCIES_REL, explicit=missing_path) == missing_path
    assert resolve_bundled_path(DEFAULT_CURRENCIES_REL, explicit=str(missing_path)) == missing_path


def test_find_repo_root_prefers_cwd_before_module_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    alt_checkout = _make_fake_checkout(tmp_path / "alt_checkout")
    nested_cwd = alt_checkout / "sub" / "dir"
    nested_cwd.mkdir(parents=True)
    monkeypatch.chdir(nested_cwd)

    assert find_repo_root() == alt_checkout.resolve()
    resolved = resolve_bundled_path(DEFAULT_CURRENCIES_REL)
    assert resolved == (alt_checkout / "data" / "mappings" / "currencies.json").resolve()


def test_find_repo_root_rejects_unrelated_or_incomplete_repos(tmp_path: Path) -> None:
    wrong_name = _make_fake_checkout(tmp_path / "other_repo", project_name="other-package")
    assert find_repo_root(start=wrong_name) is None

    missing_currencies = tmp_path / "missing_currencies"
    missing_currencies.mkdir()
    (missing_currencies / "pyproject.toml").write_text(
        '[project]\nname = "ets2-country-realism"\n',
        encoding="utf-8",
    )
    assert find_repo_root(start=missing_currencies) is None

    broken_toml = tmp_path / "broken_toml"
    (broken_toml / "data" / "mappings").mkdir(parents=True)
    (broken_toml / "data" / "mappings" / "currencies.json").write_text("{}", encoding="utf-8")
    (broken_toml / "pyproject.toml").write_text("[project\nname = bad", encoding="utf-8")
    assert find_repo_root(start=broken_toml) is None


def test_find_repo_root_falls_back_to_module_file_from_external_cwd(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    external_dir = tmp_path / "outside_repo"
    external_dir.mkdir()
    monkeypatch.chdir(external_dir)

    assert find_repo_root() == REPO_ROOT.resolve()


def _no_repo_root(start: Path | None = None) -> Path | None:
    _ = start
    return None


def test_resolve_bundled_path_falls_back_to_wheel_path_resource(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    external_dir = tmp_path / "workdir"
    external_dir.mkdir()
    monkeypatch.chdir(external_dir)
    monkeypatch.setattr(paths_mod, "find_repo_root", _no_repo_root)

    wheel_root = tmp_path / "site_packages" / "_ets2_realism_data"
    target = wheel_root / "data" / "mappings" / "currencies.json"
    target.parent.mkdir(parents=True)
    target.write_text('{"currencies": {}}\n', encoding="utf-8")

    def _fake_files(pkg: str) -> Path:
        assert pkg == "_ets2_realism_data"
        return wheel_root

    monkeypatch.setattr(importlib.resources, "files", _fake_files)

    resolved = resolve_bundled_path(DEFAULT_CURRENCIES_REL)
    assert resolved == target


def test_resolve_bundled_path_materializes_non_path_traversable_via_exit_stack(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    external_dir = tmp_path / "workdir"
    external_dir.mkdir()
    monkeypatch.chdir(external_dir)
    monkeypatch.setattr(paths_mod, "find_repo_root", _no_repo_root)

    backing_root = tmp_path / "zip_extract"
    backing_file = backing_root / "data" / "mappings" / "currencies.json"
    backing_file.parent.mkdir(parents=True)
    backing_file.write_text('{"currencies": {}}\n', encoding="utf-8")

    entered: list[Path] = []
    exited: list[Path] = []

    @contextlib.contextmanager
    def _fake_as_file(traversable: object) -> Generator[Path]:
        stub = cast(_FakeTraversable, traversable)
        entered.append(stub.backing)
        try:
            yield stub.backing
        finally:
            exited.append(stub.backing)

    def _fake_files(pkg: str) -> _FakeTraversable:
        assert pkg == "_ets2_realism_data"
        return _FakeTraversable(backing_root)

    local_stack = contextlib.ExitStack()
    monkeypatch.setattr(paths_mod, "_RESOURCE_EXIT_STACK", local_stack)
    monkeypatch.setattr(importlib.resources, "files", _fake_files)
    monkeypatch.setattr(importlib.resources, "as_file", _fake_as_file)

    try:
        resolved = resolve_bundled_path(DEFAULT_CURRENCIES_REL)
        resolved_again = resolve_bundled_path(DEFAULT_CURRENCIES_REL)
        resolved_third = resolve_bundled_path(DEFAULT_CURRENCIES_REL)
        assert resolved == backing_file
        assert resolved_again == backing_file
        assert resolved_third == backing_file
        # MD-02: materialized strictly once per ExitStack (cached under lock).
        assert entered == [backing_file]
        # Must remain alive in the process ExitStack until stack closes.
        assert exited == []
    finally:
        local_stack.close()

    assert exited == [backing_file]


@pytest.mark.parametrize(
    "bad_rel",
    [
        "",
        "/",
        "///",
        "../secret.json",
        "data/../laws/countries",
        "data/mappings/currencies\x00.json",
        "C:/Windows/win.ini",
        "C:secret.json",
        "data/mappings/currencies.json:stream",
    ],
)
def test_resolve_bundled_path_rejects_invalid_relative_paths(bad_rel: str) -> None:
    with pytest.raises(ValueError):
        resolve_bundled_path(bad_rel)


def test_review_md01_resolve_bundled_path_enforces_root_containment(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """MD-01: resolve_bundled_path rejects resolved paths escaping repo_root or data_root."""
    outside_file = tmp_path / "outside.json"
    outside_file.write_text("{}", encoding="utf-8")

    # 1. Repo checkout branch containment check
    fake_repo = _make_fake_checkout(tmp_path / "repo_checkout")
    repo_currencies = (fake_repo / "data" / "mappings" / "currencies.json").resolve()
    real_resolve = Path.resolve

    def _escaping_repo_resolve(self: Path, strict: bool = False) -> Path:
        resolved = real_resolve(self, strict=strict)
        if resolved == repo_currencies:
            return outside_file.resolve()
        return resolved

    def _fake_repo_root(start: Path | None = None) -> Path | None:
        _ = start
        return fake_repo

    monkeypatch.setattr(paths_mod, "find_repo_root", _fake_repo_root)
    monkeypatch.setattr(Path, "resolve", _escaping_repo_resolve)
    with pytest.raises(ValueError, match="escapes checkout root"):
        resolve_bundled_path(DEFAULT_CURRENCIES_REL)

    # 2. Path-backed _ets2_realism_data branch containment check
    wheel_root = tmp_path / "wheel_data"
    wheel_currencies = wheel_root / "data" / "mappings" / "currencies.json"
    wheel_currencies.parent.mkdir(parents=True)
    wheel_currencies.write_text("{}", encoding="utf-8")
    resolved_wheel_currencies = real_resolve(wheel_currencies)

    def _escaping_wheel_resolve(self: Path, strict: bool = False) -> Path:
        resolved = real_resolve(self, strict=strict)
        if resolved == resolved_wheel_currencies:
            return outside_file.resolve()
        return resolved

    def _fake_wheel_files(pkg: str) -> Path:
        assert pkg == "_ets2_realism_data"
        return wheel_root

    monkeypatch.setattr(paths_mod, "find_repo_root", _no_repo_root)
    monkeypatch.setattr(importlib.resources, "files", _fake_wheel_files)
    monkeypatch.setattr(Path, "resolve", _escaping_wheel_resolve)
    with pytest.raises(ValueError, match="escapes package root"):
        resolve_bundled_path(DEFAULT_CURRENCIES_REL)


def test_resolve_bundled_path_missing_resource_raises_clear_file_not_found(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(paths_mod, "find_repo_root", _no_repo_root)

    def _raise_missing(pkg: str) -> object:
        raise ModuleNotFoundError(f"No module named {pkg!r}")

    monkeypatch.setattr(importlib.resources, "files", _raise_missing)

    with pytest.raises(FileNotFoundError, match=r"data/mappings/currencies\.json"):
        resolve_bundled_path(DEFAULT_CURRENCIES_REL)

    # Also test when _ets2_realism_data exists as a Path, but the requested file is absent.
    empty_wheel_root = tmp_path / "empty_wheel_data"
    empty_wheel_root.mkdir()

    def _empty_files(pkg: str) -> Path:
        assert pkg == "_ets2_realism_data"
        return empty_wheel_root

    monkeypatch.setattr(importlib.resources, "files", _empty_files)

    with pytest.raises(FileNotFoundError, match=r"data/mappings/currencies\.json"):
        resolve_bundled_path(DEFAULT_CURRENCIES_REL)


# ---------------------------------------------------------------------------
# Part B: Bounded libraryfolders.vdf parser & security controls (D-07, T-07-01, T-07-02)
# ---------------------------------------------------------------------------


def test_parse_library_folders_vdf_nested_priority_unescape_and_unc_nul_rejection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_ets2_env(monkeypatch)
    steam_root = tmp_path / "SteamRoot"
    vdf_path = steam_root / "steamapps" / "libraryfolders.vdf"
    vdf_path.parent.mkdir(parents=True)

    lib_primary = tmp_path / "PrimarySteam"
    lib_ets2 = tmp_path / "GamesLib"
    for lib in (lib_primary, lib_ets2):
        game_dir = lib / "steamapps" / "common" / "Euro Truck Simulator 2"
        game_dir.mkdir(parents=True)
        (game_dir / "def.scs").write_bytes(b"SCS#")

    primary_vdf = str(lib_primary).replace("\\", "\\\\")
    ets2_vdf = str(lib_ets2).replace("\\", "\\\\")

    vdf_text = (
        '"libraryfolders"\n'
        "{\n"
        '    // comment with "ignored" { braces }\n'
        '    "0"\n'
        "    {\n"
        f'        "path"      "{primary_vdf}"\n'
        '        "apps"\n'
        "        {\n"
        '            "730"   "12345"\n'
        "        }\n"
        "    }\n"
        '    "1"\n'
        "    {\n"
        '        "path"      "\\\\\\\\evil-server\\\\share\\\\Steam"\n'
        '        "apps"\n'
        "        {\n"
        f'            "{ETS2_STEAM_APP_ID}"   "999"\n'
        "        }\n"
        "    }\n"
        '    "2"\n'
        "    {\n"
        '        "path"      "//evil-server/share/Steam"\n'
        "    }\n"
        '    "3"\n'
        "    {\n"
        '        "path"      "C:\\\\Bad\x00Path\\\\Steam"\n'
        "    }\n"
        '    "4"\n'
        "    {\n"
        '        "apps"\n'
        "        {\n"
        f'            "{ETS2_STEAM_APP_ID}"   "55555"\n'
        "        }\n"
        f'        "path"      "{ets2_vdf}"\n'
        "    }\n"
        "}\n"
    )
    vdf_path.write_text(vdf_text, encoding="utf-8")

    def _fake_roots() -> list[Path]:
        return [steam_root]

    monkeypatch.setattr(paths_mod, "_discover_steam_roots", _fake_roots)

    # Slot 4 (AppID 227300) must beat Slot 0, while UNC/NUL slots 1..3 are ignored.
    assert resolve_game_dir() == lib_ets2 / "steamapps" / "common" / "Euro Truck Simulator 2"

    # Removing lib_ets2's install falls back to Slot 0 (lib_primary).
    (lib_ets2 / "steamapps" / "common" / "Euro Truck Simulator 2" / "def.scs").unlink()
    (lib_ets2 / "steamapps" / "common" / "Euro Truck Simulator 2").rmdir()
    assert resolve_game_dir() == lib_primary / "steamapps" / "common" / "Euro Truck Simulator 2"

    # Verify single-pass VDF unescaping does not double-unescape \\".
    unescape = cast(Callable[[str], str], vars(paths_mod)["_unescape_vdf_string"])
    assert unescape(r"C:\\Steam\\Lib") == r"C:\Steam\Lib"
    assert unescape(r'A\\"B') == r"A\"B"

    # Verify UNC and NUL rejection directly as well (including mixed slashes for POSIX parity).
    is_safe = cast(Callable[[str], bool], vars(paths_mod)["_is_safe_local_vdf_path"])
    assert not is_safe(r"\\evil-server\share\Steam")
    assert not is_safe("//evil-server/share/Steam")
    assert not is_safe(r"\/evil-server\share\Steam")
    assert not is_safe(r"/\evil-server\share\Steam")
    assert not is_safe(r"\/?\UNC\evil-server\share")
    assert not is_safe("C:\\Bad\x00Path\\Steam")
    assert not is_safe("   ")
    assert is_safe(str(lib_ets2))


def test_review_lo02_vdf_mixed_slash_unc_posix_and_unicode_digit_slot_rejection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """LO-02: mixed-slash UNC rejected even with empty POSIX drive; non-ASCII digit keys ignored."""
    from pathlib import PurePosixPath

    is_safe = cast(Callable[[str], bool], vars(paths_mod)["_is_safe_local_vdf_path"])
    parse_vdf = cast(
        Callable[[Path], tuple[list[Path], list[Path]]],
        vars(paths_mod)["_parse_library_folders_vdf"],
    )

    # Simulate POSIX where Path(...).drive is always "".
    monkeypatch.setattr(paths_mod, "Path", PurePosixPath)
    for bad_unc in (
        r"\\evil\share",
        "//evil/share",
        r"\/evil\share",
        r"/\evil\share",
        r"\/?\UNC\evil\share",
    ):
        assert not is_safe(bad_unc), f"Expected UNC path to be rejected on POSIX: {bad_unc!r}"
    monkeypatch.undo()

    vdf_path = tmp_path / "libraryfolders.vdf"
    valid_lib = tmp_path / "ValidLib"
    ignored_flat_lib = tmp_path / "UnicodeFlatLib"
    ignored_nested_lib = tmp_path / "UnicodeNestedLib"
    vdf_path.write_text(
        '"libraryfolders"\n'
        "{\n"
        f'    "²" "{str(ignored_flat_lib).replace("\\", "\\\\")}"\n'
        '    "٢"\n'
        "    {\n"
        f'        "path" "{str(ignored_nested_lib).replace("\\", "\\\\")}"\n'
        '        "apps"\n'
        "        {\n"
        f'            "{ETS2_STEAM_APP_ID}" "1"\n'
        "        }\n"
        "    }\n"
        '    "0"\n'
        "    {\n"
        f'        "path" "{str(valid_lib).replace("\\", "\\\\")}"\n'
        '        "apps"\n'
        "        {\n"
        f'            "{ETS2_STEAM_APP_ID}" "1"\n'
        "        }\n"
        "    }\n"
        "}\n",
        encoding="utf-8",
    )
    priority_libs, other_libs = parse_vdf(vdf_path)
    assert priority_libs == [valid_lib]
    assert other_libs == []


def test_parse_library_folders_vdf_legacy_flat_syntax(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_ets2_env(monkeypatch)
    steam_root = tmp_path / "SteamRoot"
    # Place under config/libraryfolders.vdf to verify both Steam VDF locations are scanned.
    vdf_path = steam_root / "config" / "libraryfolders.vdf"
    vdf_path.parent.mkdir(parents=True)

    lib1 = tmp_path / "LegacyLib1"
    lib2 = tmp_path / "LegacyLib2"
    lib2_game = lib2 / "steamapps" / "common" / "Euro Truck Simulator 2"
    lib2_game.mkdir(parents=True)
    (lib2_game / "def.scs").write_bytes(b"SCS#")

    lib1_vdf = str(lib1).replace("\\", "\\\\")
    lib2_vdf = str(lib2).replace("\\", "\\\\")

    vdf_path.write_text(
        '"LibraryFolders"\n'
        "{\n"
        '    "TimeNextStatsReport"   "1600000000"\n'
        '    "ContentStatsID"        "-999999"\n'
        f'    "1"     "{lib1_vdf}"\n'
        '    "2"     "\\\\\\\\unc-host\\\\share"\n'
        f'    "3"     "{lib2_vdf}"\n'
        "}\n",
        encoding="utf-8",
    )

    def _fake_roots() -> list[Path]:
        return [steam_root]

    monkeypatch.setattr(paths_mod, "_discover_steam_roots", _fake_roots)
    assert resolve_game_dir() == lib2_game


def test_read_vdf_bounded_enforces_1_mib_cap_and_64k_chunks(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_ets2_env(monkeypatch)
    steam_root = tmp_path / "SteamRoot"
    oversized = steam_root / "steamapps" / "libraryfolders.vdf"
    oversized.parent.mkdir(parents=True)
    oversized.write_bytes(b"a" * (MAX_VDF_BYTES + 128))

    read_sizes: list[int] = []
    real_open = cast(Callable[..., object], Path.open)

    class _BinaryHandle(Protocol):
        def read(self, size: int = -1) -> bytes: ...
        def close(self) -> None: ...

    class _SpyBinaryHandle:
        def __init__(self, inner: _BinaryHandle) -> None:
            self._inner = inner

        def read(self, size: int = -1) -> bytes:
            read_sizes.append(size)
            return self._inner.read(size)

        def __enter__(self) -> _SpyBinaryHandle:
            return self

        def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
            self._inner.close()

    def _spy_open(
        self: Path,
        mode: str = "r",
        buffering: int = -1,
        encoding: str | None = None,
        errors: str | None = None,
        newline: str | None = None,
    ) -> object:
        fh = real_open(
            self,
            mode,
            buffering=buffering,
            encoding=encoding,
            errors=errors,
            newline=newline,
        )
        if self == oversized and "b" in mode:
            return _SpyBinaryHandle(cast(_BinaryHandle, fh))
        return fh

    def _fake_roots() -> list[Path]:
        return [steam_root]

    def _fake_canonical() -> Path:
        return steam_root

    monkeypatch.setattr(Path, "open", _spy_open)
    monkeypatch.setattr(paths_mod, "_discover_steam_roots", _fake_roots)
    monkeypatch.setattr(paths_mod, "_canonical_steam_root", _fake_canonical)

    # Oversized VDF is skipped safely, falling back to canonical Steam root without crashing.
    assert resolve_game_dir() == steam_root / "steamapps" / "common" / "Euro Truck Simulator 2"
    assert read_sizes
    assert all(0 < sz <= 65536 for sz in read_sizes)
    assert sum(read_sizes) <= MAX_VDF_BYTES + 65536


# ---------------------------------------------------------------------------
# Part C: Cross-platform Steam, Game, Workshop & mod/ discovery (D-07, D-08)
# ---------------------------------------------------------------------------


def _clear_ets2_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("ETS2_GAME_DIR", "ETS2_MOD_DIR", "ETS2_WORKSHOP_DIR", "XDG_DATA_HOME"):
        monkeypatch.delenv(var, raising=False)


def test_resolve_game_dir_precedence_and_def_scs_preference(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_ets2_env(monkeypatch)

    explicit_dir = tmp_path / "explicit_game"
    env_dir = tmp_path / "env_game"

    # Explicit always wins (keyword argument game_dir= preserved).
    monkeypatch.setenv("ETS2_GAME_DIR", str(env_dir))
    assert resolve_game_dir(game_dir=explicit_dir) == explicit_dir
    assert resolve_game_dir(game_dir=str(explicit_dir)) == explicit_dir

    # Env wins over auto-discovery.
    assert resolve_game_dir() == env_dir
    monkeypatch.delenv("ETS2_GAME_DIR")

    # Auto-discovery prefers library with def.scs over an earlier directory without def.scs.
    lib_empty = tmp_path / "lib_empty"
    (lib_empty / "steamapps" / "common" / "Euro Truck Simulator 2").mkdir(parents=True)
    lib_real = tmp_path / "lib_real"
    real_game = lib_real / "steamapps" / "common" / "Euro Truck Simulator 2"
    real_game.mkdir(parents=True)
    (real_game / "def.scs").write_bytes(b"SCS#")

    def _fake_libs() -> list[Path]:
        return [lib_empty, lib_real]

    monkeypatch.setattr(paths_mod, "_discover_steam_libraries", _fake_libs)
    assert resolve_game_dir() == real_game

    # Secondary pass falls back to existing game dir when def.scs is absent.
    (real_game / "def.scs").unlink()
    assert resolve_game_dir() == lib_empty / "steamapps" / "common" / "Euro Truck Simulator 2"

    # Canonical default when no library contains the game dir.
    canonical_steam = tmp_path / "canonical_steam"

    def _no_libs() -> list[Path]:
        return []

    def _fake_canonical() -> Path:
        return canonical_steam

    monkeypatch.setattr(paths_mod, "_discover_steam_libraries", _no_libs)
    monkeypatch.setattr(paths_mod, "_canonical_steam_root", _fake_canonical)
    assert resolve_game_dir() == canonical_steam / "steamapps" / "common" / "Euro Truck Simulator 2"


def test_resolve_workshop_dir_precedence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_ets2_env(monkeypatch)

    explicit_ws = tmp_path / "explicit_ws"
    env_ws = tmp_path / "env_ws"
    monkeypatch.setenv("ETS2_WORKSHOP_DIR", str(env_ws))
    assert resolve_workshop_dir(explicit_ws) == explicit_ws
    assert resolve_workshop_dir() == env_ws
    monkeypatch.delenv("ETS2_WORKSHOP_DIR")

    # Sibling of game_dir wins over general VDF discovery.
    game_lib = tmp_path / "game_lib" / "steamapps"
    game_dir = game_lib / "common" / "Euro Truck Simulator 2"
    game_dir.mkdir(parents=True)
    sibling_ws = game_lib / "workshop" / "content" / ETS2_STEAM_APP_ID
    sibling_ws.mkdir(parents=True)

    other_lib = tmp_path / "other_lib"
    other_ws = other_lib / "steamapps" / "workshop" / "content" / ETS2_STEAM_APP_ID
    other_ws.mkdir(parents=True)

    def _fake_libs() -> list[Path]:
        return [other_lib]

    monkeypatch.setattr(paths_mod, "_discover_steam_libraries", _fake_libs)
    assert resolve_workshop_dir(game_dir=game_dir) == sibling_ws.resolve()

    # Without game_dir, falls back to VDF-discovered library.
    assert resolve_workshop_dir() == other_ws

    # When no discovered workshop dir exists, returns canonical default.
    canonical_steam = tmp_path / "canonical_steam"

    def _no_libs() -> list[Path]:
        return []

    def _fake_canonical() -> Path:
        return canonical_steam

    monkeypatch.setattr(paths_mod, "_discover_steam_libraries", _no_libs)
    monkeypatch.setattr(paths_mod, "_canonical_steam_root", _fake_canonical)
    assert (
        resolve_workshop_dir()
        == canonical_steam / "steamapps" / "workshop" / "content" / ETS2_STEAM_APP_ID
    )


def test_windows_winreg_discovery_and_unc_filtering(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_ets2_env(monkeypatch)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("PROGRAMFILES(X86)", str(tmp_path / "empty_pf_x86"))
    monkeypatch.setenv("PROGRAMFILES", str(tmp_path / "empty_pf"))

    hkcu_steam = tmp_path / "SteamHKCU"
    hklm_steam = tmp_path / "SteamHKLM"

    registry_map: dict[tuple[int, str, str], object] = {
        (1, r"Software\Valve\Steam", "SteamPath"): str(hkcu_steam),
        (2, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"): r"\\unc-server\share\Steam",
        (2, r"SOFTWARE\Valve\Steam", "InstallPath"): str(hklm_steam),
    }

    class _FakeKey:
        def __init__(self, hive: int, subkey: str) -> None:
            self.hive = hive
            self.subkey = subkey

        def __enter__(self) -> _FakeKey:
            return self

        def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
            return None

    class _FakeWinregModule(types.ModuleType):
        HKEY_CURRENT_USER: int = 1
        HKEY_LOCAL_MACHINE: int = 2

        @staticmethod
        def OpenKey(hive: int, subkey: str) -> _FakeKey:
            return _FakeKey(hive, subkey)

        @staticmethod
        def QueryValueEx(key: _FakeKey, value_name: str) -> tuple[object, int]:
            lookup = (key.hive, key.subkey, value_name)
            if lookup not in registry_map:
                raise OSError("not found")
            return (registry_map[lookup], 1)

    monkeypatch.setitem(sys.modules, "winreg", _FakeWinregModule("winreg"))

    get_reg_roots = cast(Callable[[], list[Path]], vars(paths_mod)["_windows_steam_registry_roots"])
    assert get_reg_roots() == [hkcu_steam, hklm_steam]

    # Also verify end-to-end game discovery uses the registry-discovered HKLM Steam root.
    hklm_game = hklm_steam / "steamapps" / "common" / "Euro Truck Simulator 2"
    hklm_game.mkdir(parents=True)
    (hklm_game / "def.scs").write_bytes(b"SCS#")
    assert resolve_game_dir() == hklm_game


def test_windows_documents_known_folder_and_cotaskmemfree_cleanup(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_ets2_env(monkeypatch)
    monkeypatch.setattr(sys, "platform", "win32")

    onedrive_docs = tmp_path / "OneDrive" / "Documents"
    home_dir = tmp_path / "UserHome"

    def _fake_home() -> Path:
        return home_dir

    monkeypatch.setattr(Path, "home", _fake_home)

    freed_pointers: list[int] = []
    fake_ptr_addr = 0x12345678
    hresult_to_return = 0

    def _fake_win_dll(name: str) -> str:
        return name

    def _fake_byref(obj: object) -> object:
        return obj

    def _fake_winfunctype(
        restype: object,
        *argtypes: object,
    ) -> Callable[[tuple[str, str]], Callable[..., object]]:
        _ = (restype, argtypes)

        def _factory(spec: tuple[str, str]) -> Callable[..., object]:
            func_name, _dll = spec
            if func_name == "CoTaskMemFree":

                def _co_free(ptr: ctypes.c_void_p) -> None:
                    if ptr.value is not None:
                        freed_pointers.append(int(ptr.value))

                return _co_free

            def _sh_get(
                guid_ref: object,
                flags: int,
                token: object,
                out_ptr_ref: object,
            ) -> int:
                _ = (guid_ref, flags, token)
                target_ptr = cast(ctypes.c_void_p, out_ptr_ref)
                target_ptr.value = fake_ptr_addr if hresult_to_return == 0 else 0
                return hresult_to_return

            return _sh_get

        return _factory

    def _fake_wstring_at(addr: int) -> str:
        assert addr == fake_ptr_addr
        return str(onedrive_docs)

    monkeypatch.setattr(ctypes, "WinDLL", _fake_win_dll, raising=False)
    monkeypatch.setattr(ctypes, "WINFUNCTYPE", _fake_winfunctype, raising=False)
    monkeypatch.setattr(ctypes, "byref", _fake_byref)
    monkeypatch.setattr(ctypes, "wstring_at", _fake_wstring_at)

    # Relocated OneDrive Documents path returned and CoTaskMemFree called.
    assert resolve_mod_dir() == onedrive_docs / "Euro Truck Simulator 2" / "mod"
    assert freed_pointers == [fake_ptr_addr]

    # Non-zero HRESULT falls back cleanly to Path.home() / "Documents".
    freed_pointers.clear()
    hresult_to_return = -2147467259
    assert resolve_mod_dir() == home_dir / "Documents" / "Euro Truck Simulator 2" / "mod"
    assert freed_pointers == []


def test_macos_steam_and_mod_dir_discovery(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_ets2_env(monkeypatch)
    monkeypatch.setattr(sys, "platform", "darwin")
    fake_home = tmp_path / "mac_home"

    def _fake_home() -> Path:
        return fake_home

    monkeypatch.setattr(Path, "home", _fake_home)

    assert (
        resolve_mod_dir()
        == fake_home / "Library" / "Application Support" / "Euro Truck Simulator 2" / "mod"
    )
    discover_roots = cast(Callable[[], list[Path]], vars(paths_mod)["_discover_steam_roots"])
    assert discover_roots() == [fake_home / "Library" / "Application Support" / "Steam"]
    assert (
        resolve_game_dir()
        == fake_home
        / "Library"
        / "Application Support"
        / "Steam"
        / "steamapps"
        / "common"
        / "Euro Truck Simulator 2"
    )


def test_linux_xdg_flatpak_snap_and_proton_discovery(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_ets2_env(monkeypatch)
    monkeypatch.setattr(sys, "platform", "linux")
    fake_home = tmp_path / "linux_home"
    xdg_data = tmp_path / "xdg_data"

    def _fake_home() -> Path:
        return fake_home

    monkeypatch.setattr(Path, "home", _fake_home)
    monkeypatch.setenv("XDG_DATA_HOME", str(xdg_data))

    discover_roots = cast(Callable[[], list[Path]], vars(paths_mod)["_discover_steam_roots"])
    roots = discover_roots()
    assert roots == [
        xdg_data / "Steam",
        fake_home / ".local" / "share" / "Steam",
        fake_home / ".steam" / "steam",
        fake_home / ".steam" / "root",
        fake_home / ".var" / "app" / "com.valvesoftware.Steam" / ".local" / "share" / "Steam",
        fake_home / "snap" / "steam" / "common" / ".local" / "share" / "Steam",
    ]

    # When neither native nor Proton exists, return XDG canonical native mod dir.
    native_mod = xdg_data / "Euro Truck Simulator 2" / "mod"
    assert resolve_mod_dir() == native_mod

    # When Proton compatdata mod dir exists inside Flatpak Steam library, use Proton fallback.
    flatpak_steam = (
        fake_home / ".var" / "app" / "com.valvesoftware.Steam" / ".local" / "share" / "Steam"
    )
    proton_mod = (
        flatpak_steam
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
    proton_mod.mkdir(parents=True)
    assert resolve_mod_dir() == proton_mod

    # When native Linux mod dir also exists, native wins over Proton.
    native_mod.mkdir(parents=True)
    assert resolve_mod_dir() == native_mod

    # Explicit and ETS2_MOD_DIR precedence still override everything.
    env_mod = tmp_path / "custom_env_mod"
    explicit_mod = tmp_path / "custom_explicit_mod"
    monkeypatch.setenv("ETS2_MOD_DIR", str(env_mod))
    assert resolve_mod_dir() == env_mod
    assert resolve_mod_dir(explicit_mod) == explicit_mod

    # Snap Steam library game discovery when XDG_DATA_HOME is unset.
    monkeypatch.delenv("XDG_DATA_HOME")
    snap_game = (
        fake_home
        / "snap"
        / "steam"
        / "common"
        / ".local"
        / "share"
        / "Steam"
        / "steamapps"
        / "common"
        / "Euro Truck Simulator 2"
    )
    snap_game.mkdir(parents=True)
    (snap_game / "def.scs").write_bytes(b"SCS#")
    assert resolve_game_dir() == snap_game


@pytest.mark.parametrize(
    ("kind", "expected_env", "expected_flag"),
    [
        ("game", "ETS2_GAME_DIR", "--game-dir"),
        ("mod", "ETS2_MOD_DIR", "--mod-dir"),
        ("workshop", "ETS2_WORKSHOP_DIR", "--workshop-dir"),
    ],
)
def test_format_missing_dir_hint_mentions_env_and_cli_flag(
    tmp_path: Path,
    kind: Literal["game", "mod", "workshop"],
    expected_env: str,
    expected_flag: str,
) -> None:
    missing = tmp_path / "missing_dir"
    hint = format_missing_dir_hint(kind, missing)
    assert str(missing) in hint
    assert expected_env in hint
    assert expected_flag in hint
