"""Opt-in live HTTPS canary suite for FX, EU/Global Tier 1, Tier 2, OSM rules & dry-run SLA.

Deselected by default via ``pyproject.toml`` (``addopts = ["-ra", "--strict-markers", "-m",
"not live_network"]``) so offline development and PR CI runs never touch the network.

Run explicitly when network access is available:
    uv run python -u -m pytest -m live_network -v tests/test_live_canaries.py
"""

from __future__ import annotations

import json
import os
import time
from collections.abc import Iterator, Mapping
from datetime import UTC, date, datetime
from pathlib import Path
from typing import cast

import httpx
import pytest

from ets2_realism.audit.osm_speeds import (
    DEFAULT_WESTNORDOST_RULES_URL,
    WESTNORDOST_ALLOWED_HOSTS,
)
from ets2_realism.fetch import (
    EU27_ISO2S,
    RawCountryFuelQuote,
    RawFuelFeedResult,
    create_http_client,
    fetch_all_fx_quotes,
    fetch_ar_energia,
    fetch_br_anp,
    fetch_bytes_with_retry,
    fetch_cbr_daily_xml,
    fetch_ch_bfs_lik,
    fetch_cl_cne,
    fetch_co_sicom,
    fetch_de_tankerkoenig,
    fetch_ec_weekly_oil_bulletin,
    fetch_ecb_daily_xml,
    fetch_es_miteco,
    fetch_fawazahmed0_eur,
    fetch_fionnhughes_fallback,
    fetch_fr_economie,
    fetch_frankfurter_v2,
    fetch_fuel_prices_eu,
    fetch_is_gasvaktin,
    fetch_it_mimit,
    fetch_jp_meti,
    fetch_kr_opinet,
    fetch_md_anre,
    fetch_mk_erc,
    fetch_my_opendosm,
    fetch_nl_cbs_80416ned,
    fetch_no_ssb_09654,
    fetch_sa_aramco,
    fetch_uk_desnz,
    fetch_us_eia_v2,
    run_price_fetch,
)
from ets2_realism.fetch.ec_bulletin import FUEL_PRICES_EU_LICENSE
from ets2_realism.normalize.currencies import (
    ALL_CURRENCY_SANITY_BANDS,
    ALL_REFERENCE_FX_RATES,
    CURRENCY_EXCLUDED_PROVIDERS,
    ECB_COVERED_CURRENCIES,
)
from ets2_realism.normalize.fx import FxProviderQuote, cross_validate_fx_rates
from ets2_realism.normalize.models import FuelGrade

pytestmark = pytest.mark.live_network

_DRY_RUN_SLA_SECONDS = 90.0
_REQUIRED_CORE_GRADES: frozenset[FuelGrade] = frozenset({"diesel", "petrol_95"})
_DUAL_REGIME_OR_UPDATED_FX: tuple[str, ...] = ("IRR", "VES", "SYP", "KPW")
_DISALLOWED_FX_ALERT_CODES: frozenset[str] = frozenset(
    {"fx_sanity_rejected", "fx_divergence_rejected", "fx_divergence_halt"}
)
_DEMOTED_FEEDS: frozenset[str] = frozenset({"ar_energia", "it_mimit", "br_anp", "jp_meti"})
_DEMOTED_DIAGNOSTIC_ERROR_TOKENS: tuple[str, ...] = (
    "http 403",
    "http 404",
    "http 429",
    "http 5",
    "timed out",
    "timeout",
    "connection",
    "errno 104",
    "reset by peer",
    "ssl",
    "yielded no valid",
    "no valid",
    "empty",
    "redirect",
)


@pytest.fixture(scope="module")
def live_client() -> Iterator[httpx.Client]:
    """Shared hardened HTTPS client for opt-in live canary checks."""
    with create_http_client(timeout=20.0) as client:
        yield client


