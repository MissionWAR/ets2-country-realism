"""EC Weekly Oil Bulletin dynamic .xlsx collector plus FionnHughes & fuel-prices.eu fallbacks."""

from __future__ import annotations

import csv
import gzip
import io
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Final
from urllib.parse import urljoin

import httpx
import openpyxl
from openpyxl.utils.exceptions import InvalidFileException

from ets2_realism.fetch._parsing import (
    DEFAULT_OOXML_MAX_ENTRIES,
    DEFAULT_OOXML_MAX_UNCOMPRESSED_BYTES,
    AnchorExtractor,
    extract_iso_date,
    parse_positive_float,
    validate_ooxml_zip_safety,
)
from ets2_realism.fetch.http import (
    HttpFetchError,
    fetch_bytes_with_retry,
    redact_url_secrets,
    validate_https_url,
)
from ets2_realism.fetch.models import RawCountryFuelQuote, RawFuelFeedResult
from ets2_realism.normalize.currencies import ALL_LOCKFILE_TERRITORY_ISO2S
from ets2_realism.normalize.fuel import normalize_iso2_alias
from ets2_realism.normalize.models import FuelGrade
from ets2_realism.vfs.types import read_stream_bounded

EC_WOB_LANDING_URL: Final[str] = (
    "https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en"
)
EC_WOB_ALLOWED_HOSTS: Final[frozenset[str]] = frozenset({"energy.ec.europa.eu", "ec.europa.eu"})
EC_WOB_MAX_XLSX_BYTES: Final[int] = 20_971_520  # 20 MiB (T-03-08)
EC_WOB_MAX_UNCOMPRESSED_BYTES: Final[int] = DEFAULT_OOXML_MAX_UNCOMPRESSED_BYTES
EC_WOB_MAX_ZIP_ENTRIES: Final[int] = DEFAULT_OOXML_MAX_ENTRIES
EC_WOB_MAX_ROWS: Final[int] = 5000  # T-03-08

_EX_TAX_LINK_MARKERS: Final[tuple[str, ...]] = (
    "without tax",
    "without_tax",
    "excl",
    "net price",
)

FIONNHUGHES_CSV_URL: Final[str] = (
    "https://huggingface.co/datasets/FionnHughes/eu-weekly-oil-bulletin/raw/main/eu_oil_bulletin.csv"
)
FIONNHUGHES_ALLOWED_HOSTS: Final[frozenset[str]] = frozenset(
    {"huggingface.co", "cdn-lfs.hf.co", "cdn-lfs.huggingface.co", "cdn-lfs-us-1.huggingface.co"}
)

FUEL_PRICES_EU_URL: Final[str] = (
    "https://www.fuel-prices.eu/research/data/d2-national-daily/fp-d2-national-daily.csv.gz"
)
FUEL_PRICES_EU_ALLOWED_HOSTS: Final[frozenset[str]] = frozenset({"www.fuel-prices.eu"})
FUEL_PRICES_EU_LICENSE: Final[str] = "Data: fuel-prices.eu, CC BY 4.0"
_FUEL_PRICES_EU_MAX_GZ_BYTES: Final[int] = 5 * 1024 * 1024  # 5 MiB compressed cap
_FUEL_PRICES_EU_MAX_CSV_BYTES: Final[int] = 16 * 1024 * 1024  # 16 MiB uncompressed bomb cap
_FUEL_PRICES_EU_NO_LICENCE_MARKER: Final[str] = "does not grant a licence"
_FUEL_PRICES_EU_D2_GRADE_MAP: Final[dict[str, tuple[FuelGrade, int]]] = {
    "diesel": ("diesel", 2),
    "sp95": ("petrol_95", 2),
    "petrol95": ("petrol_95", 2),
    "e10": ("petrol_95", 1),
    "sp98": ("petrol_98", 2),
    "petrol_premium": ("petrol_98", 2),
    "e5": ("petrol_98", 2),
    "gpl": ("lpg", 2),
    "lpg": ("lpg", 2),
    "e85": ("e85", 2),
}

