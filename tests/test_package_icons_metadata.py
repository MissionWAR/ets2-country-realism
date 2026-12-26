"""Unit and contract tests for clean-room 276x162 icons and Workshop/local metadata."""

from __future__ import annotations

import io
import pathlib
import re
from typing import cast

import pytest
from PIL import Image

from ets2_realism.package.icons import (
    ICON_SIZE,
    generate_all_icons,
    generate_promods_icons,
    render_edition_icon_bytes,
    render_promods_icon_bytes,
)
from ets2_realism.package.metadata import (
    DEFAULT_AUTHOR,
    LOCAL_DISPLAY_NAMES,
    MANAGED_MANIFEST_MARKER,
    PROMODS_LOCAL_DISPLAY_NAMES,
    WORKSHOP_CATEGORIES,
    render_combo_description_txt,
    render_description_txt,
    render_manifest_sii,
    render_promods_description_txt,
    render_promods_manifest_sii,
    render_versions_sii,
)
from ets2_realism.registry.models import Season
from ets2_realism.sii.document import SiiDocument
from ets2_realism.sii.hygiene import validate_sii_hygiene
from ets2_realism.sii.lexer import parse_sii_bool, unquote_sii_string
from ets2_realism.validate.invariants import check_license_taint_bytes
from ets2_realism.validate.models import ValidationCollector

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_ICONS_DIR = REPO_ROOT / "assets" / "icons"
MAX_SCS_FILE_BYTES = 1_048_576

_D16_REQUIRED_ATTRIBUTIONS: tuple[str, ...] = (
    "EC Weekly Oil Bulletin CC BY 4.0",
    "fuel-prices.eu CC BY 4.0",
    "UK DESNZ OGL v3",
    "Norway SSB CC BY 4.0",
    "France Licence Ouverte",
    "Italy MIMIT IODL 2.0",
    "Spain MITECO",
    "Netherlands CBS",
    "Germany Tankerkönig CC BY 4.0",
    "Frankfurter v2 MIT",
    "ECB",
    "fawazahmed0 CC0",
)

_COACH_POLICY_REQUIRED_TOKENS: tuple[str, ...] = (
    "M3 Class III",
    "Tempo-100",
    "100 km/h",
    "2002/85/EC",
    "60 mph",
    "Finland",
    "Estonia",
)


def _assert_coach_policy_and_zero_taint(raw: bytes, label: str) -> None:
    text = raw.decode("utf-8")
    for token in _COACH_POLICY_REQUIRED_TOKENS:
        assert token in text, f"Missing Coach policy token {token!r} in {label}"

    collector = ValidationCollector()
    check_license_taint_bytes(raw, label, collector)
    report = collector.build_report(label, "workshop")
    assert report.ok is True, f"License taint violations in {label}: {report.issues}"
    assert report.issues == []


def _assert_valid_clean_room_jpeg(raw: bytes) -> None:
    assert 0 < len(raw) < MAX_SCS_FILE_BYTES
    assert raw.startswith(b"\xff\xd8")
    assert raw.endswith(b"\xff\xd9")

    with Image.open(io.BytesIO(raw)) as verify_img:
        verify_img.verify()

    with Image.open(io.BytesIO(raw)) as img:
        img.load()
        assert img.format == "JPEG"
        assert img.mode == "RGB"
        assert img.size == ICON_SIZE == (276, 162)
        assert len(img.getexif()) == 0
        info = cast(dict[str, object], img.info)
        assert "icc_profile" not in info
        assert "exif" not in info
        assert not info.get("progressive", False)


def test_render_edition_icon_bytes_clean_room_and_distinct() -> None:
    summer_bytes = render_edition_icon_bytes("summer")
    winter_bytes = render_edition_icon_bytes("winter")

    _assert_valid_clean_room_jpeg(summer_bytes)
    _assert_valid_clean_room_jpeg(winter_bytes)
    assert summer_bytes != winter_bytes
    assert summer_bytes == render_edition_icon_bytes("summer")
    assert winter_bytes == render_edition_icon_bytes("winter")


def test_generate_all_icons_writes_expected_files(tmp_path: pathlib.Path) -> None:
    written = generate_all_icons(tmp_path)
    assert set(written.keys()) == {"summer", "winter"}
    for edition, path in written.items():
        assert path == tmp_path / f"{edition}.jpg"
        assert path.is_file()
        _assert_valid_clean_room_jpeg(path.read_bytes())


@pytest.mark.parametrize("edition", ["summer", "winter"])
def test_committed_assets_icons_exist_and_are_clean(edition: Season) -> None:
    icon_path = ASSETS_ICONS_DIR / f"{edition}.jpg"
    assert icon_path.is_file(), f"Missing committed clean-room icon: {icon_path}"
    _assert_valid_clean_room_jpeg(icon_path.read_bytes())


def test_committed_icons_are_distinct() -> None:
    summer = (ASSETS_ICONS_DIR / "summer.jpg").read_bytes()
    winter = (ASSETS_ICONS_DIR / "winter.jpg").read_bytes()
    assert summer != winter


