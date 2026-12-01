"""Red-first tests for SII/SUI structural lexer and surgical span-preserving editor."""

from __future__ import annotations

import struct

import pytest

import ets2_realism.sii.document as doc_mod
import ets2_realism.sii.hygiene as hygiene_mod
from ets2_realism.sii.document import (
    SiiAttributeSpan,
    SiiDocument,
    SiiIncludeSpan,
    SiiUnitBlock,
)
from ets2_realism.sii.hygiene import SiiEncodingError
from ets2_realism.sii.lexer import SiiScanResult, SiiSpan, parse_sii_float, scan_sii_structure


def test_parse_sii_float_decimal_and_ieee754_hex() -> None:
    assert parse_sii_float("2.244") == pytest.approx(2.244)
    assert parse_sii_float(" -15.5 ") == pytest.approx(-15.5)
    assert parse_sii_float("&3f800000") == pytest.approx(1.0)
    assert parse_sii_float("&BF800000") == pytest.approx(-1.0)
    assert parse_sii_float("&42a00000") == pytest.approx(80.0)
    assert parse_sii_float("&c2a00000") == pytest.approx(-80.0)

    expected_pi = struct.unpack(">f", bytes.fromhex("40490f5a"))[0]
    assert parse_sii_float("&40490f5a") == pytest.approx(expected_pi)

    for invalid in ("", "nil", "&123", "&zzzzzzzz", "not_a_float"):
        with pytest.raises(ValueError):
            parse_sii_float(invalid)


def test_scan_sii_structure_handles_comments_strings_includes_and_arrays() -> None:
    sample = (
        "SiiNunit\n"
        "{\n"
        "/* Multi-line comment\n"
        ' * brace { } # ignore @include "fake.sui"\n'
        " */\n"
        '@include "country/first.sui"\n'
        "country_data : country.data.estonia // header comment\n"
        "{\n"
        "\tcountry_id: 22\n"
        '\tname: "Eesti # not comment // nope"  # keep this comment\n'
        "\titems: 2\n"
        "\titems[0]: .first\n"
        "\titems[1]: .second\n"
        "\tmass_limit_per_axle_count[]: 18000\t# 2-axle\n"
        "\tmass_limit_per_axle_count[]: 26000\n"
        "}\n"
        "}\n"
    )
    scan = scan_sii_structure(sample, require_siinunit=True)
    assert scan.has_siinunit is True
    assert list(scan.diagnostics) == []
    assert len(scan.includes) == 1
    assert scan.includes[0].path == "country/first.sui"
    assert scan.includes[0].is_column_zero is True
    assert isinstance(scan.includes[0].span, SiiSpan)

    assert len(scan.units) == 1
    unit = scan.units[0]
    assert unit.class_name == "country_data"
    assert unit.unit_name == "country.data.estonia"
    assert unit.indent == "\t"

    name_attr = next(a for a in unit.attributes if a.key == "name")
    assert name_attr.raw_value == '"Eesti # not comment // nope"'
    assert name_attr.inline_comment == "# keep this comment"

    items_scalar = next(a for a in unit.attributes if a.key == "items" and a.index is None)
    assert items_scalar.raw_value == "2"
    indexed = [a for a in unit.attributes if a.key == "items" and a.index is not None]
    assert [(a.index, a.raw_value) for a in indexed] == [(0, ".first"), (1, ".second")]

    axles = [a for a in unit.attributes if a.key == "mass_limit_per_axle_count" and a.is_append]
    assert [a.raw_value for a in axles] == ["18000", "26000"]


def test_document_preserves_untouched_bytes_and_normalizes_bom_crlf() -> None:
    clean_bytes = (
        b"country_data : country.data.isl\n"
        b"{\n"
        b"\tcountry_id: 26\n"
        b"\tiso_country_code: isl\n"
        b"\t\n"
        b"\tfuel_price: 2.307\t\t# ISK converted\n"
        b"}\n"
    )
    doc = SiiDocument.parse(clean_bytes)
    assert isinstance(doc.units[0], SiiUnitBlock)
    assert isinstance(doc.units[0].attributes[0], SiiAttributeSpan)
    assert doc.to_bytes() == clean_bytes

    bom_crlf = b"\xef\xbb\xbf" + clean_bytes.replace(b"\n", b"\r\n")
    doc_bom = SiiDocument.parse(bom_crlf)
    pass1 = doc_bom.to_bytes()
    assert pass1 == clean_bytes
    assert SiiDocument.parse(pass1).to_bytes() == pass1


