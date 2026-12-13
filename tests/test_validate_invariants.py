"""ETS2 core realism invariants and reference-mod regression tests."""

from __future__ import annotations

import pathlib
import shutil
import zipfile

from ets2_realism.baseline.models import (
    BaselineCountry,
    BaselineSpeedLimit,
    CountriesBaseline,
    SpeedLimitsBaseline,
)
from ets2_realism.package import BuiltEditionPaths
from ets2_realism.sii.country import CountryDataModel, parse_country_data
from ets2_realism.sii.document import SiiDocument
from ets2_realism.sii.localization import LocalizationEntry, parse_localization_db
from ets2_realism.sii.sign_board import SignBoardTemplate, parse_sign_board
from ets2_realism.sii.speed_limits import SpeedLimitsFile, parse_speed_limits
from ets2_realism.validate import (
    ValidationCollector,
    ValidationReport,
    validate_combo_invariants,
    validate_core_realism_invariants,
    validate_local_zip,
    validate_promods_locale_modules_consistency,
    validate_promods_realism_invariants,
    validate_totem_invariants,
    validate_workshop_package,
)
from tests._fixtures import BASELINE_DIR, SessionBaselines, clone_workshop


def _issue_codes(report: ValidationReport) -> set[str]:
    return {issue.code for issue in report.issues}


def _load_models_from_workshop(
    workshop_dir: pathlib.Path,
) -> tuple[dict[str, CountryDataModel], dict[str, SpeedLimitsFile]]:
    country_dir = workshop_dir / "universal" / "def" / "country"
    countries = {
        p.stem: parse_country_data(p.read_bytes()) for p in sorted(country_dir.glob("*.sui"))
    }
    speeds = {
        p.parent.name: parse_speed_limits(p.read_bytes())
        for p in sorted(country_dir.glob("*/speed_limits.sii"))
    }
    return countries, speeds


def test_positive_invariants_summer_and_winter_workshop_and_local_zips(
    session_core_editions: dict[str, BuiltEditionPaths],
) -> None:
    for edition in ("summer", "winter"):
        info = session_core_editions[edition]
        ws_report = validate_workshop_package(info.workshop_dir, baseline_dir=BASELINE_DIR)
        assert ws_report.ok is True, ws_report.issues

        local_report = validate_local_zip(info.local_zip_path, baseline_dir=BASELINE_DIR)
        assert local_report.ok is True, local_report.issues


def test_invariant_rejects_estonia_corrupted_name_3249064596(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: pathlib.Path,
) -> None:
    ws = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_estonia")
    est = ws / "universal" / "def" / "country" / "estonia.sui"
    est.write_bytes(est.read_bytes().replace(b'name: "Eesti"', b'name: "@@tz_eest@@i"'))
    report = validate_workshop_package(ws, baseline_dir=BASELINE_DIR)
    assert report.ok is False
    assert "ETS2R-INV-IDENTITY" in _issue_codes(report)


def test_invariant_rejects_non_uk_leftside_traffic_flip(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: pathlib.Path,
) -> None:
    ws = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_leftside")
    alb = ws / "universal" / "def" / "country" / "albania.sui"
    alb.write_bytes(
        alb.read_bytes().replace(
            b"\tdriving_tired_offence: true\n",
            b"\tdriving_tired_offence: true\n\tleftside_traffic: true\n",
        )
    )
    report = validate_workshop_package(ws, baseline_dir=BASELINE_DIR)
    assert report.ok is False
    assert "ETS2R-INV-LEFTSIDE" in _issue_codes(report)


def test_invariant_rejects_spain_stripped_regions_3668352310(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: pathlib.Path,
) -> None:
    ws = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_spain")
    spain = ws / "universal" / "def" / "country" / "spain.sui"
    filtered = "\n".join(
        line
        for line in spain.read_text("utf-8").splitlines()
        if "regions[]" not in line and "region_areas[]" not in line
    )
    spain.write_text(filtered + "\n", encoding="utf-8")
    report = validate_workshop_package(ws, baseline_dir=BASELINE_DIR)
    assert report.ok is False
    assert "ETS2R-INV-REGIONS" in _issue_codes(report)


def test_invariant_rejects_iceland_40t_axles_and_90kmh_truck(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: pathlib.Path,
) -> None:
    ws_ax = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_is_ax")
    isl = ws_ax / "universal" / "def" / "country" / "iceland.sui"
    text = isl.read_text("utf-8")
    old_block = (
        "\tmass_limit_per_axle_count[]: 18000\n"
        "\tmass_limit_per_axle_count[]: 29000\n"
        "\tmass_limit_per_axle_count[]: 38000\n"
        "\tmass_limit_per_axle_count[]: 46000\n"
        "\tmass_limit_per_axle_count[]: 60000\n"
    )
    new_block = (
        "\tmass_limit_per_axle_count[]: 18000\n"
        "\tmass_limit_per_axle_count[]: 26000\n"
        "\tmass_limit_per_axle_count[]: 36000\n"
        "\tmass_limit_per_axle_count[]: 40000\n"
    )
    assert old_block in text
    isl.write_text(text.replace(old_block, new_block), encoding="utf-8")
    r_ax = validate_workshop_package(ws_ax, baseline_dir=BASELINE_DIR)
    assert r_ax.ok is False
    codes_ax = _issue_codes(r_ax)
    assert "ETS2R-INV-AXLE" in codes_ax
    assert "ETS2R-INV-ICELAND" in codes_ax

    ws_spd = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_is_spd")
    isl_spd = ws_spd / "universal" / "def" / "country" / "iceland" / "speed_limits.sii"
    isl_spd.write_bytes(isl_spd.read_bytes().replace(b"limit[]: 80", b"limit[]: 90"))
    r_spd = validate_workshop_package(ws_spd, baseline_dir=BASELINE_DIR)
    assert r_spd.ok is False
    assert "ETS2R-INV-ICELAND" in _issue_codes(r_spd)


