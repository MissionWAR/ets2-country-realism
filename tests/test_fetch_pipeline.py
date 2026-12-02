"""100% offline integration tests for run_price_fetch(), outage/staleness policy, CLI & lockfile."""

from __future__ import annotations

import io
import json
import pathlib
import threading
import time
from datetime import UTC, date, datetime
from typing import cast

import httpx
import openpyxl
import pytest

from ets2_realism.baseline.models import CountriesBaseline
from ets2_realism.cli import build_parser, main
from ets2_realism.fetch.ec_bulletin import (
    EC_WOB_LANDING_URL,
    FIONNHUGHES_CSV_URL,
    FUEL_PRICES_EU_URL,
)
from ets2_realism.fetch.fx import (
    CBR_DAILY_XML_URL,
    ECB_DAILY_XML_URL,
    FAWAZ_CLOUDFLARE_URL,
    FAWAZ_JSDELIVR_URL,
)
from ets2_realism.fetch.global_tier1 import (
    AR_ENERGIA_CKAN_PRIMARY_URL,
    BR_ANP_DIESEL_GNV_URL,
    BR_ANP_GASOLINA_ETANOL_URL,
    CL_CNE_V4_URL,
    CO_SICOM_CATALOG_URL,
    JP_METI_LANDING_URL,
    KR_OPINET_URL,
    MY_OPENDOSM_URL,
    US_EIA_V2_URL,
    gallon_to_liter,
)
from ets2_realism.fetch.http import (
    DEFAULT_FETCH_MAX_WORKERS,
    MAX_FETCH_WORKERS,
    TIER2_DEFAULT_MAX_RETRIES,
    TIER2_DEFAULT_TIMEOUT_SECONDS,
)
from ets2_realism.fetch.national import (
    DE_TANKERKOENIG_URL,
    ES_MITECO_URL,
    FR_ECONOMIE_URL,
    IT_MIMIT_URL,
    NL_CBS_80416NED_URL,
    NO_SSB_09654_URL,
    UK_DESNZ_LANDING_URL,
)
from ets2_realism.fetch.pipeline import run_price_fetch
from ets2_realism.fetch.tier2_portals import (
    CH_BFS_LIK_URL,
    IS_GASVAKTIN_URL,
    MD_ANRE_URL,
    MK_ERC_URL,
    SA_ARAMCO_URL,
)
from ets2_realism.normalize.currencies import (
    ALL_LOCKFILE_TERRITORY_ISO2S,
    ALL_REFERENCE_FX_RATES,
    ALL_TERRITORY_CURRENCIES,
    ECB_COVERED_CURRENCIES,
    TIER3_CURATED_BASELINE_SOURCE,
)
from ets2_realism.normalize.lockfile import (
    BASELINE_SEEDED_SOURCE,
    PROMODS_CURATED_SEED_SOURCE,
    RETIRED_LIVE_SOURCES,
    load_prices_lockfile,
    seed_initial_lockfile,
    write_prices_lockfile,
)
from ets2_realism.normalize.models import CANONICAL_FUEL_GRADES

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
BASELINE_DIR = REPO_ROOT / "data" / "baselines" / "ets2_1.62_def"
COMMITTED_LOCK_PATH = REPO_ROOT / "state" / "prices.lock.json"

_RATES: dict[str, float] = {
    "ALL": 98.5,
    "BAM": 1.95583,
    "CHF": 0.94,
    "CZK": 25.2,
    "DKK": 7.46,
    "GBP": 0.84,
    "HUF": 400.0,
    "ISK": 148.0,
    "MKD": 61.5,
    "NOK": 11.7,
    "PLN": 4.30,
    "RON": 4.97,
    "RSD": 117.1,
    "RUB": 95.0,
    "SEK": 11.4,
    "TRY": 36.5,
}