EU27_ISO2S: Final[frozenset[str]] = frozenset(
    {
        "AT",
        "BE",
        "BG",
        "CY",
        "CZ",
        "DE",
        "DK",
        "EE",
        "ES",
        "FI",
        "FR",
        "GR",
        "HR",
        "HU",
        "IE",
        "IT",
        "LT",
        "LU",
        "LV",
        "MT",
        "NL",
        "PL",
        "PT",
        "RO",
        "SE",
        "SI",
        "SK",
    }
)
_EU27_ISO2S: Final[frozenset[str]] = EU27_ISO2S

_EU_COUNTRY_NAMES_TO_ISO2: Final[dict[str, str]] = {
    "austria": "AT",
    "belgium": "BE",
    "bulgaria": "BG",
    "croatia": "HR",
    "cyprus": "CY",
    "czech republic": "CZ",
    "czechia": "CZ",
    "denmark": "DK",
    "estonia": "EE",
    "finland": "FI",
    "france": "FR",
    "germany": "DE",
    "greece": "GR",
    "hungary": "HU",
    "ireland": "IE",
    "italy": "IT",
    "latvia": "LV",
    "lithuania": "LT",
    "luxembourg": "LU",
    "malta": "MT",
    "netherlands": "NL",
    "poland": "PL",
    "portugal": "PT",
    "romania": "RO",
    "slovak republic": "SK",
    "slovakia": "SK",
    "slovenia": "SI",
    "spain": "ES",
    "sweden": "SE",
    "the netherlands": "NL",
}


def discover_ec_wob_xlsx_url(
    html_text: str,
    base_url: str = EC_WOB_LANDING_URL,
) -> str:
    """Discover the EC Weekly Oil Bulletin 'Prices with taxes' .xlsx URL under HTTPS allowlist."""
    parser = AnchorExtractor()
    parser.feed(html_text)
    parser.close()

    scored: list[tuple[int, str]] = []
    for href, text in parser.anchors:
        combined_lower = f"{href} {text}".lower()
        href_lower = href.lower()
        text_lower = text.lower()

        if any(marker in combined_lower for marker in _EX_TAX_LINK_MARKERS):
            continue

        is_download_candidate = (
            ".xlsx" in href_lower
            or "/document/download/" in href_lower
            or "weekly_oil_bulletin" in href_lower
            or "prices with taxes" in text_lower
        )
        if not is_download_candidate:
            continue

        score = 0
        if "prices with taxes" in text_lower or "prices_with_taxes" in href_lower:
            score += 10
        if ".xlsx" in href_lower:
            score += 5
        if "/document/download/" in href_lower:
            score += 4
        if "weekly" in combined_lower or "bulletin" in combined_lower:
            score += 2
        if score > 0:
            scored.append((score, href))

    if not scored:
        raise ValueError("Could not discover EC Weekly Oil Bulletin 'Prices with taxes' .xlsx link")

    scored.sort(key=lambda item: item[0], reverse=True)
    best_href = scored[0][1]
    resolved = urljoin(base_url, best_href)
    return validate_https_url(resolved, EC_WOB_ALLOWED_HOSTS)


def _resolve_eu_iso2(cell_value: object) -> str | None:
    if not isinstance(cell_value, str):
        return None
    raw = cell_value.strip()
    if not raw:
        return None
    if len(raw) == 2 and raw.isascii() and raw.isalpha():
        iso2 = normalize_iso2_alias(raw)
        return iso2 if iso2 in _EU27_ISO2S else None
    # Strip footnote markers such as "Greece (1)" or "DE*"
    base = re.sub(r"\s*\([^)]*\)\s*$", "", raw).rstrip("* ").strip()
    if len(base) == 2 and base.isascii() and base.isalpha():
        iso2 = normalize_iso2_alias(base)
        return iso2 if iso2 in _EU27_ISO2S else None
    return _EU_COUNTRY_NAMES_TO_ISO2.get(base.lower())


