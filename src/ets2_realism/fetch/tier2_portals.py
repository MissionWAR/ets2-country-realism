"""Guarded Tier 2 national fuel portal scrapers with per-country circuit breakers (GLB-02)."""

from __future__ import annotations

import io
import json
import re
import statistics
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Final, cast

import httpx
import openpyxl
from openpyxl.utils.exceptions import InvalidFileException

from ets2_realism.fetch._html import (
    Tier2EncodingError,
    decode_with_fallbacks,
    extract_html_tables,
    extract_html_text,
)
from ets2_realism.fetch._parsing import (
    extract_iso_date,
    parse_positive_float,
    validate_ooxml_zip_safety,
)
from ets2_realism.fetch.http import (
    DEFAULT_FETCH_MAX_WORKERS,
    TIER2_DEFAULT_MAX_RETRIES,
    TIER2_DEFAULT_TIMEOUT_SECONDS,
    HttpFetchError,
    fetch_bytes_with_retry,
    redact_url_secrets,
    run_bounded_tasks,
    validate_max_workers,
)
from ets2_realism.fetch.models import RawCountryFuelQuote, RawFuelFeedResult
from ets2_realism.normalize.models import FuelGrade

TIER2_MAX_XLSX_BYTES: Final[int] = 20_971_520  # 20 MiB cap for national portal .xlsx attachments
TIER2_MAX_XLSX_ROWS: Final[int] = 5000
_CH_BFS_HEADER_SCAN_ROWS: Final[int] = 30

# --- IS Gasvaktin (MIT open JSON) ---
IS_GASVAKTIN_URL: Final[str] = (
    "https://raw.githubusercontent.com/gasvaktin/gasvaktin/master/vaktin/gas.min.json"
)
IS_GASVAKTIN_ALLOWED_HOSTS: Final[frozenset[str]] = frozenset({"raw.githubusercontent.com"})

# --- CH BFS / LIK (BFS DAM su-d-05.02.91 .xlsx, OPEN-BY) ---
CH_BFS_LIK_URL: Final[str] = (
    "https://dam-api.bfs.admin.ch/hub/api/dam/assets/orderNr:su-d-05.02.91/master"
)
CH_BFS_LIK_ALLOWED_HOSTS: Final[frozenset[str]] = frozenset(
    {"dam-api.bfs.admin.ch", "www.bfs.admin.ch"}
)

# --- MD ANRE ---
MD_ANRE_URL: Final[str] = "https://anre.md/"
MD_ANRE_ALLOWED_HOSTS: Final[frozenset[str]] = frozenset({"anre.md", "www.anre.md"})

# --- MK ERC ---
MK_ERC_URL: Final[str] = "https://www.erc.org.mk/"
MK_ERC_ALLOWED_HOSTS: Final[frozenset[str]] = frozenset({"www.erc.org.mk", "erc.org.mk"})

# --- SA Saudi Aramco ---
SA_ARAMCO_URL: Final[str] = "https://www.aramco.com/en/what-we-do/energy-products/retail-fuels"
SA_ARAMCO_ALLOWED_HOSTS: Final[frozenset[str]] = frozenset({"www.aramco.com"})

TIER2_PORTAL_FEED_NAMES: Final[frozenset[str]] = frozenset(
    {
        "is_gasvaktin",
        "ch_bfs_lik",
        "md_anre",
        "mk_erc",
        "sa_aramco",
    }
)