def test_invariant_rejects_germany_dropped_train_tram_and_bulgaria_dropped_slow_road(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: pathlib.Path,
) -> None:
    ws_de = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_de_rail")
    de_spd = ws_de / "universal" / "def" / "country" / "germany" / "speed_limits.sii"
    de_text = de_spd.read_text("utf-8")
    de_doc = SiiDocument.parse(de_text, require_siinunit=True)
    rail_units = [
        unit
        for unit in de_doc.find_units(class_name="country_speed_limit")
        if (scalar := unit.get_scalar("vehicle_speed_class")) is not None
        and scalar.raw_value.strip() in {"train", "tram"}
    ]
    assert rail_units, "Expected train/tram blocks in Germany speed_limits.sii"
    cut_idx = min(unit.span.start for unit in rail_units)
    de_spd.write_text(de_text[:cut_idx] + "}\n", encoding="utf-8")
    r_de = validate_workshop_package(ws_de, baseline_dir=BASELINE_DIR)
    assert r_de.ok is False
    assert "ETS2R-INV-SPEED-BLOCKS" in _issue_codes(r_de)

    ws_bg = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_bg_slow")
    bg_spd = ws_bg / "universal" / "def" / "country" / "bulgaria" / "speed_limits.sii"
    bg_lines = bg_spd.read_text("utf-8").splitlines()
    out_lines: list[str] = []
    skipping_slow = False
    for line in bg_lines:
        if "lane_speed_class[]: slow_road" in line:
            skipping_slow = True
            continue
        if skipping_slow:
            if line.strip() == "}" or line.strip() == "":
                skipping_slow = False
                out_lines.append(line)
            continue
        out_lines.append(line)
    bg_spd.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    r_bg = validate_workshop_package(ws_bg, baseline_dir=BASELINE_DIR)
    assert r_bg.ok is False
    assert "ETS2R-INV-SPEED-BLOCKS" in _issue_codes(r_bg)


def test_invariant_rejects_unsupported_tz_tokens_cet_and_wet(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: pathlib.Path,
) -> None:
    ws_de = clone_workshop(session_core_editions["winter"].workshop_dir, tmp_path / "ws_cet")
    de = ws_de / "universal" / "def" / "country" / "germany.sui"
    de.write_bytes(
        de.read_bytes().replace(b'time_zone_name: "CET"', b'time_zone_name: "@@tz_cet@@"')
    )
    r_de = validate_workshop_package(ws_de, baseline_dir=BASELINE_DIR)
    assert r_de.ok is False
    assert "ETS2R-INV-TZ-TOKEN" in _issue_codes(r_de)

    ws_pt = clone_workshop(session_core_editions["winter"].workshop_dir, tmp_path / "ws_wet")
    pt = ws_pt / "universal" / "def" / "country" / "portugal.sui"
    pt.write_bytes(
        pt.read_bytes().replace(b'time_zone_name: "WET"', b'time_zone_name: "@@tz_wet@@"')
    )
    r_pt = validate_workshop_package(ws_pt, baseline_dir=BASELINE_DIR)
    assert r_pt.ok is False
    assert "ETS2R-INV-TZ-TOKEN" in _issue_codes(r_pt)


def test_invariant_rejects_russia_dropped_secondary_tz_and_greece_axle_downgrade(
    session_core_editions: dict[str, BuiltEditionPaths],
    tmp_path: pathlib.Path,
) -> None:
    ws_ru = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_ru")
    ru = ws_ru / "universal" / "def" / "country" / "russia.sui"
    ru_filtered = "\n".join(
        line for line in ru.read_text("utf-8").splitlines() if "secondary_time_zone" not in line
    )
    ru.write_text(ru_filtered + "\n", encoding="utf-8")
    r_ru = validate_workshop_package(ws_ru, baseline_dir=BASELINE_DIR)
    assert r_ru.ok is False
    assert "ETS2R-INV-SECONDARY-TZ" in _issue_codes(r_ru)

    ws_gr = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_gr")
    gr = ws_gr / "universal" / "def" / "country" / "greece.sui"
    gr.write_bytes(
        gr.read_bytes().replace(
            b"mass_limit_per_axle_count[]: 44000",
            b"mass_limit_per_axle_count[]: 40000",
        )
    )
    r_gr = validate_workshop_package(ws_gr, baseline_dir=BASELINE_DIR)
    assert r_gr.ok is False
    assert "ETS2R-INV-AXLE" in _issue_codes(r_gr)


