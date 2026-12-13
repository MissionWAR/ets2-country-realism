"""Guarded Windows-safe sibling-staged atomic ETS2 baseline refresh engine."""

from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from ets2_realism.baseline.diff import (
    BaselineDiffReport,
    diff_baseline_bundles,
    load_baseline_bundle,
)
from ets2_realism.baseline.extractor import (
    DlcArchiveProbe,
    assert_safe_baseline_out_dir,
    extract_baseline,
    probe_dlc_archives,
    verify_baseline_bundle,
    write_baseline_bundle,
)
from ets2_realism.baseline.models import BaselineBundle
from ets2_realism.paths import DEFAULT_BASELINE_REL, find_repo_root

PAYLOAD_FILENAMES: Final[tuple[str, ...]] = (
    "countries.json",
    "speed_limits.json",
    "fuel_boards.json",
    "locales.json",
)
STAGING_DIR_PREFIX: Final[str] = ".ets2r-baseline-stage-"

RefreshStatus = Literal["noop", "dry_run", "updated", "bootstrapped"]

__all__ = [
    "PAYLOAD_FILENAMES",
    "STAGING_DIR_PREFIX",
    "BaselineRefreshResult",
    "RefreshStatus",
    "refresh_baseline_bundle",
    "resolve_refresh_out_dir",
]


class BaselineRefreshResult(BaseModel):
    """Structured result emitted by ``refresh_baseline_bundle()``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    status: RefreshStatus
    out_dir: str
    dry_run: bool
    wrote_files: bool
    files_written: list[str] = Field(default_factory=list)
    verified_build: bool = False
    old_game_version: str | None = None
    new_game_version: str
    diff_report: BaselineDiffReport | None = None

    @property
    def major_minor_changed(self) -> bool:
        """Return True iff an existing baseline changed ``major.minor`` game version."""
        return self.diff_report.major_minor_changed if self.diff_report is not None else False


def resolve_refresh_out_dir(out_dir: Path | str | None = None) -> Path:
    """Resolve and validate the clean-room target directory for baseline refresh."""
    if out_dir is None:
        repo_root = find_repo_root()
        if repo_root is None:
            raise ValueError(
                "Cannot resolve default baseline refresh target outside an "
                "ets2-country-realism checkout; pass an explicit --out-dir outside site-packages."
            )
        target = repo_root / DEFAULT_BASELINE_REL
    else:
        target = Path(out_dir)
    resolved = assert_safe_baseline_out_dir(target)
    if resolved.exists() and not resolved.is_dir():
        raise ValueError(f"Baseline output target exists and is not a directory: {resolved}")
    return resolved


def refresh_baseline_bundle(
    game_dir: Path | str | None = None,
    *,
    out_dir: Path | str | None = None,
    dry_run: bool = False,
    verify_build_fn: Callable[[Path], None] | None = None,
    candidate_bundle: BaselineBundle | None = None,
    dlc_probes: Sequence[DlcArchiveProbe] | None = None,
) -> BaselineRefreshResult:
    """Atomically refresh a clean-room baseline directory via sibling staging and ``os.replace``."""
    target = resolve_refresh_out_dir(out_dir)

    if candidate_bundle is None:
        new_bundle = extract_baseline(game_dir)
        resolved_probes: list[DlcArchiveProbe] | None = probe_dlc_archives(game_dir)
    else:
        new_bundle = candidate_bundle
        resolved_probes = list(dlc_probes) if dlc_probes is not None else None

    had_existing = (target / "manifest.json").is_file()
    old_bundle: BaselineBundle | None = None
    diff_report: BaselineDiffReport | None = None

    if had_existing:
        old_bundle = load_baseline_bundle(target)
        diff_report = diff_baseline_bundles(old_bundle, new_bundle, dlc_probes=resolved_probes)
        existing_issues = verify_baseline_bundle(new_bundle, target)
        if not existing_issues:
            if verify_build_fn is not None:
                verify_build_fn(target)
            return BaselineRefreshResult(
                status="noop",
                out_dir=str(target),
                dry_run=dry_run,
                wrote_files=False,
                files_written=[],
                verified_build=verify_build_fn is not None,
                old_game_version=old_bundle.manifest.game_version,
                new_game_version=new_bundle.manifest.game_version,
                diff_report=diff_report,
            )

    old_version = old_bundle.manifest.game_version if old_bundle is not None else None

    if dry_run and verify_build_fn is None:
        return BaselineRefreshResult(
            status="dry_run",
            out_dir=str(target),
            dry_run=True,
            wrote_files=False,
            files_written=[],
            verified_build=False,
            old_game_version=old_version,
            new_game_version=new_bundle.manifest.game_version,
            diff_report=diff_report,
        )

    if dry_run:
        staging_parent: Path | None = None
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        staging_parent = target.parent

    staging_dir = Path(tempfile.mkdtemp(dir=staging_parent, prefix=STAGING_DIR_PREFIX))
    try:
        write_baseline_bundle(new_bundle, staging_dir)
        pre_issues = verify_baseline_bundle(new_bundle, staging_dir)
        if pre_issues:
            raise ValueError(
                f"Pre-commit baseline verification failed in staging directory: "
                f"{'; '.join(pre_issues)}"
            )

        if verify_build_fn is not None:
            verify_build_fn(staging_dir)

        if dry_run:
            return BaselineRefreshResult(
                status="dry_run",
                out_dir=str(target),
                dry_run=True,
                wrote_files=False,
                files_written=[],
                verified_build=verify_build_fn is not None,
                old_game_version=old_version,
                new_game_version=new_bundle.manifest.game_version,
                diff_report=diff_report,
            )

        target.mkdir(parents=True, exist_ok=True)
        commit_order: tuple[str, ...] = (*PAYLOAD_FILENAMES, "manifest.json")
        for filename in commit_order:
            os.replace(staging_dir / filename, target / filename)

        post_issues = verify_baseline_bundle(new_bundle, target)
        if post_issues:
            raise ValueError(
                f"Post-commit baseline verification failed in {target}: {'; '.join(post_issues)}"
            )

        return BaselineRefreshResult(
            status="updated" if had_existing else "bootstrapped",
            out_dir=str(target),
            dry_run=False,
            wrote_files=True,
            files_written=list(commit_order),
            verified_build=verify_build_fn is not None,
            old_game_version=old_version,
            new_game_version=new_bundle.manifest.game_version,
            diff_report=diff_report,
        )
    finally:
        shutil.rmtree(staging_dir, ignore_errors=True)
