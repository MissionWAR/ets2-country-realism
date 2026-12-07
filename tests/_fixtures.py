"""Shared test path constants, frozen baseline container, and fixture/integrity helpers."""

from __future__ import annotations

import hashlib
import shutil
import zipfile
from collections.abc import Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from ets2_realism.baseline.models import (
    CountriesBaseline,
    FuelBoardsBaseline,
    LocalesBaseline,
    SpeedLimitsBaseline,
)
from ets2_realism.package import BuiltEditionPaths
from ets2_realism.publish.ledger import compute_workshop_canonical_sha256

REPO_ROOT: Final[Path] = Path(__file__).resolve().parent.parent
BASELINE_DIR: Final[Path] = REPO_ROOT / "data" / "baselines" / "ets2_1.62_def"
LAWS_DIR: Final[Path] = REPO_ROOT / "data" / "laws"
MAPPINGS_PATH: Final[Path] = REPO_ROOT / "data" / "mappings" / "ets2_countries.json"
ICONS_DIR: Final[Path] = REPO_ROOT / "assets" / "icons"
LOCK_PATH: Final[Path] = REPO_ROOT / "state" / "prices.lock.json"
SESSION_PACKAGE_VERSION: Final[str] = "1.62-2026.47"

__all__ = [
    "BASELINE_DIR",
    "ICONS_DIR",
    "LAWS_DIR",
    "LOCK_PATH",
    "MAPPINGS_PATH",
    "REPO_ROOT",
    "SESSION_PACKAGE_VERSION",
    "SessionBaselines",
    "assert_editions_unmutated",
    "clone_workshop",
    "rebuild_zip_with_mutations",
    "snapshot_edition_integrity",
    "snapshot_workshop_integrity",
]


@dataclass(frozen=True)
class SessionBaselines:
    """Frozen ETS2 1.62 clean-room baseline models loaded once per test session."""

    countries: CountriesBaseline
    speeds: SpeedLimitsBaseline
    locales: LocalesBaseline
    fuel_boards: FuelBoardsBaseline


def clone_workshop(src: Path, dst: Path) -> Path:
    """Clone an unpacked Workshop directory tree into an isolated destination path."""
    shutil.copytree(src, dst)
    return dst


def rebuild_zip_with_mutations(
    src_zip: Path,
    dst_zip: Path,
    *,
    overrides: Mapping[str, bytes] | None = None,
    removals: AbstractSet[str] | None = None,
    extra_entries: Sequence[tuple[zipfile.ZipInfo, bytes]] | None = None,
) -> Path:
    """Rebuild a ZIP archive with deterministic 1980-01-01 timestamps and targeted mutations."""
    effective_overrides = overrides or {}
    effective_removals = removals or set()
    effective_extras = extra_entries or ()

    with (
        zipfile.ZipFile(src_zip, "r") as zin,
        zipfile.ZipFile(dst_zip, "w", compression=zipfile.ZIP_DEFLATED) as zout,
    ):
        for info in zin.infolist():
            if info.filename in effective_removals:
                continue
            payload = effective_overrides.get(info.filename, zin.read(info.filename))
            new_info = zipfile.ZipInfo(filename=info.filename, date_time=(1980, 1, 1, 0, 0, 0))
            new_info.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(new_info, payload)
        for zinfo, payload in effective_extras:
            zout.writestr(zinfo, payload)
    return dst_zip


def snapshot_workshop_integrity(workshop_dir: Path) -> tuple[str, str]:
    """Capture ``(canonical_workshop_sha256, raw_manifest_sha256)`` for anti-mutation checks.

    Pairing ``compute_workshop_canonical_sha256()`` with the raw ``universal/manifest.sii``
    SHA-256 closes the ``package_version`` normalization blind spot in canonical hashing.
    """
    manifest_path = workshop_dir / "universal" / "manifest.sii"
    return (
        compute_workshop_canonical_sha256(workshop_dir),
        hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
    )


def snapshot_edition_integrity(info: BuiltEditionPaths) -> tuple[str, str, str]:
    """Capture ``(canonical_workshop_sha256, raw_manifest_sha256, local_zip_sha256)``."""
    canonical_sha, manifest_sha = snapshot_workshop_integrity(info.workshop_dir)
    zip_sha = hashlib.sha256(info.local_zip_path.read_bytes()).hexdigest()
    return (canonical_sha, manifest_sha, zip_sha)


def assert_editions_unmutated(
    editions: Mapping[str, BuiltEditionPaths],
    initial_editions: Mapping[str, BuiltEditionPaths],
    before_digests: Mapping[str, tuple[str, str, str]],
) -> None:
    """Assert neither the editions container nor any underlying built artifacts were mutated."""
    assert editions == initial_editions, (
        "Shared session_core_editions mapping was mutated during tests! "
        f"(before_keys={sorted(initial_editions)}, after_keys={sorted(editions)})"
    )
    for ed, info in initial_editions.items():
        after = snapshot_edition_integrity(info)
        assert after == before_digests[ed], (
            f"Shared session_core_editions[{ed!r}] was mutated during tests! "
            f"(before={before_digests[ed]}, after={after})"
        )
