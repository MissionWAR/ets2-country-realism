"""Package-independent Offline SCS Workshop Validator for unpacked roots and local ZIPs."""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from typing import Final

from ets2_realism.baseline.models import (
    CountriesBaseline,
    FuelBoardsBaseline,
    LocalesBaseline,
    SpeedLimitsBaseline,
)
from ets2_realism.sii.lexer import SiiUnitBlock, unquote_sii_string
from ets2_realism.validate._contents import (
    ALLOWED_SCS_ASSET_EXTENSIONS,
    EXPECTED_CORE_COUNTRY_SLUGS,
    FORBIDDEN_EXTENSIONS,
    FORBIDDEN_TOTEM_EXTENSIONS,
    _dispatch_profile_invariants,  # pyright: ignore[reportPrivateUsage]
    _has_unsafe_raw_path,  # pyright: ignore[reportPrivateUsage]
    _validate_package_contents,  # pyright: ignore[reportPrivateUsage]
)
from ets2_realism.validate._manifest import (
    ALLOWED_MANIFEST_ATTRS,
    MAX_DESCRIPTION_BYTES,
    MAX_ICON_BYTES,
    MAX_ICON_PIXELS,
    REQUIRED_ICON_SIZE,
    VALID_SCS_CATEGORIES,
    _detect_unsupported_binary_magic,  # pyright: ignore[reportPrivateUsage]
    _parse_and_record_sii_hygiene,  # pyright: ignore[reportPrivateUsage]
)
from ets2_realism.validate.invariants import check_license_taint_bytes
from ets2_realism.validate.models import PackageProfile, ValidationCollector, ValidationReport
from ets2_realism.vfs.dir_archive import DirectoryArchive
from ets2_realism.vfs.types import normalize_vfs_path
from ets2_realism.vfs.zip_archive import ZipArchive

__all__ = [
    "ALLOWED_MANIFEST_ATTRS",
    "ALLOWED_SCS_ASSET_EXTENSIONS",
    "EXPECTED_CORE_COUNTRY_SLUGS",
    "FORBIDDEN_EXTENSIONS",
    "FORBIDDEN_TOTEM_EXTENSIONS",
    "MAX_DESCRIPTION_BYTES",
    "MAX_ICON_BYTES",
    "MAX_ICON_PIXELS",
    "REQUIRED_ICON_SIZE",
    "VALID_SCS_CATEGORIES",
    "validate_local_zip",
    "validate_workshop_package",
]

_PACKAGE_NAME_RE: Final[re.Pattern[str]] = re.compile(r"^[a-z0-9_]{1,256}$")


def _load_optional_baselines(
    baseline_dir: Path | None,
) -> tuple[
    CountriesBaseline | None,
    SpeedLimitsBaseline | None,
    LocalesBaseline | None,
    FuelBoardsBaseline | None,
]:
    if baseline_dir is None:
        return None, None, None, None
    bl_countries = CountriesBaseline.model_validate_json(
        (baseline_dir / "countries.json").read_text("utf-8")
    )
    bl_speeds = SpeedLimitsBaseline.model_validate_json(
        (baseline_dir / "speed_limits.json").read_text("utf-8")
    )
    bl_locales = LocalesBaseline.model_validate_json(
        (baseline_dir / "locales.json").read_text("utf-8")
    )
    bl_fuel_boards = FuelBoardsBaseline.model_validate_json(
        (baseline_dir / "fuel_boards.json").read_text("utf-8")
    )
    return bl_countries, bl_speeds, bl_locales, bl_fuel_boards


def _is_dir_junction(path: Path) -> bool:
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction()) if callable(is_junction) else False


def _is_unsafe_root_link(path: Path, resolved_root: Path) -> bool:
    if path.is_symlink() or _is_dir_junction(path):
        return True
    try:
        resolved = path.resolve()
    except OSError:
        return True
    return not resolved.is_relative_to(resolved_root)


