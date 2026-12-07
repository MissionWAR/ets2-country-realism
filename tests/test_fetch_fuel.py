"""100% offline httpx.MockTransport + in-memory openpyxl tests for Tier 1 fuel collectors."""

from __future__ import annotations

import gzip
import io
import zipfile
from datetime import date

import httpx
import openpyxl
import pytest

from ets2_realism.fetch._parsing import extract_iso_date, parse_positive_float
from ets2_realism.fetch.ec_bulletin import (
    EC_WOB_LANDING_URL,
    EC_WOB_MAX_UNCOMPRESSED_BYTES,
    EC_WOB_MAX_ZIP_ENTRIES,
    EU27_ISO2S,
    FIONNHUGHES_CSV_URL,
    FUEL_PRICES_EU_LICENSE,
    FUEL_PRICES_EU_URL,
    discover_ec_wob_xlsx_url,
    fetch_ec_weekly_oil_bulletin,
    fetch_fionnhughes_fallback,
    fetch_fuel_prices_eu,
    parse_ec_wob_xlsx,
)
from ets2_realism.fetch.http import create_http_client

_EU27_SAMPLE_ROWS: list[tuple[str, float, float, float | None]] = [
    ("AT", 1598.0, 1572.0, 910.0),
    ("BE", 1654.0, 1680.0, 745.0),
    ("BG", 1295.0, 1310.0, 620.0),
    ("CY", 1450.0, 1510.0, None),
    ("CZ", 1465.0, 1480.0, 690.0),
    ("DE", 1742.0, 1642.5, 995.0),
    ("DK", 1915.0, 1785.0, None),
    ("EE", 1620.0, 1580.0, 780.0),
    ("EL", 1812.0, 1594.0, 890.0),  # Eurostat EL -> ISO GR
    ("ES", 1580.0, 1495.0, 940.0),
    ("FI", 1790.0, 1715.0, None),
    ("FR", 1765.0, 1675.0, 990.0),
    ("HR", 1520.0, 1480.0, 810.0),
    ("HU", 1530.0, 1550.0, 820.0),
    ("IE", 1775.0, 1735.0, 960.0),
    ("IT", 1810.0, 1710.0, 740.0),
    ("LT", 1510.0, 1490.0, 710.0),
    ("LU", 1525.0, 1460.0, 730.0),
    ("LV", 1585.0, 1555.0, 760.0),
    ("MT", 1340.0, 1210.0, None),
    ("NL", 1960.0, 1745.0, 885.0),
    ("PL", 1435.0, 1455.0, 680.0),
    ("PT", 1730.0, 1615.0, 870.0),
    ("RO", 1460.0, 1495.0, 720.0),
    ("SE", 1575.0, 1630.0, None),
    ("SI", 1515.0, 1535.0, 830.0),
    ("SK", 1560.0, 1505.0, 740.0),
]


def _build_ec_wob_xlsx_bytes(*, extra_padding_rows: int = 0) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Prices with taxes"
    ws.append(["Weekly Oil Bulletin — Consumer prices with taxes"])
    ws.append(["Prices in force on", date(2026, 11, 16)])
    ws.append(["Country", "Euro-super 95", "Automotive gas oil", "LPG - motor fuel"])
    for code, p95, diesel, lpg in _EU27_SAMPLE_ROWS:
        ws.append([code, p95, diesel, lpg])
    ws.append(["EU27", 1690.0, 1610.0, 840.0])  # Summary row must be ignored
    for idx in range(extra_padding_rows):
        ws.append([f"NOTE_{idx}", None, None, None])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_discover_ec_wob_xlsx_url_resolves_relative_and_blocks_ssrf() -> None:
    good_html = (
        "<html><body>"
        '<a href="/document/download/abc123_en'
        '?filename=Weekly_Oil_Bulletin_Prices_with_taxes.xlsx">'
        "Prices with taxes (XLSX)</a>"
        "</body></html>"
    )
    resolved = discover_ec_wob_xlsx_url(good_html, EC_WOB_LANDING_URL)
    assert resolved == (
        "https://energy.ec.europa.eu/document/download/abc123_en"
        "?filename=Weekly_Oil_Bulletin_Prices_with_taxes.xlsx"
    )

    evil_html = (
        "<html><body>"
        '<a href="https://evil.example/prices.xlsx">Prices with taxes (XLSX)</a>'
        "</body></html>"
    )
    with pytest.raises(ValueError, match="allowlist"):
        discover_ec_wob_xlsx_url(evil_html, EC_WOB_LANDING_URL)

    http_html = (
        "<html><body>"
        '<a href="http://energy.ec.europa.eu/document/download/abc123_en">'
        "Prices with taxes</a>"
        "</body></html>"
    )
    with pytest.raises(ValueError, match="HTTPS"):
        discover_ec_wob_xlsx_url(http_html, EC_WOB_LANDING_URL)


def test_parse_and_fetch_ec_weekly_oil_bulletin_covers_eu27_el_to_gr_and_size_cap() -> None:
    xlsx_bytes = _build_ec_wob_xlsx_bytes()
    quotes, data_date = parse_ec_wob_xlsx(xlsx_bytes)
    assert data_date == "2026-11-16"
    by_iso2 = {q.iso2: q for q in quotes}
    assert len(by_iso2) == 27
    assert "EL" not in by_iso2
    assert "GR" in by_iso2
    assert by_iso2["GR"].prices_by_grade["petrol_95"] == pytest.approx(1.812)
    assert by_iso2["GR"].prices_by_grade["diesel"] == pytest.approx(1.594)
    assert by_iso2["GR"].prices_by_grade["lpg"] == pytest.approx(0.890)
    assert by_iso2["DE"].prices_by_grade["diesel"] == pytest.approx(1.6425)
    assert by_iso2["IE"].prices_by_grade["diesel"] == pytest.approx(1.735)
    assert by_iso2["CY"].prices_by_grade["diesel"] == pytest.approx(1.510)
    assert by_iso2["MT"].prices_by_grade["diesel"] == pytest.approx(1.210)
    assert by_iso2["BG"].currency == "EUR"
    assert by_iso2["BG"].unit_basis == "eur_per_liter"
    assert "lpg" not in by_iso2["MT"].prices_by_grade

    # Oversized .xlsx byte cap rejection (> 20 MiB)
    with pytest.raises(ValueError, match=r"20971520|max"):
        parse_ec_wob_xlsx(b"x" * (20_971_520 + 1))

    # Full end-to-end mocked HTTP fetch (landing HTML -> Drupal .xlsx download)
    xlsx_download_url = (
        "https://energy.ec.europa.eu/document/download/7f8a9b_en"
        "?filename=Weekly_Oil_Bulletin_Prices_with_taxes.xlsx"
    )
    landing_html = (
        '<html><body><a href="/document/download/7f8a9b_en'
        '?filename=Weekly_Oil_Bulletin_Prices_with_taxes.xlsx">'
        "Weekly Oil Bulletin - Prices with taxes</a></body></html>"
    )

    def _handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == EC_WOB_LANDING_URL:
            return httpx.Response(200, text=landing_html)
        if url == xlsx_download_url:
            return httpx.Response(200, content=xlsx_bytes)
        return httpx.Response(404, text=f"unexpected: {url}")

    with create_http_client(transport=httpx.MockTransport(_handler)) as client:
        result = fetch_ec_weekly_oil_bulletin(client, sleep_fn=lambda _: None)

    assert result.ok is True
    assert result.tier == "tier1"
    assert result.feed_name == "ec_weekly_oil_bulletin"
    assert result.data_date == "2026-11-16"
    assert len(result.quotes) == 27


