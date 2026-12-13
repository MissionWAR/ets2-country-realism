"""Pure bottom-of-DAG ETS2 baseline bundle loader and 6-domain semantic diff engine."""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from ets2_realism.baseline.extractor import DlcArchiveProbe
from ets2_realism.baseline.models import (
    BaselineBundle,
    BaselineCountry,
    BaselineManifest,
    BaselineSpeedLimit,
    CountriesBaseline,
    FuelBoardEntry,
    FuelBoardsBaseline,
    FuelBoardSlot,
    LocalesBaseline,
    SpeedLimitsBaseline,
)
from ets2_realism.sii.speed_limits import LaneSpeedRule, VehicleSpeedLimitBlock

FLOAT_ABS_TOL: Final[float] = 1e-5
FLOAT_REL_TOL: Final[float] = 1e-5
REQUIRED_BASELINE_FILES: Final[tuple[str, ...]] = (
    "manifest.json",
    "countries.json",
    "speed_limits.json",
    "fuel_boards.json",
    "locales.json",
)

DriftSeverity = Literal["BREAKING", "ACTION_REQUIRED", "INFO"]
DriftDomain = Literal[
    "version",
    "countries",
    "speed_limits",
    "fuel_boards",
    "locales",
    "dlc_archives",
]

__all__ = [
    "FLOAT_ABS_TOL",
    "FLOAT_REL_TOL",
    "REQUIRED_BASELINE_FILES",
    "BaselineDiffReport",
    "BaselineDiffSummary",
    "DriftDomain",
    "DriftFinding",
    "DriftSeverity",
    "diff_baseline_bundles",
    "load_baseline_bundle",
    "render_baseline_diff_markdown",
]

_PAYLOAD_FILENAMES: Final[tuple[str, ...]] = (
    "countries.json",
    "speed_limits.json",
    "fuel_boards.json",
    "locales.json",
)

_SEVERITY_RANK: Final[dict[DriftSeverity, int]] = {
    "BREAKING": 0,
    "ACTION_REQUIRED": 1,
    "INFO": 2,
}

_DOMAIN_ORDER: Final[tuple[DriftDomain, ...]] = (
    "version",
    "countries",
    "speed_limits",
    "fuel_boards",
    "locales",
    "dlc_archives",
)

_ROAD_VEHICLE_CLASSES: Final[frozenset[str]] = frozenset({"car", "truck", "bus"})

_COUNTRY_BREAKING_FIELDS: Final[tuple[str, ...]] = (
    "country_id",
    "unit_name",
    "iso_country_code",
    "iso_country_code_quoted",
    "leftside_traffic",
    "imperial_units",
)
_COUNTRY_ACTION_EXACT_FIELDS: Final[tuple[str, ...]] = (
    "mass_limit_per_axle_count",
    "regions",
    "secondary_time_zone",
    "secondary_time_zone_name",
    "extra_attributes",
)
_COUNTRY_ACTION_FLOAT_LIST_FIELDS: Final[tuple[str, ...]] = (
    "region_areas",
    "secondary_time_zone_area",
)
_COUNTRY_INFO_EXACT_FIELDS: Final[tuple[str, ...]] = (
    "lights_mandatory",
    "driving_tired_offence",
    "trailer_standalone",
    "time_zone",
    "time_zone_name",
    "name",
    "name_localized",
    "country_code",
    "vfs_path",
    "include_path",
)

_BOARD_ACTION_EXACT_FIELDS: Final[tuple[str, ...]] = (
    "classification",
    "fp_key",
)
_BOARD_INFO_FLOAT_FIELDS: Final[tuple[str, ...]] = (
    "width",
    "height",
)
_BOARD_INFO_EXACT_FIELDS: Final[tuple[str, ...]] = (
    "vfs_path",
    "unit_name",
    "template_board_name",
    "model_name",
    "items_count",
    "dynamic_attributes",
)

_SLOT_ACTION_FLOAT_FIELDS: Final[tuple[str, ...]] = (
    "font_size",
    "font_opacity",
)
_SLOT_INFO_FLOAT_FIELDS: Final[tuple[str, ...]] = (
    "line_spacing",
    "letter_spacing",
    "coords_l",
    "coords_r",
    "coords_t",
    "coords_b",
)
_SLOT_INFO_EXACT_FIELDS: Final[tuple[str, ...]] = (
    "slot_index",
    "unit_name",
    "text_halign",
    "text_valign",
    "font_color",
    "text_id",
    "area_name",
    "area_idx",
    "z_order",
    "tag",
    "h_align",
    "v_align",
    "text",
)

_MAJOR_MINOR_RE: Final[re.Pattern[str]] = re.compile(r"^\s*(\d+)\.(\d+)")


class DriftFinding(BaseModel):
    """Single deterministic drift finding classified across the 6 ETS2 baseline domains."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    severity: DriftSeverity
    domain: DriftDomain
    code: str = Field(min_length=1)
    target: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    old_value: str | None = None
    new_value: str | None = None


class BaselineDiffSummary(BaseModel):
    """Aggregated severity and per-domain finding counts for a baseline diff."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    total_findings: int = Field(ge=0)
    breaking_count: int = Field(ge=0)
    action_required_count: int = Field(ge=0)
    info_count: int = Field(ge=0)
    counts_by_domain: dict[DriftDomain, int]