def _inspect_raw_zip(
    zip_path: Path,
    *,
    prefix: str,
    collector: ValidationCollector,
) -> bool:
    """Inspect raw ``zipfile.ZipFile.infolist()`` BEFORE VFS path normalization (T-02-09)."""
    rel_prefix = f"{prefix}/" if prefix else ""

    try:
        with zip_path.open("rb") as fh:
            header = fh.read(4)
    except PermissionError as exc:
        collector.error("00006", str(zip_path), f"Access denied reading archive: {exc}")
        return False
    except OSError as exc:
        collector.error("00008", str(zip_path), f"Unable to open archive: {exc}")
        return False

    magic_err = _detect_unsupported_binary_magic(header)
    if magic_err is not None:
        collector.error("00007", str(zip_path), magic_err)
        return False

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            infos = zf.infolist()
    except PermissionError as exc:
        collector.error("00006", str(zip_path), f"Access denied opening ZIP archive: {exc}")
        return False
    except (zipfile.BadZipFile, OSError) as exc:
        collector.error("00008", str(zip_path), f"Corrupt or unreadable ZIP archive: {exc}")
        return False

    seen_norm: set[str] = set()
    for info in infos:
        raw_name = info.filename
        display_path = f"{rel_prefix}{raw_name}"
        unsafe_reason = _has_unsafe_raw_path(raw_name)
        if unsafe_reason is not None:
            collector.error(
                "00003",
                display_path,
                f"Unsafe raw ZIP entry name {raw_name!r}: {unsafe_reason}",
            )
        else:
            is_dir = info.is_dir()
            try:
                norm = normalize_vfs_path(raw_name, allow_empty=is_dir)
            except ValueError as exc:
                collector.error(
                    "00003",
                    display_path,
                    f"Non-canonical raw ZIP entry name {raw_name!r}: {exc}",
                )
            else:
                expected_raw = f"{norm}/" if is_dir else norm
                if not norm or raw_name != expected_raw:
                    collector.error(
                        "00003",
                        display_path,
                        f"Non-canonical ZIP entry path {raw_name!r} (expected {expected_raw!r})",
                    )
                if not is_dir and norm:
                    if norm in seen_norm:
                        collector.error(
                            "00003",
                            display_path,
                            f"Duplicate normalized ZIP entry {norm!r} (raw {raw_name!r})",
                        )
                    else:
                        seen_norm.add(norm)
        if info.flag_bits & 0x41:
            collector.error(
                "00007",
                display_path,
                "Encrypted ZIP entry (flag_bits & 0x41) is not supported",
            )
        if info.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
            collector.error(
                "00007",
                display_path,
                f"Unsupported ZIP compression method {info.compress_type}",
            )
    return True


def _validate_versions_sii(
    workshop_dir: Path,
    resolved_workshop_root: Path,
    collector: ValidationCollector,
) -> list[SiiUnitBlock] | None:
    """Validate root ``versions.sii`` and return its ``package_version_info`` units."""
    versions_path = workshop_dir / "versions.sii"
    if versions_path.is_symlink() or _is_dir_junction(versions_path):
        collector.error(
            "00003",
            "versions.sii",
            "Symlink or junction versions.sii is not allowed at Workshop root",
        )
        return None
    if not versions_path.is_file():
        collector.error("00002", "versions.sii", "Missing required versions.sii at Workshop root")
        return None
    if _is_unsafe_root_link(versions_path, resolved_workshop_root):
        collector.error(
            "00003",
            "versions.sii",
            "versions.sii escapes Workshop root directory",
        )
        return None

    try:
        versions_raw = versions_path.read_bytes()
    except PermissionError as exc:
        collector.error("00006", "versions.sii", f"Access denied reading versions.sii: {exc}")
        return None
    except OSError as exc:
        collector.error("00008", "versions.sii", f"Unable to read versions.sii: {exc}")
        return None

    check_license_taint_bytes(versions_raw, "versions.sii", collector)
    versions_doc = _parse_and_record_sii_hygiene(
        versions_raw,
        "versions.sii",
        require_siinunit=True,
        collector=collector,
    )
    if versions_doc is None:
        return None

    for unit in versions_doc.units:
        if unit.class_name != "package_version_info":
            collector.error(
                "00003",
                "versions.sii",
                f"Disallowed unit class {unit.class_name!r} in versions.sii; "
                "only 'package_version_info' is allowed",
            )

    version_units = versions_doc.find_units(class_name="package_version_info")
    if not version_units:
        collector.error("00001", "versions.sii", "versions.sii defines zero package_version_info")
        return None

    universal_entries = [
        unit for unit in version_units if not unit.get_attributes("compatible_versions")
    ]
    if len(universal_entries) != 1:
        collector.error(
            "00003",
            "versions.sii",
            f"versions.sii must contain strictly 1 universal entry, found {len(universal_entries)}",
        )

    return version_units


