"""Contract tests for shared read-only session fixtures and anti-mutation integrity guards."""

from __future__ import annotations

import dataclasses
import hashlib
import zipfile
from pathlib import Path

import pytest

from ets2_realism.package import BuiltEditionPaths
from ets2_realism.registry import LawRegistryBundle
from ets2_realism.validate import validate_workshop_package
from tests._fixtures import (
    BASELINE_DIR,
    SESSION_PACKAGE_VERSION,
    SessionBaselines,
    assert_editions_unmutated,
    clone_workshop,
    rebuild_zip_with_mutations,
    snapshot_edition_integrity,
    snapshot_workshop_integrity,
)


def test_session_baselines_loads_all_four_ets2_162_baselines(
    session_baselines: SessionBaselines,
) -> None:
    assert isinstance(session_baselines, SessionBaselines)
    assert len(session_baselines.countries.countries) == 36
    assert len(session_baselines.speeds.speed_limits) == 36
    assert len(session_baselines.locales.active_locales) == 43
    assert len(session_baselines.fuel_boards.boards) == 461

    field_name = "countries"
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(session_baselines, field_name, session_baselines.countries)


def test_session_law_registry_loads_225_countries(
    session_law_registry: LawRegistryBundle,
) -> None:
    assert isinstance(session_law_registry, LawRegistryBundle)
    assert len(session_law_registry.laws_by_iso2) == 225
    assert len(session_law_registry.mappings.countries) == 225


def test_session_core_editions_builds_both_seasons_with_session_version(
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    assert set(session_core_editions.keys()) == {"summer", "winter"}
    for edition in ("summer", "winter"):
        info = session_core_editions[edition]
        assert info.package_version == SESSION_PACKAGE_VERSION
        assert info.package_version == "1.62-2026.47"
        assert info.workshop_dir.is_dir()
        assert info.local_zip_path.is_file()

        canonical_sha, manifest_sha, zip_sha = snapshot_edition_integrity(info)
        assert len(canonical_sha) == 64
        assert len(manifest_sha) == 64
        assert zip_sha == info.local_zip_sha256

        report = validate_workshop_package(info.workshop_dir, baseline_dir=BASELINE_DIR)
        assert report.ok is True, report.issues


def test_session_minimal_workshop_summer_has_76_files_and_validates_without_baseline(
    session_minimal_workshop_summer: Path,
) -> None:
    assert session_minimal_workshop_summer.is_dir()
    assert not (session_minimal_workshop_summer / "universal" / "def" / "sign" / "board").exists()
    assert not (session_minimal_workshop_summer / "universal" / "locale").exists()

    files = [p for p in session_minimal_workshop_summer.rglob("*") if p.is_file()]
    assert len(files) == 76

    report = validate_workshop_package(session_minimal_workshop_summer, baseline_dir=None)
    assert report.ok is True, report.issues


def test_clone_workshop_isolates_mutations_from_source(
    session_minimal_workshop_summer: Path,
    tmp_path: Path,
) -> None:
    before_src = snapshot_workshop_integrity(session_minimal_workshop_summer)
    cloned = clone_workshop(session_minimal_workshop_summer, tmp_path / "cloned_ws")
    assert cloned.is_dir()
    assert snapshot_workshop_integrity(cloned) == before_src

    target_sui = cloned / "universal" / "def" / "country" / "germany.sui"
    target_sui.write_bytes(target_sui.read_bytes() + b"\n# isolated mutation\n")

    assert snapshot_workshop_integrity(session_minimal_workshop_summer) == before_src
    assert snapshot_workshop_integrity(cloned) != before_src


def test_snapshot_workshop_integrity_detects_content_and_manifest_version_mutations(
    session_minimal_workshop_summer: Path,
    tmp_path: Path,
) -> None:
    # 1. Country file byte mutation changes canonical digest.
    clone_content = clone_workshop(session_minimal_workshop_summer, tmp_path / "mut_content")
    before_canonical, before_manifest = snapshot_workshop_integrity(clone_content)

    country_sui = clone_content / "universal" / "def" / "country" / "france.sui"
    raw_country = country_sui.read_bytes()
    mutated_byte = bytes([raw_country[-1] ^ 0x01])
    country_sui.write_bytes(raw_country[:-1] + mutated_byte)

    after_canonical, after_manifest = snapshot_workshop_integrity(clone_content)
    assert after_canonical != before_canonical
    assert after_manifest == before_manifest
    assert (after_canonical, after_manifest) != (before_canonical, before_manifest)

    # 2. package_version-only edit in universal/manifest.sii is invisible to canonical SHA-256
    #    but caught by the paired raw universal/manifest.sii SHA-256 digest.
    clone_ver = clone_workshop(session_minimal_workshop_summer, tmp_path / "mut_version")
    v_before_canonical, v_before_manifest = snapshot_workshop_integrity(clone_ver)

    manifest_path = clone_ver / "universal" / "manifest.sii"
    manifest_text = manifest_path.read_text("utf-8")
    assert SESSION_PACKAGE_VERSION in manifest_text
    manifest_path.write_text(
        manifest_text.replace(SESSION_PACKAGE_VERSION, "1.62-2099.01", 1),
        encoding="utf-8",
        newline="\n",
    )

    v_after_canonical, v_after_manifest = snapshot_workshop_integrity(clone_ver)
    assert v_after_canonical == v_before_canonical
    assert v_after_manifest != v_before_manifest
    assert (v_after_canonical, v_after_manifest) != (v_before_canonical, v_before_manifest)


def test_rebuild_zip_with_mutations_supports_overrides_removals_and_extras(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: Path,
) -> None:
    src_zip = session_core_editions["summer"].local_zip_path
    src_sha_before = hashlib.sha256(src_zip.read_bytes()).hexdigest()

    extra_info = zipfile.ZipInfo(filename="extra.txt", date_time=(1980, 1, 1, 0, 0, 0))
    extra_info.compress_type = zipfile.ZIP_DEFLATED
    dst_zip = rebuild_zip_with_mutations(
        src_zip,
        tmp_path / "mutated.zip",
        overrides={"description.txt": b"mutated description\n"},
        removals={"def/country/france.sui"},
        extra_entries=[(extra_info, b"extra payload\n")],
    )

    assert dst_zip.is_file()
    assert hashlib.sha256(src_zip.read_bytes()).hexdigest() == src_sha_before

    with zipfile.ZipFile(dst_zip, "r") as zf:
        names = set(zf.namelist())
        assert "def/country/france.sui" not in names
        assert "extra.txt" in names
        assert zf.read("description.txt") == b"mutated description\n"
        assert zf.read("extra.txt") == b"extra payload\n"
        assert zf.getinfo("description.txt").date_time == (1980, 1, 1, 0, 0, 0)


def test_assert_editions_unmutated_detects_container_pop_and_key_replacement(
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    """IN-01: teardown guard catches dict pop/replacement in addition to file mutations."""
    initial = dict(session_core_editions)
    before = {ed: snapshot_edition_integrity(info) for ed, info in initial.items()}

    # Unmodified shallow copy passes cleanly.
    clean_copy = dict(initial)
    assert_editions_unmutated(clean_copy, initial, before)

    # Removing a key triggers tamper-evidence assertion.
    popped = dict(initial)
    popped.pop("winter")
    with pytest.raises(AssertionError, match="mapping was mutated"):
        assert_editions_unmutated(popped, initial, before)

    # Replacing a value triggers tamper-evidence assertion.
    swapped = dict(initial)
    swapped["summer"] = initial["winter"]
    with pytest.raises(AssertionError, match="mapping was mutated"):
        assert_editions_unmutated(swapped, initial, before)