class BaselineDiffReport(BaseModel):
    """Deterministic 6-domain semantic drift report between two ETS2 baseline bundles."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    old_game_version: str
    new_game_version: str
    old_application: str
    new_application: str
    major_minor_changed: bool
    dlc_probe_mode: Literal["live_probes", "manifest_fallback"]
    summary: BaselineDiffSummary
    findings: list[DriftFinding] = Field(default_factory=list)

    @property
    def has_drift(self) -> bool:
        """Return True iff at least one finding of any severity is present."""
        return self.summary.total_findings > 0

    @property
    def has_actionable_drift(self) -> bool:
        """Return True iff at least one BREAKING or ACTION_REQUIRED finding is present."""
        return (self.summary.breaking_count + self.summary.action_required_count) > 0


def load_baseline_bundle(baseline_dir: Path | str) -> BaselineBundle:
    """Load all 5 canonical baseline JSON files with UTF-8 no-BOM LF and SHA-256 verification."""
    target_dir = Path(baseline_dir)
    if not target_dir.is_dir():
        raise FileNotFoundError(f"Baseline directory does not exist: {target_dir}")

    raw_by_name: dict[str, bytes] = {}
    text_by_name: dict[str, str] = {}

    for filename in REQUIRED_BASELINE_FILES:
        fpath = target_dir / filename
        if not fpath.is_file():
            raise FileNotFoundError(f"Required baseline file missing: {fpath}")
        raw = fpath.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            raise ValueError(f"Baseline file must not contain a UTF-8 BOM: {fpath}")
        if b"\r" in raw:
            raise ValueError(f"Baseline file must use LF line endings only: {fpath}")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"Baseline file is not valid UTF-8: {fpath}") from exc
        raw_by_name[filename] = raw
        text_by_name[filename] = text

    manifest = BaselineManifest.model_validate_json(text_by_name["manifest.json"])
    countries = CountriesBaseline.model_validate_json(text_by_name["countries.json"])
    speed_limits = SpeedLimitsBaseline.model_validate_json(text_by_name["speed_limits.json"])
    fuel_boards = FuelBoardsBaseline.model_validate_json(text_by_name["fuel_boards.json"])
    locales = LocalesBaseline.model_validate_json(text_by_name["locales.json"])

    for filename in _PAYLOAD_FILENAMES:
        recorded = manifest.file_sha256s.get(filename)
        actual = hashlib.sha256(raw_by_name[filename]).hexdigest()
        if recorded != actual:
            raise ValueError(
                f"Baseline payload SHA-256 mismatch for {filename}: "
                f"manifest={recorded}, actual={actual}"
            )

    return BaselineBundle(
        manifest=manifest,
        countries=countries,
        speed_limits=speed_limits,
        fuel_boards=fuel_boards,
        locales=locales,
    )


def _floats_close(old: float | None, new: float | None) -> bool:
    if old is None and new is None:
        return True
    if old is None or new is None:
        return False
    return math.isclose(old, new, rel_tol=FLOAT_REL_TOL, abs_tol=FLOAT_ABS_TOL)


def _float_tuple_close(
    old: Sequence[float] | None,
    new: Sequence[float] | None,
) -> bool:
    if old is None and new is None:
        return True
    if old is None or new is None:
        return False
    if len(old) != len(new):
        return False
    return all(
        math.isclose(a, b, rel_tol=FLOAT_REL_TOL, abs_tol=FLOAT_ABS_TOL)
        for a, b in zip(old, new, strict=True)
    )


def _float_tuple_list_close(
    old: Sequence[Sequence[float]],
    new: Sequence[Sequence[float]],
) -> bool:
    if len(old) != len(new):
        return False
    return all(_float_tuple_close(a, b) for a, b in zip(old, new, strict=True))


def _parse_major_minor(version: str) -> tuple[int, int] | None:
    match = _MAJOR_MINOR_RE.match(version)
    if match is None:
        return None
    return (int(match.group(1)), int(match.group(2)))


def _fmt_value(value: object) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "true" if value else "false"
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def _diff_version(
    old: BaselineManifest,
    new: BaselineManifest,
    findings: list[DriftFinding],
) -> bool:
    if old.application != new.application:
        findings.append(
            DriftFinding(
                severity="BREAKING",
                domain="version",
                code="application_changed",
                target="version.application",
                summary=f"Application changed from {old.application!r} to {new.application!r}",
                old_value=old.application,
                new_value=new.application,
            )
        )

    if old.game_version == new.game_version:
        return False

    old_mm = _parse_major_minor(old.game_version)
    new_mm = _parse_major_minor(new.game_version)
    major_minor_changed = old_mm is None or new_mm is None or old_mm != new_mm

    if major_minor_changed:
        findings.append(
            DriftFinding(
                severity="ACTION_REQUIRED",
                domain="version",
                code="game_version_major_minor_changed",
                target="version.game_version",
                summary=(
                    f"Game major.minor version changed from {old.game_version} "
                    f"to {new.game_version}"
                ),
                old_value=old.game_version,
                new_value=new.game_version,
            )
        )
    else:
        findings.append(
            DriftFinding(
                severity="INFO",
                domain="version",
                code="game_version_patch_changed",
                target="version.game_version",
                summary=(
                    f"Game patch version changed from {old.game_version} to {new.game_version}"
                ),
                old_value=old.game_version,
                new_value=new.game_version,
            )
        )
    return major_minor_changed


def _diff_country_pair(
    slug: str,
    old_c: BaselineCountry,
    new_c: BaselineCountry,
    findings: list[DriftFinding],
) -> None:
    for field in _COUNTRY_BREAKING_FIELDS:
        ov: object = getattr(old_c, field)
        nv: object = getattr(new_c, field)
        if ov != nv:
            findings.append(
                DriftFinding(
                    severity="BREAKING",
                    domain="countries",
                    code=f"country_{field}_changed",
                    target=f"country:{slug}.{field}",
                    summary=f"Country {slug!r} {field} changed",
                    old_value=_fmt_value(ov),
                    new_value=_fmt_value(nv),
                )
            )

    for field in _COUNTRY_ACTION_EXACT_FIELDS:
        ov = getattr(old_c, field)
        nv = getattr(new_c, field)
        if ov != nv:
            findings.append(
                DriftFinding(
                    severity="ACTION_REQUIRED",
                    domain="countries",
                    code=f"country_{field}_changed",
                    target=f"country:{slug}.{field}",
                    summary=f"Country {slug!r} {field} changed",
                    old_value=_fmt_value(ov),
                    new_value=_fmt_value(nv),
                )
            )

    for field in _COUNTRY_ACTION_FLOAT_LIST_FIELDS:
        old_areas: Sequence[Sequence[float]] = getattr(old_c, field)
        new_areas: Sequence[Sequence[float]] = getattr(new_c, field)
        if not _float_tuple_list_close(old_areas, new_areas):
            findings.append(
                DriftFinding(
                    severity="ACTION_REQUIRED",
                    domain="countries",
                    code=f"country_{field}_changed",
                    target=f"country:{slug}.{field}",
                    summary=f"Country {slug!r} {field} changed",
                    old_value=_fmt_value(old_areas),
                    new_value=_fmt_value(new_areas),
                )
            )

    if not _floats_close(old_c.fuel_price, new_c.fuel_price):
        findings.append(
            DriftFinding(
                severity="INFO",
                domain="countries",
                code="country_fuel_price_changed",
                target=f"country:{slug}.fuel_price",
                summary=f"Country {slug!r} fuel_price changed",
                old_value=_fmt_value(old_c.fuel_price),
                new_value=_fmt_value(new_c.fuel_price),
            )
        )

    if not _float_tuple_close(old_c.pos, new_c.pos):
        findings.append(
            DriftFinding(
                severity="INFO",
                domain="countries",
                code="country_pos_changed",
                target=f"country:{slug}.pos",
                summary=f"Country {slug!r} pos changed",
                old_value=_fmt_value(old_c.pos),
                new_value=_fmt_value(new_c.pos),
            )
        )

    for field in _COUNTRY_INFO_EXACT_FIELDS:
        ov = getattr(old_c, field)
        nv = getattr(new_c, field)
        if ov != nv:
            findings.append(
                DriftFinding(
                    severity="INFO",
                    domain="countries",
                    code=f"country_{field}_changed",
                    target=f"country:{slug}.{field}",
                    summary=f"Country {slug!r} {field} changed",
                    old_value=_fmt_value(ov),
                    new_value=_fmt_value(nv),
                )
            )


def _diff_countries(
    old: CountriesBaseline,
    new: CountriesBaseline,
    findings: list[DriftFinding],
) -> set[str]:
    old_by_slug = {c.slug: c for c in old.countries}
    new_by_slug = {c.slug: c for c in new.countries}
    old_slugs = set(old_by_slug)
    new_slugs = set(new_by_slug)

    for slug in sorted(new_slugs - old_slugs):
        added = new_by_slug[slug]
        findings.append(
            DriftFinding(
                severity="BREAKING",
                domain="countries",
                code="country_added",
                target=f"country:{slug}",
                summary=(
                    f"Country {slug!r} added "
                    f"(country_id={added.country_id}, iso={added.iso_country_code})"
                ),
                old_value=None,
                new_value=slug,
            )
        )

    for slug in sorted(old_slugs - new_slugs):
        findings.append(
            DriftFinding(
                severity="BREAKING",
                domain="countries",
                code="country_removed",
                target=f"country:{slug}",
                summary=f"Country {slug!r} removed",
                old_value=slug,
                new_value=None,
            )
        )

    for slug in sorted(old_slugs & new_slugs):
        _diff_country_pair(slug, old_by_slug[slug], new_by_slug[slug], findings)

    return old_slugs ^ new_slugs


def _diff_lane_pair(
    slug: str,
    vehicle_class: str,
    is_road: bool,
    old_lane: LaneSpeedRule,
    new_lane: LaneSpeedRule,
    findings: list[DriftFinding],
) -> None:
    lane_name = old_lane.lane_speed_class
    is_slow_road = is_road and lane_name == "slow_road"

    if old_lane.uncommon != new_lane.uncommon:
        findings.append(
            DriftFinding(
                severity="BREAKING" if is_road else "INFO",
                domain="speed_limits",
                code="speed_limit_uncommon_changed" if is_road else "speed_limit_rail_changed",
                target=f"speed_limits:{slug}.{vehicle_class}.{lane_name}.uncommon",
                summary=(f"Speed limit {slug!r} {vehicle_class}.{lane_name} uncommon flag changed"),
                old_value=_fmt_value(old_lane.uncommon),
                new_value=_fmt_value(new_lane.uncommon),
            )
        )

    if old_lane.max_limit != new_lane.max_limit:
        nullability_changed = (old_lane.max_limit is None) != (new_lane.max_limit is None)
        if is_road and nullability_changed:
            severity: DriftSeverity = "BREAKING"
            code = "speed_limit_max_limit_nullability_changed"
        elif is_slow_road:
            severity = "ACTION_REQUIRED"
            code = "speed_limit_slow_road_changed"
        else:
            severity = "INFO"
            code = "speed_limit_value_changed" if is_road else "speed_limit_rail_changed"
        findings.append(
            DriftFinding(
                severity=severity,
                domain="speed_limits",
                code=code,
                target=f"speed_limits:{slug}.{vehicle_class}.{lane_name}.max_limit",
                summary=f"Speed limit {slug!r} {vehicle_class}.{lane_name} max_limit changed",
                old_value=_fmt_value(old_lane.max_limit),
                new_value=_fmt_value(new_lane.max_limit),
            )
        )

    for field in ("limit", "urban_limit"):
        ov: int | None = getattr(old_lane, field)
        nv: int | None = getattr(new_lane, field)
        if ov != nv:
            field_code = (
                "speed_limit_slow_road_changed"
                if is_slow_road
                else ("speed_limit_value_changed" if is_road else "speed_limit_rail_changed")
            )
            findings.append(
                DriftFinding(
                    severity="ACTION_REQUIRED" if is_slow_road else "INFO",
                    domain="speed_limits",
                    code=field_code,
                    target=f"speed_limits:{slug}.{vehicle_class}.{lane_name}.{field}",
                    summary=f"Speed limit {slug!r} {vehicle_class}.{lane_name} {field} changed",
                    old_value=_fmt_value(ov),
                    new_value=_fmt_value(nv),
                )
            )


def _diff_vehicle_block(
    slug: str,
    vehicle_class: str,
    old_block: VehicleSpeedLimitBlock,
    new_block: VehicleSpeedLimitBlock,
    findings: list[DriftFinding],
) -> None:
    is_road = vehicle_class in _ROAD_VEHICLE_CLASSES
    old_lane_names = [lane.lane_speed_class for lane in old_block.lanes]
    new_lane_names = [lane.lane_speed_class for lane in new_block.lanes]

    if old_lane_names != new_lane_names:
        if is_road:
            is_reorder = len(old_lane_names) == len(new_lane_names) and sorted(
                old_lane_names
            ) == sorted(new_lane_names)
            code = (
                "speed_limit_lane_order_changed"
                if is_reorder
                else "speed_limit_lane_classes_changed"
            )
            findings.append(
                DriftFinding(
                    severity="BREAKING",
                    domain="speed_limits",
                    code=code,
                    target=f"speed_limits:{slug}.{vehicle_class}.lanes",
                    summary=f"Speed limit {slug!r} {vehicle_class} lane_speed_class list changed",
                    old_value=_fmt_value(old_lane_names),
                    new_value=_fmt_value(new_lane_names),
                )
            )
        else:
            findings.append(
                DriftFinding(
                    severity="INFO",
                    domain="speed_limits",
                    code="speed_limit_rail_lanes_changed",
                    target=f"speed_limits:{slug}.{vehicle_class}.lanes",
                    summary=f"Rail speed limit {slug!r} {vehicle_class} lanes changed",
                    old_value=_fmt_value(old_lane_names),
                    new_value=_fmt_value(new_lane_names),
                )
            )

    old_lanes_by_name = {lane.lane_speed_class: lane for lane in old_block.lanes}
    new_lanes_by_name = {lane.lane_speed_class: lane for lane in new_block.lanes}
    for lane_name in sorted(set(old_lanes_by_name) & set(new_lanes_by_name)):
        _diff_lane_pair(
            slug,
            vehicle_class,
            is_road,
            old_lanes_by_name[lane_name],
            new_lanes_by_name[lane_name],
            findings,
        )


def _diff_speed_limits(
    old: SpeedLimitsBaseline,
    new: SpeedLimitsBaseline,
    changed_country_slugs: set[str],
    findings: list[DriftFinding],
) -> None:
    old_by_slug: dict[str, BaselineSpeedLimit] = {s.slug: s for s in old.speed_limits}
    new_by_slug: dict[str, BaselineSpeedLimit] = {s.slug: s for s in new.speed_limits}

    for slug in sorted(set(new_by_slug) - set(old_by_slug)):
        if slug not in changed_country_slugs:
            findings.append(
                DriftFinding(
                    severity="BREAKING",
                    domain="speed_limits",
                    code="speed_limits_country_added",
                    target=f"speed_limits:{slug}",
                    summary=f"Speed limits entry added for existing country {slug!r}",
                    old_value=None,
                    new_value=slug,
                )
            )

    for slug in sorted(set(old_by_slug) - set(new_by_slug)):
        if slug not in changed_country_slugs:
            findings.append(
                DriftFinding(
                    severity="BREAKING",
                    domain="speed_limits",
                    code="speed_limits_country_removed",
                    target=f"speed_limits:{slug}",
                    summary=f"Speed limits entry removed for existing country {slug!r}",
                    old_value=slug,
                    new_value=None,
                )
            )

    for slug in sorted(set(old_by_slug) & set(new_by_slug)):
        old_blocks = {b.vehicle_speed_class: b for b in old_by_slug[slug].blocks}
        new_blocks = {b.vehicle_speed_class: b for b in new_by_slug[slug].blocks}

        for v_cls in sorted(set(new_blocks) - set(old_blocks)):
            findings.append(
                DriftFinding(
                    severity="BREAKING",
                    domain="speed_limits",
                    code="speed_limit_vehicle_class_added",
                    target=f"speed_limits:{slug}.{v_cls}",
                    summary=f"Vehicle speed class {v_cls!r} added in {slug!r}",
                    old_value=None,
                    new_value=v_cls,
                )
            )

        for v_cls in sorted(set(old_blocks) - set(new_blocks)):
            findings.append(
                DriftFinding(
                    severity="BREAKING",
                    domain="speed_limits",
                    code="speed_limit_vehicle_class_removed",
                    target=f"speed_limits:{slug}.{v_cls}",
                    summary=f"Vehicle speed class {v_cls!r} removed in {slug!r}",
                    old_value=v_cls,
                    new_value=None,
                )
            )

        for v_cls in sorted(set(old_blocks) & set(new_blocks)):
            _diff_vehicle_block(slug, v_cls, old_blocks[v_cls], new_blocks[v_cls], findings)


def _diff_fuel_board_slot(
    board_name: str,
    old_slot: FuelBoardSlot,
    new_slot: FuelBoardSlot,
    findings: list[DriftFinding],
) -> None:
    if old_slot.font_face != new_slot.font_face:
        findings.append(
            DriftFinding(
                severity="ACTION_REQUIRED",
                domain="fuel_boards",
                code="fuel_board_slot_font_face_changed",
                target=f"fuel_board:{board_name}.slot.font_face",
                summary=f"Fuel board {board_name!r} slot.font_face changed",
                old_value=_fmt_value(old_slot.font_face),
                new_value=_fmt_value(new_slot.font_face),
            )
        )

    for field in _SLOT_ACTION_FLOAT_FIELDS:
        ov: float | None = getattr(old_slot, field)
        nv: float | None = getattr(new_slot, field)
        if not _floats_close(ov, nv):
            findings.append(
                DriftFinding(
                    severity="ACTION_REQUIRED",
                    domain="fuel_boards",
                    code=f"fuel_board_slot_{field}_changed",
                    target=f"fuel_board:{board_name}.slot.{field}",
                    summary=f"Fuel board {board_name!r} slot.{field} changed",
                    old_value=_fmt_value(ov),
                    new_value=_fmt_value(nv),
                )
            )

    for field in _SLOT_INFO_FLOAT_FIELDS:
        ov = getattr(old_slot, field)
        nv = getattr(new_slot, field)
        if not _floats_close(ov, nv):
            findings.append(
                DriftFinding(
                    severity="INFO",
                    domain="fuel_boards",
                    code=f"fuel_board_slot_{field}_changed",
                    target=f"fuel_board:{board_name}.slot.{field}",
                    summary=f"Fuel board {board_name!r} slot.{field} changed",
                    old_value=_fmt_value(ov),
                    new_value=_fmt_value(nv),
                )
            )

    for field in _SLOT_INFO_EXACT_FIELDS:
        ov_any: object = getattr(old_slot, field)
        nv_any: object = getattr(new_slot, field)
        if ov_any != nv_any:
            findings.append(
                DriftFinding(
                    severity="INFO",
                    domain="fuel_boards",
                    code=f"fuel_board_slot_{field}_changed",
                    target=f"fuel_board:{board_name}.slot.{field}",
                    summary=f"Fuel board {board_name!r} slot.{field} changed",
                    old_value=_fmt_value(ov_any),
                    new_value=_fmt_value(nv_any),
                )
            )


def _diff_fuel_board_pair(
    board_name: str,
    old_board: FuelBoardEntry,
    new_board: FuelBoardEntry,
    findings: list[DriftFinding],
) -> None:
    for field in _BOARD_ACTION_EXACT_FIELDS:
        ov: object = getattr(old_board, field)
        nv: object = getattr(new_board, field)
        if ov != nv:
            findings.append(
                DriftFinding(
                    severity="ACTION_REQUIRED",
                    domain="fuel_boards",
                    code=f"fuel_board_{field}_changed",
                    target=f"fuel_board:{board_name}.{field}",
                    summary=f"Fuel board {board_name!r} {field} changed",
                    old_value=_fmt_value(ov),
                    new_value=_fmt_value(nv),
                )
            )

    for field in _BOARD_INFO_FLOAT_FIELDS:
        ov_f: float | None = getattr(old_board, field)
        nv_f: float | None = getattr(new_board, field)
        if not _floats_close(ov_f, nv_f):
            findings.append(
                DriftFinding(
                    severity="INFO",
                    domain="fuel_boards",
                    code=f"fuel_board_{field}_changed",
                    target=f"fuel_board:{board_name}.{field}",
                    summary=f"Fuel board {board_name!r} {field} changed",
                    old_value=_fmt_value(ov_f),
                    new_value=_fmt_value(nv_f),
                )
            )

    if not _float_tuple_close(old_board.board_size, new_board.board_size):
        findings.append(
            DriftFinding(
                severity="INFO",
                domain="fuel_boards",
                code="fuel_board_board_size_changed",
                target=f"fuel_board:{board_name}.board_size",
                summary=f"Fuel board {board_name!r} board_size changed",
                old_value=_fmt_value(old_board.board_size),
                new_value=_fmt_value(new_board.board_size),
            )
        )

    for field in _BOARD_INFO_EXACT_FIELDS:
        ov = getattr(old_board, field)
        nv = getattr(new_board, field)
        if ov != nv:
            findings.append(
                DriftFinding(
                    severity="INFO",
                    domain="fuel_boards",
                    code=f"fuel_board_{field}_changed",
                    target=f"fuel_board:{board_name}.{field}",
                    summary=f"Fuel board {board_name!r} {field} changed",
                    old_value=_fmt_value(ov),
                    new_value=_fmt_value(nv),
                )
            )

    _diff_fuel_board_slot(board_name, old_board.slot, new_board.slot, findings)


def _diff_fuel_boards(
    old: FuelBoardsBaseline,
    new: FuelBoardsBaseline,
    findings: list[DriftFinding],
) -> None:
    old_excl = set(old.excluded_fuel_keyword_boards)
    new_excl = set(new.excluded_fuel_keyword_boards)

    for name in sorted(new_excl - old_excl):
        findings.append(
            DriftFinding(
                severity="ACTION_REQUIRED",
                domain="fuel_boards",
                code="excluded_fuel_board_added",
                target=f"fuel_board_excluded:{name}",
                summary=f"Excluded fuel-keyword sign board {name!r} added",
                old_value=None,
                new_value=name,
            )
        )

    for name in sorted(old_excl - new_excl):
        findings.append(
            DriftFinding(
                severity="ACTION_REQUIRED",
                domain="fuel_boards",
                code="excluded_fuel_board_removed",
                target=f"fuel_board_excluded:{name}",
                summary=f"Excluded fuel-keyword sign board {name!r} removed",
                old_value=name,
                new_value=None,
            )
        )

    old_boards = {b.board_name: b for b in old.boards}
    new_boards = {b.board_name: b for b in new.boards}

    for name in sorted(set(new_boards) - set(old_boards)):
        added = new_boards[name]
        findings.append(
            DriftFinding(
                severity="ACTION_REQUIRED",
                domain="fuel_boards",
                code="fuel_board_added",
                target=f"fuel_board:{name}",
                summary=(
                    f"Fuel board {name!r} added "
                    f"(classification={added.classification}, fp_key={added.fp_key})"
                ),
                old_value=None,
                new_value=added.classification,
            )
        )

    for name in sorted(set(old_boards) - set(new_boards)):
        removed = old_boards[name]
        findings.append(
            DriftFinding(
                severity="ACTION_REQUIRED",
                domain="fuel_boards",
                code="fuel_board_removed",
                target=f"fuel_board:{name}",
                summary=f"Fuel board {name!r} removed",
                old_value=removed.classification,
                new_value=None,
            )
        )

    for name in sorted(set(old_boards) & set(new_boards)):
        _diff_fuel_board_pair(name, old_boards[name], new_boards[name], findings)


def _diff_locales(
    old: LocalesBaseline,
    new: LocalesBaseline,
    findings: list[DriftFinding],
) -> None:
    old_locs = set(old.active_locales)
    new_locs = set(new.active_locales)
    for loc in sorted(new_locs - old_locs):
        findings.append(
            DriftFinding(
                severity="ACTION_REQUIRED",
                domain="locales",
                code="locale_added",
                target=f"locale/{loc}",
                summary=f"Active locale {loc!r} added",
                old_value=None,
                new_value=loc,
            )
        )
    for loc in sorted(old_locs - new_locs):
        findings.append(
            DriftFinding(
                severity="ACTION_REQUIRED",
                domain="locales",
                code="locale_removed",
                target=f"locale/{loc}",
                summary=f"Active locale {loc!r} removed",
                old_value=loc,
                new_value=None,
            )
        )

    old_tz = set(old.tz_keys)
    new_tz = set(new.tz_keys)
    for key in sorted(new_tz - old_tz):
        findings.append(
            DriftFinding(
                severity="ACTION_REQUIRED",
                domain="locales",
                code="tz_key_added",
                target=f"tz_key:{key}",
                summary=f"Timezone localization key {key!r} added",
                old_value=None,
                new_value=key,
            )
        )
    for key in sorted(old_tz - new_tz):
        findings.append(
            DriftFinding(
                severity="ACTION_REQUIRED",
                domain="locales",
                code="tz_key_removed",
                target=f"tz_key:{key}",
                summary=f"Timezone localization key {key!r} removed",
                old_value=key,
                new_value=None,
            )
        )

    old_fp = set(old.fp_keys)
    new_fp = set(new.fp_keys)
    for key in sorted(new_fp - old_fp):
        findings.append(
            DriftFinding(
                severity="ACTION_REQUIRED",
                domain="locales",
                code="fp_key_added",
                target=f"fp_key:{key}",
                summary=f"Fuel price localization key {key!r} added",
                old_value=None,
                new_value=key,
            )
        )
    for key in sorted(old_fp - new_fp):
        findings.append(
            DriftFinding(
                severity="ACTION_REQUIRED",
                domain="locales",
                code="fp_key_removed",
                target=f"fp_key:{key}",
                summary=f"Fuel price localization key {key!r} removed",
                old_value=key,
                new_value=None,
            )
        )


def _diff_dlc_archives(
    old: BaselineManifest,
    new: BaselineManifest,
    dlc_probes: Sequence[DlcArchiveProbe] | None,
    findings: list[DriftFinding],
) -> Literal["live_probes", "manifest_fallback"]:
    old_audit = old.dlc_country_audit
    new_audit = new.dlc_country_audit

    if dlc_probes is not None:
        probes_by_name = {probe.archive_name: probe for probe in dlc_probes}

        for archive_name in sorted(probes_by_name):
            probe = probes_by_name[archive_name]
            if probe.has_pipeline_payload:
                payload_summary = {
                    "country_paths": probe.country_paths,
                    "speed_limit_paths": probe.speed_limit_paths,
                    "fuel_board_paths": probe.fuel_board_paths,
                    "locale_paths": probe.locale_paths,
                }
                findings.append(
                    DriftFinding(
                        severity="BREAKING",
                        domain="dlc_archives",
                        code="dlc_pipeline_payload_detected",
                        target=f"dlc:{archive_name}",
                        summary=(
                            f"DLC archive {archive_name!r} ships pipeline-impacting payloads "
                            f"(countries={len(probe.country_paths)}, "
                            f"speed_limits={len(probe.speed_limit_paths)}, "
                            f"fuel_boards={len(probe.fuel_board_paths)}, "
                            f"locales={len(probe.locale_paths)})"
                        ),
                        old_value=_fmt_value(old_audit.get(archive_name)),
                        new_value=_fmt_value(payload_summary),
                    )
                )
            elif archive_name not in old_audit:
                findings.append(
                    DriftFinding(
                        severity="INFO",
                        domain="dlc_archives",
                        code="dlc_archive_added",
                        target=f"dlc:{archive_name}",
                        summary=(
                            f"Benign DLC archive {archive_name!r} added "
                            f"(traffic_paths={len(probe.traffic_paths)})"
                        ),
                        old_value=None,
                        new_value=str(probe.legacy_country_audit_count),
                    )
                )
            elif probe.legacy_country_audit_count != old_audit[archive_name]:
                findings.append(
                    DriftFinding(
                        severity="INFO",
                        domain="dlc_archives",
                        code="dlc_traffic_count_changed",
                        target=f"dlc:{archive_name}",
                        summary=(
                            f"Benign traffic-only DLC {archive_name!r} audit count changed "
                            f"from {old_audit[archive_name]} to {probe.legacy_country_audit_count}"
                        ),
                        old_value=str(old_audit[archive_name]),
                        new_value=str(probe.legacy_country_audit_count),
                    )
                )

        for archive_name in sorted(set(old_audit) - set(probes_by_name)):
            findings.append(
                DriftFinding(
                    severity="INFO",
                    domain="dlc_archives",
                    code="dlc_archive_removed",
                    target=f"dlc:{archive_name}",
                    summary=f"DLC archive {archive_name!r} removed",
                    old_value=str(old_audit[archive_name]),
                    new_value=None,
                )
            )
        return "live_probes"

    # Offline manifest fallback (no live game_dir probes)
    for archive_name in sorted(set(new_audit) - set(old_audit)):
        new_count = new_audit[archive_name]
        if new_count > 0:
            findings.append(
                DriftFinding(
                    severity="ACTION_REQUIRED",
                    domain="dlc_archives",
                    code="dlc_audit_added_nonzero",
                    target=f"dlc:{archive_name}",
                    summary=(
                        f"DLC archive {archive_name!r} added with {new_count} def/country* "
                        f"entries; re-run against --game-dir to inspect payloads"
                    ),
                    old_value=None,
                    new_value=str(new_count),
                )
            )
        else:
            findings.append(
                DriftFinding(
                    severity="INFO",
                    domain="dlc_archives",
                    code="dlc_archive_added",
                    target=f"dlc:{archive_name}",
                    summary=f"DLC archive {archive_name!r} added with 0 def/country* entries",
                    old_value=None,
                    new_value="0",
                )
            )

    for archive_name in sorted(set(old_audit) - set(new_audit)):
        findings.append(
            DriftFinding(
                severity="INFO",
                domain="dlc_archives",
                code="dlc_archive_removed",
                target=f"dlc:{archive_name}",
                summary=f"DLC archive {archive_name!r} removed",
                old_value=str(old_audit[archive_name]),
                new_value=None,
            )
        )

    for archive_name in sorted(set(old_audit) & set(new_audit)):
        old_count = old_audit[archive_name]
        new_count = new_audit[archive_name]
        if new_count > old_count:
            findings.append(
                DriftFinding(
                    severity="ACTION_REQUIRED",
                    domain="dlc_archives",
                    code="dlc_audit_count_increased",
                    target=f"dlc:{archive_name}",
                    summary=(
                        f"DLC archive {archive_name!r} def/country* audit count increased from "
                        f"{old_count} to {new_count}; re-run against --game-dir to inspect payloads"
                    ),
                    old_value=str(old_count),
                    new_value=str(new_count),
                )
            )
        elif new_count < old_count:
            findings.append(
                DriftFinding(
                    severity="INFO",
                    domain="dlc_archives",
                    code="dlc_audit_count_decreased",
                    target=f"dlc:{archive_name}",
                    summary=(
                        f"DLC archive {archive_name!r} def/country* audit count decreased "
                        f"from {old_count} to {new_count}"
                    ),
                    old_value=str(old_count),
                    new_value=str(new_count),
                )
            )

    return "manifest_fallback"


def diff_baseline_bundles(
    old: BaselineBundle,
    new: BaselineBundle,
    *,
    dlc_probes: Sequence[DlcArchiveProbe] | None = None,
) -> BaselineDiffReport:
    """Compare two clean-room baseline bundles across all 6 ETS2 archive domains."""
    findings: list[DriftFinding] = []

    major_minor_changed = _diff_version(old.manifest, new.manifest, findings)
    changed_country_slugs = _diff_countries(old.countries, new.countries, findings)
    _diff_speed_limits(old.speed_limits, new.speed_limits, changed_country_slugs, findings)
    _diff_fuel_boards(old.fuel_boards, new.fuel_boards, findings)
    _diff_locales(old.locales, new.locales, findings)
    dlc_probe_mode = _diff_dlc_archives(old.manifest, new.manifest, dlc_probes, findings)

    findings.sort(key=lambda f: (_SEVERITY_RANK[f.severity], f.domain, f.target, f.code, f.summary))

    counts_by_domain: dict[DriftDomain, int] = {domain: 0 for domain in _DOMAIN_ORDER}
    breaking_count = 0
    action_required_count = 0
    info_count = 0
    for finding in findings:
        counts_by_domain[finding.domain] += 1
        if finding.severity == "BREAKING":
            breaking_count += 1
        elif finding.severity == "ACTION_REQUIRED":
            action_required_count += 1
        else:
            info_count += 1

    summary = BaselineDiffSummary(
        total_findings=len(findings),
        breaking_count=breaking_count,
        action_required_count=action_required_count,
        info_count=info_count,
        counts_by_domain=counts_by_domain,
    )

    return BaselineDiffReport(
        old_game_version=old.manifest.game_version,
        new_game_version=new.manifest.game_version,
        old_application=old.manifest.application,
        new_application=new.manifest.application,
        major_minor_changed=major_minor_changed,
        dlc_probe_mode=dlc_probe_mode,
        summary=summary,
        findings=findings,
    )


def _escape_md_cell(value: str | None) -> str:
    if value is None:
        return "-"
    normalized = value.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
    return normalized.replace("|", r"\|")


def render_baseline_diff_markdown(
    report: BaselineDiffReport,
    *,
    extra_sections: Sequence[tuple[str, str]] | None = None,
) -> str:
    """Render a deterministic LF-only Markdown drift report with escaped table cells."""
    app_display = (
        report.old_application
        if report.old_application == report.new_application
        else f"{report.old_application} -> {report.new_application}"
    )
    lines: list[str] = [
        "# ETS2 Baseline Drift Report",
        "",
        f"- **Old Version:** `{_escape_md_cell(report.old_game_version)}`",
        f"- **New Version:** `{_escape_md_cell(report.new_game_version)}`",
        f"- **Application:** `{_escape_md_cell(app_display)}`",
        f"- **Major.Minor Changed:** `{str(report.major_minor_changed).lower()}`",
        f"- **DLC Probe Mode:** `{report.dlc_probe_mode}`",
        (
            f"- **Findings:** `{report.summary.total_findings}` total "
            f"(`{report.summary.breaking_count}` BREAKING, "
            f"`{report.summary.action_required_count}` ACTION_REQUIRED, "
            f"`{report.summary.info_count}` INFO)"
        ),
        "",
        "## Domain Summary",
        "",
        "| Domain | Findings |",
        "|--------|---------:|",
    ]
    for domain in _DOMAIN_ORDER:
        lines.append(f"| `{domain}` | {report.summary.counts_by_domain[domain]} |")

    lines.extend(["", "## Findings", ""])
    if not report.findings:
        lines.append("No drift detected.")
    else:
        lines.extend(
            [
                "| Severity | Domain | Code | Target | Summary | Old | New |",
                "|----------|--------|------|--------|---------|-----|-----|",
            ]
        )
        for finding in report.findings:
            lines.append(
                f"| `{finding.severity}` "
                f"| `{finding.domain}` "
                f"| `{_escape_md_cell(finding.code)}` "
                f"| `{_escape_md_cell(finding.target)}` "
                f"| {_escape_md_cell(finding.summary)} "
                f"| {_escape_md_cell(finding.old_value)} "
                f"| {_escape_md_cell(finding.new_value)} |"
            )

    for heading, body in extra_sections or ():
        clean_heading = heading.replace("\r\n", "\n").replace("\r", "\n").strip()
        clean_body = body.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
        lines.extend(["", f"## {clean_heading}", "", clean_body])

    return "\n".join(lines).rstrip("\n") + "\n"
