"""AST-pure local ProMods Workshop ledger, DI builder protocol, and sync engine."""

from __future__ import annotations

import contextlib
import json
import subprocess
import tempfile
import time
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Final, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

from ets2_realism.paths import DEFAULT_BASELINE_REL, resolve_bundled_path
from ets2_realism.publish._io import is_dir_junction, write_bytes_atomic
from ets2_realism.publish.ledger import (
    compute_workshop_canonical_sha256,
    resolve_next_package_version,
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
from ets2_realism.registry.models import Season
from ets2_realism.registry.snapshot import load_realism_snapshot, verify_snapshot_file

ProModsEditionStatus = Literal[
    "uploaded",
    "skipped_unchanged",
    "dry_run_prepared",
    "failed",
    "skipped_not_targeted",
]

DEFAULT_PROMODS_STATE_PATH: Final[Path] = Path("state/promods_published.local.json")
DEFAULT_SNAPSHOTS_RELEASE_TAG: Final[str] = "snapshots-latest"

_CANONICAL_EDITIONS: Final[tuple[Season, ...]] = ("summer", "winter")
_SHA256_PATTERN: Final[str] = r"^[0-9a-f]{64}$"
_ISO_DATE_PATTERN: Final[str] = r"^\d{4}-\d{2}-\d{2}$"
_FORBIDDEN_LEDGER_FILENAME: Final[str] = "published.json"

__all__ = [
    "DEFAULT_PROMODS_STATE_PATH",
    "DEFAULT_SNAPSHOTS_RELEASE_TAG",
    "LocalProModsEditionState",
    "LocalProModsFinalizationResult",
    "LocalProModsLedger",
    "LocalSyncProModsEditionOutcome",
    "ProModsBuildCallback",
    "ProModsBuildOutput",
    "ProModsEditionStatus",
    "ProModsSyncConfig",
    "assert_promods_state_isolated",
    "load_local_promods_ledger",
    "run_local_promods_sync",
    "serialize_local_promods_ledger_bytes",
    "write_local_promods_ledger",
]


class LocalProModsEditionState(BaseModel):
    """Per-edition local ProMods release state persisted in gitignored local ledger (D-05)."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    anchor_date: str = Field(pattern=_ISO_DATE_PATTERN)
    baseline_game_version: str = Field(min_length=1)
    country_count: int = Field(ge=1)
    vanilla_country_count: int = Field(ge=0)
    promods_country_count: int = Field(ge=0)
    file_count: int = Field(ge=1)
    package_version: str = Field(min_length=1)
    payload_sha256: str = Field(pattern=_SHA256_PATTERN)
    snapshot_sha256: str = Field(pattern=_SHA256_PATTERN)
    packs_discovered: list[str] = Field(default_factory=list)
    pm_fuel_modules_emitted: list[str] = Field(default_factory=list)


class LocalProModsLedger(BaseModel):
    """Gitignored ``schema_version: 1`` local ProMods ledger (strictly isolated from Core)."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    schema_version: Literal[1] = 1
    editions: dict[Season, LocalProModsEditionState] = Field(default_factory=dict)


class LocalProModsFinalizationResult(BaseModel):
    """Structured outcome of selective per-edition local ProMods ledger finalization."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    ledger: LocalProModsLedger
    ledger_changed: bool
    wrote_ledger: bool
    advanced_editions: list[Season] = Field(default_factory=list)
    retained_editions: list[Season] = Field(default_factory=list)
    failed_editions: list[Season] = Field(default_factory=list)


class LocalSyncProModsEditionOutcome(BaseModel):
    """Per-edition ProMods outcome recorded during local Workshop sync (D-04)."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    edition: Season
    status: ProModsEditionStatus
    publishedfileid: int | None = Field(default=None, gt=0)
    payload_sha256: str | None = Field(default=None, pattern=_SHA256_PATTERN)
    package_version: str | None = Field(default=None, min_length=1)
    snapshot_sha256: str | None = Field(default=None, pattern=_SHA256_PATTERN)
    packs_discovered: list[str] = Field(default_factory=list)
    countries_patched: int | None = Field(default=None, ge=0)
    pm_fuel_modules_emitted: list[str] = Field(default_factory=list)
    receipt: SteamCmdPublishReceipt | None = None
    error_summary: str | None = None


class ProModsBuildOutput(BaseModel):
    """Lightweight Workshop-focused build DTO decoupled from ``merge/promods_builder.py``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    edition: Season
    package_version: str = Field(min_length=1)
    packs_discovered: list[str] = Field(default_factory=list)
    countries_patched: int = Field(ge=0)
    vanilla_countries_emitted: int = Field(ge=0)
    promods_countries_emitted: int = Field(ge=0)
    pm_fuel_modules_emitted: list[str] = Field(default_factory=list)
    workshop_dir: Path
    workshop_file_count: int = Field(ge=1)
    validation_ok: Literal[True] = True


class ProModsBuildCallback(Protocol):
    """Typed DI callback protocol preserving the ``publish/ -/-> merge/`` AST DAG wall (D-06)."""

    def __call__(
        self,
        edition: Season,
        *,
        out_dir: Path,
        mod_dir: Path | None = None,
        snapshot_path: Path | None = None,
        checksums_path: Path | None = None,
        require_all_packs: bool = True,
        baseline_dir: Path | None = None,
        package_version: str | None = None,
    ) -> ProModsBuildOutput: ...


class ProModsSyncConfig(BaseModel):
    """Runtime configuration for ``run_local_promods_sync()``."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")

    target_editions: tuple[Season, ...] = _CANONICAL_EDITIONS
    item_ids: dict[Season, int | None] = Field(default_factory=dict)
    promods_state_path: Path = DEFAULT_PROMODS_STATE_PATH
    core_state_path: Path = Path("state/published.json")
    receipts_dir: Path = Path("out/publish_receipts")
    mod_dir: Path | None = None
    snapshots_dir: Path | None = None
    changelogs_dir: Path | None = None
    baseline_dir: Path | None = None
    steamcmd_executable: Path | None = None
    steam_username: str | None = None
    layout: StagingLayout = "dir"
    require_all_packs: bool = True
    dry_run: bool = False
    force: bool = False
    smoke_probe: bool = False
    strict_smoke_probe: bool = False
    build_date: date | None = None
    ephemeral_root: Path | None = None
    allow_gh_snapshots_fallback: bool = False
    gh_executable: str = "gh"