def test_fetch_fionnhughes_fallback_parses_latest_date_el_to_gr_and_unit_scaling() -> None:
    csv_text = (
        "date,geo,product,price\n"
        "2026-11-09,EL,Euro-super 95,1790.0\n"
        "2026-11-16,EL,Euro-super 95,1815.0\n"
        "2026-11-16,EL,Automotive gas oil,1595.0\n"
        "2026-11-16,EL,LPG - motor fuel,885.0\n"
        "2026-11-16,DE,Euro-super 95,1.742\n"
        "2026-11-16,DE,Automotive gas oil,1.645\n"
    )

    def _handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == FIONNHUGHES_CSV_URL:
            return httpx.Response(200, text=csv_text)
        return httpx.Response(404)

    with create_http_client(transport=httpx.MockTransport(_handler)) as client:
        result = fetch_fionnhughes_fallback(client, sleep_fn=lambda _: None)

    assert result.ok is True
    assert result.tier == "fallback"
    by_iso2 = {q.iso2: q for q in result.quotes}
    assert by_iso2["GR"].data_date == "2026-11-16"
    assert by_iso2["GR"].prices_by_grade["petrol_95"] == pytest.approx(1.815)
    assert by_iso2["GR"].prices_by_grade["diesel"] == pytest.approx(1.595)
    assert by_iso2["GR"].prices_by_grade["lpg"] == pytest.approx(0.885)
    assert by_iso2["DE"].prices_by_grade["diesel"] == pytest.approx(1.645)


def test_fetch_fionnhughes_fallback_parses_long_format_price_eur_per_litre() -> None:
    csv_text = (
        "date,country,fuel_type,price_eur_per_litre\n"
        # Older date for Greece must be superseded by 2026-11-30
        "2026-11-23,Greece,euro_super_95,1.790\n"
        "2026-11-23,Greece,automotive_gas_oil,1.560\n"
        "2026-11-30,Greece,euro_super_95,1.825\n"
        "2026-11-30,EL,automotive_gas_oil,1.605\n"
        "2026-11-30,EL,lpg_motor_fuel,0.895\n"
        # Non-motor fuels and non-95 labels must be ignored
        "2026-11-30,Greece,heating_gas_oil,1.210\n"
        "2026-11-30,Greece,heavy_fuel_oil,0.650\n"
        "2026-11-30,Greece,residual_fuel_oil,0.610\n"
        "2026-11-30,Greece,petrol_98,2.050\n"
        "2026-11-30,Greece,Petroleum products,9.999\n"
        # Germany, The Netherlands, Czechia, Slovak Republic with mixed labels
        "2026-11-30,Germany,petrol_95,1.755\n"
        "2026-11-30,Germany,diesel,1.655\n"
        "2026-11-30,Germany,lpg,0.985\n"
        "2026-11-30,The Netherlands,Euro-super 95,1.975\n"
        "2026-11-30,The Netherlands,diesel,1.760\n"
        "2026-11-30,The Netherlands,autogas,0.880\n"
        "2026-11-30,Czechia,e10,1.470\n"
        "2026-11-30,Czechia,automotive_gas_oil,1.490\n"
        "2026-11-30,Slovak Republic,unleaded,1.565\n"
        "2026-11-30,Slovak Republic,diesel,1.515\n"
        # Non-EU rows, invalid/blank prices, and ragged row must be skipped safely
        "2026-11-30,EU27,euro_super_95,1.700\n"
        "2026-11-30,United Kingdom,diesel,1.720\n"
        "2026-11-30,Germany,diesel,\n"
        "2026-11-30,Germany,diesel,-1.25\n"
        "2026-11-30,Germany,diesel,0\n"
        "2026-11-30,Germany\n"
    )
    bom_payload = csv_text.encode("utf-8-sig")

    def _handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == FIONNHUGHES_CSV_URL:
            return httpx.Response(200, content=bom_payload)
        return httpx.Response(404)

    with create_http_client(transport=httpx.MockTransport(_handler)) as client:
        result = fetch_fionnhughes_fallback(client, sleep_fn=lambda _: None)

    assert result.ok is True
    assert result.feed_name == "fionnhughes_ec_wob"
    assert result.tier == "fallback"
    assert result.data_date == "2026-11-30"
    by_iso2 = {q.iso2: q for q in result.quotes}
    assert set(by_iso2) == {"CZ", "DE", "GR", "NL", "SK"}
    for quote in by_iso2.values():
        assert quote.currency == "EUR"
        assert quote.unit_basis == "eur_per_liter"
        assert quote.source == "fionnhughes_ec_wob"
        assert quote.license == "CC BY 4.0"
        assert quote.data_date == "2026-11-30"
    assert by_iso2["GR"].prices_by_grade == {
        "petrol_95": pytest.approx(1.825),
        "diesel": pytest.approx(1.605),
        "lpg": pytest.approx(0.895),
    }
    assert by_iso2["DE"].prices_by_grade == {
        "petrol_95": pytest.approx(1.755),
        "diesel": pytest.approx(1.655),
        "lpg": pytest.approx(0.985),
    }
    assert by_iso2["NL"].prices_by_grade == {
        "petrol_95": pytest.approx(1.975),
        "diesel": pytest.approx(1.760),
        "lpg": pytest.approx(0.880),
    }
    assert by_iso2["CZ"].prices_by_grade == {
        "petrol_95": pytest.approx(1.470),
        "diesel": pytest.approx(1.490),
    }
    assert by_iso2["SK"].prices_by_grade == {
        "petrol_95": pytest.approx(1.565),
        "diesel": pytest.approx(1.515),
    }

    # Verify spelling/unit price header aliases
    for price_header, raw_val, expected_eur in (
        ("price_eur_per_liter", "1.685", 1.685),
        ("eur_per_litre", "1.695", 1.695),
        ("price_eur_per_1000l", "1675.0", 1.675),
    ):
        alias_csv = (
            f"date,country,fuel_type,{price_header}\n"
            f"2026-11-30,Germany,automotive_gas_oil,{raw_val}\n"
        )
        transport = httpx.MockTransport(lambda _req, body=alias_csv: httpx.Response(200, text=body))
        with create_http_client(transport=transport) as client:
            alias_res = fetch_fionnhughes_fallback(client, sleep_fn=lambda _: None)
        assert alias_res.ok is True
        assert alias_res.quotes[0].iso2 == "DE"
        assert alias_res.quotes[0].prices_by_grade["diesel"] == pytest.approx(expected_eur)