def _validate_declared_package_target(
    pkg_name: str,
    *,
    workshop_dir: Path,
    resolved_workshop_root: Path,
    expected_slugs: frozenset[str],
    valid_locales: frozenset[str] | None,
    bl_countries: CountriesBaseline | None,
    bl_speeds: SpeedLimitsBaseline | None,
    bl_locales: LocalesBaseline | None,
    bl_fuel_boards: FuelBoardsBaseline | None,
    profile: PackageProfile,
    declared_root_names: set[str],
    collector: ValidationCollector,
) -> None:
    """Mount and validate one declared Workshop target (``<pkg>/`` directory or ``<pkg>.zip``)."""
    pkg_dir = workshop_dir / pkg_name
    pkg_zip = workshop_dir / f"{pkg_name}.zip"
    pkg_dir_link = pkg_dir.is_symlink() or _is_dir_junction(pkg_dir)
    pkg_zip_link = pkg_zip.is_symlink() or _is_dir_junction(pkg_zip)
    pkg_dir_present = pkg_dir.exists() or pkg_dir_link
    pkg_zip_present = pkg_zip.exists() or pkg_zip_link

    if pkg_dir_present and pkg_zip_present:
        collector.error(
            "00003",
            pkg_name,
            f"Side-by-side {pkg_name}/ directory and {pkg_name}.zip are not allowed",
        )
        declared_root_names.add(pkg_name)
        declared_root_names.add(f"{pkg_name}.zip")
        return

    if pkg_dir_link:
        declared_root_names.add(pkg_name)
        collector.error(
            "00003",
            pkg_name,
            f"Symlink or directory junction {pkg_name!r} is not allowed at Workshop root",
        )
        return

    archive: DirectoryArchive | ZipArchive
    prefix: str
    if pkg_dir.is_dir():
        declared_root_names.add(pkg_name)
        if _is_unsafe_root_link(pkg_dir, resolved_workshop_root):
            collector.error(
                "00003",
                pkg_name,
                f"Package directory {pkg_name!r} escapes Workshop root directory",
            )
            return
        try:
            archive = DirectoryArchive(pkg_dir)
        except PermissionError as exc:
            collector.error("00006", pkg_name, f"Access denied opening {pkg_name}/: {exc}")
            return
        except OSError as exc:
            collector.error("00008", pkg_name, f"Unable to open {pkg_name}/: {exc}")
            return
        prefix = pkg_name
    elif pkg_zip_link:
        declared_root_names.add(f"{pkg_name}.zip")
        collector.error(
            "00003",
            f"{pkg_name}.zip",
            f"Symlink or junction archive {pkg_name}.zip is not allowed at Workshop root",
        )
        return
    elif pkg_zip.is_file():
        zip_label = f"{pkg_name}.zip"
        declared_root_names.add(zip_label)
        if _is_unsafe_root_link(pkg_zip, resolved_workshop_root):
            collector.error(
                "00003",
                zip_label,
                f"Package archive {zip_label} escapes Workshop root directory",
            )
            return
        if not _inspect_raw_zip(pkg_zip, prefix=zip_label, collector=collector):
            return
        try:
            archive = ZipArchive(pkg_zip)
        except PermissionError as exc:
            collector.error("00006", zip_label, f"Access denied opening {zip_label}: {exc}")
            return
        except (OSError, ValueError) as exc:
            collector.error("00008", zip_label, f"Unable to open {zip_label}: {exc}")
            return
        prefix = zip_label
    else:
        collector.error("00002", pkg_name, f"Declared package {pkg_name!r} not found")
        return

    with archive:
        payloads = _validate_package_contents(
            archive,
            prefix=prefix,
            workshop_mode=True,
            expected_slugs=expected_slugs,
            valid_locales=valid_locales,
            collector=collector,
            profile=profile,
        )
    _dispatch_profile_invariants(
        profile,
        payloads=payloads,
        bl_countries=bl_countries,
        bl_speeds=bl_speeds,
        bl_locales=bl_locales,
        bl_fuel_boards=bl_fuel_boards,
        collector=collector,
        path_prefix=prefix,
    )