def assert_promods_state_isolated(
    promods_state_path: Path,
    *,
    core_state_path: Path = Path("state/published.json"),
) -> None:
    """Refuse symlinks/junctions and any collision with tracked Core ``published.json`` (D-05)."""
    if promods_state_path.is_symlink() or is_dir_junction(promods_state_path):
        raise ValueError(
            f"Local ProMods ledger path must not be a symlink or junction: {promods_state_path}"
        )
    parent = promods_state_path.parent
    if parent.is_symlink() or is_dir_junction(parent):
        raise ValueError(
            f"Local ProMods ledger parent directory must not be a symlink or junction: {parent}"
        )
    if promods_state_path.name.lower() == _FORBIDDEN_LEDGER_FILENAME:
        raise ValueError(
            f"Refusing to use tracked Core filename {_FORBIDDEN_LEDGER_FILENAME!r} for local "
            f"ProMods ledger: {promods_state_path}"
        )
    if promods_state_path.resolve() == core_state_path.resolve():
        raise ValueError(
            f"Local ProMods ledger path ({promods_state_path.resolve()}) must not resolve to "
            f"Core ledger path ({core_state_path.resolve()})"
        )


def serialize_local_promods_ledger_bytes(ledger: LocalProModsLedger) -> bytes:
    """Serialize ``LocalProModsLedger`` to canonical UTF-8 no-BOM LF sorted JSON bytes."""
    payload: object = ledger.model_dump(mode="json")
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return text.encode("utf-8")


def load_local_promods_ledger(
    path: Path,
    *,
    missing_ok: bool = True,
    core_state_path: Path = Path("state/published.json"),
) -> LocalProModsLedger:
    """Load and strictly validate gitignored ``state/promods_published.local.json``."""
    assert_promods_state_isolated(path, core_state_path=core_state_path)
    if not path.exists():
        if missing_ok:
            return LocalProModsLedger()
        raise FileNotFoundError(f"Local ProMods ledger does not exist: {path}")
    if not path.is_file():
        raise ValueError(f"Local ProMods ledger path is not a regular file: {path}")
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"Local ProMods ledger must not contain a UTF-8 BOM: {path}")
    if b"\r" in raw:
        raise ValueError(f"Local ProMods ledger must use LF line endings only: {path}")
    return LocalProModsLedger.model_validate_json(raw.decode("utf-8"))


def write_local_promods_ledger(
    ledger: LocalProModsLedger,
    path: Path,
    *,
    core_state_path: Path = Path("state/published.json"),
) -> bytes:
    """Write ``LocalProModsLedger`` deterministically and atomically to gitignored ``path``."""
    assert_promods_state_isolated(path, core_state_path=core_state_path)
    if path.exists() and path.is_dir():
        raise ValueError(f"Local ProMods ledger target path is a directory, not a file: {path}")
    raw = serialize_local_promods_ledger_bytes(ledger)
    write_bytes_atomic(path, raw)
    return raw