def _match_ec_grade_header(text: str) -> FuelGrade | None:
    lower = " ".join(text.lower().replace("_", " ").replace("-", " ").split())
    if not lower:
        return None
    if "heating" in lower or "heavy fuel" in lower or "residual" in lower:
        return None
    if (
        "euro super" in lower
        or "super 95" in lower
        or "95" in lower
        or lower in {"petrol", "gasoline", "unleaded", "e10"}
    ):
        return "petrol_95"
    if "automotive gas oil" in lower or "gas oil" in lower or "diesel" in lower:
        return "diesel"
    if "lpg" in lower or "autogas" in lower:
        return "lpg"
    return None


def parse_ec_wob_xlsx(
    raw_xlsx: bytes,
    *,
    max_rows: int = EC_WOB_MAX_ROWS,
    default_date: str | None = None,
) -> tuple[list[RawCountryFuelQuote], str]:
    """Parse an EC Weekly Oil Bulletin .xlsx workbook (EUR/1000L -> EUR/L, EL->GR, capped rows)."""
    if len(raw_xlsx) > EC_WOB_MAX_XLSX_BYTES:
        raise ValueError(
            f"EC WOB .xlsx payload size {len(raw_xlsx)} exceeds max {EC_WOB_MAX_XLSX_BYTES} bytes"
        )
    validate_ooxml_zip_safety(
        raw_xlsx,
        max_entries=EC_WOB_MAX_ZIP_ENTRIES,
        max_uncompressed_bytes=EC_WOB_MAX_UNCOMPRESSED_BYTES,
    )

    wb = openpyxl.load_workbook(io.BytesIO(raw_xlsx), read_only=True, data_only=True)
    try:
        sheet_names = [
            name
            for name in wb.sheetnames
            if "without" not in name.lower() and "net" not in name.lower()
        ]
        # Prefer sheets mentioning "price" / "tax"
        ordered_sheets = sorted(
            sheet_names,
            key=lambda name: 0 if "price" in name.lower() else 1,
        )

        scanned_rows = 0
        for sheet_name in ordered_sheets:
            ws = wb[sheet_name]
            detected_date: str | None = None
            country_col: int | None = None
            grade_cols: dict[FuelGrade, int] = {}
            quotes_by_iso2: dict[str, dict[FuelGrade, float]] = {}

            for row in ws.iter_rows(values_only=True):
                scanned_rows += 1
                if scanned_rows > max_rows:
                    break

                if country_col is None:
                    # Scan preamble rows for date and header columns
                    for cell in row:
                        if detected_date is None:
                            maybe_date = extract_iso_date(cell)
                            if maybe_date is not None:
                                detected_date = maybe_date

                    candidate_grades: dict[FuelGrade, int] = {}
                    candidate_country_col: int | None = None
                    for idx, cell in enumerate(row):
                        if not isinstance(cell, str):
                            continue
                        cell_lower = " ".join(cell.lower().split())
                        if candidate_country_col is None and (
                            "country" in cell_lower
                            or "member state" in cell_lower
                            or cell_lower in {"iso", "code", "geo", "ms"}
                        ):
                            candidate_country_col = idx
                        matched_grade = _match_ec_grade_header(cell)
                        if matched_grade is not None and matched_grade not in candidate_grades:
                            candidate_grades[matched_grade] = idx

                    if "diesel" in candidate_grades and "petrol_95" in candidate_grades:
                        country_col = (
                            candidate_country_col if candidate_country_col is not None else 0
                        )
                        grade_cols = candidate_grades
                    continue

                if country_col >= len(row):
                    continue
                iso2 = _resolve_eu_iso2(row[country_col])
                if iso2 is None:
                    continue

                prices: dict[FuelGrade, float] = {}
                for grade, col_idx in grade_cols.items():
                    if col_idx >= len(row):
                        continue
                    num = parse_positive_float(row[col_idx])
                    if num is not None:
                        prices[grade] = num / 1000.0
                if prices:
                    quotes_by_iso2[iso2] = prices

            if quotes_by_iso2:
                resolved_date = (
                    detected_date or default_date or datetime.now(UTC).date().isoformat()
                )
                quotes = [
                    RawCountryFuelQuote(
                        iso2=iso2,
                        currency="EUR",
                        prices_by_grade=quotes_by_iso2[iso2],
                        unit_basis="eur_per_liter",
                        source="ec_weekly_oil_bulletin",
                        license="CC BY 4.0",
                        data_date=resolved_date,
                    )
                    for iso2 in sorted(quotes_by_iso2)
                ]
                return quotes, resolved_date
    finally:
        wb.close()

    raise ValueError("EC Weekly Oil Bulletin workbook contained no parseable EU-27 fuel price rows")