def _validate_workshop_root_entries(
    workshop_dir: Path,
    resolved_workshop_root: Path,
    declared_root_names: set[str],
    collector: ValidationCollector,
) -> None:
    """Reject any extraneous files or directories at the Workshop root (SCS 00003)."""
    try:
        root_entries = sorted(workshop_dir.iterdir(), key=lambda p: p.name)
    except PermissionError as exc:
        collector.error("00006", str(workshop_dir), f"Access denied listing Workshop root: {exc}")
        return

    for entry in root_entries:
        if entry.name not in declared_root_names:
            collector.error(
                "00003",
                entry.name,
                f"Extraneous root entry {entry.name!r} not allowed in Workshop root",
            )
            unsafe_link = _is_unsafe_root_link(entry, resolved_workshop_root)
            if (
                not unsafe_link
                and entry.is_file()
                and entry.suffix.lower() in FORBIDDEN_TOTEM_EXTENSIONS
            ):
                collector.error(
                    "ETS2R-INV-ZERO-DDS",
                    entry.name,
                    f"Zero-DDS policy forbids {entry.suffix.lower()!r} assets at Workshop root",
                )
            if not unsafe_link and entry.is_file() and entry.suffix.lower() == ".scs":
                try:
                    with entry.open("rb") as fh:
                        magic = fh.read(4)
                except PermissionError as exc:
                    collector.error(
                        "00006", entry.name, f"Access denied reading {entry.name}: {exc}"
                    )
                except OSError:
                    pass
                else:
                    magic_err = _detect_unsupported_binary_magic(magic)
                    if magic_err is not None:
                        collector.error("00007", entry.name, magic_err)


