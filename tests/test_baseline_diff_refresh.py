"""Offline synthetic HashFS v2 tests for baseline diffing and refresh workflows."""

from __future__ import annotations

import json
import pathlib
import struct
import zlib

import pytest

from ets2_realism.baseline.extractor import (
    extract_baseline,
    probe_dlc_archives,
    write_baseline_bundle,
)
from ets2_realism.baseline.models import (
    BaselineBundle,
    BaselineCountry,
    BaselineManifest,
    BaselineSpeedLimit,
    CountriesBaseline,
    FuelBoardsBaseline,
    LocalesBaseline,
    SpeedLimitsBaseline,
)
from ets2_realism.sii.speed_limits import LaneSpeedRule, VehicleSpeedLimitBlock
from ets2_realism.vfs.cityhash import hash_vfs_path

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
COMMITTED_BASELINE_DIR = REPO_ROOT / "data" / "baselines" / "ets2_1.62_def"


def _encode_v2_dir_listing(items: list[str]) -> bytes:
    encoded = [item.encode("utf-8") for item in items]
    header = struct.pack("<I", len(encoded))
    lengths = bytes(len(entry) for entry in encoded)
    return header + lengths + b"".join(encoded)


def _build_hashfs_v2(
    dest: pathlib.Path,
    files: dict[str, bytes],
    *,
    dirs: dict[str, list[str]],
    compress: bool = True,
    comp_nibbles: dict[str, int] | None = None,
) -> pathlib.Path:
    """Build a synthetic HashFS v2 archive with 16-byte alignment."""
    cursor = 128
    blob_parts: list[bytes] = [b"\x00" * (cursor - 44)]
    meta_words: list[int] = []
    entry_rows: list[tuple[int, int, int, int]] = []

    def append_blob(payload: bytes) -> int:
        nonlocal cursor
        pad = (-cursor) % 16
        if pad:
            blob_parts.append(b"\x00" * pad)
            cursor += pad
        off_blocks = cursor // 16
        blob_parts.append(payload)
        cursor += len(payload)
        return off_blocks

    for dir_path, items in dirs.items():
        entry_hash = hash_vfs_path(dir_path)
        raw = _encode_v2_dir_listing(items)
        stored = zlib.compress(raw) if compress else raw
        comp_nibble = 1 if compress else 0
        off_blocks = append_blob(stored)
        midx = len(meta_words)
        meta_words.extend(
            [
                (0x81 << 24) | (midx + 1),
                (comp_nibble << 28) | len(stored),
                len(raw),
                0,
                off_blocks,
            ]
        )
        entry_rows.append((entry_hash, midx, 1, 5))

    for file_path, raw in files.items():
        entry_hash = hash_vfs_path(file_path)
        comp_nibble = (
            comp_nibbles[file_path]
            if comp_nibbles is not None and file_path in comp_nibbles
            else (1 if compress else 0)
        )
        stored = zlib.compress(raw) if comp_nibble == 1 else raw
        off_blocks = append_blob(stored)
        midx = len(meta_words)
        meta_words.extend(
            [
                (0x80 << 24) | (midx + 1),
                (comp_nibble << 28) | len(stored),
                len(raw),
                0,
                off_blocks,
            ]
        )
        entry_rows.append((entry_hash, midx, 1, 4))

    entry_rows.sort(key=lambda row: row[0])
    raw_entry_table = b"".join(struct.pack("<QIHH", *row) for row in entry_rows)
    raw_meta_table = struct.pack(f"<{len(meta_words)}I", *meta_words) if meta_words else b""
    stored_entry_table = zlib.compress(raw_entry_table)
    stored_meta_table = zlib.compress(raw_meta_table)

    pad_e = (-cursor) % 16
    if pad_e:
        blob_parts.append(b"\x00" * pad_e)
        cursor += pad_e
    entry_table_offset = cursor
    blob_parts.append(stored_entry_table)
    cursor += len(stored_entry_table)

    pad_m = (-cursor) % 16
    if pad_m:
        blob_parts.append(b"\x00" * pad_m)
        cursor += pad_m
    meta_table_offset = cursor
    blob_parts.append(stored_meta_table)
    cursor += len(stored_meta_table)

    header = struct.pack(
        "<4sHH4sIIIIQQ",
        b"SCS#",
        2,
        0,
        b"CITY",
        len(entry_rows),
        len(stored_entry_table),
        len(meta_words),
        len(stored_meta_table),
        entry_table_offset,
        meta_table_offset,
    )
    dest.write_bytes(header + b"".join(blob_parts))
    return dest


