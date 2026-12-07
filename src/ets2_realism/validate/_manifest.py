"""Manifest, icon, description text, and unified single-pass SII hygiene validators."""

from __future__ import annotations

import io
from collections.abc import Callable
from typing import Final

from PIL import Image, UnidentifiedImageError

from ets2_realism.sii.document import SiiDocument
from ets2_realism.sii.hygiene import SiiEncodingError
from ets2_realism.sii.lexer import SiiUnitBlock, parse_sii_bool, unquote_sii_string
from ets2_realism.validate.invariants import check_license_taint_bytes
from ets2_realism.validate.models import ValidationCollector
from ets2_realism.vfs.types import (
    ProtectedPayloadError,
    UnsupportedCompressionError,
    VfsArchive,
    detect_3nk,
)

VALID_SCS_CATEGORIES: Final[frozenset[str]] = frozenset(
    {
        "truck",
        "trailer",
        "interior",
        "tuning_parts",
        "ai_traffic",
        "sound",
        "paint_job",
        "cargo_pack",
        "map",
        "ui",
        "weather_setup",
        "physics",
        "graphics",
        "models",
        "movers",
        "walkers",
        "prefabs",
        "other",
    }
)
ALLOWED_MANIFEST_ATTRS: Final[frozenset[str]] = frozenset(
    {
        "package_version",
        "display_name",
        "author",
        "category",
        "icon",
        "description_file",
        "compatible_versions",
        "dlc_dependencies",
        "mp_mod_optional",
    }
)
MAX_ICON_BYTES: Final[int] = 1_048_576
MAX_DESCRIPTION_BYTES: Final[int] = 1_048_576
MAX_ICON_PIXELS: Final[int] = 4_000_000
REQUIRED_ICON_SIZE: Final[tuple[int, int]] = (276, 162)

__all__ = [
    "ALLOWED_MANIFEST_ATTRS",
    "MAX_DESCRIPTION_BYTES",
    "MAX_ICON_BYTES",
    "MAX_ICON_PIXELS",
    "REQUIRED_ICON_SIZE",
    "VALID_SCS_CATEGORIES",
    "_detect_unsupported_binary_magic",
    "_parse_and_record_sii_hygiene",
    "_read_archive_entry",
    "_validate_manifest",
    "_validate_utf8_lf_text",
]


def _detect_unsupported_binary_magic(raw: bytes) -> str | None:
    if raw.startswith(b"SCS#"):
        return "HashFS binary archive ('SCS#') is not supported"
    if raw.startswith(b"AEM!"):
        return "Encrypted/protected 'AEM!' archive payload is not supported"
    return None


def _detect_non_jpeg_image_format(raw: bytes) -> str | None:
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if raw.startswith((b"GIF87a", b"GIF89a")):
        return "GIF"
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "WEBP"
    if raw.startswith(b"BM"):
        return "BMP"
    if raw.startswith((b"II*\x00", b"MM\x00*")):
        return "TIFF"
    return None


def _read_archive_entry(
    archive: VfsArchive,
    vfs_path: str,
    display_path: str,
    collector: ValidationCollector,
) -> bytes | None:
    try:
        return archive.read_bytes(vfs_path)
    except PermissionError as exc:
        collector.error("00006", display_path, f"Access denied reading {vfs_path!r}: {exc}")
        return None
    except (ProtectedPayloadError, UnsupportedCompressionError) as exc:
        collector.error("00007", display_path, str(exc))
        return None
    except (FileNotFoundError, OSError, ValueError) as exc:
        collector.error("00008", display_path, f"Unable to load {vfs_path!r}: {exc}")
        return None


def _parse_and_record_sii_hygiene(
    raw: bytes,
    rel_path: str,
    *,
    require_siinunit: bool,
    collector: ValidationCollector,
) -> SiiDocument | None:
    """Parse raw SII/SUI bytes once, map ``doc.all_diagnostics`` to SCS codes, and return doc."""
    if detect_3nk(raw):
        collector.error("00004", rel_path, "3nK\\x01 obfuscated SII/SUI payload is not allowed")
        return None

    magic_err = _detect_unsupported_binary_magic(raw)
    if magic_err is not None:
        collector.error("00007", rel_path, magic_err)
        return None

    try:
        doc = SiiDocument.parse(raw, require_siinunit=require_siinunit)
    except SiiEncodingError as exc:
        collector.error("00004", rel_path, str(exc))
        return None

    for diag in doc.all_diagnostics:
        if diag.code in {"path_backslash", "path_parent_traversal"}:
            code = "00003"
        elif diag.code in {"unit_segment_invalid", "unit_segment_too_long"}:
            code = "00007"
        else:
            code = "00004"
        collector.error(
            code,
            rel_path,
            f"{diag.code} at {diag.line}:{diag.column}: {diag.message}",
        )
    return doc


