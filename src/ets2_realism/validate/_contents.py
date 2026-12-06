"""Single-pass package archive content auditor and profile invariant dispatcher."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from pydantic import ValidationError

from ets2_realism.baseline.models import (
    CountriesBaseline,
    FuelBoardsBaseline,
    LocalesBaseline,
    SpeedLimitsBaseline,
)
from ets2_realism.sii.country import CountryDataModel, parse_country_data
from ets2_realism.sii.hygiene import SiiEncodingError
from ets2_realism.sii.localization import LocalizationEntry, parse_localization_db
from ets2_realism.sii.sign_board import SignBoardTemplate, parse_sign_board
from ets2_realism.sii.speed_limits import SpeedLimitsFile, parse_speed_limits
from ets2_realism.validate._manifest import (
    _detect_unsupported_binary_magic,  # pyright: ignore[reportPrivateUsage]
    _parse_and_record_sii_hygiene,  # pyright: ignore[reportPrivateUsage]
    _read_archive_entry,  # pyright: ignore[reportPrivateUsage]
    _validate_manifest,  # pyright: ignore[reportPrivateUsage]
    _validate_utf8_lf_text,  # pyright: ignore[reportPrivateUsage]
)
from ets2_realism.validate.invariants import (
    check_license_taint_bytes,
    validate_combo_invariants,
    validate_core_realism_invariants,
    validate_fuel_locale_modules_consistency,
    validate_promods_locale_modules_consistency,
    validate_promods_realism_invariants,
    validate_totem_invariants,
)
from ets2_realism.validate.models import PackageProfile, ValidationCollector
from ets2_realism.vfs.types import VfsArchive

FORBIDDEN_TOTEM_EXTENSIONS: Final[frozenset[str]] = frozenset({".dds", ".tobj"})
ALLOWED_SCS_ASSET_EXTENSIONS: Final[frozenset[str]] = frozenset(
    {
        ".sii",
        ".sui",
        ".txt",
        ".jpg",
        ".mat",
        ".pmd",
        ".pmg",
        ".pmc",
        ".pma",
        ".ppd",
        ".ogg",
        ".bank",
        ".guids",
        ".soundref",
        ".font",
        ".mask",
        ".sbd",
    }
)
FORBIDDEN_EXTENSIONS: Final[frozenset[str]] = frozenset(
    {
        ".aux",
        ".base",
        ".data",
        ".desc",
        ".layer",
        ".py",
        ".pyc",
        ".json",
        ".md",
        ".yaml",
        ".yml",
        ".toml",
        ".sh",
        ".ps1",
        ".bat",
        ".exe",
        ".dll",
    }
)
EXPECTED_CORE_COUNTRY_SLUGS: Final[frozenset[str]] = frozenset(
    {
        "albania",
        "austria",
        "belgium",
        "bosnia",
        "bulgaria",
        "croatia",
        "czech",
        "denmark",
        "estonia",
        "finland",
        "france",
        "germany",
        "greece",
        "hungary",
        "iceland",
        "italy",
        "kosovo",
        "latvia",
        "lithuania",
        "luxembourg",
        "macedonia",
        "montenegro",
        "netherlands",
        "norway",
        "poland",
        "portugal",
        "romania",
        "russia",
        "serbia",
        "slovakia",
        "slovenia",
        "spain",
        "sweden",
        "switzerland",
        "turkey",
        "uk",
    }
)

_COUNTRY_SII_RE: Final[re.Pattern[str]] = re.compile(r"^def/country(?:\.[^/]+)?\.sii$")
_COUNTRY_SUI_RE: Final[re.Pattern[str]] = re.compile(r"^def/country/([a-z0-9_]+)\.sui$")
_COUNTRY_SII_FRAGMENT_RE: Final[re.Pattern[str]] = re.compile(r"^def/country/([a-z0-9_]+)\.sii$")
_SPEED_LIMITS_RE: Final[re.Pattern[str]] = re.compile(
    r"^def/country/([a-z0-9_]+)/speed_limits\.sii$"
)
_SIGN_BOARD_RE: Final[re.Pattern[str]] = re.compile(r"^def/sign/board/([a-z0-9_]+)\.sii$")
_FUEL_LOCALE_RE: Final[re.Pattern[str]] = re.compile(
    r"^locale/([^/]+)/local_module\.ets2r_fuel\.sii$"
)
_PROMODS_FUEL_LOCALE_RE: Final[re.Pattern[str]] = re.compile(
    r"^locale/([^/]+)/local_module\.(pm_fuel|pm_me_fuel|pm_tgs_fuel)\.sii$"
)
_LOCALE_CODE_RE: Final[re.Pattern[str]] = re.compile(r"^[a-z]{2}_[a-z]{2}$")
_WINDOWS_DRIVE_RE: Final[re.Pattern[str]] = re.compile(r"^[A-Za-z]:")
_REQUIRED_VEHICLE_CLASSES: Final[frozenset[str]] = frozenset({"car", "truck", "bus"})

__all__ = [
    "ALLOWED_SCS_ASSET_EXTENSIONS",
    "EXPECTED_CORE_COUNTRY_SLUGS",
    "FORBIDDEN_EXTENSIONS",
    "FORBIDDEN_TOTEM_EXTENSIONS",
    "_ParsedPackagePayloads",
    "_dispatch_profile_invariants",
    "_has_unsafe_raw_path",
    "_validate_package_contents",
]


@dataclass
class _ParsedPackagePayloads:
    """Structured realism payloads extracted during single-pass package content validation."""

    country_models: dict[str, CountryDataModel]
    speed_models: dict[str, SpeedLimitsFile]
    sign_boards: dict[str, SignBoardTemplate]
    fuel_locales: dict[str, list[LocalizationEntry]]
    promods_locales: dict[str, dict[str, list[LocalizationEntry]]]


def _has_unsafe_raw_path(raw_path: str) -> str | None:
    if "\x00" in raw_path:
        return "Path contains NUL byte"
    if "\\" in raw_path:
        return "Windows backslash separator '\\' is not allowed"
    if raw_path.startswith("/"):
        return "Leading '/' absolute archive path is not allowed"
    if _WINDOWS_DRIVE_RE.match(raw_path) is not None:
        return "Windows drive prefix is not allowed in archive path"
    segments = raw_path.split("/")
    if any(seg == ".." for seg in segments):
        return "Parent directory traversal '..' is not allowed"
    return None


def _map_archive_diagnostics(
    archive: VfsArchive,
    *,
    prefix: str,
    collector: ValidationCollector,
) -> None:
    rel_prefix = f"{prefix}/" if prefix else ""
    for diag in archive.diagnostics:
        entry_loc = (
            f"{rel_prefix}{diag.entry_path}" if diag.entry_path else (prefix or str(archive.path))
        )
        if diag.kind in {"path_traversal", "duplicate_entry"}:
            collector.error("00003", entry_loc, diag.detail)
        elif diag.kind == "three_nk_obfuscated":
            collector.error("00004", entry_loc, diag.detail)
        elif diag.kind == "corrupt_archive":
            collector.error("00008", entry_loc, diag.detail)
        else:
            collector.error("00007", entry_loc, diag.detail)


def _is_valid_localized_description(
    vfs_path: str,
    desc_name: str,
    valid_locales: frozenset[str] | None,
) -> bool:
    if "/" in vfs_path or not vfs_path.lower().endswith(".txt"):
        return False
    if vfs_path == desc_name:
        return True
    stem = desc_name[:-4] if desc_name.lower().endswith(".txt") else desc_name
    prefix = f"{stem}."
    if not vfs_path.startswith(prefix):
        return False
    locale_part = vfs_path[len(prefix) : -4]
    if valid_locales is not None:
        return locale_part in valid_locales
    return _LOCALE_CODE_RE.fullmatch(locale_part) is not None


def _validate_country_required_fields(
    model: CountryDataModel,
    display_path: str,
    collector: ValidationCollector,
    *,
    profile: PackageProfile = "core",
) -> None:
    if model.country_id <= 0:
        collector.error("00005", display_path, "Missing or invalid positive country_id")
    if not model.name:
        collector.error("00005", display_path, "Missing required country name")
    if not model.country_code:
        collector.error("00005", display_path, "Missing required country_code")
    if profile == "core" and not model.iso_country_code:
        collector.error("00005", display_path, "Missing required iso_country_code")
    if profile == "combo":
        if (model.time_zone is None) != (model.time_zone_name is None):
            collector.error(
                "00005",
                display_path,
                "time_zone and time_zone_name must either both be present or both omitted",
            )
    elif model.time_zone is None or model.time_zone_name is None:
        collector.error("00005", display_path, "Missing required time_zone or time_zone_name")
    if model.lights_mandatory is None:
        collector.error("00005", display_path, "Missing required lights_mandatory attribute")
    if not model.mass_limit_per_axle_count:
        collector.error("00005", display_path, "Missing required mass_limit_per_axle_count[]")


def _validate_speed_limits_required_blocks(
    parsed: SpeedLimitsFile,
    display_path: str,
    collector: ValidationCollector,
    *,
    profile: PackageProfile = "core",
) -> None:
    present = set(parsed.vehicle_classes)
    if profile == "combo":
        if not (present & _REQUIRED_VEHICLE_CLASSES):
            collector.error(
                "00005",
                display_path,
                "Expected at least 1 road vehicle_speed_class block (car, truck, or bus)",
            )
    else:
        missing = sorted(_REQUIRED_VEHICLE_CLASSES - present)
        if missing:
            collector.error(
                "00005",
                display_path,
                f"Missing required vehicle_speed_class block(s): {', '.join(missing)}",
            )
    for block in parsed.blocks:
        if not block.lanes:
            collector.error(
                "00005",
                display_path,
                f"Vehicle speed block {block.vehicle_speed_class!r} has zero lane rules",
            )


def _validate_sii_entry(
    archive: VfsArchive,
    *,
    vfs_path: str,
    display_path: str,
    suffix: str,
    profile: PackageProfile,
    seen_country_slugs: dict[str, str],
    payloads: _ParsedPackagePayloads,
    collector: ValidationCollector,
) -> None:
    """Validate one ``.sii``/``.sui`` archive entry in a single ``SiiDocument.parse()`` pass."""
    raw = _read_archive_entry(archive, vfs_path, display_path, collector)
    if raw is None:
        return

    check_license_taint_bytes(raw, display_path, collector)

    country_sii_match = _COUNTRY_SII_FRAGMENT_RE.fullmatch(vfs_path) if profile != "core" else None
    require_siinunit = (suffix == ".sii") and (country_sii_match is None)
    doc = _parse_and_record_sii_hygiene(
        raw,
        display_path,
        require_siinunit=require_siinunit,
        collector=collector,
    )
    if doc is not None and doc.find_units(class_name="mod_package"):
        collector.error(
            "00003",
            display_path,
            "mod_package unit is only allowed inside manifest.sii",
        )

    sui_match = _COUNTRY_SUI_RE.fullmatch(vfs_path)
    country_match = sui_match if sui_match is not None else country_sii_match
    if country_match is not None:
        slug = country_match.group(1)
        if slug in seen_country_slugs:
            collector.error(
                "00003",
                display_path,
                f"Duplicate country definition for slug {slug!r} "
                f"(already defined by {seen_country_slugs[slug]!r})",
            )
            return
        seen_country_slugs[slug] = vfs_path
        if doc is None:
            return
        try:
            country_model = parse_country_data(doc)
        except (SiiEncodingError, ValueError, ValidationError) as exc:
            collector.error(
                "00008",
                display_path,
                f"Unable to load country_data unit: {exc}",
            )
        else:
            _validate_country_required_fields(
                country_model,
                display_path,
                collector,
                profile=profile,
            )
            payloads.country_models[slug] = country_model
        return

    spd_match = _SPEED_LIMITS_RE.fullmatch(vfs_path)
    if spd_match is not None:
        if doc is None:
            return
        slug = spd_match.group(1)
        try:
            speed_model = parse_speed_limits(doc)
        except (SiiEncodingError, ValueError, ValidationError) as exc:
            collector.error(
                "00008",
                display_path,
                f"Unable to load speed_limits.sii: {exc}",
            )
        else:
            _validate_speed_limits_required_blocks(
                speed_model,
                display_path,
                collector,
                profile=profile,
            )
            payloads.speed_models[slug] = speed_model
        return

    board_match = _SIGN_BOARD_RE.fullmatch(vfs_path)
    if board_match is not None:
        if doc is None:
            return
        board_name = board_match.group(1)
        try:
            board_model = parse_sign_board(doc)
        except (SiiEncodingError, ValueError, ValidationError) as exc:
            collector.error(
                "00008",
                display_path,
                f"Unable to load sign_board_template: {exc}",
            )
        else:
            payloads.sign_boards[board_name] = board_model
        return

    fuel_loc_match = _FUEL_LOCALE_RE.fullmatch(vfs_path)
    if fuel_loc_match is not None:
        if doc is None:
            return
        locale_code = fuel_loc_match.group(1)
        try:
            loc_entries = parse_localization_db(doc)
        except (SiiEncodingError, ValueError, ValidationError) as exc:
            collector.error(
                "00008",
                display_path,
                f"Unable to load fuel localization_db: {exc}",
            )
        else:
            payloads.fuel_locales[locale_code] = loc_entries
        return

    if profile != "core":
        pm_loc_match = _PROMODS_FUEL_LOCALE_RE.fullmatch(vfs_path)
        if pm_loc_match is not None:
            if doc is None:
                return
            locale_code = pm_loc_match.group(1)
            module_name = pm_loc_match.group(2)
            try:
                loc_entries = parse_localization_db(doc)
            except (SiiEncodingError, ValueError, ValidationError) as exc:
                collector.error(
                    "00008",
                    display_path,
                    f"Unable to load ProMods fuel localization_db: {exc}",
                )
            else:
                payloads.promods_locales.setdefault(module_name, {})[locale_code] = loc_entries
            return

    if vfs_path.startswith("locale/"):
        collector.error(
            "00003",
            display_path,
            f"Unexpected locale file {vfs_path!r}; only permitted fuel locale modules are allowed",
        )
        return

    collector.error(
        "00003",
        display_path,
        f"Unexpected SII/SUI file {vfs_path!r} outside permitted realism allowlist",
    )


def _check_expected_core_files(
    archive: VfsArchive,
    *,
    prefix: str,
    expected_slugs: frozenset[str],
    collector: ValidationCollector,
) -> None:
    """Verify every expected Vanilla country ``.sui`` and ``speed_limits.sii`` exists."""
    rel_prefix = f"{prefix}/" if prefix else ""
    for slug in sorted(expected_slugs):
        sui_path = f"def/country/{slug}.sui"
        spd_path = f"def/country/{slug}/speed_limits.sii"
        if not archive.exists(sui_path):
            collector.error(
                "00002",
                f"{rel_prefix}{sui_path}",
                f"Missing required country definition {sui_path!r}",
            )
        if not archive.exists(spd_path):
            collector.error(
                "00002",
                f"{rel_prefix}{spd_path}",
                f"Missing required speed limits file {spd_path!r}",
            )


def _validate_package_contents(
    archive: VfsArchive,
    *,
    prefix: str,
    workshop_mode: bool,
    expected_slugs: frozenset[str],
    valid_locales: frozenset[str] | None,
    collector: ValidationCollector,
    profile: PackageProfile = "core",
) -> _ParsedPackagePayloads:
    """Audit all files inside a mounted package archive against SCS 00001-00010 & WARN rules."""
    rel_prefix = f"{prefix}/" if prefix else ""

    def _p(path: str) -> str:
        return f"{rel_prefix}{path}"

    icon_name, desc_name = _validate_manifest(
        archive,
        prefix=prefix,
        workshop_mode=workshop_mode,
        collector=collector,
    )

    payloads = _ParsedPackagePayloads(
        country_models={},
        speed_models={},
        sign_boards={},
        fuel_locales={},
        promods_locales={},
    )
    seen_country_slugs: dict[str, str] = {}

    for vfs_path in archive.list_paths():
        display_path = _p(vfs_path)
        unsafe_reason = _has_unsafe_raw_path(vfs_path)
        if unsafe_reason is not None:
            collector.error("00003", display_path, unsafe_reason)
            continue

        suffix = Path(vfs_path).suffix.lower()

        if suffix in FORBIDDEN_TOTEM_EXTENSIONS:
            collector.error(
                "ETS2R-INV-ZERO-DDS",
                display_path,
                f"Zero-DDS policy forbids {suffix!r} texture/object assets in packages",
            )
            continue

        if suffix == ".scs":
            raw_scs = _read_archive_entry(archive, vfs_path, display_path, collector)
            if raw_scs is not None:
                magic_err = _detect_unsupported_binary_magic(raw_scs)
                if magic_err is not None:
                    collector.error("00007", display_path, magic_err)
                elif workshop_mode and raw_scs.startswith(b"PK\x03\x04"):
                    collector.error(
                        "00003",
                        display_path,
                        "ZIP archive renamed to .scs is not allowed in Workshop packages",
                    )
            collector.error(
                "00003",
                display_path,
                ".scs archives are not allowed inside mod packages",
            )
            continue

        if not suffix or suffix not in ALLOWED_SCS_ASSET_EXTENSIONS:
            detail = (
                f"Extensionless file {vfs_path!r} is not allowed inside mod package"
                if not suffix
                else f"Unsupported file extension {suffix!r} inside mod package"
            )
            collector.error("00003", display_path, detail)
            continue

        if _COUNTRY_SII_RE.fullmatch(vfs_path) is not None:
            collector.error(
                "00003",
                display_path,
                "Packages must not emit def/country.sii or def/country.*.sii (D-05 / D-08)",
            )
            continue

        if suffix == ".jpg":
            if icon_name is None or vfs_path != icon_name:
                collector.error(
                    "00003",
                    display_path,
                    f"Unreferenced image file {vfs_path!r} (does not match manifest icon)",
                )
            continue

        if suffix == ".txt":
            if desc_name is None or not _is_valid_localized_description(
                vfs_path,
                desc_name,
                valid_locales,
            ):
                collector.error(
                    "00003",
                    display_path,
                    f"Unreferenced text file {vfs_path!r} (not declared description_file)",
                )
            elif vfs_path != desc_name:
                loc_raw = _read_archive_entry(archive, vfs_path, display_path, collector)
                if loc_raw is not None:
                    check_license_taint_bytes(loc_raw, display_path, collector)
                    _validate_utf8_lf_text(loc_raw, display_path, collector)
            continue

        if vfs_path == "manifest.sii":
            continue

        if suffix in {".sii", ".sui"}:
            _validate_sii_entry(
                archive,
                vfs_path=vfs_path,
                display_path=display_path,
                suffix=suffix,
                profile=profile,
                seen_country_slugs=seen_country_slugs,
                payloads=payloads,
                collector=collector,
            )

    if profile in {"core", "promods"}:
        _check_expected_core_files(
            archive,
            prefix=prefix,
            expected_slugs=expected_slugs,
            collector=collector,
        )

    _map_archive_diagnostics(archive, prefix=prefix, collector=collector)
    return payloads


def _dispatch_profile_invariants(
    profile: PackageProfile,
    *,
    payloads: _ParsedPackagePayloads,
    bl_countries: CountriesBaseline | None,
    bl_speeds: SpeedLimitsBaseline | None,
    bl_locales: LocalesBaseline | None,
    bl_fuel_boards: FuelBoardsBaseline | None,
    collector: ValidationCollector,
    path_prefix: str = "",
) -> None:
    expected_locales = frozenset(bl_locales.active_locales) if bl_locales is not None else None
    if profile == "core":
        if bl_countries is not None and bl_speeds is not None and bl_locales is not None:
            validate_core_realism_invariants(
                payloads.country_models,
                payloads.speed_models,
                bl_countries,
                bl_speeds,
                bl_locales,
                collector,
                path_prefix=path_prefix,
            )
        if bl_fuel_boards is not None and bl_locales is not None:
            validate_totem_invariants(
                payloads.sign_boards,
                payloads.fuel_locales,
                bl_fuel_boards,
                bl_locales,
                collector,
                path_prefix=path_prefix,
            )
        elif payloads.fuel_locales:
            validate_fuel_locale_modules_consistency(
                payloads.fuel_locales,
                collector,
                path_prefix=path_prefix,
            )
        return

    if profile == "promods":
        validate_promods_realism_invariants(
            payloads.country_models,
            payloads.speed_models,
            bl_countries,
            bl_speeds,
            bl_locales,
            collector,
            path_prefix=path_prefix,
        )
        if bl_fuel_boards is not None and bl_locales is not None:
            validate_totem_invariants(
                payloads.sign_boards,
                payloads.fuel_locales,
                bl_fuel_boards,
                bl_locales,
                collector,
                path_prefix=path_prefix,
            )
        elif payloads.fuel_locales:
            validate_fuel_locale_modules_consistency(
                payloads.fuel_locales,
                collector,
                expected_locales=expected_locales,
                path_prefix=path_prefix,
            )
        if payloads.promods_locales:
            validate_promods_locale_modules_consistency(
                payloads.promods_locales,
                collector,
                expected_locales=expected_locales,
                path_prefix=path_prefix,
            )
        return

    validate_combo_invariants(
        payloads.country_models,
        payloads.speed_models,
        bl_locales,
        collector,
        sign_boards=payloads.sign_boards,
        fuel_locales=payloads.fuel_locales,
        promods_locales=payloads.promods_locales,
        path_prefix=path_prefix,
    )