_EU27_ROWS: list[tuple[str, float, float, float | None]] = [
    ("AT", 1600.0, 1580.0, 910.0),
    ("BE", 1650.0, 1680.0, 745.0),
    ("BG", 1300.0, 1310.0, 620.0),
    ("CY", 1450.0, 1510.0, None),
    ("CZ", 1465.0, 1480.0, 690.0),
    ("DE", 1740.0, 1640.0, 995.0),
    ("DK", 1915.0, 1785.0, None),
    ("EE", 1620.0, 1580.0, 780.0),
    ("EL", 1810.0, 1595.0, 890.0),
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


def _make_ec_xlsx(
    *,
    de_diesel_per_1000l: float = 1640.0,
    de_lpg_per_1000l: float | None = 995.0,
    obs_date: date = date(2026, 11, 16),
) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Prices with taxes"
    ws.append(["Weekly Oil Bulletin"])
    ws.append(["Date", obs_date])
    ws.append(["Country", "Euro-super 95", "Automotive gas oil", "LPG - motor fuel"])
    for code, p95, diesel, lpg in _EU27_ROWS:
        d_val = de_diesel_per_1000l if code == "DE" else diesel
        l_val = de_lpg_per_1000l if code == "DE" else lpg
        ws.append([code, p95, d_val, l_val])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _make_ecb_xml() -> bytes:
    cubes = "\n".join(
        f'<Cube currency="{c}" rate="{_RATES[c]}"/>' for c in sorted(ECB_COVERED_CURRENCIES)
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<gesmes:Envelope xmlns:gesmes="http://www.gesmes.org/xml/2002-08-01" '
        'xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref">'
        f'<Cube><Cube time="2026-11-20">{cubes}</Cube></Cube>'
        "</gesmes:Envelope>"
    ).encode()


def _make_cbr_xml() -> bytes:
    return (
        '<?xml version="1.0" encoding="windows-1251"?>\n'
        '<ValCurs Date="20.11.2026">'
        '<Valute ID="R01239"><CharCode>EUR</CharCode><Nominal>1</Nominal>'
        "<Value>95,0000</Value><VunitRate>95,0000</VunitRate></Valute>"
        "</ValCurs>"
    ).encode("windows-1251")


def _pipeline_transport(
    *,
    fail_all_tier1: bool = False,
    fail_es: bool = False,
    fail_ec_wob: bool = False,
    de_diesel_per_1000l: float = 1640.0,
    de_lpg_per_1000l: float | None = 995.0,
    de_tankerkoenig_diesel: float = 1.659,
    ec_obs_date: date = date(2026, 11, 16),
) -> httpx.MockTransport:
    ec_xlsx_url = (
        "https://energy.ec.europa.eu/document/download/test_uuid_en"
        "?filename=Weekly_Oil_Bulletin_Prices_with_taxes.xlsx"
    )
    uk_csv_url = "https://assets.publishing.service.gov.uk/media/test/weekly_road_fuel_prices.csv"
    xlsx_bytes = _make_ec_xlsx(
        de_diesel_per_1000l=de_diesel_per_1000l,
        de_lpg_per_1000l=de_lpg_per_1000l,
        obs_date=ec_obs_date,
    )

    def _handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        # FX endpoints
        if url.startswith("https://api.frankfurter.dev/v2/rates"):
            return httpx.Response(
                200,
                json=[
                    {"date": "2026-11-20", "base": "EUR", "quote": c, "rate": r}
                    for c, r in sorted(_RATES.items())
                ],
            )
        if url == ECB_DAILY_XML_URL:
            return httpx.Response(200, content=_make_ecb_xml())
        if url in {FAWAZ_JSDELIVR_URL, FAWAZ_CLOUDFLARE_URL}:
            return httpx.Response(
                200,
                json={"date": "2026-11-20", "eur": {c.lower(): r for c, r in _RATES.items()}},
            )
        if url == CBR_DAILY_XML_URL:
            return httpx.Response(200, content=_make_cbr_xml())

        # Fuel endpoints
        if url == EC_WOB_LANDING_URL:
            if fail_all_tier1 or fail_ec_wob:
                return httpx.Response(503, text="ec wob down")
            return httpx.Response(
                200,
                text=(
                    '<a href="/document/download/test_uuid_en'
                    '?filename=Weekly_Oil_Bulletin_Prices_with_taxes.xlsx">'
                    "Prices with taxes</a>"
                ),
            )
        if url == ec_xlsx_url:
            if fail_all_tier1 or fail_ec_wob:
                return httpx.Response(503)
            return httpx.Response(200, content=xlsx_bytes)
        if url == FIONNHUGHES_CSV_URL:
            if fail_all_tier1:
                return httpx.Response(503)
            return httpx.Response(
                200,
                text=(
                    "date,geo,product,price\n"
                    "2026-11-16,EL,Euro-super 95,1810.0\n"
                    "2026-11-16,EL,Automotive gas oil,1595.0\n"
                ),
            )
        if url == FUEL_PRICES_EU_URL:
            return httpx.Response(
                200,
                text=(
                    "date,country_code,fuel,mean_eur,median_eur,flag,source_terms\n"
                    "2026-11-20,IS,sp95,1.810,1.810,,MIT\n"
                    "2026-11-20,IS,diesel,1.840,1.840,,MIT\n"
                ),
            )
        if url == UK_DESNZ_LANDING_URL:
            if fail_all_tier1:
                return httpx.Response(503)
            return httpx.Response(
                200,
                text=f'<a href="{uk_csv_url}">Weekly road fuel prices (CSV)</a>',
            )
        if url == uk_csv_url:
            if fail_all_tier1:
                return httpx.Response(503)
            return httpx.Response(
                200,
                text=(
                    "Date,ULSP: Pump price in pence/litre,ULSD: Pump price in pence/litre\n"
                    "16/11/2026,138.4,142.9\n"
                ),
            )
        if url == NO_SSB_09654_URL:
            if fail_all_tier1:
                return httpx.Response(503)
            return httpx.Response(
                200,
                json={
                    "id": ["Drivstoff", "Tid"],
                    "size": [2, 1],
                    "dimension": {
                        "Drivstoff": {
                            "category": {
                                "index": {"01": 0, "02": 1},
                                "label": {"01": "Gasoline 95", "02": "Auto diesel"},
                            }
                        },
                        "Tid": {
                            "category": {
                                "index": {"2026M11": 0},
                                "label": {"2026M11": "2026M11"},
                            }
                        },
                    },
                    "value": [21.85, 20.95],
                },
            )
        if url == FR_ECONOMIE_URL:
            if fail_all_tier1:
                return httpx.Response(503)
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
        if url.startswith(DE_TANKERKOENIG_URL):
            if fail_all_tier1:
                return httpx.Response(503)
            return httpx.Response(
                200,
                json={
                    "ok": True,
                    "stations": [{"diesel": de_tankerkoenig_diesel, "e5": 1.759, "isOpen": True}],
                },
            )
        if url == ES_MITECO_URL:
            if fail_all_tier1 or fail_es:
                return httpx.Response(503, text="es miteco down")
            return httpx.Response(
                200,
                json={
                    "Fecha": "20/11/2026 07:00:00",
                    "ListaEESSPrecio": [
                        {
                            "Precio Gasoleo A": "1,499",
                            "Precio Gasoleo Premium": "1,609",
                            "Precio Gasolina 95 E5": "1,579",
                            "Precio Gasolina 98 E5": "1,729",
                            "Precio Gases licuados del petróleo": "0,949",
                        }
                    ],
                },
            )
        if url == IT_MIMIT_URL:
            if fail_all_tier1:
                return httpx.Response(503, text="mimit down")
            return httpx.Response(
                200,
                text=(
                    "Estrazione del 2026-11-20 08:00:00\n"
                    "idImpianto;descCarburante;prezzo;isSelf;dtComu\n"
                    "1;Gasolio;1.709;1;20/11/2026\n"
                    "1;Benzina;1.809;1;20/11/2026\n"
                    "1;GPL;0.739;1;20/11/2026\n"
                    "1;Blue Diesel;1.849;1;20/11/2026\n"
                    "1;Blu Super;1.959;1;20/11/2026\n"
                ),
            )
        if url.startswith(NL_CBS_80416NED_URL):
            if fail_all_tier1:
                return httpx.Response(503)
            return httpx.Response(
                200,
                json={
                    "value": [
                        {
                            "Perioden": "20261119",
                            "BenzineEuro95_1": 1.985,
                            "Diesel_2": 1.742,
                            "Lpg_3": 0.895,
                        }
                    ]
                },
            )
        return httpx.Response(404, text=f"unexpected url: {url}")

    return httpx.MockTransport(_handler)


def test_run_price_fetch_full_39_territory_merge_precedence_and_keyless_vs_keyed_de(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    lock_path = tmp_path / "prices.lock.json"

    # Keyless run: DE falls back silently to EC WOB and is excluded from Tier 1 tallies
    report = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        include_global=False,
        include_tier2=False,
        transport=_pipeline_transport(),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    assert report.tier1_feeds_succeeded == 6  # EC WOB + UK + NO + FR + ES + NL (DE skipped)
    assert report.tier1_feeds_failed == 0

    loaded = load_prices_lockfile(lock_path)
    assert len(loaded.countries) == 225
    assert set(loaded.countries.keys()) == set(ALL_LOCKFILE_TERRITORY_ISO2S)
    assert len(loaded.fx_rates) == len(ALL_REFERENCE_FX_RATES)

    # National multi-grade overrides EC WOB
    assert loaded.countries["FR"].source == "fr_economie_ods"
    assert loaded.countries["FR"].local_prices["e85"] == pytest.approx(0.889)
    assert loaded.countries["ES"].source == "es_miteco"
    assert loaded.countries["ES"].local_prices["diesel_plus"] == pytest.approx(1.609)
    # IT served live by EC WOB (it_mimit demoted per D-07)
    assert loaded.countries["IT"].source == "ec_weekly_oil_bulletin"
    assert loaded.countries["NL"].source == "nl_cbs_80416ned"
    assert loaded.countries["GB"].source == "uk_desnz"
    assert loaded.countries["GB"].eur_per_liter == pytest.approx(1.701)  # 1.429 / 0.84
    assert loaded.countries["NO"].source == "no_ssb_09654"
    # Keyless DE uses EC WOB
    assert loaded.countries["DE"].source == "ec_weekly_oil_bulletin"
    assert loaded.countries["DE"].eur_per_liter == pytest.approx(1.640)
    # EC WOB EU-27 incl. EL->GR, IE, CY, MT, BG (EUR)
    assert loaded.countries["GR"].source == "ec_weekly_oil_bulletin"
    assert loaded.countries["BG"].currency == "EUR"
    assert loaded.countries["IE"].source == "ec_weekly_oil_bulletin"
    assert loaded.countries["CY"].source == "ec_weekly_oil_bulletin"
    assert loaded.countries["MT"].source == "ec_weekly_oil_bulletin"
    # fuel-prices.eu live non-EU IS
    assert loaded.countries["IS"].source == "fuel_prices_eu"
    assert loaded.countries["IS"].eur_per_liter == pytest.approx(1.840)
    # Uncovered non-EU seeded from 1.62 baseline converted via live FX (RU uses curated Tier 3)
    for non_eu in ("AL", "BA", "CH", "ME", "MK", "RS", "TR", "XK"):
        assert loaded.countries[non_eu].source == BASELINE_SEEDED_SOURCE
        assert loaded.countries[non_eu].fallback_used is True
    assert loaded.countries["RU"].source == TIER3_CURATED_BASELINE_SOURCE
    assert loaded.countries["RU"].fallback_used is True

    # Keyed DE Tankerkoenig overrides DE diesel/petrol_95 while keeping EC WOB LPG
    report_keyed = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        include_global=False,
        include_tier2=False,
        transport=_pipeline_transport(),
        tankerkoenig_api_key="tk-test-key-xyz",
        now_utc=datetime(2026, 11, 20, 6, 5, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report_keyed.ok is True
    assert report_keyed.tier1_feeds_succeeded == 7
    loaded_keyed = load_prices_lockfile(lock_path)
    assert loaded_keyed.countries["DE"].source == "de_tankerkoenig"
    assert loaded_keyed.countries["DE"].eur_per_liter == pytest.approx(1.659)
    assert loaded_keyed.countries["DE"].local_prices["lpg"] == pytest.approx(0.995)
    assert "tk-test-key-xyz" not in lock_path.read_text("utf-8")


def test_run_price_fetch_circuit_breaker_and_allow_jump_cli_override(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    lock_path = tmp_path / "prices.lock.json"

    # Initial healthy fetch (DE diesel = 1.640 EUR/L)
    run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        transport=_pipeline_transport(de_diesel_per_1000l=1640.0),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )

    # Next week DE jumps +35% to 2.214 -> rejected & held without --allow-jump DE
    report_blocked = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        transport=_pipeline_transport(de_diesel_per_1000l=2214.0),
        now_utc=datetime(2026, 11, 27, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report_blocked.ok is True
    assert any(a.code == "price_jump_rejected" and a.scope == "DE" for a in report_blocked.alerts)
    assert load_prices_lockfile(lock_path).countries["DE"].eur_per_liter == pytest.approx(1.640)

    # CLI with --allow-jump DE --allow-jump PL --json accepts DE jump
    import ets2_realism.fetch.pipeline as pipeline_mod

    orig_create = pipeline_mod.create_http_client

    def _patched_create(
        *, timeout: float = 20.0, transport: httpx.BaseTransport | None = None
    ) -> httpx.Client:
        return orig_create(
            timeout=timeout,
            transport=transport or _pipeline_transport(de_diesel_per_1000l=2214.0),
        )

    monkeypatch.setattr(pipeline_mod, "create_http_client", _patched_create)
    exit_code = main(
        [
            "fetch",
            "--lock-path",
            str(lock_path),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--allow-jump",
            "DE",
            "--allow-jump",
            "PL",
            "--json",
        ]
    )
    captured = capsys.readouterr()
    assert exit_code == 0
    cli_payload = json.loads(captured.out)
    assert cli_payload["ok"] is True
    assert load_prices_lockfile(lock_path).countries["DE"].eur_per_liter == pytest.approx(2.214)


def test_run_price_fetch_outage_and_staleness_policies_d08(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    lock_path = tmp_path / "prices.lock.json"

    # Seed initial lockfile with an old date so staleness alerts fire cleanly
    bl = CountriesBaseline.model_validate_json((BASELINE_DIR / "countries.json").read_text("utf-8"))
    old_seed = seed_initial_lockfile(bl, seed_date="2026-09-01", updated_at="2026-09-01T06:00:00Z")
    write_prices_lockfile(old_seed, lock_path)

    # Partial outage (ES MITECO down while EC WOB + other Tier 1 succeed) -> ok=True, exit 0
    partial = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        transport=_pipeline_transport(fail_es=True, ec_obs_date=date(2026, 11, 1)),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert partial.ok is True
    assert partial.tier1_feeds_succeeded >= 1
    assert partial.tier1_feeds_failed == 1
    assert any(a.code == "feed_outage" and a.scope == "es_miteco" for a in partial.alerts)
    # ES fell back cleanly to EC WOB!
    loaded_partial = load_prices_lockfile(lock_path)
    assert loaded_partial.countries["ES"].source == "ec_weekly_oil_bulletin"
    # Staleness alerts: ec_obs_date 2026-11-01 is 19 days old (>14d stale_tier1)
    # and seeded non-EU from 2026-09-01 is 80 days old (>30d stale_fallback)
    assert any(a.code == "stale_tier1" for a in partial.alerts)
    assert any(a.code == "stale_fallback" for a in partial.alerts)

    # Total upstream outage (0 Tier 1 fuel feeds succeed) -> ok=False (exit 1), lockfile preserved
    before_bytes = lock_path.read_bytes()
    total = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        transport=_pipeline_transport(fail_all_tier1=True),
        now_utc=datetime(2026, 11, 20, 7, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert total.ok is False
    assert total.tier1_feeds_succeeded == 0
    assert any(a.code == "total_tier1_outage" and a.severity == "error" for a in total.alerts)
    assert lock_path.read_bytes() == before_bytes


def test_committed_state_prices_lockfile_contract() -> None:
    assert COMMITTED_LOCK_PATH.is_file(), "state/prices.lock.json must be committed"
    raw = COMMITTED_LOCK_PATH.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert b"\r" not in raw
    assert raw.endswith(b"\n")
    text = raw.decode("utf-8")
    assert "TANKERKOENIG" not in text
    assert "apikey=" not in text.lower()

    lock = load_prices_lockfile(COMMITTED_LOCK_PATH)
    assert lock.schema_version == 1
    assert len(lock.countries) == 225
    assert set(lock.countries.keys()) == set(ALL_LOCKFILE_TERRITORY_ISO2S)
    assert len(lock.fx_rates) == len(ALL_REFERENCE_FX_RATES)
    assert lock.countries["BG"].currency == "EUR"
    assert lock.fx_rates["EUR"].rate_per_eur == 1.0
    for iso2, entry in lock.countries.items():
        assert entry.currency == ALL_TERRITORY_CURRENCIES[iso2]
        assert set(entry.local_prices.keys()) == set(CANONICAL_FUEL_GRADES)


def test_run_price_fetch_isolates_corrupt_supplemental_grade_and_falls_back_to_live_ec_wob(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    lock_path = tmp_path / "prices.lock.json"

    # Initial healthy lockfile (DE diesel = 1.640 from EC WOB)
    init = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        transport=_pipeline_transport(de_diesel_per_1000l=1640.0),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert init.ok is True

    # Scenario 1 (HI-03): Corrupt EC WOB lpg (99.0 EUR/L) must NOT poison valid de_tankerkoenig
    res_supp = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        transport=_pipeline_transport(
            de_diesel_per_1000l=1645.0,
            de_lpg_per_1000l=99_000.0,  # 99.0 EUR/L -> corrupt!
            de_tankerkoenig_diesel=1.659,
        ),
        tankerkoenig_api_key="tk-test-key",
        now_utc=datetime(2026, 11, 21, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert res_supp.ok is True
    loaded_supp = load_prices_lockfile(lock_path)
    assert loaded_supp.countries["DE"].source == "de_tankerkoenig"
    assert loaded_supp.countries["DE"].eur_per_liter == pytest.approx(1.659)
    assert "lpg" in loaded_supp.countries["DE"].derived_grades
    assert loaded_supp.countries["DE"].local_prices["lpg"] == pytest.approx(1.759 * 0.48, abs=1e-3)
    assert any(a.code == "supplemental_grade_rejected" and a.scope == "DE" for a in res_supp.alerts)

    # Scenario 2 (HI-03): Rejected Tier 1 national feed (de_tankerkoenig >25% jump) falls back
    # to healthy live EC WOB (diesel = 1.670) instead of stale previous entry (1.659)!
    res_fb = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        transport=_pipeline_transport(
            de_diesel_per_1000l=1670.0,
            de_lpg_per_1000l=985.0,
            de_tankerkoenig_diesel=3.500,  # >25% jump -> rejected
        ),
        tankerkoenig_api_key="tk-test-key",
        now_utc=datetime(2026, 11, 22, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert res_fb.ok is True
    loaded_fb = load_prices_lockfile(lock_path)
    assert loaded_fb.countries["DE"].source == "ec_weekly_oil_bulletin"
    assert loaded_fb.countries["DE"].eur_per_liter == pytest.approx(1.670)
    assert loaded_fb.countries["DE"].fallback_used is False
    assert any(a.code == "price_jump_rejected" and a.scope == "DE" for a in res_fb.alerts)


def test_run_price_fetch_anchorless_quote_retains_previous_live_entry(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from ets2_realism.fetch.models import RawCountryFuelQuote, RawFuelFeedResult

    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    lock_path = tmp_path / "prices.lock.json"

    # Initial healthy live fetch (IS = 1.840 from fuel_prices_eu)
    run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        transport=_pipeline_transport(),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert load_prices_lockfile(lock_path).countries["IS"].source == "fuel_prices_eu"

    # Next run: fuel_prices_eu returns an anchorless quote for IS (only lpg, no diesel/petrol_95)
    def _anchorless_feed(
        _client: httpx.Client,
        *,
        sleep_fn: object = None,
    ) -> RawFuelFeedResult:
        _ = sleep_fn
        return RawFuelFeedResult(
            feed_name="fuel_prices_eu",
            tier="fallback",
            ok=True,
            quotes=[
                RawCountryFuelQuote(
                    iso2="IS",
                    currency="EUR",
                    prices_by_grade={"lpg": 0.99},
                    unit_basis="eur_per_liter",
                    source="fuel_prices_eu",
                    license="CC BY 4.0",
                    data_date="2026-11-21",
                )
            ],
            data_date="2026-11-21",
        )

    monkeypatch.setattr("ets2_realism.fetch.pipeline.fetch_fuel_prices_eu", _anchorless_feed)
    res = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        transport=_pipeline_transport(),
        now_utc=datetime(2026, 11, 21, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert res.ok is True
    loaded = load_prices_lockfile(lock_path)
    # Retain previous live fuel_prices_eu entry (1.840), NOT overwrite with baseline_1.62_seeded
    assert loaded.countries["IS"].source == "fuel_prices_eu"
    assert loaded.countries["IS"].eur_per_liter == pytest.approx(1.840)
    assert loaded.countries["IS"].fallback_used is True
    assert any(a.code == "price_anchor_missing" and a.scope == "IS" for a in res.alerts)


def test_run_price_fetch_preserves_76_territories_and_reprices_promods_with_live_fx(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    lock_path = tmp_path / "prices.lock.json"

    bl = CountriesBaseline.model_validate_json((BASELINE_DIR / "countries.json").read_text("utf-8"))
    seeded = seed_initial_lockfile(bl, seed_date="2026-11-15", updated_at="2026-11-15T06:00:00Z")
    write_prices_lockfile(seeded, lock_path)

    base_transport = _pipeline_transport()
    live_extended_rates = {**_RATES, "KZT": 560.0, "JOD": 0.80, "UAH": 48.0}

    def _extended_handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.startswith("https://api.frankfurter.dev/v2/rates"):
            return httpx.Response(
                200,
                json=[
                    {"date": "2026-11-20", "base": "EUR", "quote": c, "rate": r}
                    for c, r in sorted(live_extended_rates.items())
                ],
            )
        if url in {FAWAZ_JSDELIVR_URL, FAWAZ_CLOUDFLARE_URL}:
            return httpx.Response(
                200,
                json={
                    "date": "2026-11-20",
                    "eur": {c.lower(): r for c, r in live_extended_rates.items()},
                },
            )
        if url == FUEL_PRICES_EU_URL:
            return httpx.Response(
                200,
                text=(
                    "date,country_code,fuel,mean_eur,median_eur,flag,source_terms\n"
                    "2026-11-20,IS,sp95,1.810,1.810,,MIT\n"
                    "2026-11-20,IS,diesel,1.840,1.840,,MIT\n"
                    "2026-11-20,AD,sp95,1.495,1.495,,Open\n"
                    "2026-11-20,AD,diesel,1.460,1.460,,Open\n"
                ),
            )
        return base_transport.handle_request(request)

    report = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        transport=httpx.MockTransport(_extended_handler),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    assert report.fx_currencies_validated == len(ALL_REFERENCE_FX_RATES)

    loaded = load_prices_lockfile(lock_path)
    assert len(loaded.countries) == 225
    assert set(loaded.countries.keys()) == set(ALL_LOCKFILE_TERRITORY_ISO2S)

    # Live fuel-prices.eu AD quote accepted cleanly and NOT marked fallback (IN-02)
    assert loaded.countries["AD"].source == "fuel_prices_eu"
    assert loaded.countries["AD"].eur_per_liter == pytest.approx(1.460)
    assert loaded.countries["AD"].fallback_used is False

    # Curated ProMods entries preserved, advanced to verified_date (not now_utc), & live-FX repriced
    from ets2_realism.normalize.currencies import load_tier3_fuel_baselines

    t3_baselines = load_tier3_fuel_baselines().baselines
    for iso2, expected_rate in (("KZ", 560.0), ("JO", 0.80), ("UA", 48.0)):
        entry = loaded.countries[iso2]
        assert entry.source == PROMODS_CURATED_SEED_SOURCE
        assert entry.data_date == t3_baselines[iso2].verified_date
        assert entry.fallback_used is True
        expected_local_diesel = round(entry.eur_per_liter * expected_rate, 4)
        assert entry.local_prices["diesel"] == pytest.approx(expected_local_diesel, abs=1e-3)


def test_in02_non_eu_promods_live_fuel_prices_eu_not_marked_fallback(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """IN-02 regression: fresh fuel_prices_eu quotes for non-EU ProMods territories are primary."""
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    lock_path = tmp_path / "prices.lock.json"
    bl = CountriesBaseline.model_validate_json((BASELINE_DIR / "countries.json").read_text("utf-8"))
    seeded = seed_initial_lockfile(bl, seed_date="2026-11-15", updated_at="2026-11-15T06:00:00Z")
    write_prices_lockfile(seeded, lock_path)

    base_transport = _pipeline_transport(fail_ec_wob=True)

    def _handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == FUEL_PRICES_EU_URL:
            return httpx.Response(
                200,
                text=(
                    "date,country_code,fuel,mean_eur,median_eur,flag,source_terms\n"
                    "2026-11-20,IS,sp95,1.810,1.810,,MIT\n"
                    "2026-11-20,IS,diesel,1.840,1.840,,MIT\n"
                    "2026-11-20,UA,sp95,1.350,1.350,,Open\n"
                    "2026-11-20,UA,diesel,1.320,1.320,,Open\n"
                    "2026-11-20,MD,sp95,1.310,1.310,,Open\n"
                    "2026-11-20,MD,diesel,1.280,1.280,,Open\n"
                    "2026-11-20,AD,sp95,1.495,1.495,,Open\n"
                    "2026-11-20,AD,diesel,1.460,1.460,,Open\n"
                    "2026-11-20,CY,sp95,1.450,1.450,,Open\n"
                    "2026-11-20,CY,diesel,1.510,1.510,,Open\n"
                ),
            )
        return base_transport.handle_request(request)

    report = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        transport=httpx.MockTransport(_handler),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    loaded = load_prices_lockfile(lock_path)
    for non_eu_iso2 in ("IS", "UA", "MD", "AD"):
        assert loaded.countries[non_eu_iso2].source == "fuel_prices_eu"
        assert loaded.countries[non_eu_iso2].fallback_used is False
    # EU-27 member (CY) falling back to fuel_prices_eu when EC WOB is down IS marked fallback
    assert loaded.countries["CY"].source == "fuel_prices_eu"
    assert loaded.countries["CY"].fallback_used is True


def _make_jp_meti_pipeline_xlsx() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "全国平均価格"
    ws.append(["調査日", "2026年11月16日"])
    ws.append(["都道府県", "レギュラー", "ハイオク", "軽油", "灯油"])
    ws.append(["全国平均", 174.8, 185.6, 154.2, 2110.0])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _global_pipeline_transport(
    *,
    fail_all_eu_tier1: bool = False,
    fail_all_global_tier1: bool = False,
    succeed_only_my_co: bool = False,
) -> httpx.MockTransport:
    base = _pipeline_transport(fail_all_tier1=fail_all_eu_tier1)
    global_rates = {
        **_RATES,
        "USD": 1.08,
        "BRL": 6.20,
        "ARS": 1080.0,
        "COP": 4700.0,
        "CLP": 1020.0,
        "MYR": 4.80,
        "JPY": 165.0,
        "KRW": 1500.0,
    }
    ar_csv_url = "https://datos.energia.gob.ar/dataset/abc/precios-en-surtidor-vigentes.csv"
    jp_xlsx_url = (
        "https://www.enecho.meti.go.jp/statistics/petroleum_and_lpgas/pl007/results_20261116.xlsx"
    )
    jp_xlsx_bytes = _make_jp_meti_pipeline_xlsx()

    def _handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        # Extended FX rates covering all 8 global Tier 1 currencies
        if url.startswith("https://api.frankfurter.dev/v2/rates"):
            return httpx.Response(
                200,
                json=[
                    {"date": "2026-11-20", "base": "EUR", "quote": c, "rate": r}
                    for c, r in sorted(global_rates.items())
                ],
            )
        if url in {FAWAZ_JSDELIVR_URL, FAWAZ_CLOUDFLARE_URL}:
            return httpx.Response(
                200,
                json={
                    "date": "2026-11-20",
                    "eur": {c.lower(): r for c, r in global_rates.items()},
                },
            )

        # MY OpenDOSM & CO SICOM (checked before fail_all_global_tier1 if succeed_only_my_co)
        if url.startswith(MY_OPENDOSM_URL):
            if fail_all_global_tier1 and not succeed_only_my_co:
                return httpx.Response(500, text="my down")
            return httpx.Response(
                200,
                json=[
                    {
                        "date": "2026-11-19",
                        "series_type": "level",
                        "ron95": 2.05,
                        "ron97": 3.19,
                        "diesel": 2.95,
                    }
                ],
            )
        if url == CO_SICOM_CATALOG_URL:
            if fail_all_global_tier1 and not succeed_only_my_co:
                return httpx.Response(500, text="co down")
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "resource": {
                                "id": "ab12-cd34",
                                "name": "Precio mes combustible SICOM",
                            }
                        }
                    ]
                },
            )
        if url.startswith("https://www.datos.gov.co/resource/ab12-cd34.json"):
            if fail_all_global_tier1 and not succeed_only_my_co:
                return httpx.Response(500, text="co rows down")
            return httpx.Response(
                200,
                json=[
                    {"producto": "ACPM", "precio": "9540", "fecha": "2026-11-15"},
                    {"producto": "GASOLINA CORRIENTE", "precio": "15588", "fecha": "2026-11-15"},
                ],
            )

        if fail_all_global_tier1 or succeed_only_my_co:
            global_prefixes = (
                US_EIA_V2_URL,
                BR_ANP_DIESEL_GNV_URL,
                BR_ANP_GASOLINA_ETANOL_URL,
                AR_ENERGIA_CKAN_PRIMARY_URL,
                "https://datos.energia.gob.ar/",
                "https://creg.gov.co/",
                CL_CNE_V4_URL,
                "https://api.cne.cl/",
                JP_METI_LANDING_URL,
                jp_xlsx_url,
                KR_OPINET_URL,
            )
            if any(url.startswith(prefix) for prefix in global_prefixes):
                return httpx.Response(500, text="global upstream down")

        if url == JP_METI_LANDING_URL:
            return httpx.Response(
                200,
                text=(
                    '<a href="/statistics/petroleum_and_lpgas/pl007/results_20261116.xlsx">XLSX</a>'
                ),
            )
        if url == jp_xlsx_url:
            return httpx.Response(200, content=jp_xlsx_bytes)

        # Remaining 6 global Tier 1 endpoints
        if url.startswith(US_EIA_V2_URL):
            return httpx.Response(
                200,
                json={
                    "response": {
                        "data": [
                            {
                                "period": "2026-11-16",
                                "duoarea": "NUS",
                                "process": "PTE",
                                "product": "EPD2D",
                                "value": "3.785411784",
                            },
                            {
                                "period": "2026-11-16",
                                "duoarea": "NUS",
                                "process": "PTE",
                                "product": "EPMR",
                                "value": "3.4068706056",
                            },
                            {
                                "period": "2026-11-16",
                                "duoarea": "NUS",
                                "process": "PTE",
                                "product": "EPMP",
                                "value": "4.1639529624",
                            },
                        ]
                    }
                },
            )
        if url == BR_ANP_DIESEL_GNV_URL:
            return httpx.Response(
                200,
                content=(
                    "Produto;Data da Coleta;Valor de Venda\nDIESEL S10;19/11/2026;6,20\n"
                ).encode("latin-1"),
            )
        if url == BR_ANP_GASOLINA_ETANOL_URL:
            return httpx.Response(
                200,
                content=(
                    "Produto;Data da Coleta;Valor de Venda\n"
                    "GASOLINA COMUM;19/11/2026;6,10\n"
                    "ETANOL;19/11/2026;4,15\n"
                ).encode("latin-1"),
            )
        if url == AR_ENERGIA_CKAN_PRIMARY_URL:
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "result": {
                        "resources": [
                            {"name": "Precios vigentes", "format": "CSV", "url": ar_csv_url}
                        ]
                    },
                },
            )
        if url == ar_csv_url:
            return httpx.Response(
                200,
                text=(
                    "producto,precio,tipohorario,fecha_vigencia\n"
                    "Gas Oil Grado 2,1188.0,Diurno,2026-11-19 08:00:00\n"
                    "Nafta (super),1134.0,Diurno,2026-11-19 08:00:00\n"
                ),
            )
        if url == CL_CNE_V4_URL:
            return httpx.Response(
                200,
                json=[
                    {
                        "fecha_hora_actualizacion": "2026-11-19 10:00:00",
                        "precios": {"diesel": 1040, "95": 1290, "97": 1350, "93": 1250},
                    }
                ],
            )
        if url.startswith(KR_OPINET_URL):
            return httpx.Response(
                200,
                json={
                    "RESULT": {
                        "OIL": [
                            {"TRADE_DT": "20261120", "PRODCD": "D047", "PRICE": "1518.0"},
                            {"TRADE_DT": "20261120", "PRODCD": "B027", "PRICE": "1654.0"},
                            {"TRADE_DT": "20261120", "PRODCD": "B034", "PRICE": "1912.0"},
                            {"TRADE_DT": "20261120", "PRODCD": "K015", "PRICE": "1012.0"},
                        ]
                    }
                },
            )

        return base.handle_request(request)

    return httpx.MockTransport(_handler)


def test_run_price_fetch_updates_active_global_tier1_economies_live(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    lock_path = tmp_path / "prices.lock.json"

    report = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        include_global=True,
        eia_api_key="eia-secret-live",
        opinet_api_key="opinet-secret-live",
        cne_api_token="cne-secret-live",
        transport=_global_pipeline_transport(),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    assert report.eu_tier1_feeds_succeeded == 6
    assert report.tier1_feeds_succeeded == 6
    assert report.eu_tier1_feeds_failed == 0
    assert report.global_tier1_feeds_succeeded == 5
    assert report.global_tier1_feeds_failed == 0

    raw_lock = lock_path.read_text("utf-8")
    assert "eia-secret-live" not in raw_lock
    assert "opinet-secret-live" not in raw_lock
    assert "cne-secret-live" not in raw_lock

    loaded = load_prices_lockfile(lock_path)
    expected_sources = {
        "US": "us_eia_v2",
        "CO": "co_sicom",
        "CL": "cl_cne",
        "MY": "my_opendosm",
        "KR": "kr_opinet",
    }
    for iso2, src in expected_sources.items():
        entry = loaded.countries[iso2]
        assert entry.source == src
        assert entry.fallback_used is False
    # Demoted BR/AR/JP (D-07) remain on curated Tier 3 baselines in default runs
    for demoted_iso2 in ("BR", "AR", "JP"):
        assert loaded.countries[demoted_iso2].source == TIER3_CURATED_BASELINE_SOURCE
        assert loaded.countries[demoted_iso2].fallback_used is True

    # Verify exact US & CO NIST gallon conversion flowed cleanly into local_prices & eur_per_liter
    assert loaded.countries["US"].local_prices["diesel"] == pytest.approx(1.0, abs=1e-4)
    assert loaded.countries["US"].eur_per_liter == pytest.approx(1.0 / 1.08, abs=1e-3)
    assert loaded.countries["CO"].local_prices["diesel"] == pytest.approx(
        gallon_to_liter(9540.0), abs=1e-3
    )


def test_run_price_fetch_d02_global_tier1_outage_warns_only_and_retains_lockfile(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    lock_path = tmp_path / "prices.lock.json"

    bl = CountriesBaseline.model_validate_json((BASELINE_DIR / "countries.json").read_text("utf-8"))
    seeded = seed_initial_lockfile(bl, seed_date="2026-11-15", updated_at="2026-11-15T06:00:00Z")
    write_prices_lockfile(seeded, lock_path)

    report = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        include_global=True,
        eia_api_key="eia-outage-secret",
        opinet_api_key="opinet-outage-secret",
        cne_api_token="cne-outage-secret",
        transport=_global_pipeline_transport(fail_all_global_tier1=True),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    assert report.eu_tier1_feeds_succeeded == 6
    assert report.global_tier1_feeds_succeeded == 0
    assert report.global_tier1_feeds_failed == 5

    outage_alerts = [a for a in report.alerts if a.code == "global_tier1_outage"]
    assert len(outage_alerts) == 5
    assert all(a.severity == "warning" for a in outage_alerts)

    # Zero secret leakage in alerts or lockfile
    raw_lock = lock_path.read_text("utf-8")
    assert "eia-outage-secret" not in raw_lock
    assert "opinet-outage-secret" not in raw_lock
    assert "cne-outage-secret" not in raw_lock

    loaded = load_prices_lockfile(lock_path)
    for iso2 in ("US", "BR", "AR", "CO", "CL", "MY", "JP", "KR"):
        assert loaded.countries[iso2].eur_per_liter == pytest.approx(
            seeded.countries[iso2].eur_per_liter
        )
        assert loaded.countries[iso2].fallback_used is True


def test_run_price_fetch_d02_global_success_never_masks_eu_core_outage(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    monkeypatch.delenv("EIA_API_KEY", raising=False)
    monkeypatch.delenv("OPINET_API_KEY", raising=False)
    monkeypatch.delenv("CNE_API_TOKEN", raising=False)
    lock_path = tmp_path / "prices.lock.json"

    bl = CountriesBaseline.model_validate_json((BASELINE_DIR / "countries.json").read_text("utf-8"))
    seeded = seed_initial_lockfile(bl, seed_date="2026-11-15", updated_at="2026-11-15T06:00:00Z")
    write_prices_lockfile(seeded, lock_path)
    before_bytes = lock_path.read_bytes()

    report = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        include_global=True,
        transport=_global_pipeline_transport(fail_all_eu_tier1=True, succeed_only_my_co=True),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is False
    assert report.eu_tier1_feeds_succeeded == 0
    assert report.tier1_feeds_succeeded == 0
    assert report.global_tier1_feeds_succeeded == 2  # MY + CO succeeded
    assert any(a.code == "total_tier1_outage" and a.severity == "error" for a in report.alerts)
    assert lock_path.read_bytes() == before_bytes


def test_run_price_fetch_keyless_skip_reasons_are_feed_specific_and_no_global_cli(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    monkeypatch.delenv("EIA_API_KEY", raising=False)
    monkeypatch.delenv("OPINET_API_KEY", raising=False)
    monkeypatch.delenv("CNE_API_TOKEN", raising=False)
    lock_path = tmp_path / "prices.lock.json"

    report = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        include_global=True,
        transport=_global_pipeline_transport(),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    assert report.global_tier1_feeds_succeeded == 2  # CO, MY (BR/AR/JP demoted; US/CL/KR skipped)
    assert report.global_tier1_feeds_failed == 0

    status_by_provider = {s.provider: s for s in report.provider_statuses}
    assert status_by_provider["de_tankerkoenig"].detail is not None
    assert "TANKERKOENIG_API_KEY" in status_by_provider["de_tankerkoenig"].detail
    assert status_by_provider["us_eia_v2"].detail is not None
    assert "EIA_API_KEY" in status_by_provider["us_eia_v2"].detail
    assert "TANKERKOENIG" not in status_by_provider["us_eia_v2"].detail
    assert status_by_provider["kr_opinet"].detail is not None
    assert "OPINET_API_KEY" in status_by_provider["kr_opinet"].detail
    assert "TANKERKOENIG" not in status_by_provider["kr_opinet"].detail
    assert status_by_provider["cl_cne"].detail is not None
    assert "CNE_API_TOKEN" in status_by_provider["cl_cne"].detail
    assert "TANKERKOENIG" not in status_by_provider["cl_cne"].detail

    # CLI --no-global skips all 5 active Global Tier 1 feeds cleanly
    import ets2_realism.fetch.pipeline as pipeline_mod

    orig_create = pipeline_mod.create_http_client

    def _patched_create(
        *, timeout: float = 20.0, transport: httpx.BaseTransport | None = None
    ) -> httpx.Client:
        return orig_create(timeout=timeout, transport=transport or _pipeline_transport())

    monkeypatch.setattr(pipeline_mod, "create_http_client", _patched_create)
    exit_code = main(
        [
            "fetch",
            "--no-global",
            "--lock-path",
            str(lock_path),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--dry-run",
            "--json",
        ]
    )
    captured = capsys.readouterr()
    assert exit_code == 0
    cli_payload = json.loads(captured.out)
    assert cli_payload["ok"] is True
    assert cli_payload["eu_tier1_feeds_succeeded"] == 6
    assert cli_payload["global_tier1_feeds_succeeded"] == 0
    assert cli_payload["global_tier1_feeds_failed"] == 0
    providers = {s["provider"] for s in cli_payload["provider_statuses"]}
    assert "us_eia_v2" not in providers
    assert "my_opendosm" not in providers
    assert "kr_opinet" not in providers


def _build_ch_bfs_pipeline_xlsx() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Monat - Mois"
    ws.append(
        ["Monat / Mois", "Bleifrei 95 / sans plomb 95", "Bleifrei 98 / sans plomb 98", "Diesel"]
    )
    ws.append([None, "1 l", "1 l", "1 l"])
    ws.append([datetime(2026, 11, 1, 0, 0), 1.81, 1.92, 1.89])
    ws.append([datetime(2026, 12, 1, 0, 0), None, None, None])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_run_price_fetch_tier2_all_5_failing_warns_only_and_falls_back_to_fuel_prices_eu(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    lock_path = tmp_path / "prices.lock.json"
    bl = CountriesBaseline.model_validate_json((BASELINE_DIR / "countries.json").read_text("utf-8"))
    seeded = seed_initial_lockfile(bl, seed_date="2026-11-15", updated_at="2026-11-15T06:00:00Z")
    write_prices_lockfile(seeded, lock_path)

    base = _pipeline_transport()

    def _handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == FUEL_PRICES_EU_URL:
            return httpx.Response(
                200,
                text=(
                    "date,country_code,fuel,mean_eur,median_eur,flag,source_terms\n"
                    "2026-11-20,IS,sp95,1.810,1.810,,MIT\n"
                    "2026-11-20,IS,diesel,1.840,1.840,,MIT\n"
                    "2026-11-20,CH,sp95,1.920,1.920,,OPEN-BY\n"
                    "2026-11-20,CH,diesel,1.990,1.990,,OPEN-BY\n"
                    "2026-11-20,MD,sp95,1.300,1.300,,Open\n"
                    "2026-11-20,MD,diesel,1.240,1.240,,Open\n"
                    "2026-11-20,MK,sp95,1.330,1.330,,Open\n"
                    "2026-11-20,MK,diesel,1.250,1.250,,Open\n"
                ),
            )
        if url == IS_GASVAKTIN_URL:
            return httpx.Response(403, request=request, text="geo blocked")
        if url == SA_ARAMCO_URL:
            return httpx.Response(429, request=request, text="rate limited")
        if url == MK_ERC_URL:
            return httpx.Response(200, request=request, content=b"\x98\xff\xfebad")
        if url == MD_ANRE_URL:
            return httpx.Response(200, request=request, text="<html><body>No table</body></html>")
        if url == CH_BFS_LIK_URL:
            raise httpx.ReadTimeout("bfs timeout", request=request)
        return base.handle_request(request)

    report = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        include_global=False,
        include_tier2=True,
        transport=httpx.MockTransport(_handler),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    assert report.tier2_feeds_succeeded == 0
    assert report.tier2_feeds_failed == 5

    alert_by_scope = {a.scope: a for a in report.alerts}
    assert alert_by_scope["is_gasvaktin"].code == "tier2_rate_limited"
    assert alert_by_scope["sa_aramco"].code == "tier2_rate_limited"
    assert alert_by_scope["mk_erc"].code == "tier2_encoding_error"
    assert alert_by_scope["md_anre"].code == "tier2_selector_drift"
    assert alert_by_scope["ch_bfs_lik"].code == "tier2_portal_outage"
    assert all(a.severity == "warning" for a in report.alerts if a.code.startswith("tier2_"))

    loaded = load_prices_lockfile(lock_path)
    # European Tier 2 portals automatically fell back to live fuel_prices_eu (precedence 10)
    for eu_t2 in ("IS", "CH", "MD", "MK"):
        assert loaded.countries[eu_t2].source == "fuel_prices_eu"
        assert loaded.countries[eu_t2].fallback_used is False
    # Non-EU Tier 2 & retired Tier 2 territories cleanly retain curated Tier 3 baselines
    for non_eu_t2 in ("AE", "ZA", "SA", "NG", "IL", "RU"):
        assert loaded.countries[non_eu_t2].eur_per_liter == pytest.approx(
            seeded.countries[non_eu_t2].eur_per_liter
        )
        assert loaded.countries[non_eu_t2].fallback_used is True


def test_run_price_fetch_tier2_live_updates_and_bounds_wow_guards(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    lock_path = tmp_path / "prices.lock.json"

    base = _pipeline_transport()
    t2_rates = {
        **_RATES,
        "MDL": 19.20,
        "SAR": 4.05,
    }
    ch_xlsx_bytes = _build_ch_bfs_pipeline_xlsx()

    def _make_handler(*, sa_diesel_sar: float = 1.79) -> httpx.MockTransport:
        def _handler(request: httpx.Request) -> httpx.Response:
            url = str(request.url)
            if url.startswith("https://api.frankfurter.dev/v2/rates"):
                return httpx.Response(
                    200,
                    json=[
                        {"date": "2026-11-20", "base": "EUR", "quote": c, "rate": r}
                        for c, r in sorted(t2_rates.items())
                    ],
                )
            if url in {FAWAZ_JSDELIVR_URL, FAWAZ_CLOUDFLARE_URL}:
                return httpx.Response(
                    200,
                    json={
                        "date": "2026-11-20",
                        "eur": {c.lower(): r for c, r in t2_rates.items()},
                    },
                )
            if url == IS_GASVAKTIN_URL:
                return httpx.Response(
                    200,
                    json={
                        "timestampPriceChanges": "2026-11-20T06:00:00.000",
                        "stations": [{"bensin95": 312.0, "diesel": 320.0}],
                    },
                )
            if url == CH_BFS_LIK_URL:
                return httpx.Response(200, content=ch_xlsx_bytes)
            if url == MD_ANRE_URL:
                return httpx.Response(
                    200,
                    text=(
                        "<html><body><p>20.11.2026</p><table>"
                        "<tr><td>Benzina COR 95</td><td>24,18 lei/L</td></tr>"
                        "<tr><td>Motorina standard</td><td>21,05 lei/L</td></tr>"
                        "</table></body></html>"
                    ),
                )
            if url == MK_ERC_URL:
                return httpx.Response(
                    200,
                    text=(
                        "<html><body><p>20.11.2026</p><table>"
                        "<tr><td>ЕУРОСУПЕР БС - 95</td><td>82,00</td></tr>"
                        "<tr><td>ЕУРОДИЗЕЛ БС</td><td>76,50</td></tr>"
                        "</table></body></html>"
                    ),
                )
            if url == SA_ARAMCO_URL:
                return httpx.Response(
                    200,
                    text=(
                        "<html><body>"
                        "<h2>Prices for the month of November 2026 (﷼ /liter)</h2>"
                        "<div><h3>2.18</h3><p>Gasoline 91</p></div>"
                        "<div><h3>2.33</h3><p>Gasoline 95</p></div>"
                        "<div><h3>5.09</h3><p>Gasoline 98</p></div>"
                        f"<div><h3>{sa_diesel_sar}</h3><p>Diesel</p></div>"
                        "<div><h3>1.75</h3><p>Kerosene</p></div>"
                        "</body></html>"
                    ),
                )
            return base.handle_request(request)

        return httpx.MockTransport(_handler)

    # First live run: all 5 active Tier 2 portals update cleanly
    res1 = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        include_global=False,
        include_tier2=True,
        transport=_make_handler(sa_diesel_sar=1.79),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert res1.ok is True
    assert res1.tier2_feeds_succeeded == 5
    loaded1 = load_prices_lockfile(lock_path)
    assert loaded1.countries["IS"].source == "is_gasvaktin"
    assert loaded1.countries["IS"].fallback_used is False
    assert loaded1.countries["CH"].source == "ch_bfs_lik"
    assert loaded1.countries["CH"].fallback_used is False
    assert loaded1.countries["CH"].local_prices["diesel"] == pytest.approx(1.89)
    assert loaded1.countries["MD"].source == "md_anre"
    assert loaded1.countries["MD"].local_prices["diesel"] == pytest.approx(21.05)
    assert loaded1.countries["MK"].source == "mk_erc"
    assert loaded1.countries["MK"].local_prices["diesel"] == pytest.approx(76.50)
    assert loaded1.countries["SA"].source == "sa_aramco"
    assert loaded1.countries["SA"].fallback_used is False
    assert loaded1.countries["SA"].local_prices["diesel"] == pytest.approx(1.79)

    # Corrupt out-of-bounds (< 0.01 EUR/L) quote from SA is rejected
    res_oob = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        include_global=False,
        include_tier2=True,
        transport=_make_handler(sa_diesel_sar=0.001),
        now_utc=datetime(2026, 11, 21, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert res_oob.ok is True
    assert any(a.code == "price_bounds_rejected" and a.scope == "SA" for a in res_oob.alerts)
    assert load_prices_lockfile(lock_path).countries["SA"].local_prices["diesel"] == pytest.approx(
        1.79
    )

    # Corrupt +95% WoW jump from SA is rejected by +/-25% circuit breaker
    res_jump = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        write_lock=True,
        include_global=False,
        include_tier2=True,
        transport=_make_handler(sa_diesel_sar=3.50),
        now_utc=datetime(2026, 11, 22, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert res_jump.ok is True
    assert any(a.code == "price_jump_rejected" and a.scope == "SA" for a in res_jump.alerts)
    assert load_prices_lockfile(lock_path).countries["SA"].local_prices["diesel"] == pytest.approx(
        1.79
    )


def test_cli_no_tier2_flag_skips_all_tier2_portals(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    lock_path = tmp_path / "prices.lock.json"

    import ets2_realism.fetch.pipeline as pipeline_mod

    orig_create = pipeline_mod.create_http_client

    def _patched_create(
        *, timeout: float = 20.0, transport: httpx.BaseTransport | None = None
    ) -> httpx.Client:
        return orig_create(timeout=timeout, transport=transport or _pipeline_transport())

    monkeypatch.setattr(pipeline_mod, "create_http_client", _patched_create)
    exit_code = main(
        [
            "fetch",
            "--no-global",
            "--no-tier2",
            "--lock-path",
            str(lock_path),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--dry-run",
            "--json",
        ]
    )
    captured = capsys.readouterr()
    assert exit_code == 0
    payload = json.loads(captured.out)
    assert payload["ok"] is True
    assert payload["tier2_feeds_succeeded"] == 0
    assert payload["tier2_feeds_failed"] == 0
    providers = {s["provider"] for s in payload["provider_statuses"]}
    for active_t2 in ("is_gasvaktin", "ch_bfs_lik", "md_anre", "mk_erc", "sa_aramco"):
        assert active_t2 not in providers


def test_run_price_fetch_preserves_curated_tier3_petrol_and_verified_date_hi01(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """HI-01: Repricing/bootstrapping Tier 3 territories must preserve curated petrol_95 & date."""
    from ets2_realism.normalize.currencies import load_tier3_fuel_baselines
    from ets2_realism.normalize.fuel import round_local_price

    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    monkeypatch.delenv("EIA_API_KEY", raising=False)
    monkeypatch.delenv("OPINET_API_KEY", raising=False)
    baselines = load_tier3_fuel_baselines().baselines

    # 1. Repricing an existing committed lockfile preserves exact curated diesel & petrol_95
    reprice_lock = tmp_path / "reprice.lock.json"
    reprice_lock.write_bytes(COMMITTED_LOCK_PATH.read_bytes())
    res_reprice = run_price_fetch(
        lock_path=reprice_lock,
        baseline_dir=BASELINE_DIR,
        include_global=False,
        include_tier2=False,
        write_lock=True,
        transport=_pipeline_transport(),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert res_reprice.ok is True
    after_reprice = load_prices_lockfile(reprice_lock)
    for iso2 in ("IR", "VE", "US", "BN", "CA", "CG"):
        t3 = baselines[iso2]
        entry = after_reprice.countries[iso2]
        rate = after_reprice.fx_rates[entry.currency].rate_per_eur
        assert entry.eur_per_liter == pytest.approx(t3.diesel_eur_per_liter)
        assert entry.local_prices["petrol_95"] == pytest.approx(
            round_local_price(t3.petrol_95_eur_per_liter * rate)
        )
    # US and CA remain petrol-cheaper-than-diesel (never inverted by * 1.03)
    assert (
        after_reprice.countries["US"].local_prices["petrol_95"]
        < after_reprice.countries["US"].local_prices["diesel"]
    )
    assert (
        after_reprice.countries["CA"].local_prices["petrol_95"]
        < after_reprice.countries["CA"].local_prices["diesel"]
    )

    # 2. Bootstrapping a fresh lockfile preserves exact curated petrol_95 & verified_date
    fresh_lock = tmp_path / "fresh.lock.json"
    res_fresh = run_price_fetch(
        lock_path=fresh_lock,
        baseline_dir=BASELINE_DIR,
        include_global=False,
        include_tier2=False,
        write_lock=True,
        transport=_pipeline_transport(),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert res_fresh.ok is True
    after_fresh = load_prices_lockfile(fresh_lock)
    for iso2 in ("IR", "VE", "US", "BN"):
        t3 = baselines[iso2]
        entry = after_fresh.countries[iso2]
        rate = after_fresh.fx_rates[entry.currency].rate_per_eur
        assert entry.data_date == t3.verified_date
        assert entry.local_prices["petrol_95"] == pytest.approx(
            round_local_price(t3.petrol_95_eur_per_liter * rate)
        )


def test_cli_fetch_human_output_includes_global_tier1_and_tier2_counts_in02(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """IN-02: Human-readable fetch stdout includes global_tier1= and tier2= counters."""
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    import ets2_realism.fetch.pipeline as pipeline_mod

    orig_create = pipeline_mod.create_http_client

    def _patched_create(
        *, timeout: float = 20.0, transport: httpx.BaseTransport | None = None
    ) -> httpx.Client:
        return orig_create(timeout=timeout, transport=transport or _pipeline_transport())

    monkeypatch.setattr(pipeline_mod, "create_http_client", _patched_create)
    rc = main(
        [
            "fetch",
            "--no-global",
            "--no-tier2",
            "--lock-path",
            str(tmp_path / "prices.lock.json"),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--dry-run",
        ]
    )
    cap = capsys.readouterr()
    assert rc == 0, cap.err
    assert "global_tier1=" in cap.out
    assert "tier2=" in cap.out


def test_run_price_fetch_external_cwd_reads_bundled_baseline_and_writes_cwd_lockfile(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """D-03 / T-07-07: Default baseline resolves bundled; lock_path stays strictly CWD-relative."""
    monkeypatch.chdir(tmp_path)
    expected_lock = tmp_path / "state" / "prices.lock.json"
    assert not expected_lock.exists()

    report = run_price_fetch(seed_offline=True)
    assert report.ok is True
    assert report.lock_path == pathlib.Path("state/prices.lock.json")
    assert expected_lock.is_file()

    loaded = load_prices_lockfile(expected_lock)
    assert set(loaded.countries.keys()) == ALL_LOCKFILE_TERRITORY_ISO2S


def test_review_lo01_cli_fetch_fx_only_does_not_eagerly_resolve_baseline(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """LO-01: `fetch --fx-only` must not eagerly resolve bundled baseline_dir in CLI handler."""
    import ets2_realism.cli as cli_mod
    import ets2_realism.fetch.fx as fx_mod
    import ets2_realism.fetch.pipeline as pipeline_mod

    def _fail_if_called(rel_posix: str, *, explicit: pathlib.Path | str | None = None) -> object:
        raise FileNotFoundError(f"unexpected eager resolution of {rel_posix!r} ({explicit!r})")

    orig_create = fx_mod.create_http_client

    def _patched_create(
        *, timeout: float = 20.0, transport: httpx.BaseTransport | None = None
    ) -> httpx.Client:
        return orig_create(timeout=timeout, transport=transport or _pipeline_transport())

    monkeypatch.setattr(cli_mod, "resolve_bundled_path", _fail_if_called)
    monkeypatch.setattr(pipeline_mod, "resolve_bundled_path", _fail_if_called)
    monkeypatch.setattr(fx_mod, "create_http_client", _patched_create)

    rc = main(
        [
            "fetch",
            "--fx-only",
            "--dry-run",
            "--lock-path",
            str(tmp_path / "prices.lock.json"),
        ]
    )
    cap = capsys.readouterr()
    assert rc == 0, cap.err
    assert "FX fetch OK" in cap.out


def test_ru_and_retired_tier2_migrate_to_curated_tier3_and_preserve_existing_dates_d06(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """D-06 & Trap #6: RU baseline and retired Tier 2 sources migrate cleanly without clobbering."""
    from ets2_realism.normalize.currencies import load_tier3_fuel_baselines

    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    baselines = load_tier3_fuel_baselines().baselines
    bl = CountriesBaseline.model_validate_json((BASELINE_DIR / "countries.json").read_text("utf-8"))
    seeded = seed_initial_lockfile(bl, seed_date="2026-11-15", updated_at="2026-11-15T06:00:00Z")

    # Simulate legacy committed lockfile: RU on baseline_1.62_seeded + AE/IL/NG/ZA on retired Tier 2
    legacy_countries = dict(seeded.countries)
    legacy_countries["KZ"] = legacy_countries["KZ"].model_copy(
        update={"data_date": baselines["KZ"].verified_date}
    )
    legacy_countries["US"] = legacy_countries["US"].model_copy(update={"data_date": "2026-12-01"})
    legacy_countries["RU"] = legacy_countries["RU"].model_copy(
        update={
            "source": BASELINE_SEEDED_SOURCE,
            "license": "ETS2 1.62 baseline seed",
            "data_date": "2026-11-20",
            "fallback_used": True,
        }
    )
    for iso2, retired_src in (
        ("AE", "ae_moei"),
        ("IL", "il_moe"),
        ("NG", "ng_nbs"),
        ("ZA", "za_dmre_cef"),
    ):
        legacy_countries[iso2] = legacy_countries[iso2].model_copy(
            update={
                "source": retired_src,
                "license": "Retired portal",
                "data_date": "2026-11-01",
                "fallback_used": False,
            }
        )
    lock_path = tmp_path / "legacy_migration.lock.json"
    write_prices_lockfile(seeded.model_copy(update={"countries": legacy_countries}), lock_path)

    # Run 46 days after 2026-11-20 (>30d fallback limit, well inside 180d curated Tier 3 window)
    report = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        include_global=False,
        include_tier2=False,
        write_lock=True,
        transport=_pipeline_transport(),
        now_utc=datetime(2027, 1, 5, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    loaded = load_prices_lockfile(lock_path)

    # RU upgrades cleanly from baseline_1.62_seeded -> tier3_curated_baseline
    assert loaded.countries["RU"].source == TIER3_CURATED_BASELINE_SOURCE
    assert loaded.countries["RU"].data_date == baselines["RU"].verified_date
    assert loaded.countries["RU"].eur_per_liter == pytest.approx(
        baselines["RU"].diesel_eur_per_liter
    )

    # Retired Tier 2 portals migrate cleanly to curated Tier 3 / ProMods curated seed
    for iso2, expected_src in (
        ("AE", TIER3_CURATED_BASELINE_SOURCE),
        ("IL", PROMODS_CURATED_SEED_SOURCE),
        ("NG", TIER3_CURATED_BASELINE_SOURCE),
        ("ZA", TIER3_CURATED_BASELINE_SOURCE),
    ):
        assert loaded.countries[iso2].source == expected_src
        assert loaded.countries[iso2].data_date == baselines[iso2].verified_date
        assert loaded.countries[iso2].eur_per_liter == pytest.approx(
            baselines[iso2].diesel_eur_per_liter
        )

    # Zero price_lockfile_retained and zero stale_fallback alerts for RU/AE/IL/NG/ZA
    migrated_iso2s = {"RU", "AE", "IL", "NG", "ZA"}
    assert not any(
        a.code == "price_lockfile_retained" and a.scope in migrated_iso2s for a in report.alerts
    )
    assert not any(a.code == "stale_fallback" and a.scope in migrated_iso2s for a in report.alerts)

    # Existing CURATED_TIER3_SOURCES with data_date >= verified_date preserve data_date
    # on repricing (never artificially bumped to now_utc="2027-01-05")
    assert loaded.countries["KZ"].source == PROMODS_CURATED_SEED_SOURCE
    assert loaded.countries["KZ"].data_date == baselines["KZ"].verified_date
    assert loaded.countries["US"].source == TIER3_CURATED_BASELINE_SOURCE
    assert loaded.countries["US"].data_date == "2026-12-01"

    # Also verify RU migrating directly from retired ru_rosstat emits zero retention alerts
    ru_retired_countries = dict(loaded.countries)
    ru_retired_countries["RU"] = ru_retired_countries["RU"].model_copy(
        update={"source": "ru_rosstat", "data_date": "2026-11-01", "fallback_used": False}
    )
    ru_lock_path = tmp_path / "ru_retired.lock.json"
    write_prices_lockfile(
        loaded.model_copy(update={"countries": ru_retired_countries}), ru_lock_path
    )
    report_ru = run_price_fetch(
        lock_path=ru_lock_path,
        baseline_dir=BASELINE_DIR,
        include_global=False,
        include_tier2=False,
        write_lock=True,
        transport=_pipeline_transport(),
        now_utc=datetime(2027, 1, 5, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report_ru.ok is True
    ru_migrated = load_prices_lockfile(ru_lock_path).countries["RU"]
    assert ru_migrated.source == TIER3_CURATED_BASELINE_SOURCE
    assert ru_migrated.data_date == baselines["RU"].verified_date
    assert not any(
        a.code == "price_lockfile_retained" and a.scope == "RU" for a in report_ru.alerts
    )


def test_fuel_prices_eu_non_eu27_primary_vs_eu27_fallback_semantics_d03(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Amended D-03: fuel_prices_eu sets fallback_used=(iso2 in EU27_ISO2S)."""
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    lock_path = tmp_path / "d03_fpeu.lock.json"
    base = _pipeline_transport(fail_ec_wob=True)

    def _handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == FIONNHUGHES_CSV_URL:
            return httpx.Response(503, request=request, text="down")
        if url == FUEL_PRICES_EU_URL:
            return httpx.Response(
                200,
                text=(
                    "date,country_code,fuel,mean_eur,median_eur,flag,source_terms\n"
                    "2026-11-20,IS,sp95,1.810,1.810,,MIT\n"
                    "2026-11-20,IS,diesel,1.840,1.840,,MIT\n"
                    "2026-11-20,AU,sp95,1.140,1.140,,Open\n"
                    "2026-11-20,AU,diesel,1.120,1.120,,Open\n"
                    "2026-11-20,CH,sp95,1.920,1.920,,OPEN-BY\n"
                    "2026-11-20,CH,diesel,1.990,1.990,,OPEN-BY\n"
                    "2026-11-20,IT,sp95,1.810,1.810,,IODL 2.0\n"
                    "2026-11-20,IT,diesel,1.710,1.710,,IODL 2.0\n"
                ),
            )
        return base.handle_request(request)

    report = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        include_global=False,
        include_tier2=False,
        write_lock=True,
        transport=httpx.MockTransport(_handler),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    loaded = load_prices_lockfile(lock_path)

    # All non-EU27 territories covered by fuel_prices_eu count as primary live updates
    for non_eu_iso2 in ("IS", "AU", "CH"):
        assert loaded.countries[non_eu_iso2].source == "fuel_prices_eu"
        assert loaded.countries[non_eu_iso2].fallback_used is False

    # EU-27 territory (IT) falling back to fuel_prices_eu when EC WOB fails keeps fallback
    assert loaded.countries["IT"].source == "fuel_prices_eu"
    assert loaded.countries["IT"].fallback_used is True


def test_run_price_fetch_stage2_barrier_parallelism_d09(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """D-09: Independent Stage 2 fuel feeds run concurrently across worker threads."""
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    base = _pipeline_transport()
    barrier = threading.Barrier(4, timeout=5.0)
    barrier_urls = frozenset({EC_WOB_LANDING_URL, FR_ECONOMIE_URL, ES_MITECO_URL, NO_SSB_09654_URL})
    lock = threading.Lock()
    barrier_hits: set[str] = set()

    def _handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url in barrier_urls:
            barrier.wait()
            with lock:
                barrier_hits.add(url)
        return base.handle_request(request)

    report = run_price_fetch(
        lock_path=tmp_path / "barrier.lock.json",
        baseline_dir=BASELINE_DIR,
        include_global=False,
        include_tier2=False,
        write_lock=False,
        max_workers=8,
        transport=httpx.MockTransport(_handler),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    assert barrier_hits == barrier_urls


@pytest.mark.parametrize("bad_workers", [0, MAX_FETCH_WORKERS + 1, -1, True])
def test_run_price_fetch_max_workers_validation_rejects_invalid_before_http_client(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    bad_workers: int,
) -> None:
    """D-09: Invalid max_workers raises ValueError immediately before creating an HTTP client."""
    import ets2_realism.fetch.pipeline as pipeline_mod

    def _fail_create(
        *, timeout: float = 20.0, transport: httpx.BaseTransport | None = None
    ) -> httpx.Client:
        raise AssertionError(
            f"create_http_client must not be called for invalid max_workers={bad_workers!r}"
        )

    monkeypatch.setattr(pipeline_mod, "create_http_client", _fail_create)
    with pytest.raises(ValueError, match="max_workers"):
        run_price_fetch(
            lock_path=tmp_path / "invalid_workers.lock.json",
            baseline_dir=BASELINE_DIR,
            write_lock=False,
            max_workers=bad_workers,
        )


@pytest.mark.parametrize(
    ("pipeline_timeout", "expected_tier2_timeout"),
    [
        (20.0, TIER2_DEFAULT_TIMEOUT_SECONDS),
        (5.0, 5.0),
    ],
)
def test_run_price_fetch_tier2_timeout_cap_and_single_retry_budget_d08(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    pipeline_timeout: float,
    expected_tier2_timeout: float,
) -> None:
    """D-08: Active Tier 2 portals receive min(timeout, 10.0) and at most 1 retry on HTTP 503."""
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    base = _pipeline_transport()
    tier2_urls = {
        IS_GASVAKTIN_URL,
        CH_BFS_LIK_URL,
        MD_ANRE_URL,
        MK_ERC_URL,
        SA_ARAMCO_URL,
    }
    lock = threading.Lock()
    observed_timeouts: dict[str, list[dict[str, float | None]]] = {u: [] for u in tier2_urls}
    attempt_counts: dict[str, int] = {u: 0 for u in tier2_urls}

    def _handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url in tier2_urls:
            ext_timeout = cast(dict[str, float | None], request.extensions["timeout"])
            with lock:
                observed_timeouts[url].append(dict(ext_timeout))
                attempt_counts[url] += 1
            if url == SA_ARAMCO_URL:
                return httpx.Response(503, request=request, text="transient outage")
            return httpx.Response(403, request=request, text="blocked")
        return base.handle_request(request)

    report = run_price_fetch(
        lock_path=tmp_path / "tier2_budget.lock.json",
        baseline_dir=BASELINE_DIR,
        include_global=False,
        include_tier2=True,
        timeout=pipeline_timeout,
        max_workers=8,
        write_lock=False,
        transport=httpx.MockTransport(_handler),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    assert report.tier2_feeds_failed == 5
    assert attempt_counts[SA_ARAMCO_URL] == 1 + TIER2_DEFAULT_MAX_RETRIES
    for url in tier2_urls:
        assert observed_timeouts[url], f"Expected request to {url}"
        for timeout_dict in observed_timeouts[url]:
            assert timeout_dict["connect"] == pytest.approx(expected_tier2_timeout)
            assert timeout_dict["read"] == pytest.approx(expected_tier2_timeout)
            assert timeout_dict["write"] == pytest.approx(expected_tier2_timeout)
            assert timeout_dict["pool"] == pytest.approx(expected_tier2_timeout)


def test_run_price_fetch_nl_cbs_uses_now_utc_date_d01_d09(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """D-01 / D-09: nl_cbs_80416ned receives now_utc.date() for its 30-day $filter cutoff."""
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    base = _pipeline_transport()
    lock = threading.Lock()
    nl_urls: list[str] = []

    def _handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url.startswith(NL_CBS_80416NED_URL):
            with lock:
                nl_urls.append(url)
        return base.handle_request(request)

    report = run_price_fetch(
        lock_path=tmp_path / "nl_date.lock.json",
        baseline_dir=BASELINE_DIR,
        include_global=False,
        include_tier2=False,
        write_lock=False,
        max_workers=DEFAULT_FETCH_MAX_WORKERS,
        transport=httpx.MockTransport(_handler),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    assert nl_urls
    # 2026-11-20 minus 30 days = 2026-10-21
    assert "Perioden%20ge%20'20261021'" in nl_urls[0]


def test_run_price_fetch_byte_identical_across_worker_counts_with_reversed_delays(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """D-08/D-09: Byte-identical lockfile & report across max_workers=1, 4, 8 (reversed delays)."""
    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    monkeypatch.delenv("EIA_API_KEY", raising=False)
    monkeypatch.delenv("OPINET_API_KEY", raising=False)
    monkeypatch.delenv("CNE_API_TOKEN", raising=False)

    ch_xlsx_bytes = _build_ch_bfs_pipeline_xlsx()
    extra_rates = {
        **_RATES,
        "USD": 1.08,
        "BRL": 6.20,
        "ARS": 1080.0,
        "COP": 4700.0,
        "CLP": 1020.0,
        "MYR": 4.80,
        "JPY": 165.0,
        "KRW": 1500.0,
        "MDL": 19.20,
        "SAR": 4.05,
    }

    # Monotonically reversed delays so later canonical slots finish earlier under concurrency
    delay_rules: tuple[tuple[str, float], ...] = (
        ("https://api.frankfurter.dev/v2/rates", 0.024),
        (ECB_DAILY_XML_URL, 0.018),
        (FAWAZ_JSDELIVR_URL, 0.010),
        (CBR_DAILY_XML_URL, 0.001),
        (EC_WOB_LANDING_URL, 0.030),
        (UK_DESNZ_LANDING_URL, 0.026),
        (NO_SSB_09654_URL, 0.024),
        (FR_ECONOMIE_URL, 0.022),
        (DE_TANKERKOENIG_URL, 0.004),
        (ES_MITECO_URL, 0.018),
        (IT_MIMIT_URL, 0.016),
        (NL_CBS_80416NED_URL, 0.014),
        (FUEL_PRICES_EU_URL, 0.012),
        (US_EIA_V2_URL, 0.010),
        (BR_ANP_DIESEL_GNV_URL, 0.009),
        (AR_ENERGIA_CKAN_PRIMARY_URL, 0.008),
        (CO_SICOM_CATALOG_URL, 0.007),
        (CL_CNE_V4_URL, 0.006),
        (MY_OPENDOSM_URL, 0.005),
        (JP_METI_LANDING_URL, 0.004),
        (KR_OPINET_URL, 0.003),
        (IS_GASVAKTIN_URL, 0.002),
        (CH_BFS_LIK_URL, 0.002),
        (MD_ANRE_URL, 0.001),
        (MK_ERC_URL, 0.001),
        (SA_ARAMCO_URL, 0.001),
    )

    def _delay_for(url: str) -> float:
        for prefix, seconds in delay_rules:
            if url.startswith(prefix):
                return seconds
        return 0.0

    lock_bytes_by_workers: dict[int, bytes] = {}
    report_json_by_workers: dict[int, str] = {}
    seen_threads_by_workers: dict[int, set[int]] = {}
    peak_in_flight_by_workers: dict[int, dict[str, int]] = {}
    provider_order_by_workers: dict[int, list[str]] = {}

    for workers in (1, 4, 8):
        base = _global_pipeline_transport()
        guard = threading.Lock()
        seen_threads: set[int] = set()
        in_flight: dict[str, int] = {}
        peak_in_flight: dict[str, int] = {}

        def _handler(
            request: httpx.Request,
            *,
            _base: httpx.MockTransport = base,
            _guard: threading.Lock = guard,
            _seen_threads: set[int] = seen_threads,
            _in_flight: dict[str, int] = in_flight,
            _peak_in_flight: dict[str, int] = peak_in_flight,
        ) -> httpx.Response:
            url = str(request.url)
            host = request.url.host.lower()
            with _guard:
                _seen_threads.add(threading.get_ident())
                current = _in_flight.get(host, 0) + 1
                _in_flight[host] = current
                if current > _peak_in_flight.get(host, 0):
                    _peak_in_flight[host] = current
            try:
                delay = _delay_for(url)
                if delay > 0.0:
                    time.sleep(delay)
                if url.startswith("https://api.frankfurter.dev/v2/rates"):
                    return httpx.Response(
                        200,
                        json=[
                            {"date": "2026-11-20", "base": "EUR", "quote": c, "rate": r}
                            for c, r in sorted(extra_rates.items())
                        ],
                    )
                if url in {FAWAZ_JSDELIVR_URL, FAWAZ_CLOUDFLARE_URL}:
                    return httpx.Response(
                        200,
                        json={
                            "date": "2026-11-20",
                            "eur": {c.lower(): r for c, r in extra_rates.items()},
                        },
                    )
                if url == IS_GASVAKTIN_URL:
                    return httpx.Response(
                        200,
                        json={
                            "timestampPriceChanges": "2026-11-20T06:00:00.000",
                            "stations": [{"bensin95": 312.0, "diesel": 320.0}],
                        },
                    )
                if url == CH_BFS_LIK_URL:
                    return httpx.Response(200, content=ch_xlsx_bytes)
                if url == MD_ANRE_URL:
                    return httpx.Response(
                        200,
                        text=(
                            "<html><body><p>20.11.2026</p><table>"
                            "<tr><td>Benzina COR 95</td><td>24,18 lei/L</td></tr>"
                            "<tr><td>Motorina standard</td><td>21,05 lei/L</td></tr>"
                            "</table></body></html>"
                        ),
                    )
                if url == MK_ERC_URL:
                    return httpx.Response(
                        200,
                        text=(
                            "<html><body><p>20.11.2026</p><table>"
                            "<tr><td>ЕУРОСУПЕР БС - 95</td><td>82,00</td></tr>"
                            "<tr><td>ЕУРОДИЗЕЛ БС</td><td>76,50</td></tr>"
                            "</table></body></html>"
                        ),
                    )
                if url == SA_ARAMCO_URL:
                    return httpx.Response(
                        200,
                        text=(
                            "<html><body>"
                            "<h2>Prices for the month of November 2026 (﷼ /liter)</h2>"
                            "<div><h3>2.18</h3><p>Gasoline 91</p></div>"
                            "<div><h3>2.33</h3><p>Gasoline 95</p></div>"
                            "<div><h3>5.09</h3><p>Gasoline 98</p></div>"
                            "<div><h3>1.79</h3><p>Diesel</p></div>"
                            "</body></html>"
                        ),
                    )
                return _base.handle_request(request)
            finally:
                with _guard:
                    _in_flight[host] -= 1

        lock_path = tmp_path / f"prices_w{workers}.lock.json"
        report = run_price_fetch(
            lock_path=lock_path,
            baseline_dir=BASELINE_DIR,
            include_global=True,
            include_tier2=True,
            write_lock=True,
            max_workers=workers,
            tankerkoenig_api_key="tk-det-key",
            eia_api_key="eia-det-key",
            opinet_api_key="opinet-det-key",
            cne_api_token="cne-det-key",
            transport=httpx.MockTransport(_handler),
            now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
            sleep_fn=lambda _: None,
        )
        assert report.ok is True
        assert report.eu_tier1_feeds_succeeded == 7
        assert report.global_tier1_feeds_succeeded == 5
        assert report.tier2_feeds_succeeded == 5

        lock_bytes_by_workers[workers] = lock_path.read_bytes()
        normalized_report = report.model_copy(
            update={"lock_path": pathlib.Path("prices.lock.json")}
        )
        report_json_by_workers[workers] = normalized_report.model_dump_json()
        seen_threads_by_workers[workers] = seen_threads
        peak_in_flight_by_workers[workers] = peak_in_flight
        provider_order_by_workers[workers] = [s.provider for s in report.provider_statuses]

    # Exact byte-for-byte equality across max_workers = 1, 4, 8
    assert lock_bytes_by_workers[1] == lock_bytes_by_workers[4] == lock_bytes_by_workers[8]
    assert report_json_by_workers[1] == report_json_by_workers[4] == report_json_by_workers[8]
    assert (
        provider_order_by_workers[1] == provider_order_by_workers[4] == provider_order_by_workers[8]
    )

    # max_workers=1 runs inline on the main thread; max_workers=8 fans out across worker threads
    assert seen_threads_by_workers[1] == {threading.get_ident()}
    assert len(seen_threads_by_workers[8]) > 1

    # Per-host concurrency never exceeds 2, and de_tankerkoenig's 5-city loop stays sequential (<=1)
    for workers in (1, 4, 8):
        assert max(peak_in_flight_by_workers[workers].values()) <= 2
        assert peak_in_flight_by_workers[workers]["creativecommons.tankerkoenig.de"] == 1


def test_cli_fetch_max_workers_default_forwarding_and_validation_d09(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """D-09: `fetch --max-workers` defaults to 8, forwards cleanly, and exits 1 on invalid."""
    import ets2_realism.cli as cli_mod
    import ets2_realism.fetch.fx as fx_mod
    import ets2_realism.fetch.pipeline as pipeline_mod

    # 1. Default parser value is DEFAULT_FETCH_MAX_WORKERS (8)
    parsed = build_parser().parse_args(["fetch"])
    assert parsed.max_workers == DEFAULT_FETCH_MAX_WORKERS == 8

    # 2. Full fetch forwards --max-workers 4 to run_price_fetch() and returns 0
    seen_workers: list[int] = []
    orig_run_price_fetch = cli_mod.run_price_fetch

    def _spy_run_price_fetch(
        *,
        lock_path: pathlib.Path = pathlib.Path("state/prices.lock.json"),
        baseline_dir: pathlib.Path | None = None,
        allow_jump_iso2: frozenset[str] = frozenset(),
        fx_only: bool = False,
        seed_offline: bool = False,
        include_global: bool = True,
        include_tier2: bool = True,
        timeout: float = 20.0,
        write_lock: bool = True,
        max_workers: int = DEFAULT_FETCH_MAX_WORKERS,
    ) -> object:
        seen_workers.append(max_workers)
        return orig_run_price_fetch(
            lock_path=lock_path,
            baseline_dir=baseline_dir,
            allow_jump_iso2=allow_jump_iso2,
            fx_only=fx_only,
            seed_offline=seed_offline,
            include_global=include_global,
            include_tier2=include_tier2,
            timeout=timeout,
            write_lock=write_lock,
            transport=_pipeline_transport(),
            sleep_fn=lambda _: None,
            max_workers=max_workers,
        )

    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    monkeypatch.setattr(cli_mod, "run_price_fetch", _spy_run_price_fetch)
    rc_full = main(
        [
            "fetch",
            "--no-global",
            "--no-tier2",
            "--max-workers",
            "4",
            "--lock-path",
            str(tmp_path / "cli_w4.lock.json"),
            "--baseline-dir",
            str(BASELINE_DIR),
            "--dry-run",
            "--json",
        ]
    )
    cap_full = capsys.readouterr()
    assert rc_full == 0, cap_full.err
    assert json.loads(cap_full.out)["ok"] is True
    assert seen_workers == [4]

    # 3. --fx-only --max-workers 4 forwards max_workers=4 without resolving bundled baseline_dir
    monkeypatch.setattr(cli_mod, "run_price_fetch", orig_run_price_fetch)
    seen_fx_workers: list[int] = []
    orig_fx_only = pipeline_mod.run_fx_only_fetch

    def _fail_resolve(rel_posix: str, *, explicit: pathlib.Path | str | None = None) -> object:
        raise FileNotFoundError(f"unexpected eager resolution of {rel_posix!r} ({explicit!r})")

    orig_fx_create = fx_mod.create_http_client

    def _patched_fx_create(
        *, timeout: float = 20.0, transport: httpx.BaseTransport | None = None
    ) -> httpx.Client:
        return orig_fx_create(timeout=timeout, transport=transport or _pipeline_transport())

    def _spy_fx_only(
        *,
        lock_path: pathlib.Path,
        timeout: float = 20.0,
        write_lock: bool = False,
        transport: httpx.BaseTransport | None = None,
        fetched_at: str | None = None,
        sleep_fn: object = None,
        max_workers: int = DEFAULT_FETCH_MAX_WORKERS,
    ) -> object:
        seen_fx_workers.append(max_workers)
        return orig_fx_only(
            lock_path=lock_path,
            timeout=timeout,
            write_lock=write_lock,
            transport=transport,
            fetched_at=fetched_at,
            sleep_fn=lambda _: None,
            max_workers=max_workers,
        )

    monkeypatch.setattr(cli_mod, "resolve_bundled_path", _fail_resolve)
    monkeypatch.setattr(pipeline_mod, "resolve_bundled_path", _fail_resolve)
    monkeypatch.setattr(pipeline_mod, "run_fx_only_fetch", _spy_fx_only)
    monkeypatch.setattr(fx_mod, "create_http_client", _patched_fx_create)

    rc_fx = main(
        [
            "fetch",
            "--fx-only",
            "--max-workers",
            "4",
            "--lock-path",
            str(tmp_path / "cli_fx_w4.lock.json"),
            "--dry-run",
            "--json",
        ]
    )
    cap_fx = capsys.readouterr()
    assert rc_fx == 0, cap_fx.err
    assert json.loads(cap_fx.out)["ok"] is True
    assert seen_fx_workers == [4]

    # 4. Out-of-range --max-workers (0 and 17) exit 1 with clear stderr error naming --max-workers
    for invalid_arg in ("0", str(MAX_FETCH_WORKERS + 1)):
        rc_bad = main(["fetch", "--max-workers", invalid_arg, "--dry-run"])
        cap_bad = capsys.readouterr()
        assert rc_bad == 1
        assert "--max-workers" in cap_bad.err


def test_d07_demoted_feeds_standalone_callable_zero_default_outage_and_clean_migration(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """D-07: Demoted feeds stay exported/callable standalone while default CI skips them cleanly."""
    from ets2_realism.fetch import (
        create_http_client,
        fetch_ar_energia,
        fetch_br_anp,
        fetch_it_mimit,
        fetch_jp_meti,
    )
    from ets2_realism.normalize.currencies import load_tier3_fuel_baselines

    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    monkeypatch.delenv("EIA_API_KEY", raising=False)
    monkeypatch.delenv("OPINET_API_KEY", raising=False)
    monkeypatch.delenv("CNE_API_TOKEN", raising=False)

    demoted_sources = {"ar_energia", "br_anp", "jp_meti", "it_mimit"}
    assert demoted_sources <= RETIRED_LIVE_SOURCES

    # (a) All 4 demoted feeds remain exported from ets2_realism.fetch and callable standalone
    with create_http_client(transport=_global_pipeline_transport()) as client:
        ar_res = fetch_ar_energia(client, sleep_fn=lambda _: None)
        br_res = fetch_br_anp(client, sleep_fn=lambda _: None)
        it_res = fetch_it_mimit(client, sleep_fn=lambda _: None)
        jp_res = fetch_jp_meti(client, sleep_fn=lambda _: None)

    for res, expected_iso2 in (
        (ar_res, "AR"),
        (br_res, "BR"),
        (it_res, "IT"),
        (jp_res, "JP"),
    ):
        assert res.ok is True, f"Standalone {res.feed_name} failed: {res.error}"
        assert [q.iso2 for q in res.quotes] == [expected_iso2]
        assert {"diesel", "petrol_95"} <= set(res.quotes[0].prices_by_grade)

    # (b) Seed an existing lockfile with IT/AR/BR/JP previously populated by the 4 demoted sources
    baselines = load_tier3_fuel_baselines().baselines
    bl = CountriesBaseline.model_validate_json((BASELINE_DIR / "countries.json").read_text("utf-8"))
    seeded = seed_initial_lockfile(bl, seed_date="2026-11-15", updated_at="2026-11-15T06:00:00Z")
    legacy_countries = dict(seeded.countries)
    legacy_countries["IT"] = legacy_countries["IT"].model_copy(
        update={
            "eur_per_liter": 1.709,
            "local_prices": {
                **legacy_countries["IT"].local_prices,
                "diesel": 1.709,
                "petrol_95": 1.809,
                "petrol_98": 1.959,
                "lpg": 0.739,
            },
            "source": "it_mimit",
            "license": "Legacy live feed",
            "data_date": "2026-11-18",
            "fallback_used": False,
        }
    )
    for iso2, old_source in (
        ("AR", "ar_energia"),
        ("BR", "br_anp"),
        ("JP", "jp_meti"),
    ):
        legacy_countries[iso2] = legacy_countries[iso2].model_copy(
            update={
                "source": old_source,
                "license": "Legacy live feed",
                "data_date": "2026-11-18",
                "fallback_used": False,
            }
        )
    lock_path = tmp_path / "d07_migration.lock.json"
    write_prices_lockfile(seeded.model_copy(update={"countries": legacy_countries}), lock_path)

    demoted_url_prefixes = (
        IT_MIMIT_URL,
        BR_ANP_DIESEL_GNV_URL,
        BR_ANP_GASOLINA_ETANOL_URL,
        AR_ENERGIA_CKAN_PRIMARY_URL,
        "https://datos.energia.gob.ar/",
        JP_METI_LANDING_URL,
    )
    base = _global_pipeline_transport()
    hit_demoted_urls: list[str] = []
    guard = threading.Lock()

    def _guarded_handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if any(url.startswith(prefix) for prefix in demoted_url_prefixes):
            with guard:
                hit_demoted_urls.append(url)
            return httpx.Response(403, request=request, text="cloud IP blocked")
        if url == FUEL_PRICES_EU_URL:
            return httpx.Response(
                200,
                text=(
                    "date,country_code,fuel,mean_eur,median_eur,flag,source_terms\n"
                    "2026-11-20,IS,sp95,1.810,1.810,,MIT\n"
                    "2026-11-20,IS,diesel,1.840,1.840,,MIT\n"
                    "2026-11-20,IT,sp95,1.810,1.810,,IODL 2.0\n"
                    "2026-11-20,IT,sp98,1.945,1.945,,IODL 2.0\n"
                    "2026-11-20,IT,diesel,1.710,1.710,,IODL 2.0\n"
                    "2026-11-20,IT,lpg,0.740,0.740,,IODL 2.0\n"
                ),
            )
        return base.handle_request(request)

    report = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        include_global=True,
        include_tier2=False,
        write_lock=True,
        transport=httpx.MockTransport(_guarded_handler),
        now_utc=datetime(2026, 12, 2, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    assert hit_demoted_urls == [], (
        f"Default pipeline must not call demoted URLs: {hit_demoted_urls}"
    )
    scheduled_providers = {s.provider for s in report.provider_statuses}
    assert demoted_sources.isdisjoint(scheduled_providers)
    assert not any(a.scope in demoted_sources for a in report.alerts)

    loaded = load_prices_lockfile(lock_path)
    # IT transitions seamlessly to live EC WOB + fuel_prices_eu D2 4-grade supplementation
    it_entry = loaded.countries["IT"]
    assert it_entry.source == "ec_weekly_oil_bulletin"
    assert it_entry.fallback_used is False
    assert it_entry.local_prices["diesel"] == pytest.approx(1.710)
    assert it_entry.local_prices["petrol_95"] == pytest.approx(1.810)
    assert it_entry.local_prices["petrol_98"] == pytest.approx(1.945)
    assert it_entry.local_prices["lpg"] == pytest.approx(0.740)
    assert "petrol_98" not in it_entry.derived_grades
    assert "lpg" not in it_entry.derived_grades

    # AR, BR, JP migrate cleanly from RETIRED_LIVE_SOURCES -> curated Tier 3 (zero retention alerts)
    for iso2 in ("AR", "BR", "JP"):
        entry = loaded.countries[iso2]
        assert entry.source == TIER3_CURATED_BASELINE_SOURCE
        assert entry.data_date == baselines[iso2].verified_date == "2026-12-02"
        assert entry.eur_per_liter == pytest.approx(baselines[iso2].diesel_eur_per_liter)
        assert entry.fallback_used is True

    assert not any(
        a.code == "price_lockfile_retained" and a.scope in {"AR", "BR", "JP", "IT"}
        for a in report.alerts
    )


def test_run_price_fetch_tier3_refresh_advances_data_date_and_clears_staleness_md01(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """MD-01: Refreshed tier3_fuel_baselines advances data_date without false bump to today_iso."""
    from ets2_realism.normalize.currencies import load_tier3_fuel_baselines

    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    baselines = load_tier3_fuel_baselines().baselines
    lock_path = tmp_path / "md01.lock.json"
    lock_path.write_bytes(COMMITTED_LOCK_PATH.read_bytes())

    # Committed lockfile has AE/IL/NG/ZA/AR/BR/JP on curated Tier 3 at data_date="2026-11-20",
    # whereas data/curated/tier3_fuel_baselines.json refreshed them to verified_date="2026-12-02".
    # Run on 2027-05-25: >180d past 2026-11-20 (186d), <180d past 2026-12-02 (174d).
    report_refresh = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        include_global=False,
        include_tier2=False,
        write_lock=True,
        transport=_pipeline_transport(),
        now_utc=datetime(2027, 5, 25, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report_refresh.ok is True
    loaded_refresh = load_prices_lockfile(lock_path)

    refreshed_iso2s = ("AE", "IL", "NG", "ZA", "AR", "BR", "JP")
    for iso2 in refreshed_iso2s:
        entry = loaded_refresh.countries[iso2]
        t3 = baselines[iso2]
        assert entry.data_date == t3.verified_date == "2026-12-02"
        assert entry.eur_per_liter == pytest.approx(t3.diesel_eur_per_liter)
    assert not any(
        a.code == "stale_tier3_curated" and a.scope in refreshed_iso2s
        for a in report_refresh.alerts
    )

    # Second run on 2027-07-01 (>180d past 2026-12-02) with unchanged baselines MUST NOT falsely
    # bump data_date to "2027-07-01" and MUST emit stale_tier3_curated warnings!
    report_stale = run_price_fetch(
        lock_path=lock_path,
        baseline_dir=BASELINE_DIR,
        include_global=False,
        include_tier2=False,
        write_lock=True,
        transport=_pipeline_transport(),
        now_utc=datetime(2027, 7, 1, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report_stale.ok is True
    loaded_stale = load_prices_lockfile(lock_path)
    for iso2 in refreshed_iso2s:
        assert loaded_stale.countries[iso2].data_date == "2026-12-02"
    stale_scopes = {a.scope for a in report_stale.alerts if a.code == "stale_tier3_curated"}
    assert set(refreshed_iso2s) <= stale_scopes


def test_fionnhughes_slot_computed_dynamically_after_eu_nationals_in01(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """IN-01: fionnhughes fallback inserts dynamically right before fuel_prices_eu (no magic 7)."""
    import ets2_realism.fetch.pipeline as pipeline_mod

    monkeypatch.delenv("TANKERKOENIG_API_KEY", raising=False)
    assert not hasattr(pipeline_mod, "_FIONNHUGHES_INSERT_SLOT")

    report = run_price_fetch(
        lock_path=tmp_path / "in01.lock.json",
        baseline_dir=BASELINE_DIR,
        include_global=False,
        include_tier2=False,
        write_lock=False,
        transport=_pipeline_transport(fail_ec_wob=True),
        now_utc=datetime(2026, 11, 20, 6, 0, 0, tzinfo=UTC),
        sleep_fn=lambda _: None,
    )
    assert report.ok is True
    providers = [s.provider for s in report.provider_statuses]
    nl_idx = providers.index("nl_cbs_80416ned")
    fh_idx = providers.index("fionnhughes_ec_wob")
    fp_idx = providers.index("fuel_prices_eu")
    assert fh_idx == nl_idx + 1
    assert fp_idx == fh_idx + 1
