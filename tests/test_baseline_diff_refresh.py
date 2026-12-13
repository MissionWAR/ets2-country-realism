"""Offline synthetic HashFS v2 tests for baseline diffing and refresh workflows."""

from __future__ import annotations

import argparse
import ast
import json
import os
import pathlib
import re
import shutil
import struct
import zlib
from typing import cast

import pytest

from ets2_realism.baseline import extractor as baseline_extractor
from ets2_realism.baseline.diff import REQUIRED_BASELINE_FILES, load_baseline_bundle
from ets2_realism.baseline.extractor import (
    DlcArchiveProbe,
    extract_baseline,
    probe_dlc_archives,
    verify_baseline_bundle,
    write_baseline_bundle,
)
from ets2_realism.baseline.models import (
    BaselineBundle,
    BaselineCountry,
    BaselineManifest,
    BaselineSpeedLimit,
    CountriesBaseline,
    FuelBoardEntry,
    FuelBoardsBaseline,
    FuelBoardSlot,
    LocalesBaseline,
    SpeedLimitsBaseline,
)
from ets2_realism.baseline.refresh import STAGING_DIR_PREFIX
from ets2_realism.cli import build_parser, main
from ets2_realism.paths import DEFAULT_BASELINE_REL, find_repo_root, resolve_game_dir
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

    # 8. Omitted SHA-256 key or empty file_sha256s in manifest.json raises ValueError
    omitted_key_dir = tmp_path / "omitted_sha256_key"
    write_baseline_bundle(extracted, omitted_key_dir)
    omitted_manifest_path = omitted_key_dir / "manifest.json"
    omitted_manifest = json.loads(omitted_manifest_path.read_text("utf-8"))
    omitted_manifest["file_sha256s"].pop("locales.json")
    omitted_manifest_path.write_text(
        json.dumps(omitted_manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    with pytest.raises(ValueError, match="SHA-256"):
        load_baseline_bundle(omitted_key_dir)

    empty_hashes_dir = tmp_path / "empty_sha256s"
    write_baseline_bundle(extracted, empty_hashes_dir)
    empty_manifest_path = empty_hashes_dir / "manifest.json"
    empty_manifest = json.loads(empty_manifest_path.read_text("utf-8"))
    empty_manifest["file_sha256s"] = {}
    empty_manifest_path.write_text(
        json.dumps(empty_manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    with pytest.raises(ValueError, match="SHA-256"):
        load_baseline_bundle(empty_hashes_dir)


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


def _make_sample_slot(**overrides: object) -> FuelBoardSlot:
    base = FuelBoardSlot(
        slot_index=0,
        unit_name="_nameless.1.2",
        font_face="/font/sign/gas_segment_7.font",
        font_size=40.0,
        text_halign="center",
        text_valign="center",
        font_color=4294967295,
        font_opacity=1.0,
        line_spacing=0.0,
        letter_spacing=0.0,
        text_id=1,
        area_name="text",
        area_idx=0,
        coords_l=-40.0,
        coords_r=40.0,
        coords_t=20.0,
        coords_b=-20.0,
        z_order=1,
        tag="price",
        h_align="center",
        v_align="center",
        text="@@fp_uk_95@@",
    )
    return base.model_copy(update=overrides)


def _make_sample_board(board_name: str = "gas_uk_95", **overrides: object) -> FuelBoardEntry:
    base = FuelBoardEntry(
        board_name=board_name,
        vfs_path=f"def/sign/board/{board_name}.sii",
        unit_name="_nameless.1.1",
        template_board_name=board_name,
        width=2.0,
        height=1.0,
        model_name="",
        board_size=(2.0, 1.0),
        items_count=1,
        dynamic_attributes=0,
        classification="active_fp",
        fp_key="fp_uk_95",
        slot=_make_sample_slot(),
    )
    return base.model_copy(update=overrides)


def _make_minimal_bundle(
    *,
    game_version: str = "1.62.3.3",
    application: str = "eut2",
    countries: list[BaselineCountry] | None = None,
    speed_limits: list[BaselineSpeedLimit] | None = None,
    boards: list[FuelBoardEntry] | None = None,
    excluded_boards: list[str] | None = None,
    active_locales: list[str] | None = None,
    tz_keys: list[str] | None = None,
    fp_keys: list[str] | None = None,
    dlc_country_audit: dict[str, int] | None = None,
) -> BaselineBundle:
    country_list = (
        countries
        if countries is not None
        else [
            BaselineCountry(
                slug="uk",
                vfs_path="def/country/uk.sui",
                include_path="country/uk.sui",
                unit_name="country.data.uk",
                country_id=40,
                name="United Kingdom",
                country_code="UK",
                iso_country_code="gbr",
                pos=(100.0, 0.0, -50.0),
                fuel_price=1.500000,
                imperial_units=True,
                leftside_traffic=True,
                regions=["scotland"],
                region_areas=[(10.0, 20.0, 30.0, 40.0)],
                secondary_time_zone_area=[(50.0, 60.0, 70.0, 80.0)],
                secondary_time_zone=[0],
                secondary_time_zone_name=["@@tz_gmt@@"],
            )
        ]
    )
    sl_list = (
        speed_limits
        if speed_limits is not None
        else [
            BaselineSpeedLimit(
                slug="uk",
                vfs_path="def/country/uk/speed_limits.sii",
                vehicle_classes=["car", "truck", "bus", "train", "tram"],
                has_train=True,
                has_tram=True,
                blocks=[
                    VehicleSpeedLimitBlock(
                        unit_name=".speed_limit.car",
                        vehicle_speed_class="car",
                        lanes=[
                            LaneSpeedRule(
                                lane_speed_class="local_road",
                                limit=97,
                                urban_limit=48,
                                max_limit=None,
                                uncommon=None,
                            ),
                            LaneSpeedRule(
                                lane_speed_class="motorway",
                                limit=113,
                                urban_limit=48,
                                max_limit=120,
                                uncommon=False,
                            ),
                        ],
                    ),
                    VehicleSpeedLimitBlock(
                        unit_name=".speed_limit.truck",
                        vehicle_speed_class="truck",
                        lanes=[
                            LaneSpeedRule(lane_speed_class="local_road", limit=64, urban_limit=48)
                        ],
                    ),
                    VehicleSpeedLimitBlock(
                        unit_name=".speed_limit.bus",
                        vehicle_speed_class="bus",
                        lanes=[
                            LaneSpeedRule(lane_speed_class="local_road", limit=80, urban_limit=48)
                        ],
                    ),
                    VehicleSpeedLimitBlock(
                        unit_name=".speed_limit.train",
                        vehicle_speed_class="train",
                        lanes=[LaneSpeedRule(lane_speed_class="local_road", urban_limit=60)],
                    ),
                    VehicleSpeedLimitBlock(
                        unit_name=".speed_limit.tram",
                        vehicle_speed_class="tram",
                        lanes=[LaneSpeedRule(lane_speed_class="local_road", urban_limit=50)],
                    ),
                ],
            )
        ]
    )
    board_list = boards if boards is not None else [_make_sample_board()]
    excl_list = excluded_boards if excluded_boards is not None else ["highway_fuel_exit"]
    loc_list = active_locales if active_locales is not None else ["en_gb"]
    tz_list = tz_keys if tz_keys is not None else ["tz_gmt"]
    fp_list = fp_keys if fp_keys is not None else ["fp_uk_95"]
    audit_map = dlc_country_audit if dlc_country_audit is not None else {}

    return BaselineBundle(
        manifest=BaselineManifest(
            game_version=game_version,
            application=application,
            def_entry_count=10,
            locale_entry_count=5,
            country_count=len(country_list),
            speed_limit_count=len(sl_list),
            total_sign_boards=len(board_list) + len(excl_list),
            fuel_board_count=len(board_list),
            active_fp_board_count=sum(1 for b in board_list if b.classification == "active_fp"),
            placeholder_or_blank_board_count=sum(
                1 for b in board_list if b.classification != "active_fp"
            ),
            excluded_fuel_keyword_boards=excl_list,
            locale_count=len(loc_list),
            tz_key_count=len(tz_list),
            fp_key_count=len(fp_list),
            dlc_country_audit=audit_map,
            file_sha256s={},
        ),
        countries=CountriesBaseline(countries=country_list),
        speed_limits=SpeedLimitsBaseline(speed_limits=sl_list),
        fuel_boards=FuelBoardsBaseline(
            total_sign_boards=len(board_list) + len(excl_list),
            excluded_fuel_keyword_boards=excl_list,
            boards=board_list,
        ),
        locales=LocalesBaseline(active_locales=loc_list, tz_keys=tz_list, fp_keys=fp_list),
    )


def test_diff_baseline_bundles_float_tolerance_and_version_boundary_adjacency() -> None:
    from ets2_realism.baseline.diff import diff_baseline_bundles

    base = _make_minimal_bundle()

    # 1. Within math.isclose(rel_tol=1e-5, abs_tol=1e-5) -> zero findings
    within_country = base.countries.countries[0].model_copy(
        update={
            "fuel_price": 1.500005,
            "pos": (100.0005, 0.000005, -50.0002),
            "region_areas": [(10.00005, 20.0, 30.0, 40.0)],
            "secondary_time_zone_area": [(50.0002, 60.0, 70.0, 80.0)],
        }
    )
    within_board = base.fuel_boards.boards[0].model_copy(
        update={
            "width": 2.000005,
            "height": 1.000005,
            "board_size": (2.000005, 1.000005),
            "slot": base.fuel_boards.boards[0].slot.model_copy(
                update={
                    "font_size": 40.0002,
                    "font_opacity": 1.000005,
                    "line_spacing": 0.000005,
                    "letter_spacing": 0.000005,
                    "coords_l": -40.0002,
                    "coords_r": 40.0002,
                    "coords_t": 20.0001,
                    "coords_b": -20.0001,
                }
            ),
        }
    )
    within_bundle = _make_minimal_bundle(countries=[within_country], boards=[within_board])
    report_within = diff_baseline_bundles(base, within_bundle)
    assert report_within.findings == []
    assert report_within.has_drift is False

    # 2. Just outside tolerance -> expected severities emitted
    outside_country = base.countries.countries[0].model_copy(
        update={
            "fuel_price": 1.500050,
            "pos": (100.05, 0.0, -50.0),
            "region_areas": [(10.01, 20.0, 30.0, 40.0)],
            "secondary_time_zone_area": [(50.01, 60.0, 70.0, 80.0)],
        }
    )
    outside_board = base.fuel_boards.boards[0].model_copy(
        update={
            "width": 2.01,
            "slot": base.fuel_boards.boards[0].slot.model_copy(
                update={
                    "font_size": 40.05,
                    "font_opacity": 0.99,
                    "coords_l": -40.05,
                }
            ),
        }
    )
    outside_bundle = _make_minimal_bundle(countries=[outside_country], boards=[outside_board])
    report_outside = diff_baseline_bundles(base, outside_bundle)
    sev_by_target = {f.target: f.severity for f in report_outside.findings}
    assert sev_by_target["country:uk.fuel_price"] == "INFO"
    assert sev_by_target["country:uk.pos"] == "INFO"
    assert sev_by_target["country:uk.region_areas"] == "ACTION_REQUIRED"
    assert sev_by_target["country:uk.secondary_time_zone_area"] == "ACTION_REQUIRED"
    assert sev_by_target["fuel_board:gas_uk_95.width"] == "INFO"
    assert sev_by_target["fuel_board:gas_uk_95.slot.font_size"] == "ACTION_REQUIRED"
    assert sev_by_target["fuel_board:gas_uk_95.slot.font_opacity"] == "ACTION_REQUIRED"
    assert sev_by_target["fuel_board:gas_uk_95.slot.coords_l"] == "INFO"

    # 3. Version boundary adjacency
    patch_report = diff_baseline_bundles(base, _make_minimal_bundle(game_version="1.62.3.4"))
    assert patch_report.major_minor_changed is False
    assert patch_report.has_drift is True
    assert patch_report.has_actionable_drift is False
    assert len(patch_report.findings) == 1
    assert patch_report.findings[0].severity == "INFO"
    assert patch_report.findings[0].domain == "version"

    minor_report = diff_baseline_bundles(base, _make_minimal_bundle(game_version="1.63.0.0"))
    assert minor_report.major_minor_changed is True
    assert minor_report.has_actionable_drift is True
    assert len(minor_report.findings) == 1
    assert minor_report.findings[0].severity == "ACTION_REQUIRED"

    app_report = diff_baseline_bundles(base, _make_minimal_bundle(application="ats"))
    assert app_report.has_actionable_drift is True
    assert len(app_report.findings) == 1
    assert app_report.findings[0].severity == "BREAKING"
    assert app_report.findings[0].target == "version.application"


def test_diff_baseline_bundles_speed_limits_and_fuel_boards_severity_matrix() -> None:
    from ets2_realism.baseline.diff import diff_baseline_bundles

    old = _make_minimal_bundle(
        boards=[
            _make_sample_board("gas_uk_95"),
            _make_sample_board("gas_removed_95"),
            _make_sample_board("gas_meta_edit"),
        ],
        excluded_boards=["highway_fuel_exit", "old_excluded_sign"],
    )

    new_sl = BaselineSpeedLimit(
        slug="uk",
        vfs_path="def/country/uk/speed_limits.sii",
        vehicle_classes=["car", "truck", "bus", "train", "bicycle"],
        has_train=True,
        has_tram=False,
        blocks=[
            # car: reordered lanes + uncommon flipped + max_limit nullability + limit edit
            VehicleSpeedLimitBlock(
                unit_name=".speed_limit.car",
                vehicle_speed_class="car",
                lanes=[
                    LaneSpeedRule(
                        lane_speed_class="motorway",
                        limit=115,
                        urban_limit=48,
                        max_limit=125,
                        uncommon=True,
                    ),
                    LaneSpeedRule(
                        lane_speed_class="local_road",
                        limit=97,
                        urban_limit=48,
                        max_limit=110,
                        uncommon=None,
                    ),
                ],
            ),
            # truck: added lane class
            VehicleSpeedLimitBlock(
                unit_name=".speed_limit.truck",
                vehicle_speed_class="truck",
                lanes=[
                    LaneSpeedRule(lane_speed_class="local_road", limit=64, urban_limit=48),
                    LaneSpeedRule(lane_speed_class="expressway", limit=80, urban_limit=48),
                ],
            ),
            # bus: unchanged
            VehicleSpeedLimitBlock(
                unit_name=".speed_limit.bus",
                vehicle_speed_class="bus",
                lanes=[LaneSpeedRule(lane_speed_class="local_road", limit=80, urban_limit=48)],
            ),
            # train: numeric rail edit -> INFO
            VehicleSpeedLimitBlock(
                unit_name=".speed_limit.train",
                vehicle_speed_class="train",
                lanes=[LaneSpeedRule(lane_speed_class="local_road", urban_limit=75)],
            ),
            # tram removed -> BREAKING; bicycle added -> BREAKING
            VehicleSpeedLimitBlock(
                unit_name=".speed_limit.bicycle",
                vehicle_speed_class="bicycle",
                lanes=[LaneSpeedRule(lane_speed_class="local_road", limit=25)],
            ),
        ],
    )

    new_boards = [
        # classification, fp_key, font_face, font_opacity -> ACTION_REQUIRED
        _make_sample_board(
            "gas_uk_95",
            classification="placeholder",
            fp_key=None,
            slot=_make_sample_slot(
                font_face="/font/sign/other.font",
                font_opacity=0.5,
            ),
        ),
        # layout-only edits -> INFO
        _make_sample_board(
            "gas_meta_edit",
            slot=_make_sample_slot(
                coords_l=-35.0,
                font_color=123456,
                z_order=3,
            ),
        ),
        # added board -> ACTION_REQUIRED
        _make_sample_board("gas_ie_hvo", fp_key="fp_ie_hvo"),
    ]

    new = _make_minimal_bundle(
        speed_limits=[new_sl],
        boards=new_boards,
        excluded_boards=["highway_fuel_exit", "new_excluded_sign"],
    )

    report = diff_baseline_bundles(old, new)
    by_target = {f.target: f.severity for f in report.findings}

    # Speed-limits severity matrix
    assert by_target["speed_limits:uk.bicycle"] == "BREAKING"
    assert by_target["speed_limits:uk.tram"] == "BREAKING"
    assert by_target["speed_limits:uk.car.lanes"] == "BREAKING"
    assert by_target["speed_limits:uk.truck.lanes"] == "BREAKING"
    assert by_target["speed_limits:uk.car.motorway.uncommon"] == "BREAKING"
    assert by_target["speed_limits:uk.car.local_road.max_limit"] == "BREAKING"
    assert by_target["speed_limits:uk.car.motorway.limit"] == "INFO"
    assert by_target["speed_limits:uk.car.motorway.max_limit"] == "INFO"
    assert by_target["speed_limits:uk.train.local_road.urban_limit"] == "INFO"

    # Fuel-boards severity matrix
    assert by_target["fuel_board:gas_ie_hvo"] == "ACTION_REQUIRED"
    assert by_target["fuel_board:gas_removed_95"] == "ACTION_REQUIRED"
    assert by_target["fuel_board:gas_uk_95.classification"] == "ACTION_REQUIRED"
    assert by_target["fuel_board:gas_uk_95.fp_key"] == "ACTION_REQUIRED"
    assert by_target["fuel_board:gas_uk_95.slot.font_face"] == "ACTION_REQUIRED"
    assert by_target["fuel_board:gas_uk_95.slot.font_opacity"] == "ACTION_REQUIRED"
    assert by_target["fuel_board_excluded:new_excluded_sign"] == "ACTION_REQUIRED"
    assert by_target["fuel_board_excluded:old_excluded_sign"] == "ACTION_REQUIRED"
    assert by_target["fuel_board:gas_meta_edit.slot.coords_l"] == "INFO"
    assert by_target["fuel_board:gas_meta_edit.slot.font_color"] == "INFO"
    assert by_target["fuel_board:gas_meta_edit.slot.z_order"] == "INFO"


def test_diff_baseline_bundles_slow_road_numeric_drift_is_action_required() -> None:
    """WR-03: road slow_road limit/urban_limit/max_limit edits are ACTION_REQUIRED."""
    from ets2_realism.baseline.diff import diff_baseline_bundles

    old_sl = BaselineSpeedLimit(
        slug="uk",
        vfs_path="def/country/uk/speed_limits.sii",
        vehicle_classes=["car", "truck", "bus", "train"],
        has_train=True,
        has_tram=False,
        blocks=[
            VehicleSpeedLimitBlock(
                unit_name=".speed_limit.car",
                vehicle_speed_class="car",
                lanes=[
                    LaneSpeedRule(
                        lane_speed_class="local_road",
                        limit=97,
                        urban_limit=48,
                    ),
                    LaneSpeedRule(
                        lane_speed_class="slow_road",
                        limit=60,
                        urban_limit=40,
                        max_limit=70,
                        uncommon=True,
                    ),
                ],
            ),
            VehicleSpeedLimitBlock(
                unit_name=".speed_limit.truck",
                vehicle_speed_class="truck",
                lanes=[
                    LaneSpeedRule(
                        lane_speed_class="slow_road",
                        limit=50,
                        urban_limit=30,
                        max_limit=None,
                    ),
                ],
            ),
            VehicleSpeedLimitBlock(
                unit_name=".speed_limit.bus",
                vehicle_speed_class="bus",
                lanes=[LaneSpeedRule(lane_speed_class="local_road", limit=80, urban_limit=48)],
            ),
            VehicleSpeedLimitBlock(
                unit_name=".speed_limit.train",
                vehicle_speed_class="train",
                lanes=[LaneSpeedRule(lane_speed_class="slow_road", limit=40, urban_limit=30)],
            ),
        ],
    )
    new_sl = BaselineSpeedLimit(
        slug="uk",
        vfs_path="def/country/uk/speed_limits.sii",
        vehicle_classes=["car", "truck", "bus", "train"],
        has_train=True,
        has_tram=False,
        blocks=[
            VehicleSpeedLimitBlock(
                unit_name=".speed_limit.car",
                vehicle_speed_class="car",
                lanes=[
                    LaneSpeedRule(
                        lane_speed_class="local_road",
                        limit=90,  # non-slow_road numeric edit -> INFO
                        urban_limit=48,
                    ),
                    LaneSpeedRule(
                        lane_speed_class="slow_road",
                        limit=55,  # ACTION_REQUIRED
                        urban_limit=35,  # ACTION_REQUIRED
                        max_limit=65,  # non-null value change -> ACTION_REQUIRED
                        uncommon=True,
                    ),
                ],
            ),
            VehicleSpeedLimitBlock(
                unit_name=".speed_limit.truck",
                vehicle_speed_class="truck",
                lanes=[
                    LaneSpeedRule(
                        lane_speed_class="slow_road",
                        limit=50,
                        urban_limit=30,
                        max_limit=60,  # nullability change None -> 60 -> BREAKING
                    ),
                ],
            ),
            VehicleSpeedLimitBlock(
                unit_name=".speed_limit.bus",
                vehicle_speed_class="bus",
                lanes=[LaneSpeedRule(lane_speed_class="local_road", limit=80, urban_limit=48)],
            ),
            VehicleSpeedLimitBlock(
                unit_name=".speed_limit.train",
                vehicle_speed_class="train",
                lanes=[LaneSpeedRule(lane_speed_class="slow_road", limit=45, urban_limit=30)],
            ),
        ],
    )

    report = diff_baseline_bundles(
        _make_minimal_bundle(speed_limits=[old_sl]),
        _make_minimal_bundle(speed_limits=[new_sl]),
    )
    assert report.has_actionable_drift is True
    by_target = {f.target: (f.severity, f.code) for f in report.findings}
    assert by_target["speed_limits:uk.car.local_road.limit"] == (
        "INFO",
        "speed_limit_value_changed",
    )
    assert by_target["speed_limits:uk.car.slow_road.limit"] == (
        "ACTION_REQUIRED",
        "speed_limit_slow_road_changed",
    )
    assert by_target["speed_limits:uk.car.slow_road.urban_limit"] == (
        "ACTION_REQUIRED",
        "speed_limit_slow_road_changed",
    )
    assert by_target["speed_limits:uk.car.slow_road.max_limit"] == (
        "ACTION_REQUIRED",
        "speed_limit_slow_road_changed",
    )
    assert by_target["speed_limits:uk.truck.slow_road.max_limit"] == (
        "BREAKING",
        "speed_limit_max_limit_nullability_changed",
    )
    assert by_target["speed_limits:uk.train.slow_road.limit"] == (
        "INFO",
        "speed_limit_rail_changed",
    )


def test_diff_baseline_bundles_offline_dlc_manifest_fallback_and_benign_traffic_silence() -> None:
    from ets2_realism.baseline.diff import diff_baseline_bundles

    old = _make_minimal_bundle(
        dlc_country_audit={
            "dlc_balt.scs": 4,
            "dlc_it.scs": 9,
            "dlc_fr.scs": 1,
            "dlc_north.scs": 3,
        }
    )
    new_offline = _make_minimal_bundle(
        dlc_country_audit={
            "dlc_balt.scs": 4,  # unchanged non-zero -> silent
            "dlc_it.scs": 11,  # increased -> ACTION_REQUIRED
            "dlc_north.scs": 2,  # decreased -> INFO
            "dlc_ireland.scs": 2,  # added > 0 -> ACTION_REQUIRED
            "dlc_paint.scs": 0,  # added == 0 -> INFO
            # dlc_fr.scs removed -> INFO
        }
    )

    offline_report = diff_baseline_bundles(old, new_offline, dlc_probes=None)
    assert offline_report.dlc_probe_mode == "manifest_fallback"
    by_target = {f.target: f for f in offline_report.findings}

    assert "dlc:dlc_balt.scs" not in by_target
    assert by_target["dlc:dlc_ireland.scs"].severity == "ACTION_REQUIRED"
    assert "--game-dir" in by_target["dlc:dlc_ireland.scs"].summary
    assert by_target["dlc:dlc_it.scs"].severity == "ACTION_REQUIRED"
    assert "--game-dir" in by_target["dlc:dlc_it.scs"].summary
    assert by_target["dlc:dlc_paint.scs"].severity == "INFO"
    assert by_target["dlc:dlc_fr.scs"].severity == "INFO"
    assert by_target["dlc:dlc_north.scs"].severity == "INFO"

    # Live probes: benign traffic count delta -> INFO only (has_actionable_drift is False)
    live_probes = [
        DlcArchiveProbe(
            archive_name="dlc_balt.scs",
            traffic_paths=[f"def/country/estonia/traffic_{i}.sii" for i in range(4)],
            legacy_country_audit_count=4,
        ),
        DlcArchiveProbe(
            archive_name="dlc_it.scs",
            traffic_paths=[f"def/country/italy/traffic_{i}.sii" for i in range(10)],
            legacy_country_audit_count=10,
        ),
        DlcArchiveProbe(
            archive_name="dlc_fr.scs",
            traffic_paths=["def/country/france/traffic.fr.sii"],
            legacy_country_audit_count=1,
        ),
        DlcArchiveProbe(
            archive_name="dlc_north.scs",
            traffic_paths=[f"def/country/sweden/traffic_{i}.sii" for i in range(3)],
            legacy_country_audit_count=3,
        ),
    ]
    live_report = diff_baseline_bundles(old, old, dlc_probes=live_probes)
    assert live_report.dlc_probe_mode == "live_probes"
    assert live_report.has_drift is True
    assert live_report.has_actionable_drift is False
    assert [f.target for f in live_report.findings] == ["dlc:dlc_it.scs"]
    assert live_report.findings[0].severity == "INFO"


def test_diff_baseline_bundles_deterministic_ordering_and_markdown_rendering(
    tmp_path: pathlib.Path,
) -> None:
    from ets2_realism.baseline.diff import (
        diff_baseline_bundles,
        render_baseline_diff_markdown,
    )

    install_162 = _create_synthetic_162_install(tmp_path / "ets2_162")
    install_163 = _create_synthetic_163_ireland_install(tmp_path / "ets2_163")
    old_bundle = extract_baseline(install_162)
    new_bundle = extract_baseline(install_163)
    probes_163 = probe_dlc_archives(install_163)

    # Permute entity and probe orderings; diff output must be byte-identical
    permuted_new = new_bundle.model_copy(
        update={
            "countries": CountriesBaseline(
                countries=list(reversed(new_bundle.countries.countries))
            ),
            "fuel_boards": new_bundle.fuel_boards.model_copy(
                update={"boards": list(reversed(new_bundle.fuel_boards.boards))}
            ),
            "locales": LocalesBaseline(
                active_locales=list(reversed(new_bundle.locales.active_locales)),
                tz_keys=list(reversed(new_bundle.locales.tz_keys)),
                fp_keys=list(reversed(new_bundle.locales.fp_keys)),
            ),
        }
    )
    permuted_probes = list(reversed(probes_163))

    report_a = diff_baseline_bundles(old_bundle, new_bundle, dlc_probes=probes_163)
    report_b = diff_baseline_bundles(old_bundle, permuted_new, dlc_probes=permuted_probes)
    assert report_a.model_dump_json() == report_b.model_dump_json()

    # Verify strict (severity_rank, domain, target, code) ordering
    severity_rank = {"BREAKING": 0, "ACTION_REQUIRED": 1, "INFO": 2}
    sort_keys = [(severity_rank[f.severity], f.domain, f.target, f.code) for f in report_a.findings]
    assert sort_keys == sorted(sort_keys)

    # Byte-identical LF-only Markdown rendering with extra_sections
    md_1 = render_baseline_diff_markdown(
        report_a,
        extra_sections=[("Registry Readiness", "All checks passed.\r\nReady for refresh.")],
    )
    md_2 = render_baseline_diff_markdown(
        report_a,
        extra_sections=[("Registry Readiness", "All checks passed.\r\nReady for refresh.")],
    )
    assert md_1 == md_2
    assert "\r" not in md_1
    assert md_1.endswith("\n")
    assert "# ETS2 Baseline Drift Report" in md_1
    assert "## Domain Summary" in md_1
    assert "## Findings" in md_1
    assert "## Registry Readiness" in md_1
    assert "All checks passed.\nReady for refresh." in md_1
    for forbidden in ("extracted_at", "generated_at", "C:\\", "D:\\", "/home/", "/Users/"):
        assert forbidden not in md_1

    # Empty report renders cleanly with "No drift detected."
    empty_report = diff_baseline_bundles(old_bundle, old_bundle)
    empty_md = render_baseline_diff_markdown(empty_report)
    assert "\r" not in empty_md
    assert empty_md.endswith("\n")
    assert "No drift detected." in empty_md

    # Markdown table cell escaping for '|' and newlines
    tricky_old = _make_minimal_bundle()
    tricky_new = _make_minimal_bundle(
        countries=[
            tricky_old.countries.countries[0].model_copy(
                update={"name": "United | Kingdom\nLine2\r\nLine3"}
            )
        ]
    )
    tricky_report = diff_baseline_bundles(tricky_old, tricky_new)
    tricky_md = render_baseline_diff_markdown(tricky_report)
    assert "\r" not in tricky_md
    assert r"United \| Kingdom Line2 Line3" in tricky_md


def test_refresh_baseline_bundle_end_to_end_update_and_idempotent_noop(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import ets2_realism.baseline.refresh as refresh_mod
    from ets2_realism.baseline.refresh import (
        STAGING_DIR_PREFIX,
        refresh_baseline_bundle,
    )

    install_162 = _create_synthetic_162_install(tmp_path / "game_162")
    install_163 = _create_synthetic_163_ireland_install(tmp_path / "game_163")
    bundle_162 = extract_baseline(install_162)

    target = tmp_path / "ets2_baseline"
    write_baseline_bundle(bundle_162, target)

    result = refresh_baseline_bundle(install_163, out_dir=target)
    expected_files = [
        "countries.json",
        "speed_limits.json",
        "fuel_boards.json",
        "locales.json",
        "manifest.json",
    ]
    assert result.status == "updated"
    assert result.out_dir == str(target.resolve())
    assert result.dry_run is False
    assert result.wrote_files is True
    assert result.files_written == expected_files
    assert result.verified_build is False
    assert result.old_game_version == "1.62.3.3"
    assert result.new_game_version == "1.63.0.0"
    assert result.major_minor_changed is True
    assert result.diff_report is not None
    assert result.diff_report.summary.breaking_count >= 2

    loaded = load_baseline_bundle(target)
    assert loaded.manifest.game_version == "1.63.0.0"
    assert verify_baseline_bundle(loaded, target) == []
    assert list(target.parent.glob(f"{STAGING_DIR_PREFIX}*")) == []

    # PATCH-03 idempotency edge: second refresh on identical archives is a clean noop
    mtimes_before = {name: (target / name).stat().st_mtime_ns for name in expected_files}
    replace_calls: list[tuple[pathlib.Path, pathlib.Path]] = []
    real_replace = os.replace

    def spy_replace(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
        replace_calls.append((pathlib.Path(src), pathlib.Path(dst)))
        real_replace(src, dst)

    monkeypatch.setattr(refresh_mod.os, "replace", spy_replace)

    noop_result = refresh_baseline_bundle(install_163, out_dir=target)
    assert noop_result.status == "noop"
    assert noop_result.wrote_files is False
    assert noop_result.files_written == []
    assert noop_result.verified_build is False
    assert noop_result.old_game_version == "1.63.0.0"
    assert noop_result.new_game_version == "1.63.0.0"
    assert noop_result.major_minor_changed is False
    assert replace_calls == []
    mtimes_after = {name: (target / name).stat().st_mtime_ns for name in expected_files}
    assert mtimes_after == mtimes_before

    # Noop still invokes verify_build_fn(target) when supplied (D-04)
    seen_targets: list[pathlib.Path] = []
    noop_verified = refresh_baseline_bundle(
        install_163,
        out_dir=target,
        verify_build_fn=seen_targets.append,
    )
    assert noop_verified.status == "noop"
    assert noop_verified.wrote_files is False
    assert noop_verified.files_written == []
    assert noop_verified.verified_build is True
    assert seen_targets == [target.resolve()]
    assert replace_calls == []


def test_refresh_baseline_bundle_fresh_explicit_bootstrap(tmp_path: pathlib.Path) -> None:
    from ets2_realism.baseline.refresh import (
        STAGING_DIR_PREFIX,
        refresh_baseline_bundle,
    )

    install_163 = _create_synthetic_163_ireland_install(tmp_path / "game_163")
    target = tmp_path / "nested" / "fresh_163"
    assert not target.parent.exists()

    result = refresh_baseline_bundle(install_163, out_dir=target)
    assert result.status == "bootstrapped"
    assert result.out_dir == str(target.resolve())
    assert result.dry_run is False
    assert result.wrote_files is True
    assert result.files_written == [
        "countries.json",
        "speed_limits.json",
        "fuel_boards.json",
        "locales.json",
        "manifest.json",
    ]
    assert result.old_game_version is None
    assert result.new_game_version == "1.63.0.0"
    assert result.diff_report is None
    assert result.major_minor_changed is False

    loaded = load_baseline_bundle(target)
    assert loaded.manifest.game_version == "1.63.0.0"
    assert verify_baseline_bundle(loaded, target) == []
    assert list(target.parent.glob(f"{STAGING_DIR_PREFIX}*")) == []

    not_a_dir = tmp_path / "regular_file.txt"
    not_a_dir.write_text("occupied", encoding="utf-8")
    with pytest.raises(ValueError, match="not a directory"):
        refresh_baseline_bundle(install_163, out_dir=not_a_dir)


def test_resolve_refresh_out_dir_default_checkout_outside_fail_fast_and_safe_guards(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import ets2_realism.baseline.refresh as refresh_mod
    from ets2_realism.baseline.refresh import (
        refresh_baseline_bundle,
        resolve_refresh_out_dir,
    )

    repo_root = find_repo_root()
    assert repo_root is not None
    assert resolve_refresh_out_dir(None) == (repo_root / DEFAULT_BASELINE_REL).resolve()

    def _no_repo_root(_start: pathlib.Path | None = None) -> pathlib.Path | None:
        return None

    monkeypatch.setattr(refresh_mod, "find_repo_root", _no_repo_root)
    with pytest.raises(ValueError, match=r"--out-dir.*site-packages"):
        resolve_refresh_out_dir(None)

    assert baseline_extractor.__file__ is not None
    forbidden_targets = [
        tmp_path / "site-packages" / "bl",
        tmp_path / "dist-packages" / "bl",
        tmp_path / "_ets2_realism_data" / "bl",
        pathlib.Path(baseline_extractor.__file__).resolve().parent / "bl",
    ]
    nonexistent_game = tmp_path / "nonexistent_game"
    for forbidden in forbidden_targets:
        with pytest.raises(ValueError):
            resolve_refresh_out_dir(forbidden)
        with pytest.raises(ValueError):
            refresh_baseline_bundle(nonexistent_game, out_dir=forbidden)

    # IN-03: Regular-file target fails fast inside resolve_refresh_out_dir() before extraction
    regular_file = tmp_path / "occupied.txt"
    regular_file.write_text("occupied", encoding="utf-8")
    with pytest.raises(ValueError, match="not a directory"):
        resolve_refresh_out_dir(regular_file)
    with pytest.raises(ValueError, match="not a directory"):
        refresh_baseline_bundle(nonexistent_game, out_dir=regular_file)


def test_refresh_baseline_bundle_dry_run_and_transactional_verify_build_callback(
    tmp_path: pathlib.Path,
) -> None:
    from ets2_realism.baseline.refresh import (
        STAGING_DIR_PREFIX,
        refresh_baseline_bundle,
    )

    install_162 = _create_synthetic_162_install(tmp_path / "game_162")
    install_163 = _create_synthetic_163_ireland_install(tmp_path / "game_163")
    bundle_162 = extract_baseline(install_162)

    target = tmp_path / "ets2_baseline"
    write_baseline_bundle(bundle_162, target)
    snapshot_162 = {name: (target / name).read_bytes() for name in REQUIRED_BASELINE_FILES}

    # (a) dry_run=True without verify_build_fn leaves target untouched and creates zero staging dirs
    dry_plain = refresh_baseline_bundle(install_163, out_dir=target, dry_run=True)
    assert dry_plain.status == "dry_run"
    assert dry_plain.dry_run is True
    assert dry_plain.wrote_files is False
    assert dry_plain.files_written == []
    assert dry_plain.verified_build is False
    assert dry_plain.old_game_version == "1.62.3.3"
    assert dry_plain.new_game_version == "1.63.0.0"
    assert dry_plain.major_minor_changed is True
    assert {name: (target / name).read_bytes() for name in REQUIRED_BASELINE_FILES} == snapshot_162
    assert list(target.parent.glob(f"{STAGING_DIR_PREFIX}*")) == []

    # (b) dry_run=True with verify_build_fn stages in system temp and cleans up
    dry_staged_paths: list[pathlib.Path] = []

    def dry_verify_cb(staged_dir: pathlib.Path) -> None:
        dry_staged_paths.append(staged_dir)
        assert staged_dir.parent.resolve() != target.parent.resolve()
        assert load_baseline_bundle(staged_dir).manifest.game_version == "1.63.0.0"

    dry_verified = refresh_baseline_bundle(
        install_163,
        out_dir=target,
        dry_run=True,
        verify_build_fn=dry_verify_cb,
    )
    assert dry_verified.status == "dry_run"
    assert dry_verified.dry_run is True
    assert dry_verified.wrote_files is False
    assert dry_verified.verified_build is True
    assert len(dry_staged_paths) == 1
    assert not dry_staged_paths[0].exists()
    assert {name: (target / name).read_bytes() for name in REQUIRED_BASELINE_FILES} == snapshot_162
    assert list(target.parent.glob(f"{STAGING_DIR_PREFIX}*")) == []

    # (c) dry_run=False with failing verify_build_fn aborts cleanly with target 100% untouched
    def failing_verify_cb(_staged_dir: pathlib.Path) -> None:
        raise RuntimeError("verify build aborted")

    with pytest.raises(RuntimeError, match="verify build aborted"):
        refresh_baseline_bundle(
            install_163,
            out_dir=target,
            dry_run=False,
            verify_build_fn=failing_verify_cb,
        )
    assert {name: (target / name).read_bytes() for name in REQUIRED_BASELINE_FILES} == snapshot_162
    assert list(target.parent.glob(f"{STAGING_DIR_PREFIX}*")) == []

    # (d) dry_run=False with passing verify_build_fn checks staging BEFORE target mutation
    commit_staged_paths: list[pathlib.Path] = []

    def passing_verify_cb(staged_dir: pathlib.Path) -> None:
        commit_staged_paths.append(staged_dir)
        assert staged_dir.parent.resolve() == target.parent.resolve()
        assert staged_dir.name.startswith(STAGING_DIR_PREFIX)
        assert load_baseline_bundle(target).manifest.game_version == "1.62.3.3"
        assert load_baseline_bundle(staged_dir).manifest.game_version == "1.63.0.0"

    committed = refresh_baseline_bundle(
        install_163,
        out_dir=target,
        dry_run=False,
        verify_build_fn=passing_verify_cb,
    )
    assert committed.status == "updated"
    assert committed.wrote_files is True
    assert committed.verified_build is True
    assert len(commit_staged_paths) == 1
    assert not commit_staged_paths[0].exists()
    assert load_baseline_bundle(target).manifest.game_version == "1.63.0.0"
    assert list(target.parent.glob(f"{STAGING_DIR_PREFIX}*")) == []


def test_refresh_baseline_bundle_commit_order_manifest_last_and_cleanup_on_mid_commit_error(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import ets2_realism.baseline.refresh as refresh_mod
    from ets2_realism.baseline.refresh import (
        STAGING_DIR_PREFIX,
        refresh_baseline_bundle,
    )

    install_162 = _create_synthetic_162_install(tmp_path / "game_162")
    install_163 = _create_synthetic_163_ireland_install(tmp_path / "game_163")
    bundle_162 = extract_baseline(install_162)

    target = tmp_path / "ets2_baseline"
    write_baseline_bundle(bundle_162, target)

    replace_pairs: list[tuple[pathlib.Path, pathlib.Path]] = []
    real_replace = os.replace

    def spy_replace(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
        replace_pairs.append((pathlib.Path(src), pathlib.Path(dst)))
        real_replace(src, dst)

    monkeypatch.setattr(refresh_mod.os, "replace", spy_replace)
    result = refresh_baseline_bundle(install_163, out_dir=target)
    assert result.status == "updated"

    replaced_names = [dst.name for _, dst in replace_pairs]
    assert replaced_names == [
        "countries.json",
        "speed_limits.json",
        "fuel_boards.json",
        "locales.json",
        "manifest.json",
    ]
    src_parents = {src.parent.resolve() for src, _ in replace_pairs}
    assert len(src_parents) == 1
    stage_dir = next(iter(src_parents))
    assert stage_dir.parent.resolve() == target.parent.resolve()
    assert stage_dir.name.startswith(STAGING_DIR_PREFIX)
    assert not stage_dir.exists()

    # Reset to 1.62 and fail mid-commit on the 3rd os.replace() call (fuel_boards.json)
    monkeypatch.setattr(refresh_mod.os, "replace", real_replace)
    write_baseline_bundle(bundle_162, target)
    call_count = 0

    def failing_replace(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
        nonlocal call_count
        call_count += 1
        if call_count == 3:
            raise OSError("simulated disk error")
        real_replace(src, dst)

    monkeypatch.setattr(refresh_mod.os, "replace", failing_replace)
    with pytest.raises(OSError, match="simulated disk error"):
        refresh_baseline_bundle(install_163, out_dir=target)

    manifest_raw = json.loads((target / "manifest.json").read_text("utf-8"))
    assert manifest_raw["game_version"] == "1.62.3.3"
    assert list(target.parent.glob(f"{STAGING_DIR_PREFIX}*")) == []


def test_refresh_baseline_bundle_rejects_pre_and_post_commit_verification_errors(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import ets2_realism.baseline.refresh as refresh_mod
    from ets2_realism.baseline.refresh import (
        STAGING_DIR_PREFIX,
        refresh_baseline_bundle,
    )

    install_162 = _create_synthetic_162_install(tmp_path / "game_162")
    install_163 = _create_synthetic_163_ireland_install(tmp_path / "game_163")
    bundle_162 = extract_baseline(install_162)

    # (a) Pre-commit verification error aborts before verify_build_fn and leaves target untouched
    target_a = tmp_path / "baseline_pre"
    write_baseline_bundle(bundle_162, target_a)
    snapshot_a = {name: (target_a / name).read_bytes() for name in REQUIRED_BASELINE_FILES}
    real_verify = refresh_mod.verify_baseline_bundle

    def tampered_staging_verify(bundle: BaselineBundle, out_dir: pathlib.Path | str) -> list[str]:
        if pathlib.Path(out_dir).name.startswith(STAGING_DIR_PREFIX):
            return ["synthetic staging tamper"]
        return real_verify(bundle, out_dir)

    verify_build_calls: list[pathlib.Path] = []
    monkeypatch.setattr(refresh_mod, "verify_baseline_bundle", tampered_staging_verify)
    with pytest.raises(ValueError, match="Pre-commit"):
        refresh_baseline_bundle(
            install_163,
            out_dir=target_a,
            verify_build_fn=verify_build_calls.append,
        )
    assert verify_build_calls == []
    assert {name: (target_a / name).read_bytes() for name in REQUIRED_BASELINE_FILES} == snapshot_a
    assert list(target_a.parent.glob(f"{STAGING_DIR_PREFIX}*")) == []

    # (b) Post-commit verification catches prohibited raw .sii inside target and cleans up staging
    monkeypatch.setattr(refresh_mod, "verify_baseline_bundle", real_verify)
    target_b = tmp_path / "baseline_post"
    write_baseline_bundle(bundle_162, target_b)
    (target_b / "stray.sii").write_text("SiiNunit\n{\n}\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Post-commit"):
        refresh_baseline_bundle(install_163, out_dir=target_b)
    assert list(target_b.parent.glob(f"{STAGING_DIR_PREFIX}*")) == []


def test_baseline_package_public_barrel_exports_and_zero_upward_imports(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import ets2_realism.baseline as baseline_pkg
    import ets2_realism.baseline.refresh as refresh_mod

    expected_exports = {
        "DLC_PROBE_SEEDED_PREFIXES",
        "EXTRACTOR_SCHEMA_VERSION",
        "FLOAT_ABS_TOL",
        "FLOAT_REL_TOL",
        "PAYLOAD_FILENAMES",
        "REQUIRED_BASELINE_FILES",
        "STAGING_DIR_PREFIX",
        "BaselineBundle",
        "BaselineCountry",
        "BaselineDiffReport",
        "BaselineDiffSummary",
        "BaselineManifest",
        "BaselineRefreshResult",
        "BaselineSpeedLimit",
        "BoardClassification",
        "CountriesBaseline",
        "DlcArchiveProbe",
        "DriftDomain",
        "DriftFinding",
        "DriftSeverity",
        "FuelBoardEntry",
        "FuelBoardSlot",
        "FuelBoardsBaseline",
        "LocalesBaseline",
        "RefreshStatus",
        "SpeedLimitsBaseline",
        "assert_safe_baseline_out_dir",
        "diff_baseline_bundles",
        "extract_baseline",
        "load_baseline_bundle",
        "probe_dlc_archives",
        "refresh_baseline_bundle",
        "render_baseline_diff_markdown",
        "resolve_game_dir",
        "resolve_refresh_out_dir",
        "verify_baseline_bundle",
        "write_baseline_bundle",
    }
    assert set(baseline_pkg.__all__) == expected_exports
    for name in expected_exports:
        assert hasattr(baseline_pkg, name), f"ets2_realism.baseline missing export {name!r}"

    # Verify candidate_bundle + dlc_probes fast-path performs zero duplicate archive reads
    install_162 = _create_synthetic_162_install(tmp_path / "game_162")
    install_163 = _create_synthetic_163_ireland_install(tmp_path / "game_163")
    bundle_162 = extract_baseline(install_162)
    bundle_163 = extract_baseline(install_163)
    probes_163 = probe_dlc_archives(install_163)

    target = tmp_path / "fast_path_target"
    write_baseline_bundle(bundle_162, target)

    def _forbid_extract(_game_dir: pathlib.Path | str | None = None) -> BaselineBundle:
        raise AssertionError("extract_baseline() must not be called when candidate_bundle is set")

    def _forbid_probe(_game_dir: pathlib.Path | str | None = None) -> list[DlcArchiveProbe]:
        raise AssertionError("probe_dlc_archives() must not be called when candidate_bundle is set")

    monkeypatch.setattr(refresh_mod, "extract_baseline", _forbid_extract)
    monkeypatch.setattr(refresh_mod, "probe_dlc_archives", _forbid_probe)

    fast_result = refresh_mod.refresh_baseline_bundle(
        out_dir=target,
        candidate_bundle=bundle_163,
        dlc_probes=probes_163,
    )
    assert fast_result.status == "updated"
    assert fast_result.wrote_files is True
    assert fast_result.diff_report is not None
    assert fast_result.diff_report.dlc_probe_mode == "live_probes"

    # AST check: zero upward imports and zero print()/logging/Enum in refresh.py & __init__.py
    forbidden_subpackages = {
        "normalize",
        "registry",
        "fetch",
        "package",
        "validate",
        "merge",
        "publish",
        "audit",
        "cli",
    }
    for rel_path in (
        "src/ets2_realism/baseline/refresh.py",
        "src/ets2_realism/baseline/__init__.py",
    ):
        source = (REPO_ROOT / rel_path).read_text("utf-8")
        tree = ast.parse(source, filename=rel_path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name != "logging" and not alias.name.startswith("logging."), (
                        f"Forbidden logging import in {rel_path}"
                    )
                    assert alias.name != "enum" and not alias.name.startswith("enum."), (
                        f"Forbidden enum import in {rel_path}"
                    )
                    parts = alias.name.split(".")
                    if len(parts) >= 2 and parts[0] == "ets2_realism":
                        assert parts[1] not in forbidden_subpackages, (
                            f"Forbidden upward import {alias.name!r} in {rel_path}"
                        )
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                assert node.module != "logging" and not node.module.startswith("logging."), (
                    f"Forbidden logging import in {rel_path}"
                )
                assert node.module != "enum" and not node.module.startswith("enum."), (
                    f"Forbidden enum import in {rel_path}"
                )
                parts = node.module.split(".")
                if len(parts) >= 2 and parts[0] == "ets2_realism":
                    assert parts[1] not in forbidden_subpackages, (
                        f"Forbidden upward import {node.module!r} in {rel_path}"
                    )
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id != "print", f"Forbidden print() call in {rel_path}"


def test_cli_baseline_diff_and_refresh_end_to_end_tracer(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """E2E tracer: baseline diff --check-registry --markdown --fail-on-drift -> baseline refresh."""
    game_162 = _create_synthetic_162_install(tmp_path / "game_162")
    game_163 = _create_synthetic_163_ireland_install(tmp_path / "game_163")
    target_162 = tmp_path / "target_162"
    write_baseline_bundle(extract_baseline(game_162), target_162)

    md_path = tmp_path / "reports" / "drift.md"
    diff_exit = main(
        [
            "baseline",
            "diff",
            "--game-dir",
            str(game_163),
            "--baseline-dir",
            str(target_162),
            "--check-registry",
            "--json",
            "--markdown",
            str(md_path),
            "--fail-on-drift",
        ]
    )
    diff_captured = capsys.readouterr()
    assert diff_exit == 2, f"Expected exit 2, got {diff_exit}; stderr={diff_captured.err!r}"
    assert diff_captured.err == "", f"Unexpected stderr on baseline diff: {diff_captured.err!r}"
    diff_payload = json.loads(diff_captured.out)
    assert diff_payload["summary"]["breaking_count"] >= 2
    assert diff_payload["readiness"]["issue_count"] >= 5

    raw_md = md_path.read_bytes()
    assert not raw_md.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw_md
    md_text = raw_md.decode("utf-8")
    assert "Registry Readiness" in md_text
    for expected_file in (
        "src/ets2_realism/paths.py",
        "pyproject.toml",
        "data/mappings/ets2_countries.json",
        "src/ets2_realism/validate/_contents.py",
        "tests/test_wheel_packaging.py",
    ):
        assert expected_file in md_text, f"Missing migration checklist item {expected_file!r}"

    refresh_exit = main(
        [
            "baseline",
            "refresh",
            "--game-dir",
            str(game_163),
            "--out-dir",
            str(target_162),
            "--json",
        ]
    )
    refresh_captured = capsys.readouterr()
    assert refresh_exit == 0, (
        f"Expected exit 0, got {refresh_exit}; stderr={refresh_captured.err!r}"
    )
    refresh_payload = json.loads(refresh_captured.out)
    assert refresh_payload["status"] == "updated"
    assert refresh_payload["major_minor_changed"] is True
    assert refresh_payload["readiness"] is not None
    assert refresh_payload["readiness"]["issue_count"] >= 5
    assert load_baseline_bundle(target_162).manifest.game_version == "1.63.0.0"


def _copy_synthetic_162_with_version(
    dest: pathlib.Path,
    version: str,
) -> pathlib.Path:
    """Create a synthetic 1.62 install identical to baseline except for ``version.sii``."""
    _create_synthetic_162_install(dest)
    _build_hashfs_v2(
        dest / "version.scs",
        files={
            "version.sii": (
                b"SiiNunit\n{\nfs_pack_set : _nameless.1.1 {\n"
                b"\tapplication: eut2\n" + f'\tversion: "{version}"\n'.encode() + b"}\n}\n"
            )
        },
        dirs={"": ["version.sii"]},
    )
    return dest


def test_cli_baseline_diff_live_json_markdown_and_fail_on_drift_exit_codes(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify baseline diff exit 0/1/2 policy, 6-domain JSON, atomic LF Markdown, and DLC errors."""
    game_162 = _create_synthetic_162_install(tmp_path / "game_162")
    game_162_patch = _copy_synthetic_162_with_version(tmp_path / "game_162_patch", "1.62.3.4")
    game_163 = _create_synthetic_163_ireland_install(tmp_path / "game_163")

    bl_162 = tmp_path / "bl_162"
    write_baseline_bundle(extract_baseline(game_162), bl_162)

    # 1. Identical install -> exit 0, 0 findings
    rc_clean = main(
        [
            "baseline",
            "diff",
            "--game-dir",
            str(game_162),
            "--baseline-dir",
            str(bl_162),
            "--fail-on-drift",
            "--json",
        ]
    )
    out_clean = capsys.readouterr()
    assert rc_clean == 0, out_clean.err
    clean_payload = json.loads(out_clean.out)
    assert clean_payload["summary"]["total_findings"] == 0
    assert clean_payload["readiness"] is None

    # 2. INFO-only patch (1.62.3.3 -> 1.62.3.4) -> exit 0 even with --fail-on-drift
    rc_info = main(
        [
            "baseline",
            "diff",
            "--game-dir",
            str(game_162_patch),
            "--baseline-dir",
            str(bl_162),
            "--fail-on-drift",
            "--json",
        ]
    )
    out_info = capsys.readouterr()
    assert rc_info == 0, out_info.err
    info_payload = json.loads(out_info.out)
    assert info_payload["summary"]["info_count"] >= 1
    assert info_payload["summary"]["breaking_count"] == 0
    assert info_payload["summary"]["action_required_count"] == 0

    # 3. 1.63 + Ireland DLC -> exit 2, all 6 domains populated, byte-identical LF Markdown
    md_path = tmp_path / "out" / "drift_report.md"
    rc_drift = main(
        [
            "baseline",
            "diff",
            "--game-dir",
            str(game_163),
            "--baseline-dir",
            str(bl_162),
            "--fail-on-drift",
            "--markdown",
            str(md_path),
            "--json",
        ]
    )
    out_drift = capsys.readouterr()
    assert rc_drift == 2, out_drift.err
    drift_payload = json.loads(out_drift.out)
    counts_by_domain = drift_payload["summary"]["counts_by_domain"]
    for domain in (
        "version",
        "countries",
        "speed_limits",
        "fuel_boards",
        "locales",
        "dlc_archives",
    ):
        assert counts_by_domain[domain] >= 1, f"Expected >= 1 finding in {domain}"

    md_bytes_1 = md_path.read_bytes()
    assert not md_bytes_1.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in md_bytes_1
    md_text = md_bytes_1.decode("utf-8")
    assert "5-File Major.Minor Migration Checklist" in md_text
    assert not re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", md_text)
    for forbidden_host in ("C:\\", "D:\\", "/home/", "/Users/", str(tmp_path)):
        assert forbidden_host not in md_text

    # Re-run to verify byte-identical Markdown and cover human (non-JSON) diff output
    rc_drift_2 = main(
        [
            "baseline",
            "diff",
            "--game-dir",
            str(game_163),
            "--baseline-dir",
            str(bl_162),
            "--fail-on-drift",
            "--markdown",
            str(md_path),
        ]
    )
    out_drift_2 = capsys.readouterr()
    assert rc_drift_2 == 2
    assert "5-File Major.Minor Migration Checklist:" in out_drift_2.out
    assert md_path.read_bytes() == md_bytes_1

    # 4. Protected AEM! DLC -> exit 1 with stderr error
    game_protected = tmp_path / "game_protected"
    shutil.copytree(game_162, game_protected)
    (game_protected / "dlc_protected.scs").write_bytes(b"AEM!" + b"\x00" * 64)
    rc_prot = main(
        [
            "baseline",
            "diff",
            "--game-dir",
            str(game_protected),
            "--baseline-dir",
            str(bl_162),
        ]
    )
    out_prot = capsys.readouterr()
    assert rc_prot == 1
    assert "error:" in out_prot.err.lower()

    # 5. Unsupported compression (comp_nibble=2) DLC -> exit 1 with stderr error
    game_zstd = tmp_path / "game_zstd"
    shutil.copytree(game_162, game_zstd)
    _build_hashfs_v2(
        game_zstd / "dlc_zstd.scs",
        files={"def/country/zstd.sui": b"country_data : country.data.zstd {}\n"},
        dirs={"def/country": ["zstd.sui"]},
        comp_nibbles={"def/country/zstd.sui": 2},
    )
    rc_zstd = main(
        [
            "baseline",
            "diff",
            "--game-dir",
            str(game_zstd),
            "--baseline-dir",
            str(bl_162),
        ]
    )
    out_zstd = capsys.readouterr()
    assert rc_zstd == 1
    assert "error:" in out_zstd.err.lower()


def test_cli_baseline_diff_candidate_baseline_dir_offline_and_mutual_exclusion(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify offline --candidate-baseline-dir diffing and exit 1 mutual exclusion."""
    game_162 = _create_synthetic_162_install(tmp_path / "game_162")
    game_163 = _create_synthetic_163_ireland_install(tmp_path / "game_163")
    bl_162 = tmp_path / "bl_162"
    bl_163 = tmp_path / "bl_163"
    write_baseline_bundle(extract_baseline(game_162), bl_162)
    write_baseline_bundle(extract_baseline(game_163), bl_163)

    rc_offline = main(
        [
            "baseline",
            "diff",
            "--baseline-dir",
            str(bl_162),
            "--candidate-baseline-dir",
            str(bl_163),
            "--json",
            "--fail-on-drift",
        ]
    )
    out_offline = capsys.readouterr()
    assert rc_offline == 2, out_offline.err
    payload = json.loads(out_offline.out)
    assert payload["dlc_probe_mode"] == "manifest_fallback"
    assert payload["major_minor_changed"] is True

    rc_same = main(
        [
            "baseline",
            "diff",
            "--baseline-dir",
            str(bl_162),
            "--candidate-baseline-dir",
            str(bl_162),
            "--fail-on-drift",
        ]
    )
    out_same = capsys.readouterr()
    assert rc_same == 0, out_same.err

    rc_mutex = main(
        [
            "baseline",
            "diff",
            "--game-dir",
            str(game_162),
            "--candidate-baseline-dir",
            str(bl_163),
        ]
    )
    out_mutex = capsys.readouterr()
    assert rc_mutex == 1
    assert "mutually exclusive" in out_mutex.err.lower()


def test_cli_baseline_diff_check_registry_exhaustive_five_point_checklist(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify stock green 0-issue readiness and exhaustive 5-area multi-board failure reporting."""
    # 1. Stock committed 1.62 baseline -> exit 0, 0 readiness issues, empty migration checklist
    stock_md = tmp_path / "stock_readiness.md"
    rc_stock = main(
        [
            "baseline",
            "diff",
            "--baseline-dir",
            str(COMMITTED_BASELINE_DIR),
            "--candidate-baseline-dir",
            str(COMMITTED_BASELINE_DIR),
            "--check-registry",
            "--fail-on-drift",
            "--markdown",
            str(stock_md),
            "--json",
        ]
    )
    out_stock = capsys.readouterr()
    assert rc_stock == 0, out_stock.err
    stock_payload = json.loads(out_stock.out)
    assert stock_payload["summary"]["total_findings"] == 0
    assert stock_payload["readiness"]["issue_count"] == 0
    assert stock_payload["readiness"]["checked_areas"] == [
        "mappings",
        "laws",
        "totems",
        "paths",
        "validate_slugs",
    ]
    assert stock_payload["readiness"]["migration_checklist"] == []
    assert "All 5 readiness checks passed" in stock_md.read_text("utf-8")

    # 2. Multi-issue synthetic 1.63 + Ireland bundle with TWO unmapped boards + corrupted gas_empty
    game_163 = _create_synthetic_163_ireland_install(tmp_path / "game_163")
    raw_163 = extract_baseline(game_163)

    hvo_board = next(b for b in raw_163.fuel_boards.boards if b.board_name == "gas_ie_hvo")
    adblue_board = hvo_board.model_copy(
        update={
            "board_name": "gas_ie_adblue",
            "template_board_name": "gas_ie_adblue",
            "vfs_path": "def/sign/board/gas_ie_adblue.sii",
            "fp_key": "fp_ie_adblue",
            "slot": hvo_board.slot.model_copy(update={"text": "@@fp_ie_adblue@@"}),
        }
    )
    mutated_boards: list[FuelBoardEntry] = []
    for board in raw_163.fuel_boards.boards:
        if board.board_name == "gas_empty":
            mutated_boards.append(
                board.model_copy(update={"slot": board.slot.model_copy(update={"font_size": 1.5})})
            )
        else:
            mutated_boards.append(board)
    mutated_boards.append(adblue_board)
    mutated_boards.sort(key=lambda b: b.board_name)

    cand_fuel_boards = raw_163.fuel_boards.model_copy(update={"boards": mutated_boards})
    cand_dir = tmp_path / "cand_multi_issue"
    cand_bundle_draft = BaselineBundle(
        manifest=raw_163.manifest,
        countries=raw_163.countries,
        speed_limits=raw_163.speed_limits,
        fuel_boards=cand_fuel_boards,
        locales=raw_163.locales,
    )
    # Recompute canonical manifest.file_sha256s via write -> load helper
    write_baseline_bundle(cand_bundle_draft, cand_dir)
    recomputed_sha256s = {
        name: baseline_extractor.hashlib.sha256((cand_dir / name).read_bytes()).hexdigest()
        for name in ("countries.json", "speed_limits.json", "fuel_boards.json", "locales.json")
    }
    cand_bundle = BaselineBundle(
        manifest=raw_163.manifest.model_copy(
            update={
                "fuel_board_count": len(mutated_boards),
                "file_sha256s": recomputed_sha256s,
            }
        ),
        countries=raw_163.countries,
        speed_limits=raw_163.speed_limits,
        fuel_boards=cand_fuel_boards,
        locales=raw_163.locales,
    )
    write_baseline_bundle(cand_bundle, cand_dir)

    # Zero archive diff (cand vs cand), purely readiness-driven --fail-on-drift -> exit 2!
    rc_ready = main(
        [
            "baseline",
            "diff",
            "--baseline-dir",
            str(cand_dir),
            "--candidate-baseline-dir",
            str(cand_dir),
            "--check-registry",
            "--fail-on-drift",
            "--json",
        ]
    )
    out_ready = capsys.readouterr()
    assert rc_ready == 2, out_ready.err
    ready_payload = json.loads(out_ready.out)
    assert ready_payload["summary"]["total_findings"] == 0

    readiness = ready_payload["readiness"]
    issues = readiness["issues"]
    areas_seen = {item["area"] for item in issues}
    assert areas_seen == {"mappings", "laws", "totems", "paths", "validate_slugs"}

    totem_targets = {item["target"] for item in issues if item["area"] == "totems"}
    assert "fuel_board:gas_ie_hvo" in totem_targets
    assert "fuel_board:gas_ie_adblue" in totem_targets
    assert "fuel_board:gas_empty" in totem_targets

    totem_codes_by_target = {
        item["target"]: item["code"] for item in issues if item["area"] == "totems"
    }
    assert totem_codes_by_target["fuel_board:gas_ie_hvo"] == "TOTEM_UNMAPPED_BOARD"
    assert totem_codes_by_target["fuel_board:gas_ie_adblue"] == "TOTEM_UNMAPPED_BOARD"
    assert totem_codes_by_target["fuel_board:gas_empty"] == "TOTEM_SPACER_ANOMALY"

    checklist_joined = "\n".join(readiness["migration_checklist"])
    for expected_file in (
        "src/ets2_realism/paths.py",
        "pyproject.toml",
        "data/mappings/ets2_countries.json",
        "src/ets2_realism/validate/_contents.py",
        "tests/test_wheel_packaging.py",
    ):
        assert expected_file in checklist_joined

    validate_targets = {item["target"] for item in issues if item["area"] == "validate_slugs"}
    assert "country:ireland" in validate_targets


def test_sanitize_host_paths_longest_first_posix_and_mappings_parent(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """WR-02: deterministic longest-first replacement, resolved POSIX, and mappings.parent."""
    import ets2_realism.cli as cli_pkg

    monkeypatch.chdir(REPO_ROOT)
    rel_laws = pathlib.Path("data/laws")
    rel_mappings = pathlib.Path("data/mappings/ets2_countries.json")
    rel_baseline = pathlib.Path("data/baselines/ets2_1.62_def")
    real_resolve = cli_pkg.resolve_bundled_path

    def _return_relative_paths(
        rel_posix: str,
        *,
        explicit: pathlib.Path | str | None = None,
    ) -> pathlib.Path:
        if explicit is not None:
            return pathlib.Path(explicit)
        if rel_posix == "data/laws":
            return rel_laws
        if rel_posix == "data/mappings/ets2_countries.json":
            return rel_mappings
        return real_resolve(rel_posix, explicit=explicit)

    def _fake_validate_law_registry(
        laws_dir: pathlib.Path,
        mappings_file: pathlib.Path,
        baseline_dir: pathlib.Path,
    ) -> list[str]:
        return [
            f"Native laws path {laws_dir.resolve()}: bad.json",
            f"POSIX laws path {laws_dir.resolve().as_posix()}: bad2.json",
            f"Mappings file {mappings_file.resolve()}: schema error",
            f"Prohibited raw SCS file under {mappings_file.parent.resolve()}: stray.sii",
            f"POSIX parent under {mappings_file.parent.resolve().as_posix()}: stray2.sii",
            f"Candidate baseline {baseline_dir.resolve().as_posix()}: drift",
        ]

    monkeypatch.setattr(cli_pkg, "resolve_bundled_path", _return_relative_paths)
    monkeypatch.setattr(cli_pkg, "validate_law_registry", _fake_validate_law_registry)

    md_path = tmp_path / "sanitized_readiness.md"
    rc = main(
        [
            "baseline",
            "diff",
            "--baseline-dir",
            str(rel_baseline),
            "--candidate-baseline-dir",
            str(rel_baseline),
            "--check-registry",
            "--markdown",
            str(md_path),
            "--json",
        ]
    )
    out = capsys.readouterr()
    assert rc == 0, out.err
    payload = json.loads(out.out)
    law_details = [
        item["detail"] for item in payload["readiness"]["issues"] if item["area"] == "laws"
    ]
    assert law_details == [
        "Candidate baseline <candidate-baseline>: drift",
        "Mappings file data/mappings/ets2_countries.json: schema error",
        "Native laws path data/laws: bad.json",
        "POSIX laws path data/laws: bad2.json",
        "POSIX parent under data/mappings: stray2.sii",
        "Prohibited raw SCS file under data/mappings: stray.sii",
    ]
    md_text = md_path.read_text("utf-8")
    for forbidden_host in (str(REPO_ROOT), REPO_ROOT.as_posix()):
        assert forbidden_host not in md_text
        for detail in law_details:
            assert forbidden_host not in detail


def _collect_subparser_flags(parser: argparse.ArgumentParser, path: tuple[str, ...]) -> set[str]:
    current = parser
    for segment in path:
        actions = cast(list[argparse.Action], getattr(current, "_actions", []))
        found: argparse.ArgumentParser | None = None
        for action in actions:
            choices = getattr(action, "choices", None)
            if isinstance(choices, dict) and segment in choices:
                candidate = cast(dict[str, object], choices)[segment]
                if isinstance(candidate, argparse.ArgumentParser):
                    found = candidate
                    break
        assert found is not None, f"Missing subparser {segment!r} along {path!r}"
        current = found
    flags: set[str] = set()
    for action in cast(list[argparse.Action], getattr(current, "_actions", [])):
        for opt in action.option_strings:
            if opt.startswith("--"):
                flags.add(opt)
    return flags


def test_cli_baseline_refresh_dry_run_update_noop_guards_and_automatic_checklist(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify refresh omits --raw-cache-dir, handles dry-run/update/noop, and enforces guards."""
    import ets2_realism.baseline.refresh as refresh_mod

    refresh_flags = _collect_subparser_flags(build_parser(), ("baseline", "refresh"))
    assert "--raw-cache-dir" not in refresh_flags
    assert {"--game-dir", "--out-dir", "--dry-run", "--verify-build", "--json"} <= refresh_flags

    game_162 = _create_synthetic_162_install(tmp_path / "game_162")
    game_163 = _create_synthetic_163_ireland_install(tmp_path / "game_163")
    target_162 = tmp_path / "target_162"
    write_baseline_bundle(extract_baseline(game_162), target_162)
    before_bytes = {name: (target_162 / name).read_bytes() for name in REQUIRED_BASELINE_FILES}

    # 1. --dry-run --json -> zero mutation + automatic readiness & 5-file migration checklist
    rc_dry = main(
        [
            "baseline",
            "refresh",
            "--game-dir",
            str(game_163),
            "--out-dir",
            str(target_162),
            "--dry-run",
            "--json",
        ]
    )
    out_dry = capsys.readouterr()
    assert rc_dry == 0, out_dry.err
    dry_payload = json.loads(out_dry.out)
    assert dry_payload["status"] == "dry_run"
    assert dry_payload["wrote_files"] is False
    assert dry_payload["readiness"]["issue_count"] >= 5
    assert len(dry_payload["migration_checklist"]) == 5
    assert {name: (target_162 / name).read_bytes() for name in REQUIRED_BASELINE_FILES} == (
        before_bytes
    )

    # 2. Non-blocking BREAKING update (human output) prints BREAKING findings + 5-file checklist
    rc_upd = main(
        [
            "baseline",
            "refresh",
            "--game-dir",
            str(game_163),
            "--out-dir",
            str(target_162),
        ]
    )
    out_upd = capsys.readouterr()
    assert rc_upd == 0, out_upd.err
    assert "BREAKING" in out_upd.out
    for expected_file in (
        "src/ets2_realism/paths.py",
        "pyproject.toml",
        "data/mappings/ets2_countries.json",
        "src/ets2_realism/validate/_contents.py",
        "tests/test_wheel_packaging.py",
    ):
        assert expected_file in out_upd.out
    assert load_baseline_bundle(target_162).manifest.game_version == "1.63.0.0"

    # 3. Second refresh -> clean idempotent noop
    rc_noop = main(
        [
            "baseline",
            "refresh",
            "--game-dir",
            str(game_163),
            "--out-dir",
            str(target_162),
            "--json",
        ]
    )
    out_noop = capsys.readouterr()
    assert rc_noop == 0, out_noop.err
    noop_payload = json.loads(out_noop.out)
    assert noop_payload["status"] == "noop"
    assert noop_payload["wrote_files"] is False

    # 4. Omitted --out-dir outside checkout fails fast with exit 1
    def _no_repo_root(_start: pathlib.Path | None = None) -> pathlib.Path | None:
        return None

    monkeypatch.setattr(refresh_mod, "find_repo_root", _no_repo_root)
    rc_outside = main(["baseline", "refresh", "--game-dir", str(game_163)])
    out_outside = capsys.readouterr()
    assert rc_outside == 1
    assert "error:" in out_outside.err.lower()

    # 5. site-packages and _ets2_realism_data targets fail fast with exit 1
    for forbidden_target in (
        tmp_path / "site-packages" / "bl",
        tmp_path / "_ets2_realism_data" / "bl",
    ):
        rc_guard = main(
            [
                "baseline",
                "refresh",
                "--game-dir",
                str(game_163),
                "--out-dir",
                str(forbidden_target),
            ]
        )
        out_guard = capsys.readouterr()
        assert rc_guard == 1
        assert "error:" in out_guard.err.lower()
        assert not forbidden_target.exists()

    # 6. IN-03: Regular-file --out-dir fails fast BEFORE archive extraction or DLC probing
    import ets2_realism.cli.baseline_cmd as baseline_cmd_mod

    regular_target = tmp_path / "regular_out.txt"
    regular_target.write_text("occupied", encoding="utf-8")

    def _forbid_extract(_game_dir: pathlib.Path | str | None = None) -> BaselineBundle:
        raise AssertionError("extract_baseline() must not run when --out-dir is a regular file")

    def _forbid_probe(_game_dir: pathlib.Path | str | None = None) -> list[DlcArchiveProbe]:
        raise AssertionError("probe_dlc_archives() must not run when --out-dir is a regular file")

    monkeypatch.setattr(baseline_cmd_mod, "extract_baseline", _forbid_extract)
    monkeypatch.setattr(baseline_cmd_mod, "probe_dlc_archives", _forbid_probe)
    rc_file = main(
        [
            "baseline",
            "refresh",
            "--game-dir",
            str(game_163),
            "--out-dir",
            str(regular_target),
        ]
    )
    out_file = capsys.readouterr()
    assert rc_file == 1
    assert "not a directory" in out_file.err.lower()


def test_cli_baseline_refresh_transactional_verify_build_pass_dry_run_and_abort(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify real unmocked Summer+Winter build + validator --verify-build gate & rollback."""
    import ets2_realism.cli.baseline_cmd as baseline_cmd_mod

    bl_target = tmp_path / "bl_target"
    shutil.copytree(COMMITTED_BASELINE_DIR, bl_target)

    stock_bundle = load_baseline_bundle(COMMITTED_BASELINE_DIR)
    clean_162_patch = BaselineBundle(
        manifest=stock_bundle.manifest.model_copy(update={"game_version": "1.62.3.4"}),
        countries=stock_bundle.countries,
        speed_limits=stock_bundle.speed_limits,
        fuel_boards=stock_bundle.fuel_boards,
        locales=stock_bundle.locales,
    )

    def _return_clean_patch(
        _game_dir: pathlib.Path | str | None = None,
    ) -> BaselineBundle:
        return clean_162_patch

    def _return_empty_probes(
        _game_dir: pathlib.Path | str | None = None,
    ) -> list[DlcArchiveProbe]:
        return []

    monkeypatch.setattr(baseline_cmd_mod, "extract_baseline", _return_clean_patch)
    monkeypatch.setattr(baseline_cmd_mod, "probe_dlc_archives", _return_empty_probes)

    # 1. --dry-run --verify-build exercises real Summer+Winter build + validator without commit
    rc_dry_vb = main(
        [
            "baseline",
            "refresh",
            "--out-dir",
            str(bl_target),
            "--dry-run",
            "--verify-build",
            "--json",
        ]
    )
    out_dry_vb = capsys.readouterr()
    assert rc_dry_vb == 0, out_dry_vb.err
    dry_vb_payload = json.loads(out_dry_vb.out)
    assert dry_vb_payload["status"] == "dry_run"
    assert dry_vb_payload["verified_build"] is True
    assert dry_vb_payload["wrote_files"] is False
    assert load_baseline_bundle(bl_target).manifest.game_version == "1.62.3.3"
    assert list(bl_target.parent.glob(f"{STAGING_DIR_PREFIX}*")) == []

    # 2. Commit --verify-build passes and updates bl_target to 1.62.3.4
    rc_commit_vb = main(
        [
            "baseline",
            "refresh",
            "--out-dir",
            str(bl_target),
            "--verify-build",
            "--json",
        ]
    )
    out_commit_vb = capsys.readouterr()
    assert rc_commit_vb == 0, out_commit_vb.err
    commit_vb_payload = json.loads(out_commit_vb.out)
    assert commit_vb_payload["status"] == "updated"
    assert commit_vb_payload["verified_build"] is True
    assert commit_vb_payload["wrote_files"] is True
    assert load_baseline_bundle(bl_target).manifest.game_version == "1.62.3.4"
    assert list(bl_target.parent.glob(f"{STAGING_DIR_PREFIX}*")) == []

    # 3. Abort-on-error: synthetic 1.63 + Ireland fails real --verify-build, leaving target intact
    pre_abort_snapshot = {name: (bl_target / name).read_bytes() for name in REQUIRED_BASELINE_FILES}
    game_163 = _create_synthetic_163_ireland_install(tmp_path / "game_163")
    bundle_163 = extract_baseline(game_163)

    def _return_163_bundle(
        _game_dir: pathlib.Path | str | None = None,
    ) -> BaselineBundle:
        return bundle_163

    monkeypatch.setattr(baseline_cmd_mod, "extract_baseline", _return_163_bundle)
    rc_abort = main(
        [
            "baseline",
            "refresh",
            "--out-dir",
            str(bl_target),
            "--verify-build",
        ]
    )
    out_abort = capsys.readouterr()
    assert rc_abort == 1
    assert "--verify-build" in out_abort.err
    assert {name: (bl_target / name).read_bytes() for name in REQUIRED_BASELINE_FILES} == (
        pre_abort_snapshot
    )
    assert list(bl_target.parent.glob(f"{STAGING_DIR_PREFIX}*")) == []


def _has_local_ets2() -> bool:
    game_dir = resolve_game_dir()
    return (
        game_dir.is_dir()
        and (game_dir / "version.scs").is_file()
        and (game_dir / "def.scs").is_file()
        and (game_dir / "locale.scs").is_file()
    )


@pytest.mark.local_ets2
@pytest.mark.skipif(not _has_local_ets2(), reason="Local ETS2 archives not available")
def test_local_ets2_baseline_diff_smoke(capsys: pytest.CaptureFixture[str]) -> None:
    """Opt-in smoke test running baseline diff --check-registry --json against local ETS2."""
    exit_code = main(["baseline", "diff", "--check-registry", "--json"])
    captured = capsys.readouterr()
    assert exit_code == 0, captured.err
    payload = json.loads(captured.out)
    assert "summary" in payload
    assert "readiness" in payload