def test_fetch_fionnhughes_fallback_parses_wide_format_and_rejects_unknown_headers() -> None:
    from ets2_realism.fetch.ec_bulletin import (
        _match_ec_grade_header,  # pyright: ignore[reportPrivateUsage]
    )

    wide_csv = (
        "date,country,Euro-super 95,Automotive gas oil,LPG - motor fuel,Heating gas oil\n"
        "2026-11-23,EL,1790.0,1570.0,870.0,1150.0\n"
        "2026-11-30,EL,1820.0,1600.0,890.0,1190.0\n"
        "2026-11-30,The Netherlands,1.980,1.750,0.885,1.250\n"
        "2026-11-30,Slovak Republic,1560.0,1510.0,,1100.0\n"
        "2026-11-30,EU27,1690.0,1610.0,840.0,1120.0\n"
        "2026-11-30,Germany\n"
    )
    wide_transport = httpx.MockTransport(
        lambda req: (
            httpx.Response(200, text=wide_csv)
            if str(req.url) == FIONNHUGHES_CSV_URL
            else httpx.Response(404)
        )
    )
    with create_http_client(transport=wide_transport) as client:
        wide_res = fetch_fionnhughes_fallback(client, sleep_fn=lambda _: None)

    assert wide_res.ok is True
    assert wide_res.data_date == "2026-11-30"
    by_iso2 = {q.iso2: q for q in wide_res.quotes}
    assert set(by_iso2) == {"GR", "NL", "SK"}
    assert by_iso2["GR"].data_date == "2026-11-30"
    assert by_iso2["GR"].prices_by_grade == {
        "petrol_95": pytest.approx(1.820),
        "diesel": pytest.approx(1.600),
        "lpg": pytest.approx(0.890),
    }
    assert by_iso2["NL"].prices_by_grade == {
        "petrol_95": pytest.approx(1.980),
        "diesel": pytest.approx(1.750),
        "lpg": pytest.approx(0.885),
    }
    assert by_iso2["SK"].prices_by_grade == {
        "petrol_95": pytest.approx(1.560),
        "diesel": pytest.approx(1.510),
    }

    # Unrecognized headers -> ok=False with descriptive error
    bad_transport = httpx.MockTransport(
        lambda _req: httpx.Response(200, text="foo,bar,baz\n1,2,3\n")
    )
    with create_http_client(transport=bad_transport) as client:
        bad_res = fetch_fionnhughes_fallback(client, sleep_fn=lambda _: None)
    assert bad_res.ok is False
    assert bad_res.quotes == []
    assert bad_res.error is not None
    assert "missing expected columns" in bad_res.error

    # Guard against Excel preamble false-matches and non-motor / non-95 misclassifications
    assert _match_ec_grade_header("Petroleum products") is None
    assert _match_ec_grade_header("heating_gas_oil") is None
    assert _match_ec_grade_header("heavy_fuel_oil") is None
    assert _match_ec_grade_header("residual_fuel_oil") is None
    assert _match_ec_grade_header("petrol_98") is None
    assert _match_ec_grade_header("euro_super_95") == "petrol_95"
    assert _match_ec_grade_header("automotive_gas_oil") == "diesel"
    assert _match_ec_grade_header("lpg_motor_fuel") == "lpg"
    assert _match_ec_grade_header("autogas") == "lpg"

    # Excel workbook containing "Petroleum products" preamble row still parses cleanly
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Prices with taxes"
    ws.append(["Petroleum products", "Weekly Oil Bulletin", date(2026, 11, 30)])
    ws.append(["Country", "Euro-super 95", "Automotive gas oil", "LPG - motor fuel"])
    ws.append(["DE", 1745.0, 1640.0, 990.0])
    buf = io.BytesIO()
    wb.save(buf)
    xlsx_quotes, xlsx_date = parse_ec_wob_xlsx(buf.getvalue())
    assert xlsx_date == "2026-11-30"
    assert len(xlsx_quotes) == 1
    assert xlsx_quotes[0].iso2 == "DE"
    assert xlsx_quotes[0].prices_by_grade["petrol_95"] == pytest.approx(1.745)


def test_fetch_fuel_prices_eu_parses_d2_csv_gz_license_filter_grades_and_plain_csv() -> None:
    assert (
        FUEL_PRICES_EU_URL
        == "https://www.fuel-prices.eu/research/data/d2-national-daily/fp-d2-national-daily.csv.gz"
    )
    assert FUEL_PRICES_EU_LICENSE == "Data: fuel-prices.eu, CC BY 4.0"
    assert len(EU27_ISO2S) == 27
    assert "GR" in EU27_ISO2S
    assert "EL" not in EU27_ISO2S
    assert "IS" not in EU27_ISO2S

    csv_text = (
        "date,country_code,fuel,mean_eur,median_eur,flag,source_terms\n"
        # GB UK Fuel Finder explicitly does not grant a licence -> MUST be skipped
        "2026-11-20,GB,diesel,1.650,1.648,,UK Fuel Finder does not grant a licence\n"
        "2026-11-20,GB,sp95,1.610,1.608,,Does Not Grant A Licence\n"
        # IT 4 grades + ignored diesel_premium & hvo + low_coverage losing to full coverage
        "2026-11-19,IT,diesel,1.709,1.705,,IODL 2.0\n"
        "2026-11-20,IT,diesel,1.999,1.999,low_coverage,IODL 2.0\n"
        "2026-11-20,IT,sp95,1.809,1.805,,IODL 2.0\n"
        "2026-11-20,IT,e10,1.770,1.768,,IODL 2.0\n"
        "2026-11-20,IT,sp98,,1.959,,IODL 2.0\n"
        "2026-11-20,IT,gpl,0.739,0.735,,IODL 2.0\n"
        "2026-11-20,IT,diesel_premium,1.889,1.885,,IODL 2.0\n"
        "2026-11-20,IT,hvo,1.849,1.845,,IODL 2.0\n"
        # FR: e10 vs sp95 tie-break (sp95 wins) + e85 + lpg
        "2026-11-20,FR,e10,1.745,1.740,,Licence Ouverte 2.0\n"
        "2026-11-20,FR,petrol95,1.789,1.785,,Licence Ouverte 2.0\n"
        "2026-11-20,FR,e85,0.889,0.885,,Licence Ouverte 2.0\n"
        "2026-11-20,FR,lpg,0.995,0.990,,Licence Ouverte 2.0\n"
        "2026-11-20,FR,petrol_premium,1.879,1.875,,Licence Ouverte 2.0\n"
        # DK: e10-only market populates petrol_95; e5 maps to petrol_98
        "2026-11-20,DK,e10,1.925,1.920,,CC BY 4.0\n"
        "2026-11-20,DK,e5,2.045,2.040,,CC BY 4.0\n"
        # Non-EU primary market IS + ProMods AD + unmapped synthetic ZZ
        "2026-11-20,IS,diesel,1.845,1.840,,MIT\n"
        "2026-11-20,IS,sp95,1.812,1.810,,MIT\n"
        "2026-11-20,AD,diesel,1.350,1.345,,Open\n"
        "2026-11-20,ZZ,diesel,1.120,1.115,,Open\n"
        "\n"
        "# Data: fuel-prices.eu, CC BY 4.0\n"
        "   # Generated daily from national open datasets\n"
    )
    gz_payload = gzip.compress(csv_text.encode("utf-8"))

    def _gz_handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == FUEL_PRICES_EU_URL:
            return httpx.Response(200, content=gz_payload)
        return httpx.Response(404)

    with create_http_client(transport=httpx.MockTransport(_gz_handler)) as client:
        result = fetch_fuel_prices_eu(client, sleep_fn=lambda _: None)

    assert result.ok is True
    assert result.tier == "fallback"
    assert result.data_date == "2026-11-20"
    by_iso2 = {q.iso2: q for q in result.quotes}
    assert "GB" not in by_iso2  # Excluded by "does not grant a licence"
    assert "ZZ" not in by_iso2  # Unmapped synthetic ISO-2 ignored
    assert "IS" in by_iso2
    assert "AD" in by_iso2
    assert by_iso2["IS"].license == "Data: fuel-prices.eu, CC BY 4.0"
    assert by_iso2["IS"].unit_basis == "eur_per_liter"
    assert by_iso2["IS"].prices_by_grade == {
        "diesel": pytest.approx(1.845),
        "petrol_95": pytest.approx(1.812),
    }
    # IT: full-coverage 2026-11-19 diesel beats low_coverage 2026-11-20; median_eur fallback on sp98
    assert by_iso2["IT"].license == "Data: fuel-prices.eu, CC BY 4.0"
    assert by_iso2["IT"].data_date == "2026-11-20"
    assert by_iso2["IT"].prices_by_grade == {
        "diesel": pytest.approx(1.709),
        "petrol_95": pytest.approx(1.809),
        "petrol_98": pytest.approx(1.959),
        "lpg": pytest.approx(0.739),
    }
    # FR: petrol95 beats e10 on same date; e85, lpg, petrol_premium mapped
    assert by_iso2["FR"].prices_by_grade == {
        "petrol_95": pytest.approx(1.789),
        "petrol_98": pytest.approx(1.879),
        "lpg": pytest.approx(0.995),
        "e85": pytest.approx(0.889),
    }
    # DK: e10-only populates petrol_95; e5 maps to petrol_98
    assert by_iso2["DK"].prices_by_grade == {
        "petrol_95": pytest.approx(1.925),
        "petrol_98": pytest.approx(2.045),
    }

    # Plain (non-gzipped) UTF-8 CSV bytes also parse identically
    plain_transport = httpx.MockTransport(
        lambda _req: httpx.Response(200, content=csv_text.encode("utf-8"))
    )
    with create_http_client(transport=plain_transport) as client:
        plain_result = fetch_fuel_prices_eu(client, sleep_fn=lambda _: None)
    assert plain_result.ok is True
    assert {q.iso2 for q in plain_result.quotes} == set(by_iso2)

    # Bounded gzip decompression bomb (>16 MiB uncompressed from tiny .gz) rejected safely
    bomb_bytes = gzip.compress(b"A" * (16 * 1024 * 1024 + 4096))
    assert len(bomb_bytes) < 100_000
    bomb_transport = httpx.MockTransport(lambda _req: httpx.Response(200, content=bomb_bytes))
    with create_http_client(transport=bomb_transport) as client:
        bomb_res = fetch_fuel_prices_eu(client, sleep_fn=lambda _: None)
    assert bomb_res.ok is False
    assert bomb_res.error is not None
    assert "exceeded" in bomb_res.error.lower()