def validate_workshop_package(
    workshop_dir: Path,
    *,
    baseline_dir: Path | None = None,
    profile: PackageProfile = "core",
) -> ValidationReport:
    """Validate an unpacked Steam Workshop directory root against SCS rules and invariants."""
    collector = ValidationCollector()
    bl_countries, bl_speeds, bl_locales, bl_fuel_boards = _load_optional_baselines(baseline_dir)
    expected_slugs = (
        frozenset(c.slug for c in bl_countries.countries)
        if bl_countries is not None
        else EXPECTED_CORE_COUNTRY_SLUGS
    )
    valid_locales = frozenset(bl_locales.active_locales) if bl_locales is not None else None

    if not workshop_dir.exists() or not workshop_dir.is_dir():
        collector.error("00002", str(workshop_dir), "Workshop root directory not found")
        return collector.build_report(workshop_dir, "workshop")

    resolved_workshop_root = workshop_dir.resolve()
    version_units = _validate_versions_sii(workshop_dir, resolved_workshop_root, collector)
    if version_units is None:
        return collector.build_report(workshop_dir, "workshop")

    declared_root_names: set[str] = {"versions.sii"}
    seen_package_names: set[str] = set()

    for unit in version_units:
        pkg_attr = unit.get_scalar("package_name")
        if pkg_attr is None:
            collector.error("00005", "versions.sii", "Missing required package_name attribute")
            continue

        pkg_name, pkg_quoted = unquote_sii_string(pkg_attr.raw_value)
        if not pkg_quoted:
            collector.error(
                "00004",
                "versions.sii",
                "Attribute 'package_name' in package_version_info must be a quoted string literal",
            )
            continue

        if not pkg_name:
            collector.error("00005", "versions.sii", "package_name must not be empty")
            continue

        if _PACKAGE_NAME_RE.fullmatch(pkg_name) is None:
            collector.error(
                "00003",
                "versions.sii",
                f"Invalid package_name {pkg_name!r}; must match ^[a-z0-9_]{{1,256}}$",
            )
            continue

        if pkg_name in seen_package_names:
            collector.error(
                "00003",
                "versions.sii",
                f"Duplicate package_name {pkg_name!r} in versions.sii",
            )
            continue
        seen_package_names.add(pkg_name)

        _validate_declared_package_target(
            pkg_name,
            workshop_dir=workshop_dir,
            resolved_workshop_root=resolved_workshop_root,
            expected_slugs=expected_slugs,
            valid_locales=valid_locales,
            bl_countries=bl_countries,
            bl_speeds=bl_speeds,
            bl_locales=bl_locales,
            bl_fuel_boards=bl_fuel_boards,
            profile=profile,
            declared_root_names=declared_root_names,
            collector=collector,
        )

    _validate_workshop_root_entries(
        workshop_dir, resolved_workshop_root, declared_root_names, collector
    )
    return collector.build_report(workshop_dir, "workshop")


def validate_local_zip(
    zip_path: Path,
    *,
    baseline_dir: Path | None = None,
    profile: PackageProfile = "core",
) -> ValidationReport:
    """Validate a standalone local playtest ``.zip`` package against SCS rules and invariants."""
    collector = ValidationCollector()
    bl_countries, bl_speeds, bl_locales, bl_fuel_boards = _load_optional_baselines(baseline_dir)
    expected_slugs = (
        frozenset(c.slug for c in bl_countries.countries)
        if bl_countries is not None
        else EXPECTED_CORE_COUNTRY_SLUGS
    )
    valid_locales = frozenset(bl_locales.active_locales) if bl_locales is not None else None

    if not zip_path.exists() or not zip_path.is_file():
        collector.error("00002", str(zip_path), "Local ZIP archive not found")
        return collector.build_report(zip_path, "local_zip")

    if not _inspect_raw_zip(zip_path, prefix="", collector=collector):
        return collector.build_report(zip_path, "local_zip")

    try:
        archive = ZipArchive(zip_path)
    except PermissionError as exc:
        collector.error("00006", str(zip_path), f"Access denied mounting ZIP archive: {exc}")
        return collector.build_report(zip_path, "local_zip")
    except (OSError, ValueError) as exc:
        collector.error("00008", str(zip_path), f"Unable to mount ZIP archive: {exc}")
        return collector.build_report(zip_path, "local_zip")

    with archive:
        payloads = _validate_package_contents(
            archive,
            prefix="",
            workshop_mode=False,
            expected_slugs=expected_slugs,
            valid_locales=valid_locales,
            collector=collector,
            profile=profile,
        )

    _dispatch_profile_invariants(
        profile,
        payloads=payloads,
        bl_countries=bl_countries,
        bl_speeds=bl_speeds,
        bl_locales=bl_locales,
        bl_fuel_boards=bl_fuel_boards,
        collector=collector,
    )

    return collector.build_report(zip_path, "local_zip")
