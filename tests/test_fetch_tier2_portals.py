"""100% offline tests for stdlib fetch/_html.py and guarded Tier 2 national portal scrapers."""

from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime
from typing import cast

import httpx
import openpyxl
import pytest

import ets2_realism.fetch as fetch_pkg
from ets2_realism.fetch._html import (
    TableExtractor,
    TextExtractor,
    Tier2EncodingError,
    decode_with_fallbacks,
    extract_html_tables,
    extract_html_text,
)
from ets2_realism.fetch.http import (
    TIER2_DEFAULT_MAX_RETRIES,
    TIER2_DEFAULT_TIMEOUT_SECONDS,
    create_http_client,
)
from ets2_realism.fetch.tier2_portals import (
    CH_BFS_LIK_URL,
    IS_GASVAKTIN_URL,
    MD_ANRE_URL,
    MK_ERC_URL,
    SA_ARAMCO_URL,
    TIER2_MAX_XLSX_BYTES,
    TIER2_MAX_XLSX_ROWS,
    TIER2_PORTAL_FEED_NAMES,
    Tier2RateLimitedError,
    Tier2SelectorDriftError,
    fetch_all_tier2_portals,
    fetch_ch_bfs_lik,
    fetch_is_gasvaktin,
    fetch_md_anre,
    fetch_mk_erc,
    fetch_sa_aramco,
    parse_ch_bfs_lik_xlsx,
)


def _no_sleep(_seconds: float) -> None:
    return None


def _mock_client(handler: httpx.MockTransport) -> httpx.Client:
    return create_http_client(transport=handler)


def _build_bfs_lik_xlsx(
    *,
    include_monat_sheet: bool = True,
    include_diesel_col: bool = True,
    populated_rows: bool = True,
) -> bytes:
    """Build an in-memory workbook matching the live-verified BFS DAM su-d-05.02.91 layout."""
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    if include_monat_sheet:
        ws.title = "Monat - Mois"
        ws.append(["Landesindex der Konsumentenpreise (LIK)"])
        ws.append(["Durchschnittspreise Energie / Prix moyens energie"])
        ws.append([])
        ws.append([None, "Heizöl / Mazout", "Treibstoff / Carburants", None, None])
        headers = [
            "Monat / Mois",
            "Heizöl extraleicht / Mazout",
            "Bleifrei 95 / sans plomb 95",
            "Bleifrei 98 / sans plomb 98",
        ]
        if include_diesel_col:
            headers.append("Diesel")
        ws.append(headers)
        units = [None, "100 l", "1 l", "1 l"]
        if include_diesel_col:
            units.append("1 l")
        ws.append(units)
        if populated_rows:
            row_sep: list[object] = [datetime(2026, 9, 1, 0, 0), 99.5, 2.08, 2.19]
            row_oct: list[object] = [datetime(2026, 10, 1, 0, 0), 101.2, 2.12, 2.23]
            if include_diesel_col:
                row_sep.append(2.35)
                row_oct.append(2.41)
            ws.append(row_sep)
            ws.append(row_oct)
        # Trailing future calendar months with None prices (live BFS DAM edge case)
        ws.append([datetime(2026, 11, 1, 0, 0), None, None, None, None][: len(headers)])
        ws.append([datetime(2026, 12, 1, 0, 0), None, None, None, None][: len(headers)])
        ws.append([None, None, None, None, "Quelle: LIK / Source: IPC"][: len(headers)])
    else:
        ws.title = "Info"
        ws.append(["No monthly sheet here"])

    # Distractor sheets that must be ignored
    ws_jahr = wb.create_sheet("Jahr - Année")
    ws_jahr.append(["Jahr / Année", "Bleifrei 95", "Diesel"])
    ws_jahr.append([datetime(2026, 1, 1, 0, 0), 9.99, 9.99])

    if include_monat_sheet:
        ws_info = wb.create_sheet("Info")
        ws_info.append(["BFS / OFS OPEN-BY"])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _build_xxe_xlsx() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe "boom">]><workbook/>',
        )
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Stdlib _html.py tests (D-06)
# ---------------------------------------------------------------------------