def test_fetch_uk_desnz_discovers_csv_blocks_ssrf_and_converts_pence_to_gbp() -> None:
    from ets2_realism.fetch.national import (
        UK_DESNZ_LANDING_URL,
        discover_uk_desnz_csv_url,
        fetch_uk_desnz,
    )

    csv_url = "https://assets.publishing.service.gov.uk/media/abc123/weekly_road_fuel_prices.csv"
    good_html = f'<html><body><a href="{csv_url}">Weekly road fuel prices (CSV)</a></body></html>'
    assert discover_uk_desnz_csv_url(good_html, UK_DESNZ_LANDING_URL) == csv_url

    with pytest.raises(ValueError, match="allowlist"):
        discover_uk_desnz_csv_url(
            '<a href="https://evil.example/weekly_road_fuel_prices.csv">'
            "Weekly road fuel prices</a>",
            UK_DESNZ_LANDING_URL,
        )

    csv_body = (
        "Date,ULSP: Pump price in pence/litre,ULSD: Pump price in pence/litre\n"
        "09/11/2026,137.5,141.8\n"
        "16/11/2026,138.4,142.9\n"
    )

    def _handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == UK_DESNZ_LANDING_URL:
            return httpx.Response(200, text=good_html)
        if url == csv_url:
            return httpx.Response(200, text=csv_body)
        return httpx.Response(404)

    with create_http_client(transport=httpx.MockTransport(_handler)) as client:
        result = fetch_uk_desnz(client, sleep_fn=lambda _: None)

    assert result.ok is True
    assert result.tier == "tier1"
    assert result.data_date == "2026-11-16"
    assert len(result.quotes) == 1
    quote = result.quotes[0]
    assert quote.iso2 == "GB"
    assert quote.currency == "GBP"
    assert quote.unit_basis == "local_per_liter"
    assert quote.license == "OGL v3.0"
    assert quote.prices_by_grade["petrol_95"] == pytest.approx(1.384)
    assert quote.prices_by_grade["diesel"] == pytest.approx(1.429)


def test_fetch_no_ssb_09654_parses_json_stat2_latest_non_null_month() -> None:
    from ets2_realism.fetch.national import NO_SSB_09654_URL, fetch_no_ssb_09654

    assert "valueCodes[PetroleumProd]=*" in NO_SSB_09654_URL
    assert "valueCodes[ContentsCode]=Priser" in NO_SSB_09654_URL
    assert "valueCodes[Tid]=top(3)" in NO_SSB_09654_URL

    json_stat2 = {
        "id": ["Drivstoff", "ContentsCode", "Tid"],
        "size": [2, 1, 3],
        "dimension": {
            "Drivstoff": {
                "category": {
                    "index": {"01": 0, "02": 1},
                    "label": {
                        "01": "Unleaded gasoline 95 octane",
                        "02": "Auto diesel (dutiable)",
                    },
                }
            },
            "ContentsCode": {
                "category": {
                    "index": {"Pris": 0},
                    "label": {"Pris": "Average retail price (NOK/l)"},
                }
            },
            "Tid": {
                "category": {
                    "index": {"2026M08": 0, "2026M09": 1, "2026M10": 2},
                    "label": {"2026M08": "2026M08", "2026M09": "2026M09", "2026M10": "2026M10"},
                }
            },
        },
        # Row-major: Drivstoff=01 (M08=21.10, M09=21.85, M10=None),
        # Drivstoff=02 (M08=20.20, M09=20.95, M10=None)
        "value": [21.10, 21.85, None, 20.20, 20.95, None],
    }

    def _handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == NO_SSB_09654_URL:
            return httpx.Response(200, json=json_stat2)
        return httpx.Response(404)

    with create_http_client(transport=httpx.MockTransport(_handler)) as client:
        result = fetch_no_ssb_09654(client, sleep_fn=lambda _: None)

    assert result.ok is True
    assert result.tier == "tier1"
    assert result.data_date == "2026-09-01"
    quote = result.quotes[0]
    assert quote.iso2 == "NO"
    assert quote.currency == "NOK"
    assert quote.unit_basis == "local_per_liter"
    assert quote.license == "CC BY 4.0 (NLOD)"
    assert quote.prices_by_grade["petrol_95"] == pytest.approx(21.85)
    assert quote.prices_by_grade["diesel"] == pytest.approx(20.95)