def _synthetic_base_def_files() -> dict[str, bytes]:
    iceland_sui = (
        b"country_data : country.data.iceland\n{\n"
        b"\tcountry_id: 26\n"
        b'\tname: "\xc3\x8dsland"\n'
        b'\tname_localized: "@@iceland@@"\n'
        b'\tcountry_code: "IS"\n'
        b"\tiso_country_code: isl\n"
        b"\tpos: (-83000, 0, -68000)\n"
        b"\tfuel_price: 2.307\n"
        b"\tlights_mandatory: true\n"
        b"\tdriving_tired_offence: true\n"
        b"\timperial_units: false\n"
        b"\tleftside_traffic: false\n"
        b"\ttrailer_standalone: false\n"
        b"\ttime_zone: 0\n"
        b'\ttime_zone_name: "@@tz_gmt@@"\n'
        b"\tmass_limit_per_axle_count[]: 18000\n"
        b"\tmass_limit_per_axle_count[]: 29000\n"
        b"\tmass_limit_per_axle_count[]: 38000\n"
        b"\tmass_limit_per_axle_count[]: 46000\n"
        b"\tmass_limit_per_axle_count[]: 60000\n"
        b"}\n"
    )
    uk_sui = (
        b"country_data : country.data.uk\n{\n"
        b"\tcountry_id: 40\n"
        b'\tname: "United Kingdom"\n'
        b'\tname_localized: "@@uk@@"\n'
        b'\tcountry_code: "UK"\n'
        b"\tiso_country_code: gbr\n"
        b"\tpos: (-35000, 0, -22000)\n"
        b"\tfuel_price: 1.72\n"
        b"\tlights_mandatory: false\n"
        b"\tdriving_tired_offence: true\n"
        b"\timperial_units: true\n"
        b"\tleftside_traffic: true\n"
        b"\ttrailer_standalone: false\n"
        b"\ttime_zone: 60\n"
        b'\ttime_zone_name: "@@tz_bst@@"\n'
        b"\tmass_limit_per_axle_count[]: 18000\n"
        b"\tmass_limit_per_axle_count[]: 26000\n"
        b"\tmass_limit_per_axle_count[]: 36000\n"
        b"\tmass_limit_per_axle_count[]: 40000\n"
        b"}\n"
    )
    bosnia_sui = (
        b"country_data : country.data.bosnia\n{\n"
        b"\tcountry_id: 17\n"
        b'\tname: "Bosna i Hercegovina"\n'
        b'\tname_localized: "@@bosnia@@"\n'
        b'\tcountry_code: "BIH"\n'
        b'\tiso_country_code: "bih"\n'
        b"\tpos: (43000, 0, 38000)\n"
        b"\tfuel_price: 1.45\n"
        b"\tlights_mandatory: true\n"
        b"\tdriving_tired_offence: true\n"
        b"\timperial_units: false\n"
        b"\tleftside_traffic: false\n"
        b"\ttrailer_standalone: false\n"
        b"\ttime_zone: 120\n"
        b'\ttime_zone_name: "@@tz_cest@@"\n'
        b"\tregions[]: rep_srpska\n"
        b"\tregion_areas[]: (41000, 48000, 35000, 42000)\n"
        b"\tmass_limit_per_axle_count[]: 18000\n"
        b"\tmass_limit_per_axle_count[]: 26000\n"
        b"\tmass_limit_per_axle_count[]: 36000\n"
        b"\tmass_limit_per_axle_count[]: 40000\n"
        b"}\n"
    )
    russia_sui = (
        b"country_data : country.data.russia\n{\n"
        b"\tcountry_id: 38\n"
        b'\tname: "\xd0\xa0\xd0\xbe\xd1\x81\xd1\x81\xd0\xb8\xd1\x8f"\n'
        b'\tname_localized: "@@russia@@"\n'
        b'\tcountry_code: "RU"\n'
        b"\tiso_country_code: rus\n"
        b"\tpos: (55000, 0, -25000)\n"
        b"\tfuel_price: 0.74\n"
        b"\tlights_mandatory: true\n"
        b"\tdriving_tired_offence: true\n"
        b"\timperial_units: false\n"
        b"\tleftside_traffic: false\n"
        b"\ttrailer_standalone: false\n"
        b"\ttime_zone: 180\n"
        b'\ttime_zone_name: "@@tz_msk@@"\n'
        b"\tsecondary_time_zone_area[]: (20000, 50000, -50000, -10000)\n"
        b"\tsecondary_time_zone[]: 120\n"
        b'\tsecondary_time_zone_name[]: "@@tz_eest@@"\n'
        b"\tmass_limit_per_axle_count[]: 18000\n"
        b"\tmass_limit_per_axle_count[]: 25000\n"
        b"\tmass_limit_per_axle_count[]: 36000\n"
        b"\tmass_limit_per_axle_count[]: 40000\n"
        b"\tmass_limit_per_axle_count[]: 44000\n"
        b"}\n"
    )
    sl_iceland = (
        b"SiiNunit\n{\n"
        b"country_speed_limit : .speed_limit.car {\n"
        b"\tvehicle_speed_class: car\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 90\n\turban_limit[]: 50\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.truck {\n"
        b"\tvehicle_speed_class: truck\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 80\n\turban_limit[]: 50\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.bus {\n"
        b"\tvehicle_speed_class: bus\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 80\n\turban_limit[]: 50\n"
        b"}\n"
        b"}\n"
    )
    sl_uk = (
        b"SiiNunit\n{\n"
        b"country_speed_limit : .speed_limit.car {\n"
        b"\tvehicle_speed_class: car\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 97\n\turban_limit[]: 48\n"
        b"\tlane_speed_class[]: motorway\n\tlimit[]: 113\n\turban_limit[]: 48\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.truck {\n"
        b"\tvehicle_speed_class: truck\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 64\n\turban_limit[]: 48\n"
        b"\tlane_speed_class[]: motorway\n\tlimit[]: 97\n\turban_limit[]: 48\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.bus {\n"
        b"\tvehicle_speed_class: bus\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 80\n\turban_limit[]: 48\n"
        b"\tlane_speed_class[]: motorway\n\tlimit[]: 113\n\turban_limit[]: 48\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.train {\n"
        b"\tvehicle_speed_class: train\n"
        b"\tlane_speed_class[]: local_road\n\turban_limit[]: 60\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.tram {\n"
        b"\tvehicle_speed_class: tram\n"
        b"\tlane_speed_class[]: local_road\n\turban_limit[]: 50\n"
        b"}\n"
        b"}\n"
    )
    sl_bosnia = (
        b"SiiNunit\n{\n"
        b"country_speed_limit : .speed_limit.car {\n"
        b"\tvehicle_speed_class: car\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 80\n\turban_limit[]: 50\n"
        b"\tlane_speed_class[]: slow_road\n\tlimit[]: 60\n\turban_limit[]: 40\n\tuncommon[]: true\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.truck {\n"
        b"\tvehicle_speed_class: truck\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 80\n\turban_limit[]: 50\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.bus {\n"
        b"\tvehicle_speed_class: bus\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 80\n\turban_limit[]: 50\n"
        b"}\n"
        b"}\n"
    )
    sl_russia = (
        b"SiiNunit\n{\n"
        b"country_speed_limit : .speed_limit.car {\n"
        b"\tvehicle_speed_class: car\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 90\n\turban_limit[]: 60\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.truck {\n"
        b"\tvehicle_speed_class: truck\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 70\n\turban_limit[]: 60\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.bus {\n"
        b"\tvehicle_speed_class: bus\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 90\n\turban_limit[]: 60\n"
        b"}\n"
        b"}\n"
    )
    gas_uk_95 = (
        b"SiiNunit\n{\n"
        b"sign_board_template : _nameless.1.1 {\n"
        b'\tboard_name: "gas_uk_95"\n'
        b"\twidth: 2.0\n\theight: 1.0\n"
        b'\tmodel_name: ""\n\tboard_size: (2.0, 1.0)\n'
        b"\titems: 1\n\titems[0]: _nameless.1.2\n"
        b"\tdynamic_attributes: 0\n"
        b"}\n"
        b"sign_template_text : _nameless.1.2 {\n"
        b'\tfont_face: "/font/sign/gas_segment_7.font"\n'
        b"\tfont_size: 40.0\n"
        b"\ttext_halign: center\n\ttext_valign: center\n"
        b"\tfont_color: 4294967295\n\tfont_opacity: 1.0\n"
        b"\tline_spacing: 0.0\n\tletter_spacing: 0.0\n"
        b"\tid: 1\n\tarea_name: text\n\tarea_idx: 0\n"
        b"\tcoords_l: -40.0\n\tcoords_r: 40.0\n\tcoords_t: 20.0\n\tcoords_b: -20.0\n"
        b"\tz_order: 1\n\ttag: price\n"
        b"\th_align: center\n\tv_align: center\n"
        b'\ttext: "@@fp_uk_95@@"\n'
        b"}\n}\n"
    )
    gas_empty = (
        b"SiiNunit\n{\n"
        b"sign_board_template : _nameless.2.1 {\n"
        b'\tboard_name: "gas_empty"\n'
        b"\twidth: 1.0\n\theight: 1.0\n"
        b'\tmodel_name: ""\n\tboard_size: (1.0, 1.0)\n'
        b"\titems: 1\n\titems[0]: _nameless.2.2\n"
        b"\tdynamic_attributes: 0\n"
        b"}\n"
        b"sign_template_text : _nameless.2.2 {\n"
        b'\tfont_face: "/font/sign/gas_empty.font"\n'
        b"\tfont_size: 0.0\n"
        b"\ttext_halign: center\n\ttext_valign: center\n"
        b"\tfont_color: 4294967295\n\tfont_opacity: 0.0\n"
        b"\tline_spacing: 0.0\n\tletter_spacing: 0.0\n"
        b"\tid: 1\n\tarea_name: text\n\tarea_idx: 0\n"
        b"\tcoords_l: -10.0\n\tcoords_r: 10.0\n\tcoords_t: 10.0\n\tcoords_b: -10.0\n"
        b"\tz_order: 0\n\ttag: spacer\n"
        b"\th_align: center\n\tv_align: center\n"
        b'\ttext: " "\n'
        b"}\n}\n"
    )
    highway_fuel_exit = (
        b"SiiNunit\n{\n"
        b"sign_board_template : _nameless.3.1 {\n"
        b'\tmodel_name: "blkw_14005"\n\titems: 2\n'
        b"\titems[0]: _nameless.3.2\n\titems[1]: _nameless.3.3\n"
        b"}\n"
        b"sign_template_image : _nameless.3.2 {}\n"
        b'sign_template_text : _nameless.3.3 {\n\ttext: "FUEL EXIT"\n}\n'
        b"}\n"
    )
    return {
        "def/country/iceland.sui": iceland_sui,
        "def/country/uk.sui": uk_sui,
        "def/country/bosnia.sui": bosnia_sui,
        "def/country/russia.sui": russia_sui,
        "def/country/iceland/speed_limits.sii": sl_iceland,
        "def/country/uk/speed_limits.sii": sl_uk,
        "def/country/bosnia/speed_limits.sii": sl_bosnia,
        "def/country/russia/speed_limits.sii": sl_russia,
        "def/sign/board/gas_uk_95.sii": gas_uk_95,
        "def/sign/board/gas_empty.sii": gas_empty,
        "def/sign/board/highway_fuel_exit.sii": highway_fuel_exit,
    }