def test_extract_html_tables_strips_script_style_and_decodes_entities() -> None:
    html = """
    <html>
      <head>
        <style>table { color: red; } td { padding: 4px; }</style>
        <script>var hidden = "<table><tr><td>fake</td></tr></table>";</script>
      </head>
      <body>
        <table>
          <thead>
            <tr><th>Fuel&nbsp;Grade</th><th>Price &amp; Unit</th></tr>
          </thead>
          <tbody>
            <tr><td>Gasoline&nbsp;&nbsp;95</td><td>2.33<br/>SAR/L</td></tr>
            <tr><td>Diesel</td><td>1.79&nbsp;SAR</td></tr>
          </tbody>
        </table>
        <table>
          <tr><td>Outer</td><td><table><tr><td>Inner&nbsp;Cell</td></tr></table></td></tr>
        </table>
      </body>
    </html>
    """
    tables = extract_html_tables(html)
    assert len(tables) == 3
    assert tables[0] == [
        ["Fuel Grade", "Price & Unit"],
        ["Gasoline 95", "2.33 SAR/L"],
        ["Diesel", "1.79 SAR"],
    ]
    assert ["Inner Cell"] in tables[1]
    assert tables[2][0][0] == "Outer"

    parser = TableExtractor()
    parser.feed("<table><tr><td>A</td><td>B</td></tr></table>")
    parser.close()
    assert parser.tables == [[["A", "B"]]]


def test_extract_html_text_ignores_scripts_and_normalizes_blocks() -> None:
    html = """
    <html>
      <body>
        <style>.x { display: none; }</style>
        <script>console.log('ignored');</script>
        <h1>Fuel Prices</h1>
        <p>Benzina COR 95:   24,18&nbsp;lei/L</p>
        <div>Motorina standard: 21,05 lei/L</div>
      </body>
    </html>
    """
    blocks = extract_html_text(html)
    assert blocks == [
        "Fuel Prices",
        "Benzina COR 95: 24,18 lei/L",
        "Motorina standard: 21,05 lei/L",
    ]

    extractor = TextExtractor()
    extractor.feed("<p>Hello&nbsp;World</p>")
    extractor.close()
    assert extractor.blocks == ["Hello World"]


def test_decode_with_fallbacks_utf8_cp1251_and_error() -> None:
    cyrillic_line = "ЕУРОДИЗЕЛ: 76,50"
    utf8_bom = b"\xef\xbb\xbf" + cyrillic_line.encode("utf-8")
    assert decode_with_fallbacks(utf8_bom) == cyrillic_line

    cp1251 = cyrillic_line.encode("windows-1251")
    assert decode_with_fallbacks(cp1251) == cyrillic_line

    with pytest.raises(Tier2EncodingError):
        decode_with_fallbacks(cp1251, encodings=("utf-8",))

    with pytest.raises(Tier2EncodingError):
        decode_with_fallbacks(b"\x98\xff", encodings=("utf-8-sig", "windows-1251"))


# ---------------------------------------------------------------------------
# Circuit-breaker taxonomy tests (D-07)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("status_code", "expected_code"),
    [
        (403, "tier2_rate_limited"),
        (429, "tier2_rate_limited"),
        (503, "tier2_portal_outage"),
        (404, "tier2_portal_outage"),
    ],
)
def test_tier2_circuit_breaker_http_status_mapping(
    status_code: int,
    expected_code: str,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, request=request, text="blocked or unavailable")

    with _mock_client(httpx.MockTransport(handler)) as client:
        res = fetch_sa_aramco(client, sleep_fn=_no_sleep)

    assert res.ok is False
    assert res.tier == "tier2"
    assert res.region_scope == "global"
    assert res.error_code == expected_code
    assert res.quotes == []