def test_invariant_runs_on_local_zip_and_direct_auditor_catches_count_and_hct_truncation(
    session_core_editions: dict[str, BuiltEditionPaths],
    session_baselines: SessionBaselines,
    tmp_path: pathlib.Path,
) -> None:
    # Local ZIP mutation: corrupt estonia.sui inside local ZIP
    bad_zip = tmp_path / "bad_estonia.zip"
    with (
        zipfile.ZipFile(session_core_editions["summer"].local_zip_path, "r") as zin,
        zipfile.ZipFile(bad_zip, "w", compression=zipfile.ZIP_DEFLATED) as zout,
    ):
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "def/country/estonia.sui":
                data = data.replace(b'name: "Eesti"', b'name: "@@tz_eest@@i"')
            zout.writestr(info, data)
    local_report = validate_local_zip(bad_zip, baseline_dir=BASELINE_DIR)
    assert local_report.ok is False
    assert "ETS2R-INV-IDENTITY" in _issue_codes(local_report)

    # Direct auditor checks: truncated Finland 10-element HCT array + missing country slug
    countries, speeds = _load_models_from_workshop(session_core_editions["summer"].workshop_dir)
    fin_truncated = countries["finland"].model_copy(
        update={"mass_limit_per_axle_count": countries["finland"].mass_limit_per_axle_count[:5]}
    )
    countries_mut = dict(countries)
    countries_mut["finland"] = fin_truncated
    del countries_mut["uk"]

    collector = ValidationCollector()
    validate_core_realism_invariants(
        countries_mut,
        speeds,
        session_baselines.countries,
        session_baselines.speeds,
        session_baselines.locales,
        collector,
    )
    report = collector.build_report("direct", "workshop")
    assert report.ok is False
    codes = _issue_codes(report)
    assert "ETS2R-INV-COUNTRY-COUNT" in codes
    assert "ETS2R-INV-AXLE" in codes


def test_invariant_md05_lane_sequence_uncommon_and_max_limit_nullability(
    session_core_editions: dict[str, BuiltEditionPaths],
    session_baselines: SessionBaselines,
) -> None:
    bl_countries = session_baselines.countries
    bl_speeds = session_baselines.speeds
    bl_locales = session_baselines.locales
    countries, base_speeds = _load_models_from_workshop(
        session_core_editions["summer"].workshop_dir
    )

    # 1. Duplicate / reordered lane_speed_class sequence -> ETS2R-INV-SPEED-BLOCKS
    de_speed = base_speeds["germany"]
    de_reordered_blocks = [
        block.model_copy(update={"lanes": list(reversed(block.lanes))})
        if block.vehicle_speed_class == "car"
        else block
        for block in de_speed.blocks
    ]
    speeds_reorder = dict(base_speeds)
    speeds_reorder["germany"] = de_speed.model_copy(update={"blocks": de_reordered_blocks})
    c_reorder = ValidationCollector()
    validate_core_realism_invariants(
        countries, speeds_reorder, bl_countries, bl_speeds, bl_locales, c_reorder
    )
    assert "ETS2R-INV-SPEED-BLOCKS" in _issue_codes(c_reorder.build_report("reorder", "workshop"))

    # 2. Spurious uncommon=True where baseline has uncommon=None -> ETS2R-INV-SPEED-BLOCKS
    de_uncommon_blocks = [
        block.model_copy(
            update={
                "lanes": [block.lanes[0].model_copy(update={"uncommon": True}), *block.lanes[1:]]
            }
        )
        if block.vehicle_speed_class == "car"
        else block
        for block in de_speed.blocks
    ]
    speeds_uncommon = dict(base_speeds)
    speeds_uncommon["germany"] = de_speed.model_copy(update={"blocks": de_uncommon_blocks})
    c_uncommon = ValidationCollector()
    validate_core_realism_invariants(
        countries, speeds_uncommon, bl_countries, bl_speeds, bl_locales, c_uncommon
    )
    assert "ETS2R-INV-SPEED-BLOCKS" in _issue_codes(c_uncommon.build_report("uncommon", "workshop"))

    # 3. max_limit removed on Iceland truck block -> ETS2R-INV-SPEED-BLOCKS + ETS2R-INV-ICELAND
    is_speed = base_speeds["iceland"]
    is_missing_max_blocks = [
        block.model_copy(
            update={"lanes": [lane.model_copy(update={"max_limit": None}) for lane in block.lanes]}
        )
        if block.vehicle_speed_class == "truck"
        else block
        for block in is_speed.blocks
    ]
    speeds_is = dict(base_speeds)
    speeds_is["iceland"] = is_speed.model_copy(update={"blocks": is_missing_max_blocks})
    c_is = ValidationCollector()
    validate_core_realism_invariants(
        countries, speeds_is, bl_countries, bl_speeds, bl_locales, c_is
    )
    is_codes = _issue_codes(c_is.build_report("iceland_max", "workshop"))
    assert "ETS2R-INV-SPEED-BLOCKS" in is_codes
    assert "ETS2R-INV-ICELAND" in is_codes


# ---------------------------------------------------------------------------
# D-12: Totem Locale Sync & 460-Board Integrity Invariants
# ---------------------------------------------------------------------------


def _load_totems_from_workshop(
    workshop_dir: pathlib.Path,
) -> tuple[dict[str, SignBoardTemplate], dict[str, list[LocalizationEntry]]]:
    board_dir = workshop_dir / "universal" / "def" / "sign" / "board"
    boards = {p.stem: parse_sign_board(p.read_bytes()) for p in sorted(board_dir.glob("*.sii"))}
    locale_root = workshop_dir / "universal" / "locale"
    locales = {
        p.parent.name: parse_localization_db(p.read_bytes())
        for p in sorted(locale_root.glob("*/local_module.ets2r_fuel.sii"))
    }
    return boards, locales