def _create_synthetic_162_install(root: pathlib.Path) -> pathlib.Path:
    """Create a synthetic HashFS v2 ETS2 1.62.3.3 install with benign traffic-only DLC."""
    root.mkdir(parents=True, exist_ok=True)

    _build_hashfs_v2(
        root / "version.scs",
        files={
            "version.sii": (
                b"SiiNunit\n{\nfs_pack_set : _nameless.1.1 {\n"
                b"\tapplication: eut2\n"
                b'\tversion: "1.62.3.3"\n'
                b"}\n}\n"
            )
        },
        dirs={"": ["version.sii"]},
    )

    def_files = _synthetic_base_def_files()
    def_files["def/country.sii"] = (
        b"SiiNunit\n{\n"
        b'@include "country/iceland.sui"\n'
        b'@include "country/uk.sui"\n'
        b'@include "country/bosnia.sui"\n'
        b'@include "country/russia.sui"\n'
        b"}\n"
    )
    _build_hashfs_v2(
        root / "def.scs",
        files=def_files,
        dirs={
            "": ["/def"],
            "def": ["country.sii", "/country", "/sign"],
            "def/country": [
                "iceland.sui",
                "uk.sui",
                "bosnia.sui",
                "russia.sui",
                "/iceland",
                "/uk",
                "/bosnia",
                "/russia",
            ],
            "def/country/iceland": ["speed_limits.sii"],
            "def/country/uk": ["speed_limits.sii"],
            "def/country/bosnia": ["speed_limits.sii"],
            "def/country/russia": ["speed_limits.sii"],
            "def/sign": ["/board"],
            "def/sign/board": [
                "gas_uk_95.sii",
                "gas_empty.sii",
                "highway_fuel_exit.sii",
            ],
        },
    )

    _build_hashfs_v2(
        root / "locale.scs",
        files={
            "locale/fuel_price_strings.sui": b'key[]: "fp_uk_95"\nval[]: "1.72"\n',
            "locale/en_gb/localization.sui": (
                b"SiiNunit\n{\nlocalization_db : .localization\n{\n"
                b'\tkey[]: "tz_gmt"\n\tval[]: "GMT"\n'
                b'\tkey[]: "tz_bst"\n\tval[]: "BST"\n'
                b'\tkey[]: "tz_cest"\n\tval[]: "CEST"\n'
                b'\tkey[]: "tz_msk"\n\tval[]: "MSK"\n'
                b'\tkey[]: "tz_eest"\n\tval[]: "EEST"\n'
                b"}\n}\n"
            ),
            "locale/is_is/localization.sui": (
                b"SiiNunit\n{\nlocalization_db : .localization\n{\n"
                b'\tkey[]: "tz_gmt"\n\tval[]: "GMT"\n'
                b"}\n}\n"
            ),
        },
        dirs={
            "locale": ["fuel_price_strings.sui", "/en_gb", "/is_is"],
            "locale/en_gb": ["localization.sui"],
            "locale/is_is": ["localization.sui"],
        },
    )

    _build_hashfs_v2(
        root / "dlc_traffic_only.scs",
        files={
            "def/country/italy/traffic.it.sii": b"SiiNunit\n{\n}\n",
        },
        dirs={
            "def/country": ["/italy"],
            "def/country/italy": ["traffic.it.sii"],
        },
    )
    return root