def test_fetch_fr_economie_parses_multigrade_and_e10_fallback() -> None:
    from ets2_realism.fetch.national import fetch_fr_economie

    def _handler_full(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "total_count": 1,
                "results": [
                    {
                        "diesel": 1.682,
                        "petrol_95": 1.789,
                        "petrol_98": 1.879,
                        "e10": 1.745,
                        "e85": 0.889,
                        "lpg": 0.995,
                    }
                ],
            },
        )

    with create_http_client(transport=httpx.MockTransport(_handler_full)) as client:
        res = fetch_fr_economie(client, sleep_fn=lambda _: None)

    assert res.ok is True
    quote = res.quotes[0]
    assert quote.iso2 == "FR"
    assert quote.license == "Licence Ouverte v2.0"
    assert quote.prices_by_grade["diesel"] == pytest.approx(1.682)
    assert quote.prices_by_grade["petrol_95"] == pytest.approx(1.789)
    assert quote.prices_by_grade["petrol_98"] == pytest.approx(1.879)
    assert quote.prices_by_grade["e85"] == pytest.approx(0.889)
    assert quote.prices_by_grade["lpg"] == pytest.approx(0.995)

    # When sp95 is null, fall back to e10 for petrol_95
    def _handler_e10(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "total_count": 1,
                "results": [
                    {
                        "diesel": 1682.0,  # Guard milli-EUR scaling
                        "petrol_95": None,
                        "e10": 1.745,
                    }
                ],
            },
        )

    with create_http_client(transport=httpx.MockTransport(_handler_e10)) as client:
        res_e10 = fetch_fr_economie(client, sleep_fn=lambda _: None)

    assert res_e10.ok is True
    assert res_e10.quotes[0].prices_by_grade["diesel"] == pytest.approx(1.682)
    assert res_e10.quotes[0].prices_by_grade["petrol_95"] == pytest.approx(1.745)


def test_fetch_de_tankerkoenig_keyless_skip_keyed_median_and_secret_redaction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from ets2_realism.fetch.national import TANKERKOENIG_CITIES, fetch_de_tankerkoenig

    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)

    # Keyless mode MUST issue zero HTTP requests and return ok=True, skipped=True
    def _must_not_call(_request: httpx.Request) -> httpx.Response:
        raise AssertionError("HTTP call must not be made when TANKERKOENIG_API_KEY is unset")

    with create_http_client(transport=httpx.MockTransport(_must_not_call)) as client:
        skipped = fetch_de_tankerkoenig(client, sleep_fn=lambda _: None)

    assert skipped.ok is True
    assert skipped.skipped is True
    assert skipped.quotes == []
    assert skipped.feed_name == "de_tankerkoenig"

    # Keyed mode: 5 deterministic cities median over open stations only
    secret_key = "tk-super-secret-live-key-987654"
    calls: list[str] = []

    def _keyed_handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        assert request.url.params.get("apikey") == secret_key
        return httpx.Response(
            200,
            json={
                "ok": True,
                "stations": [
                    {"diesel": 1.639, "e5": 1.749, "e10": 1.689, "isOpen": True},
                    {"diesel": 1.659, "e5": 1.769, "e10": 1.709, "isOpen": True},
                    {"diesel": 9.999, "e5": 9.999, "isOpen": False},  # Closed -> ignored
                ],
            },
        )

    with create_http_client(transport=httpx.MockTransport(_keyed_handler)) as client:
        keyed = fetch_de_tankerkoenig(client, api_key=secret_key, sleep_fn=lambda _: None)

    assert len(calls) == len(TANKERKOENIG_CITIES) == 5
    assert keyed.ok is True
    assert keyed.skipped is False
    quote = keyed.quotes[0]
    assert quote.iso2 == "DE"
    assert quote.prices_by_grade["diesel"] == pytest.approx(1.649)
    assert quote.prices_by_grade["petrol_95"] == pytest.approx(1.759)

    # HTTP 401/500 MUST NEVER leak TANKERKOENIG_API_KEY in RawFuelFeedResult.error (T-03-07)
    def _fail_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, text=f"unauthorized for key {secret_key}")

    with create_http_client(transport=httpx.MockTransport(_fail_handler)) as client:
        errored = fetch_de_tankerkoenig(client, api_key=secret_key, sleep_fn=lambda _: None)

    assert errored.ok is False
    assert errored.skipped is False
    assert errored.error is not None
    assert secret_key not in errored.error


def test_fetch_es_miteco_comma_decimal_median_resilient_to_outliers() -> None:
    from ets2_realism.fetch.national import ES_MITECO_URL, fetch_es_miteco

    payload = {
        "Fecha": "20/11/2026 07:30:00",
        "ListaEESSPrecio": [
            {
                "Precio Gasoleo A": "1,489",
                "Precio Gasoleo Premium": "1,599",
                "Precio Gasolina 95 E5": "1,569",
                "Precio Gasolina 98 E5": "1,719",
                "Precio Gases licuados del petróleo": "0,939",
            },
            {
                "Precio Gasoleo A": "1,499",
                "Precio Gasoleo Premium": "1,609",
                "Precio Gasolina 95 E5": "1,579",
                "Precio Gasolina 98 E5": "1,729",
                "Precio Gases licuados del petróleo": "0,949",
            },
            {
                # Typo outlier station defeated by median
                "Precio Gasoleo A": "99,990",
                "Precio Gasoleo Premium": "",
                "Precio Gasolina 95 E5": "1,589",
                "Precio Gasolina 98 E5": "1,739",
                "Precio Gases licuados del petróleo": "0,959",
            },
        ],
    }

    def _handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == ES_MITECO_URL:
            assert request.headers.get("accept") == "application/json"
            return httpx.Response(200, json=payload)
        return httpx.Response(404)

    with create_http_client(transport=httpx.MockTransport(_handler)) as client:
        result = fetch_es_miteco(client, sleep_fn=lambda _: None)

    assert result.ok is True
    assert result.data_date == "2026-11-20"
    quote = result.quotes[0]
    assert quote.iso2 == "ES"
    assert quote.license == "Spanish Open Gov Data (MITECO)"
    assert quote.prices_by_grade["diesel"] == pytest.approx(1.499)
    assert quote.prices_by_grade["diesel_plus"] == pytest.approx(1.604)
    assert quote.prices_by_grade["petrol_95"] == pytest.approx(1.579)
    assert quote.prices_by_grade["petrol_98"] == pytest.approx(1.729)
    assert quote.prices_by_grade["lpg"] == pytest.approx(0.949)


def test_fetch_it_mimit_strips_banner_sniffs_delimiter_and_filters_isself() -> None:
    from ets2_realism.fetch.national import IT_MIMIT_TIMEOUT, IT_MIMIT_URL, fetch_it_mimit

    assert (
        IT_MIMIT_TIMEOUT.connect,
        IT_MIMIT_TIMEOUT.read,
        IT_MIMIT_TIMEOUT.write,
        IT_MIMIT_TIMEOUT.pool,
    ) == (10.0, 45.0, 10.0, 10.0)

    csv_text = (
        "Estrazione del 2026-11-20 08:00:00\n"
        "idImpianto;descCarburante;prezzo;isSelf;dtComu\n"
        "1001;Gasolio;1.699;1;20/11/2026 07:00:00\n"
        "1002;Gasolio;1.719;1;20/11/2026 07:00:00\n"
        "1003;Gasolio;2.099;0;20/11/2026 07:00:00\n"  # Attended (isSelf=0) -> ignored
        "1001;Benzina;1.799;1;20/11/2026 07:00:00\n"
        "1002;Benzina;1.819;1;20/11/2026 07:00:00\n"
        "1001;GPL;0.739;1;20/11/2026 07:00:00\n"
        "1001;Blue Diesel;1.849;1;20/11/2026 07:00:00\n"
        "1001;Blu Super;1.959;1;20/11/2026 07:00:00\n"
    )
    seen_headers: dict[str, str] = {}
    seen_timeout: object = None

    def _handler(request: httpx.Request) -> httpx.Response:
        nonlocal seen_timeout
        if str(request.url) == IT_MIMIT_URL:
            seen_headers["accept"] = request.headers.get("accept", "")
            seen_headers["accept-language"] = request.headers.get("accept-language", "")
            seen_timeout = request.extensions.get("timeout")
            return httpx.Response(200, text=csv_text)
        return httpx.Response(404)

    with create_http_client(transport=httpx.MockTransport(_handler)) as client:
        result = fetch_it_mimit(client, sleep_fn=lambda _: None)

    assert result.ok is True
    assert seen_headers == {
        "accept": "text/csv,*/*;q=0.8",
        "accept-language": "it-IT,it;q=0.9",
    }
    assert seen_timeout == {"connect": 10.0, "read": 45.0, "write": 10.0, "pool": 10.0}
    assert result.data_date == "2026-11-20"
    quote = result.quotes[0]
    assert quote.iso2 == "IT"
    assert quote.license == "IODL 2.0"
    assert quote.prices_by_grade["diesel"] == pytest.approx(1.709)
    assert quote.prices_by_grade["petrol_95"] == pytest.approx(1.809)
    assert quote.prices_by_grade["lpg"] == pytest.approx(0.739)
    assert quote.prices_by_grade["diesel_plus"] == pytest.approx(1.849)
    assert quote.prices_by_grade["petrol_98"] == pytest.approx(1.959)