def test_render_versions_sii_hygiene_and_structure() -> None:
    raw = render_versions_sii()
    assert validate_sii_hygiene(raw, require_siinunit=True) == []
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw

    doc = SiiDocument.parse(raw, require_siinunit=True)
    units = doc.find_units(class_name="package_version_info")
    assert len(units) == 1
    unit = units[0]
    assert unit.unit_name == ".universal"
    pkg_name_attr = unit.get_scalar("package_name")
    assert pkg_name_attr is not None
    assert unquote_sii_string(pkg_name_attr.raw_value) == ("universal", True)
    assert unit.get_attributes("compatible_versions") == []


@pytest.mark.parametrize("edition", ["summer", "winter"])
def test_render_manifest_sii_workshop_mode_omits_forbidden_fields(edition: Season) -> None:
    raw = render_manifest_sii(edition, "1.62-2026.47", workshop=True)
    assert validate_sii_hygiene(raw, require_siinunit=True) == []
    text = raw.decode("utf-8")
    assert "display_name" not in text
    assert "compatible_versions" not in text

    doc = SiiDocument.parse(raw, require_siinunit=True)
    units = doc.find_units(class_name="mod_package")
    assert len(units) == 1
    unit = units[0]
    assert unit.unit_name == ".package_name"

    pkg_ver = unit.get_scalar("package_version")
    author = unit.get_scalar("author")
    icon = unit.get_scalar("icon")
    desc = unit.get_scalar("description_file")
    mp_opt = unit.get_scalar("mp_mod_optional")
    assert pkg_ver is not None and unquote_sii_string(pkg_ver.raw_value) == ("1.62-2026.47", True)
    assert author is not None and unquote_sii_string(author.raw_value) == (DEFAULT_AUTHOR, True)
    assert icon is not None and unquote_sii_string(icon.raw_value) == ("mod_icon.jpg", True)
    assert desc is not None and unquote_sii_string(desc.raw_value) == ("description.txt", True)
    assert mp_opt is not None and parse_sii_bool(mp_opt.raw_value) is True

    categories = [unquote_sii_string(a.raw_value)[0] for a in unit.get_attributes("category")]
    assert tuple(categories) == WORKSHOP_CATEGORIES == ("other", "ai_traffic")
    assert unit.get_scalar("display_name") is None
    assert unit.get_attributes("compatible_versions") == []


@pytest.mark.parametrize("edition", ["summer", "winter"])
def test_render_manifest_sii_local_mode_includes_display_name_only(edition: Season) -> None:
    raw = render_manifest_sii(edition, "1.62-2026.47", workshop=False, author="Custom Author")
    assert validate_sii_hygiene(raw, require_siinunit=True) == []
    text = raw.decode("utf-8")
    assert "compatible_versions" not in text

    doc = SiiDocument.parse(raw, require_siinunit=True)
    unit = doc.get_unit(class_name="mod_package")
    assert unit is not None
    display_name = unit.get_scalar("display_name")
    author = unit.get_scalar("author")
    assert display_name is not None
    assert unquote_sii_string(display_name.raw_value) == (LOCAL_DISPLAY_NAMES[edition], True)
    assert author is not None
    assert unquote_sii_string(author.raw_value) == ("Custom Author", True)


@pytest.mark.parametrize("bad_input", ["", "   ", "bad\\author", "bad\x00author"])
def test_render_manifest_sii_rejects_invalid_author_or_version(bad_input: str) -> None:
    with pytest.raises(ValueError):
        render_manifest_sii("summer", "1.62-2026.47", workshop=True, author=bad_input)
    with pytest.raises(ValueError):
        render_manifest_sii("summer", bad_input, workshop=True)


@pytest.mark.parametrize("edition", ["summer", "winter"])
def test_render_description_txt_hygiene_attribution_and_no_volatile_tokens(
    edition: Season,
) -> None:
    raw = render_description_txt(edition)
    assert 0 < len(raw) < MAX_SCS_FILE_BYTES
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw
    assert raw == render_description_txt(edition)

    text = raw.decode("utf-8")
    assert "MIT" in text
    assert "CC BY 4.0" in text
    assert "36" in text
    assert "1.62" in text
    assert edition.capitalize() in text
    assert "Zero-DDS" in text
    assert "43" in text

    # D-16 complete open-data source & license attributions
    for attribution in _D16_REQUIRED_ATTRIBUTIONS:
        assert attribution in text, f"Missing D-16 attribution in description.txt: {attribution!r}"

    # Must NOT embed volatile ISO dates or ISO-week package_version strings (TRAP 4)
    assert re.search(r"\b20\d{2}-\d{2}-\d{2}\b", text) is None
    assert re.search(r"1\.62-\d{4}\.\d{2}", text) is None
    # D-11: Core description.txt stays Vanilla-36 scoped and unchurned by global Coach audit
    assert "225/225" not in text
    assert "ADR 65/00" not in text
    _assert_coach_policy_and_zero_taint(raw, f"core-{edition}/description.txt")