def test_tier2_circuit_breaker_timeout_encoding_and_selector_drift() -> None:
    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    with _mock_client(httpx.MockTransport(timeout_handler)) as client:
        timeout_res = fetch_md_anre(client, sleep_fn=_no_sleep)
    assert timeout_res.ok is False
    assert timeout_res.tier == "tier2"
    assert timeout_res.error_code == "tier2_portal_outage"

    def bad_charset_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, request=request, content=b"\x98\xff\xfeinvalid")

    with _mock_client(httpx.MockTransport(bad_charset_handler)) as client:
        enc_res = fetch_sa_aramco(client, sleep_fn=_no_sleep)
    assert enc_res.ok is False
    assert enc_res.tier == "tier2"
    assert enc_res.error_code == "tier2_encoding_error"

    def drift_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            request=request,
            text="<html><body><p>Portal redesigned with no fuel schedule</p></body></html>",
        )

    with _mock_client(httpx.MockTransport(drift_handler)) as client:
        drift_res = fetch_sa_aramco(client, sleep_fn=_no_sleep)
    assert drift_res.ok is False
    assert drift_res.tier == "tier2"
    assert drift_res.error_code == "tier2_selector_drift"

    assert issubclass(Tier2RateLimitedError, RuntimeError)
    assert issubclass(Tier2SelectorDriftError, ValueError)


# ---------------------------------------------------------------------------
# 5 Active Tier 2 collectors: IS, CH, MD, MK, SA
# ---------------------------------------------------------------------------


def test_fetch_is_gasvaktin_median_and_drift() -> None:
    payload = {
        "timestampPriceChanges": "2026-11-24T08:00:00.000",
        "stations": [
            {"key": "st1", "bensin95": 309.5, "diesel": 318.0},
            {"key": "st2", "bensin95": 312.0, "diesel": 321.5},
            {"key": "st3", "bensin95": 999.0, "diesel": 320.0},
            {"key": "st4", "bensin95": None, "diesel": -5.0},
        ],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == IS_GASVAKTIN_URL
        return httpx.Response(200, request=request, text=json.dumps(payload))

    with _mock_client(httpx.MockTransport(handler)) as client:
        res = fetch_is_gasvaktin(client, sleep_fn=_no_sleep)

    assert res.ok is True
    assert res.tier == "tier2"
    assert res.region_scope == "global"
    assert res.data_date == "2026-11-24"
    assert len(res.quotes) == 1
    q = res.quotes[0]
    assert q.iso2 == "IS"
    assert q.currency == "ISK"
    assert q.source == "is_gasvaktin"
    assert "MIT" in q.license
    assert q.prices_by_grade["petrol_95"] == pytest.approx(312.0)
    assert q.prices_by_grade["diesel"] == pytest.approx(320.0)

    def drift_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, request=request, text='{"stations": []}')

    with _mock_client(httpx.MockTransport(drift_handler)) as client:
        drift = fetch_is_gasvaktin(client, sleep_fn=_no_sleep)
    assert drift.ok is False
    assert drift.error_code == "tier2_selector_drift"


def test_fetch_ch_bfs_lik_dam_xlsx_live_layout_drift_and_security() -> None:
    assert (
        CH_BFS_LIK_URL
        == "https://dam-api.bfs.admin.ch/hub/api/dam/assets/orderNr:su-d-05.02.91/master"
    )
    xlsx_bytes = _build_bfs_lik_xlsx()

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert str(request.url) == CH_BFS_LIK_URL
        return httpx.Response(200, request=request, content=xlsx_bytes)

    with _mock_client(httpx.MockTransport(handler)) as client:
        res = fetch_ch_bfs_lik(client, sleep_fn=_no_sleep)

    assert res.ok is True
    assert res.tier == "tier2"
    assert res.region_scope == "global"
    assert res.data_date == "2026-10-01"
    assert len(res.quotes) == 1
    q = res.quotes[0]
    assert q.iso2 == "CH"
    assert q.currency == "CHF"
    assert q.source == "ch_bfs_lik"
    assert q.license == "Swiss Open Data (BFS/LIK, OPEN-BY)"
    assert q.prices_by_grade["petrol_95"] == pytest.approx(2.12)
    assert q.prices_by_grade["petrol_98"] == pytest.approx(2.23)
    assert q.prices_by_grade["diesel"] == pytest.approx(2.41)

    # Drift: missing 'Monat - Mois' sheet, missing Diesel column, all-None rows
    for bad_xlsx in (
        _build_bfs_lik_xlsx(include_monat_sheet=False),
        _build_bfs_lik_xlsx(include_diesel_col=False),
        _build_bfs_lik_xlsx(populated_rows=False),
    ):

        def _bad_handler(request: httpx.Request, payload: bytes = bad_xlsx) -> httpx.Response:
            return httpx.Response(200, request=request, content=payload)

        with _mock_client(httpx.MockTransport(_bad_handler)) as client:
            drift_res = fetch_ch_bfs_lik(client, sleep_fn=_no_sleep)
        assert drift_res.ok is False
        assert drift_res.error_code == "tier2_selector_drift"

    # OOXML XXE attack blocked via validate_ooxml_zip_safety()
    xxe_bytes = _build_xxe_xlsx()

    def xxe_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, request=request, content=xxe_bytes)

    with _mock_client(httpx.MockTransport(xxe_handler)) as client:
        res_xxe = fetch_ch_bfs_lik(client, sleep_fn=_no_sleep)
    assert res_xxe.ok is False
    assert res_xxe.error_code == "tier2_portal_outage"

    # Oversized payload rejected directly by parse_ch_bfs_lik_xlsx()
    with pytest.raises(ValueError, match="TIER2_MAX_XLSX_BYTES"):
        parse_ch_bfs_lik_xlsx(b"x" * (TIER2_MAX_XLSX_BYTES + 1))