def _assert_valid_iso_date(value: str | None, *, label: str) -> date:
    assert value is not None and value.strip() != "", f"{label} missing data_date"
    return date.fromisoformat(value)


def _assert_recent_date(value: str | None, *, label: str, max_age_days: int = 30) -> None:
    parsed = _assert_valid_iso_date(value, label=label)
    today = datetime.now(UTC).date()
    age_days = (today - parsed).days
    assert -2 <= age_days <= max_age_days, (
        f"{label} data_date {parsed.isoformat()} is not within recent {max_age_days} days "
        f"of {today.isoformat()} (age={age_days}d)"
    )


def _assert_rates_in_sanity_bands(provider: str, rates: Mapping[str, float]) -> None:
    for currency, rate in sorted(rates.items()):
        if currency not in ALL_CURRENCY_SANITY_BANDS:
            continue
        if provider in CURRENCY_EXCLUDED_PROVIDERS.get(currency, frozenset()):
            continue
        low, high = ALL_CURRENCY_SANITY_BANDS[currency]
        assert low <= rate <= high, (
            f"{provider} rate for {currency} ({rate}) outside sanity band [{low}, {high}]"
        )


def _assert_single_country_feed(
    res: RawFuelFeedResult,
    *,
    expected_iso2: str,
    expected_currency: str,
    required_grades: frozenset[FuelGrade] = _REQUIRED_CORE_GRADES,
) -> RawCountryFuelQuote:
    assert res.skipped is False, f"{res.feed_name} unexpectedly skipped: {res.skip_reason}"
    assert res.ok is True, f"{res.feed_name} failed ({res.error_code or 'error'}): {res.error}"
    _assert_valid_iso_date(res.data_date, label=res.feed_name)
    quotes_by_iso2 = {q.iso2: q for q in res.quotes}
    assert expected_iso2 in quotes_by_iso2, (
        f"{res.feed_name} missing expected country {expected_iso2}; got {sorted(quotes_by_iso2)}"
    )
    quote = quotes_by_iso2[expected_iso2]
    assert quote.currency == expected_currency, (
        f"{res.feed_name} expected currency {expected_currency}, got {quote.currency}"
    )
    assert required_grades <= set(quote.prices_by_grade), (
        f"{res.feed_name} missing grades {sorted(required_grades - set(quote.prices_by_grade))}; "
        f"got {sorted(quote.prices_by_grade)}"
    )
    for grade, price in quote.prices_by_grade.items():
        assert price > 0.0, f"{res.feed_name} non-positive {grade} price: {price}"
    return quote


def _assert_demoted_standalone_feed(
    res: RawFuelFeedResult,
    *,
    expected_iso2: str,
    expected_currency: str,
) -> None:
    """Validate a D-07 demoted standalone feed; xfail known upstream/cloud-IP failures only."""
    assert res.skipped is False, f"{res.feed_name} unexpectedly skipped: {res.skip_reason}"
    if not res.ok:
        err_lower = (res.error or "").lower()
        if any(token in err_lower for token in _DEMOTED_DIAGNOSTIC_ERROR_TOKENS):
            pytest.xfail(
                f"{res.feed_name} demoted per D-07 (known cloud-IP/upstream outage): {res.error}"
            )
    _assert_single_country_feed(
        res,
        expected_iso2=expected_iso2,
        expected_currency=expected_currency,
    )


def _assert_waf_sensitive_tier2_feed(
    res: RawFuelFeedResult,
    *,
    expected_iso2: str,
    expected_currency: str,
) -> None:
    if not res.ok and res.error_code == "tier2_rate_limited":
        pytest.xfail(
            f"{res.feed_name} returned transient WAF/rate-limit (tier2_rate_limited): {res.error}"
        )
    assert res.error_code not in {"tier2_selector_drift", "tier2_encoding_error"}, (
        f"{res.feed_name} failed with parser/encoding drift ({res.error_code}): {res.error}"
    )
    _assert_single_country_feed(
        res,
        expected_iso2=expected_iso2,
        expected_currency=expected_currency,
    )