def _create_synthetic_163_ireland_install(root: pathlib.Path) -> pathlib.Path:
    """Create a synthetic ETS2 1.63.0.0 + Ireland DLC + stripped-root HashFS v2 install."""
    root.mkdir(parents=True, exist_ok=True)

    _build_hashfs_v2(
        root / "version.scs",
        files={
            "version.sii": (
                b"SiiNunit\n{\nfs_pack_set : _nameless.1.1 {\n"
                b"\tapplication: eut2\n"
                b'\tversion: "1.63.0.0"\n'
                b"}\n}\n"
            )
        },
        dirs={"": ["version.sii"]},
    )

    def_files = _synthetic_base_def_files()
    def_files["def/country.sii"] = (
        b"SiiNunit\n{\n"
        b'@include "country/iceland.sui"\n'
        b'@include "country/uk.sui"\n'
        b'@include "country/bosnia.sui"\n'
        b'@include "country/russia.sui"\n'
        b'@include "country/ireland.sui"\n'
        b"}\n"
    )
    # UK fuel_price edit (INFO)
    def_files["def/country/uk.sui"] = def_files["def/country/uk.sui"].replace(
        b"\tfuel_price: 1.72\n", b"\tfuel_price: 1.85\n"
    )
    # Bosnia axle limit edit (ACTION_REQUIRED)
    def_files["def/country/bosnia.sui"] = def_files["def/country/bosnia.sui"].replace(
        b"\tmass_limit_per_axle_count[]: 40000\n", b"\tmass_limit_per_axle_count[]: 42000\n"
    )
    # Russia car local_road numeric speed limit edit (INFO)
    def_files["def/country/russia/speed_limits.sii"] = def_files[
        "def/country/russia/speed_limits.sii"
    ].replace(
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 90\n",
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 100\n",
        1,
    )

    ireland_sui = (
        b"country_data : country.data.ireland\n{\n"
        b"\tcountry_id: 99\n"
        b'\tname: "Ireland"\n'
        b'\tname_localized: "@@ireland@@"\n'
        b'\tcountry_code: "IRL"\n'
        b"\tiso_country_code: irl\n"
        b"\tpos: (-46000, 0, -24000)\n"
        b"\tfuel_price: 1.81\n"
        b"\tlights_mandatory: false\n"
        b"\tdriving_tired_offence: true\n"
        b"\timperial_units: false\n"
        b"\tleftside_traffic: true\n"
        b"\ttrailer_standalone: false\n"
        b"\ttime_zone: 60\n"
        b'\ttime_zone_name: "@@tz_ist@@"\n'
        b"\tmass_limit_per_axle_count[]: 18000\n"
        b"\tmass_limit_per_axle_count[]: 26000\n"
        b"\tmass_limit_per_axle_count[]: 36000\n"
        b"\tmass_limit_per_axle_count[]: 40000\n"
        b"}\n"
    )
    sl_ireland = (
        b"SiiNunit\n{\n"
        b"country_speed_limit : .speed_limit.car {\n"
        b"\tvehicle_speed_class: car\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 80\n\turban_limit[]: 50\n"
        b"\tlane_speed_class[]: motorway\n\tlimit[]: 120\n\turban_limit[]: 50\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.truck {\n"
        b"\tvehicle_speed_class: truck\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 80\n\turban_limit[]: 50\n"
        b"\tlane_speed_class[]: motorway\n\tlimit[]: 90\n\turban_limit[]: 50\n"
        b"}\n"
        b"country_speed_limit : .speed_limit.bus {\n"
        b"\tvehicle_speed_class: bus\n"
        b"\tlane_speed_class[]: local_road\n\tlimit[]: 80\n\turban_limit[]: 50\n"
        b"\tlane_speed_class[]: motorway\n\tlimit[]: 100\n\turban_limit[]: 50\n"
        b"}\n"
        b"}\n"
    )
    gas_ie_hvo = (
        b"SiiNunit\n{\n"
        b"sign_board_template : _nameless.4.1 {\n"
        b'\tboard_name: "gas_ie_hvo"\n'
        b"\twidth: 2.0\n\theight: 1.0\n"
        b'\tmodel_name: ""\n\tboard_size: (2.0, 1.0)\n'
        b"\titems: 1\n\titems[0]: _nameless.4.2\n"
        b"\tdynamic_attributes: 0\n"
        b"}\n"
        b"sign_template_text : _nameless.4.2 {\n"
        b'\tfont_face: "/font/sign/gas_segment_7.font"\n'
        b"\tfont_size: 42.0\n"
        b"\ttext_halign: center\n\ttext_valign: center\n"
        b"\tfont_color: 4294967295\n\tfont_opacity: 1.0\n"
        b"\tline_spacing: 0.0\n\tletter_spacing: 0.0\n"
        b"\tid: 1\n\tarea_name: text\n\tarea_idx: 0\n"
        b"\tcoords_l: -40.0\n\tcoords_r: 40.0\n\tcoords_t: 20.0\n\tcoords_b: -20.0\n"
        b"\tz_order: 1\n\ttag: price\n"
        b"\th_align: center\n\tv_align: center\n"
        b'\ttext: "@@fp_ie_hvo@@"\n'
        b"}\n}\n"
    )
    def_files["def/country/ireland.sui"] = ireland_sui
    def_files["def/country/ireland/speed_limits.sii"] = sl_ireland
    def_files["def/sign/board/gas_ie_hvo.sii"] = gas_ie_hvo

    _build_hashfs_v2(
        root / "def.scs",
        files=def_files,
        dirs={
            "": ["/def"],
            "def": ["country.sii", "/country", "/sign"],
            "def/country": [
                "iceland.sui",
                "uk.sui",
                "bosnia.sui",
                "russia.sui",
                "ireland.sui",
                "/iceland",
                "/uk",
                "/bosnia",
                "/russia",
                "/ireland",
            ],
            "def/country/iceland": ["speed_limits.sii"],
            "def/country/uk": ["speed_limits.sii"],
            "def/country/bosnia": ["speed_limits.sii"],
            "def/country/russia": ["speed_limits.sii"],
            "def/country/ireland": ["speed_limits.sii"],
            "def/sign": ["/board"],
            "def/sign/board": [
                "gas_uk_95.sii",
                "gas_empty.sii",
                "gas_ie_hvo.sii",
                "highway_fuel_exit.sii",
            ],
        },
    )

    _build_hashfs_v2(
        root / "locale.scs",
        files={
            "locale/fuel_price_strings.sui": (
                b'key[]: "fp_uk_95"\nval[]: "1.72"\nkey[]: "fp_ie_hvo"\nval[]: "1.81"\n'
            ),
            "locale/en_gb/localization.sui": (
                b"SiiNunit\n{\nlocalization_db : .localization\n{\n"
                b'\tkey[]: "tz_gmt"\n\tval[]: "GMT"\n'
                b'\tkey[]: "tz_bst"\n\tval[]: "BST"\n'
                b'\tkey[]: "tz_cest"\n\tval[]: "CEST"\n'
                b'\tkey[]: "tz_msk"\n\tval[]: "MSK"\n'
                b'\tkey[]: "tz_eest"\n\tval[]: "EEST"\n'
                b"}\n}\n"
            ),
            "locale/is_is/localization.sui": (
                b"SiiNunit\n{\nlocalization_db : .localization\n{\n"
                b'\tkey[]: "tz_gmt"\n\tval[]: "GMT"\n'
                b"}\n}\n"
            ),
            "locale/ga_ie/localization.sui": (
                b"SiiNunit\n{\nlocalization_db : .localization\n{\n"
                b'\tkey[]: "tz_ist"\n\tval[]: "IST"\n'
                b"}\n}\n"
            ),
        },
        dirs={
            "locale": ["fuel_price_strings.sui", "/en_gb", "/is_is", "/ga_ie"],
            "locale/en_gb": ["localization.sui"],
            "locale/is_is": ["localization.sui"],
            "locale/ga_ie": ["localization.sui"],
        },
    )

    # Stripped-root HashFS v2 dlc_ireland.scs omitting "" root
    _build_hashfs_v2(
        root / "dlc_ireland.scs",
        files={
            "def/country/ireland.sui": ireland_sui,
            "def/country/ireland/speed_limits.sii": sl_ireland,
            "def/sign/board/gas_ie_hvo.sii": gas_ie_hvo,
            "locale/ga_ie/local_module.ie.sii": b"SiiNunit\n{\n}\n",
        },
        dirs={
            "def/country": ["ireland.sui", "/ireland"],
            "def/country/ireland": ["speed_limits.sii"],
            "def/sign/board": ["gas_ie_hvo.sii"],
            "locale": ["/ga_ie"],
            "locale/ga_ie": ["local_module.ie.sii"],
        },
    )

    # Unchanged benign traffic-only DLC
    _build_hashfs_v2(
        root / "dlc_traffic_only.scs",
        files={
            "def/country/italy/traffic.it.sii": b"SiiNunit\n{\n}\n",
        },
        dirs={
            "def/country": ["/italy"],
            "def/country/italy": ["traffic.it.sii"],
        },
    )
    return root