def test_promods_icons_clean_room_distinct_and_committed(tmp_path: pathlib.Path) -> None:
    summer_pm = render_promods_icon_bytes("summer")
    winter_pm = render_promods_icon_bytes("winter")

    _assert_valid_clean_room_jpeg(summer_pm)
    _assert_valid_clean_room_jpeg(winter_pm)
    assert summer_pm != winter_pm
    assert summer_pm != render_edition_icon_bytes("summer")
    assert winter_pm != render_edition_icon_bytes("winter")
    assert summer_pm == render_promods_icon_bytes("summer")
    assert winter_pm == render_promods_icon_bytes("winter")

    written = generate_promods_icons(tmp_path)
    assert set(written.keys()) == {"summer", "winter"}
    assert written["summer"] == tmp_path / "promods_summer.jpg"
    assert written["winter"] == tmp_path / "promods_winter.jpg"
    assert written["summer"].read_bytes() == summer_pm
    assert written["winter"].read_bytes() == winter_pm

    # Checked-in assets/icons/promods_{summer,winter}.jpg match deterministic output byte-for-byte
    assert (ASSETS_ICONS_DIR / "promods_summer.jpg").read_bytes() == summer_pm
    assert (ASSETS_ICONS_DIR / "promods_winter.jpg").read_bytes() == winter_pm

    # TRAP 4: generate_all_icons() still returns exact {"summer", "winter"}
    core_written = generate_all_icons(tmp_path / "core_only")
    assert set(core_written.keys()) == {"summer", "winter"}


@pytest.mark.parametrize("edition", ["summer", "winter"])
def test_manifest_embeds_self_exclusion_comment_and_promods_metadata(edition: Season) -> None:
    core_ws = render_manifest_sii(edition, "1.62-2026.47", workshop=True)
    assert f"{MANAGED_MANIFEST_MARKER} kind=core" in core_ws.decode("utf-8")

    pm_ws = render_promods_manifest_sii(edition, "1.62-2026.47", workshop=True)
    assert validate_sii_hygiene(pm_ws, require_siinunit=True) == []
    pm_ws_text = pm_ws.decode("utf-8")
    assert f"{MANAGED_MANIFEST_MARKER} kind=promods" in pm_ws_text
    assert "display_name" not in pm_ws_text
    assert "compatible_versions" not in pm_ws_text

    pm_local = render_promods_manifest_sii(edition, "1.62-2026.47", workshop=False)
    assert validate_sii_hygiene(pm_local, require_siinunit=True) == []
    pm_doc = SiiDocument.parse(pm_local, require_siinunit=True)
    pm_unit = pm_doc.get_unit(class_name="mod_package")
    assert pm_unit is not None
    dn = pm_unit.get_scalar("display_name")
    assert dn is not None
    assert unquote_sii_string(dn.raw_value) == (PROMODS_LOCAL_DISPLAY_NAMES[edition], True)
    # Comment marker does not leak as a mod_package attribute (zero WARN 00002 per TRAP 5)
    assert all(not attr.key.startswith("#") for attr in pm_unit.attributes)

    # ProMods description.txt includes D-16 attributions and zero volatile dates (TRAP 9)
    pm_desc = render_promods_description_txt(edition)
    assert 0 < len(pm_desc) < MAX_SCS_FILE_BYTES
    assert not pm_desc.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in pm_desc
    assert pm_desc == render_promods_description_txt(edition)
    pm_desc_text = pm_desc.decode("utf-8")
    assert "ProMods" in pm_desc_text
    assert "EU + ME + MA + TGS" in pm_desc_text
    assert "motorway.urban_limit" in pm_desc_text
    assert "non-EU" in pm_desc_text
    assert "winter drops" in pm_desc_text
    assert "Zero-DDS" in pm_desc_text
    for attribution in _D16_REQUIRED_ATTRIBUTIONS:
        assert attribution in pm_desc_text
    assert re.search(r"\b20\d{2}-\d{2}-\d{2}\b", pm_desc_text) is None
    assert re.search(r"1\.62-\d{4}\.\d{2}", pm_desc_text) is None
    _assert_coach_policy_and_zero_taint(pm_desc, f"promods-{edition}/description.txt")


@pytest.mark.parametrize("edition", ["summer", "winter"])
def test_render_combo_description_txt_hygiene_attribution_coach_policy_and_no_taint(
    edition: Season,
) -> None:
    raw = render_combo_description_txt(edition)
    assert 0 < len(raw) < MAX_SCS_FILE_BYTES
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw
    assert raw == render_combo_description_txt(edition)

    text = raw.decode("utf-8")
    assert "Combo" in text
    assert edition.capitalize() in text
    assert "225/225" in text
    assert "ADR 65/00" in text
    assert "70 mph" in text
    assert "110 km/h" in text
    assert "non-EU" in text
    assert "winter drops" in text
    for attribution in _D16_REQUIRED_ATTRIBUTIONS:
        assert attribution in text, (
            f"Missing D-16 attribution in combo description.txt: {attribution!r}"
        )
    assert re.search(r"\b20\d{2}-\d{2}-\d{2}\b", text) is None
    assert re.search(r"1\.62-\d{4}\.\d{2}", text) is None
    _assert_coach_policy_and_zero_taint(raw, f"combo-{edition}/description.txt")