def _require_env_secret(env_var: str) -> str:
    secret = os.environ.get(env_var, "").strip()
    if not secret:
        pytest.skip(f"{env_var} environment variable is not set")
    return secret


def _assert_secret_not_leaked(res: RawFuelFeedResult, secret: str) -> None:
    assert secret not in (res.error or ""), f"Raw API secret leaked into {res.feed_name}.error"
    assert secret not in res.model_dump_json(), (
        f"Raw API secret leaked into serialized {res.feed_name} result"
    )


# ---------------------------------------------------------------------------
# Group 1 — Core FX & Cross-Validation (Strict FAIL)
# ---------------------------------------------------------------------------


def test_live_fx_frankfurter_v2(live_client: httpx.Client) -> None:
    quote = fetch_frankfurter_v2(live_client)
    assert quote.provider == "frankfurter_v2"
    _assert_valid_iso_date(quote.data_date, label="frankfurter_v2")
    assert set(quote.rates) >= ECB_COVERED_CURRENCIES
    _assert_rates_in_sanity_bands(quote.provider, quote.rates)


def test_live_fx_ecb_daily_xml(live_client: httpx.Client) -> None:
    quote = fetch_ecb_daily_xml(live_client)
    assert quote.provider == "ecb_xml"
    _assert_valid_iso_date(quote.data_date, label="ecb_xml")
    assert set(quote.rates) >= ECB_COVERED_CURRENCIES
    _assert_rates_in_sanity_bands(quote.provider, quote.rates)


def test_live_fx_fawazahmed0(live_client: httpx.Client) -> None:
    quote = fetch_fawazahmed0_eur(live_client)
    assert quote.provider == "fawazahmed0"
    _assert_valid_iso_date(quote.data_date, label="fawazahmed0")
    assert len(quote.rates) >= 120
    assert set(quote.rates) >= ECB_COVERED_CURRENCIES
    assert "RUB" in quote.rates
    _assert_rates_in_sanity_bands(quote.provider, quote.rates)


def test_live_fx_cbr_daily_xml(live_client: httpx.Client) -> None:
    quote = fetch_cbr_daily_xml(live_client)
    assert quote.provider == "cbr_xml"
    _assert_valid_iso_date(quote.data_date, label="cbr_xml")
    assert "RUB" in quote.rates
    _assert_rates_in_sanity_bands(quote.provider, quote.rates)


def test_live_fx_cross_validation_clean(live_client: httpx.Client) -> None:
    bundle = fetch_all_fx_quotes(live_client)
    provider_quotes = {
        name: FxProviderQuote(
            provider=quote.provider,
            data_date=quote.data_date,
            rates=dict(quote.rates),
        )
        for name, quote in bundle.quotes.items()
    }
    now_iso = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    result = cross_validate_fx_rates(
        provider_quotes,
        previous_fx=None,
        fetched_at=now_iso,
        include_extended=True,
    )
    assert result.ok is True, f"FX cross-validation failed: {result.alerts}"
    assert len(result.rates) == len(ALL_REFERENCE_FX_RATES)
    assert result.missing_currencies == []

    bad_alerts = [alert for alert in result.alerts if alert.code in _DISALLOWED_FX_ALERT_CODES]
    assert bad_alerts == [], f"Unexpected FX sanity/divergence alerts: {bad_alerts}"

    for currency in _DUAL_REGIME_OR_UPDATED_FX:
        assert currency in result.rates, f"Missing validated rate for {currency}"
        entry = result.rates[currency]
        assert entry.fallback_used is False, (
            f"Unexpected fallback_used=True for {currency}: {entry}"
        )
        low, high = ALL_CURRENCY_SANITY_BANDS[currency]
        assert low <= entry.rate_per_eur <= high, (
            f"Validated rate for {currency} ({entry.rate_per_eur}) outside [{low}, {high}]"
        )