def test_document_surgical_scalar_update_and_absent_key_insertion_before_brace_and_include() -> (
    None
):
    base = (
        "country_data : country.data.germany\n"
        "{\n"
        "    country_id: 2\n"
        '    name: "Deutschland" // localized separately\n'
        "    fuel_price: 2.244\t# base price\n"
        "    time_zone: 60 /* CET */\n"
        "}\n"
    )
    doc = SiiDocument.parse(base)
    unit = doc.units[0]
    doc.set_scalar(unit, "fuel_price", "2.099")
    doc.set_scalar(unit, "lights_mandatory", "false")
    doc.set_scalar(unit, "driving_tired_offence", "true")

    rendered = doc.render()
    expected = (
        "country_data : country.data.germany\n"
        "{\n"
        "    country_id: 2\n"
        '    name: "Deutschland" // localized separately\n'
        "    fuel_price: 2.099\t# base price\n"
        "    time_zone: 60 /* CET */\n"
        "    lights_mandatory: false\n"
        "    driving_tired_offence: true\n"
        "}\n"
    )
    assert rendered == expected

    # Trailing @include inside unit block: insert BEFORE trailing @include, keep col-0 @include.
    with_vtd = (
        "country_data : country.data.germany\n"
        "{\n"
        "\tcountry_id: 2\n"
        "\tfuel_price: 2.244\n"
        '@include "_vtd/germany.sui"\n'
        "}\n"
    )
    doc_vtd = SiiDocument.parse(with_vtd)
    assert len(doc_vtd.includes) == 1
    assert isinstance(doc_vtd.includes[0], SiiIncludeSpan)
    doc_vtd.set_scalar(doc_vtd.units[0], "lights_mandatory", "false")
    assert doc_vtd.render() == (
        "country_data : country.data.germany\n"
        "{\n"
        "\tcountry_id: 2\n"
        "\tfuel_price: 2.244\n"
        "\tlights_mandatory: false\n"
        '@include "_vtd/germany.sui"\n'
        "}\n"
    )


def test_document_replace_array_append_handles_expansion_shrink_and_absence() -> None:
    text = (
        "country_data : country.data.iceland\n"
        "{\n"
        "\tcountry_id: 26\n"
        "\t# axle weights\n"
        "\tmass_limit_per_axle_count[]: 18000\t# 2-axle vehicle\n"
        "\tmass_limit_per_axle_count[]: 26000\n"
        "\tmass_limit_per_axle_count[]: 36000\n"
        "\tmass_limit_per_axle_count[]: 40000\n"
        "\n"
        "\tregions[]: highland\n"
        "}\n"
    )
    doc = SiiDocument.parse(text)
    doc.replace_array_append(
        doc.units[0],
        "mass_limit_per_axle_count",
        ["18000", "26000", "36000", "40000", "60000"],
    )
    expanded = doc.render()
    assert expanded == (
        "country_data : country.data.iceland\n"
        "{\n"
        "\tcountry_id: 26\n"
        "\t# axle weights\n"
        "\tmass_limit_per_axle_count[]: 18000\t# 2-axle vehicle\n"
        "\tmass_limit_per_axle_count[]: 26000\n"
        "\tmass_limit_per_axle_count[]: 36000\n"
        "\tmass_limit_per_axle_count[]: 40000\n"
        "\tmass_limit_per_axle_count[]: 60000\n"
        "\n"
        "\tregions[]: highland\n"
        "}\n"
    )

    doc2 = SiiDocument.parse(expanded)
    doc2.replace_array_append(doc2.units[0], "mass_limit_per_axle_count", ["18000", "25000"])
    assert doc2.render() == (
        "country_data : country.data.iceland\n"
        "{\n"
        "\tcountry_id: 26\n"
        "\t# axle weights\n"
        "\tmass_limit_per_axle_count[]: 18000\t# 2-axle vehicle\n"
        "\tmass_limit_per_axle_count[]: 25000\n"
        "\n"
        "\tregions[]: highland\n"
        "}\n"
    )

    # Absent array insertion
    no_array = "country_data : .empty {\n}\n"
    doc3 = SiiDocument.parse(no_array)
    doc3.replace_array_append(doc3.units[0], "regions", ["the_north"])
    assert doc3.render() == "country_data : .empty {\n\tregions[]: the_north\n}\n"