def test_fetch_nl_cbs_80416ned_filters_daily_perioden_and_rejects_annual_rows() -> None:
    from ets2_realism.fetch.national import NL_CBS_80416NED_URL, fetch_nl_cbs_80416ned

    assert NL_CBS_80416NED_URL == "https://opendata.cbs.nl/ODataApi/odata/80416ned/TypedDataSet"
    expected_30d_url = f"{NL_CBS_80416NED_URL}?$filter=Perioden%20ge%20'20261021'&$top=250"
    expected_90d_url = f"{NL_CBS_80416NED_URL}?$filter=Perioden%20ge%20'20260822'&$top=250"

    odata_payload = {
        "value": [
            {
                "Perioden": "2026JJ00",  # Annual summary row MUST be rejected
                "BenzineEuro95_1": 9.999,
                "Diesel_2": 9.999,
                "Lpg_3": 9.999,
            },
            {
                "Perioden": "2026MM11",  # Monthly summary row MUST be rejected
                "BenzineEuro95_1": 8.888,
                "Diesel_2": 8.888,
                "Lpg_3": 8.888,
            },
            {
                "Perioden": "20261119",
                "BenzineEuro95_1": 1.985,
                "Diesel_2": 1.742,
                "Lpg_3": 0.895,
            },
            {
                "Perioden": "20261118",
                "BenzineEuro95_1": 1.970,
                "Diesel_2": 1.730,
                "Lpg_3": 0.890,
            },
        ]
    }
    seen_urls: list[str] = []

    def _handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        seen_urls.append(url)
        assert "%24" not in url
        assert "%27" not in url
        if url == expected_30d_url:
            return httpx.Response(200, json=odata_payload)
        return httpx.Response(404)

    with create_http_client(transport=httpx.MockTransport(_handler)) as client:
        result = fetch_nl_cbs_80416ned(
            client,
            now_date=date(2026, 11, 20),
            sleep_fn=lambda _: None,
        )

    assert seen_urls == [expected_30d_url]
    assert result.ok is True
    assert result.data_date == "2026-11-19"
    quote = result.quotes[0]
    assert quote.iso2 == "NL"
    assert quote.license == "CC BY 4.0 (CBS)"
    assert quote.prices_by_grade["petrol_95"] == pytest.approx(1.985)
    assert quote.prices_by_grade["diesel"] == pytest.approx(1.742)
    assert quote.prices_by_grade["lpg"] == pytest.approx(0.895)

    # 30-day window returning empty value -> exactly one 90-day fallback request
    fallback_urls_empty: list[str] = []

    def _empty_30d_handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        fallback_urls_empty.append(url)
        if url == expected_30d_url:
            return httpx.Response(200, json={"value": []})
        if url == expected_90d_url:
            return httpx.Response(
                200,
                json={
                    "value": [
                        {
                            "Perioden": "20260915",
                            "BenzineEuro95_1": 1.945,
                            "Diesel_2": 1.705,
                        }
                    ]
                },
            )
        return httpx.Response(404)

    with create_http_client(transport=httpx.MockTransport(_empty_30d_handler)) as client:
        fb_empty = fetch_nl_cbs_80416ned(
            client,
            now_date=date(2026, 11, 20),
            sleep_fn=lambda _: None,
        )
    assert fallback_urls_empty == [expected_30d_url, expected_90d_url]
    assert fb_empty.ok is True
    assert fb_empty.data_date == "2026-09-15"

    # 30-day window with only non-daily 2026JJ00 row -> also triggers single 90-day fallback
    fallback_urls_nondaily: list[str] = []

    def _nondaily_30d_handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        fallback_urls_nondaily.append(url)
        if url == expected_30d_url:
            return httpx.Response(
                200,
                json={
                    "value": [
                        {
                            "Perioden": "2026JJ00",
                            "BenzineEuro95_1": 9.999,
                            "Diesel_2": 9.999,
                        }
                    ]
                },
            )
        if url == expected_90d_url:
            return httpx.Response(
                200,
                json={
                    "value": [
                        {
                            "Perioden": "20260920",
                            "BenzineEuro95_1": 1.955,
                            "Diesel_2": 1.715,
                        }
                    ]
                },
            )
        return httpx.Response(404)

    with create_http_client(transport=httpx.MockTransport(_nondaily_30d_handler)) as client:
        fb_nondaily = fetch_nl_cbs_80416ned(
            client,
            now_date=date(2026, 11, 20),
            sleep_fn=lambda _: None,
        )
    assert fallback_urls_nondaily == [expected_30d_url, expected_90d_url]
    assert fb_nondaily.ok is True
    assert fb_nondaily.data_date == "2026-09-20"


def test_fetch_all_national_feeds_bounded_concurrency_canonical_order_and_sequential_de() -> None:
    import threading
    import time

    from ets2_realism.fetch.national import (
        DE_TANKERKOENIG_URL,
        NL_CBS_80416NED_URL,
        fetch_all_national_feeds,
    )

    de_lock = threading.Lock()
    de_in_flight = 0
    de_peak = 0
    de_calls = 0
    nl_urls: list[str] = []

    def _handler(request: httpx.Request) -> httpx.Response:
        nonlocal de_in_flight, de_peak, de_calls
        url = str(request.url)
        if url.startswith(DE_TANKERKOENIG_URL):
            with de_lock:
                de_in_flight += 1
                de_calls += 1
                de_peak = max(de_peak, de_in_flight)
            try:
                time.sleep(0.01)
                return httpx.Response(
                    200,
                    json={"ok": True, "stations": [{"diesel": 1.65, "e5": 1.75, "isOpen": True}]},
                )
            finally:
                with de_lock:
                    de_in_flight -= 1
        if url.startswith(NL_CBS_80416NED_URL):
            nl_urls.append(url)
            return httpx.Response(
                200,
                json={
                    "value": [
                        {
                            "Perioden": "20261119",
                            "BenzineEuro95_1": 1.985,
                            "Diesel_2": 1.742,
                        }
                    ]
                },
            )
        return httpx.Response(500)

    with create_http_client(transport=httpx.MockTransport(_handler)) as client:
        for bad_workers in (0, 17, True):
            with pytest.raises(ValueError, match="max_workers"):
                fetch_all_national_feeds(client, max_workers=bad_workers, sleep_fn=lambda _: None)

        results = fetch_all_national_feeds(
            client,
            tankerkoenig_api_key="TEST_KEY_123",
            now_date=date(2026, 11, 20),
            max_workers=4,
            sleep_fn=lambda _: None,
        )

    assert [r.feed_name for r in results] == [
        "uk_desnz",
        "no_ssb_09654",
        "fr_economie_ods",
        "de_tankerkoenig",
        "es_miteco",
        "it_mimit",
        "nl_cbs_80416ned",
    ]
    by_name = {r.feed_name: r for r in results}
    assert by_name["de_tankerkoenig"].ok is True
    assert by_name["nl_cbs_80416ned"].ok is True
    assert de_calls == 5
    assert de_peak == 1  # de_tankerkoenig 5-city loop MUST remain strictly sequential
    assert nl_urls == [f"{NL_CBS_80416NED_URL}?$filter=Perioden%20ge%20'20261021'&$top=250"]