def test_fetch_md_anre_html_and_drift() -> None:
    html = """
    <html><body>
      <div class="price-box">
        <h3>Prețuri maximale de comercializare cu amănuntul (25.11.2026)</h3>
        <table>
          <tr><td>Benzina COR 95</td><td>24,18 lei/L</td></tr>
          <tr><td>Motorina standard</td><td>21,05 lei/L</td></tr>
        </table>
      </div>
    </body></html>
    """

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == MD_ANRE_URL
        return httpx.Response(200, request=request, text=html)

    with _mock_client(httpx.MockTransport(handler)) as client:
        res = fetch_md_anre(client, sleep_fn=_no_sleep)

    assert res.ok is True
    assert res.tier == "tier2"
    assert res.data_date == "2026-11-25"
    assert len(res.quotes) == 1
    q = res.quotes[0]
    assert q.iso2 == "MD"
    assert q.currency == "MDL"
    assert q.source == "md_anre"
    assert q.prices_by_grade["petrol_95"] == pytest.approx(24.18)
    assert q.prices_by_grade["diesel"] == pytest.approx(21.05)

    def drift_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, request=request, text="<html><body>Empty page</body></html>")

    with _mock_client(httpx.MockTransport(drift_handler)) as client:
        drift = fetch_md_anre(client, sleep_fn=_no_sleep)
    assert drift.ok is False
    assert drift.error_code == "tier2_selector_drift"


def test_fetch_mk_erc_cyrillic_and_latin_html() -> None:
    html = """
    <html><body>
      <h2>Малопродажни цени на нафтени деривати од 24.11.2026</h2>
      <table>
        <tr><th>Дериват</th><th>Цена (ден/л)</th></tr>
        <tr><td>ЕУРОСУПЕР БС - 95</td><td>82,00</td></tr>
        <tr><td>ЕУРОСУПЕР БС - 98</td><td>84,50</td></tr>
        <tr><td>ЕУРОДИЗЕЛ БС (Д-\u0415 V)</td><td>76,50</td></tr>
      </table>
    </body></html>
    """

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == MK_ERC_URL
        return httpx.Response(200, request=request, text=html)

    with _mock_client(httpx.MockTransport(handler)) as client:
        res = fetch_mk_erc(client, sleep_fn=_no_sleep)

    assert res.ok is True
    assert res.tier == "tier2"
    assert res.data_date == "2026-11-24"
    q = res.quotes[0]
    assert q.iso2 == "MK"
    assert q.currency == "MKD"
    assert q.source == "mk_erc"
    assert q.prices_by_grade["petrol_95"] == pytest.approx(82.00)
    assert q.prices_by_grade["petrol_98"] == pytest.approx(84.50)
    assert q.prices_by_grade["diesel"] == pytest.approx(76.50)