def test_document_parses_headerless_bare_attributes() -> None:
    fragment = (
        "# headerless localization fragment\n"
        'key[]: "fp_de_diesel"\n'
        'val[]: "1.959"\n'
        'key[]: "fp_cz_natural95"\n'
        'val[]: "48.10"\t# always ends with .X0\n'
    )
    doc = SiiDocument.parse(fragment)
    assert doc.has_siinunit is False
    assert doc.units == []
    keys = [a.raw_value for a in doc.get_root_attributes("key")]
    vals = [a.raw_value for a in doc.get_root_attributes("val")]
    assert keys == ['"fp_de_diesel"', '"fp_cz_natural95"']
    assert vals == ['"1.959"', '"48.10"']


def test_document_single_line_and_shared_brace_mutations_preserve_braces() -> None:
    single_line = "country_data : .a { regions[]: north }\n"
    doc = SiiDocument.parse(single_line)
    doc.replace_array_append(doc.units[0], "regions", ["north", "south"])
    expanded = doc.render()
    assert expanded == "country_data : .a { regions[]: north\n\tregions[]: south }\n"
    assert [a.raw_value for a in SiiDocument.parse(expanded).units[0].attributes] == [
        "north",
        "south",
    ]

    # Shrink from 2 down to 1 (removing attribute sharing line with '}')
    doc_shrink = SiiDocument.parse(expanded)
    doc_shrink.replace_array_append(doc_shrink.units[0], "regions", ["north"])
    assert doc_shrink.render() == "country_data : .a { regions[]: north\n}\n"

    # Remove single remaining attribute sharing line with '{' and '}'
    doc_clear = SiiDocument.parse(single_line)
    doc_clear.remove_attribute_line(doc_clear.units[0].attributes[0])
    assert doc_clear.render() == "country_data : .a {}\n"
    assert SiiDocument.parse(doc_clear.render()).diagnostics == []

    # Shared opening brace on line 1, shared closing brace on line 2
    two_line_shared = "country_data : .a { regions[]: north\n\tregions[]: south }\n"
    doc_two = SiiDocument.parse(two_line_shared)
    doc_two.replace_array_append(doc_two.units[0], "regions", [])
    assert doc_two.render() == "country_data : .a {\n}\n"

    # Fixed-array replacement when single-line brace is shared
    fixed_single = (
        "country_data : .a { mass_limit_per_axle_count: 2\n"
        "\tmass_limit_per_axle_count[0]: 18000\n"
        "\tmass_limit_per_axle_count[1]: 26000 }\n"
    )
    doc_fixed = SiiDocument.parse(fixed_single)
    doc_fixed.replace_array_append(
        doc_fixed.units[0],
        "mass_limit_per_axle_count",
        ["18000", "25000", "38000"],
    )
    rendered_fixed = doc_fixed.render()
    assert rendered_fixed == (
        "country_data : .a {\n"
        "\tmass_limit_per_axle_count[]: 18000\n"
        "\tmass_limit_per_axle_count[]: 25000\n"
        "\tmass_limit_per_axle_count[]: 38000\n"
        "}\n"
    )

    # Indented unit (inside SiiNunit) where anchor shares line with closing '}' (WR-11)
    indented_shared_close = (
        "SiiNunit\n{\n\tcountry_data : .a {\n\t\tmass_limit_per_axle_count[0]: 18000 }\n}\n"
    )
    doc_indented = SiiDocument.parse(indented_shared_close)
    doc_indented.replace_array_append(
        doc_indented.units[0],
        "mass_limit_per_axle_count",
        ["18000", "26000"],
    )
    assert doc_indented.render() == (
        "SiiNunit\n"
        "{\n"
        "\tcountry_data : .a {\n"
        "\t\tmass_limit_per_axle_count[]: 18000\n"
        "\t\tmass_limit_per_axle_count[]: 26000\n"
        "\t}\n"
        "}\n"
    )