def fetch_ec_weekly_oil_bulletin(
    client: httpx.Client,
    *,
    sleep_fn: Callable[[float], None] | None = None,
) -> RawFuelFeedResult:
    """Discover and fetch the latest EC Weekly Oil Bulletin .xlsx with strict SSRF & OOXML caps."""
    try:
        landing_bytes = fetch_bytes_with_retry(
            client,
            EC_WOB_LANDING_URL,
            allowed_hosts=EC_WOB_ALLOWED_HOSTS,
            sleep_fn=sleep_fn,
        )
        landing_html = landing_bytes.decode("utf-8", errors="replace")
        xlsx_url = discover_ec_wob_xlsx_url(landing_html, EC_WOB_LANDING_URL)
        raw_xlsx = fetch_bytes_with_retry(
            client,
            xlsx_url,
            allowed_hosts=EC_WOB_ALLOWED_HOSTS,
            max_bytes=EC_WOB_MAX_XLSX_BYTES,
            sleep_fn=sleep_fn,
        )
        quotes, data_date = parse_ec_wob_xlsx(raw_xlsx)
    except (
        HttpFetchError,
        httpx.HTTPError,
        ValueError,
        KeyError,
        OSError,
        InvalidFileException,
        zipfile.BadZipFile,
        ET.ParseError,
    ) as exc:
        return RawFuelFeedResult(
            feed_name="ec_weekly_oil_bulletin",
            tier="tier1",
            ok=False,
            quotes=[],
            error=redact_url_secrets(str(exc)),
        )

    return RawFuelFeedResult(
        feed_name="ec_weekly_oil_bulletin",
        tier="tier1",
        ok=True,
        quotes=quotes,
        data_date=data_date,
    )


def _record_fionnhughes_price(
    latest: dict[str, tuple[str, dict[FuelGrade, float]]],
    iso2: str,
    row_date: str,
    grade: FuelGrade,
    raw_price: float,
) -> None:
    eur_per_liter = raw_price / 1000.0 if raw_price > 20.0 else raw_price
    prev = latest.get(iso2)
    if prev is None or row_date > prev[0]:
        latest[iso2] = (row_date, {grade: eur_per_liter})
    elif row_date == prev[0]:
        prev[1][grade] = eur_per_liter