def test_fetch_sa_aramco_card_blocks_kerosene_safe_label_fallback_table_and_waf() -> None:
    # 1. Live Aramco price-before-label card layout (Diesel must be 1.79, NOT Kerosene 1.75!)
    card_html = """
    <html><body>
      <h2>Prices for the month of November 2026 (﷼ /liter)</h2>
      <div class="card"><h3>2.18</h3><p>Gasoline 91</p></div>
      <div class="card"><h3>2.33</h3><p>Gasoline 95</p></div>
      <div class="card"><h3>5.09</h3><p>Gasoline 98</p></div>
      <div class="card"><h3>1.79</h3><p>Diesel</p></div>
      <div class="card"><h3>1.75</h3><p>Kerosene</p></div>
    </body></html>
    """

    def card_handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == SA_ARAMCO_URL
        return httpx.Response(200, request=request, text=card_html)

    with _mock_client(httpx.MockTransport(card_handler)) as client:
        res_card = fetch_sa_aramco(client, sleep_fn=_no_sleep)

    assert res_card.ok is True
    assert res_card.data_date == "2026-11-01"
    q_card = res_card.quotes[0]
    assert q_card.iso2 == "SA"
    assert q_card.currency == "SAR"
    assert q_card.source == "sa_aramco"
    assert q_card.prices_by_grade["petrol_92"] == pytest.approx(2.18)
    assert q_card.prices_by_grade["petrol_95"] == pytest.approx(2.33)
    assert q_card.prices_by_grade["petrol_98"] == pytest.approx(5.09)
    assert q_card.prices_by_grade["diesel"] == pytest.approx(1.79)
    assert "kerosene" not in str(q_card.prices_by_grade).lower()

    # 2. Label-before-price fallback (only when Pass 2 yields zero grades) + Kerosene skipped
    label_first_html = """
    <html><body>
      <h2>Prices for the month of November 2026</h2>
      <div><p>Gasoline 91</p><p>2.18 SAR/L</p></div>
      <div><p>Gasoline 95</p><p>2.33 SAR</p></div>
      <div><p>Diesel</p><p>1.79 ﷼ /liter</p></div>
      <div><p>Kerosene</p><p>1.75 SAR</p></div>
    </body></html>
    """

    def label_first_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, request=request, text=label_first_html)

    with _mock_client(httpx.MockTransport(label_first_handler)) as client:
        res_lf = fetch_sa_aramco(client, sleep_fn=_no_sleep)
    assert res_lf.ok is True
    assert res_lf.quotes[0].prices_by_grade["petrol_92"] == pytest.approx(2.18)
    assert res_lf.quotes[0].prices_by_grade["petrol_95"] == pytest.approx(2.33)
    assert res_lf.quotes[0].prices_by_grade["diesel"] == pytest.approx(1.79)

    # 3. Octane digits (91/95/98) and month-year headers are NEVER captured as prices
    octane_only_html = """
    <html><body>
      <h2>Prices for November 2026</h2>
      <p>Gasoline 91</p>
      <p>Gasoline 95</p>
      <p>Gasoline 98</p>
      <p>Diesel</p>
      <p>Kerosene</p>
    </body></html>
    """

    def octane_only_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, request=request, text=octane_only_html)

    with _mock_client(httpx.MockTransport(octane_only_handler)) as client:
        res_octane = fetch_sa_aramco(client, sleep_fn=_no_sleep)
    assert res_octane.ok is False
    assert res_octane.error_code == "tier2_selector_drift"

    # 4. Backwards-compatible HTML table layout
    table_html = """
    <html><body>
      <h2>Retail Fuel Prices - November 2026</h2>
      <table>
        <tr><th>Product</th><th>Price (SAR/Liter)</th></tr>
        <tr><td>Gasoline 91</td><td>2.18</td></tr>
        <tr><td>Gasoline 95</td><td>2.33</td></tr>
        <tr><td>Gasoline 98</td><td>2.88</td></tr>
        <tr><td>Diesel</td><td>1.15</td></tr>
        <tr><td>Kerosene</td><td>1.75</td></tr>
      </table>
    </body></html>
    """

    def table_handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == SA_ARAMCO_URL
        return httpx.Response(200, request=request, text=table_html)

    with _mock_client(httpx.MockTransport(table_handler)) as client:
        res_tbl = fetch_sa_aramco(client, sleep_fn=_no_sleep)

    assert res_tbl.ok is True
    assert res_tbl.data_date == "2026-11-01"
    q_tbl = res_tbl.quotes[0]
    assert q_tbl.prices_by_grade["petrol_92"] == pytest.approx(2.18)
    assert q_tbl.prices_by_grade["petrol_95"] == pytest.approx(2.33)
    assert q_tbl.prices_by_grade["petrol_98"] == pytest.approx(2.88)
    assert q_tbl.prices_by_grade["diesel"] == pytest.approx(1.15)

    # 5. Akamai WAF HTTP 403 -> tier2_rate_limited
    def waf_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, request=request, text="Akamai WAF")

    with _mock_client(httpx.MockTransport(waf_handler)) as client:
        res_403 = fetch_sa_aramco(client, sleep_fn=_no_sleep)
    assert res_403.ok is False
    assert res_403.error_code == "tier2_rate_limited"


