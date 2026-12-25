"""CLI commands for clean-room ETS2 baseline extraction, drift detection, and atomic refresh."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Final, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ets2_realism.baseline import (
    BaselineBundle,
    BaselineDiffReport,
    BaselineRefreshResult,
    DlcArchiveProbe,
    diff_baseline_bundles,
    extract_baseline,
    load_baseline_bundle,
    probe_dlc_archives,
    refresh_baseline_bundle,
    render_baseline_diff_markdown,
    resolve_refresh_out_dir,
    verify_baseline_bundle,
    write_baseline_bundle,
)
from ets2_realism.cli._common import (
    _make_help_handler,
    _SubparsersRegistrar,
    _write_bytes_atomic,
    add_baseline_dir_arg,
    add_json_arg,
)
from ets2_realism.normalize import classify_fuel_board
from ets2_realism.package import build_core_edition
from ets2_realism.paths import (
    DEFAULT_BASELINE_REL,
    DEFAULT_ICONS_REL,
    DEFAULT_LAWS_REL,
    DEFAULT_MAPPINGS_REL,
    DEFAULT_PRICES_LOCK_REL,
)
from ets2_realism.registry import CountryMappingRegistry, Season
from ets2_realism.validate import (
    EXPECTED_CORE_COUNTRY_SLUGS,
    validate_local_zip,
    validate_workshop_package,
)
from ets2_realism.vfs import ProtectedPayloadError, UnsupportedCompressionError

MIGRATION_CHECKLIST_FILES: Final[tuple[str, ...]] = (
    "src/ets2_realism/paths.py (DEFAULT_BASELINE_REL)",
    "pyproject.toml ([tool.hatch.build.targets.wheel.force-include])",
    "data/mappings/ets2_countries.json (baseline_game_version and core country entries)",
    "src/ets2_realism/validate/_contents.py (EXPECTED_CORE_COUNTRY_SLUGS)",
    "tests/test_wheel_packaging.py (bundled baseline path and file-count assertions)",
)

ReadinessCheckArea = Literal["mappings", "laws", "totems", "paths", "validate_slugs"]

_AREA_ORDER: Final[tuple[ReadinessCheckArea, ...]] = (
    "mappings",
    "laws",
    "totems",
    "paths",
    "validate_slugs",
)
_AREA_RANK: Final[dict[ReadinessCheckArea, int]] = {
    area: idx for idx, area in enumerate(_AREA_ORDER)
}
_MAJOR_MINOR_RE: Final[re.Pattern[str]] = re.compile(r"(\d+)\.(\d+)")
_CORE_SEASONS: Final[tuple[Season, ...]] = ("summer", "winter")


class ReadinessIssue(BaseModel):
    """Single deterministic downstream readiness finding from ``--check-registry``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    area: ReadinessCheckArea
    code: str = Field(min_length=1)
    target: str = Field(min_length=1)
    detail: str = Field(min_length=1)


