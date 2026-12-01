"""Unit tests for stdlib-only bundled asset resolution and cross-platform ETS2 path discovery."""

from __future__ import annotations

import contextlib
import importlib.metadata
import importlib.resources
from collections.abc import Generator
from pathlib import Path
from typing import cast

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
    find_repo_root,
    resolve_bundled_path,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _make_fake_checkout(root: Path, *, project_name: str = "ets2-country-realism") -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "pyproject.toml").write_text(
        f'[project]\nname = "{project_name}"\nversion = "1.1.0"\n',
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


def test_version_single_sourced_1_1_0() -> None:
    assert ets2_realism.__version__ == "1.1.0"
    assert importlib.metadata.version("ets2-country-realism") == "1.1.0"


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
        assert resolved == backing_file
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
    ],
)
def test_resolve_bundled_path_rejects_invalid_relative_paths(bad_rel: str) -> None:
    with pytest.raises(ValueError):
        resolve_bundled_path(bad_rel)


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