def _derive_game_version_prefix(baseline_game_version: str) -> str:
    parts = [part for part in baseline_game_version.strip().split(".") if part]
    if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
        return f"{parts[0]}.{parts[1]}"
    return "1.62"


def _build_default_changenote(
    edition: Season,
    *,
    package_version: str,
    build_date: date,
    countries_patched: int,
    vanilla_count: int,
    promods_count: int,
    snapshot_sha256: str,
) -> str:
    season_title = "Summer" if edition == "summer" else "Winter"
    return (
        f"ETS2 Country Realism - ProMods {season_title} Edition "
        f"{package_version} ({build_date.isoformat()})\n"
        f"Countries Patched: {countries_patched} "
        f"({vanilla_count} Vanilla+DLC + {promods_count} ProMods)\n"
        f"Snapshot SHA-256: {snapshot_sha256[:12]}\n"
    )


def _verify_local_snapshot_for_edition(
    snapshots_dir: Path,
    edition: Season,
) -> tuple[Path, Path, str, str, str]:
    if snapshots_dir.is_symlink() or is_dir_junction(snapshots_dir):
        raise ValueError(f"Snapshots directory must not be a symlink or junction: {snapshots_dir}")
    if not snapshots_dir.is_dir():
        raise FileNotFoundError(f"Snapshots directory does not exist: {snapshots_dir}")

    resolved_dir = snapshots_dir.resolve()
    checksums_path = snapshots_dir / "SHA256SUMS.txt"
    if checksums_path.is_symlink() or is_dir_junction(checksums_path):
        raise ValueError(f"SHA256SUMS.txt must not be a symlink or junction: {checksums_path}")
    if not checksums_path.is_file() or not checksums_path.resolve().is_relative_to(resolved_dir):
        raise FileNotFoundError(f"Missing required SHA256SUMS.txt in {snapshots_dir}")

    snap_path = snapshots_dir / f"realism-snapshot-{edition}.json"
    if snap_path.is_symlink() or is_dir_junction(snap_path):
        raise ValueError(f"Snapshot file must not be a symlink or junction: {snap_path}")
    if not snap_path.is_file() or not snap_path.resolve().is_relative_to(resolved_dir):
        raise FileNotFoundError(f"Missing required snapshot file: {snap_path}")

    verification = verify_snapshot_file(
        snap_path,
        checksums_path=checksums_path,
        expected_edition=edition,
    )
    if not verification.ok or not verification.checksum_verified or verification.sha256 is None:
        detail = "; ".join(verification.issues) or "checksum verification failed"
        raise ValueError(f"Snapshot verification failed for {edition}: {detail}")

    snapshot = load_realism_snapshot(snap_path)
    return (
        snap_path,
        checksums_path,
        verification.sha256,
        snapshot.anchor_date,
        snapshot.baseline_game_version,
    )