def test_load_baseline_bundle_reads_valid_bundle_and_rejects_corrupt_or_non_lf_inputs(
    tmp_path: pathlib.Path,
) -> None:
    from ets2_realism.baseline.diff import load_baseline_bundle

    # 1. Loads committed 1.62 baseline cleanly
    committed = load_baseline_bundle(COMMITTED_BASELINE_DIR)
    assert committed.manifest.game_version == "1.62.3.3"
    assert committed.manifest.country_count == 36
    assert len(committed.countries.countries) == 36
    assert len(committed.locales.active_locales) == 43

    # 2. Loads freshly written synthetic 1.62 bundle cleanly
    install_162 = _create_synthetic_162_install(tmp_path / "ets2_162")
    extracted = extract_baseline(install_162)
    bl_dir = tmp_path / "baseline_162"
    write_baseline_bundle(extracted, bl_dir)
    loaded = load_baseline_bundle(bl_dir)
    assert loaded == extracted

    # 3. Missing directory raises FileNotFoundError
    with pytest.raises(FileNotFoundError):
        load_baseline_bundle(tmp_path / "does_not_exist")

    # 4. Missing required file raises FileNotFoundError
    missing_dir = tmp_path / "missing_locales"
    write_baseline_bundle(extracted, missing_dir)
    (missing_dir / "locales.json").unlink()
    with pytest.raises(FileNotFoundError):
        load_baseline_bundle(missing_dir)

    # 5. UTF-8 BOM in countries.json raises ValueError
    bom_dir = tmp_path / "bom_countries"
    write_baseline_bundle(extracted, bom_dir)
    countries_path = bom_dir / "countries.json"
    countries_path.write_bytes(b"\xef\xbb\xbf" + countries_path.read_bytes())
    with pytest.raises(ValueError, match="BOM"):
        load_baseline_bundle(bom_dir)

    # 6. CRLF in manifest.json raises ValueError
    crlf_dir = tmp_path / "crlf_manifest"
    write_baseline_bundle(extracted, crlf_dir)
    manifest_path = crlf_dir / "manifest.json"
    manifest_path.write_bytes(manifest_path.read_bytes().replace(b"\n", b"\r\n"))
    with pytest.raises(ValueError, match="LF"):
        load_baseline_bundle(crlf_dir)

    # 7. Tampered locales.json SHA-256 mismatch raises ValueError
    tampered_dir = tmp_path / "tampered_locales"
    write_baseline_bundle(extracted, tampered_dir)
    locales_path = tampered_dir / "locales.json"
    payload = json.loads(locales_path.read_text("utf-8"))
    payload["active_locales"].append("xx_yy")
    locales_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    with pytest.raises(ValueError, match="SHA-256"):
        load_baseline_bundle(tampered_dir)