def test_d12_locale_sync_fault_injections(
    session_core_editions: dict[str, BuiltEditionPaths],
    session_baselines: SessionBaselines,
    tmp_path: pathlib.Path,
) -> None:
    bl_fuel_boards = session_baselines.fuel_boards
    bl_locales = session_baselines.locales

    # 1. Missing 1 of 43 active locales -> ETS2R-INV-LOCALE-SYNC
    ws_miss = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_miss_loc")
    (ws_miss / "universal" / "locale" / "de_de" / "local_module.ets2r_fuel.sii").unlink()
    r_miss = validate_workshop_package(ws_miss, baseline_dir=BASELINE_DIR)
    assert r_miss.ok is False
    assert "ETS2R-INV-LOCALE-SYNC" in _issue_codes(r_miss)

    # 2. Stray deprecated fr_qc locale -> ETS2R-INV-LOCALE-SYNC
    ws_frqc = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_fr_qc")
    fr_qc_dir = ws_frqc / "universal" / "locale" / "fr_qc"
    fr_qc_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(
        ws_frqc / "universal" / "locale" / "fr_ca" / "local_module.ets2r_fuel.sii",
        fr_qc_dir / "local_module.ets2r_fuel.sii",
    )
    r_frqc = validate_workshop_package(ws_frqc, baseline_dir=BASELINE_DIR)
    assert r_frqc.ok is False
    assert "ETS2R-INV-LOCALE-SYNC" in _issue_codes(r_frqc)

    # 3. Mismatched val[] in a single locale -> ETS2R-INV-LOCALE-SYNC
    ws_drift = clone_workshop(
        session_core_editions["summer"].workshop_dir, tmp_path / "ws_loc_drift"
    )
    fr_loc = ws_drift / "universal" / "locale" / "fr_fr" / "local_module.ets2r_fuel.sii"
    fr_loc.write_bytes(fr_loc.read_bytes().replace(b'val[]: "1', b'val[]: "9', 1))
    r_drift = validate_workshop_package(ws_drift, baseline_dir=BASELINE_DIR)
    assert r_drift.ok is False
    assert "ETS2R-INV-LOCALE-SYNC" in _issue_codes(r_drift)

    # 4. Direct auditor checks: duplicate key, bad key name, comma decimal, currency symbol
    boards, base_locales = _load_totems_from_workshop(session_core_editions["summer"].workshop_dir)

    for bad_entry in (
        LocalizationEntry(key=base_locales["en_gb"][0].key, val=base_locales["en_gb"][0].val),
        LocalizationEntry(key="fp_de_diesel_missing_suffix", val="1.79"),
        LocalizationEntry(key="fp_de_extra_ets2r", val="1,78"),
        LocalizationEntry(key="fp_de_extra_ets2r", val="1.78€"),
    ):
        mut_locales = {lang: [*entries, bad_entry] for lang, entries in base_locales.items()}
        col = ValidationCollector()
        validate_totem_invariants(boards, mut_locales, bl_fuel_boards, bl_locales, col)
        rep = col.build_report("bad_locale_entry", "workshop")
        assert rep.ok is False
        assert "ETS2R-INV-LOCALE-SYNC" in _issue_codes(rep), bad_entry