def run_local_promods_sync(
    config: ProModsSyncConfig,
    *,
    promods_builder: ProModsBuildCallback,
    runner: SubprocessRunner | SubprocessRunnerWithCwd = subprocess.run,
    clock: Callable[[], float] = time.time,
    sleeper: Callable[[float], None] = time.sleep,
    smoke_probe_transport: SteamWebApiPostTransport | None = None,
) -> tuple[dict[Season, LocalSyncProModsEditionOutcome], LocalProModsFinalizationResult]:
    """Execute local ProMods rebuild, profile='promods' staging, upload, and ledger update."""
    if config.strict_smoke_probe and not config.smoke_probe:
        raise ValueError("strict_smoke_probe=True requires smoke_probe=True")
    assert_promods_state_isolated(
        config.promods_state_path,
        core_state_path=config.core_state_path,
    )

    existing_ledger = load_local_promods_ledger(
        config.promods_state_path,
        missing_ok=True,
        core_state_path=config.core_state_path,
    )
    effective_build_date = config.build_date or datetime.fromtimestamp(clock(), tz=UTC).date()
    resolved_baseline_dir = resolve_bundled_path(
        DEFAULT_BASELINE_REL,
        explicit=config.baseline_dir,
    )
    target_set = set(config.target_editions)

    outcomes: dict[Season, LocalSyncProModsEditionOutcome] = {}
    new_editions: dict[Season, LocalProModsEditionState] = dict(existing_ledger.editions)
    advanced_editions: list[Season] = []
    retained_editions: list[Season] = []
    failed_editions: list[Season] = []

    with contextlib.ExitStack() as stack:
        if config.ephemeral_root is not None:
            ephemeral_root = config.ephemeral_root
            ephemeral_root.mkdir(parents=True, exist_ok=True)
        else:
            ephemeral_root = Path(
                stack.enter_context(tempfile.TemporaryDirectory(prefix="ets2r-promods-sync-"))
            )

        for edition in _CANONICAL_EDITIONS:
            prev_state = existing_ledger.editions.get(edition)
            if edition not in target_set:
                outcomes[edition] = LocalSyncProModsEditionOutcome(
                    edition=edition,
                    status="skipped_not_targeted",
                )
                if prev_state is not None:
                    retained_editions.append(edition)
                continue

            item_id = config.item_ids.get(edition)
            if item_id is None or isinstance(item_id, bool) or item_id <= 0:
                outcomes[edition] = LocalSyncProModsEditionOutcome(
                    edition=edition,
                    status="failed",
                    error_summary=(
                        f"Missing or invalid Workshop publishedfileid for ProMods {edition}"
                    ),
                )
                failed_editions.append(edition)
                retained_editions.append(edition)
                continue

            if config.snapshots_dir is None:
                outcomes[edition] = LocalSyncProModsEditionOutcome(
                    edition=edition,
                    status="failed",
                    publishedfileid=item_id,
                    error_summary=f"No snapshots directory available for ProMods {edition}",
                )
                failed_editions.append(edition)
                retained_editions.append(edition)
                continue

            try:
                (
                    snap_path,
                    checksums_path,
                    snapshot_sha256,
                    anchor_date,
                    baseline_game_version,
                ) = _verify_local_snapshot_for_edition(config.snapshots_dir, edition)

                game_prefix = _derive_game_version_prefix(baseline_game_version)
                iso_year, iso_week, _ = effective_build_date.isocalendar()
                default_week_version = f"{game_prefix}-{iso_year}.{iso_week:02d}"
                initial_version = (
                    prev_state.package_version if prev_state is not None else default_week_version
                )

                build_out = promods_builder(
                    edition,
                    out_dir=ephemeral_root / "build" / edition,
                    mod_dir=config.mod_dir,
                    snapshot_path=snap_path,
                    checksums_path=checksums_path,
                    require_all_packs=config.require_all_packs,
                    baseline_dir=resolved_baseline_dir,
                    package_version=initial_version,
                )
                canonical_sha256 = compute_workshop_canonical_sha256(build_out.workshop_dir)
                final_version, changed = resolve_next_package_version(
                    prev_state,
                    canonical_sha256,
                    effective_build_date,
                    game_version_prefix=game_prefix,
                )

                if not config.force and not changed:
                    outcomes[edition] = LocalSyncProModsEditionOutcome(
                        edition=edition,
                        status="skipped_unchanged",
                        publishedfileid=item_id,
                        payload_sha256=canonical_sha256,
                        package_version=final_version,
                        snapshot_sha256=snapshot_sha256,
                        packs_discovered=list(build_out.packs_discovered),
                        countries_patched=build_out.countries_patched,
                        pm_fuel_modules_emitted=list(build_out.pm_fuel_modules_emitted),
                    )
                    retained_editions.append(edition)
                    continue

                changenote_md = _build_default_changenote(
                    edition,
                    package_version=final_version,
                    build_date=effective_build_date,
                    countries_patched=build_out.countries_patched,
                    vanilla_count=build_out.vanilla_countries_emitted,
                    promods_count=build_out.promods_countries_emitted,
                    snapshot_sha256=snapshot_sha256,
                )
                staging_dir = ephemeral_root / "staged" / f"promods_{edition}"
                vdf_path = ephemeral_root / "vdf" / f"promods_{edition}.vdf"
                prepared = prepare_steamcmd_upload(
                    edition=edition,
                    publishedfileid=item_id,
                    source_workshop_dir=build_out.workshop_dir,
                    staging_dir=staging_dir,
                    vdf_path=vdf_path,
                    changenote_markdown=changenote_md,
                    layout=config.layout,
                    baseline_dir=resolved_baseline_dir,
                    profile="promods",
                )

                if config.dry_run:
                    outcomes[edition] = LocalSyncProModsEditionOutcome(
                        edition=edition,
                        status="dry_run_prepared",
                        publishedfileid=item_id,
                        payload_sha256=canonical_sha256,
                        package_version=final_version,
                        snapshot_sha256=snapshot_sha256,
                        packs_discovered=list(build_out.packs_discovered),
                        countries_patched=build_out.countries_patched,
                        pm_fuel_modules_emitted=list(build_out.pm_fuel_modules_emitted),
                    )
                    retained_editions.append(edition)
                    continue

                if config.steamcmd_executable is None:
                    raise ValueError("steamcmd_executable is required for live ProMods uploads")
                if not config.steam_username or not config.steam_username.strip():
                    raise ValueError("steam_username is required for live ProMods uploads")

                resolved_steamcmd = resolve_steamcmd_executable(config.steamcmd_executable)
                receipt = run_steamcmd_publish(
                    steamcmd_executable=resolved_steamcmd,
                    vdf_path=prepared.vdf_path,
                    edition=edition,
                    publishedfileid=item_id,
                    auth_mode="cached_login",
                    credentials=SteamCmdCredentials(username=config.steam_username.strip()),
                    layout=config.layout,
                    temp_root=ephemeral_root / "steamcmd-temp",
                    working_dir=resolved_steamcmd.parent,
                    payload_sha256=canonical_sha256,
                    package_version=final_version,
                    runner=runner,
                    clock=clock,
                    sleeper=sleeper,
                    smoke_probe=config.smoke_probe,
                    strict_smoke_probe=config.strict_smoke_probe,
                    smoke_probe_transport=smoke_probe_transport,
                )
                write_publish_receipt(
                    receipt,
                    config.receipts_dir / f"promods-{edition}-receipt.json",
                )

                if receipt.ok:
                    candidate_state = LocalProModsEditionState(
                        anchor_date=anchor_date,
                        baseline_game_version=baseline_game_version,
                        country_count=build_out.countries_patched,
                        vanilla_country_count=build_out.vanilla_countries_emitted,
                        promods_country_count=build_out.promods_countries_emitted,
                        file_count=build_out.workshop_file_count,
                        package_version=final_version,
                        payload_sha256=canonical_sha256,
                        snapshot_sha256=snapshot_sha256,
                        packs_discovered=list(build_out.packs_discovered),
                        pm_fuel_modules_emitted=list(build_out.pm_fuel_modules_emitted),
                    )
                    if prev_state is not None and prev_state == candidate_state:
                        retained_editions.append(edition)
                    else:
                        new_editions[edition] = candidate_state
                        advanced_editions.append(edition)
                    outcomes[edition] = LocalSyncProModsEditionOutcome(
                        edition=edition,
                        status="uploaded",
                        publishedfileid=item_id,
                        payload_sha256=canonical_sha256,
                        package_version=final_version,
                        snapshot_sha256=snapshot_sha256,
                        packs_discovered=list(build_out.packs_discovered),
                        countries_patched=build_out.countries_patched,
                        pm_fuel_modules_emitted=list(build_out.pm_fuel_modules_emitted),
                        receipt=receipt,
                    )
                else:
                    failed_editions.append(edition)
                    retained_editions.append(edition)
                    outcomes[edition] = LocalSyncProModsEditionOutcome(
                        edition=edition,
                        status="failed",
                        publishedfileid=item_id,
                        payload_sha256=canonical_sha256,
                        package_version=final_version,
                        snapshot_sha256=snapshot_sha256,
                        packs_discovered=list(build_out.packs_discovered),
                        countries_patched=build_out.countries_patched,
                        pm_fuel_modules_emitted=list(build_out.pm_fuel_modules_emitted),
                        receipt=receipt,
                        error_summary=receipt.error_summary or "SteamCMD ProMods upload failed",
                    )
            except (FileNotFoundError, OSError, ValueError) as exc:
                failed_editions.append(edition)
                retained_editions.append(edition)
                outcomes[edition] = LocalSyncProModsEditionOutcome(
                    edition=edition,
                    status="failed",
                    publishedfileid=item_id,
                    error_summary=str(exc),
                )

    new_ledger = LocalProModsLedger(editions=new_editions)
    ledger_changed = new_ledger != existing_ledger
    wrote_ledger = False
    if not config.dry_run and ledger_changed:
        write_local_promods_ledger(
            new_ledger,
            config.promods_state_path,
            core_state_path=config.core_state_path,
        )
        wrote_ledger = True

    finalization = LocalProModsFinalizationResult(
        ledger=new_ledger,
        ledger_changed=ledger_changed,
        wrote_ledger=wrote_ledger,
        advanced_editions=advanced_editions,
        retained_editions=retained_editions,
        failed_editions=failed_editions,
    )
    return outcomes, finalization