def test_scan_sii_structure_unclosed_paren_and_eof_unit_span_clamp() -> None:
    malformed = (
        "country_data : .a {\n"
        "\tpos: (1.0, 2.0\n"
        "\tfuel_price: 1.5\n"
        "}\n"
        "country_data : .b {\n"
        "\tcountry_id: 2\n"
        "}\n"
    )
    scan = scan_sii_structure(malformed)
    assert any(d.code == "unbalanced_paren" for d in scan.diagnostics)
    assert len(scan.units) == 2
    assert scan.units[0].unit_name == ".a"
    fuel = scan.units[0].get_scalar("fuel_price")
    assert fuel is not None and fuel.raw_value == "1.5"
    assert scan.units[1].unit_name == ".b"

    same_line_unclosed = (
        "country_data : .a { pos: (1.0, 2.0 }\ncountry_data : .b { country_id: 2 }\n"
    )
    scan_sl = scan_sii_structure(same_line_unclosed)
    assert any(d.code == "unbalanced_paren" for d in scan_sl.diagnostics)
    assert len(scan_sl.units) == 2

    unclosed_eof = "country_data : .eof {\n\tpos: (1.0, 2.0"
    scan_eof = scan_sii_structure(unclosed_eof)
    codes = {d.code for d in scan_eof.diagnostics}
    assert {"unbalanced_paren", "unbalanced_brace"} <= codes
    assert len(scan_eof.units) == 1
    assert scan_eof.units[0].span.end <= len(unclosed_eof)


def test_document_duplicate_scalar_last_wins() -> None:
    text = "country_data : .dup {\n\tfuel_price: 1.1\n\tfuel_price: 2.2\n}\n"
    doc = SiiDocument.parse(text)
    scalar = doc.units[0].get_scalar("fuel_price")
    assert scalar is not None
    assert scalar.raw_value == "2.2"
    doc.set_scalar(doc.units[0], "fuel_price", "3.3")
    assert doc.render() == "country_data : .dup {\n\tfuel_price: 1.1\n\tfuel_price: 3.3\n}\n"


def test_document_input_diagnostics_zero_rescan_and_post_mutation_diagnostics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    raw_bytes = (
        b'\xef\xbb\xbfSiiNunit\r\n{\r\ncountry_data : .de {\r\n\ticon: "a/b.mat"\r\n}\r\n}\r\n'
    )
    doc = SiiDocument.parse(raw_bytes, require_siinunit=True)
    assert isinstance(doc.input_diagnostics, tuple)
    assert [(d.code, d.line, d.column) for d in doc.input_diagnostics] == [
        ("utf8_bom", 1, 1),
        ("non_lf_line_ending", 1, 1),
    ]
    assert "0xEF 0xBB 0xBF" in doc.input_diagnostics[0].message

    # Spy on both modules to ensure doc.diagnostics and doc.all_diagnostics do 0 extra scans
    scan_calls = 0
    real_scan = scan_sii_structure

    def _counting_scan(text: str, *, require_siinunit: bool = False) -> SiiScanResult:
        nonlocal scan_calls
        scan_calls += 1
        return real_scan(text, require_siinunit=require_siinunit)

    monkeypatch.setattr(doc_mod, "scan_sii_structure", _counting_scan)
    monkeypatch.setattr(hygiene_mod, "scan_sii_structure", _counting_scan)

    assert doc.diagnostics == []
    assert doc.all_diagnostics == list(doc.input_diagnostics)
    assert scan_calls == 0

    # Mutate to introduce a path_backslash error -> 1 refresh scan, 0 scans inside .diagnostics
    doc.set_scalar(doc.units[0], "icon", '"a\\b.mat"')
    assert scan_calls == 1
    assert [d.code for d in doc.diagnostics] == ["path_backslash"]
    assert scan_calls == 1
    assert [d.code for d in doc.all_diagnostics] == [
        "utf8_bom",
        "non_lf_line_ending",
        "path_backslash",
    ]
    assert scan_calls == 1

    # Fix mutation -> .diagnostics clears cleanly while .input_diagnostics stays preserved
    doc.set_scalar(doc.units[0], "icon", '"a/b.mat"')
    assert scan_calls == 2
    assert doc.diagnostics == []
    assert len(doc.input_diagnostics) == 2
    assert scan_calls == 2

    # Str BOM + bare CR on line 2
    str_doc = SiiDocument.parse("\ufeffSiiNunit\n{\r}\n", require_siinunit=True)
    assert [(d.code, d.line, d.column) for d in str_doc.input_diagnostics] == [
        ("utf8_bom", 1, 1),
        ("non_lf_line_ending", 2, 1),
    ]
    assert "U+FEFF" in str_doc.input_diagnostics[0].message

    # Invalid UTF-8 bytes still raise SiiEncodingError in SiiDocument.parse()
    with pytest.raises(SiiEncodingError):
        SiiDocument.parse(b"\xc3\x28")


