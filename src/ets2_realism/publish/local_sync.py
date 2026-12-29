"""Zero-cloud-secret local SteamCMD Workshop sync orchestrator."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal, cast

from pydantic import BaseModel, ConfigDict, Field

from ets2_realism.normalize.lockfile import load_prices_lockfile
from ets2_realism.paths import DEFAULT_BASELINE_REL, resolve_bundled_path
from ets2_realism.publish._io import is_dir_junction, read_utf8_no_bom, write_bytes_atomic
from ets2_realism.publish.gate import (
    DEFAULT_MAX_CORE_FALLBACKS,
    AnomalyGateReport,
    evaluate_publish_anomaly_gate,
    load_release_summary_json,
)
from ets2_realism.publish.ledger import (
    LedgerFinalizationResult,
    PublishedEditionState,
    PublishedLedger,
    finalize_published_ledger,
    load_published_ledger,
)
from ets2_realism.publish.promods_sync import (
    DEFAULT_PROMODS_STATE_PATH,
    LocalProModsFinalizationResult,
    LocalSyncProModsEditionOutcome,
    ProModsBuildCallback,
    assert_promods_state_isolated,
    run_local_promods_sync,
)
from ets2_realism.publish.smoke_probe import SteamWebApiPostTransport
from ets2_realism.publish.steamcmd import (
    SteamCmdCredentials,
    SteamCmdPublishReceipt,
    SubprocessRunner,
    SubprocessRunnerWithCwd,
    resolve_steamcmd_executable,
    run_steamcmd_publish,
    write_publish_receipt,
)
from ets2_realism.publish.vdf import StagingLayout, prepare_steamcmd_upload
from ets2_realism.publish.workflow_summary import load_fetch_summary_json
from ets2_realism.registry.models import Season
from ets2_realism.validate.models import ValidationReport
from ets2_realism.validate.workshop import validate_workshop_package

LocalSyncScope = Literal["core", "promods", "all"]
LocalSyncTarget = Literal["all", "summer", "winter"]
LocalSyncEditionStatus = Literal[
    "uploaded",
    "skipped_unchanged",
    "dry_run_prepared",
    "failed",
    "skipped_not_targeted",
]

DEFAULT_PHASE_A_ARTIFACT_NAME: Final[str] = "phase-a-release-bundle"
DEFAULT_PHASE_A_BRANCH: Final[str] = "master"
DEFAULT_PHASE_A_WORKFLOW: Final[str] = "phase-a-release.yml"
LOCAL_SYNC_ALLOWLISTED_GIT_FILES: Final[tuple[str, ...]] = (
    "state/published.json",
    "state/prices.lock.json",
    "CHANGELOG_SUMMER.md",
    "CHANGELOG_WINTER.md",
)

_CANONICAL_EDITIONS: Final[tuple[Season, ...]] = ("summer", "winter")
_GH_COMMAND_TIMEOUT_SECONDS: Final[float] = 180.0
_GIT_COMMAND_TIMEOUT_SECONDS: Final[float] = 120.0

__all__ = [
    "DEFAULT_PHASE_A_ARTIFACT_NAME",
    "DEFAULT_PHASE_A_BRANCH",
    "DEFAULT_PHASE_A_WORKFLOW",
    "LOCAL_SYNC_ALLOWLISTED_GIT_FILES",
    "LocalSyncEditionOutcome",
    "LocalSyncEditionStatus",
    "LocalSyncScope",
    "LocalSyncSummary",
    "LocalSyncTarget",
    "render_local_sync_summary_text",
    "run_local_workshop_sync",
    "serialize_local_sync_summary_bytes",
]


class LocalSyncEditionOutcome(BaseModel):
    """Per-edition outcome recorded by ``run_local_workshop_sync()``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    edition: Season
    status: LocalSyncEditionStatus
    publishedfileid: int | None = Field(default=None, gt=0)
    payload_sha256: str | None = None
    package_version: str | None = None
    receipt: SteamCmdPublishReceipt | None = None
    error_summary: str | None = None