# ---------------------------------------------------------------------------
# Group 2 — Active EU Tier 1 & fuel_prices_eu D2 CSV.GZ (Strict FAIL)
# ---------------------------------------------------------------------------


def test_live_eu_ec_weekly_oil_bulletin(live_client: httpx.Client) -> None:
    res = fetch_ec_weekly_oil_bulletin(live_client)
    assert res.ok is True, f"ec_weekly_oil_bulletin failed: {res.error}"
    _assert_valid_iso_date(res.data_date, label="ec_weekly_oil_bulletin")
    iso2s = {q.iso2 for q in res.quotes}
    assert iso2s == EU27_ISO2S, f"Expected all 27 EU states, missing={EU27_ISO2S - iso2s}"
    assert "GR" in iso2s
    assert "EL" not in iso2s
    for quote in res.quotes:
        assert set(quote.prices_by_grade) >= _REQUIRED_CORE_GRADES, (
            f"ec_weekly_oil_bulletin quote for {quote.iso2} missing core grades"
        )


def test_live_eu_fionnhughes_ec_wob(live_client: httpx.Client) -> None:
    res = fetch_fionnhughes_fallback(live_client)
    assert res.ok is True, f"fionnhughes_ec_wob failed: {res.error}"
    _assert_valid_iso_date(res.data_date, label="fionnhughes_ec_wob")
    iso2s = {q.iso2 for q in res.quotes}
    assert len(iso2s) >= 27
    assert "GR" in iso2s
    assert "EL" not in iso2s


def test_live_eu_uk_desnz(live_client: httpx.Client) -> None:
    res = fetch_uk_desnz(live_client)
    _assert_single_country_feed(res, expected_iso2="GB", expected_currency="GBP")


def test_live_eu_no_ssb_09654(live_client: httpx.Client) -> None:
    res = fetch_no_ssb_09654(live_client)
    _assert_single_country_feed(res, expected_iso2="NO", expected_currency="NOK")


def test_live_eu_fr_economie_ods(live_client: httpx.Client) -> None:
    res = fetch_fr_economie(live_client)
    _assert_single_country_feed(res, expected_iso2="FR", expected_currency="EUR")


def test_live_eu_es_miteco(live_client: httpx.Client) -> None:
    res = fetch_es_miteco(live_client)
    _assert_single_country_feed(res, expected_iso2="ES", expected_currency="EUR")


def test_live_eu_nl_cbs_80416ned(live_client: httpx.Client) -> None:
    res = fetch_nl_cbs_80416ned(live_client)
    _assert_single_country_feed(res, expected_iso2="NL", expected_currency="EUR")
    _assert_recent_date(res.data_date, label="nl_cbs_80416ned", max_age_days=30)


def test_live_eu_fuel_prices_eu(live_client: httpx.Client) -> None:
    res = fetch_fuel_prices_eu(live_client)
    assert res.ok is True, f"fuel_prices_eu failed: {res.error}"
    _assert_valid_iso_date(res.data_date, label="fuel_prices_eu")
    quotes_by_iso2 = {q.iso2: q for q in res.quotes}

    assert "IT" in quotes_by_iso2, "fuel_prices_eu D2 CSV.GZ missing IT"
    it_grades = set(quotes_by_iso2["IT"].prices_by_grade)
    expected_it_grades: set[FuelGrade] = {"diesel", "petrol_95", "petrol_98", "lpg"}
    assert expected_it_grades <= it_grades, (
        f"fuel_prices_eu IT missing expected 4 grades: {sorted(expected_it_grades - it_grades)}"
    )

    assert "IS" in quotes_by_iso2, "fuel_prices_eu D2 CSV.GZ missing non-EU IS quote"
    assert "GB" not in quotes_by_iso2, (
        "fuel_prices_eu must exclude unlicensed GB UK Fuel Finder rows"
    )
    for quote in res.quotes:
        assert quote.license == FUEL_PRICES_EU_LICENSE, (
            f"fuel_prices_eu attribution mismatch for {quote.iso2}: {quote.license!r}"
        )


