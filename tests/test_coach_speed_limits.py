"""Global 225/225 Coach (bus) speed-limit invariant, 3-dict pin, SII & taint tests (COACH-07)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final

from ets2_realism.audit.taint import scan_repo_and_artifacts_for_taint
from ets2_realism.normalize.lockfile import load_prices_lockfile
from ets2_realism.package.synthesize import synthesize_speed_limits_sii
from ets2_realism.registry.models import (
    CountryLawRecord,
    LaneSpeedOverride,
    LawRegistryBundle,
    RoadVehicleClass,
    Season,
)
from ets2_realism.registry.snapshot import build_realism_snapshot
from ets2_realism.sii.speed_limits import LaneSpeedRule, parse_speed_limits
from tests._fixtures import LOCK_PATH, REPO_ROOT, SessionBaselines

ROAD_CLASSES: Final[tuple[RoadVehicleClass, ...]] = ("car", "truck", "bus")
SEASONS: Final[tuple[Season, ...]] = ("summer", "winter")

VANILLA_36_ISO2S: Final[frozenset[str]] = frozenset(
    {
        "AL",
        "AT",
        "BA",
        "BE",
        "BG",
        "CH",
        "CZ",
        "DE",
        "DK",
        "EE",
        "ES",
        "FI",
        "FR",
        "GB",
        "GR",
        "HR",
        "HU",
        "IS",
        "IT",
        "LT",
        "LU",
        "LV",
        "ME",
        "MK",
        "NL",
        "NO",
        "PL",
        "PT",
        "RO",
        "RS",
        "RU",
        "SE",
        "SI",
        "SK",
        "TR",
        "XK",
    }
)

PROMODS_EU_EXTRA_19_ISO2S: Final[frozenset[str]] = frozenset(
    {
        "AD",
        "AX",
        "BY",
        "CY",
        "FO",
        "GE",
        "GG",
        "GI",
        "IE",
        "IM",
        "JE",
        "LI",
        "MC",
        "MD",
        "MT",
        "SJ",
        "SM",
        "UA",
        "VA",
    }
)

PROMODS_EU_20_ISO2S: Final[frozenset[str]] = PROMODS_EU_EXTRA_19_ISO2S | {"XK"}
AUDITED_EUROPEAN_ISO2S: Final[frozenset[str]] = VANILLA_36_ISO2S | PROMODS_EU_20_ISO2S

PROMODS_EU_MOTORWAY_6_EXPECTED_MWU: Final[dict[str, tuple[int, int, int]]] = {
    "BY": (120, 90, 100),
    "CY": (100, 80, 100),
    "GE": (110, 80, 80),
    "IE": (120, 90, 100),
    "MD": (110, 90, 90),
    "UA": (130, 90, 90),
}

PROMODS_EU_MICROSTATE_13_ISO2S: Final[frozenset[str]] = frozenset(
    {
        "AD",
        "AX",
        "FO",
        "GG",
        "GI",
        "IM",
        "JE",
        "LI",
        "MC",
        "MT",
        "SJ",
        "SM",
        "VA",
    }
)

PROMODS_NON_EU_22_ISO2S: Final[frozenset[str]] = frozenset(
    {
        "AM",
        "AZ",
        "CN",
        "DZ",
        "EG",
        "GL",
        "IL",
        "IQ",
        "JO",
        "KG",
        "KZ",
        "LB",
        "LY",
        "MA",
        "MN",
        "PS",
        "SA",
        "SY",
        "TJ",
        "TM",
        "TN",
        "UZ",
    }
)

PROMODS_NON_EU_NO_MOTORWAY_2_ISO2S: Final[frozenset[str]] = frozenset({"GL", "PS"})

PROMODS_NON_EU_MOTORWAY_20_EXPECTED_MWU: Final[dict[str, tuple[int, int, int]]] = {
    "AM": (110, 90, 90),
    "AZ": (110, 90, 90),
    "CN": (120, 100, 100),
    "DZ": (120, 80, 100),
    "EG": (120, 80, 90),
    "IL": (110, 80, 100),
    "IQ": (120, 80, 100),
    "JO": (110, 80, 100),
    "KG": (110, 90, 90),
    "KZ": (140, 90, 110),
    "LB": (100, 80, 80),
    "LY": (130, 80, 100),
    "MA": (120, 90, 100),
    "MN": (100, 80, 70),
    "SA": (140, 80, 100),
    "SY": (110, 80, 90),
    "TJ": (110, 90, 90),
    "TM": (110, 90, 90),
    "TN": (110, 80, 100),
    "UZ": (100, 80, 90),
}

PINNED_PROMODS_NON_EU_BUS_SUMMER: Final[dict[str, list[tuple[str, int, int]]]] = {
    "AM": [("local_road", 90, 60), ("expressway", 90, 60), ("motorway", 90, 90)],
    "AZ": [("local_road", 90, 60), ("expressway", 90, 60), ("motorway", 90, 90)],
    "CN": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "DZ": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 100, 100)],
    "EG": [("local_road", 80, 60), ("expressway", 90, 60), ("motorway", 90, 90)],
    "GL": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 50)],
    "IL": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "IQ": [("local_road", 80, 60), ("expressway", 90, 60), ("motorway", 100, 100)],
    "JO": [("local_road", 80, 60), ("expressway", 90, 60), ("motorway", 100, 100)],
    "KG": [("local_road", 90, 60), ("expressway", 90, 60), ("motorway", 90, 90)],
    "KZ": [("local_road", 90, 60), ("expressway", 100, 60), ("motorway", 110, 110)],
    "LB": [("local_road", 70, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "LY": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "MA": [("local_road", 80, 60), ("expressway", 90, 60), ("motorway", 100, 100)],
    "MN": [("local_road", 70, 60), ("expressway", 70, 60), ("motorway", 70, 70)],
    "PS": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 50)],
    "SA": [("local_road", 100, 60), ("expressway", 100, 60), ("motorway", 100, 100)],
    "SY": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "TJ": [("local_road", 90, 60), ("expressway", 90, 60), ("motorway", 90, 90)],
    "TM": [("local_road", 90, 60), ("expressway", 90, 60), ("motorway", 90, 90)],
    "TN": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "UZ": [("local_road", 90, 60), ("expressway", 90, 60), ("motorway", 90, 90)],
}

PINNED_EUROPEAN_BUS_SUMMER: Final[dict[str, list[tuple[str, int, int]]]] = {
    # 36 Vanilla+DLC countries
    "AL": [("local_road", 70, 40), ("expressway", 90, 40), ("motorway", 90, 90)],
    "AT": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "BA": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "BE": [("local_road", 70, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "BG": [
        ("local_road", 80, 50),
        ("expressway", 90, 50),
        ("motorway", 100, 100),
        ("slow_road", 30, 30),
    ],
    "CH": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "CZ": [("local_road", 90, 50), ("expressway", 100, 50), ("motorway", 100, 80)],
    "DE": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "DK": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 100, 100)],
    "EE": [("local_road", 90, 50), ("expressway", 100, 50), ("motorway", 100, 90)],
    "ES": [("local_road", 90, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "FI": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 80)],
    "FR": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "GB": [("local_road", 50, 30), ("expressway", 60, 30), ("motorway", 60, 60)],
    "GR": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 80)],
    "HR": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "HU": [("local_road", 70, 50), ("expressway", 80, 50), ("motorway", 100, 100)],
    "IS": [("local_road", 90, 50), ("expressway", 90, 50), ("motorway", 90, 50)],
    "IT": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "LT": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "LU": [("local_road", 75, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "LV": [("local_road", 90, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "ME": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 100, 100)],
    "MK": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "NL": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "NO": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 100, 100)],
    "PL": [("local_road", 70, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "PT": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "RO": [
        ("local_road", 80, 50),
        ("expressway", 90, 50),
        ("motorway", 100, 100),
        ("slow_road", 30, 30),
    ],
    "RS": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "RU": [("local_road", 90, 60), ("expressway", 90, 60), ("motorway", 90, 60)],
    "SE": [("local_road", 70, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "SI": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "SK": [("local_road", 90, 50), ("expressway", 100, 50), ("motorway", 100, 90)],
    "TR": [
        ("local_road", 80, 50),
        ("expressway", 90, 50),
        ("motorway", 100, 100),
        ("slow_road", 30, 30),
    ],
    "XK": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    # 19 non-vanilla European ProMods territories
    "AD": [("local_road", 70, 40), ("expressway", 70, 40), ("motorway", 70, 40)],
    "AX": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 50)],
    "BY": [("local_road", 90, 60), ("expressway", 100, 60), ("motorway", 100, 100)],
    "CY": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 100, 100)],
    "FO": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 50)],
    "GE": [("local_road", 80, 60), ("expressway", 80, 60), ("motorway", 80, 80)],
    "GG": [("local_road", 35, 25), ("expressway", 35, 25), ("motorway", 35, 25)],
    "GI": [("local_road", 50, 50), ("expressway", 50, 50), ("motorway", 50, 50)],
    "IE": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "IM": [("local_road", 50, 30), ("expressway", 50, 30), ("motorway", 50, 30)],
    "JE": [("local_road", 40, 30), ("expressway", 40, 30), ("motorway", 40, 30)],
    "LI": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 50)],
    "MC": [("local_road", 50, 50), ("expressway", 50, 50), ("motorway", 50, 50)],
    "MD": [("local_road", 90, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "MT": [("local_road", 60, 50), ("expressway", 60, 50), ("motorway", 60, 50)],
    "SJ": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 50)],
    "SM": [("local_road", 70, 50), ("expressway", 70, 50), ("motorway", 70, 50)],
    "UA": [("local_road", 90, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "VA": [("local_road", 30, 30), ("expressway", 30, 30), ("motorway", 30, 30)],
}

PINNED_EUROPEAN_BUS_WINTER_OVERRIDES: Final[dict[str, list[tuple[str, int, int]]]] = {
    "EE": [("local_road", 90, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "FI": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 100, 80)],
}

NON_EU_MPH_15_ISO2S: Final[frozenset[str]] = frozenset(
    {
        "AG",
        "BM",
        "BS",
        "DM",
        "FK",
        "GD",
        "KN",
        "KY",
        "LC",
        "LR",
        "PR",
        "TC",
        "US",
        "VC",
        "VG",
    }
)

PINNED_GLOBAL_REST_BUS_SUMMER: Final[dict[str, list[tuple[str, int, int]]]] = {
    "AE": [("local_road", 80, 60), ("expressway", 100, 60), ("motorway", 100, 100)],
    "AF": [("local_road", 70, 50), ("expressway", 70, 50), ("motorway", 70, 70)],
    "AG": [("local_road", 35, 20), ("expressway", 35, 20), ("motorway", 35, 35)],
    "AO": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "AR": [("local_road", 90, 60), ("expressway", 90, 60), ("motorway", 100, 100)],
    "AU": [("local_road", 100, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "AW": [("local_road", 60, 40), ("expressway", 60, 40), ("motorway", 60, 60)],
    "BB": [("local_road", 60, 60), ("expressway", 60, 60), ("motorway", 60, 60)],
    "BD": [("local_road", 80, 40), ("expressway", 80, 40), ("motorway", 80, 80)],
    "BF": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "BH": [("local_road", 80, 60), ("expressway", 80, 60), ("motorway", 80, 80)],
    "BI": [("local_road", 60, 50), ("expressway", 60, 50), ("motorway", 60, 60)],
    "BJ": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "BM": [("local_road", 22, 22), ("expressway", 22, 22), ("motorway", 22, 22)],
    "BN": [("local_road", 65, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "BO": [("local_road", 70, 40), ("expressway", 70, 40), ("motorway", 70, 70)],
    "BR": [("local_road", 90, 60), ("expressway", 90, 60), ("motorway", 90, 90)],
    "BS": [("local_road", 40, 25), ("expressway", 40, 25), ("motorway", 40, 40)],
    "BT": [("local_road", 40, 30), ("expressway", 50, 30), ("motorway", 50, 50)],
    "BW": [("local_road", 100, 60), ("expressway", 100, 60), ("motorway", 100, 100)],
    "BZ": [("local_road", 80, 40), ("expressway", 80, 40), ("motorway", 80, 80)],
    "CA": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "CD": [("local_road", 70, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "CF": [("local_road", 70, 50), ("expressway", 70, 50), ("motorway", 70, 70)],
    "CG": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "CI": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "CL": [("local_road", 100, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "CM": [("local_road", 90, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "CO": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "CR": [("local_road", 60, 40), ("expressway", 80, 40), ("motorway", 80, 80)],
    "CU": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 90, 90)],
    "CV": [("local_road", 70, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "CW": [("local_road", 60, 40), ("expressway", 60, 40), ("motorway", 60, 60)],
    "DJ": [("local_road", 70, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "DM": [("local_road", 30, 20), ("expressway", 30, 20), ("motorway", 30, 30)],
    "DO": [("local_road", 70, 40), ("expressway", 80, 40), ("motorway", 80, 80)],
    "EC": [("local_road", 70, 40), ("expressway", 90, 40), ("motorway", 90, 90)],
    "EH": [("local_road", 80, 60), ("expressway", 90, 60), ("motorway", 100, 100)],
    "ER": [("local_road", 60, 40), ("expressway", 60, 40), ("motorway", 60, 60)],
    "ET": [("local_road", 70, 40), ("expressway", 80, 40), ("motorway", 90, 90)],
    "FJ": [("local_road", 60, 50), ("expressway", 60, 50), ("motorway", 60, 60)],
    "FK": [("local_road", 40, 25), ("expressway", 40, 25), ("motorway", 40, 40)],
    "FM": [("local_road", 45, 40), ("expressway", 45, 40), ("motorway", 45, 45)],
    "GA": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "GD": [("local_road", 30, 20), ("expressway", 30, 20), ("motorway", 30, 30)],
    "GF": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "GH": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 90, 90)],
    "GM": [("local_road", 60, 50), ("expressway", 70, 50), ("motorway", 70, 70)],
    "GN": [("local_road", 70, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "GP": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "GQ": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "GT": [("local_road", 70, 60), ("expressway", 80, 60), ("motorway", 80, 80)],
    "GW": [("local_road", 70, 50), ("expressway", 70, 50), ("motorway", 70, 70)],
    "GY": [("local_road", 65, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "HK": [("local_road", 70, 50), ("expressway", 70, 50), ("motorway", 70, 70)],
    "HN": [("local_road", 70, 50), ("expressway", 70, 50), ("motorway", 80, 80)],
    "HT": [("local_road", 60, 50), ("expressway", 60, 50), ("motorway", 60, 60)],
    "ID": [("local_road", 60, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "IN": [("local_road", 60, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "IR": [("local_road", 95, 60), ("expressway", 100, 60), ("motorway", 110, 110)],
    "JM": [("local_road", 65, 50), ("expressway", 65, 50), ("motorway", 80, 80)],
    "JP": [("local_road", 60, 40), ("expressway", 80, 40), ("motorway", 100, 100)],
    "KE": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "KH": [("local_road", 70, 40), ("expressway", 80, 40), ("motorway", 100, 100)],
    "KI": [("local_road", 50, 40), ("expressway", 50, 40), ("motorway", 50, 50)],
    "KM": [("local_road", 60, 50), ("expressway", 60, 50), ("motorway", 60, 60)],
    "KN": [("local_road", 30, 20), ("expressway", 30, 20), ("motorway", 30, 30)],
    "KP": [("local_road", 60, 50), ("expressway", 70, 50), ("motorway", 80, 80)],
    "KR": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "KW": [("local_road", 80, 60), ("expressway", 80, 60), ("motorway", 80, 80)],
    "KY": [("local_road", 35, 25), ("expressway", 40, 25), ("motorway", 40, 40)],
    "LA": [("local_road", 70, 40), ("expressway", 80, 40), ("motorway", 100, 100)],
    "LC": [("local_road", 35, 25), ("expressway", 35, 25), ("motorway", 35, 35)],
    "LK": [("local_road", 60, 50), ("expressway", 60, 50), ("motorway", 80, 80)],
    "LR": [("local_road", 40, 25), ("expressway", 45, 25), ("motorway", 45, 45)],
    "LS": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "MG": [("local_road", 70, 50), ("expressway", 70, 50), ("motorway", 70, 70)],
    "MH": [("local_road", 45, 40), ("expressway", 45, 40), ("motorway", 45, 45)],
    "ML": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "MM": [("local_road", 60, 50), ("expressway", 80, 50), ("motorway", 90, 90)],
    "MO": [("local_road", 60, 50), ("expressway", 60, 50), ("motorway", 60, 60)],
    "MQ": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "MR": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "MU": [("local_road", 60, 40), ("expressway", 80, 40), ("motorway", 80, 80)],
    "MV": [("local_road", 40, 30), ("expressway", 50, 30), ("motorway", 50, 50)],
    "MW": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "MX": [("local_road", 90, 50), ("expressway", 95, 50), ("motorway", 95, 95)],
    "MY": [("local_road", 80, 60), ("expressway", 90, 60), ("motorway", 90, 90)],
    "MZ": [("local_road", 80, 60), ("expressway", 100, 60), ("motorway", 100, 100)],
    "NA": [("local_road", 100, 60), ("expressway", 100, 60), ("motorway", 100, 100)],
    "NC": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "NE": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "NG": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "NI": [("local_road", 70, 45), ("expressway", 80, 45), ("motorway", 80, 80)],
    "NP": [("local_road", 50, 40), ("expressway", 50, 40), ("motorway", 50, 50)],
    "NR": [("local_road", 40, 40), ("expressway", 40, 40), ("motorway", 40, 40)],
    "NZ": [("local_road", 90, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "OM": [("local_road", 80, 60), ("expressway", 100, 60), ("motorway", 100, 100)],
    "PA": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "PE": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "PF": [("local_road", 70, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "PG": [("local_road", 60, 50), ("expressway", 65, 50), ("motorway", 65, 65)],
    "PH": [("local_road", 50, 40), ("expressway", 60, 40), ("motorway", 80, 80)],
    "PK": [("local_road", 90, 50), ("expressway", 100, 50), ("motorway", 110, 110)],
    "PM": [("local_road", 70, 50), ("expressway", 70, 50), ("motorway", 70, 70)],
    "PR": [("local_road", 35, 25), ("expressway", 45, 25), ("motorway", 55, 55)],
    "PW": [("local_road", 55, 40), ("expressway", 55, 40), ("motorway", 55, 55)],
    "PY": [("local_road", 90, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "QA": [("local_road", 80, 60), ("expressway", 80, 60), ("motorway", 80, 80)],
    "RE": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 100, 100)],
    "RW": [("local_road", 60, 40), ("expressway", 60, 40), ("motorway", 60, 60)],
    "SB": [("local_road", 50, 40), ("expressway", 50, 40), ("motorway", 50, 50)],
    "SC": [("local_road", 50, 40), ("expressway", 65, 40), ("motorway", 65, 65)],
    "SD": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "SG": [("local_road", 60, 50), ("expressway", 60, 50), ("motorway", 60, 60)],
    "SL": [("local_road", 60, 50), ("expressway", 70, 50), ("motorway", 70, 70)],
    "SN": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "SO": [("local_road", 60, 50), ("expressway", 60, 50), ("motorway", 60, 60)],
    "SR": [("local_road", 60, 40), ("expressway", 60, 40), ("motorway", 60, 60)],
    "SS": [("local_road", 70, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "ST": [("local_road", 60, 50), ("expressway", 60, 50), ("motorway", 60, 60)],
    "SV": [("local_road", 70, 50), ("expressway", 70, 50), ("motorway", 70, 70)],
    "SX": [("local_road", 50, 40), ("expressway", 50, 40), ("motorway", 50, 50)],
    "SZ": [("local_road", 80, 60), ("expressway", 100, 60), ("motorway", 100, 100)],
    "TC": [("local_road", 30, 20), ("expressway", 30, 20), ("motorway", 30, 30)],
    "TD": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "TG": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "TH": [("local_road", 80, 60), ("expressway", 90, 60), ("motorway", 90, 90)],
    "TL": [("local_road", 50, 40), ("expressway", 60, 40), ("motorway", 60, 60)],
    "TO": [("local_road", 50, 40), ("expressway", 50, 40), ("motorway", 50, 50)],
    "TT": [("local_road", 65, 50), ("expressway", 65, 50), ("motorway", 65, 65)],
    "TV": [("local_road", 35, 30), ("expressway", 35, 30), ("motorway", 35, 35)],
    "TW": [("local_road", 60, 50), ("expressway", 80, 50), ("motorway", 100, 100)],
    "TZ": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "UG": [("local_road", 80, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "US": [("local_road", 55, 35), ("expressway", 65, 35), ("motorway", 70, 70)],
    "UY": [("local_road", 90, 45), ("expressway", 90, 45), ("motorway", 90, 90)],
    "VC": [("local_road", 25, 20), ("expressway", 25, 20), ("motorway", 25, 25)],
    "VE": [("local_road", 70, 40), ("expressway", 70, 40), ("motorway", 80, 80)],
    "VG": [("local_road", 30, 20), ("expressway", 30, 20), ("motorway", 30, 30)],
    "VN": [("local_road", 70, 50), ("expressway", 80, 50), ("motorway", 100, 100)],
    "VU": [("local_road", 60, 50), ("expressway", 60, 50), ("motorway", 60, 60)],
    "WS": [("local_road", 45, 40), ("expressway", 45, 40), ("motorway", 45, 45)],
    "YE": [("local_road", 70, 50), ("expressway", 80, 50), ("motorway", 80, 80)],
    "YT": [("local_road", 80, 50), ("expressway", 90, 50), ("motorway", 90, 90)],
    "ZA": [("local_road", 100, 60), ("expressway", 100, 60), ("motorway", 100, 100)],
    "ZM": [("local_road", 80, 50), ("expressway", 100, 50), ("motorway", 100, 100)],
    "ZW": [("local_road", 80, 60), ("expressway", 80, 60), ("motorway", 80, 80)],
}


def _collect_coach_invariant_violations(records: Mapping[str, CountryLawRecord]) -> list[str]:
    """Return human-readable invariant diagnostics for any Coach/seasonal/mph violation."""
    violations: list[str] = []
    for iso2, rec in sorted(records.items()):
        for season in SEASONS:
            rules = rec.summer if season == "summer" else rec.winter
            car_lanes = rules.speed_limits["car"]
            bus_lanes = rules.speed_limits["bus"]
            car_order = [lane.lane_speed_class for lane in car_lanes]
            bus_order = [lane.lane_speed_class for lane in bus_lanes]
            if car_order != bus_order:
                violations.append(
                    f"{iso2} {season}: car/bus lane order mismatch ({car_order} vs {bus_order})"
                )
            else:
                for car_lane, bus_lane in zip(car_lanes, bus_lanes, strict=True):
                    lsc = bus_lane.lane_speed_class
                    if bus_lane.max_limit != bus_lane.limit:
                        violations.append(
                            f"{iso2} {season} bus.{lsc}: bus.max_limit={bus_lane.max_limit} "
                            f"!= bus.limit={bus_lane.limit}"
                        )
                    if bus_lane.limit == 0:
                        violations.append(
                            f"{iso2} {season} {lsc}: bus.limit=0 (unlimited bus ceiling is invalid)"
                        )
                    elif car_lane.limit > 0 and bus_lane.limit > car_lane.limit:
                        violations.append(
                            f"{iso2} {season} {lsc}: bus.limit={bus_lane.limit} "
                            f"> car.limit={car_lane.limit}"
                        )
                    if bus_lane.urban_limit == 0:
                        violations.append(
                            f"{iso2} {season} {lsc}: bus.urban_limit=0 "
                            "(unlimited urban bus ceiling is invalid)"
                        )
                    elif car_lane.urban_limit > 0 and bus_lane.urban_limit > car_lane.urban_limit:
                        violations.append(
                            f"{iso2} {season} {lsc}: bus.urban_limit={bus_lane.urban_limit} "
                            f"> car.urban_limit={car_lane.urban_limit}"
                        )

            if rec.speed_unit == "mph":
                for vehicle_class in ROAD_CLASSES:
                    for lane in rules.speed_limits[vehicle_class]:
                        lsc = lane.lane_speed_class
                        if (
                            lane.limit > 75
                            or lane.urban_limit > 75
                            or (lane.max_limit is not None and lane.max_limit > 75)
                        ):
                            violations.append(
                                f"{iso2} {season} {vehicle_class}.{lsc}: mph value exceeds 75 "
                                f"(limit={lane.limit}, urban={lane.urban_limit}, "
                                f"max={lane.max_limit})"
                            )

        for vehicle_class in ROAD_CLASSES:
            summer_lanes = rec.summer.speed_limits[vehicle_class]
            winter_lanes = rec.winter.speed_limits[vehicle_class]
            summer_order = [lane.lane_speed_class for lane in summer_lanes]
            winter_order = [lane.lane_speed_class for lane in winter_lanes]
            if summer_order != winter_order:
                violations.append(
                    f"{iso2} {vehicle_class}: summer/winter lane order mismatch "
                    f"({summer_order} vs {winter_order})"
                )
            else:
                for s_lane, w_lane in zip(summer_lanes, winter_lanes, strict=True):
                    lsc = s_lane.lane_speed_class
                    if s_lane.limit > 0 and (w_lane.limit == 0 or w_lane.limit > s_lane.limit):
                        violations.append(
                            f"{iso2} {vehicle_class}.{lsc}: winter.limit={w_lane.limit} "
                            f"> summer.limit={s_lane.limit}"
                        )
                    if s_lane.urban_limit > 0 and (
                        w_lane.urban_limit == 0 or w_lane.urban_limit > s_lane.urban_limit
                    ):
                        violations.append(
                            f"{iso2} {vehicle_class}.{lsc}: winter.urban_limit="
                            f"{w_lane.urban_limit} > summer.urban_limit={s_lane.urban_limit}"
                        )

    return violations


def _replace_lane(
    rec: CountryLawRecord,
    *,
    season: Season,
    vehicle_class: RoadVehicleClass,
    lane_index: int,
    new_lane: LaneSpeedOverride,
) -> CountryLawRecord:
    """Return a deep-copied CountryLawRecord with one lane replaced for negative testing."""
    cloned = rec.model_copy(deep=True)
    seasonal = cloned.summer if season == "summer" else cloned.winter
    updated_lanes = list(seasonal.speed_limits[vehicle_class])
    updated_lanes[lane_index] = new_lane
    updated_map = dict(seasonal.speed_limits)
    updated_map[vehicle_class] = updated_lanes
    updated_seasonal = seasonal.model_copy(update={"speed_limits": updated_map})
    return cloned.model_copy(update={season: updated_seasonal})


def test_global_225_country_coach_structural_invariants(
    session_law_registry: LawRegistryBundle,
) -> None:
    """Global 225-country Coach invariants hold and synthetic mutations are rejected (D-09)."""
    laws = session_law_registry.laws_by_iso2
    assert len(laws) == 225

    mph_iso2s = {iso2 for iso2, rec in laws.items() if rec.speed_unit == "mph"}
    assert {"GB", "GG", "IM", "JE"} <= mph_iso2s
    assert len(mph_iso2s) >= 19

    # Unlimited car == 0 lanes (DE, IM) must cleanly allow finite bus limits
    assert laws["DE"].summer.speed_limits["car"][2].limit == 0
    assert laws["DE"].summer.speed_limits["bus"][2].limit == 100
    assert laws["IM"].summer.speed_limits["car"][0].limit == 0
    assert laws["IM"].summer.speed_limits["bus"][0].limit == 50

    assert _collect_coach_invariant_violations(laws) == []

    # Negative sensitivity self-checks proving synthetic mutations never pass silently
    fi_rec = laws["FI"]
    fi_car_local_limit = fi_rec.summer.speed_limits["car"][0].limit
    fi_bus_local = fi_rec.summer.speed_limits["bus"][0]
    bad_bus_gt_car = _replace_lane(
        fi_rec,
        season="summer",
        vehicle_class="bus",
        lane_index=0,
        new_lane=fi_bus_local.model_copy(
            update={"limit": fi_car_local_limit + 1, "max_limit": fi_car_local_limit + 1}
        ),
    )
    v_bus_gt_car = _collect_coach_invariant_violations({"FI": bad_bus_gt_car})
    assert any("bus.limit" in msg for msg in v_bus_gt_car), v_bus_gt_car

    fi_bus_mw = fi_rec.summer.speed_limits["bus"][2]
    bad_urban_gt_car = _replace_lane(
        fi_rec,
        season="summer",
        vehicle_class="bus",
        lane_index=2,
        new_lane=fi_bus_mw.model_copy(update={"urban_limit": 100}),
    )
    v_urban_gt_car = _collect_coach_invariant_violations({"FI": bad_urban_gt_car})
    assert any("bus.urban_limit" in msg for msg in v_urban_gt_car), v_urban_gt_car

    bad_max_limit = _replace_lane(
        fi_rec,
        season="summer",
        vehicle_class="bus",
        lane_index=2,
        new_lane=fi_bus_mw.model_copy(update={"max_limit": 90}),
    )
    v_max_limit = _collect_coach_invariant_violations({"FI": bad_max_limit})
    assert any("bus.max_limit" in msg for msg in v_max_limit), v_max_limit

    fi_winter_bus_mw_orig = fi_rec.winter.speed_limits["bus"][2]
    bad_winter_gt_summer = _replace_lane(
        fi_rec,
        season="winter",
        vehicle_class="bus",
        lane_index=2,
        new_lane=fi_winter_bus_mw_orig.model_copy(
            update={"limit": fi_bus_mw.limit + 1, "max_limit": fi_bus_mw.limit + 1}
        ),
    )
    v_winter_gt_summer = _collect_coach_invariant_violations({"FI": bad_winter_gt_summer})
    assert any("winter.limit" in msg for msg in v_winter_gt_summer), v_winter_gt_summer

    # WR-03: 0 == unlimited sentinel must be flagged against any finite positive car/Summer limit
    bad_bus_unlimited = _replace_lane(
        fi_rec,
        season="summer",
        vehicle_class="bus",
        lane_index=0,
        new_lane=fi_bus_local.model_copy(update={"limit": 0, "max_limit": 0}),
    )
    v_bus_unlimited = _collect_coach_invariant_violations({"FI": bad_bus_unlimited})
    assert any("bus.limit=0" in msg for msg in v_bus_unlimited), v_bus_unlimited

    # WR-02: unlimited bus == 0 must also be rejected when car.limit == 0 (DE Autobahn)
    de_rec = laws["DE"]
    de_bus_mw = de_rec.summer.speed_limits["bus"][2]
    assert de_rec.summer.speed_limits["car"][2].limit == 0
    bad_de_bus_unlimited = _replace_lane(
        de_rec,
        season="summer",
        vehicle_class="bus",
        lane_index=2,
        new_lane=de_bus_mw.model_copy(update={"limit": 0, "max_limit": 0}),
    )
    v_de_bus_unlimited = _collect_coach_invariant_violations({"DE": bad_de_bus_unlimited})
    assert any("bus.limit=0" in msg for msg in v_de_bus_unlimited), v_de_bus_unlimited

    bad_bus_urban_unlimited = _replace_lane(
        fi_rec,
        season="summer",
        vehicle_class="bus",
        lane_index=2,
        new_lane=fi_bus_mw.model_copy(update={"urban_limit": 0}),
    )
    v_bus_urban_unlimited = _collect_coach_invariant_violations({"FI": bad_bus_urban_unlimited})
    assert any("bus.urban_limit=0" in msg for msg in v_bus_urban_unlimited), v_bus_urban_unlimited

    fi_winter_bus_mw = fi_rec.winter.speed_limits["bus"][2]
    bad_winter_unlimited = _replace_lane(
        fi_rec,
        season="winter",
        vehicle_class="bus",
        lane_index=2,
        new_lane=fi_winter_bus_mw.model_copy(update={"limit": 0, "max_limit": 0}),
    )
    v_winter_unlimited = _collect_coach_invariant_violations({"FI": bad_winter_unlimited})
    assert any("winter.limit=0" in msg for msg in v_winter_unlimited), v_winter_unlimited

    bad_winter_urban_unlimited = _replace_lane(
        fi_rec,
        season="winter",
        vehicle_class="bus",
        lane_index=2,
        new_lane=fi_winter_bus_mw.model_copy(update={"urban_limit": 0}),
    )
    v_winter_urban_unlimited = _collect_coach_invariant_violations(
        {"FI": bad_winter_urban_unlimited}
    )
    assert any("winter.urban_limit=0" in msg for msg in v_winter_urban_unlimited), (
        v_winter_urban_unlimited
    )

    gb_rec = laws["GB"]
    gb_car_mw = gb_rec.summer.speed_limits["car"][2]
    for bad_mph_val in (76, 80):
        bad_mph = _replace_lane(
            gb_rec,
            season="summer",
            vehicle_class="car",
            lane_index=2,
            new_lane=gb_car_mw.model_copy(update={"limit": bad_mph_val}),
        )
        v_mph = _collect_coach_invariant_violations({"GB": bad_mph})
        assert any("mph value exceeds 75" in msg for msg in v_mph), (bad_mph_val, v_mph)


def test_audited_55_european_countries_pinned_summer_and_winter_coach_limits(
    session_law_registry: LawRegistryBundle,
) -> None:
    """Exact 55 unique audited European ISO-2 countries match pinned Summer/Winter bus limits."""
    assert len(VANILLA_36_ISO2S) == 36
    assert len(PROMODS_EU_EXTRA_19_ISO2S) == 19
    assert len(PROMODS_EU_20_ISO2S) == 20
    overlap = VANILLA_36_ISO2S & PROMODS_EU_20_ISO2S
    assert overlap == {"XK"}
    assert len(AUDITED_EUROPEAN_ISO2S) == 55

    vanilla_from_mappings = {
        entry.iso2 for entry in session_law_registry.mappings.countries if entry.vanilla_1_62
    }
    assert vanilla_from_mappings == VANILLA_36_ISO2S
    assert set(PINNED_EUROPEAN_BUS_SUMMER.keys()) == AUDITED_EUROPEAN_ISO2S
    assert set(PINNED_EUROPEAN_BUS_WINTER_OVERRIDES.keys()) == {"EE", "FI"}

    seasonal_diff_iso2s: set[str] = set()
    for iso2 in sorted(AUDITED_EUROPEAN_ISO2S):
        rec = session_law_registry.laws_by_iso2[iso2]
        expected_summer = PINNED_EUROPEAN_BUS_SUMMER[iso2]
        expected_winter = PINNED_EUROPEAN_BUS_WINTER_OVERRIDES.get(iso2, expected_summer)

        actual_summer: list[tuple[str, int, int]] = []
        for lane in rec.summer.speed_limits["bus"]:
            assert type(lane.limit) is int
            assert type(lane.urban_limit) is int
            assert type(lane.max_limit) is int
            assert lane.max_limit == lane.limit
            actual_summer.append((lane.lane_speed_class, lane.limit, lane.urban_limit))

        actual_winter: list[tuple[str, int, int]] = []
        for lane in rec.winter.speed_limits["bus"]:
            assert type(lane.limit) is int
            assert type(lane.urban_limit) is int
            assert type(lane.max_limit) is int
            assert lane.max_limit == lane.limit
            actual_winter.append((lane.lane_speed_class, lane.limit, lane.urban_limit))

        assert actual_summer == expected_summer, f"{iso2} summer bus mismatch"
        assert actual_winter == expected_winter, f"{iso2} winter bus mismatch"
        if actual_summer != actual_winter:
            seasonal_diff_iso2s.add(iso2)

    # Only EE and FI drop seasonally for Coach; LT stays year-round 80/90/100 and LV 90/90/90
    assert seasonal_diff_iso2s == {"EE", "FI"}

    gb_rec = session_law_registry.laws_by_iso2["GB"]
    assert gb_rec.speed_unit == "mph"
    gb_mw = gb_rec.summer.speed_limits["bus"][2]
    assert (gb_mw.lane_speed_class, gb_mw.limit, gb_mw.urban_limit, gb_mw.max_limit) == (
        "motorway",
        60,
        60,
        60,
    )


def test_promods_eu_motorway_urban_limit_parity_and_microstate_non_mutation(
    session_law_registry: LawRegistryBundle,
) -> None:
    """6 ProMods motorway countries enforce 3-class urban_limit parity; 13 microstates unchanged."""
    motorway_6 = frozenset(PROMODS_EU_MOTORWAY_6_EXPECTED_MWU.keys())
    assert len(motorway_6) == 6
    assert len(PROMODS_EU_MICROSTATE_13_ISO2S) == 13
    assert motorway_6.isdisjoint(PROMODS_EU_MICROSTATE_13_ISO2S)
    assert motorway_6 | PROMODS_EU_MICROSTATE_13_ISO2S == PROMODS_EU_EXTRA_19_ISO2S

    for iso2, expected_triple in sorted(PROMODS_EU_MOTORWAY_6_EXPECTED_MWU.items()):
        rec = session_law_registry.laws_by_iso2[iso2]
        for season in SEASONS:
            rules = rec.summer if season == "summer" else rec.winter
            for vehicle_class, expected_mwu in zip(ROAD_CLASSES, expected_triple, strict=True):
                lanes_by_class = {
                    lane.lane_speed_class: lane for lane in rules.speed_limits[vehicle_class]
                }
                mw = lanes_by_class["motorway"]
                assert mw.urban_limit == mw.limit == expected_mwu, (
                    f"{iso2} {season} {vehicle_class} motorway urban_limit parity mismatch: "
                    f"limit={mw.limit}, urban_limit={mw.urban_limit}, expected={expected_mwu}"
                )

    for iso2 in sorted(PROMODS_EU_MICROSTATE_13_ISO2S):
        rec = session_law_registry.laws_by_iso2[iso2]
        for season in SEASONS:
            rules = rec.summer if season == "summer" else rec.winter
            for vehicle_class in ROAD_CLASSES:
                lanes_by_class = {
                    lane.lane_speed_class: lane for lane in rules.speed_limits[vehicle_class]
                }
                local = lanes_by_class["local_road"]
                mw = lanes_by_class["motorway"]
                assert mw.urban_limit == local.urban_limit, (
                    f"{iso2} {season} {vehicle_class} microstate motorway.urban_limit mutated: "
                    f"motorway.urban_limit={mw.urban_limit} != local_road.urban_limit="
                    f"{local.urban_limit}"
                )


def test_promods_non_eu_pinned_coach_limits_and_motorway_urban_limit_parity(
    session_law_registry: LawRegistryBundle,
    session_baselines: SessionBaselines,
) -> None:
    """ProMods non-EU pinned Coach limits, 3-class mw.u parity, GL/PS preservation & notes."""
    pinned_iso2s = frozenset(PINNED_PROMODS_NON_EU_BUS_SUMMER.keys())
    motorway_iso2s = frozenset(PROMODS_NON_EU_MOTORWAY_20_EXPECTED_MWU.keys())
    assert len(PROMODS_NON_EU_22_ISO2S) == 22
    assert len(motorway_iso2s) == 20
    assert len(PROMODS_NON_EU_NO_MOTORWAY_2_ISO2S) == 2
    assert pinned_iso2s == PROMODS_NON_EU_22_ISO2S
    assert AUDITED_EUROPEAN_ISO2S.isdisjoint(PROMODS_NON_EU_22_ISO2S)
    assert motorway_iso2s.isdisjoint(PROMODS_NON_EU_NO_MOTORWAY_2_ISO2S)
    assert motorway_iso2s | PROMODS_NON_EU_NO_MOTORWAY_2_ISO2S == PROMODS_NON_EU_22_ISO2S

    for iso2 in sorted(pinned_iso2s):
        rec = session_law_registry.laws_by_iso2[iso2]
        expected_bus = PINNED_PROMODS_NON_EU_BUS_SUMMER[iso2]

        for season in SEASONS:
            rules = rec.summer if season == "summer" else rec.winter
            actual_bus: list[tuple[str, int, int]] = []
            for lane in rules.speed_limits["bus"]:
                assert type(lane.limit) is int
                assert type(lane.urban_limit) is int
                assert type(lane.max_limit) is int
                assert lane.max_limit == lane.limit
                assert lane.uncommon is None
                actual_bus.append((lane.lane_speed_class, lane.limit, lane.urban_limit))
            assert actual_bus == expected_bus, f"{iso2} {season} bus mismatch"

        assert rec.statutory_notes, f"{iso2} missing statutory_notes"
        assert any(
            note.startswith("Coach (bus):") and len(note.strip()) > len("Coach (bus):")
            for note in rec.statutory_notes
        ), f"{iso2} missing clean-room 'Coach (bus):' statutory note"

    for iso2, expected_triple in sorted(PROMODS_NON_EU_MOTORWAY_20_EXPECTED_MWU.items()):
        rec = session_law_registry.laws_by_iso2[iso2]
        for season in SEASONS:
            rules = rec.summer if season == "summer" else rec.winter
            for vehicle_class, expected_mwu in zip(ROAD_CLASSES, expected_triple, strict=True):
                lanes_by_class = {
                    lane.lane_speed_class: lane for lane in rules.speed_limits[vehicle_class]
                }
                mw = lanes_by_class["motorway"]
                assert mw.urban_limit == mw.limit == expected_mwu, (
                    f"{iso2} {season} {vehicle_class} motorway urban_limit parity mismatch: "
                    f"limit={mw.limit}, urban_limit={mw.urban_limit}, expected={expected_mwu}"
                )

    for iso2 in sorted(PROMODS_NON_EU_NO_MOTORWAY_2_ISO2S):
        rec = session_law_registry.laws_by_iso2[iso2]
        for season in SEASONS:
            rules = rec.summer if season == "summer" else rec.winter
            for vehicle_class in ROAD_CLASSES:
                lanes_by_class = {
                    lane.lane_speed_class: lane for lane in rules.speed_limits[vehicle_class]
                }
                local = lanes_by_class["local_road"]
                mw = lanes_by_class["motorway"]
                assert mw.urban_limit == local.urban_limit == 50, (
                    f"{iso2} {season} {vehicle_class} no-motorway urban_limit mutated: "
                    f"motorway.urban_limit={mw.urban_limit}, local_road.urban_limit="
                    f"{local.urban_limit}"
                )

    prices_lock = load_prices_lockfile(LOCK_PATH)
    for season in SEASONS:
        snapshot = build_realism_snapshot(
            session_law_registry,
            session_baselines.countries,
            session_baselines.locales,
            season,
            prices_lock=prices_lock,
        )
        for iso2 in sorted(pinned_iso2s):
            resolved = snapshot.countries[iso2]
            actual_snapshot_bus = [
                (lane.lane_speed_class, lane.limit, lane.urban_limit, lane.max_limit)
                for lane in resolved.speed_limits["bus"]
            ]
            expected_snapshot_bus = [
                (lsc, limit, urban_limit, limit)
                for lsc, limit, urban_limit in PINNED_PROMODS_NON_EU_BUS_SUMMER[iso2]
            ]
            assert actual_snapshot_bus == expected_snapshot_bus, (
                f"{iso2} {season} RealismSnapshot bus mismatch"
            )


def test_coach_slow_road_uncommon_train_tram_preservation_and_zero_taint(
    session_law_registry: LawRegistryBundle,
    session_baselines: SessionBaselines,
) -> None:
    """BG/RO/TR slow_road/uncommon, all 36 Vanilla SII round-trips, 24 rail blocks & zero taint."""
    for iso2 in ("BG", "RO", "TR"):
        rec = session_law_registry.laws_by_iso2[iso2]
        for season in SEASONS:
            rules = rec.summer if season == "summer" else rec.winter
            for vehicle_class in ROAD_CLASSES:
                lanes = rules.speed_limits[vehicle_class]
                assert [lane.lane_speed_class for lane in lanes] == [
                    "local_road",
                    "expressway",
                    "motorway",
                    "slow_road",
                ]
                assert [lane.uncommon for lane in lanes] == [False, False, False, True]
                slow = lanes[3]
                assert (slow.limit, slow.urban_limit) == (30, 30)
                if vehicle_class == "car":
                    assert slow.max_limit is None
                else:
                    assert slow.max_limit == 30

    baseline_by_slug = {b.slug: b for b in session_baselines.speeds.speed_limits}
    vanilla_slugs = {
        entry.ets2_slug for entry in session_law_registry.mappings.countries if entry.vanilla_1_62
    }
    assert len(baseline_by_slug) == 36
    assert set(baseline_by_slug.keys()) == vanilla_slugs

    for season in SEASONS:
        snapshot = build_realism_snapshot(
            session_law_registry,
            session_baselines.countries,
            session_baselines.locales,
            season,
        )
        resolved_by_slug = {c.ets2_slug: c for c in snapshot.countries.values()}
        rail_slugs: set[str] = set()

        for slug, bl_speed in sorted(baseline_by_slug.items()):
            resolved = resolved_by_slug[slug]
            sii_bytes = synthesize_speed_limits_sii(bl_speed, resolved)
            parsed = parse_speed_limits(sii_bytes)

            bus_block = parsed.get_block("bus")
            assert bus_block is not None, f"Missing bus block for {slug} ({season})"
            expected_bus_lanes = [
                LaneSpeedRule(
                    lane_speed_class=override.lane_speed_class,
                    limit=override.limit,
                    urban_limit=override.urban_limit,
                    max_limit=override.max_limit,
                    uncommon=override.uncommon,
                )
                for override in resolved.speed_limits["bus"]
            ]
            assert bus_block.lanes == expected_bus_lanes, f"{slug} ({season}) bus SII mismatch"

            for bl_block in bl_speed.blocks:
                if bl_block.vehicle_speed_class in ROAD_CLASSES:
                    continue
                parsed_block = parsed.get_block(bl_block.vehicle_speed_class)
                assert parsed_block is not None, (
                    f"Missing non-road block {bl_block.vehicle_speed_class!r} for {slug} ({season})"
                )
                assert parsed_block.lanes == bl_block.lanes
                if bl_block.vehicle_speed_class in {"train", "tram"}:
                    rail_slugs.add(slug)

        assert len(rail_slugs) == 24

    taint_report = scan_repo_and_artifacts_for_taint(REPO_ROOT)
    assert taint_report.ok is True, taint_report.violations
    assert taint_report.violation_count == 0


def test_global_225_coach_speed_limits_three_dict_completeness_and_provenance(
    session_law_registry: LawRegistryBundle,
    session_baselines: SessionBaselines,
) -> None:
    """COACH-07: 3-dict 225/225 pin partition, global mw.u parity, 19 mph, notes & 0 taint."""
    laws = session_law_registry.laws_by_iso2
    eu_55 = frozenset(PINNED_EUROPEAN_BUS_SUMMER.keys())
    pm_22 = frozenset(PINNED_PROMODS_NON_EU_BUS_SUMMER.keys())
    rest_148 = frozenset(PINNED_GLOBAL_REST_BUS_SUMMER.keys())

    assert len(eu_55) == 55
    assert len(pm_22) == 22
    assert len(rest_148) == 148
    assert eu_55.isdisjoint(pm_22)
    assert eu_55.isdisjoint(rest_148)
    assert pm_22.isdisjoint(rest_148)
    assert eu_55 | pm_22 | rest_148 == set(laws.keys())
    assert len(laws) == 225

    # All 148 Global Rest territories match Summer == Winter bus pins & 3-class mw.u == mw.limit
    for iso2 in sorted(rest_148):
        rec = laws[iso2]
        expected_bus = PINNED_GLOBAL_REST_BUS_SUMMER[iso2]
        for season in SEASONS:
            rules = rec.summer if season == "summer" else rec.winter
            actual_bus: list[tuple[str, int, int]] = []
            for lane in rules.speed_limits["bus"]:
                assert type(lane.limit) is int
                assert type(lane.urban_limit) is int
                assert type(lane.max_limit) is int
                assert lane.max_limit == lane.limit
                assert lane.uncommon is None
                actual_bus.append((lane.lane_speed_class, lane.limit, lane.urban_limit))
            assert actual_bus == expected_bus, f"{iso2} {season} bus mismatch"

            for vehicle_class in ROAD_CLASSES:
                lanes_by_class = {
                    lane.lane_speed_class: lane for lane in rules.speed_limits[vehicle_class]
                }
                mw = lanes_by_class["motorway"]
                assert mw.urban_limit == mw.limit, (
                    f"{iso2} {season} {vehicle_class} motorway.urban_limit mismatch: "
                    f"{mw.urban_limit} != {mw.limit}"
                )

    # Exact 19 mph (4 EU + 15 non-EU) and 206 kmh partition across all 225 territories
    expected_mph_19 = frozenset({"GB", "GG", "IM", "JE"}) | NON_EU_MPH_15_ISO2S
    assert len(NON_EU_MPH_15_ISO2S) == 15
    assert len(expected_mph_19) == 19
    mph_iso2s = frozenset(iso2 for iso2, rec in laws.items() if rec.speed_unit == "mph")
    kmh_iso2s = frozenset(iso2 for iso2, rec in laws.items() if rec.speed_unit == "kmh")
    assert mph_iso2s == expected_mph_19
    assert len(kmh_iso2s) == 206

    for iso2 in sorted(mph_iso2s):
        rec = laws[iso2]
        for season in SEASONS:
            rules = rec.summer if season == "summer" else rec.winter
            for vehicle_class in ROAD_CLASSES:
                for lane in rules.speed_limits[vehicle_class]:
                    assert lane.limit <= 75, f"{iso2} {season} {vehicle_class} limit > 75 mph"
                    assert lane.urban_limit <= 75, (
                        f"{iso2} {season} {vehicle_class} urban_limit > 75 mph"
                    )
                    if lane.max_limit is not None:
                        assert lane.max_limit <= 75, (
                            f"{iso2} {season} {vehicle_class} max_limit > 75 mph"
                        )

    us_bus_mw = laws["US"].summer.speed_limits["bus"][2]
    assert (us_bus_mw.lane_speed_class, us_bus_mw.limit, us_bus_mw.urban_limit) == (
        "motorway",
        70,
        70,
    )

    # Globally across all 225 files: only EE and FI have seasonal bus reductions; 225/225 notes
    seasonal_bus_diff_iso2s: set[str] = set()
    non_eu_170 = pm_22 | rest_148
    assert len(non_eu_170) == 170
    for iso2, rec in sorted(laws.items()):
        assert rec.statutory_notes, f"{iso2} has empty statutory_notes[]"
        if iso2 in non_eu_170:
            assert any(
                note.startswith("Coach (bus):") and len(note.strip()) > len("Coach (bus):")
                for note in rec.statutory_notes
            ), f"{iso2} missing non-empty 'Coach (bus):' statutory note"
        summer_bus = [
            (lane.lane_speed_class, lane.limit, lane.urban_limit, lane.max_limit)
            for lane in rec.summer.speed_limits["bus"]
        ]
        winter_bus = [
            (lane.lane_speed_class, lane.limit, lane.urban_limit, lane.max_limit)
            for lane in rec.winter.speed_limits["bus"]
        ]
        if summer_bus != winter_bus:
            seasonal_bus_diff_iso2s.add(iso2)

    assert seasonal_bus_diff_iso2s == {"EE", "FI"}

    # IN-02: All 225 territories (55 EU + 22 ProMods non-EU + 148 Global Rest) round-trip
    # cleanly through Summer & Winter RealismSnapshot including lane.max_limit
    all_pinned_summer: dict[str, list[tuple[str, int, int]]] = {
        **PINNED_EUROPEAN_BUS_SUMMER,
        **PINNED_PROMODS_NON_EU_BUS_SUMMER,
        **PINNED_GLOBAL_REST_BUS_SUMMER,
    }
    assert len(all_pinned_summer) == 225
    prices_lock = load_prices_lockfile(LOCK_PATH)
    for season in SEASONS:
        snapshot = build_realism_snapshot(
            session_law_registry,
            session_baselines.countries,
            session_baselines.locales,
            season,
            prices_lock=prices_lock,
        )
        assert len(snapshot.countries) == 225
        for iso2, summer_pins in sorted(all_pinned_summer.items()):
            expected_lanes = (
                PINNED_EUROPEAN_BUS_WINTER_OVERRIDES.get(iso2, summer_pins)
                if season == "winter"
                else summer_pins
            )
            expected_snapshot_bus = [
                (lsc, limit, urban_limit, limit) for lsc, limit, urban_limit in expected_lanes
            ]
            resolved = snapshot.countries[iso2]
            actual_snapshot_bus = [
                (lane.lane_speed_class, lane.limit, lane.urban_limit, lane.max_limit)
                for lane in resolved.speed_limits["bus"]
            ]
            assert actual_snapshot_bus == expected_snapshot_bus, (
                f"{iso2} {season} RealismSnapshot bus mismatch"
            )

    taint_report = scan_repo_and_artifacts_for_taint(REPO_ROOT)
    assert taint_report.ok is True, taint_report.violations
    assert taint_report.violation_count == 0
