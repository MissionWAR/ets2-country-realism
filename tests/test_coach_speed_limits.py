"""Wave 0 Coach (bus) speed-limit invariant, 55-country statutory pin, SII & taint tests (D-09)."""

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
                    if car_lane.limit > 0 and (
                        bus_lane.limit == 0 or bus_lane.limit > car_lane.limit
                    ):
                        violations.append(
                            f"{iso2} {season} {lsc}: bus.limit={bus_lane.limit} "
                            f"> car.limit={car_lane.limit}"
                        )
                    if car_lane.urban_limit > 0 and (
                        bus_lane.urban_limit == 0 or bus_lane.urban_limit > car_lane.urban_limit
                    ):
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
    fi_bus_local = fi_rec.summer.speed_limits["bus"][0]
    bad_bus_gt_car = _replace_lane(
        fi_rec,
        season="summer",
        vehicle_class="bus",
        lane_index=0,
        new_lane=fi_bus_local.model_copy(update={"limit": 120, "max_limit": 120}),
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

    bad_winter_gt_summer = _replace_lane(
        fi_rec,
        season="summer",
        vehicle_class="bus",
        lane_index=2,
        new_lane=fi_bus_mw.model_copy(update={"limit": 90, "max_limit": 90}),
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
    bad_mph = _replace_lane(
        gb_rec,
        season="summer",
        vehicle_class="car",
        lane_index=2,
        new_lane=gb_car_mw.model_copy(update={"limit": 80}),
    )
    v_mph = _collect_coach_invariant_violations({"GB": bad_mph})
    assert any("mph value exceeds 75" in msg for msg in v_mph), v_mph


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
                (lane.lane_speed_class, lane.limit, lane.urban_limit)
                for lane in resolved.speed_limits["bus"]
            ]
            assert actual_snapshot_bus == PINNED_PROMODS_NON_EU_BUS_SUMMER[iso2], (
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