_HTTP_RATE_LIMIT_RE: Final[re.Pattern[str]] = re.compile(r"\bHTTP\s+(?:403|429)\b")
_DMY_DOT_DATE_RE: Final[re.Pattern[str]] = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b")
_YEAR_MONTH_RE: Final[re.Pattern[str]] = re.compile(r"^(\d{4})[Mm-](\d{2})$")
_NUM_TOKEN_RE: Final[re.Pattern[str]] = re.compile(r"\d+(?:[.,]\d+)?")
_STANDALONE_PRICE_RE: Final[re.Pattern[str]] = re.compile(r"^\s*(\d+(?:[.,]\d+)?)\s*$")
_SA_UNIT_STRIP_RE: Final[re.Pattern[str]] = re.compile(
    r"(?:\b(?:sar|riyal|riyals|per|liter|liters|litre|litres|l)\b|﷼|/|\\|\(|\))",
    flags=re.IGNORECASE,
)
_MONTH_YEAR_RE: Final[re.Pattern[str]] = re.compile(
    r"\b(january|february|march|april|may|june|july|august|september|october|november|december)"
    r"\s+(\d{4})\b",
    flags=re.IGNORECASE,
)
_MONTH_MAP: Final[dict[str, int]] = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}


class Tier2RateLimitedError(RuntimeError):
    """Raised when a Tier 2 national portal returns HTTP 403/429 WAF or rate-limit responses."""


class Tier2SelectorDriftError(ValueError):
    """Raised when a Tier 2 portal markup/schema drifts and expected price selectors are absent."""