def _parse_fionnhughes_csv(text: str) -> tuple[list[RawCountryFuelQuote], str]:
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("FionnHughes CSV is missing header row")

    field_map = {name.strip().lower(): name for name in reader.fieldnames if name}
    date_col = field_map.get("date") or field_map.get("week") or field_map.get("period")
    geo_col = (
        field_map.get("geo")
        or field_map.get("country")
        or field_map.get("country_code")
        or field_map.get("iso2")
    )
    product_col = field_map.get("product") or field_map.get("fuel") or field_map.get("fuel_type")
    price_col = (
        field_map.get("price")
        or field_map.get("value")
        or field_map.get("price_with_tax")
        or field_map.get("price_eur_per_litre")
        or field_map.get("price_eur_per_liter")
        or field_map.get("eur_per_1000l")
        or field_map.get("price_eur_per_1000l")
        or field_map.get("eur_per_liter")
        or field_map.get("eur_per_litre")
    )

    # Track latest date per EU-27 country
    latest: dict[str, tuple[str, dict[FuelGrade, float]]] = {}
    if date_col and geo_col and product_col and price_col:
        for row in reader:
            row_date = extract_iso_date(row.get(date_col) or "")
            if row_date is None:
                continue
            iso2 = _resolve_eu_iso2(row.get(geo_col) or "")
            if iso2 is None:
                continue
            grade = _match_ec_grade_header(str(row.get(product_col) or ""))
            if grade is None:
                continue
            raw_price = parse_positive_float(row.get(price_col) or "")
            if raw_price is None:
                continue
            _record_fionnhughes_price(latest, iso2, row_date, grade, raw_price)
    elif date_col and geo_col:
        wide_grade_cols: dict[FuelGrade, str] = {}
        for name in reader.fieldnames:
            if not name or name in {date_col, geo_col}:
                continue
            matched_grade = _match_ec_grade_header(name)
            if matched_grade is not None and matched_grade not in wide_grade_cols:
                wide_grade_cols[matched_grade] = name
        if not wide_grade_cols:
            raise ValueError(
                f"FionnHughes CSV missing expected columns; got {list(reader.fieldnames)}"
            )
        for row in reader:
            row_date = extract_iso_date(row.get(date_col) or "")
            if row_date is None:
                continue
            iso2 = _resolve_eu_iso2(row.get(geo_col) or "")
            if iso2 is None:
                continue
            for grade, col_name in wide_grade_cols.items():
                raw_price = parse_positive_float(row.get(col_name) or "")
                if raw_price is None:
                    continue
                _record_fionnhughes_price(latest, iso2, row_date, grade, raw_price)
    else:
        raise ValueError(f"FionnHughes CSV missing expected columns; got {list(reader.fieldnames)}")

    if not latest:
        raise ValueError("FionnHughes CSV yielded zero EU-27 fuel quotes")

    overall_date = max(entry[0] for entry in latest.values())
    quotes = [
        RawCountryFuelQuote(
            iso2=iso2,
            currency="EUR",
            prices_by_grade=latest[iso2][1],
            unit_basis="eur_per_liter",
            source="fionnhughes_ec_wob",
            license="CC BY 4.0",
            data_date=latest[iso2][0],
        )
        for iso2 in sorted(latest)
    ]
    return quotes, overall_date


def fetch_fionnhughes_fallback(
    client: httpx.Client,
    *,
    sleep_fn: Callable[[float], None] | None = None,
) -> RawFuelFeedResult:
    """Fetch FionnHughes CC BY 4.0 CSV mirror of EC Weekly Oil Bulletin (long or wide format)."""
    try:
        raw = fetch_bytes_with_retry(
            client,
            FIONNHUGHES_CSV_URL,
            allowed_hosts=FIONNHUGHES_ALLOWED_HOSTS,
            sleep_fn=sleep_fn,
        )
        text = raw.decode("utf-8-sig")
        quotes, overall_date = _parse_fionnhughes_csv(text)
    except (HttpFetchError, httpx.HTTPError, ValueError, KeyError, OSError, csv.Error) as exc:
        return RawFuelFeedResult(
            feed_name="fionnhughes_ec_wob",
            tier="fallback",
            ok=False,
            quotes=[],
            error=redact_url_secrets(str(exc)),
        )

    return RawFuelFeedResult(
        feed_name="fionnhughes_ec_wob",
        tier="fallback",
        ok=True,
        quotes=quotes,
        data_date=overall_date,
    )