def test_live_eu_it_mimit(live_client: httpx.Client) -> None:
    res = fetch_it_mimit(live_client)
    _assert_demoted_standalone_feed(res, expected_iso2="IT", expected_currency="EUR")


# ---------------------------------------------------------------------------
# Group 3 — Active & Demoted Keyless Global Tier 1
# ---------------------------------------------------------------------------


def test_live_global_co_sicom(live_client: httpx.Client) -> None:
    res = fetch_co_sicom(live_client)
    _assert_single_country_feed(res, expected_iso2="CO", expected_currency="COP")


def test_live_global_my_opendosm(live_client: httpx.Client) -> None:
    res = fetch_my_opendosm(live_client)
    _assert_single_country_feed(res, expected_iso2="MY", expected_currency="MYR")


def test_live_global_ar_energia(live_client: httpx.Client) -> None:
    res = fetch_ar_energia(live_client)
    _assert_demoted_standalone_feed(res, expected_iso2="AR", expected_currency="ARS")


def test_live_global_br_anp(live_client: httpx.Client) -> None:
    res = fetch_br_anp(live_client)
    _assert_demoted_standalone_feed(res, expected_iso2="BR", expected_currency="BRL")


def test_live_global_jp_meti(live_client: httpx.Client) -> None:
    res = fetch_jp_meti(live_client)
    _assert_demoted_standalone_feed(res, expected_iso2="JP", expected_currency="JPY")


# ---------------------------------------------------------------------------
# Group 4 — Optional Keyed Feeds (Skip if unset; Strict FAIL + non-leakage)
# ---------------------------------------------------------------------------


def test_live_keyed_de_tankerkoenig(live_client: httpx.Client) -> None:
    secret = _require_env_secret("TANKERKOENIG_API_KEY")
    res = fetch_de_tankerkoenig(live_client, api_key=secret)
    _assert_secret_not_leaked(res, secret)
    _assert_single_country_feed(res, expected_iso2="DE", expected_currency="EUR")


def test_live_keyed_us_eia_v2(live_client: httpx.Client) -> None:
    secret = _require_env_secret("EIA_API_KEY")
    res = fetch_us_eia_v2(live_client, api_key=secret)
    _assert_secret_not_leaked(res, secret)
    _assert_single_country_feed(res, expected_iso2="US", expected_currency="USD")


def test_live_keyed_kr_opinet(live_client: httpx.Client) -> None:
    secret = _require_env_secret("OPINET_API_KEY")
    res = fetch_kr_opinet(live_client, api_key=secret)
    _assert_secret_not_leaked(res, secret)
    _assert_single_country_feed(res, expected_iso2="KR", expected_currency="KRW")


def test_live_keyed_cl_cne(live_client: httpx.Client) -> None:
    secret = _require_env_secret("CNE_API_TOKEN")
    res = fetch_cl_cne(live_client, api_token=secret)
    _assert_secret_not_leaked(res, secret)
    _assert_single_country_feed(res, expected_iso2="CL", expected_currency="CLP")


# ---------------------------------------------------------------------------
# Group 5 — Active Tier 2 Portals (5 active portals only; zero retired!)
# ---------------------------------------------------------------------------


def test_live_tier2_is_gasvaktin(live_client: httpx.Client) -> None:
    res = fetch_is_gasvaktin(live_client)
    _assert_single_country_feed(res, expected_iso2="IS", expected_currency="ISK")


def test_live_tier2_ch_bfs_lik(live_client: httpx.Client) -> None:
    res = fetch_ch_bfs_lik(live_client)
    assert res.error_code != "tier2_selector_drift", (
        f"ch_bfs_lik BFS DAM .xlsx selector drift: {res.error}"
    )
    quote = _assert_single_country_feed(res, expected_iso2="CH", expected_currency="CHF")
    assert "OPEN-BY" in quote.license, f"ch_bfs_lik missing OPEN-BY attribution: {quote.license!r}"