def test_d12_totem_boards_fault_injections(
    session_core_editions: dict[str, BuiltEditionPaths],
    session_baselines: SessionBaselines,
    tmp_path: pathlib.Path,
) -> None:
    bl_fuel_boards = session_baselines.fuel_boards
    bl_locales = session_baselines.locales

    # 1. Dangling token in def/sign/board/gas_de_big_diesel.sii -> ETS2R-INV-TOTEM-BOARDS
    ws_dang = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_dangling")
    de_big = ws_dang / "universal" / "def" / "sign" / "board" / "gas_de_big_diesel.sii"
    de_big.write_bytes(
        de_big.read_bytes().replace(b"@@fp_de_diesel_ets2r@@", b"@@fp_xx_missing_ets2r@@")
    )
    r_dang = validate_workshop_package(ws_dang, baseline_dir=BASELINE_DIR)
    assert r_dang.ok is False
    assert "ETS2R-INV-TOTEM-BOARDS" in _issue_codes(r_dang)

    # 2. Orphan unused key in local_module.ets2r_fuel.sii -> ETS2R-INV-TOTEM-BOARDS
    boards, base_locales = _load_totems_from_workshop(session_core_editions["summer"].workshop_dir)
    orphan_entry = LocalizationEntry(key="fp_zz_unused_ets2r", val="1.99")
    orphan_locales = {
        lang: sorted([*entries, orphan_entry], key=lambda e: e.key)
        for lang, entries in base_locales.items()
    }
    col_orphan = ValidationCollector()
    validate_totem_invariants(boards, orphan_locales, bl_fuel_boards, bl_locales, col_orphan)
    assert "ETS2R-INV-TOTEM-BOARDS" in _issue_codes(
        col_orphan.build_report("orphan_token", "workshop")
    )

    # 3. Emitted gas_empty.sii and emitted highway sign fi_oulu_95.sii -> ETS2R-INV-TOTEM-BOARDS
    ws_empty = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_empty")
    sample_raw = (
        ws_empty / "universal" / "def" / "sign" / "board" / "gas_de_big_diesel.sii"
    ).read_bytes()
    (ws_empty / "universal" / "def" / "sign" / "board" / "gas_empty.sii").write_bytes(sample_raw)
    r_empty = validate_workshop_package(ws_empty, baseline_dir=BASELINE_DIR)
    assert r_empty.ok is False
    assert "ETS2R-INV-TOTEM-BOARDS" in _issue_codes(r_empty)

    ws_hw = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_highway")
    (ws_hw / "universal" / "def" / "sign" / "board" / "fi_oulu_95.sii").write_bytes(sample_raw)
    r_hw = validate_workshop_package(ws_hw, baseline_dir=BASELINE_DIR)
    assert r_hw.ok is False
    assert "ETS2R-INV-TOTEM-BOARDS" in _issue_codes(r_hw)

    # 4. Mutated visual/geometry attributes (font_color, font_face, coords_r, width)
    ws_attr = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_attr")
    board_file = ws_attr / "universal" / "def" / "sign" / "board" / "gas_de_big_diesel.sii"
    orig_board_raw = board_file.read_bytes()
    for target_bytes, repl_bytes in (
        (b"font_color: 200", b"font_color: 16777215"),
        (
            b'font_face: "/font/sign/gas_roadgeek_2005_mittelschrift.font"',
            b'font_face: "/font/sign/gas_karnivore_lite.font"',
        ),
        (b"coords_r: 1.262711883", b"coords_r: 2.5"),
        (b"width: 1.5", b"width: 2.0"),
    ):
        assert target_bytes in orig_board_raw, f"Expected {target_bytes!r} in gas_de_big_diesel.sii"
        board_file.write_bytes(orig_board_raw.replace(target_bytes, repl_bytes, 1))
        r_attr = validate_workshop_package(ws_attr, baseline_dir=BASELINE_DIR)
        assert r_attr.ok is False
        assert "ETS2R-INV-TOTEM-BOARDS" in _issue_codes(r_attr), target_bytes
    board_file.write_bytes(orig_board_raw)

    # 5. Swapped D-09 gas_is_yokull_95 token -> ETS2R-INV-TOTEM-BOARDS
    ws_swap = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_swap")
    yokull = ws_swap / "universal" / "def" / "sign" / "board" / "gas_is_yokull_95.sii"
    yokull.write_bytes(
        yokull.read_bytes().replace(b"@@fp_is_petrol_95_ets2r@@", b"@@fp_is_diesel_ets2r@@")
    )
    r_swap = validate_workshop_package(ws_swap, baseline_dir=BASELINE_DIR)
    assert r_swap.ok is False
    assert "ETS2R-INV-TOTEM-BOARDS" in _issue_codes(r_swap)

    # 6. Local ZIP board corruption triggers ETS2R-INV-TOTEM-BOARDS
    bad_zip = tmp_path / "bad_totem.zip"
    with (
        zipfile.ZipFile(session_core_editions["summer"].local_zip_path, "r") as zin,
        zipfile.ZipFile(bad_zip, "w", compression=zipfile.ZIP_DEFLATED) as zout,
    ):
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "def/sign/board/gas_is_yokull_95.sii":
                data = data.replace(b"@@fp_is_petrol_95_ets2r@@", b"@@fp_is_diesel_ets2r@@")
            zout.writestr(info, data)
    r_zip = validate_local_zip(bad_zip, baseline_dir=BASELINE_DIR)
    assert r_zip.ok is False
    assert "ETS2R-INV-TOTEM-BOARDS" in _issue_codes(r_zip)

    # 7. Non-<sup> 7-segment board (gas_de_enz_diesel) referencing a token whose value contains
    # <sup> markup -> ETS2R-INV-TOTEM-BOARDS (MD-04)
    ws_sup = clone_workshop(session_core_editions["summer"].workshop_dir, tmp_path / "ws_7seg_sup")
    de_enz = ws_sup / "universal" / "def" / "sign" / "board" / "gas_de_enz_diesel.sii"
    de_enz.write_bytes(
        de_enz.read_bytes().replace(b"@@fp_de_diesel_3_ets2r@@", b"@@fp_de_diesel_ets2r@@")
    )
    r_sup = validate_workshop_package(ws_sup, baseline_dir=BASELINE_DIR)
    assert r_sup.ok is False
    assert any(
        issue.code == "ETS2R-INV-TOTEM-BOARDS" and "<sup>" in issue.detail for issue in r_sup.issues
    )


def test_promods_locale_modules_consistency_allows_v4_and_rejects_unsorted_or_dup(
    session_baselines: SessionBaselines,
) -> None:
    expected = frozenset(session_baselines.locales.active_locales)

    ok_entries = [
        LocalizationEntry(key="custom_station", val="STATION"),
        LocalizationEntry(key="fp_de_diesel_v4", val="164.<sup>1</sup>"),
    ]
    ok_collector = ValidationCollector()
    validate_promods_locale_modules_consistency(
        {"pm_fuel": {lang: ok_entries for lang in sorted(expected)}},
        ok_collector,
        expected_locales=expected,
    )
    assert ok_collector.items == []

    # Unsorted & duplicate keys rejected
    bad_entries = [
        LocalizationEntry(key="fp_z", val="1.00"),
        LocalizationEntry(key="fp_a", val="1.00"),
        LocalizationEntry(key="fp_a", val="2.00"),
    ]
    bad_collector = ValidationCollector()
    validate_promods_locale_modules_consistency(
        {"pm_fuel": {lang: bad_entries for lang in sorted(expected)}},
        bad_collector,
        expected_locales=expected,
    )
    assert any(i.code == "ETS2R-INV-LOCALE-SYNC" for i in bad_collector.items)


def test_promods_realism_and_combo_invariants_direct(
    session_core_editions: dict[str, BuiltEditionPaths],
    session_baselines: SessionBaselines,
) -> None:
    bl_countries = session_baselines.countries
    bl_speeds = session_baselines.speeds
    bl_locales = session_baselines.locales
    countries, speeds = _load_models_from_workshop(session_core_editions["summer"].workshop_dir)

    # ProMods UK must have scotland & wales
    uk_pm = countries["uk"].model_copy(update={"regions": ["scotland", "wales"]})
    armenia_bad = countries["albania"].model_copy(
        update={
            "unit_name": "country.data.armenia",
            "country_id": 47,
            "name": "Armenia",
            "leftside_traffic": True,
        }
    )
    pm_countries = {**countries, "uk": uk_pm, "armenia": armenia_bad}
    pm_collector = ValidationCollector()
    validate_promods_realism_invariants(
        pm_countries,
        speeds,
        bl_countries,
        bl_speeds,
        bl_locales,
        pm_collector,
    )
    assert any(i.code == "ETS2R-INV-LEFTSIDE" for i in pm_collector.items)

    # Combo invariants pass cleanly with non-decreasing axles and valid TZ tokens
    combo_collector = ValidationCollector()
    validate_combo_invariants(
        {"uk": uk_pm},
        {"uk": speeds["uk"]},
        bl_locales,
        combo_collector,
    )
    assert combo_collector.items == []