class RegistryReadinessReport(BaseModel):
    """Deterministic 5-point downstream readiness report against a candidate baseline bundle."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    candidate_game_version: str
    checked_areas: list[ReadinessCheckArea]
    issue_count: int = Field(ge=0)
    issues: list[ReadinessIssue] = Field(default_factory=list)
    migration_checklist: list[str] = Field(default_factory=list)

    @property
    def ok(self) -> bool:
        """Return True iff zero readiness issues were detected."""
        return self.issue_count == 0


def _extract_major_minor(text: str) -> tuple[int, int] | None:
    match = _MAJOR_MINOR_RE.search(text)
    if match is None:
        return None
    return (int(match.group(1)), int(match.group(2)))


def _escape_md_cell(value: str) -> str:
    normalized = value.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
    return normalized.replace("|", r"\|")


def _sanitize_host_paths(text: str, replacements: Sequence[tuple[Path, str]]) -> str:
    pairs: set[tuple[str, str]] = set()
    for path_obj, placeholder in replacements:
        resolved = path_obj.resolve()
        for variant in (str(path_obj), path_obj.as_posix(), str(resolved), resolved.as_posix()):
            if variant:
                pairs.add((variant, placeholder))
    sanitized = text
    for variant, placeholder in sorted(pairs, key=lambda item: (-len(item[0]), item[0], item[1])):
        sanitized = sanitized.replace(variant, placeholder)
    return sanitized


def _run_registry_readiness_check(
    candidate: BaselineBundle,
    *,
    candidate_baseline_dir: Path | None = None,
    major_minor_changed: bool = False,
) -> RegistryReadinessReport:
    """Run all 5 deterministic readiness checks against ``candidate``."""
    import ets2_realism.cli as cli_pkg

    resolved_mappings = cli_pkg.resolve_bundled_path(DEFAULT_MAPPINGS_REL)
    resolved_laws = cli_pkg.resolve_bundled_path(DEFAULT_LAWS_REL)

    checked_areas: list[ReadinessCheckArea] = list(_AREA_ORDER)
    issues: list[ReadinessIssue] = []

    # 1. data/mappings/ets2_countries.json version/slug/country_id/iso3 parity
    mappings = CountryMappingRegistry.model_validate_json(resolved_mappings.read_text("utf-8"))
    if mappings.baseline_game_version != candidate.manifest.game_version:
        issues.append(
            ReadinessIssue(
                area="mappings",
                code="MAPPINGS_VERSION_MISMATCH",
                target="data/mappings/ets2_countries.json",
                detail=(
                    f"baseline_game_version {mappings.baseline_game_version!r} != "
                    f"candidate {candidate.manifest.game_version!r}"
                ),
            )
        )

    map_by_slug = {entry.ets2_slug: entry for entry in mappings.countries}
    cand_by_slug = {country.slug: country for country in candidate.countries.countries}

    for slug in sorted(cand_by_slug):
        cand_country = cand_by_slug[slug]
        entry = map_by_slug.get(slug)
        if entry is None:
            issues.append(
                ReadinessIssue(
                    area="mappings",
                    code="MAPPINGS_MISSING_COUNTRY",
                    target=f"country:{slug}",
                    detail=(
                        f"Candidate country {slug!r} (country_id={cand_country.country_id}, "
                        f"iso3={cand_country.iso_country_code!r}) is missing from "
                        "data/mappings/ets2_countries.json"
                    ),
                )
            )
            continue

        if not entry.vanilla_1_62:
            issues.append(
                ReadinessIssue(
                    area="mappings",
                    code="MAPPINGS_NEW_DLC_COUNTRY",
                    target=f"country:{slug}",
                    detail=(
                        f"Candidate country {slug!r} ({entry.iso2}) has vanilla_1_62=False in "
                        f"data/mappings/ets2_countries.json "
                        f"(candidate country_id={cand_country.country_id})"
                    ),
                )
            )
        if entry.country_id != cand_country.country_id:
            issues.append(
                ReadinessIssue(
                    area="mappings",
                    code="MAPPINGS_COUNTRY_ID_MISMATCH",
                    target=f"country:{slug}",
                    detail=(
                        f"Mapping country_id {entry.country_id!r} != "
                        f"candidate {cand_country.country_id!r}"
                    ),
                )
            )
        if entry.iso3 != cand_country.iso_country_code:
            issues.append(
                ReadinessIssue(
                    area="mappings",
                    code="MAPPINGS_ISO3_MISMATCH",
                    target=f"country:{slug}",
                    detail=(
                        f"Mapping iso3 {entry.iso3!r} != "
                        f"candidate {cand_country.iso_country_code!r}"
                    ),
                )
            )

    for slug in sorted(
        entry.ets2_slug
        for entry in mappings.countries
        if entry.vanilla_1_62 and entry.ets2_slug not in cand_by_slug
    ):
        issues.append(
            ReadinessIssue(
                area="mappings",
                code="MAPPINGS_REMOVED_CORE_COUNTRY",
                target=f"country:{slug}",
                detail=(
                    f"Core mapped country {slug!r} (vanilla_1_62=True) is absent from candidate"
                ),
            )
        )

    # 2. data/laws/countries/ missing files + cli_pkg.validate_law_registry()
    for slug in sorted(cand_by_slug):
        entry = map_by_slug.get(slug)
        if entry is None:
            continue
        law_file = resolved_laws / "countries" / f"{entry.iso2.lower()}.json"
        if not law_file.is_file():
            issues.append(
                ReadinessIssue(
                    area="laws",
                    code="LAWS_MISSING_FILE",
                    target=f"data/laws/countries/{entry.iso2.lower()}.json",
                    detail=(f"Missing law JSON file for candidate country {slug!r} ({entry.iso2})"),
                )
            )

    if candidate_baseline_dir is not None:
        raw_registry_issues = cli_pkg.validate_law_registry(
            resolved_laws,
            resolved_mappings,
            candidate_baseline_dir,
        )
        path_replacements: list[tuple[Path, str]] = [
            (candidate_baseline_dir, "<candidate-baseline>"),
            (resolved_laws, "data/laws"),
            (resolved_mappings, "data/mappings/ets2_countries.json"),
            (resolved_mappings.parent, "data/mappings"),
        ]
    else:
        with tempfile.TemporaryDirectory(prefix="ets2r-check-registry-") as tmp_str:
            tmp_dir = Path(tmp_str)
            write_baseline_bundle(candidate, tmp_dir)
            raw_registry_issues = cli_pkg.validate_law_registry(
                resolved_laws,
                resolved_mappings,
                tmp_dir,
            )
            path_replacements = [
                (tmp_dir, "<candidate-baseline>"),
                (resolved_laws, "data/laws"),
                (resolved_mappings, "data/mappings/ets2_countries.json"),
                (resolved_mappings.parent, "data/mappings"),
            ]

    for reg_issue in sorted(raw_registry_issues):
        sanitized_detail = _sanitize_host_paths(reg_issue, path_replacements)
        issues.append(
            ReadinessIssue(
                area="laws",
                code="LAWS_REGISTRY_VALIDATION",
                target="data/laws",
                detail=sanitized_detail,
            )
        )

    # 3. Exhaustive per-board normalize.totem_catalog.classify_fuel_board()
    excluded_set = set(candidate.fuel_boards.excluded_fuel_keyword_boards)
    for board in sorted(candidate.fuel_boards.boards, key=lambda b: b.board_name):
        if board.board_name in excluded_set:
            issues.append(
                ReadinessIssue(
                    area="totems",
                    code="TOTEM_EXCLUDED_OVERLAP",
                    target=f"fuel_board:{board.board_name}",
                    detail=(
                        f"Board {board.board_name!r} appears in both single-text boards and "
                        "excluded_fuel_keyword_boards"
                    ),
                )
            )
        try:
            classify_fuel_board(board)
        except ValueError as exc:
            err_text = str(exc)
            code = (
                "TOTEM_SPACER_ANOMALY" if "spacer" in err_text.lower() else "TOTEM_UNMAPPED_BOARD"
            )
            issues.append(
                ReadinessIssue(
                    area="totems",
                    code=code,
                    target=f"fuel_board:{board.board_name}",
                    detail=err_text,
                )
            )

    # 4. paths.DEFAULT_BASELINE_REL major.minor parity + 5-file migration checklist
    rel_mm = _extract_major_minor(DEFAULT_BASELINE_REL)
    cand_mm = _extract_major_minor(candidate.manifest.game_version)
    paths_mm_mismatch = rel_mm is None or cand_mm is None or rel_mm != cand_mm
    if paths_mm_mismatch:
        issues.append(
            ReadinessIssue(
                area="paths",
                code="PATHS_BASELINE_REL_DRIFT",
                target="src/ets2_realism/paths.py",
                detail=(
                    f"DEFAULT_BASELINE_REL ({DEFAULT_BASELINE_REL!r}) major.minor differs from "
                    f"candidate game_version {candidate.manifest.game_version!r}"
                ),
            )
        )
    migration_checklist: list[str] = (
        list(MIGRATION_CHECKLIST_FILES) if (paths_mm_mismatch or major_minor_changed) else []
    )

    # 5. validate.EXPECTED_CORE_COUNTRY_SLUGS parity
    expected_slugs = set(EXPECTED_CORE_COUNTRY_SLUGS)
    candidate_slugs = set(cand_by_slug)
    for slug in sorted(candidate_slugs - expected_slugs):
        issues.append(
            ReadinessIssue(
                area="validate_slugs",
                code="VALIDATE_MISSING_CORE_SLUG",
                target=f"country:{slug}",
                detail=(
                    f"Candidate country slug {slug!r} is missing from "
                    "validate.EXPECTED_CORE_COUNTRY_SLUGS"
                ),
            )
        )
    for slug in sorted(expected_slugs - candidate_slugs):
        issues.append(
            ReadinessIssue(
                area="validate_slugs",
                code="VALIDATE_EXTRA_CORE_SLUG",
                target=f"country:{slug}",
                detail=(
                    f"validate.EXPECTED_CORE_COUNTRY_SLUGS entry {slug!r} is absent from candidate"
                ),
            )
        )

    issues.sort(key=lambda item: (_AREA_RANK[item.area], item.code, item.target, item.detail))

    return RegistryReadinessReport(
        candidate_game_version=candidate.manifest.game_version,
        checked_areas=checked_areas,
        issue_count=len(issues),
        issues=issues,
        migration_checklist=migration_checklist,
    )


def _render_readiness_markdown_sections(
    readiness: RegistryReadinessReport,
) -> list[tuple[str, str]]:
    """Render deterministic LF-only extra Markdown sections for ``RegistryReadinessReport``."""
    sections: list[tuple[str, str]] = []
    areas_text = ", ".join(f"`{area}`" for area in readiness.checked_areas)
    if readiness.ok:
        ver_md = _escape_md_cell(readiness.candidate_game_version)
        readiness_body = f"All 5 readiness checks passed for `{ver_md}` ({areas_text})."
    else:
        rows: list[str] = [
            (
                f"- **Candidate Version:** `{_escape_md_cell(readiness.candidate_game_version)}`"
                f" | **Issues:** `{readiness.issue_count}`"
            ),
            f"- **Checked Areas:** {areas_text}",
            "",
            "| Area | Code | Target | Detail |",
            "|------|------|--------|--------|",
        ]
        for issue in readiness.issues:
            rows.append(
                f"| `{issue.area}` "
                f"| `{_escape_md_cell(issue.code)}` "
                f"| `{_escape_md_cell(issue.target)}` "
                f"| {_escape_md_cell(issue.detail)} |"
            )
        readiness_body = "\n".join(rows)
    sections.append(("Registry Readiness", readiness_body))

    if readiness.migration_checklist:
        checklist_body = "\n".join(
            f"- `{_escape_md_cell(item)}`" for item in readiness.migration_checklist
        )
        sections.append(("5-File Major.Minor Migration Checklist", checklist_body))

    return sections


def _run_verify_build_smoke(staged_baseline_dir: Path) -> None:
    """Compile Summer + Winter Core editions and validate both Workshop and ZIP before commit."""
    import ets2_realism.cli as cli_pkg

    resolved_laws = cli_pkg.resolve_bundled_path(DEFAULT_LAWS_REL)
    resolved_mappings = cli_pkg.resolve_bundled_path(DEFAULT_MAPPINGS_REL)
    resolved_icons = cli_pkg.resolve_bundled_path(DEFAULT_ICONS_REL)
    resolved_prices_lock = cli_pkg.resolve_bundled_path(DEFAULT_PRICES_LOCK_REL)

    with tempfile.TemporaryDirectory(prefix="ets2r-verify-build-") as tmp_str:
        build_out = Path(tmp_str)
        for edition in _CORE_SEASONS:
            try:
                built = build_core_edition(
                    edition,
                    build_out,
                    laws_dir=resolved_laws,
                    mappings_path=resolved_mappings,
                    baseline_dir=staged_baseline_dir,
                    icons_dir=resolved_icons,
                    prices_lock_path=resolved_prices_lock,
                )
            except (OSError, ValueError, ValidationError) as exc:
                raise ValueError(
                    f"--verify-build failed compiling {edition} edition: {exc}"
                ) from exc

            workshop_report = validate_workshop_package(
                built.workshop_dir,
                baseline_dir=staged_baseline_dir,
                profile="core",
            )
            if not workshop_report.ok:
                sample = "; ".join(
                    f"{issue.code}: {issue.detail}" for issue in workshop_report.issues[:5]
                )
                raise ValueError(
                    f"--verify-build workshop validation failed for {edition} "
                    f"({len(workshop_report.issues)} issue(s)): {sample}"
                )

            local_report = validate_local_zip(
                built.local_zip_path,
                baseline_dir=staged_baseline_dir,
                profile="core",
            )
            if not local_report.ok:
                sample = "; ".join(
                    f"{issue.code}: {issue.detail}" for issue in local_report.issues[:5]
                )
                raise ValueError(
                    f"--verify-build local zip validation failed for {edition} "
                    f"({len(local_report.issues)} issue(s)): {sample}"
                )


def _print_readiness_summary(readiness: RegistryReadinessReport) -> None:
    if readiness.ok:
        print(f"Registry Readiness: PASSED (0 issues across {len(readiness.checked_areas)} areas).")
    else:
        print(f"Registry Readiness: {readiness.issue_count} issue(s):")
        for issue in readiness.issues:
            print(f"  [{issue.area}] {issue.code} {issue.target}: {issue.detail}")

    if readiness.migration_checklist:
        print("5-File Major.Minor Migration Checklist:")
        for item in readiness.migration_checklist:
            print(f"  - {item}")


def _print_diff_summary(
    diff_report: BaselineDiffReport,
    readiness: RegistryReadinessReport | None,
) -> None:
    s = diff_report.summary
    print(
        f"Baseline diff ({diff_report.old_game_version} -> {diff_report.new_game_version}, "
        f"dlc_probe_mode={diff_report.dlc_probe_mode}): "
        f"total={s.total_findings} "
        f"(BREAKING={s.breaking_count}, ACTION_REQUIRED={s.action_required_count}, "
        f"INFO={s.info_count})"
    )
    for finding in diff_report.findings:
        print(
            f"  [{finding.severity}] {finding.domain} {finding.target} "
            f"({finding.code}): {finding.summary}"
        )

    if readiness is not None:
        _print_readiness_summary(readiness)
    elif diff_report.major_minor_changed:
        print("5-File Major.Minor Migration Checklist:")
        for item in MIGRATION_CHECKLIST_FILES:
            print(f"  - {item}")


def _print_refresh_summary(
    result: BaselineRefreshResult,
    readiness: RegistryReadinessReport,
) -> None:
    old_ver = result.old_game_version if result.old_game_version is not None else "new"
    print(
        f"Baseline refresh ({result.status}): {old_ver} -> {result.new_game_version} "
        f"({result.out_dir}) [wrote_files={result.wrote_files}, "
        f"verified_build={result.verified_build}]"
    )
    if result.diff_report is not None and result.diff_report.findings:
        s = result.diff_report.summary
        print(
            f"Drift summary: total={s.total_findings} "
            f"(BREAKING={s.breaking_count}, ACTION_REQUIRED={s.action_required_count}, "
            f"INFO={s.info_count})"
        )
        for finding in result.diff_report.findings:
            if finding.severity in {"BREAKING", "ACTION_REQUIRED"}:
                print(
                    f"  [{finding.severity}] {finding.domain} {finding.target} "
                    f"({finding.code}): {finding.summary}"
                )
    _print_readiness_summary(readiness)


def _handle_baseline_extract(args: argparse.Namespace) -> int:
    game_dir = cast(Path | None, args.game_dir)
    out_dir = cast(Path, args.out_dir)
    raw_cache_dir = cast(Path | None, args.raw_cache_dir)
    check_only = cast(bool, args.check)

    if raw_cache_dir is not None:
        resolved_out = out_dir.resolve()
        resolved_raw = raw_cache_dir.resolve()
        if (
            resolved_raw == resolved_out
            or resolved_raw.is_relative_to(resolved_out)
            or resolved_out.is_relative_to(resolved_raw)
        ):
            print(
                "error: --raw-cache-dir must not overlap --out-dir",
                file=sys.stderr,
            )
            return 1

    try:
        bundle = extract_baseline(
            game_dir,
            raw_cache_dir=None if check_only else raw_cache_dir,
        )
        m = bundle.manifest
        if check_only:
            issues = verify_baseline_bundle(bundle, out_dir)
            if issues:
                for issue in issues:
                    print(f"mismatch: {issue}", file=sys.stderr)
                return 1
            print(
                f"Baseline check passed ({m.application} {m.game_version}): "
                f"{m.country_count} countries, {m.speed_limit_count} speed limits, "
                f"{m.fuel_board_count} fuel boards ({m.active_fp_board_count} active fp), "
                f"{m.locale_count} locales, {m.tz_key_count} tz keys, {m.fp_key_count} fp keys."
            )
            return 0

        written = write_baseline_bundle(bundle, out_dir)
    except (
        OSError,
        ValueError,
        ProtectedPayloadError,
        UnsupportedCompressionError,
    ) as exc:
        print(f"error: baseline extraction failed: {exc}", file=sys.stderr)
        return 1

    print(
        f"Extracted baseline ({m.application} {m.game_version}) -> {out_dir} "
        f"[{len(written)} JSON files]: {m.country_count} countries, "
        f"{m.speed_limit_count} speed limits, {m.fuel_board_count} fuel boards "
        f"({m.active_fp_board_count} active fp, {m.placeholder_or_blank_board_count} "
        f"placeholder/blank), {m.locale_count} locales, {m.tz_key_count} tz keys, "
        f"{m.fp_key_count} fp keys."
    )
    return 0


def _handle_baseline_diff(args: argparse.Namespace) -> int:
    game_dir = cast(Path | None, args.game_dir)
    candidate_baseline_dir = cast(Path | None, args.candidate_baseline_dir)
    baseline_dir = cast(Path | None, args.baseline_dir)
    check_registry = cast(bool, args.check_registry)
    as_json = cast(bool, args.json)
    markdown_path = cast(Path | None, args.markdown)
    fail_on_drift = cast(bool, args.fail_on_drift)

    if game_dir is not None and candidate_baseline_dir is not None:
        print(
            "error: --game-dir and --candidate-baseline-dir are mutually exclusive",
            file=sys.stderr,
        )
        return 1

    try:
        import ets2_realism.cli as cli_pkg

        resolved_baseline_dir = cli_pkg.resolve_bundled_path(
            DEFAULT_BASELINE_REL,
            explicit=baseline_dir,
        )
        old_bundle = load_baseline_bundle(resolved_baseline_dir)

        dlc_probes: list[DlcArchiveProbe] | None
        if candidate_baseline_dir is not None:
            candidate_bundle = load_baseline_bundle(candidate_baseline_dir)
            dlc_probes = None
        else:
            candidate_bundle = extract_baseline(game_dir)
            dlc_probes = probe_dlc_archives(game_dir)

        diff_report = diff_baseline_bundles(
            old_bundle,
            candidate_bundle,
            dlc_probes=dlc_probes,
        )

        readiness: RegistryReadinessReport | None = None
        if check_registry:
            readiness = _run_registry_readiness_check(
                candidate_bundle,
                candidate_baseline_dir=candidate_baseline_dir,
                major_minor_changed=diff_report.major_minor_changed,
            )

        if markdown_path is not None:
            extra_sections: list[tuple[str, str]] = []
            if readiness is not None:
                extra_sections.extend(_render_readiness_markdown_sections(readiness))
            elif diff_report.major_minor_changed:
                checklist_body = "\n".join(
                    f"- `{_escape_md_cell(item)}`" for item in MIGRATION_CHECKLIST_FILES
                )
                extra_sections.append(("5-File Major.Minor Migration Checklist", checklist_body))
            md_text = render_baseline_diff_markdown(
                diff_report,
                extra_sections=extra_sections or None,
            )
            _write_bytes_atomic(markdown_path, md_text.encode("utf-8"))
    except (
        OSError,
        ValueError,
        ValidationError,
        ProtectedPayloadError,
        UnsupportedCompressionError,
    ) as exc:
        print(f"error: baseline diff failed: {exc}", file=sys.stderr)
        return 1

    if as_json:
        payload: dict[str, object] = {
            **diff_report.model_dump(mode="json"),
            "readiness": readiness.model_dump(mode="json") if readiness is not None else None,
        }
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        _print_diff_summary(diff_report, readiness)

    has_readiness_issues = readiness is not None and not readiness.ok
    if fail_on_drift and (diff_report.has_actionable_drift or has_readiness_issues):
        return 2
    return 0


def _handle_baseline_refresh(args: argparse.Namespace) -> int:
    game_dir = cast(Path | None, args.game_dir)
    out_dir = cast(Path | None, args.out_dir)
    dry_run = cast(bool, args.dry_run)
    verify_build = cast(bool, args.verify_build)
    as_json = cast(bool, args.json)

    try:
        resolved_out_dir = resolve_refresh_out_dir(out_dir)
        candidate_bundle = extract_baseline(game_dir)
        dlc_probes = probe_dlc_archives(game_dir)
        result = refresh_baseline_bundle(
            game_dir,
            out_dir=resolved_out_dir,
            dry_run=dry_run,
            verify_build_fn=_run_verify_build_smoke if verify_build else None,
            candidate_bundle=candidate_bundle,
            dlc_probes=dlc_probes,
        )
        readiness_dir = (
            resolved_out_dir
            if (not dry_run and result.status in {"updated", "bootstrapped", "noop"})
            else None
        )
        readiness = _run_registry_readiness_check(
            candidate_bundle,
            candidate_baseline_dir=readiness_dir,
            major_minor_changed=result.major_minor_changed,
        )
    except (
        OSError,
        ValueError,
        ValidationError,
        ProtectedPayloadError,
        UnsupportedCompressionError,
    ) as exc:
        print(f"error: baseline refresh failed: {exc}", file=sys.stderr)
        return 1

    if as_json:
        payload: dict[str, object] = {
            **result.model_dump(mode="json"),
            "major_minor_changed": result.major_minor_changed,
            "migration_checklist": readiness.migration_checklist,
            "readiness": readiness.model_dump(mode="json"),
        }
        print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        _print_refresh_summary(result, readiness)
    return 0


def register_baseline_parser(subparsers: _SubparsersRegistrar) -> None:
    """Register the ``baseline`` subcommand group."""
    baseline_parser = subparsers.add_parser(
        "baseline",
        help="Extract, diff, verify, and atomically refresh clean-room ETS2 baseline JSON schemas.",
    )
    baseline_parser.set_defaults(handler=_make_help_handler(baseline_parser))
    baseline_subparsers = baseline_parser.add_subparsers(
        dest="baseline_command",
        metavar="SUBCOMMAND",
    )

    baseline_extract = baseline_subparsers.add_parser(
        "extract",
        help="Extract clean-room ETS2 baseline JSONs from game archives.",
    )
    baseline_extract.add_argument(
        "--game-dir",
        type=Path,
        default=None,
        help="ETS2 install directory (overrides ETS2_GAME_DIR and default Steam path).",
    )
    baseline_extract.add_argument(
        "--out-dir",
        type=Path,
        default=Path("data/baselines/ets2_1.62_def"),
        help="Target directory for clean-room baseline JSON files.",
    )
    baseline_extract.add_argument(
        "--raw-cache-dir",
        type=Path,
        default=None,
        help="Optional external directory to dump raw .sii/.sui files for local testing.",
    )
    baseline_extract.add_argument(
        "--check",
        action="store_true",
        help="Verify existing baseline JSONs match extraction with zero byte diff.",
    )
    baseline_extract.set_defaults(handler=_handle_baseline_extract)

    baseline_diff = baseline_subparsers.add_parser(
        "diff",
        help="Detect 6-domain ETS2 game-patch drift and optional downstream registry readiness.",
    )
    baseline_diff.add_argument(
        "--game-dir",
        type=Path,
        default=None,
        help=(
            "ETS2 install directory to diff against --baseline-dir "
            "(mutually exclusive with --candidate-baseline-dir)."
        ),
    )
    baseline_diff.add_argument(
        "--candidate-baseline-dir",
        type=Path,
        default=None,
        help=(
            "Offline candidate baseline JSON directory to compare against --baseline-dir "
            "(mutually exclusive with --game-dir)."
        ),
    )
    add_baseline_dir_arg(baseline_diff)
    baseline_diff.add_argument(
        "--check-registry",
        action="store_true",
        help=(
            "Run the deterministic 5-point downstream readiness checklist "
            "(mappings, laws, totems, paths, validate_slugs)."
        ),
    )
    add_json_arg(
        baseline_diff,
        "Print BaselineDiffReport (and optional readiness report) as deterministic sorted JSON.",
    )
    baseline_diff.add_argument(
        "--markdown",
        type=Path,
        default=None,
        metavar="PATH",
        help="Atomically write a deterministic UTF-8 LF Markdown drift report to PATH.",
    )
    baseline_diff.add_argument(
        "--fail-on-drift",
        action="store_true",
        help=(
            "Return exit code 2 if BREAKING, ACTION_REQUIRED, or enabled --check-registry "
            "issues exist (INFO-only drift still exits 0)."
        ),
    )
    baseline_diff.set_defaults(handler=_handle_baseline_diff)

    baseline_refresh = baseline_subparsers.add_parser(
        "refresh",
        help="Atomically refresh clean-room ETS2 baseline JSONs via sibling staging.",
    )
    baseline_refresh.add_argument(
        "--game-dir",
        type=Path,
        default=None,
        help="ETS2 install directory (overrides ETS2_GAME_DIR and default Steam path).",
    )
    baseline_refresh.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help=(
            "Target directory for refreshed baseline JSONs "
            "(defaults to <repo-root>/data/baselines/ets2_1.62_def; fails outside a checkout)."
        ),
    )
    baseline_refresh.add_argument(
        "--dry-run",
        action="store_true",
        help="Extract, diff, and run readiness checks without modifying --out-dir on disk.",
    )
    baseline_refresh.add_argument(
        "--verify-build",
        action="store_true",
        help=(
            "Compile Summer + Winter Core editions and run Offline SCS Workshop Validator "
            "against the staged candidate baseline before committing."
        ),
    )
    add_json_arg(
        baseline_refresh,
        "Print BaselineRefreshResult and automatic readiness checklist as deterministic JSON.",
    )
    baseline_refresh.set_defaults(handler=_handle_baseline_refresh)


__all__ = [
    "MIGRATION_CHECKLIST_FILES",
    "ReadinessCheckArea",
    "ReadinessIssue",
    "RegistryReadinessReport",
    "register_baseline_parser",
]