def _validate_utf8_lf_text(
    raw: bytes,
    rel_path: str,
    collector: ValidationCollector,
    *,
    max_bytes: int = MAX_DESCRIPTION_BYTES,
) -> None:
    """Validate UTF-8 no-BOM LF text hygiene and size bounds for description files."""
    if len(raw) > max_bytes:
        collector.error(
            "00009",
            rel_path,
            f"Text file size {len(raw)} bytes exceeds {max_bytes} byte limit",
        )
        return

    if detect_3nk(raw):
        collector.error("00004", rel_path, "3nK\\x01 obfuscated payload is not allowed")
        return

    if raw.startswith(b"\xef\xbb\xbf"):
        collector.error("00004", rel_path, "UTF-8 BOM (0xEF 0xBB 0xBF) is not allowed")
    if b"\r" in raw:
        collector.error("00004", rel_path, "CR/CRLF line endings are not allowed; use LF ('\\n')")

    payload = raw[3:] if raw.startswith(b"\xef\xbb\xbf") else raw
    try:
        payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        collector.error("00004", rel_path, f"Invalid UTF-8 byte sequence: {exc}")


def _validate_icon_bytes(
    raw: bytes,
    rel_path: str,
    collector: ValidationCollector,
) -> None:
    """Verify JPEG icon bounds, SOI/EOI markers, baseline RGB format, and exact 276x162 size."""
    if len(raw) > MAX_ICON_BYTES:
        collector.error(
            "00009",
            rel_path,
            f"Icon size {len(raw)} bytes exceeds {MAX_ICON_BYTES} byte limit",
        )
        return

    non_jpeg = _detect_non_jpeg_image_format(raw)
    if non_jpeg is not None:
        collector.error(
            "00007",
            rel_path,
            f"Unsupported icon format {non_jpeg!r} renamed as .jpg; expected JPEG",
        )
        return

    has_jpeg_soi = raw.startswith(b"\xff\xd8")
    has_jpeg_eoi = raw.rstrip(b"\x00").endswith(b"\xff\xd9")

    try:
        with Image.open(io.BytesIO(raw)) as img:
            fmt = img.format
            size = img.size
            mode = img.mode
            is_progressive = bool(img.info.get("progressive") or img.info.get("progression"))
    except Image.DecompressionBombError as exc:
        collector.error("00009", rel_path, f"Icon exceeds pixel safety cap: {exc}")
        return
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        collector.error("00004", rel_path, f"Malformed or truncated JPEG icon: {exc}")
        return

    if fmt != "JPEG":
        collector.error("00007", rel_path, f"Unsupported icon format {fmt!r}; expected JPEG")
        return
    if not (has_jpeg_soi and has_jpeg_eoi):
        collector.error(
            "00004",
            rel_path,
            "Malformed JPEG icon: missing required SOI (FFD8) or EOI (FFD9) markers",
        )
        return
    if size[0] * size[1] > MAX_ICON_PIXELS:
        collector.error(
            "00009",
            rel_path,
            f"Icon dimensions {size[0]}x{size[1]} ({size[0] * size[1]} pixels) exceed "
            f"{MAX_ICON_PIXELS} pixel safety cap",
        )
        return
    if mode != "RGB":
        collector.error(
            "00007",
            rel_path,
            f"Unsupported JPEG icon color mode {mode!r}; expected baseline 'RGB'",
        )
        return
    if is_progressive:
        collector.error(
            "00007",
            rel_path,
            "Progressive JPEG icons are not supported; use baseline RGB JPEG",
        )
        return
    if size != REQUIRED_ICON_SIZE:
        collector.error(
            "00001",
            rel_path,
            f"Icon dimensions {size[0]}x{size[1]} do not match required 276x162",
        )
        return

    try:
        with Image.open(io.BytesIO(raw)) as verify_img:
            verify_img.verify()
        with Image.open(io.BytesIO(raw)) as decoded:
            decoded.load()
    except Image.DecompressionBombError as exc:
        collector.error("00009", rel_path, f"Icon exceeds pixel safety cap: {exc}")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        collector.error("00004", rel_path, f"Malformed or truncated JPEG icon: {exc}")