def test_fetch_all_tier2_portals_exact_5_active_feeds_budget_concurrency_and_exports() -> None:
    attempts_by_url: dict[str, int] = {}
    recorded_timeouts: list[object] = []

    def fail_handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        attempts_by_url[url] = attempts_by_url.get(url, 0) + 1
        recorded_timeouts.append(request.extensions.get("timeout"))
        return httpx.Response(503, request=request, text="down")

    with _mock_client(httpx.MockTransport(fail_handler)) as client:
        results_seq = fetch_all_tier2_portals(client, max_workers=1, sleep_fn=_no_sleep)

    expected_order = ["is_gasvaktin", "ch_bfs_lik", "md_anre", "mk_erc", "sa_aramco"]
    assert [r.feed_name for r in results_seq] == expected_order
    assert frozenset(expected_order) == TIER2_PORTAL_FEED_NAMES
    assert TIER2_DEFAULT_TIMEOUT_SECONDS == 10.0
    assert TIER2_DEFAULT_MAX_RETRIES == 1

    # Default max_retries=1 => exactly 2 attempts per failing portal
    assert len(attempts_by_url) == 5
    assert all(count == TIER2_DEFAULT_MAX_RETRIES + 1 for count in attempts_by_url.values())
    # Default per-request timeout=10.0s forwarded onto every Tier 2 request
    assert recorded_timeouts
    for ext_timeout in recorded_timeouts:
        assert isinstance(ext_timeout, dict)
        timeout_map = cast("dict[str, object]", ext_timeout)
        assert timeout_map.get("read") == pytest.approx(TIER2_DEFAULT_TIMEOUT_SECONDS)

    # Retired 5 Tier 2 portals and Tier 3 WAF portals are completely absent
    for excluded in (
        "ru_rosstat",
        "ae_moei",
        "il_moe",
        "ng_nbs",
        "za_dmre_cef",
        "ke_epra",
        "id_pertamina",
        "jo_memr",
        "eg_fapc",
    ):
        assert excluded not in TIER2_PORTAL_FEED_NAMES
        assert not hasattr(fetch_pkg, f"fetch_{excluded}")

    for removed_symbol in (
        "RU_ROSSTAT_URL",
        "AE_MOEI_URL",
        "IL_MOE_URL",
        "NG_NBS_URL",
        "ZA_DMRE_CEF_URL",
    ):
        assert not hasattr(fetch_pkg, removed_symbol)

    for added_symbol in (
        "DEFAULT_FETCH_MAX_WORKERS",
        "DEFAULT_MAX_CONCURRENT_PER_HOST",
        "EU27_ISO2S",
        "MAX_FETCH_WORKERS",
        "TIER2_DEFAULT_MAX_RETRIES",
        "TIER2_DEFAULT_TIMEOUT_SECONDS",
        "validate_max_workers",
    ):
        assert hasattr(fetch_pkg, added_symbol)
        assert added_symbol in fetch_pkg.__all__

    # Concurrent max_workers=4 preserves exact canonical ordering
    with _mock_client(httpx.MockTransport(fail_handler)) as client:
        results_par = fetch_all_tier2_portals(client, max_workers=4, sleep_fn=_no_sleep)
    assert [r.feed_name for r in results_par] == expected_order
    assert all(r.tier == "tier2" and r.region_scope == "global" and not r.ok for r in results_par)