def test_fetch_nl_cbs_80416ned_90d_year_boundary_no_top_truncation_lo03() -> None:
    """LO-03: 90-day fallback crossing year boundary with 17 summary rows never truncates."""
    from datetime import timedelta

    from ets2_realism.fetch.national import (
        NL_CBS_80416NED_URL,
        _build_nl_cbs_url,  # pyright: ignore[reportPrivateUsage]
        fetch_nl_cbs_80416ned,
    )

    # Explicit 4-digit year zero-padding for pre-1000 dates and $top=250 cap
    assert _build_nl_cbs_url(date(999, 1, 5)) == (
        f"{NL_CBS_80416NED_URL}?$filter=Perioden%20ge%20'09990105'&$top=250"
    )

    anchor = date(2027, 2, 15)
    cutoff_30d = anchor - timedelta(days=30)
    cutoff_90d = anchor - timedelta(days=90)
    expected_30d = f"{NL_CBS_80416NED_URL}?$filter=Perioden%20ge%20'20270116'&$top=250"
    expected_90d = f"{NL_CBS_80416NED_URL}?$filter=Perioden%20ge%20'20261117'&$top=250"
    assert _build_nl_cbs_url(cutoff_30d) == expected_30d
    assert _build_nl_cbs_url(cutoff_90d) == expected_90d

    # Build 91 daily rows (20261117..20270215) plus 17 non-daily 2026 summary rows = 108 rows
    # sorted lexicographically by Perioden (so 2026JJ/KW/MM sit between 20261231 and 20270101).
    rows: list[dict[str, object]] = []
    cur = cutoff_90d
    while cur <= anchor:
        period = f"{cur.year:04d}{cur.month:02d}{cur.day:02d}"
        is_latest = cur == date(2027, 2, 14)
        rows.append(
            {
                "Perioden": period,
                "BenzineEuro95_1": 2.045 if is_latest else (None if cur == anchor else 1.950),
                "Diesel_2": 1.815 if is_latest else (None if cur == anchor else 1.710),
            }
        )
        cur += timedelta(days=1)

    for summary in (
        "2026JJ00",
        *(f"2026KW0{q}" for q in range(1, 5)),
        *(f"2026MM{m:02d}" for m in range(1, 13)),
    ):
        rows.append({"Perioden": summary, "BenzineEuro95_1": 9.999, "Diesel_2": 9.999})
    rows.sort(key=lambda r: str(r["Perioden"]))
    assert len(rows) == 108

    def _handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        top_str = request.url.params.get("$top")
        assert top_str is not None
        top_limit = int(top_str)
        if "'20270116'" in url:
            # 30-day window returns null observations, forcing 90-day fallback
            return httpx.Response(200, json={"value": []})
        if "'20261117'" in url:
            return httpx.Response(200, json={"value": rows[:top_limit]})
        return httpx.Response(404)

    with create_http_client(transport=httpx.MockTransport(_handler)) as client:
        res = fetch_nl_cbs_80416ned(client, now_date=anchor, sleep_fn=lambda _: None)

    assert res.ok is True
    assert res.data_date == "2027-02-14"
    assert res.quotes[0].prices_by_grade["petrol_95"] == pytest.approx(2.045)
    assert res.quotes[0].prices_by_grade["diesel"] == pytest.approx(1.815)


def test_shared_parsing_mixed_european_english_separators_and_calendar_dates() -> None:
    assert parse_positive_float("1.750,50") == pytest.approx(1750.5)
    assert parse_positive_float("1,750.50") == pytest.approx(1750.5)
    assert parse_positive_float("1,489") == pytest.approx(1.489)
    assert parse_positive_float("1.234.567") == pytest.approx(1234567.0)
    assert parse_positive_float("1,234,567") == pytest.approx(1234567.0)
    assert parse_positive_float("1 750,50") == pytest.approx(1750.5)
    assert parse_positive_float("-") is None
    assert parse_positive_float(True) is None

    assert extract_iso_date("2026-11-20") == "2026-11-20"
    assert extract_iso_date("20/11/2026 08:00:00") == "2026-11-20"
    assert extract_iso_date("2026-99-01") is None
    assert extract_iso_date("31/02/2026") is None