def test_diff_baseline_bundles_end_to_end_162_to_163_ireland_all_six_domains(
    tmp_path: pathlib.Path,
) -> None:
    from ets2_realism.baseline.diff import (
        DriftDomain,
        diff_baseline_bundles,
        load_baseline_bundle,
    )

    install_162 = _create_synthetic_162_install(tmp_path / "ets2_162")
    install_163 = _create_synthetic_163_ireland_install(tmp_path / "ets2_163")

    bundle_162 = extract_baseline(install_162)
    bl_162_dir = tmp_path / "baseline_162"
    write_baseline_bundle(bundle_162, bl_162_dir)
    old_bundle = load_baseline_bundle(bl_162_dir)

    new_bundle = extract_baseline(install_163)
    probes_163 = probe_dlc_archives(install_163)

    report = diff_baseline_bundles(old_bundle, new_bundle, dlc_probes=probes_163)

    assert report.old_game_version == "1.62.3.3"
    assert report.new_game_version == "1.63.0.0"
    assert report.old_application == "eut2"
    assert report.new_application == "eut2"
    assert report.major_minor_changed is True
    assert report.dlc_probe_mode == "live_probes"
    assert report.has_drift is True
    assert report.has_actionable_drift is True

    # Findings span all 6 ETS2 archive domains
    expected_domains: set[DriftDomain] = {
        "version",
        "countries",
        "speed_limits",
        "fuel_boards",
        "locales",
        "dlc_archives",
    }
    assert set(report.summary.counts_by_domain) == expected_domains
    for domain in expected_domains:
        assert report.summary.counts_by_domain[domain] > 0, f"Expected finding in {domain}"

    by_target = {(f.domain, f.target): f for f in report.findings}

    # BREAKING: added ireland country & stripped-root dlc_ireland.scs pipeline payload
    assert by_target[("countries", "country:ireland")].severity == "BREAKING"
    assert by_target[("dlc_archives", "dlc:dlc_ireland.scs")].severity == "BREAKING"

    # ACTION_REQUIRED: version major.minor, bosnia axles, gas_ie_hvo, ga_ie, tz_ist, fp_ie_hvo
    assert by_target[("version", "version.game_version")].severity == "ACTION_REQUIRED"
    assert (
        by_target[("countries", "country:bosnia.mass_limit_per_axle_count")].severity
        == "ACTION_REQUIRED"
    )
    assert by_target[("fuel_boards", "fuel_board:gas_ie_hvo")].severity == "ACTION_REQUIRED"
    assert by_target[("locales", "locale/ga_ie")].severity == "ACTION_REQUIRED"
    assert by_target[("locales", "tz_key:tz_ist")].severity == "ACTION_REQUIRED"
    assert by_target[("locales", "fp_key:fp_ie_hvo")].severity == "ACTION_REQUIRED"

    # INFO: uk fuel_price and russia numeric speed limit edit
    assert by_target[("countries", "country:uk.fuel_price")].severity == "INFO"
    assert by_target[("speed_limits", "speed_limits:russia.car.local_road.limit")].severity == (
        "INFO"
    )

    # Zero findings for unchanged benign dlc_traffic_only.scs
    assert not any("dlc_traffic_only.scs" in f.target for f in report.findings)