def test_document_batch_edit_helpers_and_apply_edits_overlap_guards(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = "country_data : .de {\n\tcountry_id: 2\n\tfuel_price: 1.85\n\ttime_zone: 60\n}\n"
    doc = SiiDocument.parse(text)

    scan_calls = 0
    real_scan = scan_sii_structure

    def _counting_scan(src: str, *, require_siinunit: bool = False) -> SiiScanResult:
        nonlocal scan_calls
        scan_calls += 1
        return real_scan(src, require_siinunit=require_siinunit)

    monkeypatch.setattr(doc_mod, "scan_sii_structure", _counting_scan)

    # Empty apply_edits([]) is a 0-scan no-op
    doc.apply_edits([])
    assert scan_calls == 0

    # No-op compute_insert_after_attribute_edit when lines is empty
    unit = doc.units[0]
    cid_attr = unit.get_scalar("country_id")
    fuel_attr = unit.get_scalar("fuel_price")
    tz_attr = unit.get_scalar("time_zone")
    assert cid_attr is not None and fuel_attr is not None and tz_attr is not None
    assert doc.compute_insert_after_attribute_edit(cid_attr, []) == (
        cid_attr.line_span.end,
        cid_attr.line_span.end,
        "",
    )

    # Out-of-bounds edits raise ValueError without mutating or scanning
    for bad_edit in [(-1, 2, "x"), (5, 3, "x"), (0, len(doc.text) + 1, "x")]:
        with pytest.raises(ValueError):
            doc.apply_edits([bad_edit])
    assert scan_calls == 0

    # Overlapping spans raise ValueError without mutating or scanning
    for bad_batch in [
        [(2, 8, "x"), (5, 10, "y")],
        [(2, 10, "x"), (4, 6, "y")],
        [(2, 10, "x"), (5, 5, "y")],
        [(2, 5, "a"), (2, 5, "b")],
    ]:
        with pytest.raises(ValueError, match="Overlapping edit span"):
            doc.apply_edits(bad_batch)
    assert scan_calls == 0
    assert doc.render() == text

    # Multi-edit batch (boundary delete + insert at same line boundary + value update) -> 1 scan
    r_start, r_end = doc.compute_attribute_removal_bounds(fuel_attr)
    ins_edit = doc.compute_insert_after_attribute_edit(
        cid_attr,
        ["\tlights_mandatory: false"],
    )
    assert ins_edit[0] == r_start and ins_edit[1] == r_start
    doc.apply_edits(
        [
            (r_start, r_end, ""),
            ins_edit,
            (tz_attr.value_span.start, tz_attr.value_span.end, "120"),
        ]
    )
    assert scan_calls == 1
    assert doc.render() == (
        "country_data : .de {\n\tcountry_id: 2\n\tlights_mandatory: false\n\ttime_zone: 120\n}\n"
    )
    assert doc.diagnostics == []


def test_review_md01_apply_edits_preserves_zero_length_insert_order() -> None:
    doc = SiiDocument.parse("country_data : .de {\n\tcountry_id: 2\n}\n")
    pos = doc.text.index("\tcountry_id: 2\n") + len("\tcountry_id: 2\n")
    doc.apply_edits([(pos, pos, "\t# first\n"), (pos, pos, "\t# second\n")])
    assert doc.render() == "country_data : .de {\n\tcountry_id: 2\n\t# first\n\t# second\n}\n"


def test_review_md02_direct_and_post_mutation_bom_crlf_diagnostics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import ets2_realism.sii.document as doc_mod

    direct = SiiDocument("\ufeffcountry_data : .de {\r\n\tcountry_id: 2\r\n}\r\n")
    scan_calls = 0
    real_scan = doc_mod.scan_sii_structure

    def _counting_scan(
        source: str,
        *,
        require_siinunit: bool = False,
    ) -> object:
        nonlocal scan_calls
        scan_calls += 1
        return real_scan(source, require_siinunit=require_siinunit)

    monkeypatch.setattr(doc_mod, "scan_sii_structure", _counting_scan)
    direct_codes = [d.code for d in direct.diagnostics]
    assert "utf8_bom" in direct_codes
    assert "non_lf_line_ending" in direct_codes
    assert scan_calls == 0

    mutated = SiiDocument.parse("country_data : .de {\n\tcountry_id: 2\n}\n")
    scan_calls = 0
    pos = mutated.text.index("\n}")
    mutated.replace_span(pos, pos + 1, "\r\n")
    assert scan_calls == 1
    assert [d.code for d in mutated.diagnostics] == ["non_lf_line_ending"]
    assert scan_calls == 1