def test_parse_ec_wob_xlsx_blocks_zip_bomb_entry_cap_and_doctype_xxe() -> None:
    # 1. High-ratio ZIP bomb (> 64 MiB uncompressed in a tiny compressed .xlsx)
    bomb_buf = io.BytesIO()
    with zipfile.ZipFile(bomb_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "xl/sharedStrings.xml",
            b"<sst>" + (b" " * (EC_WOB_MAX_UNCOMPRESSED_BYTES + 1024)) + b"</sst>",
        )
    bomb_bytes = bomb_buf.getvalue()
    assert len(bomb_bytes) < 1_000_000  # tiny compressed archive well under 20 MiB cap
    with pytest.raises(ValueError, match="uncompressed"):
        parse_ec_wob_xlsx(bomb_bytes)

    # 2. OOXML member containing <!DOCTYPE / <!ENTITY declaration
    xxe_buf = io.BytesIO()
    with zipfile.ZipFile(xxe_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "xl/workbook.xml",
            b'<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>'
            b"<workbook/>",
        )
    with pytest.raises(ValueError, match="DOCTYPE/ENTITY"):
        parse_ec_wob_xlsx(xxe_buf.getvalue())

    # 3. Excess ZIP entry count (> EC_WOB_MAX_ZIP_ENTRIES)
    many_buf = io.BytesIO()
    with zipfile.ZipFile(many_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for i in range(EC_WOB_MAX_ZIP_ENTRIES + 5):
            zf.writestr(f"xl/sheet_{i}.xml", b"<x/>")
    with pytest.raises(ValueError, match="entry count"):
        parse_ec_wob_xlsx(many_buf.getvalue())


def test_ec_wob_rejects_ex_tax_only_landing_page_and_worksheet() -> None:
    ex_tax_html = (
        "<html><body>"
        '<a href="/document/download/abc123_en'
        '?filename=Weekly_Oil_Bulletin_Prices_without_taxes.xlsx">'
        "Weekly Oil Bulletin - Prices without taxes (XLSX)</a>"
        '<a href="/document/download/def456_en'
        '?filename=Weekly_Oil_Bulletin_Net_Price.xlsx">'
        "Weekly Oil Bulletin - Net price excl. duties</a>"
        "</body></html>"
    )
    with pytest.raises(ValueError, match="Could not discover"):
        discover_ec_wob_xlsx_url(ex_tax_html, EC_WOB_LANDING_URL)

    # Workbook with only a "Prices without taxes" sheet must be rejected
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Prices without taxes"
    ws.append(["Country", "Euro-super 95", "Automotive gas oil"])
    ws.append(["DE", 820.0, 810.0])
    buf = io.BytesIO()
    wb.save(buf)
    with pytest.raises(ValueError, match="no parseable"):
        parse_ec_wob_xlsx(buf.getvalue())


def test_collectors_fault_isolate_html_for_xlsx_millisecond_ts_and_nul_csv() -> None:
    from ets2_realism.fetch.national import (
        IT_MIMIT_URL,
        UK_DESNZ_LANDING_URL,
        fetch_it_mimit,
        fetch_uk_desnz,
    )

    # 1. HTTP 200 HTML maintenance page on EC WOB .xlsx download -> ok=False (not BadZipFile crash)
    xlsx_url = (
        "https://energy.ec.europa.eu/document/download/maint_en"
        "?filename=Weekly_Oil_Bulletin_Prices_with_taxes.xlsx"
    )
    landing_html = f'<a href="{xlsx_url}">Prices with taxes</a>'

    def _ec_html_handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == EC_WOB_LANDING_URL:
            return httpx.Response(200, text=landing_html)
        return httpx.Response(200, text="<html><body>503 Maintenance</body></html>")

    with create_http_client(transport=httpx.MockTransport(_ec_html_handler)) as client:
        ec_res = fetch_ec_weekly_oil_bulletin(client, sleep_fn=lambda _: None)
    assert ec_res.ok is False
    assert ec_res.error is not None

    # 2. fuel-prices.eu corrupt gzip (zlib.error) and NUL-byte CSV (csv.Error) isolate cleanly
    corrupt_gz = bytearray(
        gzip.compress(b"date,country_code,fuel,mean_eur\n2026-11-20,IS,diesel,1.845\n")
    )
    # Corrupt deflate payload bytes after the 10-byte gzip header to trigger zlib.error
    corrupt_gz[12] ^= 0xFF
    corrupt_gz[13] ^= 0xAA
    corrupt_gz_transport = httpx.MockTransport(
        lambda _req: httpx.Response(200, content=bytes(corrupt_gz))
    )
    with create_http_client(transport=corrupt_gz_transport) as client:
        gz_err_res = fetch_fuel_prices_eu(client, sleep_fn=lambda _: None)
    assert gz_err_res.ok is False
    assert gz_err_res.error is not None

    fp_nul_transport = httpx.MockTransport(
        lambda _req: httpx.Response(
            200,
            content=b"date,country_code,fuel,mean_eur\n2026-11-20,IS,diesel,\x001.845\n",
        )
    )
    with create_http_client(transport=fp_nul_transport) as client:
        fp_nul_res = fetch_fuel_prices_eu(client, sleep_fn=lambda _: None)
    assert fp_nul_res.ok is False
    assert fp_nul_res.error is not None

    # 3. NUL-byte CSV -> ok=False (not uncaught csv.Error) across UK DESNZ, IT MIMIT, FionnHughes
    uk_csv_url = "https://assets.publishing.service.gov.uk/media/bad/weekly_road_fuel_prices.csv"

    def _uk_nul_handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == UK_DESNZ_LANDING_URL:
            return httpx.Response(200, text=f'<a href="{uk_csv_url}">Weekly road fuel CSV</a>')
        return httpx.Response(200, content=b"Date,ULSP,ULSD\n16/11/2026,\x00138.4,142.9\n")

    with create_http_client(transport=httpx.MockTransport(_uk_nul_handler)) as client:
        uk_res = fetch_uk_desnz(client, sleep_fn=lambda _: None)
    assert uk_res.ok is False

    it_nul_transport = httpx.MockTransport(
        lambda _req: httpx.Response(
            200,
            content=(
                b"Estrazione del 2026-11-20\nid;descCarburante;prezzo;isSelf\n1;Gasolio;\x00;1\n"
            ),
        )
    )
    with create_http_client(transport=it_nul_transport) as client:
        it_res = fetch_it_mimit(client, sleep_fn=lambda _: None)
    assert it_res.ok is False
    assert IT_MIMIT_URL.startswith("https://")

    fh_nul_transport = httpx.MockTransport(
        lambda _req: httpx.Response(
            200,
            content=b"date,geo,product,price\n2026-11-16,DE,Diesel,\x001640\n",
        )
    )
    with create_http_client(transport=fh_nul_transport) as client:
        fh_res = fetch_fionnhughes_fallback(client, sleep_fn=lambda _: None)
    assert fh_res.ok is False


def test_fetch_no_ssb_09654_resolves_multi_metric_contentscode_and_rejects_extra_dim() -> None:
    from ets2_realism.fetch.national import NO_SSB_09654_URL, fetch_no_ssb_09654

    # ContentsCode has 2 series: idx 0 = Percent change, idx 1 = Average retail price
    multi_contents = {
        "id": ["Drivstoff", "ContentsCode", "Tid"],
        "size": [2, 2, 1],
        "dimension": {
            "Drivstoff": {
                "category": {
                    "index": {"01": 0, "02": 1},
                    "label": {
                        "01": "Unleaded gasoline 95 octane",
                        "02": "Auto diesel (dutiable)",
                    },
                }
            },
            "ContentsCode": {
                "category": {
                    "index": {"Endring": 0, "Pris": 1},
                    "label": {
                        "Endring": "Monthly percent change",
                        "Pris": "Average retail price (NOK/l)",
                    },
                }
            },
            "Tid": {
                "category": {
                    "index": {"2026M10": 0},
                    "label": {"2026M10": "2026M10"},
                }
            },
        },
        # [p95/Endring, p95/Pris, diesel/Endring, diesel/Pris]
        "value": [1.5, 22.10, 0.8, 21.30],
    }

    with create_http_client(
        transport=httpx.MockTransport(
            lambda req: (
                httpx.Response(200, json=multi_contents)
                if str(req.url) == NO_SSB_09654_URL
                else httpx.Response(404)
            )
        )
    ) as client:
        res = fetch_no_ssb_09654(client, sleep_fn=lambda _: None)

    assert res.ok is True
    assert res.quotes[0].prices_by_grade["petrol_95"] == pytest.approx(22.10)
    assert res.quotes[0].prices_by_grade["diesel"] == pytest.approx(21.30)

    # Unexpected multi-valued non-ContentsCode dimension -> ok=False
    bad_dim: dict[str, object] = {
        "id": ["Drivstoff", "Region", "Tid"],
        "size": [2, 2, 1],
        "dimension": {
            "Drivstoff": {
                "category": {
                    "index": {"01": 0, "02": 1},
                    "label": {
                        "01": "Unleaded gasoline 95 octane",
                        "02": "Auto diesel (dutiable)",
                    },
                }
            },
            "Region": {"category": {"index": {"01": 0, "02": 1}, "label": {"01": "A", "02": "B"}}},
            "Tid": {
                "category": {
                    "index": {"2026M10": 0},
                    "label": {"2026M10": "2026M10"},
                }
            },
        },
        "value": [1.5, 22.10, 0.8, 21.30],
    }
    with create_http_client(
        transport=httpx.MockTransport(lambda _req: httpx.Response(200, json=bad_dim))
    ) as client:
        bad_res = fetch_no_ssb_09654(client, sleep_fn=lambda _: None)
    assert bad_res.ok is False
    assert bad_res.error is not None and "multi-valued" in bad_res.error