def _fold_ascii(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(stripped.strip().lower().split())


def _extract_portal_date(text: str) -> str | None:
    iso = extract_iso_date(text)
    if iso is not None:
        return iso
    dot_match = _DMY_DOT_DATE_RE.search(text)
    if dot_match is not None:
        day_s, month_s, year_s = dot_match.groups()
        try:
            return date(int(year_s), int(month_s), int(day_s)).isoformat()
        except ValueError:
            pass
    month_match = _MONTH_YEAR_RE.search(text)
    if month_match is not None:
        month_name, year_s = month_match.groups()
        month_num = _MONTH_MAP.get(month_name.lower())
        if month_num is not None:
            try:
                return date(int(year_s), month_num, 1).isoformat()
            except ValueError:
                pass
    return None


def _extract_first_price(cell: str) -> float | None:
    direct = parse_positive_float(cell)
    if direct is not None:
        return direct
    for match in _NUM_TOKEN_RE.finditer(cell):
        val = parse_positive_float(match.group(0))
        if val is not None:
            return val
    return None


def _run_tier2_guarded(
    feed_name: str,
    fn: Callable[[], tuple[list[RawCountryFuelQuote], str | None]],
) -> RawFuelFeedResult:
    """Execute one Tier 2 portal collector inside a strict fault-isolated circuit breaker (D-07)."""
    try:
        quotes, data_date = fn()
        return RawFuelFeedResult(
            feed_name=feed_name,
            tier="tier2",
            region_scope="global",
            ok=True,
            quotes=quotes,
            data_date=data_date,
        )
    except Tier2RateLimitedError as exc:
        return RawFuelFeedResult(
            feed_name=feed_name,
            tier="tier2",
            region_scope="global",
            ok=False,
            error_code="tier2_rate_limited",
            quotes=[],
            error=redact_url_secrets(str(exc)),
        )
    except (Tier2EncodingError, UnicodeDecodeError) as exc:
        return RawFuelFeedResult(
            feed_name=feed_name,
            tier="tier2",
            region_scope="global",
            ok=False,
            error_code="tier2_encoding_error",
            quotes=[],
            error=redact_url_secrets(str(exc)),
        )
    except Tier2SelectorDriftError as exc:
        return RawFuelFeedResult(
            feed_name=feed_name,
            tier="tier2",
            region_scope="global",
            ok=False,
            error_code="tier2_selector_drift",
            quotes=[],
            error=redact_url_secrets(str(exc)),
        )
    except httpx.HTTPStatusError as exc:
        code = (
            "tier2_rate_limited"
            if exc.response.status_code in {403, 429}
            else "tier2_portal_outage"
        )
        return RawFuelFeedResult(
            feed_name=feed_name,
            tier="tier2",
            region_scope="global",
            ok=False,
            error_code=code,
            quotes=[],
            error=redact_url_secrets(str(exc)),
        )
    except HttpFetchError as exc:
        msg = redact_url_secrets(str(exc))
        code = "tier2_rate_limited" if _HTTP_RATE_LIMIT_RE.search(msg) else "tier2_portal_outage"
        return RawFuelFeedResult(
            feed_name=feed_name,
            tier="tier2",
            region_scope="global",
            ok=False,
            error_code=code,
            quotes=[],
            error=msg,
        )
    except (
        httpx.HTTPError,
        ValueError,
        KeyError,
        OSError,
        InvalidFileException,
        zipfile.BadZipFile,
        ET.ParseError,
    ) as exc:
        return RawFuelFeedResult(
            feed_name=feed_name,
            tier="tier2",
            region_scope="global",
            ok=False,
            error_code="tier2_portal_outage",
            quotes=[],
            error=redact_url_secrets(str(exc)),
        )


# ---------------------------------------------------------------------------
# 1. IS Gasvaktin (MIT open JSON)
# ---------------------------------------------------------------------------


def fetch_is_gasvaktin(
    client: httpx.Client,
    *,
    timeout: float | httpx.Timeout | None = TIER2_DEFAULT_TIMEOUT_SECONDS,
    max_retries: int = TIER2_DEFAULT_MAX_RETRIES,
    sleep_fn: Callable[[float], None] | None = None,
) -> RawFuelFeedResult:
    """Fetch Iceland Gasvaktin open JSON (MIT License) median station retail prices in ISK/L."""

    def _run() -> tuple[list[RawCountryFuelQuote], str | None]:
        raw = fetch_bytes_with_retry(
            client,
            IS_GASVAKTIN_URL,
            allowed_hosts=IS_GASVAKTIN_ALLOWED_HOSTS,
            timeout=timeout,
            max_retries=max_retries,
            sleep_fn=sleep_fn,
        )
        text = decode_with_fallbacks(raw, encodings=("utf-8-sig",))
        payload: object = json.loads(text)
        if not isinstance(payload, dict):
            raise Tier2SelectorDriftError("Gasvaktin JSON root is not an object")
        obj = cast(dict[object, object], payload)
        raw_stations = obj.get("stations")
        if not isinstance(raw_stations, list):
            raise Tier2SelectorDriftError("Gasvaktin JSON missing 'stations' list")

        petrol_vals: list[float] = []
        diesel_vals: list[float] = []
        for item in cast(list[object], raw_stations):
            if not isinstance(item, dict):
                continue
            station = cast(dict[object, object], item)
            p95 = parse_positive_float(station.get("bensin95"))
            if p95 is not None:
                petrol_vals.append(p95)
            dsl = parse_positive_float(station.get("diesel"))
            if dsl is not None:
                diesel_vals.append(dsl)

        prices: dict[FuelGrade, float] = {}
        if petrol_vals:
            prices["petrol_95"] = float(statistics.median(petrol_vals))
        if diesel_vals:
            prices["diesel"] = float(statistics.median(diesel_vals))
        if not prices:
            raise Tier2SelectorDriftError(
                "Gasvaktin JSON contained no valid positive bensin95/diesel prices"
            )

        raw_ts_changes = obj.get("timestampPriceChanges")
        raw_ts_check = obj.get("timestampPriceCheck")
        data_date = (
            (_extract_portal_date(raw_ts_changes) if isinstance(raw_ts_changes, str) else None)
            or (_extract_portal_date(raw_ts_check) if isinstance(raw_ts_check, str) else None)
            or datetime.now(UTC).date().isoformat()
        )
        quote = RawCountryFuelQuote(
            iso2="IS",
            currency="ISK",
            prices_by_grade=prices,
            unit_basis="local_per_liter",
            source="is_gasvaktin",
            license="MIT License (Gasvaktin)",
            data_date=data_date,
        )
        return [quote], data_date

    return _run_tier2_guarded("is_gasvaktin", _run)


# ---------------------------------------------------------------------------
# 2. CH BFS / LIK (BFS DAM su-d-05.02.91 .xlsx, OPEN-BY)
# ---------------------------------------------------------------------------


def _parse_ch_month_key(raw_key: str) -> str | None:
    cleaned = raw_key.strip()
    m = _YEAR_MONTH_RE.match(cleaned)
    if m is not None:
        year_s, month_s = m.groups()
        try:
            return date(int(year_s), int(month_s), 1).isoformat()
        except ValueError:
            return None
    return _extract_portal_date(cleaned)


def _match_ch_grade(label: str) -> FuelGrade | None:
    folded = _fold_ascii(label)
    if any(tok in folded for tok in ("heizol", "mazout", "brennstoff", "combustible")):
        return None
    if "diesel" in folded:
        return "diesel"
    if "bleifrei" in folded or "sans plomb" in folded or "benzin" in folded:
        if "98" in folded:
            return "petrol_98"
        if "95" in folded:
            return "petrol_95"
    return None


def parse_ch_bfs_lik_xlsx(raw_xlsx: bytes) -> tuple[dict[FuelGrade, float], str]:
    """Parse BFS DAM ``su-d-05.02.91`` ``.xlsx`` ``'Monat - Mois'`` sheet for latest CH prices."""
    if len(raw_xlsx) > TIER2_MAX_XLSX_BYTES:
        raise ValueError(
            f"CH BFS LIK workbook size {len(raw_xlsx)} exceeds "
            f"TIER2_MAX_XLSX_BYTES ({TIER2_MAX_XLSX_BYTES})"
        )
    validate_ooxml_zip_safety(raw_xlsx)

    wb = openpyxl.load_workbook(io.BytesIO(raw_xlsx), read_only=True, data_only=True)
    try:
        target_sheet: str | None = None
        for sheet_name in wb.sheetnames:
            folded_name = _fold_ascii(sheet_name)
            if ("monat" in folded_name or "mois" in folded_name) and not any(
                excluded in folded_name for excluded in ("jahr", "annee", "info")
            ):
                target_sheet = sheet_name
                break
        if target_sheet is None:
            raise Tier2SelectorDriftError("CH BFS LIK workbook missing 'Monat - Mois' sheet")

        ws = wb[target_sheet]
        date_col: int | None = None
        grade_cols: dict[FuelGrade, int] = {}
        best_date = ""
        best_prices: dict[FuelGrade, float] = {}

        for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
            if row_idx > TIER2_MAX_XLSX_ROWS:
                break

            if date_col is None:
                if row_idx > _CH_BFS_HEADER_SCAN_ROWS:
                    break
                cand_date_col: int | None = None
                cand_grades: dict[FuelGrade, int] = {}
                for col_idx, cell in enumerate(row):
                    if not isinstance(cell, str):
                        continue
                    folded_cell = _fold_ascii(cell)
                    if cand_date_col is None and ("monat" in folded_cell or "mois" in folded_cell):
                        cand_date_col = col_idx
                        continue
                    grade = _match_ch_grade(cell)
                    if grade is not None and grade not in cand_grades:
                        cand_grades[grade] = col_idx
                if (
                    cand_date_col is not None
                    and "diesel" in cand_grades
                    and "petrol_95" in cand_grades
                ):
                    date_col = cand_date_col
                    grade_cols = cand_grades
                continue

            if len(row) <= date_col:
                continue
            raw_date = row[date_col]
            if isinstance(raw_date, datetime):
                iso_date: str | None = raw_date.date().isoformat()
            elif isinstance(raw_date, date):
                iso_date = raw_date.isoformat()
            elif isinstance(raw_date, str):
                iso_date = _parse_ch_month_key(raw_date)
            else:
                iso_date = None
            if iso_date is None:
                continue

            row_prices: dict[FuelGrade, float] = {}
            for grade, col_idx in grade_cols.items():
                if col_idx < len(row):
                    val = parse_positive_float(row[col_idx])
                    if val is not None:
                        row_prices[grade] = val

            if "diesel" in row_prices and "petrol_95" in row_prices and iso_date > best_date:
                best_date = iso_date
                best_prices = row_prices
    finally:
        wb.close()

    if date_col is None:
        raise Tier2SelectorDriftError(
            "CH BFS LIK workbook missing recognizable Monat / Bleifrei 95 / Diesel headers"
        )
    if not best_date or not best_prices:
        raise Tier2SelectorDriftError(
            "CH BFS LIK workbook contained no populated monthly fuel price rows"
        )
    return best_prices, best_date


def fetch_ch_bfs_lik(
    client: httpx.Client,
    *,
    url: str = CH_BFS_LIK_URL,
    timeout: float | httpx.Timeout | None = TIER2_DEFAULT_TIMEOUT_SECONDS,
    max_retries: int = TIER2_DEFAULT_MAX_RETRIES,
    sleep_fn: Callable[[float], None] | None = None,
) -> RawFuelFeedResult:
    """Fetch Switzerland BFS/LIK monthly fuel prices (BFS DAM ``su-d-05.02.91`` .xlsx) in CHF/L."""

    def _run() -> tuple[list[RawCountryFuelQuote], str | None]:
        raw = fetch_bytes_with_retry(
            client,
            url,
            allowed_hosts=CH_BFS_LIK_ALLOWED_HOSTS,
            timeout=timeout,
            max_bytes=TIER2_MAX_XLSX_BYTES,
            max_retries=max_retries,
            sleep_fn=sleep_fn,
        )
        prices, data_date = parse_ch_bfs_lik_xlsx(raw)
        quote = RawCountryFuelQuote(
            iso2="CH",
            currency="CHF",
            prices_by_grade=prices,
            unit_basis="local_per_liter",
            source="ch_bfs_lik",
            license="Swiss Open Data (BFS/LIK, OPEN-BY)",
            data_date=data_date,
        )
        return [quote], data_date

    return _run_tier2_guarded("ch_bfs_lik", _run)


# ---------------------------------------------------------------------------
# 3. MD ANRE
# ---------------------------------------------------------------------------


def fetch_md_anre(
    client: httpx.Client,
    *,
    timeout: float | httpx.Timeout | None = TIER2_DEFAULT_TIMEOUT_SECONDS,
    max_retries: int = TIER2_DEFAULT_MAX_RETRIES,
    sleep_fn: Callable[[float], None] | None = None,
) -> RawFuelFeedResult:
    """Fetch Moldova ANRE HTML retail fuel ceiling prices (Benzina COR 95 / Motorina) in MDL/L."""

    def _run() -> tuple[list[RawCountryFuelQuote], str | None]:
        raw = fetch_bytes_with_retry(
            client,
            MD_ANRE_URL,
            allowed_hosts=MD_ANRE_ALLOWED_HOSTS,
            timeout=timeout,
            max_retries=max_retries,
            sleep_fn=sleep_fn,
        )
        html = decode_with_fallbacks(raw, encodings=("utf-8-sig",))
        tables = extract_html_tables(html)
        blocks = extract_html_text(html)

        prices: dict[FuelGrade, float] = {}
        for table in tables:
            for row in table:
                if len(row) < 2:
                    continue
                label = _fold_ascii(row[0])
                val: float | None = None
                for cell in row[1:]:
                    val = _extract_first_price(cell)
                    if val is not None:
                        break
                if val is None:
                    continue
                if ("cor 95" in label or ("benzina" in label and "95" in label)) and (
                    "petrol_95" not in prices
                ):
                    prices["petrol_95"] = val
                elif "motorin" in label and "diesel" not in prices:
                    prices["diesel"] = val

        if "petrol_95" not in prices or "diesel" not in prices:
            for block in blocks:
                folded = _fold_ascii(block)
                if "petrol_95" not in prices and (
                    "cor 95" in folded or ("benzina" in folded and "95" in folded)
                ):
                    after = re.sub(r".*?95\b", "", folded, count=1)
                    val = _extract_first_price(after)
                    if val is not None:
                        prices["petrol_95"] = val
                elif "diesel" not in prices and "motorin" in folded:
                    after = re.sub(r".*?motorin\w*", "", folded, count=1)
                    val = _extract_first_price(after)
                    if val is not None:
                        prices["diesel"] = val

        if "diesel" not in prices and "petrol_95" not in prices:
            raise Tier2SelectorDriftError(
                "ANRE Moldova HTML missing Benzina COR 95 / Motorina ceiling prices"
            )

        data_date = _extract_portal_date("\n".join(blocks)) or datetime.now(UTC).date().isoformat()
        quote = RawCountryFuelQuote(
            iso2="MD",
            currency="MDL",
            prices_by_grade=prices,
            unit_basis="local_per_liter",
            source="md_anre",
            license="ANRE Moldova public tariff",
            data_date=data_date,
        )
        return [quote], data_date

    return _run_tier2_guarded("md_anre", _run)


# ---------------------------------------------------------------------------
# 4. MK ERC
# ---------------------------------------------------------------------------


def fetch_mk_erc(
    client: httpx.Client,
    *,
    timeout: float | httpx.Timeout | None = TIER2_DEFAULT_TIMEOUT_SECONDS,
    max_retries: int = TIER2_DEFAULT_MAX_RETRIES,
    sleep_fn: Callable[[float], None] | None = None,
) -> RawFuelFeedResult:
    """Fetch North Macedonia ERC HTML table (Cyrillic/Latin grades, comma decimals) in MKD/L."""

    def _run() -> tuple[list[RawCountryFuelQuote], str | None]:
        raw = fetch_bytes_with_retry(
            client,
            MK_ERC_URL,
            allowed_hosts=MK_ERC_ALLOWED_HOSTS,
            timeout=timeout,
            max_retries=max_retries,
            sleep_fn=sleep_fn,
        )
        html = decode_with_fallbacks(raw, encodings=("utf-8-sig", "windows-1251"))
        tables = extract_html_tables(html)
        blocks = extract_html_text(html)

        prices: dict[FuelGrade, float] = {}
        for table in tables:
            for row in table:
                if len(row) < 2:
                    continue
                label_raw = row[0].strip().lower()
                label_ascii = _fold_ascii(row[0])
                price_val: float | None = None
                for cell in row[1:]:
                    parsed = _extract_first_price(cell)
                    if parsed is not None:
                        price_val = parsed
                        break
                if price_val is None:
                    continue

                is_super = "еуросупер" in label_raw or "eurosuper" in label_ascii
                is_diesel = "еуродизел" in label_raw or "eurodiesel" in label_ascii
                if is_super and "95" in label_raw and "petrol_95" not in prices:
                    prices["petrol_95"] = price_val
                elif is_super and "98" in label_raw and "petrol_98" not in prices:
                    prices["petrol_98"] = price_val
                elif is_diesel and "diesel" not in prices:
                    prices["diesel"] = price_val

        if "diesel" not in prices and "petrol_95" not in prices:
            raise Tier2SelectorDriftError(
                "ERC North Macedonia HTML missing ЕУРОСУПЕР/ЕУРОДИЗЕЛ price rows"
            )

        data_date = _extract_portal_date("\n".join(blocks)) or datetime.now(UTC).date().isoformat()
        quote = RawCountryFuelQuote(
            iso2="MK",
            currency="MKD",
            prices_by_grade=prices,
            unit_basis="local_per_liter",
            source="mk_erc",
            license="ERC North Macedonia public tariff",
            data_date=data_date,
        )
        return [quote], data_date

    return _run_tier2_guarded("mk_erc", _run)


# ---------------------------------------------------------------------------
# 5. SA Saudi Aramco (HTML table + 3-pass Kerosene-safe card block parser)
# ---------------------------------------------------------------------------


_SA_CARD_LABEL_MAX_LEN: Final[int] = 32
_SA_OCTANE_TOKENS: Final[tuple[str, ...]] = ("91", "95", "98")


def _match_sa_aramco_grade(text: str) -> FuelGrade | None:
    folded = _fold_ascii(text)
    if "kerosene" in folded:
        return None
    if "diesel" in folded:
        return "diesel"
    if "gasoline" in folded or "octane" in folded:
        if "95" in folded:
            return "petrol_95"
        if "98" in folded:
            return "petrol_98"
        if "91" in folded:
            return "petrol_92"
    return None


def _is_sa_fuel_label_block(block: str) -> bool:
    return _match_sa_aramco_grade(block) is not None or "kerosene" in _fold_ascii(block)


def _is_concise_sa_card_label(block: str) -> bool:
    """Return True only for short, single-fuel card labels (rejecting intro prose/headings)."""
    folded = _fold_ascii(block)
    if not folded or len(folded) > _SA_CARD_LABEL_MAX_LEN:
        return False
    if any(sep in folded for sep in (",", ":", ";")):
        return False
    has_kerosene = "kerosene" in folded
    has_diesel = "diesel" in folded
    has_gasoline = "gasoline" in folded or "octane" in folded
    if int(has_kerosene) + int(has_diesel) + int(has_gasoline) != 1:
        return False
    if sum(1 for tok in _SA_OCTANE_TOKENS if re.search(rf"\b{tok}\b", folded)) > 1:
        return False
    return _match_sa_aramco_grade(block) is not None or has_kerosene


def _extract_sa_standalone_price_block(block: str) -> float | None:
    if _is_sa_fuel_label_block(block) or _MONTH_YEAR_RE.search(block) is not None:
        return None
    stripped = _SA_UNIT_STRIP_RE.sub(" ", block).strip()
    match = _STANDALONE_PRICE_RE.match(stripped)
    if match is None:
        return None
    token = match.group(1)
    val = parse_positive_float(token)
    if val is None:
        return None
    if "." not in token and "," not in token and 1900.0 <= val <= 2199.0:
        return None
    return val


def _detect_sa_card_orientation(blocks: list[str]) -> str | None:
    """Detect card block orientation by voting across all concise standalone card pairs."""
    price_first_votes = 0
    label_first_votes = 0
    for i in range(len(blocks) - 1):
        if _extract_sa_standalone_price_block(blocks[i]) is not None and _is_concise_sa_card_label(
            blocks[i + 1]
        ):
            price_first_votes += 1
        elif (
            _is_concise_sa_card_label(blocks[i])
            and _extract_sa_standalone_price_block(blocks[i + 1]) is not None
        ):
            label_first_votes += 1
    if price_first_votes == 0 and label_first_votes == 0:
        return None
    return "price_first" if price_first_votes >= label_first_votes else "label_first"


def fetch_sa_aramco(
    client: httpx.Client,
    *,
    timeout: float | httpx.Timeout | None = TIER2_DEFAULT_TIMEOUT_SECONDS,
    max_retries: int = TIER2_DEFAULT_MAX_RETRIES,
    sleep_fn: Callable[[float], None] | None = None,
) -> RawFuelFeedResult:
    """Fetch Saudi Aramco monthly retail fuel schedule (HTML table or card blocks) in SAR/L."""

    def _run() -> tuple[list[RawCountryFuelQuote], str | None]:
        raw = fetch_bytes_with_retry(
            client,
            SA_ARAMCO_URL,
            allowed_hosts=SA_ARAMCO_ALLOWED_HOSTS,
            timeout=timeout,
            max_retries=max_retries,
            sleep_fn=sleep_fn,
        )
        html = decode_with_fallbacks(raw, encodings=("utf-8-sig",))
        tables = extract_html_tables(html)
        blocks = extract_html_text(html)

        prices: dict[FuelGrade, float] = {}
        # Pass 1: HTML <table> scanning (backwards-compatible with table layouts)
        for table in tables:
            for row in table:
                if len(row) < 2:
                    continue
                grade = _match_sa_aramco_grade(row[0])
                if grade is None or grade in prices:
                    continue
                for cell in row[1:]:
                    parsed = _extract_first_price(cell)
                    if parsed is not None:
                        prices[grade] = parsed
                        break

        # Pass 2 & Pass 3: Card-block scanning prioritizing price-before-label (live Aramco)
        if "diesel" not in prices or "petrol_95" not in prices:
            orientation = _detect_sa_card_orientation(blocks)
            pass2_prices: dict[FuelGrade, float] = {}
            if orientation == "price_first":
                for i in range(len(blocks) - 1):
                    price_val = _extract_sa_standalone_price_block(blocks[i])
                    if price_val is None or not _is_concise_sa_card_label(blocks[i + 1]):
                        continue
                    grade = _match_sa_aramco_grade(blocks[i + 1])
                    if grade is not None and grade not in pass2_prices:
                        pass2_prices[grade] = price_val
                for grade, val in pass2_prices.items():
                    prices.setdefault(grade, val)

            if not pass2_prices and orientation == "label_first":
                for i in range(len(blocks) - 1):
                    if not _is_concise_sa_card_label(blocks[i]):
                        continue
                    grade = _match_sa_aramco_grade(blocks[i])
                    if grade is None or grade in prices:
                        continue
                    price_val = _extract_sa_standalone_price_block(blocks[i + 1])
                    if price_val is not None:
                        prices[grade] = price_val

        if "diesel" not in prices and "petrol_95" not in prices:
            raise Tier2SelectorDriftError(
                "Saudi Aramco HTML missing expected Diesel / Gasoline 95 schedule"
            )

        data_date = _extract_portal_date("\n".join(blocks)) or datetime.now(UTC).date().isoformat()
        quote = RawCountryFuelQuote(
            iso2="SA",
            currency="SAR",
            prices_by_grade=prices,
            unit_basis="local_per_liter",
            source="sa_aramco",
            license="Saudi Aramco public retail schedule",
            data_date=data_date,
        )
        return [quote], data_date

    return _run_tier2_guarded("sa_aramco", _run)


def fetch_all_tier2_portals(
    client: httpx.Client,
    *,
    timeout: float | httpx.Timeout | None = TIER2_DEFAULT_TIMEOUT_SECONDS,
    max_retries: int = TIER2_DEFAULT_MAX_RETRIES,
    max_workers: int = DEFAULT_FETCH_MAX_WORKERS,
    sleep_fn: Callable[[float], None] | None = None,
) -> list[RawFuelFeedResult]:
    """Run all 5 active Tier 2 portal collectors in canonical order with bounded concurrency."""
    workers = validate_max_workers(max_workers)
    tasks: tuple[Callable[[], RawFuelFeedResult], ...] = (
        lambda: fetch_is_gasvaktin(
            client, timeout=timeout, max_retries=max_retries, sleep_fn=sleep_fn
        ),
        lambda: fetch_ch_bfs_lik(
            client, timeout=timeout, max_retries=max_retries, sleep_fn=sleep_fn
        ),
        lambda: fetch_md_anre(client, timeout=timeout, max_retries=max_retries, sleep_fn=sleep_fn),
        lambda: fetch_mk_erc(client, timeout=timeout, max_retries=max_retries, sleep_fn=sleep_fn),
        lambda: fetch_sa_aramco(
            client, timeout=timeout, max_retries=max_retries, sleep_fn=sleep_fn
        ),
    )
    return run_bounded_tasks(tasks, max_workers=workers)