def test_tier2_corrupt_deflate_and_utf16_xxe_isolated_by_circuit_breaker_hi02() -> None:
    """HI-02: Corrupt deflate stream (zlib.error) and UTF-16 XXE never crash CH BFS guarded run."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("xl/workbook.xml", b"<workbook>" + b"Z" * 256 + b"</workbook>")
    raw = bytearray(buf.getvalue())
    offset = 30 + int.from_bytes(raw[26:28], "little") + int.from_bytes(raw[28:30], "little")
    raw[offset] = 0x06
    corrupt_zip = bytes(raw)

    def _corrupt_handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == CH_BFS_LIK_URL
        return httpx.Response(200, request=request, content=corrupt_zip)

    with _mock_client(httpx.MockTransport(_corrupt_handler)) as client:
        res_corrupt = fetch_ch_bfs_lik(client, sleep_fn=_no_sleep)
    assert res_corrupt.ok is False
    assert res_corrupt.error_code == "tier2_portal_outage"
    assert res_corrupt.error is not None

    xxe_buf = io.BytesIO()
    with zipfile.ZipFile(xxe_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE a [<!ENTITY b "c">]><wb/>'.encode(
                "utf-16"
            ),
        )
    utf16_xxe = xxe_buf.getvalue()

    def _xxe_handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == CH_BFS_LIK_URL
        return httpx.Response(200, request=request, content=utf16_xxe)

    with _mock_client(httpx.MockTransport(_xxe_handler)) as client:
        res_xxe = fetch_ch_bfs_lik(client, sleep_fn=_no_sleep)
    assert res_xxe.ok is False
    assert res_xxe.error is not None
    assert "DOCTYPE" in res_xxe.error or "ENTITY" in res_xxe.error


def test_table_extractor_flushes_unclosed_table_on_close_md07() -> None:
    """MD-07: TableExtractor.close() flushes unclosed <table>/<tr>/<td> frames."""
    unclosed = "<table><tr><td>Diesel</td><td>1.79</td></tr>"
    assert extract_html_tables(unclosed) == [[["Diesel", "1.79"]]]
    nested_unclosed = "<table><tr><td>Outer</td></tr><table><tr><td>Inner</td><td>1.99</td></tr>"
    tables = extract_html_tables(nested_unclosed)
    assert [["Inner", "1.99"]] in tables
    assert [["Outer"]] in tables


def test_tier2_empty_row_cap_and_md_anre_intermediate_unit_column_md03_lo01() -> None:
    """MD-03 & LO-01: Empty-row XLSX cap on CH BFS and MD ANRE row[1:] unit-column scanning."""
    # 1. Empty-row XLSX cap: header/data past TIER2_MAX_XLSX_ROWS empty rows is NOT scanned
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Monat - Mois"
    ws.cell(row=1, column=1, value="Monat / Mois")
    ws.cell(row=1, column=2, value="Bleifrei 95 / sans plomb 95")
    ws.cell(row=1, column=3, value="Diesel")
    ws.cell(row=TIER2_MAX_XLSX_ROWS + 10, column=1, value=datetime(2026, 10, 1, 0, 0))
    ws.cell(row=TIER2_MAX_XLSX_ROWS + 10, column=2, value=2.12)
    ws.cell(row=TIER2_MAX_XLSX_ROWS + 10, column=3, value=2.41)
    buf = io.BytesIO()
    wb.save(buf)
    sparse_xlsx = buf.getvalue()

    def _sparse_handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == CH_BFS_LIK_URL
        return httpx.Response(200, request=request, content=sparse_xlsx)

    with _mock_client(httpx.MockTransport(_sparse_handler)) as client:
        sparse_res = fetch_ch_bfs_lik(client, sleep_fn=_no_sleep)
    assert sparse_res.ok is False
    assert sparse_res.error_code == "tier2_selector_drift"

    # 2. MD ANRE scans row[1:] when an intermediate unit column appears before the price
    anre_html = (
        "<html><body><p>18.11.2026</p><table>"
        "<tr><td>Benzina COR 95</td><td>lei/L</td><td>24,18</td></tr>"
        "<tr><td>Motorina standard</td><td>lei/L</td><td>21,76</td></tr>"
        "</table></body></html>"
    )

    def _md_handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == MD_ANRE_URL
        return httpx.Response(200, request=request, text=anre_html)

    with _mock_client(httpx.MockTransport(_md_handler)) as client:
        md_res = fetch_md_anre(client, sleep_fn=_no_sleep)
    assert md_res.ok is True
    assert md_res.quotes[0].prices_by_grade["petrol_95"] == pytest.approx(24.18)
    assert md_res.quotes[0].prices_by_grade["diesel"] == pytest.approx(21.76)


def test_fetch_sa_aramco_intro_prose_and_bare_year_cannot_shift_grades_or_bleed_kerosene_md03() -> (
    None
):
    """MD-03: Intro prose mentioning fuel names and bare 4-digit years never invert orientation."""
    # 1. Price-first cards preceded by intro prose mentioning all fuel names + bare year block
    intro_price_first_html = """
    <html><body>
      <h2>Prices for the month of November 2026 (﷼ /liter)</h2>
      <div>2026</div>
      <p>Current retail prices for Gasoline 91, Gasoline 95, Gasoline 98, Diesel, and Kerosene:</p>
      <div class="card"><h3>2.18</h3><p>Gasoline 91</p></div>
      <div class="card"><h3>2.33</h3><p>Gasoline 95</p></div>
      <div class="card"><h3>5.09</h3><p>Gasoline 98</p></div>
      <div class="card"><h3>1.79</h3><p>Diesel</p></div>
      <div class="card"><h3>1.75</h3><p>Kerosene</p></div>
    </body></html>
    """

    def _intro_handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == SA_ARAMCO_URL
        return httpx.Response(200, request=request, text=intro_price_first_html)

    with _mock_client(httpx.MockTransport(_intro_handler)) as client:
        res = fetch_sa_aramco(client, sleep_fn=_no_sleep)

    assert res.ok is True
    assert res.data_date == "2026-11-01"
    prices = res.quotes[0].prices_by_grade
    assert prices == {
        "petrol_92": pytest.approx(2.18),
        "petrol_95": pytest.approx(2.33),
        "petrol_98": pytest.approx(5.09),
        "diesel": pytest.approx(1.79),
    }

    # 2. Label-first cards preceded by bare 4-digit year ("2026") must not flip orientation
    bare_year_label_first_html = """
    <html><body>
      <h2>November 2026 Retail Schedule</h2>
      <div>2026</div>
      <div><p>Gasoline 91</p><p>2.18 SAR/L</p></div>
      <div><p>Gasoline 95</p><p>2.33 SAR/L</p></div>
      <div><p>Gasoline 98</p><p>5.09 SAR/L</p></div>
      <div><p>Diesel</p><p>1.79 SAR/L</p></div>
      <div><p>Kerosene</p><p>1.75 SAR/L</p></div>
    </body></html>
    """

    def _year_lf_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, request=request, text=bare_year_label_first_html)

    with _mock_client(httpx.MockTransport(_year_lf_handler)) as client:
        res_lf = fetch_sa_aramco(client, sleep_fn=_no_sleep)

    assert res_lf.ok is True
    assert res_lf.quotes[0].prices_by_grade == {
        "petrol_92": pytest.approx(2.18),
        "petrol_95": pytest.approx(2.33),
        "petrol_98": pytest.approx(5.09),
        "diesel": pytest.approx(1.79),
    }

    # 3. Bare 4-digit year alone paired with fuel labels must NEVER be parsed as a price
    year_only_html = """
    <html><body>
      <div>2025</div>
      <p>Diesel</p>
      <div>2026</div>
      <p>Gasoline 95</p>
    </body></html>
    """

    def _year_only_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, request=request, text=year_only_html)

    with _mock_client(httpx.MockTransport(_year_only_handler)) as client:
        res_year = fetch_sa_aramco(client, sleep_fn=_no_sleep)

    assert res_year.ok is False
    assert res_year.error_code == "tier2_selector_drift"