def _validate_manifest_unit_envelope(
    manifest_doc: SiiDocument,
    manifest_loc: str,
    collector: ValidationCollector,
) -> SiiUnitBlock | None:
    """Verify manifest.sii contains strictly one ``mod_package`` unit and no stray unit classes."""
    for unit in manifest_doc.units:
        if unit.class_name != "mod_package":
            collector.error(
                "00003",
                manifest_loc,
                f"Disallowed unit class {unit.class_name!r} in manifest.sii; "
                "only 'mod_package' is allowed",
            )

    mod_units = manifest_doc.find_units(class_name="mod_package")
    if len(mod_units) != 1:
        collector.error(
            "00001",
            manifest_loc,
            f"Expected exactly 1 mod_package unit in manifest.sii, found {len(mod_units)}",
        )
        return None
    return mod_units[0]


def _validate_manifest_workshop_rules(
    mod_unit: SiiUnitBlock,
    manifest_loc: str,
    *,
    workshop_mode: bool,
    collector: ValidationCollector,
) -> None:
    """Validate unknown manifest attributes, ``display_name``, and Workshop-only restrictions."""
    for attr in mod_unit.attributes:
        if attr.key not in ALLOWED_MANIFEST_ATTRS:
            collector.warning(
                "WARN 00002",
                manifest_loc,
                f"Unknown or unused mod_package attribute {attr.key!r}",
            )

    for dn_attr in mod_unit.get_attributes("display_name"):
        dn_val, dn_quoted = unquote_sii_string(dn_attr.raw_value)
        if not dn_quoted:
            collector.error(
                "00004",
                manifest_loc,
                "Attribute 'display_name' in mod_package must be a quoted string literal",
            )
        elif not dn_val.strip():
            collector.error(
                "00005",
                manifest_loc,
                "Attribute 'display_name' in mod_package must not be empty",
            )

    if workshop_mode:
        if mod_unit.get_attributes("display_name"):
            collector.warning(
                "WARN 00001",
                manifest_loc,
                "display_name must be omitted from Steam Workshop manifest.sii",
            )
        if mod_unit.get_attributes("compatible_versions"):
            collector.error(
                "00010",
                manifest_loc,
                "compatible_versions[] is not allowed in Steam Workshop manifest.sii",
            )
            collector.warning(
                "WARN 00002",
                manifest_loc,
                "Unused field compatible_versions[] set in Workshop manifest.sii",
            )


def _validate_manifest_scalars(
    mod_unit: SiiUnitBlock,
    manifest_loc: str,
    collector: ValidationCollector,
) -> None:
    """Validate required scalar manifest attributes (``package_version``, ``author``, Convoy)."""
    for req_key in ("package_version", "author"):
        scalar = mod_unit.get_scalar(req_key)
        if scalar is None:
            collector.error(
                "00005",
                manifest_loc,
                f"Missing required non-empty attribute {req_key!r} in mod_package",
            )
        else:
            req_val, req_quoted = unquote_sii_string(scalar.raw_value)
            if not req_quoted:
                collector.error(
                    "00004",
                    manifest_loc,
                    f"Attribute {req_key!r} in mod_package must be a quoted string literal",
                )
            elif not req_val.strip():
                collector.error(
                    "00005",
                    manifest_loc,
                    f"Missing required non-empty attribute {req_key!r} in mod_package",
                )

    mp_attr = mod_unit.get_scalar("mp_mod_optional")
    if mp_attr is None:
        collector.error(
            "00005",
            manifest_loc,
            "Missing required attribute 'mp_mod_optional: true' in mod_package",
        )
    else:
        try:
            mp_val = parse_sii_bool(mp_attr.raw_value)
        except ValueError as exc:
            collector.error("00004", manifest_loc, f"Invalid mp_mod_optional boolean: {exc}")
        else:
            if not mp_val:
                collector.error(
                    "00005",
                    manifest_loc,
                    "mp_mod_optional must be true for Core realism packages",
                )


def _validate_manifest_categories(
    mod_unit: SiiUnitBlock,
    manifest_loc: str,
    collector: ValidationCollector,
) -> None:
    """Validate ``category[]`` syntax, quoting, official SCS allowlist, uniqueness, and count."""
    cat_attrs = mod_unit.get_attributes("category")
    if not cat_attrs:
        collector.error(
            "00005",
            manifest_loc,
            "Missing required category[] attribute in mod_package",
        )
        return

    seen_categories: set[str] = set()
    for attr in cat_attrs:
        if not (attr.is_append or attr.index is not None):
            collector.error(
                "00004",
                manifest_loc,
                "Attribute 'category' must use array syntax 'category[]' in mod_package",
            )
        cat, cat_quoted = unquote_sii_string(attr.raw_value)
        if not cat_quoted:
            collector.error(
                "00004",
                manifest_loc,
                "Attribute 'category[]' in mod_package must be a quoted string literal",
            )
            continue
        if cat not in VALID_SCS_CATEGORIES:
            collector.error(
                "00005",
                manifest_loc,
                f"Invalid SCS category {cat!r}; must be one of the 18 official SCS categories",
            )
        elif cat in seen_categories:
            collector.error(
                "00003",
                manifest_loc,
                f"Duplicate category[] entry {cat!r} in mod_package",
            )
        else:
            seen_categories.add(cat)

    if len(cat_attrs) > 2:
        collector.warning(
            "WARN 00001",
            manifest_loc,
            f"Too many category[] entries ({len(cat_attrs)}); SCS allows at most 2",
        )