def test_live_tier2_md_anre(live_client: httpx.Client) -> None:
    res = fetch_md_anre(live_client)
    _assert_waf_sensitive_tier2_feed(res, expected_iso2="MD", expected_currency="MDL")


def test_live_tier2_mk_erc(live_client: httpx.Client) -> None:
    res = fetch_mk_erc(live_client)
    _assert_waf_sensitive_tier2_feed(res, expected_iso2="MK", expected_currency="MKD")


def test_live_tier2_sa_aramco(live_client: httpx.Client) -> None:
    res = fetch_sa_aramco(live_client)
    _assert_waf_sensitive_tier2_feed(res, expected_iso2="SA", expected_currency="SAR")


# ---------------------------------------------------------------------------
# Group 6 — End-to-End Concurrent Dry-Run SLA (Strict FAIL)
# ---------------------------------------------------------------------------


def test_live_pipeline_concurrent_dry_run_sla(tmp_path: Path) -> None:
    lock_path = tmp_path / "prices.lock.json"
    started = time.monotonic()
    report = run_price_fetch(
        lock_path=lock_path,
        write_lock=False,
        max_workers=8,
    )
    elapsed = time.monotonic() - started

    assert elapsed < _DRY_RUN_SLA_SECONDS, (
        f"Concurrent dry-run exceeded {_DRY_RUN_SLA_SECONDS:.1f}s SLA: {elapsed:.2f}s"
    )
    assert report.ok is True, f"Concurrent dry-run failed: {report.alerts}"
    assert report.dry_run is True
    assert report.eu_tier1_feeds_succeeded >= 5
    assert report.fx_currencies_validated >= 140
    assert report.countries_updated >= 35
    scheduled_providers = {status.provider for status in report.provider_statuses}
    assert _DEMOTED_FEEDS.isdisjoint(scheduled_providers), (
        f"Demoted feeds must not run in default pipeline: {_DEMOTED_FEEDS & scheduled_providers}"
    )
    demoted_alerts = [alert for alert in report.alerts if alert.scope in _DEMOTED_FEEDS]
    assert demoted_alerts == [], f"Unexpected alerts for demoted feeds: {demoted_alerts}"
    error_alerts = [alert for alert in report.alerts if alert.severity == "error"]
    assert error_alerts == [], f"Unexpected error-severity alerts in dry-run: {error_alerts}"
    assert not lock_path.exists(), "Dry-run must not persist lockfile on disk"


# ---------------------------------------------------------------------------
# Group 7 — westnordost OSM Speed Rules Canary (Strict FAIL; zero Overpass)
# ---------------------------------------------------------------------------


def test_live_westnordost_osm_speed_rules(live_client: httpx.Client) -> None:
    raw = fetch_bytes_with_retry(
        live_client,
        DEFAULT_WESTNORDOST_RULES_URL,
        allowed_hosts=WESTNORDOST_ALLOWED_HOSTS,
    )
    payload_obj: object = json.loads(raw.decode("utf-8"))
    assert isinstance(payload_obj, dict), "westnordost rules JSON root must be an object"
    payload = cast(dict[str, object], payload_obj)
    by_code_obj = payload.get("speedLimitsByCountryCode")
    assert isinstance(by_code_obj, dict), (
        "westnordost rules JSON missing 'speedLimitsByCountryCode' mapping"
    )
    by_code = cast(dict[str, object], by_code_obj)
    for iso2 in ("DE", "FR", "GB", "NO", "PL"):
        assert iso2 in by_code, f"westnordost rules missing expected country key {iso2!r}"
        rules = by_code[iso2]
        assert isinstance(rules, list) and len(rules) > 0, (
            f"westnordost rules entry for {iso2!r} must be a non-empty list"
        )