def fetch_fuel_prices_eu(
    client: httpx.Client,
    *,
    sleep_fn: Callable[[float], None] | None = None,
) -> RawFuelFeedResult:
    """Fetch ``fuel-prices.eu`` open CC BY 4.0 D2 national-daily CSV.GZ (bounded gzip guard)."""
    try:
        raw = fetch_bytes_with_retry(
            client,
            FUEL_PRICES_EU_URL,
            allowed_hosts=FUEL_PRICES_EU_ALLOWED_HOSTS,
            max_bytes=_FUEL_PRICES_EU_MAX_GZ_BYTES,
            sleep_fn=sleep_fn,
        )
        if raw[:2] == b"\x1f\x8b":
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz_stream:
                csv_bytes = read_stream_bounded(
                    gz_stream,
                    max_bytes=_FUEL_PRICES_EU_MAX_CSV_BYTES,
                    error_message=(
                        f"fuel_prices_eu D2 CSV exceeded {_FUEL_PRICES_EU_MAX_CSV_BYTES} bytes"
                    ),
                )
        else:
            if len(raw) > _FUEL_PRICES_EU_MAX_CSV_BYTES:
                raise ValueError(
                    f"fuel_prices_eu D2 CSV exceeded {_FUEL_PRICES_EU_MAX_CSV_BYTES} bytes"
                )
            csv_bytes = raw

        text = csv_bytes.decode("utf-8-sig")
        data_lines = [
            line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")
        ]
        if not data_lines:
            raise ValueError("fuel-prices.eu D2 CSV contained no data rows")

        reader = csv.DictReader(io.StringIO("\n".join(data_lines)))
        if not reader.fieldnames:
            raise ValueError("fuel-prices.eu D2 CSV is missing header row")

        field_map = {name.strip().lower(): name for name in reader.fieldnames if name}
        date_col = field_map.get("date")
        country_col = (
            field_map.get("country_code") or field_map.get("country") or field_map.get("iso2")
        )
        fuel_col = field_map.get("fuel")
        mean_col = field_map.get("mean_eur")
        median_col = field_map.get("median_eur")
        flag_col = field_map.get("flag")
        terms_col = field_map.get("source_terms")
        if not (date_col and country_col and fuel_col and (mean_col or median_col)):
            raise ValueError(
                f"fuel-prices.eu D2 CSV missing required columns; got {list(reader.fieldnames)}"
            )

        best_by_key: dict[tuple[str, FuelGrade], tuple[tuple[bool, str, int], float]] = {}
        for row in reader:
            if terms_col is not None:
                terms_lower = (row.get(terms_col) or "").lower()
                if _FUEL_PRICES_EU_NO_LICENCE_MARKER in terms_lower:
                    continue

            raw_code = (row.get(country_col) or "").strip()
            if not raw_code:
                continue
            iso2 = normalize_iso2_alias(raw_code)
            if iso2 not in ALL_LOCKFILE_TERRITORY_ISO2S:
                continue

            fuel_key = (row.get(fuel_col) or "").strip().lower()
            mapped = _FUEL_PRICES_EU_D2_GRADE_MAP.get(fuel_key)
            if mapped is None:
                continue
            grade, priority = mapped

            row_date = extract_iso_date(row.get(date_col))
            if row_date is None:
                continue

            mean_val = parse_positive_float(row.get(mean_col)) if mean_col is not None else None
            median_val = (
                parse_positive_float(row.get(median_col)) if median_col is not None else None
            )
            price_eur = mean_val if mean_val is not None else median_val
            if price_eur is None:
                continue

            is_full_coverage = (
                (row.get(flag_col) or "").strip() == "" if flag_col is not None else True
            )
            rank = (is_full_coverage, row_date, priority)
            key = (iso2, grade)
            prev = best_by_key.get(key)
            if prev is None or rank > prev[0]:
                best_by_key[key] = (rank, price_eur)

        if not best_by_key:
            raise ValueError("fuel-prices.eu D2 CSV returned zero valid territory fuel quotes")

        prices_by_iso2: dict[str, dict[FuelGrade, float]] = {}
        dates_by_iso2: dict[str, list[str]] = {}
        for (iso2, grade), (rank, price_eur) in sorted(best_by_key.items()):
            prices_by_iso2.setdefault(iso2, {})[grade] = price_eur
            dates_by_iso2.setdefault(iso2, []).append(rank[1])

        quotes = [
            RawCountryFuelQuote(
                iso2=iso2,
                currency="EUR",
                prices_by_grade=prices_by_iso2[iso2],
                unit_basis="eur_per_liter",
                source="fuel_prices_eu",
                license=FUEL_PRICES_EU_LICENSE,
                data_date=max(dates_by_iso2[iso2]),
            )
            for iso2 in sorted(prices_by_iso2)
        ]
        overall_date = max(q.data_date for q in quotes)
    except (
        HttpFetchError,
        httpx.HTTPError,
        ValueError,
        KeyError,
        OverflowError,
        OSError,
        EOFError,
        zlib.error,
        csv.Error,
    ) as exc:
        return RawFuelFeedResult(
            feed_name="fuel_prices_eu",
            tier="fallback",
            ok=False,
            quotes=[],
            error=redact_url_secrets(str(exc)),
        )

    return RawFuelFeedResult(
        feed_name="fuel_prices_eu",
        tier="fallback",
        ok=True,
        quotes=quotes,
        data_date=overall_date,
    )