def test_md03_combo_invariants_reject_dangling_board_tokens_without_locales_and_7seg_sup(
    session_baselines: SessionBaselines,
) -> None:
    """MD-03 regression: dangling board token without fuel_locales & 7-seg <sup> font check."""
    bl_locales = session_baselines.locales
    dangling_board = parse_sign_board(
        b"SiiNunit\n{\n"
        b"sign_board_template : _nameless.100.a\n{\n"
        b'\tboard_name: "custom_board"\n'
        b"\twidth: 1.5\n\theight: 0.6\n"
        b'\tmodel_name: ""\n\titems: 1\n\titems[0]: _nameless.200.slot0\n'
        b"}\n"
        b"sign_template_text : _nameless.200.slot0\n{\n"
        b'\tfont_face: "/font/sign/gas_segment_7_standard.font"\n'
        b'\ttext: "@@fp_xx_missing_ets2r@@"\n'
        b"}\n}\n"
    )

    # 1. Missing fuel_locales -> dangling token MUST fail
    col_missing = ValidationCollector()
    validate_combo_invariants(
        {},
        {},
        bl_locales,
        col_missing,
        sign_boards={"custom_board": dangling_board},
        fuel_locales={},
    )
    assert any(i.code == "ETS2R-INV-TOTEM-BOARDS" for i in col_missing.items)

    # 2. 7-segment non-sup font referencing a <sup> token -> MUST fail
    sup_locales = {
        lang: [LocalizationEntry(key="fp_xx_missing_ets2r", val="1.59<sup>9</sup>")]
        for lang in bl_locales.active_locales
    }
    col_sup = ValidationCollector()
    validate_combo_invariants(
        {},
        {},
        bl_locales,
        col_sup,
        sign_boards={"custom_board": dangling_board},
        fuel_locales=sup_locales,
    )
    assert any(
        i.code == "ETS2R-INV-TOTEM-BOARDS" and "non-<sup>" in i.detail for i in col_sup.items
    )


# ---------------------------------------------------------------------------
# Phase 11 (PATCH-02 / PATCH-04): Baseline-driven parity, version-neutral
# diagnostics, public EXPECTED_CORE_COUNTRY_SLUGS export, and Iceland floor
# ---------------------------------------------------------------------------


def _country_model_from_baseline(base: BaselineCountry) -> CountryDataModel:
    return CountryDataModel(
        unit_name=base.unit_name,
        country_id=base.country_id,
        name=base.name,
        name_localized=base.name_localized,
        country_code=base.country_code,
        iso_country_code=base.iso_country_code,
        iso_country_code_quoted=base.iso_country_code_quoted,
        pos=base.pos,
        fuel_price=base.fuel_price,
        lights_mandatory=base.lights_mandatory,
        driving_tired_offence=base.driving_tired_offence,
        imperial_units=base.imperial_units,
        leftside_traffic=base.leftside_traffic,
        trailer_standalone=base.trailer_standalone,
        time_zone=base.time_zone,
        time_zone_name=base.time_zone_name,
        secondary_time_zone_area=list(base.secondary_time_zone_area),
        secondary_time_zone=list(base.secondary_time_zone),
        secondary_time_zone_name=list(base.secondary_time_zone_name),
        mass_limit_per_axle_count=list(base.mass_limit_per_axle_count),
        regions=list(base.regions),
        region_areas=list(base.region_areas),
        extra_attributes={k: list(v) for k, v in base.extra_attributes.items()},
    )


def _speed_file_from_baseline(base: BaselineSpeedLimit) -> SpeedLimitsFile:
    return SpeedLimitsFile(blocks=list(base.blocks))


def test_expected_core_country_slugs_public_reexport_and_parity() -> None:
    """D-06 / PATCH-02: ets2_realism.validate publicly re-exports EXPECTED_CORE_COUNTRY_SLUGS."""
    import ets2_realism.validate as validate_pkg
    import ets2_realism.validate.workshop as workshop_mod

    assert "EXPECTED_CORE_COUNTRY_SLUGS" in validate_pkg.__all__
    exported: object = getattr(validate_pkg, "EXPECTED_CORE_COUNTRY_SLUGS", None)
    assert exported is workshop_mod.EXPECTED_CORE_COUNTRY_SLUGS
    assert isinstance(exported, frozenset)
    assert "uk" in exported