def test_diff_baseline_bundles_empty_identical_and_single_country_edge_cases(
    tmp_path: pathlib.Path,
) -> None:
    from ets2_realism.baseline.diff import diff_baseline_bundles

    install_162 = _create_synthetic_162_install(tmp_path / "ets2_162")
    bundle_162 = extract_baseline(install_162)
    probes_162 = probe_dlc_archives(install_162)

    # 1. Identical bundles with dlc_probes=None (offline fallback)
    report_offline = diff_baseline_bundles(bundle_162, bundle_162, dlc_probes=None)
    assert report_offline.dlc_probe_mode == "manifest_fallback"
    assert report_offline.findings == []
    assert report_offline.summary.total_findings == 0
    assert all(count == 0 for count in report_offline.summary.counts_by_domain.values())
    assert report_offline.has_drift is False
    assert report_offline.has_actionable_drift is False

    # 2. Identical bundles with matching live benign dlc_probes
    report_live = diff_baseline_bundles(bundle_162, bundle_162, dlc_probes=probes_162)
    assert report_live.dlc_probe_mode == "live_probes"
    assert report_live.findings == []
    assert report_live.summary.total_findings == 0
    assert report_live.has_drift is False
    assert report_live.has_actionable_drift is False

    # 3. Identical minimal single-country bundle with empty dlc_country_audit & empty dlc_probes=[]
    minimal_bundle = BaselineBundle(
        manifest=BaselineManifest(
            game_version="1.62.3.3",
            application="eut2",
            def_entry_count=2,
            locale_entry_count=1,
            country_count=1,
            speed_limit_count=1,
            total_sign_boards=0,
            fuel_board_count=0,
            active_fp_board_count=0,
            placeholder_or_blank_board_count=0,
            excluded_fuel_keyword_boards=[],
            locale_count=1,
            tz_key_count=1,
            fp_key_count=0,
            dlc_country_audit={},
            file_sha256s={},
        ),
        countries=CountriesBaseline(
            countries=[
                BaselineCountry(
                    slug="iceland",
                    vfs_path="def/country/iceland.sui",
                    include_path="country/iceland.sui",
                    unit_name="country.data.iceland",
                    country_id=26,
                    name="Iceland",
                    country_code="IS",
                    iso_country_code="isl",
                )
            ]
        ),
        speed_limits=SpeedLimitsBaseline(
            speed_limits=[
                BaselineSpeedLimit(
                    slug="iceland",
                    vfs_path="def/country/iceland/speed_limits.sii",
                    vehicle_classes=["car"],
                    blocks=[
                        VehicleSpeedLimitBlock(
                            unit_name=".speed_limit.car",
                            vehicle_speed_class="car",
                            lanes=[LaneSpeedRule(lane_speed_class="local_road", limit=90)],
                        )
                    ],
                )
            ]
        ),
        fuel_boards=FuelBoardsBaseline(total_sign_boards=0, boards=[]),
        locales=LocalesBaseline(active_locales=["en_gb"], tz_keys=["tz_gmt"], fp_keys=[]),
    )

    report_minimal = diff_baseline_bundles(minimal_bundle, minimal_bundle, dlc_probes=[])
    assert report_minimal.findings == []
    assert report_minimal.summary.total_findings == 0
    assert all(count == 0 for count in report_minimal.summary.counts_by_domain.values())
    assert report_minimal.has_drift is False
    assert report_minimal.has_actionable_drift is False