class LocalSyncSummary(BaseModel):
    """Structured outcome emitted by ``run_local_workshop_sync()``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    bundle_dir: Path | None = None
    downloaded_run_id: int | None = Field(default=None, gt=0)
    sync_scope: LocalSyncScope = "core"
    target_edition: LocalSyncTarget
    layout: StagingLayout
    dry_run: bool
    force: bool
    allow_core_anomalies: bool
    smoke_probe: bool = False
    strict_smoke_probe: bool = False
    gate_report: AnomalyGateReport | None = None
    editions: dict[Season, LocalSyncEditionOutcome]
    finalization: LedgerFinalizationResult | None = None
    promods_editions: dict[Season, LocalSyncProModsEditionOutcome] = Field(default_factory=dict)
    promods_finalization: LocalProModsFinalizationResult | None = None
    prices_lock_updated: bool = False
    git_committed: bool = False
    git_pushed: bool = False
    ok: bool
    exit_code: Literal[0, 1, 2]


@dataclass(frozen=True)
class _ResolvedBundlePaths:
    bundle_base_dir: Path
    bundle_root: Path
    fetch_summary_path: Path
    release_summary_path: Path
    workshop_dirs: dict[Season, Path]
    changelogs_dir: Path | None
    prices_lock_path: Path | None
    snapshots_dir: Path | None


def _invoke_command(
    runner: SubprocessRunner | SubprocessRunnerWithCwd,
    args: Sequence[str],
    *,
    timeout: float,
    cwd: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    if cwd is not None:
        cwd_runner = cast(SubprocessRunnerWithCwd, runner)
        return cwd_runner(
            args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=dict(os.environ),
            cwd=str(cwd),
            check=False,
        )
    return runner(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=dict(os.environ),
        check=False,
    )


def _validate_positive_item_id(value: int | None, *, edition: Season) -> int:
    if value is None or isinstance(value, bool) or value <= 0:
        raise ValueError(
            f"A positive integer PublishedFileID is required for targeted edition {edition!r}"
        )
    return value


def _validate_optional_positive_item_id(value: int | None, *, label: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or value <= 0:
        raise ValueError(f"A positive integer PublishedFileID is required for {label}")
    return value


def _assert_pairwise_distinct_item_ids(configured: Sequence[tuple[str, int | None]]) -> None:
    """Reject equal PublishedFileIDs across any pair of configured editions (D-06, D-15)."""
    seen: dict[int, str] = {}
    for label, item_id in configured:
        if item_id is None:
            continue
        prev_label = seen.get(item_id)
        if prev_label is not None:
            raise ValueError(
                f"Configured Workshop item IDs must be pairwise distinct: "
                f"{prev_label} and {label} both specify {item_id}"
            )
        seen[item_id] = label


def _is_symlink_or_junction(path: Path) -> bool:
    return path.is_symlink() or is_dir_junction(path)


def _assert_safe_bundle_path(path: Path, resolved_bundle_root: Path, *, label: str) -> None:
    """Reject symlinks, directory junctions, and escapes outside ``resolved_bundle_root``."""
    current = path
    while True:
        if _is_symlink_or_junction(current):
            raise ValueError(f"Symlinked or junctioned {label} is not allowed: {current}")
        if current == resolved_bundle_root or current.parent == current:
            break
        current = current.parent
    resolved_target = path.resolve()
    if not resolved_target.is_relative_to(resolved_bundle_root):
        raise ValueError(f"{label} escapes bundle directory: {path}")


def _has_any_changelog(directory: Path) -> bool:
    if _is_symlink_or_junction(directory):
        return False
    return directory.is_dir() and any(
        (
            (directory / f"CHANGELOG_{edition.upper()}.md").is_file()
            or _is_symlink_or_junction(directory / f"CHANGELOG_{edition.upper()}.md")
        )
        for edition in _CANONICAL_EDITIONS
    )


def _resolve_bundle_paths(bundle_dir: Path) -> _ResolvedBundlePaths:
    """Resolve both Phase 14 ``dist/`` and legacy root ``phase-a-release-bundle`` layouts."""
    if not bundle_dir.is_dir():
        raise FileNotFoundError(f"Release bundle directory does not exist: {bundle_dir}")

    resolved_bundle_root = bundle_dir.resolve()
    nested_dist = resolved_bundle_root / "dist"
    if _is_symlink_or_junction(nested_dist):
        raise ValueError(
            f"Symlinked or junctioned bundle dist directory is not allowed: {nested_dist}"
        )

    nested_release = nested_dist / "release_summary.json"
    root_release = resolved_bundle_root / "release_summary.json"
    if nested_release.is_file() or _is_symlink_or_junction(nested_release):
        root = nested_dist
        release_summary_path = nested_release
    elif root_release.is_file() or _is_symlink_or_junction(root_release):
        root = resolved_bundle_root
        release_summary_path = root_release
    else:
        raise FileNotFoundError(
            f"Missing release_summary.json under {bundle_dir} (checked both root and dist/ layout)"
        )
    _assert_safe_bundle_path(release_summary_path, resolved_bundle_root, label="Release summary")

    fetch_summary_path = root / "fetch_summary.json"
    if not (fetch_summary_path.is_file() or _is_symlink_or_junction(fetch_summary_path)):
        alt_fetch = resolved_bundle_root / "fetch_summary.json"
        if alt_fetch.is_file() or _is_symlink_or_junction(alt_fetch):
            fetch_summary_path = alt_fetch
        else:
            raise FileNotFoundError(
                f"Missing fetch_summary.json under {bundle_dir} (checked both root and dist/)"
            )
    _assert_safe_bundle_path(fetch_summary_path, resolved_bundle_root, label="Fetch summary")

    workshop_dirs: dict[Season, Path] = {
        "summer": root / "workshop" / "summer",
        "winter": root / "workshop" / "winter",
    }

    changelogs_dir: Path | None = None
    for candidate_dir in (
        root / "changelogs",
        root,
        resolved_bundle_root / "changelogs",
        resolved_bundle_root,
    ):
        if _is_symlink_or_junction(candidate_dir):
            raise ValueError(
                f"Symlinked or junctioned changelogs directory is not allowed: {candidate_dir}"
            )
        if _has_any_changelog(candidate_dir):
            _assert_safe_bundle_path(
                candidate_dir, resolved_bundle_root, label="Changelogs directory"
            )
            changelogs_dir = candidate_dir
            break

    prices_lock_path: Path | None = None
    for candidate_lock in (
        root / "prices.lock.json",
        resolved_bundle_root / "prices.lock.json",
        resolved_bundle_root / "state" / "prices.lock.json",
    ):
        if candidate_lock.is_file() or _is_symlink_or_junction(candidate_lock):
            _assert_safe_bundle_path(
                candidate_lock, resolved_bundle_root, label="Bundle prices lockfile"
            )
            prices_lock_path = candidate_lock
            break

    snapshots_dir: Path | None = None
    for candidate_snapshots in dict.fromkeys(
        (root / "snapshots", resolved_bundle_root / "snapshots")
    ):
        if _is_symlink_or_junction(candidate_snapshots):
            raise ValueError(
                f"Symlinked or junctioned Snapshots directory is not allowed: {candidate_snapshots}"
            )
        if candidate_snapshots.is_dir():
            _assert_safe_bundle_path(
                candidate_snapshots,
                resolved_bundle_root,
                label="Snapshots directory",
            )
            snapshots_dir = candidate_snapshots
            break

    return _ResolvedBundlePaths(
        bundle_base_dir=resolved_bundle_root,
        bundle_root=root,
        fetch_summary_path=fetch_summary_path,
        release_summary_path=release_summary_path,
        workshop_dirs=workshop_dirs,
        changelogs_dir=changelogs_dir,
        prices_lock_path=prices_lock_path,
        snapshots_dir=snapshots_dir,
    )


def _download_latest_phase_a_bundle(
    *,
    download_dir: Path,
    workflow_name: str,
    branch: str,
    artifact_name: str,
    gh_executable: str,
    runner: SubprocessRunner | SubprocessRunnerWithCwd,
    cwd: Path | None = None,
) -> int:
    """Download the latest green ``phase-a-release-bundle`` artifact via ``gh`` CLI."""
    list_cmd = [
        gh_executable,
        "run",
        "list",
        "--workflow",
        workflow_name,
        "--branch",
        branch,
        "--status",
        "success",
        "--limit",
        "1",
        "--json",
        "databaseId,headSha,url",
    ]
    list_proc = _invoke_command(runner, list_cmd, timeout=_GH_COMMAND_TIMEOUT_SECONDS, cwd=cwd)
    if list_proc.returncode != 0:
        err_detail = (list_proc.stderr or list_proc.stdout or "").strip()
        raise ValueError(
            f"Failed to query latest green {workflow_name!r} run on branch {branch!r} via gh CLI "
            f"(exit={list_proc.returncode}). Run `gh auth login` and retry"
            f"{f': {err_detail}' if err_detail else '.'}"
        )

    try:
        raw_runs: object = json.loads(list_proc.stdout or "[]")
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON returned by `gh run list` (check `gh auth login` status): {exc}"
        ) from None

    if not isinstance(raw_runs, list) or not raw_runs:
        raise ValueError(
            f"No successful {workflow_name!r} runs found on branch {branch!r} via gh CLI. "
            "Verify repository context and run `gh auth login` if unauthenticated."
        )

    runs_list = cast(list[object], raw_runs)
    first_run = runs_list[0]
    if not isinstance(first_run, Mapping):
        raise ValueError("Unexpected non-object entry returned by `gh run list`")
    first_map = cast(Mapping[str, object], first_run)
    raw_run_id = first_map.get("databaseId")
    if isinstance(raw_run_id, bool) or not isinstance(raw_run_id, int) or raw_run_id <= 0:
        raise ValueError(f"Missing or invalid databaseId in `gh run list` output: {raw_run_id!r}")

    download_dir.mkdir(parents=True, exist_ok=True)
    download_cmd = [
        gh_executable,
        "run",
        "download",
        str(raw_run_id),
        "-n",
        artifact_name,
        "--dir",
        str(download_dir),
    ]
    dl_proc = _invoke_command(runner, download_cmd, timeout=_GH_COMMAND_TIMEOUT_SECONDS, cwd=cwd)
    if dl_proc.returncode != 0:
        err_detail = (dl_proc.stderr or dl_proc.stdout or "").strip()
        raise ValueError(
            f"Failed to download artifact {artifact_name!r} from run {raw_run_id} via gh CLI "
            f"(exit={dl_proc.returncode}). Verify `gh auth login` and artifact retention"
            f"{f': {err_detail}' if err_detail else '.'}"
        )
    return raw_run_id


def _select_allowlisted_updated_git_paths(
    repo_root: Path,
    updated_paths: Sequence[Path],
) -> list[str]:
    """Filter ``updated_paths`` to existing allowlisted POSIX paths inside ``repo_root``."""
    resolved_repo_root = repo_root.resolve()
    allowlisted_set = set(LOCAL_SYNC_ALLOWLISTED_GIT_FILES)
    selected: set[str] = set()
    for raw_path in updated_paths:
        resolved_path = raw_path.resolve()
        if not resolved_path.is_file():
            continue
        if not resolved_path.is_relative_to(resolved_repo_root):
            continue
        rel_posix = resolved_path.relative_to(resolved_repo_root).as_posix()
        if rel_posix in allowlisted_set:
            selected.add(rel_posix)
    return [rel for rel in LOCAL_SYNC_ALLOWLISTED_GIT_FILES if rel in selected]


def _run_opt_in_git_sync(
    *,
    repo_root: Path,
    build_date: str,
    updated_paths: Sequence[Path],
    git_executable: str,
    git_push: bool,
    runner: SubprocessRunner | SubprocessRunnerWithCwd,
) -> tuple[bool, bool]:
    """Stage allowlisted updated release files, commit if staged diff exists, and opt-in push."""
    existing_allowlisted = _select_allowlisted_updated_git_paths(repo_root, updated_paths)
    if not existing_allowlisted:
        return False, False

    add_proc = _invoke_command(
        runner,
        [git_executable, "add", "--", *existing_allowlisted],
        timeout=_GIT_COMMAND_TIMEOUT_SECONDS,
        cwd=repo_root,
    )
    if add_proc.returncode != 0:
        detail = (add_proc.stderr or add_proc.stdout or "").strip()
        raise ValueError(f"git add failed (exit={add_proc.returncode}): {detail}")

    diff_proc = _invoke_command(
        runner,
        [git_executable, "diff", "--cached", "--quiet"],
        timeout=_GIT_COMMAND_TIMEOUT_SECONDS,
        cwd=repo_root,
    )
    if diff_proc.returncode == 0:
        return False, False
    if diff_proc.returncode != 1:
        detail = (diff_proc.stderr or diff_proc.stdout or "").strip()
        raise ValueError(
            f"git diff --cached --quiet failed (exit={diff_proc.returncode}): {detail}"
        )

    commit_msg = f"chore(publish): sync local Workshop release ({build_date})"
    commit_proc = _invoke_command(
        runner,
        [git_executable, "commit", "-m", commit_msg],
        timeout=_GIT_COMMAND_TIMEOUT_SECONDS,
        cwd=repo_root,
    )
    if commit_proc.returncode != 0:
        detail = (commit_proc.stderr or commit_proc.stdout or "").strip()
        raise ValueError(f"git commit failed (exit={commit_proc.returncode}): {detail}")

    if not git_push:
        return True, False

    push_proc = _invoke_command(
        runner,
        [git_executable, "push"],
        timeout=_GIT_COMMAND_TIMEOUT_SECONDS,
        cwd=repo_root,
    )
    if push_proc.returncode != 0:
        detail = (push_proc.stderr or push_proc.stdout or "").strip()
        raise ValueError(f"git push failed (exit={push_proc.returncode}): {detail}")

    return True, True


def _resolve_temp_base(temp_root: Path | None) -> Path:
    if temp_root is not None:
        return temp_root
    return Path(tempfile.gettempdir())


def run_local_workshop_sync(
    *,
    steamcmd_executable: Path | None = None,
    steam_username: str | None = None,
    summer_item_id: int | None = None,
    winter_item_id: int | None = None,
    promods_summer_item_id: int | None = None,
    promods_winter_item_id: int | None = None,
    sync_scope: LocalSyncScope = "core",
    bundle_dir: Path | None = None,
    target_edition: LocalSyncTarget = "all",
    layout: StagingLayout = "dir",
    state_path: Path = Path("state/published.json"),
    promods_state_path: Path = DEFAULT_PROMODS_STATE_PATH,
    prices_lock_out_path: Path = Path("state/prices.lock.json"),
    changelogs_out_dir: Path = Path("."),
    receipts_dir: Path | None = None,
    baseline_dir: Path | None = None,
    mod_dir: Path | None = None,
    snapshots_dir: Path | None = None,
    repo_root: Path | None = None,
    workflow_name: str = DEFAULT_PHASE_A_WORKFLOW,
    branch: str = DEFAULT_PHASE_A_BRANCH,
    artifact_name: str = DEFAULT_PHASE_A_ARTIFACT_NAME,
    gh_executable: str = "gh",
    git_executable: str = "git",
    max_core_fallbacks: int = DEFAULT_MAX_CORE_FALLBACKS,
    allow_core_anomalies: bool = False,
    allow_partial_packs: bool = False,
    force: bool = False,
    dry_run: bool = False,
    git_commit: bool = False,
    git_push: bool = False,
    smoke_probe: bool = False,
    strict_smoke_probe: bool = False,
    smoke_probe_transport: SteamWebApiPostTransport | None = None,
    promods_builder: ProModsBuildCallback | None = None,
    temp_root: Path | None = None,
    runner: SubprocessRunner | SubprocessRunnerWithCwd = subprocess.run,
    clock: Callable[[], float] = time.time,
    sleeper: Callable[[float], None] = time.sleep,
) -> LocalSyncSummary:
    """Acquire a Phase A bundle, validate/gate it locally, and sync via SteamCMD cached_login."""
    if sync_scope not in {"core", "promods", "all"}:
        raise ValueError(f"Unsupported sync_scope: {sync_scope!r}")
    if git_push and not git_commit:
        raise ValueError("git_push=True requires git_commit=True")
    if strict_smoke_probe and not smoke_probe:
        raise ValueError("strict_smoke_probe=True requires smoke_probe=True")
    if target_edition not in {"all", "summer", "winter"}:
        raise ValueError(f"Unsupported target_edition: {target_edition!r}")
    if layout not in {"dir", "zip"}:
        raise ValueError(f"Unsupported layout: {layout!r}")
    clean_branch = branch.strip()
    if not clean_branch or clean_branch.startswith("-"):
        raise ValueError(f"Invalid Git branch filter for gh run list: {branch!r}")

    targeted_editions: tuple[Season, ...] = (
        _CANONICAL_EDITIONS if target_edition == "all" else (target_edition,)
    )
    item_ids: dict[Season, int | None] = {
        "summer": (
            _validate_positive_item_id(summer_item_id, edition="summer")
            if summer_item_id is not None
            else None
        ),
        "winter": (
            _validate_positive_item_id(winter_item_id, edition="winter")
            if winter_item_id is not None
            else None
        ),
    }
    promods_item_ids: dict[Season, int | None] = {
        "summer": _validate_optional_positive_item_id(
            promods_summer_item_id,
            label="ProMods edition 'summer'",
        ),
        "winter": _validate_optional_positive_item_id(
            promods_winter_item_id,
            label="ProMods edition 'winter'",
        ),
    }
    _assert_pairwise_distinct_item_ids(
        (
            ("core summer", item_ids["summer"]),
            ("core winter", item_ids["winter"]),
            ("promods summer", promods_item_ids["summer"]),
            ("promods winter", promods_item_ids["winter"]),
        )
    )
    if sync_scope in {"promods", "all"}:
        assert_promods_state_isolated(promods_state_path, core_state_path=state_path)
        if promods_builder is None:
            raise ValueError(f"promods_builder callback is required when sync_scope={sync_scope!r}")

    clean_username: str | None = (
        steam_username.strip() if steam_username is not None and steam_username.strip() else None
    )

    resolved_baseline_dir = resolve_bundled_path(DEFAULT_BASELINE_REL, explicit=baseline_dir)
    resolved_repo_root = repo_root.resolve() if repo_root is not None else None
    base_temp = _resolve_temp_base(temp_root)
    base_temp.mkdir(parents=True, exist_ok=True)
    ephemeral_root = Path(tempfile.mkdtemp(prefix="ets2r-local-sync-", dir=base_temp))

    try:
        if sync_scope == "promods":
            assert promods_builder is not None
            skipped_core_editions: dict[Season, LocalSyncEditionOutcome] = {
                edition: LocalSyncEditionOutcome(
                    edition=edition,
                    status="skipped_not_targeted",
                    publishedfileid=item_ids[edition],
                )
                for edition in _CANONICAL_EDITIONS
            }
            effective_promods_bundle_dir: Path | None = None
            promods_bundle_snapshots_dir: Path | None = None
            promods_bundle_changelogs_dir: Path | None = None
            promods_release_build_date: str | None = None
            if bundle_dir is not None:
                effective_promods_bundle_dir = bundle_dir.resolve()
                promods_bundle_paths = _resolve_bundle_paths(effective_promods_bundle_dir)
                promods_release_summary = load_release_summary_json(
                    promods_bundle_paths.release_summary_path
                )
                promods_bundle_snapshots_dir = promods_bundle_paths.snapshots_dir
                promods_bundle_changelogs_dir = promods_bundle_paths.changelogs_dir
                promods_release_build_date = promods_release_summary.build_date

            allow_gh_fallback = (bundle_dir is None) and (snapshots_dir is None)
            promods_only_outcomes, promods_only_finalization = run_local_promods_sync(
                ephemeral_root=ephemeral_root / "promods",
                targeted_editions=targeted_editions,
                promods_builder=promods_builder,
                item_ids=promods_item_ids,
                allow_gh_snapshot_fallback=allow_gh_fallback,
                snapshots_dir=snapshots_dir,
                bundle_snapshots_dir=promods_bundle_snapshots_dir,
                bundle_changelogs_dir=promods_bundle_changelogs_dir,
                release_summary_build_date=promods_release_build_date,
                mod_dir=mod_dir,
                promods_state_path=promods_state_path,
                core_state_path=state_path,
                receipts_dir=receipts_dir,
                baseline_dir=resolved_baseline_dir,
                steamcmd_executable=steamcmd_executable,
                steam_username=clean_username,
                layout=layout,
                require_all_packs=not allow_partial_packs,
                force=force,
                dry_run=dry_run,
                smoke_probe=smoke_probe,
                strict_smoke_probe=strict_smoke_probe,
                smoke_probe_transport=smoke_probe_transport,
                gh_executable=gh_executable,
                repo_root=resolved_repo_root,
                runner=runner,
                clock=clock,
                sleeper=sleeper,
            )
            promods_only_ok = all(
                outcome.status != "failed" for outcome in promods_only_outcomes.values()
            )
            return LocalSyncSummary(
                bundle_dir=effective_promods_bundle_dir,
                downloaded_run_id=None,
                sync_scope="promods",
                target_edition=target_edition,
                layout=layout,
                dry_run=dry_run,
                force=force,
                allow_core_anomalies=allow_core_anomalies,
                smoke_probe=smoke_probe,
                strict_smoke_probe=strict_smoke_probe,
                gate_report=None,
                editions=skipped_core_editions,
                finalization=None,
                promods_editions=promods_only_outcomes,
                promods_finalization=promods_only_finalization,
                prices_lock_updated=False,
                git_committed=False,
                git_pushed=False,
                ok=promods_only_ok,
                exit_code=0 if promods_only_ok else 1,
            )

        downloaded_run_id: int | None = None
        if bundle_dir is not None:
            effective_bundle_dir = bundle_dir.resolve()
        else:
            effective_bundle_dir = ephemeral_root / "bundle"
            downloaded_run_id = _download_latest_phase_a_bundle(
                download_dir=effective_bundle_dir,
                workflow_name=workflow_name,
                branch=clean_branch,
                artifact_name=artifact_name,
                gh_executable=gh_executable,
                runner=runner,
                cwd=resolved_repo_root,
            )

        bundle_paths = _resolve_bundle_paths(effective_bundle_dir)
        fetch_data = load_fetch_summary_json(bundle_paths.fetch_summary_path)
        release_summary = load_release_summary_json(bundle_paths.release_summary_path)
        bundle_prices_lock = (
            load_prices_lockfile(bundle_paths.prices_lock_path)
            if bundle_paths.prices_lock_path is not None
            else None
        )

        validation_reports: list[ValidationReport] = []
        for edition in targeted_editions:
            ws_dir = bundle_paths.workshop_dirs[edition]
            if _is_symlink_or_junction(ws_dir):
                raise ValueError(
                    f"Symlinked or junctioned Workshop directory ({edition}) is not allowed: "
                    f"{ws_dir}"
                )
            if not ws_dir.is_dir():
                raise FileNotFoundError(
                    f"Missing Workshop directory for edition {edition!r} in bundle: {ws_dir}"
                )
            _assert_safe_bundle_path(
                ws_dir, bundle_paths.bundle_base_dir, label=f"Workshop directory ({edition})"
            )
            validation_reports.append(
                validate_workshop_package(
                    ws_dir,
                    baseline_dir=resolved_baseline_dir,
                    profile="core",
                )
            )

        gate_report = evaluate_publish_anomaly_gate(
            fetch_data,
            validation_reports,
            prices_lock=bundle_prices_lock,
            release_summary=release_summary,
            max_core_fallbacks=max_core_fallbacks,
            allow_core_anomalies=allow_core_anomalies,
        )

        if not gate_report.allow:
            blocked_editions: dict[Season, LocalSyncEditionOutcome] = {}
            for edition in _CANONICAL_EDITIONS:
                edition_res = release_summary.editions.get(edition)
                if edition not in targeted_editions:
                    blocked_editions[edition] = LocalSyncEditionOutcome(
                        edition=edition,
                        status="skipped_not_targeted",
                        publishedfileid=item_ids[edition],
                        payload_sha256=(
                            edition_res.payload_sha256 if edition_res is not None else None
                        ),
                        package_version=(
                            edition_res.package_version if edition_res is not None else None
                        ),
                    )
                else:
                    blocked_editions[edition] = LocalSyncEditionOutcome(
                        edition=edition,
                        status="failed",
                        publishedfileid=item_ids[edition],
                        payload_sha256=(
                            edition_res.payload_sha256 if edition_res is not None else None
                        ),
                        package_version=(
                            edition_res.package_version if edition_res is not None else None
                        ),
                        error_summary="Blocked by publish anomaly gate (exit_code=2)",
                    )
            blocked_promods_editions: dict[Season, LocalSyncProModsEditionOutcome] = {}
            if sync_scope == "all":
                for edition in _CANONICAL_EDITIONS:
                    if edition not in targeted_editions:
                        blocked_promods_editions[edition] = LocalSyncProModsEditionOutcome(
                            edition=edition,
                            status="skipped_not_targeted",
                            publishedfileid=promods_item_ids[edition],
                        )
                    else:
                        blocked_promods_editions[edition] = LocalSyncProModsEditionOutcome(
                            edition=edition,
                            status="failed",
                            publishedfileid=promods_item_ids[edition],
                            error_summary="Blocked by Core publish anomaly gate (exit_code=2)",
                        )
            return LocalSyncSummary(
                bundle_dir=effective_bundle_dir,
                downloaded_run_id=downloaded_run_id,
                sync_scope=sync_scope,
                target_edition=target_edition,
                layout=layout,
                dry_run=dry_run,
                force=force,
                allow_core_anomalies=allow_core_anomalies,
                smoke_probe=smoke_probe,
                strict_smoke_probe=strict_smoke_probe,
                gate_report=gate_report,
                editions=blocked_editions,
                finalization=None,
                promods_editions=blocked_promods_editions,
                promods_finalization=None,
                prices_lock_updated=False,
                git_committed=False,
                git_pushed=False,
                ok=False,
                exit_code=2,
            )

        existing_ledger = (
            load_published_ledger(state_path) if state_path.exists() else PublishedLedger()
        )
        editions_outcomes: dict[Season, LocalSyncEditionOutcome] = {}
        receipts: list[SteamCmdPublishReceipt] = []

        stage_root = ephemeral_root / "staging"
        vdf_root = ephemeral_root / "vdf"

        for edition in _CANONICAL_EDITIONS:
            edition_res = release_summary.editions.get(edition)
            if edition not in targeted_editions:
                editions_outcomes[edition] = LocalSyncEditionOutcome(
                    edition=edition,
                    status="skipped_not_targeted",
                    publishedfileid=item_ids[edition],
                    payload_sha256=(
                        edition_res.payload_sha256 if edition_res is not None else None
                    ),
                    package_version=(
                        edition_res.package_version if edition_res is not None else None
                    ),
                )
                continue
            if edition_res is None:
                raise ValueError(f"Release summary is missing edition {edition!r}")

            item_id = item_ids[edition]
            existing_state = existing_ledger.editions.get(edition)
            if (
                not force
                and existing_state is not None
                and existing_state.payload_sha256 == edition_res.payload_sha256
            ):
                editions_outcomes[edition] = LocalSyncEditionOutcome(
                    edition=edition,
                    status="skipped_unchanged",
                    publishedfileid=item_id,
                    payload_sha256=edition_res.payload_sha256,
                    package_version=edition_res.package_version,
                )
                continue

            changelog_md: str | None = None
            if bundle_paths.changelogs_dir is not None:
                cl_file = bundle_paths.changelogs_dir / f"CHANGELOG_{edition.upper()}.md"
                if cl_file.is_file() or _is_symlink_or_junction(cl_file):
                    _assert_safe_bundle_path(
                        cl_file,
                        bundle_paths.bundle_base_dir,
                        label=f"Changelog ({edition})",
                    )
                    changelog_md = read_utf8_no_bom(cl_file, label=f"Changelog ({edition})")
            if changelog_md is None:
                changelog_md = (
                    f"ETS2 Country Realism ({edition.capitalize()}) {edition_res.package_version}\n"
                )

            if dry_run and item_id is None:
                editions_outcomes[edition] = LocalSyncEditionOutcome(
                    edition=edition,
                    status="dry_run_prepared",
                    publishedfileid=None,
                    payload_sha256=edition_res.payload_sha256,
                    package_version=edition_res.package_version,
                )
                continue

            effective_item_id = _validate_positive_item_id(item_id, edition=edition)
            if not dry_run:
                if steamcmd_executable is None:
                    raise ValueError(
                        "steamcmd_executable is required when dry_run=False and "
                        "an edition requires upload"
                    )
                if clean_username is None:
                    raise ValueError(
                        "steam_username is required when dry_run=False and "
                        "an edition requires upload"
                    )

            prepared = prepare_steamcmd_upload(
                edition=edition,
                publishedfileid=effective_item_id,
                source_workshop_dir=bundle_paths.workshop_dirs[edition],
                staging_dir=stage_root / edition,
                vdf_path=vdf_root / f"workshop-{edition}.vdf",
                changenote_markdown=changelog_md,
                layout=layout,
                baseline_dir=resolved_baseline_dir,
            )

            if dry_run:
                editions_outcomes[edition] = LocalSyncEditionOutcome(
                    edition=edition,
                    status="dry_run_prepared",
                    publishedfileid=effective_item_id,
                    payload_sha256=edition_res.payload_sha256,
                    package_version=edition_res.package_version,
                )
                continue

            assert steamcmd_executable is not None
            assert clean_username is not None
            resolved_steamcmd = resolve_steamcmd_executable(steamcmd_executable)
            receipt = run_steamcmd_publish(
                steamcmd_executable=resolved_steamcmd,
                vdf_path=prepared.vdf_path,
                edition=edition,
                publishedfileid=effective_item_id,
                auth_mode="cached_login",
                credentials=SteamCmdCredentials(username=clean_username),
                layout=layout,
                temp_root=ephemeral_root / "steamcmd-temp",
                working_dir=resolved_steamcmd.parent,
                payload_sha256=edition_res.payload_sha256,
                package_version=edition_res.package_version,
                runner=runner,
                clock=clock,
                sleeper=sleeper,
                smoke_probe=smoke_probe,
                strict_smoke_probe=strict_smoke_probe,
                smoke_probe_transport=smoke_probe_transport,
            )
            receipts.append(receipt)
            if receipts_dir is not None:
                write_publish_receipt(receipt, receipts_dir / f"{edition}-receipt.json")

            editions_outcomes[edition] = LocalSyncEditionOutcome(
                edition=edition,
                status="uploaded" if receipt.ok else "failed",
                publishedfileid=effective_item_id,
                payload_sha256=edition_res.payload_sha256,
                package_version=edition_res.package_version,
                receipt=receipt,
                error_summary=receipt.error_summary,
            )

        finalization: LedgerFinalizationResult | None = None
        prices_lock_updated = False
        git_committed = False
        git_pushed = False

        core_ok = all(outcome.status != "failed" for outcome in editions_outcomes.values())

        if not dry_run:
            any_upload_succeeded = any(r.ok for r in receipts)
            all_uploads_failed = bool(receipts) and not any_upload_succeeded
            updated_paths: list[Path] = []

            if not all_uploads_failed:
                candidate_states: dict[Season, PublishedEditionState | None] = {
                    edition: res.candidate_state
                    for edition, res in release_summary.editions.items()
                }
                snapshot_changed_editions: list[Season] = [
                    edition
                    for edition, res in release_summary.editions.items()
                    if res.snapshot_changed
                ]
                if receipts or snapshot_changed_editions:
                    can_promote_changelogs = bundle_paths.changelogs_dir is not None and all(
                        (
                            bundle_paths.changelogs_dir / f"CHANGELOG_{r.edition.upper()}.md"
                        ).is_file()
                        for r in receipts
                        if r.ok
                        and existing_ledger.editions.get(r.edition)
                        != candidate_states.get(r.edition)
                    )
                    finalization = finalize_published_ledger(
                        existing_ledger,
                        candidate_states,
                        receipts,
                        changed_editions=release_summary.changed_editions,
                        snapshot_changed_editions=snapshot_changed_editions,
                        state_path=state_path,
                        write_state=True,
                        changelogs_in_dir=(
                            bundle_paths.changelogs_dir if can_promote_changelogs else None
                        ),
                        changelogs_out_dir=(changelogs_out_dir if can_promote_changelogs else None),
                    )
                    if finalization.wrote_ledger:
                        updated_paths.append(state_path)
                    updated_paths.extend(finalization.promoted_changelogs)

                if bundle_paths.prices_lock_path is not None:
                    new_lock_bytes = bundle_paths.prices_lock_path.read_bytes()
                    existing_lock_bytes = (
                        prices_lock_out_path.read_bytes()
                        if prices_lock_out_path.is_file()
                        else None
                    )
                    if existing_lock_bytes != new_lock_bytes:
                        write_bytes_atomic(prices_lock_out_path, new_lock_bytes)
                        prices_lock_updated = True
                        updated_paths.append(prices_lock_out_path)

                if git_commit and updated_paths:
                    effective_repo_root = (
                        resolved_repo_root
                        if resolved_repo_root is not None
                        else Path.cwd().resolve()
                    )
                    git_committed, git_pushed = _run_opt_in_git_sync(
                        repo_root=effective_repo_root,
                        build_date=release_summary.build_date,
                        updated_paths=updated_paths,
                        git_executable=git_executable,
                        git_push=git_push and core_ok,
                        runner=runner,
                    )

        promods_outcomes: dict[Season, LocalSyncProModsEditionOutcome] = {}
        promods_finalization: LocalProModsFinalizationResult | None = None
        promods_ok = True
        if sync_scope == "all":
            assert promods_builder is not None
            promods_outcomes, promods_finalization = run_local_promods_sync(
                ephemeral_root=ephemeral_root / "promods",
                targeted_editions=targeted_editions,
                promods_builder=promods_builder,
                item_ids=promods_item_ids,
                allow_gh_snapshot_fallback=False,
                snapshots_dir=snapshots_dir,
                bundle_snapshots_dir=bundle_paths.snapshots_dir,
                bundle_changelogs_dir=bundle_paths.changelogs_dir,
                release_summary_build_date=release_summary.build_date,
                mod_dir=mod_dir,
                promods_state_path=promods_state_path,
                core_state_path=state_path,
                receipts_dir=receipts_dir,
                baseline_dir=resolved_baseline_dir,
                steamcmd_executable=steamcmd_executable,
                steam_username=clean_username,
                layout=layout,
                require_all_packs=not allow_partial_packs,
                force=force,
                dry_run=dry_run,
                smoke_probe=smoke_probe,
                strict_smoke_probe=strict_smoke_probe,
                smoke_probe_transport=smoke_probe_transport,
                gh_executable=gh_executable,
                repo_root=resolved_repo_root,
                runner=runner,
                clock=clock,
                sleeper=sleeper,
            )
            promods_ok = all(outcome.status != "failed" for outcome in promods_outcomes.values())

        ok = core_ok and promods_ok
        exit_code: Literal[0, 1, 2] = 0 if ok else 1

        return LocalSyncSummary(
            bundle_dir=effective_bundle_dir,
            downloaded_run_id=downloaded_run_id,
            sync_scope=sync_scope,
            target_edition=target_edition,
            layout=layout,
            dry_run=dry_run,
            force=force,
            allow_core_anomalies=allow_core_anomalies,
            smoke_probe=smoke_probe,
            strict_smoke_probe=strict_smoke_probe,
            gate_report=gate_report,
            editions=editions_outcomes,
            finalization=finalization,
            promods_editions=promods_outcomes,
            promods_finalization=promods_finalization,
            prices_lock_updated=prices_lock_updated,
            git_committed=git_committed,
            git_pushed=git_pushed,
            ok=ok,
            exit_code=exit_code,
        )
    finally:
        shutil.rmtree(ephemeral_root, ignore_errors=True)


def serialize_local_sync_summary_bytes(summary: LocalSyncSummary) -> bytes:
    """Serialize ``LocalSyncSummary`` to canonical UTF-8 no-BOM LF sorted JSON bytes."""
    payload: object = summary.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")


def _format_smoke_probe_part(receipt: SteamCmdPublishReceipt | None) -> str:
    if receipt is None or receipt.smoke_probe is None:
        return ""
    probe = receipt.smoke_probe
    pre_str = str(probe.pre_time_updated) if probe.pre_time_updated is not None else "none"
    post_str = str(probe.post_time_updated) if probe.post_time_updated is not None else "none"
    clean_status = " ".join(probe.status.split())
    return f" smoke_probe={clean_status}({pre_str}->{post_str}, attempts={probe.attempts})"


def render_local_sync_summary_text(summary: LocalSyncSummary) -> str:
    """Render a deterministic human-readable text summary of ``LocalSyncSummary``."""
    verdict = "OK" if summary.ok else ("BLOCKED" if summary.exit_code == 2 else "FAILED")
    if summary.gate_report is not None:
        gate_verdict = "ALLOW" if summary.gate_report.allow else "BLOCKED"
    else:
        gate_verdict = "SKIPPED (promods-only)"
    scope_prefix = f"Scope: {summary.sync_scope} | " if summary.sync_scope != "core" else ""
    lines: list[str] = [
        f"Local Workshop sync: {verdict} (exit_code={summary.exit_code})",
        (
            f"{scope_prefix}Target: {summary.target_edition} | Layout: {summary.layout} | "
            f"Dry-run: {str(summary.dry_run).lower()} | Force: {str(summary.force).lower()}"
        ),
        f"Gate verdict: {gate_verdict}",
    ]
    if summary.downloaded_run_id is not None:
        lines.append(f"Downloaded GitHub Actions run ID: {summary.downloaded_run_id}")
    lines.append("Editions:")
    for edition in _CANONICAL_EDITIONS:
        outcome = summary.editions.get(edition)
        if outcome is None:
            continue
        item_part = (
            f" item={outcome.publishedfileid}" if outcome.publishedfileid is not None else ""
        )
        ver_part = f" version={outcome.package_version}" if outcome.package_version else ""
        probe_part = _format_smoke_probe_part(outcome.receipt)
        err_part = f" error={outcome.error_summary}" if outcome.error_summary else ""
        lines.append(f"  - {edition}: {outcome.status}{item_part}{ver_part}{probe_part}{err_part}")

    if summary.finalization is not None:
        advanced = ", ".join(summary.finalization.advanced_editions) or "none"
        retained = ", ".join(summary.finalization.retained_editions) or "none"
        failed = ", ".join(summary.finalization.failed_editions) or "none"
        lines.append(
            f"Ledger: wrote={str(summary.finalization.wrote_ledger).lower()} "
            f"advanced=[{advanced}] retained=[{retained}] failed=[{failed}]"
        )

    if summary.sync_scope != "core" or summary.promods_editions:
        lines.append("ProMods Editions:")
        for edition in _CANONICAL_EDITIONS:
            pm_outcome = summary.promods_editions.get(edition)
            if pm_outcome is None:
                continue
            item_part = (
                f" item={pm_outcome.publishedfileid}"
                if pm_outcome.publishedfileid is not None
                else ""
            )
            ver_part = (
                f" version={pm_outcome.package_version}" if pm_outcome.package_version else ""
            )
            packs_part = (
                f" packs={','.join(pm_outcome.packs_discovered)}"
                if pm_outcome.packs_discovered
                else ""
            )
            countries_part = (
                f" countries={pm_outcome.countries_patched}"
                if pm_outcome.countries_patched is not None
                else ""
            )
            probe_part = _format_smoke_probe_part(pm_outcome.receipt)
            err_part = f" error={pm_outcome.error_summary}" if pm_outcome.error_summary else ""
            lines.append(
                f"  - {edition}: {pm_outcome.status}{item_part}{ver_part}"
                f"{packs_part}{countries_part}{probe_part}{err_part}"
            )
        if summary.promods_finalization is not None:
            pm_adv = ", ".join(summary.promods_finalization.advanced_editions) or "none"
            pm_ret = ", ".join(summary.promods_finalization.retained_editions) or "none"
            pm_fail = ", ".join(summary.promods_finalization.failed_editions) or "none"
            lines.append(
                f"ProMods Ledger: wrote={str(summary.promods_finalization.wrote_ledger).lower()} "
                f"advanced=[{pm_adv}] retained=[{pm_ret}] failed=[{pm_fail}]"
            )

    lines.append(
        f"Prices lock updated: {str(summary.prices_lock_updated).lower()} | "
        f"Git committed: {str(summary.git_committed).lower()} | "
        f"Git pushed: {str(summary.git_pushed).lower()}"
    )
    return "\n".join(lines) + "\n"