def test_baseline_driven_leftside_and_imperial_parity_supports_ireland_and_rejects_mismatches(
    session_baselines: SessionBaselines,
) -> None:
    """D-11 / PATCH-04: leftside_traffic & imperial_units follow BaselineCountry metadata."""
    by_slug = {c.slug: c for c in session_baselines.countries.countries}
    spd_by_slug = {s.slug: s for s in session_baselines.speeds.speed_limits}

    uk_base = by_slug["uk"]
    albania_base = by_slug["albania"]
    assert uk_base.leftside_traffic is True
    assert uk_base.imperial_units is True
    assert albania_base.leftside_traffic is None
    assert albania_base.imperial_units is None

    ireland_base = BaselineCountry(
        slug="ireland",
        vfs_path="def/country/ireland.sui",
        include_path="country/ireland.sui",
        unit_name="country.data.ireland",
        country_id=99,
        name="Ireland",
        name_localized="@@ireland@@",
        country_code="IRL",
        iso_country_code="irl",
        iso_country_code_quoted=False,
        pos=(-46000.0, 0.0, -18000.0),
        fuel_price=1.75,
        lights_mandatory=False,
        driving_tired_offence=True,
        imperial_units=False,
        leftside_traffic=True,
        trailer_standalone=True,
        time_zone=60,
        time_zone_name="@@tz_bst@@",
        mass_limit_per_axle_count=[18000, 26000, 36000, 40000, 46000],
    )
    ireland_spd_base = spd_by_slug["uk"].model_copy(
        update={
            "slug": "ireland",
            "vfs_path": "def/country/ireland/speed_limits.sii",
        }
    )

    mini_countries_bl = CountriesBaseline(countries=[albania_base, ireland_base, uk_base])
    mini_speeds_bl = SpeedLimitsBaseline(
        speed_limits=[spd_by_slug["albania"], ireland_spd_base, spd_by_slug["uk"]]
    )
    base_models = {c.slug: _country_model_from_baseline(c) for c in mini_countries_bl.countries}
    base_speeds = {s.slug: _speed_file_from_baseline(s) for s in mini_speeds_bl.speed_limits}

    # Positive: synthetic Ireland (leftside_traffic=True, imperial_units=False) + UK + Albania pass.
    ok_col = ValidationCollector()
    validate_core_realism_invariants(
        base_models,
        base_speeds,
        mini_countries_bl,
        mini_speeds_bl,
        session_baselines.locales,
        ok_col,
    )
    assert ok_col.items == [], ok_col.items

    # Negative: every True/False/None parity mismatch must emit its exact invariant code.
    mutations: tuple[tuple[str, dict[str, bool | None], str], ...] = (
        ("ireland", {"leftside_traffic": False}, "ETS2R-INV-LEFTSIDE"),
        ("ireland", {"leftside_traffic": None}, "ETS2R-INV-LEFTSIDE"),
        ("ireland", {"imperial_units": True}, "ETS2R-INV-IDENTITY"),
        ("ireland", {"imperial_units": None}, "ETS2R-INV-IDENTITY"),
        ("albania", {"leftside_traffic": True}, "ETS2R-INV-LEFTSIDE"),
        ("albania", {"leftside_traffic": False}, "ETS2R-INV-LEFTSIDE"),
        ("albania", {"imperial_units": False}, "ETS2R-INV-IDENTITY"),
        ("uk", {"imperial_units": False}, "ETS2R-INV-IDENTITY"),
        ("uk", {"leftside_traffic": None}, "ETS2R-INV-LEFTSIDE"),
    )
    for target_slug, update_fields, expected_code in mutations:
        mut_models = dict(base_models)
        mut_models[target_slug] = base_models[target_slug].model_copy(update=update_fields)
        col = ValidationCollector()
        validate_core_realism_invariants(
            mut_models,
            base_speeds,
            mini_countries_bl,
            mini_speeds_bl,
            session_baselines.locales,
            col,
        )
        codes = {issue.code for issue in col.items}
        assert expected_code in codes, (
            f"Expected {expected_code} for {target_slug} {update_fields}, got {col.items}"
        )


def test_version_neutral_invariant_diagnostics_core_and_promods(
    session_baselines: SessionBaselines,
) -> None:
    """D-11 / PATCH-04: invariant diagnostic strings are version-neutral with zero '1.62' copy."""
    by_slug = {c.slug: c for c in session_baselines.countries.countries}
    spd_by_slug = {s.slug: s for s in session_baselines.speeds.speed_limits}

    selected = ("germany", "russia", "spain")
    mini_countries_bl = CountriesBaseline(countries=[by_slug[s] for s in selected])
    mini_speeds_bl = SpeedLimitsBaseline(speed_limits=[spd_by_slug[s] for s in selected])

    models = {s: _country_model_from_baseline(by_slug[s]) for s in selected}
    speeds = {s: _speed_file_from_baseline(spd_by_slug[s]) for s in selected}

    # Trigger ETS2R-INV-REGIONS, ETS2R-INV-SECONDARY-TZ, and ETS2R-INV-TZ-TOKEN in Core.
    models["spain"] = models["spain"].model_copy(update={"regions": [], "region_areas": []})
    models["russia"] = models["russia"].model_copy(
        update={
            "secondary_time_zone": [],
            "secondary_time_zone_name": [],
            "secondary_time_zone_area": [],
        }
    )
    models["germany"] = models["germany"].model_copy(update={"time_zone_name": "@@tz_cet@@"})

    core_col = ValidationCollector()
    validate_core_realism_invariants(
        models,
        speeds,
        mini_countries_bl,
        mini_speeds_bl,
        session_baselines.locales,
        core_col,
    )
    by_code = {issue.code: issue.detail for issue in core_col.items}
    assert "ETS2R-INV-REGIONS" in by_code
    assert "from baseline" in by_code["ETS2R-INV-REGIONS"]
    assert "1.62" not in by_code["ETS2R-INV-REGIONS"]

    assert "ETS2R-INV-SECONDARY-TZ" in by_code
    assert "from baseline" in by_code["ETS2R-INV-SECONDARY-TZ"]
    assert "1.62" not in by_code["ETS2R-INV-SECONDARY-TZ"]

    assert "ETS2R-INV-TZ-TOKEN" in by_code
    assert "baseline locales.json whitelist" in by_code["ETS2R-INV-TZ-TOKEN"]
    assert "1.62" not in by_code["ETS2R-INV-TZ-TOKEN"]

    # Trigger ETS2R-INV-TZ-TOKEN via _check_tz_tokens_and_monotonic_axles() (ProMods/Combo path).
    combo_col = ValidationCollector()
    validate_combo_invariants(
        {"germany": models["germany"]},
        {"germany": speeds["germany"]},
        session_baselines.locales,
        combo_col,
    )
    combo_tz = [i for i in combo_col.items if i.code == "ETS2R-INV-TZ-TOKEN"]
    assert combo_tz, combo_col.items
    assert "baseline locales.json whitelist" in combo_tz[0].detail
    assert "1.62" not in combo_tz[0].detail