def _validate_manifest_asset_ref(
    archive: VfsArchive,
    mod_unit: SiiUnitBlock,
    *,
    attr_key: str,
    expected_ext: str,
    location_hint: str,
    manifest_loc: str,
    rel_prefix: str,
    collector: ValidationCollector,
    on_bytes: Callable[[bytes, str], None],
) -> str | None:
    """Validate a root asset reference (``icon`` or ``description_file``) and inspect its bytes."""
    asset_attr = mod_unit.get_scalar(attr_key)
    if asset_attr is None:
        collector.error(
            "00005",
            manifest_loc,
            f"Missing required {attr_key!r} attribute in mod_package",
        )
        return None

    raw_name, is_quoted = unquote_sii_string(asset_attr.raw_value)
    if not is_quoted:
        collector.error(
            "00004",
            manifest_loc,
            f"Attribute {attr_key!r} in mod_package must be a quoted string literal",
        )
        return None

    if not raw_name.strip():
        collector.error(
            "00005",
            manifest_loc,
            f"Missing required {attr_key!r} attribute in mod_package",
        )
        return None

    if "/" in raw_name or "\\" in raw_name:
        collector.error(
            "00001",
            manifest_loc,
            f"{attr_key} {raw_name!r} must be a filename {location_hint}",
        )
        return None

    if not raw_name.lower().endswith(expected_ext):
        collector.error(
            "00001",
            manifest_loc,
            f"{attr_key} {raw_name!r} must use the {expected_ext} extension",
        )
        return None

    asset_loc = f"{rel_prefix}{raw_name}"
    if not archive.exists(raw_name):
        collector.error("00002", asset_loc, f"Declared {attr_key} {raw_name!r} not found")
        return raw_name

    asset_raw = _read_archive_entry(archive, raw_name, asset_loc, collector)
    if asset_raw is not None:
        on_bytes(asset_raw, asset_loc)
    return raw_name


def _validate_manifest(
    archive: VfsArchive,
    *,
    prefix: str,
    workshop_mode: bool,
    collector: ValidationCollector,
) -> tuple[str | None, str | None]:
    """Validate ``manifest.sii`` and return ``(icon_name, description_file)`` if declared."""
    rel_prefix = f"{prefix}/" if prefix else ""
    manifest_loc = f"{rel_prefix}manifest.sii"

    if not archive.exists("manifest.sii"):
        collector.error("00002", manifest_loc, "Missing required manifest.sii at package root")
        return None, None

    manifest_raw = _read_archive_entry(archive, "manifest.sii", manifest_loc, collector)
    if manifest_raw is None:
        return None, None

    check_license_taint_bytes(manifest_raw, manifest_loc, collector)

    manifest_doc = _parse_and_record_sii_hygiene(
        manifest_raw,
        manifest_loc,
        require_siinunit=True,
        collector=collector,
    )
    if manifest_doc is None:
        return None, None

    mod_unit = _validate_manifest_unit_envelope(manifest_doc, manifest_loc, collector)
    if mod_unit is None:
        return None, None

    _validate_manifest_workshop_rules(
        mod_unit,
        manifest_loc,
        workshop_mode=workshop_mode,
        collector=collector,
    )
    _validate_manifest_scalars(mod_unit, manifest_loc, collector)
    _validate_manifest_categories(mod_unit, manifest_loc, collector)

    icon_name = _validate_manifest_asset_ref(
        archive,
        mod_unit,
        attr_key="icon",
        expected_ext=".jpg",
        location_hint="in the same directory as manifest.sii",
        manifest_loc=manifest_loc,
        rel_prefix=rel_prefix,
        collector=collector,
        on_bytes=lambda raw, loc: _validate_icon_bytes(raw, loc, collector),
    )

    def _check_description_bytes(raw: bytes, loc: str) -> None:
        check_license_taint_bytes(raw, loc, collector)
        _validate_utf8_lf_text(raw, loc, collector)

    desc_name = _validate_manifest_asset_ref(
        archive,
        mod_unit,
        attr_key="description_file",
        expected_ext=".txt",
        location_hint="beside manifest.sii",
        manifest_loc=manifest_loc,
        rel_prefix=rel_prefix,
        collector=collector,
        on_bytes=_check_description_bytes,
    )

    return icon_name, desc_name