def test_iceland_axle_non_downgrade_floor_core_and_promods(
    session_baselines: SessionBaselines,
) -> None:
    """D-11 / PATCH-04: ETS2R-INV-ICELAND enforces a non-downgrade 5-axle 60t floor."""
    by_slug = {c.slug: c for c in session_baselines.countries.countries}
    spd_by_slug = {s.slug: s for s in session_baselines.speeds.speed_limits}

    iceland_base = by_slug["iceland"]
    uk_base = by_slug["uk"]
    iceland_spd_base = spd_by_slug["iceland"]
    uk_spd_base = spd_by_slug["uk"]

    iceland_spd_80 = SpeedLimitsFile(
        blocks=[
            block.model_copy(
                update={
                    "lanes": [
                        lane.model_copy(update={"limit": 80, "max_limit": 80})
                        for lane in block.lanes
                    ]
                }
            )
            if block.vehicle_speed_class == "truck"
            else block
            for block in iceland_spd_base.blocks
        ]
    )
    uk_spd = _speed_file_from_baseline(uk_spd_base)
    uk_pm_model = _country_model_from_baseline(uk_base).model_copy(
        update={"regions": ["scotland", "wales"]}
    )

    def _run_core(cand_axles: list[int], base_axles: list[int]) -> set[str]:
        bl_is = iceland_base.model_copy(update={"mass_limit_per_axle_count": base_axles})
        cand_is = _country_model_from_baseline(bl_is).model_copy(
            update={"mass_limit_per_axle_count": cand_axles}
        )
        col = ValidationCollector()
        validate_core_realism_invariants(
            {"iceland": cand_is},
            {"iceland": iceland_spd_80},
            CountriesBaseline(countries=[bl_is]),
            SpeedLimitsBaseline(speed_limits=[iceland_spd_base]),
            session_baselines.locales,
            col,
        )
        return {issue.code for issue in col.items}

    def _run_promods(cand_axles: list[int], base_axles: list[int]) -> set[str]:
        bl_is = iceland_base.model_copy(update={"mass_limit_per_axle_count": base_axles})
        cand_is = _country_model_from_baseline(bl_is).model_copy(
            update={"mass_limit_per_axle_count": cand_axles}
        )
        col = ValidationCollector()
        validate_promods_realism_invariants(
            {"iceland": cand_is, "uk": uk_pm_model},
            {"iceland": iceland_spd_80, "uk": uk_spd},
            CountriesBaseline(countries=[bl_is, uk_base]),
            SpeedLimitsBaseline(speed_limits=[iceland_spd_base, uk_spd_base]),
            session_baselines.locales,
            col,
        )
        return {issue.code for issue in col.items}

    floor_60t = [18000, 29000, 38000, 46000, 60000]
    upgrade_62t = [18000, 29000, 38000, 46000, 62000]
    upgrade_68t = [18000, 29000, 38000, 46000, 60000, 68000]

    # Positive: exact 60t floor, 5-axle 62t upgrade, and 6-axle 68t upgrade pass in Core & ProMods.
    for cand_axles, base_axles in (
        (floor_60t, floor_60t),
        (upgrade_62t, upgrade_62t),
        (upgrade_62t, floor_60t),
        (upgrade_68t, upgrade_68t),
        (upgrade_68t, floor_60t),
    ):
        assert _run_core(cand_axles, base_axles) == set(), (cand_axles, base_axles)
        assert _run_promods(cand_axles, base_axles) == set(), (cand_axles, base_axles)

    # Negative downgrades: 4-axle 40t, 5-axle 58t, and mid-index downgrade all fail with
    # ETS2R-INV-ICELAND (and ETS2R-INV-AXLE) in both Core and ProMods.
    for bad_axles in (
        [18000, 26000, 36000, 40000],
        [18000, 29000, 38000, 46000, 58000],
        [18000, 28000, 38000, 46000, 60000],
    ):
        core_codes = _run_core(bad_axles, floor_60t)
        pm_codes = _run_promods(bad_axles, floor_60t)
        assert {"ETS2R-INV-ICELAND", "ETS2R-INV-AXLE"} <= core_codes, (bad_axles, core_codes)
        assert {"ETS2R-INV-ICELAND", "ETS2R-INV-AXLE"} <= pm_codes, (bad_axles, pm_codes)

    # Non-monotonic 6-axle array above the 5-axle floor must still fail ETS2R-INV-AXLE.
    non_monotonic = [18000, 29000, 38000, 46000, 62000, 60000]
    assert _run_core(non_monotonic, floor_60t) == {"ETS2R-INV-AXLE"}
    assert _run_promods(non_monotonic, floor_60t) == {"ETS2R-INV-AXLE"}
